"""Phase ١ opened as a path that runs and stops by name at the first thing that is undecided.

المسار: المحمّل (عقد `engine/stage_constants.py`) ← المفتاح (`engine/life_key.py`) ← التكة صفر
(`engine/tick_zero.py`). كل خطوة بتعلن اللي بتقراه، وبتوقف بالاسم لو غاب. مفيش قيمة افتراضية، ومفيش
نتيجة جزئية، ومفيش خلية بتتولد على رقم مخترع.

`run()` بيمشي بالترتيب ويقف عند أول خطوة محجوبة. `steps()` بيفحص كل خطوة لوحدها، فالتقرير بيقدر يقول
كل اللي المرحلة ١ محتاجاه، مش أول حاجة بس.

وبيقف جنب `engine/phase1_population.py` مش فوقه: ده بيمسك حساب الدولة (بداية + مواليد − وفيات + صافي
هجرة = نهاية) وإغلاق الهجرة العالمية على تدفقات بيدّيها المتصل، وده بيمسك مفتاح الخلية وبوابة التكة صفر.
الاتنين بيفضلوا منفصلين: الحساب ما بيقدرش يبني خلية، والبوابة ما بتحسبش تدفق.
"""
import json
import os

from engine import life_key, stage_constants as sc, tick_zero

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE_DECL = os.path.join(ROOT, "config", "life", "stage_1.json")
KEY_MAP = os.path.join(ROOT, "config", "life", "dimensions.json")
TICK_INPUTS = os.path.join(ROOT, "config", "life", "tick_zero_inputs.json")
DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")
STAGE = "المرحلة ١"

LOAD_SOURCE = "docs/life-plan-design.md:440"
KEY_SOURCE = "docs/life-plan-design.md:34-44، :386-392، schema.life"


class Step(object):
    def __init__(self, name, blockers):
        self.name = name
        self.blockers = list(blockers)

    @property
    def ok(self):
        return not self.blockers

    def __repr__(self):
        return "<Step %s %s>" % (self.name, "ok" if self.ok else "%d blocked" % len(self.blockers))


class Run(object):
    def __init__(self, payload_path, version, steps, cells=0):
        self.payload_path = payload_path
        self.version = version
        self.steps = steps
        self.cells = cells

    @property
    def blocked(self):
        return bool(self.stopped_at)

    @property
    def stopped_at(self):
        for step in self.steps:
            if not step.ok:
                return step.name
        return None

    def needs(self):
        """Every input phase ١ lacks, once, in path order."""
        seen, out = set(), []
        for step in self.steps:
            for b in step.blockers:
                if b["name"] in seen:
                    continue
                seen.add(b["name"])
                out.append(b)
        return out


def load_payload(path=DRAFT):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def steps(payload):
    out = []

    try:
        sc.load(payload, sc.declaration(STAGE_DECL))
        out.append(Step("load", []))
    except sc.MissingConstant as exc:
        out.append(Step("load", [{"name": n, "source": LOAD_SOURCE} for n in exc.missing]))

    try:
        life_key.key_shape(payload, KEY_MAP)
        out.append(Step("key", []))
    except life_key.KeyUndecided as exc:
        out.append(Step("key", [{"name": m["name"], "source": KEY_SOURCE,
                                 "absent_from": m["absent_from"]} for m in exc.missing]))

    out.append(Step("tick_zero", tick_zero.blockers(payload, TICK_INPUTS)))
    return out


def run(payload_path=DRAFT):
    payload = load_payload(payload_path)
    found = steps(payload)
    version = payload.get("version") or os.path.basename(payload_path)
    if any(not s.ok for s in found):
        return Run(payload_path, version, found, cells=0)
    shape = life_key.key_shape(payload, KEY_MAP)
    return Run(payload_path, version, found, cells=len(list(tick_zero.generate(payload, shape, TICK_INPUTS))))
