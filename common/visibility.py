
import heapq
import math

from common.geometry import (
    distance,
    is_path_valid,
    calculate_risk,
    point_in_polygon
)

from common.graph import Edge


class VisibilityGraph:
    """Grafo de visibilidad con puntos auxiliares."""

    def __init__(self, graph, clearance=5.0):

        self.graph = graph
        self.clearance = clearance

        self.nodes = dict(graph.nodes)
        self.edges = {}
        self.waypoints = []

        self.build_waypoints()
        self.build_edges()

    def build_waypoints(self):
        """Genera puntos auxiliares alrededor de
        las zonas restringidas rectangulares.
        """

        for zone in self.graph.no_fly_zones:

            vertices = zone["vertices"]

            min_x = min(v[0] for v in vertices)
            max_x = max(v[0] for v in vertices)

            min_y = min(v[1] for v in vertices)
            max_y = max(v[1] for v in vertices)

            c = self.clearance

            candidates = [
                (min_x - c, min_y - c),
                (max_x + c, min_y - c),
                (max_x + c, max_y + c),
                (min_x - c, max_y + c)
            ]

            for index, point in enumerate(candidates):

                # Evitar puntos dentro de otros obstaculos
                if any(
                    point_in_polygon(
                        point, other["vertices"]
                    )
                    for other in self.graph.no_fly_zones
                ):
                    continue

                city = self.graph.instance.get("city")

                if city is not None:

                    if not (
                        0 <= point[0] <= city["width"]
                        and
                        0 <= point[1] <= city["height"]
                    ):
                        continue

                node_id = f"W_{zone['id']}_{index + 1}"

                self.nodes[node_id] = point
                self.waypoints.append(node_id)

    def build_edges(self):
        """Conecta todos los puntos visibles entre si."""

        for origin, point_a in self.nodes.items():

            self.edges[origin] = {}

            for target, point_b in self.nodes.items():

                if origin == target:
                    continue

                if not is_path_valid(
                    point_a,
                    point_b,
                    self.graph.no_fly_zones
                ):
                    continue

                d = distance(point_a, point_b)

                r = calculate_risk(
                    point_a,
                    point_b,
                    self.graph.risk_zones
                )

                b = (
                    d
                    * self.graph.consumption_per_meter
                )

                self.edges[origin][target] = Edge(
                    distance=d,
                    risk=r,
                    battery=b
                )

    def shortest_path(
        self,
        origin,
        target,
        risk_weight=0.0
    ):
        """Calcula un camino mediante Dijkstra.

        Solo permite puntos auxiliares como nodos
        intermedios.
        """

        if risk_weight < 0:
            raise ValueError(
                "El peso del riesgo debe ser positivo o cero"
            )

        if origin not in self.nodes:
            return None

        if target not in self.nodes:
            return None

        costs = {origin: 0.0}
        previous = {}

        queue = [(0.0, origin)]

        allowed = set(self.waypoints)
        allowed.add(target)
        allowed.add(origin)

        while queue:

            current_cost, current = heapq.heappop(
                queue
            )

            if current_cost > costs[current]:
                continue

            if current == target:
                break

            for neighbor, edge in self.edges[current].items():

                if neighbor not in allowed:
                    continue

                edge_cost = (
                    edge.distance
                    + risk_weight * edge.risk
                )

                new_cost = current_cost + edge_cost

                if new_cost < costs.get(
                    neighbor, math.inf
                ):

                    costs[neighbor] = new_cost
                    previous[neighbor] = current

                    heapq.heappush(
                        queue,
                        (new_cost, neighbor)
                    )

        if target not in costs:
            return None

        # Reconstruccion del camino
        path = [target]

        while path[-1] != origin:

            path.append(previous[path[-1]])

        path.reverse()

        return path

    def path_cost(self, path):
        """Calcula los pesos acumulados de un camino."""

        total_distance = 0.0
        total_risk = 0.0
        total_battery = 0.0

        for origin, target in zip(path, path[1:]):

            edge = self.edges[origin][target]

            total_distance += edge.distance
            total_risk += edge.risk
            total_battery += edge.battery

        return Edge(
            distance=total_distance,
            risk=total_risk,
            battery=total_battery
        )
