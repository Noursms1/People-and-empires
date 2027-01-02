"""The newsletter contract: one issue, and nothing in it without a source.

The fixture is a fixed snapshot: the dummy world at six ticks, rebuilt from
`world/dummy-world.json` on commit `a046954`, with its digest pinned here. A
change to the engine that moves that snapshot moves the digest, and this test is
what says so instead of a reader noticing months later.

The rest of the file holds the contract's refusals: a number without a source, a
claim without a number, a numeral in a sentence that no number carries, a source
the register does not know, and a dummy world trying to publish.
"""
import copy
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import importer, newsletter, tick  # noqa: E402

BASE_COMMIT = "a046954a1c16d8905a078fec612762e022af3d07"
TICKS = 6
SNAPSHOT_DIGEST = "c686f42d391877ebd6421744cfb5c9130b78b7682ac44afe4b2faad7e033170d"
ISSUE_DIGEST = "7c5fface5f3b76f26d9d3ade3da09817b8358096ccbf7094187a6af717a51419"

CONTRACT = newsletter.load_json(os.path.join(ROOT, "data", "pipeline", "newsletter-contract.json"))
REGISTER = newsletter.load_json(os.path.join(ROOT, "data", "pipeline", "source-register.json"))
SPEC = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))


def record():
    with open(os.path.join(ROOT, "world", "dummy-world.json"), encoding="utf-8") as handle:
        return json.load(handle)


def build(body=None, register=None, ticks=TICKS):
    from engine import formulas, values
    body = body if body is not None else record()
    coefficients = formulas.coefficients(values.resolve()["values"])
    world = tick.build_world(body, {c["code"] for c in body["countries"]}, coefficients)
    for step_no in range(1, ticks + 1):
        tick.step(world, step_no)
    return newsletter.build_issue(
        record=body, world=world, tick_no=ticks, contract=CONTRACT,
        register=register or REGISTER, spec=SPEC, engine_commit=BASE_COMMIT,
        snapshot_file="world/dummy-world.json", ticks_run=ticks)


def digest(issue):
    import hashlib
    return hashlib.sha256(json.dumps(issue, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class TheFixedSnapshot(unittest.TestCase):
    def test_the_snapshot_and_the_issue_are_the_same_on_every_build(self):
        first = build()
        second = build()
        self.assertEqual(first["issue"]["snapshot"]["state_digest"], SNAPSHOT_DIGEST)
        self.assertEqual(digest(first), ISSUE_DIGEST)
        self.assertEqual(digest(first), digest(second))

    def test_every_number_carries_its_provenance(self):
        for number in build()["numbers"]:
            self.assertTrue(number["unit"], number["id"])
            self.assertTrue(number["source"], number["id"])
            self.assertTrue(number["definition"], number["id"])
            self.assertIn(number["coverage"], newsletter.COVERAGES, number["id"])
            if number["kind"] != "computed":
                self.assertIsNotNone(number["measured_year"], number["id"])

    def test_the_admitted_source_carries_its_licence_and_attribution(self):
        admitted = [s for s in build()["sources"] if s["id"] == "wb-wdi"]
        self.assertEqual(len(admitted), 1)
        self.assertEqual(admitted[0]["arsenal_verdict"], "allowed")
        self.assertEqual(admitted[0]["license"], "CC BY 4.0")
        self.assertTrue(admitted[0]["attribution_ar"])


class TheArithmetic(unittest.TestCase):
    def test_the_computed_number_keeps_its_unrounded_inputs_and_says_so(self):
        issue = build()
        numbers = {n["id"]: n for n in issue["numbers"]}
        increase, birth, death = numbers["n-increase"], numbers["n-birth"], numbers["n-death"]
        self.assertEqual(increase["exact_inputs"],
                         {"n-birth": birth["value"], "n-death": death["value"]})
        self.assertAlmostEqual(increase["value"], birth["value"] - death["value"], places=9)
        # 29.1 - 14.9 prints 14.2, and the number computed from 29.14 and 14.87 prints 14.3.
        self.assertGreater(increase["rounding"]["display_gap"], 0)
        text = [c for c in issue["claims"] if "n-increase" in c["numbers"]][0]["text_ar"]
        self.assertIn(newsletter.ROUNDING_NOTE, text)

    def test_the_displayed_arithmetic_agrees_within_the_declared_rounding(self):
        issue = build()
        numbers = {n["id"]: n for n in issue["numbers"]}
        increase = numbers["n-increase"]
        shown = [float(numbers[i]["display"].replace(",", "")) for i in increase["inputs"]]
        digits = increase["digits"]
        gap = abs(round(shown[0] - shown[1], digits) - round(increase["value"], digits))
        tolerance = 2 * 10 ** -digits          # two inputs, each rounded once
        self.assertLessEqual(gap, tolerance)
        self.assertLessEqual(increase["rounding"]["display_gap"], tolerance)


class TheRefusals(unittest.TestCase):
    def test_an_absent_reading_is_unknown_and_never_zero(self):
        body = record()
        for country in body["countries"]:
            country["fields"]["birth_rate"].pop("raw", None)
        issue = build(body)
        birth = [n for n in issue["numbers"] if n["id"] == "n-birth"][0]
        increase = [n for n in issue["numbers"] if n["id"] == "n-increase"][0]
        self.assertIsNone(birth["value"])
        self.assertEqual(birth["coverage"], "missing")
        self.assertEqual(birth["display"], newsletter.UNKNOWN_DISPLAY)
        self.assertEqual(increase["coverage"], "missing")
        self.assertEqual(newsletter.validate(issue, CONTRACT, REGISTER), [])

    def test_a_number_without_a_source_is_refused(self):
        issue = copy.deepcopy(build())
        issue["numbers"][0]["source"] = ""
        problems = newsletter.validate(issue, CONTRACT, REGISTER)
        self.assertTrue(any("empty 'source'" in p for p in problems), problems)

    def test_a_claim_with_no_number_is_refused(self):
        issue = copy.deepcopy(build())
        issue["claims"][0]["numbers"] = []
        problems = newsletter.validate(issue, CONTRACT, REGISTER)
        self.assertTrue(any("cites a number" in p for p in problems), problems)

    def test_a_numeral_no_number_carries_is_refused(self):
        issue = copy.deepcopy(build())
        issue["claims"][1]["text_ar"] += " وتوقّع 41."
        problems = newsletter.validate(issue, CONTRACT, REGISTER)
        self.assertTrue(any("'41'" in p for p in problems), problems)

    def test_an_unregistered_source_is_refused(self):
        issue = copy.deepcopy(build())
        issue["numbers"][1]["source_id"] = "no-such-source"
        problems = newsletter.validate(issue, CONTRACT, REGISTER)
        self.assertTrue(any("is not in the register" in p for p in problems), problems)

    def test_a_dummy_world_publishes_nothing(self):
        issue = build()
        self.assertEqual(issue["data_status"], "dummy")
        for entry in issue["claims"]:
            self.assertFalse(entry["publishable"], entry["id"])
            self.assertIn("data_status: dummy", entry["not_publishable_because"])

    def test_the_build_refuses_an_issue_that_breaks_the_contract(self):
        register = copy.deepcopy(REGISTER)
        for entry in register["sources"]:
            if entry["id"] == "wb-wdi":
                entry["license"] = ""
        with self.assertRaises(newsletter.NewsletterRefused) as caught:
            build(register=register)
        self.assertTrue(any("carries no licence" in p for p in caught.exception.problems),
                        caught.exception.problems)


if __name__ == "__main__":
    unittest.main()
