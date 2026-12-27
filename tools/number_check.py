"""Classify every number in the design document into one of four kinds, and fail on a fifth.

The four kinds are the ones the design allows:
  inventory    a design constant, listed in section 15 with its type, owner and stage
  structural   a structural definition (a dimension's level count, a code, a label)
  example      a number that only illustrates an argument
  derived      a number computed from the others (a cell-space product, a performance sum)

Section numbers, dates and file paths are not design numbers and are skipped.

Usage: python3 tools/number_check.py [--json]
Exit code 1 if any number has no kind.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")

# token -> (kind, reason)
KINDS = {
    "18": ("structural", "شرائح العمر"),
    "2": ("structural", "حضر/ريف والنوع"),
    "5": ("structural", "مستويات التعليم"),
    "4": ("structural", "مستويات الصحة"),
    "7": ("structural", "حالات العمل"),
    "12": ("structural", "المهن، والمستشارون، والتكات، ونصاب الشهر"),
    "10": ("structural", "عشرات الدخل"),
    "8": ("structural", "أقاليم الدولة النموذجية"),
    "20": ("structural", "سيناريو الأقاليم البديل"),
    "417600": ("derived", "جداء مساحة الخلايا بلا إقليم"),
    "3340800": ("derived", "جداء مساحة الخلايا بـ8 أقاليم"),
    "8352000": ("derived", "جداء مساحة الخلايا بـ20 إقليم"),
    "19": ("example", "الرقم القديم الغلط لشرائح العمر"),
    "182400": ("example", "الرقم القديم الغلط لمساحة الخلايا"),
    "100": ("structural", "الدول الكاملة في نطاق العالم"),
    "95": ("structural", "دول المحاكاة الخفيفة"),
    "88": ("structural", "مقاعد AI"),
    "1205": ("inventory", "سقف الطبقة المسمّاة الكاملة"),
    "157": ("inventory", "سقف الطبقة المسمّاة الخفيفة"),
    "25": ("inventory", "الحاكم والحكومة"),
    "200": ("inventory", "كبار الموظفين وعينة المؤسسات"),
    "500": ("inventory", "رؤساء المؤسسات وحجم عينة الأسر الخفيفة"),
    "300": ("inventory", "أصحاب الأعمال"),
    "50": ("inventory", "قادة عسكريون"),
    "30": ("inventory", "جواسيس"),
    "40": ("inventory", "عينة المؤسسات الخفيفة"),
    "5000": ("inventory", "حجم عينة الأسر الكاملة"),
    "160": ("derived", "عدد طبقات 8 أقاليم × حضر/ريف × عشرات"),
    "31.25": ("derived", "أسر الطبقة عند 160 طبقة"),
    "400": ("derived", "عدد طبقات 20 إقليم"),
    "12.5": ("derived", "أسر الطبقة عند 400 طبقة"),
    "1.10": ("inventory", "نسبة الطلب على الطاقة"),
    "0.50": ("inventory", "حد الاستغلال للإغلاق"),
    "250": ("inventory", "زمن التكة بالمللي ثانية"),
    "90": ("inventory", "ميزانية التكة بالثانية"),
    "75": ("derived", "300 ÷ 4"),
    "300": ("derived", "250 × 100 × 12"),
    "0": ("derived", "صافي الهجرة العالمي وصفر أشخاص مسمّين"),
    "15": ("structural", "أول شريحة عمرية للخصوبة"),
    "49": ("structural", "آخر شريحة عمرية للخصوبة"),
    "85": ("structural", "الشريحة الأخيرة المفتوحة"),
    "100000": ("example", "مثال الطبقة في تصحيح الوزن"),
    "25000": ("example", "مثال الأسر في تصحيح الوزن"),
    "1000": ("example", "الوزن القديم الغلط"),
    "707": ("structural", "بند COFOG الصحة"),
    "709": ("structural", "بند COFOG التعليم"),
    "704": ("structural", "قسم الشؤون الاقتصادية — مابيدخلش الخريطة"),
    "7043": ("structural", "لابل توزيع الطاقة"),
    "7045": ("structural", "بند COFOG النقل"),
    "7046": ("structural", "بند COFOG الاتصالات"),
    "706": ("structural", "لابل توزيع المياه والإسكان"),
    "74": ("structural", "عدد حقول خريطة الحقول المقفولة"),
    "45": ("derived", "عدد ثوابت الجرد"),
    "27": ("derived", "عدد الثوابت غير المقررة"),
    "13": ("derived", "ثوابت المرحلة ٥ غير المقررة"),
    "3": ("derived", "ثوابت المرحلة ٧ غير المقررة"),
    "3.34": ("derived", "3,340,800 بالمليون"),
    "0.4": ("structural", "نسخة القيم v0.4 الموقعة"),
    "1": ("derived", "ثابت v0.5 غير المقرر"),
    "2025": ("structural", "سنة قراءة الحقول في الاختبارات"),
    "2045": ("structural", "سنة مستهدفة في خريطة الحقول"),
    "60": ("example", "عدد التكات في اختبار ثبات الغياب"),
    "195": ("structural", "عدد الدول في الكتالوج"),
    "34": ("derived", "عدد الاختبارات القايمة"),
    "5.0": ("structural", "نسخة القيم 0.5"),
    "6.0": ("structural", "نسخة القيم 0.6"),
    "0.5": ("structural", "نسخة القيم v0.5"),
    "0.6": ("structural", "نسخة القيم v0.6"),
    "0.7": ("example", "نسخة لاحقة في مثال السلسلة"),
    "0.8": ("example", "نسخة لاحقة في مثال السلسلة"),
    "0.9": ("example", "نسخة لاحقة في مثال السلسلة"),
}

SKIP_LINE = re.compile(r"^\s*\|?\s*[-:| ]+\s*\|?\s*$")
NUM = re.compile(r"(?<![0-9.,])[0-9][0-9,.]*(?![0-9])")
LIST_MARK = re.compile(r"^\s*(?:\d+[.)]|[-*])\s+")
MARKS = dict.fromkeys(map(ord, "\u0640\u200e\u200f\u202a\u202b\u202c\u202d\u202e\ufeff"), None)
BANDS = {"0","4","5","9","10","14","15","19","20","24","25","29","30","34","35","39","40","44","45","49","50","54","55","59","60","64","65","69","70","74","75","79","80","84","85"}


def tokens(text):
    """Every numeric token with the line it came from. Years, times and list markers are not design numbers."""
    out = []
    section = ""
    body = text.split("---", 2)[-1]
    for raw in body.splitlines():
        if raw.startswith("## "):
            section = raw[3:].strip()
            continue
        if raw.startswith("---") or SKIP_LINE.match(raw) or raw.startswith("| # |"):
            continue
        line = LIST_MARK.sub("", raw.translate(MARKS))
        line = re.sub(r"^\| \d+ \|", "| |", line)          # numbered test-table row marker
        line = re.sub(r"\d{1,2}:\d{2}", "", line)            # a clock time is not a design number
        for m in NUM.finditer(line):
            tok = m.group(0).rstrip(".,").replace(",", "")
            if not tok:
                continue
            if re.fullmatch(r"(19|20)\d{2}", tok):          # a year
                continue
            if "SHA" in line and tok == "256":
                continue
            if re.fullmatch(r"\d{1,2}:\d{2}", m.group(0)):
                continue
            if tok in BANDS and ("شريحة" in line or "العمر" in line):
                out.append((tok, section, line.strip()[:90], "structural", "حد شرائح العمر"))
                continue
            out.append((tok, section, line.strip()[:90], None, None))
    return out


def main():
    text = open(DOC, encoding="utf-8").read()
    found = tokens(text)
    seen, unclassified = {}, []
    for tok, section, line, kind, reason in found:
        if kind:
            seen.setdefault(tok, {"kind": kind, "reason": reason, "count": 0, "section": section})
            seen[tok]["count"] += 1
        elif tok in KINDS:
            seen.setdefault(tok, {"kind": KINDS[tok][0], "reason": KINDS[tok][1], "count": 0, "section": section})
            seen[tok]["count"] += 1
        else:
            unclassified.append({"token": tok, "section": section, "line": line})
    report = {
        "document": "docs/life-plan-design.md",
        "distinct_numbers": len({f[0] for f in found}),
        "classified": len(seen),
        "unclassified": unclassified,
        "by_kind": {},
        "rows": [{"token": k, **v} for k, v in sorted(seen.items(), key=lambda kv: (kv[1]["kind"], kv[0]))],
    }
    for row in report["rows"]:
        report["by_kind"][row["kind"]] = report["by_kind"].get(row["kind"], 0) + 1

    # reverse checks, both directions
    # A: every numeric value in the inventory table must appear in the document text
    inv_rows = [l for l in text.splitlines() if l.startswith("| ") and l.count("|") >= 8
                and re.search(r"\| (معامل كوني|عدد بنيوي|حد سياسة|حالة أولية|قاعدة قانونية أو مخطط|ميزانية أداء)", l)]
    report["inventory_rows"] = len(inv_rows)
    body_tokens = {f[0] for f in found}
    inv_values = set()
    missing_from_doc = []
    for line in inv_rows:
        cells = [c.strip() for c in line.strip("|").split("|")]
        value = cells[2]
        for tok in NUM.findall(value.translate(MARKS)):
            tok = tok.rstrip(".,").replace(",", "")
            if not tok or re.fullmatch(r"(19|20)\d{2}", tok):
                continue
            inv_values.add(tok)
            if tok not in body_tokens:
                missing_from_doc.append({"constant": cells[0], "value_token": tok})
    report["inventory_values_missing_from_document"] = missing_from_doc

    # B: every number the document uses as a design constant must be in the inventory table
    classified_inventory = {t for t, v in seen.items() if v["kind"] == "inventory"}
    report["classified_as_inventory"] = sorted(classified_inventory, key=lambda x: float(x))
    report["inventory_values"] = sorted(inv_values, key=lambda x: float(x))
    report["inventory_numbers_without_a_row"] = sorted(classified_inventory - inv_values, key=lambda x: float(x))

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if (unclassified or missing_from_doc or (classified_inventory - inv_values)) else 0


if __name__ == "__main__":
    sys.exit(main())
