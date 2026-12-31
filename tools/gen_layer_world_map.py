# -*- coding: utf-8 -*-
"""Builds PE-MAP-1 v5: the layer identity map after the ruling that a counted layer system exists.

His ruling (31 Dec 12:52), narrower than it sounds:
  - a counted layer system exists and its number is seven;
  - the seven are ONE level system, not seven layers distributed one per world;
  - «the seventh layer» is a row known by its ORDER; the six before it are rows with unknown identity,
    name and boundary, and no names may be invented for them;
  - the system's host or scope is still undecided: inside a single play world, or extended over the map;
  - world 5 is NOT automatically one of the seven: it is a world row typed layer, possibly an extended layer
    or an interface to the system, and its relation to the seven is a separate question;
  - the surface, the hollow and under-the-surface do not enter the seven's count: the surface is a candidate
    place or display level, the hollow is a place, under-the-surface is a display level outside.

So: seven layer rows (one known by order, six unknown), a separate candidate-places section with neutral
identifiers, and world 5 in a relation question. Layer rows carry layer identifiers; candidate places carry
candidate identifiers, so no identifier prejudges a kind.

Three columns never mix: transfer with file and line, justified inference, decision awaiting ruling.
"""
import io, os, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SYSTEM = ("**النظام الممتد** — مقرر؛ والمجهول **موقعها جوه النظام** و**حدّها**، "
          "مش انتماؤها لنظام امتداده متقرر")

# the seven layer rows: identity, name, host/scope, boundary, playable, transfer, inference, decision
LAYERS = [
    dict(id="layer-1", identity="**مجهول**", name="**مفيش اسم، وممنوع يخترع**",
         host=SYSTEM, boundary="**مجهول**", playable="**مجهول**",
         transfer="مفيش: مفيش صف ولا اسم ولا حد في أي مستند",
         inference="مفيش — وممنوع يتولّد من ترتيبه",
         decision="هوية الطبقة الأولى واسمها وحدّها"),
    dict(id="layer-2", identity="**مجهول**", name="**مفيش اسم، وممنوع يخترع**",
         host=SYSTEM, boundary="**مجهول**", playable="**مجهول**",
         transfer="مفيش", inference="مفيش — وممنوع يتولّد من ترتيبه",
         decision="هوية الطبقة التانية واسمها وحدّها"),
    dict(id="layer-3", identity="**مجهول**", name="**مفيش اسم، وممنوع يخترع**",
         host=SYSTEM, boundary="**مجهول**", playable="**مجهول**",
         transfer="مفيش", inference="مفيش — وممنوع يتولّد من ترتيبه",
         decision="هوية الطبقة التالتة واسمها وحدّها"),
    dict(id="layer-4", identity="**مجهول**", name="**مفيش اسم، وممنوع يخترع**",
         host=SYSTEM, boundary="**مجهول**", playable="**مجهول**",
         transfer="مفيش", inference="مفيش — وممنوع يتولّد من ترتيبه",
         decision="هوية الطبقة الرابعة واسمها وحدّها"),
    dict(id="layer-5", identity="**مجهول**", name="**مفيش اسم، وممنوع يخترع**",
         host=SYSTEM, boundary="**مجهول**", playable="**مجهول**",
         transfer="مفيش", inference="مفيش — وممنوع يتولّد من ترتيبه",
         decision="هوية الطبقة الخامسة واسمها وحدّها"),
    dict(id="layer-6", identity="**مجهول**", name="**مفيش اسم، وممنوع يخترع**",
         host=SYSTEM, boundary="**مجهول**", playable="**مجهول**",
         transfer="مفيش", inference="مفيش — وممنوع يتولّد من ترتيبه",
         decision="هوية الطبقة السادسة واسمها وحدّها"),
    dict(id="layer-7", identity="**معروفة بترتيبها بس:** «الطبقة السابعة» — `docs/seventh-layer-slice.md:114`",
         name="**مفيش اسم:** «السابعة» ترتيب. والمسارات التلاتة (جنة/نار/خدمة العرش) مسارات جواها مش أسماء طبقات — `engine/creature.py:40`",
         host="**النظام الممتد نفسه، مش عالم:** بعد حكم النطاق، الطبقة السابعة **صف في نظام ممتد على الخريطة**، مش مستوى جوه عالم معيّن. فاللي لسه مفتوح **حدّها وقاعدة عبورها**، مش أنهي عالم بيستضيفها",
         boundary="**نقل:** عبور بنطاق (زيارة/إقامة/ترقية) وبإذن ومصدر ودليل — `engine/creature.py:40`؛ والمستعمرة عبر طبقة محتاجة إذن مسجل — `engine/works.py:35`، `:197`",
         playable="**نقل:** كائنات بسيرة وقرارات ومسارات — `engine/creature.py`؛ والحكم بين المسارات **مش بيتنفذ** لأن معاييره غير مقررة (`engine/creature.py:34`)",
         transfer="سيرة، تلات مسارات بنطاق، عبور بإذن، وحكم موقوف — `engine/creature.py`؛ وموقعها «داخل العالم» — `docs/seventh-layer-slice.md:114`",
         inference="فيها كائنات بتقرر، ففيها لعب محتمل — **استنتاج من الكود، مش نص**، والحكم على «بتتلعب» لصاحبه",
         decision="إيه حدّها؟ ومن بيعديها وبإذن إيه ونطاق إيه؟"),
]

# places that are NOT in the seven's count: neutral candidate identifiers
CANDIDATES = [
    dict(id="candidate-place-1", what="**مرشّح مكان أو مستوى عرض** — مش طبقة بحكم، ومش داخل في السبعة",
         name="**«السطح» مش معرّف في المستند.** اللي موجود إن الطبقة تحت السطح بتتعرض فوقه: «الطبقة مقفولة لحد ما تتفتح من زرارها في شريط الطبقات» — `docs/catalogue-entities.md:29`؛ وقريبه على السطح مذكور بالاسم — `docs/underground-lore.md:4`",
         transfer="١٩٤ ولاية نوعها `state` على السطح، و١ كيان نوعه `subsurface` — `config/entities.json:3`، `data/catalogue.csv`؛ والسيطرة والمالك — `engine/works.py:219` (`LayerControl`)",
         inference="سيطرة الولايات بتثبت **أماكن بتتلعب على السطح**، **ومابتثبتش إن السطح طبقة** — والاستنتاج الأقوى من كده كان غلط واتشال",
         decision="هل السطح مكان، ولا مستوى عرض؟ وهل بيدخل في نظام الطبقات أصلًا؟"),
    dict(id="candidate-place-2", what="**مكان معروف** — ومفيش دليل إنه طبقة من نظام الطبقات، ومش داخل في السبعة",
         name="**اسم موجود:** hollow earth، `HOLLOW` — `engine/entry.py:40` (`HOLLOW_STATUS = place_under_earth_defined_not_modelled`)",
         transfer="الاسم والحالة — `engine/entry.py:40`؛ ومش مدموج مع تحت السطح ولا underground — `docs/seventh-layer-slice.md:114`",
         inference="الاسم والحالة مسجلين والنموذج لأ — **ده غياب مسجل، مش استنتاج**؛ ومفيش دليل إنه طبقة",
         decision="هل الجوف طبقة من السبعة، ولا مكان جوه حاجة تانية؟"),
    dict(id="candidate-place-3", what="**مستوى عرض، خارج** — مش مكان لعب ومش من السبعة",
         name="**«تحت السطح»** — `docs/catalogue-entities.md:29`",
         transfer="«display only… not measured» (`play_game.py:290-291`)، ومكعباته متحرّشة على الاستقامة مش على قياس (`play_game.py:291`)",
         inference="**الدليل اللي بيحمله هو display only**، مش جملة «مش واحدة من السبع» — لأن الرقم نفسه كان غير مقرر وقت ما اتكتبت، فالجملة بقت متسقة بعده بس **ومابتعملش القرار بأثر رجعي**",
         decision="مفيش: خارج بالدليل (مستوى عرض). ولو عايز يدخل نظام الطبقات، ده قرار جديد"),
]

# world 5 sits in a relation question, not inside the count
WORLD5 = dict(
    id="world-5",
    what="**صف تمثيل نظام الطبقات في مصفوفة العوالم** — مش طبقة تامنة، ومش واحد من السبعة بالافتراض",
    relation="**مقرر:** نظام الطبقات **ممتد على الخريطة**، وعالم 5 **سطحه** في مصفوفة العوالم: امتداده على الخريطة وغياب احتوائه بقوا متسقين، لأنه مش مستوى مقفول جوه إقليم. **دخول عالم 5 = دخول النظام**، والعبور بين السبع **حد داخلي لاحق** بقاعدة الإذن والنطاق — والحدود الداخلية دي **لسه مش معرّفة**، ودي مش مسألة أسماء",
    playable="**مش مثبت:** `LayerControl` (`engine/works.py:219`) بيحمل مدن وسيطرة ومالك، لكن **مش مثبت إن الصنف بينطبق على صف عالم 5 نفسه** — فالاستنتاج الأقوى من كده اتشال",
    transfer="النوع والضلع والعمق والشبكة — `config/values/v0.7-shape.provisional.json`؛ والمدن والمالك في الصنف — `engine/works.py:219`",
    inference="امتداده على الخريطة هو اللي خلى «مالهوش احتواء» متسق مع كونه سطح النظام الممتد — **وده بقى مقرر، مش استنتاج**",
    decision="مين بيوصل للنظام من كل عالم، وبأي إذن ونطاق؟ وإيه الحدود الداخلية بين السبع؟",
)

layer_unknown = sum(1 for r in LAYERS if r["identity"].startswith("**مجهول"))
layer_named = sum(1 for r in LAYERS if not r["name"].startswith("**مفيش اسم"))
scope_decided = sum(1 for r in LAYERS if "النظام الممتد" in r["host"])
# مضيف مسمّى = صف بيسمّي عالم **مرقّم** كمضيف. ذكر كلمة «عالم» في النفي مش تسمية.
host_named = sum(1 for r in LAYERS if re.search(r"عالم\s*[0-9٠-٩]", r["host"]))
position_unknown = sum(1 for r in LAYERS if "موقعها جوه النظام" in r["host"])
assert scope_decided == len(LAYERS), scope_decided

out = io.StringIO(); W = out.write
W("# PE-MAP-1 — خريطة هوية الطبقات (مسودة ٦)\n\n")
W("**الحالة:** مسودة للنقاش، مش قرار ومش كود. **الأساس:** `origin/main` عند `15dcaac`. **النسخة:** ٦، ٣١ ديسمبر ٢٠٢٦.\n\n")
W("**القاعدة:** تلات أعمدة **ما بيتخلطوش أبدًا**: **نقل** من مصدر بملف وسطر، **استنتاج** مسوّغ بسببه، **قرار** منتظر من صاحب اللعبة. و«مجهول» مابتتعبّاش.\n\n")

W("## ١. الحكم: نظام طبقات معدود، عدده سبعة، ونطاقه مقرر: ممتد على الخريطة\n\n")
W("| البند | الحكم |\n|---|---|\n")
W("| **فيه نظام طبقات معدود؟** | **أيوه** — بقراره. |\n")
W("| **عدده** | **سبعة.** |\n")
W("| **توزيعهم** | **نظام واحد**، **مش** سبع طبقات موزّعة طبقة لكل عالم. |\n")
W("| **المعروف منهم** | **واحد بس، وبترتيبه:** «الطبقة السابعة». |\n")
W("| **الستة اللي قبلها** | صفوف **هويتها واسمها وحدّها مجهولة**، و**ممنوع يتخترع لهم أسماء**. |\n")
W("| **مضيف النظام أو نطاقه** | **مقرر: ممتد على الخريطة** — مش محتوى جوه عالم لعب واحد. |\n")
W("| **عالم 5** | **صف تمثيل نظام الطبقات في مصفوفة العوالم** — مش طبقة تامنة، ومش واحد من السبعة بالافتراض. امتداده على الخريطة وغياب احتوائه بقوا متسقين: هو **سطح النظام الممتد**، مش مستوى مقفول جوه إقليم. |\n")
W("| **العبور** | **دخول عالم 5 = دخول النظام**، والعبور بين السبع **حد داخلي لاحق**، محكوم بقاعدة الإذن والنطاق. |\n")
W("| **السطح والجوف وتحت السطح** | **مش داخلين في عدّ السبعة:** السطح مرشّح مكان أو مستوى عرض، والجوف مكان، وتحت السطح مستوى عرض برّه. |\n")

W("\n## ٢. صفوف الطبقات السبعة\n\n")
W("| الرقم | الهوية | الاسم | المضيف أو النطاق | قاعدة الحد | فيها أماكن بتتلعب؟ |\n|---|---|---|---|---|---|\n")
for r in LAYERS:
    W(f"| `{r['id']}` | {r['identity']} | {r['name']} | {r['host']} | {r['boundary']} | {r['playable']} |\n")

W("\n## ٣. الأماكن المرشّحة — قسم منفصل، ومش من السبعة\n\n")
W("| الرقم | إيه هي | الاسم بمصدره |\n|---|---|---|\n")
for c in CANDIDATES:
    W(f"| `{c['id']}` | {c['what']} | {c['name']} |\n")

W("\n## ٤. عالم 5 — سؤال علاقة، مش صف في العدّ\n\n")
W(f"**`{WORLD5['id']}`** — {WORLD5['what']}\n\n")
W(f"- **العلاقة:** {WORLD5['relation']}\n")
W(f"- **فيه أماكن بتتلعب؟** {WORLD5['playable']}\n")

W("\n## ٥. تلات أعمدة ما بيتخلطوش — للصفوف اللي عليها دليل\n\n")
W("**الستة المجهولين (`layer-1` … `layer-6`) مش في الجدول ده بقصد:** مفيش عندهم لا نقل ولا استنتاج، واللي مطلوب منهم قرار هويتهم واسمهم وحدّهم. **جدول فاضي بست صفوف أصدق من استنتاجات متولّدة من الترتيب.**\n\n")
W("| الرقم | ١) نقل | ٢) استنتاج مسوّغ | ٣) قرار منتظر |\n|---|---|---|---|\n")
for r in [LAYERS[6]] + CANDIDATES + [WORLD5]:
    W(f"| `{r['id']}` | {r['transfer']} | {r['inference']} | {r['decision']} |\n")

W("\n## ٦. خانات العبور الستة — أسئلة قيمة، مش أسئلة انطباق\n\n")
W("| العالم | السؤال |\n|---|---|\n")
for w in [1, 2, 3, 4, 5, 6]:
    if w == 5:
        q = "**دخول النظام**، وبعده **عبور داخلي بين السبع** — والحدود الداخلية لسه مش معرّفة"
    else:
        q = f"مين بيوصل لنظام الطبقات **من عالم {w}**، وبأي إذن ونطاق؟"
    W(f"| {w} | {q} |\n")
W("\n**والستة مش «غير مقرر الانطباق» بعد الحكم:** انطباق العبور اتقرر (النظام ممتد، والوصول ليه سؤال)، والقيمة هي اللي لسه.\n")
W("**وخانة «دخول العالم نفسه» مش داخلة هنا:** بينطبق على الإقليم والطبقة، وقيمته قرار قابل للفصل.\n")
W("**والعبور الداخلي بين السبع مش خانة في مصفوفة العوالم:** هو سؤال في نظام الطبقات، ومقسومه عليه بيتحدد لما **حدود السبع تتعرف** — ومش محسوب دلوقتي. ولو طلعت كل طبقة ليها حد مع كل واحدة، فالحساب 7 × 6 = 42 زوج موجّه (21 غير موجّه)، **مثال تحت افتراض مش عدد**.\n")

W("\n## ٧. العدّ\n\n")
W(f"- **صفوف الطبقات: {len(LAYERS)}** — منهم **{layer_unknown}** هويتهم مجهولة، و**{len(LAYERS)-layer_unknown}** معروف بترتيبه بس.\n")
W(f"- **أسماء طبقات مذكورة: {layer_named}** — والممنوع هو اختراعها.\n")
W(f"- **نطاق مقرر (النظام الممتد): {scope_decided}** — السبع كلهم في نظام واحد امتداده متقرر.\n")
W(f"- **موقعها جوه النظام مجهول: {position_unknown}** — دي اللي مفتوحة، مش انتماؤها لنظام.\n")
W(f"- **مضيف من عوالم مسمّى: {host_named}.**\n")
W(f"- **أماكن مرشّحة برّه العدّ: {len(CANDIDATES)}** (سطح، جوف، تحت السطح).\n")
W(f"- **صفوف علاقة برّه العدّ: 1** (عالم 5).\n")
W("- **وأسماء السطح والجوف اتحطت تحت أرقام محايدة** (`candidate-place-*`)، لأن رقم `layer-*` كان بيحكم عليهم إنهم طبقات قبل السؤال.\n")
W("- **النطاق مقرر: ممتد على الخريطة**، وعالم 5 صف تمثيل النظام — فالعدّ سبعة فضل زي ما هو، وماحدنش دخل فيه بالافتراض.\n")

W("\n## ٨. تصحيح: ١٩٥ ولا ١٩٤\n\n")
W("نسخة سابقة قالت «١٩٥ كيان على السطح (١٩٤ دولة + ١ مدفون)» — **تناقض في التصنيف**. الصح: `data/catalogue.csv` فيه **١٩٥ صف**: **١٩٤** نوعهم `state` و**١** نوعه `subsurface` (كوده `ISR`)، و`config/entities.json:3` بيعلنها: `surface_states: 194` و`subsurface_entities: 1`، و`tools/import_underground.py:41-49` بيرفض أي اختلاف. **فـ١٩٤ ولاية على السطح + ١ كيان مدفون = ١٩٥ صف**، والوحدة اسمها `state` مش «دولة».\n")

W("\n## ٩. اللي الخريطة بتحسمه واللي مابتحسمهوش\n\n")
W("- **بتحسم:** العدّ سبعة بنظام واحد، والستة اللي قبل السابعة بلا هوية وبلا اسم وبلا حد — **والأسماء مش هتتولّد من الترتيب**.\n")
W("- **بتحسم:** إن عالم 5 **مش** واحد من السبعة بالافتراض، وإن علاقته سؤال منفصل.\n")
W("- **بتحسم:** إن السطح والجوف مش داخلين في العدّ، وإن تحت السطح خارج **بدليل العرض** مش بدليل العدد.\n")
W("- **بتحسم:** إن الاستنتاجين الأقوى من دليلهما اتشالوا: لعب عالم 5 (الصنف مش مثبت إنه بينطبق على صفه)، والسطح طبقة (السيطرة بتثبت لعب، مش طبقة).\n")
W("- **مابتحسمش:** هوية الستة وأسماءهم وحدودهم، والحدود الداخلية بين السبع، ومن بيوصل للنظام من كل عالم وبأي إذن — دول قراره.\n")

W("\n## ١٠. حدود المسودة\n\n")
W("- مفيش كود، ومفيش اسم اتخترع، ومفيش استنتاج اتكتب كأنه قرار، وكل مجهول مكتوب «مجهول».\n")
W("- الأرقام من `tools/gen_layer_world_map.py`.\n")

open(os.path.join(HERE, "docs", "layers", "PE-MAP-1.md"), "w", encoding="utf-8").write(out.getvalue())
print({"layer_rows": len(LAYERS), "layer_identity_unknown": layer_unknown,
       "layer_named": layer_named, "host_named": host_named,
       "scope_decided": scope_decided, "position_unknown": position_unknown,
       "candidate_rows": len(CANDIDATES), "world_relation_rows": 1, "crossing_cells": 6})
