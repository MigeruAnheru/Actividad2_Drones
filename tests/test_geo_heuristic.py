
import unittest

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.planner import RoutePlanner
from common.evaluator import evaluate_route
from common.pareto import dominates

from geo_heuristic.solver import GeometricHeuristic


class TestGeometricHeuristic(unittest.TestCase):

    def setUp(self):

        instance = {
            "hub": {
                "id": "H", "x": 0, "y": 0
            },

            "destinations": [
                {"id": "D1", "x": 300, "y": 0},
                {"id": "D2", "x": 300, "y": 300},
                {"id": "D3", "x": 0, "y": 300}
            ],

            "charging_stations": [],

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

        self.solver = GeometricHeuristic(
            self.planner,
            max_passes=3,
            time_limit=5.0
        )

    def test_solution_found(self):

        solutions = self.solver.solve()

        self.assertGreater(len(solutions), 0)

    def test_feasible_solutions(self):

        solutions = self.solver.solve()

        for solution in solutions:

            result = evaluate_route(
                self.graph,
                solution.route,
                self.visibility
            )

            self.assertTrue(result.feasible)

    def test_best_distance(self):

        solutions = self.solver.solve()

        best = min(
            solutions,
            key=lambda result: result.distance
        )

        self.assertAlmostEqual(
            best.distance, 1200
        )

    def test_no_recharges(self):

        solutions = self.solver.solve()

        for solution in solutions:

            self.assertEqual(
                solution.recharges, 0
            )

    def test_pareto_front(self):

        solutions = self.solver.solve()

        for a in solutions:

            for b in solutions:

                if a is not b:

                    self.assertFalse(
                        dominates(
                            a.objectives,
                            b.objectives
                        )
                    )

    def test_two_opt_improvement(self):

        from time import perf_counter

        self.solver.start = perf_counter()

        order = ["D2", "D1", "D3"]

        initial = self.planner.plan(order)

        result = self.solver.two_opt(
            order,
            risk_weight=0.0,
            recharge_weight=200.0
        )

        self.assertTrue(result.feasible)

        self.assertLess(
            result.distance,
            initial.distance
        )

    def test_time_limit(self):

        solver = GeometricHeuristic(
            self.planner,
            time_limit=0.0
        )

        solver.solve()

        self.assertTrue(solver.timed_out)


if __name__ == "__main__":
    unittest.main()
