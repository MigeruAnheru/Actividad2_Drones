
from pathlib import Path

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.planner import RoutePlanner

from metaheuristic.solver import SimulatedAnnealing


def main():

    for file_path in sorted(
        Path("instances").glob("*.json")
    ):

        print(
            f"\nProcesando: {file_path.name}",
            flush=True
        )

        graph = DroneGraph.from_json(file_path)

        visibility = VisibilityGraph(graph)

        planner = RoutePlanner(
            graph,
            visibility
        )

        solver = SimulatedAnnealing(
            planner,
            seed=42,
            max_iterations=2000,
            time_limit=10.0
        )

        solutions = solver.solve()

        print(f"Destinos: {len(graph.destinations)}")

        print(f"Semilla: {solver.seed}")

        print(
            f"Soluciones Pareto: {len(solutions)}"
        )

        print(
            f"Iteraciones: {solver.iterations}"
        )

        print(
            f"Rutas evaluadas: {solver.evaluations}"
        )

        print(
            f"Soluciones aceptadas: {solver.accepted}"
        )

        print(
            f"Soluciones peores aceptadas: "
            f"{solver.accepted_worse}"
        )

        print(
            f"Mejoras aceptadas: {solver.improvements}"
        )

        print(
            f"Tiempo: {solver.elapsed:.6f} segundos"
        )

        print(
            f"Limite alcanzado: {solver.timed_out}"
        )

        if not solutions:

            print("No se encontraron soluciones")

            continue

        best_distance = min(
            solutions,
            key=lambda s: s.distance
        )

        best_risk = min(
            solutions,
            key=lambda s: s.risk
        )

        best_recharges = min(
            solutions,
            key=lambda s: (
                s.recharges,
                s.distance
            )
        )

        for title, result in [
            ("Mejor distancia", best_distance),
            ("Menor riesgo", best_risk),
            ("Menor numero de recargas", best_recharges)
        ]:

            print(f"\n{title}:")

            print(
                f"Distancia: {result.distance:.2f} m"
            )

            print(
                f"Riesgo: {result.risk:.2f}"
            )

            print(
                f"Recargas: {result.recharges}"
            )

        print("\nRuta de menor distancia:")

        print(" -> ".join(best_distance.route))

        print("-" * 60)


if __name__ == "__main__":
    main()
