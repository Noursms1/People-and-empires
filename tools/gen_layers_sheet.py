# -*- coding: utf-8 -*-
"""Builds PE-LAYERS-1 v4 and computes every count in it.

One state per cell, decided in this order:
  1. does the field apply to this row at all?  -> if that is not decided, the cell's state is U,
     whatever its value would have been. Applicability is the gate, so a cell is never both blank
     and applicability-undecided.
  2. if it applies, the value state: provisional-undisputed / disputed / partial / blank / not-covered.
Every number printed in the sheet comes from this file. No value is invented to close a cell.
"""
import io, json, os, re, subprocess, collections

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHAPE_REF = "origin/preserve/v0.7-shape-provisional"
SHAPE_SHA = subprocess.check_output(["git", "rev-parse", SHAPE_REF], cwd=HERE, text=True).strip()
SHAPE = json.loads(subprocess.check_output(
    ["git", "show", f"{SHAPE_REF}:config/values/v0.7-shape.provisional.json"], cwd=HERE))
DEC = SHAPE["decided_by_the_record"]

WORLDS = [1, 2, 3, 4, 5, 6, 7]
TYPES = {1: "إقليم", 2: "إقليم", 3: "إقليم", 4: "إقليم", 5: "طبقة", 6: "إقليم", 7: "إطار"}

S, X, P, B, U, N = ("spec", "disputed_value", "partial", "blank",
                    "applicability_undecided", "not_covered")

REQ = [
    ("type",  "نوعها (إقليم / طبقة / إطار)"),
    ("who",   "مين ساكنها"),
    ("needs", "كائناتها محتاجاه عشان تعيش"),
    ("cross", "شروط الدخول والعبور"),
    ("human", "دخول البشري"),
    ("cons",  "القيود اللي بتتقدم على طبيعتها"),
    ("side",  "عدد الحقول في الضلع"),
    ("depth", "العمق"),
    ("kind",  "نوع الشبكة"),
]
REN = [
    ("planets", "كواكب بين الطبقات", ["كوكب", "كواكب", "planet", "planets"]),
    ("stars",   "نجوم", ["نجم", "نجوم", "star", "stars"]),
    ("holes",   "ثقوب سوداء", ["ثقب أسود", "ثقوب سوداء", "black hole", "black holes"]),
    ("paths",   "مسارات نقل لحظية في مواضع ثابتة", ["نقل لحظي", "انتقال لحظي", "instantaneous", "teleport"]),
    ("rooms",   "غرف خلفية", ["غرفة خلفية", "غرف خلفية", "back room", "back rooms"]),
    ("camera",  "زاوية الكاميرا", ["كاميرا", "camera", "زاوية الرؤية", "viewpoint"]),
    ("claim",   "مدة المطالبة", ["مدة", "duration", "expiry", "صلاحية", "انتهاء"]),
    ("witness", "الشهود", ["شاهد", "شهود", "witness", "witnesses"]),
    ("explain", "قاعدة: الكاميرا تشرح الحدث لما المطالبة تيجي من كائن غير أرضي",
     ["تشرح الحدث", "explain the event", "غير أرضي", "non-earthly"]),
]
ALT_NAMES = {
    "planets": "جرم سماوي، مدار، قمر، فضاء، sky object, orbit, moon, celestial",
    "stars": "شمس، ضوء، سماء، sun, light, sky",
    "holes": "بوابة، هاوية، ابتلاع، portal, void, singularity",
    "paths": "بوابة، انتقال، مسار، طريق سريع، portal, gateway, fast travel, teleport",
    "rooms": "غرفة، مخبأ، غيب، hidden room, annex, chamber",
    "camera": "منظور، عين، عدسة، إطار الرؤية، perspective, lens, framing, POV",
    "claim": "أجل، مهلة، صلاحية، انتهاء، deadline, window, validity, TTL",
    "witness": "حاضر، مراقب، شاهد عيان، observer, onlooker, recorder",
    "explain": "يشرح، يوضح، تعليق صوتي، narration, caption, exposition",
}

EXCLUDE = ["docs/layers/PE-LAYERS-1.md", "docs/layers/PE-RENDER-1.md",
           "docs/layers/PE-RENDER-1.sha256", "tools/gen_layers_sheet.py"]
ALL_TRACKED = [f for f in subprocess.check_output(["git", "ls-files"], cwd=HERE, text=True).split("\n") if f]
TRACKED = [f for f in ALL_TRACKED if f not in EXCLUDE]
AR = "\u0600-\u06FF"


def occurrences(term):
    """Every occurrence with file:line. Arabic matches allow the clitics that keep the same word
    (ال، ب، و، ف، ك، ل) and refuse a match inside another word such as «أعمدة»."""
    pat = re.compile(("(?<![" + AR + "])(?:و|ف|ب|ك|ل|ال)?" + re.escape(term)) if not term.isascii()
                     else (r"(?i)\b" + re.escape(term) + r"\b"))
    out = []
    for f in TRACKED:
        try:
            txt = open(os.path.join(HERE, f), encoding="utf-8").read()
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue
        for m in pat.finditer(txt):
            out.append({"file": f, "line": txt.count("\n", 0, m.start()) + 1, "term": term,
                        "ctx": txt[max(0, m.start() - 28):m.end() + 28].replace("\n", " ")})
    return out


EVIDENCE, ALL_OCC = {}, {}
for k, _, terms in REN:
    EVIDENCE[k] = {}
    for t in terms:
        o = occurrences(t)
        EVIDENCE[k][t] = len(o)
        ALL_OCC.setdefault(k, []).extend(o)

# one label per class, everywhere
CLASS_LABEL = {
    "build": "مدة البناء أو تنفيذ المشروع",
    "founding": "المدة التأسيسية",
    "delegation": "مدة التفويض",
    "adviser": "مدة مراجعة توصية المستشار",
    "training": "مدة التدريب",
    "other": "غير مصنّف",
}


def class_of(o):
    c = o["ctx"]
    if o["term"].lower() == "duration":
        return "build"
    if "تأسيسي" in c or "نص المدة" in c or "المدة ثم" in c:
        return "founding"
    if "معروفة" in c:
        return "adviser"
    if "تدريب" in c:
        return "training"
    if "تفويض" in c:
        return "delegation"
    if "البناء" in c or "بمدة وعمالة" in c or "ومدة" in c or "تنفيذه" in c:
        return "build"
    return "other"


claim_occ = ALL_OCC["claim"]
claim_classes = collections.Counter(class_of(o) for o in claim_occ)
assert sum(claim_classes.values()) == len(claim_occ)

cells = {}
for w in WORLDS:
    cells[(w, "type")] = (X, "متنازع: صف النوع بيقول «إقليم» وجملة النوع بتقول «إطار»") if w == 7 else (S, TYPES[w])
    cells[(w, "side")] = (S, str(DEC["fields_per_side"][str(w)]))
    cells[(w, "depth")] = (S, str(DEC["depth"][str(w)]))
    cells[(w, "kind")] = (S, DEC["kind"][str(w)])
    # crossing: the rule exists, but nothing ties a "layer" in the code to a "world" in the record,
    # so whether the rule reaches this row is not decided. Applicability is the gate -> U.
    cells[(w, "cross")] = (U, "قاعدة موجودة (CrossingPermission) وانطباقها على الصف مش مثبت")
    for k in ("who", "needs", "human", "cons"):
        cells[(w, k)] = (U, "انطباقها على الصف غير مقرر") if w == 7 else (B, "")
    for k, _, _ in REN:
        cells[(w, k)] = (U, "انطباقها خاصية عقد الرندر، والعقد مش مقرر")

FIELDS = [(k, lab, "req") for k, lab in REQ] + [(k, lab, "ren") for k, lab, _ in REN]
STATES = (S, X, P, B, U, N)


def counts(rows):
    per, tot = {}, {s: 0 for s in STATES}
    for w in rows:
        c = {s: 0 for s in STATES}
        for k, _, _ in FIELDS:
            c[cells[(w, k)][0]] += 1
        per[w] = c
        for s in c:
            tot[s] += c[s]
    return per, tot


per_all, tot_all = counts(WORLDS)
layer_rows = [w for w in WORLDS if TYPES[w] == "طبقة"]
per_layer, tot_layer = counts(layer_rows)
assert sum(tot_all.values()) == len(FIELDS) * len(WORLDS)
hanging = sum(1 for w in WORLDS if cells[(w, "needs")][0] == B and cells[(w, "who")][0] == B)

def cell_md(w, k):
    st, val = cells[(w, k)]
    if st in (S, X):
        return val
    if st == P:
        return "جزئي: " + val
    if st == U:
        return "غير مقرر"
    return "—"


def matrix(sel):
    o = io.StringIO()
    o.write("| # | الخانة | " + " | ".join(f"عالم {w}" for w in WORLDS) + " |\n")
    o.write("|---|---|" + "---|" * len(WORLDS) + "\n")
    i = 0
    for k, lab, kind in FIELDS:
        if kind != sel:
            continue
        i += 1
        o.write(f"| {i} | {lab} | " + " | ".join(cell_md(w, k) for w in WORLDS) + " |\n")
    return o.getvalue()


out = io.StringIO(); W = out.write
W("# PE-LAYERS-1 — ورقة متطلبات العوالم\n\n")
W("**الحالة:** ورقة متطلبات، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **النسخة:** ٤، ٣١ ديسمبر ٢٠٢٦.\n\n")
W("**النسخة دي بتصلح موديل الحالة نفسه:** كل خانة ليها **حالة واحدة**، والانطباق بيتقرر الأول. خانة انطباقها غير مقرر **ما بتتحسبش فاضية**، حتى لو قيمتها هتبقى فاضية لو انطبقت.\n\n")

W("## ٠. المقسوم عليه\n\n")
W("- **الصفوف سبعة عوالم** (الترقيم الوحيد الموجود، سجل الشكل): خمسة أقاليم، وواحد طبقة (عالم 5)، وواحد نوعه متنازع (عالم 7).\n")
W("- **الطبقات جوه العالم مش معرّفة:** صف «تعريف طبقات العالم» (`docs/life-plan-design.md:319`) غير مقرر ومالكه `UNASSIGNED`، و`engine/layer_rule.py` بيرفض أي عالم بيعلن طبقات.\n")
W("- **مقسوم عليه الطبقات مجهول.** الصف الوحيد المعلن «طبقة» هو عالم 5 وفيه **18 خانة**؛ «كل الطبقات» مجهولة العدد. الأرقام بتتحسب على **126 خانة عالم** و**18 خانة طبقة**.\n")
W("- **المحرّك عنده عالم وهمي واحد:** `world/dummy-world.json` = **195 كيان = 194 دولة + 1 مدفون**، ونفس التقسيم في `data/catalogue.csv`.\n")

W("\n## ١. موديل الحالة: خانة واحدة، حالة واحدة\n\n")
W("الترتيب إجباري: **الانطباق الأول، وبعده القيمة.**\n\n")
W("| الحالة | إمتى |\n|---|---|\n")
W("| **غير مقرر الانطباق** (U) | مش معروف إذا كانت الخانة ليها معنى في الصف ده. **بتغلب على أي حالة قيمة** |\n")
W("| قيمة مؤقتة غير متنازع عليها (S) | تنطبق، والقيمة من سجل مؤقت ما بيتنازعش عليه |\n")
W("| قيمة مؤقتة متنازع عليها (X) | تنطبق، والسجل نفسه بيتنازع على القيمة |\n")
W("| جزئية (P) | تنطبق، وفيه قاعدة عامة بلا قيمة للصف — **صفر خانة في النسخة دي**، لأن خانات العبور بقت U |\n")
W("| فاضية (B) | تنطبق، ومفيش قيمة، والبحث اتغطّى (§٤) |\n")
W("| مش مغطاة بالبحث (N) | مفردات البحث مش كفاية (صفر) |\n")

W("\n## ٢. قناة المتطلبات — تسع خانات لكل عالم\n\n")
W(matrix("req"))
W("\n**مفتاح «غير مقرر»:** في خانات العبور = القاعدة موجودة (CrossingPermission) وانطباقها على الصف مش مثبت. في خانات عالم 7 = انطباقها على الصف غير مقرر.\n")
W("\n**المصادر:** النوع والضلع والعمق والشبكة من سجل الشكل عند `" + SHAPE_SHA + "` (فرع `preserve/v0.7-shape-provisional`، مش على `main`).\n")

W("\n## ٣. عقد الرندر — تسع خانات لكل عالم\n\n")
W(matrix("ren"))
W("\n**مفتاح «غير مقرر» هنا:** انطباق خانات الرندر خاصية عقد الرندر نفسه، والعقد مش مقرر — مش إن القيمة فاضية.\n")
W("\n**التسع خانات دول كلهم «غير مقرر الانطباق» في العوالم السبعة (63 خانة)،** مش فاضيين: العقد المقترح ماحددش أنهي عوالم تتصوّر أصلًا. الصفر في البحث (§٤) بيثبت غياب المفردة، ومابيثبتش انطباق الخانة.\n")

W("\n## ٤. نطاق البحث: الحساب بالكامل\n\n")
W(f"- **إجمالي الملفات المتعقّبة:** {len(ALL_TRACKED)}.\n")
W(f"- **المستثنى:** {len(EXCLUDE)} ملفات — `docs/layers/PE-LAYERS-1.md`، `docs/layers/PE-RENDER-1.md`، `docs/layers/PE-RENDER-1.sha256`، `tools/gen_layers_sheet.py` (بيحتوا المفردات بأنفسهم).\n")
W(f"- **المتحرّش فيه:** {len(ALL_TRACKED)} − {len(EXCLUDE)} = **{len(TRACKED)} ملف**.\n")
W(f"- **التناقض اللي كان في النسخة ٣ (157 ضد 158):** الرقم 157 هو المتحرّش فيه، والـ158 كان مكتوب غلط في مكان واحد. الحساب فوق، والرقم واحد: **{len(TRACKED)}**.\n")
W("- **الحد العربي:** «مدة» بتتقبل مع الـ(ال، ب، و، ف، ك، ل) وبترفض الجوّه كلمة تانية زي «أعمدة».\n\n")
W("| الخانة | المفردات | نتائج لكل مفردة |\n|---|---|---|\n")
for k, lab, _ in REN:
    ev = EVIDENCE[k]
    W(f"| {lab} | {'، '.join(ev.keys())} | " + " · ".join(f"{t}: {n}" for t, n in ev.items()) + " |\n")

W(f"\n### تكرار مفردات «مدة المطالبة»: رقم واحد\n\n**الإجمالي {len(claim_occ)} تكرار، والجدول بيجمع لـ{sum(claim_classes.values())}.**\n\n")
W("| الصنف (اسم واحد في كل مكان) | العدد |\n|---|---|\n")
for cls in ("build", "founding", "delegation", "adviser", "training", "other"):
    W(f"| {CLASS_LABEL[cls]} | {claim_classes.get(cls, 0)} |\n")
W(f"| **الإجمالي** | **{sum(claim_classes.values())}** |\n\n")
W(f"**مفيش ولا تكرار واحد منهم مدة مطالبة.** والرقم الواحد في الورقة دي هو **{len(claim_occ)}**، وبيتولد من المولّد مباشرة.\n\n")
W("**تصحيح الأرقام اللي كانت متعارضة في النسخة ٣:** الجدول كان بيقول ٢٣+٣، والملحق كان ٢٦ سطر، وجدول التصنيف كان بيجمع ٢٦، وفقرة التصحيح كانت بتقول ١٦+٣=١٩. الأربعة كانوا من نفس الحساب بس مكتوبين بأربع طرق (عدّ سطور، عدّ تكرارات، مفردة واحدة، مفردتين). دلوقتي: **عدّ تكرارات، مفردتين، رقم واحد = " + str(len(claim_occ)) + "**، والملحق تحت بيسرده كله.\n")

W("\n### ملحق: كل تكرار، بملفه وسطره\n\n")
W("| # | الملف:السطر | المفردة | الصنف | السياق |\n|---|---|---|---|---|\n")
for i, o in enumerate(sorted(claim_occ, key=lambda x: (x["file"], x["line"])), start=1):
    W(f"| {i} | `{o['file']}:{o['line']}` | {o['term']} | {CLASS_LABEL[class_of(o)]} | {o['ctx'].replace('|','/')} |\n")

W("\n## ٥. غياب المفردة مش غياب المفهوم\n\n")
W(f"الصفر معناه: الكلمة مش موجودة في **{len(TRACKED)} ملف متعقّب**. مش معناه إن مفيش بوابة ولا منظور ولا مراقب ولا مهلة بأسماء تانية. الأسماء اللي لازم تتبحث قبل ما الصفر يتقرا كغياب مفهوم:\n\n")
W("| الخانة | أسماء بديلة للمفهوم |\n|---|---|\n")
for k, lab, _ in REN:
    W(f"| {lab} | {ALT_NAMES[k]} |\n")

W("\n## ٦. العدّ\n\n")
W(f"**{len(FIELDS)} خانة × {len(WORLDS)} عوالم = {len(FIELDS)*len(WORLDS)} خانة عالم.**\n\n")
W("| العالم | النوع | S مؤقتة غير متنازع عليها | X متنازع | P جزئية | B فاضية | U غير مقرر الانطباق | N مش مغطاة |\n|---|---|---|---|---|---|---|---|\n")
for w in WORLDS:
    c = per_all[w]
    W(f"| {w} | {TYPES[w]}{' (متنازع)' if w == 7 else ''} | {c[S]} | {c[X]} | {c[P]} | {c[B]} | {c[U]} | {c[N]} |\n")
W(f"| **الإجمالي** | — | **{tot_all[S]}** | **{tot_all[X]}** | **{tot_all[P]}** | **{tot_all[B]}** | **{tot_all[U]}** | **{tot_all[N]}** |\n\n")
T = len(FIELDS) * len(WORLDS)
W(f"**بالمقسوم عليه ({T} خانة عالم):** {tot_all[S]} مؤقتة غير متنازع عليها ({100*tot_all[S]/T:.1f}٪)، {tot_all[X]} متنازع ({100*tot_all[X]/T:.1f}٪)، {tot_all[P]} جزئية، {tot_all[B]} فاضية ({100*tot_all[B]/T:.1f}٪)، {tot_all[U]} غير مقرر الانطباق ({100*tot_all[U]/T:.1f}٪)، {tot_all[N]} مش مغطاة.\n\n")
W(f"**بالمقسوم عليه (18 خانة على الصف الوحيد المعلن «طبقة»، عالم 5):** {tot_layer[S]} مؤقتة، {tot_layer[X]} متنازع، {tot_layer[P]} جزئية، {tot_layer[B]} فاضية، {tot_layer[U]} غير مقرر الانطباق.\n\n")

W("\n## ٧. خانات معلّقة\n\n")
W(f"- **{hanging} خانات معلّقة على خانة أم فاضية:** «كائناتها محتاجاه» في العوالم ١–٦ مش ممكن تتجاوب قبل «مين ساكنها»، والاتنين فاضيين. عالم 7 مستثنى لأن الخانتين فيه «غير مقرر الانطباق».\n")

W("\n## ٨. عدد القرارات\n\n")
W("**مش رقم واحد، والسبب إن الوحدة مش معرّفة.** اللي ينقال بأمانة:\n\n")
W("| الوحدة | العدد | إيه اللي بتعدّه |\n|---|---|---|\n")
W(f"| تعريف حقل | {len(FIELDS)} | معناه ووحدته ومين بيقراه، لكل حقل |\n")
W(f"| قاعدة انطباق | {len(FIELDS)} | على أنهي صفوف ينطبق، لكل حقل |\n")
W(f"| **قرار لكل خانة (مستوى الخانة)** | **{T}** | كل خانة من الـ{T} محتاجة قرار — بما فيها الـ{tot_all[U]} خانة اللي قرارها هو «هل تنطبق؟» |\n")
W(f"| مركّب (تعريفات + انطباق + خانات) | {len(FIELDS)*2 + T} | لو التعريفات وقواعد الانطباق وقيم الخانات بتتحسب كل واحدة لوحدها |\n\n")
W(f"**تصحيح:** النسخة ٣ قالت ١٢٢ باستثناء خانات «غير مقرر الانطباق» — وده كان غلط، لأن استبعاد الخانة من العدّ مابيلغيش قرار الانطباق نفسه. **على مستوى الخانة المقسوم عليه {T}، مش ١٢٢.**\n")

W("\n## ٩. ليه «لا ينطبق» اتشال (من النسخة ٢)\n\n")
W("النسخة ٢ حطّت «لا ينطبق» على أربع خانات في عالم 7 من جملة واحدة. الاستنتاج كان أوسع من النص: «مش بيتلعب» مش معناه «مفيش سكان»، ودخول بشري ممنوع **قيمة وقاعدة** مش غياب معنى، وقيود الإطار ممكن تكون **أشد** مش غايبة، والتطبيق كان انتقائي (٩ خانات رندر فضلت تنطبق و٤ خانات لعب اتشالت). فبقت **«غير مقرر الانطباق»**، والخانات التسعة بتوع الرندر بقت هي كمان «غير مقرر الانطباق» بدل «فاضية» — نفس المعيار على الكل.\n")

W("\n## ١٠. الهوية: الطبقة السابعة ≠ العالم السابع، والخريطة مفقودة\n\n")
W("`docs/seventh-layer-slice.md` §٦/٢ بيقول إن العوالم السبعة ≠ الطبقات، وإن العالم السابع «عرش الإله» حالته `frame above play`، والشريحة عن **طبقة سابعة جوه عالم**. فالسيرة والمسارات والعبور بتاعة طبقة جوه عالم، ومفيش تعارض بينها وبين العالم السابع. **والناقص: خريطة الهوية** — مفيش في الريبو جدول بيقول أنهي طبقة جوه أنهي عالم. ودي من الحواجز المفتوحة في العقد.\n")

W("\n## ١١. نطاق قاعدة العبور\n\n")
W("`CrossingPermission` (`engine/works.py:206`) مستخدمة في مسار واحد: `Works` لما مستعمرة تعبر طبقة (`engine/works.py:192-197`، والرفض `CROSS_LAYER_PERMISSION_REQUIRED`). `SCOPES` في `engine/creature.py` بتاعة طلب الصعود. **ومفيش في الريبو ربط بين «طبقة» في الكود و«عالم» في سجل الشكل**، فانطباق القاعدة على الصفوف السبعة غير مثبت — عشان كده خانات العبور **U** مش **P**.\n")

W("\n## ١٢. مؤقت مقابل مقرر\n\n")
W(f"- الـ{tot_all[S]+tot_all[X]} خانة اللي فيها قيمة كلها من `config/values/v0.7-shape.provisional.json` عند `{SHAPE_SHA}`، مش على `main`، والملف بيقول عن نفسه: «Nothing here is a decision of the owner's».\n")
W(f"- **{tot_all[S]} قيمة مؤقتة غير متنازع عليها + {tot_all[X]} متنازع عليها** (نوع عالم 7).\n")
W("- **عدد القيم المقررة على `main` = صفر من ٢٨.**\n")

W("\n## ١٣. تصحيح تعارض النسخة ١\n\n")
W("النسخة ١ قالت في مكان «195 كيان `state` + واحد `subsurface`» (وده معناه 196)، وفي مكان تاني «195 = 194 + 1». **الأولى غلط.** الصح: 195 كيان = 194 دولة + 1 مدفون، في `data/catalogue.csv` و`world/dummy-world.json` الاتنين.\n")

W("\n## ١٤. قرار المعيل ما غيّرش ولا خانة في الورقة\n\n")
W("قراره إن المعيل شخص جوه العالم بدور معيل أسرة، وإن الوكيل وحدة قرار مستمرة، وإن نفس الشخص ممكن يكون الوكيل في تكة معينة — **ما بيضيفش ولا بيغيّر خانة في الجدولين فوق**، لأنه عن الطبع والوكالة مش عن متطلبات العوالم. اللي بيتغير في عقد الرندر (§٣)، والهوية بين الطبقات والعوالم فضلت مفتوحة.\n")

W("\n## ١٥. حدود الورقة\n\n")
W("- مفيش كود، ومفيش قيمة اتخترعت، والأرقام كلها من `tools/gen_layers_sheet.py`.\n")
W("- الورقة مش قرار: كل خانة تتقفل بقرار بيقول قيمتها ومصدرها.\n")

open(os.path.join(HERE, "docs", "layers", "PE-LAYERS-1.md"), "w", encoding="utf-8").write(out.getvalue())
print(json.dumps({"cells": T, "states": tot_all, "layer_states": tot_layer, "hanging": hanging,
                  "tracked_total": len(ALL_TRACKED), "excluded": len(EXCLUDE), "searched": len(TRACKED),
                  "claim_occurrences": len(claim_occ),
                  "claim_classes": {CLASS_LABEL[k]: v for k, v in claim_classes.items()},
                  "decision_units": {"field_definitions": len(FIELDS), "applicability_rules": len(FIELDS),
                                     "cell_level": T, "compound": len(FIELDS)*2 + T}},
                 ensure_ascii=False))
