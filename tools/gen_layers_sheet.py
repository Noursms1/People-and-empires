# -*- coding: utf-8 -*-
"""Builds PE-LAYERS-1 v7: one contract, three scopes, one state per cell, two declared modifiers.

Scope model (his ruling, 31 Dec 12:00):
  - general policy: nine render fields, defined once for the whole game (definition, applicability,
    evidence) -> 9 decisions, its own denominator;
  - local content: five fields (planets, stars, black holes, transport paths, back rooms) whose value is
    presence/existence per world -> 5 x 7 = 35 cells in the world matrix;
  - render event: four fields (camera angle, claim duration, witnesses, camera-explains) whose value is
    per image/claim/event -> not in the world matrix at all; 0 events exist today.
The three are never summed into one figure.

The place ruling (his, 31 Dec 12:14), which is an applicability ruling and not a value:
  - a layer IS a containing place: a level with an inside and an outside, inhabitants, entry and local
    content, with playable places inside it, but not a region -> world 5's five local-content cells apply
    and stay blank, each carrying his note on how that item means inside a level;
  - a frame is a CONTENT place: no. It is a boundary and a representation locus, not a space inhabited by
    planets, rooms and paths -> world 7's five cells are does-not-apply by decision, a settled
    applicability ruling distinct from undecided. An image may represent a frame and surround it with
    stars, but that is a claim or a render assumption, never a local content value recorded inside it.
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

S, D, B, BD, U, DNA = ("spec", "decided", "blank", "blank_dependent", "applicability_undecided",
                       "does_not_apply")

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
# DNA= does not apply, by his decision (a settled applicability ruling, not an undecided one)
# †  = modifier, not a state: a provisional value whose meaning is undecided
# ⧗  = modifier, not a state: a blank whose value hangs on another cell (the needs cells)
LAYER_LOCAL_NOTE = {
    "planets": "الكواكب بين الطبقات **علاقة بين المستويات**، مش جسم جوه الطبقة؛ فالخانة فاضية والمطلوب علاقة، والقيمة لسه مش مقررة",
    "stars": "النجوم **مظهر من المستوى** اللي بيتشاف منه، مش جسم جوه الطبقة؛ فاضية والقيمة لسه مش مقررة",
    "holes": "الثقوب السوداء **مظهر من المستوى** كمان، مش جسم جوه الطبقة؛ فاضية والقيمة لسه مش مقررة",
    "paths": "مسارات النقل اللحظي **محتوى احتواء حقيقي** جوه الطبقة، فتنطبق؛ فاضية والقيمة لسه مش مقررة",
    "rooms": "الغرف الخلفية **محتوى احتواء حقيقي** جوه الطبقة، فتنطبق؛ فاضية والقيمة لسه مش مقررة",
}
FRAME_LOCAL_NOTE = ("**لا ينطبق بقراره:** الإطار حدّ وموضع تمثيل، مش مكان بيتسكن؛ "
                    "والصورة ممكن تمثّله وتحوطه بنجوم، لكن ده **مطالبة أو افتراض رندر**، "
                    "مش قيمة محتوى محلي مسجلة جوه الإطار")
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
        # a region is a place; a layer is a containing place (his ruling), a frame is not a place at all
        if region:
            cells[(w, k)] = (B, "")
        elif w == 5:
            cells[(w, k)] = (B, LAYER_LOCAL_NOTE[k])
        else:
            cells[(w, k)] = (DNA, FRAME_LOCAL_NOTE)

FIELDS = [(k, lab, "req") for k, lab in REQ9] + [(k, lab, "loc") for k, lab in LOCAL5]
STATES = (S, D, B, BD, U, DNA)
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
reason_b = [(w, k) for (w, k) in u_cells if k != "cross"]          # unit of place unsettled (now zero)
assert len(reason_a) + len(reason_b) == len(u_cells) == tot_all[U]
dep = [(w, "needs") for w in WORLDS]

def cell_md(w, k):
    st, val = cells[(w, k)]
    if st in (S, D): return val
    if st == BD: return "— (معلّقة ⧗)"
    if st == U: return "غير مقرر"
    if st == DNA: return "لا ينطبق (قرار)"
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
dagger = sum(1 for w in WORLDS for k, _, _ in FIELDS if "†" in str(cells[(w, k)][1]))
W("# PE-LAYERS-1 — ورقة متطلبات العوالم\n\n")
W("**الحالة:** ورقة متطلبات، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **النسخة:** ٨، ٣١ ديسمبر ٢٠٢٦.\n\n")
W("**التغيير في النسخة دي:** وحدة المحتوى المحلي اتحسمت لصالح **صف العالم** (وكانت معرّفة «لكل مكان» ومحسوبة 5×7 — تناقض)، وخانة العبور اتفصلت لسؤالين، وحكم المكان دخل كحالة انطباق مقررة (الطبقة حاوية، الإطار مش مكان).\n\n")

W("## ٠. النطاقات التلاتة\n\n")
W("| النطاق | الحقول | المقسوم عليه | العدد |\n|---|---|---|---|\n")
W("| سياسة عامة | التسعة كلهم | قرار لكل حقل (تعريف + انطباق + دليل) | **9** |\n")
W("| محتوى الصف | كواكب، نجوم، ثقوب سوداء، مسارات، غرف خلفية | خانة لكل **صف عالم** | **5 × 7 = 35** |\n")
W("| حدث رندر | زاوية الكاميرا، مدة المطالبة، الشهود، قاعدة الشرح | قيمة لكل حدث | **4 لكل حدث** (صفر حدث موجود) |\n\n")
W("**وممنوع تجميعهم.** ومصفوفة العوالم 14 حقل × 7 = **98 خانة**.\n\n")
W("**والمقسوم عليه 7 هنا = صفوف العوالم**، والعوالم السبعة **مقررة** («الكون السبعة عوالم: مقرر في 27 ديسمبر 2026» — `docs/life-plan-design.md:317`). **وده مش عدد الطبقات:** عدد الطبقات **رقم غير مقرر** (`docs/life-plan-design.md:433`)، وخريطة الهوية هي اللي بتحمله مش الورقة دي.\n")

W("\n## ١. الحالات: خمسة + معدّلين معلنين\n\n")
W("| الحالة | معناها | الدليل |\n|---|---|---|\n")
W("| **مقرر** (D) | قرار من صاحب اللعبة، مش قيمة من سجل الشكل | نص الحكم |\n")
W("| **قيمة مؤقتة غير متنازع عليها** (S) | قيمة من سجل الشكل المؤقت | الملف + الهاش |\n")
W("| **فاضية** (B) | **مفيش قيمة مسجلة للصف** | **قراءة السجل**، مش عدّ مفردات |\n")
W("| **غير مقرر الانطباق** (U) | مش معروف إذا كانت الخانة ليها معنى في الصف | — |\n")
W("| **لا ينطبق** (DNA) | **الانطباق مقرر: مالهاش معنى في الصف ده** — حكم، مش سؤال مفتوح | نص الحكم |\n")
W("| **† معدّل ١** | قيمة مؤقتة **ومعناها غير مقرر** | السؤال المعلّق |\n")
W("| **⧗ معدّل ٢** | فاضية **ومعلّقة على خانة تانية** | الخانة الأم |\n\n")
W("**وتلات تصحيحات في موديل الحالة:**\n\n")
W("1. **كان فيه حالة ناقصة: «مقرر».** الثلاثون اللي كانت كلها «مؤقتة» مكانوش كلهم كده: ٢٧ قيمة شكل غير متنازع عليها، وواحدة كانت متنازع عليها (نوع عالم 7) واتحسمت بقراره، وثلاثة **قرارات** مش قيم من ملف الشكل (حدود الإطار: العبور، دخول البشري، القيود).\n")
W("2. **الخنجر (†) بقى معدّل مش حالة.** «قيمة مؤقتة معناها غير مقرر» تركيبة، ولو اتحسبت حالة كانت هتكسر قاعدة «حالة واحدة لكل خانة». فالحالة بتفضل S، و† بتتحط جنبها كمعدّل معلن، و**الخانات دي ستة ومعلنة في العدّ** فمش مخبية جوه الـ27.\n")
W("3. **«لا ينطبق» رجعت للموديل كحالة انطباق مقررة.** كانت غايبة، فخمس خانات الإطار كانت بتتحسب «غير مقرر» وهي محسومة: **الإطار مش مكان**، فمحتواه المحلي مالوش معنى أصلًا. والفرق عن U إن U سؤال مفتوح وDNA حكم اتقال.\n")
W("**والمعدّل التاني (⧗):** سطر «فاضية معلّقة» في العدّ **مش حالة سادسة**، هو B + معدّل «معلّقة على خانة تانية». فالعدّ بيتقرا بمسارين: خمس حالات + المعدّلين = 98، أو الستة سطور زي ما هي = 98، والرقم واحد.\n")

W("\n## ٢. قناة المتطلبات — تسع خانات لكل عالم\n\n")
W(matrix("req"))
W("\n**مفتاح:** «— (معلّقة ⧗)» في «كائناتها محتاجاه» = مستنية «مين ساكنها». «†» = قيمة مؤقتة معناها غير مقرر (§٥). و**«غير مقرر» في خانات العبور مش كله على نفس المعنى** — التفصيل تحت.\n")

W("\n### ٢أ. خانة العبور: سؤالين مش سؤال\n\n")
W("الحقل اسمه «شروط الدخول والعبور»، وكان بيتعامل كله كعبور طبقة. **ده غلط:**\n\n")
W("| الجزء | الحكم |\n|---|---|\n")
W("| **(أ) دخول العالم نفسه** | **بينطبق على الإقليم وعلى الطبقة، حتى مع غياب خريطة الطبقات.** قيمته **فاضية أو محتاجة قرار**، ومش سؤال انطباق |\n")
W("| **(ب) عبور طبقة جوه عالم** | **ده اللي مستني** خريطة الهوية وقاعدة الإذن |\n\n")
W("**والستة بتوع العوالم ١–٦ محسوبين U لأن الجزء (ب) معلّق**، والجزء (أ) مسجل جنبهم كقرار قابل للفصل. **وعالم 5 سؤاله مختلف:** لو كان **طبقة ممتدة على الخريطة** (قراءة من سجل مؤقت، مش قرار)، فالعبور ليه **دخول طبقة ممتدة** ولا **تنقّل بين عوالم**؟\n")

W("\n## ٣. محتوى الصف — خمس خانات لكل عالم\n\n")
W(matrix("loc"))
W("\n**تناقض الوحدة، واللي اتحسم فيه:** الحقل كان معرّف «خانة لكل **مكان**» ومحسوب **5 × 7**، وده مش متسق: لو الوحدة مكان، فعدد الأماكن **مجهول** (ومجهول أكتر في طبقة وإطار) والمقسوم عليه مش 35؛ ولو الوحدة **صف العالم**، فالحقل اسمه **محتوى الصف** مش محتوى المكان. **والحل هنا: الوحدة صف العالم**، والمقسوم عليه 35 = 5 حقول × 7 صفوف، والاسم بقى «محتوى الصف».\n")
W("**والنتيجة اللي لازم تفضل معلنة:** قيمة مسجلة لصف عالم **مش بتقول أنهي مكان جواه** — وده فراغ منفصل، مسجل ومش مغطى بالعدّ ده.\n")
W("**في العوالم ١–٤ و٦ فاضية** (الإقليم مكان، ومفيش قيمة مسجلة). **وفي عالم 5 فاضية كمان**، لأن الطبقة **مكان حاوي** بحكمه: ليها جوه وبرّه، وسكان، ودخول، ومحتوى محلي، وأماكن بتتلعب جواها — لكنها مش إقليم. وكل خانة شايلة **ملاحظته عن معنى البند جوه مستوى**، والقيمة نفسها لسه مش مقررة.\n")
W("**وفي عالم 7 لا تنطبق بقراره:** الإطار حدّ وموضع تمثيل، مش مكان بيتسكن. والصورة ممكن تمثّله وتحوطه بنجوم، لكن ده **مطالبة أو افتراض رندر**، مش قيمة محتوى محلي مسجلة جوه الإطار.\n")
W("**والمقاس على 35:** 30 محتاجة قرار (25 في خمس عوالم إقليم + 5 في عالم 5)، و5 محسومة إنها مش محتاجة (الإطار).\n")
W("\n**وملاحظته على الخمسة جوه مستوى (عالم 5):**\n\n")
W("| البند | معناه جوه طبقة (ملاحظته) |\n|---|---|\n")
for _k, _lab in LOCAL5:
    W(f"| {_lab} | {LAYER_LOCAL_NOTE[_k]} |\n")

W("\n## ٤. عالم 5 وعالم 7 — الأحكام\n\n")
W("| الخانة | عالم 5 (نوعه طبقة) | عالم 7 (إطاره) |\n|---|---|---|\n")
W("| النوع | مؤقت: «طبقة» | **مقرر: إطار** (وسجل الشكل بيقول «إقليم» — خلاف مصدر اتحسم، مش خلاف قايم) |\n")
W("| مين ساكنها | ينطبق، والقيمة فاضية | ينطبق، والقيمة فاضية؛ سكانه ممنوع يتخترعوا |\n")
W("| كائناتها محتاجاه | معلّقة على السكان (⧗) | معلّقة على السكان (⧗) |\n")
W("| دخول البشري | ينطبق كقاعدة دخول لمستوى، والقيمة غير مقررة | **مقرر:** ممنوع إلا استثناء مسجل |\n")
W("| القيود | ينطبق، والقيمة غير مقررة | **مقرر:** مفيش لعب، ولا فتح، ولا بناء وكيل، ولا استخراج موارد |\n")
W("| العبور | **غير مقرر:** هو نفسه الطبقة ولا عالم جواها طبقة؟ ولو امتداده الخريطة كلها، فالعبور ليه دخول طبقة ممتدة ولا تنقّل بين عوالم؟ | **مقرر:** حد إطار، ممنوع إلا استثناء |\n")
W("| محتوى الصف الخمسة | **فاضية، والانطباق مقرر** | **لا ينطبق بقراره** |\n")
W("| الضلع/العمق/الشبكة | مؤقتة معناها غير مقرر † | مؤقتة معناها غير مقرر † |\n")

W("\n## ٥. المعدّلان: إيه اللي بيتحسب وإيه اللي لأ\n\n")
W("**† على ست خانات** (الضلع والعمق والشبكة في عالم 5 وعالم 7): قيمة موجودة في سجل الشكل، **ومعناها غير مقرر** — أبعاد تمثيل؟ سعة عبور ومجلس؟ بقايا قالب إقليم؟ لحد ما يتقرر، **ممنوع تُستخدم في أي مطالبة**. الحالة بتفضل S، والـ† معلنة، فمش بتتخبى جوه عدّ المؤقت.\n\n")
W("**⧗ على سبع خانات** («كائناتها محتاجاه» في السبع عوالم): فاضية، وقيمتها مستنية «مين ساكنها». مكتوبة في العدّ في سطر لوحده عشان تبان، ومحسوبة كـ B + معدّل، مش كحالة.\n")

W("\n## ٦. البحث: نطاقه، وحدوده\n\n")
W(f"- **الأساس:** `{BASE}` عند `15dcaac`، `git ls-tree -r --name-only` = **{len(BASE_FILES)} ملف**، وملفاتنا عليه **{len(ON_MAIN)}**، فالمتحرّش فيه **{len(SEARCHED)}**.\n")
W("- **المفردات بتثبت وجود الكلمة، مش غياب قيمة.** فحالة «فاضية» **دليلها قراءة السجل** (مفيش حقل ولا قيمة للصف)، **مش عدّ المفردات**.\n")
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
W("| العالم | النوع | D مقرر | S مؤقتة | B فاضية | BD فاضية معلّقة ⧗ | U غير مقرر | DNA لا ينطبق |\n|---|---|---|---|---|---|---|---|\n")
for w in WORLDS:
    c = per_all[w]
    W(f"| {w} | {TYPES[w]}{' (قراره)' if w == 7 else ''} | {c[D]} | {c[S]} | {c[B]} | {c[BD]} | {c[U]} | {c[DNA]} |\n")
W(f"| **الإجمالي** | — | **{tot_all[D]}** | **{tot_all[S]}** | **{tot_all[B]}** | **{tot_all[BD]}** | **{tot_all[U]}** | **{tot_all[DNA]}** |\n\n")
W(f"**الجمع:** {tot_all[D]}+{tot_all[S]}+{tot_all[B]}+{tot_all[BD]}+{tot_all[U]}+{tot_all[DNA]} = **{sum(tot_all.values())}** = {T} ✓. **وبدون المعدّلين كسطور:** خمس حالات = {tot_all[D]}+{tot_all[S]}+{tot_all[B]}+{tot_all[U]}+{tot_all[DNA]} = {tot_all[D]+tot_all[S]+tot_all[B]+tot_all[U]+tot_all[DNA]}، + {tot_all[BD]} فاضية بمعدّل ⧗ = {T}.\n\n")
W(f"**بالمقسوم عليه ({T}):** {tot_all[D]} مقرر ({100*tot_all[D]/T:.1f}٪)، {tot_all[S]} مؤقتة ({100*tot_all[S]/T:.1f}٪)، {tot_all[B]} فاضية ({100*tot_all[B]/T:.1f}٪)، {tot_all[BD]} فاضية معلّقة ({100*tot_all[BD]/T:.1f}٪)، {tot_all[U]} غير مقرر الانطباق ({100*tot_all[U]/T:.1f}٪)، {tot_all[DNA]} لا ينطبق بقرار ({100*tot_all[DNA]/T:.1f}٪).\n\n")
W(f"**بالمقسوم عليه (14 خانة على عالم 5، الصف الوحيد «طبقة»):** {tot_layer[D]} مقرر، {tot_layer[S]} مؤقتة، {tot_layer[B]} فاضية، {tot_layer[BD]} معلّقة، {tot_layer[U]} غير مقرر، {tot_layer[DNA]} لا ينطبق.\n\n")
W(f"**المعدّلان معلنين:** † على **{dagger}** خانات (قيمة مؤقتة معناها غير مقرر)، و⧗ على **{len(dep)}** خانات (فاضية معلّقة). ومجموعهم مش بيتضاف للعدّ، لأنهم مش حالات.\n")

W("\n## ٩. الستة «غير مقرر» الباقيين، بالسبب\n\n")
W("| السبب | الخانات | العدد | الطريق للقفل |\n|---|---|---|---|\n")
W(f"| **خريطة الطبقات والعوالم مفقودة** — الجزء (ب) من خانة العبور | العبور في العوالم {', '.join(str(w) for w, k in reason_a)} | **{len(reason_a)}** | خريطة هوية بمضيف ونطاق وحد |\n")
W(f"| **الإجمالي** | — | **{len(u_cells)}** | — |\n\n")
W("**وجوه الجزء (أ) مش محسوب هنا، ومش مخفي:** «دخول العالم نفسه» بينطبق على الإقليم والطبقة، وقيمته قرار قابل للفصل — فهو **قرار قيمة** مش سؤال انطباق، وبيتحسب في §١٠ مع القرارات المطلوبة.\n\n")
W("**والعشرة اللي كانوا «غير مقرر» على محتوى الصف اتقسموا بالحكم، مش بقرار جديد لكل خانة:**\n")
W("- **خمسة عالم 5 → فاضية:** الطبقة مكان حاوي، فالسؤال شرعي والقيمة لسه مش مقررة.\n")
W("- **خمسة عالم 7 → لا ينطبق بقرار:** الإطار مش مكان، فالسؤال مالهوش معنى فيه.\n\n")
W("**والأربع بتوع عالم 5 (ساكنها/محتاجاه/دخول البشري/القيود) خرجوا من U قبل كده:** حكمه إن الطبقة **مش** زي الإقليم قفل **انطباقهم**، مش قيمهم.\n")

W("\n## ١٠. عدد القرارات\n\n")
W("| النطاق | الوحدة | العدد |\n|---|---|---|\n")
W("| سياسة عامة | قرار لكل حقل | 9 |\n")
W(f"| مصفوفة العوالم | قرار لكل خانة محتاجة (مقرر ولا ينطبق مش داخلين) | {T - tot_all[D] - tot_all[DNA]} |\n")
W("| حدث رندر | قرار لكل حدث | 0 حدث موجود |\n")

W("\n## ١١. مؤقت مقابل مقرر\n\n")
W(f"- **مقرر بقراره: {tot_all[D]} خانة** (نوع عالم 7، وحدوده التلاتة)، **و{tot_all[DNA]} خانة انطباقها مقرر بالنفي** (محتوى عالم 7).\n")
W(f"- **مؤقت من سجل الشكل: {tot_all[S]} خانة** عند `{SHAPE_SHA}`، والملف بيقول «Nothing here is a decision of the owner's».\n")
W("- **الخلاف الواحد** (نوع عالم 7 بين «إقليم» في صف النوع و«إطار» في جملة النوع) **اتحسم لصالح «إطار»**، وبيفضل مسجل كملاحظة على الخانة، ومش بيتحسب كخلاف قايم.\n")

W("\n## ١٢. حدود الورقة\n\n")
W("- مفيش كود، ومفيش قيمة اتخترعت، والأرقام من `tools/gen_layers_sheet.py`.\n")

open(os.path.join(HERE, "docs", "layers", "PE-LAYERS-1.md"), "w", encoding="utf-8").write(out.getvalue())
print(json.dumps({"world_cells": T, "states": tot_all, "layer_states": tot_layer,
                  "u_reason_a": len(reason_a), "u_reason_b": len(reason_b),
                  "modifier_dagger": dagger, "modifier_hanging": len(dep),
                  "base_files": len(BASE_FILES), "searched": len(SEARCHED),
                  "claim_occurrences": len(claim_occ)}, ensure_ascii=False))
