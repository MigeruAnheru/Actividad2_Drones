
import argparse
import csv
import gc
import json
import platform
import statistics
import tracemalloc

from pathlib import Path
from time import perf_counter
from dataclasses import asdict

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.planner import RoutePlanner
from common.evaluator import evaluate_route, RouteResult

from common.metrics import (
    normalization_bounds,
    calculate_metrics,
    REFERENCE_POINT
)

from exact_bb.solver import BranchAndBound
from geo_heuristic.solver import GeometricHeuristic
from metaheuristic.solver import SimulatedAnnealing


BASE_DIR = Path(__file__).resolve().parent

INSTANCES_DIR = BASE_DIR / "instances"
RESULTS_DIR = BASE_DIR / "results"

ALGORITHMS = ["BB", "GEO", "SA"]

INSTANCE_SIZES = [10, 15, 20, 25]

DEFAULT_REPLICAS = 5
DEFAULT_TIME_LIMIT = 10.0
BASE_SEED = 42


def create_solver(algorithm, planner, seed, time_limit):
    """Crea el algoritmo correspondiente."""

    if algorithm == "BB":

        return BranchAndBound(
            planner,
            time_limit=time_limit
        )

    if algorithm == "GEO":

        return GeometricHeuristic(
            planner,
            max_passes=3,
            time_limit=time_limit
        )

    if algorithm == "SA":

        return SimulatedAnnealing(
            planner,
            seed=seed,
            max_iterations=2000,
            time_limit=time_limit
        )

    raise ValueError(
        f"Algoritmo desconocido: {algorithm}"
    )


def run_algorithm(
    file_path,
    algorithm,
    seed,
    time_limit,
    measure_memory=False
):
    """Ejecuta un algoritmo desde cero."""

    gc.collect()

    # Limpiar la cache compartida del MST
    BranchAndBound.mst.cache_clear()

    if measure_memory:
        tracemalloc.start()

    try:

        start = perf_counter()

        # Crear estructuras nuevas en cada replica
        graph = DroneGraph.from_json(file_path)

        visibility = VisibilityGraph(graph)

        planner = RoutePlanner(
            graph,
            visibility
        )

        solver = create_solver(
            algorithm,
            planner,
            seed,
            time_limit
        )

        solutions = solver.solve()

        elapsed = perf_counter() - start

        peak_memory = None

        if measure_memory:

            _, peak = tracemalloc.get_traced_memory()

            peak_memory = peak / (1024 ** 2)

    finally:

        if measure_memory:
            tracemalloc.stop()

    # Validar todas las soluciones fuera de la medicion
    for solution in solutions:

        validation = evaluate_route(
            graph,
            solution.route,
            visibility
        )

        if not validation.feasible:

            raise RuntimeError(
                f"Solucion invalida en {algorithm}: "
                f"{validation.reason}"
            )

    result = {
        "algorithm": algorithm,
        "n_destinations": len(graph.destinations),
        "seed": seed,
        "time_seconds": elapsed,
        "solver_time_seconds": solver.elapsed,
        "peak_memory_mib": peak_memory,
        "timed_out": solver.timed_out,
        "proven_exact": getattr(
            solver, "proven_exact", False
        ),
        "pareto_size": len(solutions),
        "explored": getattr(
            solver, "explored", None
        ),
        "pruned": getattr(
            solver, "pruned", None
        ),
        "evaluations": getattr(
            solver, "evaluations", None
        ),
        "iterations": getattr(
            solver, "iterations", None
        ),
        "accepted": getattr(
            solver, "accepted", None
        ),
        "accepted_worse": getattr(
            solver, "accepted_worse", None
        ),
        "solutions": [
            asdict(solution)
            for solution in solutions
        ]
    }

    BranchAndBound.mst.cache_clear()

    return result


def calculate_all_metrics(records):
    """Calcula metricas con normalizacion comun."""

    bounds_by_instance = {}

    sizes = sorted({
        record["n_destinations"]
        for record in records
    })

    for n in sizes:

        instance_records = [
            record
            for record in records
            if record["n_destinations"] == n
        ]

        all_points = [
            (
                solution["distance"],
                solution["risk"],
                solution["recharges"]
            )
            for record in instance_records
            for solution in record["solutions"]
            if solution["feasible"]
        ]

        if not all_points:

            for record in instance_records:

                record.update({
                    "hypervolume": 0.0,
                    "diversity": 0.0,
                    "best_distance": None,
                    "best_risk": None,
                    "best_recharges": None
                })

            continue

        bounds = normalization_bounds(
            all_points
        )

        bounds_by_instance[str(n)] = {
            "minimums": bounds[0],
            "maximums": bounds[1],
            "reference": REFERENCE_POINT
        }

        for record in instance_records:

            solutions = [
                RouteResult(**solution)
                for solution in record["solutions"]
            ]

            metrics = calculate_metrics(
                solutions,
                bounds
            )

            record.update(metrics)

    return bounds_by_instance


def mean(values):
    """Calcula la media ignorando valores ausentes."""

    values = [
        value
        for value in values
        if value is not None
    ]

    if not values:
        return None

    return statistics.mean(values)


def deviation(values):
    """Calcula la desviacion tipica muestral."""

    values = [
        value
        for value in values
        if value is not None
    ]

    if not values:
        return None

    if len(values) == 1:
        return 0.0

    return statistics.stdev(values)


def summarize_results(records):
    """Agrupa los resultados por instancia y algoritmo."""

    summary = []

    metrics = [
        "time_seconds",
        "solver_time_seconds",
        "peak_memory_mib",
        "hypervolume",
        "diversity",
        "pareto_size",
        "best_distance",
        "best_risk",
        "best_recharges"
    ]

    sizes = sorted({
        record["n_destinations"]
        for record in records
    })

    for n in sizes:

        for algorithm in ALGORITHMS:

            group = [
                record
                for record in records
                if (
                    record["n_destinations"] == n
                    and record["algorithm"] == algorithm
                )
            ]

            if not group:
                continue

            row = {
                "n_destinations": n,
                "algorithm": algorithm,
                "replicas": len(group),
                "timeouts": sum(
                    record["timed_out"]
                    for record in group
                ),
                "exact_completions": sum(
                    record["proven_exact"]
                    for record in group
                ),
                "feasible_runs": sum(
                    bool(record["solutions"])
                    for record in group
                )
            }

            for metric in metrics:

                values = [
                    record.get(metric)
                    for record in group
                ]

                row[f"{metric}_mean"] = mean(values)

                row[f"{metric}_std"] = deviation(
                    values
                )

            summary.append(row)

    return summary


def save_csv(file_path, rows):
    """Guarda resultados tabulares en CSV."""

    if not rows:
        return

    fields = list(rows[0].keys())

    with file_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            delimiter=";"
        )

        writer.writeheader()

        writer.writerows(rows)


def save_json(file_path, data):
    """Guarda datos estructurados en JSON."""

    with file_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )


def save_results(
    records,
    summary,
    bounds,
    metadata
):
    """Guarda todos los resultados experimentales."""

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    save_json(
        RESULTS_DIR / "raw_results.json",
        records
    )

    csv_records = [
        {
            key: value
            for key, value in record.items()
            if key != "solutions"
        }
        for record in records
    ]

    save_csv(
        RESULTS_DIR / "raw_results.csv",
        csv_records
    )

    save_csv(
        RESULTS_DIR / "summary.csv",
        summary
    )

    save_json(
        RESULTS_DIR / "summary.json",
        summary
    )

    save_json(
        RESULTS_DIR / "normalization.json",
        bounds
    )

    save_json(
        RESULTS_DIR / "environment.json",
        metadata
    )

    pareto_rows = []

    for record in records:

        for index, solution in enumerate(
            record["solutions"], start=1
        ):

            pareto_rows.append({
                "n_destinations": record["n_destinations"],
                "algorithm": record["algorithm"],
                "replica": record["replica"],
                "seed": record["seed"],
                "solution_id": index,
                "distance": solution["distance"],
                "risk": solution["risk"],
                "recharges": solution["recharges"],
                "remaining_battery": solution[
                    "remaining_battery"
                ],
                "route": " -> ".join(
                    solution["route"]
                )
            })

    save_csv(
        RESULTS_DIR / "pareto_solutions.csv",
        pareto_rows
    )


def print_summary(summary):
    """Muestra un resumen de los resultados."""

    print("\nRESUMEN EXPERIMENTAL")
    print("-" * 90)

    print(
        f"{'N':>3} "
        f"{'Alg':>5} "
        f"{'Tiempo(s)':>12} "
        f"{'Memoria(MiB)':>15} "
        f"{'HV':>10} "
        f"{'Diversidad':>12} "
        f"{'Pareto':>8}"
    )

    print("-" * 90)

    for row in summary:

        memory = row["peak_memory_mib_mean"]

        memory_text = (
            f"{memory:.4f}"
            if memory is not None
            else "N/A"
        )

        print(
            f"{row['n_destinations']:>3} "
            f"{row['algorithm']:>5} "
            f"{row['time_seconds_mean']:>12.6f} "
            f"{memory_text:>15} "
            f"{row['hypervolume_mean']:>10.4f} "
            f"{row['diversity_mean']:>12.4f} "
            f"{row['pareto_size_mean']:>8.2f}"
        )


def main():

    parser = argparse.ArgumentParser(
        description="Benchmark de rutas de drones"
    )

    parser.add_argument(
        "--replicas",
        type=int,
        default=DEFAULT_REPLICAS
    )

    parser.add_argument(
        "--time-limit",
        type=float,
        default=DEFAULT_TIME_LIMIT
    )

    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=INSTANCE_SIZES
    )

    parser.add_argument(
        "--skip-memory",
        action="store_true"
    )

    args = parser.parse_args()

    if args.replicas < 1:
        parser.error("Se necesita al menos una replica")

    if args.time_limit <= 0:
        parser.error("El limite temporal debe ser positivo")

    if any(n not in INSTANCE_SIZES for n in args.sizes):
        parser.error("Tamano de instancia incorrecto")

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    records = []

    total_runs = (
        len(args.sizes)
        * len(ALGORITHMS)
        * args.replicas
    )

    current_run = 0

    experiment_start = perf_counter()

    metadata = {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "machine": platform.machine(),
        "replicas": args.replicas,
        "time_limit": args.time_limit,
        "instance_sizes": args.sizes,
        "algorithms": ALGORITHMS,
        "seeds": [
            BASE_SEED + i
            for i in range(args.replicas)
        ],
        "memory_enabled": not args.skip_memory,
        "memory_unit": "MiB",
        "memory_method": "tracemalloc",
        "timing_method": "perf_counter",
        "reference_point": REFERENCE_POINT
    }

    for n in args.sizes:

        file_path = (
            INSTANCES_DIR / f"instance_{n}.json"
        )

        for algorithm in ALGORITHMS:

            for replica in range(args.replicas):

                current_run += 1

                seed = BASE_SEED + replica

                print(
                    f"\n[{current_run}/{total_runs}] "
                    f"N={n} | {algorithm} | "
                    f"Replica={replica + 1} | "
                    f"Semilla={seed}",
                    flush=True
                )

                # Medicion de rendimiento y calidad
                record = run_algorithm(
                    file_path,
                    algorithm,
                    seed,
                    args.time_limit,
                    measure_memory=False
                )

                record["replica"] = replica + 1

                print(
                    f"  Tiempo: "
                    f"{record['time_seconds']:.6f} s"
                )

                print(
                    f"  Soluciones Pareto: "
                    f"{record['pareto_size']}"
                )

                # Medicion independiente de memoria
                if not args.skip_memory:

                    memory_record = run_algorithm(
                        file_path,
                        algorithm,
                        seed,
                        args.time_limit,
                        measure_memory=True
                    )

                    record["peak_memory_mib"] = (
                        memory_record["peak_memory_mib"]
                    )

                    record["memory_run_timed_out"] = (
                        memory_record["timed_out"]
                    )

                    record["memory_run_explored"] = (
                        memory_record["explored"]
                    )

                    record["memory_run_evaluations"] = (
                        memory_record["evaluations"]
                    )

                    print(
                        f"  Memoria pico: "
                        f"{record['peak_memory_mib']:.4f} MiB"
                    )

                records.append(record)

                # Guardado provisional por seguridad
                save_json(
                    RESULTS_DIR / "checkpoint.json",
                    records
                )

    bounds = calculate_all_metrics(records)

    summary = summarize_results(records)

    metadata["experiment_elapsed_seconds"] = (
        perf_counter() - experiment_start
    )

    save_results(
        records,
        summary,
        bounds,
        metadata
    )

    print_summary(summary)

    print(
        "\nTiempo total del experimento: "
        f"{metadata['experiment_elapsed_seconds']:.2f} s"
    )

    print(
        f"\nResultados guardados en: {RESULTS_DIR}"
    )


if __name__ == "__main__":
    main()
