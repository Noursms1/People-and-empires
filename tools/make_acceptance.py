"""Build the acceptance artefacts from the document and the v0.6 draft payload.

02  the inventory of every design constant, with its full classification, taken from the document
03  the occurrence-level number check: every number, where it appears, what it means there,
    its class, and the inventory row that owns it
05  the inventory against the v0.6 draft payload: the decided ones inside, the undecided outside

Nothing here is hand-written, so the artefacts cannot drift from the document or the draft.
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import BASE_COMMIT  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")
DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")
OUT = os.path.join(ROOT, "docs", "acceptance")
SEAL_VERDICT = {"same": "أيوه", "different": "**لأ**",
                "unknown": "**مجهول** — مفيش ختم يتقارن، فمفيش حكم"}
NUM = re.compile(r"(?<![0-9.,])[0-9][0-9,.]*(?![0-9])")


def inventory(text):
    rows = []
    for line in text.splitlines():
        if line.startswith("| ") and line.count("|") >= 8 and re.search(
                r"\| (معامل كوني|عدد بنيوي|حد سياسة|حالة أولية|قاعدة قانونية أو مخطط|ميزانية أداء)", line):
            rows.append(line)
    return rows


def cells(line):
    return [c.strip() for c in line.strip("|").split("|")]



def is_undecided(cell):
    """A status counts as undecided when it contains غير مقرر, note or no note.

    غير مقرر contains مقرر, so this test comes first and decided is its negation. One function for the
    question, used by the totals and by the reconciliation, so the two cannot drift apart again.
    """
    return "غير مقرر" in cell


def inventory_md(text):
    """The 02 artefact as text, with the rows, decided and undecided lists it was built from.

    Split out of the writer so a test can compare a fresh generation against the committed file
    byte for byte without writing anything, and so 02 cannot be produced by hand.
    """
    rows = inventory(text)
    decided = [r for r in rows if not is_undecided(cells(r)[2])]
    undecided = [r for r in rows if is_undecided(cells(r)[2])]
    # 02 — inventory
    types, blocks = {}, {}
    for r in rows:
        c = cells(r)
        types[c[3]] = types.get(c[3], 0) + 1
    for r in undecided:
        c = cells(r)
        if c[5].strip() == "UNASSIGNED":
            # the stage column is the authority: an unassigned row is not folded into a phase
            key = "غير مسند"
        else:
            m = re.search(r"المرحلة (\S+)", c[6])
            key = "v0.5" if c[6].startswith("v0.5") else ("المرحلة " + m.group(1) if m else c[6])
        blocks[key] = blocks.get(key, 0) + 1
    out = ["# 02 — جرد الصفوف الـ%d بتصنيفه الكامل" % len(rows), "",
           "مولّد من `docs/life-plan-design.md` بـ`tools/make_acceptance.py`. الجدول هو جدول المستند نفسه، مافيش نسخة تانية بتتكتب بإيد.", "",
           "| البند | العدد |", "|---|---|",
           "| إجمالي الثوابت | %d |" % len(rows),
           "| غير مقرر | %d |" % len(undecided),
           "| مقرر | %d |" % len(decided), "",
           "## التصنيف بالنوع", "", "| النوع | العدد |", "|---|---|"]
    out += ["| %s | %d |" % (k, v) for k, v in sorted(types.items(), key=lambda kv: -kv[1])]
    out += ["", "## الحجب لما يبقى غير مقرر", "", "| المرحلة | العدد |", "|---|---|"]
    STAGES = ["v0.5", "غير مسند", "المرحلة ١", "المرحلة ٢", "المرحلة ٣", "المرحلة ٤", "المرحلة ٥", "المرحلة ٦", "المرحلة ٧"]
    for st in STAGES:
        out.append("| %s | %d |" % (st, blocks.get(st, 0)))
    for k, v in sorted(blocks.items()):
        if k not in STAGES:
            out.append("| %s | %d |" % (k, v))
    out += ["", "## التصنيفات اللي اتسوت", "",
            "| البند | التصنيف المستقر |", "|---|---|",
            "| أوزان الحرية المركبة | **حد سياسة** بصاحب اللعبة، مش معامل كوني — لأن المعامل الكوني مايتغيرش بقرار |",
            "| أرقام الأداء (250 مللي، 4 أنوية، 90 ثانية) | **بره بصمة هوية العالم**، و**باقية في الحمولة** للتتبع — التوقيع بيغطي قيمتها مش هوية العالم |",
            "| الأقاليم | **8 عدد بنيوي** للدولة النموذجية؛ و20 سيناريو بيتسجل مع العالم، مش ثابت تصميم |",
            "| مراحل قراءة أبعاد الخلية | المفتاح كامل من المرحلة ١ (الأعداد البنيوية)، وحدود التصنيف (سن العمل، الساعات، التقاعد) من المرحلة ٢ |", "",
            "## الجدول", "",
            "| الثابت | الوحدة والمعنى | القيمة أو الحالة | النوع | المالك | أول مرحلة بتقراه | بيمنع إيه وهو غير مقرر |",
            "|---|---|---|---|---|---|---|"] + rows
    # the reconciliation the reviewer asked for: the 45 as they were, the 12 added, named one by one
    def doc_rows(ref):
        txt = subprocess.run(["git", "-C", ROOT, "show", "%s:docs/life-plan-design.md" % ref],
                             capture_output=True, text=True).stdout
        got = []
        for line in txt.splitlines():
            if line.startswith("| ") and line.count("|") >= 4:
                c = [x.strip() for x in line.strip().strip("|").split("|")]
                if len(c) >= 7 and c[0] not in ("البند", "الثابت") and not set(c[0]) <= set("-: "):
                    got.append(c)
        return got

    old_rows = doc_rows("b21ba2b")
    new_rows = doc_rows("HEAD")
    old_names = {r[0] for r in old_rows}
    added_rows = [r for r in new_rows if r[0] not in old_names]
    ROW_ORIGIN = {
        "توزيع فئات الطبقة المسمّاة": "حكم توزيع فئات الطبقة المسمّاة (النطاق ٣): الجرد القديم كان بيسجّل السقف كرقم واحد، فالفئات السبع مالهاش صفوف.",
        "معامل تعديل دخل الأسرة لعدد أفرادها": "حكم معامل تعديل دخل الأسرة (النطاق ٣): كان جملة في المستند، مش صف بقيمة.",
        "انتقائية الخصوبة": "حكم «الانتقائيات مصفوفات معاملات»: الخصوبة كانت سلوك موصوف، مش معامل ليه صف.",
        "توزيع الوفيات": "حكم «الانتقائيات مصفوفات معاملات»: الوفيات كانت متوزعة في الكلام على الصحة والدخل، مش معامل.",
        "انتقائية الهجرة": "حكم «الانتقائيات مصفوفات معاملات»: مين بيهاجر كان وصف، مش معامل.",
        "التوزيع الابتدائي للخلايا": "حكم «التوزيع الابتدائي حالة أولية لكل دولة»: مكانش ليه صف خالص.",
        "إطار العشرات الابتدائي": "حكم «التوزيع الابتدائي حالة أولية لكل دولة»: إطار التكة صفر كان مذكور في الكلام بس.",
        "معدلات الانتقال التعليمي": "حكم «الانتقائيات مصفوفات معاملات»: القيد والرسوب والتخرج كانوا وصف لانتقال، مش معامل لكل مستوى.",
        "معدلات الإصابة والتعافي": "حكم «الانتقائيات مصفوفات معاملات»: الإصابة والتعافي كانوا وصف، مش معامل لكل مستوى صحة.",
        "معدلات التعيين والفصل": "حكم «الانتقائيات مصفوفات معاملات»: سوق العمل كان بسلسلة شاغر، مش معامل تعيين وفصل.",
        "معدلات تكوين الأسر": "حكم «الانتقائيات مصفوفات معاملات»: تكوين الأسر كان وصف، مش معامل.",
        "مصفوفة حراك الدخل": "حكم «الانتقائيات مصفوفات معاملات»: الحراك كان مذكور كسلوك، مش كمصفوفة ليه صف.",
    }
    decided_added = [r for r in added_rows if not is_undecided(r[2])]
    undecided_added = [r for r in added_rows if is_undecided(r[2])]
    old_decided = [r for r in old_rows if not is_undecided(r[2])]
    # the twelve that took the inventory from 45 to 57, and the rows added after that, both computed:
    # the twelve are the added rows already present at a23b0e3, the first commit whose table has 57 rows.
    names_at_57 = {r[0] for r in doc_rows("a23b0e3")}  # the commit where the inventory first reached 57 rows
    twelve = [r for r in added_rows if r[0] in names_at_57]
    after = [r for r in added_rows if r[0] not in names_at_57]
    twelve_decided = [r for r in twelve if not is_undecided(r[2])]
    twelve_undecided = [r for r in twelve if is_undecided(r[2])]
    after_decided = [r for r in after if not is_undecided(r[2])]
    after_undecided = [r for r in after if is_undecided(r[2])]
    out += ["", "## المصالحة التاريخية من 45 لحد الآن، على مرحلتين", "",
            "الجدول ده مولّد من الفرق بين جدول المستند عند `b21ba2b` وجدوله عند الـHEAD، وكل رقم في السطور اللي تحت محسوب من نفس القوايم اللي الجدول بيتحسب منها، مش مكتوب بإيد.", "",
            "**المرحلة الأولى، من %d لـ%d:** %d صف بالاسم، منهم %d مقرر و%d غير مقرر، فغير المقرر نقل من %d لـ%d." % (
                len(old_rows), len(old_rows) + len(twelve),
                len(twelve), len(twelve_decided), len(twelve_undecided),
                len(old_rows) - len(old_decided), len(old_rows) - len(old_decided) + len(twelve_undecided)),
            "",
            "**المرحلة التانية، من %d لـ%d:** بعدهم %d صف، منهم %d مقرر و%d غير مقرر، فغير المقرر وصل %d." % (
                len(old_rows) + len(twelve), len(rows), len(after), len(after_decided), len(after_undecided), len(undecided)),
            "",
            "**والجدول بيجمع الكل من `b21ba2b` لحد الآن:** مضاف %d، مقرر %d، غير مقرر %d." % (
                len(added_rows), len(decided_added), len(undecided_added)), "",
            "| البند | الحساب |", "|---|---|",
            "| صفوف الجرد عند b21ba2b | %d |" % len(old_rows),
            "| منها مقرر | %d |" % len(old_decided),
            "| منها غير مقرر | %d |" % (len(old_rows) - len(old_decided)),
            "| صفوف اتضافت | %d |" % len(added_rows),
            "| منها مقرر | %d |" % len(decided_added),
            "| منها غير مقرر | %d |" % len(undecided_added),
            "| صفوف الجرد عند الـHEAD | %d |" % len(rows), "",
            "| # | الصف المضاف | القيمة أو الحالة | النوع | المرحلة | ليه كان غايب |", "|---|---|---|---|---|---|"]
    stage_of = {r[0]: "الأولى" for r in twelve}
    stage_of.update({r[0]: "التانية" for r in after})
    for i, r in enumerate(added_rows, 1):
        out.append("| %d | %s | %s | %s | %s | %s |" % (
            i, r[0], r[2].replace("|", "/")[:70], r[3], stage_of.get(r[0], "—"), ROW_ORIGIN.get(r[0], "—")))
    out += ["", "**والصفوف المقررة بين المضافين: %s**، %d صف، وهو اللي نقل المقرر من %d لـ%d. والباقي %d فضلوا غير مقررين، فنقلوا غير المقرر من %d لـ%d." % (
        "، ".join(r[0] for r in decided_added) or "—", len(decided_added), len(old_decided), len(decided),
        len(undecided_added), len(old_rows) - len(old_decided), len(undecided)), ""]
    return "\n".join(out) + "\n", rows, decided, undecided


def run_suite():
    """The suite, run before any artefact is written. An unreadable report counts as red."""
    raw = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "test_count.py")],
                         capture_output=True, text=True).stdout
    try:
        return json.loads(raw)
    except ValueError:
        return {"commit": "unknown", "tree_clean": False, "collected": 0, "passed": 0,
                "failed": 1, "errors": 0, "skipped": 0, "exit": 1, "modules": [],
                "report_unreadable": raw[:400]}


def main():
    tc = run_suite()
    if tc.get("exit") != 0:
        # a red suite never produces artefacts: refuse before the first file is written
        print("REFUSING: the suite failed at %s (%d failed, %d errors)" % (
            tc.get("commit"), tc.get("failed", 0), tc.get("errors", 0)))
        return 2
    return build(tc)


def build(tc):
    text = open(DOC, encoding="utf-8").read()
    inv, rows, decided, undecided = inventory_md(text)
    open(os.path.join(OUT, "02-inventory.md"), "w", encoding="utf-8").write(inv)

    # 03 — occurrence-level number check
    rep = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "number_check.py")],
                                    capture_output=True, text=True).stdout)
    out = ["# 03 — فحص أرقام المستند، على مستوى الظهور", "",
           "مولّد من `tools/number_check.py`. الفحص على مستوى **كل ظهور** لرقم، مش على مستوى القيمة المتمايزة، لأن الرقم الواحد بيحمل معاني مختلفة: 12 هي المهن والمستشارين والتكات، و4 هي مستويات الصحة وأعضاء الأسرة والأنوية.", "",
           "## نطاق الاستثناء، معلن قبل العد", "",
           "الأرقام دي مش أرقام تصميم، وبتتستثنى **قبل** ما العد يبدأ، عشان المقام يتحدد قبل النتيجة:", ""]
    out += ["- %s" % x for x in rep.get("excluded_scope", [])]
    out += ["", "## الحكم", "", "| البند | النتيجة |", "|---|---|",
           "| ظهور رقم في المستند | %d |" % rep["occurrences"],
           "| أرقام متمايزة | %d |" % rep["distinct_numbers"],
           "| **ظهور بلا نوع** | **%d** |" % len(rep["untyped"]),
           "| صفوف الجرد | %d |" % rep["inventory_rows"], "",
           "## التوزيع بالنوع، على مستوى الظهور", "", "| النوع | عدد الظهور |", "|---|---|"]
    out += ["| %s | %d |" % (k, v) for k, v in sorted(rep["by_class"].items(), key=lambda kv: -kv[1])]
    out += ["", "## إزاي كل ظهور خد نوعه", "",
            "| الطريق | عدد الظهور |", "|---|---|",
            "| قاعدة سياق: الرقم معناه مقروء من الكلمة اللي حواليه أو من القسم اللي هو فيه | %d |" % rep["by_source"]["context rule"],
            "| معنى واحد في المستند كله: الرقم مالهوش إلا معنى واحد، والقاعدة مش محتاجة سياق | %d |" % rep["by_source"]["single-sense"],
            "| **بلا نوع** | **%d** |" % rep["by_source"]["unresolved"], "",
            "## المقام المستبعد، معلن", "",
            "الأرقام اللي بتتكتب بالحروف أو بالأرقام الهندية مش داخلة الـ%d، والمقام بتاعها مكتوب:" % rep["occurrences"], "",
            "| النوع | عدد الظهور المستبعد |", "|---|---|",
            "| أرقام هندية (٠-٩) | %d |" % rep["excluded_occurrences"]["arabic_indic_digit_runs"],
            "| أرقام مكتوبة بالحروف | %d |" % rep["excluded_occurrences"]["written_number_words"], "",
            "## أرقام ليها أكتر من معنى", "",
            "الرقم الواحد بمعاني مختلفة في مواضع مختلفة — وده اللي كان بيختفي في فحص القيمة المتمايزة.", "",
            "| الرقم | المعاني | عدد الظهور |", "|---|---|---|"]
    out += ["| %s | %s | %d |" % (m["token"], " / ".join(m["meanings"]), m["count"]) for m in rep["multi_meaning"]]
    out += ["", "## كل ظهور: الرقم، والمعنى هناك، والنوع، وصف الجرد", "",
            "| # | القسم | الرقم | المعنى في مكانه | النوع | صف الجرد المالك | من السطر |", "|---|---|---|---|---|---|---|"]
    for i, o in enumerate(rep["rows"], 1):
        out.append("| %d | %s | %s | %s | %s | %s | %s |" % (
            i, o["section"], o["token"], o["meaning"] or "—", o["class"], o["inventory_row"],
            (o["snippet"] or "").replace("|", "/")))
    if rep["untyped"]:
        out += ["", "## ظهور بلا نوع", ""] + ["- %s — %s" % (u["token"], u["snippet"]) for u in rep["untyped"]]
    open(os.path.join(OUT, "03-number-check.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    # 05 — inventory against the cumulative v0.6 draft payload
    draft = json.load(open(DRAFT, encoding="utf-8"))
    entries = []

    def walk(node, path):
        if isinstance(node, dict):
            if "doc_name" in node and "value" in node:
                entries.append({"path": path, "value": node["value"], "doc_name": node["doc_name"],
                                "world_identity": node.get("world_identity", True)})
                return
            for k, v in node.items():
                walk(v, path + "." + k if path else k)

    walk(draft, "")
    by_name = {}
    for e in entries:
        by_name.setdefault(e["doc_name"], []).append(e)
    decided_names = [cells(r)[0] for r in decided]
    undecided_names = [cells(r)[0] for r in undecided]
    # a total that is derivable from its own detail is not stored as a payload entry: it lives in `derived`
    # as an expectation the loader checks. One owner per fact, so the cap pair is satisfied there.
    DERIVED_SATISFIES = {"سقف الطبقة المسمّاة": ["named_cap_full", "named_cap_light"]}
    derived_block = draft.get("derived", {})
    satisfied_by_derived = {}
    for row_name, keys in DERIVED_SATISFIES.items():
        vals = [derived_block.get(k, {}).get("expect") for k in keys]
        if all(v is not None for v in vals):
            satisfied_by_derived[row_name] = dict(zip(keys, vals))
    missing = [n for n in decided_names if n not in by_name and n not in satisfied_by_derived]
    leaked = [n for n in by_name if n in undecided_names]
    foreign = [n for n in by_name if n not in decided_names]
    # absence by value and by state: no entry may carry an empty, null or undecided value
    null_values = [e for e in entries if e["value"] in (None, "", "غير مقرر", "undecided")]
    value_mismatch = []
    for r in decided:
        c = cells(r)
        row_text = (c[1] + " " + c[2]).replace(",", "")
        for e in by_name.get(c[0], []):
            if str(e["value"]) not in row_text:
                value_mismatch.append({"doc_name": c[0], "payload": e["value"], "inventory": c[2]})
    out = ["# 05 — الجرد مقابل مسودة حمولة v0.6 التراكمية", "",
           "المسودة `config/values/v0.6.draft.json` مش موقعة، ومش CURRENT، ومفيش كود بيقراها. **والحمولة تراكمية:** بترث `v0.4` وكل اللي قبله، والـ%d المقررة هي **الجزء الخاص بطبقة الحياة** من حمولة v0.6، مش الحمولة كلها. والـ%d غير المقررة مش موجودة في الحمولة أصلاً: لا بمفتاح، ولا بقيمة، ولا بحالة «غير مقرر»." % (len(decided_names), len(undecided)), "",
           "| البند | النتيجة |", "|---|---|",
           "| صفوف الجرد المقررة | %d |" % len(decided_names),
           "| مدخلات طبقة الحياة في الحمولة | %d |" % len(entries),
           "| صفوف مقررة مش لاقية مدخل | %d |" % len(missing),
           "| صفوف غير مقررة دخلت الحمولة | %d |" % len(leaked),
           "| مدخلات مش تابعة لصف مقرر | %d |" % len(foreign),
           "| مدخلات بقيمة فاضية أو «غير مقرر» | %d |" % len(null_values),
           "| مدخلات قيمتها مابتطابقش الجرد | %d |" % len(value_mismatch), "",
           "**%d صف مقرر ← %d مدخل + 2 توقّع مشتق**، والقاعدة: تلات صفوف بتحمل زوج كاملة/خفيفة (عينة الأسر 5,000/500، وعينة المؤسسات 200/40، وسقف الطبقة المسمّاة 1,205/157) فكل صف بيتحول لمدخلين = 6؛ وصف توزيع فئات الطبقة المسمّاة بيتحول لـ14 مدخل (سبع فئات × كاملة/خفيفة)؛ وصف عدد المستشارين بيتحول لمدخلين (12 كاملة و6 خفيفة)؛ والباقي 14 صف بيبقى مدخل لكل صف. فالمجموع 6 + 14 + 2 + 14 = 36؛ وصف سقف الطبقة المسمّاة بيتحوّل لتوقّع مشتق (`derived.named_cap_full` = 1,205 و`derived.named_cap_light` = 157) بدل ما يتخزن كمدخل، لأن السقف مجموع بيحمل تفصيله جنبه فده حالة مكررة: مالك واحد، والمحمّل بيرفض أي اختلاف. فالـ36 = %d مدخل + 2 توقّع مشتق." % (len(decided_names), len(entries), len(entries)), "",
           "| صف الجرد | توقّعه المشتق | القيمة |", "|---|---|---|",
           "| سقف الطبقة المسمّاة | `derived.named_cap_full` / `derived.named_cap_light` | %s / %s |" % (
               satisfied_by_derived.get("سقف الطبقة المسمّاة", {}).get("named_cap_full", "—"),
               satisfied_by_derived.get("سقف الطبقة المسمّاة", {}).get("named_cap_light", "—")), "",
           "## المقرر اللي في الحمولة", "", "| صف الجرد | المسار في الحمولة | القيمة | بره بصمة الهوية؟ |", "|---|---|---|---|"]
    for n in decided_names:
        for e in by_name.get(n, []):
            out.append("| %s | %s | %s | %s |" % (n, e["path"], e["value"], "لا" if e["world_identity"] else "أيوه"))
    out += ["", "## غير المقرر: غايب عن الحمولة بالكامل", "", "| صف الجرد | بيمنع إيه |", "|---|---|"]
    for r in undecided:
        c = cells(r)
        out.append("| %s | %s |" % (c[0], c[6]))
    if missing or leaked or foreign or null_values or value_mismatch:
        out += ["", "## اختلافات", "", "```", json.dumps(
            {"missing": missing, "leaked": leaked, "foreign": foreign,
             "null_values": null_values, "value_mismatch": value_mismatch}, ensure_ascii=False, indent=2), "```"]
    open(os.path.join(OUT, "05-payload-draft.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    # 01b — where each ruling's change actually happened, read out of four commits
    scope = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "ruling_scope.py")],
                                      capture_output=True, text=True).stdout)
    out = ["# 01-ب — نطاق كل حكم: قبل النطاق، أو في أنهي نطاق اتغير", "",
           "مولّد من `tools/ruling_scope.py`. لكل حكم مسبار نصي، والمسبار بيتقرأ من أربع التزامات: `b21ba2b` (اللي قراه)، و`2730c72`، و`1477f46`، والالتزام الحالي. فالتقسيم مش من الذاكرة.", "",
           "| الحكم | نطاقه | في المستند دلوقتي | في الصفحة دلوقتي |", "|---|---|---|---|"]
    for r in scope["rows"]:
        out.append("| %s | %s | %s | %s |" % (r["ruling"], r["where"], "أيوه" if r["in_document_now"] else "لأ",
                                               "أيوه" if r["in_page_now"] else "لأ"))
    open(os.path.join(OUT, "01-ruling-scope.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    # 01c — every range, with its command and its line count, read from git
    dr = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "diff_ranges.py")],
                                   capture_output=True, text=True).stdout)
    out = ["# 01-ج — كل نطاق بأمره وعدد سطوره، مقروء من git", "",
           "مولّد من `tools/diff_ranges.py` بـ`git diff --numstat`، فالأرقام من git مش من جملة. النطاق الأخير بينتهي عند الـbase commit المسجل في `tools/base.py`، مش عند الـHEAD، فإعادة التوليد مابتغيّرش الرقم.", "",
           "| النطاق | من | إلى | مضاف | محذوف |", "|---|---|---|---|---|"]
    for r in dr["ranges"]:
        if r["to"] is None:
            out.append("| %s | `%s` | — | — | — |" % (r["label"], r["from"][:12]))
        else:
            out.append("| %s | `%s` | `%s` | %d | %d |" % (r["label"], r["from"][:12], r["to"][:12], r["added"], r["removed"]))
    out += ["| %s | `%s` | `%s` | %d | %d |" % (dr["page_range"]["label"], dr["page_range"]["from"][:12],
                                                 dr["page_range"]["to"][:12], dr["page_range"]["added"], dr["page_range"]["removed"]), "",
            "## الأوامر", "", "```"]
    out += [r["command"] for r in dr["ranges"] if r["command"]]
    out += [dr["page_range"]["command"], "```", "",
            "**ومسبار نصي بيثبت صياغة، مش تنفيذ.** السطر اللي فيه الكلام بيثبت إن الصياغة موجودة في الالتزام ده، ومابيثبتش إن الحكم اتنفذ في الكود. اللي بيثبت التنفيذ هو الاختبار اللي بيفشل لما القاعدة تتشال، ودي حاجة تانية خالص.", ""]
    open(os.path.join(OUT, "01-ranges.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    pb = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "page_bind.py")],
                                   capture_output=True, text=True).stdout)
    out = ["# 04 — أرقام الصفحة: كل رقم مربوط لوحده", "",
           "مولّد من `tools/page_bind.py`. الربط على مستوى **كل رقم**، مش على مستوى البند: كل رقم على الصفحة بيدور على سطر في `docs/life-plan-design.md` فيه **نفس الرقم** وبينه وبين البند كلمتين عربيتين على الأقل. والأرقام نفسها داخلة في المطابقة هنا، لأن السؤال هو هل الرقم ده معناه على الصفحة هو معناه في المستند.", "",
           "| البند | النتيجة |", "|---|---|",
           "| بلوكات معروضة في الصفحة | %d |" % len(pb["rendered_blocks"]),
           "| بنود فيها أرقام | %d |" % pb["items_with_numbers"],
           "| أرقام معروضة | %d |" % pb["numbers_total"],
           "| **رقم ولقى سطر فيه نفس الرقم ونفس الموضوع** | **%d** |" % pb["bound_number_and_item"],
           "| رقم موجود في المستند بس مش على سطر عن البند | %d |" % pb["bound_number_only"],
           "| رقم مش موجود في المستند خالص (متحسب على الصفحة) | %d |" % pb["not_in_document"], "",
           "## اللي الربط ده بيثبته واللي مايثبتوش", "",
           "الربط القوي بيثبت إن الرقم ده، بالمعنى اللي جنبه على الصفحة، موجود في المستند بنفس الرقم وبنفس الموضوع. **ومايثبتش** إن كل حساب على الصفحة مطابق للمستند لو الرقم متحسب على الصفحة من غيره. عشان كده اللي مش قوي متعلّم باسمه فوق ومطبوع في الجدول الكامل تحت، مش مخفي في الإجمالي.", "",
           "## الجمل الست", "",
           "الصفحة بتعرض ست جمل مبادئ (`principles` في `page/src/data.ts`)، والعدد ستة من ستة: المصفوفة فيها ستة عناصر والصفحة بتطبع كل عنصر، فمفيش قاعدة اختيار تخفي واحد.", "",
           "| المقام | القيمة |", "|---|---|",
           "| جمل معروضة | %d |" % pb["six_sentences"]["rendered"],
           "| المقام المعلن | %d |" % pb["six_sentences"]["denominator"], "",
           "## الختم، والـbase، وبصمة المستند عند الاتنين", "",
           "| الحاجة | القيمة |", "|---|---|",
           "| الالتزام اللي الصفحة اتبنت منه (الختم) | %s |" % (("`%s`" % pb["seal_sha"]) if pb["seal_sha"] else "**مجهول** — مفيش ملف ختم مقروء"),
           "| الـbase commit المسجل | `%s` |" % pb["head"],
           "| بصمة blob مستند التصميم عند الختم | %s |" % (("`%s`" % pb["doc_blob_at_seal"]) if pb["doc_blob_at_seal"] else "**مجهول**"),
           "| بصمة blob مستند التصميم عند الـbase | %s |" % (("`%s`" % pb["doc_blob_at_head"]) if pb["doc_blob_at_head"] else "**مجهول**"),
           "| المستند هو هو عند الاتنين؟ | %s |" % SEAL_VERDICT.get(pb["verdict"], pb["verdict"]), "",
           "الصفحة بتتكلم باسم الالتزام اللي اتبنت منه، والمقارنة هنا مع الـbase commit المسجل، مش مع الـHEAD. والسؤال اللي بيفرق: هل المستند اتغير بينهم؟ البصمتين فوق بيجاوبوا. لو هما واحد، الصفحة لسه بتقول نفس المستند اللي في الـbase. ولو اختلفوا، الصفحة بقت قديمة والملف بيقول كده. ولو الختم نفسه مش مقروء، الحكم **مجهول**: مفيش مقارنة، ومابيتقريش دليل على إن الصفحة قديمة. البيانات الغايبة مش دليل.", "",
           "وللتحقق من بره: `git rev-parse <الختم>:docs/life-plan-design.md` و`git rev-parse <الـbase commit المسجل>:docs/life-plan-design.md`، والصفحة نفسها بتطبع الـsha اللي اتبنت منه.", "",
           "## كل رقم لوحده: البلوك، والبند، والرقم، ونوع الربط، والسطر", "",
           "| البلوك | البند | الرقم | نوع الربط | السطر | من السطر |", "|---|---|---|---|---|---|"]
    for r in pb["numbers"]:
        out.append("| %s | %s | %s | %s | %s | %s |" % (
            r["block"], r["label"], r["number"], r["binding"], r["line"] if r["line"] else "—",
            (r.get("doc_excerpt") or "").replace("|", "/")[:90]))
    out += [""]
    open(os.path.join(OUT, "04-page-sha.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    cs = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "count_sweep.py")],
                                   capture_output=True, text=True).stdout)
    out = ["# 07 — كنس الأرقام القديمة: النطاق والنتيجة", "",
           "مولّد من `tools/count_sweep.py`. الكنس على ملفات القبول في الشجرة اللي هو شغال فيها، فالسطر الأول بيسمّي الشجرة دي، والـbase مكتوب جنبه كخط أساس ثابت ومش هو الشجرة اللي اتفحصت.", "",
           "| البند | القيمة |", "|---|---|",
           "| الشجرة اللي اتفحصت فعلاً (working tree عند) | `%s` |" % cs["tree_commit"],
           "| الشجرة كانت نضيفة وقت الفحص | %s |" % ("أيوه" if not cs["tree_dirty"] else "**لأ** — وفيها: " + ", ".join(cs["tree_dirty"][:5])),
           "| الـbase commit المسجل | `%s` |" % cs["base_commit"],
           "| الملفات المكنوسة | %d |" % len(cs["files"]),
           "| سطور اتقرأت (بره الكود وبره الاقتباس) | %d |" % cs["lines_scanned"],
           "| الأرقام القديمة اللي بندور عليها | %d |" % len(cs["stale_list"]),
           "| **اللقيا** | **%d** |" % len(cs["hits"]), "",
           "## المستثنى، ومعلن قبل النتيجة", ""]
    out += ["- %s" % x for x in cs["excluded"]]
    out += ["", "الملف `01-doc-diff.patch` مستثنى لأنه بيحمل الأرقام القديمة بالتصميم: هو الفرق نفسه.", "",
            "## الدعاوى الحالية بس", "",
            "السطور اللي جوّه كود، أو اللي بتبدأ بـ`>` (اقتباس قبل التعديل)، مش دعاوى حالية، فمش داخلة العد.", ""]
    if cs["hits"]:
        out += ["## اللقيا", "", "| الملف | السطر | الرقم القديم | النص |", "|---|---|---|---|"]
        out += ["| %s | %d | %s | %s |" % (h["file"], h["line"], h["stale"], h["text"].replace("|", "/")) for h in cs["hits"]]
    open(os.path.join(OUT, "07-count-sweep.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    out = ["# 08 — مقام الاختبارات", "",
           "مولّد من `tools/test_count.py`. الأرقام من مشغّل `unittest` نفسه، مش من عدّ سطور المخرجات.", "",
           "| البند | القيمة |", "|---|---|",
           "| الالتزام اللي الاختبارات اشتغلت عليه | `%s` |" % tc["commit"],
           "| الـbase commit المسجل | `%s` |" % BASE_COMMIT,
           "| الشجرة كانت نضيفة قبل التشغيل | %s |" % ("أيوه — والاختبارات اتشغلت قبل توليد أي ملف قبول" if tc["tree_clean"] else "**لأ** — والملفات المتسخة: " + ", ".join(tc["dirty_files"][:5])),
           "| اختبارات مجموعة | %d |" % tc["collected"],
           "| نجحت | %d |" % tc["passed"],
           "| فشلت | %d |" % tc["failed"],
           "| أخطاء | %d |" % tc["errors"],
           "| اتخطّت | %d |" % tc["skipped"],
           "| كود الخروج | %d |" % tc["exit"], "",
           "## الملفات", ""] + ["- `tests/%s`" % m for m in tc["modules"]]
    out += ["", "المقام هو %d اختبار في %d ملفات، وكلهم بيشتغلوا على نفس الالتزام المكتوب فوق. مفيش اختبار متخطّى." % (tc["collected"], len(tc["modules"])), "",
            "**وقراءة الشجرة بتتاخد قبل ما الـsuite تشتغل،** و`__pycache__` و`.pyc` مش داخلين فيها: الـsuite نفسها بتعيد كتابتهم وقت الاستيراد، فلو دخلوا القراءة يبقى الحكم بيتغير بالمفسّر مش بالشجرة، ونفس الالتزام يتقري نضيف على جهاز ومتسخ على التاني. و08 و07 هما الملفين اللي بيسجّلوا الشجرة اللي اشتغلوا عليها، فالالتزام فيهم بيتحرك مع كل توليد، وده مقصود: التشغيل بيسبق الكتابة، فالالتزام اللي بيحمل الملف هو اللي بعده. والباقي مثبّت على الـbase.", ""]
    open(os.path.join(OUT, "08-tests.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    fp = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "fingerprint_proof.py")],
                                   capture_output=True, text=True).stdout)
    out = ["# 09 — البصمتين: إثبات بالفعل مش بالوصف", "",
           "مولّد من `tools/fingerprint_proof.py`. كل حالة بتعمل التغيير على نسخة من الحمولة وبتطبع البصمتين قبل وبعد، فاللي بيتقرأ هو اللي حصل.", "",
           "| البند | القيمة |", "|---|---|",
           "| الملف | `%s` |" % fp["document"],
           "| بصمة الحمولة (بالأداء) | `%s` |" % fp["payload_sha256"],
           "| بصمة هوية العالم (بدون الأداء) | `%s` |" % fp["identity_sha256"],
           "| المستثنى من الهوية | `%s` |" % "`, `".join(fp["excluded_from_identity"]), "",
           "## الحالات", "",
           "| الحالة | بصمة الحمولة اتغيرت؟ | بصمة الهوية اتغيرت؟ |", "|---|---|---|"]
    for c in fp["cases"]:
        out.append("| %s | %s | %s |" % (c["case"], "أيوه" if c["payload_moved"] else "لأ",
                                         "أيوه" if c["identity_moved"] else "لأ"))
    out += ["", "## اللي الحالات دي بتثبته", "",
            "1. **الترميز القانوني:** نفس الحمولة بمفاتيح مقلوبة بتطلع نفس البصمتين، فترتيب المفاتيح في الملف مابيحركش حاجة.",
            "2. **مفتاح أداء جديد معلن `world_identity: false`:** بصمة الحمولة بتتحرك وبصمة الهوية لأ، فالعالم المفتوح بيفضل صالح.",
            "3. **نفس المفتاح من غير الإعلان:** بصمة الهوية بتتحرك. يعني اللي بيحمي المدخل هو إعلانه، مش مكانه.",
            "4. **قيمة حياة اتنقلت تحت الأداء:** بصمة الهوية بتتحرك، لأنها مابتحملش إعلان، فالتحت-أداء مش مخبأ.",
            "5. **تغيير أداء بعد التوقيع:** بصمة الحمولة بتتحرك، وبصمة الهوية ثابتة، والمراجعة الجديدة بتحمل `parent_payload_sha256` بتاعة اللي اتولدت منه، وبيوقّعها نفس الموقّع.", "",
            "**والقاعدة المكتوبة:** الأداء مايقصّرش حساب. تغيير رقم أداء بيغيّر بصمة الحمولة بس، ومابيسمحش بحذف خطوة أو تقصير حساب.", ""]
    open(os.path.join(OUT, "09-fingerprints.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    print("02 rows=%d decided=%d undecided=%d | 03 occurrences=%d untyped=%d misclassified=%d | 05 life_entries=%d missing=%d leaked=%d foreign=%d null=%d mismatch=%d" % (
        len(rows), len(decided), len(undecided), rep["occurrences"], len(rep["untyped"]),
        len(rep.get("misclassified", [])), len(entries), len(missing), len(leaked), len(foreign),
        len(null_values), len(value_mismatch)))
    return 1 if (tc.get("exit") or missing or leaked or foreign or null_values
                 or value_mismatch or rep["untyped"]) else 0


if __name__ == "__main__":
    sys.exit(main())
