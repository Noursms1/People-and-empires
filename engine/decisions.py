"""The decision record: a record of its own.

His ruling of 30 December 2026, answering the question put to him: a decision is a record of its own, not
a field inside the event.

What it carries: an id, the actor, the tick, the state inputs it was taken on, the choice list as it stood
at that moment stored with it as a snapshot, what was chosen, what was left, the reason, and a reference
to the effect event.

What is not invented here:

- the rule that derives the current choice list. The snapshot is stored, and the rule that would produce
  the current list is a named gap: snapshot_rule stays None with its status rule_not_written, so nothing
  reads a list as if a written rule produced it.
- the effect event. A decision with no event has to be writable, because a hesitation, an internal refusal
  or a choice not carried out produces no event. effect_event may be None, and a decision that names one
  must name an event that exists.
- the choice names. No closed list is declared, so a choice arrives with its key.

The state inputs are the ones his choice-set rule names, and no others: layer, place, household,
dependents, resources, capabilities, knowledge, relations, permissions, biography, past decisions. Each one
names the record it was read from and the source that says so, and an input that is unknown is written as
unknown rather than as zero.

What is enforced: the actor must be findable, the tick is a tick, every state input names its record and
its source, what was left is exactly the available choices minus the chosen one, and a reason is required.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional

from engine.events import EventError, EventLog
from engine.places import PlaceError, Positions, tick_number
from engine.visibility import undecided_for

STATE_INPUT_KINDS = ("layer", "place", "household", "dependents", "resources", "capabilities",
                     "knowledge", "relations", "permissions", "biography", "past_decisions")

RULE_NOT_WRITTEN = "rule_not_written"
RULE_RECORDED = "recorded"

RECORDED = "recorded"
UNKNOWN = "unknown"


class DecisionError(ValueError):
    """A decision, a state input or a choice that breaks its own contract."""


@dataclass(frozen=True)
class StateInput:
    """One input the decision was taken on: what was read, from which record, and on whose word."""

    kind: str
    record: str
    source: str
    value: object = None
    value_status: str = RECORDED
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if self.kind not in STATE_INPUT_KINDS:
            raise DecisionError(f"مدخل الحالة «{self.kind}» مش من المدخلات المعلنة")
        if not str(self.record).strip():
            raise DecisionError("مدخل حالة بلا سجل مرفوض: القرار لازم يقول قرأ من فين")
        if not str(self.source).strip():
            raise DecisionError("مدخل حالة بلا مصدر مرفوض")
        if self.value_status not in (RECORDED, UNKNOWN):
            raise DecisionError(f"حالة القيمة «{self.value_status}» مش من الحالتين")
        if self.value is None and self.value_status != UNKNOWN:
            raise DecisionError("قيمة فاضية لازم تتكتب مجهولة، مش مقروءة")
        if self.value is not None and self.value_status != RECORDED:
            raise DecisionError("قيمة موجودة مكتوبة مجهولة: التناقض مرفوض")
        object.__setattr__(self, "visibility", undecided_for(self))


@dataclass(frozen=True)
class Choice:
    """One entry of the list as it stood: available, or unavailable with its reason written."""

    key: str
    available: bool
    condition: Optional[str] = None
    reason: Optional[str] = None
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not str(self.key).strip():
            raise DecisionError("اختيار بلا اسم مرفوض")
        if not self.available:
            if not str(self.condition or "").strip():
                raise DecisionError("اختيار غير متاح لازم يقول الشرط الناقص")
            if not str(self.reason or "").strip():
                raise DecisionError("اختيار غير متاح لازم يتكتب سببه")
        object.__setattr__(self, "visibility", undecided_for(self))


@dataclass(frozen=True)
class Decision:
    """One decision, with the list it was taken on stored beside it."""

    id: str
    actor: str
    tick: int
    state_inputs: tuple[StateInput, ...]
    choice_snapshot: tuple[Choice, ...]
    chosen: Optional[str]
    left: tuple[str, ...]
    reason: str
    effect_event: Optional[str] = None
    snapshot_rule: Optional[str] = None
    snapshot_rule_status: str = RULE_NOT_WRITTEN
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "visibility", undecided_for(self))


class Decisions:
    """Every recorded decision, and the reads the perspective needs."""

    def __init__(self, positions: Positions, events: EventLog) -> None:
        self.positions = positions
        self.events = events
        self._decisions: dict[str, Decision] = {}

    def record(self, ident: str, actor: str, tick: int, state_inputs: tuple[StateInput, ...],
               choice_snapshot: tuple[Choice, ...], chosen: Optional[str], reason: str,
               effect_event: Optional[str] = None,
               snapshot_rule: Optional[str] = None) -> Decision:
        if not str(ident).strip():
            raise DecisionError("قرار بلا معرّف مرفوض")
        if ident in self._decisions:
            raise DecisionError(f"القرار «{ident}» مسجل بالفعل")
        if not str(actor).strip():
            raise DecisionError("قرار بلا فاعل مرفوض")
        if not self.positions.placed(actor):
            raise DecisionError(f"صاحب القرار «{actor}» مش موجود في اللعبة: مفيش موضع مسجل له")
        try:
            tick_number(tick, "وقت القرار")
        except PlaceError as error:
            raise DecisionError(str(error))
        if not tuple(state_inputs):
            raise DecisionError("قرار من غير مدخلات حالة مرفوض: القرار مش بيتاخد على الهوا")
        for one in state_inputs:
            if not isinstance(one, StateInput):
                raise DecisionError("مدخل الحالة لازم يكون مدخل مسجل بنوعه وسجله ومصدره")
        for one in choice_snapshot:
            if not isinstance(one, Choice):
                raise DecisionError("اللقطة لازم تكون اختيارات مسجلة")
        if not str(reason).strip():
            raise DecisionError("قرار بلا سبب مسجل مرفوض")
        available = [choice.key for choice in choice_snapshot if choice.available]
        if chosen is not None:
            if chosen not in available:
                raise DecisionError(f"الاختيار «{chosen}» مش من المتاح في اللقطة")
        left = tuple(key for key in available if key != chosen)
        if effect_event is not None:
            if not str(effect_event).strip():
                raise DecisionError("مرجع حدث فاضي مرفوض: يا حدث موجود يا مفيش حدث")
            try:
                self.events.get(effect_event)
            except EventError as error:
                raise DecisionError(str(error))
        status = RULE_RECORDED if str(snapshot_rule or "").strip() else RULE_NOT_WRITTEN
        decision = Decision(id=ident, actor=actor, tick=tick, state_inputs=tuple(state_inputs),
                            choice_snapshot=tuple(choice_snapshot), chosen=chosen, left=left,
                            reason=reason, effect_event=effect_event,
                            snapshot_rule=snapshot_rule or None, snapshot_rule_status=status)
        self._decisions[ident] = decision
        return decision

    def get(self, ident: str) -> Decision:
        if ident not in self._decisions:
            raise DecisionError(f"القرار «{ident}» مش مسجل")
        return self._decisions[ident]

    def all(self) -> tuple[Decision, ...]:
        return tuple(self._decisions.values())

    def of(self, actor: str) -> tuple[Decision, ...]:
        """A creature's decisions in tick order: the list it faced, what it chose, what it left."""
        found = [d for d in self._decisions.values() if d.actor == actor]
        return tuple(sorted(found, key=lambda d: d.tick))

    def between(self, first: int, last: int) -> tuple[Decision, ...]:
        tick_number(first, "بداية المدة")
        tick_number(last, "نهاية المدة")
        if last < first:
            raise DecisionError("المدة مقلوبة: النهاية قبل البداية")
        return tuple(d for d in sorted(self._decisions.values(), key=lambda d: d.tick)
                     if first <= d.tick <= last)
