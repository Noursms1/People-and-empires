"""The household's shared level, the provider's control, and the member's accountability.

The rules this module holds are the owner's (ruled 30 December 2026):

- when a creature owns capabilities, its whole household lives at the same level, like humans;
- what is shared is the living level and the influence, not the biography, the power or the path;
- every member has its own life, decisions, experiences and feeling, and its power and path follow
  its own life;
- if a member owns more capabilities than the household's original owner, the matter is its decision:
  it either raises the household with it or runs an independent level and branch;
- its decision enters its biography in order and with its feeling, and it is held accountable for the
  decision and its consequences;
- the family's consent follows the decision and personality of their provider: if he imposes control
  he binds them or expels them;
- every creature is held accountable for its decision, just or unjust, and the decision, the
  reaction, the feeling and the order are recorded in the biography.

Delegated decision the owner activated, recorded here as delegated and not as his own: the expelled
one becomes independent of the provider's level and influence and keeps only its biography.

So the level is derived from the provider's capability snapshot and never written onto a member: the
member's own biography, power and path are read from the member. A decision that was not recorded
applies nothing, and consent is the provider's, not a member vote.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from engine.creature import Biography, LayerDefinition
from engine.works import CapabilitySnapshot

DECISIONS = ("raise_family", "separate")
EFFECTS = {"raise_family": "family_raised", "separate": "independent_branch"}

CONTROL_CHOICES = ("bind", "expel")
CONTROL_EFFECTS = {"bind": "family_bound", "expel": "member_expelled"}

CONSENT = "provider_decision"
CONSENT_SOURCE = "owner"
DELEGATED = "delegated"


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


@dataclass(frozen=True)
class Provider:
    """The one who provides for the family: his decision and his personality carry the consent."""

    id: str
    personality: Optional[str] = None


def family_consent(provider: Provider) -> dict:
    return {
        "consent": CONSENT,
        "source": CONSENT_SOURCE,
        "provider": provider.id,
        "personality": provider.personality,
        "personality_status": "recorded" if provider.personality else "undecided",
    }


def shared_level(household: Household, provider_snapshot: CapabilitySnapshot) -> dict:
    """The level the whole household lives at, derived from the provider's capabilities."""
    if provider_snapshot.creature_id != household.owner:
        raise HouseholdError("اللقطة مش لصاحب الإمكانيات في الأسرة دي")
    reading = provider_snapshot.power()
    return {
        "household": household.id,
        "level_owner": reading.creature_id,
        "capabilities": reading.capabilities,
        "scalar": reading.scalar,
        "scalar_status": reading.scalar_status,
    }


def member_level(household: Household, member_id: str,
                 member_snapshot: CapabilitySnapshot, provider_snapshot: CapabilitySnapshot,
                 decisions: tuple = ()) -> dict:
    """A member's level: the provider's, or its own once a recorded decision expels it.

    Expulsion is read from the recorded decisions, not passed in as a flag, so nothing is applied
    before the provider's decision is in the biography.
    """
    expelled = member_id in expelled_members(household, decisions)
    if expelled:
        reading = member_snapshot.power()
        return {
            "level_source": reading.creature_id,
            "capabilities": reading.capabilities,
            "scalar": reading.scalar,
            "scalar_status": reading.scalar_status,
            "independent": True,
            "biography_kept": True,
        }
    reading = provider_snapshot.power()
    return {
        "level_source": reading.creature_id,
        "capabilities": reading.capabilities,
        "scalar": reading.scalar,
        "scalar_status": reading.scalar_status,
        "independent": False,
        "biography_kept": True,
    }


def exceeds(provider_snapshot: CapabilitySnapshot, member_snapshot: CapabilitySnapshot) -> bool:
    """True when the member holds capabilities the provider does not."""
    return member_snapshot.power().dominates(provider_snapshot.power())


@dataclass
class ControlDecision:
    """The provider's control decision: bind the family or expel named members."""

    provider: str
    household: str
    choice: str
    targets: tuple[str, ...] = ()
    state: str = "open"
    part: Optional[int] = None
    reaction: Optional[str] = None


def record_control(decision: ControlDecision, provider_biography: Biography,
                   layer_definition: LayerDefinition, feeling: str, reaction: str,
                   layer: Optional[str] = None) -> ControlDecision:
    """Record the provider's decision in his own biography: he is accountable for it too."""
    if decision.choice not in CONTROL_CHOICES:
        raise HouseholdError(f"القرار «{decision.choice}» مش من الإلزام ولا الطرد")
    if decision.choice == "expel" and not tuple(decision.targets):
        raise HouseholdError("الطرد لازم يسمّي الفرد المطرود")
    if not str(reaction).strip():
        raise HouseholdError("قرار سيطرة بلا رد فعل مسجل مرفوض")
    entry = provider_biography.add(layer_definition, feeling=feeling, deed="قرار سيطرة",
                                  decision=decision.choice, reaction=reaction, layer=layer)
    decision.part = entry.part
    decision.reaction = reaction
    decision.state = "recorded"
    return decision


def control_outcome(decision: ControlDecision) -> dict:
    applied = decision.state == "recorded"
    return {"applied": applied,
            "effect": CONTROL_EFFECTS.get(decision.choice) if applied else None,
            "consent": CONSENT}


def expelled_members(household: Household, decisions: tuple = ()) -> tuple[str, ...]:
    """The members a recorded expulsion names, in order, and only members of this household."""
    out: list[str] = []
    for decision in decisions:
        if decision.state != "recorded" or decision.choice != "expel":
            continue
        for target in decision.targets:
            if target in household.members and target not in out:
                out.append(target)
    return tuple(out)


def bound_members(household: Household, decisions: tuple = ()) -> tuple[str, ...]:
    """Every member, when a recorded binding exists; nothing otherwise."""
    if any(decision.state == "recorded" and decision.choice == "bind" for decision in decisions):
        return tuple(household.members)
    return ()


@dataclass
class AccountabilityEvent:
    household: str
    member: str
    owner: str
    state: str = "open"
    decision: Optional[str] = None
    part: Optional[int] = None
    feeling: Optional[str] = None
    reaction: Optional[str] = None


def record_decision(event: AccountabilityEvent, member_snapshot: CapabilitySnapshot,
                    owner_snapshot: CapabilitySnapshot, biography: Biography,
                    layer_definition: LayerDefinition, decision: Optional[str],
                    feeling: str, reaction: Optional[str] = None,
                    layer: Optional[str] = None) -> AccountabilityEvent:
    """Record the member's decision in its own biography, with its feeling, reaction and order."""
    if member_snapshot.creature_id != event.member:
        raise HouseholdError("اللقطة مش للفرد صاحب القرار")
    if owner_snapshot.creature_id != event.owner:
        raise HouseholdError("اللقطة مش لصاحب الإمكانيات الأصلي")
    if decision is not None and decision not in DECISIONS:
        raise HouseholdError(f"القرار «{decision}» مش من القرارين المعلنين")
    if decision is not None and not exceeds(owner_snapshot, member_snapshot):
        raise HouseholdError("مفيش تجاوز للإمكانيات، فمفيش حدث محاسبة")
    entry = biography.add(layer_definition, feeling=feeling, deed="قرار محاسبة",
                          decision=decision, reaction=reaction, layer=layer)
    event.decision = decision
    event.feeling = feeling
    event.reaction = reaction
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
