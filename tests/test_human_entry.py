"""A human entering the game, and the AI it displaces.

Fixtures first. The contract is the owner's:

- a human enters by an invitation from the game's owner or by signing in;
- its automatic place is the third dimension of its real world;
- the human chooses the city it is born in;
- when a human enters an AI's place, the AI is not deleted and does not leave the game;
- the AI takes its whole family with it and joins the hollow as earthlings;
- the joiners' identity is that they joined because a human took their place, and their hate rises;
- no numeric amount for the hate is invented, and it is not settled whether the hate is against the
  human who displaced them in particular or against humans and the surface in general, nor whether
  the rise is individual, family-wide or for the whole army: the state change and its cause are
  recorded and the scope and amount stay open;
- adult males join the hollow's army as earthlings; adult females get seduction missions on the
  surface against any human;
- no army and no seduction mission is given to a minor; children's state and the exact age are
  undecided, so no age threshold is invented;
- the AI was previously named as a possible target of the seduction missions, but that was not
  confirmed after "any human": it is neither deleted nor fixed, it stays an open point;
- the mission's own aim is undecided, so no outcome is invented.

Counts are reported with their denominators, and the hollow is a name the owner gave (30 Dec 2026,
11:01) that this repo has no model for: the join is recorded against that name with its status, not
against a model invented here.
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

    def test_a_human_can_enter_without_displacing_an_ai(self):
        # the rule is conditional: "when a human enters an AI's place". Entering a free position is
        # not a displacement, and the model does not force one.
        row = HumanEntry(human="human-9", mode="login", dimension="third", real_world="world-1",
                         city="city-9")
        self.assertEqual(row.city, "city-9")
        with self.assertRaises(EntryError):
            row.displace(slot(), positions())

    def test_the_human_chooses_the_city_and_a_missing_city_is_refused(self):
        self.assertEqual(entry().city, "city-1")
        with self.assertRaises(EntryError):
            HumanEntry(**fx("entry_without_city.json"))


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

    def test_the_whole_family_joins_the_hollow_as_earthlings(self):
        report = entry().displace(slot(), positions())
        self.assertEqual(report["family"]["size"], 5)
        self.assertEqual(report["family"]["joined_hollow"], 5)
        for member in report["members"]:
            self.assertEqual(member["joined_because"], "human_displacement")
            self.assertEqual(member["joined_with"], "family")
            self.assertEqual(member["joined_place"], HOLLOW)
            self.assertEqual(member["joined_place_status"], HOLLOW_STATUS)

    def test_adults_are_assigned_and_minors_and_unknown_ages_are_not(self):
        report = entry().displace(slot(), positions())
        by_id = {member["id"]: member for member in report["members"]}
        self.assertEqual(by_id["m1"]["assignment"], "army")
        self.assertEqual(by_id["m2"]["assignment"], "surface_missions")
        self.assertEqual(by_id["m3"]["assignment"], "unassigned")
        self.assertEqual(by_id["m3"]["reason"], "minor")
        self.assertEqual(by_id["m4"]["assignment"], "unassigned")
        self.assertEqual(by_id["m4"]["reason"], "age_undecided")
        self.assertEqual(by_id["m5"]["assignment"], "unassigned")
        self.assertEqual(by_id["m5"]["reason"], "sex_undecided")

    def test_the_counts_carry_their_denominator_and_their_reasons(self):
        report = entry().displace(slot(), positions())
        family = report["family"]
        self.assertEqual(family["assigned_army"], 1)
        self.assertEqual(family["assigned_surface_missions"], 1)
        self.assertEqual(family["unassigned"], 3)
        self.assertEqual(sum(family["reasons"].values()), family["unassigned"])
        self.assertEqual(family["assigned_army"] + family["assigned_surface_missions"]
                         + family["unassigned"], family["size"])

    def test_no_age_threshold_is_invented(self):
        report = entry().displace(slot(), positions())
        self.assertIsNone(report["open_points"]["children_age_threshold"])
        self.assertEqual(report["open_points"]["children_age_threshold_status"], "undecided")


class HateAndMissions(unittest.TestCase):
    def test_hate_rises_with_its_cause_recorded_and_no_invented_amount(self):
        report = entry().displace(slot(), positions())
        hate = report["members"][0]["hate"]
        self.assertEqual(hate["cause"], "human_displacement")
        self.assertIsNone(hate["amount"])
        self.assertEqual(hate["amount_status"], "undecided")
        self.assertIsNone(hate["target_scope"])
        self.assertEqual(hate["target_scope_status"], "undecided")
        self.assertIsNone(hate["spread"])
        self.assertEqual(hate["spread_status"], "undecided")
        self.assertEqual(report["open_points"]["hate_target_scope"], "undecided")
        self.assertEqual(report["open_points"]["hate_spread"], "undecided")

    def test_the_seduction_mission_is_against_any_human_and_its_outcome_is_undecided(self):
        report = entry().displace(slot(), positions())
        by_id = {member["id"]: member for member in report["members"]}
        mission = by_id["m2"]["mission"]
        self.assertEqual(mission["target_scope"], "any_human")
        self.assertEqual(mission["ai_target"], "open")
        self.assertIsNone(mission["outcome"])
        self.assertEqual(mission["outcome_status"], "undecided")
        self.assertEqual(report["open_points"]["seduction_ai_target"], "open")

    def test_no_member_gets_an_army_or_a_seduction_mission_without_a_known_adult_state(self):
        report = entry().displace(slot(), positions())
        for member in report["members"]:
            if member["is_minor"] is not False:
                self.assertEqual(member["assignment"], "unassigned")
                self.assertNotIn("mission", member)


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
