"""The world tab lists the worlds the file holds, and any of them can be opened from it.

The server keeps every world in one file and can open any of them (`GET /api/worlds`,
`POST /api/open`). Until this slice the page could start a world but never show the ones
it already had: a player could make a world and lose sight of it, and the only way back
was a request the page did not make.

These cases read the panel the way a player does: open the tab, count the rows, click
one, and read the world and tick the page says it is on. The list is the server's own
inventory, so a row's id, player and tick come from `GET /api/worlds` and nowhere else.

Two things the slice deliberately does not do, and the cases pin them: a sidecar entry
whose world is not in the file is not a world you can open, and it is left exactly as it
is; and an id the file does not hold comes back as a named error without moving the world
that is open.
"""
import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from tests import cdp  # noqa: E402

OPEN_WORLD_TAB = "document.querySelector('#pe-tabs button[data-tab=\"world\"]').click()"
ROWS = ("Array.from(document.querySelectorAll('#pe-worlds [data-world]'))"
        ".map(r => ({id: r.dataset.world, current: r.getAttribute('aria-current') === 'true'}))")
ROW_COUNT = "document.querySelectorAll('#pe-worlds [data-world]').length"
TICK = "document.querySelector('#pe-tick').textContent"
TICK_WORLD = "document.querySelector('#pe-tick').dataset.world"
TICK_N = "document.querySelector('#pe-tick').dataset.tick"
ORPHAN = {"player": "FRA", "policies": {"FRA": {"tax": 12.0, "mil_share": 1.0,
                                                "service_pct": 0.1}}}


class OneServerOneFile(unittest.TestCase):
    """A server on a file of its own, and the helpers both classes below share."""

    def setUp(self):
        self.saved_paths = (play_game.DB_PATH, play_game.SIDE_PATH)
        self.dir = tempfile.mkdtemp(prefix="pe-worlds-")
        play_game.DB_PATH = os.path.join(self.dir, "play.db")
        play_game.SIDE_PATH = os.path.join(self.dir, "play.meta.json")
        self.forget()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:%d/" % self.port

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.forget()
        play_game.DB_PATH, play_game.SIDE_PATH = self.saved_paths

    def forget(self):
        store = play_game.GAME.get("store")
        if store is not None:
            try:
                store.close()
            except Exception:
                pass
        play_game.GAME.update({"runner": None, "store": None, "world": None,
                               "formulas": None, "player": None, "world_id": None})

    def play(self, ticks):
        """Make the worlds the case needs through the API, one per tick count.

        Through the API, not by calling `new_game` here: the store is a sqlite
        connection and the server opens it in its own thread, so a world made by a
        direct call belongs to this thread and the next request cannot use it.
        """
        ids = []
        for count in ticks:
            status, state = self.post("/api/new", {"player": "EGY"})
            self.assertEqual(status, 200, state)
            ids.append(state["world_id"])
            status, state = self.post("/api/tick", {"n": count})
            self.assertEqual(status, 200, state)
            self.assertEqual(state.get("advanced"), count, state)
        return ids

    def post(self, path, body):
        request = urllib.request.Request(self.url.rstrip("/") + path,
                                         data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read().decode() or "{}")

    def get(self, path):
        with urllib.request.urlopen(self.url.rstrip("/") + path) as response:
            return json.load(response)

    def sidecar(self):
        with open(play_game.SIDE_PATH, "r", encoding="utf-8") as handle:
            return json.load(handle)

    def write_sidecar(self, meta):
        with open(play_game.SIDE_PATH, "w", encoding="utf-8") as handle:
            json.dump(meta, handle, ensure_ascii=False, indent=2)

    def remove_world_rows(self, world_id):
        """A world whose rows are gone: the stale row a list can still be showing."""
        db = sqlite3.connect(play_game.DB_PATH)
        try:
            with db:
                for table in ("tick_log", "snapshots"):
                    db.execute("DELETE FROM %s WHERE world_id = ?" % table, (world_id,))
                db.execute("DELETE FROM worlds WHERE world_id = ?", (world_id,))
        finally:
            db.close()


class TheOpenRoute(OneServerOneFile):
    def test_an_id_the_file_does_not_hold_is_a_named_error_and_changes_nothing(self):
        ids = self.play([2, 1])
        before_world, before_tick = play_game.GAME["world_id"], play_game.GAME["runner"].tick_no

        status, payload = self.post("/api/open", {"world": "nope"})

        self.assertEqual(status, 404, payload)
        self.assertEqual(payload.get("error"), "no such world", payload)
        self.assertEqual(payload.get("world"), "nope", payload)
        self.assertEqual(play_game.GAME["world_id"], before_world,
                         "a refused open moved the world that was open")
        self.assertEqual(play_game.GAME["runner"].tick_no, before_tick)

    def test_the_inventory_is_the_file_and_nothing_else(self):
        ids = self.play([1, 2])
        meta = self.sidecar()
        meta["worlds"]["dummy-9"] = ORPHAN
        self.write_sidecar(meta)

        listed = self.get("/api/worlds")

        self.assertEqual([w["world_id"] for w in listed["worlds"]], ids,
                         "the inventory is not the worlds the file holds: %r" % (listed,))
        self.assertEqual(listed["current"], ids[1])
        self.assertEqual([w["last_tick"] for w in listed["worlds"]], [1, 2])

    def test_a_sidecar_entry_with_no_world_is_not_openable_and_is_left_alone(self):
        self.play([1])
        meta = self.sidecar()
        meta["worlds"]["dummy-9"] = ORPHAN
        self.write_sidecar(meta)
        before = json.dumps(self.sidecar(), sort_keys=True)

        status, payload = self.post("/api/open", {"world": "dummy-9"})

        self.assertEqual(status, 404, payload)
        self.assertEqual(payload.get("error"), "no such world", payload)
        self.assertEqual(json.dumps(self.sidecar(), sort_keys=True), before,
                         "the sidecar changed while a world that does not exist was refused")


class TheWorldListInThePanel(OneServerOneFile):
    def setUp(self):
        if not cdp.chrome_binary():
            raise unittest.SkipTest("no headless Chrome on this machine")
        super().setUp()

    def opened(self):
        browser = cdp.Chrome(1000, 1000)
        self.addCleanup(browser.close)
        browser.open(self.url, wait=2.0)
        browser.wait_for("!!document.querySelector('#pe-tabs')")
        browser.eval(OPEN_WORLD_TAB)
        return browser

    def row_text(self, world_id):
        return "document.querySelector('#pe-worlds [data-world=\"%s\"]').innerText" % world_id

    def test_the_world_tab_lists_every_saved_world_and_marks_the_open_one(self):
        ids = self.play([2, 1])                      # dummy at tick 2, dummy-2 open at tick 1
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        rows = browser.eval(ROWS)
        self.assertEqual([r["id"] for r in rows], ids,
                         "the list does not carry the worlds the file holds: %r" % (rows,))
        self.assertEqual([r["current"] for r in rows], [False, True],
                         "the row that is open is not the one marked: %r" % (rows,))
        self.assertEqual(browser.eval(TICK_WORLD), ids[1],
                         "the top bar does not name the open world")
        self.assertEqual(browser.eval(TICK_N), "1")
        self.assertIn("EGY", browser.eval(self.row_text(ids[0])))
        self.assertIn("تكة 2", browser.eval(self.row_text(ids[0])),
                      "a row does not carry that world's own tick")

    def test_opening_an_older_world_from_the_list_switches_the_page_to_it(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        browser.eval("document.querySelector('#pe-worlds [data-world=\"%s\"]').click()" % ids[0])
        browser.wait_for("%s === '%s'" % (TICK_WORLD, ids[0]))

        self.assertEqual(browser.eval(TICK_N), "2",
                         "the page did not show the tick of the world that was opened")
        self.assertEqual([r["current"] for r in browser.eval(ROWS)], [True, False],
                         "the open mark did not move to the world that was clicked")
        self.assertEqual(play_game.GAME["world_id"], ids[0],
                         "the server is not on the world the page says it opened")
        self.assertEqual(play_game.GAME["runner"].tick_no, 2)

    def test_a_new_world_adds_a_row_and_the_old_one_stays_openable(self):
        ids = self.play([1])
        browser = self.opened()
        browser.wait_for("%s === 1" % ROW_COUNT)

        browser.eval("document.querySelector('#pe-new').click()")
        browser.wait_for("%s === 2" % ROW_COUNT)

        rows = browser.eval(ROWS)
        self.assertEqual([r["id"] for r in rows], [ids[0], "dummy-2"],
                         "the new world replaced the list instead of adding to it: %r" % (rows,))
        self.assertEqual([r["current"] for r in rows], [False, True])
        self.assertIn("تكة 1", browser.eval(self.row_text(ids[0])),
                      "the old world's row lost its tick when a new world started")

        browser.eval("document.querySelector('#pe-worlds [data-world=\"%s\"]').click()" % ids[0])
        browser.wait_for("%s === '%s'" % (TICK_WORLD, ids[0]))
        self.assertEqual(browser.eval(TICK_N), "1",
                         "the world that was there before the new one could not be opened")

    def test_a_sidecar_entry_with_no_world_is_not_a_row_and_is_left_alone(self):
        ids = self.play([1])
        meta = self.sidecar()
        meta["worlds"]["dummy-9"] = ORPHAN
        self.write_sidecar(meta)
        before = json.dumps(self.sidecar(), sort_keys=True)

        browser = self.opened()
        browser.wait_for("%s === 1" % ROW_COUNT)

        rows = browser.eval(ROWS)
        self.assertEqual([r["id"] for r in rows], ids,
                         "an entry with no world was offered as a world: %r" % (rows,))
        self.assertNotIn("dummy-9", browser.eval("document.querySelector('#pe-worlds').innerText"))
        self.assertEqual(json.dumps(self.sidecar(), sort_keys=True), before,
                         "the sidecar entry changed while the page listed the worlds")

    def test_opening_a_world_that_is_gone_says_so_and_keeps_the_current_one(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        self.remove_world_rows(ids[0])          # the row is now stale
        browser.eval("document.querySelector('#pe-worlds [data-world=\"%s\"]').click()" % ids[0])

        notice = browser.wait_for("(document.querySelector('#pe-worlds-error') || {}).textContent || ''")
        self.assertIn(ids[0], notice, "the page did not say which world it could not open: %r" % notice)
        self.assertIn("no such world", notice, "the page did not repeat the server's reason: %r" % notice)
        self.assertEqual(browser.eval(TICK_WORLD), ids[1],
                         "a refused open moved the page to another world")
        self.assertEqual(browser.eval(TICK_N), "1")
        self.assertEqual(play_game.GAME["world_id"], ids[1])

    # --- what the page says when a read or an open does not work ---------
    def test_a_failed_inventory_read_says_why_and_marks_the_list_stale(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        browser.eval("(() => { const f = window.fetch;"
                     " window.fetch = (u, o) => String(u).includes('/api/worlds')"
                     "   ? Promise.reject(new Error('boom')) : f(u, o); })()")
        browser.eval(OPEN_WORLD_TAB)                       # the tab re-reads the inventory
        stale = browser.wait_for("(document.querySelector('#pe-worlds-stale') || {}).textContent || ''")

        self.assertIn("boom", stale, "the page did not say why the inventory could not be read: %r" % stale)
        self.assertIn("آخر جرد ناجح", stale,
                      "a list that is still on screen was not marked as the last good read: %r" % stale)
        self.assertEqual([r["id"] for r in browser.eval(ROWS)], ids,
                         "the last good list disappeared instead of being marked stale")

    # --- the inventory's own race: the newest read is the one that speaks ----------
    # The panel re-reads the inventory from more than one place (the tab, a new world,
    # an open), so two reads can be out at once. Which one comes back last is not the
    # page's to choose, and the older answer is the wrong one to draw whatever it says.
    # These cases hold both reads and answer them in the order the case wants, so the
    # race is the case's own arrangement and not the network's timing.
    def hold_the_inventory(self, browser):
        """Hold every /api/worlds read, and keep the real inventory to answer them with.

        The real inventory is captured first, through the browser's own fetch, so a held
        read can be answered with exactly the body the server would have sent.
        """
        browser.eval(
            "(async () => {"
            " window.__realWorlds = await (await fetch('/api/worlds')).json();"
            " const f = window.fetch; window.__held = [];"
            " window.fetch = (u, o) => String(u).includes('/api/worlds')"
            "   ? new Promise((res, rej) => window.__held.push({res: res, rej: rej}))"
            "   : f(u, o);"
            "})()")
        browser.eval(OPEN_WORLD_TAB)               # the older read
        browser.eval(OPEN_WORLD_TAB)               # the newer read
        held = browser.eval("window.__held.length")
        self.assertEqual(held, 2, "the tab did not ask for the inventory twice: %r" % (held,))

    def answer(self, browser, index, ok, reason="boom"):
        """Answer one held read: the real inventory when `ok`, a named failure when not."""
        browser.eval(
            "(() => { const h = window.__held[%d];"
            " if (%s) h.res(new Response(JSON.stringify(window.__realWorlds),"
            "   {headers: {'Content-Type': 'application/json'}}));"
            " else h.rej(new Error('%s')); })()"
            % (index, "true" if ok else "false", reason))

    def drawn(self, browser):
        """What the panel shows once the answers above have run their course."""
        return browser.eval(
            "(async () => { await new Promise(r => setTimeout(r, 300));"
            " return {stale: (document.querySelector('#pe-worlds-stale') || {}).textContent || '',"
            "   rows: Array.from(document.querySelectorAll('#pe-worlds [data-world]'))"
            "     .map(r => r.dataset.world)}; })()")

    def test_a_late_read_that_succeeds_does_not_clear_a_failure_that_came_after_it(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)
        self.hold_the_inventory(browser)

        self.answer(browser, 1, ok=False)          # the newer read is refused
        browser.wait_for("!!document.querySelector('#pe-worlds-stale')")
        self.answer(browser, 0, ok=True)           # the older read comes back, and is fine
        seen = self.drawn(browser)

        self.assertIn("boom", seen["stale"],
                      "a read that was already out of date when it came back cleared the "
                      "failure that came after it: %r" % (seen,))
        self.assertIn("آخر جرد ناجح", seen["stale"],
                      "the list a late read left behind is not marked as the last good read: %r"
                      % (seen,))
        self.assertEqual(seen["rows"], ids,
                         "the list on screen is not the last good one: %r" % (seen,))

    def test_a_late_read_that_fails_does_not_mark_a_newer_good_list_stale(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)
        self.hold_the_inventory(browser)

        self.answer(browser, 1, ok=True)           # the newer read comes back, and is good
        first = self.drawn(browser)
        self.assertEqual(first["stale"], "", "a good read was marked stale: %r" % (first,))
        self.answer(browser, 0, ok=False)          # the older read fails, after it
        seen = self.drawn(browser)

        self.assertEqual(seen["stale"], "",
                         "a failure that was already out of date marked a good list stale: %r"
                         % (seen,))
        self.assertEqual(seen["rows"], ids, "a stale read's failure changed the list: %r" % (seen,))

    def test_an_open_whose_request_fails_says_so_and_stays_where_it_was(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        browser.eval("(() => { const f = window.fetch;"
                     " window.fetch = (u, o) => String(u).includes('/api/open')"
                     "   ? Promise.reject(new Error('boom')) : f(u, o); })()")
        browser.eval("document.querySelector('#pe-worlds [data-world=\"%s\"]').click()" % ids[0])
        notice = browser.wait_for("(document.querySelector('#pe-worlds-error') || {}).textContent || ''")

        self.assertIn(ids[0], notice, "the page did not say which world it could not open: %r" % notice)
        self.assertIn("boom", notice, "the page did not carry the reason the request failed: %r" % notice)
        self.assertEqual(browser.eval(TICK_WORLD), ids[1], "a failed open moved the page")
        self.assertEqual(browser.eval(TICK_N), "1")

    def test_an_open_with_no_world_in_the_reply_says_so(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        browser.eval("(() => { const f = window.fetch;"
                     " window.fetch = (u, o) => String(u).includes('/api/open')"
                     "   ? Promise.resolve(new Response('{}', {headers: {'Content-Type': 'application/json'}}))"
                     "   : f(u, o); })()")
        browser.eval("document.querySelector('#pe-worlds [data-world=\"%s\"]').click()" % ids[0])
        notice = browser.wait_for("(document.querySelector('#pe-worlds-error') || {}).textContent || ''")

        self.assertIn("الرد مافيهوش حالة عالم", notice,
                      "a reply with no world was accepted as an open: %r" % notice)
        self.assertEqual(browser.eval(TICK_WORLD), ids[1], "a reply with no world moved the page")

    # --- the rows are reachable without a mouse --------------------------
    def test_a_row_is_a_button_and_enter_opens_the_world(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        shape = browser.eval("(() => {"
                             " const open = document.querySelector('#pe-worlds [data-world=\"%s\"]');"
                             " const current = document.querySelector('#pe-worlds [aria-current=\"true\"]');"
                             " return {tag: open.tagName, type: open.type, tabIndex: open.tabIndex,"
                             "   currentTag: current.tagName, currentId: current.dataset.world,"
                             "   currentDisabled: current.getAttribute('aria-disabled')}; })()" % ids[0])
        self.assertEqual(shape["tag"], "BUTTON", "a row is not a button: %r" % (shape,))
        self.assertEqual(shape["type"], "button")
        self.assertGreaterEqual(shape["tabIndex"], 0, "a row cannot be reached by keyboard: %r" % (shape,))
        self.assertEqual(shape["currentId"], ids[1])
        self.assertEqual(shape["currentDisabled"], "true",
                         "the row of the world that is open is offered as an action: %r" % (shape,))

        # Focus and the key in one step: the key is only sent once the row is the focused
        # element, so the harness no longer races the panel's own redraw.
        browser.eval("document.querySelector('#pe-worlds [data-world=\"%s\"]').focus()" % ids[0])
        browser.wait_for("document.activeElement.dataset.world === '%s'" % ids[0])
        browser.send("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                     text="\r", windowsVirtualKeyCode=13, nativeVirtualKeyCode=13)
        browser.send("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                     windowsVirtualKeyCode=13, nativeVirtualKeyCode=13)
        browser.wait_for("%s === '%s'" % (TICK_WORLD, ids[0]))
        self.assertEqual(browser.eval(TICK_N), "2", "Enter did not open the focused world")

    # --- a step does not leave the open world's row behind ---------------
    def test_a_step_taken_while_the_list_is_open_updates_the_open_worlds_row(self):
        ids = self.play([2, 1])                 # dummy at tick 2, dummy-2 open at tick 1
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)
        open_row_before = browser.eval(self.row_text(ids[1]))
        other_row_before = browser.eval(self.row_text(ids[0]))
        self.assertIn("تكة 1", open_row_before, "the fixture did not open the world at tick 1")

        browser.eval("document.querySelector('#pe-step1').click()")
        browser.wait_for("%s === '2'" % TICK_N)

        self.assertIn("تكة 2", browser.eval(self.row_text(ids[1])),
                      "the open world's row still shows the tick before the step: the bar moved "
                      "and the row did not")
        self.assertEqual(browser.eval(self.row_text(ids[0])), other_row_before,
                         "a step changed the row of a world it did not run")

    # --- a poll must not take the keyboard user's place -------------------
    def test_a_poll_that_redraws_the_panel_keeps_the_focus_on_its_world_row(self):
        """The panel redraws from `/api/state` every 15 seconds.

        A row is a button now, so the row a keyboard user is on is where the focus is. The
        redraw rebuilds the body from `innerHTML`; if it does that with nothing changed, it
        takes the focus with it and the next Enter lands on nothing. This is the product
        case: focus a row, redraw, and the focus is still on that row and Enter opens it.
        """
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        focused = browser.eval(
            "(() => { const row = document.querySelector('#pe-worlds [data-world=\"%s\"]');"
            " row.focus(); return document.activeElement === row; })()" % ids[0])
        self.assertTrue(focused, "the fixture could not put the focus on a row")

        browser.eval("window.peRender()")               # the redraw the poll makes
        self.assertEqual(
            browser.eval("document.activeElement.dataset.world || document.activeElement.tagName"),
            ids[0],
            "a redraw moved the focus off the world row it was on")

        browser.send("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                     text="\r", windowsVirtualKeyCode=13, nativeVirtualKeyCode=13)
        browser.send("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                     windowsVirtualKeyCode=13, nativeVirtualKeyCode=13)
        browser.wait_for("%s === '%s'" % (TICK_WORLD, ids[0]))
        self.assertEqual(browser.eval(TICK_N), "2", "Enter did not open the world after the redraw")

    def test_a_poll_with_the_same_state_does_not_rebuild_the_row(self):
        """Nothing drawn changed, so the body is left alone and the row node is the same one."""
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        same = browser.eval(
            "(() => { const row = document.querySelector('#pe-worlds [data-world=\"%s\"]');"
            " return fetch('/api/state').then(r => r.json()).then(s => {"
            "   window.peSetState(s);"
            "   return row === document.querySelector('#pe-worlds [data-world=\"%s\"]'); }); })()"
            % (ids[0], ids[0]))
        self.assertTrue(same, "a poll that carried the same state rebuilt the row")

    def test_a_redraw_that_does_rebuild_returns_the_focus_to_its_world_row(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        out = browser.eval(
            "(() => { const row = document.querySelector('#pe-worlds [data-world=\"%s\"]');"
            " row.focus();"
            " return fetch('/api/tick', {method: 'POST', headers: {'Content-Type': 'application/json'},"
            "   body: JSON.stringify({n: 1})}).then(r => r.json()).then(s => {"
            "   window.peSetState(s);"
            "   return {world: document.activeElement.dataset.world || document.activeElement.tagName,"
            "           tick: document.querySelector('#pe-tick').dataset.tick}; }); })()" % ids[0])
        self.assertEqual(out["tick"], "2", "the fixture did not change the state")
        self.assertEqual(out["world"], ids[0],
                         "a redraw that rebuilt the body moved the focus off its world row")

    def test_a_redraw_does_not_take_the_focus_from_outside_the_panel_body(self):
        ids = self.play([2, 1])
        browser = self.opened()
        browser.wait_for("%s === 2" % ROW_COUNT)

        out = browser.eval(
            "(() => { const tab = document.querySelector('#pe-tabs button[data-tab=\"player\"]');"
            " tab.focus();"
            " return fetch('/api/tick', {method: 'POST', headers: {'Content-Type': 'application/json'},"
            "   body: JSON.stringify({n: 1})}).then(r => r.json()).then(s => {"
            "   window.peSetState(s);"
            "   return {active: document.activeElement.dataset.tab || document.activeElement.id}; }); })()")
        self.assertEqual(out["active"], "player",
                         "a redraw took the focus from outside the panel body")


if __name__ == "__main__":
    unittest.main()
