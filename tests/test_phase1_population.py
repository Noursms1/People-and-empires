import unittest

from engine.phase1_population import (
    Phase1Error,
    PopulationFlow,
    apply_population_flows,
    validate_flow,
    validate_world_migration_closed,
)


class Phase1PopulationIdentityTest(unittest.TestCase):
    def test_identity_holds_for_country(self):
        flow = PopulationFlow(code="EGY", start=1000, births=10, deaths=4, net_migration=-2)
        self.assertEqual(validate_flow(flow), 1004)

    def test_identity_rejects_negative_end(self):
        flow = PopulationFlow(code="X", start=1, births=0, deaths=5, net_migration=0)
        with self.assertRaises(Phase1Error):
            validate_flow(flow)

    def test_world_migration_must_close_to_zero(self):
        flows = [
            PopulationFlow(code="A", start=100, births=0, deaths=0, net_migration=3),
            PopulationFlow(code="B", start=100, births=0, deaths=0, net_migration=-3),
        ]
        self.assertEqual(validate_world_migration_closed(flows), 0.0)

    def test_world_migration_open_sum_fails(self):
        flows = [
            PopulationFlow(code="A", start=100, births=0, deaths=0, net_migration=3),
            PopulationFlow(code="B", start=100, births=0, deaths=0, net_migration=-2),
        ]
        with self.assertRaises(Phase1Error):
            validate_world_migration_closed(flows)

    def test_apply_population_flows_returns_world_and_country_rows(self):
        flows = [
            PopulationFlow(code="A", start=100, births=5, deaths=2, net_migration=1),
            PopulationFlow(code="B", start=200, births=3, deaths=4, net_migration=-1),
        ]
        report = apply_population_flows(flows)
        self.assertEqual(report["countries"][0]["end"], 104)
        self.assertEqual(report["countries"][1]["end"], 198)
        self.assertEqual(report["world"]["start"], 300)
        self.assertEqual(report["world"]["births"], 8)
        self.assertEqual(report["world"]["deaths"], 6)
        self.assertEqual(report["world"]["net_migration"], 0)
        self.assertEqual(report["world"]["end"], 302)


if __name__ == "__main__":
    unittest.main()
