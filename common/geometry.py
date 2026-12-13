
import math


EPSILON = 1e-9


def distance(a, b):
    """Calcula la distancia euclidea entre dos puntos."""

    return math.hypot(
        b[0] - a[0],
        b[1] - a[1]
    )


def orientation(a, b, c):
    """Determina la orientacion de tres puntos.

    0: colineal.
    1: sentido horario.
    2: sentido antihorario.
    """

    value = (
        (b[0] - a[0]) * (c[1] - a[1])
        - (b[1] - a[1]) * (c[0] - a[0])
    )

    if abs(value) < EPSILON:
        return 0

    return 1 if value < 0 else 2


def on_segment(a, b, c):
    """Comprueba si B pertenece al segmento AC."""

    return (
        orientation(a, b, c) == 0
        and min(a[0], c[0]) - EPSILON
        <= b[0] <= max(a[0], c[0]) + EPSILON
        and min(a[1], c[1]) - EPSILON
        <= b[1] <= max(a[1], c[1]) + EPSILON
    )


def segments_intersect(a, b, c, d):
    """Comprueba si los segmentos AB y CD intersectan."""

    o1 = orientation(a, b, c)
    o2 = orientation(a, b, d)
    o3 = orientation(c, d, a)
    o4 = orientation(c, d, b)

    # Caso general
    if o1 != o2 and o3 != o4:
        return True

    # Casos especiales: puntos colineales
    if o1 == 0 and on_segment(a, c, b):
        return True

    if o2 == 0 and on_segment(a, d, b):
        return True

    if o3 == 0 and on_segment(c, a, d):
        return True

    if o4 == 0 and on_segment(c, b, d):
        return True

    return False


def point_in_polygon(point, vertices):
    """Determina si un punto esta dentro de un poligono
    o sobre su limite mediante Ray Casting.
    """

    x, y = point
    inside = False
    n = len(vertices)

    for i in range(n):

        a = vertices[i]
        b = vertices[(i + 1) % n]

        # Punto sobre el limite
        if on_segment(a, point, b):
            return True

        # Interseccion con un rayo horizontal
        if (a[1] > y) != (b[1] > y):

            x_intersection = (
                (b[0] - a[0]) * (y - a[1])
                / (b[1] - a[1])
                + a[0]
            )

            if x < x_intersection:
                inside = not inside

    return inside


def segment_intersects_polygon(a, b, vertices):
    """Comprueba si un segmento atraviesa o toca
    un poligono restringido.
    """

    if point_in_polygon(a, vertices):
        return True

    if point_in_polygon(b, vertices):
        return True

    n = len(vertices)

    for i in range(n):

        c = vertices[i]
        d = vertices[(i + 1) % n]

        if segments_intersect(a, b, c, d):
            return True

    return False


def is_path_valid(a, b, no_fly_zones):
    """Comprueba si un trayecto directo esta permitido."""

    for zone in no_fly_zones:

        if segment_intersects_polygon(
            a, b, zone["vertices"]
        ):
            return False

    return True


def battery_consumption(a, b, consumption_per_meter):
    """Calcula el consumo de bateria de un trayecto."""

    return distance(a, b) * consumption_per_meter


def segment_length_inside_circle(a, b, center, radius):
    """Calcula la longitud de un segmento dentro
    de una zona circular.
    """

    dx = b[0] - a[0]
    dy = b[1] - a[1]

    fx = a[0] - center[0]
    fy = a[1] - center[1]

    A = dx * dx + dy * dy

    if A < EPSILON:
        return 0.0

    B = 2 * (fx * dx + fy * dy)
    C = fx * fx + fy * fy - radius * radius

    discriminant = B * B - 4 * A * C

    if discriminant <= 0:
        return 0.0

    root = math.sqrt(discriminant)

    t1 = (-B - root) / (2 * A)
    t2 = (-B + root) / (2 * A)

    start = max(0.0, t1)
    end = min(1.0, t2)

    return max(0.0, end - start) * math.sqrt(A)


def calculate_risk(a, b, risk_zones):
    """Calcula el riesgo acumulado de un trayecto."""

    total_risk = 0.0

    for zone in risk_zones:

        center = (zone["x"], zone["y"])

        length = segment_length_inside_circle(
            a,
            b,
            center,
            zone["radius"]
        )

        total_risk += length * zone["risk"]

    return total_risk
