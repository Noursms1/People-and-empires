"""Every range the rulings were read out of, with its git command and its line count, read from git.

A range is printed with `git diff --numstat`, so the added and removed line counts come from git and not
from a sentence. The last range ends at HEAD, whatever HEAD is when this runs.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import BASE_COMMIT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANGES = [
    ("النطاق ٠: اللي قراه قبل أي تعديل", "b21ba2b", None),
    ("النطاق ١: الثمانية والتشديدين", "b21ba2b", "2730c72"),
    ("النطاق ٢: السبعة عوالم لما اتقررت", "2730c72", "1477f46"),
    ("النطاق ٣: من 1477f46 للالتزام الحالي (الـ%d صف، حجب المرحلة ١، الأقاليم، توزيع الفئات، معامل الأسرة)", "1477f46", "BASE"),
]
PATHS = ["docs/life-plan-design.md"]


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True).stdout


def inventory_rows(path):
    """The row count is read from the document, never written by hand in a label."""
    n = 0
    for line in open(path, encoding="utf-8"):
        if line.startswith("| ") and line.count("|") >= 7:
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) == 7 and not c[0].startswith("الثابت"):
                n += 1
    return n


def main():
    head = git("rev-parse", "HEAD").strip()
    rows = inventory_rows(os.path.join(ROOT, "docs", "life-plan-design.md"))
    out = []
    for label, a, b in RANGES:
        if "%d" in label:
            label = label % rows
        a_full = git("rev-parse", a).strip()
        b_full = BASE_COMMIT if b == "BASE" else (head if b is None else git("rev-parse", b).strip())
        if b is None:
            out.append({"label": label, "from": a_full, "to": None, "command": None,
                        "added": None, "removed": None, "files": []})
            continue
        cmd = "git diff %s %s -- %s" % (a_full, b_full, " ".join(PATHS))
        numstat = git("diff", "--numstat", a_full, b_full, "--", *PATHS).strip().splitlines()
        added = sum(int(l.split("\t")[0]) for l in numstat if l.split("\t")[0].isdigit())
        removed = sum(int(l.split("\t")[1]) for l in numstat if len(l.split("\t")) > 1 and l.split("\t")[1].isdigit())
        files = [{"path": l.split("\t")[2], "added": l.split("\t")[0], "removed": l.split("\t")[1]}
                 for l in numstat if len(l.split("\t")) > 2]
        out.append({"label": label, "from": a_full, "to": b_full, "command": cmd,
                    "added": added, "removed": removed, "files": files})
    # the page ranges: the page source is a separate surface and gets its own command
    page_from = git("rev-parse", "ed82b1b").strip()
    page_to = git("rev-parse", "2730c72").strip()
    page_cmd = "git diff %s %s -- page/src/App.tsx page/src/data.ts" % (page_from, page_to)
    pnum = git("diff", "--numstat", page_from, page_to, "--", "page/src/App.tsx", "page/src/data.ts").strip().splitlines()
    page = {"label": "نطاق الصفحة: البقع ٣ و٤ و٥", "from": page_from, "to": page_to, "command": page_cmd,
            "added": sum(int(l.split("\t")[0]) for l in pnum if l.split("\t")[0].isdigit()),
            "removed": sum(int(l.split("\t")[1]) for l in pnum if len(l.split("\t")) > 1 and l.split("\t")[1].isdigit()),
            "files": [{"path": l.split("\t")[2], "added": l.split("\t")[0], "removed": l.split("\t")[1]}
                      for l in pnum if len(l.split("\t")) > 2]}
    print(json.dumps({"head": head, "base_commit": BASE_COMMIT, "paths": PATHS, "ranges": out, "page_range": page}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
