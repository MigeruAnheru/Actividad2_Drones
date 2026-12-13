
from dataclasses import dataclass


EPSILON = 1e-9


@dataclass
class RouteResult:
    """Almacena el resultado de evaluar una ruta."""

    route: list
    feasible: bool
    distance: float = 0.0
    risk: float = 0.0
    recharges: int = 0
    remaining_battery: float = 0.0
    reason: str = ""

    @property
    def objectives(self):
        """Devuelve los tres objetivos a minimizar."""

        return (
            self.distance,
            self.risk,
            self.recharges
        )


def evaluate_route(graph, route, visibility=None):
    """Evalua la viabilidad y el coste de una ruta."""

    def invalid(reason):

        return RouteResult(
            route=list(route),
            feasible=False,
            reason=reason
        )

    if len(route) < 2:
        return invalid("Ruta demasiado corta")

    if route[0] != graph.hub:
        return invalid("La ruta no comienza en el hub")

    if route[-1] != graph.hub:
        return invalid("La ruta no termina en el hub")

    if graph.hub in route[1:-1]:
        return invalid("Visita intermedia al hub")

    nodes = (
    visibility.nodes
    if visibility is not None
    else graph.nodes
    )

    if any(node not in nodes for node in route):
        return invalid("La ruta contiene nodos desconocidos")

    expected = set(graph.destinations)

    visited = [
        node for node in route
        if node in expected
    ]

    if set(visited) != expected:
        return invalid("Faltan destinos por visitar")

    if len(visited) != len(expected):
        return invalid("Existen destinos repetidos")

    total_distance = 0.0
    total_risk = 0.0
    recharges = 0

    battery = graph.battery_capacity

    # Recorrer las aristas de la ruta
    for origin, target in zip(route, route[1:]):

        if visibility is None:
            edge = graph.get_edge(origin, target)
        else:
            edge = visibility.edges.get(
                origin, {}
            ).get(target)

        if edge is None:
            return invalid(
                f"Arista no permitida: {origin} -> {target}"
            )

        if edge.battery > battery + EPSILON:
            return invalid(
                f"Bateria insuficiente: {origin} -> {target}"
            )

        battery = max(0.0, battery - edge.battery)

        total_distance += edge.distance
        total_risk += edge.risk

        # Recargar al llegar a una estacion
        if target in graph.charging_stations:

            battery = graph.battery_capacity
            recharges += 1

    return RouteResult(
        route=list(route),
        feasible=True,
        distance=total_distance,
        risk=total_risk,
        recharges=recharges,
        remaining_battery=battery
    )
