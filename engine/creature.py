"""The creature record: identity across lives, an ordered biography, and the ascent gate.

The rules this module holds are the owner's (task of 30 December 2026), and each one is quoted at the
place it decides a shape:

- every creature has three possible paths in the seventh layer: heaven, hell, or service of the
  throne;
- reaching the higher layers does not put a creature into the seventh layer by itself: it makes it
  eligible to file a joining request, and the joining itself is by permission;
- the outcome matches the creature's biography: its conscious decisions, the layers it crossed, its
  experiences in the lives it entered, every part in its order, and its feeling during each part;
- the biography record is not reset with a new life;
- no criteria, weights or thresholds for the judgment between heaven, hell and service of the throne
  are invented: the biography record, the request interface and the judgment interface are built,
  and the undecided criteria stay visible as a gap.

What this module does not own: the layer definition. docs/life-plan-design.md carries the row
"تعريف طبقات العالم" as undecided with its owner UNASSIGNED, and engine/layer_rule.py refuses a world
that declares layers while that holds. So a biography entry records the layer as unknown with that
reason rather than a guessed label, and entering a layer is refused while the row is undecided. The
caller passes the row's status and owner in, exactly as engine.layer_rule.refusal takes them; this
module never reads them from its own memory of the document.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

# The inventory row this module's layer handling depends on, and the two refusals it raises.
LAYER_DEFINITION_ROW = "تعريف طبقات العالم"
LAYER_ROW_REASON = "صف «تعريف طبقات العالم» غير مقرر ومالكه غير مسند"
LAYER_ENTRY_REFUSAL = ("الطبقة مش معرّفة: صف «تعريف طبقات العالم» غير مقرر ومالكه غير مسند، "
                       "فالسيرة بتسجل الطبقة مجهولة والدخول بيتوقف")
JUDGMENT_REFUSAL = "معايير الحكم بين الجنة والنار وخدمة العرش غير مقررة، فالحكم مش بيتنفذ"

# The three paths the owner named for the seventh layer.
PATHS = ("heaven", "hell", "throne_service")

# The three permission scopes the owner named for a crossing between layers.
SCOPES = ("visit", "residence", "promotion")

# The ascent states, in the order they can be reached.
STATES = ("not_eligible", "eligible", "requested", "granted", "refused")


class CreatureError(ValueError):
    """A creature record that breaks its own contract."""


@dataclass(frozen=True)
class LayerDefinition:
    """The inventory row's status and owner, passed in by the caller.

    Decided means the row is not "غير مقرر…" and its owner is not UNASSIGNED. The test in
    tests/test_creature_biography.py reads the same row from the document, so a change to the
    document without a change here shows up as a failure rather than as a silent guess.
    """

    status: str
    owner: str

    @property
    def decided(self) -> bool:
        return not (str(self.status).startswith("غير مقرر")
                    or str(self.owner).strip() == "UNASSIGNED")


@dataclass(frozen=True)
class BiographyEntry:
    """One part of one life: its order, its life, its layer, its feeling, its deed, its decision."""

    part: int
    life: int
    feeling: str
    deed: str
    decision: Optional[str]
    reaction: Optional[str]
    layer: Optional[str]
    layer_status: str
    layer_reason: Optional[str]


class Biography:
    """An append-only record, one part at a time, across lives that do not reset it."""

    def __init__(self, creature_id: str) -> None:
        if not creature_id:
            raise CreatureError("سيرة من غير معرّف مخلوق مالهاش مالك")
        self.creature_id = creature_id
        self._life = 1
        self._entries: list[BiographyEntry] = []

    @property
    def life(self) -> int:
        return self._life

    @property
    def entries(self) -> tuple[BiographyEntry, ...]:
        return tuple(self._entries)

    def begin_life(self) -> int:
        """A new life: the number moves, the record stays."""
        self._life += 1
        return self._life

    def add(self, layer_definition: LayerDefinition, feeling: str, deed: str,
            decision: Optional[str] = None, reaction: Optional[str] = None,
            layer: Optional[str] = None) -> BiographyEntry:
        if not str(feeling).strip():
            raise CreatureError("الجزء من غير شعور مالوش مكان في السيرة")
        if not str(deed).strip():
            raise CreatureError("الجزء من غير فعل مالوش مكان في السيرة")
        if layer_definition.decided:
            if layer:
                recorded, status, reason = layer, "recorded", None
            else:
                recorded, status, reason = None, "unknown", "مفيش طبقة مسجلة للجزء"
        else:
            recorded, status, reason = None, "unknown", LAYER_ROW_REASON
        entry = BiographyEntry(part=len(self._entries) + 1, life=self._life, feeling=feeling,
                               deed=deed, decision=decision, reaction=reaction, layer=recorded,
                               layer_status=status, layer_reason=reason)
        self._entries.append(entry)
        return entry


@dataclass
class Ascent:
    """Eligibility is not entry: reaching a higher layer only opens the request."""

    creature_id: str
    state: str = "not_eligible"
    request: Optional[dict] = None
    permission: Optional[dict] = None

    def _require(self, state: str, action: str) -> None:
        if self.state != state:
            raise CreatureError(f"{action} مش مسموح من الحالة «{self.state}»")

    def become_eligible(self, reached_layer_above: bool, source: str) -> str:
        if not reached_layer_above:
            raise CreatureError("البلوغ لازم يكون لطبقة أعلى، مش مجرد عمر أطول")
        if not str(source).strip():
            raise CreatureError("الأهلية بلا مصدر مش مسجلة")
        if self.state in ("requested", "granted"):
            raise CreatureError("الأهلية اتسجلت قبل كده والطلب قايم")
        self.state = "eligible"
        self.request = {"source": source, "reached_layer_above": True}
        return self.state

    def request_join(self, target: str, reason: str, evidence: Sequence[str] = ()) -> str:
        self._require("eligible", "طلب الالتحاق")
        if not str(target).strip():
            raise CreatureError("طلب من غير هدف مش طلب")
        if not str(reason).strip():
            raise CreatureError("الطلب بلا سبب مسجل مرفوض")
        if not tuple(evidence):
            raise CreatureError("الطلب بلا دليل مرفوض")
        self.request = {"target": target, "reason": reason, "evidence": tuple(evidence)}
        self.state = "requested"
        return self.state

    def grant(self, scope: str, reason: str, evidence: Sequence[str]) -> str:
        self._require("requested", "الإذن")
        if scope not in SCOPES:
            raise CreatureError(f"نطاق الإذن «{scope}» مش من التلاتة المعلنة")
        if not str(reason).strip():
            raise CreatureError("إذن بلا سبب مسجل مرفوض")
        if not tuple(evidence):
            raise CreatureError("إذن بلا دليل مرفوض")
        self.permission = {"scope": scope, "reason": reason, "evidence": tuple(evidence)}
        self.state = "granted"
        return self.state

    def refuse(self, reason: str) -> str:
        self._require("requested", "الرفض")
        if not str(reason).strip():
            raise CreatureError("رفض بلا سبب مسجل مرفوض")
        self.permission = {"scope": None, "reason": reason, "evidence": ()}
        self.state = "refused"
        return self.state

    def enter(self, layer_definition: LayerDefinition, layer: str, biography: Biography,
              feeling: str, deed: str) -> BiographyEntry:
        self._require("granted", "الدخول")
        if not layer_definition.decided:
            raise CreatureError(LAYER_ENTRY_REFUSAL)
        if not str(layer).strip():
            raise CreatureError("الدخول بلا طبقة مسجلة مرفوض")
        return biography.add(layer_definition, feeling=feeling, deed=deed, layer=layer)


class SeventhLayerPaths:
    """The three paths, each with its outcome undecided and no invented criteria."""

    def __init__(self) -> None:
        self.paths = {path: {"outcome": None, "criteria": "undecided"} for path in PATHS}

    def record_outcome(self, path: str, outcome: str, criteria_source: str) -> dict:
        if path not in PATHS:
            raise CreatureError(f"المسار «{path}» مش من التلاتة المعلنة")
        if not str(criteria_source).strip():
            raise CreatureError("نتيجة بلا مصدر معايير مرفوضة: المعايير لسه غير مقررة")
        if not str(outcome).strip():
            raise CreatureError("نتيجة فاضية مش نتيجة")
        self.paths[path] = {"outcome": outcome, "criteria": criteria_source}
        return self.paths[path]

    def judge(self, biography: Biography) -> dict:
        """The judgment's basis: the whole biography, with reasons and evidence, and no scalar.

        Delegated decision: the seventh-layer judgment comes from the full biography with reasons and
        evidence, with no scalar and no thresholds. So this returns the basis and leaves the path
        undecided, because the criteria themselves are the owner's and are still undecided.
        """
        if not biography.entries:
            raise CreatureError("سيرة فاضية مش أساس حكم")
        # the reasons are the record's conscious decisions and the evidence is its deeds, both read
        # from the biography in order: the basis is built, not asserted
        reasons = tuple({"part": entry.part, "life": entry.life, "decision": entry.decision}
                        for entry in biography.entries if entry.decision)
        evidence = tuple({"part": entry.part, "life": entry.life, "deed": entry.deed}
                         for entry in biography.entries)
        return {
            "creature": biography.creature_id,
            "parts": len(biography.entries),
            "lives": biography.entries[-1].life,
            "reasons": reasons,
            "decisions_recorded": len(reasons),
            "evidence": evidence,
            "path": None,
            "criteria": "undecided",
            "scalar": None,
            "scalar_status": "no_scalar_by_decision",
        }

    def decide(self, path: str, reasons: Sequence[str], evidence: Sequence[str],
               criteria_source: str) -> dict:
        """Apply a path. Without a criteria source, or without reasons and evidence, it refuses."""
        if path not in PATHS:
            raise CreatureError(f"المسار «{path}» مش من التلاتة المعلنة")
        if not str(criteria_source).strip():
            raise CreatureError(JUDGMENT_REFUSAL)
        if not tuple(reasons):
            raise CreatureError("حكم بلا أسباب مرفوض")
        if not tuple(evidence):
            raise CreatureError("حكم بلا دليل مرفوض")
        self.paths[path] = {"outcome": path, "criteria": criteria_source}
        return {"path": path, "reasons": tuple(reasons), "evidence": tuple(evidence),
                "criteria": criteria_source, "scalar": None,
                "scalar_status": "no_scalar_by_decision"}
