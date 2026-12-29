"""A small world with seats, for the speech layer's tests.

The four countries are enough for every rule the layer has: one full seat, one full seat
that is human, one light seat, and one seat that is neither in the first full tier nor
human. The readings are the same shape tests/test_runner.py uses, so a change in the
importer shows up here too.
"""
import os
import sys
import tempfile
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import formulas, importer, seat as seat_mod, speech, store, tick, values, verifier, worlds as worlds_mod  # noqa: E402

CODES = ("AAA", "BBB", "CCC", "DDD")
PLAYER = "p-test-player"
# The subsurface entity: it is in the world and it has no seat, so it has no voice.
BURIED = "SUB"
SPEC = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))
RESOLVED = values.resolve()
FORMULAS = formulas.coefficients(RESOLVED["values"])


def readings():
    return {code: {"pop_total": (50e6 + i * 1e6, 2025),
                   "gdp_nominal": (5e11 + i * 1e10, 2025),
                   "food_supply_kcal": (2400.0 + i * 20, 2025),
                   "unemployment": (8.0 + i, 2025),
                   "tax_burden": (22.0 + i, 2025),
                   "institutions": (55.0 + i, 2025),
                   "freedoms_index": (60.0 + i, 2025),
                   "inflation_cpi": (5.0 + i, 2025),
                   "mil_spend_gdp": (2.5, 2025),
                   "gov_debt_gdp": (60.0 + i, 2025)}
            for i, code in enumerate(CODES)}


def record(full=("AAA", "BBB")):
    catalogue = [{"code": c, "name_ar": c, "name_en": c, "region": "test", "entity": "state"}
                 for c in CODES]
    catalogue.append({"code": BURIED, "name_ar": BURIED, "name_en": BURIED,
                      "region": "test", "entity": "subsurface"})
    countries = importer.import_world(catalogue, SPEC, readings(), 2025, FORMULAS)
    return {"world": {"dummy": True, "values": {"version": "v0.3", "sha256": "abc"}},
            "countries": countries}


def world(full=("AAA", "BBB")):
    return tick.build_world(record(full), set(full), FORMULAS)


def layer(full=("AAA", "BBB"), human_codes=("AAA",), path=None, keys=None,
          counterparts=None):
    """A store, its seats, their keys, and the verifier over them.

    Two worlds are wired: the surface world (id ``w1``) with the surface seats, and the
    buried entity's own world (``w1.SUB``) with the entity at its root.
    """
    rec = record(full)
    w = tick.build_world(rec, set(full), FORMULAS)
    limits = speech.resolve()["limits"]
    path = path or os.path.join(tempfile.mkdtemp(), "world.db")
    # The tier split is a world parameter: four countries with full_seats = 100 would all be
    # full, so the fixture says how many full seats its own world has.
    world_values = dict(RESOLVED["values"])
    world_values["world"] = dict(RESOLVED["values"]["world"], full_seats=len(full))
    worlds = worlds_mod.Worlds(rec, world_values, human_codes=human_codes, surface_id="w1")

    def wire(world_id):
        st = store.Store(path, world_id, "v0.3", "abc", seed=7)
        seats = worlds.seats[world_id]
        issued = dict(keys or {})
        for code in seats:
            issued.setdefault(code, seat_mod.issue_key(limits))
        st.add_player(PLAYER, "the test player")
        rows = {}
        for code, seat in seats.items():
            row = dict(seat.as_row(), key=issued[code])
            if seat.human:
                row["counterpart_id"] = (counterparts or {}).get(code) or seat_mod.issue_counterpart()
                st.add_counterpart(row["counterpart_id"], world_id, code, PLAYER)
            rows[code] = row
        st.add_seats(rows)
        dip = verifier.Diplomacy(st, w, worlds, limits, RESOLVED["values"], FORMULAS)
        return st, seats, issued, dip

    st, seats, issued, dip = wire("w1")
    child_store, child_seats, child_keys, child_dip = wire("w1.SUB")
    dip.peer_stores = {"w1.SUB": child_store}
    child_dip.peer_stores = {"w1": st}
    return SimpleNamespace(store=st, world=w, seats=seats, keys=issued, dip=dip, limits=limits,
                           formulas=FORMULAS, record=rec, path=path, worlds=worlds,
                           child_store=child_store, child_seats=child_seats,
                           child_keys=child_keys, child_dip=child_dip)


def clause(kind, resource, quantity, unit, start=1, end=6, condition="on_accept",
           evidence="engine_field", penalty="none", references=None):
    out = {"clause": kind, "resource": resource, "quantity": quantity, "unit": unit,
           "window": {"start_tick": start, "end_tick": end},
           "condition": condition, "evidence": evidence, "penalty": penalty}
    if references is not None:
        out["references"] = references
    return out


def non_aggression(start=1, end=6):
    return clause("non_aggression", "none", 0, "none", start, end)


def money(quantity=0.4, start=1, end=6):
    return clause("transfer", "money", quantity, "gdp_pct", start, end)


def transit(quantity=60, start=1, end=6):
    return clause("access", "transit_days", quantity, "days_per_year", start, end,
                  condition="on_tick")


def information(references, start=1, end=6):
    return clause("information", "intel", len(references), "references", start, end,
                  evidence="ledger_event", references=list(references))


def envelope(env, frm, to, act, terms, reply_to=None, topic="security", body="a message",
             claims=(), third_parties=(), store=None, filed_in=None, manifestation=None):
    """A signed envelope for the world's current tick, filed in the sender's world."""
    tick_no = int(env.world["world"].get("tick") or 0)
    from_world = filed_in or env.worlds.world_of(frm) or "w1"
    to_world = env.worlds.world_of(to) or from_world
    scope = "world" if from_world == to_world else "boundary"
    home = store or (env.store if from_world == "w1" else env.child_store)
    seq = home.ledger_count() + 1
    if manifestation is None:
        sender_world = env.worlds.worlds.get(from_world)
        manifestation = ("ghost" if sender_world is not None and sender_world.kind == "subsurface"
                         and from_world != to_world else "direct")
    counterpart = None
    if frm in (env.seats or {}):
        counterpart = next((r["counterpart_id"] for r in
                            (env.store if from_world == "w1" else env.child_store).seat_rows()
                            if r["code"] == frm and r["counterpart_id"]), None)
    out = {"world": from_world, "to_world": to_world, "scope": scope,
           "manifestation": manifestation, "from_counterpart": counterpart,
           "speech_id": speech.speech_id(from_world, tick_no, seq, env.limits),
           "tick": tick_no, "from": frm, "to": to, "act": act, "topic": topic,
           "reply_to": reply_to, "terms": list(terms), "claims": list(claims),
           "third_parties": list(third_parties), "body": body, "lang": "en"}
    keys = dict(env.keys)
    keys.update(env.child_keys)
    out["sig"] = speech.sign(out, keys.get(frm) or "not-a-seat-key")
    return out


def send(env, frm, to, act, terms, **kw):
    keys = dict(env.keys)
    keys.update(env.child_keys)
    raw = envelope(env, frm, to, act, terms, **kw)
    layer = env.dip if raw["world"] == "w1" else env.child_dip
    return layer.send(raw, keys.get(frm) or "not-a-seat-key")


def advance(env, to_tick):
    """Step the world to a tick, with the verifier's boundary wired in."""
    while int(env.world["world"].get("tick") or 0) < to_tick:
        number = int(env.world["world"].get("tick") or 0) + 1
        tick.step(env.world, number, lambda w, t: env.dip.boundary(t))
