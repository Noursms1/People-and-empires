"""Every text label this branch adds, in one place.

The translation system comes in a later pull request and will build on this map, so the
labels live here and nowhere else: the server reads them, and the view formats the same
strings from the payload instead of holding a copy of its own.

What is here is interface text only. The seven life layer labels (play_game.LAYER_LABELS)
and the rest of the page's Arabic stay where they are until that translation pull request
moves them; the underground terms have no labels at all, because none of them has been
deciphered.

Placeholders are filled with `str.format`: {layer} {entities} {depth_unit} {known}
{deciphered} {terms} {not_deciphered} {id} {depth}.
"""
LABELS = {
    # the layer's own name
    "underground.layer": "تحت السطح",
    # what the entity itself is called, since its surface name is not its name here
    "underground.entity": "كيان تحت السطح",
    # what a term's state is called until somebody deciphers it
    "underground.not_deciphered": "مش مفكوكة",
    # the depth, in words, for the view: the data field keeps the English declaration
    "underground.depth_unit": "مستوى عرض تحت السطح، مش قياس",
    # legend, while the layer is open
    "underground.legend": "طبقة {layer}: {entities} — مكعبات تحت الأرض، العمق {depth_unit}.",
    "underground.dictionary": "قاموس {layer}: {known} من 100 معروف ({deciphered} من {terms}) · {not_deciphered}",
    # the legend's own open and close, under 560px where it starts folded
    "legend.toggle_open": "إظهار",
    "legend.toggle_close": "إخفاء",
    # one component of the layer
    "underground.position": "موضع المكدس مركز بصمة العرض: موضع عرضي، مش قياس جغرافي",
    "underground.term": "مكوّن تحت السطح",
    "underground.term_title": "مكوّن تحت السطح · {not_deciphered} · عمق {depth}",
    "underground.term_tip": "مكوّن تحت السطح ({id}) — {not_deciphered} · عمق {depth} · قاموس {known} من 100 معروف ({deciphered} من {terms})",

    # the five place states of the request queue, his names
    "queue.state.needs": "محتاج",
    "queue.state.awaiting_execution": "مستني تنفيذ",
    "queue.state.being_built": "بيتبنى",
    "queue.state.complete": "مكتمل",
    "queue.state.broken": "متعطل",

    # what a place measures a shortfall on
    "queue.need.housing": "أسر بلا سكن",
    "queue.need.hospital": "طاقة مستشفى مش مكفية",
    "queue.need.police": "شواغر شرطة",
    "queue.need.army": "وحدة جيش بلا قائد",
    "queue.need.school": "مقاعد مدرسة",
    "queue.need.water": "قرية بلا مياه",

    # the request's own fields
    "queue.field.reason": "السبب",
    "queue.field.evidence": "الدليل",
    "queue.field.location": "الموقع",
    "queue.field.resources": "الموارد",
    "queue.field.labour": "العمالة",
    "queue.field.expertise": "الخبرة",
    "queue.field.build_time": "زمن البناء",
    "queue.field.operation": "التشغيل",
    "queue.field.funding": "موارد الدولة",

    # what a reading's status is called
    "queue.status.known": "مقيس",
    "queue.status.unknown": "مجهول",
    "queue.status.undecided": "غير مقرر",

    # the queue's own interface
    "queue.title": "طابور الطلبات على {places} موضع",
    "queue.legend": "{state}: {count} من {denominator}",
    "queue.decision.approve": "اعتمد",
    "queue.decision.defer": "أجل",
    "queue.decision.reject": "ارفض",
    "queue.gate.refused": "البناء مرفوض باسم الناقص: {missing}",
    "queue.gate.passed": "شرط البناء قفل بالكامل",
    "queue.fixture": "سيناريو اختبار: أرقام الـfixture دي مش قرار، ومحدش يعتمدها",
}
