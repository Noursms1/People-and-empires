"""Where each ruling's change actually happened: before the range, in range 1, or in range 2.

A probe string per ruling. If the probe is already in b21ba2b the ruling was present before
this work; if it appears first in 2730c72 it changed in range 1; if it appears first in
1477f46 it changed in range 2. Nothing is asserted from memory: the strings are read out of
the three commits.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R1, R2, R3 = "b21ba2b", "2730c7231750f7a609325900ddeefda2b8068c89", "1477f46a78782015c758a6b54b574d6cda1819a7"
R4 = subprocess.run(["git", "-C", os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
DOC = "docs/life-plan-design.md"
PAGE = ["page/src/App.tsx", "page/src/data.ts"]

PROBES = [
    ("تعريف المتقاعد بالمعاش والنشاط الأساسي", "بيقبض معاش"),
    ("العمال الثانويين في كل حالة غير مشتغل", "في كل حالة غير"),
    ("شغل الأطفال مخالفة", "مخالفة لسن العمل"),
    ("المعامل بيستهدف السكان", "الهوية المفروضة"),
    ("القطع بعشر التكة السابقة", "عشر التكة السابقة"),
    ("السقف لشاغلي المناصب الأساسية", "كل شاغل منصب أساسي"),
    ("فئة السجل من نوع المنصب", "وفئة السجل واحدة"),
    ("المنصب الفاضي حالة شرعية", "المنصب الفاضي حالة شرعية"),
    ("فحص ملكية الحالة المرحلة صفر", "فحص ملكية الحالة"),
    ("الطاقة من مصدر واحد", "الطاقة ليها مصدر واحد"),
    ("التجنيد بمؤهل وتدريب", "المهنة المستهدفة"),
    ("7043 و706 لابلات توزيع", "لابلات توزيع في ميزانيات الكيانات"),
    ("أساس التغطية المعلن", "أساس التغطية"),
    ("الملف الموقّع بيحمل المقرر بس", "الجرد سجل حالة"),
    ("النسخة الكاملة الجديدة بعد التوقيع", "نسخة كاملة جديدة"),
    ("ترتيب التوقيع v0.5 قبل v0.6", "v0.6 **مابتتوقعش قبل v0.5 خالص**"),
    ("سجل التوقيع بيربط أربع حاجات", "سجل التوقيع بيربط"),
    ("البصمتين", "بصمة هوية العالم"),
    ("أوزان الحرية حد سياسة — ملغي ٢٩ ديسمبر، بقى معامل كوني", "حد سياسة (v0.5)"),
    ("أرقام الأداء بره بصمة الهوية", "بره بصمة هوية العالم"),
    ("الأقاليم 8 ثابت و20 سيناريو", "والمحمّل بيقرا المسجل"),
    ("مراحل قراءة الأبعاد", "مفتاح الخلية كامل من المرحلة ١"),
    ("توزيع فئات الطبقة المسمّاة", "توزيع فئات الطبقة المسمّاة"),
    ("معامل تعديل دخل الأسرة", "معامل تعديل دخل الأسرة"),
    ("سبعة عوالم مقررة", "الكون السبعة عوالم: مقرر"),
]


def show(commit, path):
    return subprocess.run(["git", "-C", ROOT, "show", "%s:%s" % (commit, path)],
                          capture_output=True, text=True).stdout


def main():
    docs = {c: show(c, DOC) for c in (R1, R2, R3, R4)}
    pages = {c: "\n".join(show(c, p) for p in PAGE) for c in (R1, R2, R3, R4)}
    rows = []
    for name, probe in PROBES:
        where = "قبل النطاق (موجود في b21ba2b)"
        if probe not in docs[R1] and probe not in pages[R1]:
            if probe in docs[R2] or probe in pages[R2]:
                where = "اتغير في النطاق ١ (b21ba2b ← 2730c72)"
            elif probe in docs[R3] or probe in pages[R3]:
                where = "اتغير في النطاق ٢ (2730c72 ← 1477f46)"
            elif probe in docs[R4] or probe in pages[R4]:
                where = "اتغير في النطاق ٣ (1477f46 ← الالتزام الحالي)"
            else:
                where = "غايب — يحتاج مراجعة"
        rows.append({"ruling": name, "probe": probe, "where": where,
                     "in_document_now": probe in docs[R4], "in_page_now": probe in pages[R4]})
    print(json.dumps({"rows": rows, "missing": [r for r in rows if r["where"].startswith("غايب")]},
                     ensure_ascii=False, indent=2))
    return 1 if any(r["where"].startswith("غايب") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
