"""The household's shared level, and a member's accountability for its own decision.

The rules this module holds are the owner's (task of 30 December 2026):

- when a creature owns capabilities, its whole household lives at the same level, like humans;
- what is shared is the living level and the influence, not the biography, the power or the path;
- every member of the household has its own life, decisions, experiences and feeling, and its power
  and path follow its own life;
- if a member owns more capabilities than the household's original owner, the matter is its decision:
  it either raises the household with it or runs an independent level and branch;
- its decision enters its biography in order and with its feeling, and it is held accountable for the
  decision and its consequences;
- it is not settled whether the household's members accept the elevation or the separation by their
  own decision or are bound by its decision and held accountable for their reaction, so that stays
  an open point and is not decided here.

So the level is derived from the owner's capability snapshot and never written onto a member: the
member's own biography, power and path are read from the member. The accountability event records the
decision and its consequence, and a decision that was not recorded applies nothing.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from engine.creature import Biography, LayerDefinition
from engine.works import CapabilitySnapshot

DECISIONS = ("raise_family", "separate")
EFFECTS = {"raise_family": "family_raised", "separate": "independent_branch"}
CONSENT = "undecided"


class HouseholdError(ValueError):
    """A household or an accountability event that breaks its own contract."""


@dataclass(frozen=True)
class Household:
    id: str
    owner: str
    members: tuple[str, ...]

    def __post_init__(self) -> None:
        if not str(self.id).strip():
            raise HouseholdError("أسرة بلا معرّف مرفوضة")
        if self.owner not in self.members:
            raise HouseholdError("صاحب الإمكانيات لازم يكون فرد في أسرته")


def shared_level(household: Household, owner_snapshot: CapabilitySnapshot) -> dict:
    """The level the whole household lives at, derived from the owner's capabilities."""
    if owner_snapshot.creature_id != household.owner:
        raise HouseholdError("اللقطة مش لصاحب الإمكانيات في الأسرة دي")
    reading = owner_snapshot.power()
    return {
        "household": household.id,
        "level_owner": reading.creature_id,
        "capabilities": reading.capabilities,
        "scalar": reading.scalar,
        "scalar_status": reading.scalar_status,
    }


def exceeds(owner_snapshot: CapabilitySnapshot, member_snapshot: CapabilitySnapshot) -> bool:
    """True when the member holds capabilities the owner does not: the member exceeds the owner."""
    return member_snapshot.power().dominates(owner_snapshot.power())


@dataclass
class AccountabilityEvent:
    household: str
    member: str
    owner: str
    state: str = "open"
    decision: Optional[str] = None
    part: Optional[int] = None
    feeling: Optional[str] = None


def record_decision(event: AccountabilityEvent, member_snapshot: CapabilitySnapshot,
                    owner_snapshot: CapabilitySnapshot, biography: Biography,
                    layer_definition: LayerDefinition, decision: Optional[str],
                    feeling: str, layer: Optional[str] = None) -> AccountabilityEvent:
    """Record the member's decision in its own biography, with its feeling and its order."""
    if member_snapshot.creature_id != event.member:
        raise HouseholdError("اللقطة مش للفرد صاحب القرار")
    if owner_snapshot.creature_id != event.owner:
        raise HouseholdError("اللقطة مش لصاحب الإمكانيات الأصلي")
    if decision is not None and decision not in DECISIONS:
        raise HouseholdError(f"القرار «{decision}» مش من القرارين المعلنين")
    if decision is not None and not exceeds(owner_snapshot, member_snapshot):
        raise HouseholdError("مفيش تجاوز للإمكانيات، فمفيش حدث محاسبة")
    entry = biography.add(layer_definition, feeling=feeling, deed="قرار محاسبة",
                          decision=decision, layer=layer)
    event.decision = decision
    event.feeling = feeling
    event.part = entry.part
    event.state = "recorded" if decision is not None else "open"
    return event


def outcome(event: AccountabilityEvent) -> dict:
    """What was applied. A decision that was not recorded applies nothing."""
    applied = event.state == "recorded" and event.decision in EFFECTS
    return {
        "applied": applied,
        "effect": EFFECTS.get(event.decision) if applied else None,
        "consent": CONSENT,
    }
