
import unittest

from common.graph import DroneGraph
from common.evaluator import evaluate_route


class TestGraph(unittest.TestCase):

    def setUp(self):

        instance = {
            "hub": {
                "id": "H", "x": 0, "y": 0
            },

            "destinations": [
                {"id": "D1", "x": 300, "y": 0},
                {"id": "D2", "x": 600, "y": 0}
            ],

            "charging_stations": [
                {"id": "C1", "x": 900, "y": 0}
            ],

            "drone": {
                "battery_capacity": 100,
                "consumption_per_meter": 0.05
            },

            "no_fly_zones": [],
            "risk_zones": []
        }

        self.graph = DroneGraph(instance)

    def test_nodes(self):

        self.assertEqual(len(self.graph.nodes), 4)

    def test_edge_count(self):

        self.assertEqual(self.graph.edge_count(), 12)

    def test_edge_weights(self):

        edge = self.graph.get_edge("H", "D1")

        self.assertAlmostEqual(edge.distance, 300)
        self.assertAlmostEqual(edge.battery, 15)
        self.assertAlmostEqual(edge.risk, 0)

    def test_valid_route(self):

        result = evaluate_route(
            self.graph,
            ["H", "D1", "D2", "H"]
        )

        self.assertTrue(result.feasible)
        self.assertAlmostEqual(result.distance, 1200)
        self.assertAlmostEqual(result.remaining_battery, 40)
        self.assertEqual(result.recharges, 0)

    def test_missing_destination(self):

        result = evaluate_route(
            self.graph,
            ["H", "D1", "H"]
        )

        self.assertFalse(result.feasible)

    def test_repeated_destination(self):

        result = evaluate_route(
            self.graph,
            ["H", "D1", "D2", "D1", "H"]
        )

        self.assertFalse(result.feasible)

    def test_wrong_start(self):

        result = evaluate_route(
            self.graph,
            ["D1", "D2", "H"]
        )

        self.assertFalse(result.feasible)

    def test_recharge(self):

        result = evaluate_route(
            self.graph,
            ["H", "D1", "D2", "C1", "H"]
        )

        self.assertTrue(result.feasible)
        self.assertEqual(result.recharges, 1)
        self.assertAlmostEqual(result.distance, 1800)
        self.assertAlmostEqual(result.remaining_battery, 55)

    def test_insufficient_battery(self):

        self.graph.battery_capacity = 40

        result = evaluate_route(
            self.graph,
            ["H", "D1", "D2", "H"]
        )

        self.assertFalse(result.feasible)

    def test_forbidden_edge(self):

        del self.graph.edges["D1"]["D2"]

        result = evaluate_route(
            self.graph,
            ["H", "D1", "D2", "H"]
        )

        self.assertFalse(result.feasible)


if __name__ == "__main__":
    unittest.main()
