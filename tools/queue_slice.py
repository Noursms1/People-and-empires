"""The place request queue, driven from the command line.

    python3 tools/make_places.py                       # (re)generate world/dummy-places.json
    python3 tools/queue_slice.py build                 # measure, raise, and write the queue
    python3 tools/queue_slice.py report                # every count with its denominator
    python3 tools/queue_slice.py decide --request REQ:EGY-capital-0:housing --decision approve --note "..."
    python3 tools/queue_slice.py start --request ...   # ask the build condition; it refuses by name
    python3 tools/queue_slice.py advance --ticks 3     # a project moves one tick at a time
    python3 tools/queue_slice.py render                # write the page payload the map draws
    python3 tools/queue_slice.py demo                  # the fixture scenario, labelled as one

The queue is the engine's; the page only draws what `render` writes. The player's decisions are
recorded here, in the ledger, with their tick: nothing is decided in the browser.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import labels as label_mod, queue as queue_mod  # noqa: E402

STATE = os.path.join(ROOT, "slice", "queue", "state.json")
PAGE = os.path.join(ROOT, "slice", "queue", "page.json")
WORLD = os.path.join(ROOT, "world", "dummy-world.json")
PLACES = os.path.join(ROOT, "world", "dummy-places.json")
CONFIG = os.path.join(ROOT, "config", "slice", "queue.json")
SCENARIO = os.path.join(ROOT, "tests", "fixtures", "queue", "scenario.json")

TOP_REQUESTS = 100000


def labels():
    return {key.replace("queue.", ""): value for key, value in label_mod.LABELS.items()
            if key.startswith("queue.")}


def config():
    return queue_mod.load_json(CONFIG)


def load(path=STATE):
    state = queue_mod.load_json(path)
    world = queue_mod.load_json(WORLD)
    return queue_mod.Queue.from_dict(state, config(), labels(),
                                     {c["code"]: c for c in world["countries"]}, state.get("fixture"))


def save(q, path=STATE):
    q.derive_states()
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(q.state, handle, ensure_ascii=False)
        handle.write("\n")


def build(fixture=None, path=STATE):
    world = queue_mod.load_json(WORLD)
    places = queue_mod.load_json(PLACES)
    q = queue_mod.build_queue(world, places, config(), labels(), fixture=fixture)
    save(q, path)
    return q


def payload(q, selected_id=None, top=TOP_REQUESTS):
    summary = q.summary()
    state = q.state
    order = {"raised": 0, "deferred": 1, "approved": 2, "started": 3, "stopped": 4,
             "complete": 5, "rejected": 6}
    requests = sorted(state["requests"], key=lambda r: (order.get(r["state"], 9), r["country"], r["place_id"], r["need"]))
    trimmed = []
    for request in requests[:top]:
        trimmed.append({
            "id": request["id"], "place_id": request["place_id"], "country": request["country"],
            "country_name": request["country_name"], "need": request["need"],
            "quantity": request["quantity"], "unit": request["unit"], "state": request["state"],
            "missing": (request.get("gate") or {}).get("missing", []),
            "decision": request.get("decision"),
        })
    selected = None
    if selected_id:
        for request in state["requests"]:
            if request["id"] == selected_id:
                selected = request
                break
    if selected is None and requests:
        selected = requests[0]
    countries = {}
    for place in state["places"]:
        row = countries.setdefault(place["country"], {"country": place["country"],
                                                      "name": place["country_name"],
                                                      "places": 0, "states": {}})
        row["places"] += 1
        row["states"][place["state"]] = row["states"].get(place["state"], 0) + 1
    return {
        "world": state["world"],
        "tick": state["tick"],
        "structure": state["structure"],
        "counts": state["counts"],
        "summary": summary,
        "places": [{"id": p["id"], "x": p["x"], "y": p["y"], "kind": p["kind"],
                    "country": p["country"], "name": p["name"], "state": p["state"],
                    "needs": sum(1 for s in p["shortfalls"] if s["status"] == "known" and s["value"] > 0),
                    "unknown": sum(1 for s in p["shortfalls"] if s["status"] == "unknown")}
                   for p in state["places"]],
        "countries": sorted(countries.values(), key=lambda r: -r["places"]),
        "requests": trimmed,
        "request_total": len(state["requests"]),
        "ledger": state["ledger"],
        "labels": labels(),
        "constants": config()["constants"],
        "fixture": state.get("fixture"),
        "selected": selected,
        "top": top,
    }


def render(q, out=PAGE, selected_id=None):
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(payload(q, selected_id), handle, ensure_ascii=False)
        handle.write("\n")
    full = out.replace(".json", "-full.json")
    with open(full, "w", encoding="utf-8") as handle:
        json.dump([{key: value for key, value in request.items() if key != "history"}
                   for request in q.state["requests"]], handle, ensure_ascii=False)
        handle.write("\n")
    return out


def report(q):
    summary = q.summary()
    print("العالم        ", "DUMMY" if q.state["world"]["dummy"] else "—",
          "| بذرة", q.state["world"]["seed"], "| تكة", q.state["tick"])
    print("المواضع       ", summary["places"]["value"], "من", summary["places"]["denominator"],
          "(194 دولة سطحية × 9؛ والعالم", q.state["counts"]["surface_states"],
          "سطح +", q.state["counts"]["subsurface_entities"], "تحت السطح)")
    print("حالات المواضع ")
    for name in queue_mod.PLACE_STATES:
        row = summary["place_states"][name]
        print("   %-20s %5d من %d" % (name, row["value"], row["denominator"]))
    print("القياسات      ", summary["measurements"]["value"], "من", summary["measurements"]["denominator"],
          "| مقيس", summary["measurements"]["known"], "| مجهول", summary["measurements"]["unknown"],
          "| مافيش نقص", summary["measurements"]["none"])
    print("الطلبات       ", summary["requests"]["value"], "من", summary["requests"]["denominator"], "قياس")
    for name in queue_mod.REQUEST_STATES:
        row = summary["request_states"][name]
        if row["value"]:
            print("   %-20s %5d من %d" % (name, row["value"], row["denominator"]))
    print("القرارات      ", {k: v["value"] for k, v in summary["decisions"].items()})
    print("المرافق       ", summary["facilities"]["value"], "| شغالة", summary["facilities"]["operating"],
          "| متعطلة", summary["facilities"]["not_operating"])
    print("الثوابت       ")
    for name, row in summary["constants"].items():
        print("   %-18s %-12s %s" % (name, row["status"], row["register_row"] or "مفيش صف في الجرد"))


def main():
    parser = argparse.ArgumentParser(description="طابور الطلبات على مواضع العالم")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("build")
    sub.add_parser("report")
    render_cmd = sub.add_parser("render")
    render_cmd.add_argument("--select", default=None)

    decide = sub.add_parser("decide")
    decide.add_argument("--request", required=True)
    decide.add_argument("--decision", required=True, choices=sorted(queue_mod.DECISIONS))
    decide.add_argument("--note", default="")

    start = sub.add_parser("start")
    start.add_argument("--request", required=True)

    advance = sub.add_parser("advance")
    advance.add_argument("--ticks", type=int, default=1)

    stop = sub.add_parser("stop-operation")
    stop.add_argument("--place", required=True)
    stop.add_argument("--facility", required=True)
    stop.add_argument("--why", required=True)

    sub.add_parser("demo")

    args = parser.parse_args()

    if args.command == "build":
        q = build()
        report(q)
        render(q)
        return
    if args.command == "report":
        report(load())
        return
    if args.command == "render":
        q = load()
        print(render(q, selected_id=args.select))
        return
    if args.command == "decide":
        q = load()
        request = q.decide(q.request(args.request), args.decision, args.note)
        save(q)
        render(q, selected_id=request["id"])
        missing = (request.get("gate") or {}).get("missing", [])
        print(request["state"], request["id"], missing)
        return
    if args.command == "start":
        q = load()
        request = q.request(args.request)
        result = q.start(request)
        save(q)
        render(q, selected_id=request["id"])
        print("passed" if result["passed"] else "refused", result["message"])
        return
    if args.command == "advance":
        q = load()
        done = q.advance(args.ticks)
        save(q)
        render(q)
        print("tick", q.state["tick"], "| completed", len(done))
        return
    if args.command == "stop-operation":
        q = load()
        facility = q.stop_operation(args.place, args.facility, args.why)
        save(q)
        render(q)
        print("stopped", facility["id"], "|", facility["reason"])
        return
    if args.command == "demo":
        scenario = queue_mod.load_json(SCENARIO)
        state_path = os.path.join(ROOT, "slice", "queue", "state-demo.json")
        q = build(fixture=scenario, path=state_path)
        place_id = scenario["place"]
        place = q.places[place_id]
        approved = [r for r in q.requests_of(place_id) if r["state"] == "raised"]
        for request in approved:
            q.decide(request, "approve", "سيناريو اختبار: اعتماد عشان الماكينة تتفرج عليها")
        results = [q.start(request) for request in approved]
        print("gate", ["passed" if r["passed"] else r["message"] for r in results])
        save(q, state_path)
        render(q, out=os.path.join(ROOT, "slice", "queue", "page-demo-build.json"),
               selected_id=approved[0]["id"])
        print("demo build  slice/queue/page-demo-build.json")
        longest = max(int(r["project"]["total"]) for r in approved if r["project"])
        print("advance", q.advance(longest))
        save(q, state_path)
        render(q, out=os.path.join(ROOT, "slice", "queue", "page-demo-complete.json"),
               selected_id=approved[0]["id"])
        print("demo done   slice/queue/page-demo-complete.json | place state", place["state"])
        facility = place["facilities"][0]
        q.stop_operation(place_id, facility["id"], "الصيانة اتوقفت: ميزانية التشغيل اتشالت (سيناريو اختبار)")
        save(q, state_path)
        render(q, out=os.path.join(ROOT, "slice", "queue", "page-demo-broken.json"),
               selected_id=approved[0]["id"])
        print("demo broken slice/queue/page-demo-broken.json | place state", place["state"])
        report(q)
        return

if __name__ == "__main__":
    main()
