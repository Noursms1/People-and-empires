# -*- coding: utf-8 -*-
"""Builds PE-LAYERS-1 v5: one contract, three scopes, one state per cell.

Scope model (his ruling, 31 Dec 12:00):
  - general policy: nine render fields, defined once for the whole game (definition, applicability,
    evidence) -> 9 decisions, its own denominator;
  - local content: five fields (planets, stars, black holes, transport paths, back rooms) whose value is
    presence/existence per world -> 5 x 7 = 35 cells in the world matrix;
  - render event: four fields (camera angle, claim duration, witnesses, camera-explains) whose value is
    per image/claim/event -> not in the world matrix at all; 0 events exist today.
The three are never summed into one figure.
"""
import io, json, os, re, subprocess, collections

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "origin/main"
SHAPE_REF = "origin/preserve/v0.7-shape-provisional"
SHAPE_SHA = subprocess.check_output(["git", "rev-parse", SHAPE_REF], cwd=HERE, text=True).strip()
SHAPE = json.loads(subprocess.check_output(
    ["git", "show", f"{SHAPE_REF}:config/values/v0.7-shape.provisional.json"], cwd=HERE))
DEC = SHAPE["decided_by_the_record"]

WORLDS = [1, 2, 3, 4, 5, 6, 7]
TYPES = {1: "إقليم", 2: "إقليم", 3: "إقليم", 4: "إقليم", 5: "طبقة", 6: "إقليم", 7: "إطار"}

S, D, B, BD, U = "spec", "decided", "blank", "blank_dependent", "applicability_undecided"

REQ9 = [("type", "نوعها (إقليم / طبقة / إطار)"), ("who", "مين ساكنها"),
        ("needs", "كائناتها محتاجاه عشان تعيش"), ("cross", "شروط الدخول والعبور"),
        ("human", "دخول البشري"), ("cons", "القيود اللي بتتقدم على طبيعتها"),
        ("side", "عدد الحقول في الضلع"), ("depth", "العمق"), ("kind", "نوع الشبكة")]
LOCAL5 = [("planets", "كواكب بين الطبقات"), ("stars", "نجوم"), ("holes", "ثقوب سوداء"),
          ("paths", "مسارات نقل لحظية في مواضع ثابتة"), ("rooms", "غرف خلفية")]
EVENT4 = [("camera", "زاوية الكاميرا"), ("claim", "مدة المطالبة"), ("witness", "الشهود"),
          ("explain", "قاعدة: الكاميرا تشرح الحدث لما المطالبة تيجي من كائن غير أرضي")]

VOCAB = {
    "planets": ["كوكب", "كواكب", "planet", "planets"],
    "stars": ["نجم", "نجوم", "star", "stars"],
    "holes": ["ثقب أسود", "ثقوب سوداء", "black hole", "black holes"],
    "paths": ["نقل لحظي", "انتقال لحظي", "instantaneous", "teleport"],
    "rooms": ["غرفة خلفية", "غرف خلفية", "back room", "back rooms"],
    "camera": ["كاميرا", "camera", "زاوية الرؤية", "viewpoint"],
    "claim": ["مدة", "duration", "expiry", "صلاحية", "انتهاء"],
    "witness": ["شاهد", "شهود", "witness", "witnesses"],
    "explain": ["تشرح الحدث", "explain the event", "غير أرضي", "non-earthly"],
    "who": ["ساكن", "سكان", "يسكن", "inhabitant", "dweller"],
    "needs": ["محتاج", "احتياج", "متطلبات", "needs", "requires", "requirement"],
    "human": ["دخول", "بشري", "entry", "human"],
    "cons": ["قيد", "قيود", "constraint", "restriction", "prohibit"],
}
ALT_NAMES = {
    "planets": "جرم سماوي، مدار، قمر، فضاء، sky object, orbit, moon",
    "stars": "شمس، ضوء، سماء، sun, light, sky",
    "holes": "بوابة، هاوية، ابتلاع، portal, void, singularity",
    "paths": "بوابة، انتقال، مسار، طريق سريع، portal, gateway, fast travel",
    "rooms": "غرفة، مخبأ، غيب، hidden room, annex, chamber",
    "camera": "منظور، عين، عدسة، إطار الرؤية، perspective, lens, framing",
    "claim": "أجل، مهلة، صلاحية، انتهاء، deadline, window, validity, TTL",
    "witness": "حاضر، مراقب، شاهد عيان، observer, onlooker, recorder",
    "explain": "يشرح، يوضح، تعليق صوتي، narration, caption",
    "who": "قاطن، مقيم، ساكن، resident, occupant",
    "needs": "أساسيات، لوازم، شروط عيش، essentials, prerequisites",
    "human": "لاعب بشري، إنسان، player, person",
    "cons": "حدود، محظورات، ممنوعات، limits, bans",
}

BASE_FILES = [f for f in subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE],
                                                 cwd=HERE, text=True).split("\n") if f]
OURS = ["docs/layers/PE-LAYERS-1.md", "docs/layers/PE-RENDER-1.md",
        "docs/layers/PE-RENDER-1.sha256", "tools/gen_layers_sheet.py"]
ON_MAIN = [f for f in OURS if f in BASE_FILES]
SEARCHED = [f for f in BASE_FILES if f not in OURS]
AR = "\u0600-\u06FF"


def occurrences(term, files):
    pat = re.compile(("(?<![" + AR + "])(?:و|ف|ب|ك|ل|ال)?" + re.escape(term)) if not term.isascii()
                     else (r"(?i)\b" + re.escape(term) + r"\b"))
    out = []
    for f in files:
        try:
            txt = open(os.path.join(HERE, f), encoding="utf-8").read()
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue
        for m in pat.finditer(txt):
            out.append({"file": f, "line": txt.count("\n", 0, m.start()) + 1, "term": term,
                        "ctx": txt[max(0, m.start() - 28):m.end() + 28].replace("\n", " ")})
    return out


EVIDENCE, ALL_OCC = {}, {}
for k, terms in VOCAB.items():
    EVIDENCE[k] = {}
    for t in terms:
        o = occurrences(t, SEARCHED)
        EVIDENCE[k][t] = len(o)
        ALL_OCC.setdefault(k, []).extend(o)

CLASS_LABEL = {"build": "مدة البناء أو تنفيذ المشروع", "founding": "المدة التأسيسية",
               "delegation": "مدة التفويض", "adviser": "مدة مراجعة توصية المستشار",
               "training": "مدة التدريب", "other": "غير مصنّف"}


def class_of(o):
    c = o["ctx"]
    if o["term"].lower() == "duration": return "build"
    if "تأسيسي" in c or "نص المدة" in c or "المدة ثم" in c: return "founding"
    if "معروفة" in c: return "adviser"
    if "تدريب" in c: return "training"
    if "تفويض" in c: return "delegation"
    if "البناء" in c or "بمدة وعمالة" in c or "ومدة" in c or "تنفيذه" in c: return "build"
    return "other"


claim_occ = ALL_OCC["claim"]
claim_classes = collections.Counter(class_of(o) for o in claim_occ)
assert sum(claim_classes.values()) == len(claim_occ)

# ---- world matrix: 9 requirements + 5 local content = 14 fields x 7 = 98 cells ----
# D  = decided by his ruling (not a value from the shape file)
# S  = provisional value from the shape file, undisputed
# B  = blank: no value recorded for this row (established by reading the record, not by vocabulary)
# BD = blank and dependent on another cell
# U  = applicability undecided
# †  = modifier, not a state: a provisional value whose meaning is undecided
cells = {}
for w in WORLDS:
    region = w not in (5, 7)
    if w == 7:
        cells[(w, "type")] = (D, "إطار (قراره). ملاحظة: صف النوع في السجل المؤقت بيقول «إقليم» — خلاف مصدر اتحسم)")
        cells[(w, "cross")] = (D, "ينطبق كحد إطار: ممنوع إلا استثناء مسجل")
        cells[(w, "human")] = (D, "ينطبق كقاعدة حد: ممنوع إلا استثناء مسجل")
        cells[(w, "cons")] = (D, "ينطبق بقوة: مفيش لعب، ولا فتح، ولا بناء وكيل، ولا استخراج موارد")
    elif w == 5:
        cells[(w, "type")] = (S, TYPES[w])
        cells[(w, "cross")] = (U, "خريطة الطبقات والعوالم مفقودة: عبور عالم نوعه طبقة")
        cells[(w, "human")] = (B, "ينطبق كقاعدة دخول لمستوى، والقيمة لسه غير مقررة")
        cells[(w, "cons")] = (B, "")
    else:
        cells[(w, "type")] = (S, TYPES[w])
        cells[(w, "cross")] = (U, "خريطة الطبقات والعوالم مفقودة")
        cells[(w, "human")] = (B, "")
        cells[(w, "cons")] = (B, "")
    cells[(w, "who")] = (B, "")
    cells[(w, "needs")] = (BD, "معلّقة على «مين ساكنها»")
    for k in ("side", "depth", "kind"):
        key = {"side": "fields_per_side", "depth": "depth", "kind": "kind"}[k]
        val = str(DEC[key][str(w)])
        cells[(w, k)] = (S, val + " †") if w in (5, 7) else (S, val)
    for k, _ in LOCAL5:
        # a region is a place; whether a layer or a frame is a place for local content is unsettled
        cells[(w, k)] = (B, "") if region else (U, "وحدة «المكان» غير مقررة للطبقة والإطار")

FIELDS = [(k, lab, "req") for k, lab in REQ9] + [(k, lab, "loc") for k, lab in LOCAL5]
STATES = (S, D, B, BD, U)
T = len(FIELDS) * len(WORLDS)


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
assert sum(tot_all.values()) == T
layer_rows = [w for w in WORLDS if TYPES[w] == "طبقة"]
per_layer, tot_layer = counts(layer_rows)

# the 10 applicability-undecided, by reason
u_cells = [(w, k) for w in WORLDS for k, _, _ in FIELDS if cells[(w, k)][0] == U]
reason_a = [(w, k) for (w, k) in u_cells if k == "cross"]          # identity map missing
reason_b = [(w, k) for (w, k) in u_cells if k != "cross"]          # unit of place unsettled
assert len(reason_a) + len(reason_b) == len(u_cells) == tot_all[U]
dep = [(w, "needs") for w in WORLDS]

def cell_md(w, k):
    st, val = cells[(w, k)]
    if st in (S, D): return val
    if st == BD: return "— (معلّقة)"
    if st == U: return "غير مقرر"
    return "—"


def matrix(sel):
    o = io.StringIO()
    o.write("| # | الخانة | " + " | ".join(f"عالم {w}" for w in WORLDS) + " |\n")
    o.write("|---|---|" + "---|" * len(WORLDS) + "\n")
    i = 0
    for k, lab, kind in FIELDS:
        if kind != sel: continue
        i += 1
        o.write(f"| {i} | {lab} | " + " | ".join(cell_md(w, k) for w in WORLDS) + " |\n")
    return o.getvalue()


out = io.StringIO(); W = out.write
W("# PE-LAYERS-1 — ورقة متطلبات العوالم\n\n")
W("**الحالة:** ورقة متطلبات، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **النسخة:** ٦، ٣١ ديسمبر ٢٠٢٦.\n\n")
W("**التغيير في النسخة دي:** حالات الخانات بقت خمسة + معدّل، وحكم «الطبقة مش زي الإقليم» قفل انطباق أربع خانات **من غير ما يملأ قيمهم**.\n\n")

W("## ٠. النطاقات التلاتة\n\n")
W("| النطاق | الحقول | المقسوم عليه | العدد |\n|---|---|---|---|\n")
W("| سياسة عامة | التسعة كلهم | قرار لكل حقل (تعريف + انطباق + دليل) | **9** |\n")
W("| محتوى محلي | كواكب، نجوم، ثقوب سوداء، مسارات، غرف خلفية | خانة لكل مكان | **5 × 7 = 35** |\n")
W("| حدث رندر | زاوية الكاميرا، مدة المطالبة، الشهود، قاعدة الشرح | قيمة لكل حدث | **4 لكل حدث** (صفر حدث موجود) |\n\n")
W("**وممنوع تجميعهم.** ومصفوفة العوالم 14 حقل × 7 = **98 خانة**.\n")

W("\n## ١. الحالات: خمسة + معدّل\n\n")
W("| الحالة | معناها | الدليل |\n|---|---|---|\n")
W("| **مقرر** (D) | قرار من صاحب اللعبة، مش قيمة من سجل الشكل | نص الحكم |\n")
W("| **قيمة مؤقتة غير متنازع عليها** (S) | قيمة من سجل الشكل المؤقت | الملف + الهاش |\n")
W("| **فاضية** (B) | **مفيش قيمة مسجلة للصف** | **قراءة السجل**، مش عدّ مفردات |\n")
W("| **فاضية معلّقة** (BD) | فاضية، **ومعلّقة على خانة تانية** | الخانة الأم |\n")
W("| **غير مقرر الانطباق** (U) | مش معروف إذا كانت الخانة ليها معنى في الصف | — |\n")
W("| **† معدّل، مش حالة** | قيمة مؤقتة **ومعناها غير مقرر** | السؤال المعلّق |\n\n")
W("**تصحيحان في موديل الحالة:**\n\n")
W("1. **كان فيه حالة ناقصة: «مقرر».** الثلاثون اللي كانت كلها «مؤقتة» مكانوش كلهم كده: ٢٧ قيمة شكل غير متنازع عليها، وواحدة كانت متنازع عليها (نوع عالم 7) واتحسمت بقراره، وثلاثة **قرارات** مش قيم من ملف الشكل (حدود الإطار: العبور، دخول البشري، القيود).\n")
W("2. **الخنجر (†) بقى معدّل مش حالة.** «قيمة مؤقتة معناها غير مقرر» تركيبة، ولو اتحسبت حالة كانت هتكسر قاعدة «حالة واحدة لكل خانة». فالحالة بتفضل S، و† بتتحط جنبها كمعدّل معلن.\n")

W("\n## ٢. قناة المتطلبات — تسع خانات لكل عالم\n\n")
W(matrix("req"))
W("\n**مفتاح:** «غير مقرر» في خانات العبور = خريطة الطبقات والعوالم مفقودة. «— (معلّقة)» في «كائناتها محتاجاه» = مستنية «مين ساكنها». «†» = قيمة مؤقتة معناها غير مقرر (§٥).\n")

W("\n## ٣. المحتوى المحلي — خمس خانات لكل عالم\n\n")
W(matrix("loc"))
W("\n**الخمسة في العوالم ١–٤ و٦ فاضية** (الإقليم مكان، ومفيش قيمة مسجلة). **وفي عالم 5 وعالم 7 «غير مقرر»**، لأن **وحدة «المكان» نفسها مش مقررة** للطبقة والإطار: هل الطبقة مكان بيسجل فيه وجود كواكب؟ هل الإطار مكان أصلًا؟ المقسوم عليه 35 مثبت شكليًا، لكن الوحدة اللي بيتقاس بيها مش مقررة.\n")

W("\n## ٤. عالم 7 إطار — الأحكام\n\n")
W("| الخانة | الحكم | الحالة |\n|---|---|---|\n")
W("| النوع | **إطار** (قراره). صف النوع في السجل المؤقت بيقول «إقليم» — **خلاف مصدر اتحسم، مش خلاف قايم** | D |\n")
W("| مين ساكنها | ينطبق، والقيمة فاضية؛ سكانه ممنوع يتخترعوا | B |\n")
W("| كائناتها محتاجاه | معلّقة على السكان | BD |\n")
W("| دخول البشري | ينطبق كقاعدة حد: ممنوع إلا استثناء مسجل | D |\n")
W("| القيود | ينطبق بقوة: مفيش لعب، ولا فتح، ولا بناء وكيل، ولا استخراج موارد | D |\n")
W("| العبور ليه | ينطبق كحد إطار، مش عبور طبقة عادي: ممنوع إلا استثناء | D |\n")
W("| الضلع/العمق/الشبكة | قيم مؤقتة، معناها غير مقرر | S † |\n")

W("\n## ٥. الأسئلة المعلّقة على الضلع والعمق والشبكة\n\n")
W("**ست خانات** (عالم 5 وعالم 7) شايلة †. السؤال المطروح على كل واحدة: هل القيمة دي **أبعاد تمثيل**، ولا **سعة عبور/مجلس**، ولا **بقايا قالب إقليم**؟ لحد ما يتقرر، القيمة مؤقتة **ومعناها مجهول**، وممنوع تُستخدم في أي مطالبة.\n")

W("\n## ٦. البحث: نطاقه، وحدوده\n\n")
W(f"- **الأساس:** `{BASE}` عند `15dcaac`، `git ls-tree -r --name-only` = **{len(BASE_FILES)} ملف**، وملفاتنا عليه **{len(ON_MAIN)}**، فالمتحرّش فيه **{len(SEARCHED)}**.\n")
W("- **المفردات بتثبت وجود الكلمة، مش غياب قيمة.** فحالة «فاضية» **دليلها قراءة السجل** (مفيش حقل ولا قيمة للصف)، **مش عدّ المفردات**. والنسخة ٥ كانت بتقول إن البحث «غطّى» الخانة — وده اتشال.\n")
W("- **والمفردات البديلة في §٧ لسه ما اتبحثتش.** يعني «فاضية» معناها «مفيش قيمة مسجلة»، **ومش** «المفهوم مش موجود بأي اسم تاني».\n\n")
W("| الخانة | المفردات المتحرّش فيها | نتائج |\n|---|---|---|\n")
for k, lab, _ in FIELDS + [(k, lab, "ev") for k, lab in EVENT4]:
    if k not in EVIDENCE: continue
    ev = EVIDENCE[k]
    W(f"| {lab} | {'، '.join(ev.keys())} | " + " · ".join(f"{t}: {n}" for t, n in ev.items()) + " |\n")

W(f"\n**مدة المطالبة:** {len(claim_occ)} تكرار، والتصنيف في الملحق تحت. مفيش ولا واحد مدة مطالبة.\n\n")
W("| الصنف | العدد |\n|---|---|\n")
for cls in ("build", "founding", "delegation", "adviser", "training", "other"):
    W(f"| {CLASS_LABEL[cls]} | {claim_classes.get(cls, 0)} |\n")
W(f"| **الإجمالي** | **{sum(claim_classes.values())}** |\n\n")

W("### ملحق: كل تكرار\n\n")
W("| # | الملف:السطر | المفردة | الصنف |\n|---|---|---|---|\n")
for i, o in enumerate(sorted(claim_occ, key=lambda x: (x["file"], x["line"])), start=1):
    W(f"| {i} | `{o['file']}:{o['line']}` | {o['term']} | {CLASS_LABEL[class_of(o)]} |\n")

W("\n## ٧. أسماء بديلة — لسه ما اتبحثتش\n\n")
W("| الخانة | أسماء بديلة (بحث مطلوب، **مش** بحث تم) |\n|---|---|\n")
for k in [k for k, _ in LOCAL5] + [k for k, _ in EVENT4] + ["who", "needs", "human", "cons"]:
    W(f"| {k} | {ALT_NAMES[k]} |\n")

W("\n## ٨. العدّ\n\n")
W(f"**14 حقل × 7 = {T} خانة عالم.**\n\n")
W("| العالم | النوع | D مقرر | S مؤقتة | B فاضية | BD فاضية معلّقة | U غير مقرر |\n|---|---|---|---|---|---|---|\n")
for w in WORLDS:
    c = per_all[w]
    W(f"| {w} | {TYPES[w]}{' (متنازع مصدره)' if w == 7 else ''} | {c[D]} | {c[S]} | {c[B]} | {c[BD]} | {c[U]} |\n")
W(f"| **الإجمالي** | — | **{tot_all[D]}** | **{tot_all[S]}** | **{tot_all[B]}** | **{tot_all[BD]}** | **{tot_all[U]}** |\n\n")
W(f"**بالمقسوم عليه ({T}):** {tot_all[D]} مقرر ({100*tot_all[D]/T:.1f}٪)، {tot_all[S]} مؤقتة ({100*tot_all[S]/T:.1f}٪)، {tot_all[B]} فاضية ({100*tot_all[B]/T:.1f}٪)، {tot_all[BD]} فاضية معلّقة ({100*tot_all[BD]/T:.1f}٪)، {tot_all[U]} غير مقرر الانطباق ({100*tot_all[U]/T:.1f}٪).\n\n")
W(f"**بالمقسوم عليه (14 خانة على عالم 5، الصف الوحيد «طبقة»):** {tot_layer[D]} مقرر، {tot_layer[S]} مؤقتة، {tot_layer[B]} فاضية، {tot_layer[BD]} معلّقة، {tot_layer[U]} غير مقرر.\n\n")
W(f"**ومعدّل † على {sum(1 for w in WORLDS for k,_,_ in FIELDS if '†' in str(cells[(w,k)][1]))} خانات**، مش حالة.\n")

W("## ٩. الـ16 «غير مقرر»، بالسبب\n\n")
W("| السبب | الخانات | العدد | الطريق للقفل |\n|---|---|---|---|\n")
W(f"| **أ) خريطة الطبقات والعوالم مفقودة** | العبور في العوالم {', '.join(str(w) for w, k in reason_a)} | **{len(reason_a)}** | خريطة هوية |\n")
W(f"| **ب) وحدة «المكان» غير مقررة** للطبقة والإطار | المحتوى المحلي في عالم 5 وعالم 7 | **{len(reason_b)}** | قرار: هل الطبقة مكان؟ هل الإطار مكان؟ |\n")
W(f"| **الإجمالي** | — | **{len(u_cells)}** | — |\n\n")
W("**والأربع بتوع عالم 5 (ساكنها/محتاجاه/دخول البشري/القيود) خرجوا من U:** حكمه إن الطبقة **مش** زي الإقليم قفل **انطباقهم**، مش قيمهم. فبقوا B (وBD للمحتاجاه). والعبور في عالم 5 فضل U لأن مشكلته هوية المضيف مش اللعب.\n")

W("\n## ١٠. عدد القرارات\n\n")
W("| النطاق | الوحدة | العدد |\n|---|---|---|\n")
W("| سياسة عامة | قرار لكل حقل | 9 |\n")
W(f"| مصفوفة العوالم | قرار لكل خانة | {T} |\n")
W("| حدث رندر | قرار لكل حدث | 0 حدث موجود |\n")

W("\n## ١١. مؤقت مقابل مقرر\n\n")
W(f"- **مقرر بقراره: {tot_all[D]} خانة** (نوع عالم 7، وحدوده التلاتة).\n")
W(f"- **مؤقت من سجل الشكل: {tot_all[S]} خانة** عند `{SHAPE_SHA}`، والملف بيقول «Nothing here is a decision of the owner's».\n")
W("- **الخلاف الواحد** (نوع عالم 7 بين «إقليم» في صف النوع و«إطار» في جملة النوع) **اتحسم لصالح «إطار»**، وبيفضل مسجل كملاحظة على الخانة، ومش بيتحسب كخلاف قايم.\n")

W("\n## ١٢. حدود الورقة\n\n")
W("- مفيش كود، ومفيش قيمة اتخترعت، والأرقام من `tools/gen_layers_sheet.py`.\n")

open(os.path.join(HERE, "docs", "layers", "PE-LAYERS-1.md"), "w", encoding="utf-8").write(out.getvalue())
print(json.dumps({"world_cells": T, "states": tot_all, "layer_states": tot_layer,
                  "u_reason_a": len(reason_a), "u_reason_b": len(reason_b),
                  "dagger_cells": sum(1 for w in WORLDS for k,_,_ in FIELDS if '†' in str(cells[(w,k)][1])),
                  "base_files": len(BASE_FILES), "searched": len(SEARCHED),
                  "claim_occurrences": len(claim_occ)}, ensure_ascii=False))
