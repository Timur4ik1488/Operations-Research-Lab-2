"""Генерация графов, замеры и график времени поверх космической сцены."""

from __future__ import annotations

import random
from typing import Optional

from PySide6.QtCharts import QChart, QChartView, QLineSeries, QValueAxis
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.core.problem import BenchmarkPoint, Edge, ExperimentResult, GraphData, TaskType
from src.methods import TASK_BY_TYPE


def generate_graph_stub(
    num_vertices: int,
    density: float = 0.25,
    *,
    directed: bool = False,
    weighted: bool = True,
    seed: int = 0,
) -> GraphData:
    """Заглушка генератора случайных графов для будущих экспериментов."""
    rng = random.Random(seed)
    edges: list[Edge] = []
    for u in range(num_vertices):
        start_v = 0 if directed else u + 1
        for v in range(start_v, num_vertices):
            if u == v:
                continue
            if rng.random() <= density:
                w = float(rng.randint(1, 20)) if weighted else 1.0
                edges.append({"u": u, "v": v, "weight": w})
    return {
        "num_vertices": num_vertices,
        "edges": edges,
        "directed": directed,
        "weighted": weighted,
        "vertex_labels": [str(i) for i in range(num_vertices)],
    }


def run_experiment_for_task(task_type: TaskType) -> ExperimentResult:
    """Возвращает данные замеров для выбранного задания."""
    spec = TASK_BY_TYPE[task_type]
    return spec.benchmark_fn()


class ExperimentOverlay(QFrame):
    """Всплывающая панель с графиком времени (QtCharts) и детальной таблицей замеров."""

    closed = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._current_task_type: TaskType = "topological_sort"
        self.setObjectName("ExperimentOverlay")
        self.setStyleSheet(
            """
            #ExperimentOverlay {
                background-color: rgba(10, 15, 25, 240);
                border: 1px solid rgba(56, 189, 248, 135);
                border-radius: 10px;
            }
            QLabel {
                color: #e2e8f0;
                background: transparent;
            }
            QPushButton {
                background-color: #1e293b;
                color: #cbd5e1;
                border: 1px solid #475569;
                border-radius: 5px;
                padding: 4px 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #38bdf8;
                color: #ffffff;
            }
            QTableWidget {
                background-color: #080d17;
                color: #e2e8f0;
                gridline-color: #1e293b;
                border: 1px solid #1e293b;
                border-radius: 5px;
                font-family: Monospace;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #121c2c;
                color: #93c5fd;
                border: none;
                border-bottom: 1px solid #223044;
                padding: 4px 6px;
                font-size: 11px;
                font-weight: 600;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 14)
        layout.setSpacing(8)

        header = QHBoxLayout()
        self._title_label = QLabel("Эксперимент")
        self._title_label.setFont(QFont("Sans Serif", 11, QFont.Weight.Bold))
        header.addWidget(self._title_label)

        header.addStretch(1)

        rerun_btn = QPushButton("↻ Пересчитать")
        rerun_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rerun_btn.clicked.connect(self._on_rerun)
        header.addWidget(rerun_btn)

        close_btn = QPushButton("✕ Закрыть")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self._on_close)
        header.addWidget(close_btn)

        layout.addLayout(header)

        self._summary_label = QLabel("")
        self._summary_label.setStyleSheet("color: #94a3b8; font-size: 12px;")
        self._summary_label.setWordWrap(True)
        layout.addWidget(self._summary_label)

        self._chart_view = QChartView(self)
        self._chart_view.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._chart_view.setStyleSheet("background: transparent;")
        layout.addWidget(self._chart_view, 3)

        self._table = QTableWidget(0, 4, self)
        self._table.verticalHeader().setVisible(False)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._table.setMinimumHeight(185)
        self._table.setMaximumHeight(205)
        layout.addWidget(self._table, 1)

    def _on_close(self) -> None:
        self.hide()
        self.closed.emit()

    def _on_rerun(self) -> None:
        self.show_for_task(self._current_task_type)

    def show_for_task(self, task_type: TaskType) -> None:
        self._current_task_type = task_type
        spec = TASK_BY_TYPE[task_type]
        result = run_experiment_for_task(task_type)

        self._title_label.setText(f"Эксперимент · {spec.subtitle} ({spec.author})")
        self._summary_label.setText(result.get("summary") or "")

        chart = self._build_chart(result["points"])
        self._chart_view.setChart(chart)
        self._populate_table(result["points"])
        self.show()
        self.raise_()

    @staticmethod
    def _parse_m_param(pt: BenchmarkPoint) -> Optional[int]:
        label = pt.get("density_label") or ""
        if label.startswith("M="):
            try:
                return int(label[2:])
            except ValueError:
                return None
        return None

    def _populate_table(self, points: list[BenchmarkPoint]) -> None:
        algos: list[str] = []
        has_iterations = any(pt.get("iterations") is not None for pt in points)
        has_m = all(self._parse_m_param(pt) is not None for pt in points) and bool(points)

        by_key: dict[tuple[int, int, int, str], dict[str, BenchmarkPoint]] = {}
        for pt in points:
            if pt["algorithm"] not in algos:
                algos.append(pt["algorithm"])
            m_val = self._parse_m_param(pt) or 0
            key = (m_val, pt["num_vertices"], pt["num_edges"], pt.get("density_label") or "")
            by_key.setdefault(key, {})[pt["algorithm"]] = pt

        headers = ["V", "E", "Параметр" if has_m else "Плотность", *algos]
        if len(algos) == 2:
            headers.append("Разница")
        self._table.setColumnCount(len(headers))
        self._table.setHorizontalHeaderLabels(headers)

        rows = sorted(by_key.keys())
        self._table.setRowCount(len(rows))
        for r_idx, key in enumerate(rows):
            _m, v, e, density = key
            row_map = by_key[key]
            cells = [str(v), str(e), density or "—"]
            times: list[float] = []
            for algo in algos:
                pt = row_map.get(algo)
                if pt is not None:
                    times.append(pt["elapsed_ms"])
                    if has_iterations and pt.get("iterations") is not None:
                        cells.append(f"{pt['iterations']} ит. ({pt['elapsed_ms']:.2f} мс)")
                    else:
                        cells.append(f"{pt['elapsed_ms']:.4f} мс")
                else:
                    cells.append("—")
            if len(algos) == 2:
                if len(times) == 2 and times[0] > 0 and times[1] > 0:
                    ratio = times[0] / times[1]
                    faster = algos[1] if times[1] < times[0] else algos[0]
                    cells.append(f"{faster} ×{max(ratio, 1.0 / ratio):.1f}")
                else:
                    cells.append("—")

            for c_idx, txt in enumerate(cells):
                item = QTableWidgetItem(txt)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._table.setItem(r_idx, c_idx, item)

    def _build_chart(self, points: list[BenchmarkPoint]) -> QChart:
        chart = QChart()
        chart.setBackgroundVisible(True)
        chart.setBackgroundBrush(QBrush(QColor("#090e18")))
        chart.setPlotAreaBackgroundVisible(True)
        chart.setPlotAreaBackgroundBrush(QBrush(QColor("#0d1524")))

        legend = chart.legend()
        legend.setVisible(True)
        legend.setAlignment(Qt.AlignmentFlag.AlignTop)
        legend.setLabelColor(QColor("#cbd5e1"))
        legend.setFont(QFont("Sans Serif", 8))

        use_m_axis = all(self._parse_m_param(pt) is not None for pt in points) and bool(points)
        use_iters_y = use_m_axis and all(pt.get("iterations") is not None for pt in points)

        densities_per_algo: dict[str, set[str]] = {}
        for pt in points:
            densities_per_algo.setdefault(pt["algorithm"], set()).add(pt.get("density_label") or "")

        grouped: dict[str, list[BenchmarkPoint]] = {}
        for pt in points:
            algo = pt["algorithm"]
            dens = pt.get("density_label") or ""
            key = f"{algo} ({dens})" if (not use_m_axis and len(densities_per_algo[algo]) > 1 and dens) else algo
            grouped.setdefault(key, []).append(pt)

        palette = [
            QColor("#38bdf8"),
            QColor("#4ade80"),
            QColor("#fbbf24"),
            QColor("#f472b6"),
            QColor("#a78bfa"),
            QColor("#fb7185"),
        ]
        max_x = 10.0
        max_y = 1.0

        def _x_val(pt: BenchmarkPoint) -> float:
            if use_m_axis:
                return float(self._parse_m_param(pt) or 0)
            return float(pt["num_vertices"])

        def _y_val(pt: BenchmarkPoint) -> float:
            if use_iters_y:
                return float(pt.get("iterations") or 0)
            return float(pt["elapsed_ms"])

        for idx, (series_name, algo_points) in enumerate(grouped.items()):
            series = QLineSeries()
            series.setName(series_name)
            color = palette[idx % len(palette)]
            pen = QPen(color, 2.2)
            if "naive" in series_name.lower() or "matrix" in series_name.lower() or "bad_dfs" in series_name.lower():
                pen.setStyle(Qt.PenStyle.DashLine)
            series.setPen(pen)
            series.setPointsVisible(True)
            for pt in sorted(algo_points, key=_x_val):
                x = _x_val(pt)
                y = _y_val(pt)
                series.append(x, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
            chart.addSeries(series)

        axis_x = QValueAxis()
        axis_x.setTitleText("Параметр пропускной способности M" if use_m_axis else "Количество вершин V")
        axis_x.setTitleBrush(QBrush(QColor("#94a3b8")))
        axis_x.setLabelsColor(QColor("#cbd5e1"))
        axis_x.setGridLineColor(QColor(51, 65, 85, 110))
        axis_x.setRange(0.0, max_x * 1.08)
        axis_x.setLabelFormat("%d")

        axis_y = QValueAxis()
        axis_y.setTitleText("Число итераций" if use_iters_y else "Время (мс)")
        axis_y.setTitleBrush(QBrush(QColor("#94a3b8")))
        axis_y.setLabelsColor(QColor("#cbd5e1"))
        axis_y.setGridLineColor(QColor(51, 65, 85, 110))
        axis_y.setRange(0.0, max_y * 1.15)
        if use_iters_y:
            axis_y.setLabelFormat("%d")

        chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        for series in chart.series():
            series.attachAxis(axis_x)
            series.attachAxis(axis_y)

        return chart
