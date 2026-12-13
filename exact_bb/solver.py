
import math

from functools import lru_cache
from time import perf_counter

from common.geometry import distance
from common.evaluator import evaluate_route
from common.pareto import ParetoArchive


EPSILON = 1e-9


class BranchAndBound:
    """Busqueda multiobjetivo mediante ramificacion
    y acotacion.
    """

    def __init__(self, planner, time_limit=10.0):

        self.planner = planner
        self.graph = planner.graph
        self.visibility = planner.visibility

        self.time_limit = time_limit

        self.archive = ParetoArchive()

        self.explored = 0
        self.pruned = 0
        self.completed_routes = 0

        self.timed_out = False
        self.elapsed = 0.0

    @lru_cache(maxsize=50000)
    def mst(self, current, remaining):
        """Calcula una cota de distancia mediante Prim."""

        nodes = set(remaining)
        nodes.add(current)
        nodes.add(self.graph.hub)

        connected = {current}
        pending = nodes - connected

        best = {
            node: distance(
                self.graph.nodes[current],
                self.graph.nodes[node]
            )
            for node in pending
        }

        total = 0.0

        while pending:

            target = min(
                pending,
                key=lambda node: (best[node], node)
            )

            total += best[target]

            pending.remove(target)

            for node in pending:

                d = distance(
                    self.graph.nodes[target],
                    self.graph.nodes[node]
                )

                if d < best[node]:
                    best[node] = d

        return total

    def lower_bound(
        self,
        current,
        remaining,
        battery,
        total_distance,
        total_risk,
        recharges
    ):
        """Calcula las cotas inferiores de los objetivos."""

        mst_distance = self.mst(
            current, remaining
        )

        required_battery = (
            mst_distance
            * self.graph.consumption_per_meter
        )

        extra_recharges = max(
            0,
            math.ceil(
                (
                    required_battery
                    - battery
                    - EPSILON
                )
                / self.graph.battery_capacity
            )
        )

        return (
            max(
                total_distance,
                total_distance + mst_distance - EPSILON
            ),
            total_risk,
            recharges + extra_recharges
        )

    def nearest_neighbor_order(self):
        """Genera un orden inicial por proximidad."""

        remaining = set(
            self.graph.destinations
        )

        current = self.graph.hub

        order = []

        while remaining:

            target = min(
                remaining,
                key=lambda node: (
                    distance(
                        self.graph.nodes[current],
                        self.graph.nodes[node]
                    ),
                    node
                )
            )

            order.append(target)

            remaining.remove(target)

            current = target

        return order

    def expired(self):

        if (
            perf_counter() - self.start
            >= self.time_limit
        ):
            self.timed_out = True
            return True

        return False

    def search(
        self,
        current,
        remaining,
        battery,
        total_distance,
        total_risk,
        recharges,
        route,
        stations_used
    ):
        """Explora recursivamente las rutas posibles."""

        if self.expired():
            return

        self.explored += 1

        # Ruta completa
        if (
            not remaining
            and current == self.graph.hub
        ):

            result = evaluate_route(
                self.graph,
                route,
                self.visibility
            )

            self.completed_routes += 1

            self.archive.add(result)

            return

        # Calcular la cota inferior
        bound = self.lower_bound(
            current,
            remaining,
            battery,
            total_distance,
            total_risk,
            recharges
        )

        # Poda multiobjetivo
        if self.archive.dominates_bound(bound):

            self.pruned += 1

            return

        # Elegir destinos pendientes o regresar al hub
        if remaining:

            candidates = list(remaining)

        else:

            candidates = [self.graph.hub]

        # Considerar estaciones de recarga
        candidates.extend(
            station
            for station in self.graph.charging_stations
            if (
                station != current
                and station not in stations_used
            )
        )

        # Explorar primero los nodos mas cercanos
        candidates.sort(
            key=lambda node: (
                distance(
                    self.graph.nodes[current],
                    self.graph.nodes[node]
                ),
                node
            )
        )

        for target in candidates:

            if self.expired():
                return

            if target == current:
                continue

            alternatives = self.planner.get_paths(
                current, target
            )

            alternatives = sorted(
                alternatives,
                key=lambda item: (
                    item[1].distance
                    + 0.25 * item[1].risk
                )
            )

            for path, edge in alternatives:

                if self.expired():
                    return

                if edge.battery > battery + EPSILON:

                    self.pruned += 1

                    continue

                new_battery = max(
                    0.0,
                    battery - edge.battery
                )

                new_recharges = recharges

                new_remaining = remaining

                new_stations = stations_used

                if target in self.graph.charging_stations:

                    new_battery = (
                        self.graph.battery_capacity
                    )

                    new_recharges += 1

                    new_stations = (
                        stations_used | {target}
                    )

                elif target in remaining:

                    new_remaining = (
                        remaining - {target}
                    )

                    new_stations = frozenset()

                # Llamada recursiva
                self.search(
                    current=target,
                    remaining=new_remaining,
                    battery=new_battery,
                    total_distance=(
                        total_distance + edge.distance
                    ),
                    total_risk=(
                        total_risk + edge.risk
                    ),
                    recharges=new_recharges,
                    route=route + path[1:],
                    stations_used=new_stations
                )

    def solve(self):
        """Ejecuta Branch and Bound."""

        self.start = perf_counter()

        self.archive = ParetoArchive()

        self.explored = 0
        self.pruned = 0
        self.completed_routes = 0

        self.timed_out = False

        self.mst.cache_clear()

        # Generar soluciones iniciales para mejorar la poda
        initial_orders = [
            list(self.graph.destinations),
            self.nearest_neighbor_order()
        ]

        for order in initial_orders:

            for weight in (0.0, 0.25, 1.0, 4.0):

                if self.expired():
                    break

                result = self.planner.plan(
                    order,
                    risk_weight=weight,
                    recharge_weight=200.0
                )

                self.archive.add(result)

        # Iniciar la busqueda desde el hub
        if not self.expired():

            self.search(
                current=self.graph.hub,
                remaining=frozenset(
                    self.graph.destinations
                ),
                battery=self.graph.battery_capacity,
                total_distance=0.0,
                total_risk=0.0,
                recharges=0,
                route=[self.graph.hub],
                stations_used=frozenset()
            )

        self.elapsed = (
            perf_counter() - self.start
        )

        return self.archive.get_solutions()

    @property
    def proven_exact(self):
        """Indica si termino la busqueda discreta."""

        return not self.timed_out
