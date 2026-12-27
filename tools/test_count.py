"""Run the suite where it stands and report its denominator.

Run it only when the tree is clean, which is how make_acceptance calls it: before any artefact is written.
The file records the commit, whether the tree was clean at that moment, and the counts the runner reported.
"""
import io, json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run():
    loader = unittest.TestLoader()
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    sys.path.insert(0, ROOT)
    suite = loader.discover(os.path.join(ROOT, "tests"))
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    collected = result.testsRun
    failed, errored, skipped = len(result.failures), len(result.errors), len(result.skipped)
    commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    return {"commit": commit, "tree_clean": not dirty, "dirty_files": dirty.splitlines(),
            "collected": collected, "passed": collected - failed - errored - skipped,
            "failed": failed, "errors": errored, "skipped": skipped,
            "exit": 0 if result.wasSuccessful() else 1,
            "modules": sorted(f for f in os.listdir(os.path.join(ROOT, "tests")) if f.endswith(".py"))}


def main():
    report = run()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["exit"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
