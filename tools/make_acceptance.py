"""Build the acceptance artefacts 02 (inventory) and 03 (number check) from the document.

Both are generated, never typed: 02 is the document's own inventory table plus its
counts, 03 is the number_check report. Running this after any document edit keeps the
artefacts and the document from drifting apart.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")
OUT = os.path.join(ROOT, "docs", "acceptance")


def inventory(text):
    rows = [l for l in text.splitlines() if l.startswith("| ") and l.count("|") >= 8
            and re.search(r"\| (معامل كوني|عدد بنيوي|حد سياسة|حالة أولية|قاعدة قانونية أو مخطط|ميزانية أداء)", l)]
    return rows


def main():
    text = open(DOC, encoding="utf-8").read()
    rows = inventory(text)
    undecided = [r for r in rows if "غير مقرر" in r.split("|")[3]]
    types = {}
    for r in rows:
        cells = [c.strip() for c in r.strip("|").split("|")]
        types[cells[3]] = types.get(cells[3], 0) + 1
    blocks = {}
    for r in undecided:
        cells = [c.strip() for c in r.strip("|").split("|")]
        m = re.match(r"المرحلة (\S+)|v0\.5", cells[6])
        key = ("v0.5" if cells[6].startswith("v0.5") else "المرحلة " + m.group(1)) if m or cells[6].startswith("v0.5") else cells[6]
        blocks[key] = blocks.get(key, 0) + 1

    lines = ["# 02 — جرد الثوابت الـ45 بتصنيفه الكامل", "",
             "مولّد من `docs/life-plan-design.md` بـ`tools/make_acceptance.py`. الجدول ده هو جدول المستند نفسه، مافيش نسخة تانية بتتكتب بإيد.", "",
             "## الأعداد", "",
             "| البند | العدد |", "|---|---|",
             "| إجمالي الثوابت | %d |" % len(rows),
             "| غير مقرر | %d |" % len(undecided),
             "| مقرر | %d |" % (len(rows) - len(undecided)), ""]
    lines += ["## التصنيف بالنوع", "", "| النوع | العدد |", "|---|---|"]
    for k, v in sorted(types.items(), key=lambda kv: -kv[1]):
        lines.append("| %s | %d |" % (k, v))
    lines += ["", "## الحجب لما يبقى غير مقرر", "", "| المرحلة | العدد |", "|---|---|"]
    for k, v in sorted(blocks.items()):
        lines.append("| %s | %d |" % (k, v))
    lines += ["", "## الجدول", "",
              "| الثابت | الوحدة والمعنى | القيمة أو الحالة | النوع | المالك | أول مرحلة بتقراه | بيمنع إيه وهو غير مقرر |",
              "|---|---|---|---|---|---|---|"]
    lines += rows
    open(os.path.join(OUT, "02-inventory.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    rep = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "number_check.py")],
                                    capture_output=True, text=True).stdout)
    out = ["# 03 — فحص أرقام المستند", "",
           "مولّد من `tools/number_check.py`. كل رقم في المستند لازم يكون واحد من أربعة أنواع: في الجرد، أو تعريف بنيوي، أو مثال، أو مشتق. **مفيش نوع خامس.**", "",
           "## الحكم", "",
           "| البند | النتيجة |", "|---|---|",
           "| أرقام متمايزة في المستند | %d |" % rep["distinct_numbers"],
           "| مصنّفة | %d |" % rep["classified"],
           "| **بلا نوع** | **%d** |" % len(rep["unclassified"]),
           "| صفوف الجرد | %d |" % rep["inventory_rows"],
           "| قيم جرد مش موجودة في المستند | %d |" % len(rep["inventory_values_missing_from_document"]),
           "| أرقام تصميم بلا صف في الجرد | %d |" % len(rep["inventory_numbers_without_a_row"]), "",
           "## التوزيع بالنوع", "", "| النوع | العدد |", "|---|---|"]
    for k, v in sorted(rep["by_kind"].items(), key=lambda kv: -kv[1]):
        out.append("| %s | %d |" % (k, v))
    out += ["", "## كل رقم ونوعه وسببه", "", "| الرقم | النوع | السبب | مرات الظهور | أول قسم |", "|---|---|---|---|---|"]
    for row in rep["rows"]:
        out.append("| %s | %s | %s | %d | %s |" % (row["token"], row["kind"], row["reason"], row["count"], row["section"]))
    if rep["unclassified"]:
        out += ["", "## أرقام بلا نوع", ""] + ["- %s — %s" % (u["token"], u["line"]) for u in rep["unclassified"]]
    open(os.path.join(OUT, "03-number-check.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("02 rows=%d undecided=%d | 03 distinct=%d unclassified=%d" % (
        len(rows), len(undecided), rep["distinct_numbers"], len(rep["unclassified"])))


if __name__ == "__main__":
    main()
