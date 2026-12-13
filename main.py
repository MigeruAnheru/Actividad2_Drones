
import argparse
import json

from pathlib import Path
from dataclasses import asdict

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.planner import RoutePlanner
from common.evaluator import evaluate_route

from exact_bb.solver import BranchAndBound
from geo_heuristic.solver import GeometricHeuristic
from metaheuristic.solver import SimulatedAnnealing


BASE_DIR = Path(__file__).resolve().parent


def create_solver(algorithm, planner, seed, time_limit):
    """Crea el algoritmo de optimizacion seleccionado."""

    if algorithm == "bb":
        return BranchAndBound(
            planner,
            time_limit=time_limit
        )

    if algorithm == "geo":
        return GeometricHeuristic(
            planner,
            max_passes=3,
            time_limit=time_limit
        )

    if algorithm == "sa":
        return SimulatedAnnealing(
            planner,
            seed=seed,
            max_iterations=2000,
            time_limit=time_limit
        )

    raise ValueError("Algoritmo desconocido")


def run_algorithm(instance, algorithm, seed, time_limit):
    """Ejecuta y valida las soluciones del algoritmo."""

    graph = DroneGraph.from_json(instance)
    visibility = VisibilityGraph(graph)
    planner = RoutePlanner(graph, visibility)

    solver = create_solver(
        algorithm,
        planner,
        seed,
        time_limit
    )

    solutions = solver.solve()

    # Validacion de las soluciones obtenidas
    for solution in solutions:

        validation = evaluate_route(
            graph,
            solution.route,
            visibility
        )

        if not validation.feasible:
            raise RuntimeError(
                f"Ruta invalida: {validation.reason}"
            )

    print("\n" + "=" * 65)
    print(f"Algoritmo: {algorithm.upper()}")
    print(f"Destinos: {len(graph.destinations)}")
    print(f"Tiempo: {solver.elapsed:.6f} s")
    print(f"Soluciones Pareto: {len(solutions)}")
    print(f"Limite alcanzado: {solver.timed_out}")

    if algorithm == "bb":
        print(
            "Busqueda discreta completa: "
            f"{solver.proven_exact}"
        )

    print("=" * 65)

    for index, solution in enumerate(solutions, start=1):

        print(f"\nSolucion {index}")
        print(f"Distancia: {solution.distance:.2f} m")
        print(f"Riesgo: {solution.risk:.2f}")
        print(f"Recargas: {solution.recharges}")

        print(
            "Bateria restante: "
            f"{solution.remaining_battery:.2f}%"
        )

        print(
            "Ruta: "
            + " -> ".join(solution.route)
        )

    if not solutions:
        print("No se encontraron rutas viables.")

    return {
        "algorithm": algorithm,
        "instance": instance.name,
        "n_destinations": len(graph.destinations),
        "seed": seed,
        "time_limit": time_limit,
        "elapsed_seconds": solver.elapsed,
        "timed_out": solver.timed_out,
        "proven_exact": getattr(
            solver, "proven_exact", False
        ),
        "solutions": [
            asdict(solution)
            for solution in solutions
        ]
    }


def main():

    parser = argparse.ArgumentParser(
        description="Planificacion multiobjetivo de rutas de drones"
    )

    parser.add_argument(
        "--instance",
        type=Path,
        default=BASE_DIR / "instances" / "instance_10.json",
        help="Archivo JSON de la instancia"
    )

    parser.add_argument(
        "--algorithm",
        choices=["bb", "geo", "sa", "all"],
        default="all",
        help="Algoritmo de optimizacion"
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Semilla del generador aleatorio"
    )

    parser.add_argument(
        "--time-limit",
        type=float,
        default=10.0,
        help="Limite temporal por algoritmo en segundos"
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=BASE_DIR / "results" / "last_run.json",
        help="Archivo JSON de salida"
    )

    args = parser.parse_args()

    if not args.instance.is_file():
        parser.error(
            f"No existe la instancia: {args.instance}"
        )

    if args.time_limit <= 0:
        parser.error(
            "El limite temporal debe ser positivo"
        )

    if args.algorithm == "all":
        algorithms = ["bb", "geo", "sa"]
    else:
        algorithms = [args.algorithm]

    results = []

    for algorithm in algorithms:

        result = run_algorithm(
            args.instance,
            algorithm,
            args.seed,
            args.time_limit
        )

        results.append(result)

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with args.output.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(
        f"\nResultados guardados en: {args.output}"
    )


if __name__ == "__main__":
    main()
