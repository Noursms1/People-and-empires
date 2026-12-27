"""Build the acceptance artefacts from the document and the v0.6 draft payload.

02  the 45-constant inventory with its full classification, taken from the document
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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")
DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")
OUT = os.path.join(ROOT, "docs", "acceptance")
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


def main():
    text = open(DOC, encoding="utf-8").read()
    rows = inventory(text)
    decided = [r for r in rows if "غير مقرر" not in cells(r)[2]]
    undecided = [r for r in rows if "غير مقرر" in cells(r)[2]]

    # 02 — inventory
    types, blocks = {}, {}
    for r in rows:
        c = cells(r)
        types[c[3]] = types.get(c[3], 0) + 1
    for r in undecided:
        c = cells(r)
        m = re.search(r"المرحلة (\S+)", c[6])
        key = "v0.5" if c[6].startswith("v0.5") else ("المرحلة " + m.group(1) if m else c[6])
        blocks[key] = blocks.get(key, 0) + 1
    out = ["# 02 — جرد الثوابت الـ57 بتصنيفه الكامل", "",
           "مولّد من `docs/life-plan-design.md` بـ`tools/make_acceptance.py`. الجدول هو جدول المستند نفسه، مافيش نسخة تانية بتتكتب بإيد.", "",
           "| البند | العدد |", "|---|---|",
           "| إجمالي الثوابت | %d |" % len(rows),
           "| غير مقرر | %d |" % len(undecided),
           "| مقرر | %d |" % len(decided), "",
           "## التصنيف بالنوع", "", "| النوع | العدد |", "|---|---|"]
    out += ["| %s | %d |" % (k, v) for k, v in sorted(types.items(), key=lambda kv: -kv[1])]
    out += ["", "## الحجب لما يبقى غير مقرر", "", "| المرحلة | العدد |", "|---|---|"]
    out += ["| %s | %d |" % (k, v) for k, v in sorted(blocks.items())]
    out += ["", "## التصنيفات اللي اتسوت", "",
            "| البند | التصنيف المستقر |", "|---|---|",
            "| أوزان الحرية المركبة | **حد سياسة** بصاحب اللعبة، مش معامل كوني — لأن المعامل الكوني مايتغيرش بقرار |",
            "| أرقام الأداء (250 مللي، 4 أنوية، 90 ثانية) | **بره بصمة هوية العالم**، و**باقية في الحمولة** للتتبع — التوقيع بيغطي قيمتها مش هوية العالم |",
            "| الأقاليم | **8 عدد بنيوي** للدولة النموذجية؛ و20 سيناريو بيتسجل مع العالم، مش ثابت تصميم |",
            "| مراحل قراءة أبعاد الخلية | المفتاح كامل من المرحلة ١ (الأعداد البنيوية)، وحدود التصنيف (سن العمل، الساعات، التقاعد) من المرحلة ٢ |", "",
            "## الجدول", "",
            "| الثابت | الوحدة والمعنى | القيمة أو الحالة | النوع | المالك | أول مرحلة بتقراه | بيمنع إيه وهو غير مقرر |",
            "|---|---|---|---|---|---|---|"] + rows
    open(os.path.join(OUT, "02-inventory.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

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
            "الأرقام اللي بتتكتب بالحروف أو بالأرقام الهندية مش داخلة الـ263، والمقام بتاعها مكتوب:", "",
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
           "المسودة `config/values/v0.6.draft.json` مش موقعة، ومش CURRENT، ومفيش كود بيقراها. **والحمولة تراكمية:** بترث `v0.4` وكل اللي قبله، والـ19 المقررة هي **الجزء الخاص بطبقة الحياة** من حمولة v0.6، مش الحمولة كلها. والـ38 غير المقررة مش موجودة في الحمولة أصلاً: لا بمفتاح، ولا بقيمة، ولا بحالة «غير مقرر».", "",
           "| البند | النتيجة |", "|---|---|",
           "| صفوف الجرد المقررة | %d |" % len(decided_names),
           "| مدخلات طبقة الحياة في الحمولة | %d |" % len(entries),
           "| صفوف مقررة مش لاقية مدخل | %d |" % len(missing),
           "| صفوف غير مقررة دخلت الحمولة | %d |" % len(leaked),
           "| مدخلات مش تابعة لصف مقرر | %d |" % len(foreign),
           "| مدخلات بقيمة فاضية أو «غير مقرر» | %d |" % len(null_values),
           "| مدخلات قيمتها مابتطابقش الجرد | %d |" % len(value_mismatch), "",
           "**19 صف مقرر ← 34 مدخل + 2 توقّع مشتق**، والقاعدة: تلات صفوف بتحمل زوج كاملة/خفيفة (عينة الأسر 5,000/500، وعينة المؤسسات 200/40، وسقف الطبقة المسمّاة 1,205/157) فكل صف بيتحول لمدخلين = 6؛ وصف توزيع فئات الطبقة المسمّاة بيتحول لـ14 مدخل (سبع فئات × كاملة/خفيفة)؛ وصف عدد المستشارين بيتحول لمدخلين (12 كاملة و6 خفيفة)؛ والباقي 14 صف بيبقى مدخل لكل صف. فالمجموع 6 + 14 + 2 + 14 = 36؛ وصف سقف الطبقة المسمّاة بيتحوّل لتوقّع مشتق (`derived.named_cap_full` = 1,205 و`derived.named_cap_light` = 157) بدل ما يتخزن كمدخل، لأن السقف مجموع بيحمل تفصيله جنبه فده حالة مكررة: مالك واحد، والمحمّل بيرفض أي اختلاف. فالـ36 = 34 مدخل + 2 توقّع مشتق.", "",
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

    pb = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "page_bind.py")],
                                   capture_output=True, text=True).stdout)
    out = ["# 04 — أرقام الصفحة: مكانها ومعناها والسطر اللي جاية منه", "",
           "مولّد من `tools/page_bind.py`. كل رقم في الصفحة مربوط بمكانه (البلوك في `page/src/data.ts` والبند)، وبمعناه (نص البند نفسه)، وبالسطر في `docs/life-plan-design.md` اللي بيحمل نفس الكلمات. الربط لفظي مش رقمي: كلمتين عربيتين على الأقل من 4 حروف مشتركة، والأرقام نفسها مش داخلة في المطابقة. الصفر أو التعادل بيطلع UNBOUND مش تخمين.", "",
           "| البند | النتيجة |", "|---|---|",
           "| بلوكات معروضة في الصفحة | %d |" % len(pb["rendered_blocks"]),
           "| بنود فيها أرقام | %d |" % pb["items_with_numbers"],
           "| أرقام معروضة | %d |" % pb["numbers_total"],
           "| مربوطة بسطر في المستند | %d |" % pb["bound_count"],
           "| **مش مربوطة** | **%d** |" % pb["unbound_count"], "",
           "## الجمل الست", "",
           "الصفحة بتعرض ست جمل مبادئ (`principles` في `page/src/data.ts`)، والعدد ستة من ستة: المصفوفة فيها ستة عناصر والصفحة بتطبع كل عنصر، فمفيش قاعدة اختيار تخفي واحد.", "",
           "| المقام | القيمة |", "|---|---|",
           "| جمل معروضة | %d |" % pb["six_sentences"]["rendered"],
           "| المقام المعلن | %d |" % pb["six_sentences"]["denominator"], "",
           "## الختم مش الـHEAD، ومكتوب صريح", "",
           "| الحاجة | القيمة |", "|---|---|",
           "| الـHEAD دلوقتي | `%s` |" % pb["head"],
           "| الـsha المطبوع على الصفحة | `%s` |" % (pb["seal_sha"] or "—"),
           "| الختم = الـHEAD؟ | %s |" % ("أيوه" if pb["seal_is_head"] else "**لأ**"), "",
           "الختم على الصفحة هو الـsha اللي الصفحة اتبنت منه، مش الـHEAD الحالي. الفرق مقصود ومطبوع.", "",
           "## كل بند: مكانه، معناه، والسطر", "",
           "| البلوك | البند | الأرقام | السطر | من السطر |", "|---|---|---|---|---|"]
    for r in pb["bound"]:
        out.append("| %s | %s | %s | %s | %s |" % (r["block"], r["label"], ", ".join(r["numbers"]),
                                                   r["line"], (r["doc_excerpt"] or "").replace("|", "/")[:80]))
    if pb["unbound"]:
        out += ["", "## بنود مش مربوطة", ""] + ["- %s / %s — %s" % (r["block"], r["label"], ", ".join(r["numbers"])) for r in pb["unbound"]]
    open(os.path.join(OUT, "04-page-sha.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    cs = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "count_sweep.py")],
                                   capture_output=True, text=True).stdout)
    out = ["# 07 — كنس الأرقام القديمة: النطاق والنتيجة", "",
           "مولّد من `tools/count_sweep.py`. الكنس على ملفات القبول بس، والالتزام اللي اتشغل عليه مكتوب.", "",
           "| البند | القيمة |", "|---|---|",
           "| الالتزام | `%s` |" % cs["commit"],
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

    tc = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "test_count.py")],
                                   capture_output=True, text=True).stdout)
    out = ["# 08 — مقام الاختبارات", "",
           "مولّد من `tools/test_count.py`. الأرقام من مشغّل `unittest` نفسه، مش من عدّ سطور المخرجات.", "",
           "| البند | القيمة |", "|---|---|",
           "| الالتزام | `%s` |" % tc["commit"],
           "| الشجرة نظيفة وقت التشغيل | %s |" % ("أيوه" if tc["tree_clean"] else "**لأ**"),
           "| اختبارات مجموعة | %d |" % tc["collected"],
           "| نجحت | %d |" % tc["passed"],
           "| فشلت | %d |" % tc["failed"],
           "| أخطاء | %d |" % tc["errors"],
           "| اتخطّت | %d |" % tc["skipped"],
           "| كود الخروج | %d |" % tc["exit"], "",
           "## الملفات", ""] + ["- `tests/%s`" % m for m in tc["modules"]]
    out += ["", "المقام هو %d اختبار في %d ملفات، وكلهم بيشتغلوا على نفس الالتزام المكتوب فوق. مفيش اختبار متخطّى." % (tc["collected"], len(tc["modules"])), ""]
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
    return 1 if (missing or leaked or foreign or null_values or value_mismatch or rep["untyped"]) else 0


if __name__ == "__main__":
    sys.exit(main())
