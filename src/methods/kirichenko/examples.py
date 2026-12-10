"""Готовые примеры транспортных сетей для демонстрации и экспериментов."""

from src.core.problem import Edge, FlowStrategy, FordFulkersonTask, GraphData


def build_demo_network_7v(strategy: FlowStrategy = "bfs") -> FordFulkersonTask:
    """Создаёт демонстрационную сеть из 7 вершин (S, A, B, C, D, E, T).

    Максимальный поток равен 26.
    Минимальный разрез проходит между {S, A, B} и {C, D, E, T}
    по дугам (A -> C, 12) и (B -> D, 14).
    """
    edges: list[Edge] = [
        Edge(u=0, v=1, weight=16.0),  # S -> A
        Edge(u=0, v=2, weight=13.0),  # S -> B
        Edge(u=1, v=2, weight=10.0),  # A -> B
        Edge(u=2, v=1, weight=4.0),   # B -> A
        Edge(u=1, v=3, weight=12.0),  # A -> C
        Edge(u=3, v=2, weight=9.0),   # C -> B
        Edge(u=2, v=4, weight=14.0),  # B -> D
        Edge(u=4, v=3, weight=7.0),   # D -> C
        Edge(u=3, v=5, weight=4.0),   # C -> E
        Edge(u=4, v=5, weight=10.0),  # D -> E
        Edge(u=3, v=6, weight=20.0),  # C -> T
        Edge(u=4, v=6, weight=4.0),   # D -> T
        Edge(u=5, v=6, weight=15.0),  # E -> T
    ]
    graph = GraphData(
        num_vertices=7,
        edges=edges,
        directed=True,
        weighted=True,
        vertex_labels=["S", "A", "B", "C", "D", "E", "T"],
    )
    return FordFulkersonTask(
        graph=graph,
        source=0,
        sink=6,
        strategy=strategy,
    )


def build_bad_dfs_diamond(m: int = 1000, strategy: FlowStrategy = "bad_dfs") -> FordFulkersonTask:
    """Классический контрпример Форда-Фалкерсона (4 вершины) с перемычкой веса 1.

    При неудачном выборе увеличивающего пути (bad_dfs) алгоритм поочерёдно
    проталкивает по 1 единице потока через перемычку A -> B и обратную дугу B -> A,
    совершая 2*M итераций. BFS (Эдмондс-Карп) решает ту же сеть за 2 итерации.
    """
    cap_m = float(m)
    edges: list[Edge] = [
        Edge(u=0, v=1, weight=cap_m),  # S -> A
        Edge(u=0, v=2, weight=cap_m),  # S -> B
        Edge(u=1, v=2, weight=1.0),    # A -> B (узкая перемычка)
        Edge(u=1, v=3, weight=cap_m),  # A -> T
        Edge(u=2, v=3, weight=cap_m),  # B -> T
    ]
    graph = GraphData(
        num_vertices=4,
        edges=edges,
        directed=True,
        weighted=True,
        vertex_labels=["S", "A", "B", "T"],
    )
    return FordFulkersonTask(
        graph=graph,
        source=0,
        sink=3,
        strategy=strategy,
    )


def build_extended_bad_network(
    m: int = 1000,
    strategy: FlowStrategy = "bad_dfs",
) -> FordFulkersonTask:
    """Расширенный контрпример из 6 вершин (S, U, A, B, V, T) с перемычкой A -> B = 1."""
    cap_m = float(m)
    edges: list[Edge] = [
        Edge(u=0, v=1, weight=2.0 * cap_m),  # S -> U
        Edge(u=1, v=2, weight=cap_m),        # U -> A
        Edge(u=1, v=3, weight=cap_m),        # U -> B
        Edge(u=2, v=3, weight=1.0),          # A -> B
        Edge(u=2, v=4, weight=cap_m),        # A -> V
        Edge(u=3, v=4, weight=cap_m),        # B -> V
        Edge(u=4, v=5, weight=2.0 * cap_m),  # V -> T
    ]
    graph = GraphData(
        num_vertices=6,
        edges=edges,
        directed=True,
        weighted=True,
        vertex_labels=["S", "U", "A", "B", "V", "T"],
    )
    return FordFulkersonTask(
        graph=graph,
        source=0,
        sink=5,
        strategy=strategy,
    )
