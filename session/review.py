"""The review: criteria written before the run, each one marked with its own evidence.

The owner's rule is that a general impression is not a verdict. So the criteria live in a
file written before the session, each criterion names the check that decides it, and the
review marks every criterion pass, fail, or not evaluated, with the evidence it read.

A criterion that needs an eye is not passed by a machine. It stays `not_evaluated` until a
reviewer records a verdict against the evidence it names, and the record says who decided.
"""
from __future__ import annotations

import json
import os
from datetime import datetime

from . import record as record_mod


def _ok(state, evidence, why=""):
    return {"state": state, "evidence": evidence, "why": why}


# --- the checks -------------------------------------------------------------------
def identity_complete(data, ctx):
    identity = data.get("identity") or {}
    code = identity.get("code") or {}
    screen = identity.get("screen") or {}
    missing = [name for name, value in (
        ("git_head", code.get("git_head")),
        ("tree_state", None if code.get("tree_state") == "unknown" else code.get("tree_state")),
        ("code_tree_sha256", code.get("code_tree_sha256")),
        ("seed", identity.get("seed")),
        ("scenario_id", identity.get("scenario_id")),
        ("screen.width", screen.get("width")),
        ("screen.height", screen.get("height")),
        ("player", identity.get("player")),
    ) if value in (None, "")]
    evidence = {"git_head": code.get("git_head"), "tree_state": code.get("tree_state"),
                "code_tree_sha256": code.get("code_tree_sha256"), "seed": identity.get("seed"),
                "scenario_id": identity.get("scenario_id"),
                "screen": screen, "player": identity.get("player"),
                "missing": missing}
    if missing:
        return _ok("fail", evidence, "these parts of the identity are empty: %s" % ", ".join(missing))
    return _ok("pass", evidence, "every part of the identity is present")


def inputs_bound(data, ctx):
    inputs = data.get("inputs") or []
    problems = []
    for i, entry in enumerate(inputs, 1):
        if entry.get("seq") != i:
            problems.append("seq %s is at position %d" % (entry.get("seq"), i))
        if not entry.get("position"):
            problems.append("seq %s has no position" % entry.get("seq"))
        if entry.get("tick_before") is None or entry.get("tick_after") is None:
            problems.append("seq %s is not bound to a tick" % entry.get("seq"))
        if entry.get("kind") == "tick":
            n = int((entry.get("request") or {}).get("n") or 0)
            moved = (entry.get("tick_after") or 0) - (entry.get("tick_before") or 0)
            if moved not in (0, n):
                problems.append("seq %s asked for %d ticks and the tick moved by %d"
                                % (entry.get("seq"), n, moved))
    evidence = {"inputs": len(inputs),
                "engine_inputs": sum(1 for e in inputs if e.get("affects_engine")),
                "view_inputs": sum(1 for e in inputs if not e.get("affects_engine")),
                "first": inputs[0] if inputs else None,
                "last": inputs[-1] if inputs else None,
                "problems": problems}
    if not inputs:
        return _ok("fail", evidence, "the session recorded no input at all")
    if problems:
        return _ok("fail", evidence, "; ".join(problems[:5]))
    return _ok("pass", evidence, "every action carries its position and the ticks either side of it")


def every_tick_logged(data, ctx):
    engine = data.get("engine") or {}
    logged = {row["tick_no"] for row in engine.get("tick_log") or []}
    missing = []
    for entry in data.get("inputs") or []:
        if not entry.get("affects_engine") or entry.get("kind") != "tick":
            continue
        for tick_no in range((entry.get("tick_before") or 0) + 1, (entry.get("tick_after") or 0) + 1):
            if tick_no not in logged:
                missing.append({"seq": entry.get("seq"), "tick": tick_no})
    evidence = {"start_tick": engine.get("start_tick"), "end_tick": engine.get("end_tick"),
                "log_rows": len(logged), "gaps": engine.get("gaps"), "missing": missing}
    if engine.get("gaps"):
        return _ok("fail", evidence, "the log has gaps at %s" % (engine.get("gaps")[:10],))
    if missing:
        return _ok("fail", evidence, "a tick was played and left no row in the log: %s" % (missing[:5],))
    return _ok("pass", evidence, "every tick the session played has a row in the engine's log")


def stages_screenshots(data, ctx):
    stages = (data.get("visual") or {}).get("stages") or []
    by_name = {s.get("name"): s for s in stages}
    problems, seen = [], []
    for name in ctx["required_stages"]:
        stage = by_name.get(name)
        if not stage:
            problems.append("no stage named %s" % name)
            continue
        seen.append(name)
        shot = stage.get("screenshot") or {}
        if not shot or shot.get("missing") or not shot.get("sha256"):
            problems.append("%s has no screenshot on disk" % name)
        elif shot.get("why"):
            problems.append("%s: %s" % (name, shot["why"]))
        if stage.get("tick") is None:
            problems.append("%s is not bound to a tick" % name)
    evidence = {"required": list(ctx["required_stages"]), "present": seen,
                "screenshots": [{"name": s.get("name"), "tick": s.get("tick"),
                                 "sha256": (s.get("screenshot") or {}).get("sha256"),
                                 "bytes": (s.get("screenshot") or {}).get("bytes")} for s in stages],
                "problems": problems}
    if problems:
        return _ok("fail", evidence, "; ".join(problems[:6]))
    return _ok("pass", evidence, "every required stage has a screenshot, hashed and bound to its tick")


def recording_bound(data, ctx):
    visual = data.get("visual") or {}
    rec = visual.get("recording") or {}
    directory = ctx["directory"]
    problems = []
    if not rec:
        return _ok("fail", {"recording": None}, "the session carries no recording")
    path = rec.get("path")
    full = os.path.join(directory, path) if path else None
    if not full or not os.path.exists(full):
        problems.append("the recording file is not on disk: %s" % path)
    elif record_mod.sha256_file(full) != rec.get("sha256"):
        problems.append("the recording does not hash to what the record says")
    if not rec.get("frames"):
        problems.append("the recording carries no frames")
    unbound = [s.get("name") for s in visual.get("stages") or []
               if not s.get("frames") or s["frames"][1] is None or s["frames"][0] is None]
    if unbound:
        problems.append("stages with no frame range: %s" % ", ".join(unbound))
    evidence = {"recording": {k: rec.get(k) for k in ("path", "sha256", "bytes", "frames",
                                                      "first_ms", "last_ms", "encoder")},
                "stages_with_frames": len((visual.get("stages") or [])) - len(unbound),
                "problems": problems}
    if problems:
        return _ok("fail", evidence, "; ".join(problems))
    return _ok("pass", evidence, "the recording is on disk, hashed, and every stage names the frames it covers")


def engine_log_matches_snapshots(data, ctx):
    engine = data.get("engine") or {}
    chain = engine.get("chain") or {}
    rows = chain.get("rows") or []
    bad = [r for r in rows if not r.get("agree")]
    evidence = {"rows": len(rows), "log_rows": len(engine.get("tick_log") or []),
                "mismatched": bad[:5], "ok": chain.get("ok")}
    if not rows:
        return _ok("fail", evidence, "no tick row could be compared with its snapshot")
    if len(rows) != len(engine.get("tick_log") or []):
        return _ok("fail", evidence, "the log has rows with no snapshot beside them")
    if bad:
        return _ok("fail", evidence, "%d rows disagree with their own snapshot" % len(bad))
    return _ok("pass", evidence, "every logged tick's hash is the hash of its own snapshot")


def fingerprints_before_and_after(data, ctx):
    engine = data.get("engine") or {}
    directory = ctx["directory"]
    problems, evidence = [], {}
    for side in ("before", "after"):
        block = engine.get(side) or {}
        snap = block.get("snapshot") or {}
        evidence[side] = {"tick": block.get("tick"), "exact": block.get("exact"),
                          "canonical": block.get("canonical"), "snapshot": snap.get("path")}
        if not block.get("exact") or not block.get("canonical"):
            problems.append("%s has no fingerprint" % side)
        if not snap.get("path"):
            problems.append("%s has no snapshot" % side)
            continue
        full = os.path.join(directory, snap["path"])
        if not os.path.exists(full):
            problems.append("%s snapshot is not on disk" % side)
        elif record_mod.sha256_file(full) != snap.get("sha256"):
            problems.append("%s snapshot does not hash to what the record says" % side)
    if problems:
        return _ok("fail", evidence, "; ".join(problems))
    return _ok("pass", evidence, "both fingerprints, in both forms, with their snapshots hashed on disk")


def page_drew_engine_state(data, ctx):
    stages = (data.get("visual") or {}).get("stages") or []
    bad = [{"name": s.get("name"), "tick": s.get("tick"), "why": s.get("why")}
           for s in stages if not s.get("match")]
    evidence = {"stages": len(stages), "matching": len(stages) - len(bad),
                "differing": bad[:6],
                "per_stage": [{"name": s.get("name"), "tick": s.get("tick"),
                               "drawn": s.get("drawn"), "served": s.get("served"),
                               "match": s.get("match")} for s in stages]}
    if not stages:
        return _ok("fail", evidence, "the session recorded no stage, so the page was never checked")
    if bad:
        return _ok("fail", evidence,
                   "the page drew something the engine did not state: %s"
                   % "; ".join("%s (%s)" % (b["name"], b["why"]) for b in bad[:3]))
    return _ok("pass", evidence,
               "at every stage the map drew exactly the countries the payload carried, at its tick")


def boundary_declared(data, ctx):
    boundary = data.get("boundary")
    pack = os.path.join(ctx["root"], "docs", "acceptance", "PE-ACCEPT-1.md")
    in_pack = False
    if os.path.exists(pack):
        with open(pack, "r", encoding="utf-8") as handle:
            in_pack = bool(boundary) and boundary.split(".")[0][:40] in handle.read()
    evidence = {"boundary": boundary, "same_as_pack_constant": boundary == record_mod.BOUNDARY,
                "written_in_the_pack": in_pack, "pack": os.path.relpath(pack, ctx["root"])}
    if not boundary:
        return _ok("fail", evidence, "the record carries no boundary")
    if boundary != record_mod.BOUNDARY:
        return _ok("fail", evidence, "the boundary in the record is not the boundary the pack defines")
    if not in_pack:
        return _ok("fail", evidence, "the pack does not carry the boundary in its own text")
    return _ok("pass", evidence, "the boundary is written into the record and into the pack")


def replay_same_fingerprint(data, ctx):
    replay = data.get("replay") or {}
    verdict = replay.get("verdict")
    evidence = {"verdict": verdict, "why": replay.get("why"),
                "compared": replay.get("compared"),
                "exact_all_match": replay.get("exact_all_match"),
                "canonical_all_match": replay.get("canonical_all_match"),
                "seed": replay.get("seed"),
                "code_same": (replay.get("environment") or {}).get("code_same")}
    if verdict in ("same", "same_on_a_moved_code"):
        return _ok("pass", evidence, replay.get("why") or "the fingerprints matched")
    if verdict in ("scenario_moved", "no_checkpoints"):
        return _ok("not_evaluated", evidence, replay.get("why") or "the replay could not compare")
    return _ok("fail", evidence, replay.get("why") or "the replay did not reproduce the fingerprints")


def review_complete(data, ctx):
    results = ctx["results"]
    states = {r["n"]: r["state"] for r in results}
    criteria = ctx["criteria"]["criteria"]
    missing = [c["n"] for c in criteria if states.get(c["n"]) not in ("pass", "fail", "not_evaluated")]
    not_evaluated = [c["n"] for c in criteria if states.get(c["n"]) == "not_evaluated"]
    evidence = {"criteria": len(criteria), "marked": len(states),
                "not_evaluated": not_evaluated, "unmarked": missing,
                "criteria_written_at": ctx["criteria"].get("written_at"),
                "session_started_at": ((data.get("identity") or {}).get("started_at") or {}).get("utc"),
                "criteria_precede_session": ctx["criteria_precede_session"]}
    if missing:
        return _ok("fail", evidence, "criteria with no verdict: %s" % missing)
    if not ctx["criteria_precede_session"]:
        return _ok("fail", evidence,
                   "the criteria file was not written before the session started, so it is not "
                   "a criterion set for this run")
    return _ok("pass", evidence,
               "every criterion has a verdict; %d are still waiting for a reviewer's eye" % len(not_evaluated))


CHECKS = {
    "identity_complete": identity_complete,
    "inputs_bound": inputs_bound,
    "every_tick_logged": every_tick_logged,
    "stages_screenshots": stages_screenshots,
    "recording_bound": recording_bound,
    "engine_log_matches_snapshots": engine_log_matches_snapshots,
    "fingerprints_before_and_after": fingerprints_before_and_after,
    "page_drew_engine_state": page_drew_engine_state,
    "boundary_declared": boundary_declared,
    "replay_same_fingerprint": replay_same_fingerprint,
    "review_complete": review_complete,
}


def review(directory, root=None, criteria_path=None, verdicts=None, write=True):
    """Mark every criterion, with its own evidence, and write the review into the session."""
    directory = os.path.abspath(directory)
    with open(os.path.join(directory, "session.json"), "r", encoding="utf-8") as handle:
        data = json.load(handle)
    root = os.path.abspath(root or data.get("repo_root") or ".")
    criteria_path = criteria_path or os.path.join(root, "docs", "acceptance", "criteria",
                                                 "pe-accept-1.json")
    with open(criteria_path, "r", encoding="utf-8") as handle:
        criteria = json.load(handle)

    started = ((data.get("identity") or {}).get("started_at") or {}).get("utc")
    written_at = criteria.get("written_at")
    try:
        precedes = bool(written_at and started
                        and datetime.fromisoformat(written_at) < datetime.fromisoformat(started))
    except (TypeError, ValueError):
        precedes = False

    ctx = {"root": root, "directory": directory, "criteria": criteria,
           "required_stages": criteria.get("required_stages") or [],
           "criteria_precede_session": precedes, "results": []}

    results = []
    for criterion in criteria["criteria"]:
        n = criterion["n"]
        check_name = criterion.get("check")
        if check_name:
            verdict = CHECKS[check_name](data, ctx)
            state, evidence, why = verdict["state"], verdict["evidence"], verdict["why"]
            source = "check:%s" % check_name
        else:
            state, evidence, why = "not_evaluated", {"evidence": criterion.get("evidence")}, (
                "needs a reviewer's eye against %s" % criterion.get("evidence"))
            source = "reviewer"
        given = (verdicts or {}).get(str(n)) or (verdicts or {}).get(n)
        if given and not check_name:
            state = given.get("state")
            why = given.get("note") or why
            evidence = dict(evidence, reviewer_note=given.get("note"))
            source = "reviewer"
        results.append({"n": n, "part": criterion.get("part"), "text": criterion.get("text"),
                        "state": state, "source": source, "why": why, "evidence": evidence})
        ctx["results"] = results

    # review_complete reads the results, so it runs last over the whole list
    last = next((r for r in results if (r["source"] or "").endswith("review_complete")), None)
    if last:
        verdict = review_complete(data, ctx)
        last.update({"state": verdict["state"], "why": verdict["why"],
                     "evidence": verdict["evidence"]})

    states = [r["state"] for r in results]
    if "fail" in states:
        verdict = "rejected"
    elif "not_evaluated" in states:
        verdict = "incomplete"
    else:
        verdict = "accepted"
    report = {
        "reviewed_at": record_mod.now(),
        "criteria_file": os.path.relpath(criteria_path, root),
        "criteria_sha256": record_mod.sha256_file(criteria_path),
        "criteria_written_at": written_at,
        "criteria_precede_session": precedes,
        "boundary": data.get("boundary"),
        "results": results,
        "counts": {s: states.count(s) for s in ("pass", "fail", "not_evaluated")},
        "verdict": verdict,
        "verdict_rule": ("rejected if any criterion fails; incomplete while a criterion is still "
                         "waiting for evidence or a reviewer; accepted only when every criterion "
                         "passes"),
    }
    if write:
        with open(os.path.join(directory, "review.json"), "w", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=1)
        data["review"] = report
        with open(os.path.join(directory, "session.json"), "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=1)
        report["file"] = os.path.join(directory, "review.json")
    return report
