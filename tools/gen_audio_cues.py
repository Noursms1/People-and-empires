# -*- coding: utf-8 -*-
"""Builds PE-AUDIO-1: the state, mood and cue table, bound to the game state the engine actually records.

His rule (31 Dec 13:13), and it is binding:
  - mood comes from RECORDED game state, never from a general impression of a layer;
  - sonic identity attaches to a layer's id and order only AFTER that layer is defined, so the six layers
    before the seventh carry NO identity in this table — blank, not filled;
  - the seventh layer with its three paths is the only part that can carry a preliminary identity today;
  - every cue needs an entry condition, an exit condition and deliberate hysteresis between them, plus an
    explicit priority when two states compete.

The table is built from the recorded state by extraction, not by memory: the recorded keys are parsed out of
`engine/tick.py`'s state() function, and every cue row's field must be one of them or the build fails. A
quantity the tick computes but does not persist cannot drive a cue, and is listed as a gap instead.
"""
import ast, io, os, subprocess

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

# field, label, condition, mood, cue, entry, exit, hysteresis, priority
# priority: 1 is highest and wins when two states compete.
CUES = [
    dict(field="stab", cond="الاستقرار تحت 40", mood="عدم استقرار",
         cue="نبض واطي ثابت، من غير طبقات فوقه، وبيسيب فراغ في الوسط",
         entry="stab < 40", exit="stab > 48", hyst="8 نقاط", pri=1),
    dict(field="sat_coverage", cond="تغطية درجة الرضا تحت 60",
         mood="غموض — الدرجة نفسها مش موثوقة",
         cue="طبقة معلّقة على نغمة واحدة، من غير قرار واضح، وبتسيب مساحة",
         entry="sat_coverage < 60", exit="sat_coverage > 70", hyst="10 نقاط", pri=1),
    dict(field="log", cond="السجل فيه «satisfaction unknown»",
         mood="صمت — مفيش درجة تتقال",
         cue="سكوت مقصود: مفيش طبقة موسيقية، بس أثر الغرفة",
         entry="السطر موجود في log", exit="sat بقى معروف", hyst="تكة كاملة", pri=1),
    dict(field="sat", cond="الرضا تحت 35", mood="سخط",
         cue="خط لحني ضيّق بيتكرر، وآلة واطية بتحت الضرب",
         entry="sat < 35", exit="sat > 42", hyst="7 نقاط", pri=2),
    dict(field="legit", cond="الشرعية بتقل (Δ ≤ −1 في التكة)",
         mood="شرعية بتتآكل",
         cue="طبقة كانت ثابتة وبدأت تنزل نص درجة، والهارموني بيسيب",
         entry="Δlegit ≤ −1", exit="Δlegit ≥ 0 لتكتين", hyst="تكتين", pri=2),
    dict(field="opp", cond="المعارضة فوق 60", mood="معارضة منظمة",
         cue="إيقاع ثابت بيتقدّم، وطبقة تانية بترد عليه",
         entry="opp > 60", exit="opp < 52", hyst="8 نقاط", pri=2),
    dict(field="infl", cond="التضخم فوق 15", mood="تضخم",
         cue="طبقة بتتنفس بسرعة مع كل تكة، والميزان بيميل",
         entry="infl > 15", exit="infl < 11", hyst="4 نقاط", pri=2),
    dict(field="pop", cond="السكان بينزلوا تكتين ورا بعض", mood="نزيف سكاني",
         cue="طبقة رفيعة بتخفت تدريجيًا، من غير انقطاع",
         entry="Δpop < 0 لتكتين", exit="Δpop ≥ 0", hyst="تكتين", pri=2),
    dict(field="sat", cond="الرضا فوق 65 وبيزيد", mood="رضا",
         cue="فترة مفتوحة، آلة هوائية بتاخد القرار، والإيقاع خفيف",
         entry="sat ≥ 65", exit="sat < 58", hyst="7 نقاط", pri=3),
    dict(field="debt", cond="الدين فوق 90% من الناتج", mood="عبء مالي",
         cue="طبقة واطية مستمرة تحت كل حاجة، ومابتطلعش",
         entry="debt > 90", exit="debt < 82", hyst="8 نقاط", pri=3),
    dict(field="sat", cond="الرضا بين 40 و65", mood="تعادل حذر",
         cue="طبقتين متبادلتين، مفيش واحدة بتاخد القرار",
         entry="40 ≤ sat < 65", exit="sat < 35 أو sat ≥ 65", hyst="5 نقاط", pri=4),
    dict(field="gdppc", cond="دخل الفرد زاد تلات تكات ورا بعض", mood="نمو",
         cue="حركة صاعدة بطيئة، بتتحل كل تكة خطوة",
         entry="Δgdppc > 0 ×3", exit="Δgdppc ≤ 0", hyst="تكة", pri=4),
]

# quantities the tick computes but does not persist: they cannot drive a cue until the state records them
GAPS = [
    ("war", "الحرب", "`engine/tick.py` بيحسب `self.war` وبيستخدمه، ومش بيروح لـ`state()` — فمفيش حالة مسجلة للحرب"),
    ("food_cap / energy / unemp", "الأكل والطاقة والبطالة",
     "محسوبين في `Country` ومش في `state()` — فمفيش حالة مسجلة"),
    ("mil_share / personnel / equip / train / tech", "الجيش والتسليح",
     "محسوبين ومش مسجلين — فمفيش حالة مسجلة"),
    ("works / research", "الأعمال والبحث",
     "`engine/works.py` فيه قاعدة الإذن، ومفيش حالة أعمال أو بحث في `state()`"),
    ("treaty / sanction / council / aid / trade route", "التعايش",
     "مفيش كود خالص في `engine/` — بحثنا عن الخمسة ولقينا صفر، فمفيش حالة ولا إشارة"),
]

IDENTITY_BLANK = [f"layer-{i}" for i in range(1, 7)]
PATHS = [
    ("visit", "زيارة", "صوت رفيع قصير، بيدخل وبيخرج، ومابيستقرش — **مقترح مبدئي، منتظر موافقته**"),
    ("residence", "إقامة", "طبقة مستقرة بتفضل وبتتفرّع ببطء — **مقترح مبدئي، منتظر موافقته**"),
    ("promotion", "ترقية", "حركة صاعدة بتحل لفوق وتقفل — **مقترح مبدئي، منتظر موافقته**"),
]

fields_used = {c["field"] for c in CUES}
missing = fields_used - RECORDED
assert not missing, missing
prios = sorted({c["pri"] for c in CUES})
assert prios == list(range(1, max(prios) + 1)), prios

out = io.StringIO(); W = out.write
W("# PE-AUDIO-1 — جدول الحالة والمزاج والإشارة الصوتية\n\n")
W("**الحالة:** جدول مقترح للنقاش، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **النسخة:** ١، ٣١ ديسمبر ٢٠٢٦.\n\n")
W("**القاعدة الملزمة (قراره):** المزاج **بييجي من حالة اللعبة المسجلة**، مش من انطباع عام عن طبقة. والهوية الصوتية **بتتعلّق برقم الطبقة وترتيبها بعد ما الطبقة تتعرّف**، فستة من السبع **هويتهم فاضية هنا بقصد**. وكل إشارة ليها **شرط دخول وشرط خروج وفجوة مقصودة بينهم**، و**أولوية صريحة** لما حالتين يتنافسوا.\n\n")

W("## ٠. إيه اللي بيتسجل فعلًا\n\n")
W("الحالة اللي المحرك بيسجلها ويسترجعها من لقطة واحدة، من `engine/tick.py` دالة `state()`، لكل بلد: `"
  + "`, `".join(sorted(RECORDED)) + "`.\n\n")
W(f"**عدد المفاتيح المسجلة: {len(RECORDED)}.** والجدول تحت **مابيستخدمش غير المفاتيح دي**، والبناء بيفشل لو صف بيشير لحقل مش مسجل.\n\n")
W("**الفرق المهم:** فيه كميات المحرك **بيحسبها ومابيسجلهاش** (الحرب، الأكل، الطاقة، البطالة، الجيش، الأعمال، البحث)، وفيه أنظمة التعايش اللي **مالهاش كود خالص**. دي مش إشارات، دي **فجوات في الحالة** مسجلة تحت (§٣)، لأن المزاج من حالة غير مسجلة يبقى انطباع، وده اللي القاعدة بتمنعه.\n")

W("\n## ١. الجدول: حالة ← مزاج ← إشارة\n\n")
W("| # | الحالة المسجلة | الشرط | المزاج | الإشارة | الدخول | الخروج | الفجوة (هيستيريسيس) | الأولوية |\n|---|---|---|---|---|---|---|---|---|\n")
for i, c in enumerate(CUES, start=1):
    W(f"| {i} | `{c['field']}` | {c['cond']} | **{c['mood']}** | {c['cue']} | {c['entry']} | {c['exit']} | {c['hyst']} | {c['pri']} |\n")

W("\n### الأولوية — القاعدة\n\n")
W("**1 هي الأعلى.** لما حالتين يتنافسوا، الأعلى بتاخد الإشارة، والتانية **بتنزل لمستوى خلفية** ومابتتشالش. ولو الحالة الأعلى خرجت، اللي تحتها بترجع **من غير ما تعيد الدخول من الأول** — وده اللي بيمنع الرفرفة عند الحدود.\n\n")
W("| الأولوية | الحالات |\n|---|---|\n")
for p in prios:
    names = "، ".join(c["mood"] for c in CUES if c["pri"] == p)
    W(f"| {p} | {names} |\n")
W("\n**والفجوة في كل صف مكتوبة كرقم أو كتكة:** الفرق بين شرط الدخول وشرط الخروج. يعني الرقم لازم **يعدّي الحد بمسافة** قبل ما الإشارة تتغير، مش يلمسه ويرجع.\n")

W("\n## ٢. الهوية الصوتية: فاضية للستة، ومبدئية للسابعة\n\n")
W("| الطبقة | الهوية |\n|---|---|\n")
for i in IDENTITY_BLANK:
    W(f"| `{i}` | **فاضية بقصد** — الهوية بتتعلّق بالرقم والترتيب **بعد** ما الطبقة تتعرّف. مفيش اختراع تحت اسم مزاج |\n")
W("| `layer-7` | **معروفة بترتيبها بس**، وفيها تلات مسارات مسجلة (`engine/creature.py:40`)، ودي الجزء الوحيد اللي يقدر يشيل هوية مبدئية النهاردة |\n\n")
W("| المسار | الهوية المبدئية |\n|---|---|\n")
for code, name, desc in PATHS:
    W(f"| `{code}` ({name}) | {desc} |\n")

W("\n## ٣. الفجوات: حالة مش مسجلة، فمفيش إشارة\n\n")
W("| الحالة الغايبة | إيه هي | الدليل |\n|---|---|---|\n")
for f, lab, why in GAPS:
    W(f"| `{f}` | {lab} | {why} |\n")
W("\n**ومعناها:** إشارات الحرب والجيش والتعايش **مش ممكن تتكتب النهاردة** بلا ما الحالة تتسجل الأول. والخطوة اللي بتفتحها مش موسيقية، هي **إضافة الحقول لـ`state()`**.\n")

W("\n## ٤. اللي محتاج قراره\n\n")
W("1. **الأرقام** في عمودي الدخول والخروج والفجوة: مقترحة، مش من ملف القيم، ومحتاجة موافقته.\n")
W("2. **الأولويات**: الترتيب الحالي (الأولوية 1 للحالة اللي بتخلي الدرجة نفسها مش موثوقة، وبعدها الاستقرار) مقترح.\n")
W("3. **الهوية المبدئية للسابعة** بمساراتها التلاتة: مقترحة بالكلام، ومحتاجة موافقته قبل أي توليد.\n")
W("4. **أي حالة تتسجل الأول** من الفجوات، لأنها بتفتح إشارات مش موجودة.\n")

W("\n## ٥. حدود الملف\n\n")
W("- مفيش صوت اتولّد، ومفيش كود، ومفيش اسم طبقة اتخترع، ومفيش هوية اتملت لطبقة غير معرّفة.\n")
W(f"- المفاتيح المسجلة مستخرجة من `engine/tick.py` بالكود، والأرقام من `tools/gen_audio_cues.py`: {len(CUES)} صف إشارة، {len(GAPS)} فجوة، {len(IDENTITY_BLANK)} هوية فاضية.\n")

open(os.path.join(HERE, "docs", "layers", "PE-AUDIO-1.md"), "w", encoding="utf-8").write(out.getvalue())
print({"recorded_keys": len(RECORDED), "cue_rows": len(CUES), "gap_rows": len(GAPS),
       "identity_blank": len(IDENTITY_BLANK), "path_rows": len(PATHS),
       "fields_used": sorted(fields_used), "priorities": prios})
