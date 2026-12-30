"""The first real entry: the player, the AI it displaces, and that AI's family. Nothing else.

His rule of 30 December 2026: the first inhabiting of the named layer comes from a real entry that creates
the player, the displaced AI and its family, and not from generating a population to fill a denominator.

So this module creates exactly those creatures and stops:

- the player, through the entry path, with the entry's own basis and type;
- the displaced AI, through the displacement path;
- the AI's family, each through the displacement path, with its own name and its own creation reason;
- the support relations inside that family, as Support records with each side's household written as a
  recorded reference or an explicit none or unknown, never inferred;
- no pair assignment. Promotion order is record, then pair, then the word or act, and the pair belongs to
  the access layer's own branch, so this module records the creatures and leaves the pair step alone;
- no places, no coordinates and no geometry: nothing here invents a place.

Every name, tick, reason and household reference is passed in. Nothing is generated, counted or defaulted,
and a caller that leaves one out gets a refusal rather than a filled-in value.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence

from engine.named_layer import (
    HouseholdRef,
    IdentityField,
    NamedCreatures,
    NamedLayerError,
)

UNKNOWN_IDENTITY = {
    "sex": "the sex rule is undecided",
    "birth_tick": "the age rule is undecided",
    "world_of_birth": "the birth rule is undecided",
    "layer_of_birth": "the layer row is undecided",
}

PAIR_IS_NOT_ASSIGNED_HERE = ("promotion order is record, then pair, then the word or the act, and the pair "
                             "belongs to the access layer's branch")


def identity(name: str) -> tuple[IdentityField, ...]:
    """A name as the entry gives it, and the four fields nothing decides yet written unknown with why."""
    if not str(name).strip():
        raise NamedLayerError("دخول بلا اسم مرفوض: الاسم بيجي من الدخول مش بيتولّد")
    fields = [IdentityField("name", value=name, status="recorded")]
    for field_name, reason in UNKNOWN_IDENTITY.items():
        fields.append(IdentityField(field_name, status="unknown", reason=reason))
    return tuple(fields)


def first_entry(creatures: NamedCreatures, *, player: str, displaced_ai: str,
                family: Sequence[str], tick: int, reason: str,
                displaced_reason: str, family_reason: str,
                household: str) -> dict:
    """Create the player, the displaced AI and its family, and the support inside that family."""
    if not str(household).strip():
        raise NamedLayerError("دخول بلا بيت مرفوض: البيت مرجع مسجل مش مخترع")
    if not family:
        raise NamedLayerError("أسرة مفقودة: الدخول بيذكر أسرته ومش بيولّدها")
    reference = HouseholdRef(household, "recorded")
    entered = creatures.enter(creatures.next_id(), tick, reason, identity(player),
                              household=household)
    ai = creatures.displace(creatures.next_id(), tick, displaced_reason, identity(displaced_ai),
                            household=household)
    dependents = []
    for name in family:
        dependents.append(creatures.displace(creatures.next_id(), tick, family_reason,
                                             identity(name), household=household))
    supports = [creatures.support(ai.id, one.id, family_reason, tick, reference, reference)
                for one in dependents]
    return {"player": entered, "displaced_ai": ai, "family": tuple(dependents),
            "supports": tuple(supports), "pair": PAIR_IS_NOT_ASSIGNED_HERE}


def named_creature_coverage(creatures: NamedCreatures) -> dict:
    """The named-creature denominator, on this tree, with the pair coverage named as elsewhere."""
    return {"world": creatures.layer.world,
            "named_creatures": len(creatures.all()),
            "ids": tuple(one.id for one in creatures.all()),
            "pair_coverage": "measured on the access layer's branch, in its own tree; not quoted here",
            "pair_coverage_in_this_tree": "not measured"}
