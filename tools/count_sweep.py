"""Sweep the acceptance files for stale counts in current claims.

The sweep reads the files in the working tree, which is the only place the current claims live, so the
report names that tree: its commit and whether it was dirty when the files were read. The base commit is
printed beside it as the fixed baseline the artefacts are measured against, and it is not the tree that
was scanned. Printing one where the other belongs is how a provenance line starts lying.
"""
import glob, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import BASE_COMMIT
from test_count import dirty_source_files

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STALE = {
    "45 constants": r"45\s*(?:\*\*)?\s*(?:ثابت|صف)",
    "18 decided": r"الـ?\s*18\s*(?:المقررة|فوقها)",
    "27 undecided": r"الـ?\s*27\s*(?:غير المقررة|صف)",
    "21 entries": r"21\s*مدخل",
    "34 tests": r"34\s*اختبار",
    "38 undecided": r"38\s*(?:\*\*)?\s*غير\s+المقررة",
    "28 undecided": r"28\s*(?:\*\*)?\s*غير\s+المقررة",
}


def report(root=ROOT):
    files = sorted(glob.glob(os.path.join(root, "docs", "acceptance", "*.md")))
    tree_commit = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                                 capture_output=True, text=True).stdout.strip()
    dirty = dirty_source_files(root)
    hits, scanned = [], 0
    for path in files:
        in_fence = False
        for n, line in enumerate(open(path, encoding="utf-8"), 1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or line.lstrip().startswith(">"):
                continue
            scanned += 1
            for name, pat in STALE.items():
                if re.search(pat, line):
                    hits.append({"file": os.path.basename(path), "line": n, "stale": name, "text": line.strip()[:90]})
    return {"tree_commit": tree_commit, "tree_dirty": dirty,
            "base_commit": BASE_COMMIT,
            "files": [os.path.basename(f) for f in files],
            "excluded": ["01-doc-diff.patch", "fenced code blocks", "quoted before-blocks"],
            "lines_scanned": scanned, "stale_list": list(STALE), "hits": hits}


def main():
    rep = report()
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 1 if rep["hits"] else 0


if __name__ == "__main__":
    sys.exit(main())
