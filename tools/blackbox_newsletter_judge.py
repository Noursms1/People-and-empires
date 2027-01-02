"""Blackbox's judgement on one newsletter issue, applied by this script.

Blackbox's rules are imported, not retyped:

* `blackbox.provenance` decides, per number, whether it is `measured_this_run`,
  `carried_verified`, `unverified` or `stale`, and downgrades a carried number the
  moment a fact it needs (tree, commit, date, engine, config) is missing;
* `docs/CLAIMS-VIEW.md` section 3 decides, per claim, whether it is PROVEN or
  PARTIAL, and a PARTIAL claim has to name what is missing.

**This is not a run of Blackbox's code-analysis engine.** That engine reads a code
tree; a newsletter is data. What runs here is Blackbox's judgement - its
provenance module and its claim status rule - applied to a newsletter issue. The
judgement says so in its own body, so a reader cannot mistake the two.

    python3 tools/blackbox_newsletter_judge.py --blackbox-root /path/to/Blackbox \\
        --issue docs/pipeline/evidence/issue.json --out docs/pipeline/evidence/blackbox-judgment.json
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TESTS = {
    "pop_total": [
        "tests/test_newsletter_contract.py::TheFixedSnapshot::test_the_snapshot_and_the_issue_are_the_same_on_every_build",
        "tests/test_newsletter_contract.py::TheFixedSnapshot::test_every_number_carries_its_provenance"],
    "birth_rate": [
        "tests/test_newsletter_contract.py::TheFixedSnapshot::test_every_number_carries_its_provenance",
        "tests/test_newsletter_contract.py::TheRefusals::test_an_absent_reading_is_unknown_and_never_zero"],
    "death_rate": [
        "tests/test_newsletter_contract.py::TheFixedSnapshot::test_every_number_carries_its_provenance"],
    "natural_increase": [
        "tests/test_newsletter_contract.py::TheArithmetic::test_the_computed_number_keeps_its_unrounded_inputs_and_says_so",
        "tests/test_newsletter_contract.py::TheArithmetic::test_the_displayed_arithmetic_agrees_within_the_declared_rounding",
        "tests/test_newsletter_contract.py::TheRefusals::test_a_numeral_no_number_carries_is_refused"],
}

SUITE_PLACEHOLDER = {"ran": None, "passed": None, "failed": None, "commit": None, "at": None}


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def git(path, *args):
    try:
        return subprocess.run(["git", "-C", path, *args],
                              capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


def master_relation(root, commit, remote_master, checked_at):
    """Whether the judged commit is the current master, or how far behind it is.

    A pinned rules commit is only useful if a reader can tell whether the rules
    have moved since. So the relation is recorded in both directions, with the
    commit count between them and the rule files that changed in that range.
    """
    master = remote_master or git(root, "rev-parse", "origin/master") or None
    body = {"checked_at": checked_at, "remote_master_head": master, "judged_commit": commit,
            "judged_is_master": master == commit, "judged_is_ancestor_of_master": None,
            "master_is_ancestor_of_judged": None, "commits_between": None,
            "rules_files_changed_since_judged": None}
    if not master or not commit:
        return body
    body["judged_is_ancestor_of_master"] = subprocess.run(
        ["git", "-C", root, "merge-base", "--is-ancestor", commit, master]).returncode == 0
    body["master_is_ancestor_of_judged"] = \
        subprocess.run(["git", "-C", root, "merge-base", "--is-ancestor", master, commit]).returncode == 0
    count = git(root, "rev-list", "--count", "%s..%s" % (commit, master))
    body["commits_between"] = int(count) if count.isdigit() else None
    changed = git(root, "diff", "--name-only", commit, master, "--",
                  "docs/CLAIMS-VIEW.md", "blackbox/provenance.py", "blackbox/capability.py")
    body["rules_files_changed_since_judged"] = [line for line in changed.splitlines() if line.strip()]
    return body


def git_head(path):
    try:
        return subprocess.run(["git", "-C", path, "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip() or None
    except OSError:
        return None


def record_country(record, code):
    for row in record["countries"]:
        if row["code"] == code:
            return row
    return None


def provenance_for(number, issue, provenance, generated_at):
    config = {
        "values_version": (issue["issue"].get("values") or {}).get("version"),
        "values_sha256": (issue["issue"].get("values") or {}).get("sha256"),
        "seed": issue["issue"]["snapshot"].get("seed"),
        "world_file": issue["issue"]["snapshot"].get("snapshot_file"),
        "ticks_run": issue["issue"]["snapshot"].get("ticks_run"),
        "fields_csv_retrieved_on": None,
        "fields_csv_dataset_version": None,
    }
    if number["basis"] == "computed":
        return provenance.measure(subject=number["id"], source={
            "tree": "game@%s" % issue["issue"]["snapshot"]["engine_commit"],
            "commit": issue["issue"]["snapshot"]["engine_commit"],
            "engine_version": config["values_version"],
            "engine_commit": issue["issue"]["snapshot"]["engine_commit"],
            "measured_at": generated_at,
            "config": config,
            "digests": {"state_digest": issue["issue"]["snapshot"]["state_digest"]},
        })
    return provenance.carried(
        subject=number["id"],
        tree="data/fields.csv + world/dummy-world.json",
        commit=issue["issue"]["snapshot"]["engine_commit"],
        measured_at=None,       # fields.csv carries an empty retrieved_on for these rows
        engine_version=config["values_version"],
        engine_commit=issue["issue"]["snapshot"]["engine_commit"],
        config=config,
        digests={"state_digest": issue["issue"]["snapshot"]["state_digest"]},
        note="reading carried from %s" % number["source_id"],
    )


def recompute(number, numbers, record, code):
    if number["basis"] == "computed":
        exact = number.get("exact_inputs") or {}
        order = number.get("inputs") or []
        if not order or any(i not in exact for i in order):
            return False, "the computed number does not record its inputs"
        expected = exact[order[0]] - exact[order[1]]
        return abs(expected - number["value"]) < 1e-9, "%r - %r = %r" % (
            exact[order[0]], exact[order[1]], expected)
    row = record_country(record, code)
    raw = ((row or {}).get("fields") or {}).get(number["field"], {}).get("raw")
    return (raw is not None and abs(float(raw) - float(number["value"])) < 1e-9,
            "%s in the record = %r" % (number["field"], raw))


def judge_claim(claim, issue, numbers, provs, sources, record, suite):
    cited = [numbers[i] for i in claim["numbers"]]
    code = issue["event"]["where"]
    admitted = [n["source_id"] for n in cited
                if sources.get(n["source_id"], {}).get("arsenal_verdict") == "allowed"]
    not_admitted = sorted({n["source_id"] for n in cited
                           if sources.get(n["source_id"], {}).get("arsenal_verdict") != "allowed"}
                          - {"computed"})
    measurement = [recompute(n, numbers, record, code) for n in cited]
    reasons = sorted({r for n in cited for r in provs[n["id"]].get("reasons") or []})

    missing = []
    if any(not ok for ok, _ in measurement):
        missing.append("measurement does not recompute")
    if reasons:
        missing.append("provenance: " + ", ".join(reasons))
    if not_admitted:
        missing.append("source not admitted by Arsenal: " + ", ".join(not_admitted))
    if issue["data_status"] == "dummy":
        missing.append("data_status: dummy - no claim over dummy data is publishable")
    if not TESTS.get(cited[0]["field"]):
        missing.append("no test named for %s" % cited[0]["field"])

    return {
        "claim_id": claim["id"],
        "text_ar": claim["text_ar"],
        "numbers": claim["numbers"],
        "checks": {
            "source": {"admitted": admitted, "not_admitted": not_admitted,
                       "verdict": "holds" if not not_admitted else "fails"},
            "measurement": {"recomputed": [{"number": n["id"], "ok": ok, "detail": d}
                                           for n, (ok, d) in zip(cited, measurement)],
                            "verdict": "holds" if all(ok for ok, _ in measurement) else "fails"},
            "test": {"tests": [t for n in cited for t in TESTS.get(n["field"], [])],
                     "suite": suite, "verdict": "holds" if suite.get("failed") == 0 else "unknown"},
            "merge_readiness": {"verdict": "not ready" if missing else "ready",
                                "missing": missing},
        },
        "provenance_states": {n["id"]: provs[n["id"]]["state"] for n in cited},
        "status": "PROVEN" if not missing else ("PARTIAL" if cited else "UNVERIFIED"),
        "missing": missing,
        "publishable_in_issue": claim["publishable"],
    }


def judge(issue, record, register, provenance, blackbox_commit, suite, generated_at=None,
          blackbox_root=None, remote_master=None, master_checked_at=None):
    sources = {s["id"]: s for s in register["sources"]}
    numbers = {n["id"]: n for n in issue["numbers"]}
    provs = {}
    for number in issue["numbers"]:
        entry = provenance_for(number, issue, provenance, generated_at)
        provs[number["id"]] = {**entry, "validation": provenance.validate_entry(entry)}
    claims = [judge_claim(c, issue, numbers, provs, sources, record, suite) for c in issue["claims"]]
    return {
        "judged_at": "2027-01-02T17:15:00+02:00",
        "judged_by": "Blackbox's rules - blackbox.provenance and docs/CLAIMS-VIEW.md section 3 - "
                     "applied by tools/blackbox_newsletter_judge.py",
        "what_this_is_not": "not a run of Blackbox's code-analysis engine: that engine reads a code tree, "
                            "and a newsletter issue is data. The judgement is Blackbox's; the scanner is not.",
        "blackbox_commit": blackbox_commit,
        "blackbox_master": master_relation(blackbox_root, blackbox_commit, remote_master,
                                           master_checked_at) if blackbox_root else None,
        "issue": {
            "id": issue["issue"]["id"],
            "tick": issue["issue"]["tick"],
            "state_digest": issue["issue"]["snapshot"]["state_digest"],
            "engine_commit": issue["issue"]["snapshot"]["engine_commit"],
            "data_status": issue["data_status"],
        },
        "numbers": provs,
        "provenance_counts": {state: sum(1 for p in provs.values() if p["state"] == state)
                              for state in provenance.STATES},
        "claims": claims,
        "claim_status_counts": {s: sum(1 for c in claims if c["status"] == s)
                                for s in ("PROVEN", "PARTIAL", "UNVERIFIED")},
        "gaps_found_before_merge": sorted({m for c in claims for m in c["missing"]}),
        "what_a_retrieval_date_would_and_would_not_fix": (
            "Filling retrieved_on and dataset_version for the WDI rows would move those numbers from "
            "unverified to carried_verified. It would not make any claim PROVEN: the world is dummy, "
            "UN DESA is still not_decided, and merge readiness rests on both."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blackbox-root", default=os.environ.get("BLACKBOX_ROOT", "/workspace/blackbox"))
    parser.add_argument("--issue", default=os.path.join(ROOT, "docs", "pipeline", "evidence", "issue.json"))
    parser.add_argument("--record", default=os.path.join(ROOT, "world", "dummy-world.json"))
    parser.add_argument("--register", default=os.path.join(ROOT, "data", "pipeline", "source-register.json"))
    parser.add_argument("--suite-ran", type=int, default=None)
    parser.add_argument("--suite-passed", type=int, default=None)
    parser.add_argument("--suite-failed", type=int, default=None)
    parser.add_argument("--suite-commit", default=None)
    parser.add_argument("--suite-at", default=None)
    parser.add_argument("--remote-master", default=None,
                        help="the remote master head as the probe saw it; recorded beside the judged commit")
    parser.add_argument("--master-checked-at", default=None)
    parser.add_argument("--generated-at", default=None,
                        help="when the issue was generated; recorded as the measurement date of a computed number")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    sys.path.insert(0, args.blackbox_root)
    import blackbox.provenance as provenance

    suite = dict(SUITE_PLACEHOLDER)
    if args.suite_ran is not None:
        suite = {"ran": args.suite_ran, "passed": args.suite_passed, "failed": args.suite_failed,
                 "commit": args.suite_commit, "at": args.suite_at}
    body = judge(load(args.issue), load(args.record), load(args.register), provenance,
                 git_head(args.blackbox_root), suite, args.generated_at,
                 blackbox_root=args.blackbox_root, remote_master=args.remote_master,
                 master_checked_at=args.master_checked_at)
    text = json.dumps(body, ensure_ascii=False, indent=2, sort_keys=True)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        print("wrote %s" % args.out)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
