"""Реализация алгоритма Форда-Фалкерсона для поиска максимального потока и минимального разреза."""

from collections import deque
from dataclasses import dataclass
from time import perf_counter
from typing import Optional

from src.core.problem import (
    Edge,
    FlowEdge,
    FlowStrategy,
    FordFulkersonResult,
    FordFulkersonTask,
)
from src.core.validation import validate_ford_fulkerson_task

EPS = 1e-12
VALID_STRATEGIES: tuple[FlowStrategy, ...] = ("dfs", "bfs", "bad_dfs")


@dataclass
class _ResidualArc:
    """Дуга остаточной сети (прямая или обратная)."""

    to: int     #* куда ведет дуга
    rev: int     #* индекс парной обратной дуги
    cap: float     #* текущая остаточная пропускная способность
    init_cap: float     #* исходная пропускная способность
    use_count: int = 0     #* сколько раз проходили по дуге


def _build_residual_network(
    num_vertices: int,
    edges: list[Edge],
) -> tuple[list[list[_ResidualArc]], list[tuple[int, int]]]:
    """Строит остаточную сеть и сохраняет индексы прямых дуг для каждого ребра."""
    adj: list[list[_ResidualArc]] = [[] for _ in range(num_vertices)]
    forward_refs: list[tuple[int, int]] = []

    for edge in edges:
        u = edge["u"]
        v = edge["v"]
        capacity = float(edge["weight"])

        fwd_idx = len(adj[u])
        rev_idx = len(adj[v])
        if u == v:
            #! Для петли обратная дуга тоже добавляется в adj[u], поэтому её индекс равен fwd_idx + 1.
            rev_idx += 1

        adj[u].append(_ResidualArc(to=v, rev=rev_idx, cap=capacity, init_cap=capacity))
        adj[v].append(_ResidualArc(to=u, rev=fwd_idx, cap=0.0, init_cap=0.0))
        forward_refs.append((u, fwd_idx))

    return adj, forward_refs


def _reconstruct_path(
    source: int,
    sink: int,
    parent_v: list[int],
    parent_arc_idx: list[int],
    adj: list[list[_ResidualArc]],
) -> tuple[list[int], list[tuple[int, int]], float]:
    """Восстанавливает увеличивающий путь от source до sink и вычисляет узкое место."""
    vertices: list[int] = [sink]
    arc_refs: list[tuple[int, int]] = []
    bottleneck = float("inf")

    cur = sink
    while cur != source:
        prev = parent_v[cur]
        arc_idx = parent_arc_idx[cur]
        arc = adj[prev][arc_idx]
        if arc.cap < bottleneck:
            bottleneck = arc.cap
        arc_refs.append((prev, arc_idx))
        vertices.append(prev)
        cur = prev

    vertices.reverse()
    arc_refs.reverse()
    return vertices, arc_refs, bottleneck


def _find_path_bfs(
    adj: list[list[_ResidualArc]],
    source: int,
    sink: int,
) -> Optional[tuple[list[int], list[tuple[int, int]], float]]:
    """Поиск кратчайшего по числу рёбер увеличивающего пути (алгоритм Эдмондса-Карпа)."""
    n = len(adj)
    visited = [False] * n
    parent_v = [-1] * n
    parent_arc_idx = [-1] * n

    queue: deque[int] = deque([source])
    visited[source] = True

    while queue:
        u = queue.popleft()
        for idx, arc in enumerate(adj[u]):
            if arc.cap > EPS and not visited[arc.to]:
                visited[arc.to] = True
                parent_v[arc.to] = u
                parent_arc_idx[arc.to] = idx
                if arc.to == sink:
                    return _reconstruct_path(source, sink, parent_v, parent_arc_idx, adj)
                queue.append(arc.to)

    return None


def _ordered_arc_indices(
    arcs: list[_ResidualArc],
    strategy: FlowStrategy,
) -> list[int]:
    """Возвращает порядок обхода исходящих дуг вершины для DFS."""
    indices = [idx for idx, arc in enumerate(arcs) if arc.cap > EPS]
    if strategy == "bad_dfs":
        #* Сначала пробуем реже использованные дуги с наименьшей остаточной пропускной способностью:
        #* это провоцирует чередование узких перекрёстных путей вместо насыщения прямых.
        indices.sort(key=lambda idx: (arcs[idx].use_count, arcs[idx].cap))
    return indices


def _find_path_dfs(
    adj: list[list[_ResidualArc]],
    source: int,
    sink: int,
    strategy: FlowStrategy,
) -> Optional[tuple[list[int], list[tuple[int, int]], float]]:
    """Итеративный поиск увеличивающего пути в глубину (стандартный или «плохой» порядок)."""
    n = len(adj)
    visited = [False] * n
    parent_v = [-1] * n
    parent_arc_idx = [-1] * n

    visited[source] = True
    stack: list[tuple[int, list[int], int]] = [
        (source, _ordered_arc_indices(adj[source], strategy), 0)
    ]

    while stack:
        u, arc_order, pos = stack[-1]
        if pos >= len(arc_order):
            stack.pop()
            continue

        stack[-1] = (u, arc_order, pos + 1)
        arc_idx = arc_order[pos]
        arc = adj[u][arc_idx]

        if arc.cap > EPS and not visited[arc.to]:
            visited[arc.to] = True
            parent_v[arc.to] = u
            parent_arc_idx[arc.to] = arc_idx
            if arc.to == sink:
                return _reconstruct_path(source, sink, parent_v, parent_arc_idx, adj)
            stack.append((arc.to, _ordered_arc_indices(adj[arc.to], strategy), 0))

    return None


def _find_reachable_from_source(adj: list[list[_ResidualArc]], source: int) -> set[int]: #* для поиска минимального разреза
    """Находит множество вершин S, достижимых из истока в финальной остаточной сети."""
    visited: set[int] = {source}
    queue: deque[int] = deque([source])

    while queue:
        u = queue.popleft()
        for arc in adj[u]:
            if arc.cap > EPS and arc.to not in visited:
                visited.add(arc.to)
                queue.append(arc.to)

    return visited


def _clean_zero(value: float) -> float:
    """Убирает численный шум вокруг нуля после операций с плавающей точкой."""
    return 0.0 if abs(value) <= EPS else value


def _error_result(message: str, elapsed_ms: float = 0.0) -> FordFulkersonResult:
    """Формирует результат с ошибкой валидации или параметров."""
    return FordFulkersonResult(
        status="error",
        max_flow=None,
        min_cut_edges=None,
        min_cut_s=None,
        min_cut_t=None,
        edge_flows=[],
        iterations=0,
        elapsed_ms=elapsed_ms,
        steps=[],
        message=message,
    )


def solve_ford_fulkerson(
    task: FordFulkersonTask,
    *,
    record_steps: bool = True,
    max_iterations: Optional[int] = None,
) -> FordFulkersonResult:
    """Вычисляет максимальный поток и минимальный разрез методом Форда-Фалкерсона.

    Args:
        task: Входная задача (граф сети, исток, сток и стратегия выбора пути).
        record_steps: Сохранять ли детали каждого найденного увеличивающего пути.
        max_iterations: Необязательное ограничение на число итераций (для защиты
            при демонстрации медленной сходимости на больших пропускных способностях).

    Returns:
        FordFulkersonResult со значением максимального потока, минимальным разрезом,
        потоками по дугам, числом итераций, временем работы и шагами.
    """
    start_time = perf_counter()

    errors = validate_ford_fulkerson_task(task)
    strategy = task.get("strategy")
    if strategy not in VALID_STRATEGIES:
        errors.append(
            f"Неизвестная стратегия выбора пути '{strategy}'. Допустимые: {VALID_STRATEGIES}."
        )

    if errors:
        elapsed_ms = (perf_counter() - start_time) * 1000.0
        return _error_result("; ".join(errors), elapsed_ms=elapsed_ms)

    graph = task["graph"]
    n = graph["num_vertices"]
    edges = graph["edges"]
    source = task["source"]
    sink = task["sink"]

    adj, forward_refs = _build_residual_network(n, edges)

    max_flow = 0.0
    iterations = 0
    steps: list[dict[str, object]] = []

    while True:
        if max_iterations is not None and iterations >= max_iterations:
            elapsed_ms = (perf_counter() - start_time) * 1000.0
            return _error_result(
                f"Превышен лимит итераций ({max_iterations}) при стратегии '{strategy}'.",
                elapsed_ms=elapsed_ms,
            )

        if strategy == "bfs":
            found = _find_path_bfs(adj, source, sink)
        else:
            found = _find_path_dfs(adj, source, sink, strategy)

        if found is None:
            break

        path_vertices, arc_refs, bottleneck = found
        iterations += 1
        max_flow += bottleneck

        path_edge_pairs: list[tuple[int, int]] = []
        for u, arc_idx in arc_refs:
            arc = adj[u][arc_idx]
            rev_arc = adj[arc.to][arc.rev]
            arc.cap = _clean_zero(arc.cap - bottleneck)
            rev_arc.cap = _clean_zero(rev_arc.cap + bottleneck)
            arc.use_count += 1
            path_edge_pairs.append((u, arc.to))

        if record_steps:
            steps.append(
                {
                    "iteration": iterations,
                    "path": path_vertices,
                    "path_edges": path_edge_pairs,
                    "bottleneck": bottleneck,
                    "total_flow": max_flow,
                }
            )

    reachable = _find_reachable_from_source(adj, source)
    min_cut_s = sorted(reachable)
    min_cut_t = [v for v in range(n) if v not in reachable]
    min_cut_edges: list[Edge] = [
        Edge(u=e["u"], v=e["v"], weight=e["weight"])
        for e in edges
        if e["u"] in reachable and e["v"] not in reachable
    ]

    edge_flows: list[FlowEdge] = []
    for edge, (u, fwd_idx) in zip(edges, forward_refs):
        arc = adj[u][fwd_idx]
        flow = _clean_zero(arc.init_cap - arc.cap)
        edge_flows.append(
            FlowEdge(
                u=edge["u"],
                v=edge["v"],
                capacity=float(edge["weight"]),
                flow=flow,
            )
        )

    elapsed_ms = (perf_counter() - start_time) * 1000.0
    max_flow = _clean_zero(max_flow)
    if max_flow == 0.0:
        message = (
            "Максимальный поток равен 0 "
            "(исток и сток не связаны путями с положительной пропускной способностью)."
        )
    else:
        message = (
            f"Найден максимальный поток {max_flow:g} за {iterations} итераций "
            f"(стратегия: {strategy})."
        )

    return FordFulkersonResult(
        status="ok",
        max_flow=max_flow,
        min_cut_edges=min_cut_edges,
        min_cut_s=min_cut_s,
        min_cut_t=min_cut_t,
        edge_flows=edge_flows,
        iterations=iterations,
        elapsed_ms=elapsed_ms,
        steps=steps,
        message=message,
    )