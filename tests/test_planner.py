
import unittest

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.planner import RoutePlanner


class TestPlanner(unittest.TestCase):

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
                {"id": "C1", "x": 450, "y": 0}
            ],

            "drone": {
                "battery_capacity": 100,
                "consumption_per_meter": 0.05
            },

            "no_fly_zones": [],
            "risk_zones": []
        }

        self.graph = DroneGraph(instance)

        self.visibility = VisibilityGraph(
            self.graph
        )

        self.planner = RoutePlanner(
            self.graph,
            self.visibility
        )

    def test_valid_route(self):

        result = self.planner.plan(
            ["D1", "D2"]
        )

        self.assertTrue(result.feasible)

        self.assertEqual(
            result.route,
            ["H", "D1", "D2", "H"]
        )

    def test_distance(self):

        result = self.planner.plan(
            ["D1", "D2"]
        )

        self.assertAlmostEqual(
            result.distance, 1200
        )

    def test_no_recharges_needed(self):

        result = self.planner.plan(
            ["D1", "D2"]
        )

        self.assertEqual(result.recharges, 0)

    def test_automatic_recharge(self):

        self.graph.battery_capacity = 40

        planner = RoutePlanner(
            self.graph,
            self.visibility
        )

        result = planner.plan(
            ["D1", "D2"]
        )

        self.assertTrue(result.feasible)

        self.assertGreaterEqual(
            result.recharges, 1
        )

        self.assertIn("C1", result.route)

    def test_impossible_route(self):

        self.graph.battery_capacity = 10

        planner = RoutePlanner(
            self.graph,
            self.visibility
        )

        result = planner.plan(
            ["D1", "D2"]
        )

        self.assertFalse(result.feasible)

    def test_invalid_order(self):

        result = self.planner.plan(
            ["D1", "D1"]
        )

        self.assertFalse(result.feasible)

    def test_path_cache(self):

        self.planner.get_paths("H", "D1")

        self.assertIn(
            ("H", "D1"),
            self.planner.path_cache
        )


if __name__ == "__main__":
    unittest.main()
