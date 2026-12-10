"""Экран 2: Космическая визуализация графов с тонкой нижней панелью управления."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from src.core.problem import TaskType
from src.methods import TASK_BY_TYPE
from src.ui.experiments import ExperimentOverlay
from src.ui.scene_base import SpaceGraphicsView, SpaceScene
from src.ui.styles import DARK_POPUP_STYLESHEET


class VisualizationScreen(QWidget):
    """Экран визуализации: сцена открытого космоса, меню задания, график эксперимента и панель внизу."""

    backRequested = Signal()

    SPEED_INTERVALS_MS: tuple[int, ...] = (1500, 950, 550, 280)
    SPEED_LABELS: tuple[str, ...] = ("0.5x", "1x", "2x", "4x")

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._current_task_type: TaskType = "topological_sort"
        self._current_scene: Optional[SpaceScene] = None
        self._side_panel: Optional[QWidget] = None

        self._auto_timer = QTimer(self)
        self._auto_timer.setInterval(self.SPEED_INTERVALS_MS[1])
        self._auto_timer.timeout.connect(self._on_auto_step)

        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._stage = QWidget(self)
        self._stage_layout = QHBoxLayout(self._stage)
        self._stage_layout.setContentsMargins(0, 0, 0, 0)
        self._stage_layout.setSpacing(0)

        self._view = SpaceGraphicsView(self._stage)
        self._stage_layout.addWidget(self._view, 1)

        self._experiment_overlay = ExperimentOverlay(self._stage)
        self._experiment_overlay.hide()
        self._experiment_overlay.closed.connect(self._on_overlay_closed)

        root.addWidget(self._stage, 1)

        bar = QFrame(self)
        bar.setObjectName("ControlBar")
        bar.setFixedHeight(44)
        bar.setStyleSheet(
            DARK_POPUP_STYLESHEET
            + """
            #ControlBar {
                background-color: #0b1018;
                border-top: 1px solid #223044;
            }
            QPushButton {
                background-color: #151e2c;
                color: #dbeafe;
                border: 1px solid #2d3e55;
                border-radius: 5px;
                padding: 4px 10px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #1e2c40;
                border-color: #38bdf8;
                color: #ffffff;
            }
            QPushButton:pressed {
                background-color: #0f1724;
            }
            QPushButton:checked {
                background-color: #14532d;
                border-color: #4ade80;
                color: #dcfce7;
            }
            QLabel {
                color: #94a3b8;
                font-size: 12px;
            }
            QSlider::groove:horizontal {
                background: #1e293b;
                height: 4px;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #38bdf8;
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }
            """
        )

        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(10, 4, 12, 4)
        bar_layout.setSpacing(6)

        self._back_btn = QPushButton("◀ Назад", bar)
        self._back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._back_btn.clicked.connect(self._on_back)

        self._strategy_sep = self._make_sep(bar)
        self._strategy_label = QLabel("Стратегия:", bar)
        self._strategy_combo = QComboBox(bar)
        self._strategy_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self._strategy_combo.setMinimumWidth(185)
        self._strategy_combo.setMaximumWidth(260)
        self._strategy_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._strategy_combo.currentIndexChanged.connect(self._on_bar_strategy_changed)

        self._step_btn = QPushButton("Шаг", bar)
        self._step_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._step_btn.clicked.connect(self._on_step)

        self._auto_btn = QPushButton("Авто", bar)
        self._auto_btn.setCheckable(True)
        self._auto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._auto_btn.toggled.connect(self._on_auto_toggled)

        self._final_btn = QPushButton("Финал", bar)
        self._final_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._final_btn.clicked.connect(self._on_final)

        speed_label = QLabel("Скорость", bar)
        self._speed_slider = QSlider(Qt.Orientation.Horizontal, bar)
        self._speed_slider.setRange(0, len(self.SPEED_INTERVALS_MS) - 1)
        self._speed_slider.setValue(1)
        self._speed_slider.setFixedWidth(68)
        self._speed_slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self._speed_slider.valueChanged.connect(self._on_speed_changed)

        self._speed_value_label = QLabel(self.SPEED_LABELS[1], bar)
        self._speed_value_label.setFixedWidth(28)

        self._reset_btn = QPushButton("Сброс", bar)
        self._reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reset_btn.clicked.connect(self._on_reset)

        self._experiment_btn = QPushButton("Эксперимент", bar)
        self._experiment_btn.setCheckable(True)
        self._experiment_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._experiment_btn.toggled.connect(self._on_experiment_toggled)

        self._panel_toggle_btn = QPushButton("Меню", bar)
        self._panel_toggle_btn.setCheckable(True)
        self._panel_toggle_btn.setChecked(True)
        self._panel_toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._panel_toggle_btn.toggled.connect(self._on_panel_toggled)
        self._panel_toggle_btn.hide()

        bar_layout.addWidget(self._back_btn)
        bar_layout.addWidget(self._strategy_sep)
        bar_layout.addWidget(self._strategy_label)
        bar_layout.addWidget(self._strategy_combo)
        bar_layout.addWidget(self._make_sep(bar))
        bar_layout.addWidget(self._step_btn)
        bar_layout.addWidget(self._auto_btn)
        bar_layout.addWidget(self._final_btn)
        bar_layout.addWidget(speed_label)
        bar_layout.addWidget(self._speed_slider)
        bar_layout.addWidget(self._speed_value_label)
        bar_layout.addWidget(self._reset_btn)
        bar_layout.addWidget(self._make_sep(bar))
        bar_layout.addWidget(self._experiment_btn)
        bar_layout.addWidget(self._panel_toggle_btn)

        bar_layout.addSpacing(8)

        self._status_label = QLabel("", bar)
        self._status_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._status_label.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self._status_label.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        bar_layout.addWidget(self._status_label, 1)

        root.addWidget(bar)

    def _make_sep(self, parent: QWidget) -> QFrame:
        sep = QFrame(parent)
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFixedHeight(20)
        sep.setStyleSheet("color: #243247;")
        return sep

    def load_task(self, task_type: TaskType) -> None:
        """Загружает космическую сцену, стратегию и меню для выбранного задания."""
        self.stop_auto()
        self._experiment_btn.setChecked(False)
        self._experiment_overlay.hide()

        if self._side_panel is not None:
            self._stage_layout.removeWidget(self._side_panel)
            self._side_panel.deleteLater()
            self._side_panel = None

        self._current_task_type = task_type
        spec = TASK_BY_TYPE[task_type]

        old_scene = self._current_scene
        scene = spec.scene_cls(self)
        self._current_scene = scene
        self._view.setScene(scene)
        scene.statusChanged.connect(self._on_scene_status_changed)
        scene.strategyChanged.connect(self._sync_bar_strategy)
        if old_scene is not None:
            old_scene.deleteLater()

        options = scene.strategy_options()
        self._strategy_combo.blockSignals(True)
        self._strategy_combo.clear()
        for label, key in options:
            self._strategy_combo.addItem(label, key)
        has_strat = bool(options)
        self._strategy_sep.setVisible(has_strat)
        self._strategy_label.setVisible(has_strat)
        self._strategy_combo.setVisible(has_strat)
        if has_strat:
            idx = self._strategy_combo.findData(scene.current_strategy())
            if idx >= 0:
                self._strategy_combo.setCurrentIndex(idx)
        self._strategy_combo.blockSignals(False)

        side_panel = scene.create_control_panel(self._stage)
        if side_panel is not None:
            self._side_panel = side_panel
            self._stage_layout.addWidget(side_panel)
            exp_sig = getattr(side_panel, "experimentRequested", None)
            if exp_sig is not None:
                exp_sig.connect(lambda: self._experiment_btn.setChecked(True))
            self._panel_toggle_btn.blockSignals(True)
            self._panel_toggle_btn.setChecked(True)
            self._panel_toggle_btn.blockSignals(False)
            self._panel_toggle_btn.show()
        else:
            self._panel_toggle_btn.hide()

        status = scene.reset_visualization()
        self._set_status(status)

    def _on_bar_strategy_changed(self) -> None:
        if self._current_scene is None:
            return
        key = self._strategy_combo.currentData()
        if isinstance(key, str) and key:
            self.stop_auto()
            self._current_scene.set_strategy(key)

    def _sync_bar_strategy(self, key: str) -> None:
        idx = self._strategy_combo.findData(key)
        if idx >= 0 and self._strategy_combo.currentIndex() != idx:
            self._strategy_combo.blockSignals(True)
            self._strategy_combo.setCurrentIndex(idx)
            self._strategy_combo.blockSignals(False)

    def _on_scene_status_changed(self, text: str) -> None:
        self.stop_auto()
        self._set_status(text)

    def _on_panel_toggled(self, checked: bool) -> None:
        if self._side_panel is not None:
            self._side_panel.setVisible(checked)
        if self._experiment_overlay.isVisible():
            QTimer.singleShot(0, self._position_overlay)

    def stop_auto(self) -> None:
        self._auto_timer.stop()
        if self._auto_btn.isChecked():
            self._auto_btn.blockSignals(True)
            self._auto_btn.setChecked(False)
            self._auto_btn.blockSignals(False)

    def _set_status(self, text: str) -> None:
        single_line = " ".join(text.splitlines()).strip()
        self._status_label.setText(single_line)
        self._status_label.setToolTip(single_line)

    def _on_back(self) -> None:
        self.stop_auto()
        self._experiment_btn.setChecked(False)
        self._experiment_overlay.hide()
        self.backRequested.emit()

    def _on_step(self) -> None:
        if self._current_scene is None:
            return
        has_more, status = self._current_scene.step_forward()
        self._set_status(status)
        if not has_more:
            self.stop_auto()

    def _on_final(self) -> None:
        if self._current_scene is None:
            return
        self.stop_auto()
        status = self._current_scene.step_to_end()
        self._set_status(status)

    def _on_auto_step(self) -> None:
        self._on_step()

    def _on_auto_toggled(self, checked: bool) -> None:
        if checked:
            if self._current_scene is not None:
                if self._current_scene.is_at_end():
                    self._current_scene.reset_visualization()
                has_more, status = self._current_scene.step_forward()
                self._set_status(status)
                if has_more:
                    self._auto_timer.start()
                else:
                    self.stop_auto()
        else:
            self._auto_timer.stop()

    def _on_speed_changed(self, value: int) -> None:
        idx = max(0, min(len(self.SPEED_INTERVALS_MS) - 1, value))
        self._auto_timer.setInterval(self.SPEED_INTERVALS_MS[idx])
        self._speed_value_label.setText(self.SPEED_LABELS[idx])

    def _on_reset(self) -> None:
        self.stop_auto()
        if self._current_scene is not None:
            status = self._current_scene.reset_visualization()
            self._set_status(status)

    def _on_experiment_toggled(self, checked: bool) -> None:
        if checked:
            self._position_overlay()
            self._experiment_overlay.show_for_task(self._current_task_type)
        else:
            self._experiment_overlay.hide()

    def _on_overlay_closed(self) -> None:
        self._experiment_btn.blockSignals(True)
        self._experiment_btn.setChecked(False)
        self._experiment_btn.blockSignals(False)

    def _position_overlay(self) -> None:
        area = self._view.geometry()
        if not area.isValid() or area.width() < 200:
            area = self._stage.rect()
        margin_x = max(24, int(area.width() * 0.05))
        margin_y = max(20, int(area.height() * 0.05))
        w = max(360, area.width() - margin_x * 2)
        h = max(300, area.height() - margin_y * 2)
        self._experiment_overlay.setGeometry(area.x() + margin_x, area.y() + margin_y, w, h)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if self._experiment_overlay.isVisible():
            self._position_overlay()
