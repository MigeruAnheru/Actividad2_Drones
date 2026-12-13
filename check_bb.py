
from pathlib import Path

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.planner import RoutePlanner
from exact_bb.solver import BranchAndBound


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

        solver = BranchAndBound(
            planner,
            time_limit=10.0
        )

        solutions = solver.solve()

        print(f"Destinos: {len(graph.destinations)}")

        print(
            f"Soluciones Pareto: {len(solutions)}"
        )

        print(
            f"Nodos explorados: {solver.explored}"
        )

        print(
            f"Podas realizadas: {solver.pruned}"
        )

        print(
            f"Rutas completas: "
            f"{solver.completed_routes}"
        )

        print(
            f"Tiempo: {solver.elapsed:.6f} segundos"
        )

        print(
            f"Limite alcanzado: {solver.timed_out}"
        )

        print(
            f"Busqueda discreta completa: "
            f"{solver.proven_exact}"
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

        print("\nMejor distancia:")

        print(
            f"Distancia: {best_distance.distance:.2f} m"
        )

        print(
            f"Riesgo: {best_distance.risk:.2f}"
        )

        print(
            f"Recargas: {best_distance.recharges}"
        )

        print("\nMenor riesgo:")

        print(
            f"Distancia: {best_risk.distance:.2f} m"
        )

        print(
            f"Riesgo: {best_risk.risk:.2f}"
        )

        print(
            f"Recargas: {best_risk.recharges}"
        )

        print("\nMenor numero de recargas:")

        print(
            f"Distancia: {best_recharges.distance:.2f} m"
        )

        print(
            f"Riesgo: {best_recharges.risk:.2f}"
        )

        print(
            f"Recargas: {best_recharges.recharges}"
        )

        print("\nRuta de menor distancia:")

        print(" -> ".join(best_distance.route))

        print("-" * 60)


if __name__ == "__main__":
    main()
