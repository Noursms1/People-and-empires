"""The cell key is built from a declared dimension set, never from a number written in code.

`docs/life-plan-design.md:46`: «ومفتاح الخلية كامل من المرحلة ١، وكل عدد بنيوي في المفتاح بيتقرأ من
المرحلة ١.» و`:34-44` جدول أبعاد المفتاح: تسعة أبعاد. و`:386-392` صفوف الجرد السبعة بتاعة الأبعاد،
و`schema.life` في حمولة المسودة فيه سبعة مفاتيح.

التلاتة مش متفقين: النوع وحضر/ريف في جدول المستند (:34-44) وفي جداء :50، ومش في صفوف الجرد ولا في
`schema.life`. فالقرار لسه مفتوح (ورقة أ، ق١)، والمفتاح مايتبنيش قبله: `key_shape` بيرمي `KeyUndecided`
بأسماء الأبعاد الغائبة، ومن أي مصدر غابت.

مفيش عدد خلايا في الموديول. العدد الناتج من مفتاح مفترض هو رقم محدش قرره، فالموديول ما بينتجش عددًا:
بيعلن الأبعاد، وبيرفض، وبس. ولما يتقرر، الأعداد بتتقرأ من الحمولة الموقعة مش من ملف إعلان.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")
MAPPING = os.path.join(ROOT, "config", "life", "dimensions.json")

DOC_DIMENSIONS = "docs/life-plan-design.md:34-44"
DOC_INVENTORY = "docs/life-plan-design.md:386-392"


class MappingError(ValueError):
    """The declaration and the document's dimension table do not name the same dimensions."""


class KeyUndecided(Exception):
    """The key cannot be built: dimensions the document declares are absent from the inventory or the payload."""

    def __init__(self, missing):
        self.missing = list(missing)
        super(KeyUndecided, self).__init__(
            "the cell key cannot be built: %s"
            % ", ".join("%s (absent from %s)" % (m["name"], " و".join(m["absent_from"]))
                        for m in self.missing))


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def document_dimensions(doc=DOC):
    """The key's dimensions, in the order of the document's table at :34-44."""
    names, inside = [], False
    with open(doc, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("|"):
                if inside:
                    break
                continue
            cells = _cells(line)
            if cells[:2] == ["البعد", "المستويات"]:
                inside = True
                continue
            if not inside or set("".join(cells)) <= set("-: "):
                continue
            names.append(cells[0].strip("*"))
    if not names:
        raise MappingError("no dimension table at %s" % DOC_DIMENSIONS)
    return names


def inventory_rows(doc=DOC):
    """Every inventory row and its stage, from the tables in the document."""
    rows = {}
    with open(doc, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("|"):
                continue
            cells = _cells(line)
            if len(cells) < 6:
                continue
            name = cells[0].strip("*")
            if name and name not in rows:
                rows[name] = cells[5].strip("*")
    return rows


def payload_keys(payload):
    life = (payload.get("schema") or {}).get("life") or {}
    return set(life)


def key_shape(payload, mapping=MAPPING, doc=DOC):
    """Every dimension with its level count, read from the payload, or KeyUndecided."""
    with open(mapping, encoding="utf-8") as f:
        spec = json.load(f)["dimensions"]
    declared = [d["doc_row"] for d in spec]
    in_document = document_dimensions(doc)
    if sorted(declared) != sorted(in_document):
        raise MappingError(
            "the declaration and %s name different dimensions: only in the document %s, only in the "
            "declaration %s" % (DOC_DIMENSIONS, sorted(set(in_document) - set(declared)),
                                sorted(set(declared) - set(in_document))))
    inventory, keys = inventory_rows(doc), payload_keys(payload)
    missing = []
    for d in spec:
        absent = []
        if not d.get("inventory_row") or inventory.get(d["inventory_row"]) != "١":
            absent.append(DOC_INVENTORY)
        if not d.get("payload_key") or d["payload_key"] not in keys:
            absent.append("schema.life")
        if absent:
            missing.append({"name": d["name"], "absent_from": absent})
    if missing:
        raise KeyUndecided(missing)
    life = payload["schema"]["life"]
    return [(d["name"], life[d["payload_key"]]["value"]) for d in spec]
