"""Resource holdings: who holds what, how much or what its flow is, where, and since when.

The spec names a resource as one of the atoms, and the engine had nothing for it. No closed list of
kinds is invented, so a kind enters with the source that names it, and the checks prove an undeclared
kind is refused. A holding carries an amount or a flow, never neither, and a total never reads a flow
as a stock.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.creature import LayerDefinition  # noqa: E402
from engine.places import Building, City, Places, Positions  # noqa: E402
from engine.resources import Holding, Holdings, ResourceError, ResourceKind  # noqa: E402

UNDECIDED = LayerDefinition("غير مقرر", "UNASSIGNED")


def scene():
    places = Places()
    places.add_city(City("cairo", "EGY"))
    places.add_building(Building("cairo/granary", "cairo", "granary", "source: the owner's example"))
    positions = Positions(places)
    positions.move("creature-1", "cairo", "cairo/granary", UNDECIDED, 1, "entry record")
    positions.move("creature-2", "cairo", None, UNDECIDED, 1, "entry record")
    holdings = Holdings(places, positions)
    holdings.declare(ResourceKind("grain", "source: the field catalogue names food supply"))
    return places, positions, holdings


class AResourceKindCarriesItsSource(unittest.TestCase):
    """A kind is declared once, with the source that names it."""

    def test_a_kind_needs_a_source(self):
        with self.assertRaises(ResourceError):
            ResourceKind("grain", "")

    def test_a_kind_needs_an_identifier(self):
        with self.assertRaises(ResourceError):
            ResourceKind("", "source: x")

    def test_a_holding_of_an_undeclared_kind_is_refused(self):
        _, _, holdings = scene()
        with self.assertRaises(ResourceError):
            holdings.hold("h1", "creature-1", "oil", "cairo", 2, "ledger", amount=5)

    def test_two_kinds_cannot_share_an_identifier(self):
        _, _, holdings = scene()
        with self.assertRaises(ResourceError):
            holdings.declare(ResourceKind("grain", "source: again"))


class AHoldingSaysHowMuchOrWhatItsFlowIs(unittest.TestCase):
    """Who holds what, where, since when, and with a source."""

    def test_a_holding_with_neither_an_amount_nor_a_flow_is_refused(self):
        _, _, holdings = scene()
        with self.assertRaises(ResourceError):
            holdings.hold("h1", "creature-1", "grain", "cairo", 2, "ledger")

    def test_a_negative_amount_is_refused(self):
        _, _, holdings = scene()
        with self.assertRaises(ResourceError):
            holdings.hold("h1", "creature-1", "grain", "cairo", 2, "ledger", amount=-1)

    def test_a_flow_needs_its_unit(self):
        _, _, holdings = scene()
        with self.assertRaises(ResourceError):
            holdings.hold("h1", "creature-1", "grain", "cairo", 2, "ledger", flow=3)
        held = holdings.hold("h2", "creature-1", "grain", "cairo", 2, "ledger", flow=-3,
                             flow_unit="per tick")
        self.assertEqual((held.flow, held.flow_unit), (-3, "per tick"))

    def test_the_holder_must_be_findable(self):
        _, _, holdings = scene()
        with self.assertRaises(ResourceError):
            holdings.hold("h1", "creature-9", "grain", "cairo", 2, "ledger", amount=5)

    def test_the_place_must_resolve(self):
        _, _, holdings = scene()
        with self.assertRaises(ResourceError):
            holdings.hold("h1", "creature-1", "grain", "cairo/harbour", 2, "ledger", amount=5)

    def test_since_when_is_a_tick_and_a_source_is_required(self):
        _, _, holdings = scene()
        with self.assertRaises(ResourceError):
            holdings.hold("h1", "creature-1", "grain", "cairo", "2", "ledger", amount=5)
        with self.assertRaises(ResourceError):
            holdings.hold("h2", "creature-1", "grain", "cairo", 2, "", amount=5)

    def test_two_holdings_cannot_share_an_identifier(self):
        _, _, holdings = scene()
        holdings.hold("h1", "creature-1", "grain", "cairo", 2, "ledger", amount=5)
        with self.assertRaises(ResourceError):
            holdings.hold("h1", "creature-2", "grain", "cairo", 2, "ledger", amount=5)


class TheTotal(unittest.TestCase):
    """A total adds amounts and keeps the flow-only holdings apart."""

    def test_the_total_adds_amounts_at_a_place(self):
        _, _, holdings = scene()
        holdings.hold("h1", "creature-1", "grain", "cairo/granary", 2, "ledger", amount=5)
        holdings.hold("h2", "creature-2", "grain", "cairo", 3, "ledger", amount=7)
        self.assertEqual(holdings.total("grain")["amount"], 12)
        self.assertEqual(holdings.total("grain", "cairo")["amount"], 7)

    def test_a_flow_is_never_read_as_a_stock(self):
        _, _, holdings = scene()
        holdings.hold("h1", "creature-1", "grain", "cairo", 2, "ledger", amount=5)
        holdings.hold("h2", "creature-1", "grain", "cairo", 2, "ledger", flow=4,
                      flow_unit="per tick")
        total = holdings.total("grain")
        self.assertEqual(total["amount"], 5)
        self.assertEqual(total["holdings_with_an_amount"], 1)
        self.assertEqual(total["flow_only"], 1)
        self.assertEqual(total["flow_units"], ["per tick"])

    def test_a_total_of_an_undeclared_kind_is_refused(self):
        _, _, holdings = scene()
        with self.assertRaises(ResourceError):
            holdings.total("oil")

    def test_a_holder_and_a_place_can_be_read(self):
        _, _, holdings = scene()
        holdings.hold("h1", "creature-1", "grain", "cairo/granary", 2, "ledger", amount=5)
        self.assertEqual([h.id for h in holdings.of("creature-1")], ["h1"])
        self.assertEqual([h.id for h in holdings.at("cairo/granary")], ["h1"])
        with self.assertRaises(ResourceError):
            holdings.get("h9")


if __name__ == "__main__":
    unittest.main()
