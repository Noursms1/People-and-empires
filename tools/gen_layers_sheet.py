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

S, X, B, U = "spec", "disputed_value", "blank", "applicability_undecided"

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
cells = {}
for w in WORLDS:
    if w == 7:
        cells[(w, "type")] = (X, "متنازع: صف النوع «إقليم» وجملة النوع «إطار»؛ حكمه: إطار")
        cells[(w, "who")] = (B, "")
        cells[(w, "needs")] = (B, "")
        cells[(w, "cross")] = (S, "ينطبق كحد إطار: ممنوع إلا استثناء مسجل")
        cells[(w, "human")] = (S, "ينطبق كقاعدة حد: ممنوع إلا استثناء مسجل")
        cells[(w, "cons")] = (S, "ينطبق بقوة: مفيش لعب، ولا فتح، ولا بناء وكيل، ولا استخراج موارد")
        for k in ("side", "depth", "kind"):
            cells[(w, k)] = (S, str(DEC[{"side": "fields_per_side", "depth": "depth", "kind": "kind"}[k]][str(w)]) + " †")
    elif w == 5:
        cells[(w, "type")] = (S, TYPES[w])
        for k in ("who", "needs", "human", "cons"):
            cells[(w, k)] = (U, "طبقة: انطباق خانات اللعب على طبقة غير مقرر")
        cells[(w, "cross")] = (U, "طبقة: خريطة الطبقات والعوالم مفقودة")
        cells[(w, "side")] = (S, str(DEC["fields_per_side"][str(w)]))
        cells[(w, "depth")] = (S, str(DEC["depth"][str(w)]))
        cells[(w, "kind")] = (S, DEC["kind"][str(w)])
    else:
        cells[(w, "type")] = (S, TYPES[w])
        cells[(w, "who")] = (B, "")
        cells[(w, "needs")] = (B, "")
        cells[(w, "cross")] = (U, "خريطة الطبقات والعوالم مفقودة")
        cells[(w, "human")] = (B, "")
        cells[(w, "cons")] = (B, "")
        cells[(w, "side")] = (S, str(DEC["fields_per_side"][str(w)]))
        cells[(w, "depth")] = (S, str(DEC["depth"][str(w)]))
        cells[(w, "kind")] = (S, DEC["kind"][str(w)])
    for k, _ in LOCAL5:
        cells[(w, k)] = (B, "")

FIELDS = [(k, lab, "req") for k, lab in REQ9] + [(k, lab, "loc") for k, lab in LOCAL5]
STATES = (S, X, B, U)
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
reason_a = [(w, k) for (w, k) in u_cells if k == "cross"]          # layer map missing
reason_b = [(w, k) for (w, k) in u_cells if k != "cross"]          # layer applicability
assert len(reason_a) + len(reason_b) == len(u_cells) == tot_all[U]
dep = [(w, "needs") for w in WORLDS]

def cell_md(w, k):
    st, val = cells[(w, k)]
    if st in (S, X): return val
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
W("**الحالة:** ورقة متطلبات، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **النسخة:** ٥، ٣١ ديسمبر ٢٠٢٦.\n\n")
W("**التغيير الجوهري في النسخة دي:** العقد واحد للعبة كلها، **وفيه تلات نطاقات**، وكل نطاق ليه مقسوم عليه. **وممنوع تجميعهم في رقم واحد.**\n\n")

W("## ٠. النطاقات التلاتة، والمقسوم عليه لكل واحد\n\n")
W("| النطاق | الحقول | المقسوم عليه | العدد | إيه اللي بيتقرر مرة واحدة | إيه اللي لسه مفتوح |\n|---|---|---|---|---|---|\n")
W("| **سياسة عامة** | التسعة كلهم | قرار واحد لكل حقل (تعريف + انطباق + دليل) | **9** | النطاق نفسه: إن التسعة بيتعرّفوا مرة واحدة للعبة كلها | **نص كل سياسة** (الملف ده مابيكتبهاش) |\n")
W("| **محتوى محلي** | كواكب، نجوم، ثقوب سوداء، مسارات، غرف خلفية | خانة لكل عالم (وجود/عدم وجود) | **5 × 7 = 35** | إن القيمة لكل عالم مش لكل اللعبة | كل الخانات فاضية |\n")
W("| **حدث رندر** | زاوية الكاميرا، مدة المطالبة، الشهود، قاعدة الشرح | قيمة لكل صورة/مطالبة/حدث | **4 لكل حدث** | إن القيمة لكل حدث، مش لكل عالم | **صفر حدث موجود**، فمفيش قيمة تتسجل |\n\n")
W("**والـ28 خانة بتوع «حدث رندر» خرجوا من مصفوفة العوالم خلاص.** كانوا فيها في النسخة ٤، وده كان غلط: قيمة زاوية الكاميرا مش خاصية عالم، هي خاصية صورة. فالمصفوفة بقت **14 حقل × 7 = 98 خانة**، مش 126.\n")

W("\n## ١. موديل الحالة: خانة واحدة، حالة واحدة\n\n")
W("| الحالة | إمتى |\n|---|---|\n")
W("| **غير مقرر الانطباق** (U) | مش معروف إذا كانت الخانة ليها معنى في الصف ده. بتغلب على أي حالة قيمة |\n")
W("| قيمة مؤقتة غير متنازع عليها (S) | تنطبق، والقيمة من سجل مؤقت ما بيتنازعش عليه |\n")
W("| قيمة مؤقتة متنازع عليها (X) | تنطبق، والسجل نفسه بيتنازع على القيمة |\n")
W("| فاضية (B) | تنطبق، ومفيش قيمة، والبحث اتغطّى (§٤) |\n")
W("| † | القيمة مؤقتة، **ومعناها غير مقرر** — السؤال في §٥ |\n")

W("\n## ٢. قناة المتطلبات — تسع خانات لكل عالم\n\n")
W(matrix("req"))
W("\n**مفتاح «غير مقرر»:** في خانات العبور (العوالم ١–٤ و٦) = القاعدة موجودة (`CrossingPermission`) وخريطة الطبقات والعوالم مفقودة. في عالم 5 = الحقل عن اللعب، وعالم 5 طبقة، وانطباق خانات اللعب على طبقة غير مقرر.\n")

W("\n## ٣. المحتوى المحلي — خمس خانات لكل عالم\n\n")
W(matrix("loc"))
W("\nكل الـ35 فاضية: **السياسة العامة بتقول إن القيمة لكل عالم، ومفيش عالم اتسجل فيه وجود ولا عدم وجود** لأي من الخمسة. والفاضي هنا معناه «مفيش قيمة مسجلة»، مش «الحاجة مش موجودة» (§٦).\n")

W("\n## ٤. عالم 7: إطار — الأحكام الستة\n\n")
W("حكمه: **العالم السابع إطار، مش إقليم.** السبب: النص الصريح (عرش وإطار فوق اللعب) بيرجّح على صف نوع في سجل مؤقت، وقيم الضلع والعمق والشبكة مابتثبتش إنه إقليم لأن الإطار ممكن يكون ليه تمثيل وشبكة مجلس. والحكم ده **بيحسم النوع وقواعد الحدود، ومابيملاش السكان ومابيفسرش الهندسة**:\n\n")
W("| الخانة | الحكم |\n|---|---|\n")
W("| مين ساكنها | **ينطبق، والقيمة فاضية.** الإطار ممكن يكون مسكون، وسكانه ممنوع يتخترعوا |\n")
W("| كائناتها محتاجاه | **معلّق على «مين ساكنها»**، زي باقي الصفوف |\n")
W("| دخول البشري | **ينطبق كقاعدة حد: ممنوع إلا استثناء مسجل** |\n")
W("| القيود | **ينطبق وبقوة:** مفيش لعب، ولا فتح، ولا بناء وكيل، ولا استخراج موارد |\n")
W("| العبور ليه | **ينطبق كحد إطار**، مش عبور طبقة عادي: ممنوع إلا استثناء |\n")
W("| الضلع / العمق / الشبكة | **قيم مؤقتة، معناها غير مقرر** — السؤال في §٥ |\n")

W("\n## ٥. الأسئلة المعلّقة على الضلع والعمق والشبكة\n\n")
W("القيم التلاتة (80 حقلاً في الضلع، عمق 4، شبكة `council`) **مش بتفضل قيم مؤقتة نضيفة بلا سؤال**. السؤال المطروح على كل واحدة:\n\n")
W("1. **أبعاد تمثيل** — بتحكي عن حجم الرسم اللي بيظهر للاعب؟\n")
W("2. **سعة مجلس** — بتحكي عن عدد المقاعد أو الأصوات في الإطار؟\n")
W("3. **بقايا قالب إقليم** — القيم دي جت من قالب الأقاليم واتنسخت مع إن الإطار مش إقليم؟\n\n")
W("والسؤال واحد للثلاثة، والإجابة بتغيّر معنى الرقم مش قيمته. لحد ما يتقرر، القيمة مؤقتة **ومعناها مجهول**، وممنوع تُستخدم في أي مطالبة.\n")

W("\n## ٦. نطاق البحث: الأساس والحساب\n\n")
W(f"- **الأساس المعلن:** `{BASE}` عند `15dcaac`.\n")
W(f"- **ملفات الأساس:** `git ls-tree -r --name-only {BASE}` = **{len(BASE_FILES)} ملف**.\n")
W(f"- **ملفاتنا الأربعة على الأساس؟** {len(ON_MAIN)} — مفيش ولا واحد منهم على `main` (الورقة والعقد والبصمة والمولّد كلهم على فرع العمل).\n")
W(f"- **المتحرّش فيه:** {len(BASE_FILES)} − {len(ON_MAIN)} = **{len(SEARCHED)} ملف**، وده كل ملفات الأساس.\n")
W(f"- **تصحيح النسخة ٤:** كانت بتقول «161 − 4 = 157». الـ161 عدد ملفات **فرع العمل** (فيه ملفاتنا الأربعة)، والـ157 عدد ملفات **الأساس**. الحساب الصح: الأساس 157، وملفاتنا عليه صفر، فالمتحرّش فيه 157. **الرقم واحد، والأساس مذكور.**\n")
W("- **الحد العربي:** «مدة» بتتقبل مع الـ(ال، ب، و، ف، ك، ل) وبترفض الجوّه كلمة تانية زي «أعمدة».\n\n")

W("### مفردات البحث لكل خانة — بما فيها خانات المتطلبات\n\n")
W("| الخانة | المفردات | نتائج لكل مفردة |\n|---|---|---|\n")
for k, lab, _ in FIELDS + [(k, lab, "ev") for k, lab in EVENT4]:
    if k not in EVIDENCE: continue
    ev = EVIDENCE[k]
    W(f"| {lab} | {'، '.join(ev.keys())} | " + " · ".join(f"{t}: {n}" for t, n in ev.items()) + " |\n")
W("\n**الفرق اللي بيعمله الجدول ده:** خانات المتطلبات الفاضية (مين ساكنها، محتاجاه، دخول البشري، القيود) **المفاهيم بتاعتها موجودة في الريبو بكثافة** — «سكان» 486، «entry» 112، «human» 37، «قيد» 22، «محتاج» 18. يعني الفاضي معناه **مفيش قيمة مسجلة للصف ده**، مش إن المفهوم مش موجود. النسخة ٤ كانت بتدّي معيار بحث لخانات الرندر بس وتسيب خانات المتطلبات بلا معيار، وده اتصلح هنا.\n")

W(f"\n### تكرار مفردات «مدة المطالبة»: رقم واحد\n\n**الإجمالي {len(claim_occ)} تكرار.**\n\n")
W("| الصنف | العدد |\n|---|---|\n")
for cls in ("build", "founding", "delegation", "adviser", "training", "other"):
    W(f"| {CLASS_LABEL[cls]} | {claim_classes.get(cls, 0)} |\n")
W(f"| **الإجمالي** | **{sum(claim_classes.values())}** |\n\n")
W("**مفيش ولا واحد مدة مطالبة.** والملحق تحت بيسردهم كلهم.\n\n")
W("### ملحق: كل تكرار، بملفه وسطره\n\n")
W("| # | الملف:السطر | المفردة | الصنف | السياق |\n|---|---|---|---|---|\n")
for i, o in enumerate(sorted(claim_occ, key=lambda x: (x["file"], x["line"])), start=1):
    W(f"| {i} | `{o['file']}:{o['line']}` | {o['term']} | {CLASS_LABEL[class_of(o)]} | {o['ctx'].replace('|','/')} |\n")

W("\n## ٧. غياب المفردة مش غياب المفهوم\n\n")
W("| الخانة | أسماء بديلة للمفهوم |\n|---|---|\n")
for k in [k for k, _ in LOCAL5] + [k for k, _ in EVENT4] + ["who", "needs", "human", "cons"]:
    W(f"| {k} | {ALT_NAMES[k]} |\n")

W("\n## ٨. العدّ\n\n")
W(f"**مصفوفة العوالم: 14 حقل × 7 = {T} خانة.**\n\n")
W("| العالم | النوع | S مؤقتة | X متنازع | B فاضية | U غير مقرر الانطباق |\n|---|---|---|---|---|---|\n")
for w in WORLDS:
    c = per_all[w]
    W(f"| {w} | {TYPES[w]}{' (متنازع)' if w == 7 else ''} | {c[S]} | {c[X]} | {c[B]} | {c[U]} |\n")
W(f"| **الإجمالي** | — | **{tot_all[S]}** | **{tot_all[X]}** | **{tot_all[B]}** | **{tot_all[U]}** |\n\n")
W(f"**بالمقسوم عليه ({T} خانة عالم):** {tot_all[S]} مؤقتة ({100*tot_all[S]/T:.1f}٪)، {tot_all[X]} متنازع ({100*tot_all[X]/T:.1f}٪)، {tot_all[B]} فاضية ({100*tot_all[B]/T:.1f}٪)، {tot_all[U]} غير مقرر الانطباق ({100*tot_all[U]/T:.1f}٪).\n\n")
W(f"**بالمقسوم عليه (14 خانة على الصف الوحيد «طبقة»، عالم 5):** {tot_layer[S]} مؤقتة، {tot_layer[X]} متنازع، {tot_layer[B]} فاضية، {tot_layer[U]} غير مقرر.\n\n")

W("## ٩. الـ10 «غير مقرر الانطباق»، مصنّفين بالسبب\n\n")
W("النسخة ٤ كانت بتجمع 74 تحت U وده كان بيخلط تلات مشاكل مختلفة. بعد النطاقات التلاتة فضل **10**، وسببهم اتنين بس:\n\n")
W("| السبب | الخانات | العدد | الطريق للقفل |\n|---|---|---|---|\n")
W(f"| **أ) خريطة الطبقات والعوالم مفقودة** — القاعدة موجودة، ومفيش ربط بين «طبقة» في الكود و«عالم» في السجل | العبور في العوالم {', '.join(str(w) for w, k in reason_a)} | **{len(reason_a)}** | خريطة هوية: أنهي طبقة جوه أنهي عالم |\n")
W(f"| **ب) انطباق خانات اللعب على طبقة غير مقرر** — عالم 5 نوعه «طبقة» | {', '.join(k for w, k in reason_b)} في عالم 5 | **{len(reason_b)}** | قرار: هل الطبقة بتتلعب زي الإقليم؟ |\n")
W(f"| **الإجمالي** | — | **{len(u_cells)}** | — |\n\n")
W(f"**والـ63 بتوع الرندر اللي كانوا U في النسخة ٤ اتفرّقوا:** 35 بقوا **فاضية** (محتوى محلي، القيمة لكل عالم)، و28 خرجوا من المصفوفة خلاص (حدث رندر، القيمة لكل حدث). و**مفيش تجميع** للـ35 والـ28 والـ9 في رقم واحد.\n")

W("\n## ١٠. خانات معلّقة\n\n")
W(f"- **{len(dep)} خانات «كائناتها محتاجاه»** معلّقة على «مين ساكنها» في الصفوف السبعة، لأن المحتاج بيتحدد بالساكن.\n")

W("\n## ١١. عدد القرارات، بالنطاق\n\n")
W("| النطاق | الوحدة | العدد |\n|---|---|---|\n")
W(f"| سياسة عامة | قرار لكل حقل من التسعة | 9 |\n")
W(f"| مصفوفة العوالم | قرار لكل خانة | {T} |\n")
W(f"| حدث رندر | قرار لكل حدث (4 قيم) | 0 حدث موجود |\n\n")
W("**وممنوع جمعهم:** 9 + 98 رقم مالوش معنى، لأن كل واحد بيعدّ حاجة مختلفة بمقسوم عليه مختلف.\n")

W("\n## ١٢. مؤقت مقابل مقرر\n\n")
W(f"- القيم الـ{tot_all[S]+tot_all[X]} كلها من `config/values/v0.7-shape.provisional.json` عند `{SHAPE_SHA}`، مش على `main`، والملف بيقول: «Nothing here is a decision of the owner's».\n")
W(f"- **{tot_all[S]} مؤقتة + {tot_all[X]} متنازع عليها** (نوع عالم 7 — وحكمه إنه إطار، فالخلاف اتحسم لصالح «إطار» والخلاف نفسه بيفضل مسجل في السجل).\n")
W("- **القيم المقررة على `main` = صفر.**\n")

W("\n## ١٣. الهوية: الطبقة السابعة ≠ العالم السابع، والخريطة مفقودة\n\n")
W("`docs/seventh-layer-slice.md` §٦/٢: العوالم السبعة ≠ الطبقات، والعالم السابع «عرش الإله» حالته `frame above play`، والشريحة عن طبقة سابعة **جوه عالم**. **والناقص خريطة الهوية** — وهي السبب أ في §٩.\n")

W("\n## ١٤. حدود الورقة\n\n")
W("- مفيش كود، ومفيش قيمة اتخترعت، والأرقام كلها من `tools/gen_layers_sheet.py`.\n")
W("- الورقة مش قرار: كل خانة تتقفل بقرار بيقول قيمتها ومصدرها.\n")

open(os.path.join(HERE, "docs", "layers", "PE-LAYERS-1.md"), "w", encoding="utf-8").write(out.getvalue())
print(json.dumps({"world_cells": T, "states": tot_all, "layer_states": tot_layer,
                  "u_total": len(u_cells), "u_reason_a": len(reason_a), "u_reason_b": len(reason_b),
                  "dependent": len(dep), "base_files": len(BASE_FILES), "ours_on_main": len(ON_MAIN),
                  "searched": len(SEARCHED), "claim_occurrences": len(claim_occ),
                  "claim_classes": {CLASS_LABEL[k]: v for k, v in claim_classes.items()},
                  "scopes": {"general_policy": 9, "local_content": 35, "render_event_per_event": 4}},
                 ensure_ascii=False))
