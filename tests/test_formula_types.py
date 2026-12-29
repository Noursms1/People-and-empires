"""The formulas block takes coefficients only, and the three freedom weights are one set.

Each case carries its own refusal code and its own name, and every case prints both: a red case has to
say why it is red. A test that only says "rejected" cannot tell a policy constant from a typo.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from engine import values_validate as vv  # noqa: E402
import make_acceptance as acc  # noqa: E402

DOC = os.path.join(ROOT, "docs", "life-plan-design.md")
DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")


def equal_weights():
    """The declared v0.5 rule: three equal weights, summing to one."""
    return {name: {"value": 1.0 / 3.0} for name in vv.FREEDOM_WEIGHTS}


def coefficient(value=0.1):
    return {"value": value, "unit": "share", "meaning": "a coefficient"}


CASES = [
    # name, formulas block, declared types, weights or None, the codes it must produce
    ("ثابت نوعه سياسة جوه formulas",
     {"satisfaction": {"weight_x": coefficient()}},
     {"satisfaction.weight_x": "حد سياسة"}, None,
     ["formula_type_policy"]),
    ("ثابت نوعه حالة أولية جوه formulas",
     {"satisfaction": {"weight_x": coefficient()}},
     {"satisfaction.weight_x": "حالة أولية"}, None,
     ["formula_type_initial_state"]),
    ("ثابت نوعه قاعدة جوه formulas",
     {"satisfaction": {"weight_x": coefficient()}},
     {"satisfaction.weight_x": "قاعدة قانونية أو مخطط"}, None,
     ["formula_type_rule"]),
    ("ثابت بلا نوع معروف",
     {"satisfaction": {"weight_x": coefficient()}},
     {"satisfaction.weight_x": None}, None,
     ["formula_type_unknown"]),
    ("أوزان الحريات المتساوية، مجموعها واحد",
     {}, {}, equal_weights(),
     []),
    ("أوزان مجموعها مش واحد",
     {}, {},
     {"vdem_v2x_freexp_altinf": {"value": 0.4}, "vdem_v2x_frassoc_thick": {"value": 0.3},
      "vdem_v2x_suffr": {"value": 0.2}},
     ["freedoms_weights_sum_not_one"]),
    ("وزن بره الحدود",
     {}, {},
     {"vdem_v2x_freexp_altinf": {"value": 0.5}, "vdem_v2x_frassoc_thick": {"value": 0.6},
      "vdem_v2x_suffr": {"value": -0.1}},
     ["freedoms_weight_out_of_bounds"]),
    ("وزن ناقص من التلاتة",
     {}, {},
     {"vdem_v2x_freexp_altinf": {"value": 0.5}, "vdem_v2x_frassoc_thick": {"value": 0.5}},
     ["freedoms_weight_missing"]),
    ("الحالة السليمة الكاملة",
     {"satisfaction": {"weight_x": coefficient()}, "freedoms": {n: coefficient(1.0 / 3.0) for n in vv.FREEDOM_WEIGHTS}},
     {"satisfaction.weight_x": "معامل كوني",
      **{"freedoms." + n: "معامل كوني" for n in vv.FREEDOM_WEIGHTS}},
     equal_weights(),
     []),
]


def codes_for(case):
    name, formulas, types, weights, expected = case
    payload = {"formulas": formulas}
    got = [v["code"] for v in vv.formula_type_violations(payload, types)]
    if weights is not None:
        got += [v["code"] for v in vv.freedom_weight_violations(weights)]
    return got


def table():
    """The cases with the code each one produced, printed as text for the report."""
    lines = ["%-52s %s" % ("case", "codes")]
    for case in CASES:
        lines.append("%-52s %s" % (case[0], ", ".join(codes_for(case)) or "— (passes)"))
    return "\n".join(lines)


class FormulaTypes(unittest.TestCase):
    def test_every_case_fails_for_its_own_reason(self):
        for case in CASES:
            name, _, _, _, expected = case
            got = codes_for(case)
            self.assertEqual(got, expected, "case=%s expected=%s got=%s" % (name, expected, got))

    def test_a_forbidden_type_is_named_in_the_refusal(self):
        for case in CASES[:4]:
            name, formulas, types, _, expected = case
            got = vv.formula_type_violations({"formulas": formulas}, types)
            self.assertEqual(len(got), 1, name)
            self.assertEqual(got[0]["code"], expected[0], name)
            self.assertEqual(got[0]["name"], "satisfaction.weight_x", name)
            self.assertTrue(got[0]["detail"], name)

    def test_the_same_codes_reach_the_one_owner_check(self):
        payload = {"formulas": {"satisfaction": {"weight_x": coefficient()}}}
        self.assertIn("formula_type_policy: satisfaction.weight_x",
                      vv.violations(payload, {"satisfaction.weight_x": "حد سياسة"}))
        self.assertEqual([v for v in vv.violations(payload) if v.startswith("formula_type")], [])


class TheDraftAgainstTheRecord(unittest.TestCase):
    def declared(self):
        with open(DOC, encoding="utf-8") as handle:
            text = handle.read()
        types = {}
        for row in acc.inventory(text):
            cells = acc.cells(row)
            types[cells[0]] = cells[3]
        return types

    def test_every_named_constant_in_the_draft_is_a_coefficient(self):
        with open(DRAFT, encoding="utf-8") as handle:
            draft = json.load(handle)
        types = self.declared()
        declared = {}
        for block, entries in draft["formulas"].items():
            for name, entry in entries.items():
                doc_name = entry.get("doc_name") if isinstance(entry, dict) else None
                if doc_name:
                    declared["%s.%s" % (block, name)] = types[doc_name]
        self.assertTrue(declared, "the draft carries no constant named in the record")
        self.assertEqual(vv.formula_type_violations(draft, declared), [])

    def test_the_legacy_list_is_exactly_the_unnamed_constants_and_its_denominator(self):
        """The transitional scope is a written list with a count, not a silence about missing rows."""
        with open(DRAFT, encoding="utf-8") as handle:
            draft = json.load(handle)
        unnamed, named = [], []
        for block, entries in draft["formulas"].items():
            for name, entry in entries.items():
                path = "%s.%s" % (block, name)
                (named if isinstance(entry, dict) and entry.get("doc_name") else unnamed).append(path)
        self.assertEqual(sorted(unnamed), sorted(vv.FORMULAS_LEGACY_OUT_OF_SCOPE))
        self.assertEqual(len(vv.FORMULAS_LEGACY_OUT_OF_SCOPE), 64)
        self.assertEqual(len(unnamed) + len(named), 67)

    def test_a_new_constant_without_a_type_row_is_refused(self):
        """A constant that is not on the legacy list cannot escape the check by staying unrecorded."""
        with open(DRAFT, encoding="utf-8") as handle:
            draft = json.load(handle)
        types = self.declared()
        declared = {}
        for block, entries in draft["formulas"].items():
            for name, entry in entries.items():
                doc_name = entry.get("doc_name") if isinstance(entry, dict) else None
                if doc_name:
                    declared["%s.%s" % (block, name)] = types[doc_name]
        draft["formulas"]["satisfaction"]["weight_new"] = {
            "value": 0.01, "unit": "share", "meaning": "a new constant with no row"}
        got = vv.formula_type_violations(draft, declared)
        self.assertEqual([(v["code"], v["name"]) for v in got],
                         [("formula_type_unknown", "satisfaction.weight_new")])

    def test_the_v0_5_candidate_weights_are_equal_and_sum_to_one(self):
        """The candidate is a fixture, not a version: a change to its weights before the lock is red."""
        path = os.path.join(ROOT, "tests", "fixtures", "freedoms", "v0.5-candidate-weights.json")
        with open(path, encoding="utf-8") as handle:
            candidate = json.load(handle)
        weights = candidate["weights"]
        values = [weights[name]["value"] for name in vv.FREEDOM_WEIGHTS]
        self.assertEqual(len(values), 3)
        self.assertLessEqual(max(values) - min(values), 1e-12, "the candidate weights are no longer equal")
        self.assertAlmostEqual(sum(values), 1.0, places=12)
        self.assertEqual(vv.freedom_weight_violations(weights), [])
        self.assertFalse(candidate["signed"])
        self.assertFalse(candidate["current"])

    def test_a_policy_row_put_in_formulas_would_be_refused(self):
        with open(DRAFT, encoding="utf-8") as handle:
            draft = json.load(handle)
        types = self.declared()
        declared = {}
        for block, entries in draft["formulas"].items():
            for name, entry in entries.items():
                doc_name = entry.get("doc_name") if isinstance(entry, dict) else None
                if doc_name:
                    declared["%s.%s" % (block, name)] = types[doc_name]
        victim = sorted(declared)[0]
        declared[victim] = "حد سياسة"
        got = vv.formula_type_violations(draft, declared)
        self.assertEqual([v["code"] for v in got], ["formula_type_policy"])
        self.assertEqual(got[0]["name"], victim)


if __name__ == "__main__":
    print(table())
    unittest.main()
