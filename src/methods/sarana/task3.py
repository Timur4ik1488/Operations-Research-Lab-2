"""Задание 3 (Сарана, Команда 1): Алгоритм Дейкстры — логика, трассировка, пресеты и космическая сцена."""

from __future__ import annotations

from collections import deque
import heapq
import math
from pathlib import Path
import random
import time
from typing import Any, Optional, Sequence, Union

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QGraphicsItem,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStyleOptionGraphicsItem,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.core.graph_io import (
    VertexRef,
    build_graph_from_edge_tuples,
    load_graph_from_csv_file,
    load_graph_from_json_file,
    parse_edge_list_lines,
    parse_graph_csv,
    parse_graph_json,
)
from src.core.problem import (
    BenchmarkPoint,
    DijkstraImpl,
    DijkstraResult,
    DijkstraTask,
    Edge,
    ExperimentResult,
    GraphData,
)
from src.core.validation import validate_dijkstra_task
from src.ui.graph_input_dialog import ManualGraphDialog, load_graph_via_file_dialog
from src.ui.scene_base import EdgeState, NodeShape, SpaceEdgeItem, SpaceScene, VertexState

AUTHOR = "Сарана"
TASK_TYPE = "dijkstra"

THEORY_NOTES = """\
1. ПОСТАНОВКА ЗАДАЧИ О КРАТЧАЙШИХ ПУТЯХ ОТ ОДНОГО ИСТОЧНИКА
Пусть задан взвешенный граф G = (V, E) с неотрицательной весовой функцией c(u, v) >= 0 и источником s.
2. АЛГОРИТМ ДЕЙКСТРЫ
- Для каждой вершины v поддерживаются оценка l[v] (l[s] = 0, l[v] = +∞) и предок ftr[v].
- На каждом шаге из непосещённых вершин извлекается u с минимальной оценкой l[u] и релаксируются её исходящие дуги.
3. СРАВНЕНИЕ РЕАЛИЗАЦИЙ
- Наивная реализация O(V²): линейный поиск минимума за O(V) на каждой из V итераций.
- Двоичная куча O((V + E) log V): существенно быстрее на больших разреженных графах (E = 2V, 5V, 10V).\
"""


# ==============================================================================
# 1. ЛОГИКА АЛГОРИТМА ДЕЙКСТРЫ (ИЗ ВАРИАНТА САРАНЫ)
# ==============================================================================


def dijkstra_heap(num_vertices: int, adj: list[list[tuple[int, float]]], start: int) -> tuple[list[float], list[int]]:
    """Алгоритм Дейкстры с приоритетной очередью (двоичная куча heapq). O((V + E) log V)."""
    inf = float("inf")
    dist = [inf] * num_vertices
    parent = [-1] * num_vertices
    dist[start] = 0.0
    pq: list[tuple[float, int]] = [(0.0, start)]

    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue  # Ленивое удаление устаревших записей
        for v, weight in adj[u]:
            nd = d + weight
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(pq, (nd, v))
    return dist, parent


def dijkstra_naive(num_vertices: int, adj: list[list[tuple[int, float]]], start: int) -> tuple[list[float], list[int]]:
    """Наивная реализация алгоритма Дейкстры с линейным поиском минимума. O(V^2)."""
    inf = float("inf")
    dist = [inf] * num_vertices
    parent = [-1] * num_vertices
    visited = [False] * num_vertices
    dist[start] = 0.0

    for _ in range(num_vertices):
        u = -1
        min_d = inf
        for i in range(num_vertices):
            if not visited[i] and dist[i] < min_d:
                min_d = dist[i]
                u = i
        if u == -1 or min_d == inf:
            break
        visited[u] = True
        for v, weight in adj[u]:
            if not visited[v]:
                nd = min_d + weight
                if nd < dist[v]:
                    dist[v] = nd
                    parent[v] = u
    return dist, parent


def restore_path(parent: list[int], start: int, target: int) -> list[int]:
    """Восстановление кратчайшего пути от start до target по массиву предшественников."""
    if start == target:
        return [start]
    if target < 0 or target >= len(parent) or parent[target] == -1:
        return []
    path: list[int] = []
    curr = target
    while curr != -1:
        path.append(curr)
        if curr == start:
            break
        curr = parent[curr]
    path.reverse()
    return path if path and path[0] == start else []


def dijkstra_trace(
    num_vertices: int,
    adj: list[list[tuple[int, float]]],
    start: int,
    labels: list[str],
) -> list[dict[str, Any]]:
    """Пошаговая трассировка итераций алгоритма Дейкстры для визуализации."""
    inf = float("inf")
    dist = [inf] * num_vertices
    parent = [-1] * num_vertices
    visited: set[int] = set()
    dist[start] = 0.0
    pq: list[tuple[float, int]] = [(0.0, start)]

    steps: list[dict[str, Any]] = [
        {
            "step": 0,
            "title": f"Шаг 0: Инициализация (источник s = {labels[start]})",
            "log": f"[{AUTHOR}] Старт в {labels[start]}: l[{labels[start]}] = 0, остальные l[v] = ∞.",
            "current": None,
            "relaxed_edges": [],
            "visited": set(),
            "dist": dist.copy(),
            "parent": parent.copy(),
            "pq": [(0.0, start)],
        }
    ]

    step_num = 0
    while pq:
        d, u = heapq.heappop(pq)
        if u in visited or d > dist[u]:
            continue
        visited.add(u)
        step_num += 1
        relaxed: list[tuple[int, int]] = []
        log_parts: list[str] = []

        for v, w in adj[u]:
            if v not in visited:
                if d + w < dist[v]:
                    old_str = "∞" if dist[v] == inf else f"{dist[v]:g}"
                    dist[v] = d + w
                    parent[v] = u
                    heapq.heappush(pq, (dist[v], v))
                    relaxed.append((u, v))
                    log_parts.append(f"{labels[u]}→{labels[v]}: {old_str}→{dist[v]:g}")

        pq_clean = sorted([(dist[x], x) for x in range(num_vertices) if x not in visited and dist[x] < inf])
        log_msg = f"[{AUTHOR}] Шаг {step_num}: узел {labels[u]} (l={d:g})."
        if log_parts:
            log_msg += " Релаксация: " + ", ".join(log_parts) + "."
        else:
            log_msg += " Улучшений нет."

        steps.append(
            {
                "step": step_num,
                "title": f"Шаг {step_num}: Обработка {labels[u]} (l = {d:g})",
                "log": log_msg,
                "current": u,
                "relaxed_edges": relaxed,
                "visited": visited.copy(),
                "dist": dist.copy(),
                "parent": parent.copy(),
                "pq": pq_clean,
            }
        )

    steps.append(
        {
            "step": step_num + 1,
            "title": f"Финал: Дерево кратчайших путей из {labels[start]} построено",
            "log": f"[{AUTHOR}] Финал: дерево кратчайших путей из {labels[start]} построено.",
            "current": None,
            "relaxed_edges": [],
            "visited": visited.copy(),
            "dist": dist.copy(),
            "parent": parent.copy(),
            "pq": [],
        }
    )
    return steps


def generate_random_directed_graph(V: int, E: int, seed: int = 42) -> list[list[tuple[int, float]]]:
    """Генерирует связный от вершины 0 случайный взвешенный орграф с V вершинами и E рёбрами."""
    rng = random.Random(seed)
    adj: list[list[tuple[int, float]]] = [[] for _ in range(V)]
    edges_set: set[tuple[int, int]] = set()

    for i in range(1, V):
        u = rng.randint(0, i - 1)
        w = float(rng.randint(1, 100))
        adj[u].append((i, w))
        edges_set.add((u, i))

    max_possible = V * (V - 1)
    target_e = min(E, max_possible)
    while len(edges_set) < target_e:
        u = rng.randint(0, V - 1)
        v = rng.randint(0, V - 1)
        if u != v and (u, v) not in edges_set:
            w = float(rng.randint(1, 100))
            adj[u].append((v, w))
            edges_set.add((u, v))
    return adj


def generate_random_graph_data(V: int, E: int, seed: int = 42, *, directed: bool = True) -> GraphData:
    """Генерирует GraphData для визуализации и решения Дейкстры."""
    rng = random.Random(seed)
    edges: list[Edge] = []
    edges_set: set[tuple[int, int]] = set()

    for i in range(1, V):
        u = rng.randint(0, i - 1)
        w = float(rng.randint(1, 15))
        edges.append({"u": u, "v": i, "weight": w})
        edges_set.add((u, i) if directed else (min(u, i), max(u, i)))

    max_possible = V * (V - 1) if directed else V * (V - 1) // 2
    target_e = min(E, max_possible)
    while len(edges) < target_e:
        u = rng.randint(0, V - 1)
        v = rng.randint(0, V - 1)
        if u == v:
            continue
        key = (u, v) if directed else (min(u, v), max(u, v))
        if key not in edges_set:
            edges_set.add(key)
            edges.append({"u": u, "v": v, "weight": float(rng.randint(1, 15))})

    return {
        "num_vertices": V,
        "edges": edges,
        "directed": directed,
        "weighted": True,
        "vertex_labels": [str(i) for i in range(V)],
    }


def build_adj_from_graph(graph: GraphData) -> list[list[tuple[int, float]]]:
    """Строит списки смежности (сосед, вес) из GraphData."""
    n = graph["num_vertices"]
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    directed = graph["directed"]
    for edge in graph["edges"]:
        u, v, w = edge["u"], edge["v"], float(edge["weight"])
        adj[u].append((v, w))
        if not directed:
            adj[v].append((u, w))
    return adj


def solve_dijkstra(task: DijkstraTask) -> DijkstraResult:
    """Решает задание 3: куча и/или наивная реализация + трассировка."""
    errors = validate_dijkstra_task(task)
    if errors:
        return {
            "status": "error",
            "source": task["source"],
            "distances": {},
            "predecessors": {},
            "paths": {},
            "target_path": None,
            "heap_time_ms": None,
            "naive_time_ms": None,
            "steps": [],
            "message": "; ".join(errors),
        }

    graph = task["graph"]
    n = graph["num_vertices"]
    source = task["source"]
    target = task.get("target")
    impl = task["implementation"]
    labels = graph.get("vertex_labels") or [str(i) for i in range(n)]
    adj = build_adj_from_graph(graph)

    dist_heap: Optional[list[float]] = None
    parent_heap: Optional[list[int]] = None
    dist_naive: Optional[list[float]] = None
    parent_naive: Optional[list[int]] = None
    heap_time_ms: Optional[float] = None
    naive_time_ms: Optional[float] = None

    if impl in ("heap", "both"):
        t0 = time.perf_counter()
        dist_heap, parent_heap = dijkstra_heap(n, adj, source)
        heap_time_ms = (time.perf_counter() - t0) * 1000.0

    if impl in ("naive", "both"):
        t0 = time.perf_counter()
        dist_naive, parent_naive = dijkstra_naive(n, adj, source)
        naive_time_ms = (time.perf_counter() - t0) * 1000.0

    dist = dist_heap if dist_heap is not None else (dist_naive or [])
    parent = parent_heap if parent_heap is not None else (parent_naive or [])

    distances = {i: dist[i] for i in range(n)}
    predecessors = {i: (None if parent[i] == -1 else parent[i]) for i in range(n)}
    paths = {i: restore_path(parent, source, i) for i in range(n) if dist[i] < float("inf")}
    target_path = restore_path(parent, source, target) if target is not None else None
    steps = dijkstra_trace(n, adj, source, labels)

    return {
        "status": "ok",
        "source": source,
        "distances": distances,
        "predecessors": predecessors,
        "paths": paths,
        "target_path": target_path,
        "heap_time_ms": heap_time_ms,
        "naive_time_ms": naive_time_ms,
        "steps": steps,
        "message": "Кратчайшие пути успешно найдены.",
    }


# ==============================================================================
# 2. ПРЕСЕТЫ ГРАФОВ И ПРИКЛАДНЫХ МОДЕЛЕЙ ИЗ ВАРИАНТА САРАНЫ
# ==============================================================================


PRESET_GRAPHS: dict[str, dict[str, Any]] = {
    "dir_book": {
        "name": "Граф 1: Орграф из методички (1..5)",
        "directed": True,
        "labels": ["1", "2", "3", "4", "5"],
        "edges": [
            (0, 1, 2), (0, 2, 7), (0, 3, 4), (0, 4, 6),
            (1, 2, 4), (1, 3, 1), (1, 4, 2),
            (3, 1, 2), (3, 4, 1),
            (4, 2, 1),
        ],
        "pos": {0: (0.14, 0.50), 1: (0.45, 0.22), 2: (0.84, 0.22), 3: (0.45, 0.78), 4: (0.84, 0.78)},
        "default_s": 0,
        "default_t": 2,
    },
    "undir_pres": {
        "name": "Граф 2: Неорграф из презентации (A..F)",
        "directed": False,
        "labels": ["A", "B", "C", "D", "E", "F"],
        "edges": [
            (0, 1, 5), (0, 2, 6),
            (1, 2, 3), (1, 3, 7), (1, 4, 2), (1, 5, 10),
            (2, 4, 7), (3, 5, 2), (4, 5, 4),
        ],
        "pos": {0: (0.12, 0.52), 1: (0.38, 0.24), 2: (0.38, 0.80), 3: (0.68, 0.18), 4: (0.68, 0.82), 5: (0.89, 0.50)},
        "default_s": 0,
        "default_t": 5,
    },
    "custom_rnd": {
        "name": "Граф 3: Взвешенный орграф (7 вершин)",
        "directed": True,
        "labels": ["V1", "V2", "V3", "V4", "V5", "V6", "V7"],
        "edges": [
            (0, 1, 3), (0, 2, 8), (1, 2, 2), (1, 3, 6),
            (2, 3, 1), (2, 4, 7), (3, 4, 2), (3, 5, 5),
            (4, 5, 2), (4, 6, 9), (5, 6, 3),
        ],
        "pos": {0: (0.10, 0.50), 1: (0.30, 0.22), 2: (0.30, 0.78), 3: (0.55, 0.50), 4: (0.72, 0.22), 5: (0.72, 0.78), 6: (0.91, 0.50)},
        "default_s": 0,
        "default_t": 6,
    },
    "ospf": {
        "name": "Применение 1: Маршрутизация OSPF (cost)",
        "directed": False,
        "labels": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"],
        "sublabels": ["Москва", "Тверь", "СПб", "Нижний", "Казань", "Самара", "Екб", "Новосиб"],
        "edges": [
            (0, 1, 1), (1, 2, 1), (0, 2, 10),
            (0, 3, 2), (3, 4, 2), (0, 5, 5),
            (4, 6, 1), (5, 6, 4), (2, 6, 5),
            (6, 7, 1), (5, 7, 10),
        ],
        "pos": {0: (0.10, 0.50), 1: (0.30, 0.18), 2: (0.56, 0.18), 3: (0.30, 0.52), 4: (0.52, 0.52), 5: (0.38, 0.84), 6: (0.73, 0.45), 7: (0.91, 0.50)},
        "default_s": 0,
        "default_t": 7,
    },
    "gps": {
        "name": "Применение 2: GPS-навигация (мин)",
        "directed": False,
        "labels": ["0", "1", "2", "3", "4", "5", "6"],
        "sublabels": ["Универ", "Центр", "Проспект", "Вокзал", "Мост", "Технопарк", "Аэропорт"],
        "edges": [
            (0, 1, 18), (0, 2, 7), (2, 1, 6), (2, 4, 8),
            (1, 3, 9), (3, 6, 14), (4, 5, 6), (5, 6, 7), (1, 5, 15),
        ],
        "pos": {0: (0.10, 0.50), 1: (0.36, 0.22), 2: (0.36, 0.78), 3: (0.64, 0.22), 4: (0.56, 0.78), 5: (0.74, 0.62), 6: (0.91, 0.42)},
        "default_s": 0,
        "default_t": 6,
    },
}


def preset_to_task(key: str = "undir_pres") -> DijkstraTask:
    preset = PRESET_GRAPHS[key]
    edges: list[Edge] = [{"u": u, "v": v, "weight": float(w)} for u, v, w in preset["edges"]]
    graph: GraphData = {
        "num_vertices": len(preset["labels"]),
        "edges": edges,
        "directed": bool(preset["directed"]),
        "weighted": True,
        "vertex_labels": list(preset["labels"]),
    }
    return {
        "graph": graph,
        "source": int(preset["default_s"]),
        "target": int(preset["default_t"]),
        "implementation": "both",
    }


def get_sample_task() -> DijkstraTask:
    """Возвращает стартовый граф (неорграф из презентации)."""
    return preset_to_task("undir_pres")


def run_benchmark(
    v_sizes: tuple[int, ...] = (100, 500, 1000, 2500),
    multipliers: tuple[int, ...] = (2, 5, 10),
) -> ExperimentResult:
    """Реальный эксперимент: сравнение двоичной кучи и наивного O(V²) на E = 2V, 5V, 10V."""
    points: list[BenchmarkPoint] = []

    for v in v_sizes:
        repeats = 12 if v <= 100 else (4 if v <= 1000 else 1)
        for m in multipliers:
            e = m * v
            adj = generate_random_directed_graph(v, e, seed=1000 + v + e)

            t0 = time.perf_counter()
            dh: list[float] = []
            for _ in range(repeats):
                dh, _ = dijkstra_heap(v, adj, 0)
            t_heap = ((time.perf_counter() - t0) / repeats) * 1000.0

            t0 = time.perf_counter()
            dn: list[float] = []
            for _ in range(repeats):
                dn, _ = dijkstra_naive(v, adj, 0)
            t_naive = ((time.perf_counter() - t0) / repeats) * 1000.0

            assert dh == dn, f"Расхождения в расстояниях при V={v}, E={e}"

            points.append(
                {
                    "algorithm": "Heap",
                    "num_vertices": v,
                    "num_edges": e,
                    "elapsed_ms": round(t_heap, 4),
                    "density_label": f"E={m}V",
                    "iterations": None,
                }
            )
            points.append(
                {
                    "algorithm": "Naive",
                    "num_vertices": v,
                    "num_edges": e,
                    "elapsed_ms": round(t_naive, 4),
                    "density_label": f"E={m}V",
                    "iterations": None,
                }
            )

    return {
        "task_type": TASK_TYPE,
        "points": points,
        "summary": "Сарана: двоичная куча O((V+E)log V) кратно быстрее наивной O(V²) на разреженных графах.",
    }


run_stub = solve_dijkstra
run_benchmark_stub = run_benchmark


def _resolve_dijkstra_vertex(ref: VertexRef, labels: list[str], name: str) -> int:
    if isinstance(ref, str):
        if ref in labels:
            return labels.index(ref)
        if ref.isdigit() and 0 <= int(ref) < len(labels):
            return int(ref)
        raise ValueError(f"Вершина '{ref}' для параметра '{name}' не найдена в графе.")
    return int(ref)


def build_manual_dijkstra_task(
    edges: Union[str, Sequence[tuple[VertexRef, VertexRef, float]]],
    *,
    directed: bool = True,
    vertex_labels: Optional[Sequence[str]] = None,
    num_vertices: Optional[int] = None,
    source: VertexRef = 0,
    target: Optional[VertexRef] = None,
    implementation: DijkstraImpl = "both",
) -> DijkstraTask:
    """Создаёт и валидирует DijkstraTask из ручного списка рёбер или текста."""
    parsed = (
        parse_edge_list_lines(edges, default_weight=1.0, weighted=True)
        if isinstance(edges, str)
        else edges
    )
    graph = build_graph_from_edge_tuples(
        parsed,
        directed=directed,
        weighted=True,
        vertex_labels=vertex_labels,
        num_vertices=num_vertices,
    )
    n = graph["num_vertices"]
    labels = list(graph.get("vertex_labels") or [str(i) for i in range(n)])
    s_idx = _resolve_dijkstra_vertex(source, labels, "source")
    t_idx: Optional[int]
    if target is None:
        t_idx = n - 1 if n > 1 else 0
    else:
        t_idx = _resolve_dijkstra_vertex(target, labels, "target")

    task: DijkstraTask = {
        "graph": graph,
        "source": s_idx,
        "target": t_idx,
        "implementation": implementation,
    }
    errors = validate_dijkstra_task(task)
    if n == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")
    if errors:
        raise ValueError("; ".join(errors))
    return task


def load_dijkstra_task_from_json(
    source_input: Union[str, Path],
    *,
    from_file: bool = True,
    implementation: DijkstraImpl = "both",
) -> DijkstraTask:
    """Загружает и валидирует DijkstraTask из JSON-файла или JSON-строки."""
    if from_file:
        graph, params = load_graph_from_json_file(source_input, default_directed=True, default_weighted=True)
    else:
        graph, params = parse_graph_json(str(source_input), default_directed=True, default_weighted=True)
    n = graph["num_vertices"]
    s_idx = int(params.get("source", params.get("start_vertex", 0)))
    t_idx = params.get("target", params.get("sink", n - 1 if n > 1 else 0))
    impl = params.get("implementation", implementation)
    if impl not in ("heap", "naive", "both"):
        impl = implementation

    task: DijkstraTask = {
        "graph": graph,
        "source": s_idx,
        "target": int(t_idx) if t_idx is not None else None,
        "implementation": impl,
    }
    errors = validate_dijkstra_task(task)
    if n == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")
    if errors:
        raise ValueError("; ".join(errors))
    return task


def load_dijkstra_task_from_csv(
    source_input: Union[str, Path],
    *,
    from_file: bool = True,
    implementation: DijkstraImpl = "both",
) -> DijkstraTask:
    """Загружает и валидирует DijkstraTask из CSV-файла или CSV-строки."""
    if from_file:
        graph, params = load_graph_from_csv_file(source_input, default_directed=True, default_weighted=True)
    else:
        graph, params = parse_graph_csv(str(source_input), default_directed=True, default_weighted=True)
    n = graph["num_vertices"]
    s_idx = int(params.get("source", params.get("start_vertex", 0)))
    t_idx = params.get("target", params.get("sink", n - 1 if n > 1 else 0))
    task: DijkstraTask = {
        "graph": graph,
        "source": s_idx,
        "target": int(t_idx) if t_idx is not None else None,
        "implementation": implementation,
    }
    errors = validate_dijkstra_task(task)
    if n == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")
    if errors:
        raise ValueError("; ".join(errors))
    return task


# ==============================================================================
# 3. КОСМИЧЕСКАЯ ВИЗУАЛИЗАЦИЯ И ПАНЕЛЬ ЗАДАНИЯ 3 (PYSIDE6)
# ==============================================================================


class SpaceshipItem(QGraphicsItem):
    """Космический корабль, летящий вдоль текущего или кратчайшего маршрута."""

    def __init__(self) -> None:
        super().__init__()
        self.setZValue(6.0)
        self._angle = 0.0

    def set_heading(self, angle_deg: float) -> None:
        self._angle = angle_deg
        self.setRotation(angle_deg)

    def boundingRect(self) -> QRectF:
        return QRectF(-18.0, -15.0, 36.0, 30.0)

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: Optional[QWidget] = None,
    ) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        painter.setBrush(QColor(56, 189, 248, 175))
        painter.setPen(Qt.PenStyle.NoPen)
        flame = QPolygonF([QPointF(-16, 0), QPointF(-7, -4.5), QPointF(-7, 4.5)])
        painter.drawPolygon(flame)

        hull = QPolygonF(
            [
                QPointF(14.0, 0.0),
                QPointF(-6.0, -8.0),
                QPointF(-2.5, 0.0),
                QPointF(-6.0, 8.0),
            ]
        )
        painter.setBrush(QColor("#e2e8f0"))
        painter.setPen(QPen(QColor("#38bdf8"), 1.6))
        painter.drawPolygon(hull)

        painter.setBrush(QColor("#38bdf8"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(3.5, 0.0), 3.2, 2.2)

        painter.restore()


class Task3Panel(QFrame):
    """Боковая панель Задания 3 (Сарана): выбор графа, s/t, прогон и таблица расстояний."""

    experimentRequested = Signal()

    def __init__(self, scene: Task3Scene, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._scene = scene
        self._seed = 100

        self.setObjectName("Task3Panel")
        self.setFixedWidth(345)
        self.setStyleSheet(
            """
            #Task3Panel {
                background-color: #0b111b;
                border-left: 1px solid #223044;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QLabel#SectionTitle {
                color: #38bdf8;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.6px;
            }
            QLabel#ResultBox {
                background-color: #080d16;
                border: 1px solid #1e293b;
                border-radius: 5px;
                padding: 7px;
                color: #e2e8f0;
                font-family: Monospace;
                font-size: 11px;
            }
            QComboBox, QSpinBox {
                background-color: #131b29;
                color: #f1f5f9;
                border: 1px solid #2d3e55;
                border-radius: 4px;
                padding: 4px 7px;
                font-size: 12px;
            }
            QPushButton {
                background-color: #162030;
                color: #dbeafe;
                border: 1px solid #2d3e55;
                border-radius: 5px;
                padding: 5px 9px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #1f2e45;
                border-color: #38bdf8;
                color: #ffffff;
            }
            QPushButton#PrimaryRunBtn {
                background-color: #14532d;
                border-color: #22c55e;
                color: #ecfdf5;
            }
            QPushButton#PrimaryRunBtn:hover {
                background-color: #166534;
                border-color: #4ade80;
            }
            QTableWidget {
                background-color: #080d16;
                color: #e2e8f0;
                gridline-color: #1e293b;
                border: 1px solid #1e293b;
                border-radius: 4px;
                font-family: Monospace;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #131c2b;
                color: #93c5fd;
                border: none;
                border-bottom: 1px solid #223044;
                padding: 3px;
                font-size: 11px;
                font-weight: 600;
            }
            """
        )

        self._setup_ui()
        self._scene.analysisUpdated.connect(self.refresh_results)
        self._sync_vertex_combos()
        self.refresh_results()

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        body = QWidget(scroll)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(9)

        hdr = QLabel("ЗАДАНИЕ 3 · САРАНА (ДЕЙКСТРА)", body)
        hdr.setFont(QFont("Monospace", 10, QFont.Weight.Bold))
        hdr.setStyleSheet("color: #f8fafc;")
        layout.addWidget(hdr)

        p_title = QLabel("ГРАФ / МОДЕЛЬ", body)
        p_title.setObjectName("SectionTitle")
        layout.addWidget(p_title)

        self._preset_combo = QComboBox(body)
        for key, data in PRESET_GRAPHS.items():
            self._preset_combo.addItem(data["name"], key)
        self._preset_combo.setCurrentIndex(1)
        self._preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        layout.addWidget(self._preset_combo)

        st_grid = QGridLayout()
        st_grid.setSpacing(6)
        st_grid.addWidget(QLabel("Старт (s):", body), 0, 0)
        self._start_combo = QComboBox(body)
        self._start_combo.currentIndexChanged.connect(self._on_st_changed)
        st_grid.addWidget(self._start_combo, 0, 1)

        st_grid.addWidget(QLabel("Цель (t):", body), 1, 0)
        self._target_combo = QComboBox(body)
        self._target_combo.currentIndexChanged.connect(self._on_st_changed)
        st_grid.addWidget(self._target_combo, 1, 1)
        layout.addLayout(st_grid)

        rnd_row = QHBoxLayout()
        rnd_row.setSpacing(6)
        self._v_spin = QSpinBox(body)
        self._v_spin.setRange(4, 14)
        self._v_spin.setValue(7)
        self._v_spin.setPrefix("V=")
        rnd_row.addWidget(self._v_spin)

        self._gen_btn = QPushButton("Случайный граф", body)
        self._gen_btn.clicked.connect(self._on_generate_random)
        rnd_row.addWidget(self._gen_btn, 1)
        layout.addLayout(rnd_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self._weights_btn = QPushButton("Новые веса", body)
        self._weights_btn.clicked.connect(self._scene.randomize_weights)
        self._run_btn = QPushButton("▶ Прогон (Куча vs O(V²))", body)
        self._run_btn.setObjectName("PrimaryRunBtn")
        self._run_btn.clicked.connect(self._scene.rerun_current)
        btn_row.addWidget(self._weights_btn)
        btn_row.addWidget(self._run_btn)
        layout.addLayout(btn_row)

        io_row = QHBoxLayout()
        io_row.setSpacing(5)
        self._manual_btn = QPushButton("✎ Вручную", body)
        self._manual_btn.clicked.connect(self._on_manual_input)
        self._json_btn = QPushButton("📂 JSON", body)
        self._json_btn.clicked.connect(lambda: self._on_load_file("json"))
        self._csv_btn = QPushButton("📂 CSV", body)
        self._csv_btn.clicked.connect(lambda: self._on_load_file("csv"))
        io_row.addWidget(self._manual_btn)
        io_row.addWidget(self._json_btn)
        io_row.addWidget(self._csv_btn)
        layout.addLayout(io_row)

        r_title = QLabel("РЕЗУЛЬТАТЫ ПРОГОНА", body)
        r_title.setObjectName("SectionTitle")
        layout.addWidget(r_title)

        self._result_box = QLabel("", body)
        self._result_box.setObjectName("ResultBox")
        self._result_box.setWordWrap(True)
        self._result_box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self._result_box)

        t_title = QLabel("РАССТОЯНИЯ И ПРЕДШЕСТВЕННИКИ", body)
        t_title.setObjectName("SectionTitle")
        layout.addWidget(t_title)

        self._dist_table = QTableWidget(0, 4, body)
        self._dist_table.setHorizontalHeaderLabels(["v", "l[v]", "ftr[v]", "Путь"])
        self._dist_table.verticalHeader().setVisible(False)
        self._dist_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._dist_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self._dist_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self._dist_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self._dist_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self._dist_table.setMinimumHeight(180)
        layout.addWidget(self._dist_table)

        self._bench_btn = QPushButton("📊 Эксперимент (Куча vs O(V²))", body)
        self._bench_btn.clicked.connect(self.experimentRequested.emit)
        layout.addWidget(self._bench_btn)

        layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll)

    def _sync_vertex_combos(self) -> None:
        labels = self._scene.vertex_labels()
        self._start_combo.blockSignals(True)
        self._target_combo.blockSignals(True)
        self._start_combo.clear()
        self._target_combo.clear()
        for idx, lbl in enumerate(labels):
            self._start_combo.addItem(lbl, idx)
            self._target_combo.addItem(lbl, idx)
        self._start_combo.setCurrentIndex(self._scene.source)
        self._target_combo.setCurrentIndex(self._scene.target if self._scene.target is not None else 0)
        self._start_combo.blockSignals(False)
        self._target_combo.blockSignals(False)

    def _on_preset_changed(self) -> None:
        key = self._preset_combo.currentData()
        if isinstance(key, str):
            self._scene.load_preset(key)
            self._sync_vertex_combos()

    def _on_st_changed(self) -> None:
        s = self._start_combo.currentData()
        t = self._target_combo.currentData()
        if isinstance(s, int) and isinstance(t, int):
            self._scene.set_endpoints(s, t)

    def _on_generate_random(self) -> None:
        self._seed += 1
        v = self._v_spin.value()
        graph = generate_random_graph_data(v, min(v * (v - 1), v * 2), seed=self._seed, directed=True)
        self._scene.load_custom_graph(graph, source=0, target=v - 1)
        self._sync_vertex_combos()

    def _validate_dialog_graph(self, graph: GraphData, params: dict[str, Any]) -> list[str]:
        n = graph["num_vertices"]
        s = int(params.get("source", 0))
        t = params.get("target", n - 1 if n > 1 else 0)
        task: DijkstraTask = {
            "graph": graph,
            "source": s,
            "target": int(t) if t is not None else None,
            "implementation": "both",
        }
        errors = validate_dijkstra_task(task)
        if n == 0:
            errors.append("Граф должен содержать хотя бы одну вершину.")
        return errors

    def _on_manual_input(self) -> None:
        dlg = ManualGraphDialog(
            "Ручной ввод графа (Задание 3 · Алгоритм Дейкстры)",
            self._scene.current_graph,
            directed_fixed=None,
            weighted_fixed=True,
            extra_mode="source_target",
            initial_params={"source": self._scene.source, "target": self._scene.target},
            validator=self._validate_dialog_graph,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_graph is not None:
            n = dlg.result_graph["num_vertices"]
            s = int(dlg.result_params.get("source", 0))
            t = int(dlg.result_params.get("target", max(0, n - 1)))
            self._scene.load_custom_graph(dlg.result_graph, source=s, target=t)
            self._sync_vertex_combos()

    def _on_load_file(self, kind: str) -> None:
        loaded = load_graph_via_file_dialog(
            self,
            "json" if kind == "json" else "csv",
            default_directed=True,
            default_weighted=True,
            validator=self._validate_dialog_graph,
        )
        if loaded is None:
            return
        graph, params = loaded
        n = graph["num_vertices"]
        s = int(params.get("source", params.get("start_vertex", 0)))
        t = int(params.get("target", params.get("sink", max(0, n - 1))))
        self._scene.load_custom_graph(graph, source=s, target=t)
        self._sync_vertex_combos()

    def refresh_results(self) -> None:
        self._sync_vertex_combos()
        res = self._scene.last_result
        labels = self._scene.vertex_labels()
        s = self._scene.source
        t = self._scene.target if self._scene.target is not None else s
        t_path = res.get("target_path") or []
        d_t = res["distances"].get(t, float("inf"))
        d_t_str = "∞" if d_t == float("inf") else f"{d_t:g}"
        route_str = " → ".join(labels[x] for x in t_path) if t_path else "недостижима"

        h_ms = f"{res['heap_time_ms']:.4f}" if res["heap_time_ms"] is not None else "—"
        n_ms = f"{res['naive_time_ms']:.4f}" if res["naive_time_ms"] is not None else "—"

        self._result_box.setText(
            f"Маршрут {labels[s]} → {labels[t]}: {route_str}\n"
            f"Длина пути: {d_t_str}\n"
            f"Куча heapq: {h_ms} мс | Наивная O(V²): {n_ms} мс"
        )

        n = len(labels)
        self._dist_table.setRowCount(n)
        for v in range(n):
            dist_val = res["distances"].get(v, float("inf"))
            d_str = "∞" if dist_val == float("inf") else f"{dist_val:g}"
            pred = res["predecessors"].get(v)
            p_str = "—" if pred is None else labels[pred]
            path = res["paths"].get(v, [])
            path_str = "→".join(labels[x] for x in path) if path else "—"
            for col, txt in enumerate((labels[v], d_str, p_str, path_str)):
                item = QTableWidgetItem(txt)
                if col < 3:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._dist_table.setItem(v, col, item)


class Task3Scene(SpaceScene):
    """Сцена задания 3: станции и планеты, коридоры с весами и летящий корабль."""

    analysisUpdated = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._edge_map: dict[tuple[int, int], SpaceEdgeItem] = {}
        self._steps: list[dict[str, Any]] = []
        self._step_idx = -1
        self._ship: Optional[SpaceshipItem] = None
        self._ship_path: list[int] = [0]
        self._ship_progress: float = 0.0

        self.current_graph: GraphData = get_sample_task()["graph"]
        self.source: int = 0
        self.target: Optional[int] = 5
        self._sublabels: Optional[list[str]] = None
        self.last_result: DijkstraResult = {
            "status": "ok",
            "source": 0,
            "distances": {},
            "predecessors": {},
            "paths": {},
            "target_path": None,
            "heap_time_ms": None,
            "naive_time_ms": None,
            "steps": [],
            "message": None,
        }
        self.load_preset("undir_pres")

    def create_control_panel(self, parent: Optional[QWidget] = None) -> Optional[QWidget]:
        return Task3Panel(self, parent)

    def vertex_labels(self) -> list[str]:
        n = self.current_graph["num_vertices"]
        return list(self.current_graph.get("vertex_labels") or [str(i) for i in range(n)])

    def load_preset(self, key: str) -> None:
        preset = PRESET_GRAPHS[key]
        task = preset_to_task(key)
        self.current_graph = task["graph"]
        self.source = task["source"]
        self.target = task["target"]
        self._sublabels = list(preset["sublabels"]) if "sublabels" in preset else None

        pos_norm: dict[int, tuple[float, float]] = preset["pos"]
        positions = {
            idx: ((nx - 0.5) * 760.0, (ny - 0.5) * 440.0)
            for idx, (nx, ny) in pos_norm.items()
        }
        self._rebuild_scene(positions)

    def load_custom_graph(self, graph: GraphData, *, source: int = 0, target: Optional[int] = None) -> None:
        n = graph["num_vertices"]
        self.current_graph = graph
        self.source = max(0, min(n - 1, source)) if n > 0 else 0
        if target is None:
            self.target = max(0, n - 1) if n > 0 else None
        else:
            self.target = max(0, min(n - 1, target)) if n > 0 else None
        self._sublabels = None
        if n == 0:
            self._rebuild_scene({})
            return
        adj = build_adj_from_graph(graph)
        levels = [-1] * n
        levels[self.source] = 0
        q: deque[int] = deque([self.source])
        while q:
            u = q.popleft()
            for v, _ in adj[u]:
                if levels[v] == -1:
                    levels[v] = levels[u] + 1
                    q.append(v)
        max_lvl = max((lvl for lvl in levels if lvl >= 0), default=0)
        for i in range(n):
            if levels[i] == -1:
                levels[i] = max_lvl + 1

        by_lvl: dict[int, list[int]] = {}
        for i, lvl in enumerate(levels):
            by_lvl.setdefault(lvl, []).append(i)
        num_lvls = max(by_lvl.keys(), default=0) + 1
        x_span = min(760.0, max(360.0, (num_lvls - 1) * 165.0))
        positions: dict[int, tuple[float, float]] = {}
        for lvl, verts in by_lvl.items():
            x = 0.0 if num_lvls == 1 else -x_span * 0.5 + (lvl / (num_lvls - 1)) * x_span
            cnt = len(verts)
            if cnt == 1:
                y = 0.0 if lvl in (0, num_lvls - 1) else (48.0 if lvl % 2 == 0 else -48.0)
                positions[verts[0]] = (x, y)
            else:
                y_span = min(430.0, max(165.0, (cnt - 1) * 115.0))
                for idx, v in enumerate(verts):
                    y = -y_span * 0.5 + (idx / (cnt - 1)) * y_span
                    positions[v] = (x, y)
        self._rebuild_scene(positions)

    def set_endpoints(self, source: int, target: int) -> None:
        self.source = source
        self.target = target
        self.rerun_current()

    def randomize_weights(self) -> None:
        rng = random.Random()
        for edge in self.current_graph["edges"]:
            edge["weight"] = float(rng.randint(1, 15))
        for item in self.edges:
            # Обновляем подписи весов на существующих рёбрах
            for edge in self.current_graph["edges"]:
                if (item.u_node.vertex_id, item.v_node.vertex_id) == (edge["u"], edge["v"]):
                    item.weight = float(edge["weight"])
                    item.update()
                    break
        self.rerun_current()

    def rerun_current(self) -> None:
        task: DijkstraTask = {
            "graph": self.current_graph,
            "source": self.source,
            "target": self.target,
            "implementation": "both",
        }
        self.last_result = solve_dijkstra(task)
        self._steps = self.last_result["steps"]
        status = self.reset_visualization()
        self.analysisUpdated.emit()
        self.statusChanged.emit(status)

    def _edge_key(self, u: int, v: int) -> tuple[int, int]:
        if self.current_graph["directed"]:
            return (u, v)
        return (u, v) if u <= v else (v, u)

    def _rebuild_scene(self, positions: dict[int, tuple[float, float]]) -> None:
        self.clear_graph()
        self._edge_map.clear()

        n = self.current_graph["num_vertices"]
        directed = self.current_graph["directed"]
        labels = self.vertex_labels()
        shapes_cycle: tuple[NodeShape, ...] = ("antenna", "solar", "cylinder", "planet")

        for vid in range(n):
            x, y = positions.get(vid, (0.0, 0.0))
            if vid == self.source or vid == self.target:
                shape: NodeShape = "planet"
            else:
                shape = shapes_cycle[vid % len(shapes_cycle)]
            radius = 27.0 if shape == "planet" else 22.0
            node = self.add_node(vid, labels[vid], x, y, shape_kind=shape, radius=radius)
            if self._sublabels and vid < len(self._sublabels):
                node.set_sublabel(self._sublabels[vid])
            else:
                node.set_sublabel("Старт" if vid == self.source else ("Цель" if vid == self.target else None))

        for edge in self.current_graph["edges"]:
            u, v, w = edge["u"], edge["v"], edge["weight"]
            item = self.add_edge(u, v, directed=directed, weight=w, style_kind="corridor")
            self._edge_map[self._edge_key(u, v)] = item

        self.auto_curve_edges()
        self._ship = SpaceshipItem()
        self.addItem(self._ship)
        self.rerun_current()

    def reset_visualization(self) -> str:
        self._step_idx = -1
        self._ship_path = [self.source]
        self._ship_progress = 0.0
        for node in self.nodes.values():
            node.set_state("untouched")
        for edge in self.edges:
            edge.set_state("normal")
        self._update_ship_pose()
        labels = self.vertex_labels()
        t_lbl = labels[self.target] if self.target is not None else "—"
        return f"[{AUTHOR}] Дейкстра: {labels[self.source]} → {t_lbl}. Нажмите «Шаг» или «Авто»."

    def advance_custom_animation(self, dt: float) -> None:
        if self._ship is None or len(self._ship_path) < 2:
            self._update_ship_pose()
            return
        max_seg = len(self._ship_path) - 1
        self._ship_progress = (self._ship_progress + dt * 0.75) % max_seg
        self._update_ship_pose()

    def _update_ship_pose(self) -> None:
        if self._ship is None or not self._ship_path or self._ship_path[0] not in self.nodes:
            return
        if len(self._ship_path) == 1:
            p = self.nodes[self._ship_path[0]].pos()
            self._ship.setPos(p + QPointF(0.0, -34.0))
            self._ship.set_heading(0.0)
            return

        seg_idx = min(int(self._ship_progress), len(self._ship_path) - 2)
        t = self._ship_progress - seg_idx
        p1 = self.nodes[self._ship_path[seg_idx]].pos()
        p2 = self.nodes[self._ship_path[seg_idx + 1]].pos()
        pos = QPointF(p1.x() + (p2.x() - p1.x()) * t, p1.y() + (p2.y() - p1.y()) * t)
        angle = math.degrees(math.atan2(p2.y() - p1.y(), p2.x() - p1.x()))
        self._ship.setPos(pos)
        self._ship.set_heading(angle)

    def step_forward(self) -> tuple[bool, str]:
        if self._step_idx + 1 >= len(self._steps):
            return False, str(self._steps[-1]["log"]) if self._steps else "Готово."

        self._step_idx += 1
        st = self._steps[self._step_idx]
        visited: set[int] = set(st["visited"])
        current: Optional[int] = st["current"]
        pq_nodes = {v for _d, v in st["pq"]}
        parent: list[int] = st["parent"]
        dist: list[float] = st["dist"]
        relaxed = {self._edge_key(u, v) for u, v in st["relaxed_edges"]}

        for vid, node in self.nodes.items():
            state: VertexState = "untouched"
            if vid in visited:
                state = "processed"
            elif vid == current or vid in pq_nodes:
                state = "queued"
            node.set_state(state)

            d_txt = "∞" if dist[vid] == float("inf") else f"{dist[vid]:g}"
            base = self._sublabels[vid] if (self._sublabels and vid < len(self._sublabels)) else None
            node.set_sublabel(f"{base} · l={d_txt}" if base else f"l={d_txt}")

        tree_keys = {self._edge_key(p, v) for v, p in enumerate(parent) if p != -1}
        t_idx = self.target if self.target is not None else self.source
        target_path = restore_path(parent, self.source, t_idx)
        path_keys = {self._edge_key(u, v) for u, v in zip(target_path[:-1], target_path[1:])}

        for key, edge in self._edge_map.items():
            estate: EdgeState = "normal"
            if key in path_keys:
                estate = "selected"
            elif key in relaxed or key in tree_keys:
                estate = "active"
            edge.set_state(estate)

        if target_path and len(target_path) >= 2:
            self._ship_path = target_path
        elif current is not None:
            cur_path = restore_path(parent, self.source, current)
            self._ship_path = cur_path if cur_path else [self.source]
        else:
            self._ship_path = [self.source]
        self._ship_progress = 0.0
        self._update_ship_pose()

        has_more = self._step_idx + 1 < len(self._steps)
        return has_more, str(st["log"])
