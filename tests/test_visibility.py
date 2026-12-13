
import unittest

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.geometry import is_path_valid


class TestVisibility(unittest.TestCase):

    def setUp(self):

        instance = {
            "hub": {
                "id": "H", "x": 0, "y": 150
            },

            "destinations": [
                {"id": "D1", "x": 300, "y": 150}
            ],

            "charging_stations": [],

            "drone": {
                "battery_capacity": 100,
                "consumption_per_meter": 0.05
            },

            "no_fly_zones": [
                {
                    "id": "NF1",
                    "vertices": [
                        [100, 100],
                        [200, 100],
                        [200, 200],
                        [100, 200]
                    ]
                }
            ],

            "risk_zones": []
        }

        self.graph = DroneGraph(instance)

        self.visibility = VisibilityGraph(
            self.graph
        )

    def test_waypoints(self):

        self.assertEqual(
            len(self.visibility.waypoints),
            4
        )

    def test_direct_path_forbidden(self):

        self.assertIsNone(
            self.graph.get_edge("H", "D1")
        )

    def test_alternative_path(self):

        path = self.visibility.shortest_path(
            "H", "D1"
        )

        self.assertIsNotNone(path)

        self.assertEqual(path[0], "H")
        self.assertEqual(path[-1], "D1")

        self.assertGreater(len(path), 2)

    def test_alternative_path_validity(self):

        path = self.visibility.shortest_path(
            "H", "D1"
        )

        for origin, target in zip(path, path[1:]):

            self.assertTrue(
                is_path_valid(
                    self.visibility.nodes[origin],
                    self.visibility.nodes[target],
                    self.graph.no_fly_zones
                )
            )

    def test_alternative_distance(self):

        path = self.visibility.shortest_path(
            "H", "D1"
        )

        cost = self.visibility.path_cost(path)

        self.assertGreater(cost.distance, 300)

        self.assertAlmostEqual(
            cost.battery,
            cost.distance * 0.05
        )

    def test_unknown_node(self):

        path = self.visibility.shortest_path(
            "H", "UNKNOWN"
        )

        self.assertIsNone(path)


if __name__ == "__main__":
    unittest.main()
