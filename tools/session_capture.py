"""Play one real session on the play page and write the acceptance pack's record.

PE-ACCEPT-1 (docs/acceptance/PE-ACCEPT-1.md) says the game is not accepted because the page
opened or because a screenshot looks convincing: it is accepted when a real play session is
recorded and reviewed, and the recording is bound to engine state rather than being a video
on its own.

This tool plays that session. It starts the play server, opens the real page in a real
browser, and uses the page's own controls — the tick button, the twelve-tick button, the
policy slider, the country list, the layer bar — while the browser screencasts itself. At
every required stage it takes a screenshot and asks the page what it drew, and the server
compares that with the payload it served.

What it writes is the six parts: identity, inputs, visual, engine, review, replay. It does
not touch the engine, a game rule, or a number.

Run:
  python3 tools/session_capture.py --out sessions
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import HTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from session import cdp, record as record_mod, replay as replay_mod, review as review_mod  # noqa: E402

# The stages the criteria file requires, in the order they are played.
PLAN = [
    {"name": "open", "do": "new"},
    {"name": "after-first-tick", "do": "tick1"},
    {"name": "after-twelve", "do": "tick12"},
    {"name": "after-policy", "do": "policy"},
    {"name": "after-policy-tick", "do": "tick1"},
    {"name": "country-card", "do": "inspect"},
    {"name": "layer-view", "do": "layer"},
    {"name": "final", "do": "zoom"},
]

JS_CLICK = "(() => { const el = document.querySelector(%s); if (!el) return 'missing'; el.click(); return 'clicked'; })()"
JS_POLICY = """(() => {
  const el = document.querySelector('#pe-tax');
  if (!el) return 'missing slider';
  el.value = 30;
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
  return el.value;
})()"""
JS_SEARCH = """(() => {
  const tab = Array.from(document.querySelectorAll('#pe-tabs button[data-tab]')).find(b => b.dataset.tab === 'country');
  if (tab) tab.click();
  const s = document.querySelector('#pe-search');
  if (!s) return 'missing search';
  s.value = 'EGY';
  s.dispatchEvent(new Event('input', {bubbles: true}));
  return 'typed';
})()"""
JS_ROW = "(() => { const r = document.querySelector('[data-inspect=\"EGY\"]'); if (!r) return 'missing row'; r.click(); return 'clicked'; })()"
JS_ZOOM = """(() => {
  const svg = document.querySelector('#svgmap');
  if (!svg) return 'missing svg';
  const r = svg.getBoundingClientRect();
  svg.dispatchEvent(new WheelEvent('wheel', {deltaY: -120, clientX: r.left + r.width / 2,
    clientY: r.top + r.height / 2, bubbles: true, cancelable: true}));
  return 'zoomed';
})()"""
JS_LAYER = """(() => {
  const b = Array.from(document.querySelectorAll('#pe-map-layers button[data-layer]')).find(x => x.dataset.layer === 'jobs');
  if (!b) return 'missing layer button';
  b.click();
  return b.dataset.layer;
})()"""
JS_DRAWN = "PE_CAPTURE.drawn()"


def png_size(path):
    """A PNG's pixel size, read from its own header: what the picture is, not what we asked for."""
    with open(path, "rb") as handle:
        head = handle.read(24)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def post(base, path, payload):
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(base + path, data=data, method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def get(base, path):
    with urllib.request.urlopen(base + path, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def encode_recording(frames, out_path, fps_note=None):
    """The screencast frames as one file, each frame held for the time it was on screen."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not frames:
        return None
    list_path = os.path.join(os.path.dirname(out_path), "frames.ffconcat")
    with open(list_path, "w", encoding="utf-8") as handle:
        handle.write("ffconcat version 1.0\n")
        for i, frame in enumerate(frames):
            if i + 1 < len(frames):
                gap = (frames[i + 1]["t_epoch_ms"] - frame["t_epoch_ms"]) / 1000.0
                duration = max(0.05, min(2.0, gap))
            else:
                duration = 0.5
            handle.write("file '%s'\nduration %.3f\n" % (frame["path"], duration))
        handle.write("file '%s'\n" % frames[-1]["path"])
    command = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
               "-i", list_path, "-vsync", "vfr", "-pix_fmt", "yuv420p",
               "-c:v", "libvpx", "-b:v", "700k", "-deadline", "realtime", "-cpu-used", "8",
               "-an", out_path]
    done = subprocess.run(command, capture_output=True, text=True)
    os.remove(list_path)
    if done.returncode != 0:
        return {"error": (done.stderr or "").strip()[:400]}
    return {"encoder": "ffmpeg libvpx (VP8), variable frame rate"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=os.path.join(ROOT, "sessions"))
    parser.add_argument("--label", default="play page session")
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--dpr", type=float, default=1.0)
    parser.add_argument("--keep-frames", action="store_true",
                        help="keep the raw screencast frames beside the recording")
    parser.add_argument("--quality", type=int, default=62)
    args = parser.parse_args()

    # A session starts from a fresh save: the same first state for every capture.
    for stale in (play_game.DB_PATH, play_game.SIDE_PATH):
        if os.path.exists(stale):
            os.remove(stale)

    # One request at a time, deliberately. The play server's handler keeps one SQLite
    # connection in a module global, and SQLite refuses a connection used from a thread
    # other than the one that opened it; a browser opens several connections, so a tick
    # that lands on a second one raises and the tick is lost. Serving the capture one
    # request at a time keeps the session whole, and the engine itself is untouched.
    server = HTTPServer(("127.0.0.1", 0), play_game.Handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % port
    print("play server on %s" % base)

    frames_dir = tempfile.mkdtemp(prefix="pe-frames-")
    frames = []

    def on_frame(index, timestamp, data):
        path = os.path.join(frames_dir, "%05d.jpg" % index)
        with open(path, "wb") as handle:
            handle.write(data)
        frames.append({"path": path, "t_epoch_ms": int(timestamp * 1000), "bytes": len(data)})

    browser = cdp.Browser(width=args.width, height=args.height, device_scale_factor=args.dpr)
    session = None
    try:
        browser.navigate(base + "/", wait=3.0)
        browser.wait_for("document.querySelectorAll('#svgmap path.pe-country').length > 0",
                         timeout=40, label="the map to draw its countries")
        drawn = browser.eval(JS_DRAWN)
        viewport = drawn.get("viewport") or {}
        session = post(base, "/api/session/start", {
            "label": args.label,
            "player": "EGY",
            "viewport": viewport,
            "user_agent": drawn.get("user_agent"),
            "out": os.path.abspath(args.out),
        })
        directory = session["dir"]
        print("session %s in %s" % (session["session_id"], directory))

        browser.start_screencast(on_frame, quality=args.quality)
        time.sleep(0.4)

        expected_inputs = 0
        previous_clock = int(time.time() * 1000)
        stage_clocks = {}

        for step in PLAN:
            name, action = step["name"], step["do"]
            if action == "new":
                browser.eval(JS_CLICK % '"#pe-new"')
                expected_inputs += 1
                browser.wait_for("document.querySelector('#pe-tick').textContent.includes('0')",
                                 timeout=30, label="a new game at tick 0")
            elif action == "tick1":
                before = browser.eval(JS_DRAWN)["tick"]
                browser.eval(JS_CLICK % '"#pe-step1"')
                expected_inputs += 1
                browser.wait_for("PE_CAPTURE.drawn().tick === %d" % (int(before) + 1),
                                 timeout=60, label="one tick")
            elif action == "tick12":
                before = browser.eval(JS_DRAWN)["tick"]
                browser.eval(JS_CLICK % '"#pe-step12"')
                expected_inputs += 1
                browser.wait_for("PE_CAPTURE.drawn().tick === %d" % (int(before) + 12),
                                 timeout=90, label="twelve ticks")
            elif action == "policy":
                browser.eval(JS_POLICY)
                expected_inputs += 1
                browser.wait_for("(document.querySelector('#pe-tax-v')||{}).textContent === '30%'",
                                 timeout=30, label="the tax slider to be accepted")
            elif action == "inspect":
                browser.eval(JS_SEARCH)
                browser.wait_for("!!document.querySelector('[data-inspect=\"EGY\"]')", timeout=20,
                                 label="the country list to filter")
                browser.eval(JS_ROW)
                post(base, "/api/session/view", {"kind": "inspect", "request": {"code": "EGY"}})
                expected_inputs += 1
                browser.wait_for("document.querySelector('#pe-body .pe-h') !== null", timeout=20,
                                 label="the country card")
            elif action == "layer":
                browser.wait_for("document.querySelector('#pe-map-layers button[data-layer]') !== null",
                                 timeout=20, label="the layer bar")
                browser.eval(JS_LAYER)
                post(base, "/api/session/view", {"kind": "layer", "request": {"layer": "jobs"}})
                expected_inputs += 1
                browser.wait_for("(document.querySelector('#pe-map-layers button[data-layer=\"jobs\"]')||{}).className.includes('pe-on')",
                                 timeout=20, label="the jobs layer to be drawn")
            elif action == "zoom":
                browser.eval(JS_ZOOM)
                post(base, "/api/session/view", {"kind": "zoom", "request": {"direction": "in"}})
                expected_inputs += 1
                time.sleep(0.4)

            # wait until the engine has answered every action this stage asked for
            deadline = time.time() + 60
            while time.time() < deadline:
                status = get(base, "/api/session")["summary"]
                if status["inputs"] >= expected_inputs:
                    break
                time.sleep(0.1)
            else:
                raise AssertionError("the server recorded %s inputs, the plan asked for %d"
                                     % (status["inputs"], expected_inputs))

            # the engine's own tick, read from the server: the page must be showing this one
            engine_tick = get(base, "/api/state").get("tick")
            browser.wait_for("PE_CAPTURE.drawn().tick === %d && PE_CAPTURE.drawn().paths > 0"
                             % int(engine_tick), timeout=40,
                             label="the page to draw tick %s" % engine_tick)
            browser.pump(0.6)
            time.sleep(0.5)
            clock = int(time.time() * 1000)
            stage_clocks[name] = clock
            drawn_now = browser.eval(JS_DRAWN)
            shot_name = "%02d-%s.png" % (len(stage_clocks), name)
            shot_path = os.path.join(directory, "shots", shot_name)
            browser.screenshot(shot_path)
            size = png_size(shot_path)
            if size != (args.width, args.height):
                raise AssertionError("the screenshot is %sx%s and the recorded screen is %sx%s"
                                     % (size + (args.width, args.height)))
            answer = post(base, "/api/session/stage", {
                "name": name,
                "drawn": drawn_now,
                "screenshot": {"path": os.path.join("shots", shot_name),
                               "sha256": record_mod.sha256_file(shot_path)},
                "clock_epoch_ms": clock,
                "expected_tick": engine_tick,
            })
            print("  stage %-18s tick %-4s match %s %s"
                  % (name, answer["tick"], answer["match"], answer["why"] or ""))
            previous_clock = clock

        browser.stop_screencast()
        browser.pump(0.5)

        # --- the recording, and the frames each stage covers ------------------
        frames.sort(key=lambda f: f["t_epoch_ms"])
        for i, frame in enumerate(frames, 1):
            frame["sha256"] = record_mod.sha256_file(frame["path"])
        ranges, last_clock = {}, None
        for name in stage_clocks:
            clock = stage_clocks[name]
            in_range = [i for i, f in enumerate(frames)
                        if (last_clock is None or f["t_epoch_ms"] >= last_clock) and f["t_epoch_ms"] <= clock]
            ranges[name] = [in_range[0], in_range[-1]] if in_range else [None, None]
            last_clock = clock

        recording_path = os.path.join(directory, "recording.webm")
        encoded = encode_recording(frames, recording_path)
        with open(os.path.join(directory, "frames.jsonl"), "w", encoding="utf-8") as handle:
            for i, frame in enumerate(frames, 1):
                handle.write(json.dumps({"i": i, "t_epoch_ms": frame["t_epoch_ms"],
                                         "sha256": frame["sha256"], "bytes": frame["bytes"]}) + "\n")
        recording = {
            "path": "recording.webm",
            "sha256": record_mod.sha256_file(recording_path) if os.path.exists(recording_path) else None,
            "bytes": os.path.getsize(recording_path) if os.path.exists(recording_path) else None,
            "frames": len(frames),
            "first_ms": frames[0]["t_epoch_ms"] if frames else None,
            "last_ms": frames[-1]["t_epoch_ms"] if frames else None,
            "encoder": (encoded or {}).get("encoder"),
            "frames_manifest": "frames.jsonl",
            "frames_manifest_sha256": record_mod.sha256_file(os.path.join(directory, "frames.jsonl")),
            "note": ("screencast frames from the browser, each held for the time it was on "
                     "screen; the raw frames are not kept, the manifest names each one's "
                     "timestamp and hash"),
            "why": (encoded or {}).get("error"),
        }
        post(base, "/api/session/visual", {"recording": recording, "frames": ranges})

        stopped = post(base, "/api/session/stop", {})
        engine = stopped["engine"]
        print("engine: ticks %s..%s, %d log rows, gaps %s"
              % (engine["start_tick"], engine["end_tick"], engine["log_rows"], engine["gaps"]))
        print("before %s" % engine["before"]["exact"])
        print("after  %s" % engine["after"]["exact"])

        # --- replay and review ------------------------------------------------
        replayed = replay_mod.replay(directory, root=ROOT)
        print("replay: %s - %s" % (replayed["verdict"], replayed["why"]))
        reviewed = review_mod.review(directory, root=ROOT)
        print("review: %s %s" % (reviewed["verdict"], reviewed["counts"]))
        for result in reviewed["results"]:
            print("  %2d %-6s %s" % (result["n"], result["state"], result["text"][:60]))
        print("record: %s" % os.path.join(directory, "session.json"))

        if not args.keep_frames:
            shutil.rmtree(frames_dir, ignore_errors=True)
        return 0
    finally:
        browser.close()
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    sys.exit(main())
