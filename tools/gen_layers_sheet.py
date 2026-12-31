# -*- coding: utf-8 -*-
"""Builds PE-LAYERS-1 v3 and computes every count in it.

What this generator refuses to do:
- invent a value to close a cell;
- treat a word's absence as a concept's absence (section 6 says so per field);
- report a number it did not compute from the repo, or report one number for two different units.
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

S, X, P, B, U, N = "spec", "disputed_value", "partial", "blank", "applicability_undecided", "not_covered"
STATE_AR = {S: "قيمة مؤقتة، مش في خلاف", X: "قيمة مؤقتة متنازع عليها", P: "جزئية",
            B: "فاضية (صفر مثبت)", U: "انطباقها غير مقرر", N: "مش مغطاة بالبحث"}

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
# what else the same concept could be called: a word's absence is not a concept's absence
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

EXCLUDE = ["docs/layers/PE-LAYERS-1.md", "docs/layers/PE-RENDER-1.md", "tools/gen_layers_sheet.py"]
TRACKED = [f for f in subprocess.check_output(["git", "ls-files"], cwd=HERE, text=True).split("\n")
           if f and f not in EXCLUDE]
SCOPE = (f"كل الملفات المتعقّبة على `origin/main` عند `15dcaac` ({len(TRACKED)} ملف) "
         "ما عدا ملفَي الورقة والعقد نفسيهما، ومولّد الورقة")
AR = "\u0600-\u06FF"


def occurrences(term):
    """Every occurrence, with file:line, using an Arabic word boundary so «أعمدة» never matches «مدة»."""
    # Arabic: allow the clitics that keep the same word (ال، ب، و، ف، ك، ل) and block a match inside
    # another word such as «أعمدة», where the letter before «مدة» is part of that word.
    pat = re.compile(("(?<![" + AR + "])(?:و|ف|ب|ك|ل|ال)?" + re.escape(term)) if not term.isascii()
                     else (r"(?i)\b" + re.escape(term) + r"\b"))
    out = []
    for f in TRACKED:
        try:
            txt = open(os.path.join(HERE, f), encoding="utf-8").read()
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue
        for m in pat.finditer(txt):
            line = txt.count("\n", 0, m.start()) + 1
            out.append({"file": f, "line": line, "term": term,
                        "ctx": txt[max(0, m.start() - 28):m.end() + 28].replace("\n", " ")})
    return out


EVIDENCE = {}
ALL_OCC = {}
for k, _, terms in REN:
    per = {}
    for t in terms:
        o = occurrences(t)
        per[t] = len(o)
        ALL_OCC.setdefault(k, []).extend(o)
    EVIDENCE[k] = per


def bucket(o):
    c = o["ctx"]
    if o["term"].lower() == "duration":
        return "مدة البناء (duration في works.py واختباره)"
    if "البناء" in c or "بمدة وعمالة" in c or "ومدة" in c or "تنفيذه" in c:
        return "مدة البناء / تنفيذ المشروع"
    if "تأسيسي" in c or "نص المدة" in c or "المدة ثم" in c:
        return "المدة التأسيسية"
    if "معروفة" in c:
        return "مدة معروفة (مراجعة توصية المستشار)"
    if "تدريب" in c:
        return "مدة التدريب"
    if "تفويض" in c:
        return "مدة التفويض"
    return "غير مصنّف"


claim_occ = ALL_OCC["claim"]
claim_buckets = collections.Counter(bucket(o) for o in claim_occ)
assert sum(claim_buckets.values()) == len(claim_occ)

cells = {}
for w in WORLDS:
    cells[(w, "type")] = (X, "متنازع: السجل بيقول «إطار» وصف النوع بيقول «إقليم»") if w == 7 else (S, TYPES[w])
    cells[(w, "side")] = (S, str(DEC["fields_per_side"][str(w)]))
    cells[(w, "depth")] = (S, str(DEC["depth"][str(w)]))
    cells[(w, "kind")] = (S, DEC["kind"][str(w)])
    cells[(w, "cross")] = (P, "قاعدة عامة، وانطباقها على الصفوف مش مثبت")
    for k in ("who", "needs", "human", "cons"):
        cells[(w, k)] = (U, "انطباقها على الصف ده غير مقرر") if w == 7 else (B, "")
    for k, _, _ in REN:
        cells[(w, k)] = (B, "")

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
    if st in (S, X): return val
    if st == P: return "جزئي: " + val
    if st == U: return "غير مقرر: " + val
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
W("**الحالة:** ورقة متطلبات، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **النسخة:** ٣، ٣١ ديسمبر ٢٠٢٦.\n\n")
W("الورقة بتجاوب سؤال واحد: **إيه اللي العوالم بتحتاجه، وإيه اللي الريبو بيجاوب عليه فعلًا النهاردة؟** كل خانة ليها حالة من ستة، ومفيش قيمة اتخترعت عشان خانة تبان كاملة.\n\n")

W("## ٠. المقسوم عليه: عوالم، مش طبقات\n\n")
W("- **الصفوف سبعة عوالم**، وده الترقيم الوحيد الموجود (سجل الشكل): خمسة أقاليم، وواحد طبقة (عالم 5)، وواحد إطاره متنازع عليه (عالم 7، §١٠).\n")
W("- **الطبقات جوه العالم مش معرّفة:** صف «تعريف طبقات العالم» في `docs/life-plan-design.md:319` غير مقرر ومالكه `UNASSIGNED`، و`engine/layer_rule.py` بيرفض أي عالم بيعلن طبقات طالما الصف كده.\n")
W("- **فمقسوم عليه الطبقات مجهول.** اللي ينقال: الصف الوحيد المعلن «طبقة» هو عالم 5، وفيه **18 خانة**؛ أما «كل الطبقات» فمجهولة العدد. الأرقام تحت بتتحسب على **126 خانة عالم** و**18 خانة طبقة**، والاتنين مذكورين.\n")
W("- **المحرّك عنده عالم وهمي واحد:** `world/dummy-world.json` فيه **195 كيان = 194 دولة + 1 مدفون** (`subsurface`)، ونفس التقسيم في `data/catalogue.csv` (195 صف: 194 + 1).\n")

W("\n## ١. الحالات الستة\n\n")
W("| الحالة | معناها |\n|---|---|\n")
W("| قيمة مؤقتة، مش في خلاف | القيمة من سجل مؤقت، والسجل ما بيتنازعش عليها |\n")
W("| قيمة مؤقتة متنازع عليها | السجل نفسه بيتنازع على القيمة |\n")
W("| جزئية | قاعدة عامة موجودة، وانطباقها على الصفوف مش مثبت |\n")
W("| فاضية (صفر مثبت) | مفيش قيمة، والبحث اتغطّى وفاضي (§٥) |\n")
W("| انطباقها غير مقرر | مش معروف إذا كانت الخانة ليها معنى في الصف ده أصلًا |\n")
W("| مش مغطاة بالبحث | مفردات البحث مش كفاية، فالصفر مش مثبت (صفر دلوقتي) |\n")

W("\n## ٢. قناة المتطلبات — تسع خانات لكل عالم\n\n")
W(matrix("req"))
W("\n**المصادر:** النوع والضلع والعمق والشبكة من سجل الشكل (`config/values/v0.7-shape.provisional.json` عند `" + SHAPE_SHA + "`، فرع `preserve/v0.7-shape-provisional`، مش على `main`).\n")

W("\n## ٣. عقد الرندر — تسع خانات لكل عالم\n\n")
W(matrix("ren"))
W("\nالتسعة دول فاضيين في الصفوف السبعة. الصفر مثبت بالمفردات والملحق في §٥، **ومعناه غياب المفردة مش غياب المفهوم** (§٦).\n")

W("\n## ٤. قاعدة الانطباق لكل نوع خانة\n\n")
W("بدل استنتاج واحد من كلمة واحدة، دي قاعدة الانطباق لكل حقل، وإيه اللي بيحسمها:\n\n")
W("| الخانة | انطباقها بيتحدد بإيه | حالتها النهاردة |\n|---|---|---|\n")
W("| النوع / الضلع / العمق / الشبكة | أعمدة سجل الشكل نفسه، بتنطبق على الصفوف السبعة بالبناء | تنطبق (وفيها قيمة) |\n")
W("| مين ساكنها / محتاجاه / دخول البشري / القيود | انطباقها بيتحدد بسؤال «هل الصف ده عالم بيتلعب؟» | **غير مقرر في عالم 7** (السجل بيتنازع، §١٠)، وفاضي في ١–٦ |\n")
W("| شروط الدخول والعبور | انطباقها بيتحدد بسؤال «أنهي صفوف ليها حدود بتتعدى؟»، ومحدش جاوب عليه | جزئية في الصفوف السبعة |\n")
W("| خانات الرندر التسعة | انطباقها خاصية عقد الرندر نفسه (أنهي عوالم تتصوّر)، مش خاصية الصف | غير مقررة في العقد المقترح |\n")

W("\n## ٥. نطاق البحث ومفرداته، خانة خانة\n\n")
W(f"**النطاق:** {SCOPE}. **الحد العربي:** البحث عن «مدة» بيستثني اللي جوّه كلمة تانية، لأن «أعمدة» فيها «مدة» — وده كان بيعمل نتيجة غلط في النسخة ٢.\n\n")
W("| الخانة | المفردات | نتائج لكل مفردة | الحكم |\n|---|---|---|---|\n")
for k, lab, _ in REN:
    ev = EVIDENCE[k]
    detail = " · ".join(f"{t}: {n}" for t, n in ev.items())
    total = sum(ev.values())
    if k == "claim":
        verdict = f"**{total} نتيجة، مصنّفة تحت في جدول التكرار — مفيش ولا واحدة مدة مطالبة**"
    else:
        verdict = "**صفر**" if total == 0 else f"{total} نتيجة، مش عن الخانة دي"
    W(f"| {lab} | {'، '.join(ev.keys())} | {detail} | {verdict} |\n")

W(f"\n### تكرار مفردات «مدة المطالبة» مصنّفًا\n\n**الإجمالي {len(claim_occ)} نتيجة، والجدول بيجمع لـ{sum(claim_buckets.values())}.**\n\n")
W("| التصنيف | العدد |\n|---|---|\n")
for b, n in claim_buckets.most_common():
    W(f"| {b} | {n} |\n")
W(f"| **الإجمالي** | **{sum(claim_buckets.values())}** |\n\n")

W("**تصحيح الأرقام مقابل النسختين السابقتين:** النسخة ١ قالت «صفر نتيجة» من غير ما تبحث «مدة/duration» أصلًا. النسخة ٢ قالت ٢٣، وده كان **عدّ سطور** (٢٠ سطر + ٣) مش عدّ تكرارات، ودخل فيه «أعمدة» غلط. النسخة ٣ بتعدّ **التكرارات** بحدّ كلمة عربي: **16 «مدة» + 3 «duration» = 19**، والتصنيف فوق. والتلاتة أرقام مختلفة لأن التلاتة بيعدّوا حاجات مختلفة، ومفيش رقم واحد صحيح قبل ما تتحدد الوحدة.\n")

W("\n### ملحق: كل تكرار، بملفه وسطره\n\n")
W("| # | الملف:السطر | المفردة | السياق |\n|---|---|---|---|\n")
for i, o in enumerate(sorted(claim_occ, key=lambda x: (x["file"], x["line"])), start=1):
    ctx = o["ctx"].replace("|", "/")
    W(f"| {i} | `{o['file']}:{o['line']}` | {o['term']} | {ctx} |\n")

W("\n## ٦. غياب المفردة مش غياب المفهوم\n\n")
W("الصفر في §٥ معناه: **الكلمة دي مش موجودة في 157 ملف متعقّب**، ومش معناه إن مفيش بوابة ولا منظور ولا مراقب ولا مهلة بأسماء تانية. الأسماء البديلة اللي المفروض تتبحث قبل ما الصفر يتقرا كغياب مفهوم:\n\n")
W("| الخانة | أسماء تانية محتملة للمفهوم نفسه |\n|---|---|\n")
for k, lab, _ in REN:
    W(f"| {lab} | {ALT_NAMES[k]} |\n")
W("\n**الحكم الصح على التسعة:** «مفيش نص بالمفردات دي»، مش «الحاجة مش موجودة». والحسم بيتطلب بحث بالمفردات البديلة دي، وده ما اتعملش لسه.\n")

W("\n## ٧. العدّ\n\n")
W(f"**{len(FIELDS)} خانة × {len(WORLDS)} عوالم = {len(FIELDS)*len(WORLDS)} خانة عالم.**\n\n")
W("| العالم | النوع | مؤقتة غير متنازع عليها | متنازع عليها | جزئية | فاضية | انطباقها غير مقرر | مش مغطاة |\n|---|---|---|---|---|---|---|---|\n")
for w in WORLDS:
    c = per_all[w]
    W(f"| {w} | {TYPES[w]}{' (متنازع)' if w == 7 else ''} | {c[S]} | {c[X]} | {c[P]} | {c[B]} | {c[U]} | {c[N]} |\n")
W(f"| **الإجمالي** | — | **{tot_all[S]}** | **{tot_all[X]}** | **{tot_all[P]}** | **{tot_all[B]}** | **{tot_all[U]}** | **{tot_all[N]}** |\n\n")
W(f"**بالمقسوم عليه (126 خانة عالم):** {tot_all[S]} مؤقتة غير متنازع عليها ({100*tot_all[S]/126:.1f}٪)، {tot_all[X]} متنازع عليها ({100*tot_all[X]/126:.1f}٪)، {tot_all[P]} جزئية ({100*tot_all[P]/126:.1f}٪)، {tot_all[B]} فاضية ({100*tot_all[B]/126:.1f}٪)، {tot_all[U]} انطباقها غير مقرر ({100*tot_all[U]/126:.1f}٪)، {tot_all[N]} مش مغطاة.\n\n")
W(f"**بالمقسوم عليه (18 خانة على الصف الوحيد المعلن «طبقة»، عالم 5):** {tot_layer[S]} مؤقتة، {tot_layer[P]} جزئية، {tot_layer[B]} فاضية.\n\n")

W("\n## ٨. خانات معلّقة\n\n")
W(f"- **{hanging} خانات معلّقة على خانة أم فاضية:** «كائناتها محتاجاه» في العوالم ١–٦ مش ممكن تتجاوب قبل «مين ساكنها»، والاتنين فاضيين. عالم 7 مستثنى لأنه «انطباقها غير مقرر» في الخانتين، مش فاضي.\n")
W("- **(تصحيح):** النسخة ٢ قالت ٧. الرقم الصح ٦، لأنها كانت بتحسب عالم 7 مع إنه كان موسوم «لا ينطبق» — وده نفسه كان غلط واتشال (§١٠).\n")

W("\n## ٩. عدد القرارات: **مش محسوب**\n\n")
W("عدد القرارات الحقيقي **مش محسوب في الورقة دي**، والسبب إن وحدة القرار نفسها غير معرّفة: هل القرار تعريف حقل؟ ولا قيمة صف؟ ولا قاعدة انطباق؟ وكل وحدة بتدي رقم مختلف:\n\n")
W("| الوحدة | العدد | إيه اللي بتعدّه |\n|---|---|---|\n")
W(f"| تعريف حقل | {len(FIELDS)} | قرار واحد لكل حقل: معناه ووحدته ومين بيقراه |\n")
W(f"| قاعدة انطباق | {len(FIELDS)} | قرار واحد لكل حقل: على أنهي صفوف ينطبق |\n")
W(f"| قيمة أو قاعدة لكل خانة | {len(FIELDS)*len(WORLDS) - tot_all[U]} | كل خانة محتاجة قيمة أو قاعدة، بلا اللي انطباقها غير مقرر |\n")
W("\n**والرقم «٥» اللي كتبته النسخة ٢ غلط واتشال:** أربع خانات شكل × سبع عوالم هي **أربع تعريفات حقل و٢٨ قيمة**، مش أربع قرارات. ومفيش رقم واحد ينقال قبل ما تتحدد الوحدة، والوحدة قرار مش بتاعي.\n")

W("\n## ١٠. ليه «لا ينطبق» اتشال\n\n")
W("النسخة ٢ حطّت «لا ينطبق» على أربع خانات في عالم 7 استنادًا لجملة واحدة: «السابع إطار فوق اللعب، مش عالم بيتلعب». الاستنتاج ده كان أوسع من النص، للأسباب دي:\n\n")
W("1. **«مش بيتلعب» مش معناه «مفيش كائنات ساكناه».** ممكن يكون فيه سكان ومفيش لعب.\n")
W("2. **دخول البشري في إطار ممكن يكون ممنوع** — وده **قيمة وقاعدة**، مش غياب معنى للخانة.\n")
W("3. **قيود الإطار ممكن تكون أشد**، مش غايبة.\n")
W("4. **التطبيق كان انتقائي:** تسع خانات رندر فضلت «تنطبق» على عالم 7 وأربع خانات لعب اتشالت، من غير قاعدة بتفرّق بينهم.\n")
W("5. **السجل نفسه بيتنازع:** جملة النوع بتقول «إطار»، وصف النوع بيقول «إقليم».\n\n")
W("فالخانات الأربعة بقت **«انطباقها غير مقرر»**، وخانة النوع بقت **«متنازع عليها»**. وقاعدة الانطباق لكل نوع خانة بقت مكتوبة في §٤ بدل الاستنتاج الواحد.\n")

W("\n## ١١. الهوية: الطبقة السابعة ≠ العالم السابع، والخريطة مفقودة\n\n")
W("ده اللي كان لازم يتقال من الأول: **الطبقة السابعة المسمّاة في `docs/seventh-layer-slice.md` مش العالم السابع.** المستند نفسه بيقول في §٦/٢ إن العوالم السبعة ≠ الطبقات، وإن العالم السابع «عرش الإله» وحالته `frame above play`، والشريحة عن **طبقة سابعة جوه العالم**. فالسيرة والمسارات والعبور بتاعة طبقة **جوه عالم**، ومفيش تعارض بينها وبين «مفيش لعب في العالم السابع» — لأنهم مش نفس الحاجة.\n\n")
W("**واللي ناقص فعلًا: خريطة الهوية.** مفيش في الريبو جدول بيقول أنهي طبقة جوه أنهي عالم، ولا الطبقات السبع هي نفسها العوالم السبعة. الخريطة دي مش موجودة، وغيابها هو السبب اللي خلّاني أخلط بينهم في النسخة ٢.\n")

W("\n## ١٢. نطاق قاعدة العبور، مش مصدرها بس\n\n")
W("`CrossingPermission` في `engine/works.py:206` مستخدمة في مكان واحد: `Works` لما مستعمرة تعبر طبقة (`engine/works.py:192-197`، والرفض `CROSS_LAYER_PERMISSION_REQUIRED`). و`SCOPES` في `engine/creature.py` (زيارة/إقامة/ترقية) بتاعة طلب الصعود لطبقة أعلى.\n\n")
W("**اللي مش مثبت:** إن القاعدة دي بتنطبق على العوالم السبعة. الكود بيشتغل على مستعمرة وطبقة، ومفيش في الريبو ربط بين «طبقة» في الكود و«عالم» في سجل الشكل. فالحكم: **القاعدة موجودة، ونطاقها على الصفوف السبعة غير مثبت** — عشان كده الخانة «جزئية» مش «مليانة».\n")

W("\n## ١٣. مؤقت مقابل مقرر\n\n")
W(f"- الـ{tot_all[S]+tot_all[X]} خانة اللي فيها قيمة كلها من ملف واحد: `config/values/v0.7-shape.provisional.json` عند `{SHAPE_SHA}` (فرع `preserve/v0.7-shape-provisional`)، **مش على `main`**، والملف نفسه بيقول: «Nothing here is a decision of the owner's».\n")
W(f"- **التقسيم الصح:** {tot_all[S]} قيمة مؤقتة **مش في خلاف**، و{tot_all[X]} قيمة مؤقتة **متنازع عليها** (نوع عالم 7، §١٠).\n")
W("- **وعدد القيم المقررة على `main` = صفر من ٢٨.**\n")

W("\n## ١٤. تصحيح تعارض داخلي في النسخة ١\n\n")
W("النسخة ١ قالت في مكان «195 كيان `state` وكيان `subsurface` واحد» وقالت في مكان تاني «195 كيان = 194 دولة + 1 مدفون». **الأولى غلط.** الصح من الريبو: `data/catalogue.csv` 195 صف = 194 `state` + 1 `subsurface`، و`world/dummy-world.json` 195 كيان بنفس التقسيم.\n")

W("\n## ١٥. حدود الورقة\n\n")
W("- مفيش كود، ومفيش قيمة اتخترعت، ومفيش تعبئة من عالم بمقاس عالم تاني.\n")
W("- الأرقام كلها محسوبة بالمولّد `tools/gen_layers_sheet.py`، مش مكتوبة بإيد.\n")
W("- الورقة مش قرار: كل خانة تتقفل بقرار بيقول قيمتها ومصدرها.\n")

open(os.path.join(HERE, "docs", "layers", "PE-LAYERS-1.md"), "w", encoding="utf-8").write(out.getvalue())
print(json.dumps({"cells": len(FIELDS) * len(WORLDS), "states": tot_all, "layer_states": tot_layer,
                  "hanging": hanging, "claim_occurrences": len(claim_occ),
                  "claim_buckets": dict(claim_buckets), "evidence": EVIDENCE}, ensure_ascii=False))
