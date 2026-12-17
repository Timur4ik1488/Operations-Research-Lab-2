"""Задание 2 (Мимоход): Алгоритм Прима (двоичная куча и матрица смежности) и космическая сцена."""

from __future__ import annotations

import heapq
import math
import random
import time
from pathlib import Path
from typing import Any, Optional, Sequence, Union

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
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
    Edge,
    ExperimentResult,
    GraphData,
    PrimImpl,
    PrimResult,
    PrimTask,
)
from src.core.validation import validate_prim_task
from src.ui.graph_input_dialog import ManualGraphDialog, load_graph_via_file_dialog
from src.ui.scene_base import EdgeState, NodeShape, SpaceEdgeItem, SpaceScene, VertexState

AUTHOR = "Мимоход"
TASK_TYPE = "prim"

THEORY_NOTES = """\
Алгоритм Прима построения минимального остовного дерева (MST):
- Работает со связным взвешенным неориентированным графом G = (V, E).
- Начиная со стартовой вершины s, на каждом шаге присоединяет к остову T вершину v ∉ T,
  связанную с T ребром минимального веса.
- Реализация с двоичной кучей: O(E log V), эффективна на разреженных графах.
- Реализация на матрице смежности: O(V²), оптимальна на плотных графах (E ≈ V²).\
"""


def _undirected_key(u: int, v: int) -> tuple[int, int]:
    return (u, v) if u <= v else (v, u)


def build_adj_from_graph(graph: GraphData) -> list[list[tuple[int, float]]]:
    """Строит списки смежности (сосед, вес) для неориентированного графа."""
    n = graph["num_vertices"]
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for edge in graph["edges"]:
        u, v, w = edge["u"], edge["v"], float(edge["weight"])
        if u == v:
            continue
        adj[u].append((v, w))
        adj[v].append((u, w))
    return adj


def build_adj_matrix_from_graph(graph: GraphData) -> list[list[float]]:
    """Строит матрицу смежности V × V с минимальными весами рёбер (inf при отсутствии ребра)."""
    n = graph["num_vertices"]
    inf = float("inf")
    matrix: list[list[float]] = [[inf] * n for _ in range(n)]
    for i in range(n):
        matrix[i][i] = 0.0
    for edge in graph["edges"]:
        u, v, w = edge["u"], edge["v"], float(edge["weight"])
        if u == v:
            continue
        if w < matrix[u][v]:
            matrix[u][v] = w
            matrix[v][u] = w
    return matrix


def prim_heap(
    num_vertices: int,
    adj: list[list[tuple[int, float]]],
    start: int = 0,
) -> tuple[bool, float, list[Edge]]:
    """Алгоритм Прима с двоичной кучей (heapq). Сложность O(E log V)."""
    if num_vertices <= 0:
        return False, 0.0, []
    if num_vertices == 1:
        return True, 0.0, []

    in_mst = [False] * num_vertices
    in_mst[start] = True
    mst_edges: list[Edge] = []
    total_weight = 0.0

    pq: list[tuple[float, int, int]] = [
        (w, start, v) for v, w in adj[start] if v != start
    ]
    heapq.heapify(pq)

    while pq and len(mst_edges) < num_vertices - 1:
        w, u, v = heapq.heappop(pq)
        if in_mst[v]:
            continue
        in_mst[v] = True
        mst_edges.append(Edge(u=u, v=v, weight=w))
        total_weight += w
        for nxt, nw in adj[v]:
            if not in_mst[nxt]:
                heapq.heappush(pq, (nw, v, nxt))

    is_connected = len(mst_edges) == num_vertices - 1
    return is_connected, total_weight, mst_edges


def prim_matrix(
    num_vertices: int,
    adj_matrix: list[list[float]],
    start: int = 0,
) -> tuple[bool, float, list[Edge]]:
    """Матричная реализация алгоритма Прима без кучи. Сложность O(V²)."""
    if num_vertices <= 0:
        return False, 0.0, []
    if num_vertices == 1:
        return True, 0.0, []

    inf = float("inf")
    in_mst = [False] * num_vertices
    min_w = [inf] * num_vertices
    parent = [-1] * num_vertices
    min_w[start] = 0.0

    mst_edges: list[Edge] = []
    total_weight = 0.0

    for _ in range(num_vertices):
        v = -1
        best = inf
        for i in range(num_vertices):
            if not in_mst[i] and min_w[i] < best:
                best = min_w[i]
                v = i
        if v == -1:
            break

        in_mst[v] = True
        if parent[v] != -1:
            mst_edges.append(Edge(u=parent[v], v=v, weight=best))
            total_weight += best

        row = adj_matrix[v]
        for to in range(num_vertices):
            if not in_mst[to] and row[to] < min_w[to]:
                min_w[to] = row[to]
                parent[to] = v

    is_connected = len(mst_edges) == num_vertices - 1
    return is_connected, total_weight, mst_edges


def prim_trace(
    graph: GraphData,
    start: int = 0,
) -> tuple[bool, float, list[Edge], list[dict[str, object]]]:
    """Пошаговая трассировка алгоритма Прима для визуализации."""
    n = graph["num_vertices"]
    if n <= 0:
        return False, 0.0, [], []

    labels = list(graph.get("vertex_labels") or [str(i) for i in range(n)])
    adj = build_adj_from_graph(graph)
    all_pairs = [
        (_undirected_key(e["u"], e["v"]), float(e["weight"]))
        for e in graph["edges"]
        if e["u"] != e["v"]
    ]

    in_mst: set[int] = {start}
    mst_edges: list[Edge] = []
    selected_keys: set[tuple[int, int]] = set()
    total_weight = 0.0
    steps: list[dict[str, object]] = []

    def _frontier_state() -> tuple[list[int], list[tuple[int, int]], list[tuple[int, int]]]:
        queued_set: set[int] = set()
        active: list[tuple[int, int]] = []
        dimmed: list[tuple[int, int]] = []
        for (a, b), _w in all_pairs:
            a_in = a in in_mst
            b_in = b in in_mst
            if a_in and b_in:
                if (a, b) not in selected_keys:
                    dimmed.append((a, b))
            elif a_in or b_in:
                active.append((a, b))
                queued_set.add(b if a_in else a)
        return sorted(queued_set), active, dimmed

    queued_0, active_0, dimmed_0 = _frontier_state()
    steps.append(
        {
            "queued": queued_0,
            "processed": [start],
            "active_edges": active_0,
            "selected_edges": [],
            "dimmed_edges": dimmed_0,
            "message": f"[{AUTHOR}] Старт от станции {labels[start]}: проверяем смежные кабели.",
        }
    )

    pq: list[tuple[float, int, int]] = [
        (w, start, v) for v, w in adj[start] if v != start
    ]
    heapq.heapify(pq)

    while pq and len(mst_edges) < n - 1:
        w, u, v = heapq.heappop(pq)
        if v in in_mst:
            continue
        in_mst.add(v)
        mst_edges.append(Edge(u=u, v=v, weight=w))
        selected_keys.add(_undirected_key(u, v))
        total_weight += w

        for nxt, nw in adj[v]:
            if nxt not in in_mst:
                heapq.heappush(pq, (nw, v, nxt))

        queued, active, dimmed = _frontier_state()
        steps.append(
            {
                "queued": queued,
                "processed": sorted(in_mst),
                "active_edges": active,
                "selected_edges": sorted(selected_keys),
                "dimmed_edges": dimmed,
                "message": (
                    f"[{AUTHOR}] Выбрано ребро {labels[u]}–{labels[v]} (вес {w:g}), "
                    f"подключена вершина {labels[v]} (сумма={total_weight:g})."
                ),
            }
        )

    is_connected = len(mst_edges) == n - 1
    non_mst = [pair for pair, _w in all_pairs if pair not in selected_keys]
    if is_connected:
        final_msg = f"[{AUTHOR}] Минимальное остовное дерево построено, суммарный вес = {total_weight:g}."
    else:
        final_msg = (
            f"[{AUTHOR}] Граф несвязный: из {labels[start]} достигнуто {len(in_mst)} из {n} вершин, "
            f"MST не существует."
        )

    steps.append(
        {
            "queued": [],
            "processed": sorted(in_mst),
            "active_edges": [],
            "selected_edges": sorted(selected_keys),
            "dimmed_edges": non_mst,
            "message": final_msg,
        }
    )
    return is_connected, total_weight, mst_edges, steps


def solve_prim(task: PrimTask, *, record_steps: bool = True) -> PrimResult:
    """Решает задачу построения MST алгоритмом Прима (куча и/или матрица смежности)."""
    errors = validate_prim_task(task)
    n = task["graph"]["num_vertices"]
    if n == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")

    impl = task["implementation"]
    if impl not in ("heap", "matrix", "both"):
        errors.append(f"Неизвестная реализация '{impl}'. Допустимые: 'heap', 'matrix', 'both'.")

    if errors:
        return PrimResult(
            status="error",
            is_connected=False,
            total_weight=None,
            mst_edges=None,
            heap_time_ms=None,
            matrix_time_ms=None,
            steps=[],
            message="; ".join(errors),
        )

    graph = task["graph"]
    start = task["start_vertex"]

    heap_time_ms: Optional[float] = None
    matrix_time_ms: Optional[float] = None
    is_conn_h: Optional[bool] = None
    weight_h: Optional[float] = None
    edges_h: Optional[list[Edge]] = None
    is_conn_m: Optional[bool] = None
    weight_m: Optional[float] = None
    edges_m: Optional[list[Edge]] = None

    if impl in ("heap", "both"):
        adj = build_adj_from_graph(graph)
        t0 = time.perf_counter()
        is_conn_h, weight_h, edges_h = prim_heap(n, adj, start)
        heap_time_ms = (time.perf_counter() - t0) * 1000.0

    if impl in ("matrix", "both"):
        matrix = build_adj_matrix_from_graph(graph)
        t0 = time.perf_counter()
        is_conn_m, weight_m, edges_m = prim_matrix(n, matrix, start)
        matrix_time_ms = (time.perf_counter() - t0) * 1000.0

    is_connected = bool(is_conn_h if is_conn_h is not None else is_conn_m)
    total_w = weight_h if weight_h is not None else (weight_m or 0.0)
    mst_edges = edges_h if edges_h is not None else (edges_m or [])

    steps: list[dict[str, object]] = []
    if record_steps:
        _c, _w, _e, steps = prim_trace(graph, start)

    if not is_connected:
        return PrimResult(
            status="no_solution",
            is_connected=False,
            total_weight=None,
            mst_edges=None,
            heap_time_ms=heap_time_ms,
            matrix_time_ms=matrix_time_ms,
            steps=steps,
            message="Граф несвязный: минимальное остовное дерево не существует.",
        )

    return PrimResult(
        status="ok",
        is_connected=True,
        total_weight=total_w,
        mst_edges=mst_edges,
        heap_time_ms=heap_time_ms,
        matrix_time_ms=matrix_time_ms,
        steps=steps,
        message=f"Минимальное остовное дерево построено, суммарный вес = {total_w:g}.",
    )


# ==============================================================================
# Пресеты, генерация, ручной ввод и загрузка JSON/CSV
# ==============================================================================

PRESET_GRAPHS: dict[str, dict[str, Any]] = {
    "sample_6v": {
        "name": "Граф 1: Орбитальные станции (6 вершин, A..F)",
        "labels": ["A", "B", "C", "D", "E", "F"],
        "edges": [
            (0, 1, 4),
            (0, 2, 2),
            (1, 2, 5),
            (1, 3, 10),
            (2, 4, 3),
            (3, 4, 4),
            (3, 5, 11),
            (4, 5, 7),
            (1, 4, 6),
        ],
        "pos": {
            0: (-310.0, -30.0),
            1: (-130.0, -170.0),
            2: (-110.0, 145.0),
            3: (110.0, -155.0),
            4: (105.0, 95.0),
            5: (325.0, -15.0),
        },
        "start_vertex": 0,
    },
    "telecom_8v": {
        "name": "Граф 2: Спутниковая сеть связи (8 вершин)",
        "labels": ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"],
        "edges": [
            (0, 1, 3),
            (0, 2, 6),
            (1, 2, 2),
            (1, 3, 5),
            (2, 4, 4),
            (3, 4, 3),
            (3, 5, 7),
            (4, 5, 1),
            (4, 6, 8),
            (5, 7, 4),
            (6, 7, 2),
            (5, 6, 6),
        ],
        "pos": {
            0: (-350.0, 0.0),
            1: (-190.0, -150.0),
            2: (-190.0, 150.0),
            3: (0.0, -150.0),
            4: (0.0, 150.0),
            5: (170.0, -70.0),
            6: (170.0, 130.0),
            7: (355.0, 20.0),
        },
        "start_vertex": 0,
    },
    "disconnected_6v": {
        "name": "Граф 3: Несвязный граф (проверка no_solution)",
        "labels": ["A", "B", "C", "D", "E", "F"],
        "edges": [
            (0, 1, 3),
            (1, 2, 5),
            (0, 2, 4),
            (3, 4, 2),
            (4, 5, 6),
        ],
        "pos": {
            0: (-310.0, -110.0),
            1: (-130.0, -180.0),
            2: (-150.0, 50.0),
            3: (150.0, -110.0),
            4: (320.0, -20.0),
            5: (170.0, 140.0),
        },
        "start_vertex": 0,
    },
}


def preset_to_task(key: str = "sample_6v", implementation: PrimImpl = "both") -> PrimTask:
    """Формирует PrimTask по одному из готовых пресетов."""
    preset = PRESET_GRAPHS[key]
    edges: list[Edge] = [
        Edge(u=u, v=v, weight=float(w)) for u, v, w in preset["edges"]
    ]
    graph: GraphData = {
        "num_vertices": len(preset["labels"]),
        "edges": edges,
        "directed": False,
        "weighted": True,
        "vertex_labels": list(preset["labels"]),
    }
    return {
        "graph": graph,
        "start_vertex": int(preset["start_vertex"]),
        "implementation": implementation,
    }


def get_sample_task() -> PrimTask:
    """Возвращает демонстрационный взвешенный неориентированный граф."""
    return preset_to_task("sample_6v", implementation="both")


def generate_random_undirected_graph(
    num_vertices: int,
    num_edges: int,
    seed: int = 42,
    *,
    connected: bool = True,
) -> GraphData:
    """Генерирует случайный взвешенный неориентированный граф без петель и дублей."""
    rng = random.Random(seed)
    edges: list[Edge] = []
    seen: set[tuple[int, int]] = set()

    if connected and num_vertices > 1:
        perm = list(range(num_vertices))
        rng.shuffle(perm)
        for idx in range(1, num_vertices):
            u = perm[rng.randint(0, idx - 1)]
            v = perm[idx]
            seen.add(_undirected_key(u, v))
            edges.append(Edge(u=u, v=v, weight=float(rng.randint(1, 25))))

    max_possible = num_vertices * (num_vertices - 1) // 2
    target_e = min(max_possible, max(len(edges), num_edges))
    while len(edges) < target_e:
        u = rng.randrange(num_vertices)
        v = rng.randrange(num_vertices)
        if u == v:
            continue
        key = _undirected_key(u, v)
        if key not in seen:
            seen.add(key)
            edges.append(Edge(u=u, v=v, weight=float(rng.randint(1, 25))))

    return GraphData(
        num_vertices=num_vertices,
        edges=edges,
        directed=False,
        weighted=True,
        vertex_labels=[str(i) for i in range(num_vertices)] if num_vertices <= 40 else None,
    )


def build_manual_prim_task(
    edges: Union[str, Sequence[tuple[VertexRef, VertexRef, float]]],
    *,
    vertex_labels: Optional[Sequence[str]] = None,
    num_vertices: Optional[int] = None,
    start_vertex: VertexRef = 0,
    implementation: PrimImpl = "both",
) -> PrimTask:
    """Создаёт и валидирует PrimTask из ручного списка рёбер или текста."""
    parsed = (
        parse_edge_list_lines(edges, default_weight=1.0, weighted=True)
        if isinstance(edges, str)
        else edges
    )
    graph = build_graph_from_edge_tuples(
        parsed,
        directed=False,
        weighted=True,
        vertex_labels=vertex_labels,
        num_vertices=num_vertices,
    )
    labels = graph.get("vertex_labels") or [str(i) for i in range(graph["num_vertices"])]
    if isinstance(start_vertex, str):
        if start_vertex not in labels:
            raise ValueError(f"Стартовая вершина '{start_vertex}' не найдена в графе.")
        start_idx = labels.index(start_vertex)
    else:
        start_idx = int(start_vertex)

    task: PrimTask = {
        "graph": graph,
        "start_vertex": start_idx,
        "implementation": implementation,
    }
    errors = validate_prim_task(task)
    if graph["num_vertices"] == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")
    if errors:
        raise ValueError("; ".join(errors))
    return task


def load_prim_task_from_json(
    source: Union[str, Path],
    *,
    from_file: bool = True,
    implementation: PrimImpl = "both",
) -> PrimTask:
    """Загружает и валидирует PrimTask из JSON-файла или JSON-строки."""
    if from_file:
        graph, params = load_graph_from_json_file(source, default_directed=False, default_weighted=True)
    else:
        graph, params = parse_graph_json(str(source), default_directed=False, default_weighted=True)

    start_idx = int(params.get("start_vertex", params.get("source", 0)))
    impl = params.get("implementation", implementation)
    if impl not in ("heap", "matrix", "both"):
        impl = implementation

    task: PrimTask = {"graph": graph, "start_vertex": start_idx, "implementation": impl}
    errors = validate_prim_task(task)
    if graph["num_vertices"] == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")
    if errors:
        raise ValueError("; ".join(errors))
    return task


def load_prim_task_from_csv(
    source: Union[str, Path],
    *,
    from_file: bool = True,
    implementation: PrimImpl = "both",
) -> PrimTask:
    """Загружает и валидирует PrimTask из CSV-файла или CSV-строки."""
    if from_file:
        graph, params = load_graph_from_csv_file(source, default_directed=False, default_weighted=True)
    else:
        graph, params = parse_graph_csv(str(source), default_directed=False, default_weighted=True)

    start_idx = int(params.get("start_vertex", params.get("source", 0)))
    task: PrimTask = {"graph": graph, "start_vertex": start_idx, "implementation": implementation}
    errors = validate_prim_task(task)
    if graph["num_vertices"] == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")
    if errors:
        raise ValueError("; ".join(errors))
    return task


def run_benchmark(
    v_sizes: tuple[int, ...] = (100, 250, 500, 800, 1100),
    avg_degree_mult: int = 4,
) -> ExperimentResult:
    """Реальный эксперимент: сравнение Прима с двоичной кучей O(E log V) и матрицей O(V²)."""
    points: list[BenchmarkPoint] = []

    for v in v_sizes:
        e = min(v * (v - 1) // 2, v * avg_degree_mult)
        graph = generate_random_undirected_graph(v, e, seed=2000 + v, connected=True)
        actual_e = len(graph["edges"])
        adj = build_adj_from_graph(graph)
        matrix = build_adj_matrix_from_graph(graph)
        repeats = 10 if v <= 150 else (4 if v <= 500 else 2)

        t0 = time.perf_counter()
        conn_h = True
        weight_h = 0.0
        for _ in range(repeats):
            conn_h, weight_h, _ = prim_heap(v, adj, 0)
        t_heap = ((time.perf_counter() - t0) * 1000.0) / repeats

        t0 = time.perf_counter()
        conn_m = True
        weight_m = 0.0
        for _ in range(repeats):
            conn_m, weight_m, _ = prim_matrix(v, matrix, 0)
        t_matrix = ((time.perf_counter() - t0) * 1000.0) / repeats

        assert conn_h and conn_m, f"Сгенерированный граф V={v} должен быть связным"
        assert math.isclose(weight_h, weight_m, rel_tol=1e-9, abs_tol=1e-9), (
            f"Расхождение весов MST при V={v}: heap={weight_h}, matrix={weight_m}"
        )

        density_label = f"E≈{avg_degree_mult}V"
        points.append(
            BenchmarkPoint(
                algorithm="Prim (heap)",
                num_vertices=v,
                num_edges=actual_e,
                elapsed_ms=round(t_heap, 4),
                density_label=density_label,
                iterations=None,
            )
        )
        points.append(
            BenchmarkPoint(
                algorithm="Prim (matrix)",
                num_vertices=v,
                num_edges=actual_e,
                elapsed_ms=round(t_matrix, 4),
                density_label=density_label,
                iterations=None,
            )
        )

    return ExperimentResult(
        task_type=TASK_TYPE,
        points=points,
        summary=(
            f"Мимоход: сравнение Прима с двоичной кучей O(E log V) и матрицей O(V²) "
            f"на разреженных графах (V = {v_sizes[0]}..{v_sizes[-1]}, {f'E≈{avg_degree_mult}V'})."
        ),
    )


# ==============================================================================
# Космическая визуализация и боковая панель Задания 2 (PySide6)
# ==============================================================================


class Task2Panel(QFrame):
    """Боковая панель Задания 2 (Мимоход): пресеты, ручной ввод, JSON/CSV и MST."""

    experimentRequested = Signal()

    def __init__(self, scene: Task2Scene, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._scene = scene
        self._seed = 42

        self.setObjectName("Task2Panel")
        self.setFixedWidth(355)
        self.setStyleSheet(
            """
            #Task2Panel {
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
        self._sync_start_combo()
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

        hdr = QLabel("ЗАДАНИЕ 2 · МИМОХОД (ПРИМ)", body)
        hdr.setFont(QFont("Monospace", 10, QFont.Weight.Bold))
        hdr.setStyleSheet("color: #f8fafc;")
        layout.addWidget(hdr)

        p_title = QLabel("ГРАФ И РЕАЛИЗАЦИЯ", body)
        p_title.setObjectName("SectionTitle")
        layout.addWidget(p_title)

        self._preset_combo = QComboBox(body)
        for key, data in PRESET_GRAPHS.items():
            self._preset_combo.addItem(data["name"], key)
        self._preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        layout.addWidget(self._preset_combo)

        grid = QGridLayout()
        grid.setSpacing(6)
        grid.addWidget(QLabel("Старт:", body), 0, 0)
        self._start_combo = QComboBox(body)
        self._start_combo.currentIndexChanged.connect(self._on_start_changed)
        grid.addWidget(self._start_combo, 0, 1)

        grid.addWidget(QLabel("Метод:", body), 1, 0)
        self._impl_combo = QComboBox(body)
        self._impl_combo.addItem("Обе (Куча + Матрица)", "both")
        self._impl_combo.addItem("Двоичная куча O(E log V)", "heap")
        self._impl_combo.addItem("Матрица смежности O(V²)", "matrix")
        self._impl_combo.currentIndexChanged.connect(self._on_impl_changed)
        grid.addWidget(self._impl_combo, 1, 1)
        layout.addLayout(grid)

        rnd_row = QHBoxLayout()
        rnd_row.setSpacing(6)
        self._v_spin = QSpinBox(body)
        self._v_spin.setRange(3, 18)
        self._v_spin.setValue(7)
        self._v_spin.setPrefix("V=")
        rnd_row.addWidget(self._v_spin)

        self._gen_btn = QPushButton("Случайный граф", body)
        self._gen_btn.clicked.connect(self._on_generate_random)
        rnd_row.addWidget(self._gen_btn, 1)
        layout.addLayout(rnd_row)

        io_title = QLabel("РУЧНОЙ ВВОД И ИМПОРТ ФАЙЛОВ", body)
        io_title.setObjectName("SectionTitle")
        layout.addWidget(io_title)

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

        self._run_btn = QPushButton("▶ Прогон (Куча vs Матрица)", body)
        self._run_btn.setObjectName("PrimaryRunBtn")
        self._run_btn.clicked.connect(self._scene.rerun_current)
        layout.addWidget(self._run_btn)

        r_title = QLabel("РЕЗУЛЬТАТ MST", body)
        r_title.setObjectName("SectionTitle")
        layout.addWidget(r_title)

        self._result_box = QLabel("", body)
        self._result_box.setObjectName("ResultBox")
        self._result_box.setWordWrap(True)
        self._result_box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self._result_box)

        t_title = QLabel("РЁБРА ОСТОВНОГО ДЕРЕВА", body)
        t_title.setObjectName("SectionTitle")
        layout.addWidget(t_title)

        self._mst_table = QTableWidget(0, 3, body)
        self._mst_table.setHorizontalHeaderLabels(["Ребро", "Вес", "Статус"])
        self._mst_table.verticalHeader().setVisible(False)
        self._mst_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._mst_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._mst_table.setMinimumHeight(175)
        layout.addWidget(self._mst_table)

        self._bench_btn = QPushButton("📊 Эксперимент (Куча vs Матрица)", body)
        self._bench_btn.clicked.connect(self.experimentRequested.emit)
        layout.addWidget(self._bench_btn)

        layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll)

    def _sync_start_combo(self) -> None:
        labels = self._scene.vertex_labels()
        self._start_combo.blockSignals(True)
        self._start_combo.clear()
        for idx, lbl in enumerate(labels):
            self._start_combo.addItem(lbl, idx)
        if 0 <= self._scene.start_vertex < len(labels):
            self._start_combo.setCurrentIndex(self._scene.start_vertex)
        self._start_combo.blockSignals(False)

    def _on_preset_changed(self) -> None:
        key = self._preset_combo.currentData()
        if isinstance(key, str):
            self._scene.load_preset(key)
            self._sync_start_combo()

    def _on_start_changed(self) -> None:
        idx = self._start_combo.currentData()
        if isinstance(idx, int):
            self._scene.set_start_vertex(idx)

    def _on_impl_changed(self) -> None:
        impl = self._impl_combo.currentData()
        if impl in ("heap", "matrix", "both"):
            self._scene.set_implementation(impl)

    def _on_generate_random(self) -> None:
        self._seed += 1
        v = self._v_spin.value()
        graph = generate_random_undirected_graph(v, min(v * (v - 1) // 2, v * 2), seed=self._seed)
        self._scene.load_custom_graph(graph, start_vertex=0)
        self._sync_start_combo()

    def _validate_dialog_graph(self, graph: GraphData, params: dict[str, Any]) -> list[str]:
        start_v = int(params.get("start_vertex", 0))
        task: PrimTask = {"graph": graph, "start_vertex": start_v, "implementation": "both"}
        errors = validate_prim_task(task)
        if graph["num_vertices"] == 0:
            errors.append("Граф должен содержать хотя бы одну вершину.")
        return errors

    def _on_manual_input(self) -> None:
        dlg = ManualGraphDialog(
            "Ручной ввод графа (Задание 2 · Алгоритм Прима)",
            self._scene.current_graph,
            directed_fixed=False,
            weighted_fixed=True,
            extra_mode="start_vertex",
            initial_params={"start_vertex": self._scene.start_vertex},
            validator=self._validate_dialog_graph,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_graph is not None:
            start_v = int(dlg.result_params.get("start_vertex", 0))
            self._scene.load_custom_graph(dlg.result_graph, start_vertex=start_v)
            self._sync_start_combo()

    def _on_load_file(self, kind: str) -> None:
        loaded = load_graph_via_file_dialog(
            self,
            "json" if kind == "json" else "csv",
            default_directed=False,
            default_weighted=True,
            validator=self._validate_dialog_graph,
        )
        if loaded is None:
            return
        graph, params = loaded
        start_v = int(params.get("start_vertex", params.get("source", 0)))
        self._scene.load_custom_graph(graph, start_vertex=start_v)
        self._sync_start_combo()

    def refresh_results(self) -> None:
        self._sync_start_combo()
        res = self._scene.last_result
        graph = self._scene.current_graph
        labels = self._scene.vertex_labels()
        n = graph["num_vertices"]
        e_cnt = len(graph["edges"])

        h_ms = f"{res['heap_time_ms']:.4f}" if res["heap_time_ms"] is not None else "—"
        m_ms = f"{res['matrix_time_ms']:.4f}" if res["matrix_time_ms"] is not None else "—"

        if res["status"] == "ok" and res["total_weight"] is not None:
            mst = res["mst_edges"] or []
            self._result_box.setText(
                f"Граф: V={n}, E={e_cnt} · Связный ✓\n"
                f"Вес MST: {res['total_weight']:g} ({len(mst)} рёбер)\n"
                f"Куча heapq: {h_ms} мс | Матрица O(V²): {m_ms} мс"
            )
            mst_keys = {_undirected_key(edge["u"], edge["v"]) for edge in mst}
            self._mst_table.setRowCount(len(graph["edges"]))
            for row, edge in enumerate(graph["edges"]):
                u_lbl = labels[edge["u"]]
                v_lbl = labels[edge["v"]]
                in_tree = _undirected_key(edge["u"], edge["v"]) in mst_keys
                vals = (
                    f"{u_lbl} — {v_lbl}",
                    f"{edge['weight']:g}",
                    "MST ✓" if in_tree else "отсечено",
                )
                for col, txt in enumerate(vals):
                    item = QTableWidgetItem(txt)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self._mst_table.setItem(row, col, item)
        else:
            self._result_box.setText(
                f"Граф: V={n}, E={e_cnt} · Статус: {res['status']}\n"
                f"{res.get('message') or 'Не удалось построить MST.'}\n"
                f"Куча heapq: {h_ms} мс | Матрица O(V²): {m_ms} мс"
            )
            self._mst_table.setRowCount(0)


class Task2Scene(SpaceScene):
    """Сцена задания 2: станции разных форм и кабели с весами (алгоритм Прима)."""

    analysisUpdated = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._edge_map: dict[tuple[int, int], list[SpaceEdgeItem]] = {}
        self._steps: list[dict[str, object]] = []
        self._step_idx = -1

        sample = get_sample_task()
        self.current_graph: GraphData = sample["graph"]
        self.start_vertex: int = sample["start_vertex"]
        self.implementation: PrimImpl = sample["implementation"]
        self.last_result: PrimResult = solve_prim(sample)
        self.load_preset("sample_6v")

    def create_control_panel(self, parent: Optional[QWidget] = None) -> Optional[QWidget]:
        return Task2Panel(self, parent)

    def vertex_labels(self) -> list[str]:
        n = self.current_graph["num_vertices"]
        return list(self.current_graph.get("vertex_labels") or [str(i) for i in range(n)])

    def load_preset(self, key: str) -> None:
        preset = PRESET_GRAPHS[key]
        task = preset_to_task(key, implementation=self.implementation)
        self.current_graph = task["graph"]
        self.start_vertex = task["start_vertex"]
        self._rebuild_scene(preset["pos"])

    def load_custom_graph(self, graph: GraphData, *, start_vertex: int = 0) -> None:
        n = graph["num_vertices"]
        self.current_graph = graph
        self.start_vertex = max(0, min(n - 1, start_vertex)) if n > 0 else 0
        positions = self._compute_orbital_positions(n)
        self._rebuild_scene(positions)

    def set_start_vertex(self, start_vertex: int) -> None:
        self.start_vertex = start_vertex
        show_sub = len(self.nodes) <= 14
        for vid, node in self.nodes.items():
            lbl = self.vertex_labels()[vid]
            node.set_sublabel((f"Старт {lbl}" if vid == self.start_vertex else f"Станция {lbl}") if show_sub else None)
        self.rerun_current()

    def set_implementation(self, impl: PrimImpl) -> None:
        self.implementation = impl
        self.rerun_current()

    def rerun_current(self) -> None:
        task: PrimTask = {
            "graph": self.current_graph,
            "start_vertex": self.start_vertex,
            "implementation": self.implementation,
        }
        self.last_result = solve_prim(task, record_steps=True)
        self._steps = self.last_result["steps"]
        status = self.reset_visualization()
        self.analysisUpdated.emit()
        self.statusChanged.emit(status)

    def _compute_orbital_positions(self, n: int) -> dict[int, tuple[float, float]]:
        if n <= 0:
            return {}
        if n == 1:
            return {0: (0.0, 0.0)}
        positions: dict[int, tuple[float, float]] = {}
        rx, ry = 320.0, 205.0
        for i in range(n):
            ang = -math.pi * 0.5 + (math.tau * i) / n
            positions[i] = (math.cos(ang) * rx, math.sin(ang) * ry)
        return positions

    def _rebuild_scene(self, positions: dict[int, tuple[float, float]]) -> None:
        self.clear_graph()
        self._edge_map.clear()

        n = self.current_graph["num_vertices"]
        shapes: list[NodeShape] = ["solar", "antenna", "cylinder", "sphere"]
        labels = self.vertex_labels()
        radius = 25.0 if n <= 10 else (21.0 if n <= 16 else 18.0)

        for vid in range(n):
            x, y = positions.get(vid, (0.0, 0.0))
            node = self.add_node(
                vid,
                labels[vid],
                x,
                y,
                shape_kind=shapes[vid % len(shapes)],
                radius=radius,
            )
            sub = f"Старт {labels[vid]}" if vid == self.start_vertex else f"Станция {labels[vid]}"
            node.set_sublabel(sub if n <= 14 else None)

        for edge in self.current_graph["edges"]:
            u, v, w = edge["u"], edge["v"], float(edge["weight"])
            if u == v:
                continue
            key = _undirected_key(u, v)
            item = self.add_edge(u, v, directed=False, weight=w, style_kind="cable")
            self._edge_map.setdefault(key, []).append(item)

        self.auto_curve_edges()
        # Разводим параллельные неориентированные рёбра между одной парой вершин
        for items in self._edge_map.values():
            if len(items) > 1:
                mid = (len(items) - 1) * 0.5
                for idx, item in enumerate(items):
                    item.set_curve_offset((idx - mid) * 34.0)

        self.rerun_current()

    def reset_visualization(self) -> str:
        self._step_idx = -1
        for node in self.nodes.values():
            node.set_state("untouched")
        for edge in self.edges:
            edge.set_state("normal")
        n = self.current_graph["num_vertices"]
        e_cnt = len(self.current_graph["edges"])
        labels = self.vertex_labels()
        s_lbl = labels[self.start_vertex] if 0 <= self.start_vertex < len(labels) else "—"
        return f"[{AUTHOR}] Алгоритм Прима (старт={s_lbl}, V={n}, E={e_cnt}). Нажмите «Шаг» или «Авто»."

    def step_forward(self) -> tuple[bool, str]:
        if self._step_idx + 1 >= len(self._steps):
            return False, str(self._steps[-1]["message"]) if self._steps else "Готово."

        self._step_idx += 1
        step = self._steps[self._step_idx]

        queued = set(step.get("queued", []))  # type: ignore[arg-type]
        processed = set(step.get("processed", []))  # type: ignore[arg-type]
        active_edges = {_undirected_key(u, v) for u, v in step.get("active_edges", [])}  # type: ignore[misc]
        selected_edges = {_undirected_key(u, v) for u, v in step.get("selected_edges", [])}  # type: ignore[misc]
        dimmed_edges = {_undirected_key(u, v) for u, v in step.get("dimmed_edges", [])}  # type: ignore[misc]

        for vid, node in self.nodes.items():
            state: VertexState = "untouched"
            if vid in processed:
                state = "processed"
            elif vid in queued:
                state = "queued"
            node.set_state(state)

        for key, items in self._edge_map.items():
            if key in selected_edges:
                # Если между парой вершин несколько параллельных рёбер, подсвечиваем минимальное
                min_item = min(items, key=lambda it: it.weight if it.weight is not None else float("inf"))
                for edge in items:
                    edge.set_state("selected" if edge is min_item else "dimmed")
            elif key in active_edges:
                for edge in items:
                    edge.set_state("active")
            elif key in dimmed_edges:
                for edge in items:
                    edge.set_state("dimmed")
            else:
                for edge in items:
                    edge.set_state("normal")

        has_more = self._step_idx + 1 < len(self._steps)
        return has_more, str(step.get("message", ""))