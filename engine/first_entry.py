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


def first_entry(creatures: NamedCreatures, *, entry_key: str, player: str, displaced_ai: str,
                family: Sequence[str], tick: int, reason: str,
                displaced_reason: str, family_reason: str,
                household: str) -> dict:
    """Create the player, the displaced AI and its family, once per entry key, and record each part.

    The entry is one operation made of several records, and each creation is written in one transaction
    with its number. A failure part-way leaves the parts already recorded in the store's entry journal, so
    a retry with the same entry key resumes at the missing part instead of creating a second player or a
    second family under new numbers.
    """
    if not str(entry_key).strip():
        raise NamedLayerError("دخول بلا مفتاح استئناف مرفوض: التكرار مش بيتمنع بلا مفتاح")
    if not str(household).strip():
        raise NamedLayerError("دخول بلا بيت مرفوض: البيت مرجع مسجل مش مخترع")
    if not family:
        raise NamedLayerError("أسرة مفقودة: الدخول بيذكر أسرته ومش بيولّدها")
    reference = HouseholdRef(household, "recorded")
    progress = creatures.entry_progress(entry_key)
    parts = ["player", "displaced_ai"] + ["family:%d" % index for index in range(len(family))]
    missing = [part for part in parts if part not in progress]

    def already(part: str) -> Optional[str]:
        return progress.get(part)

    entered_id = already("player")
    if entered_id is None:
        entered_id = creatures.next_id()
        creatures.enter(entered_id, tick, reason, identity(player), household=household)
        progress = creatures.record_entry_part(entry_key, "player", entered_id)
    ai_id = already("displaced_ai")
    if ai_id is None:
        ai_id = creatures.next_id()
        creatures.displace(ai_id, tick, displaced_reason, identity(displaced_ai),
                           household=household)
        progress = creatures.record_entry_part(entry_key, "displaced_ai", ai_id)
    family_ids = []
    for index, name in enumerate(family):
        part = "family:%d" % index
        ident = already(part)
        if ident is None:
            ident = creatures.next_id()
            creatures.displace(ident, tick, family_reason, identity(name),
                               household=household)
            progress = creatures.record_entry_part(entry_key, part, ident)
        family_ids.append(ident)
    supports = [creatures.support(ai_id, one, family_reason, tick, reference, reference)
                for one in family_ids]
    return {"player": creatures.creature(entered_id),
            "displaced_ai": creatures.creature(ai_id),
            "family": tuple(creatures.creature(one) for one in family_ids),
            "supports": tuple(supports),
            "entry_key": entry_key,
            "parts_missing_before_this_attempt": tuple(missing),
            "resumed": bool(missing) and len(missing) < len(parts),
            "complete": True,
            "pair": PAIR_IS_NOT_ASSIGNED_HERE}


def named_creature_coverage(creatures: NamedCreatures) -> dict:
    """The named-creature denominator, on this tree, with the pair coverage named as elsewhere."""
    return {"world": creatures.layer.world,
            "named_creatures": len(creatures.all()),
            "ids": tuple(one.id for one in creatures.all()),
            "pair_coverage": "measured on the access layer's branch, in its own tree; not quoted here",
            "pair_coverage_in_this_tree": "not measured"}
