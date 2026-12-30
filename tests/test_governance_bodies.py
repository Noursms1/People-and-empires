"""The two bodies, and the questions the rulings left with the owner.

config/bodies.json states the decided structure and config/values/<version>.json stays the only
read source for a number. So this module holds three things together that can drift apart in
silence: the declaration, the signed payload it points at, and the document the owner reads.
It also refuses a value on an open item, and keeps a withdrawn proposal from reading as a rule.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BODIES = os.path.join(ROOT, "config", "bodies.json")
VALUES = os.path.join(ROOT, "config", "values", "v0.4.1.json")
DOC = os.path.join(ROOT, "docs", "governance-bodies.md")


def bodies():
    return json.load(open(BODIES, encoding="utf-8"))


def resolve(pointer):
    """Resolve `<path>#a.b.c` inside the repo, so a pointer is checked rather than trusted."""
    path, _, keys = pointer.partition("#")
    node = json.load(open(os.path.join(ROOT, path), encoding="utf-8"))
    for key in keys.split("."):
        node = node[key]
    return node


def body(ident):
    for item in bodies()["bodies"]:
        if item["id"] == ident:
            return item
    raise AssertionError("no body named %s" % ident)


def doc():
    return open(DOC, encoding="utf-8").read()


class TwoBodiesAndNotOne(unittest.TestCase):
    def test_each_body_has_its_own_seat_holder(self):
        holders = [item["seat_holder"] for item in bodies()["bodies"]]
        self.assertEqual(len(holders), 2)
        self.assertEqual(sorted(holders), ["entity", "player"])
        self.assertFalse(bodies()["separateness"]["merged_into_one_body"])

    def test_both_are_twelve_and_neither_borrows_the_other_s_count(self):
        self.assertEqual(resolve(body("influence_council")["seats"]["owner"]), 12)
        self.assertEqual(body("council_of_the_sixth")["seats"]["value"], 12)
        self.assertNotIn("value", body("influence_council")["seats"],
                         "the influence council's seat count is owned by the signed payload, not copied here")


class TheInfluenceCouncilDoesNotWait(unittest.TestCase):
    def test_it_stands_from_the_first_tick_and_the_sixth_world_is_not_its_gate(self):
        council = body("influence_council")
        self.assertFalse(council["founding_stall"])
        self.assertIn("the sixth world", council["does_not_wait_for"])
        self.assertEqual(council["runs_from_the_first_tick"], ["the assembly", "the war gate", "sanctions"])
        self.assertNotIn("sixth", council["gate"])


class TheSeatTieIsTheSignedOne(unittest.TestCase):
    def test_the_decided_order_is_the_order_the_payload_already_signs(self):
        tie = body("influence_council")["seat_tie_rule"]
        self.assertEqual(tie["state"], "decided")
        self.assertEqual(tie["order"], resolve(tie["confirms"]))
        self.assertEqual(tie["order"], ["reputation", "population", "tenure"])

    def test_a_complete_tie_empties_the_seat_and_says_the_terminal_is_not_signed(self):
        tie = body("influence_council")["seat_tie_rule"]
        self.assertIn("empty", tie["terminal"])
        self.assertIn("next evaluation cycle", tie["terminal"])
        self.assertIn("not", tie["in_a_signed_version"])

    def test_the_withdrawn_proposal_is_named_as_withdrawn(self):
        tie = body("influence_council")["seat_tie_rule"]
        self.assertIn("withdrawn", tie["withdrawn"])
        self.assertIn("مسحوب", doc(), "the document has to say the old proposal was withdrawn, not just drop it")


class TheReputationStepHasThreeCases(unittest.TestCase):
    def test_an_unknown_is_never_read_as_zero_and_the_skip_is_recorded(self):
        step = body("influence_council")["seat_tie_rule"]["reputation_step"]
        self.assertTrue(step["reading_source_incomplete"])
        self.assertEqual(step["both_read"], "compare")
        self.assertEqual(step["neither_read"], "skip to population")
        self.assertIn("do not compare an unknown as zero", step["one_read_one_unknown"])
        self.assertIn("record", step["one_read_one_unknown"])
        self.assertTrue(step["record_is_part_of_the_rule"])

    def test_the_document_carries_the_three_cases_as_a_table(self):
        text = doc()
        for needle in ("مفيش قراءة لأي طرف", "واحد مقروء والتاني غير معروف", "ما اتطبقتش"):
            self.assertIn(needle, text)


class TheVoteTieIsADifferentThing(unittest.TestCase):
    def test_six_six_fails_the_motion_and_leaves_the_status_quo(self):
        vote = body("influence_council")["vote_tie"]
        self.assertEqual(vote["value"], "motion fails")
        self.assertIn("no war or sanctions authorisation", vote["at_six_six"])
        self.assertIn("status quo", vote["at_six_six"])

    def test_the_throne_enters_by_imposition_and_not_as_a_vote(self):
        council = body("influence_council")
        self.assertFalse(council["throne_entry"]["is_tie_break"])
        self.assertEqual(sorted(council["throne_entry"]["is"]),
                         ["declared and recorded administrative act", "throne imposition"])


class TheCouncilOfTheSixth(unittest.TestCase):
    def test_the_seat_is_the_player_s_and_the_gate_is_the_sixth_world(self):
        council = body("council_of_the_sixth")
        self.assertEqual(council["seat_holder"], "player")
        self.assertEqual(council["gate"], "reaching the sixth world")
        self.assertEqual(council["empty_seats"], "stay empty")

    def test_its_seat_count_is_decided_but_not_yet_signed(self):
        seats = body("council_of_the_sixth")["seats"]
        self.assertEqual(seats["value"], 12)
        self.assertFalse(seats["in_a_signed_version"])

    def test_the_quorum_is_seven_of_twelve_and_below_it_nothing_binds(self):
        quorum = body("council_of_the_sixth")["quorum"]
        self.assertEqual((quorum["value"], quorum["of"]), (7, 12))
        self.assertFalse(quorum["in_a_signed_version"])
        self.assertIn("no binding decision", quorum["below"])
        self.assertIn("does not fire", quorum["below"])
        self.assertIn("tie among valid votes", quorum["at_or_above"])


class TheThrone(unittest.TestCase):
    def test_it_is_a_human_seat_held_by_the_owner_and_it_fills_nothing(self):
        throne = bodies()["throne"]
        self.assertEqual(throne["seat_holder"], "human")
        self.assertIn("owner", throne["occupant"])
        self.assertEqual(throne["sits_above"], "council_of_the_sixth")
        self.assertFalse(throne["fills_empty_seats"])
        self.assertEqual(throne["decides_over"], "all creatures")

    def test_its_intervention_is_recorded_and_a_tie_is_presented_to_it(self):
        throne = bodies()["throne"]
        self.assertTrue(throne["a_tie_is_presented_to_the_throne"])
        self.assertIn("recorded", throne["intervention"])
        self.assertFalse(throne["entry_into_influence_council"]["is_tie_break"])


class StrengthIsUndefinedAndSaysSo(unittest.TestCase):
    def test_no_formula_is_written_for_player_strength(self):
        strength = bodies()["player_strength"]
        self.assertEqual(strength["state"], "undefined")
        self.assertFalse(strength["formula_is_written"])
        self.assertEqual(body("council_of_the_sixth")["ranking"]["state"], "undefined")
        self.assertNotIn("formula", strength, "a formula key is the invention the ruling forbids")


class OpenQuestionsCarryNoValue(unittest.TestCase):
    def test_the_two_open_items_are_the_two_the_owner_holds(self):
        self.assertEqual(sorted(item["id"] for item in bodies()["undecided"]),
                         ["one_throne_or_two", "which_twelve_the_throne_chooses"])

    def test_neither_open_item_carries_a_value_or_a_choice(self):
        for item in bodies()["undecided"]:
            for forbidden in ("value", "count", "decided", "chosen", "list"):
                self.assertNotIn(forbidden, item, "%s carries %s" % (item["id"], forbidden))

    def test_the_twelve_question_carries_both_readings_and_no_name(self):
        item = [i for i in bodies()["undecided"] if i["id"] == "which_twelve_the_throne_chooses"][0]
        self.assertEqual(sorted(r["body"] for r in item["readings"]),
                         ["council_of_the_sixth", "influence_council"])
        self.assertIn("no name", item["not_written"])
        self.assertTrue(item["readings"][0]["question"])

    def test_every_reference_to_an_open_item_points_at_one(self):
        ids = {item["id"] for item in bodies()["undecided"]}
        self.assertIn(bodies()["throne"]["chooses_the_twelve"]["ref"], ids)


class TheDocumentSaysWhatTheFileSays(unittest.TestCase):
    def test_the_doc_exists_with_its_front_matter(self):
        text = doc()
        self.assertIn("id: governance-bodies", text)
        self.assertIn("type: design", text)

    def test_every_body_and_every_open_item_is_named_in_the_doc(self):
        text = doc()
        for item in bodies()["bodies"]:
            self.assertIn(item["name_ar"], text)
        for item in bodies()["undecided"]:
            self.assertIn(item["name_ar"], text)

    def test_the_doc_carries_the_quorum_and_the_vote_tie_it_was_ruled_with(self):
        text = doc()
        for needle in ("٧ من ١٢", "٦ مقابل ٦"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
