
import unittest

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.planner import RoutePlanner
from common.evaluator import evaluate_route
from common.pareto import dominates
from exact_bb.solver import BranchAndBound


class TestBranchAndBound(unittest.TestCase):

    def setUp(self):

        instance = {
            "hub": {
                "id": "H", "x": 0, "y": 0
            },

            "destinations": [
                {"id": "D1", "x": 300, "y": 0},
                {"id": "D2", "x": 600, "y": 0}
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

        self.solver = BranchAndBound(
            self.planner,
            time_limit=5.0
        )

    def test_dominance(self):

        self.assertTrue(
            dominates(
                (100, 20, 1),
                (150, 30, 2)
            )
        )

        self.assertFalse(
            dominates(
                (100, 50, 1),
                (150, 30, 2)
            )
        )

    def test_mst(self):

        bound = self.solver.mst(
            "H",
            frozenset(["D1", "D2"])
        )

        self.assertAlmostEqual(bound, 600)

    def test_solution_found(self):

        solutions = self.solver.solve()

        self.assertGreater(len(solutions), 0)

    def test_optimal_distance(self):

        solutions = self.solver.solve()

        best = min(
            solutions,
            key=lambda result: result.distance
        )

        self.assertAlmostEqual(
            best.distance, 1200
        )

        self.assertEqual(best.recharges, 0)

    def test_feasible_solutions(self):

        solutions = self.solver.solve()

        for solution in solutions:

            result = evaluate_route(
                self.graph,
                solution.route,
                self.visibility
            )

            self.assertTrue(result.feasible)

    def test_exact_completion(self):

        self.solver.solve()

        self.assertTrue(
            self.solver.proven_exact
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

    def test_time_limit(self):

        solver = BranchAndBound(
            self.planner,
            time_limit=0.0
        )

        solver.solve()

        self.assertTrue(solver.timed_out)


if __name__ == "__main__":
    unittest.main()
