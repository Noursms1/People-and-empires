"""Run the suite where it stands and report its denominator.

The tree is read BEFORE the suite runs, and the paths git rewrites by itself (`__pycache__`, `*.pyc`)
are left out of that reading: importing the suite rewrites those, so counting them would make "clean"
depend on the interpreter rather than on the tree, and the same commit would read clean on one machine
and dirty on the next.

The file records the commit, the cleanliness it saw before running, and the counts the runner reported.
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


def run(root=ROOT):
    # before the suite: the suite rewrites its own bytecode, and that is not the tree being dirty
    dirty = dirty_source_files(root)
    loader = unittest.TestLoader()
    sys.path.insert(0, os.path.join(root, "tests"))
    sys.path.insert(0, root)
    suite = loader.discover(os.path.join(root, "tests"))
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    collected = result.testsRun
    failed, errored, skipped = len(result.failures), len(result.errors), len(result.skipped)
    commit = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    return {"commit": commit, "tree_clean": not dirty, "dirty_files": dirty,
            "cleanliness_read": "before the suite ran", "ignored_paths": list(IGNORED_PATHS),
            "collected": collected, "passed": collected - failed - errored - skipped,
            "failed": failed, "errors": errored, "skipped": skipped,
            "exit": 0 if result.wasSuccessful() else 1,
            "modules": sorted(f for f in os.listdir(os.path.join(root, "tests")) if f.endswith(".py"))}


def main():
    report = run()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["exit"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
