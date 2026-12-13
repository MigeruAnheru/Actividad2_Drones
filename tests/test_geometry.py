
import unittest

from common.geometry import (
    distance,
    orientation,
    segments_intersect,
    point_in_polygon,
    segment_intersects_polygon,
    is_path_valid,
    battery_consumption,
    calculate_risk
)


class TestGeometry(unittest.TestCase):

    def setUp(self):

        self.polygon = [
            (100, 100),
            (200, 100),
            (200, 200),
            (100, 200)
        ]

    def test_distance(self):

        self.assertAlmostEqual(
            distance((0, 0), (300, 400)),
            500
        )

    def test_orientation(self):

        self.assertEqual(
            orientation((0, 0), (1, 0), (1, 1)),
            2
        )

        self.assertEqual(
            orientation((0, 0), (1, 0), (1, -1)),
            1
        )

        self.assertEqual(
            orientation((0, 0), (1, 1), (2, 2)),
            0
        )

    def test_intersecting_segments(self):

        self.assertTrue(
            segments_intersect(
                (0, 0), (10, 10),
                (0, 10), (10, 0)
            )
        )

    def test_parallel_segments(self):

        self.assertFalse(
            segments_intersect(
                (0, 0), (10, 0),
                (0, 5), (10, 5)
            )
        )

    def test_collinear_segments(self):

        self.assertTrue(
            segments_intersect(
                (0, 0), (10, 0),
                (5, 0), (15, 0)
            )
        )

    def test_point_inside_polygon(self):

        self.assertTrue(
            point_in_polygon(
                (150, 150), self.polygon
            )
        )

        self.assertFalse(
            point_in_polygon(
                (50, 50), self.polygon
            )
        )

    def test_restricted_path(self):

        self.assertTrue(
            segment_intersects_polygon(
                (50, 150),
                (250, 150),
                self.polygon
            )
        )

    def test_boundary_contact(self):

        self.assertTrue(
            segment_intersects_polygon(
                (50, 100),
                (250, 100),
                self.polygon
            )
        )

    def test_valid_path(self):

        zones = [{"vertices": self.polygon}]

        self.assertTrue(
            is_path_valid(
                (0, 0), (50, 50), zones
            )
        )

        self.assertFalse(
            is_path_valid(
                (50, 150), (250, 150), zones
            )
        )

    def test_battery(self):

        self.assertAlmostEqual(
            battery_consumption(
                (0, 0), (300, 400), 0.05
            ),
            25
        )

    def test_risk(self):

        zones = [
            {
                "x": 0,
                "y": 0,
                "radius": 100,
                "risk": 3
            }
        ]

        self.assertAlmostEqual(
            calculate_risk(
                (-150, 0), (150, 0), zones
            ),
            600
        )

        self.assertAlmostEqual(
            calculate_risk(
                (-150, 150), (150, 150), zones
            ),
            0
        )

        self.assertAlmostEqual(
            calculate_risk(
                (-20, 0), (20, 0), zones
            ),
            120
        )


if __name__ == "__main__":
    unittest.main()
