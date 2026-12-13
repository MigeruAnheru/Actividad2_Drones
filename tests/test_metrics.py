
import math
import unittest

from common.evaluator import RouteResult

from common.metrics import (
    non_dominated_points,
    normalization_bounds,
    normalize_points,
    hypervolume_2d,
    hypervolume_3d,
    diversity,
    calculate_metrics
)


class TestMetrics(unittest.TestCase):

    def test_non_dominated_points(self):

        points = [
            (1, 3, 1),
            (2, 2, 1),
            (3, 4, 2),
            (1, 3, 1)
        ]

        result = non_dominated_points(points)

        self.assertEqual(
            result,
            [(1, 3, 1), (2, 2, 1)]
        )

    def test_normalization_bounds(self):

        points = [
            (100, 20, 1),
            (300, 60, 3)
        ]

        bounds = normalization_bounds(points)

        self.assertEqual(
            bounds,
            ((100, 20, 1), (300, 60, 3))
        )

    def test_normalization(self):

        points = [
            (100, 20, 1),
            (200, 40, 2),
            (300, 60, 3)
        ]

        bounds = normalization_bounds(points)

        result = normalize_points(
            points, bounds
        )

        self.assertEqual(
            result,
            [
                (0.0, 0.0, 0.0),
                (0.5, 0.5, 0.5),
                (1.0, 1.0, 1.0)
            ]
        )

    def test_constant_objective(self):

        points = [
            (100, 20, 1),
            (200, 40, 1)
        ]

        bounds = normalization_bounds(points)

        result = normalize_points(
            points, bounds
        )

        self.assertEqual(
            result,
            [
                (0.0, 0.0, 0.0),
                (1.0, 1.0, 0.0)
            ]
        )

    def test_hypervolume_2d(self):

        points = [
            (0.2, 0.6),
            (0.6, 0.2)
        ]

        result = hypervolume_2d(
            points,
            (1.0, 1.0)
        )

        self.assertAlmostEqual(result, 0.48)

    def test_single_point_hypervolume(self):

        points = [(0.2, 0.3, 0.4)]

        result = hypervolume_3d(points)

        self.assertAlmostEqual(result, 0.504)

    def test_overlapping_hypervolume(self):

        points = [
            (0.2, 0.6, 0.5),
            (0.6, 0.2, 0.5)
        ]

        result = hypervolume_3d(
            points,
            (1.0, 1.0, 1.0)
        )

        self.assertAlmostEqual(result, 0.24)

    def test_empty_hypervolume(self):

        self.assertEqual(
            hypervolume_3d([]),
            0.0
        )

    def test_maximum_hypervolume(self):

        result = hypervolume_3d(
            [(0.0, 0.0, 0.0)]
        )

        self.assertAlmostEqual(result, 1.331)

    def test_diversity(self):

        points = [
            (0, 0, 0),
            (1, 1, 1)
        ]

        self.assertAlmostEqual(
            diversity(points),
            math.sqrt(3)
        )

    def test_single_point_diversity(self):

        self.assertEqual(
            diversity([(0, 0, 0)]),
            0.0
        )

    def test_calculate_metrics(self):

        solutions = [
            RouteResult(
                route=[],
                feasible=True,
                distance=100,
                risk=60,
                recharges=1
            ),

            RouteResult(
                route=[],
                feasible=True,
                distance=200,
                risk=20,
                recharges=1
            ),

            RouteResult(
                route=[],
                feasible=True,
                distance=300,
                risk=80,
                recharges=2
            )
        ]

        bounds = normalization_bounds([
            solution.objectives
            for solution in solutions
        ])

        result = calculate_metrics(
            solutions, bounds
        )

        self.assertEqual(
            result["pareto_size"], 2
        )

        self.assertEqual(
            result["best_distance"], 100
        )

        self.assertEqual(
            result["best_risk"], 20
        )

        self.assertEqual(
            result["best_recharges"], 1
        )

        self.assertGreater(
            result["hypervolume"], 0
        )


if __name__ == "__main__":
    unittest.main()
