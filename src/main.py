"""Точка входа интерфейса «Внутри спутника»: QMainWindow, QStackedWidget и переходы."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

# Поддержка запуска как `python3 src/main.py`, так и `python3 -m src.main`
if __package__ in (None, ""):
    _REPO_ROOT = str(Path(__file__).resolve().parent.parent)
    if _REPO_ROOT not in sys.path:
        sys.path.insert(0, _REPO_ROOT)

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSequentialAnimationGroup
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedLayout, QStackedWidget, QWidget

from src.core.problem import TaskType
from src.ui.cabin import CabinScreen
from src.ui.styles import DARK_POPUP_STYLESHEET, build_dark_palette
from src.ui.visualization import VisualizationScreen


class SatelliteWindow(QMainWindow):
    """Главное окно приложения «Внутри спутника»."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Внутри спутника")
        self.resize(1120, 720)
        self.setMinimumSize(860, 560)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyle("Fusion")
            app.setPalette(build_dark_palette())
            app.setStyleSheet(DARK_POPUP_STYLESHEET)
        self.setStyleSheet("QMainWindow { background-color: #050811; }")

        self.stack = QStackedWidget(self)
        self.setCentralWidget(self.stack)

        self.cabin_screen = CabinScreen(self.stack)
        self.visualization_screen = VisualizationScreen(self.stack)

        self.stack.addWidget(self.cabin_screen)
        self.stack.addWidget(self.visualization_screen)
        self.stack.setCurrentWidget(self.cabin_screen)

        self._transition_group: Optional[QSequentialAnimationGroup] = None
        self._return_anim: Optional[QPropertyAnimation] = None

        self.cabin_screen.taskSelected.connect(self._start_flyout_transition)
        self.visualization_screen.backRequested.connect(self._return_to_cabin)

    def _stacked_layout(self) -> QStackedLayout:
        layout = self.stack.layout()
        assert isinstance(layout, QStackedLayout)
        return layout

    def _start_flyout_transition(self, task_type_str: str) -> None:
        task_type: TaskType = task_type_str  # type: ignore[assignment]
        self.visualization_screen.load_task(task_type)

        # Показываем сцену космоса позади отсека, чтобы при вылете она плавно проявилась
        stacked_layout = self._stacked_layout()
        stacked_layout.setStackingMode(QStackedLayout.StackingMode.StackAll)
        self.visualization_screen.show()
        self.cabin_screen.show()
        self.cabin_screen.raise_()

        if self._transition_group is not None:
            self._transition_group.stop()
            self._transition_group.deleteLater()

        zoom_anim = QPropertyAnimation(self.cabin_screen, b"portholeScale")
        zoom_anim.setDuration(550)
        zoom_anim.setStartValue(1.0)
        zoom_anim.setEndValue(4.4)
        zoom_anim.setEasingCurve(QEasingCurve.Type.InCubic)

        fade_anim = QPropertyAnimation(self.cabin_screen, b"cabinOpacity")
        fade_anim.setDuration(450)
        fade_anim.setStartValue(1.0)
        fade_anim.setEndValue(0.0)
        fade_anim.setEasingCurve(QEasingCurve.Type.OutQuad)

        group = QSequentialAnimationGroup(self)
        group.addAnimation(zoom_anim)
        group.addAnimation(fade_anim)
        group.finished.connect(self._finish_flyout_transition)
        self._transition_group = group
        group.start()

    def _finish_flyout_transition(self) -> None:
        stacked_layout = self._stacked_layout()
        stacked_layout.setStackingMode(QStackedLayout.StackingMode.StackOne)
        self.stack.setCurrentWidget(self.visualization_screen)
        self.cabin_screen.reset_state()

    def _return_to_cabin(self) -> None:
        if self._transition_group is not None:
            self._transition_group.stop()

        stacked_layout = self._stacked_layout()
        stacked_layout.setStackingMode(QStackedLayout.StackingMode.StackOne)
        self.cabin_screen.reset_state()
        self.cabin_screen.cabinOpacity = 0.0
        self.stack.setCurrentWidget(self.cabin_screen)

        if self._return_anim is not None:
            self._return_anim.stop()
            self._return_anim.deleteLater()

        anim = QPropertyAnimation(self.cabin_screen, b"cabinOpacity", self)
        anim.setDuration(320)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        self._return_anim = anim
        anim.start()


def main() -> int:
    app = QApplication(sys.argv)
    window = SatelliteWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
