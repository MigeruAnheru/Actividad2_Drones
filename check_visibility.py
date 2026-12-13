
from pathlib import Path

from common.graph import DroneGraph
from common.visibility import VisibilityGraph


def main():

    for file_path in sorted(
        Path("instances").glob("*.json")
    ):

        graph = DroneGraph.from_json(file_path)

        visibility = VisibilityGraph(graph)

        direct_paths = 0
        alternative_paths = 0
        unreachable = 0
        over_capacity = 0

        for origin in graph.nodes:

            for target in graph.nodes:

                if origin == target:
                    continue

                if graph.get_edge(origin, target):
                    direct_paths += 1
                    continue

                path = visibility.shortest_path(
                    origin, target
                )

                if path is None:
                    unreachable += 1
                    continue

                cost = visibility.path_cost(path)

                if cost.battery > graph.battery_capacity:

                    over_capacity += 1

                else:

                    alternative_paths += 1

        print(f"\nInstancia: {file_path.name}")
        print(f"Puntos auxiliares: {len(visibility.waypoints)}")
        print(f"Vertices totales: {len(visibility.nodes)}")
        print(f"Trayectos directos: {direct_paths}")
        print(f"Caminos alternativos: {alternative_paths}")
        print(f"Sin conexion geometrica: {unreachable}")
        print(f"Superan autonomia: {over_capacity}")


if __name__ == "__main__":
    main()
