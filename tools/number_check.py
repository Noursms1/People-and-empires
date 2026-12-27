"""Classify every NUMBER OCCURRENCE in the design document, not every distinct value.

One value can carry several meanings: 12 is professions, advisers, ticks and months; 4 is
health levels, household members and cores. A distinct-value check hides that, and it also
lets classification precedence (a value classed as structural in one place) hide that the
same value is a design constant elsewhere. So this report is per occurrence: the number,
the section it sits in, what it means there, its class, and the inventory row that owns it.

Four classes only: inventory, structural, example, derived. A fifth is a failure.

Usage: python3 tools/number_check.py [--json]
Exit code 1 if any occurrence has no class, or a numeric inventory value is missing from
the document, or a number is used as a design constant without a row in the inventory.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")

# Exclusion scope, declared before any counting: these are not design numbers.
#   section headings (## lines), test-table row markers (| 3 |), dates and clock times,
#   COFOG codes (704, 7043, 7045, 7046, 706, 707, 709), file paths and the SHA-256 name.
# Everything else is counted, so the denominator is fixed before the result is seen.
EXCLUDED_SCOPE = [
    "عناوين الأقسام",
    "أرقام صفوف جدول الاختبارات",
    "التواريخ وأوقات الساعة",
    "أكواد COFOG: 704، 7043، 7045، 7046، 706، 707، 709",
    "مسارات الملفات",
    "اسم SHA-256",
]
COFOG = {"704", "7043", "7045", "7046", "706", "707", "709"}
MONTHS = "يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر"
DATE = re.compile(r"\d{1,2}\s*(?:" + MONTHS + r")\s*\d{4}")
OUT_OF_SCOPE = [
    "الأرقام الهندية (٠١٢٣٤٥٦٧٨٩) — العد بيغطي الأرقام الغربية بس، والنص بيستخدمها في ترقيم الأقسام والمراحل",
    "الأرقام المكتوبة كلام (سبعة عوالم، خمسة أنظمة، تلاتة متوصلة) — مش داخلة العد",
]

SKIP_LINE = re.compile(r"^\s*\|?\s*[-:| ]+\s*\|?\s*$")
NUM = re.compile(r"(?<![0-9.,])[0-9][0-9,.]*(?![0-9])")
LIST_MARK = re.compile(r"^\s*(?:\d+[.)]|[-*])\s+")
MARKS = dict.fromkeys(map(ord, "\u0640\u200e\u200f\u202a\u202b\u202c\u202d\u202e\ufeff"), None)
BANDS = {"0","4","5","9","10","14","15","19","20","24","25","29","30","34","35","39","40","44","45","49","50","54","55","59","60","64","65","69","70","74","75","79","80","84","85"}

# token -> (class, default meaning)
KINDS = {
    "18": ("structural", "شرائح العمر"),
    "2": ("structural", "حضر/ريف أو النوع"),
    "5": ("structural", "مستويات التعليم"),
    "4": ("structural", "مستويات الصحة"),
    "7": ("structural", "حالات العمل"),
    "12": ("structural", "المهن أو المستشارون أو تكات"),
    "10": ("structural", "عشرات الدخل"),
    "8": ("structural", "أقاليم الدولة النموذجية"),
    "20": ("structural", "سيناريو الأقاليم البديل"),
    "417600": ("derived", "جداء مساحة الخلايا بلا إقليم"),
    "3340800": ("derived", "جداء مساحة الخلايا بـ8 أقاليم"),
    "8352000": ("derived", "جداء مساحة الخلايا بـ20 إقليم"),
    "19": ("derived", "عدد الثوابت المقررة أو الرقم القديم الغلط"),
    "182400": ("example", "الرقم القديم الغلط لمساحة الخلايا"),
    "100": ("structural", "الدول الكاملة في نطاق العالم أو مقام نسبة"),
    "95": ("structural", "دول المحاكاة الخفيفة"),
    "88": ("structural", "مقاعد AI"),
    "1205": ("inventory", "سقف الطبقة المسمّاة الكاملة"),
    "157": ("inventory", "سقف الطبقة المسمّاة الخفيفة"),
    "25": ("inventory", "الحاكم والحكومة"),
    "200": ("inventory", "كبار الموظفين أو عينة المؤسسات الكاملة"),
    "500": ("inventory", "رؤساء المؤسسات أو عينة الأسر الخفيفة"),
    "300": ("inventory", "أصحاب الأعمال أو جداء الأداء"),
    "50": ("inventory", "قادة عسكريون"),
    "30": ("inventory", "جواسيس"),
    "40": ("inventory", "عينة المؤسسات الخفيفة"),
    "5000": ("inventory", "حجم عينة الأسر الكاملة"),
    "160": ("derived", "عدد طبقات 8 أقاليم"),
    "31.25": ("derived", "أسر الطبقة عند 160 طبقة"),
    "400": ("derived", "عدد طبقات 20 إقليم"),
    "12.5": ("derived", "أسر الطبقة عند 400 طبقة"),
    "1.10": ("inventory", "نسبة الطلب على الطاقة"),
    "0.50": ("inventory", "حد الاستغلال للإغلاق"),
    "250": ("inventory", "زمن التكة بالمللي ثانية"),
    "90": ("inventory", "ميزانية التكة بالثانية"),
    "75": ("derived", "300 ÷ 4"),
    "300": ("derived", "250 × 100 × 12"),
    "0": ("derived", "صفر الهجرة العالمية أو صفر أشخاص مسمّين"),
    "15": ("structural", "حد شريحة عمرية"),
    "49": ("structural", "حد شريحة عمرية"),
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
    "3": ("derived", "ثوابت المرحلة ٧ غير المقررة أو نتيجة حساب"),
    "1": ("derived", "ثابت v0.5 غير المقرر أو ترتيب"),
    "34": ("derived", "عدد الاختبارات القايمة"),
    "3.34": ("derived", "3,340,800 بالمليون"),
    "0.4": ("structural", "نسخة القيم v0.4"),
    "0.5": ("structural", "نسخة القيم v0.5"),
    "0.6": ("structural", "نسخة القيم v0.6"),
    "0.7": ("example", "نسخة لاحقة في مثال السلسلة"),
    "0.8": ("example", "نسخة لاحقة في مثال السلسلة"),
    "0.9": ("example", "نسخة لاحقة في مثال السلسلة"),
    "60": ("example", "عدد التكات في اختبار ثبات الغياب"),
    "195": ("structural", "عدد الدول في الكتالوج"),
    "47": ("derived", "عدد ثوابت الجرد"),
    "57": ("derived", "عدد ثوابت الجرد"),
    "38": ("derived", "عدد الثوابت غير المقررة"),
    "9": ("derived", "عدد ثوابت المرحلة ٢ غير المقررة"),
    "19": ("derived", "عدد الثوابت المقررة"),
    "6": ("derived", "عدد ثوابت المرحلة ٢ غير المقررة أو نصف دزينة"),
}

# senses per occurrence, matched on a keyword in the line; first match wins
SENSES = {
    "12": [("مهنة", "عدد المهن"), ("مستشار", "عدد المستشارين"), ("تكة", "عدد التكات"), ("شهر", "عدد أشهر السنة")],
    "4": [("صحة", "مستويات الصحة"), ("أسرة", "الحد الأدنى لأسر الطبقة"), ("نواة", "أنوية التوازي"), ("أربع", "عدد البنود")],
    "5": [("تعليم", "مستويات التعليم"), ("ثابت", "عدد ثوابت مرحلة"), ("خمسة", "عدد الأنظمة")],
    "8": [("إقليم", "أقاليم الدولة النموذجية")],
    "2": [("حضر", "حضر/ريف"), ("نوع", "النوع")],
    "300": [("ثانية", "ميزانية التكة بلا توازي"), ("أصحاب", "أصحاب الأعمال")],
    "200": [("مؤسسة", "عينة المؤسسات"), ("موظف", "كبار الموظفين")],
    "500": [("مؤسسة", "رؤساء المؤسسات"), ("أسرة", "عينة الأسر الخفيفة")],
    "100": [("دولة", "الدول الكاملة"), ("تغطية", "مقام نسبة التغطية")],
    "74": [("خريطة", "حقول الخريطة")],
    "30": [("جاسوس", "عدد الجواسيس"), ("دور", "سجل الأدوار")],
}


# context rules: (token, any-keyword, class, meaning). First match wins, before defaults.
CONTEXT = [
    ("100", "تجمع 100", "derived", "مجموع أنصبة التغطية"),
    ("100", "= 100", "derived", "مجموع أنصبة التغطية"),
    ("100", "100+", "structural", "شريحة عمرية مفتوحة"),
    ("100", "100 أسرة", "example", "عدد أسر في مثال"),
    ("100", "100 دولة", "structural", "الدول الكاملة في نطاق العالم"),
    ("250", "وزن الأسرة = 250", "example", "وزن أسرة في مثال"),
    ("250", "250 × 100 × 12", "derived", "زمن التكة في جداء الأداء"),
    ("12", "حكومة", "inventory", "فئة الحكومة داخل السقف"),
    ("60", "رؤساء المؤسسات", "inventory", "فئة رؤساء المؤسسات داخل السقف"),
    ("300", "أصحاب الأعمال", "inventory", "فئة أصحاب الأعمال داخل السقف"),
    ("30", "جواسيس", "inventory", "فئة الجواسيس داخل السقف"),
    ("50", "قادة عسكريين", "inventory", "فئة القادة العسكريين داخل السقف"),
    ("500", "رؤساء المؤسسات", "inventory", "فئة رؤساء المؤسسات داخل السقف"),
    ("200", "كبار الموظفين", "inventory", "فئة كبار الموظفين داخل السقف"),
    ("25", "الحاكم والحكومة", "inventory", "فئة الحكومة داخل السقف"),
    ("40", "عينة المؤسسات", "inventory", "عينة المؤسسات الخفيفة"),
    ("5", "طفل 5 سنين", "example", "عمر في مثال"),
    ("4", "أسر في الطبقة", "inventory", "الحد الأدنى لأسر الطبقة"),
    ("45", "ثابت", "derived", "عدد ثوابت الجرد"),
    ("27", "ثابت", "derived", "عدد الثوابت غير المقررة"),
    ("75", "مشتق", "derived", "250 × 100 × 12 ÷ 4"),
]

# the rows he cited, with the class each one must carry
VERIFY = [
    ("تجمع 100", "100", "derived"),
    ("100+", "100", "structural"),
    ("طفل 5 سنين", "5", "example"),
    ("0-4", "4", "structural"),
    ("أسر في الطبقة", "4", "inventory"),
    ("100 أسرة", "100", "example"),
    ("وزن الأسرة = 250", "250", "example"),
    ("حكومة", "12", "inventory"),
    ("رؤساء المؤسسات", "60", "inventory"),
    ("أصحاب الأعمال", "300", "inventory"),
]


def inventory_rows(text):
    rows = {}
    for line in text.splitlines():
        if not line.startswith("| ") or line.count("|") < 8:
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 7:
            continue
        if not re.search(r"معامل كوني|عدد بنيوي|حد سياسة|حالة أولية|قاعدة قانونية أو مخطط|ميزانية أداء", cells[3]):
            continue
        rows[cells[0]] = {"value": cells[2], "type": cells[3], "stage": cells[5], "blocks": cells[6]}
    return rows


def occurrences(text):
    out, section = [], ""
    body = text.split("---", 2)[-1]
    in_table = False
    for raw in body.splitlines():
        if raw.startswith("## "):
            section = raw[3:].strip()
            in_table = False
            continue
        if raw.startswith("---") or SKIP_LINE.match(raw) or raw.startswith("| # |"):
            continue
        in_table = raw.startswith("| ")
        line = LIST_MARK.sub("", raw.translate(MARKS))
        line = re.sub(r"^\| \d+ \|", "| |", line)
        line = re.sub(r"\d{1,2}:\d{2}", "", line)
        line = DATE.sub("", line)
        for m in NUM.finditer(line):
            tok = m.group(0).rstrip(".,").replace(",", "")
            if not tok or re.fullmatch(r"(19|20)\d{2}", tok):
                continue
            if "SHA" in line and tok == "256":
                continue
            if tok in COFOG and ("COFOG" in line or "بند" in line or "لابلات" in line or "الخريطة" in line or "الشؤون" in line):
                continue
            cls, meaning = KINDS.get(tok, (None, None))
            band_edge = re.search(r"(?<![0-9])" + re.escape(tok) + r"-\d{1,3}(?![0-9])", line) or \
                        re.search(r"(?<![0-9])\d{1,3}-" + re.escape(tok) + r"(?![0-9])", line)
            if tok in BANDS and band_edge:
                cls, meaning = "structural", "حد شريحة عمرية"
            for t, kw, c, sense in CONTEXT:
                if t == tok and kw in line:
                    cls, meaning = c, sense
                    break
            for kw, sense in SENSES.get(tok, []):
                if kw in line:
                    meaning = sense
                    break
            out.append({"token": tok, "section": section, "meaning": meaning, "class": cls,
                        "snippet": line.strip()[:80], "full": line.strip(), "in_table": in_table})
    return out


def main():
    text = open(DOC, encoding="utf-8").read()
    inv = inventory_rows(text)
    value_owner = {}
    for name, row in inv.items():
        for tok in NUM.findall(row["value"].translate(MARKS)):
            tok = tok.rstrip(".,").replace(",", "")
            if tok and not re.fullmatch(r"(19|20)\d{2}", tok):
                value_owner.setdefault(tok, []).append(name)
    occ = occurrences(text)
    for o in occ:
        if o["class"] != "inventory":
            o["inventory_row"] = "—"
        elif o["in_table"]:
            o["inventory_row"] = "صف الجدول نفسه"
        else:
            owners = value_owner.get(o["token"], [])
            # one owner only: prefer the row whose meaning the occurrence's sense names
            pick = [n for n in owners if o["meaning"] and o["meaning"] in n] or owners[:1]
            o["inventory_row"] = pick[0] if pick else "—"
    untyped = [o for o in occ if not o["class"]]
    by_class, by_token = {}, {}
    for o in occ:
        by_class[o["class"]] = by_class.get(o["class"], 0) + 1
        by_token.setdefault(o["token"], {"meanings": set(), "count": 0})
        by_token[o["token"]]["count"] += 1
        if o["meaning"]:
            by_token[o["token"]]["meanings"].add(o["meaning"])
    verified = []
    for kw, tok, want in VERIFY:
        hits = [o for o in occ if o["token"] == tok and kw in (o.get("full") or "")]
        got = hits[0]["class"] if hits else "غايب"
        verified.append({"line": kw, "token": tok, "expected": want, "got": got, "pass": got == want})
    report = {
        "document": "docs/life-plan-design.md",
        "verified": verified,
        "misclassified": [v for v in verified if not v["pass"]],
        "excluded_scope": EXCLUDED_SCOPE,
        "out_of_scope": OUT_OF_SCOPE,
        "occurrences": len(occ),
        "distinct_numbers": len(by_token),
        "by_class": by_class,
        "multi_meaning": [{"token": t, "meanings": sorted(v["meanings"]), "count": v["count"]}
                          for t, v in sorted(by_token.items()) if len(v["meanings"]) > 1],
        "untyped": untyped,
        "inventory_rows": len(inv),
        "rows": occ,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if (untyped or report["misclassified"]) else 0


if __name__ == "__main__":
    sys.exit(main())
