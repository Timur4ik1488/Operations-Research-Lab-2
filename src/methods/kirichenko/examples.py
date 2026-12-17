"""Готовые примеры транспортных сетей и конструктор произвольных графов."""

import math
from pathlib import Path
from typing import Any, Optional, Sequence, Union

from src.core.graph_io import (
    load_graph_from_csv_file,
    load_graph_from_json_file,
    parse_graph_csv,
    parse_graph_json,
)
from src.core.problem import Edge, FlowStrategy, FordFulkersonTask, GraphData
from src.core.validation import validate_ford_fulkerson_task

VertexRef = Union[int, str]


def _validate_capacity(capacity: float) -> float:
    """Проверяет, что пропускная способность конечна и неотрицательна."""
    value = float(capacity)
    if math.isnan(value) or math.isinf(value):
        raise ValueError(f"Некорректная пропускная способность: {capacity}.")
    if value < 0.0:
        raise ValueError(f"Пропускная способность не может быть отрицательной: {capacity}.")
    return value


class CustomFlowNetworkBuilder:
    """Конструктор произвольной ориентированной транспортной сети с весами (стоимостями) дуг."""

    def __init__(
        self,
        vertices: Optional[Sequence[str]] = None,
        source: Optional[VertexRef] = None,
        sink: Optional[VertexRef] = None,
    ) -> None:
        self._labels: list[str] = []
        self._label_to_id: dict[str, int] = {}
        self._edges: list[Edge] = []

        if vertices is not None:
            for raw_label in vertices:
                label = str(raw_label).strip()
                if not label:
                    raise ValueError("Имя вершины не может быть пустым.")
                if label in self._label_to_id:
                    raise ValueError(f"Повторяющееся имя вершины: '{label}'.")
                vid = len(self._labels)
                self._labels.append(label)
                self._label_to_id[label] = vid

        self._source: int = 0
        self._sink: int = max(0, len(self._labels) - 1) if len(self._labels) >= 2 else (1 if len(self._labels) > 1 else 0)

        if source is not None:
            self.set_source(source)
        if sink is not None:
            self.set_sink(sink)

    @property
    def vertex_labels(self) -> list[str]:
        """Возвращает копию списка меток вершин в порядке индексов 0..V-1."""
        return list(self._labels)

    @property
    def num_vertices(self) -> int:
        """Возвращает текущее число вершин."""
        return len(self._labels)

    @property
    def source_index(self) -> int:
        """Возвращает индекс вершины-истока."""
        return self._source

    @property
    def sink_index(self) -> int:
        """Возвращает индекс вершины-стока."""
        return self._sink

    @property
    def edges(self) -> list[Edge]:
        """Возвращает копию списка дуг графа."""
        return [Edge(u=e["u"], v=e["v"], weight=e["weight"]) for e in self._edges]

    def _resolve_vertex(self, vertex: VertexRef, *, auto_add: bool = False) -> int:
        if isinstance(vertex, bool):
            raise ValueError("Идентификатор вершины не может быть bool.")
        if isinstance(vertex, int):
            if not (0 <= vertex < len(self._labels)):
                raise ValueError(
                    f"Индекс вершины {vertex} вне диапазона [0, {len(self._labels) - 1}]."
                )
            return vertex
        label = str(vertex).strip()
        if not label:
            raise ValueError("Имя вершины не может быть пустым.")
        if label in self._label_to_id:
            return self._label_to_id[label]
        if auto_add:
            return self.add_vertex(label)
        raise ValueError(f"Вершина '{label}' не найдена в графе.")

    def add_vertex(self, label: str) -> int:
        """Добавляет вершину с указанной меткой (или возвращает индекс существующей)."""
        clean = str(label).strip()
        if not clean:
            raise ValueError("Имя вершины не может быть пустым.")
        if clean in self._label_to_id:
            return self._label_to_id[clean]
        vid = len(self._labels)
        self._labels.append(clean)
        self._label_to_id[clean] = vid
        if len(self._labels) == 2 and self._source == self._sink:
            self._sink = 1
        return vid

    def remove_vertex(self, vertex: VertexRef) -> None:
        """Удаляет вершину и все инцидентные ей дуги, переиндексируя оставшиеся вершины."""
        vid = self._resolve_vertex(vertex, auto_add=False)
        if len(self._labels) <= 2:
            raise ValueError("В транспортной сети должно оставаться минимум 2 вершины.")

        old_source = self._source
        old_sink = self._sink

        new_labels = [lbl for idx, lbl in enumerate(self._labels) if idx != vid]
        remap: dict[int, int] = {}
        new_idx = 0
        for old_idx in range(len(self._labels)):
            if old_idx != vid:
                remap[old_idx] = new_idx
                new_idx += 1

        self._labels = new_labels
        self._label_to_id = {lbl: idx for idx, lbl in enumerate(self._labels)}
        self._edges = [
            Edge(u=remap[e["u"]], v=remap[e["v"]], weight=e["weight"])
            for e in self._edges
            if e["u"] != vid and e["v"] != vid
        ]

        if old_source == vid:
            self._source = 0
        else:
            self._source = remap[old_source]

        if old_sink == vid:
            self._sink = len(self._labels) - 1 if self._source != len(self._labels) - 1 else 0
        else:
            self._sink = remap[old_sink]

        if self._source == self._sink:
            self._sink = 1 if self._source == 0 else 0

    def set_source(self, vertex: VertexRef) -> int:
        """Назначает вершину-исток по индексу или имени."""
        idx = self._resolve_vertex(vertex, auto_add=isinstance(vertex, str))
        self._source = idx
        return idx

    def set_sink(self, vertex: VertexRef) -> int:
        """Назначает вершину-сток по индексу или имени."""
        idx = self._resolve_vertex(vertex, auto_add=isinstance(vertex, str))
        self._sink = idx
        return idx

    def add_edge(self, u: VertexRef, v: VertexRef, capacity: float) -> int:
        """Добавляет ориентированную дугу u -> v с пропускной способностью capacity."""
        cap = _validate_capacity(capacity)
        u_idx = self._resolve_vertex(u, auto_add=isinstance(u, str))
        v_idx = self._resolve_vertex(v, auto_add=isinstance(v, str))
        self._edges.append(Edge(u=u_idx, v=v_idx, weight=cap))
        return len(self._edges) - 1

    def update_edge_capacity(self, index: int, capacity: float) -> None:
        """Обновляет стоимость (пропускную способность) дуги по её индексу."""
        if not (0 <= index < len(self._edges)):
            raise IndexError(f"Индекс дуги {index} вне диапазона.")
        self._edges[index]["weight"] = _validate_capacity(capacity)

    def remove_edge(self, index: int) -> None:
        """Удаляет дугу по её индексу в списке."""
        if not (0 <= index < len(self._edges)):
            raise IndexError(f"Индекс дуги {index} вне диапазона.")
        del self._edges[index]

    def clear_edges(self) -> None:
        """Удаляет все дуги, сохраняя вершины."""
        self._edges.clear()

    def to_graph_data(self) -> GraphData:
        """Формирует универсальную структуру GraphData для решателя и визуализации."""
        return GraphData(
            num_vertices=len(self._labels),
            edges=self.edges,
            directed=True,
            weighted=True,
            vertex_labels=list(self._labels),
        )

    def build(self, strategy: FlowStrategy = "bfs") -> FordFulkersonTask:
        """Собирает и валидирует FordFulkersonTask из текущего состояния конструктора."""
        task = FordFulkersonTask(
            graph=self.to_graph_data(),
            source=self._source,
            sink=self._sink,
            strategy=strategy,
        )
        errors = validate_ford_fulkerson_task(task)
        if errors:
            raise ValueError("; ".join(errors))
        return task

    @classmethod
    def from_task(cls, task: FordFulkersonTask) -> "CustomFlowNetworkBuilder":
        """Создаёт конструктор, заполненный вершинами, дугами и терминалами готовой задачи."""
        graph = task["graph"]
        n = graph["num_vertices"]
        labels = graph.get("vertex_labels") or [str(i) for i in range(n)]
        builder = cls(vertices=labels, source=task["source"], sink=task["sink"])
        for edge in graph["edges"]:
            builder.add_edge(edge["u"], edge["v"], edge["weight"])
        return builder


def build_custom_network(
    vertices: Union[int, Sequence[str]],
    edges: Sequence[tuple[VertexRef, VertexRef, float]],
    *,
    source: VertexRef = 0,
    sink: Optional[VertexRef] = None,
    strategy: FlowStrategy = "bfs",
) -> FordFulkersonTask:
    """Создаёт произвольную транспортную сеть по списку вершин (или их числу) и дуг.

    Args:
        vertices: Либо количество вершин (>= 2), либо последовательность их строковых меток.
        edges: Список дуг в формате (u, v, capacity), где u и v — индексы или имена вершин.
        source: Исток сети (индекс или имя; по умолчанию вершина 0).
        sink: Сток сети (индекс или имя; по умолчанию последняя вершина).
        strategy: Стратегия выбора увеличивающего пути ("bfs", "dfs" или "bad_dfs").
    """
    if isinstance(vertices, int) and not isinstance(vertices, bool):
        if vertices < 2:
            raise ValueError("В сети должно быть минимум 2 вершины (исток и сток).")
        labels = [str(i) for i in range(vertices)]
    else:
        labels = [str(v).strip() for v in vertices]  # type: ignore[union-attr]

    if len(labels) < 2:
        raise ValueError("В сети должно быть минимум 2 вершины (исток и сток).")

    resolved_sink: VertexRef = (len(labels) - 1) if sink is None else sink
    builder = CustomFlowNetworkBuilder(vertices=labels, source=source, sink=resolved_sink)
    for u, v, cap in edges:
        builder.add_edge(u, v, cap)
    return builder.build(strategy=strategy)


def _split_arrow_edge(line: str) -> Optional[tuple[str, str, str]]:
    """Разбирает строку вида 'U -> V : W' или 'U -> V W'."""
    sep = "->" if "->" in line else ("→" if "→" in line else None)
    if sep is None:
        return None
    left, right = line.split(sep, 1)
    u_str = left.strip()
    right = right.strip()
    for delim in (":", ";"):
        if delim in right:
            v_part, cap_part = right.split(delim, 1)
            return u_str, v_part.strip(), cap_part.strip()
    if "," in right:
        parts = [p.strip() for p in right.split(",")]
        if len(parts) == 2 and all(parts):
            return u_str, parts[0], parts[1]
    parts = right.split()
    if len(parts) == 2:
        return u_str, parts[0].strip(), parts[1].strip()
    return ("", "", "")


def parse_edge_list_text(text: str) -> list[tuple[str, str, float]]:
    """Разбирает текстовое описание дуг графа.

    Поддерживаются форматы строк (комментарии с '#' и пустые строки игнорируются):
        S -> A : 10
        S -> A 10
        S A 10
        S, A, 10
        S; A; 10
    """
    parsed: list[tuple[str, str, float]] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue

        arrow_parts = _split_arrow_edge(line)
        if arrow_parts is not None:
            u_str, v_str, cap_str = arrow_parts
            if not (u_str and v_str and cap_str):
                raise ValueError(
                    f"Строка {line_no}: ожидалось 'От -> Куда : Стоимость', получено '{raw_line}'."
                )
        else:
            if ";" in line:
                parts = [p.strip() for p in line.split(";")]
            elif "," in line and line.count(",") >= 2:
                parts = [p.strip() for p in line.split(",")]
            else:
                parts = line.split()
            if len(parts) != 3 or not all(parts):
                raise ValueError(
                    f"Строка {line_no}: ожидалось 'От Куда Стоимость' или 'От -> Куда : Стоимость', получено '{raw_line}'."
                )
            u_str, v_str, cap_str = parts

        try:
            cap = _validate_capacity(float(cap_str.replace(",", ".")))
        except ValueError as exc:
            raise ValueError(f"Строка {line_no}: {exc}") from exc

        parsed.append((u_str, v_str, cap))

    return parsed


def build_custom_network_from_text(
    edges_text: str,
    *,
    vertices: Optional[Sequence[str]] = None,
    source: Optional[str] = None,
    sink: Optional[str] = None,
    strategy: FlowStrategy = "bfs",
) -> FordFulkersonTask:
    """Строит задачу Форда-Фалкерсона из текстового списка дуг."""
    parsed_edges = parse_edge_list_text(edges_text)
    builder = CustomFlowNetworkBuilder(vertices=vertices)
    for u, v, cap in parsed_edges:
        builder.add_edge(u, v, cap)

    labels = builder.vertex_labels
    if len(labels) < 2:
        raise ValueError("Для построения сети нужно минимум 2 вершины.")

    chosen_source = source if source is not None else ("S" if "S" in labels else labels[0])
    if sink is not None:
        chosen_sink = sink
    elif "T" in labels and chosen_source != "T":
        chosen_sink = "T"
    else:
        chosen_sink = labels[-1] if labels[-1] != chosen_source else labels[0]

    builder.set_source(chosen_source)
    builder.set_sink(chosen_sink)
    return builder.build(strategy=strategy)


def _task_from_loaded_graph(
    graph: GraphData,
    params: dict[str, Any],
    strategy: FlowStrategy,
) -> FordFulkersonTask:
    n = graph["num_vertices"]
    labels = list(graph.get("vertex_labels") or [str(i) for i in range(n)])
    if n < 2:
        raise ValueError("В транспортной сети должно быть минимум 2 вершины (исток и сток).")

    if "source" in params:
        src = int(params["source"])
    elif "S" in labels:
        src = labels.index("S")
    else:
        src = 0

    if "sink" in params:
        snk = int(params["sink"])
    elif "T" in labels and labels.index("T") != src:
        snk = labels.index("T")
    else:
        snk = (n - 1) if (n - 1) != src else 0

    strat = params.get("strategy", strategy)
    if strat not in ("bfs", "dfs", "bad_dfs"):
        strat = strategy

    task = FordFulkersonTask(graph=graph, source=src, sink=snk, strategy=strat)
    errors = validate_ford_fulkerson_task(task)
    if errors:
        raise ValueError("; ".join(errors))
    return task


def load_flow_task_from_json(
    source_input: Union[str, Path],
    *,
    from_file: bool = True,
    strategy: FlowStrategy = "bfs",
) -> FordFulkersonTask:
    """Загружает и валидирует FordFulkersonTask из JSON-файла или JSON-строки."""
    if from_file:
        graph, params = load_graph_from_json_file(source_input, default_directed=True, default_weighted=True)
    else:
        graph, params = parse_graph_json(str(source_input), default_directed=True, default_weighted=True)
    return _task_from_loaded_graph(graph, params, strategy)


def load_flow_task_from_csv(
    source_input: Union[str, Path],
    *,
    from_file: bool = True,
    strategy: FlowStrategy = "bfs",
) -> FordFulkersonTask:
    """Загружает и валидирует FordFulkersonTask из CSV-файла или CSV-строки."""
    if from_file:
        graph, params = load_graph_from_csv_file(source_input, default_directed=True, default_weighted=True)
    else:
        graph, params = parse_graph_csv(str(source_input), default_directed=True, default_weighted=True)
    return _task_from_loaded_graph(graph, params, strategy)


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
