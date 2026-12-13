
import json
import random
from pathlib import Path


# Configuración general
CITY_SIZE = 1000
BATTERY_CAPACITY = 100
CONSUMPTION_PER_METER = 0.05
SEED = 42

OUTPUT_DIR = Path(__file__).resolve().parent / "instances"

# Número de destinos de cada escenario
INSTANCE_SIZES = [10, 15, 20, 25]


# Zonas de vuelo restringido
NO_FLY_ZONES = [
    {
        "id": "NF1",
        "vertices": [
            [150, 200],
            [300, 200],
            [300, 350],
            [150, 350]
        ]
    },
    {
        "id": "NF2",
        "vertices": [
            [650, 200],
            [800, 200],
            [800, 400],
            [650, 400]
        ]
    },
    {
        "id": "NF3",
        "vertices": [
            [400, 650],
            [600, 650],
            [600, 800],
            [400, 800]
        ]
    }
]


# Zonas sensibles que incrementan el riesgo
RISK_ZONES = [
    {"id": "R1", "x": 350, "y": 450,
     "radius": 120, "risk": 3},

    {"id": "R2", "x": 750, "y": 550,
     "radius": 150, "risk": 5},

    {"id": "R3", "x": 200, "y": 750,
     "radius": 100, "risk": 4}
]


# Almacén central
HUB = {
    "id": "H",
    "x": 500,
    "y": 500
}


# Estaciones de recarga
CHARGING_STATIONS = [
    {"id": "C1", "x": 100, "y": 100},
    {"id": "C2", "x": 900, "y": 100},
    {"id": "C3", "x": 900, "y": 900},
    {"id": "C4", "x": 100, "y": 900}
]


def inside_restricted_zone(x, y):
    """Comprueba si un punto está en una zona restringida rectangular."""

    for zone in NO_FLY_ZONES:
        vertices = zone["vertices"]

        min_x = min(v[0] for v in vertices)
        max_x = max(v[0] for v in vertices)

        min_y = min(v[1] for v in vertices)
        max_y = max(v[1] for v in vertices)

        if min_x <= x <= max_x and min_y <= y <= max_y:
            return True

    return False


def generate_destinations(n, rng):
    """Genera N destinos válidos y sin duplicados."""

    destinations = []

    occupied = {
        (HUB["x"], HUB["y"]),
        *((s["x"], s["y"]) for s in CHARGING_STATIONS)
    }

    while len(destinations) < n:

        x = rng.randint(0, CITY_SIZE)
        y = rng.randint(0, CITY_SIZE)

        if inside_restricted_zone(x, y):
            continue

        if (x, y) in occupied:
            continue

        destination = {
            "id": f"D{len(destinations) + 1}",
            "x": x,
            "y": y
        }

        destinations.append(destination)
        occupied.add((x, y))

    return destinations


def generate_instance(n):
    """Construye una instancia completa del problema."""

    rng = random.Random(SEED)

    instance = {
        "name": f"instance_{n}",
        "n_destinations": n,
        "seed": SEED,

        "city": {
            "width": CITY_SIZE,
            "height": CITY_SIZE
        },

        "drone": {
            "battery_capacity": BATTERY_CAPACITY,
            "consumption_per_meter": CONSUMPTION_PER_METER
        },

        "hub": HUB,
        "destinations": generate_destinations(n, rng),
        "charging_stations": CHARGING_STATIONS,
        "no_fly_zones": NO_FLY_ZONES,
        "risk_zones": RISK_ZONES
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    file_path = OUTPUT_DIR / f"instance_{n}.json"

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(instance, file, indent=4)

    print(f"Instancia generada: {file_path.name}")


def main():

    for n in INSTANCE_SIZES:
        generate_instance(n)

    print("\nTodas las instancias se han generado correctamente.")


if __name__ == "__main__":
    main()
