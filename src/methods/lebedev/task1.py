"""Задание 1 (Лебедев, Команда 1): Топологическая сортировка — алгоритм Кана и DFS (ПВГ)."""

from __future__ import annotations

import math
import random
import time
from collections import deque
from pathlib import Path
from typing import Any, Literal, Optional, Sequence, Union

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
    TopoSortResult,
    TopoSortTask,
)
from src.core.validation import validate_topo_sort_task
from src.ui.graph_input_dialog import ManualGraphDialog, load_graph_via_file_dialog
from src.ui.scene_base import EdgeState, NodeShape, SpaceEdgeItem, SpaceScene, VertexState

AUTHOR = "Лебедев"
TASK_TYPE = "topological_sort"
AlgoMode = Literal["kahn", "dfs", "both"]

THEORY_NOTES = """\
Теория (на основе лекций по теории графов):
- Ориентированный ациклический граф (DAG) G = (X, U) задаётся исходящими списками смежности Г[i].
- Топологическая сортировка — линейное упорядочение вершин, при котором для каждой дуги (u, v) ∈ U вершина u идёт раньше v.
- Алгоритм Кана (BFS-подход): вычисляем входящие степени in_deg[i]; вершины с in_deg[i] = 0 помещаем в очередь Q. Извлекая вершину i из Q, добавляем её в ответ и уменьшаем in_deg[j] для всех j ∈ Г[i]; при обнулении in_deg[j] помещаем j в Q.
- DFS-версия (поиск в глубину, ПВГ из лекций): поддерживаем массивы num[i] (номер обхода), ftr[i] (предок), tn[i] (время входа) и tk[i] (время выхода). Наличие дуги (i, j) к активной вершине с num[j] ≠ 0 и tk[j] = 0 означает цикл. После обхода всех вершин упорядочиваем их по убыванию меток времени выхода tk[i] (обратный порядок выхода из ПВГ).\
"""

APPLICATIONS = (
    "Сборка программного обеспечения (Makefile / CMake / Ninja): компиляция модулей в порядке, учитывающем зависимости заголовочных файлов и библиотек.",
    "Управление зависимостями пакетов (pip, npm, apt): определение порядка установки и обновления пакетов без нарушения требований.",
    "Планирование учебного плана и задач (DAG-расписание): выбор последовательности изучения дисциплин с пререквизитами или этапов конвейера CI/CD.",
)


def build_adjacency_lists(graph: GraphData) -> list[list[int]]:
    """Строит исходящие списки смежности Г[i] по представлению GraphData."""
    n = graph["num_vertices"]
    gamma: list[list[int]] = [[] for _ in range(n)]
    for edge in graph["edges"]:
        gamma[edge["u"]].append(edge["v"])
    return gamma


def is_valid_topological_order(graph: GraphData, order: list[int]) -> bool:
    """Проверяет, что order является корректной топологической сортировкой графа."""
    n = graph["num_vertices"]
    if len(order) != n:
        return False
    pos = [-1] * n
    for idx, vertex in enumerate(order):
        if not (0 <= vertex < n) or pos[vertex] != -1:
            return False
        pos[vertex] = idx
    return all(pos[edge["u"]] < pos[edge["v"]] for edge in graph["edges"])


def kahn_topological_sort(
    n: int,
    gamma: list[list[int]],
    *,
    record_steps: bool = False,
) -> tuple[Optional[list[int]], list[dict[str, object]]]:
    """Топологическая сортировка алгоритмом Кана (входящие степени + очередь Q)."""
    in_deg = [0] * n
    for u in range(n):
        for v in gamma[u]:
            in_deg[v] += 1

    queue: deque[int] = deque(i for i in range(n) if in_deg[i] == 0)
    order: list[int] = []
    steps: list[dict[str, object]] = []
    selected_edges: list[tuple[int, int]] = []

    if record_steps:
        steps.append(
            {
                "queued": list(queue),
                "processed": [],
                "active_edges": [],
                "selected_edges": [],
                "message": f"[{AUTHOR}] Кан (BFS): в очереди Q вершины с in_deg=0 -> {list(queue)}.",
            }
        )

    while queue:
        u = queue.popleft()
        order.append(u)
        newly_opened: list[tuple[int, int]] = []

        for v in gamma[u]:
            in_deg[v] -= 1
            newly_opened.append((u, v))
            if in_deg[v] == 0:
                queue.append(v)

        if record_steps:
            steps.append(
                {
                    "queued": list(queue),
                    "processed": list(order),
                    "active_edges": list(newly_opened),
                    "selected_edges": list(selected_edges),
                    "message": (
                        f"[{AUTHOR}] Кан (BFS): обработан модуль {u}, очередь Q={list(queue)}."
                    ),
                }
            )
            selected_edges.extend(newly_opened)

    if len(order) != n:
        if record_steps:
            steps.append(
                {
                    "queued": [],
                    "processed": list(order),
                    "active_edges": [],
                    "selected_edges": list(selected_edges),
                    "message": f"[{AUTHOR}] Кан (BFS): обнаружен цикл (обработано {len(order)} из {n}).",
                }
            )
        return None, steps

    if record_steps:
        order_str = " → ".join(map(str, order))
        steps.append(
            {
                "queued": [],
                "processed": list(order),
                "active_edges": [],
                "selected_edges": list(selected_edges),
                "message": f"[{AUTHOR}] Итог Кана: {order_str}.",
            }
        )

    return order, steps


def dfs_topological_sort(
    n: int,
    gamma: list[list[int]],
    *,
    record_steps: bool = False,
) -> tuple[Optional[list[int]], dict[str, list[int]], list[dict[str, object]]]:
    """Топологическая сортировка через ПВГ (DFS) по убыванию времени выхода tk[i]."""
    num = [0] * n
    ftr = [0] * n
    tn = [0] * n
    tk = [0] * n
    clock = 0
    k = 1
    post_order: list[int] = []
    steps: list[dict[str, object]] = []
    tree_edges: list[tuple[int, int]] = []
    done_edges: list[tuple[int, int]] = []

    for start in range(n):
        if num[start] != 0:
            continue

        clock += 1
        tn[start] = clock
        num[start] = k
        k += 1
        stack: list[tuple[int, object]] = [(start, iter(gamma[start]))]

        if record_steps:
            steps.append(
                {
                    "queued": [item[0] for item in stack],
                    "processed": list(post_order),
                    "active_edges": list(tree_edges),
                    "selected_edges": list(done_edges),
                    "message": f"[{AUTHOR}] ПВГ (DFS): старт с {start} (num={num[start]}, tn={tn[start]}).",
                }
            )

        while stack:
            u, it = stack[-1]
            v = next(it, -1)  # type: ignore[arg-type]
            if v != -1:
                if num[v] == 0:
                    ftr[v] = u + 1
                    clock += 1
                    tn[v] = clock
                    num[v] = k
                    k += 1
                    stack.append((v, iter(gamma[v])))
                    if record_steps:
                        tree_edges.append((u, v))
                        steps.append(
                            {
                                "queued": [item[0] for item in stack],
                                "processed": list(post_order),
                                "active_edges": [(u, v)],
                                "selected_edges": list(done_edges),
                                "message": f"[{AUTHOR}] ПВГ (DFS): переход {u} → {v} (tn={tn[v]}).",
                            }
                        )
                elif tk[v] == 0:
                    if record_steps:
                        steps.append(
                            {
                                "queued": [item[0] for item in stack],
                                "processed": list(post_order),
                                "active_edges": [(u, v)],
                                "selected_edges": list(done_edges),
                                "message": f"[{AUTHOR}] ПВГ (DFS): обратная дуга {u} → {v}, обнаружен цикл!",
                            }
                        )
                    return None, {"num": num, "ftr": ftr, "tn": tn, "tk": tk}, steps
            else:
                stack.pop()
                clock += 1
                tk[u] = clock
                post_order.append(u)
                if record_steps:
                    done_edges.extend((u, w) for w in gamma[u])
                    steps.append(
                        {
                            "queued": [item[0] for item in stack],
                            "processed": list(post_order),
                            "active_edges": [],
                            "selected_edges": list(done_edges),
                            "message": f"[{AUTHOR}] ПВГ (DFS): выход из {u} (tn={tn[u]}, tk={tk[u]}).",
                        }
                    )

    order = post_order[::-1]
    if record_steps:
        order_str = " → ".join(map(str, order))
        steps.append(
            {
                "queued": [],
                "processed": list(order),
                "active_edges": [],
                "selected_edges": list(done_edges),
                "message": f"[{AUTHOR}] Итог ПВГ (убывание tk): {order_str}.",
            }
        )
    return order, {"num": num, "ftr": ftr, "tn": tn, "tk": tk}, steps


def solve_topological_sort_detailed(
    task: TopoSortTask,
    *,
    record_steps: bool = True,
    step_mode: AlgoMode = "both",
) -> tuple[TopoSortResult, dict[str, list[int]]]:
    """Полное решение задания 1 с возвратом результата и лекционных массивов ПВГ."""
    errors = validate_topo_sort_task(task)
    empty_meta: dict[str, list[int]] = {"num": [], "ftr": [], "tn": [], "tk": []}
    if errors:
        return {
            "status": "error",
            "is_dag": False,
            "kahn_order": None,
            "dfs_order": None,
            "kahn_valid": None,
            "dfs_valid": None,
            "orders_differ": None,
            "kahn_time_ms": None,
            "dfs_time_ms": None,
            "steps": [],
            "message": "; ".join(errors),
        }, empty_meta

    graph = task["graph"]
    n = graph["num_vertices"]
    gamma = build_adjacency_lists(graph)

    kahn_order: Optional[list[int]] = None
    dfs_order: Optional[list[int]] = None
    kahn_time_ms: Optional[float] = None
    dfs_time_ms: Optional[float] = None
    kahn_steps: list[dict[str, object]] = []
    dfs_steps: list[dict[str, object]] = []
    dfs_meta: dict[str, list[int]] = empty_meta

    if task["run_kahn"]:
        t0 = time.perf_counter()
        kahn_order, kahn_steps = kahn_topological_sort(n, gamma, record_steps=record_steps)
        kahn_time_ms = (time.perf_counter() - t0) * 1000.0

    if task["run_dfs"]:
        t0 = time.perf_counter()
        dfs_order, dfs_meta, dfs_steps = dfs_topological_sort(n, gamma, record_steps=record_steps)
        dfs_time_ms = (time.perf_counter() - t0) * 1000.0

    is_dag = (kahn_order is not None if task["run_kahn"] else True) and (
        dfs_order is not None if task["run_dfs"] else True
    )
    kahn_valid = is_valid_topological_order(graph, kahn_order) if kahn_order is not None else None
    dfs_valid = is_valid_topological_order(graph, dfs_order) if dfs_order is not None else None
    orders_differ = (
        kahn_order != dfs_order
        if (kahn_order is not None and dfs_order is not None)
        else None
    )

    if step_mode == "kahn":
        steps = kahn_steps
    elif step_mode == "dfs":
        steps = dfs_steps
    else:
        steps = list(kahn_steps)
        if kahn_steps and dfs_steps:
            steps.append(
                {
                    "queued": [],
                    "processed": [],
                    "active_edges": [],
                    "selected_edges": [],
                    "message": f"[{AUTHOR}] Переход ко 2-му алгоритму: DFS (ПВГ) по времени выхода tk.",
                }
            )
        steps.extend(dfs_steps)

    status = "ok" if is_dag else "no_solution"
    message = (
        "Обе топологические сортировки корректны."
        if is_dag
        else "Граф содержит ориентированный цикл, топологическая сортировка невозможна."
    )

    return {
        "status": status,
        "is_dag": is_dag,
        "kahn_order": kahn_order,
        "dfs_order": dfs_order,
        "kahn_valid": kahn_valid,
        "dfs_valid": dfs_valid,
        "orders_differ": orders_differ,
        "kahn_time_ms": kahn_time_ms,
        "dfs_time_ms": dfs_time_ms,
        "steps": steps,
        "message": message,
    }, dfs_meta


def solve_topological_sort(task: TopoSortTask, *, record_steps: bool = True) -> TopoSortResult:
    """Решает задание 1: запускает алгоритм Кана и/или DFS-версию на заданном графе."""
    res, _ = solve_topological_sort_detailed(task, record_steps=record_steps, step_mode="kahn")
    return res


def get_sample_task() -> TopoSortTask:
    """Демонстрационный DAG (7 вершин), на котором порядки Кана и DFS различны."""
    edges: list[Edge] = [
        {"u": 0, "v": 2, "weight": 1.0},
        {"u": 0, "v": 3, "weight": 1.0},
        {"u": 1, "v": 3, "weight": 1.0},
        {"u": 2, "v": 4, "weight": 1.0},
        {"u": 3, "v": 4, "weight": 1.0},
        {"u": 3, "v": 5, "weight": 1.0},
        {"u": 4, "v": 6, "weight": 1.0},
        {"u": 5, "v": 6, "weight": 1.0},
    ]
    graph: GraphData = {
        "num_vertices": 7,
        "edges": edges,
        "directed": True,
        "weighted": False,
        "vertex_labels": ["0", "1", "2", "3", "4", "5", "6"],
    }
    return {"graph": graph, "run_kahn": True, "run_dfs": True}


def get_cyclic_sample_graph() -> GraphData:
    """Демонстрационный ориентированный граф с циклом для проверки обнаружения циклов."""
    edges: list[Edge] = [
        {"u": 0, "v": 1, "weight": 1.0},
        {"u": 1, "v": 2, "weight": 1.0},
        {"u": 2, "v": 3, "weight": 1.0},
        {"u": 3, "v": 1, "weight": 1.0},
        {"u": 2, "v": 4, "weight": 1.0},
        {"u": 4, "v": 5, "weight": 1.0},
    ]
    return {
        "num_vertices": 6,
        "edges": edges,
        "directed": True,
        "weighted": False,
        "vertex_labels": ["0", "1", "2", "3", "4", "5"],
    }


def generate_random_dag(
    num_vertices: int,
    avg_out_degree: int = 3,
    seed: int = 42,
) -> GraphData:
    """Генерирует случайный DAG на num_vertices вершинах без циклов."""
    rng = random.Random(seed)
    perm = list(range(num_vertices))
    rng.shuffle(perm)

    max_edges = num_vertices * (num_vertices - 1) // 2
    target_edges = min(max_edges, num_vertices * avg_out_degree)

    edges: list[Edge] = []
    seen: set[tuple[int, int]] = set()
    while len(edges) < target_edges:
        a = rng.randrange(num_vertices - 1)
        b = rng.randrange(a + 1, num_vertices)
        u, v = perm[a], perm[b]
        pair = (u, v)
        if pair not in seen:
            seen.add(pair)
            edges.append({"u": u, "v": v, "weight": 1.0})

    return {
        "num_vertices": num_vertices,
        "edges": edges,
        "directed": True,
        "weighted": False,
        "vertex_labels": [str(i) for i in range(num_vertices)] if num_vertices <= 40 else None,
    }


def run_benchmark() -> ExperimentResult:
    """Реальный эксперимент на 5 случайных DAG: V = 10, 100, 1000, 5000, 10000."""
    sizes = (10, 100, 1000, 5000, 10000)
    points: list[BenchmarkPoint] = []

    for idx, n in enumerate(sizes):
        dag = generate_random_dag(n, avg_out_degree=3, seed=100 + idx)
        gamma = build_adjacency_lists(dag)
        num_edges = len(dag["edges"])
        repeats = 20 if n <= 100 else (5 if n <= 1000 else 2)

        t0 = time.perf_counter()
        kahn_ok = True
        for _ in range(repeats):
            order, _ = kahn_topological_sort(n, gamma, record_steps=False)
            kahn_ok = kahn_ok and (order is not None)
        kahn_ms = ((time.perf_counter() - t0) * 1000.0) / repeats

        t0 = time.perf_counter()
        dfs_ok = True
        for _ in range(repeats):
            order, _meta, _ = dfs_topological_sort(n, gamma, record_steps=False)
            dfs_ok = dfs_ok and (order is not None)
        dfs_ms = ((time.perf_counter() - t0) * 1000.0) / repeats

        assert kahn_ok and dfs_ok, f"Сгенерированный граф V={n} должен быть DAG"

        points.append(
            {
                "algorithm": "Kahn (BFS)",
                "num_vertices": n,
                "num_edges": num_edges,
                "elapsed_ms": round(kahn_ms, 4),
                "density_label": "E≈3V",
                "iterations": None,
            }
        )
        points.append(
            {
                "algorithm": "DFS (ПВГ)",
                "num_vertices": n,
                "num_edges": num_edges,
                "elapsed_ms": round(dfs_ms, 4),
                "density_label": "E≈3V",
                "iterations": None,
            }
        )

    return {
        "task_type": TASK_TYPE,
        "points": points,
        "summary": "5 случайных DAG (V = 10..10000, E ≈ 3V): оба алгоритма линейны O(V + E).",
    }


run_stub = solve_topological_sort
run_benchmark_stub = run_benchmark


def build_manual_topo_task(
    edges: Union[str, Sequence[tuple[VertexRef, VertexRef, float]], Sequence[tuple[VertexRef, VertexRef]]],
    *,
    vertex_labels: Optional[Sequence[str]] = None,
    num_vertices: Optional[int] = None,
    run_kahn: bool = True,
    run_dfs: bool = True,
) -> TopoSortTask:
    """Создаёт и валидирует TopoSortTask из ручного списка рёбер или текста."""
    if isinstance(edges, str):
        parsed: Sequence[tuple[VertexRef, VertexRef, float]] = parse_edge_list_lines(
            edges, default_weight=1.0, weighted=False
        )
    else:
        parsed = [
            (e[0], e[1], float(e[2]) if len(e) == 3 else 1.0)  # type: ignore[misc]
            for e in edges
        ]
    graph = build_graph_from_edge_tuples(
        parsed,
        directed=True,
        weighted=False,
        vertex_labels=vertex_labels,
        num_vertices=num_vertices,
    )
    task: TopoSortTask = {"graph": graph, "run_kahn": run_kahn, "run_dfs": run_dfs}
    errors = validate_topo_sort_task(task)
    if graph["num_vertices"] == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")
    if errors:
        raise ValueError("; ".join(errors))
    return task


def load_topo_task_from_json(
    source: Union[str, Path],
    *,
    from_file: bool = True,
    run_kahn: bool = True,
    run_dfs: bool = True,
) -> TopoSortTask:
    """Загружает и валидирует TopoSortTask из JSON-файла или JSON-строки."""
    if from_file:
        graph, _ = load_graph_from_json_file(source, default_directed=True, default_weighted=False)
    else:
        graph, _ = parse_graph_json(str(source), default_directed=True, default_weighted=False)
    task: TopoSortTask = {"graph": graph, "run_kahn": run_kahn, "run_dfs": run_dfs}
    errors = validate_topo_sort_task(task)
    if graph["num_vertices"] == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")
    if errors:
        raise ValueError("; ".join(errors))
    return task


def load_topo_task_from_csv(
    source: Union[str, Path],
    *,
    from_file: bool = True,
    run_kahn: bool = True,
    run_dfs: bool = True,
) -> TopoSortTask:
    """Загружает и валидирует TopoSortTask из CSV-файла или CSV-строки."""
    if from_file:
        graph, _ = load_graph_from_csv_file(source, default_directed=True, default_weighted=False)
    else:
        graph, _ = parse_graph_csv(str(source), default_directed=True, default_weighted=False)
    task: TopoSortTask = {"graph": graph, "run_kahn": run_kahn, "run_dfs": run_dfs}
    errors = validate_topo_sort_task(task)
    if graph["num_vertices"] == 0:
        errors.append("Граф должен содержать хотя бы одну вершину.")
    if errors:
        raise ValueError("; ".join(errors))
    return task


def format_report() -> str:
    """Формирует полный отчёт по Заданию 1 (Теория, Практика, Эксперимент, Применение)."""
    task = get_sample_task()
    result, meta = solve_topological_sort_detailed(task, record_steps=False)
    bench = run_benchmark()

    lines: list[str] = [
        "=== Команда 1 · Задание 1 (Лебедев): Топологическая сортировка ===",
        "",
        THEORY_NOTES,
        "",
        "Практика (демонстрационный DAG, V=7, E=8):",
        f"- Порядок Кана (BFS): {result['kahn_order']} (корректен={result['kahn_valid']}, время={result['kahn_time_ms']:.4f} мс)",
        f"- Порядок DFS (ПВГ):  {result['dfs_order']} (корректен={result['dfs_valid']}, время={result['dfs_time_ms']:.4f} мс)",
        f"- Порядки различаются: {result['orders_differ']}",
        f"- Метки ПВГ: num={meta['num']}, ftr={meta['ftr']}, tn={meta['tn']}, tk={meta['tk']}",
        "",
        "Эксперимент (5 случайных DAG, V = 10, 100, 1000, 5000, 10000):",
    ]

    by_v: dict[int, dict[str, BenchmarkPoint]] = {}
    for pt in bench["points"]:
        by_v.setdefault(pt["num_vertices"], {})[pt["algorithm"]] = pt
    for v in sorted(by_v):
        k_pt = by_v[v]["Kahn (BFS)"]
        d_pt = by_v[v]["DFS (ПВГ)"]
        lines.append(
            f"  V={v:5d}, E={k_pt['num_edges']:5d} | "
            f"Kahn: {k_pt['elapsed_ms']:8.4f} мс | DFS (ПВГ): {d_pt['elapsed_ms']:8.4f} мс"
        )

    lines.extend(
        [
            "Почему DFS (ПВГ) обычно быстрее алгоритма Кана:",
            "  Оба алгоритма имеют линейную асимптотику O(V + E), но алгоритм Кана делает дополнительный",
            "  проход для подсчёта входящих степеней, хранит/обновляет массив in_deg и выполняет операции",
            "  очереди (push/pop) для каждой вершины. DFS делает один проход, просто записывая вершины по tk.",
            "",
            "Применение в реальных задачах:",
        ]
    )
    for idx, app_text in enumerate(APPLICATIONS, 1):
        lines.append(f"  {idx}. {app_text}")

    return "\n".join(lines)


class Task1Panel(QFrame):
    """Боковая панель Задания 1: выбор метода, генератор рандомных DAG, прогон и сравнение."""

    experimentRequested = Signal()

    def __init__(self, scene: Task1Scene, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._scene = scene
        self._seed_counter = 42

        self.setObjectName("Task1Panel")
        self.setFixedWidth(340)
        self.setStyleSheet(
            """
            #Task1Panel {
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
        layout.setSpacing(10)

        # Заголовок панели
        hdr = QLabel("ЗАДАНИЕ 1 · ЛЕБЕДЕВ", body)
        hdr.setFont(QFont("Monospace", 10, QFont.Weight.Bold))
        hdr.setStyleSheet("color: #f8fafc;")
        layout.addWidget(hdr)

        # 1. Выбор метода визуализации
        m_title = QLabel("МЕТОД ВИЗУАЛИЗАЦИИ", body)
        m_title.setObjectName("SectionTitle")
        layout.addWidget(m_title)

        self._mode_combo = QComboBox(body)
        self._mode_combo.addItem("Оба по очереди (Кан → ПВГ)", "both")
        self._mode_combo.addItem("Алгоритм Кана (BFS, in_deg)", "kahn")
        self._mode_combo.addItem("DFS-версия (ПВГ, время tk)", "dfs")
        self._mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        layout.addWidget(self._mode_combo)

        # 2. Генерация случайного DAG
        g_title = QLabel("ГЕНЕРАЦИЯ И ВЫБОР ГРАФА", body)
        g_title.setObjectName("SectionTitle")
        layout.addWidget(g_title)

        params_grid = QGridLayout()
        params_grid.setSpacing(6)

        params_grid.addWidget(QLabel("Вершины V:", body), 0, 0)
        self._v_spin = QSpinBox(body)
        self._v_spin.setRange(4, 24)
        self._v_spin.setValue(9)
        params_grid.addWidget(self._v_spin, 0, 1)

        params_grid.addWidget(QLabel("Связи E/V:", body), 1, 0)
        self._deg_spin = QSpinBox(body)
        self._deg_spin.setRange(1, 5)
        self._deg_spin.setValue(2)
        params_grid.addWidget(self._deg_spin, 1, 1)

        params_grid.addWidget(QLabel("Seed:", body), 2, 0)
        self._seed_spin = QSpinBox(body)
        self._seed_spin.setRange(1, 99999)
        self._seed_spin.setValue(42)
        params_grid.addWidget(self._seed_spin, 2, 1)

        layout.addLayout(params_grid)

        gen_row = QHBoxLayout()
        gen_row.setSpacing(6)
        self._gen_dag_btn = QPushButton("Случайный DAG", body)
        self._gen_dag_btn.clicked.connect(self._on_generate_dag)
        self._sample_btn = QPushButton("Учебный (7)", body)
        self._sample_btn.clicked.connect(self._on_load_sample)
        gen_row.addWidget(self._gen_dag_btn)
        gen_row.addWidget(self._sample_btn)
        layout.addLayout(gen_row)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(6)
        self._cycle_btn = QPushButton("Граф с циклом", body)
        self._cycle_btn.clicked.connect(self._on_load_cycle)
        self._run_btn = QPushButton("▶ Прогон и сравнение", body)
        self._run_btn.setObjectName("PrimaryRunBtn")
        self._run_btn.clicked.connect(self._on_run_compare)
        preset_row.addWidget(self._cycle_btn)
        preset_row.addWidget(self._run_btn)
        layout.addLayout(preset_row)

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

        # 3. Сравнение результатов
        c_title = QLabel("СРАВНЕНИЕ КАН И DFS (ПВГ)", body)
        c_title.setObjectName("SectionTitle")
        layout.addWidget(c_title)

        self._result_box = QLabel("", body)
        self._result_box.setObjectName("ResultBox")
        self._result_box.setWordWrap(True)
        self._result_box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self._result_box)

        # 4. Таблица меток ПВГ из лекции
        t_title = QLabel("ЛЕКЦИОННЫЕ МЕТКИ ПВГ (num, ftr, tn, tk)", body)
        t_title.setObjectName("SectionTitle")
        layout.addWidget(t_title)

        self._meta_table = QTableWidget(0, 5, body)
        self._meta_table.setHorizontalHeaderLabels(["v", "num", "ftr", "tn", "tk"])
        self._meta_table.verticalHeader().setVisible(False)
        self._meta_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._meta_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._meta_table.setMinimumHeight(185)
        layout.addWidget(self._meta_table)

        # 5. Подробный эксперимент (10..10000)
        self._bench_btn = QPushButton("📊 Эксперимент (V = 10..10000)", body)
        self._bench_btn.clicked.connect(self.experimentRequested.emit)
        layout.addWidget(self._bench_btn)

        layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll)

    def _on_mode_changed(self) -> None:
        mode = self._mode_combo.currentData()
        if mode in ("kahn", "dfs", "both"):
            self._scene.set_algorithm_mode(mode)

    def _on_generate_dag(self) -> None:
        self._seed_counter += 1
        self._seed_spin.setValue(self._seed_counter)
        self._scene.load_random_dag(
            num_vertices=self._v_spin.value(),
            avg_out_degree=self._deg_spin.value(),
            seed=self._seed_spin.value(),
        )

    def _on_load_sample(self) -> None:
        self._scene.load_sample_dag()

    def _on_load_cycle(self) -> None:
        self._scene.load_cyclic_graph()

    def _on_run_compare(self) -> None:
        self._scene.rerun_current_graph()

    def _validate_dialog_graph(self, graph: GraphData, _params: dict[str, Any]) -> list[str]:
        task: TopoSortTask = {"graph": graph, "run_kahn": True, "run_dfs": True}
        errors = validate_topo_sort_task(task)
        if graph["num_vertices"] == 0:
            errors.append("Граф должен содержать хотя бы одну вершину.")
        return errors

    def _on_manual_input(self) -> None:
        dlg = ManualGraphDialog(
            "Ручной ввод графа (Задание 1 · Топологическая сортировка)",
            self._scene.current_graph,
            directed_fixed=True,
            weighted_fixed=False,
            extra_mode="none",
            validator=self._validate_dialog_graph,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_graph is not None:
            self._scene.load_graph(dlg.result_graph)

    def _on_load_file(self, kind: str) -> None:
        loaded = load_graph_via_file_dialog(
            self,
            "json" if kind == "json" else "csv",
            default_directed=True,
            default_weighted=False,
            validator=self._validate_dialog_graph,
        )
        if loaded is None:
            return
        graph, _params = loaded
        self._scene.load_graph(graph)

    def refresh_results(self) -> None:
        graph = self._scene.current_graph
        res = self._scene.last_result
        meta = self._scene.last_dfs_meta
        n = graph["num_vertices"]
        e = len(graph["edges"])
        labels = graph.get("vertex_labels") or [str(i) for i in range(n)]

        if res["is_dag"]:
            k_str = ", ".join(labels[v] for v in (res["kahn_order"] or []))
            d_str = ", ".join(labels[v] for v in (res["dfs_order"] or []))
            diff_txt = "различаются (оба корректны)" if res["orders_differ"] else "совпадают (оба корректны)"
            k_ms = f"{res['kahn_time_ms']:.4f}" if res["kahn_time_ms"] is not None else "—"
            d_ms = f"{res['dfs_time_ms']:.4f}" if res["dfs_time_ms"] is not None else "—"
            summary = (
                f"Граф: V={n}, E={e} · Статус: DAG ✓\n"
                f"Кан (BFS): [{k_str}]\n"
                f"  валиден={res['kahn_valid']}, время={k_ms} мс\n"
                f"DFS (ПВГ): [{d_str}]\n"
                f"  валиден={res['dfs_valid']}, время={d_ms} мс\n"
                f"Порядки: {diff_txt}"
            )
        else:
            summary = (
                f"Граф: V={n}, E={e} · Статус: ЕСТЬ ЦИКЛ ✕\n"
                f"{res.get('message') or 'Топологическая сортировка невозможна.'}"
            )
        self._result_box.setText(summary)

        num = meta.get("num", [])
        ftr = meta.get("ftr", [])
        tn = meta.get("tn", [])
        tk = meta.get("tk", [])
        self._meta_table.setRowCount(n)
        for row in range(n):
            vals = (
                labels[row] if row < len(labels) else str(row),
                str(num[row]) if row < len(num) else "—",
                str(ftr[row]) if row < len(ftr) else "—",
                str(tn[row]) if row < len(tn) else "—",
                str(tk[row]) if row < len(tk) else "—",
            )
            for col, text in enumerate(vals):
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._meta_table.setItem(row, col, item)


class Task1Scene(SpaceScene):
    """Сцена задания 1: модули станции с номерами, лучи со стрелками и выбор метода."""

    analysisUpdated = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._edge_map: dict[tuple[int, int], SpaceEdgeItem] = {}
        self._steps: list[dict[str, object]] = []
        self._step_idx = -1
        self.algo_mode: AlgoMode = "both"
        self.current_graph: GraphData = get_sample_task()["graph"]
        self.last_result: TopoSortResult = {
            "status": "ok",
            "is_dag": True,
            "kahn_order": [],
            "dfs_order": [],
            "kahn_valid": True,
            "dfs_valid": True,
            "orders_differ": False,
            "kahn_time_ms": 0.0,
            "dfs_time_ms": 0.0,
            "steps": [],
            "message": None,
        }
        self.last_dfs_meta: dict[str, list[int]] = {"num": [], "ftr": [], "tn": [], "tk": []}
        self.load_sample_dag()

    def create_control_panel(self, parent: Optional[QWidget] = None) -> Optional[QWidget]:
        return Task1Panel(self, parent)

    def set_algorithm_mode(self, mode: AlgoMode) -> None:
        self.algo_mode = mode
        self.rerun_current_graph()
        self.statusChanged.emit(self.reset_visualization())

    def load_sample_dag(self) -> None:
        self.load_graph(get_sample_task()["graph"], use_sample_positions=True)

    def load_random_dag(self, num_vertices: int, avg_out_degree: int, seed: int) -> None:
        self.load_graph(generate_random_dag(num_vertices, avg_out_degree=avg_out_degree, seed=seed))

    def load_cyclic_graph(self) -> None:
        self.load_graph(get_cyclic_sample_graph())

    def rerun_current_graph(self) -> None:
        task: TopoSortTask = {"graph": self.current_graph, "run_kahn": True, "run_dfs": True}
        self.last_result, self.last_dfs_meta = solve_topological_sort_detailed(
            task,
            record_steps=True,
            step_mode=self.algo_mode,
        )
        self._steps = self.last_result["steps"]
        status = self.reset_visualization()
        self.analysisUpdated.emit()
        self.statusChanged.emit(status)

    def _compute_positions(self, graph: GraphData, *, use_sample_positions: bool) -> dict[int, tuple[float, float]]:
        n = graph["num_vertices"]
        if use_sample_positions and n == 7:
            return {
                0: (-340.0, -110.0),
                1: (-340.0, 110.0),
                2: (-130.0, -145.0),
                3: (-120.0, 45.0),
                4: (110.0, -80.0),
                5: (110.0, 125.0),
                6: (330.0, 15.0),
            }

        # Послойная раскладка с минимизацией пересечений (бароцентрическая сортировка)
        order = self.last_result.get("kahn_order")
        if self.last_result["is_dag"] and order:
            levels = [0] * n
            incoming: list[list[int]] = [[] for _ in range(n)]
            outgoing: list[list[int]] = [[] for _ in range(n)]
            for edge in graph["edges"]:
                u, v = edge["u"], edge["v"]
                incoming[v].append(u)
                outgoing[u].append(v)

            for v in order:
                if incoming[v]:
                    levels[v] = max(levels[u] + 1 for u in incoming[v])

            by_level: dict[int, list[int]] = {}
            for v in order:
                by_level.setdefault(levels[v], []).append(v)

            num_levels = max(by_level.keys(), default=0) + 1
            rank_in_layer: dict[int, float] = {}
            for lvl in range(num_levels):
                for idx, v in enumerate(by_level.get(lvl, [])):
                    rank_in_layer[v] = float(idx)

            # 4 прохода бароцентрического упорядочения внутри слоёв (вперёд и назад)
            for _ in range(2):
                for lvl in range(1, num_levels):
                    verts = by_level.get(lvl, [])
                    verts.sort(
                        key=lambda v: (
                            sum(rank_in_layer[u] for u in incoming[v]) / len(incoming[v])
                            if incoming[v]
                            else rank_in_layer[v]
                        )
                    )
                    for idx, v in enumerate(verts):
                        rank_in_layer[v] = float(idx)
                for lvl in range(num_levels - 2, -1, -1):
                    verts = by_level.get(lvl, [])
                    verts.sort(
                        key=lambda v: (
                            sum(rank_in_layer[w] for w in outgoing[v]) / len(outgoing[v])
                            if outgoing[v]
                            else rank_in_layer[v]
                        )
                    )
                    for idx, v in enumerate(verts):
                        rank_in_layer[v] = float(idx)

            x_span = min(780.0, max(360.0, (num_levels - 1) * 155.0))
            positions: dict[int, tuple[float, float]] = {}
            for lvl in range(num_levels):
                verts = by_level.get(lvl, [])
                if not verts:
                    continue
                x = 0.0 if num_levels == 1 else -x_span * 0.5 + (lvl / (num_levels - 1)) * x_span
                cnt = len(verts)
                if cnt == 1:
                    # Сдвигаем одиночные слои от общей оси y=0, чтобы длинные дуги не резали промежуточные модули
                    v = verts[0]
                    neighbors = [w for w in (incoming[v] + outgoing[v]) if w in positions]
                    if neighbors:
                        avg_y = sum(positions[w][1] for w in neighbors) / len(neighbors)
                        y = max(-160.0, min(160.0, avg_y + (52.0 if lvl % 2 == 0 else -52.0)))
                    else:
                        y = 58.0 if lvl % 2 == 0 else -58.0
                    positions[v] = (x, y)
                else:
                    y_span = min(440.0, max(165.0, (cnt - 1) * 118.0))
                    for idx, v in enumerate(verts):
                        y = -y_span * 0.5 + (idx / (cnt - 1)) * y_span
                        x_jitter = ((idx % 2) - 0.5) * 28.0 if cnt >= 3 else 0.0
                        positions[v] = (x + x_jitter, y)
            return positions

        # Круговая орбитальная раскладка (для графов с циклом)
        positions = {}
        rx, ry = 310.0, 200.0
        for i in range(n):
            ang = -math.pi * 0.5 + (math.tau * i) / max(1, n)
            positions[i] = (math.cos(ang) * rx, math.sin(ang) * ry)
        return positions

    def load_graph(self, graph: GraphData, *, use_sample_positions: bool = False) -> None:
        self.current_graph = graph
        task: TopoSortTask = {"graph": graph, "run_kahn": True, "run_dfs": True}
        self.last_result, self.last_dfs_meta = solve_topological_sort_detailed(
            task,
            record_steps=True,
            step_mode=self.algo_mode,
        )
        self._steps = self.last_result["steps"]

        self.clear_graph()
        self._edge_map.clear()

        n = graph["num_vertices"]
        positions = self._compute_positions(graph, use_sample_positions=use_sample_positions)
        shapes: list[NodeShape] = ["solar", "cylinder"]
        labels = graph.get("vertex_labels") or [str(i) for i in range(n)]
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
            node.set_sublabel(f"Модуль {vid}" if n <= 12 else None)

        for edge in graph["edges"]:
            u, v = edge["u"], edge["v"]
            if (u, v) in self._edge_map:
                continue
            item = self.add_edge(u, v, directed=True, weight=None, style_kind="beam")
            self._edge_map[(u, v)] = item

        self.auto_curve_edges()
        status = self.reset_visualization()
        self.analysisUpdated.emit()
        self.statusChanged.emit(status)

    def reset_visualization(self) -> str:
        self._step_idx = -1
        for node in self.nodes.values():
            node.set_state("untouched")
        for edge in self.edges:
            edge.set_state("normal")
        mode_names = {"kahn": "Кан (BFS)", "dfs": "DFS (ПВГ)", "both": "Кан + DFS (ПВГ)"}
        n = self.current_graph["num_vertices"]
        e = len(self.current_graph["edges"])
        return f"[{AUTHOR}] {mode_names[self.algo_mode]} · V={n}, E={e}. Нажмите «Шаг» или «Авто»."

    def step_forward(self) -> tuple[bool, str]:
        if self._step_idx + 1 >= len(self._steps):
            return False, self._steps[-1]["message"] if self._steps else "Готово."  # type: ignore[return-value]

        self._step_idx += 1
        step = self._steps[self._step_idx]

        queued = set(step.get("queued", []))  # type: ignore[arg-type]
        processed = set(step.get("processed", []))  # type: ignore[arg-type]
        active_edges = set(step.get("active_edges", []))  # type: ignore[arg-type]
        selected_edges = set(step.get("selected_edges", []))  # type: ignore[arg-type]

        for vid, node in self.nodes.items():
            state: VertexState = "untouched"
            if vid in processed:
                state = "processed"
            elif vid in queued:
                state = "queued"
            node.set_state(state)

        for key, edge in self._edge_map.items():
            estate: EdgeState = "normal"
            if key in active_edges:
                estate = "active"
            elif key in selected_edges:
                estate = "selected"
            edge.set_state(estate)

        has_more = self._step_idx + 1 < len(self._steps)
        return has_more, str(step.get("message", ""))


if __name__ == "__main__":
    print(format_report())
