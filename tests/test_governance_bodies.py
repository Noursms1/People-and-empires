"""The two bodies, the tie rule, and the one throne.

config/bodies.json states the decided structure and config/values/<version>.json stays the only
read source for a number. So this module holds three things together that can drift apart in
silence: the declaration, the signed payload it points at, and the document the owner reads.

The checks are grouped by what they rest on. `TheSignedSeatTie` rests on a value signed at
config/values/v0.4.1.json line 112. `TheUnsignedTieRule` rests on rulings that are not in any
signed version yet, so it may only assert the declaration's shape and the document's text, never
a runtime behaviour: nothing here imports the engine, and the last check in that group proves no
engine module reads the declaration at all.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BODIES = os.path.join(ROOT, "config", "bodies.json")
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


class TheSignedSeatTie(unittest.TestCase):
    """Rests on the signed order at config/values/v0.4.1.json line 112."""

    def test_the_decided_order_is_the_order_the_payload_already_signs(self):
        tie = body("influence_council")["seat_tie_rule"]
        self.assertEqual(tie["state"], "decided")
        self.assertEqual(tie["order"], resolve(tie["confirms"]))
        self.assertEqual(tie["order"], ["reputation", "population", "tenure"])


class TheUnsignedTieRule(unittest.TestCase):
    """Rests on rulings that no signed version carries yet: shape and text only, never runtime."""

    def test_a_complete_tie_leaves_the_seat_empty(self):
        tie = body("influence_council")["seat_tie_rule"]
        self.assertIn("empty", tie["terminal"])
        self.assertIn("next evaluation cycle", tie["terminal"])

    def test_the_terminal_says_it_is_not_in_the_signed_file(self):
        tie = body("influence_council")["seat_tie_rule"]
        self.assertIn("not", tie["in_a_signed_version"])
        self.assertIn("terms.tie_break", tie["in_a_signed_version"])

    def test_the_reputation_step_never_reads_an_unknown_as_zero(self):
        step = body("influence_council")["seat_tie_rule"]["reputation_step"]
        self.assertTrue(step["reading_source_incomplete"])
        self.assertEqual(step["both_read"], "compare")
        self.assertEqual(step["neither_read"], "skip to population")
        self.assertIn("do not compare an unknown as zero", step["one_read_one_unknown"])
        self.assertIn("record", step["one_read_one_unknown"])

    def test_the_skipped_step_is_recorded_as_part_of_the_rule(self):
        step = body("influence_council")["seat_tie_rule"]["reputation_step"]
        self.assertTrue(step["record_is_part_of_the_rule"])

    def test_the_withdrawn_proposal_is_named_as_withdrawn(self):
        tie = body("influence_council")["seat_tie_rule"]
        self.assertIn("withdrawn", tie["withdrawn"])
        self.assertIn("مسحوب", doc(), "the document has to say the old proposal was withdrawn, not just drop it")

    def test_the_document_carries_the_three_cases_as_a_table(self):
        text = doc()
        for needle in ("مفيش قراءة لأي طرف", "واحد مقروء والتاني غير معروف", "ما اتطبقتش"):
            self.assertIn(needle, text)

    def test_no_engine_module_reads_the_declaration(self):
        """Nothing in the engine reads this file, so no check here can be asserting runtime behaviour."""
        offenders = []
        for name in sorted(os.listdir(os.path.join(ROOT, "engine"))):
            if not name.endswith(".py"):
                continue
            text = open(os.path.join(ROOT, "engine", name), encoding="utf-8").read()
            if "bodies.json" in text:
                offenders.append(name)
        self.assertEqual(offenders, [])


class TheTwoBodies(unittest.TestCase):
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

    def test_the_ranking_is_decisive_and_not_a_proposal_for_the_throne(self):
        ranking = body("influence_council")["ranking"]
        self.assertTrue(ranking["decisive"])
        self.assertTrue(ranking["not_a_proposal_awaiting_the_throne"])


class TheVoteTieIsADifferentThing(unittest.TestCase):
    def test_six_six_fails_the_motion_and_leaves_the_status_quo(self):
        vote = body("influence_council")["vote_tie"]
        self.assertEqual(vote["value"], "motion fails")
        self.assertIn("no war or sanctions authorisation", vote["at_six_six"])
        self.assertIn("status quo", vote["at_six_six"])

    def test_the_throne_enters_by_imposition_and_not_as_a_vote_or_a_membership_rule(self):
        entry = body("influence_council")["throne_entry"]
        self.assertFalse(entry["is_tie_break"])
        self.assertFalse(entry["is_part_of_the_membership_rule"])
        self.assertEqual(sorted(entry["is"]),
                         ["declared and recorded administrative act", "throne imposition"])


class TheCouncilOfTheSixth(unittest.TestCase):
    def test_the_seat_is_the_player_s(self):
        council = body("council_of_the_sixth")
        self.assertEqual(council["seat_holder"], "player")
        self.assertEqual(council["empty_seats"], "stay empty")

    def test_the_gate_is_fixed_and_the_throne_s_choice_does_not_replace_it(self):
        gate = body("council_of_the_sixth")["gate"]
        self.assertEqual(gate["value"], "reaching the sixth world")
        self.assertTrue(gate["is_fixed"])
        self.assertTrue(gate["throne_choice_does_not_replace_it"])

    def test_more_than_twelve_eligible_leaves_the_seats_short_rather_than_invented(self):
        ranking = body("council_of_the_sixth")["ranking"]
        self.assertEqual(ranking["state"], "undefined")
        self.assertIn("player-strength measure", ranking["over_subscription"])
        self.assertIn("stay short", ranking["while_undefined"])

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

    def test_appointing_the_ineligible_creates_no_legitimate_membership(self):
        act = body("council_of_the_sixth")["appointment_of_an_ineligible_player"]
        self.assertFalse(act["creates_legitimate_membership"])
        self.assertEqual(sorted(act["is"]), ["declared administrative act", "throne imposition"])
        self.assertIn("inside the mechanics", act["distinction"])
        self.assertIn("administration", act["distinction"])


class TheThrone(unittest.TestCase):
    def test_it_is_a_human_seat_held_by_the_owner_and_it_fills_nothing(self):
        throne = bodies()["throne"]
        self.assertEqual(throne["seat_holder"], "human")
        self.assertIn("owner", throne["occupant"])
        self.assertEqual(throne["sits_above"], "council_of_the_sixth")
        self.assertFalse(throne["fills_empty_seats"])
        self.assertEqual(throne["decides_over"], "all creatures")

    def test_it_does_not_choose_membership_in_either_council(self):
        membership = bodies()["throne"]["membership"]
        self.assertFalse(membership["chooses_the_twelve"])
        self.assertEqual(membership["chosen_by"], "the rule, in both councils")
        self.assertIn("decision", membership["breaks_ties_in"])
        self.assertIn("never membership", membership["breaks_ties_in"])

    def test_the_earlier_line_that_the_twelve_were_his_is_recorded_as_reversed_with_its_source(self):
        superseded = bodies()["supersedes"]
        self.assertIn("the twelve are his to choose", superseded["line"])
        self.assertIn("reversed", superseded["status"])
        source = superseded["source"]
        self.assertIn("1546039", source["old_line_written_in"])
        self.assertIn("does not choose the twelve", source["reversed_by"])
        self.assertIn("section 4", source["recorded_here_and_in"])

    def test_the_reversal_cites_the_ruling_that_made_it_and_not_the_next_one(self):
        source = bodies()["supersedes"]["source"]
        self.assertIn("20:49", source["reversed_by"])
        self.assertIn("chatevent-01MB44DVC80000000000000000", source["reversed_by"])
        self.assertNotIn("20:56", source["reversed_by"],
                         "the 20:56 ruling was the absences, not the reversal")
        self.assertIn("20:56", source["not_this_one"]["what"])
        self.assertIn("chatevent-01MB44V8NT0000000000000000", source["not_this_one"]["what"])

    def test_every_time_in_the_record_carries_its_date(self):
        source = bodies()["supersedes"]["source"]
        for field in ("old_line_written_in", "reversed_by", "not_this_one"):
            value = source[field] if field != "not_this_one" else source[field]["what"]
            self.assertIn("30 December 2026", value, field)
            self.assertIn("EET", value, field)

    def test_there_is_one_throne_and_no_deputy(self):
        one = bodies()["throne"]["one_seat"]
        self.assertEqual(one["count"], 1)
        self.assertTrue(one["is_the_seventh_worlds_throne"])
        self.assertTrue(one["no_deputy_fills_the_seat_in_his_absence"])
        self.assertTrue(one["no_separate_throne_for_the_world_and_one_for_the_designer"])

    def test_the_difference_is_the_kind_of_act(self):
        kind = bodies()["throne"]["one_seat"]["the_difference_is_the_kind_of_act"]
        self.assertIn("written trigger", kind["inside_the_mechanics"])
        self.assertIn("administration", kind["outside_it"])

    def test_its_intervention_is_recorded_and_a_tie_is_presented_to_it(self):
        throne = bodies()["throne"]
        self.assertTrue(throne["a_tie_is_presented_to_the_throne"])
        self.assertIn("recorded", throne["intervention"])


class StrengthIsUndefinedAndSaysSo(unittest.TestCase):
    def test_no_formula_is_written_for_player_strength(self):
        strength = bodies()["player_strength"]
        self.assertEqual(strength["state"], "undefined")
        self.assertFalse(strength["formula_is_written"])
        self.assertNotIn("formula", strength, "a formula key is the invention the ruling forbids")


class TheThresholdAndTheAbsence(unittest.TestCase):
    """The binding condition is affirmative votes, and the strength gap is an absence, not a question."""

    def test_nothing_is_left_open(self):
        self.assertEqual(bodies()["undecided"], [])

    def test_the_threshold_is_affirmative_votes_and_never_valid_votes(self):
        threshold = body("influence_council")["decision_rule"]["threshold"]
        self.assertEqual(threshold["is"], "affirmative votes")
        self.assertEqual(threshold["not"], "valid votes")
        self.assertNotIn("valid", threshold["is"])
        self.assertEqual((threshold["value"], threshold["of"]), (7, 12))

    def test_empty_seats_do_not_lower_the_threshold(self):
        rule = body("influence_council")["decision_rule"]
        self.assertTrue(rule["threshold"]["empty_seats_do_not_lower_it"])
        self.assertTrue(rule["threshold"]["fixed"])
        self.assertIn("seats are empty", rule["binds_when"])

    def test_fewer_than_seven_affirmative_votes_authorise_nothing(self):
        rule = body("influence_council")["decision_rule"]
        self.assertIn("fewer than seven affirmative votes", rule["below"])
        self.assertIn("no war or sanctions authorisation", rule["below"])
        self.assertIn("four yes against three no", rule["why_not_a_share_of_votes_cast"])

    def test_the_four_non_yes_states_are_recorded_under_their_own_names(self):
        states = body("influence_council")["decision_rule"]["non_yes_states"]
        for name in ("opposing", "abstaining", "absent", "empty_seat"):
            self.assertIn(name, states, name)
        self.assertFalse(states["collapsed_into_one_state"])
        values = [states[n] for n in ("opposing", "abstaining", "absent", "empty_seat")]
        self.assertEqual(len(set(values)), 4, "two non-yes states are recorded as the same thing")

    def test_binding_and_convening_are_kept_apart_with_their_own_subjects(self):
        apart = body("influence_council")["decision_rule"]["not_inherited_from"]
        self.assertTrue(apart["same_number_different_subject"])
        self.assertIn("convening", apart["their_condition"])
        self.assertIn("bindingness", apart["our_condition"])
        self.assertEqual(apart["body"], "council_of_the_sixth")
        sixth = body("council_of_the_sixth")["quorum"]
        self.assertEqual((sixth["value"], sixth["of"]), (7, 12))
        self.assertIn("binding decision", sixth["below"])

    def test_six_six_still_fails(self):
        self.assertIn("fails", body("influence_council")["decision_rule"]["vote_tie_at_six_six"])
        self.assertEqual(body("influence_council")["vote_tie"]["value"], "motion fails")

    def test_the_strength_absence_is_not_an_open_question_and_names_what_it_blocks(self):
        strength = bodies()["player_strength"]
        self.assertNotIn("player_strength", [i["id"] for i in bodies()["undecided"]])
        self.assertIn("exceed twelve", strength["blocks"])
        self.assertIn("a decision pending", strength["is_not"])
        self.assertIn("الغياب ده هو اللي بيوقف الترتيب", doc())

    def test_the_strength_absence_stops_the_ranking_and_nothing_else(self):
        boundary = bodies()["player_strength"]["blocking_boundary"]
        self.assertIn("exceed twelve", boundary["only_when"])
        self.assertIn("no ranking is required at all", boundary["when_the_eligible_are_twelve_or_fewer"])
        self.assertIn("seven", boundary["when_the_eligible_are_twelve_or_fewer"])
        self.assertIn("the sixth-world gate", boundary["does_not_block"])
        self.assertEqual(body("council_of_the_sixth")["quorum"]["value"], 7)

    def test_all_three_closures_are_recorded_with_their_new_rule(self):
        closed = {item["id"]: item for item in bodies()["closed"]}
        self.assertEqual(sorted(closed), ["influence_council_convening_quorum", "one_throne_or_two",
                                          "which_twelve_the_throne_chooses"])
        self.assertIn("does not choose", closed["which_twelve_the_throne_chooses"]["closed_by"])
        self.assertIn("one throne", closed["one_throne_or_two"]["closed_by"])
        self.assertIn("seven affirmative votes", closed["influence_council_convening_quorum"]["closed_by"])
        self.assertIn("superseded", closed["influence_council_convening_quorum"]["interim_statement_superseded"])

    def test_the_document_says_what_closed_and_carries_the_threshold_in_his_terms(self):
        text = doc()
        for needle in ("العرش مايختارش الـ١٢", "عرش واحد", "اتقفل", "٧ أصوات مؤيدة", "مفيش بند مفتوح"):
            self.assertIn(needle, text)
        self.assertIn("مش «أصوات صحيحة»", text)


class TheDocumentSaysWhatTheFileSays(unittest.TestCase):
    def test_the_doc_exists_with_its_front_matter(self):
        text = doc()
        self.assertIn("id: governance-bodies", text)
        self.assertIn("type: design", text)

    def test_every_body_is_named_in_the_doc(self):
        text = doc()
        for item in bodies()["bodies"]:
            self.assertIn(item["name_ar"], text)

    def test_the_doc_carries_the_quorum_and_the_vote_tie_it_was_ruled_with(self):
        text = doc()
        for needle in ("٧ من ١٢", "٦ مقابل ٦"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
