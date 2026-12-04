"""Общая проверка корректности входных данных для графов и всех 4 заданий."""

import math

from src.core.problem import (
    DijkstraTask,
    FordFulkersonTask,
    GraphData,
    PrimTask,
    TopoSortTask,
)


def validate_graph(graph: GraphData) -> list[str]:
    """Проверяет базовую корректность графа. Возвращает список ошибок (пустой, если всё ок)."""
    errors: list[str] = []
    n = graph["num_vertices"]

    if n < 0:
        errors.append("Количество вершин не может быть отрицательным.")
        return errors

    labels = graph.get("vertex_labels")
    if labels is not None and len(labels) != n:
        errors.append(
            f"Количество меток вершин ({len(labels)}) не совпадает с числом вершин ({n})."
        )

    for edge in graph["edges"]:
        u, v, w = edge["u"], edge["v"], edge["weight"]
        if not (0 <= u < n and 0 <= v < n):
            errors.append(f"Ребро ({u}, {v}) выходит за пределы вершин [0, {n - 1}].")
        if math.isnan(w) or math.isinf(w):
            errors.append(f"Ребро ({u}, {v}) имеет некорректный вес: {w}.")

    return errors


def validate_topo_sort_task(task: TopoSortTask) -> list[str]:
    """Проверяет входные данные задания 1 (топологическая сортировка)."""
    errors = validate_graph(task["graph"])
    if not task["graph"]["directed"]:
        errors.append("Топологическая сортировка требует ориентированный граф (directed=True).")
    if not (task["run_kahn"] or task["run_dfs"]):
        errors.append("Нужно выбрать хотя бы один алгоритм: Кана или DFS.")
    return errors


def validate_prim_task(task: PrimTask) -> list[str]:
    """Проверяет входные данные задания 2 (алгоритм Прима)."""
    errors = validate_graph(task["graph"])
    n = task["graph"]["num_vertices"]
    if task["graph"]["directed"]:
        errors.append("Алгоритм Прима работает с неориентированным графом (directed=False).")
    if n > 0 and not (0 <= task["start_vertex"] < n):
        errors.append(f"Стартовая вершина {task['start_vertex']} вне диапазона [0, {n - 1}].")
    return errors


def validate_dijkstra_task(task: DijkstraTask) -> list[str]:
    """Проверяет входные данные задания 3 (алгоритм Дейкстры)."""
    errors = validate_graph(task["graph"])
    n = task["graph"]["num_vertices"]
    if n > 0 and not (0 <= task["source"] < n):
        errors.append(f"Исходная вершина {task['source']} вне диапазона [0, {n - 1}].")
    target = task.get("target")
    if target is not None and (n == 0 or not (0 <= target < n)):
        errors.append(f"Целевая вершина {target} вне диапазона [0, {n - 1}].")
    for edge in task["graph"]["edges"]:
        if edge["weight"] < 0:
            errors.append(
                f"Алгоритм Дейкстры не допускает отрицательный вес на ребре ({edge['u']}, {edge['v']}): {edge['weight']}."
            )
    return errors


def validate_ford_fulkerson_task(task: FordFulkersonTask) -> list[str]:
    """Проверяет входные данные задания 4 (алгоритм Форда-Фалкерсона)."""
    errors = validate_graph(task["graph"])
    n = task["graph"]["num_vertices"]
    if not task["graph"]["directed"]:
        errors.append("Транспортная сеть должна быть ориентированной (directed=True).")
    if n < 2:
        errors.append("В сети должно быть минимум 2 вершины (исток и сток).")
    else:
        if not (0 <= task["source"] < n):
            errors.append(f"Исток {task['source']} вне диапазона [0, {n - 1}].")
        if not (0 <= task["sink"] < n):
            errors.append(f"Сток {task['sink']} вне диапазона [0, {n - 1}].")
        if task["source"] == task["sink"]:
            errors.append("Исток и сток не могут совпадать.")
    for edge in task["graph"]["edges"]:
        if edge["weight"] < 0:
            errors.append(
                f"Пропускная способность дуги ({edge['u']}, {edge['v']}) не может быть отрицательной: {edge['weight']}."
            )
    return errors
