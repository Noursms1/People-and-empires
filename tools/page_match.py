"""Check the page against the document: numbers, and the sentences that were residues.

The page text is hand-written in page/src, so it can drift from the document. Two checks:

A. every number that appears in the page source appears somewhere in the document;
B. every sentence listed in RESIDUES (the ones that drifted before) appears word for word in
   both the document and the page source, after markdown markers are stripped.

Usage: python3 tools/page_match.py [--json]
Exit code 1 on any drifted number or sentence.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")
PAGE = [os.path.join(ROOT, "page", "src", "App.tsx"), os.path.join(ROOT, "page", "src", "data.ts")]
NUM = re.compile(r"(?<![0-9.,])[0-9][0-9,.]*(?![0-9])")
MARKUP = re.compile(r"[*`|]|\*\*")

RESIDUES = [
    "السقف (1,205 أو 157) بيعد شاغلي المناصب الأساسية بس",
    "كل منصب مسمّى مشغول بشخص واحد على الأكثر",
    "الهوية المفروضة مجموع (وزن الأسرة × حجم الأسرة) = سكان الطبقة",
    "واللابلات اللي بره الخريطة مالهاش قراءة",
    "أساس التغطية",
    "الكون السبعة عوالم: مقرر في 27 ديسمبر 2026",
]


def flat(text):
    return MARKUP.sub("", text)


def numbers(text):
    return {m.group(0).rstrip(".,").replace(",", "") for m in NUM.finditer(flat(text))}


def main():
    doc = flat(open(DOC, encoding="utf-8").read())
    page = flat("\n".join(open(p, encoding="utf-8").read() for p in PAGE))
    doc_nums, page_nums = numbers(doc), numbers(page)
    extra = sorted(page_nums - doc_nums, key=lambda x: float(x))
    sentences = []
    for s in RESIDUES:
        sentences.append({"sentence": s, "in_document": s in doc, "in_page": s in page,
                          "pass": (s in doc) and (s in page)})
    report = {"document": "docs/life-plan-design.md", "page_files": PAGE,
              "page_numbers": len(page_nums), "numbers_missing_from_document": extra,
              "residues": sentences,
              "residues_failed": [x for x in sentences if not x["pass"]]}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if (extra or report["residues_failed"]) else 0


if __name__ == "__main__":
    sys.exit(main())
