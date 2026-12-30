"""Run the suite where it stands and report its denominator.

The tree is read BEFORE the suite runs, and the paths git rewrites by itself (`__pycache__`, `*.pyc`)
are left out of that reading: importing the suite rewrites those, so counting them would make "clean"
depend on the interpreter rather than on the tree, and the same commit would read clean on one machine
and dirty on the next.

The file records the commit, the cleanliness it saw before running, and the counts the runner reported.

`collected` is the runner's testsRun, and testsRun does not include a class whose `setUpClass` raised
`unittest.SkipTest`: that class contributes one skipped entry and zero collected tests, so a tree can
hold more tests than the environment runs. `gated` names those classes with the number of tests the
tree holds for each, and `tree_tests` adds them back, so a count reported from a machine without the
gate's dependency (a headless Chrome, a measured libm) cannot be read as the tree's own count.
"""
import io, json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IGNORED_PATHS = ("__pycache__", ".pyc")


def dirty_source_files(root=ROOT):
    """The dirty paths that say something about the tree: bytecode git rewrites on its own is not one."""
    raw = subprocess.run(["git", "-C", root, "status", "--porcelain"],
                         capture_output=True, text=True).stdout
    kept = []
    for line in raw.splitlines():
        path = line[3:].strip()
        if any(token in path for token in IGNORED_PATHS):
            continue
        kept.append(line.strip())
    return kept


def class_test_counts(suite):
    """How many tests the tree holds per class, whether or not this environment runs them."""
    counts = {}
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            for name, number in class_test_counts(test).items():
                counts[name] = counts.get(name, 0) + number
        else:
            name = type(test).__module__ + "." + type(test).__name__
            counts[name] = counts.get(name, 0) + 1
    return counts


def gated_classes(result, counts):
    """The classes whose setUpClass skipped, with the tests the tree holds for each."""
    gated = []
    for test, reason in result.skipped:
        identifier = test.id()
        if not identifier.startswith("setUpClass ("):
            continue
        name = identifier[len("setUpClass ("):].rstrip(")")
        gated.append({"class": name, "tests": counts.get(name, 0), "reason": reason})
    return gated


def run(root=ROOT):
    # before the suite: the suite rewrites its own bytecode, and that is not the tree being dirty
    dirty = dirty_source_files(root)
    loader = unittest.TestLoader()
    sys.path.insert(0, os.path.join(root, "tests"))
    sys.path.insert(0, root)
    suite = loader.discover(os.path.join(root, "tests"))
    # counted before the run: a suite empties itself as it runs, so counting after would report zero
    counts = class_test_counts(suite)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    collected = result.testsRun
    failed, errored, skipped = len(result.failures), len(result.errors), len(result.skipped)
    commit = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    gated = gated_classes(result, counts)
    return {"commit": commit, "tree_clean": not dirty, "dirty_files": dirty,
            "cleanliness_read": "before the suite ran", "ignored_paths": list(IGNORED_PATHS),
            "collected": collected, "passed": collected - failed - errored - skipped,
            "failed": failed, "errors": errored, "skipped": skipped,
            "gated": gated,
            "tree_tests": collected + sum(item["tests"] for item in gated),
            "exit": 0 if result.wasSuccessful() else 1,
            "modules": sorted(f for f in os.listdir(os.path.join(root, "tests")) if f.endswith(".py"))}


def main():
    report = run()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["exit"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
