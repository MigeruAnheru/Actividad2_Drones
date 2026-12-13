
from pathlib import Path
from time import perf_counter

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.planner import RoutePlanner


def main():

    for file_path in sorted(
        Path("instances").glob("*.json")
    ):

        graph = DroneGraph.from_json(file_path)

        visibility = VisibilityGraph(graph)

        planner = RoutePlanner(
            graph,
            visibility
        )

        start = perf_counter()

        result = planner.plan(
            graph.destinations,
            risk_weight=0.25,
            recharge_weight=200.0
        )

        elapsed = perf_counter() - start

        print(f"\nInstancia: {file_path.name}")
        print(f"Ruta viable: {result.feasible}")

        if result.feasible:

            print(
                f"Distancia: "
                f"{result.distance:.2f} m"
            )

            print(
                f"Riesgo: {result.risk:.2f}"
            )

            print(
                f"Recargas: {result.recharges}"
            )

            print(
                f"Bateria restante: "
                f"{result.remaining_battery:.2f}%"
            )

            print(
                f"Ruta: {' -> '.join(result.route)}"
            )

        else:

            print(f"Motivo: {result.reason}")

        print(f"Tiempo: {elapsed:.6f} segundos")

        print(
            f"Caminos almacenados: "
            f"{len(planner.path_cache)}"
        )


if __name__ == "__main__":
    main()
