"""The household's shared level, and a member's accountability for its own decision.

Fixtures first. The contract is the owner's:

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
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.creature import Biography, LayerDefinition  # noqa: E402
from engine.household import (  # noqa: E402
    AccountabilityEvent,
    Household,
    HouseholdError,
    exceeds,
    outcome,
    record_decision,
    shared_level,
)
from engine.works import Capability, CapabilitySnapshot  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "household")
DECIDED = LayerDefinition("مقرر", "صاحب اللعبة")


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return json.load(handle)


def household():
    data = fx("household.json")
    return Household(id=data["id"], owner=data["owner"], members=tuple(data["members"]))


def snapshot(name):
    data = fx(name)
    snap = CapabilitySnapshot(data["creature"])
    for row in data["capabilities"]:
        snap.acquire(Capability(**row))
    return snap


class SharedLevel(unittest.TestCase):
    def test_the_level_is_derived_from_the_owner_s_capabilities(self):
        level = shared_level(household(), snapshot("capabilities_owner.json"))
        self.assertEqual(level["household"], "household-1")
        self.assertEqual(level["level_owner"], "creature-01")
        self.assertEqual(level["capabilities"], ("cap-land", "cap-trade"))
        self.assertIsNone(level["scalar"])
        self.assertEqual(level["scalar_status"], "undecided_weights")

    def test_a_member_keeps_its_own_power_and_the_shared_level_stays_the_owner_s(self):
        owner = snapshot("capabilities_owner.json")
        member = snapshot("capabilities_member_exceeds.json")
        level = shared_level(household(), owner)
        self.assertEqual(level["capabilities"], ("cap-land", "cap-trade"))
        self.assertEqual(member.power().capabilities,
                         ("cap-land", "cap-trade", "cap-works"))
        self.assertNotEqual(tuple(level["capabilities"]), member.power().capabilities)


    def test_the_shared_level_carries_no_biography_and_no_path(self):
        level = shared_level(household(), snapshot("capabilities_owner.json"))
        self.assertEqual(sorted(level), ["capabilities", "household", "level_owner",
                                         "scalar", "scalar_status"])
        owner = Biography("creature-01")
        member = Biography("creature-02")
        member.add(DECIDED, feeling="طموح", deed="بنى", layer="layer-1")
        self.assertEqual(owner.entries, ())
        self.assertEqual(len(member.entries), 1)


class Accountability(unittest.TestCase):
    def test_a_member_that_exceeds_the_owner_is_detected(self):
        owner = snapshot("capabilities_owner.json")
        member = snapshot("capabilities_member_exceeds.json")
        self.assertTrue(exceeds(owner, member))
        self.assertFalse(exceeds(owner, owner))

    def test_a_decision_to_raise_the_household_enters_the_member_s_biography(self):
        biography = Biography("creature-02")
        biography.add(DECIDED, feeling="طموح", deed="بنى", layer="layer-1")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        record_decision(event, snapshot("capabilities_member_exceeds.json"),
                        snapshot("capabilities_owner.json"), biography, DECIDED,
                        decision="raise_family", feeling="مسؤولية")
        self.assertEqual(event.state, "recorded")
        self.assertEqual(event.part, 2)
        self.assertEqual(biography.entries[-1].feeling, "مسؤولية")
        self.assertEqual(biography.entries[-1].decision, "raise_family")
        self.assertEqual(outcome(event)["effect"], "family_raised")
        self.assertTrue(outcome(event)["applied"])

    def test_a_decision_to_separate_is_recorded_as_an_independent_branch(self):
        biography = Biography("creature-02")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        record_decision(event, snapshot("capabilities_member_exceeds.json"),
                        snapshot("capabilities_owner.json"), biography, DECIDED,
                        decision="separate", feeling="استقلال")
        self.assertEqual(outcome(event)["effect"], "independent_branch")

    def test_without_a_recorded_decision_nothing_is_applied_and_consent_stays_open(self):
        biography = Biography("creature-02")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        record_decision(event, snapshot("capabilities_member_exceeds.json"),
                        snapshot("capabilities_owner.json"), biography, DECIDED,
                        decision=None, feeling="تردد")
        self.assertEqual(event.state, "open")
        self.assertFalse(outcome(event)["applied"])
        self.assertIsNone(outcome(event)["effect"])
        self.assertEqual(outcome(event)["consent"], "undecided")

    def test_a_member_that_does_not_exceed_the_owner_has_no_such_event(self):
        biography = Biography("creature-02")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        with self.assertRaises(HouseholdError):
            record_decision(event, snapshot("capabilities_owner.json"),
                            snapshot("capabilities_owner.json"), biography, DECIDED,
                            decision="raise_family", feeling="مسؤولية")

    def test_a_decision_outside_the_two_is_refused(self):
        biography = Biography("creature-02")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        with self.assertRaises(HouseholdError):
            record_decision(event, snapshot("capabilities_member_exceeds.json"),
                            snapshot("capabilities_owner.json"), biography, DECIDED,
                            decision="يبيع الأسرة", feeling="خيانة")


if __name__ == "__main__":
    unittest.main()
