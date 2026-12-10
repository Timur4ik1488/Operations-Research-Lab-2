"""Задание 2 (Мимоход): Алгоритм Прима — заглушка алгоритма и космическая сцена."""

from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QWidget

from src.core.problem import (
    BenchmarkPoint,
    Edge,
    ExperimentResult,
    GraphData,
    PrimResult,
    PrimTask,
)
from src.ui.scene_base import EdgeState, NodeShape, SpaceEdgeItem, SpaceScene, VertexState

AUTHOR = "Мимоход"
TASK_TYPE = "prim"


def _undirected_key(u: int, v: int) -> tuple[int, int]:
    return (u, v) if u <= v else (v, u)


def get_sample_task() -> PrimTask:
    """Возвращает демонстрационный взвешенный неориентированный граф (заглушка)."""
    edges: list[Edge] = [
        {"u": 0, "v": 1, "weight": 4},
        {"u": 0, "v": 2, "weight": 2},
        {"u": 1, "v": 2, "weight": 5},
        {"u": 1, "v": 3, "weight": 10},
        {"u": 2, "v": 4, "weight": 3},
        {"u": 3, "v": 4, "weight": 4},
        {"u": 3, "v": 5, "weight": 11},
        {"u": 4, "v": 5, "weight": 7},
        {"u": 1, "v": 4, "weight": 6},
    ]
    graph: GraphData = {
        "num_vertices": 6,
        "edges": edges,
        "directed": False,
        "weighted": True,
        "vertex_labels": ["A", "B", "C", "D", "E", "F"],
    }
    return {"graph": graph, "start_vertex": 0, "implementation": "both"}


def run_stub(task: PrimTask) -> PrimResult:
    """Заглушка алгоритма Прима (будет заменена реализацией автора)."""
    _ = task
    steps: list[dict[str, object]] = [
        {
            "queued": [0],
            "processed": [],
            "active_edges": [(0, 1), (0, 2)],
            "selected_edges": [],
            "dimmed_edges": [],
            "message": "[Заглушка · Мимоход] Старт от станции A: проверяем кабели A–B (4) и A–C (2).",
        },
        {
            "queued": [1, 2],
            "processed": [0, 2],
            "active_edges": [(0, 1), (2, 4), (1, 2)],
            "selected_edges": [(0, 2)],
            "dimmed_edges": [],
            "message": "[Заглушка · Мимоход] Выбран кабель A–C (вес 2), станция C подключена к сети.",
        },
        {
            "queued": [1, 4],
            "processed": [0, 2, 4],
            "active_edges": [(0, 1), (3, 4), (4, 5)],
            "selected_edges": [(0, 2), (2, 4)],
            "dimmed_edges": [(1, 2)],
            "message": "[Заглушка · Мимоход] Выбран кабель C–E (вес 3), далее минимальный кабель A–B (4).",
        },
        {
            "queued": [3, 5],
            "processed": [0, 1, 2, 4],
            "active_edges": [(3, 4), (4, 5)],
            "selected_edges": [(0, 2), (2, 4), (0, 1)],
            "dimmed_edges": [(1, 2), (1, 4)],
            "message": "[Заглушка · Мимоход] Подключена станция B через A–B (4); лишние кабели отсечены.",
        },
        {
            "queued": [5],
            "processed": [0, 1, 2, 3, 4],
            "active_edges": [(4, 5)],
            "selected_edges": [(0, 2), (2, 4), (0, 1), (3, 4)],
            "dimmed_edges": [(1, 2), (1, 4), (1, 3)],
            "message": "[Заглушка · Мимоход] Подключена станция D через E–D (4); остался кабель к F.",
        },
        {
            "queued": [],
            "processed": [0, 1, 2, 3, 4, 5],
            "active_edges": [],
            "selected_edges": [(0, 2), (2, 4), (0, 1), (3, 4), (4, 5)],
            "dimmed_edges": [(1, 2), (1, 4), (1, 3), (3, 5)],
            "message": "[Заглушка · Мимоход] Минимальное остовное дерево построено, суммарный вес = 20.",
        },
    ]
    return {
        "status": "ok",
        "is_connected": True,
        "total_weight": 20.0,
        "mst_edges": [
            {"u": 0, "v": 2, "weight": 2},
            {"u": 2, "v": 4, "weight": 3},
            {"u": 0, "v": 1, "weight": 4},
            {"u": 3, "v": 4, "weight": 4},
            {"u": 4, "v": 5, "weight": 7},
        ],
        "heap_time_ms": 0.18,
        "matrix_time_ms": 0.41,
        "steps": steps,
        "message": "Демонстрационная заглушка задания 2.",
    }


def run_benchmark_stub() -> ExperimentResult:
    """Заглушка замеров времени для графика эксперимента."""
    points: list[BenchmarkPoint] = [
        {"algorithm": "Prim (heap)", "num_vertices": 100, "num_edges": 500, "elapsed_ms": 0.25, "density_label": "sparse", "iterations": None},
        {"algorithm": "Prim (heap)", "num_vertices": 250, "num_edges": 1250, "elapsed_ms": 0.72, "density_label": "sparse", "iterations": None},
        {"algorithm": "Prim (heap)", "num_vertices": 500, "num_edges": 2500, "elapsed_ms": 1.65, "density_label": "sparse", "iterations": None},
        {"algorithm": "Prim (heap)", "num_vertices": 800, "num_edges": 4000, "elapsed_ms": 2.95, "density_label": "sparse", "iterations": None},
        {"algorithm": "Prim (heap)", "num_vertices": 1100, "num_edges": 5500, "elapsed_ms": 4.30, "density_label": "sparse", "iterations": None},
        {"algorithm": "Prim (matrix)", "num_vertices": 100, "num_edges": 500, "elapsed_ms": 0.31, "density_label": "sparse", "iterations": None},
        {"algorithm": "Prim (matrix)", "num_vertices": 250, "num_edges": 1250, "elapsed_ms": 1.54, "density_label": "sparse", "iterations": None},
        {"algorithm": "Prim (matrix)", "num_vertices": 500, "num_edges": 2500, "elapsed_ms": 5.85, "density_label": "sparse", "iterations": None},
        {"algorithm": "Prim (matrix)", "num_vertices": 800, "num_edges": 4000, "elapsed_ms": 14.90, "density_label": "sparse", "iterations": None},
        {"algorithm": "Prim (matrix)", "num_vertices": 1100, "num_edges": 5500, "elapsed_ms": 28.40, "density_label": "sparse", "iterations": None},
    ]
    return {
        "task_type": TASK_TYPE,
        "points": points,
        "summary": "Заглушка замеров задания 2 (Мимоход): сравнение кучи O(E log V) и матрицы O(V²).",
    }


class Task2Scene(SpaceScene):
    """Сцена задания 2: станции разных форм и кабели с весами."""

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
            0: (-310.0, -30.0),
            1: (-130.0, -170.0),
            2: (-110.0, 145.0),
            3: (110.0, -155.0),
            4: (105.0, 95.0),
            5: (325.0, -15.0),
        }
        shapes: list[NodeShape] = ["solar", "antenna", "cylinder", "sphere", "antenna", "solar"]
        labels = task["graph"]["vertex_labels"] or [str(i) for i in range(task["graph"]["num_vertices"])]

        for vid in range(task["graph"]["num_vertices"]):
            x, y = positions.get(vid, (0.0, 0.0))
            node = self.add_node(
                vid,
                labels[vid],
                x,
                y,
                shape_kind=shapes[vid % len(shapes)],
                radius=25.0,
            )
            node.set_sublabel(f"Станция {labels[vid]}")

        for edge in task["graph"]["edges"]:
            u, v, w = edge["u"], edge["v"], edge["weight"]
            item = self.add_edge(u, v, directed=False, weight=w, style_kind="cable")
            self._edge_map[_undirected_key(u, v)] = item

        self.reset_visualization()

    def reset_visualization(self) -> str:
        self._step_idx = -1
        for node in self.nodes.values():
            node.set_state("untouched")
        for edge in self.edges:
            edge.set_state("normal")
        return f"[{AUTHOR}] Задание 2: алгоритм Прима (заглушка). Нажмите «Шаг» или «Авто»."

    def step_forward(self) -> tuple[bool, str]:
        if self._step_idx + 1 >= len(self._steps):
            return False, self._steps[-1]["message"] if self._steps else "Готово."  # type: ignore[return-value]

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

        for key, edge in self._edge_map.items():
            estate: EdgeState = "normal"
            if key in selected_edges:
                estate = "selected"
            elif key in active_edges:
                estate = "active"
            elif key in dimmed_edges:
                estate = "dimmed"
            edge.set_state(estate)

        has_more = self._step_idx + 1 < len(self._steps)
        return has_more, str(step.get("message", ""))
