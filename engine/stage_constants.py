"""A stage declares the constants it reads, and the loader refuses a payload that lacks one.

`docs/life-plan-design.md:440`: «والكود بيعلن الثوابت اللي بيقراها، والمحمّل بيفشل على الثابت الغائب.
مفيش قيمة افتراضية ومفيش تحذير.» و`:464`: كل ثابت في ملف القيم لازم يظهر في الجرد، وكل صف في الجرد
لازم يكون له ثابت في الملف، واحد لواحد في الاتجاهين.

This module is the contract only. It holds no life-layer logic: a declaration is a list of inventory
row names and the payload path each one reads (or `null` when the row has no entry in the payload yet).
`load` either returns every declared value or raises `MissingConstant` naming every row it could not
read. There is no default, no partial result and no warning path, because a warning would let a stage
run on a payload that does not hold what it reads.
"""
import json


class DeclarationError(ValueError):
    """A declaration that cannot be read as one: wrong shape, duplicate name, no stage."""


class MissingConstant(Exception):
    """Every declared row the payload does not hold, named, for one stage."""

    def __init__(self, stage, missing):
        self.stage = stage
        self.missing = list(missing)
        super(MissingConstant, self).__init__(
            "stage %s reads %d constant(s) the payload does not hold: %s"
            % (stage, len(self.missing), ", ".join(self.missing)))


class _Absent(object):
    def __repr__(self):
        return "<absent>"


ABSENT = _Absent()


def declaration(path):
    """Read a stage declaration: {"stage": str, "reads": [{"name": str, "path": str|null}]}."""
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    stage = raw.get("stage")
    reads = raw.get("reads")
    if not isinstance(stage, str) or not stage.strip():
        raise DeclarationError("the declaration has no stage")
    if not isinstance(reads, list) or not reads:
        raise DeclarationError("the declaration has no reads")
    seen, out = set(), []
    for row in reads:
        if not isinstance(row, dict):
            raise DeclarationError("a read is not an object: %r" % (row,))
        name, path = row.get("name"), row.get("path")
        if not isinstance(name, str) or not name.strip():
            raise DeclarationError("a read has no name: %r" % (row,))
        if path is not None and (not isinstance(path, str) or not path.strip()):
            raise DeclarationError("%s has a path that is neither a string nor null" % name)
        if name in seen:
            raise DeclarationError("the same row is declared twice: %s" % name)
        seen.add(name)
        out.append({"name": name, "path": path})
    return {"stage": stage, "reads": out}


def resolve(payload, path):
    """The value at a dotted path, or ABSENT when the key, the block or the value is not there."""
    node = payload
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return ABSENT
        node = node[part]
    if isinstance(node, dict):
        if "value" not in node:
            return ABSENT
        node = node["value"]
    if node is None or node == "":
        return ABSENT
    return node


def load(payload, decl):
    """Every declared value, or MissingConstant naming all the rows the payload lacks."""
    missing, values = [], {}
    for row in decl["reads"]:
        value = ABSENT if row["path"] is None else resolve(payload, row["path"])
        if value is ABSENT:
            missing.append(row["name"])
        else:
            values[row["name"]] = value
    if missing:
        raise MissingConstant(decl["stage"], missing)
    return values
