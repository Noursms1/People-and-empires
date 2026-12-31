"""Replaying a session: the same seed and the same inputs, then the fingerprints compared.

The rule is the owner's: if the same seed and the same inputs do not produce the same
fingerprint, the recording describes a session that happened but does not prove the engine
is reproducible. So this does not describe the session back to itself. It builds a fresh
world, feeds the recorded inputs in the recorded order, and compares both of the engine's
digests at every checkpoint the session recorded.

Three things are not the same as a mismatch, and each is reported in its own words:

  code moved      the files that decide a run no longer hash to what the record names, so a
                  difference would say nothing about the session;
  scenario moved  the world record or the values no longer hash to what the record names, so
                  the world being replayed is not the world that was played;
  no checkpoints  the session recorded no state to compare against.

A mismatch is reported only when none of those is true.
"""
from __future__ import annotations

import json
import os
import tempfile

from engine import runner as runner_mod, store as store_mod, tick, values as value_mod

from . import record as record_mod, world as session_world


def _digests(state):
    return {"tick": (state.get("world") or {}).get("tick"),
            "exact": store_mod.state_digest(state),
            "canonical": store_mod.canonical_state_digest(state)}


def _compare(session_digests, replay_digests):
    if not session_digests or not replay_digests:
        return {"exact_match": None, "canonical_match": None}
    return {"exact_match": session_digests.get("exact") == replay_digests.get("exact"),
            "canonical_match": session_digests.get("canonical") == replay_digests.get("canonical")}


def replay(directory, root=None, write=True):
    """Rebuild the session from its own identity and inputs, and compare the fingerprints."""
    directory = os.path.abspath(directory)
    with open(os.path.join(directory, "session.json"), "r", encoding="utf-8") as handle:
        data = json.load(handle)
    root = os.path.abspath(root or data.get("repo_root") or ".")
    identity = data["identity"]
    scenario = identity["scenario"]
    player = identity.get("player")

    # --- is this the same code, the same world, the same values? --------------
    code_now = record_mod.code_identity(root)
    code_same = code_now["code_tree_sha256"] == (identity["code"] or {}).get("code_tree_sha256")
    world_path = os.path.join(root, scenario["world_file"])
    scenario_now = record_mod.scenario_identity(root, world_path, player)
    values_now = value_mod.resolve()
    values_same = (scenario_now["values_version"] == scenario["values_version"]
                   and scenario_now["values_sha256"] == scenario["values_sha256"]
                   and values_now.get("sha256") == scenario["values_sha256"])
    world_same = scenario_now["world_sha256"] == scenario["world_sha256"]
    scenario_same = bool(world_same and values_same)

    environment = {
        "code_tree_sha256_recorded": (identity["code"] or {}).get("code_tree_sha256"),
        "code_tree_sha256_now": code_now["code_tree_sha256"],
        "code_same": bool(code_same),
        "git_head_recorded": (identity["code"] or {}).get("git_head"),
        "git_head_now": code_now["git_head"],
        "world_sha256_recorded": scenario["world_sha256"],
        "world_sha256_now": scenario_now["world_sha256"],
        "world_same": bool(world_same),
        "values_version_recorded": scenario["values_version"],
        "values_sha256_recorded": scenario["values_sha256"],
        "values_sha256_now": scenario_now["values_sha256"],
        "values_same": bool(values_same),
        "scenario_same": scenario_same,
        "seed": identity.get("seed"),
        "why_code_differs": None if code_same else (
            "the files that decide a run hash differently now, so a difference would not be "
            "a finding about the session"),
        "why_scenario_differs": None if scenario_same else (
            "the world record or the values hash differently now, so this is not the world "
            "that was played"),
    }

    result = {
        "replayed_at": record_mod.now(),
        "directory": directory,
        "seed": identity.get("seed"),
        "scenario_id": identity.get("scenario_id"),
        "environment": environment,
        "inputs_fed": 0,
        "inputs_skipped": [],
        "checkpoints": [],
        "verdict": None,
        "why": None,
    }

    if not scenario_same:
        result["verdict"] = "scenario_moved"
        result["why"] = environment["why_scenario_differs"]
        return _finish(result, directory, write)

    # --- build the same world and feed the same inputs -----------------------
    with open(world_path, "r", encoding="utf-8") as handle:
        world_record = json.load(handle)
    values = values_now
    temp_dir = tempfile.mkdtemp(prefix="pe-replay-")
    db_path = os.path.join(temp_dir, "replay.db")

    opened = []

    def fresh():
        """A new game, the way the server starts one: a rebuilt world and an empty store."""
        while opened:
            opened.pop().close()
        world, formulas = session_world.build(world_record, values, seed=identity.get("seed"))
        if os.path.exists(db_path):
            os.remove(db_path)
        store = store_mod.Store(db_path, "replay", scenario["values_version"],
                                scenario["values_sha256"], seed=identity.get("seed") or 0)
        opened.append(store)
        return world, formulas, store, runner_mod.Runner(store, world)

    world, formulas, store, runner = fresh()
    start_digests = _digests(tick.state(world))
    result["checkpoints"].append({
        "at": "start", "input_seq": 0, "kind": "build",
        "session": {k: (data["engine"] or {}).get("before", {}).get(k) for k in ("tick", "exact", "canonical")},
        "replay": start_digests,
        **_compare({k: (data["engine"] or {}).get("before", {}).get(k) for k in ("exact", "canonical")},
                   start_digests),
    })

    # Acceptance order, not the order the requests happened to arrive: the engine numbered
    # the commands, and that number is what a replay follows.
    def order(entry):
        return (entry.get("accept_seq") if entry.get("accept_seq") is not None else entry["seq"],
                entry["seq"])

    for entry in sorted(data["inputs"], key=order):
        if not entry.get("affects_engine"):
            result["inputs_skipped"].append({"seq": entry["seq"], "kind": entry["kind"],
                                             "why": "a view action: it changes no engine state"})
            continue
        kind = entry["kind"]
        request = entry.get("request") or {}
        if kind == "new":
            world, formulas, store, runner = fresh()
        elif kind == "tick":
            runner.run(int(request.get("n") or 1))
        elif kind == "policy":
            session_world.apply_policy(world, request.get("code") or player, request.get("policy") or {})
        else:
            result["inputs_skipped"].append({"seq": entry["seq"], "kind": kind,
                                             "why": "this replay does not know how to feed that input"})
            continue
        result["inputs_fed"] += 1
        replay_digests = _digests(tick.state(world))
        session_digests = entry.get("state") or {}
        result["checkpoints"].append({
            "at": "after-input", "input_seq": entry["seq"], "kind": kind,
            "tick_before": entry.get("tick_before"), "tick_after": entry.get("tick_after"),
            "session": session_digests, "replay": replay_digests,
            **_compare(session_digests, replay_digests),
        })

    final = _digests(tick.state(world))
    after = (data["engine"] or {}).get("after") or {}
    result["checkpoints"].append({
        "at": "end", "input_seq": None, "kind": "final",
        "session": {k: after.get(k) for k in ("tick", "exact", "canonical")},
        "replay": final,
        **_compare({k: after.get(k) for k in ("exact", "canonical")}, final),
    })
    while opened:
        opened.pop().close()

    compared = [c for c in result["checkpoints"] if c["exact_match"] is not None]
    result["compared"] = len(compared)
    result["exact_all_match"] = all(c["exact_match"] for c in compared) if compared else None
    result["canonical_all_match"] = all(c["canonical_match"] for c in compared) if compared else None
    if not compared:
        result["verdict"] = "no_checkpoints"
        result["why"] = "the session recorded no state at a checkpoint, so there is nothing to compare"
    elif result["exact_all_match"]:
        result["verdict"] = "same"
        result["why"] = ("the same seed and the same inputs produced the same fingerprint at "
                         "every checkpoint (%d of %d)" % (len(compared), len(compared)))
    else:
        result["verdict"] = "different"
        bad = [c for c in compared if not c["exact_match"]]
        result["why"] = ("%d of %d checkpoints came out different; the first is %s"
                         % (len(bad), len(compared), bad[0].get("at")))
        if code_same is False:
            result["why"] += (" - and the code moved since the session, so read this together "
                              "with environment.code_same: false")
    if result["verdict"] == "same" and not code_same:
        result["verdict"] = "same_on_a_moved_code"
        result["why"] = ("every checkpoint matched, but the files that decide a run hash "
                         "differently now: the fingerprints agree here, and the record's code "
                         "hash is the one the session ran")
    return _finish(result, directory, write)


def _finish(result, directory, write):
    if write:
        path = os.path.join(directory, "replay.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=1)
        result["file"] = path
        session_path = os.path.join(directory, "session.json")
        if os.path.exists(session_path):
            with open(session_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            data["replay"] = result
            with open(session_path, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=1)
    return result
