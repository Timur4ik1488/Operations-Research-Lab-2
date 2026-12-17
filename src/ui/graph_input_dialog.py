"""Переиспользуемый диалог ручного ввода графа и импорта из JSON/CSV."""

from __future__ import annotations

from typing import Any, Callable, Literal, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.core.graph_io import (
    build_graph_from_edge_tuples,
    load_graph_from_csv_file,
    load_graph_from_json_file,
    parse_edge_list_lines,
)
from src.core.problem import GraphData

ExtraMode = Literal["none", "start_vertex", "source_target", "source_sink"]
GraphValidator = Callable[[GraphData, dict[str, Any]], list[str]]

_DARK_DIALOG_QSS = """
QDialog {
    background-color: #0b111b;
    color: #e2e8f0;
}
QLabel {
    color: #cbd5e1;
    font-size: 12px;
}
QLabel#SectionTitle {
    color: #38bdf8;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.5px;
}
QLabel#ErrorBox {
    background-color: #241016;
    border: 1px solid #7f1d1d;
    border-radius: 4px;
    padding: 6px 8px;
    color: #fecaca;
    font-size: 11px;
}
QLineEdit, QPlainTextEdit, QComboBox, QDoubleSpinBox {
    background-color: #080d16;
    color: #f1f5f9;
    border: 1px solid #2d3e55;
    border-radius: 4px;
    padding: 4px 7px;
    font-size: 12px;
}
QPlainTextEdit {
    font-family: Monospace;
}
QCheckBox {
    color: #cbd5e1;
    font-size: 12px;
    spacing: 6px;
}
QPushButton {
    background-color: #162030;
    color: #dbeafe;
    border: 1px solid #2d3e55;
    border-radius: 5px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #1f2e45;
    border-color: #38bdf8;
    color: #ffffff;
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
QTabWidget::pane {
    border: 1px solid #223044;
    border-radius: 5px;
    background-color: #0d1523;
}
QTabBar::tab {
    background-color: #131c2b;
    color: #94a3b8;
    border: 1px solid #223044;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background-color: #0d1523;
    color: #38bdf8;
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


def load_graph_via_file_dialog(
    parent: Optional[QWidget],
    file_kind: Literal["json", "csv"],
    *,
    default_directed: bool,
    default_weighted: bool,
    validator: Optional[GraphValidator] = None,
) -> Optional[tuple[GraphData, dict[str, Any]]]:
    """Открывает диалог выбора JSON или CSV файла, парсит граф и валидирует его."""
    if file_kind == "json":
        title = "Загрузить граф из JSON"
        file_filter = "JSON файлы (*.json);;Все файлы (*)"
        loader = load_graph_from_json_file
    else:
        title = "Загрузить граф из CSV"
        file_filter = "CSV файлы (*.csv *.txt);;Все файлы (*)"
        loader = load_graph_from_csv_file

    path, _ = QFileDialog.getOpenFileName(parent, title, "", file_filter)
    if not path:
        return None

    try:
        graph, params = loader(
            path,
            default_directed=default_directed,
            default_weighted=default_weighted,
        )
        if validator is not None:
            errors = validator(graph, params)
            if errors:
                raise ValueError("\n".join(errors))
    except ValueError as exc:
        QMessageBox.warning(parent, "Ошибка загрузки графа", str(exc))
        return None

    return graph, params


class ManualGraphDialog(QDialog):
    """Универсальный диалог для ручного создания/редактирования графа и импорта JSON/CSV."""

    def __init__(
        self,
        title: str,
        initial_graph: GraphData,
        *,
        directed_fixed: Optional[bool] = None,
        weighted_fixed: Optional[bool] = None,
        extra_mode: ExtraMode = "none",
        initial_params: Optional[dict[str, Any]] = None,
        validator: Optional[GraphValidator] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(540, 560)
        self.setStyleSheet(_DARK_DIALOG_QSS)

        self._directed_fixed = directed_fixed
        self._weighted_fixed = weighted_fixed
        self._extra_mode = extra_mode
        self._validator = validator
        self._syncing = False

        n = initial_graph["num_vertices"]
        labels = list(initial_graph.get("vertex_labels") or [str(i) for i in range(n)])
        self._labels: list[str] = labels if labels else ["0", "1"]
        self._edges: list[tuple[str, str, float]] = [
            (
                self._labels[e["u"]],
                self._labels[e["v"]],
                float(e["weight"]),
            )
            for e in initial_graph["edges"]
            if 0 <= e["u"] < len(self._labels) and 0 <= e["v"] < len(self._labels)
        ]

        init_p = dict(initial_params or {})
        self._directed = (
            directed_fixed if directed_fixed is not None else bool(initial_graph["directed"])
        )
        self._weighted = (
            weighted_fixed if weighted_fixed is not None else bool(initial_graph["weighted"])
        )

        self.result_graph: Optional[GraphData] = None
        self.result_params: dict[str, Any] = {}

        self._setup_ui(init_p)
        self._sync_all_views(init_p)

    def _setup_ui(self, init_p: dict[str, Any]) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(8)

        # Вершины
        v_title = QLabel("ВЕРШИНЫ ГРАФА", self)
        v_title.setObjectName("SectionTitle")
        root.addWidget(v_title)

        v_row = QHBoxLayout()
        v_row.setSpacing(6)
        self._vertices_edit = QLineEdit(", ".join(self._labels), self)
        self._vertices_edit.setPlaceholderText("Имена вершин через запятую, напр.: A, B, C, D")
        self._vertices_edit.editingFinished.connect(self._on_vertices_edit_applied)
        v_row.addWidget(self._vertices_edit, 1)

        apply_v_btn = QPushButton("Обновить", self)
        apply_v_btn.clicked.connect(self._on_vertices_edit_applied)
        v_row.addWidget(apply_v_btn)

        add_v_btn = QPushButton("+ Узел", self)
        add_v_btn.clicked.connect(self._on_quick_add_vertex)
        v_row.addWidget(add_v_btn)
        root.addLayout(v_row)

        # Свойства графа и параметры задачи
        props_grid = QGridLayout()
        props_grid.setSpacing(6)

        self._directed_chk = QCheckBox("Ориентированный граф", self)
        self._directed_chk.setChecked(self._directed)
        if self._directed_fixed is not None:
            self._directed_chk.setEnabled(False)
        else:
            self._directed_chk.toggled.connect(self._on_flags_changed)
        props_grid.addWidget(self._directed_chk, 0, 0, 1, 2)

        self._weighted_chk = QCheckBox("Взвешенный граф", self)
        self._weighted_chk.setChecked(self._weighted)
        if self._weighted_fixed is not None:
            self._weighted_chk.setEnabled(False)
        else:
            self._weighted_chk.toggled.connect(self._on_flags_changed)
        props_grid.addWidget(self._weighted_chk, 0, 2, 1, 2)

        self._param1_combo: Optional[QComboBox] = None
        self._param2_combo: Optional[QComboBox] = None

        if self._extra_mode == "start_vertex":
            props_grid.addWidget(QLabel("Старт:", self), 1, 0)
            self._param1_combo = QComboBox(self)
            props_grid.addWidget(self._param1_combo, 1, 1, 1, 3)
        elif self._extra_mode == "source_target":
            props_grid.addWidget(QLabel("Старт (s):", self), 1, 0)
            self._param1_combo = QComboBox(self)
            props_grid.addWidget(self._param1_combo, 1, 1)
            props_grid.addWidget(QLabel("Цель (t):", self), 1, 2)
            self._param2_combo = QComboBox(self)
            props_grid.addWidget(self._param2_combo, 1, 3)
        elif self._extra_mode == "source_sink":
            props_grid.addWidget(QLabel("Исток (S):", self), 1, 0)
            self._param1_combo = QComboBox(self)
            props_grid.addWidget(self._param1_combo, 1, 1)
            props_grid.addWidget(QLabel("Сток (T):", self), 1, 2)
            self._param2_combo = QComboBox(self)
            props_grid.addWidget(self._param2_combo, 1, 3)

        root.addLayout(props_grid)

        # Вкладки: Таблица и Текст
        self._tabs = QTabWidget(self)

        # Вкладка 1: Таблица
        table_tab = QWidget(self._tabs)
        t_layout = QVBoxLayout(table_tab)
        t_layout.setContentsMargins(8, 8, 8, 8)
        t_layout.setSpacing(6)

        add_row = QHBoxLayout()
        add_row.setSpacing(5)
        add_row.addWidget(QLabel("От:", table_tab))
        self._edge_u_combo = QComboBox(table_tab)
        self._edge_u_combo.setEditable(True)
        self._edge_u_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        add_row.addWidget(self._edge_u_combo, 1)

        add_row.addWidget(QLabel("К:", table_tab))
        self._edge_v_combo = QComboBox(table_tab)
        self._edge_v_combo.setEditable(True)
        self._edge_v_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        add_row.addWidget(self._edge_v_combo, 1)

        self._weight_label = QLabel("Вес:", table_tab)
        self._edge_w_spin = QDoubleSpinBox(table_tab)
        self._edge_w_spin.setRange(-100000.0, 100000.0)
        self._edge_w_spin.setDecimals(2)
        self._edge_w_spin.setValue(1.0)
        add_row.addWidget(self._weight_label)
        add_row.addWidget(self._edge_w_spin)

        add_edge_btn = QPushButton("+ Добавить", table_tab)
        add_edge_btn.clicked.connect(self._on_add_edge)
        add_row.addWidget(add_edge_btn)
        t_layout.addLayout(add_row)

        self._edges_table = QTableWidget(0, 4, table_tab)
        self._edges_table.setHorizontalHeaderLabels(["От", "К", "Вес", ""])
        self._edges_table.verticalHeader().setVisible(False)
        self._edges_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._edges_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._edges_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self._edges_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self._edges_table.setColumnWidth(3, 30)
        self._edges_table.itemChanged.connect(self._on_table_cell_changed)
        t_layout.addWidget(self._edges_table, 1)

        tbl_btns = QHBoxLayout()
        clear_btn = QPushButton("✕ Очистить рёбра", table_tab)
        clear_btn.clicked.connect(self._on_clear_edges)
        tbl_btns.addStretch(1)
        tbl_btns.addWidget(clear_btn)
        t_layout.addLayout(tbl_btns)

        self._tabs.addTab(table_tab, "Таблица рёбер")

        # Вкладка 2: Текст
        text_tab = QWidget(self._tabs)
        txt_layout = QVBoxLayout(text_tab)
        txt_layout.setContentsMargins(8, 8, 8, 8)
        txt_layout.setSpacing(6)

        hint_text = (
            "Формат строк: «От -> Куда : Вес», «От Куда Вес» или «От Куда» (если без весов).\n"
            "Новые вершины добавляются автоматически; строки с '#' — комментарии."
        )
        hint = QLabel(hint_text, text_tab)
        hint.setWordWrap(True)
        txt_layout.addWidget(hint)

        self._text_editor = QPlainTextEdit(text_tab)
        self._text_editor.setPlaceholderText("A -> B : 4\nA -> C : 2\nB -> C : 5")
        txt_layout.addWidget(self._text_editor, 1)
        self._tabs.addTab(text_tab, "Текстовый ввод")
        self._tabs.currentChanged.connect(self._on_tab_changed)

        root.addWidget(self._tabs, 1)

        # Импорт файлов прямо из окна ввода
        file_row = QHBoxLayout()
        file_row.setSpacing(6)
        json_btn = QPushButton("📂 Загрузить JSON", self)
        json_btn.clicked.connect(lambda: self._on_import_file("json"))
        csv_btn = QPushButton("📂 Загрузить CSV", self)
        csv_btn.clicked.connect(lambda: self._on_import_file("csv"))
        file_row.addWidget(json_btn)
        file_row.addWidget(csv_btn)
        file_row.addStretch(1)
        root.addLayout(file_row)

        self._error_label = QLabel("", self)
        self._error_label.setObjectName("ErrorBox")
        self._error_label.setWordWrap(True)
        self._error_label.hide()
        root.addWidget(self._error_label)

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
        root.addWidget(buttons)

        self._init_param_defaults(init_p)

    def _init_param_defaults(self, init_p: dict[str, Any]) -> None:
        self._pending_p1 = init_p.get("start_vertex", init_p.get("source", 0))
        self._pending_p2 = init_p.get("target", init_p.get("sink", max(0, len(self._labels) - 1)))

    def _show_error(self, msg: str) -> None:
        self._error_label.setText(msg)
        self._error_label.show()

    def _clear_error(self) -> None:
        self._error_label.hide()
        self._error_label.setText("")

    def _on_flags_changed(self) -> None:
        self._directed = self._directed_chk.isChecked()
        self._weighted = self._weighted_chk.isChecked()
        self._sync_weight_visibility()
        self._refresh_text_from_edges()

    def _sync_weight_visibility(self) -> None:
        show_w = self._weighted
        self._weight_label.setVisible(show_w)
        self._edge_w_spin.setVisible(show_w)
        self._edges_table.setColumnHidden(2, not show_w)

    def _sync_all_views(self, override_params: Optional[dict[str, Any]] = None) -> None:
        self._syncing = True
        try:
            self._directed_chk.setChecked(self._directed)
            self._weighted_chk.setChecked(self._weighted)
            self._sync_weight_visibility()

            self._vertices_edit.setText(", ".join(self._labels))
            self._sync_vertex_combos(override_params)
            self._refresh_table_from_edges()
            self._refresh_text_from_edges()
        finally:
            self._syncing = False

    def _sync_vertex_combos(self, override_params: Optional[dict[str, Any]] = None) -> None:
        prev_u = self._edge_u_combo.currentText()
        prev_v = self._edge_v_combo.currentText()

        p1_idx = self._param1_combo.currentIndex() if self._param1_combo is not None else 0
        p2_idx = self._param2_combo.currentIndex() if self._param2_combo is not None else max(0, len(self._labels) - 1)

        if override_params is not None:
            p1_idx = int(override_params.get("start_vertex", override_params.get("source", 0)))
            p2_idx = int(override_params.get("target", override_params.get("sink", max(0, len(self._labels) - 1))))
        elif hasattr(self, "_pending_p1"):
            p1_idx = int(self._pending_p1)
            p2_idx = int(self._pending_p2)
            delattr(self, "_pending_p1")
            delattr(self, "_pending_p2")

        combos: list[QComboBox] = [self._edge_u_combo, self._edge_v_combo]
        if self._param1_combo is not None:
            combos.append(self._param1_combo)
        if self._param2_combo is not None:
            combos.append(self._param2_combo)

        for combo in combos:
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(self._labels)

        if prev_u in self._labels:
            self._edge_u_combo.setCurrentText(prev_u)
        elif self._labels:
            self._edge_u_combo.setCurrentIndex(0)

        if prev_v in self._labels:
            self._edge_v_combo.setCurrentText(prev_v)
        elif len(self._labels) > 1:
            self._edge_v_combo.setCurrentIndex(1)

        if self._param1_combo is not None and self._labels:
            self._param1_combo.setCurrentIndex(max(0, min(len(self._labels) - 1, p1_idx)))
        if self._param2_combo is not None and self._labels:
            self._param2_combo.setCurrentIndex(max(0, min(len(self._labels) - 1, p2_idx)))

        for combo in combos:
            combo.blockSignals(False)

    def _refresh_table_from_edges(self) -> None:
        self._edges_table.blockSignals(True)
        self._edges_table.setRowCount(len(self._edges))
        for row, (u, v, w) in enumerate(self._edges):
            u_item = QTableWidgetItem(u)
            u_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            v_item = QTableWidgetItem(v)
            v_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            w_item = QTableWidgetItem(f"{w:g}")
            w_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self._edges_table.setItem(row, 0, u_item)
            self._edges_table.setItem(row, 1, v_item)
            self._edges_table.setItem(row, 2, w_item)

            del_btn = QPushButton("✕", self._edges_table)
            del_btn.setObjectName("DangerMiniBtn")
            del_btn.clicked.connect(lambda _c=False, idx=row: self._on_delete_edge(idx))
            self._edges_table.setCellWidget(row, 3, del_btn)
        self._edges_table.blockSignals(False)

    def _refresh_text_from_edges(self) -> None:
        conn = "->" if self._directed else "--"
        if self._weighted:
            lines = [f"{u} {conn} {v} : {w:g}" for u, v, w in self._edges]
        else:
            lines = [f"{u} {conn} {v}" for u, v, _w in self._edges]
        self._text_editor.setPlainText("\n".join(lines))

    def _ensure_vertex(self, label: str) -> str:
        clean = label.strip()
        if not clean:
            raise ValueError("Имя вершины не может быть пустым.")
        if clean not in self._labels:
            self._labels.append(clean)
            self._vertices_edit.setText(", ".join(self._labels))
            self._sync_vertex_combos()
        return clean

    def _on_vertices_edit_applied(self) -> None:
        if self._syncing:
            return
        raw_parts = [p.strip() for p in self._vertices_edit.text().split(",") if p.strip()]
        if not raw_parts:
            self._show_error("Укажите хотя бы одну вершину.")
            return
        seen: set[str] = set()
        new_labels: list[str] = []
        for p in raw_parts:
            if p not in seen:
                seen.add(p)
                new_labels.append(p)
        self._labels = new_labels
        label_set = set(self._labels)
        self._edges = [(u, v, w) for u, v, w in self._edges if u in label_set and v in label_set]
        self._clear_error()
        self._sync_all_views()

    def _on_quick_add_vertex(self) -> None:
        idx = len(self._labels)
        candidate = str(idx)
        while candidate in self._labels:
            idx += 1
            candidate = str(idx)
        self._labels.append(candidate)
        self._clear_error()
        self._sync_all_views()

    def _on_add_edge(self) -> None:
        try:
            u = self._ensure_vertex(self._edge_u_combo.currentText())
            v = self._ensure_vertex(self._edge_v_combo.currentText())
        except ValueError as exc:
            self._show_error(str(exc))
            return
        w = float(self._edge_w_spin.value()) if self._weighted else 1.0
        self._edges.append((u, v, w))
        self._clear_error()
        self._sync_all_views()

    def _on_delete_edge(self, row: int) -> None:
        if 0 <= row < len(self._edges):
            del self._edges[row]
            self._clear_error()
            self._sync_all_views()

    def _on_clear_edges(self) -> None:
        self._edges.clear()
        self._clear_error()
        self._sync_all_views()

    def _on_table_cell_changed(self, item: QTableWidgetItem) -> None:
        if self._syncing:
            return
        row = item.row()
        if not (0 <= row < len(self._edges)):
            return
        u, v, w = self._edges[row]
        col = item.column()
        txt = item.text().strip()
        try:
            if col == 0:
                u = self._ensure_vertex(txt)
            elif col == 1:
                v = self._ensure_vertex(txt)
            elif col == 2:
                w = float(txt.replace(",", "."))
        except ValueError as exc:
            self._show_error(f"Ошибка в таблице: {exc}")
            self._sync_all_views()
            return
        self._edges[row] = (u, v, w)
        self._clear_error()
        self._refresh_text_from_edges()

    def _sync_from_text_editor(self) -> None:
        parsed = parse_edge_list_lines(
            self._text_editor.toPlainText(),
            default_weight=1.0,
            weighted=self._weighted,
        )
        # Сохраняем уже указанные вершины и добавляем новые, встретившиеся в тексте
        raw_vertices = [p.strip() for p in self._vertices_edit.text().split(",") if p.strip()]
        seen = set(raw_vertices)
        for u, v, _w in parsed:
            if u not in seen:
                seen.add(u)
                raw_vertices.append(u)
            if v not in seen:
                seen.add(v)
                raw_vertices.append(v)
        if raw_vertices:
            self._labels = raw_vertices
        self._edges = parsed

    def _on_tab_changed(self, index: int) -> None:
        if self._syncing:
            return
        if index == 0:
            try:
                self._sync_from_text_editor()
                self._clear_error()
            except ValueError as exc:
                self._show_error(str(exc))
                return
            self._sync_all_views()
        else:
            self._refresh_text_from_edges()

    def _on_import_file(self, kind: Literal["json", "csv"]) -> None:
        loaded = load_graph_via_file_dialog(
            self,
            kind,
            default_directed=self._directed,
            default_weighted=self._weighted,
        )
        if loaded is None:
            return
        graph, params = loaded
        if self._directed_fixed is not None and graph["directed"] != self._directed_fixed:
            expected_txt = "ориентированный" if self._directed_fixed else "неориентированный"
            self._show_error(f"Для этого задания требуется {expected_txt} граф.")
            return

        self._directed = graph["directed"] if self._directed_fixed is None else self._directed_fixed
        self._weighted = graph["weighted"] if self._weighted_fixed is None else self._weighted_fixed

        n = graph["num_vertices"]
        self._labels = list(graph.get("vertex_labels") or [str(i) for i in range(n)])
        self._edges = [
            (self._labels[e["u"]], self._labels[e["v"]], float(e["weight"]))
            for e in graph["edges"]
        ]
        self._clear_error()
        self._sync_all_views(params)

    def _collect_params(self) -> dict[str, Any]:
        params: dict[str, Any] = {}
        if self._extra_mode == "start_vertex" and self._param1_combo is not None:
            params["start_vertex"] = max(0, self._param1_combo.currentIndex())
        elif self._extra_mode == "source_target":
            if self._param1_combo is not None:
                params["source"] = max(0, self._param1_combo.currentIndex())
            if self._param2_combo is not None:
                params["target"] = max(0, self._param2_combo.currentIndex())
        elif self._extra_mode == "source_sink":
            if self._param1_combo is not None:
                params["source"] = max(0, self._param1_combo.currentIndex())
            if self._param2_combo is not None:
                params["sink"] = max(0, self._param2_combo.currentIndex())
        return params

    def _on_accept(self) -> None:
        if self._tabs.currentIndex() == 1:
            try:
                self._sync_from_text_editor()
            except ValueError as exc:
                self._show_error(str(exc))
                return
            self._sync_all_views()

        raw_parts = [p.strip() for p in self._vertices_edit.text().split(",") if p.strip()]
        if raw_parts:
            seen: set[str] = set()
            unique_labels: list[str] = []
            for p in raw_parts:
                if p not in seen:
                    seen.add(p)
                    unique_labels.append(p)
            for u, v, _w in self._edges:
                if u not in seen:
                    seen.add(u)
                    unique_labels.append(u)
                if v not in seen:
                    seen.add(v)
                    unique_labels.append(v)
            self._labels = unique_labels

        if not self._labels:
            self._show_error("Граф должен содержать хотя бы одну вершину.")
            return

        try:
            graph = build_graph_from_edge_tuples(
                self._edges,
                directed=self._directed,
                weighted=self._weighted,
                vertex_labels=self._labels,
            )
            params = self._collect_params()
            if self._validator is not None:
                errors = self._validator(graph, params)
                if errors:
                    self._show_error("\n".join(errors))
                    return
        except ValueError as exc:
            self._show_error(str(exc))
            return

        self.result_graph = graph
        self.result_params = params
        self.accept()
