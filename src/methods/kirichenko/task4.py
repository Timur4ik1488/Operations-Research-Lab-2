"""Задание 4 (Кириченко, Команда 1): Алгоритм Форда-Фалкерсона — космическая сцена и панель."""

from __future__ import annotations

from collections import deque
from typing import Any, Literal, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.core.problem import (
    Edge,
    ExperimentResult,
    FlowStrategy,
    FordFulkersonResult,
    FordFulkersonTask,
    GraphData,
)
from src.core.validation import validate_ford_fulkerson_task
from src.methods.kirichenko.examples import (
    CustomFlowNetworkBuilder,
    build_bad_dfs_diamond,
    build_custom_network,
    build_custom_network_from_text,
    build_demo_network_7v,
    build_extended_bad_network,
)
from src.methods.kirichenko.experiment import run_path_strategy_experiment
from src.methods.kirichenko.ford_fulkerson import solve_ford_fulkerson
from src.ui.graph_input_dialog import ManualGraphDialog, load_graph_via_file_dialog
from src.ui.scene_base import EdgeState, NodeShape, SpaceEdgeItem, SpaceScene, VertexState
from src.ui.styles import SIDE_PANEL_STYLESHEET

AUTHOR = "Кириченко"
TASK_TYPE = "ford_fulkerson"
NetworkKey = Literal["demo_7v", "diamond_4v", "extended_6v", "custom"]

NETWORK_LABELS: dict[NetworkKey, str] = {
    "demo_7v": "Демо-сеть (7 вершин, max flow=26)",
    "diamond_4v": "Ромб-контрпример (4 вершины)",
    "extended_6v": "Расширенный контрпример (6 вершин)",
    "custom": "Свой граф (ручной ввод)",
}

STRATEGY_LABELS: dict[FlowStrategy, str] = {
    "bfs": "BFS (Эдмондс-Карп)",
    "dfs": "DFS (стандартный)",
    "bad_dfs": "bad_dfs («плохой» порядок)",
}


def build_default_custom_task(strategy: FlowStrategy = "bfs") -> FordFulkersonTask:
    """Создаёт стартовый произвольный граф для режима ручного ввода."""
    return build_custom_network(
        vertices=["S", "A", "B", "T"],
        edges=[
            ("S", "A", 10.0),
            ("S", "B", 8.0),
            ("A", "B", 4.0),
            ("A", "T", 7.0),
            ("B", "T", 9.0),
        ],
        source="S",
        sink="T",
        strategy=strategy,
    )


def get_sample_task() -> FordFulkersonTask:
    """Возвращает демонстрационную сеть из 7 вершин."""
    return build_demo_network_7v(strategy="bfs")


def run_benchmark() -> ExperimentResult:
    """Запускает реальный эксперимент сравнения стратегий BFS, DFS и bad_dfs."""
    return run_path_strategy_experiment()


run_stub = solve_ford_fulkerson
run_benchmark_stub = run_benchmark


def compute_layered_positions(
    num_vertices: int,
    edges: list[Edge],
    source: int,
    sink: int,
) -> dict[int, tuple[float, float]]:
    """Вычисляет гармоничные послойные координаты вершин в пределах космической сцены."""
    if num_vertices <= 0:
        return {}
    if num_vertices == 1:
        return {0: (0.0, 0.0)}

    adj: list[list[int]] = [[] for _ in range(num_vertices)]
    preds: list[list[int]] = [[] for _ in range(num_vertices)]
    for e in edges:
        u, v = e["u"], e["v"]
        if 0 <= u < num_vertices and 0 <= v < num_vertices and u != v:
            adj[u].append(v)
            preds[v].append(u)

    dist_s: list[int] = [-1] * num_vertices
    if 0 <= source < num_vertices:
        dist_s[source] = 0
        q: deque[int] = deque([source])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if dist_s[v] == -1:
                    dist_s[v] = dist_s[u] + 1
                    q.append(v)

    layer_of: dict[int, int] = {source: 0}
    max_mid_layer = 0
    for vid in range(num_vertices):
        if vid in (source, sink):
            continue
        if dist_s[vid] > 0:
            layer_of[vid] = dist_s[vid]
            if dist_s[vid] > max_mid_layer:
                max_mid_layer = dist_s[vid]

    fallback_layer = max(1, max_mid_layer)
    for vid in range(num_vertices):
        if vid not in layer_of and vid != sink:
            layer_of[vid] = fallback_layer
            if fallback_layer > max_mid_layer:
                max_mid_layer = fallback_layer

    layer_of[sink] = max(1, max_mid_layer + 1)

    layers: dict[int, list[int]] = {}
    for vid, lyr in layer_of.items():
        layers.setdefault(lyr, []).append(vid)

    sorted_layer_ids = sorted(layers.keys())
    num_layers = len(sorted_layer_ids)
    positions: dict[int, tuple[float, float]] = {}

    for l_pos, lyr_id in enumerate(sorted_layer_ids):
        if num_layers == 1:
            x = 0.0
        elif num_layers == 2:
            x = -320.0 if l_pos == 0 else 320.0
        else:
            x = -360.0 + 720.0 * (l_pos / (num_layers - 1))

        verts = layers[lyr_id]

        def _barycenter(vid: int) -> tuple[float, int]:
            placed_ys = [positions[p][1] for p in preds[vid] if p in positions]
            if placed_ys:
                return (sum(placed_ys) / len(placed_ys), vid)
            return (0.0, vid)

        verts.sort(key=_barycenter)
        k = len(verts)
        if k == 1:
            positions[verts[0]] = (x, 0.0)
        else:
            span = min(205.0, 95.0 * (k - 1))
            for i, vid in enumerate(verts):
                y = -span + (2.0 * span) * (i / (k - 1))
                positions[vid] = (x, y)

    return positions


class _CustomTextDialog(QDialog):
    """Диалог быстрого ввода/редактирования рёбер графа в текстовом формате."""

    def __init__(
        self,
        builder: CustomFlowNetworkBuilder,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Текстовый ввод графа")
        self.setModal(True)
        self.resize(410, 360)
        self.setStyleSheet(
            """
            QDialog {
                background-color: #0b111b;
                color: #e2e8f0;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QLineEdit, QPlainTextEdit {
                background-color: #080d16;
                color: #f1f5f9;
                border: 1px solid #2d3e55;
                border-radius: 5px;
                padding: 6px;
                font-family: Monospace;
                font-size: 12px;
            }
            QPushButton {
                background-color: #162030;
                color: #dbeafe;
                border: 1px solid #2d3e55;
                border-radius: 5px;
                padding: 5px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #1f2e45;
                border-color: #38bdf8;
                color: #ffffff;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        hint = QLabel(
            "Введите дуги построчно в формате «От -> Куда : Стоимость» или «От Куда Стоимость».\n"
            "Новые вершины создаются автоматически.",
            self,
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        labels = builder.vertex_labels
        lines = [
            f"{labels[e['u']]} -> {labels[e['v']]} : {e['weight']:g}"
            for e in builder.edges
        ]
        self._editor = QPlainTextEdit(self)
        self._editor.setPlainText("\n".join(lines))
        self._editor.setPlaceholderText("S -> A : 10\nS -> B : 8\nA -> T : 12\nB -> T : 7")
        layout.addWidget(self._editor, 1)

        term_row = QHBoxLayout()
        term_row.addWidget(QLabel("Исток:", self))
        self._source_edit = QLineEdit(labels[builder.source_index] if labels else "S", self)
        term_row.addWidget(self._source_edit)
        term_row.addWidget(QLabel("Сток:", self))
        self._sink_edit = QLineEdit(labels[builder.sink_index] if labels else "T", self)
        term_row.addWidget(self._sink_edit)
        layout.addLayout(term_row)

        self._err_label = QLabel("", self)
        self._err_label.setWordWrap(True)
        self._err_label.setStyleSheet("color: #fca5a5; font-size: 11px;")
        self._err_label.hide()
        layout.addWidget(self._err_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        cancel_btn = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        if ok_btn is not None:
            ok_btn.setText("Применить")
        if cancel_btn is not None:
            cancel_btn.setText("Отмена")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.parsed_task: Optional[FordFulkersonTask] = None

    def _on_accept(self) -> None:
        src = self._source_edit.text().strip() or None
        snk = self._sink_edit.text().strip() or None
        try:
            self.parsed_task = build_custom_network_from_text(
                self._editor.toPlainText(),
                source=src,
                sink=snk,
                strategy="bfs",
            )
        except ValueError as exc:
            self._err_label.setText(str(exc))
            self._err_label.show()
            return
        self.accept()


class Task4Panel(QFrame):
    """Боковая панель Задания 4 (Кириченко): выбор сети, ручной конструктор, стратегия и потоки."""

    experimentRequested = Signal()

    def __init__(self, scene: Task4Scene, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._scene = scene
        self._syncing_custom_ui = False

        self.setObjectName("Task4Panel")
        self.setFixedWidth(368)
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
            QLabel#ErrorBox {
                background-color: #241016;
                border: 1px solid #7f1d1d;
                border-radius: 4px;
                padding: 5px 7px;
                color: #fecaca;
                font-size: 11px;
            }
            QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {
                background-color: #131b29;
                color: #f1f5f9;
                border: 1px solid #2d3e55;
                border-radius: 4px;
                padding: 4px 7px;
                font-size: 12px;
            }
            QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus {
                border-color: #38bdf8;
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
            QPushButton#DangerMiniBtn {
                background-color: #261218;
                border: 1px solid #7f1d1d;
                color: #fca5a5;
                padding: 1px 4px;
                font-size: 11px;
                border-radius: 3px;
            }
            QPushButton#DangerMiniBtn:hover {
                background-color: #3f1722;
                border-color: #f87171;
                color: #ffffff;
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
            QFrame#CustomGroup {
                background-color: #0d1523;
                border: 1px solid #223044;
                border-radius: 6px;
            }
            """
        )

        self._setup_ui()
        self._scene.analysisUpdated.connect(self.refresh_results)
        self._sync_custom_controls_from_builder()
        self.refresh_results()

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; }")

        body = QWidget(scroll)
        body.setObjectName("PanelBody")
        body.setStyleSheet("#PanelBody { background: transparent; }")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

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

        self._copy_to_custom_btn = QPushButton("✎ Редактировать копию как свой граф", body)
        self._copy_to_custom_btn.clicked.connect(self._on_copy_preset_to_custom)
        layout.addWidget(self._copy_to_custom_btn)

        io_row = QHBoxLayout()
        io_row.setSpacing(5)
        self._manual_dialog_btn = QPushButton("✎ Вручную", body)
        self._manual_dialog_btn.clicked.connect(self._on_open_manual_dialog)
        self._json_btn = QPushButton("📂 JSON", body)
        self._json_btn.clicked.connect(lambda: self._on_load_file("json"))
        self._csv_btn = QPushButton("📂 CSV", body)
        self._csv_btn.clicked.connect(lambda: self._on_load_file("csv"))
        io_row.addWidget(self._manual_dialog_btn)
        io_row.addWidget(self._json_btn)
        io_row.addWidget(self._csv_btn)
        layout.addLayout(io_row)

        # Секция ручного конструктора произвольного графа
        self._custom_box = QFrame(body)
        self._custom_box.setObjectName("CustomGroup")
        c_layout = QVBoxLayout(self._custom_box)
        c_layout.setContentsMargins(8, 8, 8, 8)
        c_layout.setSpacing(6)

        c_title = QLabel("КОНСТРУКТОР ПРОИЗВОЛЬНОГО ГРАФА", self._custom_box)
        c_title.setObjectName("SectionTitle")
        c_layout.addWidget(c_title)

        # Добавление / удаление узлов
        v_row = QHBoxLayout()
        v_row.setSpacing(4)
        self._vertex_input = QLineEdit(self._custom_box)
        self._vertex_input.setPlaceholderText("Имя узла (напр. C)")
        self._vertex_input.returnPressed.connect(self._on_add_vertex)
        self._add_vertex_btn = QPushButton("+ Узел", self._custom_box)
        self._add_vertex_btn.clicked.connect(self._on_add_vertex)
        self._remove_vertex_btn = QPushButton("− Узел", self._custom_box)
        self._remove_vertex_btn.setToolTip("Удалить узел с указанным именем (или последний промежуточный)")
        self._remove_vertex_btn.clicked.connect(self._on_remove_vertex)
        v_row.addWidget(self._vertex_input, 1)
        v_row.addWidget(self._add_vertex_btn)
        v_row.addWidget(self._remove_vertex_btn)
        c_layout.addLayout(v_row)

        # Выбор истока и стока
        term_grid = QGridLayout()
        term_grid.setSpacing(4)
        term_grid.addWidget(QLabel("Исток:", self._custom_box), 0, 0)
        self._source_combo = QComboBox(self._custom_box)
        self._source_combo.currentIndexChanged.connect(self._on_terminals_changed)
        term_grid.addWidget(self._source_combo, 0, 1)

        term_grid.addWidget(QLabel("Сток:", self._custom_box), 0, 2)
        self._sink_combo = QComboBox(self._custom_box)
        self._sink_combo.currentIndexChanged.connect(self._on_terminals_changed)
        term_grid.addWidget(self._sink_combo, 0, 3)
        term_grid.setColumnStretch(1, 1)
        term_grid.setColumnStretch(3, 1)
        c_layout.addLayout(term_grid)

        # Добавление ориентированной дуги и её пропускной способности (стоимости)
        e_grid = QGridLayout()
        e_grid.setSpacing(4)
        e_grid.addWidget(QLabel("От:", self._custom_box), 0, 0)
        self._edge_u_combo = QComboBox(self._custom_box)
        self._edge_u_combo.setEditable(True)
        self._edge_u_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        e_grid.addWidget(self._edge_u_combo, 0, 1)

        e_grid.addWidget(QLabel("К:", self._custom_box), 0, 2)
        self._edge_v_combo = QComboBox(self._custom_box)
        self._edge_v_combo.setEditable(True)
        self._edge_v_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        e_grid.addWidget(self._edge_v_combo, 0, 3)

        e_grid.addWidget(QLabel("Цена:", self._custom_box), 1, 0)
        self._edge_cap_spin = QDoubleSpinBox(self._custom_box)
        self._edge_cap_spin.setRange(0.0, 100000.0)
        self._edge_cap_spin.setDecimals(2)
        self._edge_cap_spin.setSingleStep(1.0)
        self._edge_cap_spin.setValue(10.0)
        e_grid.addWidget(self._edge_cap_spin, 1, 1)

        self._add_edge_btn = QPushButton("+ Дуга", self._custom_box)
        self._add_edge_btn.clicked.connect(self._on_add_edge)
        e_grid.addWidget(self._add_edge_btn, 1, 2, 1, 2)

        e_grid.setColumnStretch(1, 1)
        e_grid.setColumnStretch(3, 1)
        c_layout.addLayout(e_grid)

        # Таблица введённых дуг (стоимость редактируется прямо в ячейке)
        self._custom_edges_table = QTableWidget(0, 4, self._custom_box)
        self._custom_edges_table.setHorizontalHeaderLabels(["От", "К", "Цена", ""])
        self._custom_edges_table.verticalHeader().setVisible(False)
        self._custom_edges_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._custom_edges_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._custom_edges_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self._custom_edges_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self._custom_edges_table.setColumnWidth(3, 30)
        self._custom_edges_table.setMinimumHeight(115)
        self._custom_edges_table.setMaximumHeight(165)
        self._custom_edges_table.itemChanged.connect(self._on_custom_edge_cell_changed)
        c_layout.addWidget(self._custom_edges_table)

        util_row = QHBoxLayout()
        util_row.setSpacing(5)
        self._text_import_btn = QPushButton("📄 Текстом", self._custom_box)
        self._text_import_btn.clicked.connect(self._on_open_text_dialog)
        self._clear_edges_btn = QPushButton("✕ Очистить дуги", self._custom_box)
        self._clear_edges_btn.clicked.connect(self._on_clear_edges)
        util_row.addWidget(self._text_import_btn, 1)
        util_row.addWidget(self._clear_edges_btn, 1)
        c_layout.addLayout(util_row)

        self._custom_error_label = QLabel("", self._custom_box)
        self._custom_error_label.setObjectName("ErrorBox")
        self._custom_error_label.setWordWrap(True)
        self._custom_error_label.hide()
        c_layout.addWidget(self._custom_error_label)

        self._custom_box.hide()
        layout.addWidget(self._custom_box)

        self._run_btn = QPushButton("▶ Прогон (Max Flow / Min Cut)", body)
        self._run_btn.setObjectName("PrimaryRunBtn")
        self._run_btn.clicked.connect(self._on_run_final)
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
        self._flow_table.setMinimumHeight(175)
        layout.addWidget(self._flow_table)

        self._bench_btn = QPushButton("📊 Эксперимент (BFS vs DFS vs bad_dfs)", body)
        self._bench_btn.clicked.connect(self.experimentRequested.emit)
        layout.addWidget(self._bench_btn)

        layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll)

    def _show_custom_error(self, message: str) -> None:
        self._custom_error_label.setText(message)
        self._custom_error_label.show()

    def _clear_custom_error(self) -> None:
        self._custom_error_label.hide()
        self._custom_error_label.setText("")

    def _sync_custom_controls_from_builder(self) -> None:
        """Синхронизирует выпадающие списки и таблицу дуг конструктора с состоянием сцены."""
        builder = self._scene.custom_builder
        labels = builder.vertex_labels

        self._syncing_custom_ui = True
        try:
            prev_u = self._edge_u_combo.currentText()
            prev_v = self._edge_v_combo.currentText()

            for combo in (self._source_combo, self._sink_combo, self._edge_u_combo, self._edge_v_combo):
                combo.blockSignals(True)
                combo.clear()
                combo.addItems(labels)

            if 0 <= builder.source_index < len(labels):
                self._source_combo.setCurrentIndex(builder.source_index)
            if 0 <= builder.sink_index < len(labels):
                self._sink_combo.setCurrentIndex(builder.sink_index)

            if prev_u and prev_u in labels:
                self._edge_u_combo.setCurrentText(prev_u)
            elif labels:
                self._edge_u_combo.setCurrentIndex(0)

            if prev_v and prev_v in labels:
                self._edge_v_combo.setCurrentText(prev_v)
            elif len(labels) > 1:
                self._edge_v_combo.setCurrentIndex(1)

            for combo in (self._source_combo, self._sink_combo, self._edge_u_combo, self._edge_v_combo):
                combo.blockSignals(False)

            edges = builder.edges
            self._custom_edges_table.blockSignals(True)
            self._custom_edges_table.setRowCount(len(edges))
            for row, edge in enumerate(edges):
                u_item = QTableWidgetItem(labels[edge["u"]])
                u_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                u_item.setFlags(u_item.flags() & ~Qt.ItemFlag.ItemIsEditable)

                v_item = QTableWidgetItem(labels[edge["v"]])
                v_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                v_item.setFlags(v_item.flags() & ~Qt.ItemFlag.ItemIsEditable)

                cap_item = QTableWidgetItem(f"{edge['weight']:g}")
                cap_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                self._custom_edges_table.setItem(row, 0, u_item)
                self._custom_edges_table.setItem(row, 1, v_item)
                self._custom_edges_table.setItem(row, 2, cap_item)

                del_btn = QPushButton("✕", self._custom_edges_table)
                del_btn.setObjectName("DangerMiniBtn")
                del_btn.setToolTip("Удалить дугу")
                del_btn.clicked.connect(lambda _checked=False, idx=row: self._on_remove_custom_edge(idx))
                self._custom_edges_table.setCellWidget(row, 3, del_btn)
            self._custom_edges_table.blockSignals(False)
        finally:
            self._syncing_custom_ui = False

    def _apply_custom_builder(self) -> None:
        """Перестраивает задачу и космическую сцену из конструктора."""
        strategy = self._strat_combo.currentData()
        if strategy not in ("bfs", "dfs", "bad_dfs"):
            strategy = "bfs"
        try:
            task = self._scene.custom_builder.build(strategy=strategy)
        except ValueError as exc:
            self._show_custom_error(str(exc))
            return

        self._clear_custom_error()
        self._sync_custom_controls_from_builder()
        self._scene.configure_custom_network(task)

    def _on_copy_preset_to_custom(self) -> None:
        self._scene.custom_builder = CustomFlowNetworkBuilder.from_task(self._scene.current_task)
        self._sync_custom_controls_from_builder()
        custom_idx = self._net_combo.findData("custom")
        if custom_idx >= 0:
            self._net_combo.setCurrentIndex(custom_idx)

    def _on_add_vertex(self) -> None:
        name = self._vertex_input.text().strip()
        if not name:
            self._show_custom_error("Введите непустое имя вершины.")
            return
        try:
            self._scene.custom_builder.add_vertex(name)
        except ValueError as exc:
            self._show_custom_error(str(exc))
            return
        self._vertex_input.clear()
        self._apply_custom_builder()

    def _on_remove_vertex(self) -> None:
        builder = self._scene.custom_builder
        name = self._vertex_input.text().strip()
        target: str | int
        if name:
            target = name
        else:
            candidates = [
                i
                for i in range(builder.num_vertices)
                if i not in (builder.source_index, builder.sink_index)
            ]
            if not candidates:
                self._show_custom_error("Введите имя удаляемой вершины или добавьте промежуточные узлы.")
                return
            target = candidates[-1]

        try:
            builder.remove_vertex(target)
        except ValueError as exc:
            self._show_custom_error(str(exc))
            return
        self._vertex_input.clear()
        self._apply_custom_builder()

    def _on_terminals_changed(self) -> None:
        if self._syncing_custom_ui:
            return
        src = self._source_combo.currentText()
        snk = self._sink_combo.currentText()
        if not src or not snk:
            return
        if src == snk:
            self._show_custom_error("Исток и сток не могут совпадать.")
            return
        try:
            self._scene.custom_builder.set_source(src)
            self._scene.custom_builder.set_sink(snk)
        except ValueError as exc:
            self._show_custom_error(str(exc))
            return
        self._apply_custom_builder()

    def _on_add_edge(self) -> None:
        u_name = self._edge_u_combo.currentText().strip()
        v_name = self._edge_v_combo.currentText().strip()
        cap = float(self._edge_cap_spin.value())
        if not u_name or not v_name:
            self._show_custom_error("Укажите начальную и конечную вершину дуги.")
            return
        try:
            self._scene.custom_builder.add_edge(u_name, v_name, cap)
        except ValueError as exc:
            self._show_custom_error(str(exc))
            return
        self._apply_custom_builder()

    def _on_remove_custom_edge(self, row_index: int) -> None:
        try:
            self._scene.custom_builder.remove_edge(row_index)
        except IndexError:
            return
        self._apply_custom_builder()

    def _on_custom_edge_cell_changed(self, item: QTableWidgetItem) -> None:
        if self._syncing_custom_ui or item.column() != 2:
            return
        row = item.row()
        raw = item.text().strip().replace(",", ".")
        try:
            cap = float(raw)
            self._scene.custom_builder.update_edge_capacity(row, cap)
        except (ValueError, IndexError) as exc:
            self._show_custom_error(f"Некорректная стоимость дуги: {exc}")
            self._sync_custom_controls_from_builder()
            return
        self._apply_custom_builder()

    def _on_clear_edges(self) -> None:
        self._scene.custom_builder.clear_edges()
        self._apply_custom_builder()

    def _on_open_text_dialog(self) -> None:
        dlg = _CustomTextDialog(self._scene.custom_builder, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.parsed_task is not None:
            strategy = self._strat_combo.currentData()
            if strategy in ("bfs", "dfs", "bad_dfs"):
                dlg.parsed_task["strategy"] = strategy
            self._scene.custom_builder = CustomFlowNetworkBuilder.from_task(dlg.parsed_task)
            self._clear_custom_error()
            self._sync_custom_controls_from_builder()
            self._scene.configure_custom_network(dlg.parsed_task)

    def _current_strategy(self) -> FlowStrategy:
        strategy = self._strat_combo.currentData()
        return strategy if strategy in ("bfs", "dfs", "bad_dfs") else "bfs"

    def _validate_dialog_graph(self, graph: GraphData, params: dict[str, Any]) -> list[str]:
        n = graph["num_vertices"]
        labels = list(graph.get("vertex_labels") or [str(i) for i in range(n)])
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
        task: FordFulkersonTask = {
            "graph": graph,
            "source": src,
            "sink": snk,
            "strategy": self._current_strategy(),
        }
        return validate_ford_fulkerson_task(task)

    def _apply_loaded_task(self, task: FordFulkersonTask) -> None:
        self._scene.custom_builder = CustomFlowNetworkBuilder.from_task(task)
        custom_idx = self._net_combo.findData("custom")
        if custom_idx >= 0:
            self._net_combo.blockSignals(True)
            self._net_combo.setCurrentIndex(custom_idx)
            self._net_combo.blockSignals(False)
        self._clear_custom_error()
        self._sync_custom_controls_from_builder()
        self._scene.configure_custom_network(task)

    def _on_open_manual_dialog(self) -> None:
        cur_task = self._scene.current_task
        dlg = ManualGraphDialog(
            "Ручной ввод сети (Задание 4 · Форд-Фалкерсон)",
            cur_task["graph"],
            directed_fixed=True,
            weighted_fixed=True,
            extra_mode="source_sink",
            initial_params={"source": cur_task["source"], "sink": cur_task["sink"]},
            validator=self._validate_dialog_graph,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_graph is not None:
            src = int(dlg.result_params.get("source", 0))
            snk = int(dlg.result_params.get("sink", max(0, dlg.result_graph["num_vertices"] - 1)))
            task = FordFulkersonTask(
                graph=dlg.result_graph,
                source=src,
                sink=snk,
                strategy=self._current_strategy(),
            )
            self._apply_loaded_task(task)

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
        labels = list(graph.get("vertex_labels") or [str(i) for i in range(n)])
        src = int(params["source"]) if "source" in params else (labels.index("S") if "S" in labels else 0)
        if "sink" in params:
            snk = int(params["sink"])
        elif "T" in labels and labels.index("T") != src:
            snk = labels.index("T")
        else:
            snk = (n - 1) if (n - 1) != src else 0
        task = FordFulkersonTask(
            graph=graph,
            source=src,
            sink=snk,
            strategy=self._current_strategy(),
        )
        self._apply_loaded_task(task)

    def _update_mode_visibility(self, net_key: object) -> None:
        is_custom = net_key == "custom"
        has_m = net_key in ("diamond_4v", "extended_6v")
        self._m_label.setVisible(has_m)
        self._m_spin.setVisible(has_m)
        self._m_label.setEnabled(has_m)
        self._m_spin.setEnabled(has_m)
        self._copy_to_custom_btn.setVisible(not is_custom)
        self._custom_box.setVisible(is_custom)

    def _on_params_changed(self) -> None:
        net_key = self._net_combo.currentData()
        strategy = self._strat_combo.currentData()
        m_val = self._m_spin.value()
        self._update_mode_visibility(net_key)
        if net_key == "custom":
            self._apply_custom_builder()
        elif net_key in ("demo_7v", "diamond_4v", "extended_6v") and strategy in ("bfs", "dfs", "bad_dfs"):
            self._clear_custom_error()
            self._scene.configure_network(net_key, strategy, m_val)

    def refresh_results(self) -> None:
        task = self._scene.current_task
        res = self._scene.last_result
        labels = task["graph"].get("vertex_labels") or [str(i) for i in range(task["graph"]["num_vertices"])]

        self._update_mode_visibility(self._scene.network_key)
        t_ms = f"{res['elapsed_ms']:.4f}" if res["elapsed_ms"] is not None else "—"

        if res["status"] != "ok" or res["max_flow"] is None:
            self._result_box.setText(
                f"Стратегия: {task['strategy']} · Итераций: {res['iterations']}\n"
                f"Ошибка расчёта: {res['message'] or 'некорректные данные'}\n"
                f"Время: {t_ms} мс"
            )
            self._flow_table.setRowCount(0)
            return

        s_nodes = ", ".join(labels[i] for i in (res["min_cut_s"] or []))
        t_nodes = ", ".join(labels[i] for i in (res["min_cut_t"] or []))
        cut_pairs = {(e["u"], e["v"]) for e in (res["min_cut_edges"] or [])}
        cut_str = ", ".join(f"{labels[e['u']]}→{labels[e['v']]}({e['weight']:g})" for e in (res["min_cut_edges"] or []))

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
        self.custom_builder: CustomFlowNetworkBuilder = CustomFlowNetworkBuilder.from_task(
            build_default_custom_task("bfs")
        )
        self.current_task: FordFulkersonTask = get_sample_task()
        self.last_result: FordFulkersonResult = solve_ford_fulkerson(self.current_task)
        self.configure_network("demo_7v", "bfs", 20)

    def create_control_panel(self, parent: Optional[QWidget] = None) -> Optional[QWidget]:
        return Task4Panel(self, parent)

    def strategy_options(self) -> list[tuple[str, str]]:
        return [(label, strat) for strat, label in STRATEGY_LABELS.items()]

    def current_strategy(self) -> str:
        return self.strategy

    def set_strategy(self, key: str) -> None:
        if key in ("bfs", "dfs", "bad_dfs"):
            self.configure_network(self.network_key, key, self.m_value)  # type: ignore[arg-type]

    def is_at_end(self) -> bool:
        return self._step_idx + 1 >= len(self._vis_steps)

    def configure_network(self, network_key: NetworkKey, strategy: FlowStrategy, m_value: int) -> None:
        prev_strat = self.strategy
        self.network_key = network_key
        self.strategy = strategy
        self.m_value = m_value
        if prev_strat != strategy:
            self.strategyChanged.emit(strategy)

        if network_key == "demo_7v":
            self.current_task = build_demo_network_7v(strategy=strategy)
        elif network_key == "diamond_4v":
            self.current_task = build_bad_dfs_diamond(m=m_value, strategy=strategy)
        elif network_key == "extended_6v":
            self.current_task = build_extended_bad_network(m=m_value, strategy=strategy)
        else:
            self.current_task = self.custom_builder.build(strategy=strategy)

        self.last_result = solve_ford_fulkerson(self.current_task, max_iterations=5000)
        self._build_scene()

    def configure_custom_network(self, task: FordFulkersonTask) -> None:
        """Загружает произвольную пользовательскую сеть на космическую сцену и запускает расчёт."""
        self.network_key = "custom"
        self.strategy = task["strategy"]
        self.custom_builder = CustomFlowNetworkBuilder.from_task(task)
        self.current_task = task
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
        if self.network_key == "extended_6v":
            return {
                0: (-370.0, 0.0),     # S
                1: (-185.0, 0.0),     # U
                2: (15.0, -150.0),    # A
                3: (15.0, 150.0),     # B
                4: (200.0, 0.0),      # V
                5: (370.0, 0.0),      # T
            }
        graph = self.current_task["graph"]
        return compute_layered_positions(
            graph["num_vertices"],
            graph["edges"],
            self.current_task["source"],
            self.current_task["sink"],
        )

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

        aggregated_caps: dict[tuple[int, int], float] = {}
        for edge in graph["edges"]:
            u, v, cap = edge["u"], edge["v"], float(edge["weight"])
            if u == v:
                continue
            aggregated_caps[(u, v)] = aggregated_caps.get((u, v), 0.0) + cap

        for (u, v), cap in aggregated_caps.items():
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
        if self.last_result["status"] != "ok":
            return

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
        final_flows: dict[tuple[int, int], float] = {}
        for fe in self.last_result["edge_flows"]:
            key = (fe["u"], fe["v"])
            final_flows[key] = final_flows.get(key, 0.0) + fe["flow"]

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
            cap_val = edge.weight if edge.weight is not None else edge.capacity
            edge.set_badge(f"0/{cap_val:g}")
        if self.last_result["status"] != "ok":
            return f"[{AUTHOR}] Ошибка: {self.last_result['message'] or 'не удалось выполнить расчёт.'}"
        return f"[{AUTHOR}] Форд-Фалкерсон ({self.strategy}): сеть готова. Нажмите «Шаг» или «Авто»."

    def step_forward(self) -> tuple[bool, str]:
        if self._step_idx + 1 >= len(self._vis_steps):
            if self.last_result["status"] != "ok":
                return False, f"[{AUTHOR}] {self.last_result['message'] or 'Ошибка расчёта.'}"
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
            cap_val = edge.weight if edge.weight is not None else edge.capacity
            edge.set_badge(f"{flow_val:g}/{cap_val:g}")

        has_more = self._step_idx + 1 < len(self._vis_steps)
        return has_more, str(step["message"])
