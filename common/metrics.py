
import math

from itertools import combinations

from common.pareto import dominates


REFERENCE_POINT = (1.1, 1.1, 1.1)


def non_dominated_points(points):
    """Elimina puntos duplicados y dominados."""

    points = sorted(set(
        tuple(point) for point in points
    ))

    return [
        point
        for point in points
        if not any(
            dominates(other, point)
            for other in points
            if other != point
        )
    ]


def normalization_bounds(points):
    """Calcula los limites comunes de normalizacion."""

    points = list(points)

    if not points:
        raise ValueError(
            "No existen puntos para normalizar"
        )

    minimums = tuple(
        min(point[i] for point in points)
        for i in range(3)
    )

    maximums = tuple(
        max(point[i] for point in points)
        for i in range(3)
    )

    return minimums, maximums


def normalize_points(points, bounds):
    """Normaliza los tres objetivos mediante Min-Max."""

    minimums, maximums = bounds

    normalized = []

    for point in points:

        values = []

        for i in range(3):

            difference = maximums[i] - minimums[i]

            if difference == 0:

                value = 0.0

            else:

                value = (
                    (point[i] - minimums[i])
                    / difference
                )

            values.append(value)

        normalized.append(tuple(values))

    return normalized


def hypervolume_2d(points, reference):
    """Calcula el area dominada en dos dimensiones."""

    ref_x, ref_y = reference

    points = [
        (x, y)
        for x, y in points
        if x < ref_x and y < ref_y
    ]

    points = non_dominated_points(points)

    area = 0.0

    previous_y = ref_y

    for x, y in sorted(points):

        if y < previous_y:

            area += (
                (ref_x - x)
                * (previous_y - y)
            )

            previous_y = y

    return area


def hypervolume_3d(
    points,
    reference=REFERENCE_POINT
):
    """Calcula el hipervolumen exacto en tres dimensiones.

    Divide el espacio en capas sobre el primer
    objetivo y calcula el area dominada de cada capa.
    """

    ref_x, ref_y, ref_z = reference

    points = [
        tuple(point)
        for point in points
        if (
            point[0] < ref_x
            and point[1] < ref_y
            and point[2] < ref_z
        )
    ]

    points = non_dominated_points(points)

    if not points:
        return 0.0

    levels = sorted(
        set(point[0] for point in points)
        | {ref_x}
    )

    volume = 0.0

    for left, right in zip(
        levels, levels[1:]
    ):

        width = right - left

        active_points = [
            (y, z)
            for x, y, z in points
            if x <= left
        ]

        area = hypervolume_2d(
            active_points,
            (ref_y, ref_z)
        )

        volume += width * area

    return volume


def diversity(points):
    """Calcula la distancia media entre soluciones."""

    points = list(set(
        tuple(point) for point in points
    ))

    n = len(points)

    if n < 2:
        return 0.0

    total_distance = 0.0

    pair_count = 0

    for a, b in combinations(points, 2):

        total_distance += math.dist(a, b)

        pair_count += 1

    return total_distance / pair_count


def calculate_metrics(
    solutions,
    bounds,
    reference=REFERENCE_POINT
):
    """Calcula las metricas de una frontera Pareto."""

    points = non_dominated_points([
        solution.objectives
        for solution in solutions
        if solution.feasible
    ])

    normalized = normalize_points(
        points, bounds
    )

    return {
        "pareto_size": len(points),

        "hypervolume": hypervolume_3d(
            normalized, reference
        ),

        "diversity": diversity(normalized),

        "best_distance": min(
            (point[0] for point in points),
            default=None
        ),

        "best_risk": min(
            (point[1] for point in points),
            default=None
        ),

        "best_recharges": min(
            (point[2] for point in points),
            default=None
        )
    }
