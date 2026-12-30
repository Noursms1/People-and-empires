"""A human entering the game, and the AI it displaces.

The rules this module holds are the owner's. His own words (30 December 2026):

- a human enters by an invitation from the game's owner or by signing in;
- its automatic place is the third dimension of its real world, and the human chooses the city it is
  born in;
- every human entry is matched by the displacement of an AI and its whole family, dependents
  included;
- the AI is not deleted and does not leave the game: it takes its family and joins the hollow;
- adult males go to the hollow earth's army, and male children when they come of age;
- adult females go to missions of seducing humans; after the mission they disappear into the earth's
  layers whether it succeeded or failed, and the disappearance is a recorded place state, not a
  deletion and not a death;
- the joiners' identity is that they joined because a human took their place, and their hate rises.

Delegated decisions the owner activated, and recorded here as delegated, not as his own:

- minors stay with the family in the hollow with no assignment until they come of age, and no numeric
  age is invented;
- the seduction aim is to influence the human's decision and biography, the target is humans only and
  not AI, and success and failure are both recorded before the disappearance;
- the hate is against humans and the surface in general and rises for the displaced family, with no
  numeric amount, and each individual's feeling is separate.

Every count below carries its denominator and every undecided item is reported as undecided rather
than as zero. The hollow is a place under the earth for the joiners, their families and the army, and
it is not merged with ISR or with engine/underground.py: the join is recorded against that place with
its status and no hollow model is invented here.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

ENTRY_MODES = ("invitation", "login")
THIRD_DIMENSION = "third"

HOLLOW = "hollow_earth"
HOLLOW_STATUS = "place_under_earth_defined_not_modelled"
HOLLOW_NOT_MERGED_WITH = ("ISR", "underground")

JOINED_BECAUSE = "human_displacement"

# Delegated decisions, named so the record never presents them as the owner's own words.
DELEGATED = "delegated"

ARMY = "army"
SURFACE_MISSIONS = "surface_missions"
AWAITING = "awaiting_adulthood"
UNASSIGNED = "unassigned"

MISSION_OUTCOMES = ("success", "failure")
DISAPPEARANCE_PLACE = "under_earth_layers"


class EntryError(ValueError):
    """A human entry that breaks its own contract."""


@dataclass(frozen=True)
class FamilyMember:
    """One member of the displaced AI's family.

    is_minor is True, False, or None when the age is undecided; None is not "not a minor".
    dependent marks someone the provider supports, and dependents are part of the family.
    """

    id: str
    sex: str
    is_minor: Optional[bool] = None
    dependent: bool = False
    head: bool = False


@dataclass(frozen=True)
class AiSlot:
    id: str
    family: tuple[FamilyMember, ...]


def _mission() -> dict:
    """The seduction mission, with each part under the source that decided it."""
    return {
        # delegated: the aim, the target and the outcomes recorded before the disappearance
        "delegated": {
            "target_scope": "humans_only",
            "ai_target": "excluded",
            "aim": "human_decision_and_biography",
            "recorded_outcomes": MISSION_OUTCOMES,
        },
        # his own words: after the mission they disappear into the earth's layers whether it
        # succeeded or failed, and the disappearance is a recorded place state, not a deletion
        # and not a death
        "owner": {
            "after_mission": {
                "place": DISAPPEARANCE_PLACE,
                "state": "disappeared",
                "deleted": False,
                "dead": False,
            },
        },
        "outcome": None,
        "outcome_status": "not_run",
    }


def _assignment(member: FamilyMember) -> tuple[str, Optional[str], Optional[str], Optional[dict]]:
    """One bucket per member, the reason when there is none, and what it waits for."""
    if member.is_minor is True:
        pending = None
        if member.sex == "male":
            pending = ARMY
        elif member.sex == "female":
            pending = SURFACE_MISSIONS
        return AWAITING, None, pending, None
    if member.is_minor is None:
        return UNASSIGNED, "age_undecided", None, None
    if member.sex == "male":
        return ARMY, None, None, None
    if member.sex == "female":
        return SURFACE_MISSIONS, None, None, _mission()
    return UNASSIGNED, "sex_undecided", None, None


def _hate(member: FamilyMember) -> dict:
    return {
        "cause": JOINED_BECAUSE,
        "target_scope": "humans_and_surface",
        "target_scope_source": DELEGATED,
        "spread": "displaced_family",
        "spread_source": DELEGATED,
        "amount": None,
        "amount_status": "undecided",
        "feeling": None,
        "feeling_status": "per_member",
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
        if not str(self.displaced_ai).strip():
            raise EntryError("كل دخول بشري قصاده إزاحة AI وأسرته: دخول بلا AI مزاح مرفوض")

    def displace(self, slot: AiSlot, positions: Sequence[dict]) -> dict:
        """Take the AI's place: the AI stays in the game with its family in the hollow."""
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

        heads = [member.id for member in slot.family if member.head]
        if len(heads) != 1:
            raise EntryError("الأسرة لازم يكون لها رأس واحد مسجل")
        members = []
        reasons: dict[str, int] = {}
        counts = {ARMY: 0, SURFACE_MISSIONS: 0, AWAITING: 0, UNASSIGNED: 0}
        minors_without_assignment = 0
        males_awaiting = 0
        dependents = 0
        for member in slot.family:
            bucket, reason, pending, mission = _assignment(member)
            counts[bucket] += 1
            if member.dependent:
                dependents += 1
            if bucket == AWAITING:
                minors_without_assignment += 1
                if member.sex == "male":
                    males_awaiting += 1
            if reason:
                reasons[reason] = reasons.get(reason, 0) + 1
            row = {
                "id": member.id,
                "sex": member.sex,
                "is_minor": member.is_minor,
                "dependent": member.dependent,
                "assignment": bucket,
                "reason": reason,
                "pending_assignment": pending,
                "joined_because": JOINED_BECAUSE,
                "joined_with": "family_and_dependents",
                "joined_place": HOLLOW,
                "joined_place_status": HOLLOW_STATUS,
                "hate": _hate(member),
            }
            if mission is not None:
                row["mission"] = mission
            members.append(row)

        size = len(slot.family)
        if (counts[ARMY] + counts[SURFACE_MISSIONS] + counts[AWAITING]
                + counts[UNASSIGNED] != size):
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
                "joined_with": "family_and_dependents",
            },
            "family": {
                "head": heads[0],
                "size": size,
                "dependents": dependents,
                "joined_hollow": size,
                "assigned_army": counts[ARMY],
                "assigned_surface_missions": counts[SURFACE_MISSIONS],
                "males_awaiting_adulthood": males_awaiting,
                "minors_without_assignment": minors_without_assignment,
                "disappeared_after_mission": 0,
                "unassigned": counts[UNASSIGNED],
                "expelled": 0,
                "reasons": reasons,
            },
            "members": members,
            "open_points": {
                "hate_amount": "undecided",
                "children_age_threshold": None,
                "children_age_threshold_status": "undecided",
                "hollow": {"status": HOLLOW_STATUS,
                           "not_merged_with": HOLLOW_NOT_MERGED_WITH},
            },
        }


def run_seduction_mission(report: dict, member_id: str, outcome: str) -> dict:
    """Record a mission's outcome on the family, then the disappearance, and move the counts.

    The disappearance is a place state: the member is neither deleted nor dead, and the family's
    surface-mission count and disappeared count move together so the denominator still closes.
    """
    member = next((row for row in report["members"] if row["id"] == member_id), None)
    if member is None:
        raise EntryError(f"الفرد «{member_id}» مش في الأسرة")
    if member.get("assignment") != SURFACE_MISSIONS:
        raise EntryError("المهمة دي للإناث البالغات المسند لهن مهمات إغواء بس")
    if outcome not in MISSION_OUTCOMES:
        raise EntryError(f"نتيجة «{outcome}» مش من النتيجتين المسجلتين قبل الاختفاء")
    if member["mission"]["outcome"] is not None:
        raise EntryError("المهمة دي اتسجلت خلاص، والفرد اختفى بعدها")
    member["mission"]["outcome"] = outcome
    member["mission"]["outcome_status"] = "recorded"
    member["state"] = "disappeared"
    report["family"]["assigned_surface_missions"] -= 1
    report["family"]["disappeared_after_mission"] += 1
    return {
        "member": member_id,
        "outcome": outcome,
        "recorded_before_disappearance": True,
        "after_mission": dict(member["mission"]["owner"]["after_mission"]),
    }
