"""The third intentional failing case, runnable: a game constant changed with no inventory row.

    python3 proposals/impact_closure/run_cases.py            one case, one verdict, exit 1 today
    python3 proposals/impact_closure/run_cases.py --json     the same verdict as JSON

It lives in `proposals/` because this repository keeps an unproven test out of the counted
suite (`tests/` has a denominator in `docs/acceptance/08-tests.md`, and a fixture waiting on
a check that does not exist is not a test of anything yet). The precondition it rests on -
that the inventory has a row for every constant today - is in
`tests/test_impact_closure_fixture_data.py`, which runs in the suite and passes.

`FAILS BY THE NAMED REASON` is the acceptance criterion. This case does not pass by failing:
it passes when the check answers `constant_without_inventory_row` and names
`satisfaction.weight_food`. `check_absent`, `check_unreadable` and `fixture_stale` are
failures of their own and are reported as themselves, so a red run cannot be read as a
caught case.

Today no check exists, so the verdict is `check_absent` and the exit is 1: a change to a
design constant can leave the inventory with no row for it and nothing in the tree notices.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CASE = os.path.join(HERE, "case_3_constant_without_inventory_row")
CHECK = "tools/constant_inventory.py"


def case():
    out = {}
    for key in ("change", "expected"):
        with open(os.path.join(CASE, key + ".json"), encoding="utf-8") as handle:
            out[key] = json.load(handle)
    return out


def copy_tree(destination):
    shutil.copytree(ROOT, destination,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".pytest_cache"))
    return destination


def apply(tree, edit):
    """Apply one anchored edit, and refuse a case whose anchor has moved.

    A fixture that edits by line number rots the first time the file grows above it, and
    rots silently. The anchor has to occur exactly once; when it does not, the failure is
    `fixture_stale` and not whatever the check would have said about a tree nobody meant.
    """
    path = os.path.join(tree, edit["file"])
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    found = text.count(edit["find"])
    if found != 1:
        raise AssertionError("fixture_stale: the anchor %r occurs %d times in %s, not once"
                             % (edit["find"].strip().splitlines()[0][:70], found, edit["file"]))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text.replace(edit["find"], edit["replace"]))


def drop_row(tree, edit):
    path = os.path.join(tree, edit["inventory_file"])
    with open(path, encoding="utf-8") as handle:
        lines = handle.readlines()
    kept = [line for line in lines if edit["drop_row_containing"] not in line]
    if len(kept) != len(lines) - 1:
        raise AssertionError("fixture_stale: the inventory row %r was found %d times, not once"
                             % (edit["drop_row_containing"], len(lines) - len(kept)))
    with open(path, "w", encoding="utf-8") as handle:
        handle.writelines(kept)


def run(tree):
    script = os.path.join(tree, CHECK)
    if not os.path.exists(script):
        return {"code": "check_absent", "detail": "%s is not in the tree" % CHECK}
    proc = subprocess.run([sys.executable, script, "--check", "--tree", tree, "--json"],
                          cwd=tree, capture_output=True, text=True, timeout=600)
    text = (proc.stdout or "").strip()
    try:
        verdict = json.loads(text)
    except ValueError:
        return {"code": "check_unreadable",
                "detail": "%s exited %d; stdout %r; stderr %r"
                          % (CHECK, proc.returncode, text[:400], (proc.stderr or "").strip()[:400])}
    verdict["exit"] = proc.returncode
    return verdict


def main(argv):
    want_json = "--json" in argv
    data = case()
    expected = data["expected"]
    work = tempfile.mkdtemp(prefix="impact-closure-")
    try:
        tree = copy_tree(os.path.join(work, "tree"))
        apply(tree, data["change"])
        drop_row(tree, data["change"])
        verdict = run(tree)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    ok = verdict.get("code") == expected["code"] and expected["constant"] in json.dumps(verdict)
    report = {
        "case": expected["case"],
        "expected": {"code": expected["code"], "constant": expected["constant"]},
        "verdict": verdict,
        "ok": ok,
        "read": ("the case is caught" if ok else
                 "NOT caught: %s" % (expected["needs"] if verdict.get("code") == "check_absent"
                                     else "the check answered %s, not %s"
                                          % (verdict.get("code"), expected["code"]))),
    }
    if want_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("case:     %s" % report["case"])
        print("expected: %s naming %s" % (expected["code"], expected["constant"]))
        print("verdict:  %s%s" % (verdict.get("code"),
                                  " (%s)" % verdict["detail"] if verdict.get("detail") else ""))
        print("read:     %s" % report["read"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
