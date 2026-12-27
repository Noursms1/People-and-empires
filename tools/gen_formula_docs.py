"""Generate docs/formula-constants.md from the values file.

The document is not a second source: it is printed from config/values/<version>.json,
so it cannot drift from the numbers the engine reads.
"""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import formulas, values as value_mod  # noqa: E402

OUT = os.path.join(ROOT, "docs", "formula-constants.md")


def main():
    resolved = value_mod.resolve()
    rows = formulas.listing(resolved["values"])
    lines = [
        "---",
        "id: formula-constants",
        "type: generated",
        "---",
        "",
        "# معاملات المعادلات: من ملف القيم، مش من الكود",
        "",
        "الملف ده **مطبوع** من `config/values/%s.json` بالكود `tools/gen_formula_docs.py`. "
        "مفيش رقم هنا مكتوب بإيد: أي تغيير في المعاملات بيتم في ملف القيم، والوثيقة بتتطبع تاني."
        % resolved["version"],
        "",
        "بصمة النسخة: `%s`." % resolved["sha256"],
        "",
        "القاعدة: `engine/derive.py` و`engine/tick.py` مافيهمش رقم تصميم. "
        "اختبار `tests/test_no_design_numbers.py` بيفحص الملفين ويفشل على أي رقم بره قائمة مسموحة "
        "(صفر، واحد، اتنين، 12 شهر، 100 في المية، ووحدات التقرير).",
        "",
        "| النظام | المعامل | القيمة | الوحدة | معناه |",
        "|---|---|---|---|---|",
    ]
    for system, name, value, unit, meaning in rows:
        lines.append("| %s | %s | %s | %s | %s |" % (system, name, value, unit, meaning))
    lines.append("")
    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("wrote", os.path.relpath(OUT, ROOT), "|", len(rows), "rows |", resolved["version"],
          resolved["sha256"][:16])


if __name__ == "__main__":
    main()
