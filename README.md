
# Actividad 2 - Planificación multiobjetivo de rutas de drones

## 1. Descripción del proyecto

Este proyecto corresponde a la Actividad 2 de la asignatura Diseño Avanzado de Algoritmos del Bachelor en Informática de la Universidad UNIPRO.

El objetivo es resolver un problema de planificación de rutas de reparto mediante drones en entornos urbanos, considerando simultáneamente tres objetivos:

- Minimizar la distancia total recorrida.
- Minimizar el riesgo acumulado.
- Minimizar el número de recargas de batería.

Las rutas deben cumplir las siguientes restricciones:

- Comenzar y finalizar en el hub central.
- Visitar todos los destinos exactamente una vez.
- Evitar las zonas de vuelo restringido.
- Respetar la autonomía de la batería.
- Utilizar estaciones de recarga cuando sea necesario.

## 2. Algoritmos implementados

### Algoritmo A: Branch and Bound

Búsqueda recursiva mediante ramificación y acotación, utilizando técnicas de backtracking, poda multiobjetivo y cotas inferiores calculadas mediante un árbol de expansión mínima (MST).

La búsqueda es exacta dentro del modelo discreto de caminos considerados cuando finaliza completamente. Si alcanza el límite temporal, devuelve una aproximación a la frontera de Pareto.

### Algoritmo B: Heurística geométrica

Construcción de rutas mediante un grafo de visibilidad, el algoritmo de Dijkstra, una estrategia voraz de vecino más cercano y una búsqueda local mediante 2-opt.

Su objetivo es obtener soluciones de calidad con un coste computacional reducido.

### Algoritmo C: Simulated Annealing

Metaheurística basada en recocido simulado que utiliza operaciones de intercambio, inversión y reubicación de destinos.

Permite aceptar temporalmente soluciones de mayor coste mediante un mecanismo probabilístico para escapar de óptimos locales.

## 3. Modelo del escenario urbano

Los escenarios se representan mediante grafos ponderados y archivos JSON.

| Parámetro | Valor |
|---|---:|
| Dimensiones del escenario | 1000 x 1000 m |
| Capacidad de batería | 100 unidades |
| Consumo por metro | 0,05 unidades |
| Autonomía máxima teórica | 2000 m |
| Estaciones de recarga | 4 |
| Zonas restringidas | 3 |
| Zonas de riesgo | 3 |
| Puntos auxiliares de navegación | 12 |
| Número de destinos | 10, 15, 20 y 25 |

Estos parámetros corresponden a un modelo de simulación y no representan las especificaciones de un dron comercial.

## 4. Estructura del proyecto

```text
drone_route_optimization/
├── common/
│   ├── geometry.py
│   ├── graph.py
│   ├── visibility.py
│   ├── evaluator.py
│   ├── planner.py
│   ├── pareto.py
│   └── metrics.py
├── exact_bb/
│   └── solver.py
├── geo_heuristic/
│   └── solver.py
├── metaheuristic/
│   └── solver.py
├── instances/
│   ├── instance_10.json
│   ├── instance_15.json
│   └── instance_20.json
│   └── instance_25.json
├── tests/
│   ├── test_branch_bound.py
│   ├── test_geometry.py
│   ├── test_geo_heuristic.py
│   ├── test_graph.py
│   ├── test_metaheuristic.py
│   ├── test_metrics.py
│   ├── test_planner.py
│   └── test_visibility.py
├── results/
│   ├── environment.json
│   ├── normalization.json
│   ├── pareto_solutions.csv
│   ├── raw_results.csv
│   ├── raw_results.json
│   ├── summary.csv
│   └── summary.json
├── plots/
│   └── 22 gráficas (PNG y SVG)
├── main.py
├── benchmark.py
├── generate_instances.py
├── plot_results.py
├── requirements.txt
├── .gitignore
└── README.md
```

## 5. Requisitos e instalación

El proyecto se ha desarrollado y probado utilizando Python 3.15.2 sobre Windows 10 de 64 bits.

La única dependencia externa directa es Matplotlib, utilizada para la generación de gráficas.

Para instalar las dependencias:

```bash
python -m pip install -r requirements.txt
```

Los algoritmos de optimización utilizan exclusivamente módulos de la biblioteca estándar de Python.

## 6. Ejecución del proyecto

### Ejecutar los tres algoritmos

```bash
python main.py
```

### Ejecutar Branch and Bound

```bash
python main.py --algorithm bb --instance instances/instance_10.json
```

### Ejecutar la heurística geométrica

```bash
python main.py --algorithm geo --instance instances/instance_25.json
```

### Ejecutar Simulated Annealing

```bash
python main.py --algorithm sa --instance instances/instance_25.json --seed 42
```

### Parámetros disponibles

| Parámetro | Descripción |
|---|---|
| --instance | Archivo JSON del escenario |
| --algorithm | bb, geo, sa o all |
| --seed | Semilla aleatoria |
| --time-limit | Límite temporal por algoritmo |
| --output | Archivo JSON de salida |

Para consultar todas las opciones:

```bash
python main.py --help
```

Por defecto, los resultados se almacenan en `results/last_run.json`.

## 7. Generación de instancias

Las instancias pueden regenerarse mediante:

```bash
python generate_instances.py
```

Se utiliza una semilla fija para garantizar la reproducibilidad de los escenarios.

## 8. Experimentación

La configuración experimental utilizada es la siguiente:

| Parámetro | Configuración |
|---|---|
| Instancias | 4 |
| Algoritmos | 3 |
| Réplicas por algoritmo e instancia | 5 |
| Semillas | 42, 43, 44, 45 y 46 |
| Límite temporal del optimizador | 10 segundos |
| Ejecuciones de rendimiento | 60 |
| Ejecuciones de memoria | 60 |
| Total de ejecuciones | 120 |

Para reproducir el experimento completo:

```bash
python benchmark.py
```

Para realizar una comprobación rápida:

```bash
python benchmark.py --replicas 1 --sizes 10 --time-limit 2
```

La ejecución del benchmark sustituye los archivos de resultados anteriores.

Las mediciones de tiempo y memoria se realizan por separado para reducir la influencia de la instrumentación de memoria sobre el rendimiento temporal.

## 9. Métricas de evaluación

Las métricas utilizadas para comparar los algoritmos son:

- Tiempo de ejecución.
- Memoria pico.
- Hipervolumen dominado.
- Diversidad de la frontera de Pareto.
- Número de soluciones no dominadas.
- Distancia mínima encontrada.
- Riesgo mínimo encontrado.
- Número mínimo de recargas.

Se aplica una normalización Min-Max común para los tres algoritmos y las cinco réplicas de cada instancia.

El punto de referencia utilizado para calcular el hipervolumen es (1.1, 1.1, 1.1).

## 10. Resultados experimentales

### Tiempo medio de ejecución (segundos)

| Destinos | Branch and Bound | Geométrico | Simulated Annealing |
|---:|---:|---:|---:|
| 10 | 0.4210 | 0.3522 | 4.1687 |
| 15 | 10.0350 | 1.6449 | 7.1931 |
| 20 | 10.0502 | 3.6493 | 9.1186 |
| 25 | 10.0622 | 7.1400 | 10.0604 |

![Tiempo de ejecución](plots/execution_time.png)

### Hipervolumen medio

| Destinos | Branch and Bound | Geométrico | Simulated Annealing |
|---:|---:|---:|---:|
| 10 | 0.5529 | 0.5472 | 0.5427 |
| 15 | 1.1006 | 1.1643 | 1.1707 |
| 20 | 1.0276 | 1.3180 | 1.3197 |
| 25 | 1.0068 | 1.3137 | 1.3120 |

![Hipervolumen](plots/hypervolume.png)

### Diversidad de las soluciones

![Diversidad](plots/diversity.png)

### Memoria pico

![Memoria pico](plots/peak_memory.png)

### Comparación de las fronteras de Pareto

Instancia de 25 destinos:

![Fronteras de Pareto](plots/pareto_25.png)

Representación detallada con escalas independientes:

![Fronteras de Pareto detalladas](plots/pareto_25_detalle.png)

### Ejemplo de ruta optimizada

Ruta de menor distancia obtenida mediante la heurística geométrica para 25 destinos:

![Ruta optimizada](plots/route_GEO_25.png)

## 11. Generación de gráficas

Para generar las visualizaciones a partir de los resultados experimentales:

```bash
python plot_results.py
```

El programa genera 22 gráficas en formato PNG y SVG, incluyendo las métricas de rendimiento, las fronteras de Pareto y las representaciones de las rutas.

Las gráficas se almacenan en el directorio `plots/`.

## 12. Pruebas unitarias

El proyecto dispone de 71 pruebas unitarias que verifican las funciones geométricas, la construcción del grafo, las restricciones energéticas, el planificador, los algoritmos y las métricas.

Para ejecutar las pruebas:

```bash
python -m unittest discover -s tests -v
```

Todas las pruebas han finalizado satisfactoriamente en el entorno de desarrollo.

## 13. Limitaciones

- El modelo representa un entorno urbano bidimensional simulado.
- El consumo energético es proporcional a la distancia recorrida.
- No se consideran factores meteorológicos, altitud ni variaciones de carga útil.
- El conjunto de caminos alternativos está limitado por la discretización geométrica y las ponderaciones utilizadas.
- Branch and Bound no garantiza completar la búsqueda dentro del límite temporal establecido.
- Las técnicas heurísticas no garantizan la optimalidad global.
- La medición mediante tracemalloc registra las asignaciones de memoria rastreadas por Python y no la totalidad de la memoria del proceso.
- La instrumentación de memoria puede reducir el número de estados explorados dentro del presupuesto temporal.
- Las semillas permiten reproducir las secuencias pseudoaleatorias, aunque los límites temporales pueden introducir variaciones entre ejecuciones.

## 14. Conclusiones

Los resultados experimentales muestran que Branch and Bound resulta adecuado para instancias pequeñas en las que puede completar la búsqueda discreta.

La heurística geométrica presenta el mejor equilibrio general entre tiempo de ejecución y calidad de las soluciones en las condiciones analizadas.

Simulated Annealing permite explorar diferentes regiones del espacio de búsqueda y obtener soluciones competitivas mediante la aceptación probabilística de empeoramientos.

La optimización multiobjetivo permite identificar diferentes compromisos entre distancia, riesgo y número de recargas mediante el análisis de las fronteras de Pareto.

## 15. Autor

Miguel Ángel Rato Castillo

- Universidad: UNIPRO
- Titulación: Bachelor en Informática
- Asignatura: Diseño Avanzado de Algoritmos
- Actividad: Actividad 2
- Año: 2026
