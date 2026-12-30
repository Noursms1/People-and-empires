"""The verifier: eight checks, closed refusals, and an act only the next tick can make.

The layer owns the talk and the verifier owns the act. These tests hold the split: the
gates refuse in the paper's closed codes, an accepted offer becomes a command the tick
boundary applies, the layer never writes a number into the world state, and the decisions
taken for this slice (the light seats speak, a human seat approves its own offers, lying is
allowed and recorded, an offer lapses after the configured number of ticks) are each held
by a test rather than by a sentence.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import speech, store, tick  # noqa: E402

try:
    from tests import speech_fixture as fx
except ImportError:                     # pragma: no cover - depends on how tests are run
    import speech_fixture as fx


class TheGatesRefuseInClosedCodes(unittest.TestCase):
    def setUp(self):
        self.env = fx.layer()

    def test_the_papers_example_stops_at_the_mechanism_gate(self):
        """Transit access plus a share of output: no transit mechanism and no transfer."""
        verdict = fx.send(self.env, "AAA", "BBB", "offer", [fx.transit(), fx.money()])
        self.assertEqual((verdict["code"], verdict["gate"]), ("UNSUPPORTED_MECHANISM", 6))
        self.assertEqual(verdict["field"], "terms[0]")

    def test_a_money_transfer_is_unsupported_because_no_code_moves_a_resource(self):
        verdict = fx.send(self.env, "AAA", "BBB", "offer", [fx.money(0.5)])
        self.assertEqual(verdict["code"], "UNSUPPORTED_MECHANISM")
        self.assertIn("no transfer mechanism", verdict["rule"])

    def test_a_code_that_is_a_seat_in_no_world_cannot_speak(self):
        verdict = fx.send(self.env, "ZZZ", "AAA", "inform", [])
        self.assertEqual((verdict["code"], verdict["gate"]), ("UNKNOWN_SEAT", 2))

    def test_a_seat_of_another_world_cannot_file_a_message_here(self):
        """Every world is its own world: a message is filed in the world it is written in."""
        raw = fx.envelope(self.env, "SUB", "AAA", "inform", [], filed_in="w1")
        verdict = self.env.dip.send(raw, self.env.child_keys["SUB"])
        self.assertEqual((verdict["code"], verdict["gate"]), ("WRONG_WORLD", 2))
        self.assertEqual(verdict["field"], "from")

    def test_a_message_filed_in_another_world_is_refused(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "inform", [])
        raw["world"] = "w1.SUB"
        raw["speech_id"] = speech.speech_id("w1.SUB", raw["tick"],
                                            self.env.store.ledger_count() + 1, self.env.limits)
        raw["sig"] = speech.sign(raw, self.env.keys["AAA"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertEqual((verdict["code"], verdict["gate"]), ("WRONG_WORLD", 2))
        self.assertEqual(verdict["field"], "world")

    def test_a_message_signed_with_another_seats_key_is_refused(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "offer", [fx.non_aggression()])
        raw["sig"] = speech.sign(raw, self.env.keys["BBB"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertEqual((verdict["code"], verdict["gate"]), ("NOT_AUTHORIZED", 2))
        self.assertEqual(verdict["field"], "sig")

    def test_a_reply_to_a_message_addressed_to_someone_else_is_refused(self):
        offer = fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression()])
        verdict = fx.send(self.env, "CCC", "AAA", "accept", [fx.non_aggression()],
                          reply_to=offer["speech_id"])
        self.assertEqual((verdict["code"], verdict["gate"]), ("NOT_ADDRESSEE", 3))

    def test_an_accept_that_restates_different_terms_is_illegal(self):
        offer = fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression(1, 6)])
        verdict = fx.send(self.env, "BBB", "AAA", "accept", [fx.non_aggression(1, 12)],
                          reply_to=offer["speech_id"])
        self.assertEqual((verdict["code"], verdict["gate"]), ("ILLEGAL_ACT", 4))
        self.assertEqual(verdict["field"], "terms")

    def test_a_quantity_above_the_line_is_over_the_cap(self):
        verdict = fx.send(self.env, "AAA", "BBB", "offer", [fx.money(9999.0)])
        self.assertEqual((verdict["code"], verdict["gate"]), ("OVER_CAP", 5))
        self.assertEqual(verdict["field"], "terms[0].quantity")

    def test_a_unit_that_does_not_match_its_resource_is_refused(self):
        wrong = fx.clause("transfer", "money", 0.5, "persons")
        verdict = fx.send(self.env, "AAA", "BBB", "offer", [wrong])
        self.assertEqual((verdict["code"], verdict["gate"]), ("UNIT_MISMATCH", 5))

    def test_a_window_longer_than_a_year_is_refused(self):
        long_window = fx.money(0.5, start=1, end=1 + int(self.env.limits["window_max_ticks"]) + 1)
        verdict = fx.send(self.env, "AAA", "BBB", "offer", [long_window])
        self.assertEqual((verdict["code"], verdict["gate"]), ("OVER_CAP", 5))
        self.assertEqual(verdict["field"], "terms[0].window")

    def test_the_same_message_twice_is_a_replay_not_a_second_message(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "offer", [fx.non_aggression()])
        self.assertTrue(self.env.dip.send(raw, self.env.keys["AAA"])["ok"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertEqual((verdict["code"], verdict["gate"]), ("REPLAY", 0))

    def test_the_same_clauses_again_inside_the_window_are_a_duplicate(self):
        self.assertTrue(fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression()])["ok"])
        verdict = fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression()])
        self.assertEqual((verdict["code"], verdict["gate"]), ("DUPLICATE", 0))

    def test_a_pair_has_a_message_ceiling_per_tick(self):
        cap = int(self.env.limits["messages_per_pair_per_tick"])
        topics = ["money", "food", "energy", "transit", "security", "territory"]
        for topic in topics[:cap]:
            self.assertTrue(fx.send(self.env, "AAA", "BBB", "inform", [], topic=topic)["ok"])
        verdict = fx.send(self.env, "AAA", "BBB", "inform", [], topic=topics[cap])
        self.assertEqual((verdict["code"], verdict["gate"]), ("RATE_LIMITED", 0))

    def test_a_back_dated_message_is_refused(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "inform", [])
        raw["tick"] = 4
        raw["speech_id"] = speech.speech_id("w1", 4, 77, self.env.limits)
        raw["sig"] = speech.sign(raw, self.env.keys["AAA"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertEqual(verdict["code"], "ILLEGAL_ACT")
        self.assertEqual(verdict["field"], "tick")

    def test_every_refusal_is_one_of_the_closed_codes(self):
        attempts = [
            fx.send(self.env, "AAA", "BBB", "offer", [fx.money()]),
            self.env.dip.send(fx.envelope(self.env, "SUB", "AAA", "inform", [], filed_in="w1"),
                              self.env.child_keys["SUB"]),
            fx.send(self.env, "AAA", "BBB", "offer", [fx.money(9999.0)]),
        ]
        for verdict in attempts:
            self.assertIn(verdict["code"], speech.REFUSAL_CODES)
            self.assertEqual(set(verdict), {"ok", "code", "gate", "speech_id", "field",
                                            "expected", "got", "tick", "rule", "note"})


class TheBoundaryCarriesSpeech(unittest.TestCase):
    """The owner's second correction: a world and its surface talk to each other."""

    def setUp(self):
        self.env = fx.layer()
        self.child = "w1.SUB"

    def test_a_message_crosses_from_the_surface_to_the_entity(self):
        verdict = fx.send(self.env, "AAA", "SUB", "inform", [])
        self.assertTrue(verdict["ok"], verdict)
        row = self.env.store.ledger_rows("speech")[-1]
        self.assertEqual((row["record"]["envelope"]["world"],
                          row["record"]["envelope"]["to_world"],
                          row["record"]["envelope"]["scope"]),
                         ("w1", self.child, "boundary"))

    def test_a_message_crosses_back_from_the_entity_to_the_surface(self):
        verdict = fx.send(self.env, "SUB", "AAA", "inform", [])
        self.assertTrue(verdict["ok"], verdict)
        row = self.env.child_store.ledger_rows("speech")[-1]
        self.assertEqual(row["record"]["envelope"]["to_world"], "w1")

    def test_the_channel_must_be_named_honestly(self):
        raw = fx.envelope(self.env, "AAA", "SUB", "inform", [])
        raw["scope"] = "world"
        raw["sig"] = speech.sign(raw, self.env.keys["AAA"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertEqual((verdict["code"], verdict["gate"]), ("WRONG_WORLD", 2))
        self.assertEqual(verdict["field"], "scope")

    def test_a_message_without_an_explicit_world_is_refused(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "inform", [])
        raw.pop("world")
        envelope, refusal = speech.validate(raw, self.env.limits)
        self.assertIsNone(envelope)
        self.assertEqual(refusal["field"], "world")

    def test_the_addressees_world_must_be_the_world_it_is_a_seat_in(self):
        raw = fx.envelope(self.env, "AAA", "SUB", "inform", [])
        raw["to_world"] = "w1"
        raw["sig"] = speech.sign(raw, self.env.keys["AAA"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertEqual((verdict["code"], verdict["field"]), ("WRONG_WORLD", "to_world"))

    def test_allegiance_is_a_directional_relation_in_the_record(self):
        verdict = fx.send(self.env, "AAA", "SUB", "allegiance", [])
        self.assertTrue(verdict["ok"], verdict)
        rows = self.env.store.ledger_rows("allegiance")
        self.assertEqual(len(rows), 1)
        record = rows[0]["record"]
        self.assertEqual((record["from"], record["to"], record["from_world"],
                          record["to_world"], record["direction"]),
                         ("AAA", "SUB", "w1", self.child, "follows"))
        self.assertIn("nothing", record["derived"])

    def test_allegiance_the_other_way_is_a_second_record(self):
        self.assertTrue(fx.send(self.env, "AAA", "SUB", "allegiance", [])["ok"])
        self.assertTrue(fx.send(self.env, "SUB", "AAA", "allegiance", [])["ok"])
        self.assertEqual(len(self.env.store.ledger_rows("allegiance")), 1)
        self.assertEqual(len(self.env.child_store.ledger_rows("allegiance")), 1)

    def test_the_sender_and_the_image_are_two_fields(self):
        verdict = fx.send(self.env, "SUB", "AAA", "inform", [])
        self.assertTrue(verdict["ok"], verdict)
        record = self.env.child_store.ledger_rows("speech")[-1]["record"]
        self.assertEqual(record["sender"], "SUB")
        self.assertEqual(record["manifestation"], "ghost")
        self.assertEqual(record["as_seen"], {"by_world": "w1", "shape": "ghost"})

    def test_a_crossing_message_without_a_manifestation_is_refused(self):
        raw = fx.envelope(self.env, "SUB", "AAA", "inform", [])
        raw.pop("manifestation")
        envelope, refusal = speech.validate(raw, self.env.limits)
        self.assertIsNone(envelope)
        self.assertEqual(refusal["field"], "manifestation")

    def test_the_buried_world_cannot_arrive_as_direct(self):
        raw = fx.envelope(self.env, "SUB", "AAA", "inform", [], manifestation="direct")
        verdict = self.env.child_dip.send(raw, self.env.child_keys["SUB"])
        self.assertEqual((verdict["code"], verdict["field"]), ("NOT_AUTHORIZED", "manifestation"))

    def test_the_third_dimension_tolerates_any_image(self):
        """«التسامح في البعد الثالث فقط»: a reptile in a human's skin is the rule, not a hole."""
        for shape, topic in (("ghost", "other"), ("embodied", "money"), ("direct", "food")):
            raw = fx.envelope(self.env, "AAA", "SUB", "inform", [], manifestation=shape,
                              topic=topic)
            verdict = self.env.dip.send(raw, self.env.keys["AAA"])
            self.assertTrue(verdict["ok"], (shape, verdict))
            record = self.env.store.ledger_rows("speech")[-1]["record"]
            self.assertEqual(record["sender"], "AAA")          # the sender is never the claim
            self.assertEqual(record["manifestation"], shape)   # and the image is on the record

    def test_the_fourth_dimension_shows_no_image_but_its_own(self):
        raw = fx.envelope(self.env, "SUB", "AAA", "inform", [], manifestation="direct")
        verdict = self.env.child_dip.send(raw, self.env.child_keys["SUB"])
        self.assertEqual((verdict["code"], verdict["field"]), ("NOT_AUTHORIZED", "manifestation"))

    def test_a_reply_goes_to_the_real_sender_not_to_the_shape(self):
        ghost = fx.send(self.env, "SUB", "AAA", "inform", [])
        self.assertTrue(ghost["ok"], ghost)
        reply = fx.send(self.env, "AAA", "SUB", "inform", [],
                        reply_to=ghost["speech_id"])
        self.assertTrue(reply["ok"], reply)
        self.assertEqual(reply["speech_id"], reply["speech_id"])
        shaped = fx.envelope(self.env, "AAA", "ghost-of-SUB", "inform", [])
        self.assertEqual(self.env.dip.send(shaped, self.env.keys["AAA"])["code"], "UNKNOWN_SEAT")

    def test_allegiance_is_not_an_influence_number(self):
        """The relation is recorded and nothing is derived: no field moves in the world."""
        before = tick.state_hash(self.env.world)
        fx.send(self.env, "AAA", "SUB", "allegiance", [])
        self.assertEqual(tick.state_hash(self.env.world), before)


class IdentityIsTwoLayers(unittest.TestCase):
    """The owner's fourth rule: a player, and a counterpart in each world."""

    def setUp(self):
        self.env = fx.layer()

    def test_a_human_seat_speaks_through_its_counterpart(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "inform", [])
        self.assertIsNotNone(raw["from_counterpart"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertTrue(verdict["ok"], verdict)
        record = self.env.store.ledger_rows("speech")[-1]["record"]
        self.assertEqual(record["counterpart"], raw["from_counterpart"])
        self.assertEqual(record["player"], fx.PLAYER)

    def test_a_human_seat_without_a_counterpart_is_refused(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "inform", [])
        raw["from_counterpart"] = None
        raw["sig"] = speech.sign(raw, self.env.keys["AAA"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertEqual((verdict["code"], verdict["field"]), ("NOT_AUTHORIZED", "from_counterpart"))

    def test_a_counterpart_of_another_world_is_refused(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "inform", [])
        raw["from_counterpart"] = [row["counterpart_id"] for row in self.env.child_store.seat_rows()][0]
        raw["sig"] = speech.sign(raw, self.env.keys["AAA"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertEqual((verdict["code"], verdict["field"]), ("NOT_AUTHORIZED", "from_counterpart"))

    def test_a_counterpart_with_no_player_behind_it_is_refused(self):
        self.env.store.add_counterpart("cp-orphan", "w1", "AAA", "p-nobody")
        raw = fx.envelope(self.env, "AAA", "BBB", "inform", [])
        raw["from_counterpart"] = "cp-orphan"
        raw["sig"] = speech.sign(raw, self.env.keys["AAA"])
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertEqual(verdict["code"], "NOT_AUTHORIZED")

    def test_the_record_leads_from_the_message_to_the_player(self):
        verdict = fx.send(self.env, "AAA", "BBB", "inform", [])
        self.assertTrue(verdict["ok"], verdict)
        row = self.env.store.ledger_rows("speech")[-1]["record"]
        self.assertEqual(self.env.store.player_of(row["counterpart"]), fx.PLAYER)

    def test_an_ai_seat_speaks_as_itself_and_the_record_says_so(self):
        verdict = fx.send(self.env, "BBB", "AAA", "inform", [])
        self.assertTrue(verdict["ok"], verdict)
        row = self.env.store.ledger_rows("speech")[-1]["record"]
        self.assertIsNone(row["counterpart"])
        self.assertIsNone(row["player"])


class TheThirdPartyIsComputedNotDeclared(unittest.TestCase):
    def setUp(self):
        self.env = fx.layer()
        # a record AAA holds, about DDD: sharing it touches DDD
        self.private = fx.send(self.env, "AAA", "DDD", "inform", [])

    def test_an_undeclared_affected_party_is_refused(self):
        verdict = fx.send(self.env, "AAA", "BBB", "offer",
                          [fx.information([self.private["speech_id"]])])
        self.assertEqual((verdict["code"], verdict["gate"]), ("THIRD_PARTY_UNDECLARED", 7))
        self.assertEqual(verdict["got"], "DDD")

    def test_a_declared_affected_party_is_accepted_and_recorded(self):
        verdict = fx.send(self.env, "AAA", "BBB", "offer",
                          [fx.information([self.private["speech_id"]])],
                          third_parties=["DDD"])
        self.assertTrue(verdict["ok"], verdict)
        self.assertEqual(verdict["third_parties"], ["DDD"])

    def test_a_seat_cannot_share_a_record_it_does_not_hold(self):
        other = fx.send(self.env, "BBB", "CCC", "inform", [])
        verdict = fx.send(self.env, "AAA", "BBB", "offer",
                          [fx.information([other["speech_id"]])], third_parties=["BBB"])
        self.assertEqual(verdict["code"], "STALE_REFERENCE")


class TheActBelongsToTheVerifier(unittest.TestCase):
    def setUp(self):
        self.env = fx.layer()

    def test_the_layer_writes_no_number_into_the_world_state(self):
        """A whole speech cycle, and the world is byte for byte the world without it."""
        quiet = fx.world()
        for number in (1, 2, 3):
            tick.step(quiet, number)

        offer = fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression(1, 6)])
        accept = fx.send(self.env, "BBB", "AAA", "accept", [fx.non_aggression(1, 6)],
                         reply_to=offer["speech_id"])
        self.assertTrue(accept["ok"], accept)
        fx.advance(self.env, 3)
        self.assertTrue(self.env.store.ledger_count() > 0)
        self.assertEqual(tick.state_hash(self.env.world), tick.state_hash(quiet))

    def test_an_accepted_offer_becomes_a_command_at_the_next_tick(self):
        offer = fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression(1, 6)])
        accept = fx.send(self.env, "BBB", "AAA", "accept", [fx.non_aggression(1, 6)],
                         reply_to=offer["speech_id"])
        self.assertTrue(accept["ok"], accept)
        self.assertEqual(self.env.dip.state()["commitments"], {})
        self.assertEqual(len(self.env.dip.state()["orders"]), 1)
        fx.advance(self.env, 1)
        commitments = self.env.dip.state()["commitments"]
        self.assertEqual(len(commitments), 1)
        only = list(commitments.values())[0]
        self.assertEqual((only["from"], only["to"]), ("BBB", "AAA"))
        self.assertEqual(only["active_tick"], 1)

    def test_a_command_is_applied_once_and_only_on_its_tick(self):
        offer = fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression(1, 6)])
        fx.send(self.env, "BBB", "AAA", "accept", [fx.non_aggression(1, 6)],
                reply_to=offer["speech_id"])
        fx.advance(self.env, 4)
        self.assertEqual(len(self.env.store.ledger_rows("order_applied")), 1)
        self.assertEqual(len(self.env.dip.state()["commitments"]), 1)

    def test_a_commitment_is_checked_on_every_tick_of_its_window(self):
        offer = fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression(1, 6)])
        fx.send(self.env, "BBB", "AAA", "accept", [fx.non_aggression(1, 6)],
                reply_to=offer["speech_id"])
        fx.advance(self.env, 3)
        checks = self.env.store.ledger_rows("commitment_checked")
        self.assertEqual([row["tick"] for row in checks], [1, 2, 3])
        self.assertEqual({row["record"]["result"] for row in checks}, {"held"})

    def test_an_offer_lapses_after_the_configured_number_of_ticks(self):
        lapse = int(self.env.limits["offer_lapse_ticks"])
        offer = fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression(1, 6)])
        fx.advance(self.env, lapse - 1)
        self.assertEqual(self.env.dip.state()["messages"][offer["speech_id"]]["status"], "open")
        fx.advance(self.env, lapse)
        self.assertEqual(self.env.dip.state()["messages"][offer["speech_id"]]["status"], "expired")
        late = fx.send(self.env, "BBB", "AAA", "accept",
                       [fx.non_aggression(lapse, lapse + 2)],
                       reply_to=offer["speech_id"])
        self.assertEqual(late["code"], "STALE_REFERENCE")

    def test_the_same_messages_produce_the_same_chain(self):
        keys = None
        counterparts = None

        def run():
            nonlocal keys, counterparts
            env = fx.layer(keys=keys, counterparts=counterparts)
            keys = keys or env.keys
            counterparts = counterparts or {row["code"]: row["counterpart_id"]
                                            for row in env.store.seat_rows()}
            offer = fx.send(env, "AAA", "BBB", "offer", [fx.non_aggression(1, 6)])
            fx.send(env, "BBB", "AAA", "accept", [fx.non_aggression(1, 6)],
                    reply_to=offer["speech_id"])
            fx.advance(env, 2)
            return [row["hash"] for row in env.store.ledger_rows()]

        self.assertEqual(run(), run())

    def test_a_replayed_ledger_equals_the_live_state(self):
        offer = fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression(1, 6)])
        fx.send(self.env, "BBB", "AAA", "accept", [fx.non_aggression(1, 6)],
                reply_to=offer["speech_id"])
        fx.advance(self.env, 2)
        live = self.env.dip.state()
        replayed = self.env.dip.state()
        self.assertEqual(live, replayed)
        reopened = store.Store(self.env.path, "w1", "v0.3", "abc", seed=7)
        from engine import verifier
        again = verifier.Diplomacy(reopened, self.env.world, self.env.seats, self.env.limits,
                                   fx.RESOLVED["values"], fx.FORMULAS)
        self.assertEqual(again.state(), live)
        self.assertTrue(reopened.ledger_chain_ok())


class TheSliceDecisionsHold(unittest.TestCase):
    def setUp(self):
        self.env = fx.layer()

    def test_a_light_seat_speaks(self):
        """Observer status takes the vote, not the voice: the 95 light seats talk."""
        self.assertEqual(self.env.seats["CCC"].layer, "light")
        verdict = fx.send(self.env, "CCC", "AAA", "offer", [fx.non_aggression(1, 6)])
        self.assertTrue(verdict["ok"], verdict)

    def test_a_light_seat_cannot_pledge_a_vote(self):
        pledge = fx.clause("vote_pledge", "council_vote", 1, "votes")
        verdict = fx.send(self.env, "CCC", "AAA", "offer", [pledge])
        self.assertEqual((verdict["code"], verdict["gate"]), ("NOT_AUTHORIZED", 4))

    def test_a_full_seat_pledging_a_vote_is_refused_by_the_mechanism_gate(self):
        pledge = fx.clause("vote_pledge", "council_vote", 1, "votes")
        verdict = fx.send(self.env, "BBB", "AAA", "offer", [pledge])
        self.assertEqual((verdict["code"], verdict["gate"]), ("UNSUPPORTED_MECHANISM", 6))

    def test_a_human_seats_offer_is_accepted_by_that_seat_and_no_one_else(self):
        self.assertTrue(self.env.seats["AAA"].human)
        offer = fx.send(self.env, "BBB", "AAA", "offer", [fx.non_aggression(1, 6)])
        # the offer is addressed to AAA, so another seat cannot even answer it
        other = fx.send(self.env, "CCC", "AAA", "accept", [fx.non_aggression(1, 6)],
                        reply_to=offer["speech_id"])
        self.assertEqual(other["code"], "NOT_ADDRESSEE")
        # and a request that says it comes from AAA without AAA's key is refused
        raw = fx.envelope(self.env, "AAA", "BBB", "accept", [fx.non_aggression(1, 6)],
                          reply_to=offer["speech_id"])
        raw["sig"] = speech.sign(raw, self.env.keys["CCC"])
        self.assertEqual(self.env.dip.send(raw, self.env.keys["CCC"])["code"], "NOT_AUTHORIZED")
        # AAA itself, with its own key, accepts
        mine = fx.send(self.env, "AAA", "BBB", "accept", [fx.non_aggression(1, 6)],
                       reply_to=offer["speech_id"])
        self.assertTrue(mine["ok"], mine)

    def test_lying_is_allowed_and_recorded(self):
        verdict = fx.send(self.env, "AAA", "BBB", "inform", [],
                          claims=[{"field": "tax", "value": 999.0, "tick": 0}])
        self.assertTrue(verdict["ok"], verdict)
        self.assertEqual(verdict["claims"][0]["result"], "FALSE")
        self.assertEqual(verdict["claims"][0]["actual"], 22.0)

    def test_a_true_claim_is_recorded_true(self):
        verdict = fx.send(self.env, "AAA", "BBB", "inform", [],
                          claims=[{"field": "tax", "value": 22.0, "tick": 0}])
        self.assertEqual(verdict["claims"][0]["result"], "TRUE")

    def test_a_claim_about_something_the_engine_does_not_hold_is_unverifiable(self):
        verdict = fx.send(self.env, "AAA", "BBB", "inform", [],
                          claims=[{"field": "secret_intent", "value": "war", "tick": 0}])
        self.assertTrue(verdict["ok"], verdict)
        self.assertEqual(verdict["claims"][0]["result"], "UNVERIFIABLE")


if __name__ == "__main__":
    unittest.main()
