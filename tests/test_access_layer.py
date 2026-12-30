"""The access and recording layer: his block, the model built from it, and the checks that hold it.

docs/access-layer.md says what sits above every creature. config/access-layer.json is the same rules in
a shape a program can read. The layer cites the perspective system and does not restate it, so this
module also proves the citation resolves in both directions.

Nothing here imports the engine, and the last check proves no engine module reads this model.
"""
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(ROOT, "config", "access-layer.json")
DOC = os.path.join(ROOT, "docs", "access-layer.md")


def model():
    with open(MODEL, encoding="utf-8") as handle:
        return json.load(handle)


def doc():
    with open(DOC, encoding="utf-8") as handle:
        return handle.read()


def rules():
    return {rule["id"]: rule for rule in model()["rules"]}


class TheDocumentIsASpec(unittest.TestCase):
    def test_the_document_says_it_is_a_spec_and_not_code(self):
        head = "\n".join(doc().splitlines()[:20])
        self.assertIn("This document is a spec", head)
        self.assertIn("not code", head)
        self.assertIn("not an implemented interface", head)

    def test_the_document_and_the_model_point_at_each_other(self):
        self.assertIn("config/access-layer.json", doc())
        self.assertEqual(model()["doc"], "docs/access-layer.md")

    def test_every_rule_names_a_section_the_document_has(self):
        headings = doc()
        for rule in model()["rules"]:
            number = re.search(r"section (\d)", rule["source"])
            self.assertIsNotNone(number, rule["id"])
            self.assertIn("## " + "١٢٣٤٥٦٧٨٩"[int(number.group(1)) - 1], headings, rule["id"])
            self.assertTrue(rule["text"].strip(), rule["id"])


class TheRoles(unittest.TestCase):
    def test_messengers_and_angels_are_roles_and_not_a_second_species(self):
        for role in model()["roles"]:
            self.assertFalse(role["is_a_creature_without_a_record"], role["id"])
            self.assertEqual(role["arises_from"], ["biography", "decisions", "layer"], role["id"])

    def test_the_messenger_carries_and_the_angel_records(self):
        roles = {role["id"]: role for role in model()["roles"]}
        self.assertEqual(roles["messenger"]["carries"], ["an invitation", "a complaint"])
        self.assertEqual(roles["angel"]["does"], "watches and records")

    def test_the_pair_is_one_cube_larger_and_witnesses_each_other(self):
        pair = model()["pair"]
        self.assertEqual(pair["name"], ["Raqib", "Atid"])
        self.assertIn("one layer higher", pair["one_cube_larger_than"])
        self.assertEqual(pair["each_is_a_witness_to_the_other"], "settled")
        self.assertEqual(pair["a_recording_naming_no_witness"], "incomplete")

    def test_the_grievance_is_rebuilt_from_the_records(self):
        grievance = model()["grievance"]
        self.assertFalse(grievance["read_from_text_alone"])
        self.assertIn("the timeline before the incident and after it", grievance["from"])

    def test_if_raqib_is_a_party_the_one_above_him_holds_it(self):
        self.assertIn("a cube larger than him", model()["limits"]["if_raqib_is_a_party"])


class TheCitation(unittest.TestCase):
    def test_the_layer_cites_the_perspective_system_and_does_not_restate_it(self):
        self.assertEqual(model()["cites"], "docs/perspective-system.md")
        self.assertIn("docs/perspective-system.md", doc())
        self.assertNotIn("the four perspective kinds", doc())

    def test_the_rule_the_other_document_cites_exists_here(self):
        cited = model()["cited_by"]
        self.assertEqual(cited["doc"], "docs/perspective-system.md")
        self.assertIn(cited["rule"], rules(),
                      "the perspective system cites %s, which this layer does not have" % cited["rule"])
        self.assertIn(cited["rule"], doc())


class TheModelIsNotRead(unittest.TestCase):
    def test_no_engine_module_reads_the_model(self):
        engine = os.path.join(ROOT, "engine")
        offenders = []
        for name in sorted(os.listdir(engine)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(engine, name), encoding="utf-8") as handle:
                text = handle.read()
            if "access-layer" in text or "access_layer" in text:
                offenders.append(name)
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
