
from time import perf_counter

from common.pareto import ParetoArchive


class GeometricHeuristic:
    """Heuristica geometrica basada en visibilidad,
    vecino mas cercano y optimizacion 2-opt.
    """

    def __init__(
        self,
        planner,
        max_passes=3,
        time_limit=10.0
    ):

        self.planner = planner
        self.graph = planner.graph

        self.max_passes = max_passes
        self.time_limit = time_limit

        self.archive = ParetoArchive()

        self.evaluations = 0
        self.improvements = 0
        self.elapsed = 0.0
        self.timed_out = False

        self.risk_weights = (
            0.0, 0.25, 1.0, 4.0
        )

        self.recharge_weights = (
            200.0, 1000.0
        )

    def expired(self):
        """Comprueba el limite temporal."""

        if (
            perf_counter() - self.start
            >= self.time_limit
        ):

            self.timed_out = True
            return True

        return False

    def edge_score(
        self,
        origin,
        target,
        risk_weight
    ):
        """Calcula el menor coste de navegacion."""

        alternatives = self.planner.get_paths(
            origin, target
        )

        if not alternatives:
            return float("inf")

        return min(
            edge.distance + risk_weight * edge.risk
            for _, edge in alternatives
        )

    def nearest_neighbor_order(self, risk_weight):
        """Construye un orden mediante estrategia voraz."""

        remaining = set(
            self.graph.destinations
        )

        current = self.graph.hub

        order = []

        while remaining:

            if self.expired():
                return None

            target = min(
                remaining,
                key=lambda node: (
                    self.edge_score(
                        current,
                        node,
                        risk_weight
                    ),
                    node
                )
            )

            cost = self.edge_score(
                current,
                target,
                risk_weight
            )

            if cost == float("inf"):
                return None

            order.append(target)

            remaining.remove(target)

            current = target

        return order

    def score(
        self,
        result,
        risk_weight,
        recharge_weight
    ):
        """Calcula el coste ponderado de una ruta."""

        if not result.feasible:
            return float("inf")

        return (
            result.distance
            + risk_weight * result.risk
            + recharge_weight * result.recharges
        )

    def evaluate(
        self,
        order,
        risk_weight,
        recharge_weight
    ):
        """Evalua una ruta y actualiza la frontera."""

        result = self.planner.plan(
            order,
            risk_weight=risk_weight,
            recharge_weight=recharge_weight
        )

        self.evaluations += 1

        self.archive.add(result)

        return result

    def two_opt(
        self,
        order,
        risk_weight,
        recharge_weight
    ):
        """Mejora un orden mediante busqueda local 2-opt."""

        current_order = list(order)

        current_result = self.evaluate(
            current_order,
            risk_weight,
            recharge_weight
        )

        current_score = self.score(
            current_result,
            risk_weight,
            recharge_weight
        )

        n = len(current_order)

        for _ in range(self.max_passes):

            improved = False

            for i in range(n - 1):

                for j in range(i + 1, n):

                    if self.expired():
                        return current_result

                    candidate_order = (
                        current_order[:i]
                        + current_order[i:j + 1][::-1]
                        + current_order[j + 1:]
                    )

                    candidate_result = self.evaluate(
                        candidate_order,
                        risk_weight,
                        recharge_weight
                    )

                    candidate_score = self.score(
                        candidate_result,
                        risk_weight,
                        recharge_weight
                    )

                    if candidate_score < current_score - 1e-9:

                        current_order = candidate_order

                        current_result = candidate_result

                        current_score = candidate_score

                        self.improvements += 1

                        improved = True

            if not improved:
                break

        return current_result

    def solve(self):
        """Ejecuta la heuristica multiobjetivo."""

        self.start = perf_counter()

        self.archive = ParetoArchive()

        self.evaluations = 0
        self.improvements = 0
        self.timed_out = False

        for risk_weight in self.risk_weights:

            if self.expired():
                break

            order = self.nearest_neighbor_order(
                risk_weight
            )

            if order is None:
                continue

            for recharge_weight in self.recharge_weights:

                if self.expired():
                    break

                self.two_opt(
                    order,
                    risk_weight,
                    recharge_weight
                )

        self.elapsed = (
            perf_counter() - self.start
        )

        return self.archive.get_solutions()
