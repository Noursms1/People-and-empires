"""The creature record inventory: its citations resolve, and nothing was built.

His order: start with an inventory, and if the definition is incomplete, stop at the inventory and name what
is missing. So these checks hold two things: every citation in the inventory resolves in the tree, and no
creature record type has been built while the definition is open. When the definition is decided, the last
check fails and says so, which is the prompt to build it rather than a reason to leave the check out.
"""
import dataclasses
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

DOC = os.path.join(ROOT, "docs", "creature-record-inventory.md")
CITATION = re.compile(r"`(engine/[a-z_]+\.py)` `([^`]+)`")


def doc():
    with open(DOC, encoding="utf-8") as handle:
        return handle.read()


def flat():
    return " ".join(doc().split())


class TheCitationsResolve(unittest.TestCase):
    """A file and a symbol, both looked for rather than trusted."""

    def test_every_citation_names_a_symbol_that_is_in_its_file(self):
        found = CITATION.findall(doc())
        self.assertGreater(len(found), 5)
        for path, symbol in found:
            full = os.path.join(ROOT, path)
            self.assertTrue(os.path.isfile(full), path)
            with open(full, encoding="utf-8") as handle:
                self.assertIn(symbol, handle.read(), "%s not in %s" % (symbol, path))


class TheThreeRowsAreTakenOneAtATime(unittest.TestCase):
    """Dependents, current_state and class_or_layer each with its own effect, never merged."""

    def test_each_row_has_its_own_paragraph(self):
        text = flat()
        for row in ("dependents.", "current_state.", "class_or_layer."):
            self.assertIn(row, text)

    def test_the_class_half_is_not_promised_to_a_creature_record(self):
        text = flat()
        self.assertIn("cannot be closed by building the creature record", text)
        self.assertIn("no source anywhere in the tree", text)

    def test_the_verdict_names_what_is_missing(self):
        text = flat()
        for missing in ("The types", "The creation sources", "The identity fields",
                        "The identifier's own form", "A source for class",
                        "no object per human"):
            self.assertIn(missing, text)


class TheBuildInvertsTheEarlierCheckByName(unittest.TestCase):
    """The check that failed the day a creature record was built is inverted here, by name.

    It was written to fail when a record appeared, so that the build could not pass unnoticed. The build
    happened, so this check now holds the opposite and says so rather than being deleted.
    """

    def test_the_creature_record_now_exists(self):
        from engine.named_layer import Creature
        self.assertTrue(dataclasses.is_dataclass(Creature))

    def test_the_record_is_for_the_named_layer_only(self):
        from engine.named_layer import RECONCILIATION
        self.assertIn("no record per human", RECONCILIATION)

    def test_the_engine_constructs_no_biography_or_household(self):
        for name in sorted(os.listdir(os.path.join(ROOT, "engine"))):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(ROOT, "engine", name), encoding="utf-8") as handle:
                text = handle.read()
            for forbidden in ("Biography(", "Household("):
                self.assertNotIn(forbidden, text,
                                 "%s constructs %s, so a creature now exists" % (name, forbidden))

    def test_the_document_says_nothing_was_implemented(self):
        self.assertIn("Nothing here is implemented", flat())


if __name__ == "__main__":
    unittest.main()
