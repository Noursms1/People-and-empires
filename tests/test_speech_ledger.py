"""The envelope's shape and the ledger that holds it.

Two claims are held here. The first is the paper's: the envelope is closed, the clauses are
closed, and the only free text is the body, which is not a clause, not binding, and not
read for meaning. The second is that the transcript is a record rather than a log file: it
is append-only at the store (two triggers, not a promise), every row chains to the one
before it, and reading it back generates nothing.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import speech  # noqa: E402

try:
    from tests import speech_fixture as fx
except ImportError:                     # pragma: no cover - depends on how tests are run
    import speech_fixture as fx


class TheEnvelopeIsClosed(unittest.TestCase):
    def setUp(self):
        self.env = fx.layer()

    def bad(self, **changes):
        raw = fx.envelope(self.env, "AAA", "BBB", "offer", [fx.non_aggression()])
        raw.update(changes)
        return speech.validate(raw, self.env.limits)

    def test_a_valid_envelope_passes_gate_one(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "offer", [fx.non_aggression()])
        envelope, refusal = speech.validate(raw, self.env.limits)
        self.assertIsNone(refusal)
        self.assertEqual(envelope["act"], "offer")
        self.assertEqual(len(envelope["terms"]), 1)

    def test_an_absent_field_is_not_an_empty_one(self):
        raw = fx.envelope(self.env, "AAA", "BBB", "offer", [fx.non_aggression()])
        raw.pop("lang")
        envelope, refusal = speech.validate(raw, self.env.limits)
        self.assertIsNone(envelope)
        self.assertEqual((refusal["code"], refusal["gate"]), ("SCHEMA_INVALID", 1))
        self.assertEqual(refusal["field"], "lang")

    def test_an_act_outside_the_closed_list_is_refused(self):
        envelope, refusal = self.bad(act="declare_war")
        self.assertIsNone(envelope)
        self.assertEqual(refusal["code"], "SCHEMA_INVALID")
        self.assertEqual(refusal["field"], "act")

    def test_a_clause_without_evidence_is_refused(self):
        """A clause that cannot be checked is not a clause, it is a sentence."""
        term = fx.non_aggression()
        term.pop("evidence")
        envelope, refusal = self.bad(terms=[term])
        self.assertIsNone(envelope)
        self.assertEqual(refusal["field"], "terms[0].evidence")

    def test_the_body_ceiling_comes_from_the_config_file(self):
        ceiling = int(self.env.limits["body_max_chars"])
        envelope, refusal = self.bad(body="x" * (ceiling + 1))
        self.assertIsNone(envelope)
        self.assertEqual(refusal["field"], "body")
        envelope, refusal = speech.validate(
            fx.envelope(self.env, "AAA", "BBB", "offer", [fx.non_aggression()],
                        body="x" * ceiling), self.env.limits)
        self.assertIsNone(refusal)

    def test_the_reference_and_the_tick_must_agree(self):
        envelope, refusal = self.bad(tick=99)
        self.assertIsNone(envelope)
        self.assertEqual(refusal["field"], "speech_id")

    def test_an_inform_carries_no_clauses_and_an_offer_carries_at_least_one(self):
        envelope, refusal = self.bad(act="inform", terms=[fx.non_aggression()])
        self.assertEqual(refusal["field"], "terms")
        envelope, refusal = self.bad(terms=[])
        self.assertEqual(refusal["field"], "terms")

    def test_free_text_is_never_a_claim(self):
        """A number written in the body is not checked, not binding, and not a claim."""
        raw = fx.envelope(self.env, "AAA", "BBB", "offer", [fx.non_aggression()],
                          body="I promise 400 billion and my whole army")
        verdict = self.env.dip.send(raw, self.env.keys["AAA"])
        self.assertTrue(verdict["ok"], verdict)
        self.assertEqual(verdict["claims"], [])


class TheLedgerIsAppendOnly(unittest.TestCase):
    def setUp(self):
        self.env = fx.layer()
        self.assertTrue(fx.send(self.env, "AAA", "BBB", "offer", [fx.non_aggression()])["ok"])

    def test_an_update_is_refused_by_the_store(self):
        with self.assertRaises(Exception) as caught:
            self.env.store.db.execute("UPDATE speech_ledger SET record = '{}'")
        self.assertIn("append-only", str(caught.exception))

    def test_a_delete_is_refused_by_the_store(self):
        with self.assertRaises(Exception) as caught:
            self.env.store.db.execute("DELETE FROM speech_ledger")
        self.assertIn("append-only", str(caught.exception))

    def test_every_row_chains_to_the_one_before_it(self):
        fx.send(self.env, "BBB", "AAA", "reject", [fx.non_aggression()],
                reply_to=self.env.store.ledger_rows("speech")[0]["speech_id"])
        rows = self.env.store.ledger_rows()
        self.assertGreater(len(rows), 1)
        self.assertTrue(self.env.store.ledger_chain_ok())
        for before, after in zip(rows, rows[1:]):
            self.assertEqual(after["prev_hash"], before["hash"])

    def test_a_row_written_out_of_band_breaks_the_chain(self):
        """An edit is not the only way to corrupt a record: an insert has to chain too."""
        self.env.store.db.execute(
            "INSERT INTO speech_ledger VALUES (?,?,?,?,?,?,?,?,?)",
            ("w1", 999, "speech", "w1:0:999999", 0, "{}", "", "0" * 64, "now"))
        self.assertFalse(self.env.store.ledger_chain_ok())

    def test_reading_the_ledger_back_writes_nothing(self):
        before = self.env.store.ledger_count()
        state = self.env.dip.state()
        again = self.env.dip.state()
        self.assertEqual(self.env.store.ledger_count(), before)
        self.assertEqual(state, again)
        self.assertEqual(len(self.env.dip.transcript()), before)

    def test_a_refusal_is_in_the_record_too(self):
        verdict = fx.send(self.env, "AAA", "BBB", "offer", [fx.money()])
        self.assertEqual(verdict["code"], "UNSUPPORTED_MECHANISM")
        refusals = self.env.store.ledger_rows("refusal")
        self.assertEqual(refusals[-1]["record"]["verdict"]["code"], "UNSUPPORTED_MECHANISM")
        self.assertEqual(refusals[-1]["record"]["attempt"]["from"], "AAA")

    def test_a_refusal_is_never_written_with_a_code_outside_the_closed_set(self):
        for row in self.env.store.ledger_rows("refusal"):
            self.assertIn(row["record"]["verdict"]["code"], speech.REFUSAL_CODES)


if __name__ == "__main__":
    unittest.main()
