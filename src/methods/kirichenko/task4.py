"""Задание 4 (Кириченко, Команда 1): Алгоритм Форда-Фалкерсона — космическая сцена и панель."""

from __future__ import annotations

from typing import Any, Literal, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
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

from src.core.problem import (
    ExperimentResult,
    FlowStrategy,
    FordFulkersonResult,
    FordFulkersonTask,
)
from src.methods.kirichenko.examples import (
    build_bad_dfs_diamond,
    build_demo_network_7v,
    build_extended_bad_network,
)
from src.methods.kirichenko.experiment import run_path_strategy_experiment
from src.methods.kirichenko.ford_fulkerson import solve_ford_fulkerson
from src.ui.scene_base import EdgeState, NodeShape, SpaceEdgeItem, SpaceScene, VertexState

AUTHOR = "Кириченко"
TASK_TYPE = "ford_fulkerson"
NetworkKey = Literal["demo_7v", "diamond_4v", "extended_6v"]

NETWORK_LABELS: dict[NetworkKey, str] = {
    "demo_7v": "Демо-сеть (7 вершин, max flow=26)",
    "diamond_4v": "Ромб-контрпример (4 вершины)",
    "extended_6v": "Расширенный контрпример (6 вершин)",
}

STRATEGY_LABELS: dict[FlowStrategy, str] = {
    "bfs": "BFS (Эдмондс-Карп)",
    "dfs": "DFS (стандартный)",
    "bad_dfs": "bad_dfs («плохой» порядок)",
}


def get_sample_task() -> FordFulkersonTask:
    """Возвращает демонстрационную сеть из 7 вершин."""
    return build_demo_network_7v(strategy="bfs")


def run_benchmark() -> ExperimentResult:
    """Запускает реальный эксперимент сравнения стратегий BFS, DFS и bad_dfs."""
    return run_path_strategy_experiment()


run_stub = solve_ford_fulkerson
run_benchmark_stub = run_benchmark


class Task4Panel(QFrame):
    """Боковая панель Задания 4 (Кириченко): выбор сети, стратегии, разрез и таблица потоков."""

    experimentRequested = Signal()

    def __init__(self, scene: Task4Scene, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._scene = scene

        self.setObjectName("Task4Panel")
        self.setFixedWidth(345)
        self.setStyleSheet(
            """
            #Task4Panel {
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
        layout.setSpacing(9)

        hdr = QLabel("ЗАДАНИЕ 4 · КИРИЧЕНКО", body)
        hdr.setFont(QFont("Monospace", 10, QFont.Weight.Bold))
        hdr.setStyleSheet("color: #f8fafc;")
        layout.addWidget(hdr)

        n_title = QLabel("ТРАНСПОРТНАЯ СЕТЬ И СТРАТЕГИЯ", body)
        n_title.setObjectName("SectionTitle")
        layout.addWidget(n_title)

        self._net_combo = QComboBox(body)
        for key, label in NETWORK_LABELS.items():
            self._net_combo.addItem(label, key)
        self._net_combo.currentIndexChanged.connect(self._on_params_changed)
        layout.addWidget(self._net_combo)

        grid = QGridLayout()
        grid.setSpacing(6)
        grid.addWidget(QLabel("Стратегия:", body), 0, 0)
        self._strat_combo = QComboBox(body)
        for strat, label in STRATEGY_LABELS.items():
            self._strat_combo.addItem(label, strat)
        self._strat_combo.currentIndexChanged.connect(self._on_params_changed)
        grid.addWidget(self._strat_combo, 0, 1)

        self._m_label = QLabel("Параметр M:", body)
        grid.addWidget(self._m_label, 1, 0)
        self._m_spin = QSpinBox(body)
        self._m_spin.setRange(2, 250)
        self._m_spin.setValue(20)
        self._m_spin.valueChanged.connect(self._on_params_changed)
        grid.addWidget(self._m_spin, 1, 1)
        layout.addLayout(grid)

        self._run_btn = QPushButton("▶ Прогон (Max Flow / Min Cut)", body)
        self._run_btn.setObjectName("PrimaryRunBtn")
        self._run_btn.clicked.connect(self._on_params_changed)
        layout.addWidget(self._run_btn)

        r_title = QLabel("ПОТОК И МИНИМАЛЬНЫЙ РАЗРЕЗ", body)
        r_title.setObjectName("SectionTitle")
        layout.addWidget(r_title)

        self._result_box = QLabel("", body)
        self._result_box.setObjectName("ResultBox")
        self._result_box.setWordWrap(True)
        self._result_box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self._result_box)

        t_title = QLabel("ПОТОКИ ПО ДУГАМ И РАЗРЕЗ", body)
        t_title.setObjectName("SectionTitle")
        layout.addWidget(t_title)

        self._flow_table = QTableWidget(0, 3, body)
        self._flow_table.setHorizontalHeaderLabels(["Дуга", "Поток / Кап.", "Разрез"])
        self._flow_table.verticalHeader().setVisible(False)
        self._flow_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._flow_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._flow_table.setMinimumHeight(185)
        layout.addWidget(self._flow_table)

        self._bench_btn = QPushButton("📊 Эксперимент (BFS vs DFS vs bad_dfs)", body)
        self._bench_btn.clicked.connect(self.experimentRequested.emit)
        layout.addWidget(self._bench_btn)

        layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll)

    def _on_params_changed(self) -> None:
        net_key = self._net_combo.currentData()
        strategy = self._strat_combo.currentData()
        m_val = self._m_spin.value()
        is_demo = net_key == "demo_7v"
        self._m_label.setEnabled(not is_demo)
        self._m_spin.setEnabled(not is_demo)
        if net_key in ("demo_7v", "diamond_4v", "extended_6v") and strategy in ("bfs", "dfs", "bad_dfs"):
            self._scene.configure_network(net_key, strategy, m_val)

    def refresh_results(self) -> None:
        task = self._scene.current_task
        res = self._scene.last_result
        labels = task["graph"].get("vertex_labels") or [str(i) for i in range(task["graph"]["num_vertices"])]

        is_demo = self._scene.network_key == "demo_7v"
        self._m_label.setEnabled(not is_demo)
        self._m_spin.setEnabled(not is_demo)

        s_nodes = ", ".join(labels[i] for i in (res["min_cut_s"] or []))
        t_nodes = ", ".join(labels[i] for i in (res["min_cut_t"] or []))
        cut_pairs = {(e["u"], e["v"]) for e in (res["min_cut_edges"] or [])}
        cut_str = ", ".join(f"{labels[e['u']]}→{labels[e['v']]}({e['weight']:g})" for e in (res["min_cut_edges"] or []))
        t_ms = f"{res['elapsed_ms']:.4f}" if res["elapsed_ms"] is not None else "—"

        self._result_box.setText(
            f"Стратегия: {task['strategy']} · Итераций: {res['iterations']}\n"
            f"Max Flow: {res['max_flow']:g} · Время: {t_ms} мс\n"
            f"Min Cut S = {{{s_nodes}}}\n"
            f"Min Cut T = {{{t_nodes}}}\n"
            f"Рёбра разреза: {cut_str or '—'}"
        )

        flows = res["edge_flows"]
        self._flow_table.setRowCount(len(flows))
        for idx, fe in enumerate(flows):
            arc_txt = f"{labels[fe['u']]} → {labels[fe['v']]}"
            flow_txt = f"{fe['flow']:g} / {fe['capacity']:g}"
            cut_txt = "S→T" if (fe["u"], fe["v"]) in cut_pairs else "—"
            for col, txt in enumerate((arc_txt, flow_txt, cut_txt)):
                item = QTableWidgetItem(txt)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._flow_table.setItem(idx, col, item)


class Task4Scene(SpaceScene):
    """Сцена задания 4: исток, сток, трубы по пропускной способности и поток света."""

    analysisUpdated = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._edge_map: dict[tuple[int, int], SpaceEdgeItem] = {}
        self._vis_steps: list[dict[str, Any]] = []
        self._step_idx = -1
        self.network_key: NetworkKey = "demo_7v"
        self.strategy: FlowStrategy = "bfs"
        self.m_value: int = 20
        self.current_task: FordFulkersonTask = get_sample_task()
        self.last_result: FordFulkersonResult = solve_ford_fulkerson(self.current_task)
        self.configure_network("demo_7v", "bfs", 20)

    def create_control_panel(self, parent: Optional[QWidget] = None) -> Optional[QWidget]:
        return Task4Panel(self, parent)

    def configure_network(self, network_key: NetworkKey, strategy: FlowStrategy, m_value: int) -> None:
        self.network_key = network_key
        self.strategy = strategy
        self.m_value = m_value

        if network_key == "demo_7v":
            self.current_task = build_demo_network_7v(strategy=strategy)
        elif network_key == "diamond_4v":
            self.current_task = build_bad_dfs_diamond(m=m_value, strategy=strategy)
        else:
            self.current_task = build_extended_bad_network(m=m_value, strategy=strategy)

        self.last_result = solve_ford_fulkerson(self.current_task, max_iterations=5000)
        self._build_scene()

    def _positions_for_network(self) -> dict[int, tuple[float, float]]:
        if self.network_key == "demo_7v":
            return {
                0: (-360.0, 0.0),     # S
                1: (-135.0, -145.0),  # A
                2: (-135.0, 145.0),   # B
                3: (130.0, -145.0),   # C
                4: (130.0, 145.0),    # D
                5: (245.0, 20.0),     # E
                6: (375.0, 0.0),      # T
            }
        if self.network_key == "diamond_4v":
            return {
                0: (-320.0, 0.0),     # S
                1: (0.0, -155.0),     # A
                2: (0.0, 155.0),      # B
                3: (320.0, 0.0),      # T
            }
        return {
            0: (-370.0, 0.0),         # S
            1: (-185.0, 0.0),         # U
            2: (15.0, -150.0),        # A
            3: (15.0, 150.0),         # B
            4: (200.0, 0.0),          # V
            5: (370.0, 0.0),          # T
        }

    def _build_scene(self) -> None:
        self.clear_graph()
        self._edge_map.clear()

        graph = self.current_task["graph"]
        n = graph["num_vertices"]
        source = self.current_task["source"]
        sink = self.current_task["sink"]
        labels = graph.get("vertex_labels") or [str(i) for i in range(n)]
        positions = self._positions_for_network()

        for vid in range(n):
            x, y = positions.get(vid, (0.0, 0.0))
            if vid == source:
                shape: NodeShape = "source"
                sub = f"Исток {labels[vid]}"
                rad = 28.0
            elif vid == sink:
                shape = "sink"
                sub = f"Сток {labels[vid]}"
                rad = 28.0
            else:
                shape = "cylinder" if vid % 2 == 1 else "sphere"
                sub = f"Узел {labels[vid]}"
                rad = 23.0
            node = self.add_node(vid, labels[vid], x, y, shape_kind=shape, radius=rad)
            node.set_sublabel(sub)

        for edge in graph["edges"]:
            u, v, cap = edge["u"], edge["v"], edge["weight"]
            if (u, v) in self._edge_map:
                continue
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

        self.auto_curve_edges()
        self._build_vis_steps()
        status = self.reset_visualization()
        self.analysisUpdated.emit()
        self.statusChanged.emit(status)

    def _build_vis_steps(self) -> None:
        self._vis_steps = []
        graph = self.current_task["graph"]
        labels = graph.get("vertex_labels") or [str(i) for i in range(graph["num_vertices"])]
        running_flows: dict[tuple[int, int], float] = {key: 0.0 for key in self._edge_map}

        for step in self.last_result["steps"]:
            path = list(step["path"])  # type: ignore[arg-type]
            path_edges: list[tuple[int, int]] = list(step["path_edges"])  # type: ignore[arg-type]
            bottleneck = float(step["bottleneck"])  # type: ignore[arg-type]
            total_flow = float(step["total_flow"])  # type: ignore[arg-type]
            iteration = int(step["iteration"])  # type: ignore[arg-type]

            active_keys: set[tuple[int, int]] = set()
            for u, v in path_edges:
                if (u, v) in running_flows:
                    running_flows[(u, v)] += bottleneck
                    active_keys.add((u, v))
                elif (v, u) in running_flows:
                    running_flows[(v, u)] = max(0.0, running_flows[(v, u)] - bottleneck)
                    active_keys.add((v, u))

            path_str = " → ".join(labels[x] for x in path)
            self._vis_steps.append(
                {
                    "queued": set(path),
                    "processed": {self.current_task["source"]},
                    "active_edges": active_keys,
                    "selected_edges": {k for k, f in running_flows.items() if f > 0.0 and k not in active_keys},
                    "flows": dict(running_flows),
                    "message": (
                        f"[{AUTHOR}] Итерация {iteration} ({self.strategy}): {path_str} "
                        f"| +{bottleneck:g}, поток={total_flow:g}."
                    ),
                }
            )

        cut_pairs = {(e["u"], e["v"]) for e in (self.last_result["min_cut_edges"] or [])}
        cut_s = set(self.last_result["min_cut_s"] or [])
        cut_t = set(self.last_result["min_cut_t"] or [])
        final_flows = {
            (fe["u"], fe["v"]): fe["flow"]
            for fe in self.last_result["edge_flows"]
        }
        max_f = self.last_result["max_flow"] or 0.0
        self._vis_steps.append(
            {
                "queued": cut_t,
                "processed": cut_s,
                "active_edges": cut_pairs,
                "selected_edges": {k for k, f in final_flows.items() if f > 0.0 and k not in cut_pairs},
                "flows": final_flows,
                "message": (
                    f"[{AUTHOR}] Финал ({self.strategy}): max flow={max_f:g} за "
                    f"{self.last_result['iterations']} итераций; жёлтые рёбра — мин. разрез."
                ),
            }
        )

    def reset_visualization(self) -> str:
        self._step_idx = -1
        for node in self.nodes.values():
            node.set_state("untouched")
        for edge in self.edges:
            edge.set_state("normal")
            edge.set_flow(0.0)
            edge.set_badge(f"0/{edge.capacity:g}")
        return f"[{AUTHOR}] Форд-Фалкерсон ({self.strategy}): сеть готова. Нажмите «Шаг» или «Авто»."

    def step_forward(self) -> tuple[bool, str]:
        if self._step_idx + 1 >= len(self._vis_steps):
            return False, str(self._vis_steps[-1]["message"]) if self._vis_steps else "Готово."

        self._step_idx += 1
        step = self._vis_steps[self._step_idx]

        queued: set[int] = step["queued"]
        processed: set[int] = step["processed"]
        active_edges: set[tuple[int, int]] = step["active_edges"]
        selected_edges: set[tuple[int, int]] = step["selected_edges"]
        flows: dict[tuple[int, int], float] = step["flows"]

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

        has_more = self._step_idx + 1 < len(self._vis_steps)
        return has_more, str(step["message"])
