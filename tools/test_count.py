"""Run the suite and report its denominator: collected, passed, failed, skipped, errors, and the commit."""
import io, json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    loader = unittest.TestLoader()
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    sys.path.insert(0, ROOT)
    suite = loader.discover(os.path.join(ROOT, "tests"))
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    collected = result.testsRun
    failed, errored = len(result.failures), len(result.errors)
    skipped = len(result.skipped)
    commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    print(json.dumps({"commit": commit, "collected": collected,
                      "passed": collected - failed - errored - skipped,
                      "failed": failed, "errors": errored, "skipped": skipped,
                      "exit": 0 if result.wasSuccessful() else 1, "tree_clean": not dirty,
                      "modules": sorted(f for f in os.listdir(os.path.join(ROOT, "tests")) if f.endswith(".py"))},
                     ensure_ascii=False, indent=2))
    return 0 if result.wasSuccessful() else 1

if __name__ == "__main__":
    sys.exit(main())
