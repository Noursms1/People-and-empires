# -*- coding: utf-8 -*-
"""Builds the layers requirements sheet and the render contract, and computes the counts.

Nothing here invents a value: every cell is either filled from a named record or left blank.
"""
import json, subprocess, io, os

WORLDS = [1,2,3,4,5,6,7]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
SHAPE = json.loads(subprocess.check_output(
    ["git", "show", "origin/preserve/v0.7-shape-provisional:config/values/v0.7-shape.provisional.json"],
    cwd=HERE))
dec = SHAPE["decided_by_the_record"]
TYPES = {1:"إقليم",2:"إقليم",3:"إقليم",4:"إقليم",5:"طبقة",6:"إقليم",7:"إطار"}
SRC_TYPE = "سجل الشكل، world_type_evidence"
SRC_SCALE = "سجل الشكل، decided_by_the_record"

SPEC, PART, BLANK = "spec", "partial", "blank"
# requirements channel: (key, label, source-when-filled)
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
 ("planets", "كواكب بين الطبقات"),
 ("stars",   "نجوم"),
 ("holes",   "ثقوب سوداء"),
 ("paths",   "مسارات نقل لحظية في مواضع ثابتة على الخريطة"),
 ("rooms",   "غرف خلفية"),
 ("camera",  "زاوية الكاميرا"),
 ("claim",   "مدة المطالبة"),
 ("witness", "الشهود"),
 ("explain", "قاعدة: الكاميرا تشرح الحدث لما المطالبة تيجي من كائن غير أرضي"),
]

cells = {}   # (world, fieldkey) -> (state, value, source)
for w in WORLDS:
    cells[(w,"type")]  = (SPEC, TYPES[w], SRC_TYPE)
    cells[(w,"side")]  = (SPEC, str(dec["fields_per_side"][str(w)]), SRC_SCALE)
    cells[(w,"depth")] = (SPEC, str(dec["depth"][str(w)]), SRC_SCALE)
    cells[(w,"kind")]  = (SPEC, dec["kind"][str(w)], SRC_SCALE)
    cells[(w,"cross")] = (PART, "قاعدة عامة موجودة، مفيش قيمة لكل طبقة",
                          "engine/creature.py (SCOPES) وengine/works.py (CrossingPermission)")
    for key,_ in REQ + REN:
        if (w,key) not in cells:
            cells[(w,key)] = (BLANK, "", "")

FIELDS = [(k,lab,"req") for k,lab in REQ] + [(k,lab,"ren") for k,lab in REN]

def counts():
    per_world, tot = {}, {SPEC:0, PART:0, BLANK:0}
    for w in WORLDS:
        c = {SPEC:0, PART:0, BLANK:0}
        for k,_,_ in FIELDS:
            st = cells[(w,k)][0]
            c[st] += 1; tot[st] += 1
        per_world[w] = c
    return per_world, tot

def cell_md(w,k):
    st,val,src = cells[(w,k)]
    if st == SPEC:   return val
    if st == PART:   return "جزئي: " + val
    return "—"

per_world, tot = counts()
total_cells = len(FIELDS)*len(WORLDS)
assert sum(tot.values()) == total_cells

out = io.StringIO()
W = out.write
W("# PE-LAYERS-1 — ورقة متطلبات الطبقات\n\n")
W("**الحالة:** ورقة متطلبات، مش كود ومش قرار. **الأساس:** `origin/main` عند `15dcaac`. **التاريخ:** ٣١ ديسمبر ٢٠٢٦.\n\n")
W("الورقة دي بتجاوب سؤال واحد: **إيه اللي الطبقات بتحتاجه، وإيه اللي الريبو بيجاوب عليه فعلًا النهاردة؟** كل خانة إما مليانة من سجل مسمّى، أو فاضية. مفيش قيمة اتخترعت عشان الخانة تبان كاملة.\n\n")
W("## ٠. إيه اللي بيحدد الصفوف، وإيه اللي مش موجود\n\n")
W("- **سبعة عوالم مقررة** في ٢٧ ديسمبر ٢٠٢٦، ومؤجلة في التنفيذ بس (`docs/life-plan-design.md:317`).\n")
W("- **الطبقات جوه العالم مش معرّفة:** صف واحد في الجرد اسمه «تعريف طبقات العالم»، **غير مقرر ومالكه `UNASSIGNED`** (`docs/life-plan-design.md:319`)، و`engine/layer_rule.py` بيرفض أي عالم بيعلن طبقات طالما الصف كده.\n")
W("- **العوالم السبعة ≠ الطبقات**، والفرق مكتوب بنفسه في `docs/seventh-layer-slice.md:114`: العالم السابع اسمه «عرش الإله» وحالته `frame above play`، والخامس نوعه «طبقة».\n")
W("- **الترقيم الوحيد الموجود** للسبعة هو سجل الشكل (`config/values/v0.7-shape.provisional.json` على فرع `preserve/v0.7-shape-provisional`، منشور ٢٨ ديسمبر). فالصفوف تحت هي السبعة بترقيمه، وعمود «نوعها» هو اللي بيقول أنهي واحد فيهم **طبقة** فعلًا.\n")
W("- **المحرّك عنده عالم وهمي واحد** (`world/dummy-world.json`، `world.dummy = true`، ١٩٥ كيان `state`، وكيان `subsurface` واحد). يعني مفيش سبع طبقات يتنفذ عليها كود، والورقة دي بديل التنفيذ مش تنفيذ.\n\n")

W("## ١. قناة المتطلبات — تسع خانات لكل طبقة\n\n")
W("| # | الخانة | " + " | ".join(f"عالم {w}" for w in WORLDS) + " |\n")
W("|---|---|" + "---|"*len(WORLDS) + "\n")
for i,(k,lab,_) in enumerate([(k,l,t) for k,l,t in FIELDS if t=="req"], start=1):
    W(f"| {i} | {lab} | " + " | ".join(cell_md(w,k) for w in WORLDS) + " |\n")
W("\n**المصادر:** النوع من `world_type_evidence` في سجل الشكل. الضلع والعمق والشبكة من `decided_by_the_record` في نفس السجل. قاعدة العبور من `engine/creature.py` (`SCOPES = visit/residence/promotion`) و`engine/works.py` (`CrossingPermission` بمصدر ودليل) — القاعدة موجودة، **والقيمة لكل طبقة لأ**.\n\n")

W("## ٢. عقد الرندر — تسع خانات لكل طبقة\n\n")
W("| # | الخانة | " + " | ".join(f"عالم {w}" for w in WORLDS) + " |\n")
W("|---|---|" + "---|"*len(WORLDS) + "\n")
for i,(k,lab,_) in enumerate([(k,l,t) for k,l,t in FIELDS if t=="ren"], start=10):
    W(f"| {i} | {lab} | " + " | ".join(cell_md(w,k) for w in WORLDS) + " |\n")
W("\nكل التسعة فاضية. البحث في الريبو كله عن «كواكب/كوكب/planet»، «نجوم/نجم»، «ثقب أسود/black hole»، «غرفة خلفية/back room»، «كاميرا/camera»، «شهود/شاهد/witness»، «زاوية/angle»، «نقل لحظي/instantaneous»: **صفر نتيجة** في الكود والبيانات والمستندات. يعني الخانات دي مش ناقصة عند كاتبها — **مفيش حد كتبها لسه**.\n\n")

W("## ٣. العدّ\n\n")
W(f"**{len(FIELDS)} خانة × {len(WORLDS)} طبقات = {total_cells} خانة.**\n\n")
W("| الطبقة | مليانة من سجل | جزئية (قاعدة موجودة، قيمة لأ) | فاضية |\n|---|---|---|---|\n")
for w in WORLDS:
    c = per_world[w]
    W(f"| عالم {w} | {c[SPEC]} | {c[PART]} | {c[BLANK]} |\n")
W(f"| **الإجمالي** | **{tot[SPEC]}** | **{tot[PART]}** | **{tot[BLANK]}** |\n\n")
W(f"**بالمقسوم عليه:** {tot[SPEC]} مليانة، و{tot[PART]} جزئية، و{tot[BLANK]} فاضية، من {total_cells}. والنسبة اللي تهم: **{tot[SPEC]}/{total_cells} = {100*tot[SPEC]/total_cells:.1f}٪** من الخانات ليها قيمة، و**{tot[BLANK]}/{total_cells} = {100*tot[BLANK]/total_cells:.1f}٪** فاضية.\n\n")
W("**والمليان كله من سجل واحد مؤقت:** الأربع خانات اللي في كل صف (النوع، الضلع، العمق، الشبكة) كلها من `v0.7-shape.provisional`، وده ملف **مؤقت** على **فرع تاني** مش على `main`، وبيقول عن نفسه «Nothing here is a decision of the owner's». يعني حتى «المليان» مش مقرر: هو رقم بيبني عليه مؤقتًا.\n\n")

W("## ٤. الأماكن اللي المستندات بتوصفها فعلًا\n\n")
W("العوالم السبعة ترقيم، لكن اللي المستندات بتوصفه بالاسم أربع أماكن. ودي حالتها بنفس الخانات:\n\n")
W("| المكان | اللي موجود بالنص | المصدر | الخانات اللي لسه فاضية |\n|---|---|---|---|\n")
W("| السطح | ١٩٥ كيان: ١٩٤ دولة + كيان مدفون، و٧٤ حقل لكل دولة | `world/dummy-world.json`، `data/fields.csv` | مين ساكنه غير الدولة، ومتطلبات كائناته، والقيود قبل طبيعتها، وكل التسعة بتوع الرندر |\n")
W("| تحت السطح | كيان مدفون واحد (ISR)، **٣ أعماق عرض** (−1، −2، −3)، قاموس لغة **٠.٠ من ١٠٠ معروف (٠ من ٣)** | `docs/underground-lore.md`، `config/entities.json`، `engine/underground.py` | الأعماق **عرض مش قياس**، ومفيش متطلبات كائنات، ومفيش رندر |\n")
W("| الجوف | مكان تحت الأرض للمنضمين والأسر والجيش، بحالته المسجلة، **ونموذجه مش في الريبو** | `engine/entry.py` (`HOLLOW`، `HOLLOW_STATUS = place_under_earth_defined_not_modelled`) | كل حاجة غير الاسم والإسناد (جيش/مهمات/اختفاء) |\n")
W("| الطبقة السابعة | سيرة، ومسارات تلاتة (جنة/نار/خدمة العرش)، وعبور بنطاق وإذن، وحكم من السيرة **بلا معايير** | `engine/creature.py`، `docs/seventh-layer-slice.md` | معايير الحكم، ومتطلبات كائناتها، والقيود، وكل الرندر |\n")

W("\n## ٥. فجوات مفتوحة، زي ما هي\n\n")
for i,g in enumerate([
  "معايير الحكم بين الجنة والنار وخدمة العرش: البنية مبنية من السيرة، والمعايير نفسها مش مقررة.",
  "مقدار زيادة الكراهية رقميًا.",
  "سن الأطفال والحد الدقيق.",
  "عتبة ملكية الطبقة فوق «مدينة واحدة لا تكفي».",
  "نموذج الجوف: مكان معرّف بالاسم والحالة، ونموذجه مش في الريبو.",
  "تعريف طبقات العالم وترتيبها: الصف غير مقرر ومالكه `UNASSIGNED`.",
], start=1):
    W(f"{i}. {g}\n")
W("\n(الستة دي منقولة من `docs/seventh-layer-slice.md` §٥، مش مكتوبة من عندي.)\n\n")

W("## ٦. حدود الورقة\n\n")
W("- **مفيش كود، ومفيش قيمة اتخترعت.** كل خانة فاضية في الجدولين فوق فاضية عن قصد.\n")
W("- **مفيش تعبئة من عالم بمقاس عالم تاني:** التكة ٣٠ يوم في سجل الشكل هي تكة العالم، ومانزلتش في خانة «مدة المطالبة» عشان مفيش مدة مطالبة مقررة.\n")
W("- **الملف مش قرار.** لو عايز خانة تتقفل، القرار بيقول إيه القيمة ومصدرها، والورقة بتتحدّث بعديه.\n")

open(os.path.join(HERE, "docs", "layers", "PE-LAYERS-1.md"), "w", encoding="utf-8").write(out.getvalue())
print(json.dumps({"cells": total_cells, "specified": tot[SPEC], "partial": tot[PART], "blank": tot[BLANK],
                  "per_world": {str(w): per_world[w] for w in WORLDS}}, ensure_ascii=False))
