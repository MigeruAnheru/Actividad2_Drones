
import math
import unittest

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.planner import RoutePlanner
from common.evaluator import evaluate_route
from common.pareto import dominates

from metaheuristic.solver import SimulatedAnnealing


class TestSimulatedAnnealing(unittest.TestCase):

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

        self.solver = SimulatedAnnealing(
            self.planner,
            seed=42,
            max_iterations=30,
            time_limit=5.0
        )

    def test_accept_better_solution(self):

        probability = (
            self.solver.acceptance_probability(
                -100, 500
            )
        )

        self.assertEqual(probability, 1.0)

    def test_accept_worse_solution(self):

        probability = (
            self.solver.acceptance_probability(
                200, 500
            )
        )

        self.assertAlmostEqual(
            probability,
            math.exp(-200 / 500)
        )

    def test_temperature_effect(self):

        high_temperature = (
            self.solver.acceptance_probability(
                200, 1000
            )
        )

        low_temperature = (
            self.solver.acceptance_probability(
                200, 10
            )
        )

        self.assertGreater(
            high_temperature,
            low_temperature
        )

    def test_neighbor_validity(self):

        order = ["D1", "D2", "D3"]

        for _ in range(100):

            neighbor = (
                self.solver.generate_neighbor(order)
            )

            self.assertEqual(
                sorted(neighbor),
                sorted(order)
            )

        self.assertEqual(
            order, ["D1", "D2", "D3"]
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

    def test_reproducibility(self):

        other = SimulatedAnnealing(
            self.planner,
            seed=42,
            max_iterations=30,
            time_limit=5.0
        )

        order = ["D1", "D2", "D3"]

        for _ in range(20):

            self.assertEqual(
                self.solver.generate_neighbor(order),
                other.generate_neighbor(order)
            )

    def test_time_limit(self):

        solver = SimulatedAnnealing(
            self.planner,
            time_limit=0.0
        )

        solver.solve()

        self.assertTrue(solver.timed_out)


if __name__ == "__main__":
    unittest.main()
