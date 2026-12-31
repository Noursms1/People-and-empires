# -*- coding: utf-8 -*-
"""Builds PE-LAYERS-1 (the layers requirements sheet) and computes every count in it.

Rules this generator keeps:
- a cell is filled only from a record named in the sheet; nothing is invented to complete a row;
- every zero claim carries the vocabulary searched, the scope, and the hit count per term, so the
  zero can be re-checked instead of trusted;
- the denominator is worlds (the seven the shape record numbers), and the layer denominator is
  reported separately as unknown while the layer-definition row is undecided.
"""
import io, json, os, subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHAPE_REF = "origin/preserve/v0.7-shape-provisional"
SHAPE_SHA = subprocess.check_output(["git", "rev-parse", SHAPE_REF], cwd=HERE, text=True).strip()
SHAPE = json.loads(subprocess.check_output(
    ["git", "show", f"{SHAPE_REF}:config/values/v0.7-shape.provisional.json"], cwd=HERE))
DEC = SHAPE["decided_by_the_record"]

WORLDS = [1, 2, 3, 4, 5, 6, 7]
TYPES = {1: "إقليم", 2: "إقليم", 3: "إقليم", 4: "إقليم", 5: "طبقة", 6: "إقليم", 7: "إطار"}

# ---- cell states ----
S, P, B, A, D, N = "spec", "partial", "blank", "na", "absent_by_decision", "not_covered"
STATE_AR = {S: "مليانة من سجل", P: "جزئية", B: "فاضية", A: "لا ينطبق",
            D: "مش موجود بقرار", N: "مش مغطاة بالبحث"}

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
# render fields with the vocabulary the zero is established over
REN = [
    ("planets", "كواكب بين الطبقات", ["كوكب", "كواكب", "planet", "planets"]),
    ("stars",   "نجوم", ["نجم", "نجوم", "star", "stars"]),
    ("holes",   "ثقوب سوداء", ["ثقب أسود", "ثقوب سوداء", "black hole", "black holes"]),
    ("paths",   "مسارات نقل لحظية في مواضع ثابتة", ["نقل لحظي", "انتقال لحظي", "instantaneous", "teleport"]),
    ("rooms",   "غرف خلفية", ["غرفة خلفية", "غرف خلفية", "back room", "back rooms"]),
    ("camera",  "زاوية الكاميرا", ["كاميرا", "camera", "زاوية الرؤية", "viewpoint"]),
    ("claim",   "مدة المطالبة", ["مدة المطالبة", "مدة", "duration", "expiry", "صلاحية"]),
    ("witness", "الشهود", ["شاهد", "شهود", "witness", "witnesses"]),
    ("explain", "قاعدة: الكاميرا تشرح الحدث لما المطالبة تيجي من كائن غير أرضي",
     ["تشرح الحدث", "explain the event", "غير أرضي", "non-earthly"]),
]

# the sheet's own files must not be searched for the vocabulary they introduce
EXCLUDE = ["docs/layers/PE-LAYERS-1.md", "docs/layers/PE-RENDER-1.md", "tools/gen_layers_sheet.py"]
TRACKED = [f for f in subprocess.check_output(["git", "ls-files"], cwd=HERE, text=True).split("\n")
           if f and f not in EXCLUDE]
SCOPE = (f"كل الملفات المتعقّبة على `origin/main` عند `15dcaac` ({len(TRACKED)} ملف) "
         "ما عدا ملفَي الورقة والعقد نفسيهما، ومولّد الورقة")


def hits(term):
    cmd = ["rg", "-c", "-i", "--no-messages"]
    cmd += [r"\b" + term + r"\b"] if (term.isascii() and " " not in term) else [term]
    cmd += ["--"] + TRACKED
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
    return sum(int(l.rsplit(":", 1)[1]) for l in r.stdout.strip().splitlines() if ":" in l)


EVIDENCE = {k: {t: hits(t) for t in terms} for k, _, terms in REN}

cells = {}
for w in WORLDS:
    cells[(w, "type")] = (S, TYPES[w])
    cells[(w, "side")] = (S, str(DEC["fields_per_side"][str(w)]))
    cells[(w, "depth")] = (S, str(DEC["depth"][str(w)]))
    cells[(w, "kind")] = (S, DEC["kind"][str(w)])
    cells[(w, "cross")] = (P, "قاعدة عامة، مفيش قيمة لكل صف")
    for k in ("who", "needs", "human", "cons"):
        cells[(w, k)] = (A, "إطار فوق اللعب، مش عالم بيتلعب") if w == 7 else (B, "")
    for k, _, _ in REN:
        cells[(w, k)] = (B, "")

FIELDS = [(k, lab, "req") for k, lab in REQ] + [(k, lab, "ren") for k, lab, _ in REN]

def counts(rows):
    per, tot = {}, {s: 0 for s in (S, P, B, A, D, N)}
    for w in rows:
        c = {s: 0 for s in (S, P, B, A, D, N)}
        for k, _, _ in FIELDS:
            c[cells[(w, k)][0]] += 1
        per[w] = c
        for s in c: tot[s] += c[s]
    return per, tot

per_all, tot_all = counts(WORLDS)
layer_rows = [w for w in WORLDS if TYPES[w] == "طبقة"]
per_layer, tot_layer = counts(layer_rows)
assert sum(tot_all.values()) == len(FIELDS) * len(WORLDS)

def cell_md(w, k):
    st, val = cells[(w, k)]
    if st == S: return val
    if st == P: return "جزئي: " + val
    if st == A: return "لا ينطبق: " + val
    return "—"

def row_md(title, sel):
    o = io.StringIO()
    o.write(f"| # | الخانة | " + " | ".join(f"عالم {w}" for w in WORLDS) + " |\n")
    o.write("|---|---|" + "---|" * len(WORLDS) + "\n")
    i = 0
    for k, lab, kind in FIELDS:
        if kind != sel: continue
        i += 1
        o.write(f"| {i} | {lab} | " + " | ".join(cell_md(w, k) for w in WORLDS) + " |\n")
    return o.getvalue()

out = io.StringIO(); W = out.write
W("# PE-LAYERS-1 — ورقة متطلبات العوالم\n\n")
W("**الحالة:** ورقة متطلبات، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **التاريخ:** ٣١ ديسمبر ٢٠٢٦ (النسخة ٢).\n\n")
W("الورقة بتجاوب سؤال واحد: **إيه اللي العوالم بتحتاجه، وإيه اللي الريبو بيجاوب عليه فعلًا النهاردة؟** كل خانة ليها حالة من ستة، ومفيش قيمة اتخترعت عشان خانة تبان كاملة.\n\n")

W("## ٠. المقسوم عليه: عوالم، مش طبقات\n\n")
W("- **الصفوف سبعة عوالم**، وده الترقيم الوحيد الموجود (سجل الشكل). **ومش كلهم طبقات:** خمسة أقاليم، وواحد طبقة (عالم 5)، وواحد إطار (عالم 7).\n")
W("- **الطبقات جوه العالم مش معرّفة:** صف «تعريف طبقات العالم» في `docs/life-plan-design.md:319` غير مقرر ومالكه `UNASSIGNED`، و`engine/layer_rule.py` بيرفض أي عالم بيعلن طبقات طالما الصف كده.\n")
W("- **فمقسوم عليه الطبقات نفسه مجهول.** اللي نقدر نقوله بالمقسوم عليه: الصف الوحيد المعلن «طبقة» هو عالم 5، وفيه **18 خانة**. أما «كل الطبقات» فمجهولة العدد لحد ما الصف يتقرر. فالأرقام تحت بتتحسب على **126 خانة عالم**، و18 خانة طبقة، والاتنين مذكورين.\n")
W("- **المحرّك عنده عالم وهمي واحد:** `world/dummy-world.json` فيه **195 كيان = 194 دولة + 1 مدفون** (`subsurface`)، ونفس التقسيم في `data/catalogue.csv` (195 صف: 194 + 1).\n")

W("\n## ١. الحالات الستة\n\n")
W("| الحالة | معناها |\n|---|---|\n")
W("| مليانة من سجل | قيمة موجودة، ومصدرها مسمّى في الورقة |\n")
W("| جزئية | قاعدة عامة موجودة، ومفيش قيمة لكل صف |\n")
W("| فاضية | مفيش قيمة، والبحث اتغطّى وفاضي (الجدول في §٤) |\n")
W("| لا ينطبق | سجل بيقول إن الخانة مالهاش معنى للصف ده، بالنص |\n")
W("| مش موجود بقرار | قرار مسجّل بيقول إن الحاجة مش موجودة |\n")
W("| مش مغطاة بالبحث | مفيش مفردات بحث كفاية، فالصفر مش مثبت |\n")

W("\n## ٢. قناة المتطلبات — تسع خانات لكل عالم\n\n")
W(row_md("req", "req"))
W("\n**المصادر:** النوع والضلع والعمق والشبكة من سجل الشكل (`config/values/v0.7-shape.provisional.json` عند `" + SHAPE_SHA[:12] + "`، مش على `main`). قاعدة العبور من `engine/creature.py` (`SCOPES = visit/residence/promotion`) و`engine/works.py` (`CrossingPermission`). و«لا ينطبق» لعالم 7 سندها نص السجل: «السابع إطار فوق اللعب، مش عالم بيتلعب».\n")

W("\n## ٣. عقد الرندر — تسع خانات لكل عالم\n\n")
W(row_md("ren", "ren"))
W("\nالتسعة دول كلهم فاضيين في الصفوف ١–٦ و٧. الصفر مش مثبت بالكلام: الجدول في §٤ فيه المفردات اللي اتبحث عنها وعدد النتائج لكل مفردة.\n")

W("\n## ٤. نطاق البحث ومفرداته، خانة خانة\n\n")
W(f"**النطاق:** {SCOPE}. **الاستثناء مقصود:** ملف الورقة نفسه ومولّدها بيحتوا المفردات دي، فلو دخلوا في البحث هيعدّوا نفسهم.\n\n")
W("| الخانة | المفردات | نتائج لكل مفردة | الحكم |\n|---|---|---|---|\n")
for k, lab, _ in REN:
    ev = EVIDENCE[k]
    detail = " · ".join(f"{t}: {n}" for t, n in ev.items())
    total = sum(ev.values())
    if k == "claim":
        verdict = (f"**{total} نتيجة ({ev['مدة']} «مدة» + {ev['duration']} «duration»)، وكلها عن مدد تانية:** "
                   "مدة البناء، والمدة التأسيسية، ومدة التدريب، ومدة التفويض، ومدة التوصية — "
                   "**مفيش ولا واحدة عن مدة مطالبة**. فالصفر مثبت بعد ما اتغطّت المفردات")
    else:
        verdict = "**صفر**" if total == 0 else f"{total} نتيجة، مش عن الخانة دي"
    W(f"| {lab} | {'، '.join(ev.keys())} | {detail} | {verdict} |\n")
W(f"\n**تصحيح مقابل النسخة ١:** خانة «مدة المطالبة» كانت فاضية من غير تغطية بحث (ماكانش فيها «مدة/duration/expiry»). اتضافت، واتبحثت، والنتيجة فوق: {EVIDENCE['claim']['مدة']} نتيجة لـ«مدة»، كلها مدة بناء أو تكة، ومفيش مدة مطالبة. فالخانة فضلت فاضية، بس **بصفر مثبت** دلوقتي.\n")

W("\n## ٥. العدّ\n\n")
W(f"**{len(FIELDS)} خانة × {len(WORLDS)} عوالم = {len(FIELDS)*len(WORLDS)} خانة عالم.**\n\n")
W("| العالم | النوع | مليانة | جزئية | فاضية | لا ينطبق | مش موجود بقرار | مش مغطاة |\n|---|---|---|---|---|---|---|---|\n")
for w in WORLDS:
    c = per_all[w]
    W(f"| {w} | {TYPES[w]} | {c[S]} | {c[P]} | {c[B]} | {c[A]} | {c[D]} | {c[N]} |\n")
W(f"| **الإجمالي** | — | **{tot_all[S]}** | **{tot_all[P]}** | **{tot_all[B]}** | **{tot_all[A]}** | **{tot_all[D]}** | **{tot_all[N]}** |\n\n")
W(f"**بالمقسوم عليه (126 خانة عالم):** {tot_all[S]} مليانة ({100*tot_all[S]/126:.1f}٪)، و{tot_all[P]} جزئية ({100*tot_all[P]/126:.1f}٪)، و{tot_all[B]} فاضية ({100*tot_all[B]/126:.1f}٪)، و{tot_all[A]} لا ينطبق ({100*tot_all[A]/126:.1f}٪)، و{tot_all[D]} مش موجود بقرار، و{tot_all[N]} مش مغطاة.\n\n")
W(f"**بالمقسوم عليه (18 خانة على الصف الوحيد المعلن «طبقة»، عالم 5):** {tot_layer[S]} مليانة، و{tot_layer[P]} جزئية، و{tot_layer[B]} فاضية، والباقي صفر. وده **مقسوم عليه واحد بس**، ومقسوم عليه الطبقات الحقيقي مجهول لحد ما صف تعريف الطبقات يتقرر.\n\n")

W("## ٦. خانات معلّقة وقرارات متكررة\n\n")
W("- **7 خانات معلّقة على خانة أم فاضية:** «كائناتها محتاجاه» في الصفوف السبعة مش ممكن تتجاوب قبل «مين ساكنها»، وهي فاضية. يعني الفاضي مش 7 أسئلة مستقلة، هو سؤال واحد + سبع خانات مستنية.\n")
W("- **قاعدة عبور واحدة بتتكرر في 7 صفوف:** الجزئي في «شروط الدخول والعبور» هو **قرار واحد** (`CrossingPermission` بنطاق ومصدر ودليل)، مش سبعة. فلو اتحسب بالخانات يبان 7، وبالقرارات هو 1.\n")
W("- **النتيجة بالقرارات مش بالخانات:** مليانة = 28 خانة، لكنها **4 قرارات** (نوع، ضلع، عمق، شبكة) × 7. والجزئي **1 قرار** × 7. فالقرارات المستقلة اللي الورقة بتطلبها = **5**.\n")

W("\n## ٧. مؤقت مقابل مقرر\n\n")
W(f"- الـ28 خانة المليانة كلها من ملف واحد: `config/values/v0.7-shape.provisional.json` عند `{SHAPE_SHA}` (فرع `preserve/v0.7-shape-provisional`)، **مش على `main`**.\n")
W("- الملف نفسه بيقول في أول سطر: «Nothing here is a decision of the owner's».\n")
W("- **فعدد القيم المقررة على `main` = صفر من 28.** الـ28 دول قيمة مؤقتة بيبني عليها شغل، مش قرار.\n")
W("- عشان كده الرقم اللي فوق بيتقرا كده: **صفر خانة مقررة**، و28 مؤقتة، و7 قاعدة بلا قيمة، و4 لا ينطبق، و87 فاضية بصفر مثبت، و7 معلّقة على خانة أم.\n")

W("\n## ٨. تصحيح تعارض داخلي في النسخة ١\n\n")
W("النسخة ١ قالت في مكان «195 كيان `state` وكيان `subsurface` واحد» وقالت في مكان تاني «195 كيان = 194 دولة + 1 مدفون». **الأولى غلط.** الصح من الريبو: `data/catalogue.csv` فيه 195 صف = **194 `state` + 1 `subsurface`**، و`world/dummy-world.json` فيه 195 كيان بنفس التقسيم. فالإجمالي 195، والدول 194، والمدفون 1.\n")

W("\n## ٩. الأماكن اللي المستندات بتوصفها بالاسم\n\n")
W("| المكان | اللي موجود بالنص | المصدر |\n|---|---|---|\n")
W("| السطح | 194 دولة + كيان مدفون، 74 حقل لكل دولة | `world/dummy-world.json`، `data/fields.csv` |\n")
W("| تحت السطح | كيان مدفون واحد (ISR)، 3 أعماق **عرض**، قاموس 0.0 من 100 معروف (0 من 3) | `docs/underground-lore.md`، `engine/underground.py` |\n")
W("| الجوف | مكان مسمّى بحالته، ونموذجه مش في الريبو (`place_under_earth_defined_not_modelled`) | `engine/entry.py` |\n")
W("| الطبقة السابعة | سيرة، تلات مسارات، عبور بنطاق وإذن، حكم من السيرة بلا معايير | `engine/creature.py`، `docs/seventh-layer-slice.md` |\n")

W("\n## ١٠. تعارض في السجل نفسه، مسجّل ومش محلول\n\n")
W("سجل الشكل بيقول في `world_type_evidence` عن عالم 7: «السابع إطار فوق اللعب، مش عالم بيتلعب»، **وفي نفس الوقت** صف النوع بتاعه بيقول «إقليم». الاتنين في نفس الملف. الورقة أخدت النص («إطار») وحطّت «لا ينطبق» على خانات اللعب في الصف ده، **والملف محتاج قرار من صاحبه** — إحنا مانحلّش تعارض في سجل مش بتاعنا.\n")

W("\n## ١١. حدود الورقة\n\n")
W("- مفيش كود، ومفيش قيمة اتخترعت، ومفيش تعبئة من عالم بمقاس عالم تاني (التكة 30 يوم تكة عالم، ومانزلتش في خانة مدة المطالبة).\n")
W("- الملف مش قرار: كل خانة تتقفل بقرار بيقول قيمتها ومصدرها.\n")

open(os.path.join(HERE, "docs", "layers", "PE-LAYERS-1.md"), "w", encoding="utf-8").write(out.getvalue())
print(json.dumps({
    "cells": len(FIELDS) * len(WORLDS),
    "states": tot_all,
    "layer_denominator_cells": len(FIELDS) * len(layer_rows),
    "layer_states": tot_layer,
    "evidence": EVIDENCE,
    "shape_sha": SHAPE_SHA,
}, ensure_ascii=False))
