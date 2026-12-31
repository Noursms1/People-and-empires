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
H2 = "تاريخ اللقطات (`snapshots` في `engine/store.py`)، آخر تكتين"
H3 = "تاريخ اللقطات (`snapshots` في `engine/store.py`)، آخر ٣ تكات"

# field, condition, mood, cue, entry, exit, hysteresis, priority, history source
CUES = [
    dict(field="log", cond="السجل فيه «satisfaction unknown»", mood="صمت — مفيش درجة تتقال",
         cue="سكوت مقصود: مفيش طبقة موسيقية، بس أثر الغرفة",
         entry="السطر موجود في log", exit="sat بقى معروف", hyst="تكة كاملة", pri=1, hist=SNAP),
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
         entry="Δlegit ≤ −1", exit="Δlegit ≥ 0 لتكتين", hyst="تكتين", pri=5, hist=H2),
    dict(field="opp", cond="المعارضة فوق 60", mood="معارضة منظمة",
         cue="إيقاع ثابت بيتقدّم، وطبقة تانية بترد عليه",
         entry="opp > 60", exit="opp < 52", hyst="8 نقاط", pri=6, hist=SNAP),
    dict(field="infl", cond="التضخم فوق 15", mood="تضخم",
         cue="طبقة بتتنفس بسرعة مع كل تكة، والميزان بيميل",
         entry="infl > 15", exit="infl < 11", hyst="4 نقاط", pri=7, hist=SNAP),
    dict(field="pop", cond="السكان بينزلوا تكتين ورا بعض", mood="نزيف سكاني",
         cue="طبقة رفيعة بتخفت تدريجيًا، من غير انقطاع",
         entry="Δpop < 0 لتكتين", exit="Δpop ≥ 0", hyst="تكتين", pri=8, hist=H2),
    dict(field="sat", cond="الرضا فوق 65 وبيزيد", mood="رضا",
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
         entry="Δgdppc > 0 ×3", exit="Δgdppc ≤ 0", hyst="تكة", pri=12, hist=H3),
]

# quantities the tick computes but does not persist: they cannot drive a cue until the state records them.
# war is FIRST because it is actually computed and its absence makes the most important audio state impossible.
GAPS = [
    ("war", "الحرب",
     "`engine/tick.py` بيحسب `self.war` ومابيوصلش لـ`state()` — فالحالة الأهم صوتيًا مش مسجلة",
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
    ("دولة اللاعب", "الموسيقى بتعكس حالة الدولة اللي بيلعبها، وبتتغير لما يبدّل تركيزه",
     "محتاج حقل «الدولة المركّز عليها» في حالة اللعب، ومش موجود في `state()`"),
    ("دولة مختارة", "الموسيقى بتتبع اللي اللاعب فاتحه دلوقتي",
     "نفس الحقل، وأخطر: صف واحد ممكن يشتغل على دولة والتاني على دولة تانية في نفس التكة"),
    ("تجميع على العالم", "رقم واحد للعالم كله، من تجميع الدول",
     "محتاج قاعدة تجميع معلنة (متوسط موزون بإيه؟)، وهي مش موجودة"),
]

fields_used = {c["field"] for c in CUES}
missing = fields_used - RECORDED
assert not missing, missing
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
W(f"**عدد المفاتيح المسجلة: {len(RECORDED)}.** والجدول تحت **مابيستخدمش غير المفاتيح دي**، والبناء بيفشل لو صف بيشير لحقل مش مسجل.\n\n")
W("**والفرق اللي بيغيّر التصميم:** الحالة **لكل بلد**، مش للعالم. فأي صف في الجدول بيوصف **دولة**، والسؤال «موسيقى مين بتتسمع؟» سؤال مفتوح (§٢).\n")

W("\n## ١. الجدول: حالة ← مزاج ← إشارة\n\n")
W("| # | الحالة المسجلة | الشرط | المزاج | الإشارة | الدخول | الخروج | الفجوة | الأولوية | مصدر الشرط |\n|---|---|---|---|---|---|---|---|---|---|\n")
for i, c in enumerate(CUES, start=1):
    W(f"| {i} | `{c['field']}` | {c['cond']} | **{c['mood']}** | {c['cue']} | {c['entry']} | {c['exit']} | {c['hyst']} | {c['pri']} | {c['hist']} |\n")

W("\n### الأولوية — الترتيب محكوم مش متروك للذوق\n\n")
W("**1 هي الأعلى.** والقاعدة: **الصمت وعدم المعرفة الأول، وبعدهم غموض التغطية، وبعدهم عدم الاستقرار** — يعني **اليقين مابيتعزفش فوق درجة مش متحققة أبدًا**. فلما `log` يقول إن الرضا مجهول، الإشارة هي **السكوت**، ومهما كان الاستقرار واطي.\n\n")
W("| الأولوية | الحالات |\n|---|---|\n")
for p in prios:
    names = "، ".join(c["mood"] for c in CUES if c["pri"] == p)
    W(f"| {p} | {names} |\n")
W("\n**والفجوة في كل صف مكتوبة كرقم أو كتكة:** الرقم لازم يعدّي الحد بمسافة قبل ما الإشارة تتغير.\n")

W("\n### الاشتقاقات: مش كل شرط بيتقرا من لقطة واحدة\n\n")
W("الشروط اللي فيها **Δ** أو **سلسلة تكات** مش حقول حالة مباشرة، دي **مشتقات من تاريخ اللقطات**. وعمود «مصدر الشرط» بيقول المصدر والنافذة، لأن من غيرهم الشرط **مش قابل لإعادة الحساب من لقطة واحدة**:\n\n")
W(f"- **مباشر من لقطة واحدة:** {sum(1 for c in CUES if c['hist'] == SNAP)} صف.\n")
W(f"- **محتاج تاريخ لقطات:** {sum(1 for c in CUES if c['hist'] != SNAP)} صفوف (`legit` Δ تكتين، `pop` Δ تكتين، `gdppc` سلسلة ٣ تكات).\n")
W("- **والمصدر المسجل** هو جدول `snapshots` في `engine/store.py`، و**النافذة** مكتوبة في كل صف. ولو النافذة اتغيرت، الصف بيتغير معاها — مفيش نافذة ضمنية.\n")
W("- **وصف `log` حالة خاصة:** شرطه **مطابقة نص** في قائمة، وهو هشّ لو الصياغة اتغيرت، فمكتوب صراحة إن مصدره نص السجل مش حقل رقمي.\n")

W("\n## ٢. السؤال المفتوح: مزاج مين؟\n\n")
W("الحالة **لكل دولة**، فقبل أي إشارة لازم يتقرر **مين اللي بيتسمع**:\n\n")
W("| الخيار | معناه | اللي بيحتاجه |\n|---|---|---|\n")
for name, what, needs in FOCAL:
    W(f"| **{name}** | {what} | {needs} |\n")
W("\n**ومخاطر السكوت عن السؤال ده:** لو مفيش حقل «الدولة المركّز عليها»، صف في نفس التكة ممكن يشتغل على **دولة** والتاني على **دولة تانية**، فتطلع موسيقى بتقول حاجة عن عالم مش اللي اللاعب شايفه. **والسؤال ده لصاحب اللعبة، مش قرارنا.**\n")

W("\n## ٣. الهوية الصوتية: فاضية للستة، ومبدئية للسابعة\n\n")
W("| الطبقة | الهوية |\n|---|---|\n")
for i in IDENTITY_BLANK:
    W(f"| `{i}` | **فاضية بقصد** — الهوية بتتعلّق بالرقم والترتيب **بعد** ما الطبقة تتعرّف |\n")
W("| `layer-7` | **معروفة بترتيبها بس**، وفيها تلات مسارات مسجلة (`engine/creature.py:40`) |\n\n")
W("| المسار | الهوية المبدئية |\n|---|---|\n")
for code, name, desc in PATHS:
    W(f"| `{code}` ({name}) | {desc} |\n")
W("\n**والهوية المبدئية دي على نفس حدّ الأرقام:** مقترح تجربة، مش قيمة عالم مقررة، ومحتاج موافقته.\n")

W("\n## ٤. الفجوات: حالة مش مسجلة، فمفيش إشارة\n\n")
W("| # | الحالة الغايبة | إيه هي | الدليل | الشرط قبل أي إشارة |\n|---|---|---|---|---|\n")
for i, (f, lab, why, cond) in enumerate(GAPS, start=1):
    W(f"| {i} | `{f}` | {lab} | {why} | {cond} |\n")
W("\n**والحرب الأولى في الطابور:** هي **محسوبة فعلًا** في المحرك وغيابها بيمنع أهم حالة صوتية. **وبشرط:** تعريف الحقل ووحدته ووقت تسجيله يتحددوا **قبل** أي إشارة، وإلا يبقى اللي بيتسجل رقم من غير معنى.\n")

W("\n## ٥. اللي محتاج قراره\n\n")
W("1. **مزاج مين** (§٢): دولة اللاعب، ولا دولة مختارة، ولا تجميع على العالم.\n")
W("2. **الأرقام** في الدخول والخروج والفجوة: **مقترحات تجربة مؤقتة**، مش قيم عالم مقررة، ومحتاجة موافقته.\n")
W("3. **الترتيب** (صمت ← غموض تغطية ← عدم استقرار ← الباقي): محكوم بقاعدته، ومحتاج تثبيت.\n")
W("4. **الهوية المبدئية للسابعة** بمساراتها التلاتة: مقترحة بالكلام.\n")
W("5. **الحرب أول حقل يتسجل**، بتعريف ووحدة ووقت تسجيل قبل أي إشارة.\n")

W("\n## ٦. حدود الملف\n\n")
W("- مفيش صوت اتولّد، ومفيش كود، ومفيش اسم طبقة اتخترع، ومفيش هوية اتملت لطبقة غير معرّفة، ومفيش رقم اتقدم كقيمة عالم.\n")
W(f"- المفاتيح المسجلة مستخرجة من `engine/tick.py` بالكود: {len(CUES)} صف إشارة، {len(GAPS)} فجوة، {len(IDENTITY_BLANK)} هوية فاضية، {len(PATHS)} مسار مبدئي.\n")

open(os.path.join(HERE, "docs", "layers", "PE-AUDIO-1.md"), "w", encoding="utf-8").write(out.getvalue())
print({"recorded_keys": len(RECORDED), "cue_rows": len(CUES), "gap_rows": len(GAPS),
       "identity_blank": len(IDENTITY_BLANK), "path_rows": len(PATHS),
       "direct_rows": sum(1 for c in CUES if c["hist"] == SNAP),
       "history_rows": sum(1 for c in CUES if c["hist"] != SNAP),
       "priorities": prios, "focal_options": len(FOCAL)})
