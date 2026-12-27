"""Sweep the acceptance files for stale counts in current claims."""
import glob, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import BASE_COMMIT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STALE = {
    "45 constants": r"45\s*(?:\*\*)?\s*(?:ثابت|صف)",
    "18 decided": r"الـ?\s*18\s*(?:المقررة|فوقها)",
    "27 undecided": r"الـ?\s*27\s*(?:غير المقررة|صف)",
    "21 entries": r"21\s*مدخل",
    "34 tests": r"34\s*اختبار",
}

def main():
    files = sorted(glob.glob(os.path.join(ROOT, "docs", "acceptance", "*.md")))
    commit = BASE_COMMIT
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
    report = {"commit": commit, "files": [os.path.basename(f) for f in files],
              "excluded": ["01-doc-diff.patch", "fenced code blocks", "quoted before-blocks"],
              "lines_scanned": scanned, "stale_list": list(STALE), "hits": hits}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if hits else 0

if __name__ == "__main__":
    sys.exit(main())
