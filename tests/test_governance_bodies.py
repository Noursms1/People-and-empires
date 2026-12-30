"""The two bodies, and the two questions the ruling left with the owner.

config/bodies.json states the decided structure and config/values/<version>.json stays the only
read source for a number. So this module holds three things together that can drift apart in
silence: the declaration, the signed payload it points at, and the document the owner reads.
It also refuses a value on either open item: an open question that quietly acquires a value is
a decision nobody made.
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


def values():
    return json.load(open(VALUES, encoding="utf-8"))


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

    def test_a_vote_tie_is_not_the_seat_tie(self):
        council = body("influence_council")
        self.assertEqual(council["vote_tie"]["value"], "motion fails")
        self.assertEqual(council["seat_tie_rule"]["state"], "undecided")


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
        self.assertTrue(seats["before_code_reads_it"])


class TheThrone(unittest.TestCase):
    def test_it_sits_above_the_sixth_council_and_fills_nothing(self):
        throne = bodies()["throne"]
        self.assertEqual(throne["sits_above"], "council_of_the_sixth")
        self.assertEqual(throne["trigger"], "tie and deadlock")
        self.assertFalse(throne["fills_empty_seats"])

    def test_entering_the_influence_council_is_not_a_tie_break(self):
        entry = bodies()["throne"]["entry_into_influence_council"]
        self.assertFalse(entry["is_tie_break"])
        self.assertEqual(sorted(entry["is"]), ["declared and recorded administrative act", "throne imposition"])


class StrengthIsUndefinedAndSaysSo(unittest.TestCase):
    def test_no_formula_is_written_for_player_strength(self):
        strength = bodies()["player_strength"]
        self.assertEqual(strength["state"], "undefined")
        self.assertFalse(strength["formula_is_written"])
        self.assertEqual(body("council_of_the_sixth")["ranking"]["state"], "undefined")
        self.assertNotIn("formula", strength, "a formula key is the invention the ruling forbids")


class OpenQuestionsCarryNoValue(unittest.TestCase):
    def test_both_open_items_are_open_and_neither_has_a_value(self):
        open_items = bodies()["undecided"]
        self.assertEqual(sorted(item["id"] for item in open_items),
                         ["influence_council_seat_tie", "throne_quorum"])
        for item in open_items:
            for forbidden in ("value", "count", "decided", "chosen"):
                self.assertNotIn(forbidden, item, "%s carries %s" % (item["id"], forbidden))

    def test_every_undecided_reference_points_at_an_open_item(self):
        ids = {item["id"] for item in bodies()["undecided"]}
        refs = [body("influence_council")["seat_tie_rule"]["ref"],
                body("council_of_the_sixth")["quorum"]["ref"],
                bodies()["throne"]["quorum"]["ref"]]
        for ref in refs:
            self.assertIn(ref, ids)

    def test_the_signed_tie_break_conflict_is_recorded_and_not_resolved(self):
        item = [i for i in bodies()["undecided"] if i["id"] == "influence_council_seat_tie"][0]
        conflict = item["conflicts_with"]
        self.assertEqual(resolve(conflict["path"]), conflict["signed_value"])
        self.assertIn("untouched", conflict["handling"])


class TheDocumentSaysWhatTheFileSays(unittest.TestCase):
    def test_the_doc_exists_with_its_front_matter(self):
        text = open(DOC, encoding="utf-8").read()
        self.assertIn("id: governance-bodies", text)
        self.assertIn("type: design", text)

    def test_every_body_and_every_open_item_is_named_in_the_doc(self):
        text = open(DOC, encoding="utf-8").read()
        for item in bodies()["bodies"]:
            self.assertIn(item["name_ar"], text)
        for item in bodies()["undecided"]:
            self.assertIn(item["name_ar"], text)


if __name__ == "__main__":
    unittest.main()
