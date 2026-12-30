"""A human entering the game, and the AI it displaces.

The rules this module holds are the owner's (task of 30 December 2026):

- a human enters by an invitation from the game's owner or by signing in;
- its automatic place is the third dimension of its real world, and the human chooses the city it is
  born in;
- when a human enters an AI's place the AI is not deleted and does not leave the game: it takes its
  whole family with it and joins the hollow as earthlings;
- the joiners' identity is that they joined because a human took their place, and their hate rises;
- no numeric amount for the hate is invented, and it is not settled whether the hate is against the
  human who displaced them in particular or against humans and the surface in general, nor whether
  the rise is individual, family-wide or for the whole army;
- adult males join the hollow's army as earthlings, adult females get seduction missions on the
  surface against any human;
- no army and no seduction mission is given to a minor; children's state and the exact age are
  undecided, so no age threshold is invented;
- the AI was previously named as a possible target of the seduction missions, and that was not
  confirmed after "any human": it is neither deleted nor fixed, it stays an open point;
- the mission's own aim is undecided, so no outcome is invented.

Every count below carries its denominator, and every undecided item is reported as undecided rather
than as zero. The hollow is a name the owner gave on 30 December 2026; this repo has no model for it,
so the join is recorded against that name with its status and no hollow model is invented here.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

ENTRY_MODES = ("invitation", "login")
THIRD_DIMENSION = "third"
HOLLOW = "hollow_earth"
HOLLOW_STATUS = "named_not_modelled"

JOINED_BECAUSE = "human_displacement"


class EntryError(ValueError):
    """A human entry that breaks its own contract."""


@dataclass(frozen=True)
class FamilyMember:
    """One member of the displaced AI's family.

    is_minor is True, False, or None when the age is undecided; None is not "not a minor".
    """

    id: str
    sex: str
    is_minor: Optional[bool] = None


@dataclass(frozen=True)
class AiSlot:
    id: str
    family: tuple[FamilyMember, ...]


def _assignment(member: FamilyMember) -> tuple[str, Optional[str], Optional[dict]]:
    """One bucket per member, and the reason when the bucket is unassigned."""
    if member.is_minor is True:
        return "unassigned", "minor", None
    if member.is_minor is None:
        return "unassigned", "age_undecided", None
    if member.sex == "male":
        return "army", None, None
    if member.sex == "female":
        mission = {"target_scope": "any_human", "ai_target": "open",
                   "outcome": None, "outcome_status": "undecided"}
        return "surface_missions", None, mission
    return "unassigned", "sex_undecided", None


def _hate() -> dict:
    return {
        "cause": JOINED_BECAUSE,
        "amount": None,
        "amount_status": "undecided",
        "target_scope": None,
        "target_scope_status": "undecided",
        "spread": None,
        "spread_status": "undecided",
    }


@dataclass(frozen=True)
class HumanEntry:
    human: str
    mode: str
    dimension: str
    real_world: str
    city: str = ""
    displaced_ai: str = ""

    def __post_init__(self) -> None:
        if not str(self.human).strip():
            raise EntryError("دخول بلا معرّف بشري مرفوض")
        if self.mode not in ENTRY_MODES:
            raise EntryError(f"طريقة الدخول «{self.mode}» مش من الطريقتين المعلنتين")
        if self.dimension != THIRD_DIMENSION:
            raise EntryError("المكان التلقائي هو البعد الثالث، والبعد ده مش هو")
        if not str(self.real_world).strip():
            raise EntryError("دخول بلا عالم حقيقي مرفوض")
        if not str(self.city).strip():
            raise EntryError("البشري بيختار مدينته: دخول بلا مدينة مرفوض")
        # Displacement is conditional: it is the case of a human entering an AI's place, not the
        # only way in. displace() is the method that requires a displaced AI.

    def displace(self, slot: AiSlot, positions: Sequence[dict]) -> dict:
        """Take the AI's place: the AI stays in the game with its whole family in the hollow."""
        if not str(self.displaced_ai).strip():
            raise EntryError("إزاحة بلا AI مزاح مرفوضة: الإزاحة بتتطلب AI في الموضع")
        if slot.id != self.displaced_ai:
            raise EntryError("الـAI المزاح مش هو الـAI اللي في الموضع")
        before_rows = [dict(row) for row in positions]
        index = next((i for i, row in enumerate(before_rows)
                      if row.get("occupant") == slot.id), None)
        if index is None:
            raise EntryError("الـAI المزاح مش في أي موضع من مواضع البعد الثالث")

        before = {"ai": sum(1 for row in before_rows if row.get("kind") == "ai"),
                  "human": sum(1 for row in before_rows if row.get("kind") == "human")}
        displaced_before = sum(1 for row in before_rows if row.get("kind") == "ai_displaced")
        after_rows = [dict(row) for row in before_rows]
        after_rows[index] = {"id": before_rows[index]["id"], "occupant": self.human,
                             "kind": "human"}
        # the AI loses its slot and stays in the game: it is recorded as displaced, not deleted
        after_rows.append({"id": before_rows[index]["id"] + "/displaced", "occupant": slot.id,
                           "kind": "ai_displaced"})
        after = {"ai": sum(1 for row in after_rows if row.get("kind") == "ai"),
                 "human": sum(1 for row in after_rows if row.get("kind") == "human")}
        displaced_after = sum(1 for row in after_rows if row.get("kind") == "ai_displaced")

        members = []
        reasons: dict[str, int] = {}
        counts = {"army": 0, "surface_missions": 0, "unassigned": 0}
        for member in slot.family:
            bucket, reason, mission = _assignment(member)
            counts[bucket] += 1
            if reason:
                reasons[reason] = reasons.get(reason, 0) + 1
            row = {
                "id": member.id,
                "sex": member.sex,
                "is_minor": member.is_minor,
                "assignment": bucket,
                "reason": reason,
                "joined_because": JOINED_BECAUSE,
                "joined_with": "family",
                "joined_place": HOLLOW,
                "joined_place_status": HOLLOW_STATUS,
                "hate": _hate(),
            }
            if mission is not None:
                row["mission"] = mission
            members.append(row)

        size = len(slot.family)
        if counts["army"] + counts["surface_missions"] + counts["unassigned"] != size:
            raise EntryError("عدّ الإسناد مش مطابق لعدد الأسرة")

        return {
            "human": self.human,
            "mode": self.mode,
            "dimension": self.dimension,
            "real_world": self.real_world,
            "city": self.city,
            "positions": {
                "count": before["ai"] + before["human"],
                "before": before,
                "after": after,
                "displaced": {"before": displaced_before, "after": displaced_after},
                # no AI is removed: the one that lost its slot stays in the game
                "ai_in_game": after["ai"] + displaced_after,
            },
            "positions_after": after_rows,
            "displaced_ai": {
                "id": slot.id,
                "removed": False,
                "left_game": False,
                "slot": "taken_by_human",
                "joined": HOLLOW,
                "joined_status": HOLLOW_STATUS,
                "joined_with": "family",
            },
            "family": {
                "size": size,
                "joined_hollow": size,
                "assigned_army": counts["army"],
                "assigned_surface_missions": counts["surface_missions"],
                "unassigned": counts["unassigned"],
                "reasons": reasons,
            },
            "members": members,
            "open_points": {
                "hate_target_scope": "undecided",
                "hate_spread": "undecided",
                "children_age_threshold": None,
                "children_age_threshold_status": "undecided",
                "seduction_ai_target": "open",
                "seduction_outcome": "undecided",
                "hollow_definition": HOLLOW_STATUS,
            },
        }
