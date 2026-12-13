
import heapq
import itertools

from common.evaluator import (
    RouteResult,
    evaluate_route
)


EPSILON = 1e-9


class RoutePlanner:
    """Planificador de rutas con gestion de recargas."""

    def __init__(self, graph, visibility):

        self.graph = graph
        self.visibility = visibility

        self.capacity = graph.battery_capacity

        self.path_cache = {}

        self.risk_weights = (
            0.0, 0.25, 1.0, 4.0
        )

    def get_paths(self, origin, target):
        """Obtiene y almacena caminos alternativos."""

        key = (origin, target)

        if key in self.path_cache:
            return self.path_cache[key]

        alternatives = []
        seen = set()

        for weight in self.risk_weights:

            path = self.visibility.shortest_path(
                origin,
                target,
                risk_weight=weight
            )

            if path is None:
                continue

            path_key = tuple(path)

            if path_key in seen:
                continue

            cost = self.visibility.path_cost(path)

            if cost.battery > self.capacity + EPSILON:
                continue

            seen.add(path_key)

            alternatives.append((path, cost))

        self.path_cache[key] = alternatives

        return alternatives

    def plan(
        self,
        order,
        risk_weight=0.0,
        recharge_weight=200.0
    ):
        """Busca una ruta viable para un orden de visita."""

        order = list(order)

        if (
            len(order) != len(self.graph.destinations)
            or set(order) != set(self.graph.destinations)
        ):
            return RouteResult(
                route=[],
                feasible=False,
                reason="Orden de destinos incorrecto"
            )

        if risk_weight < 0 or recharge_weight < 0:
            raise ValueError(
                "Los pesos deben ser no negativos"
            )

        targets = order + [self.graph.hub]

        queue = []
        counter = itertools.count()

        labels = {}

        def add_label(
            index,
            current,
            battery,
            score,
            route
        ):

            state = (index, current)

            existing = labels.setdefault(state, [])

            # Descartar etiquetas dominadas
            for old_score, old_battery in existing:

                if (
                    old_score <= score
                    and old_battery >= battery
                ):
                    return

            # Eliminar etiquetas dominadas por la nueva
            existing[:] = [
                (old_score, old_battery)
                for old_score, old_battery in existing
                if not (
                    score <= old_score
                    and battery >= old_battery
                )
            ]

            existing.append((score, battery))

            heapq.heappush(
                queue,
                (
                    score,
                    next(counter),
                    index,
                    current,
                    battery,
                    route
                )
            )

        # Estado inicial
        add_label(
            0,
            self.graph.hub,
            self.capacity,
            0.0,
            [self.graph.hub]
        )

        while queue:

            (
                score,
                _,
                index,
                current,
                battery,
                route
            ) = heapq.heappop(queue)

            # Ignorar etiquetas eliminadas
            if (score, battery) not in labels.get(
                (index, current), []
            ):
                continue

            # Todos los destinos y el hub visitados
            if index == len(targets):

                return evaluate_route(
                    self.graph,
                    route,
                    self.visibility
                )

            next_target = targets[index]

            # Podemos visitar el siguiente destino
            # o una estacion de recarga
            candidates = [next_target]

            candidates.extend(
                station
                for station in self.graph.charging_stations
                if station != current
            )

            for target in candidates:

                if target == current:
                    continue

                for path, edge in self.get_paths(
                    current, target
                ):

                    if edge.battery > battery + EPSILON:
                        continue

                    new_battery = max(
                        0.0,
                        battery - edge.battery
                    )

                    is_station = (
                        target
                        in self.graph.charging_stations
                    )

                    new_score = (
                        score
                        + edge.distance
                        + risk_weight * edge.risk
                    )

                    if is_station:

                        new_battery = self.capacity

                        new_score += recharge_weight

                    new_index = index

                    if target == next_target:
                        new_index += 1

                    new_route = route + path[1:]

                    add_label(
                        new_index,
                        target,
                        new_battery,
                        new_score,
                        new_route
                    )

        return RouteResult(
            route=[],
            feasible=False,
            reason="No existe una ruta viable en el modelo"
        )
