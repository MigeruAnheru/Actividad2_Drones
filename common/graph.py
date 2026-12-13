
import json
from dataclasses import dataclass

from common.geometry import (
    distance,
    is_path_valid,
    calculate_risk
)


@dataclass(frozen=True)
class Edge:
    """Representa los pesos de una arista."""

    distance: float
    risk: float
    battery: float


class DroneGraph:
    """Grafo dirigido ponderado del escenario urbano."""

    def __init__(self, instance):

        self.instance = instance

        self.hub = instance["hub"]["id"]

        self.destinations = [
            node["id"]
            for node in instance["destinations"]
        ]

        self.charging_stations = [
            node["id"]
            for node in instance["charging_stations"]
        ]

        self.battery_capacity = (
            instance["drone"]["battery_capacity"]
        )

        self.consumption_per_meter = (
            instance["drone"]["consumption_per_meter"]
        )

        self.no_fly_zones = instance["no_fly_zones"]
        self.risk_zones = instance["risk_zones"]

        self.nodes = {}
        self.edges = {}

        self.build_nodes()
        self.build_edges()

    def build_nodes(self):
        """Registra todos los vertices del grafo."""

        all_nodes = (
            [self.instance["hub"]]
            + self.instance["destinations"]
            + self.instance["charging_stations"]
        )

        for node in all_nodes:

            self.nodes[node["id"]] = (
                node["x"],
                node["y"]
            )

    def build_edges(self):
        """Construye las aristas permitidas."""

        for origin, point_a in self.nodes.items():

            self.edges[origin] = {}

            for target, point_b in self.nodes.items():

                # Evitar conexiones consigo mismo
                if origin == target:
                    continue

                # Evitar zonas de vuelo restringido
                if not is_path_valid(
                    point_a,
                    point_b,
                    self.no_fly_zones
                ):
                    continue

                edge_distance = distance(
                    point_a,
                    point_b
                )

                edge_risk = calculate_risk(
                    point_a,
                    point_b,
                    self.risk_zones
                )

                edge_battery = (
                    edge_distance
                    * self.consumption_per_meter
                )

                # Descartar trayectos que superan
                # la capacidad maxima de bateria
                if edge_battery > self.battery_capacity:
                    continue

                self.edges[origin][target] = Edge(
                    distance=edge_distance,
                    risk=edge_risk,
                    battery=edge_battery
                )

    def get_edge(self, origin, target):
        """Devuelve una arista o None si no existe."""

        return self.edges.get(origin, {}).get(target)

    def neighbors(self, node):
        """Devuelve los vecinos accesibles."""

        return self.edges.get(node, {})

    def edge_count(self):
        """Calcula el numero total de aristas."""

        return sum(
            len(neighbors)
            for neighbors in self.edges.values()
        )

    @classmethod
    def from_json(cls, file_path):
        """Carga una instancia desde un archivo JSON."""

        with open(file_path, "r", encoding="utf-8") as file:
            instance = json.load(file)

        return cls(instance)
