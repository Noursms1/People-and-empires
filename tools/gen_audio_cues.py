# -*- coding: utf-8 -*-
"""Builds PE-AUDIO-1: the state, mood and cue table, bound to the game state the engine actually records.

His rules (31 Dec 13:13 and 13:21), all binding:
  - mood comes from RECORDED game state, never from a general impression of a layer;
  - sonic identity attaches to a layer's id and order only AFTER that layer is defined, so layer-1..layer-6
    carry NO identity here — blank, not filled; the seventh layer's three paths are the only part that can
    carry a preliminary identity, and that is preliminary on the same limit;
  - every cue needs an entry condition, an exit condition and deliberate hysteresis between them, plus an
    explicit priority when two states compete;
  - the priority tie is ruled: silence and non-knowledge first, then coverage ambiguity, then instability.
    Certainty is never played over an unverified degree;
  - a delta or a log-text condition is a DERIVATIVE of snapshot history, not a direct state field, so the
    history source and the window must be recorded or the entry condition cannot be recomputed from one
    snapshot;
  - every number here is a temporary trial proposal, not a decided world value;
  - the focal entity is unresolved: state is per country, so whose mood is heard is his question, not mine.
"""
import ast, io, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICK = os.path.join(HERE, "engine", "tick.py")


def recorded_keys():
    tree = ast.parse(open(TICK, encoding="utf-8").read())
    keys = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "state":
            for ret in [n for n in ast.walk(node) if isinstance(n, ast.Return)]:
                for d in ast.walk(ret):
                    if isinstance(d, ast.Dict):
                        for k in d.keys:
                            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                                keys.add(k.value)
    return keys


RECORDED = recorded_keys()
assert "sat" in RECORDED and "log" in RECORDED and "countries" in RECORDED, RECORDED

SNAP = "لقطة واحدة كفاية (حقل مباشر)"
# النافذة بتتكتب بوحدتين صريحتين: عدد **الفواصل** وعدد **اللقطات**، ومعاها البداية والنهاية.
# فاصل واحد = لقطتين. فاصلين = ٣ لقطات. ٣ فواصل = ٤ لقطات.
def window(intervals, snapshots):
    return (f"تاريخ اللقطات (`snapshots`): **{intervals} فاصل** = **{snapshots} لقطة** "
            f"(بداية ونهاية)، ومعاها **نسخة دالة الاشتقاق**")

# field, condition, mood, cue, entry, exit, hysteresis, priority, history source
CUES = [
    dict(field="sat_unknown_event", cond="حدث مسجّل بكود: «الرضا مش معروف»", mood="صمت — مفيش درجة تتقال",
         cue="سكوت مقصود: مفيش طبقة موسيقية، بس أثر الغرفة",
         entry="كود الحدث موجود للدولة والتكة", exit="حدث «الرضا معروف» لنفس الدولة", hyst="تكة كاملة", pri=1,
         hist="حدث منظّم: الدولة والتكة والسبب — **مش بحث نصي في log**", recorded=False),
    dict(field="sat_coverage", cond="تغطية درجة الرضا تحت 60",
         mood="غموض — الدرجة نفسها مش موثوقة",
         cue="طبقة معلّقة على نغمة واحدة، من غير قرار واضح، وبتسيب مساحة",
         entry="sat_coverage < 60", exit="sat_coverage > 70", hyst="10 نقاط", pri=2, hist=SNAP),
    dict(field="stab", cond="الاستقرار تحت 40", mood="عدم استقرار",
         cue="نبض واطي ثابت، من غير طبقات فوقه، وبيسيب فراغ في الوسط",
         entry="stab < 40", exit="stab > 48", hyst="8 نقاط", pri=3, hist=SNAP),
    dict(field="sat", cond="الرضا تحت 35", mood="سخط",
         cue="خط لحني ضيّق بيتكرر، وآلة واطية بتحت الضرب",
         entry="sat < 35", exit="sat > 42", hyst="7 نقاط", pri=4, hist=SNAP),
    dict(field="legit", cond="الشرعية بتقل (Δ ≤ −1 في التكة)", mood="شرعية بتتآكل",
         cue="طبقة كانت ثابتة وبدأت تنزل نص درجة، والهارموني بيسيب",
         entry="Δlegit ≤ −1", exit="Δlegit ≥ 0 لتكتين", hyst="تكتين", pri=5,
         hist=window(1, 2), win=(1, 2)),
    dict(field="opp", cond="المعارضة فوق 60", mood="معارضة منظمة",
         cue="إيقاع ثابت بيتقدّم، وطبقة تانية بترد عليه",
         entry="opp > 60", exit="opp < 52", hyst="8 نقاط", pri=6, hist=SNAP),
    dict(field="infl", cond="التضخم فوق 15", mood="تضخم",
         cue="طبقة بتتنفس بسرعة مع كل تكة، والميزان بيميل",
         entry="infl > 15", exit="infl < 11", hyst="4 نقاط", pri=7, hist=SNAP),
    dict(field="pop", cond="السكان بينزلوا تكتين ورا بعض", mood="نزيف سكاني",
         cue="طبقة رفيعة بتخفت تدريجيًا، من غير انقطاع",
         entry="Δpop < 0 لتكتين", exit="Δpop ≥ 0", hyst="تكتين", pri=8,
         hist=window(2, 3), win=(2, 3)),
    dict(field="sat", cond="الرضا 65 أو أكتر", mood="رضا",
         cue="فترة مفتوحة، آلة هوائية بتاخد القرار، والإيقاع خفيف",
         entry="sat ≥ 65", exit="sat < 58", hyst="7 نقاط", pri=9, hist=SNAP),
    dict(field="debt", cond="الدين فوق 90% من الناتج", mood="عبء مالي",
         cue="طبقة واطية مستمرة تحت كل حاجة، ومابتطلعش",
         entry="debt > 90", exit="debt < 82", hyst="8 نقاط", pri=10, hist=SNAP),
    dict(field="sat", cond="الرضا بين 40 و65", mood="تعادل حذر",
         cue="طبقتين متبادلتين، مفيش واحدة بتاخد القرار",
         entry="40 ≤ sat < 65", exit="sat < 35 أو sat ≥ 65", hyst="5 نقاط", pri=11, hist=SNAP),
    dict(field="gdppc", cond="دخل الفرد زاد تلات تكات ورا بعض", mood="نمو",
         cue="حركة صاعدة بطيئة، بتتحل كل تكة خطوة",
         entry="Δgdppc > 0 ×3", exit="Δgdppc ≤ 0", hyst="تكة", pri=12,
         hist=window(3, 4), win=(3, 4)),
]

# quantities the tick computes but does not persist: they cannot drive a cue until the state records them.
# war is FIRST because it is actually computed and its absence makes the most important audio state impossible.
GAPS = [
    ("war", "الحرب",
     "`self.war` **ثابت `0.0`** بيتحدد عند الإنشاء ومفيش كود بيغيّره، وبيتقرا كخصم في درجة الرضا (`engine/derive.py:68`)، ومش في `state()` — يعني الحرب **مش محسوبة** أصلًا، ومفيش رقم يتسجل",
     "**بشرط:** تعريف الحقل ووحدته ووقت تسجيله يتحددوا **قبل** أي إشارة، وإلا يبقى اللي بيتسجل رقم من غير معنى"),
    ("food_cap / energy / unemp", "الأكل والطاقة والبطالة",
     "محسوبين في `Country` ومش في `state()`", "نفس الشرط: التعريف والوحدة ووقت التسجيل"),
    ("mil_share / personnel / equip / train / tech", "الجيش والتسليح",
     "محسوبين ومش مسجلين", "نفس الشرط"),
    ("works / research", "الأعمال والبحث",
     "`engine/works.py` فيه قاعدة الإذن، ومفيش حالة أعمال أو بحث في `state()`", "نفس الشرط"),
    ("treaty / sanction / council / aid / trade route", "التعايش",
     "مفيش كود خالص في `engine/` — صفر نتائج للخمسة", "الأول كود، وبعده تعريف الحالة"),
]

IDENTITY_BLANK = [f"layer-{i}" for i in range(1, 7)]
PATHS = [
    ("visit", "زيارة", "صوت رفيع قصير، بيدخل وبيخرج، ومابيستقرش — **مقترح مبدئي، منتظر موافقته**"),
    ("residence", "إقامة", "طبقة مستقرة بتفضل وبتتفرّع ببطء — **مقترح مبدئي، منتظر موافقته**"),
    ("promotion", "ترقية", "حركة صاعدة بتحل لفوق وتقفل — **مقترح مبدئي، منتظر موافقته**"),
]

FOCAL = [
    ("المرجع", "**دولة وجهة النظر المختارة صراحةً** — والافتراضي **دولة اللاعب** لما يكون بيلعب واحدة",
     "مقرر"),
    ("التجميع على العالم", "**مرفوض كمزاج:** بيخفي الصراع بين الدول جوه متوسط واحد", "مقرر: مش مالك مزاج"),
    ("من غير اختيار", "**مفيش إشارة مزاج دولة خالص** — اللي بيفضل سكوت، أو هوية الطبقة المبدئية بس",
     "مقرر"),
]

# حقول سجل الإشارة: مين بيتسمع، وليه، وفي أي تكة، وعلى أي لقطة
SIGNAL_FIELDS = [
    ("focal_country_id", "الدولة اللي مزاجها بيتسمع", "دايماً لما فيه إشارة دولة"),
    ("focal_reason", "سبب الاختيار: مختارة صراحةً، ولا افتراضي دولة اللاعب", "دايماً"),
    ("focal_tick", "التكة اللي الاختيار كان ساري فيها", "دايماً"),
    ("focal_snapshot_hash", "هاش لقطة الحالة اللي الإشارة اتحسبت عليها", "دايماً"),
]

WAR_FACTS = [
    ("النطاق", "**دولة واحدة** — `self.war` سمة على `Country`، مش زوج دول"),
    ("الوحدة", "**مقدار خصم** بيتضرب في `satisfaction.security_war_penalty` جوه درجة الرضا (مقياس 0–100) — `engine/derive.py:68`"),
    ("مرحلة الحساب", "**عند إنشاء الكائن** (`Country.__init__`، سطر 87: `self.war = 0.0`) — قبل أي تقدّم في التكة"),
    ("قبل النتائج ولا بعدها", "**قبل** — القيمة بتتحدد قبل `advance`، ومابتتغيرش بعده"),
    ("مسجّل؟", "**لأ** — مش في `state()`"),
    ("الصفر مقابل المجهول", "**مش متفرقين:** القيمة **دايماً 0.0** ومفيش أي كود بيغيّرها، فصفر هنا معناه «مفيش حساب»، مش «مفيش حرب»"),
    ("ينفع يتسجل زي ما هو؟", "**لأ** — تسجيله بيسجل **ثابت صفر**، وده أسوأ من غيابه لأنه بيبان كقراءة"),
]

# كل صف لازم يشير لحقل مسجل، إلا اللي معلّم صراحةً إن حالته **مش موجودة** في المحرك.
fields_used = {c["field"] for c in CUES if c.get("recorded", True)}
missing = fields_used - RECORDED
assert not missing, missing
blocked = [c for c in CUES if not c.get("recorded", True)]
prios = sorted({c["pri"] for c in CUES})
assert prios == list(range(1, max(prios) + 1)), prios
assert [c["pri"] for c in CUES] == sorted(c["pri"] for c in CUES), "rows must be in priority order"

out = io.StringIO(); W = out.write
W("# PE-AUDIO-1 — جدول الحالة والمزاج والإشارة الصوتية\n\n")
W("**الحالة:** جدول مقترح للنقاش، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **النسخة:** ٢، ٣١ ديسمبر ٢٠٢٦.\n\n")
W("**القواعد الملزمة (قراره):** المزاج **من حالة اللعبة المسجلة**، مش من انطباع عام عن طبقة. والهوية الصوتية **بتتعلّق برقم الطبقة وترتيبها بعد ما الطبقة تتعرّف**، فستة من السبع **هويتهم فاضية هنا بقصد**. وكل إشارة ليها **شرط دخول وشرط خروج وفجوة مقصودة**، و**أولوية صريحة** لما حالتين يتنافسوا.\n")

W("\n## ٠. إيه اللي بيتسجل فعلًا\n\n")
W("الحالة اللي المحرك بيسجلها ويسترجعها من لقطة واحدة، من `engine/tick.py` دالة `state()`، لكل بلد: `"
  + "`, `".join(sorted(RECORDED)) + "`.\n\n")
W(f"**عدد المفاتيح المسجلة: {len(RECORDED)}.** والجدول تحت **{len(CUES) - len(blocked)} صف** بيشتغل على حقل **مسجل أو مشتق منه**، و**{len(blocked)} صف** متوقف على **حدث مش موجود بعد** في المحرك. والبناء بيفشل لو صف من الأولين أشار لحقل مش مسجل، وبيعتمد الصف المتوقف صراحةً بدل ما يعدّيه.\n\n")
W("**والفرق اللي بيغيّر التصميم:** الحالة **لكل بلد**، مش للعالم. فأي صف في الجدول بيوصف **دولة**، والسؤال «موسيقى مين بتتسمع؟» **محكوم في §٢** (دولة وجهة النظر المختارة).\n")

W("\n## ١. الجدول: حالة ← مزاج ← إشارة\n\n")
W("| # | الحالة المسجلة | الشرط | المزاج | الإشارة | الدخول | الخروج | الفجوة | الأولوية | مصدر الشرط |\n|---|---|---|---|---|---|---|---|---|---|\n")
for i, c in enumerate(CUES, start=1):
    field = f"`{c['field']}`" if c.get("recorded", True) else f"**`{c['field']}` — مش مسجل**"
    W(f"| {i} | {field} | {c['cond']} | **{c['mood']}** | {c['cue']} | {c['entry']} | {c['exit']} | {c['hyst']} | {c['pri']} | {c['hist']} |\n")

W("\n### الأولوية — الترتيب محكوم مش متروك للذوق\n\n")
W("**1 هي الأعلى.** والقاعدة: **الصمت وعدم المعرفة الأول، وبعدهم غموض التغطية، وبعدهم عدم الاستقرار** — يعني **اليقين مابيتعزفش فوق درجة مش متحققة أبدًا**. فلما **حدث «الرضا مش معروف»** يكون مسجلًا للدولة والتكة، الإشارة هي **السكوت**، ومهما كان الاستقرار واطي.\n\n")
W("| الأولوية | الحالات |\n|---|---|\n")
for p in prios:
    names = "، ".join(c["mood"] for c in CUES if c["pri"] == p)
    W(f"| {p} | {names} |\n")
W("\n**والفجوة في كل صف مكتوبة كرقم أو كتكة:** الرقم لازم يعدّي الحد بمسافة قبل ما الإشارة تتغير.\n")

W("\n### الاشتقاقات: مش كل شرط بيتقرا من لقطة واحدة\n\n")
W("الشروط اللي فيها **Δ** أو **سلسلة تكات** مش حقول حالة مباشرة، دي **مشتقات من تاريخ اللقطات**. وعمود «مصدر الشرط» بيقول المصدر والنافذة، لأن من غيرهم الشرط **مش قابل لإعادة الحساب من لقطة واحدة**:\n\n")
W(f"- **مباشر من لقطة واحدة:** {sum(1 for c in CUES if c['hist'] == SNAP)} صفوف.\n")
W(f"- **محتاج تاريخ لقطات:** {sum(1 for c in CUES if 'win' in c)} صفوف.\n")
W(f"- **حدث منظّم:** {len(blocked)} صف — صف الصمت، ومصدره كود حدث مش لقطة ولا نص.\n")
W(f"- **والمجموع: {sum(1 for c in CUES if c['hist'] == SNAP)} + {sum(1 for c in CUES if 'win' in c)} + {len(blocked)} = {len(CUES)}.**\n\n")
W("**ونافذة كل اشتقاق مكتوبة بوحدتين، مش برقم واحد يتفسّر:** عدد **الفواصل** وعدد **اللقطات**، والبداية والنهاية.\n\n")
W("| الشرط | الفواصل | اللقطات | البداية والنهاية | نسخة الدالة |\n|---|---|---|---|---|\n")
for c in CUES:
    if 'win' not in c:
        continue
    intervals, snaps = c['win']
    W(f"| `{c['field']}`: {c['cond']} | **{intervals}** | **{snaps}** | لقطة التكة−{intervals} ولقطة التكة الحالية | مسجلة مع الإشارة |\n")
W("- **والمصدر المسجل** هو جدول `snapshots` في `engine/store.py`، و**النافذة** مكتوبة في كل صف. ولو النافذة اتغيرت، الصف بيتغير معاها — مفيش نافذة ضمنية.\n")
W("- **وصف حدث عدم المعرفة حالة خاصة:** شرطه **حدث منظّم بكود** (الدولة والتكة والسبب) — مش مطابقة نص في `log`. والكود ده **مش موجود في المحرك**، فالصف معلّم **مش قابل للتنفيذ** لحد ما الحدث يتسجل.\n")

W("\n## ٢. مزاج مين؟ — محكوم\n\n")
W("| البند | الحكم | الحالة |\n|---|---|---|\n")
for name, what, status in FOCAL:
    W(f"| **{name}** | {what} | {status} |\n")
W("\n**و«الدولة اللي بيتسمع مزاجها» مش تفصيلة عرض، دي جزء من السجل:** من غيرها صف في نفس التكة ممكن يشتغل على **دولة** والتاني على **دولة تانية**.\n\n")
W("### ٢أ. سجل الإشارة\n\n")
W("| الحقل | اللي بيحمله | إلزامي؟ |\n|---|---|---|\n")
for f, what, req in SIGNAL_FIELDS:
    W(f"| `{f}` | {what} | {req} |\n")
W("\n**وتغيير الاختيار حدث عرض مش حدث عالم:** مابيغيّرش شرط الدخول ولا الخروج، **إلا بإعادة تقييم معلنة** على الدولة الجديدة.\n\n")
W("**والاشتقاقات** (الشروط اللي فيها Δ أو سلسلة تكات) **مشتقات مسجلة مش حقول حالة**: كل شرط بيسمّي **نافذته بالتكات**، و**لقطة بدايته ولقطة نهايته**، و**نسخة دالة الاشتقاق** — من غير التلاتة دول الشرط مش قابل لإعادة الحساب من لقطة واحدة.\n\n")
W("**و«الرضا مش معروف» مش بحث نصي في `log`:** المطلوب **حدث منظّم** بكود، بيحمل **الدولة والتكة وسبب عدم المعرفة**. والصف في الجدول مكتوب على الحدث ده. **والكود ده مش موجود في المحرك النهاردة**، فالصف **مش قابل للتنفيذ** لحد ما الحدث يتسجل — وده مكتوب، مش متجاوز.\n")

W("\n## ٣. الهوية الصوتية: فاضية للستة، ومبدئية للسابعة\n\n")
W("| الطبقة | الهوية |\n|---|---|\n")
for i in IDENTITY_BLANK:
    W(f"| `{i}` | **فاضية بقصد** — الهوية بتتعلّق بالرقم والترتيب **بعد** ما الطبقة تتعرّف |\n")
W("| `layer-7` | **معروفة بترتيبها بس**، وفيها تلات مسارات مسجلة (`engine/creature.py:40`) |\n\n")
W("| المسار | الهوية المبدئية |\n|---|---|\n")
for code, name, desc in PATHS:
    W(f"| `{code}` ({name}) | {desc} |\n")
W("\n**والهوية المبدئية دي على نفس حدّ الأرقام:** مقترح تجربة، مش قيمة عالم مقررة، ومحتاج موافقته.\n")

W("\n## ٤. الحرب: قراية الحساب الحالي قبل تسمية الحقل\n\n")
W("| البند | اللي لقيناه |\n|---|---|\n")
for k, v in WAR_FACTS:
    W(f"| **{k}** | {v} |\n")
W("\n**والنتيجة:** الحرب **مش محسوبة**، هي **ثابت صفر** بيغذي خصم في درجة الرضا. فمفيش «تعريف» يتنقل لـ`state()` زي ما هو: اللي هيتسجل ثابت. **فالحرب مش بتتضاف لـ`state()` دلوقتي**، وبتفضل أول فجوة، والشرط قبل أي إشارة: **تعريف الحرب (إيه هي، وعلى مين، وإمتى بتتحسب) ووحدتها ووقت تسجيلها** يتحددوا الأول، وبعدها تتسجل بنفس التعريف، **ومن غير أي إشارة صوتية لحد ما لقطات حقيقية توجد**.\n")

W("\n### ٤أ. باقي الفجوات\n\n")
W("| # | الحالة الغايبة | إيه هي | الدليل | الشرط قبل أي إشارة |\n|---|---|---|---|---|\n")
for i, (f, lab, why, cond) in enumerate(GAPS, start=1):
    W(f"| {i} | `{f}` | {lab} | {why} | {cond} |\n")

W("\n## ٥. اللي محتاج قراره\n\n")
W("1. **الأرقام** في الدخول والخروج والفجوة: **مقترحات تجربة مؤقتة**، مش قيم عالم مقررة.\n")
W("2. **كود حدث عدم المعرفة**: صيغته ومن بيسجله، لأن صف الصمت متوقف عليه.\n")
W("3. **تعريف الحرب** ووحدتها ووقت تسجيلها، قبل تسجيلها في `state()`.\n")
W("4. **الهوية المبدئية للسابعة** بمساراتها التلاتة: مقترحة بالكلام، وعلى نفس حدّ المؤقت.\n")
W("5. **نسخة دالة الاشتقاق**: مين بيثبتها، وبتتغير إمتى.\n")

W("\n## ٦. حدود الملف\n\n")
W("- مفيش صوت اتولّد، ومفيش كود، ومفيش اسم طبقة اتخترع، ومفيش هوية اتملت لطبقة غير معرّفة، ومفيش رقم اتقدم كقيمة عالم.\n")
W(f"- المفاتيح المسجلة مستخرجة من `engine/tick.py` بالكود: {len(CUES)} صف إشارة، {len(GAPS)} فجوة، {len(IDENTITY_BLANK)} هوية فاضية، {len(PATHS)} مسار مبدئي.\n")

open(os.path.join(HERE, "docs", "layers", "PE-AUDIO-1.md"), "w", encoding="utf-8").write(out.getvalue())
print({"recorded_keys": len(RECORDED), "cue_rows": len(CUES), "blocked_rows": len(blocked),
       "gap_rows": len(GAPS),
       "identity_blank": len(IDENTITY_BLANK), "path_rows": len(PATHS),
       "direct_rows": sum(1 for c in CUES if c["hist"] == SNAP),
       "history_rows": sum(1 for c in CUES if "win" in c),
       "priorities": prios, "focal_options": len(FOCAL)})
