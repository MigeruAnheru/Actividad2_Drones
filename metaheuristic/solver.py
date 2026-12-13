
import math
import random

from time import perf_counter

from common.pareto import ParetoArchive


class SimulatedAnnealing:
    """Metaheuristica multiobjetivo de recocido simulado."""

    def __init__(
        self,
        planner,
        seed=42,
        initial_temperature=1000.0,
        minimum_temperature=0.1,
        cooling_rate=0.995,
        max_iterations=2000,
        time_limit=10.0
    ):

        if not 0 < cooling_rate < 1:
            raise ValueError("Factor de enfriamiento incorrecto")

        if not 0 < minimum_temperature < initial_temperature:
            raise ValueError("Temperaturas incorrectas")

        if max_iterations < 1:
            raise ValueError("Numero de iteraciones incorrecto")

        self.planner = planner
        self.graph = planner.graph

        self.seed = seed

        self.rng = random.Random(seed)

        self.initial_temperature = initial_temperature
        self.minimum_temperature = minimum_temperature
        self.cooling_rate = cooling_rate

        self.max_iterations = max_iterations
        self.time_limit = time_limit

        self.archive = ParetoArchive()

        self.iterations = 0
        self.evaluations = 0

        self.accepted = 0
        self.accepted_worse = 0
        self.improvements = 0

        self.elapsed = 0.0
        self.timed_out = False

        self.configurations = [
            (0.0, 200.0),
            (0.25, 200.0),
            (1.0, 200.0),
            (4.0, 200.0),
            (0.0, 1000.0),
            (4.0, 1000.0)
        ]

    def expired(self):
        """Comprueba el limite temporal global."""

        if perf_counter() - self.start >= self.time_limit:

            self.timed_out = True

            return True

        return False

    def score(
        self,
        result,
        risk_weight,
        recharge_weight
    ):
        """Calcula el coste ponderado de una solucion."""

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
        """Evalua una ruta y actualiza el archivo Pareto."""

        result = self.planner.plan(
            order,
            risk_weight=risk_weight,
            recharge_weight=recharge_weight
        )

        self.evaluations += 1

        self.archive.add(result)

        return result

    def initial_order(self, risk_weight):
        """Genera una solucion inicial por proximidad."""

        remaining = set(
            self.graph.destinations
        )

        current = self.graph.hub

        order = []

        def edge_score(target):

            paths = self.planner.get_paths(
                current, target
            )

            return min(
                (
                    edge.distance
                    + risk_weight * edge.risk
                    for _, edge in paths
                ),
                default=float("inf")
            )

        while remaining:

            if self.expired():
                return None

            target = min(
                remaining,
                key=lambda node: (
                    edge_score(node),
                    node
                )
            )

            order.append(target)

            remaining.remove(target)

            current = target

        return order

    def generate_neighbor(self, order):
        """Genera un vecino mediante una operacion aleatoria."""

        candidate = list(order)

        if len(candidate) < 2:
            return candidate

        i, j = sorted(
            self.rng.sample(
                range(len(candidate)), 2
            )
        )

        operation = self.rng.choice(
            ["swap", "reverse", "relocate"]
        )

        if operation == "swap":

            candidate[i], candidate[j] = (
                candidate[j],
                candidate[i]
            )

        elif operation == "reverse":

            candidate[i:j + 1] = reversed(
                candidate[i:j + 1]
            )

        else:

            if self.rng.random() < 0.5:
                i, j = j, i

            node = candidate.pop(i)

            candidate.insert(j, node)

        return candidate

    def acceptance_probability(
        self,
        delta,
        temperature
    ):
        """Calcula la probabilidad de aceptar una solucion."""

        if delta <= 0:
            return 1.0

        if temperature <= 0:
            return 0.0

        return math.exp(
            -delta / temperature
        )

    def anneal(
        self,
        order,
        risk_weight,
        recharge_weight,
        deadline
    ):
        """Ejecuta el proceso de recocido."""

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

        temperature = self.initial_temperature

        for _ in range(self.max_iterations):

            if self.expired():
                break

            if perf_counter() >= deadline:
                break

            if temperature < self.minimum_temperature:
                break

            candidate_order = self.generate_neighbor(
                current_order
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

            self.iterations += 1

            # Las soluciones inviables nunca se aceptan
            if candidate_result.feasible:

                delta = (
                    candidate_score
                    - current_score
                )

                probability = (
                    self.acceptance_probability(
                        delta, temperature
                    )
                )

                if self.rng.random() < probability:

                    self.accepted += 1

                    if delta > 0:

                        self.accepted_worse += 1

                    elif delta < 0:

                        self.improvements += 1

                    current_order = candidate_order

                    current_result = candidate_result

                    current_score = candidate_score

            # Reducir la temperatura
            temperature *= self.cooling_rate

        return current_result

    def solve(self):
        """Ejecuta la metaheuristica multiobjetivo."""

        self.start = perf_counter()

        self.rng = random.Random(self.seed)

        self.archive = ParetoArchive()

        self.iterations = 0
        self.evaluations = 0

        self.accepted = 0
        self.accepted_worse = 0
        self.improvements = 0

        self.timed_out = False

        number_configs = len(
            self.configurations
        )

        for index, config in enumerate(
            self.configurations
        ):

            if self.expired():
                break

            risk_weight, recharge_weight = config

            # Repartir el tiempo entre configuraciones
            deadline = (
                self.start
                + self.time_limit
                * (index + 1)
                / number_configs
            )

            order = self.initial_order(
                risk_weight
            )

            if order is None:
                break

            self.anneal(
                order,
                risk_weight,
                recharge_weight,
                deadline
            )

        self.elapsed = (
            perf_counter() - self.start
        )

        if self.elapsed >= self.time_limit:

            self.timed_out = True

        return self.archive.get_solutions()
