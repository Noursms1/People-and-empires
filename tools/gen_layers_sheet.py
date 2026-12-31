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

REQ10 = [("type", "نوعها (إقليم / طبقة / إطار)"), ("who", "مين ساكنها"),
         ("needs", "كائناتها محتاجاه عشان تعيش"),
         ("entry", "دخول العالم نفسه"),
         ("cross", "الوصول لنظام الطبقات من العالم"),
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
        cells[(w, "entry")] = (D, "ينطبق كقاعدة حد: ممنوع إلا استثناء مسجل")
        cells[(w, "cross")] = (D, "ينطبق كحد إطار: ممنوع إلا استثناء مسجل")
        cells[(w, "human")] = (D, "ينطبق كقاعدة حد: ممنوع إلا استثناء مسجل")
        cells[(w, "cons")] = (D, "ينطبق بقوة: مفيش لعب، ولا فتح، ولا بناء وكيل، ولا استخراج موارد")
    elif w == 5:
        cells[(w, "type")] = (S, TYPES[w])
        cells[(w, "entry")] = (B, "ينطبق كقاعدة دخول لمستوى، والقيمة لسه غير مقررة")
        cells[(w, "cross")] = (DNA, "**مش خانة في مصفوفة العوالم:** دخول عالم 5 = دخول النظام، وهو في خانة «دخول العالم نفسه»، والعبور الداخلي بين السبع بيتحسب في نظام الطبقات بمقسومه عليه")
        cells[(w, "human")] = (B, "ينطبق كقاعدة دخول لمستوى، والقيمة لسه غير مقررة")
        cells[(w, "cons")] = (B, "")
    else:
        cells[(w, "type")] = (S, TYPES[w])
        cells[(w, "entry")] = (B, "")
        cells[(w, "cross")] = (B, "قيمة: مين بيوصل لنظام الطبقات من العالم ده، وبأي إذن ونطاق")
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

FIELDS = [(k, lab, "req") for k, lab in REQ10] + [(k, lab, "loc") for k, lab in LOCAL5]
# the ruling fixes 15 fields and 105 cells; internal layer crossing is NOT a cell here. A change must be
# deliberate, so the build refuses an accidental one.
assert len(FIELDS) == 15, len(FIELDS)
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
# five states, with the two modifiers declared inside them rather than added afterwards:
#   S = spec_plain + spec_dagger ; B = blank_plain + blank_dependent
FIVE = {"decided": tot_all[D], "spec": tot_all[S], "blank": tot_all[B] + tot_all[BD],
        "undecided": tot_all[U], "does_not_apply": tot_all[DNA]}
assert sum(FIVE.values()) == T, (FIVE, T)
layer_rows = [w for w in WORLDS if TYPES[w] == "طبقة"]
per_layer, tot_layer = counts(layer_rows)

# the 10 applicability-undecided, by reason
u_cells = [(w, k) for w in WORLDS for k, _, _ in FIELDS if cells[(w, k)][0] == U]
reason_a = [(w, k) for (w, k) in u_cells if k == "cross"]          # the layer-crossing component
reason_b = [(w, k) for (w, k) in u_cells if k != "cross"]          # should be empty: entry was split out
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
QUESTIONS = T - FIVE["decided"] - FIVE["does_not_apply"]
# 105 خانة − 5 مقرر − 6 لا ينطبق = 94 سؤال. الرقم اتغيّر من 95 لأن خانة «الوصول» في عالم 5
# بقت «لا ينطبق»: عبوره داخلي في نظام الطبقات، ومش سؤال في مصفوفة العوالم.
assert QUESTIONS == 94, QUESTIONS
W("# PE-LAYERS-1 — ورقة متطلبات العوالم\n\n")
W("**الحالة:** ورقة متطلبات، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **النسخة:** ٩، ٣١ ديسمبر ٢٠٢٦.\n\n")
W("**التغيير في النسخة دي:** خانة «عبور طبقة جوه عالم» **اتسمّت «الوصول لنظام الطبقات من العالم»** وفصلت عن دخول العالم نفسه، وخانة عالم 5 فيها بقت **«لا ينطبق»** لأن عبوره داخلي في نظام الطبقات مش في مصفوفة العوالم. فالمصفوفة **105 خانة** و**94 سؤال**، والعبور الداخلي ليه مقسوم عليه لوحده.\n\n")

W("## ٠. النطاقات التلاتة\n\n")
W("| النطاق | الحقول | المقسوم عليه | العدد |\n|---|---|---|---|\n")
W("| سياسة عامة | **العشرة** (بعد قسمة الدخول والعبور) | قرار لكل حقل (تعريف + انطباق + دليل) | **10** |\n")
W("| محتوى الصف | كواكب، نجوم، ثقوب سوداء، مسارات، غرف خلفية | خانة لكل **صف عالم** | **5 × 7 = 35** |\n")
W("| حدث رندر | زاوية الكاميرا، مدة المطالبة، الشهود، قاعدة الشرح | قيمة لكل حدث | **4 لكل حدث** (صفر حدث موجود) |\n\n")
W(f"**وممنوع تجميعهم.** ومصفوفة العوالم **15 حقل × 7 = {T} خانة**: العشرة بتوع المتطلبات (بعد قسمة العبور) + الخمسة بتوع محتوى الصف.\n\n")
W("**والمقسوم عليه 7 هنا = صفوف العوالم**، والعوالم السبعة **مقررة** («الكون السبعة عوالم: مقرر في 27 ديسمبر 2026» — `docs/life-plan-design.md:317`). **وده مش عدد الطبقات:** عدد الطبقات **سبعة** بقراره، و**نطاقه مقرر: ممتد على الخريطة** (حكمه 31 ديسمبر 13:13)، وخريطة الهوية هي اللي بتحمل الصفوف السبعة مش الورقة دي.\n")

W("\n## ١. الحالات: خمسة، والمعدّلين جواهم\n\n")
W("| الحالة | معناها | العدد |\n|---|---|---|\n")
W(f"| **مقرر** (D) | قرار من صاحب اللعبة، مش قيمة من سجل الشكل | **{FIVE['decided']}** |\n")
W(f"| **قيمة مؤقتة** (S) | قيمة من سجل الشكل المؤقت — منها **{tot_all[S] - dagger}** بلا معدّل و**{dagger}** بالخنجر † | **{FIVE['spec']}** |\n")
W(f"| **فاضية** (B) | **مفيش قيمة مسجلة للصف**، ودليلها **قراءة السجل** مش عدّ مفردات — منها **{tot_all[B]}** بلا معدّل و**{tot_all[BD]}** بمعدّل ⧗ (معلّقة) | **{FIVE['blank']}** |\n")
W(f"| **غير مقرر الانطباق** (U) | مش معروف إذا كانت الخانة ليها معنى في الصف | **{FIVE['undecided']}** |\n")
W(f"| **لا ينطبق** (DNA) | **الانطباق مقرر: مالهاش معنى في الصف ده** — حكم، مش سؤال مفتوح | **{FIVE['does_not_apply']}** |\n")
W(f"| **الإجمالي** | — | **{T}** |\n\n")
W(f"**الجمع:** {FIVE['decided']} + {FIVE['spec']} + {FIVE['blank']} + {FIVE['undecided']} + {FIVE['does_not_apply']} = **{sum(FIVE.values())}** = {T} ✓\n\n")
W("**تصحيح حسابي:** النسخة اللي فاتت كانت بتعرض «49 فاضية + 7 معلّقة» كسطرين، وبعديهم تقول «خمس حالات = 91 + 7». **ده غلط**، لأن السبعة **جوه الـB** أصلًا، والخنجر كمان **جوه الـS**. فالحساب الصح: B = **56** = 49 + 7، وS = **27** = 21 + 6، والمعدّلين **معلنين جوه الحالة**، ومش بيتضافوا بعدها. (والرقم 56 ده بتاع نسخة الـ98؛ في نسخة الـ105 الحالية B = 67، والجدول في §٨ هو المرجع.)\n\n")
W("**وتلات تصحيحات في موديل الحالة، لسه قايمة:**\n\n")
W("1. **حالة «مقرر» كانت ناقصة.** الثلاثون اللي كانت كلها «مؤقتة» مكانوش كلهم كده: قيم شكل + قرارات.\n")
W("2. **الخنجر (†) معدّل مش حالة:** قيمة موجودة ومعناها غير مقرر. الحالة بتفضل S.\n")
W("3. **«لا ينطبق» حالة انطباق مقررة**، مختلفة عن U: U سؤال مفتوح، DNA حكم اتقال.\n")

W("\n## ٢. قناة المتطلبات — عشر خانات لكل عالم\n\n")
W(matrix("req"))
W("\n**مفتاح:** «— (معلّقة ⧗)» في «كائناتها محتاجاه» = مستنية «مين ساكنها». «†» = قيمة مؤقتة معناها غير مقرر (§٥). و**«الوصول لنظام الطبقات من العالم»** فاضي في العوالم 1–4 و6 (سؤال قيمة)، و**لا ينطبق في عالم 5** (عبوره داخلي)، و**مقرر في عالم 7** (حد إطار).\n")

W("\n### ٢أ. الحقلين: دخول العالم، والوصول للنظام — ومش نفس السؤال\n\n")
W("الحقل القديم كان «شروط الدخول والعبور» وبيتحسب **خانة واحدة**، فكان بيخلط سؤالين. واتقسم لحقلين، **والاسم الجديد مقصود**:\n\n")
W("| الحقل | السؤال | مين بيجاوب عليه |\n|---|---|---|\n")
W("| **دخول العالم نفسه** | إيه شروط دخول **العالم** ده؟ | الإقليم والطبقة والإطار — كل واحد بقاعدته |\n")
W("| **الوصول لنظام الطبقات من العالم** | مين بيوصل **نظام الطبقات** من العالم ده، وبأي إذن ونطاق؟ | العوالم 1–4 و6. **وعالم 5 لا ينطبق**، لأن دخوله = دخول النظام |\n\n")
W("**والفصل ده بيمنع عدّ مزدوج:** في عالم 5، «الدخول» و«الوصول» كانوا هيتحسبوا سؤالين وهما سؤال واحد، فخانة الوصول بقت **لا ينطبق** والعبور الداخلي بين السبع بيتحسب **في نظام الطبقات** بمقسومه عليه.\n\n")
W("| البند | الحساب |\n|---|---|\n")
W(f"| **الخانات** | 15 حقل × 7 = **{T}** |\n")
W(f"| **المحسوم** | {FIVE['decided']} مقرر + {FIVE['does_not_apply']} لا ينطبق = **{FIVE['decided'] + FIVE['does_not_apply']}** |\n")
W(f"| **أسئلة القرار جوه المصفوفة** | {T} − {FIVE['decided'] + FIVE['does_not_apply']} = **{QUESTIONS}** |\n")
W(f"| **أسئلة العبور الداخلي** | برّه المصفوفة: بتتحسب لما حدود السبع تتعرف | **مش محسوبة** |\n\n")
W("**وتاريخ الرقم، بالنسخة والحالة:**\n\n")
W("| الشكل | الخانات | الأسئلة | إيه اللي اتغير |\n|---|---|---|---|\n")
W("| مركّب (قبل القسمة) | 98 | **95** | خانة واحدة كانت بتشيل سؤالين: الدخول والعبور |\n")
W("| بعد قسمة الحقل | 105 | **95** | الخانات زادت 7، والأسئلة زي ما هي |\n")
W(f"| بعد ما خانة الوصول في عالم 5 بقت «لا ينطبق» | {T} | **{QUESTIONS}** | سؤال واحد خرج من المصفوفة لصالح نظام الطبقات |\n\n")
W("**والخانة اللي نقلت** هي الوصول لنظام الطبقات في عالم 5: دخوله = دخول النظام، وعبوره الداخلي بيتحسب في نظام الطبقات.\n")

W("\n## ٣. محتوى الصف — خمس خانات لكل عالم\n\n")
W(matrix("loc"))
W("\n**تناقض الوحدة، واللي اتحسم فيه:** الحقل كان معرّف «خانة لكل **مكان**» ومحسوب **5 × 7**، وده مش متسق: لو الوحدة مكان، فعدد الأماكن **مجهول** (ومجهول أكتر في طبقة وإطار) والمقسوم عليه مش 35؛ ولو الوحدة **صف العالم**، فالحقل اسمه **محتوى الصف** مش محتوى المكان. **والحل هنا: الوحدة صف العالم**، والمقسوم عليه 35 = 5 حقول × 7 صفوف، والاسم بقى «محتوى الصف».\n")
W("**والنتيجة اللي لازم تفضل معلنة:** قيمة مسجلة لصف عالم **مش بتقول أنهي مكان جواه** — وده فراغ منفصل، مسجل ومش مغطى بالعدّ ده.\n")
W("**في العوالم ١–٤ و٦ فاضية** (الإقليم مكان، ومفيش قيمة مسجلة). **وفي عالم 5 فاضية كمان**، لأن الطبقة **مكان حاوي** بحكمه: ليها جوه وبرّه، وسكان، ودخول، ومحتوى محلي، وأماكن بتتلعب جواها — لكنها مش إقليم. وكل خانة شايلة **ملاحظته عن معنى البند جوه مستوى**، والقيمة نفسها لسه مش مقررة.\n")
W("**وفي عالم 7 لا تنطبق بقراره:** الإطار حدّ وموضع تمثيل، مش مكان بيتسكن. والصورة ممكن تمثّله وتحوطه بنجوم، لكن ده **مطالبة أو افتراض رندر**، مش قيمة محتوى محلي مسجلة جوه الإطار.\n")
W("\n**وملاحظته على الخمسة جوه مستوى (عالم 5):**\n\n")
W("| البند | معناه جوه طبقة (ملاحظته) |\n|---|---|\n")
for _k, _lab in LOCAL5:
    W(f"| {_lab} | {LAYER_LOCAL_NOTE[_k]} |\n")
W("\n**والمقاس على 35:** 30 محتاجة قرار (25 في خمس عوالم إقليم + 5 في عالم 5)، و5 محسومة إنها مش محتاجة (الإطار).\n")

W("\n## ٤. عالم 5 وعالم 7 — الأحكام\n\n")
W("| الخانة | عالم 5 (نوعه طبقة) | عالم 7 (إطاره) |\n|---|---|---|\n")
W("| النوع | مؤقت: «طبقة» | **مقرر: إطار** (وسجل الشكل بيقول «إقليم» — خلاف مصدر اتحسم، مش خلاف قايم) |\n")
W("| مين ساكنها | ينطبق، والقيمة فاضية | ينطبق، والقيمة فاضية؛ سكانه ممنوع يتخترعوا |\n")
W("| كائناتها محتاجاه | معلّقة على السكان (⧗) | معلّقة على السكان (⧗) |\n")
W("| **دخول العالم** | ينطبق كقاعدة دخول لمستوى، والقيمة غير مقررة | **مقرر:** ممنوع إلا استثناء مسجل |\n")
W("| **الوصول لنظام الطبقات** | **لا ينطبق في مصفوفة العوالم:** دخول عالم 5 = دخول النظام (في خانة الدخول)، والعبور الداخلي بيتحسب في نظام الطبقات | **مقرر:** حد إطار، ممنوع إلا استثناء |\n")
W("| دخول البشري | ينطبق كقاعدة دخول لمستوى، والقيمة غير مقررة | **مقرر:** ممنوع إلا استثناء مسجل |\n")
W("| القيود | ينطبق، والقيمة غير مقررة | **مقرر:** مفيش لعب، ولا فتح، ولا بناء وكيل، ولا استخراج موارد |\n")
W("| محتوى الصف الخمسة | **فاضية، والانطباق مقرر** | **لا ينطبق بقراره** |\n")
W("| الضلع/العمق/الشبكة | مؤقتة معناها غير مقرر † | مؤقتة معناها غير مقرر † |\n")

W("\n## ٥. المعدّلان: إيه اللي بيتحسب وإيه اللي لأ\n\n")
W(f"**† على {dagger} خانات** (الضلع والعمق والشبكة في عالم 5 وعالم 7): قيمة موجودة في سجل الشكل، **ومعناها غير مقرر** — أبعاد تمثيل؟ سعة عبور ومجلس؟ بقايا قالب إقليم؟ لحد ما يتقرر، **ممنوع تُستخدم في أي مطالبة**. الحالة بتفضل S، و**الخنجر جوه الـS مش مضاف عليها**.\n\n")
W(f"**⧗ على {len(dep)} خانات** («كائناتها محتاجاه» في السبع عوالم): فاضية، وقيمتها مستنية «مين ساكنها». **والسبعة جوه الـB**، والعدّ بيفصلهم جوه الحالة عشان يبانوا.\n")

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
for k in [k for k, _ in LOCAL5] + [k for k, _ in EVENT4] + ["who", "needs", "human", "cons", "entry", "cross"]:
    if k in ALT_NAMES:
        W(f"| {k} | {ALT_NAMES[k]} |\n")

W("\n## ٨. العدّ\n\n")
W(f"**15 حقل × 7 = {T} خانة عالم.**\n\n")
W("| العالم | النوع | D مقرر | S مؤقتة | B فاضية | U غير مقرر | DNA لا ينطبق |\n|---|---|---|---|---|---|---|\n")
for w in WORLDS:
    c = per_all[w]
    b_total = c[B] + c[BD]
    W(f"| {w} | {TYPES[w]}{' (قراره)' if w == 7 else ''} | {c[D]} | {c[S]} | {b_total} | {c[U]} | {c[DNA]} |\n")
W(f"| **الإجمالي** | — | **{FIVE['decided']}** | **{FIVE['spec']}** | **{FIVE['blank']}** | **{FIVE['undecided']}** | **{FIVE['does_not_apply']}** |\n\n")
W(f"**الجمع:** {FIVE['decided']}+{FIVE['spec']}+{FIVE['blank']}+{FIVE['undecided']}+{FIVE['does_not_apply']} = **{sum(FIVE.values())}** = {T} ✓\n\n")
W(f"**والتفصيل جوه الحالتين:** من الـ{FIVE['spec']} مؤقتة، **{tot_all[S] - dagger}** بلا معدّل و**{dagger}** بالخنجر †. ومن الـ{FIVE['blank']} فاضية، **{tot_all[B]}** بلا معدّل و**{tot_all[BD]}** بمعدّل ⧗ (معلّقة على «مين ساكنها»).\n\n")
W(f"**بالمقسوم عليه ({T}):** {FIVE['decided']} مقرر ({100*FIVE['decided']/T:.1f}٪)، {FIVE['spec']} مؤقتة ({100*FIVE['spec']/T:.1f}٪)، {FIVE['blank']} فاضية ({100*FIVE['blank']/T:.1f}٪)، {FIVE['undecided']} غير مقرر ({100*FIVE['undecided']/T:.1f}٪)، {FIVE['does_not_apply']} لا ينطبق ({100*FIVE['does_not_apply']/T:.1f}٪).\n\n")
W(f"**بالمقسوم عليه (15 خانة على عالم 5، الصف الوحيد «طبقة»):** {per_layer[5][D]} مقرر، {per_layer[5][S]} مؤقتة، {per_layer[5][B]+per_layer[5][BD]} فاضية، {per_layer[5][U]} غير مقرر، {per_layer[5][DNA]} لا ينطبق.\n")

W("\n## ٩. «غير مقرر الانطباق»: صفر — والوصول بقى سؤال قيمة\n\n")
W(f"**مفيش خانة واحدة فضلت «غير مقرر الانطباق» ({FIVE['undecided']} من {T}).** والحالة فضلت في الموديل بعدد صفر، لأنها حالة مشروعة تقدر ترجع لو ظهر سؤال انطباق جديد.\n\n")
W("| اللي كان | اللي بقى | السبب |\n|---|---|---|\n")
W("| الوصول في العوالم 1، 2، 3، 4، 6 = **غير مقرر الانطباق** | **فاضية، محتاجة قرار قيمة** | النظام **ممتد على الخريطة**، فالوصول ليه من عالم سؤال قيمة |\n")
W("| الوصول في عالم 5 = **غير مقرر الانطباق** | **لا ينطبق** | دخول عالم 5 = دخول النظام، وعبوره الداخلي بيتحسب في نظام الطبقات |\n")
W("| محتوى الصف في عالم 5 | **فاضية** | الطبقة مكان حاوي |\n")
W("| محتوى الصف في عالم 7 | **لا ينطبق** | الإطار مش مكان |\n\n")
W(f"**والأسئلة داخل المصفوفة {QUESTIONS}**، والعبور الداخلي برّاها بمقسومه عليه لما حدود السبع تتعرف. ولو طلعت كل طبقة ليها حد مع كل واحدة، فالحساب 7 × 6 = 42 زوج موجّه (21 غير موجّه) — **مثال تحت افتراض، مش عدد**.\n")

W("\n## ١٠. مقسوم القرارات — معلن صريح\n\n")
W("| النطاق | الوحدة | العدد |\n|---|---|---|\n")
W(f"| مصفوفة العوالم — **الخانات** | خانة | **{T}** |\n")
W(f"| محسوم جوه المصفوفة | مقرر + لا ينطبق | **{FIVE['decided'] + FIVE['does_not_apply']}** |\n")
W(f"| **أسئلة القرار جوه المصفوفة** | خانة محتاجة قرار | **{QUESTIONS}** |\n")
W("| سياسة عامة | قرار لكل حقل | 10 |\n")
W("| حدث رندر | قرار لكل حدث | 0 حدث موجود |\n\n")
W(f"**والرقمين مختلفين، ومعلنين:** الخانات **{T}** والأسئلة **{QUESTIONS}**، والفرق **{FIVE['decided'] + FIVE['does_not_apply']}** محسوم. **والمراحل التلاتة في §٢أ:** 98 خانة/95 سؤال (مركّب)، و105/95 (بعد القسمة)، و105/{QUESTIONS} (بعد نقل خانة الوصول في عالم 5).\n")

W("\n## ١١. مؤقت مقابل مقرر\n\n")
W(f"- **مقرر بقراره: {FIVE['decided']} خانات**، والخمسة بالاسم: **نوع عالم 7**، و**دخول عالم 7**، و**الوصول لنظام الطبقات في عالم 7**، و**دخول البشري لعالم 7**، و**قيود عالم 7**.\n")
W(f"- **و{FIVE['does_not_apply']} خانات انطباقها مقرر بالنفي**، وهي **مش كلها محتوى عالم 7**: **خمسة محتوى صف عالم 7** (الإطار مش مكان)، و**واحدة الوصول لنظام الطبقات في عالم 5** (دخوله = دخول النظام، وعبوره الداخلي برّه المصفوفة).\n")
W(f"- **مؤقت من سجل الشكل: {FIVE['spec']} خانة** عند `{SHAPE_SHA}`، والملف بيقول «Nothing here is a decision of the owner's».\n")
W("- **الخلاف الواحد** (نوع عالم 7 بين «إقليم» في صف النوع و«إطار» في جملة النوع) **اتحسم لصالح «إطار»**، وبيفضل مسجل كملاحظة على الخانة، ومش بيتحسب كخلاف قايم.\n")

W("\n## ١٢. حدود الورقة\n\n")
W("- مفيش كود، ومفيش قيمة اتخترعت، والأرقام من `tools/gen_layers_sheet.py`.\n")

open(os.path.join(HERE, "docs", "layers", "PE-LAYERS-1.md"), "w", encoding="utf-8").write(out.getvalue())
print(json.dumps({"world_cells": T, "fields": len(FIELDS), "five_states": FIVE,
                  "sub_splits": {"spec_plain": tot_all[S] - dagger, "spec_dagger": dagger,
                                 "blank_plain": tot_all[B], "blank_dependent": tot_all[BD]},
                  "questions": QUESTIONS, "u_reason_a": len(reason_a), "u_reason_b": len(reason_b),
                  "layer5": {s: per_layer[5][s] for s in (D, S, B, BD, U, DNA)},
                  "base_files": len(BASE_FILES), "searched": len(SEARCHED),
                  "claim_occurrences": len(claim_occ)}, ensure_ascii=False))
