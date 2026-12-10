"""Задание 4 (Кириченко): Алгоритм Форда-Фалкерсона — заглушка алгоритма и космическая сцена."""

from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QWidget

from src.core.problem import (
    BenchmarkPoint,
    Edge,
    ExperimentResult,
    FordFulkersonResult,
    FordFulkersonTask,
    GraphData,
)
from src.ui.scene_base import EdgeState, NodeShape, SpaceEdgeItem, SpaceScene, VertexState

AUTHOR = "Кириченко"
TASK_TYPE = "ford_fulkerson"


def get_sample_task() -> FordFulkersonTask:
    """Возвращает демонстрационную транспортную сеть (заглушка)."""
    edges: list[Edge] = [
        {"u": 0, "v": 1, "weight": 12},
        {"u": 0, "v": 2, "weight": 8},
        {"u": 1, "v": 2, "weight": 4},
        {"u": 1, "v": 3, "weight": 9},
        {"u": 2, "v": 4, "weight": 10},
        {"u": 3, "v": 2, "weight": 5},
        {"u": 3, "v": 5, "weight": 10},
        {"u": 4, "v": 3, "weight": 3},
        {"u": 4, "v": 5, "weight": 9},
    ]
    graph: GraphData = {
        "num_vertices": 6,
        "edges": edges,
        "directed": True,
        "weighted": True,
        "vertex_labels": ["S", "1", "2", "3", "4", "T"],
    }
    return {"graph": graph, "source": 0, "sink": 5, "strategy": "bfs"}


def run_stub(task: FordFulkersonTask) -> FordFulkersonResult:
    """Заглушка алгоритма Форда-Фалкерсона (будет заменена реализацией автора)."""
    _ = task
    steps: list[dict[str, object]] = [
        {
            "queued": [0],
            "processed": [],
            "active_edges": [(0, 1), (1, 3), (3, 5)],
            "selected_edges": [],
            "flows": {},
            "message": "[Заглушка · Кириченко] Поиск пути от истока S к стоку T: S → 1 → 3 → T.",
        },
        {
            "queued": [1, 3],
            "processed": [0],
            "active_edges": [(0, 1), (1, 3), (3, 5)],
            "selected_edges": [],
            "flows": {(0, 1): 9, (1, 3): 9, (3, 5): 9},
            "message": "[Заглушка · Кириченко] Протолкнут поток +9 по пути S → 1 → 3 → T (поток = 9).",
        },
        {
            "queued": [2, 4],
            "processed": [0, 1, 3],
            "active_edges": [(0, 2), (2, 4), (4, 5)],
            "selected_edges": [(0, 1), (1, 3), (3, 5)],
            "flows": {(0, 1): 9, (1, 3): 9, (3, 5): 9, (0, 2): 8, (2, 4): 8, (4, 5): 8},
            "message": "[Заглушка · Кириченко] Протолкнут поток +8 по пути S → 2 → 4 → T (поток = 17).",
        },
        {
            "queued": [1, 2, 4, 3],
            "processed": [0, 1, 2, 3, 4],
            "active_edges": [(0, 1), (1, 2), (2, 4), (4, 3), (3, 5)],
            "selected_edges": [(0, 2), (1, 3), (4, 5)],
            "flows": {(0, 1): 10, (1, 2): 1, (1, 3): 9, (3, 5): 10, (0, 2): 8, (2, 4): 9, (4, 3): 1, (4, 5): 8},
            "message": "[Заглушка · Кириченко] Протолкнут поток +1 по пути S → 1 → 2 → 4 → 3 → T (поток = 18).",
        },
        {
            "queued": [],
            "processed": [0, 1, 2, 3, 4, 5],
            "active_edges": [],
            "selected_edges": [(0, 1), (1, 3), (3, 5), (0, 2), (2, 4), (4, 5)],
            "flows": {(0, 1): 10, (1, 2): 1, (1, 3): 9, (3, 5): 10, (0, 2): 8, (2, 4): 9, (4, 3): 1, (4, 5): 8},
            "message": "[Заглушка · Кириченко] Увеличивающих путей нет. Максимальный поток = 18.",
        },
    ]
    return {
        "status": "ok",
        "max_flow": 18.0,
        "min_cut_edges": [
            {"u": 0, "v": 2, "weight": 8},
            {"u": 1, "v": 3, "weight": 9},
            {"u": 1, "v": 2, "weight": 4},
        ],
        "min_cut_s": [0, 1],
        "min_cut_t": [2, 3, 4, 5],
        "edge_flows": [],
        "iterations": 3,
        "elapsed_ms": 0.24,
        "steps": steps,
        "message": "Демонстрационная заглушка задания 4.",
    }


def run_benchmark_stub() -> ExperimentResult:
    """Заглушка замеров времени для графика эксперимента."""
    points: list[BenchmarkPoint] = [
        {"algorithm": "Edmonds-Karp (BFS)", "num_vertices": 20, "num_edges": 50, "elapsed_ms": 0.19, "density_label": "flow", "iterations": 6},
        {"algorithm": "Edmonds-Karp (BFS)", "num_vertices": 50, "num_edges": 140, "elapsed_ms": 0.78, "density_label": "flow", "iterations": 15},
        {"algorithm": "Edmonds-Karp (BFS)", "num_vertices": 100, "num_edges": 300, "elapsed_ms": 2.45, "density_label": "flow", "iterations": 31},
        {"algorithm": "Edmonds-Karp (BFS)", "num_vertices": 150, "num_edges": 480, "elapsed_ms": 5.10, "density_label": "flow", "iterations": 48},
        {"algorithm": "Edmonds-Karp (BFS)", "num_vertices": 220, "num_edges": 720, "elapsed_ms": 9.85, "density_label": "flow", "iterations": 69},
        {"algorithm": "Ford-Fulkerson (DFS)", "num_vertices": 20, "num_edges": 50, "elapsed_ms": 0.24, "density_label": "flow", "iterations": 8},
        {"algorithm": "Ford-Fulkerson (DFS)", "num_vertices": 50, "num_edges": 140, "elapsed_ms": 1.35, "density_label": "flow", "iterations": 27},
        {"algorithm": "Ford-Fulkerson (DFS)", "num_vertices": 100, "num_edges": 300, "elapsed_ms": 4.90, "density_label": "flow", "iterations": 64},
        {"algorithm": "Ford-Fulkerson (DFS)", "num_vertices": 150, "num_edges": 480, "elapsed_ms": 11.40, "density_label": "flow", "iterations": 112},
        {"algorithm": "Ford-Fulkerson (DFS)", "num_vertices": 220, "num_edges": 720, "elapsed_ms": 24.60, "density_label": "flow", "iterations": 195},
    ]
    return {
        "task_type": TASK_TYPE,
        "points": points,
        "summary": "Заглушка замеров задания 4 (Кириченко): сравнение DFS и BFS (Эдмондс-Карп).",
    }


class Task4Scene(SpaceScene):
    """Сцена задания 4: исток, сток и трубы толщиной по пропускной способности."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._edge_map: dict[tuple[int, int], SpaceEdgeItem] = {}
        self._steps: list[dict[str, object]] = []
        self._step_idx = -1
        self._build_scene()

    def _build_scene(self) -> None:
        self.clear_graph()
        self._edge_map.clear()

        task = get_sample_task()
        result = run_stub(task)
        self._steps = result["steps"]

        positions: dict[int, tuple[float, float]] = {
            0: (-350.0, 0.0),
            1: (-125.0, -135.0),
            2: (-125.0, 135.0),
            3: (130.0, -135.0),
            4: (130.0, 135.0),
            5: (350.0, 0.0),
        }
        shapes: list[NodeShape] = ["source", "cylinder", "sphere", "sphere", "cylinder", "sink"]
        sublabels = ["Исток S", "Узел 1", "Узел 2", "Узел 3", "Узел 4", "Сток T"]
        labels = task["graph"]["vertex_labels"] or [str(i) for i in range(task["graph"]["num_vertices"])]

        for vid in range(task["graph"]["num_vertices"]):
            x, y = positions.get(vid, (0.0, 0.0))
            radius = 28.0 if shapes[vid] in ("source", "sink") else 23.0
            node = self.add_node(
                vid,
                labels[vid],
                x,
                y,
                shape_kind=shapes[vid],
                radius=radius,
            )
            node.set_sublabel(sublabels[vid])

        for edge in task["graph"]["edges"]:
            u, v, cap = edge["u"], edge["v"], edge["weight"]
            item = self.add_edge(
                u,
                v,
                directed=True,
                weight=cap,
                style_kind="pipe",
                capacity=cap,
                flow=0.0,
            )
            item.set_badge(f"0/{cap:g}")
            self._edge_map[(u, v)] = item

        self.reset_visualization()

    def reset_visualization(self) -> str:
        self._step_idx = -1
        for node in self.nodes.values():
            node.set_state("untouched")
        for edge in self.edges:
            edge.set_state("normal")
            edge.set_flow(0.0)
            edge.set_badge(f"0/{edge.capacity:g}")
        return f"[{AUTHOR}] Задание 4: алгоритм Форда-Фалкерсона (заглушка). Нажмите «Шаг» или «Авто»."

    def step_forward(self) -> tuple[bool, str]:
        if self._step_idx + 1 >= len(self._steps):
            return False, self._steps[-1]["message"] if self._steps else "Готово."  # type: ignore[return-value]

        self._step_idx += 1
        step = self._steps[self._step_idx]

        queued = set(step.get("queued", []))  # type: ignore[arg-type]
        processed = set(step.get("processed", []))  # type: ignore[arg-type]
        active_edges = set(step.get("active_edges", []))  # type: ignore[arg-type]
        selected_edges = set(step.get("selected_edges", []))  # type: ignore[arg-type]
        flows: dict[tuple[int, int], float] = dict(step.get("flows", {}))  # type: ignore[arg-type]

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
            flow_val = float(flows.get(key, 0.0))
            edge.set_flow(flow_val)
            edge.set_badge(f"{flow_val:g}/{edge.capacity:g}")

        has_more = self._step_idx + 1 < len(self._steps)
        return has_more, str(step.get("message", ""))
