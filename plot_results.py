import csv
import json

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from matplotlib.patches import Polygon, Circle, Patch
from matplotlib.lines import Line2D
from matplotlib.colors import BoundaryNorm

from common.graph import DroneGraph
from common.visibility import VisibilityGraph
from common.metrics import non_dominated_points

BASE_DIR = Path(__file__).resolve().parent

RESULTS_DIR = BASE_DIR / "results"
PLOTS_DIR = BASE_DIR / "plots"
INSTANCES_DIR = BASE_DIR / "instances"

ALGORITHMS = {
    "BB": "Branch and Bound",
    "GEO": "Heurística geométrica",
    "SA": "Simulated Annealing"
}

COLORS = {
    "BB": "#2563eb",
    "GEO": "#16a34a",
    "SA": "#ea580c"
}

MARKERS = {
    "BB": "o",
    "GEO": "s",
    "SA": "^"
}

SIZES = [10, 15, 20, 25]

plt.rcParams.update({
    "font.size": 11,
    "axes.titlesize": 15,
    "axes.labelsize": 12,
    "legend.fontsize": 10,
    "figure.titlesize": 18
})


def load_summary():
    with (RESULTS_DIR / "summary.csv").open(encoding="utf-8-sig") as file:
        return list(csv.DictReader(file, delimiter=";"))


def load_raw_results():
    with (RESULTS_DIR / "raw_results.json").open(encoding="utf-8") as file:
        return json.load(file)


def save_figure(fig, name):
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    if not fig.get_constrained_layout():
        fig.tight_layout()

    for extension in ("png", "svg"):
        fig.savefig(PLOTS_DIR / f"{name}.{extension}", dpi=300, bbox_inches="tight")

    plt.close(fig)
    print(f"Grafica generada: {name}")


def plot_metric(
    summary,
    metric,
    title,
    ylabel,
    filename,
    logarithmic=False,
    maximum=None,
    integer_y=False,
    reference_line=None,
    reference_label=None,
    show_std=True
):
    fig, ax = plt.subplots(figsize=(8.4, 5.2))

    for algorithm, label in ALGORITHMS.items():
        rows = sorted(
            [row for row in summary if row["algorithm"] == algorithm],
            key=lambda row: int(row["n_destinations"])
        )

        x = [int(row["n_destinations"]) for row in rows]
        y = [float(row[f"{metric}_mean"]) for row in rows]
        errors = [float(row[f"{metric}_std"]) for row in rows]

        if show_std:
            lower = [
                max(value - error, 1e-6 if logarithmic else 0)
                for value, error in zip(y, errors)
            ]
            upper = [value + error for value, error in zip(y, errors)]

            ax.fill_between(
                x,
                lower,
                upper,
                color=COLORS[algorithm],
                alpha=0.12,
                linewidth=0
            )

        ax.plot(
            x,
            y,
            label=label,
            color=COLORS[algorithm],
            marker=MARKERS[algorithm],
            linewidth=2.4,
            markersize=9
        )

    if reference_line is not None:
        ax.axhline(
            reference_line,
            color="gray",
            linestyle="--",
            linewidth=1.2,
            label=reference_label
        )

    ax.set_title(title)
    ax.set_xlabel("Número de destinos")
    ax.set_ylabel(ylabel)
    ax.set_xticks(SIZES)

    if logarithmic:
        ax.set_yscale("log")
    else:
        ax.set_ylim(bottom=0)

    if maximum is not None:
        ax.set_ylim(top=maximum)

    if integer_y:
        ax.yaxis.set_major_locator(mticker.MaxNLocator(integer=True))

    ax.grid(True, linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)
    ax.legend()

    if show_std:
        ax.text(
            0.99,
            0.02,
            "Banda semitransparente = ± desviación estándar",
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=8,
            color="dimgray",
            bbox=dict(facecolor="white", alpha=0.75, edgecolor="lightgray")
        )

    save_figure(fig, filename)


def plot_pareto(records, n):
    """Fronteras combinadas por algoritmo, con recargas codificadas por color."""
    fronts = {}
    for algorithm in ALGORITHMS:
        fronts[algorithm] = sorted(non_dominated_points([
            (s['distance'], s['risk'], s['recharges'])
            for record in records
            if record['n_destinations'] == n and record['algorithm'] == algorithm
            for s in record['solutions'] if s['feasible']
        ]))

    all_points = [p for front in fronts.values() for p in front]
    if not all_points:
        return

    # Misma escala de recargas para todos los paneles y ambas versiones.
    low = min(p[2] for p in all_points)
    high = max(p[2] for p in all_points)
    cmap = plt.get_cmap('viridis', high - low + 1)
    norm = BoundaryNorm([i - 0.5 for i in range(low, high + 2)], cmap.N)

    for shared, suffix, subtitle in (
        (True, '', 'Escalas comunes para comparar algoritmos'),
        (False, '_detalle', 'Escalas independientes: detalle de cada algoritmo')
    ):
        fig, axes = plt.subplots(1, 3, figsize=(15, 5.7),
                                 sharex=shared, sharey=shared, layout='constrained')
        fig.suptitle(f'Fronteras de Pareto · {n} destinos\n{subtitle}', fontsize=15)

        for ax, (algorithm, label) in zip(axes, ALGORITHMS.items()):
            points = fronts[algorithm]
            ax.set_title(label, fontsize=12)
            ax.set_xlabel('Distancia (m)')
            ax.set_ylabel('Riesgo acumulado')
            ax.tick_params(axis='both', labelleft=True, labelbottom=True, labelsize=9)
            ax.ticklabel_format(style='plain', useOffset=False)
            ax.xaxis.set_major_locator(mticker.MaxNLocator(5))
            ax.yaxis.set_major_locator(mticker.MaxNLocator(6))
            ax.grid(True, linestyle='--', alpha=0.25)
            ax.set_axisbelow(True)
            ax.margins(x=0.10, y=0.12)
            if not points:
                ax.text(.5, .5, 'Sin soluciones', transform=ax.transAxes, ha='center')
                continue

            ax.scatter([p[0] for p in points], [p[1] for p in points],
                       c=[p[2] for p in points], cmap=cmap, norm=norm,
                       s=34, marker='o', edgecolors='#333333', linewidths=.45,
                       alpha=.95, zorder=3)
            best_distance = min(points, key=lambda p: (p[0], p[1], p[2]))
            best_risk = min(points, key=lambda p: (p[1], p[0], p[2]))
            ax.scatter(best_distance[0], best_distance[1], s=85,
                       facecolors='none', edgecolors='black', linewidths=1.2, zorder=4)
            ax.scatter(best_risk[0], best_risk[1], s=55, marker='x',
                       color='#666666', linewidths=1.7, zorder=5)

        sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
        sm.set_array([])
        cb = fig.colorbar(sm, ax=axes, orientation='horizontal',
                          shrink=.65, aspect=40, pad=.09,
                          ticks=list(range(low, high + 1)), drawedges=True)
        cb.set_label('Número de recargas · mismo color en los tres algoritmos')
        cb.ax.set_title('Anillo negro: mínima distancia   ·   X gris: mínimo riesgo', fontsize=10, pad=9)
        save_figure(fig, f'pareto_{n}{suffix}')


def plot_route(records, n, algorithm):
    candidates = [
        solution
        for record in records
        if record["n_destinations"] == n and record["algorithm"] == algorithm
        for solution in record["solutions"]
        if solution["feasible"]
    ]

    if not candidates:
        return

    best = min(
        candidates,
        key=lambda solution: (
            solution["distance"],
            solution["risk"],
            solution["recharges"]
        )
    )

    graph = DroneGraph.from_json(INSTANCES_DIR / f"instance_{n}.json")
    visibility = VisibilityGraph(graph)

    fig, ax = plt.subplots(figsize=(10.5, 8.0))

    for zone in graph.no_fly_zones:
        polygon = Polygon(
            zone["vertices"],
            closed=True,
            facecolor="#ef4444",
            edgecolor="#b91c1c",
            alpha=0.25
        )
        ax.add_patch(polygon)

    for zone in graph.risk_zones:
        circle = Circle(
            (zone["x"], zone["y"]),
            zone["radius"],
            facecolor="#eab308",
            edgecolor="#ca8a04",
            alpha=0.18
        )
        ax.add_patch(circle)

    for node in graph.destinations:
        x, y = graph.nodes[node]
        ax.scatter(x, y, color="#2563eb", s=40, zorder=5)
        ax.annotate(
            node,
            (x, y),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8,
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.65, pad=0.2)
        )

    for node in graph.charging_stations:
        x, y = graph.nodes[node]
        ax.scatter(x, y, color="#16a34a", marker="s", s=90, zorder=5)
        ax.annotate(
            node,
            (x, y),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=9,
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.65, pad=0.2)
        )

    x, y = graph.nodes[graph.hub]
    ax.scatter(x, y, color="#9333ea", marker="*", s=220, zorder=6)
    ax.annotate(
        "Hub",
        (x, y),
        xytext=(8, 8),
        textcoords="offset points",
        fontsize=11,
        bbox=dict(facecolor="white", edgecolor="none", alpha=0.75, pad=0.3)
    )

    for node in visibility.waypoints:
        x, y = visibility.nodes[node]
        ax.scatter(x, y, color="gray", s=12, alpha=0.35)

    coordinates = [visibility.nodes[node] for node in best["route"]]

    ax.plot(
        [point[0] for point in coordinates],
        [point[1] for point in coordinates],
        color=COLORS[algorithm],
        linewidth=2.0,
        alpha=0.9,
        zorder=4
    )

    step = 1 if len(coordinates) <= 18 else 2

    for index, (a, b) in enumerate(zip(coordinates, coordinates[1:])):
        if index % step != 0:
            continue

        ax.annotate(
            "",
            xy=b,
            xytext=a,
            arrowprops={
                "arrowstyle": "->",
                "color": COLORS[algorithm],
                "lw": 1.2,
                "alpha": 0.75,
                "shrinkA": 8,
                "shrinkB": 8
            }
        )

    ax.set_title(f"{ALGORITHMS[algorithm]} - {n} destinos")
    ax.set_xlabel("Coordenada X (m)")
    ax.set_ylabel("Coordenada Y (m)")
    ax.set_xlim(0, 1000)
    ax.set_ylim(0, 1000)
    ax.set_aspect("equal")
    ax.grid(True, linestyle="--", alpha=0.25)
    ax.set_axisbelow(True)

    summary_text = (
        f"Distancia: {best['distance']:.2f} m\n"
        f"Riesgo: {best['risk']:.2f}\n"
        f"Recargas: {best['recharges']}"
    )

    ax.text(
        1.03, 0.98,
        summary_text,
        transform=ax.transAxes,
        va="top",
        ha="left",
        bbox=dict(facecolor="white", alpha=0.85, edgecolor="lightgray")
    )

    legend_handles = [
        Line2D([0], [0], marker="o", color="w",
               markerfacecolor="#2563eb", markeredgecolor="#2563eb",
               markersize=7, label="Destino"),
        Line2D([0], [0], marker="s", color="w",
               markerfacecolor="#16a34a", markeredgecolor="#16a34a",
               markersize=8, label="Estación de recarga"),
        Line2D([0], [0], marker="*", color="w",
               markerfacecolor="#9333ea", markeredgecolor="#9333ea",
               markersize=12, label="Hub"),
        Line2D([0], [0], color=COLORS[algorithm],
               linewidth=2.0, label="Ruta"),
        Line2D([0], [0], marker="o", linestyle="none", color="gray",
               markersize=4, label="Punto auxiliar"),
        Patch(facecolor="#ef4444", edgecolor="#b91c1c",
              alpha=0.25, label="Zona restringida"),
        Patch(facecolor="#eab308", edgecolor="#ca8a04",
              alpha=0.18, label="Zona de riesgo")
    ]

    ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(1.02, 0.76),
        framealpha=0.95
    )

    save_figure(fig, f"route_{algorithm}_{n}")



def main():
    summary = load_summary()
    records = load_raw_results()

    plot_metric(
        summary,
        "time_seconds",
        "Tiempo total medio de resolución",
        "Tiempo (s) - escala logarítmica",
        "execution_time",
        logarithmic=True
    )

    plot_metric(
        summary,
        "peak_memory_mib",
        "Memoria pico media",
        "Memoria (MiB)",
        "peak_memory"
    )

    plot_metric(
        summary,
        "hypervolume",
        "Hipervolumen dominado",
        "Hipervolumen normalizado",
        "hypervolume",
        maximum=1.4,
        reference_line=1.331,
        reference_label="Máximo teórico"
    )

    plot_metric(
        summary,
        "diversity",
        "Diversidad de la frontera de Pareto",
        "Distancia media normalizada",
        "diversity"
    )

    plot_metric(
        summary,
        "pareto_size",
        "Número medio de soluciones Pareto",
        "Número de soluciones",
        "pareto_size",
        integer_y=True
    )

    plot_metric(
        summary,
        "best_distance",
        "Mejor distancia media por réplica",
        "Distancia (m)",
        "best_distance"
    )

    plot_metric(
        summary,
        "best_risk",
        "Menor riesgo medio por réplica",
        "Riesgo acumulado",
        "best_risk"
    )

    plot_metric(
        summary,
        "best_recharges",
        "Menor número medio de recargas",
        "Recargas",
        "best_recharges",
        integer_y=True
    )

    for n in SIZES:
        plot_pareto(records, n)

    for algorithm in ALGORITHMS:
        for n in (10, 25):
            plot_route(records, n, algorithm)

    print("\nTodas las gráficas generadas.")
    print(f"Directorio: {PLOTS_DIR}")


if __name__ == "__main__":
    main()
