"""The household's shared level, the provider's control, and the member's accountability.

Fixtures first. The contract is the owner's (ruled 30 December 2026 after the first slice):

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

Delegated decisions the owner activated, recorded here as delegated and not as his own:

- the expelled one becomes independent of the provider's level and influence and keeps only its
  biography.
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
    ControlDecision,
    Household,
    HouseholdError,
    Provider,
    bound_members,
    control_outcome,
    exceeds,
    expelled_members,
    family_consent,
    member_level,
    outcome,
    record_control,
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


def provider():
    return Provider(**fx("provider.json"))


class SharedLevel(unittest.TestCase):
    def test_the_level_is_derived_from_the_provider_s_capabilities(self):
        level = shared_level(household(), snapshot("capabilities_owner.json"))
        self.assertEqual(level["household"], "household-1")
        self.assertEqual(level["level_owner"], "creature-01")
        self.assertEqual(level["capabilities"], ("cap-land", "cap-trade"))
        self.assertIsNone(level["scalar"])
        self.assertEqual(level["scalar_status"], "undecided_weights")

    def test_a_member_keeps_its_own_power_and_the_shared_level_stays_the_provider_s(self):
        provider_snapshot = snapshot("capabilities_owner.json")
        member = snapshot("capabilities_member_exceeds.json")
        level = shared_level(household(), provider_snapshot)
        self.assertEqual(level["capabilities"], ("cap-land", "cap-trade"))
        self.assertEqual(member.power().capabilities, ("cap-land", "cap-trade", "cap-works"))
        self.assertNotEqual(tuple(level["capabilities"]), member.power().capabilities)

    def test_the_shared_level_carries_no_biography_and_no_path(self):
        level = shared_level(household(), snapshot("capabilities_owner.json"))
        self.assertEqual(sorted(level), ["capabilities", "household", "level_owner",
                                         "scalar", "scalar_status"])
        provider_bio = Biography("creature-01")
        member = Biography("creature-02")
        member.add(DECIDED, feeling="طموح", deed="بنى", layer="layer-1")
        self.assertEqual(provider_bio.entries, ())
        self.assertEqual(len(member.entries), 1)


class ProviderControl(unittest.TestCase):
    def test_family_consent_follows_the_provider_and_not_a_member_vote(self):
        consent = family_consent(provider())
        self.assertEqual(consent["consent"], "provider_decision")
        self.assertEqual(consent["provider"], "creature-01")
        self.assertEqual(consent["personality"], "fixture:provider-personality")
        self.assertEqual(consent["source"], "owner")

    def test_binding_the_family_is_recorded_in_the_provider_s_biography(self):
        biography = Biography("creature-01")
        data = fx("control_bind.json")
        decision = ControlDecision(provider="creature-01", household="household-1",
                                   choice=data["choice"], targets=tuple(data["targets"]))
        record_control(decision, biography, DECIDED, feeling=data["feeling"],
                       reaction=data["reaction"])
        self.assertEqual(decision.state, "recorded")
        entry = biography.entries[-1]
        self.assertEqual(entry.decision, "bind")
        self.assertEqual(entry.reaction, "التزمت")
        self.assertEqual(entry.feeling, "سيطرة")
        self.assertEqual(bound_members(household(), (decision,)), ("creature-01", "creature-02",
                                                                   "creature-03"))

    def test_expelling_names_the_member_and_counts_it_against_the_household(self):
        biography = Biography("creature-01")
        data = fx("control_expel.json")
        decision = ControlDecision(provider="creature-01", household="household-1",
                                   choice=data["choice"], targets=tuple(data["targets"]))
        record_control(decision, biography, DECIDED, feeling=data["feeling"],
                       reaction=data["reaction"])
        expelled = expelled_members(household(), (decision,))
        self.assertEqual(expelled, ("creature-02",))
        self.assertEqual(len(household().members), 3)

    def test_expelling_without_a_named_member_is_refused(self):
        biography = Biography("creature-01")
        decision = ControlDecision(provider="creature-01", household="household-1",
                                   choice="expel")
        with self.assertRaises(HouseholdError):
            record_control(decision, biography, DECIDED, feeling="حسم", reaction="اتطردت")

    def test_nothing_is_applied_before_the_decision_is_recorded(self):
        data = fx("control_expel.json")
        decision = ControlDecision(provider="creature-01", household="household-1",
                                   choice=data["choice"], targets=tuple(data["targets"]))
        self.assertEqual(decision.state, "open")
        self.assertFalse(control_outcome(decision)["applied"])
        self.assertEqual(expelled_members(household(), (decision,)), ())

    def test_an_expelled_member_is_independent_of_the_provider_s_level(self):
        data = fx("control_expel.json")
        decision = ControlDecision(provider="creature-01", household="household-1",
                                   choice=data["choice"], targets=tuple(data["targets"]))
        record_control(decision, Biography("creature-01"), DECIDED, feeling=data["feeling"],
                       reaction=data["reaction"])
        expelled_level = member_level(household(), "creature-02",
                                      snapshot("capabilities_member_exceeds.json"),
                                      snapshot("capabilities_owner.json"), decisions=(decision,))
        kept_level = member_level(household(), "creature-03",
                                  snapshot("capabilities_member_exceeds.json"),
                                  snapshot("capabilities_owner.json"), decisions=(decision,))
        self.assertTrue(expelled_level["independent"])
        self.assertEqual(expelled_level["level_source"], "creature-02")
        self.assertEqual(expelled_level["capabilities"], ("cap-land", "cap-trade", "cap-works"))
        self.assertTrue(expelled_level["biography_kept"])
        self.assertFalse(kept_level["independent"])
        self.assertEqual(kept_level["level_source"], "creature-01")

    def test_a_choice_outside_bind_and_expel_is_refused(self):
        biography = Biography("creature-01")
        decision = ControlDecision(provider="creature-01", household="household-1",
                                   choice="يبيعهم")
        with self.assertRaises(HouseholdError):
            record_control(decision, biography, DECIDED, feeling="خيانة", reaction="صدمة")


class Accountability(unittest.TestCase):
    def test_a_member_that_exceeds_the_provider_is_detected(self):
        provider_snapshot = snapshot("capabilities_owner.json")
        member = snapshot("capabilities_member_exceeds.json")
        self.assertTrue(exceeds(provider_snapshot, member))
        self.assertFalse(exceeds(provider_snapshot, provider_snapshot))

    def test_a_decision_to_raise_the_household_enters_the_member_s_biography(self):
        biography = Biography("creature-02")
        biography.add(DECIDED, feeling="طموح", deed="بنى", layer="layer-1")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        record_decision(event, snapshot("capabilities_member_exceeds.json"),
                        snapshot("capabilities_owner.json"), biography, DECIDED,
                        decision="raise_family", feeling="مسؤولية", reaction="الأسرة اتبعت")
        self.assertEqual(event.state, "recorded")
        self.assertEqual(event.part, 2)
        self.assertEqual(biography.entries[-1].feeling, "مسؤولية")
        self.assertEqual(biography.entries[-1].decision, "raise_family")
        self.assertEqual(biography.entries[-1].reaction, "الأسرة اتبعت")
        self.assertEqual(outcome(event)["effect"], "family_raised")
        self.assertTrue(outcome(event)["applied"])

    def test_a_decision_to_separate_is_recorded_as_an_independent_branch(self):
        biography = Biography("creature-02")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        record_decision(event, snapshot("capabilities_member_exceeds.json"),
                        snapshot("capabilities_owner.json"), biography, DECIDED,
                        decision="separate", feeling="استقلال", reaction="الأسرة انقسمت")
        self.assertEqual(outcome(event)["effect"], "independent_branch")

    def test_without_a_recorded_decision_nothing_is_applied_and_consent_stays_the_provider_s(self):
        biography = Biography("creature-02")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        record_decision(event, snapshot("capabilities_member_exceeds.json"),
                        snapshot("capabilities_owner.json"), biography, DECIDED,
                        decision=None, feeling="تردد", reaction=None)
        self.assertEqual(event.state, "open")
        self.assertFalse(outcome(event)["applied"])
        self.assertIsNone(outcome(event)["effect"])
        self.assertEqual(outcome(event)["consent"], "provider_decision")

    def test_a_member_that_does_not_exceed_the_provider_has_no_such_event(self):
        biography = Biography("creature-02")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        with self.assertRaises(HouseholdError):
            record_decision(event, snapshot("capabilities_owner.json"),
                            snapshot("capabilities_owner.json"), biography, DECIDED,
                            decision="raise_family", feeling="مسؤولية", reaction="الأسرة اتبعت")

    def test_a_decision_outside_the_two_is_refused(self):
        biography = Biography("creature-02")
        event = AccountabilityEvent(household="household-1", member="creature-02",
                                    owner="creature-01")
        with self.assertRaises(HouseholdError):
            record_decision(event, snapshot("capabilities_member_exceeds.json"),
                            snapshot("capabilities_owner.json"), biography, DECIDED,
                            decision="يبيع الأسرة", feeling="خيانة", reaction="صدمة")


if __name__ == "__main__":
    unittest.main()
