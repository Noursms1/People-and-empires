"""Tick zero: a generator that cannot emit a cell before the inputs it reads exist.

`docs/life-plan-design.md:440`: «المحمّل بيفشل على الثابت الغائب. مفيش قيمة افتراضية ومفيش تحذير.»
فالمولّد بيعلن مدخلاته في `config/life/tick_zero_inputs.json`، و`generate` بيرمي `TickZeroBlocked`
بأسماء كل مدخل غائب قبل أول `yield`. مفيش خلية صفر ولا خلية بديلة: مسار بيرفض لسبب صح هو المخرج.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUTS = os.path.join(ROOT, "config", "life", "tick_zero_inputs.json")


class TickZeroBlocked(Exception):
    """Every input the generator reads and does not have, named, before any cell is emitted."""

    def __init__(self, stage, missing):
        self.stage = stage
        self.missing = list(missing)
        super(TickZeroBlocked, self).__init__(
            "%s cannot emit a cell: %d input(s) absent: %s"
            % (stage, len(self.missing), ", ".join(m["name"] for m in self.missing)))


def declared(path=INPUTS):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    if not raw.get("reads"):
        raise ValueError("the tick-zero declaration has no reads: %s" % path)
    return raw


def blockers(payload, path=INPUTS):
    """Every declared input the payload does not hold. A null path is an input that has no entry at all."""
    out = []
    for row in declared(path)["reads"]:
        if row.get("path") is None:
            out.append({"name": row["name"], "source": row["source"], "kind": row.get("kind", "")})
            continue
        node = payload
        for part in row["path"].split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if isinstance(node, dict):
            node = node.get("value")
        if node is None or node == "":
            out.append({"name": row["name"], "source": row["source"], "kind": row.get("kind", "")})
    return out


def generate(payload, shape, path=INPUTS):
    """The cells of tick zero. Refuses, naming its missing inputs, before the first cell."""
    missing = blockers(payload, path)
    if missing:
        raise TickZeroBlocked(declared(path)["stage"], missing)
    for cell in _cells(payload, shape):
        yield cell


def _cells(payload, shape):
    raise NotImplementedError(
        "tick zero has no cell builder: it is unreachable while any declared input is absent, and "
        "building it on an invented value is the failure this path exists to prevent")
