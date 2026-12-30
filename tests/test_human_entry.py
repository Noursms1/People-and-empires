"""A human entering the game, and the AI it displaces.

Fixtures first. The contract is the owner's (task of 30 December 2026, ruled again on 30 December
2026 after the first slice):

- a human enters by an invitation from the game's owner or by signing in;
- its automatic place is the third dimension of its real world, and the human chooses the city it is
  born in;
- **every human entry is matched by the displacement of an AI and its whole family, dependents
  included**;
- the AI is not deleted and does not leave the game: it takes its family and joins the hollow;
- adult males go to the hollow earth's army, and male children when they come of age;
- adult females go to missions of seducing humans; after the mission they disappear into the earth's
  layers whether it succeeded or failed, and the disappearance is a recorded place state, not a
  deletion and not a death;
- the joiners' identity is that they joined because a human took their place, and their hate rises.

Delegated decisions the owner activated, recorded here as delegated and not as his own:

- minors stay with the family in the hollow with no assignment until they come of age, and no numeric
  age is invented;
- the seduction aim is to influence the human's decision and biography, the target is humans only and
  not AI, and success and failure are both recorded before the disappearance;
- the hate is against humans and the surface in general and rises for the displaced family, with no
  numeric amount, and each individual's feeling is separate.

Every count carries its denominator, every undecided item is reported as undecided rather than zero,
and the hollow is a place under the earth for the joiners, their families and the army: it is not
merged with ISR or with engine/underground.py, and no model of it is invented here.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.entry import (  # noqa: E402
    AiSlot,
    EntryError,
    FamilyMember,
    HOLLOW,
    HOLLOW_STATUS,
    HumanEntry,
    run_seduction_mission,
)

FIX = os.path.join(ROOT, "tests", "fixtures", "human_entry")


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return json.load(handle)


def slot():
    data = fx("ai_family.json")
    return AiSlot(id=data["ai"], family=tuple(FamilyMember(**row) for row in data["family"]))


def positions():
    return [dict(row) for row in fx("world_slots.json")["positions"]]


def entry(name="entry_invitation.json"):
    return HumanEntry(**fx(name))


class EntryPoint(unittest.TestCase):
    def test_both_entry_modes_are_accepted(self):
        self.assertEqual(entry("entry_invitation.json").mode, "invitation")
        self.assertEqual(entry("entry_login.json").mode, "login")

    def test_another_mode_is_refused(self):
        with self.assertRaises(EntryError):
            HumanEntry(human="h", mode="بالتوصية", dimension="third", real_world="world-1",
                       city="city-1", displaced_ai="ai-1")

    def test_the_place_is_the_third_dimension_and_another_dimension_is_refused(self):
        self.assertEqual(entry().dimension, "third")
        with self.assertRaises(EntryError):
            HumanEntry(human="h", mode="login", dimension="fourth", real_world="world-1",
                       city="city-1", displaced_ai="ai-1")

    def test_the_human_chooses_the_city_and_a_missing_city_is_refused(self):
        self.assertEqual(entry().city, "city-1")
        with self.assertRaises(EntryError):
            HumanEntry(**fx("entry_without_city.json"))

    def test_every_entry_is_matched_by_a_displaced_ai(self):
        # the owner's ruling: كل دخول بشري قصاده إزاحة AI وأسرته كلها بمن يعولهم
        with self.assertRaises(EntryError):
            HumanEntry(human="h", mode="login", dimension="third", real_world="world-1",
                       city="city-1")


class Displacement(unittest.TestCase):
    def test_the_ai_is_not_deleted_and_does_not_leave_the_game(self):
        report = entry().displace(slot(), positions())
        displaced = report["displaced_ai"]
        self.assertEqual(displaced["id"], "ai-1")
        self.assertFalse(displaced["removed"])
        self.assertFalse(displaced["left_game"])
        self.assertEqual(displaced["slot"], "taken_by_human")
        self.assertEqual(report["positions"]["ai_in_game"], 2)

    def test_the_positions_are_counted_before_and_after_with_their_denominator(self):
        report = entry().displace(slot(), positions())
        self.assertEqual(report["positions"]["count"], 2)
        self.assertEqual(report["positions"]["before"], {"ai": 2, "human": 0})
        self.assertEqual(report["positions"]["after"], {"ai": 1, "human": 1})

    def test_the_whole_family_including_the_ai_and_dependents_joins_the_hollow(self):
        report = entry().displace(slot(), positions())
        # the AI is the family's head and one of its counted members, not someone outside the count
        self.assertEqual(report["family"]["head"], "ai-1")
        self.assertEqual(report["family"]["size"], 8)
        self.assertEqual(len(report["members"]), 8)
        self.assertEqual(report["family"]["dependents"], 1)
        self.assertEqual(report["family"]["joined_hollow"], 8)
        self.assertEqual(report["displaced_ai"]["joined_with"], "family_and_dependents")
        for member in report["members"]:
            self.assertEqual(member["joined_because"], "human_displacement")
            self.assertEqual(member["joined_place"], HOLLOW)
            self.assertEqual(member["joined_place_status"], HOLLOW_STATUS)

    def test_the_hollow_is_a_place_under_the_earth_not_isr_and_not_underground(self):
        report = entry().displace(slot(), positions())
        hollow = report["open_points"]["hollow"]
        self.assertEqual(hollow["status"], HOLLOW_STATUS)
        self.assertEqual(tuple(hollow["not_merged_with"]), ("ISR", "underground"))


class Assignment(unittest.TestCase):
    def test_adult_males_go_to_the_army_and_male_children_wait_for_adulthood(self):
        report = entry().displace(slot(), positions())
        by_id = {member["id"]: member for member in report["members"]}
        self.assertEqual(by_id["ai-1"]["assignment"], "army")
        self.assertEqual(by_id["m1"]["assignment"], "army")
        self.assertEqual(by_id["m3"]["assignment"], "awaiting_adulthood")
        self.assertEqual(by_id["m3"]["pending_assignment"], "army")

    def test_adult_females_go_to_surface_missions_and_female_children_wait(self):
        report = entry().displace(slot(), positions())
        by_id = {member["id"]: member for member in report["members"]}
        self.assertEqual(by_id["m2"]["assignment"], "surface_missions")
        self.assertEqual(by_id["m7"]["assignment"], "surface_missions")
        self.assertEqual(by_id["m7"]["dependent"], True)
        self.assertEqual(by_id["m4"]["assignment"], "awaiting_adulthood")
        self.assertEqual(by_id["m4"]["pending_assignment"], "surface_missions")

    def test_an_undecided_age_or_sex_is_unassigned_with_its_reason(self):
        report = entry().displace(slot(), positions())
        by_id = {member["id"]: member for member in report["members"]}
        self.assertEqual(by_id["m6"]["assignment"], "unassigned")
        self.assertEqual(by_id["m6"]["reason"], "age_undecided")
        self.assertEqual(by_id["m5"]["assignment"], "unassigned")
        self.assertEqual(by_id["m5"]["reason"], "sex_undecided")

    def test_the_counts_carry_their_denominator_and_their_reasons(self):
        report = entry().displace(slot(), positions())
        family = report["family"]
        self.assertEqual(family["assigned_army"], 2)
        self.assertEqual(family["assigned_surface_missions"], 2)
        self.assertEqual(family["minors_without_assignment"], 2)
        self.assertEqual(family["males_awaiting_adulthood"], 1)
        self.assertEqual(family["disappeared_after_mission"], 0)
        self.assertEqual(family["expelled"], 0)
        self.assertEqual(family["assigned_army"] + family["assigned_surface_missions"]
                         + family["minors_without_assignment"] + family["unassigned"],
                         family["size"])
        self.assertEqual(sum(family["reasons"].values()), family["unassigned"])

    def test_no_age_threshold_is_invented(self):
        report = entry().displace(slot(), positions())
        self.assertIsNone(report["open_points"]["children_age_threshold"])
        self.assertEqual(report["open_points"]["children_age_threshold_status"], "undecided")

    def test_no_member_gets_an_army_or_a_mission_without_a_known_adult_state(self):
        report = entry().displace(slot(), positions())
        for member in report["members"]:
            if member["is_minor"] is not False:
                self.assertNotIn("mission", member)
                self.assertNotEqual(member["assignment"], "army")
                self.assertNotEqual(member["assignment"], "surface_missions")


class HateAndMissions(unittest.TestCase):
    def test_hate_is_against_humans_and_the_surface_with_no_invented_amount(self):
        report = entry().displace(slot(), positions())
        hate = report["members"][0]["hate"]
        self.assertEqual(hate["cause"], "human_displacement")
        self.assertEqual(hate["target_scope"], "humans_and_surface")
        self.assertEqual(hate["target_scope_source"], "delegated")
        self.assertEqual(hate["spread"], "displaced_family")
        self.assertEqual(hate["spread_source"], "delegated")
        self.assertIsNone(hate["amount"])
        self.assertEqual(hate["amount_status"], "undecided")
        self.assertIsNone(hate["feeling"])
        self.assertEqual(hate["feeling_status"], "per_member")

    def test_the_mission_targets_humans_only_and_its_aim_is_the_decision_and_biography(self):
        report = entry().displace(slot(), positions())
        by_id = {member["id"]: member for member in report["members"]}
        mission = by_id["m2"]["mission"]
        self.assertEqual(mission["delegated"]["target_scope"], "humans_only")
        self.assertEqual(mission["delegated"]["ai_target"], "excluded")
        self.assertEqual(mission["delegated"]["aim"], "human_decision_and_biography")
        self.assertEqual(tuple(mission["delegated"]["recorded_outcomes"]), ("success", "failure"))
        self.assertIsNone(mission["outcome"])
        self.assertEqual(mission["outcome_status"], "not_run")

    def test_a_successful_mission_is_recorded_then_the_member_disappears(self):
        report = entry().displace(slot(), positions())
        record = run_seduction_mission(report, "m2", "success")
        self.assertEqual(record["outcome"], "success")
        self.assertTrue(record["recorded_before_disappearance"])
        after = record["after_mission"]
        self.assertEqual(after["state"], "disappeared")
        self.assertFalse(after["deleted"])
        self.assertFalse(after["dead"])
        self.assertEqual(after["place"], "under_earth_layers")

    def test_the_mission_state_moves_on_the_family_and_its_counts(self):
        report = entry().displace(slot(), positions())
        self.assertEqual(report["family"]["assigned_surface_missions"], 2)
        run_seduction_mission(report, "m2", "success")
        self.assertEqual(report["family"]["assigned_surface_missions"], 1)
        self.assertEqual(report["family"]["disappeared_after_mission"], 1)
        run_seduction_mission(report, "m7", "failure")
        self.assertEqual(report["family"]["assigned_surface_missions"], 0)
        self.assertEqual(report["family"]["disappeared_after_mission"], 2)
        self.assertEqual(report["family"]["assigned_army"] + report["family"]["assigned_surface_missions"]
                         + report["family"]["minors_without_assignment"] + report["family"]["unassigned"]
                         + report["family"]["disappeared_after_mission"], report["family"]["size"])

    def test_a_mission_outside_success_and_failure_or_for_a_non_mission_member_is_refused(self):
        report = entry().displace(slot(), positions())
        with self.assertRaises(EntryError):
            run_seduction_mission(report, "m2", "تقريبًا")
        with self.assertRaises(EntryError):
            run_seduction_mission(report, "m1", "success")

    def test_a_member_cannot_run_a_second_mission_after_disappearing(self):
        report = entry().displace(slot(), positions())
        run_seduction_mission(report, "m2", "success")
        with self.assertRaises(EntryError):
            run_seduction_mission(report, "m2", "failure")


class TwoEntries(unittest.TestCase):
    def test_a_second_human_moves_the_counts_by_their_denominator(self):
        first = entry().displace(slot(), positions())
        second_slot = AiSlot(id="ai-2", family=slot().family)
        second = entry("entry_login.json").displace(second_slot, first["positions_after"])
        self.assertEqual(second["positions"]["count"], 2)
        self.assertEqual(second["positions"]["after"], {"ai": 0, "human": 2})
        self.assertEqual(second["positions"]["ai_in_game"], 2)


if __name__ == "__main__":
    unittest.main()
