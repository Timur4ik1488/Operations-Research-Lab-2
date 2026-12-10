"""Экран 1: Детализированный отсек управления (салон спутника) с рукой космонавта, бумажкой экипажа и 4 кнопками."""

from __future__ import annotations

import math
import random
from typing import Optional

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
)

from src.methods import TASK_SPECS, TaskSpec


class SatelliteButton(QWidget):
    """Физическая кнопка пульта спутника с винтами, окантовкой, вдавливанием и светодиодом."""

    clicked = Signal(str)
    hoveredChanged = Signal(object, bool)
    pressedChanged = Signal(object, bool)

    def __init__(self, spec: TaskSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.spec = spec
        self._hover_progress = 0.0
        self._press_progress = 0.0
        self._dim_progress = 0.0
        self._led_flash = 0.0
        self._flyout_fade = 0.0
        self._is_pressed = False

        self.setMinimumSize(210, 82)
        self.setMaximumHeight(94)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)

        self._hover_anim = QPropertyAnimation(self, b"hoverProgress", self)
        self._hover_anim.setDuration(160)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutQuad)

        self._press_anim = QPropertyAnimation(self, b"pressProgress", self)
        self._press_anim.setDuration(90)
        self._press_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._dim_anim = QPropertyAnimation(self, b"dimProgress", self)
        self._dim_anim.setDuration(170)
        self._dim_anim.setEasingCurve(QEasingCurve.Type.OutQuad)

        self._flash_anim = QPropertyAnimation(self, b"ledFlash", self)
        self._flash_anim.setDuration(320)
        self._flash_anim.setEasingCurve(QEasingCurve.Type.OutQuad)

    def _get_hover_progress(self) -> float:
        return self._hover_progress

    def _set_hover_progress(self, value: float) -> None:
        self._hover_progress = value
        self.update()

    hoverProgress = Property(float, _get_hover_progress, _set_hover_progress)

    def _get_press_progress(self) -> float:
        return self._press_progress

    def _set_press_progress(self, value: float) -> None:
        self._press_progress = value
        self.update()

    pressProgress = Property(float, _get_press_progress, _set_press_progress)

    def _get_dim_progress(self) -> float:
        return self._dim_progress

    def _set_dim_progress(self, value: float) -> None:
        self._dim_progress = value
        self.update()

    dimProgress = Property(float, _get_dim_progress, _set_dim_progress)

    def _get_led_flash(self) -> float:
        return self._led_flash

    def _set_led_flash(self, value: float) -> None:
        self._led_flash = value
        self.update()

    ledFlash = Property(float, _get_led_flash, _set_led_flash)

    def set_dimmed(self, dimmed: bool) -> None:
        self._dim_anim.stop()
        self._dim_anim.setStartValue(self._dim_progress)
        self._dim_anim.setEndValue(1.0 if dimmed else 0.0)
        self._dim_anim.start()

    def trigger_flash(self) -> None:
        self._flash_anim.stop()
        self._flash_anim.setStartValue(1.0)
        self._flash_anim.setEndValue(0.0)
        self._flash_anim.start()

    def reset_visual_state(self) -> None:
        self._is_pressed = False
        self._hover_progress = 0.0
        self._press_progress = 0.0
        self._dim_progress = 0.0
        self._led_flash = 0.0
        self._flyout_fade = 0.0
        self.update()

    def set_flyout_fade(self, fade: float) -> None:
        self._flyout_fade = max(0.0, min(1.0, fade))
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_progress)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()
        self.hoveredChanged.emit(self, True)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_progress)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        self.hoveredChanged.emit(self, False)
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self._is_pressed = True
            self._press_anim.stop()
            self._press_anim.setStartValue(self._press_progress)
            self._press_anim.setEndValue(1.0)
            self._press_anim.start()
            self.trigger_flash()
            self.pressedChanged.emit(self, True)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            was_pressed = self._is_pressed
            self._is_pressed = False
            self._press_anim.stop()
            self._press_anim.setStartValue(self._press_progress)
            self._press_anim.setEndValue(0.0)
            self._press_anim.start()
            self.pressedChanged.emit(self, False)
            if was_pressed and self.rect().contains(event.position().toPoint()):
                self.clicked.emit(self.spec.task_type)
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        if self._flyout_fade >= 0.99:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        if self._flyout_fade > 0.001:
            painter.setOpacity(1.0 - self._flyout_fade)

        outer = QRectF(self.rect()).adjusted(2.0, 2.0, -2.0, -2.0)

        mount_grad = QLinearGradient(outer.topLeft(), outer.bottomLeft())
        mount_grad.setColorAt(0.0, QColor("#2a2e35"))
        mount_grad.setColorAt(0.5, QColor("#1b1e23"))
        mount_grad.setColorAt(1.0, QColor("#111317"))
        painter.setBrush(mount_grad)
        painter.setPen(QPen(QColor("#3f454f"), 1.2))
        painter.drawRoundedRect(outer, 5.0, 5.0)

        for sx, sy in (
            (outer.left() + 6.5, outer.top() + 6.5),
            (outer.right() - 6.5, outer.top() + 6.5),
            (outer.left() + 6.5, outer.bottom() - 6.5),
            (outer.right() - 6.5, outer.bottom() - 6.5),
        ):
            painter.setBrush(QColor("#383e47"))
            painter.setPen(QPen(QColor("#0a0c0e"), 0.9))
            painter.drawEllipse(QPointF(sx, sy), 2.3, 2.3)
            painter.setPen(QPen(QColor("#6b7280"), 0.7))
            painter.drawLine(QPointF(sx - 1.2, sy - 1.2), QPointF(sx + 1.2, sy + 1.2))

        socket = outer.adjusted(10.0, 6.5, -10.0, -6.5)
        painter.setBrush(QColor("#060709"))
        painter.setPen(QPen(QColor("#2c313a"), 1.0))
        painter.drawRoundedRect(socket, 4.0, 4.0)

        shadow_offset = 3.5 * (1.0 - self._press_progress)
        if shadow_offset > 0.25:
            s_rect = socket.adjusted(2.0, 2.0 + shadow_offset, -2.0, -1.0 + shadow_offset)
            painter.setBrush(QColor(0, 0, 0, 185))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(s_rect, 3.5, 3.5)

        dy = 3.0 * self._press_progress
        dx = 0.7 * self._press_progress
        key_rect = socket.adjusted(2.0 + dx, 1.5 + dy, -2.0 + dx, -3.5 + dy)

        if self._hover_progress > 0.02 or self._led_flash > 0.02:
            glow_alpha = int(75 * self._hover_progress + 95 * self._led_flash)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(74, 222, 128, min(220, glow_alpha)), 2.8))
            painter.drawRoundedRect(key_rect.adjusted(-1.0, -1.0, 1.0, 1.0), 4.0, 4.0)

        top_c = QColor("#2f343c").lighter(100 + int(18 * self._hover_progress))
        bot_c = QColor("#1b1f25").lighter(100 + int(12 * self._hover_progress))
        if self._press_progress > 0.1:
            top_c = top_c.darker(100 + int(18 * self._press_progress))
            bot_c = bot_c.darker(100 + int(12 * self._press_progress))

        key_grad = QLinearGradient(key_rect.topLeft(), key_rect.bottomLeft())
        key_grad.setColorAt(0.0, top_c)
        key_grad.setColorAt(1.0, bot_c)

        border_color = QColor(
            78 + int(45 * self._hover_progress),
            84 + int(110 * self._hover_progress),
            94 + int(40 * self._hover_progress),
        )
        painter.setBrush(key_grad)
        painter.setPen(QPen(border_color, 1.2))
        painter.drawRoundedRect(key_rect, 3.5, 3.5)

        bevel_alpha = max(14, 82 - int(55 * self._press_progress) + int(40 * self._hover_progress))
        painter.setPen(QPen(QColor(210, 216, 224, bevel_alpha), 1.0))
        painter.drawLine(
            QPointF(key_rect.left() + 4.0, key_rect.top() + 1.3),
            QPointF(key_rect.right() - 4.0, key_rect.top() + 1.3),
        )
        painter.setPen(QPen(QColor(8, 10, 12, 180), 1.0))
        painter.drawLine(
            QPointF(key_rect.left() + 4.0, key_rect.bottom() - 1.0),
            QPointF(key_rect.right() - 4.0, key_rect.bottom() - 1.0),
        )

        strip_rect = QRectF(key_rect.left() + 6.0, key_rect.top() + 9.0, 3.0, key_rect.height() - 18.0)
        strip_alpha = 95 + int(135 * self._hover_progress + 120 * self._led_flash)
        painter.setBrush(QColor(74, 222, 128, min(255, strip_alpha)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(strip_rect, 1.2, 1.2)

        led_center = QPointF(key_rect.right() - 17.0, key_rect.top() + 16.0)
        led_intensity = min(1.0, 0.40 + 0.45 * self._hover_progress + 0.9 * self._led_flash)

        halo_r = 10.5 + 12.0 * self._led_flash + 4.0 * self._hover_progress
        halo = QRadialGradient(led_center, halo_r)
        halo.setColorAt(0.0, QColor(74, 222, 128, int(205 * led_intensity)))
        halo.setColorAt(0.55, QColor(34, 197, 94, int(80 * led_intensity)))
        halo.setColorAt(1.0, QColor(34, 197, 94, 0))
        painter.setBrush(halo)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(led_center, halo_r, halo_r)

        painter.setBrush(QColor("#090c10"))
        painter.setPen(QPen(QColor("#4b5563"), 1.0))
        painter.drawEllipse(led_center, 5.0, 5.0)

        core_grad = QRadialGradient(led_center + QPointF(-1.0, -1.0), 4.2)
        if self._led_flash > 0.2:
            core_grad.setColorAt(0.0, QColor("#f0fdf4"))
            core_grad.setColorAt(0.55, QColor("#4ade80"))
            core_grad.setColorAt(1.0, QColor("#16a34a"))
        else:
            core_grad.setColorAt(0.0, QColor("#bbf7d0") if self._hover_progress > 0.4 else QColor("#86efac"))
            core_grad.setColorAt(0.6, QColor("#22c55e"))
            core_grad.setColorAt(1.0, QColor("#14532d"))
        painter.setBrush(core_grad)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(led_center, 3.8, 3.8)

        text_left = key_rect.left() + 16.0
        text_right = key_rect.right() - 30.0
        title_rect = QRectF(text_left, key_rect.top() + 7.0, text_right - text_left, 22.0)
        sub_rect = QRectF(text_left, key_rect.top() + 29.0, text_right - text_left, 22.0)

        title_font = QFont("Monospace", 10, QFont.Weight.Bold)
        title_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.1)
        painter.setFont(title_font)
        painter.setPen(QColor("#f3f4f6") if self._hover_progress > 0.2 else QColor("#d1d5db"))
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.spec.button_title)

        sub_font = QFont("Sans Serif", 9, QFont.Weight.Medium)
        painter.setFont(sub_font)
        painter.setPen(QColor("#86efac") if self._hover_progress > 0.35 else QColor("#9ca3af"))
        painter.drawText(sub_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.spec.subtitle)

        if self._dim_progress > 0.01:
            painter.setBrush(QColor(4, 5, 7, int(155 * self._dim_progress)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(outer, 5.0, 5.0)


class AstronautHandOverlay(QWidget):
    """Прозрачный верхний слой: рука космонавта в перчатке скафандра, выбирающая кнопку."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)

        self._hand_pos = QPointF(920.0, 700.0)
        self._hand_press = 0.0
        self._hand_tilt = 0.0
        self._flyout_fade = 0.0
        self._idle_phase = 0.0
        self._has_initialized = False

        self._pos_anim = QPropertyAnimation(self, b"handPos", self)
        self._pos_anim.setDuration(240)
        self._pos_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._press_anim = QPropertyAnimation(self, b"handPress", self)
        self._press_anim.setDuration(85)
        self._press_anim.setEasingCurve(QEasingCurve.Type.OutQuad)

        self._tilt_anim = QPropertyAnimation(self, b"handTilt", self)
        self._tilt_anim.setDuration(240)
        self._tilt_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _get_hand_pos(self) -> QPointF:
        return self._hand_pos

    def _set_hand_pos(self, value: QPointF) -> None:
        self._hand_pos = value
        self.update()

    handPos = Property(QPointF, _get_hand_pos, _set_hand_pos)

    def _get_hand_press(self) -> float:
        return self._hand_press

    def _set_hand_press(self, value: float) -> None:
        self._hand_press = value
        self.update()

    handPress = Property(float, _get_hand_press, _set_hand_press)

    def _get_hand_tilt(self) -> float:
        return self._hand_tilt

    def _set_hand_tilt(self, value: float) -> None:
        self._hand_tilt = value
        self.update()

    handTilt = Property(float, _get_hand_tilt, _set_hand_tilt)

    def set_flyout_fade(self, fade: float) -> None:
        self._flyout_fade = max(0.0, min(1.0, fade))
        self.update()

    def advance_idle(self, dt: float) -> None:
        self._idle_phase += dt * 1.9
        self.update()

    def rest_point(self) -> QPointF:
        w = max(400.0, float(self.width()))
        h = max(300.0, float(self.height()))
        return QPointF(w * 0.77, h * 0.89)

    def reset_to_rest(self, *, immediate: bool = True) -> None:
        target = self.rest_point()
        self._hand_press = 0.0
        self._flyout_fade = 0.0
        if immediate or not self._has_initialized:
            self._pos_anim.stop()
            self._tilt_anim.stop()
            self._hand_pos = target
            self._hand_tilt = 12.0
            self._has_initialized = True
            self.update()
        else:
            self.move_to(target, tilt_deg=12.0)

    def move_to(self, target: QPointF, *, tilt_deg: float = -16.0) -> None:
        self._has_initialized = True
        self._pos_anim.stop()
        self._pos_anim.setStartValue(self._hand_pos)
        self._pos_anim.setEndValue(target)
        self._pos_anim.start()

        self._tilt_anim.stop()
        self._tilt_anim.setStartValue(self._hand_tilt)
        self._tilt_anim.setEndValue(tilt_deg)
        self._tilt_anim.start()

    def set_pressed(self, pressed: bool) -> None:
        self._press_anim.stop()
        self._press_anim.setStartValue(self._hand_press)
        self._press_anim.setEndValue(1.0 if pressed else 0.0)
        self._press_anim.start()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        if self._flyout_fade >= 0.99:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._flyout_fade > 0.001:
            painter.setOpacity(1.0 - self._flyout_fade)

        # Лёгкое «дыхание» руки в покое
        bob_x = math.sin(self._idle_phase * 0.7) * 2.0
        bob_y = math.cos(self._idle_phase) * 2.5
        press_dy = 4.5 * self._hand_press
        press_dx = 1.5 * self._hand_press

        tip = QPointF(
            self._hand_pos.x() + bob_x + press_dx,
            self._hand_pos.y() + bob_y + press_dy,
        )

        painter.save()
        painter.translate(tip)
        painter.rotate(self._hand_tilt)

        # Тень от перчатки и предплечья на консоли
        shadow_shift = 9.0 * (1.0 - 0.55 * self._hand_press)
        painter.save()
        painter.translate(shadow_shift, shadow_shift + 4.0)
        self._draw_hand_geometry(painter, shadow_only=True)
        painter.restore()

        # Основная перчатка и рукав скафандра
        self._draw_hand_geometry(painter, shadow_only=False)
        painter.restore()

    def _draw_hand_geometry(self, painter: QPainter, *, shadow_only: bool) -> None:
        # Координата (0, 0) — кончик указательного пальца; кисть и рукав уходят вниз-вправо
        sleeve_poly = QPolygonF(
            [
                QPointF(30.0, 92.0),
                QPointF(108.0, 88.0),
                QPointF(146.0, 260.0),
                QPointF(54.0, 275.0),
            ]
        )
        palm_path = QPainterPath()
        palm_path.moveTo(4.0, 42.0)
        palm_path.cubicTo(22.0, 32.0, 62.0, 34.0, 74.0, 48.0)
        palm_path.cubicTo(88.0, 64.0, 92.0, 82.0, 90.0, 94.0)
        palm_path.lineTo(32.0, 96.0)
        palm_path.cubicTo(16.0, 86.0, 2.0, 66.0, 4.0, 42.0)

        index_finger = QPainterPath()
        index_finger.moveTo(-7.0, 4.0)
        index_finger.cubicTo(-8.0, -5.0, 7.0, -6.0, 9.0, 4.0)
        index_finger.lineTo(15.0, 48.0)
        index_finger.lineTo(-2.0, 50.0)
        index_finger.closeSubpath()

        thumb_finger = QPainterPath()
        thumb_finger.moveTo(-2.0, 52.0)
        thumb_finger.cubicTo(-18.0, 46.0, -24.0, 60.0, -12.0, 72.0)
        thumb_finger.lineTo(14.0, 82.0)
        thumb_finger.lineTo(16.0, 58.0)
        thumb_finger.closeSubpath()

        if shadow_only:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, 115))
            painter.drawPolygon(sleeve_poly)
            painter.drawPath(palm_path)
            painter.drawPath(index_finger)
            painter.drawPath(thumb_finger)
            return

        # 1. Рукав скафандра (ребристая белая/светло-серая ткань)
        sleeve_grad = QLinearGradient(25.0, 130.0, 130.0, 130.0)
        sleeve_grad.setColorAt(0.0, QColor("#e2e6ed"))
        sleeve_grad.setColorAt(0.55, QColor("#bcc3ce"))
        sleeve_grad.setColorAt(1.0, QColor("#727a87"))
        painter.setBrush(sleeve_grad)
        painter.setPen(QPen(QColor("#4b525e"), 1.3))
        painter.drawPolygon(sleeve_poly)

        # Поперечные складки ткани и красная/синяя нашивка скафандра на рукаве
        painter.setPen(QPen(QColor(75, 82, 94, 135), 1.4))
        for ry in (116.0, 134.0, 152.0, 170.0, 188.0, 208.0):
            dx = (ry - 90.0) * 0.16
            painter.drawLine(QPointF(34.0 + dx, ry), QPointF(108.0 + dx, ry - 4.0))
        painter.setBrush(QColor("#b91c1c"))
        painter.setPen(QPen(QColor("#f3f4f6"), 0.8))
        painter.drawRoundedRect(QRectF(72.0, 140.0, 24.0, 12.0), 2.0, 2.0)

        # 2. Металлическое стыковочное кольцо запястья (синий анодированный алюминий)
        wrist_rect = QRectF(26.0, 86.0, 84.0, 16.0)
        wrist_grad = QLinearGradient(wrist_rect.left(), 0, wrist_rect.right(), 0)
        wrist_grad.setColorAt(0.0, QColor("#1e3a8a"))
        wrist_grad.setColorAt(0.35, QColor("#3b82f6"))
        wrist_grad.setColorAt(0.75, QColor("#1d4ed8"))
        wrist_grad.setColorAt(1.0, QColor("#0f172a"))
        painter.setBrush(wrist_grad)
        painter.setPen(QPen(QColor("#93c5fd"), 1.0))
        painter.drawRoundedRect(wrist_rect, 4.0, 4.0)

        # Рифление кольца запястья
        painter.setPen(QPen(QColor(15, 23, 42, 160), 1.0))
        for kx in range(34, 104, 7):
            painter.drawLine(QPointF(kx, 88.0), QPointF(kx, 100.0))

        # 3. Кисть перчатки (плотная светло-серая защитная обшивка + тёмные накладки)
        palm_grad = QLinearGradient(8.0, 42.0, 86.0, 84.0)
        palm_grad.setColorAt(0.0, QColor("#dde2ea"))
        palm_grad.setColorAt(0.65, QColor("#aeb6c4"))
        palm_grad.setColorAt(1.0, QColor("#6b7280"))
        painter.setBrush(palm_grad)
        painter.setPen(QPen(QColor("#3f4652"), 1.3))
        painter.drawPath(palm_path)

        # Тёмная термонакладка на тыльной стороне ладони
        pad_poly = QPolygonF(
            [
                QPointF(18.0, 50.0),
                QPointF(62.0, 50.0),
                QPointF(72.0, 74.0),
                QPointF(24.0, 76.0),
            ]
        )
        painter.setBrush(QColor("#2c323b"))
        painter.setPen(QPen(QColor("#525864"), 1.0))
        painter.drawPolygon(pad_poly)

        # Большой палец (слева)
        thumb_grad = QLinearGradient(-18.0, 50.0, 14.0, 72.0)
        thumb_grad.setColorAt(0.0, QColor("#d1d5db"))
        thumb_grad.setColorAt(1.0, QColor("#6b7280"))
        painter.setBrush(thumb_grad)
        painter.setPen(QPen(QColor("#374151"), 1.2))
        painter.drawPath(thumb_finger)

        # Согнутые средний, безымянный и мизинец справа от указательного
        for idx, (fx, fy, fw, fh) in enumerate(
            (
                (18.0, 26.0, 17.0, 28.0),
                (37.0, 31.0, 16.0, 26.0),
                (55.0, 37.0, 15.0, 24.0),
            )
        ):
            fg = QLinearGradient(fx, fy, fx + fw, fy + fh)
            fg.setColorAt(0.0, QColor("#cfd5de"))
            fg.setColorAt(1.0, QColor("#6b7280"))
            painter.setBrush(fg)
            painter.setPen(QPen(QColor("#374151"), 1.2))
            painter.drawRoundedRect(QRectF(fx, fy, fw, fh), 6.0, 6.0)
            # Шов сгиба сустава
            painter.setPen(QPen(QColor("#4b5563"), 0.9))
            painter.drawLine(QPointF(fx + 3.0, fy + 10.0), QPointF(fx + fw - 3.0, fy + 10.0))

        # Вытянутый указательный палец (кончик в (0, 0))
        idx_grad = QLinearGradient(-6.0, 16.0, 12.0, 16.0)
        idx_grad.setColorAt(0.0, QColor("#e5e7eb"))
        idx_grad.setColorAt(0.65, QColor("#b6becb"))
        idx_grad.setColorAt(1.0, QColor("#7c8594"))
        painter.setBrush(idx_grad)
        painter.setPen(QPen(QColor("#374151"), 1.2))
        painter.drawPath(index_finger)

        # Тёмный прорезиненный захват на подушечке указательного пальца и складки фаланг
        painter.setBrush(QColor("#272c35"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(1.0, 3.0), 5.0, 5.5)
        painter.setPen(QPen(QColor("#4b5563"), 1.0))
        painter.drawLine(QPointF(-3.0, 19.0), QPointF(9.0, 18.0))
        painter.drawLine(QPointF(-2.0, 32.0), QPointF(11.0, 31.0))


class CabinScreen(QWidget):
    """Главный экран: реальный салон спутника с рукой, бумажкой экипажа, приборами и 4 кнопками."""

    taskSelected = Signal(str)

    _SEG_DIGITS: dict[str, tuple[int, ...]] = {
        "0": (1, 1, 1, 1, 1, 1, 0),
        "1": (0, 1, 1, 0, 0, 0, 0),
        "2": (1, 1, 0, 1, 1, 0, 1),
        "3": (1, 1, 1, 1, 0, 0, 1),
        "4": (0, 1, 1, 0, 0, 1, 1),
        "5": (1, 0, 1, 1, 0, 1, 1),
        "6": (1, 0, 1, 1, 1, 1, 1),
        "7": (1, 1, 1, 0, 0, 0, 0),
        "8": (1, 1, 1, 1, 1, 1, 1),
        "9": (1, 1, 1, 1, 0, 1, 1),
    }

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._porthole_scale = 1.0
        self._cabin_opacity = 1.0
        self._bg_phase = 0.0
        self._is_transitioning = False

        self._opacity_effect = QGraphicsOpacityEffect(self)
        self._opacity_effect.setOpacity(1.0)
        self.setGraphicsEffect(self._opacity_effect)

        rng = random.Random(101)
        self._stars: list[tuple[float, float, float, float, float, bool]] = [
            (
                rng.uniform(-1.0, 1.0),
                rng.uniform(-1.0, 1.0),
                rng.uniform(0.7, 2.2),
                rng.uniform(0.0, math.tau),
                rng.uniform(1.0, 3.0),
                rng.random() > 0.87,
            )
            for _ in range(150)
        ]

        self.buttons: list[SatelliteButton] = []
        self._console_container = QWidget(self)
        self._setup_layout()

        self.hand_overlay = AstronautHandOverlay(self)
        self.hand_overlay.raise_()

        self._star_timer = QTimer(self)
        self._star_timer.setInterval(33)
        self._star_timer.timeout.connect(self._on_star_tick)
        self._star_timer.start()

    def _setup_layout(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(60, 20, 60, 20)
        root.setSpacing(0)

        root.addSpacerItem(QSpacerItem(10, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        grid_wrap = QHBoxLayout()
        grid_wrap.addStretch(3)

        grid = QGridLayout(self._console_container)
        grid.setContentsMargins(12, 10, 12, 10)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)

        for idx, spec in enumerate(TASK_SPECS):
            btn = SatelliteButton(spec, self._console_container)
            btn.clicked.connect(self._on_button_clicked)
            btn.hoveredChanged.connect(self._on_button_hovered)
            btn.pressedChanged.connect(self._on_button_pressed)
            self.buttons.append(btn)
            row, col = divmod(idx, 2)
            grid.addWidget(btn, row, col)

        self._console_container.setMaximumWidth(560)
        grid_wrap.addWidget(self._console_container, 5)
        grid_wrap.addStretch(3)

        root.addLayout(grid_wrap)

    def _get_porthole_scale(self) -> float:
        return self._porthole_scale

    def _set_porthole_scale(self, value: float) -> None:
        self._porthole_scale = value
        t = max(0.0, min(1.0, (value - 1.0) / 0.85))
        for btn in self.buttons:
            btn.set_flyout_fade(t)
        self.hand_overlay.set_flyout_fade(t)
        self.update()

    portholeScale = Property(float, _get_porthole_scale, _set_porthole_scale)

    def _get_cabin_opacity(self) -> float:
        return self._cabin_opacity

    def _set_cabin_opacity(self, value: float) -> None:
        self._cabin_opacity = value
        self._opacity_effect.setOpacity(value)

    cabinOpacity = Property(float, _get_cabin_opacity, _set_cabin_opacity)

    def reset_state(self) -> None:
        self._is_transitioning = False
        self._porthole_scale = 1.0
        self._cabin_opacity = 1.0
        self._opacity_effect.setOpacity(1.0)
        self._console_container.setEnabled(True)
        for btn in self.buttons:
            btn.reset_visual_state()
        self.hand_overlay.reset_to_rest(immediate=True)
        self.update()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self.hand_overlay.setGeometry(self.rect())
        self.hand_overlay.raise_()
        if not self._is_transitioning:
            self.hand_overlay.reset_to_rest(immediate=True)

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        self.hand_overlay.setGeometry(self.rect())
        self.hand_overlay.raise_()
        if not self._is_transitioning:
            self.hand_overlay.reset_to_rest(immediate=True)

    def _on_star_tick(self) -> None:
        self._bg_phase += 0.033
        self.hand_overlay.advance_idle(0.033)
        self.update()

    def _button_finger_target(self, btn: SatelliteButton) -> tuple[QPointF, float]:
        local_pt = QPoint(int(btn.width() * 0.68), int(btn.height() * 0.72))
        mapped = btn.mapTo(self, local_pt)
        is_left_col = btn in (self.buttons[0], self.buttons[2])
        tilt = -22.0 if is_left_col else -14.0
        return QPointF(float(mapped.x()), float(mapped.y())), tilt

    def _on_button_hovered(self, source: object, entered: bool) -> None:
        if self._is_transitioning:
            return
        for btn in self.buttons:
            btn.set_dimmed(btn is not source if entered else False)
        if entered and isinstance(source, SatelliteButton):
            target, tilt = self._button_finger_target(source)
            self.hand_overlay.move_to(target, tilt_deg=tilt)
        elif not entered:
            self.hand_overlay.move_to(self.hand_overlay.rest_point(), tilt_deg=12.0)

    def _on_button_pressed(self, source: object, pressed: bool) -> None:
        if self._is_transitioning:
            return
        self.hand_overlay.set_pressed(pressed)

    def _on_button_clicked(self, task_type: str) -> None:
        if self._is_transitioning:
            return
        self._is_transitioning = True
        self._console_container.setEnabled(False)
        for btn in self.buttons:
            btn.set_dimmed(False)
        self.taskSelected.emit(task_type)

    def _porthole_geometry(self) -> tuple[QPointF, float]:
        w = float(self.width())
        h = float(self.height())
        console_top = float(self._console_container.y()) if self._console_container.y() > 0 else h * 0.65
        upper_top = 40.0
        available_h = max(175.0, console_top - upper_top - 28.0)
        radius = max(78.0, min(w * 0.145, available_h * 0.43))
        center = QPointF(w * 0.5, upper_top + available_h * 0.5)
        return center, radius

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        w = float(self.width())
        h = float(self.height())
        center, radius = self._porthole_geometry()

        painter.save()
        if self._porthole_scale > 1.001:
            painter.translate(center)
            painter.scale(self._porthole_scale, self._porthole_scale)
            painter.translate(-center)

        self._paint_cockpit_salon(painter, w, h, center, radius)
        self._paint_porthole(painter, center, radius)
        painter.restore()

    def _paint_cockpit_salon(
        self,
        painter: QPainter,
        w: float,
        h: float,
        center: QPointF,
        radius: float,
    ) -> None:
        bg = QLinearGradient(0.0, 0.0, 0.0, h)
        bg.setColorAt(0.0, QColor("#121418"))
        bg.setColorAt(0.50, QColor("#252930"))
        bg.setColorAt(0.56, QColor("#101216"))
        bg.setColorAt(1.0, QColor("#1c2026"))
        painter.fillRect(QRectF(0.0, 0.0, w, h), bg)

        side_top_x = max(56.0, w * 0.068)
        side_bot_x = max(38.0, w * 0.045)
        ceil_y = 38.0

        # Потолочная переборка с панелью верхних сигнализаторов и заклёпками
        ceiling = QPolygonF([QPointF(0, 0), QPointF(w, 0), QPointF(w - side_top_x, ceil_y), QPointF(side_top_x, ceil_y)])
        ceil_grad = QLinearGradient(0, 0, 0, ceil_y)
        ceil_grad.setColorAt(0.0, QColor("#0b0c0f"))
        ceil_grad.setColorAt(1.0, QColor("#2a2f38"))
        painter.setBrush(ceil_grad)
        painter.setPen(QPen(QColor("#3d434d"), 1.0))
        painter.drawPolygon(ceiling)
        self._paint_overhead_annunciators(painter, w, ceil_y)

        # Косые боковые стенки кокпита
        left_wall = QPolygonF([QPointF(0, 0), QPointF(side_top_x, ceil_y), QPointF(side_bot_x, h), QPointF(0, h)])
        right_wall = QPolygonF([QPointF(w, 0), QPointF(w - side_top_x, ceil_y), QPointF(w - side_bot_x, h), QPointF(w, h)])
        wall_l = QLinearGradient(0, 0, side_top_x, 0)
        wall_l.setColorAt(0.0, QColor("#1e2228"))
        wall_l.setColorAt(0.75, QColor("#2b3038"))
        wall_l.setColorAt(1.0, QColor("#0d0f12"))
        wall_r = QLinearGradient(w, 0, w - side_top_x, 0)
        wall_r.setColorAt(0.0, QColor("#1e2228"))
        wall_r.setColorAt(0.75, QColor("#2b3038"))
        wall_r.setColorAt(1.0, QColor("#0d0f12"))

        painter.setPen(QPen(QColor("#383e47"), 1.2))
        painter.setBrush(wall_l)
        painter.drawPolygon(left_wall)
        painter.setBrush(wall_r)
        painter.drawPolygon(right_wall)

        # Вентиляционные решётки, кабель-каналы, витой шланг гарнитуры и поручни на боковых стенах
        self._paint_side_walls_hardware(painter, w, h, side_top_x, ceil_y)

        # Верхняя приборная стена
        console_rect = self._console_container.geometry()
        deck_y = max(center.y() + radius + 24.0, float(console_rect.top()) - 20.0 if console_rect.isValid() else h * 0.62)
        upper_top = ceil_y + 8.0
        upper_h = max(130.0, deck_y - upper_top - 10.0)

        inner_left = side_top_x + 12.0
        inner_right = w - side_top_x - 12.0
        port_left = center.x() - radius - 28.0
        port_right = center.x() + radius + 28.0

        left_span = port_left - inner_left
        right_span = inner_right - port_right

        if left_span > 200.0:
            aux_w = min(145.0, left_span * 0.36)
            mfd_w = left_span - aux_w - 10.0
            self._paint_aux_pod(painter, QRectF(inner_left, upper_top, aux_w, upper_h), is_left=True)
            self._paint_mfd_unit(painter, QRectF(inner_left + aux_w + 10.0, upper_top, mfd_w, upper_h), kind="resources")
        elif left_span > 95.0:
            self._paint_mfd_unit(painter, QRectF(inner_left, upper_top, left_span, upper_h), kind="resources")

        mfd_r_rect: Optional[QRectF] = None
        if right_span > 200.0:
            aux_w = min(145.0, right_span * 0.36)
            mfd_w = right_span - aux_w - 10.0
            mfd_r_rect = QRectF(port_right, upper_top, mfd_w, upper_h)
            aux_r = QRectF(port_right + mfd_w + 10.0, upper_top, aux_w, upper_h)
            self._paint_mfd_unit(painter, mfd_r_rect, kind="schematic")
            self._paint_aux_pod(painter, aux_r, is_left=False)
        elif right_span > 95.0:
            mfd_r_rect = QRectF(port_right, upper_top, right_span, upper_h)
            self._paint_mfd_unit(painter, mfd_r_rect, kind="schematic")

        # Панель вокруг иллюминатора с силовыми угловыми косынками
        port_plate = QRectF(port_left + 4.0, upper_top, (port_right - port_left) - 8.0, upper_h)
        plate_grad = QLinearGradient(port_plate.topLeft(), port_plate.bottomLeft())
        plate_grad.setColorAt(0.0, QColor("#242830"))
        plate_grad.setColorAt(1.0, QColor("#14171c"))
        painter.setBrush(plate_grad)
        painter.setPen(QPen(QColor("#3c424d"), 1.2))
        painter.drawRoundedRect(port_plate, 6.0, 6.0)
        self._paint_corner_screws(painter, port_plate, inset=8.0)

        # Козырёк приборной панели с алюминиевыми заклёпками и табличкой
        shelf_l = side_bot_x + 4.0
        shelf_r = w - side_bot_x - 4.0
        shelf_h = 20.0
        shelf_poly = QPolygonF(
            [
                QPointF(inner_left - 6.0, deck_y - 2.0),
                QPointF(inner_right + 6.0, deck_y - 2.0),
                QPointF(shelf_r, deck_y + shelf_h),
                QPointF(shelf_l, deck_y + shelf_h),
            ]
        )
        shelf_grad = QLinearGradient(0, deck_y - 2.0, 0, deck_y + shelf_h)
        shelf_grad.setColorAt(0.0, QColor("#434954"))
        shelf_grad.setColorAt(0.45, QColor("#2b3038"))
        shelf_grad.setColorAt(1.0, QColor("#121519"))
        painter.setBrush(shelf_grad)
        painter.setPen(QPen(QColor("#525966"), 1.1))
        painter.drawPolygon(shelf_poly)

        # Металлические бирки/накладки на козырьке
        for px in (center.x() - 190.0, center.x() + 145.0):
            if px > shelf_l + 20.0 and px + 45.0 < shelf_r - 20.0:
                plaque = QRectF(px, deck_y + 4.0, 44.0, 10.0)
                painter.setBrush(QColor("#1f242b"))
                painter.setPen(QPen(QColor("#6b7280"), 0.8))
                painter.drawRoundedRect(plaque, 1.5, 1.5)

        ao_grad = QLinearGradient(0, deck_y + shelf_h, 0, deck_y + shelf_h + 22.0)
        ao_grad.setColorAt(0.0, QColor(0, 0, 0, 175))
        ao_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(QRectF(shelf_l, deck_y + shelf_h, shelf_r - shelf_l, 22.0), ao_grad)

        # Бумажка со списком экипажа (приклеена скотчем на правый край панели/МФД)
        if mfd_r_rect is not None and mfd_r_rect.width() > 110.0:
            note_w = min(152.0, mfd_r_rect.width() * 0.72)
            note_h = 104.0
            note_rect = QRectF(
                mfd_r_rect.right() - note_w + 10.0,
                deck_y - note_h + 12.0,
                note_w,
                note_h,
            )
            self._paint_crew_paper_note(painter, note_rect)

        # Нижняя наклонная консоль
        if console_rect.isValid() and console_rect.width() > 20:
            bay = QRectF(console_rect).adjusted(-8.0, -4.0, 8.0, 6.0)
            bay_grad = QLinearGradient(bay.topLeft(), bay.bottomLeft())
            bay_grad.setColorAt(0.0, QColor("#1b1f26"))
            bay_grad.setColorAt(1.0, QColor("#0e1014"))
            painter.setBrush(bay_grad)
            painter.setPen(QPen(QColor("#414854"), 1.3))
            painter.drawRoundedRect(bay, 6.0, 6.0)
            self._paint_corner_screws(painter, bay, inset=6.0)

            self._paint_hazard_strip(painter, QRectF(bay.left() + 14.0, bay.top() - 3.0, 58.0, 5.0))
            self._paint_hazard_strip(painter, QRectF(bay.right() - 72.0, bay.top() - 3.0, 58.0, 5.0))

            wing_top = deck_y + shelf_h + 6.0
            wing_h = max(90.0, h - wing_top - 10.0)
            left_wing_w = bay.left() - shelf_l - 14.0
            right_wing_w = shelf_r - bay.right() - 14.0

            if left_wing_w > 90.0:
                self._paint_left_console_wing(painter, QRectF(shelf_l + 6.0, wing_top, left_wing_w, wing_h))
            if right_wing_w > 90.0:
                self._paint_right_console_wing(painter, QRectF(bay.right() + 8.0, wing_top, right_wing_w, wing_h))

    def _paint_overhead_annunciators(self, painter: QPainter, w: float, ceil_y: float) -> None:
        # Верхние индикаторы состояния систем и заклёпки потолочной балки
        tags = (
            ("PWR", QColor("#22c55e")),
            ("BUS", QColor("#22c55e")),
            ("NAV", QColor("#38bdf8")),
            ("COM", QColor("#22c55e")),
            ("O2", QColor("#eab308")),
        )
        total_w = len(tags) * 44.0
        start_x = w * 0.5 - total_w * 0.5
        font = QFont("Monospace", 7, QFont.Weight.Bold)
        painter.setFont(font)
        for idx, (label, col) in enumerate(tags):
            r = QRectF(start_x + idx * 44.0, 10.0, 38.0, 16.0)
            painter.setBrush(QColor("#0a0c10"))
            painter.setPen(QPen(QColor("#3f4550"), 0.9))
            painter.drawRoundedRect(r, 2.0, 2.0)
            painter.setBrush(QColor(col.red(), col.green(), col.blue(), 40))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRect(r.adjusted(2.0, 2.0, -2.0, -2.0))
            painter.setPen(col)
            painter.drawText(r, Qt.AlignmentFlag.AlignCenter, label)

    def _paint_side_walls_hardware(
        self,
        painter: QPainter,
        w: float,
        h: float,
        side_top_x: float,
        ceil_y: float,
    ) -> None:
        for is_left in (True, False):
            wx = side_top_x * 0.58 if is_left else w - side_top_x * 0.58
            # Кабель-канал вдоль стенки
            painter.setPen(QPen(QColor("#111317"), 4.2))
            painter.drawLine(QPointF(wx, ceil_y + 18.0), QPointF(wx, h - 36.0))
            painter.setPen(QPen(QColor("#4b525e"), 1.2))
            painter.drawLine(QPointF(wx - 1.5, ceil_y + 18.0), QPointF(wx - 1.5, h - 36.0))

            # Поручень космонавта
            hx = side_top_x * 0.28 if is_left else w - side_top_x * 0.28
            hy1, hy2 = h * 0.30, h * 0.48
            painter.setPen(QPen(QColor("#111317"), 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(hx + 1.5, hy1), QPointF(hx + 1.5, hy2))
            painter.setPen(QPen(QColor("#6b7280"), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(hx, hy1), QPointF(hx, hy2))

            # Вентиляционная решётка вверху боковой стены
            vx = (side_top_x * 0.16) if is_left else (w - side_top_x * 0.46)
            vent = QRectF(vx, ceil_y + 42.0, side_top_x * 0.30, 44.0)
            painter.setBrush(QColor("#0d0f12"))
            painter.setPen(QPen(QColor("#383e47"), 0.9))
            painter.drawRoundedRect(vent, 2.0, 2.0)
            painter.setPen(QPen(QColor("#2c323b"), 1.2))
            for k in range(1, 6):
                ly = vent.top() + vent.height() * (k / 6.0)
                painter.drawLine(QPointF(vent.left() + 3.0, ly), QPointF(vent.right() - 3.0, ly))

        # Витой провод переговорной гарнитуры слева
        cord = QPainterPath()
        cx0 = side_top_x * 0.42
        cy0 = h * 0.56
        cord.moveTo(cx0, cy0)
        for i in range(1, 13):
            cy = cy0 + i * 11.0
            cx = cx0 + (7.0 if i % 2 == 0 else -5.0)
            cord.lineTo(cx, cy)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#0a0c0e"), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPath(cord)

    def _paint_crew_paper_note(self, painter: QPainter, rect: QRectF) -> None:
        """Бумажка с составом экипажа, приклеенная малярным скотчем к панели."""
        painter.save()
        center = rect.center()
        painter.translate(center)
        painter.rotate(-3.6)
        local = QRectF(-rect.width() * 0.5, -rect.height() * 0.5, rect.width(), rect.height())

        # Тень под бумажным листком
        painter.setBrush(QColor(0, 0, 0, 145))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(local.translated(4.0, 5.0), 2.0, 2.0)

        # Бумажный листок (слегка состаренная кремовая бумага)
        paper_grad = QLinearGradient(local.topLeft(), local.bottomRight())
        paper_grad.setColorAt(0.0, QColor("#efe8d5"))
        paper_grad.setColorAt(1.0, QColor("#ddd2b8"))
        painter.setBrush(paper_grad)
        painter.setPen(QPen(QColor("#b8ab8e"), 1.0))
        painter.drawRoundedRect(local, 1.5, 1.5)

        # Тетрадные линии и красное поле слева
        painter.setPen(QPen(QColor(100, 135, 185, 75), 0.7))
        for i in range(1, 6):
            ly = local.top() + 20.0 + i * 15.5
            if ly < local.bottom() - 4.0:
                painter.drawLine(QPointF(local.left() + 4.0, ly), QPointF(local.right() - 4.0, ly))
        painter.setPen(QPen(QColor(210, 80, 80, 110), 0.8))
        painter.drawLine(QPointF(local.left() + 16.0, local.top() + 3.0), QPointF(local.left() + 16.0, local.bottom() - 3.0))

        # Заголовок и список экипажа чернилами
        hdr_font = QFont("Monospace", 7, QFont.Weight.Bold)
        painter.setFont(hdr_font)
        painter.setPen(QColor("#1e293b"))
        painter.drawText(
            QRectF(local.left() + 20.0, local.top() + 6.0, local.width() - 24.0, 14.0),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            "ЭКИПАЖ · ВПР31",
        )

        crew_font = QFont("Monospace", 7, QFont.Weight.DemiBold)
        painter.setFont(crew_font)
        crew = (
            "1. Лебедев",
            "2. Мимоход",
            "3. Сарана",
            "4. Кириченко",
        )
        for idx, member in enumerate(crew):
            ry = local.top() + 22.0 + idx * 15.5
            # Маленькая синяя галочка слева
            painter.setPen(QPen(QColor("#1d4ed8"), 1.1))
            painter.drawPolyline(
                QPolygonF(
                    [
                        QPointF(local.left() + 6.0, ry + 7.0),
                        QPointF(local.left() + 8.5, ry + 10.0),
                        QPointF(local.left() + 13.0, ry + 4.0),
                    ]
                )
            )
            painter.setPen(QColor("#0f172a"))
            painter.drawText(
                QRectF(local.left() + 20.0, ry, local.width() - 24.0, 14.0),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                member,
            )

        # Две полоски полупрозрачного малярного скотча сверху
        for tx, rot in ((local.left() + 16.0, -14.0), (local.right() - 42.0, 11.0)):
            painter.save()
            painter.translate(tx + 13.0, local.top() + 1.0)
            painter.rotate(rot)
            painter.setBrush(QColor(225, 206, 155, 195))
            painter.setPen(QPen(QColor(175, 155, 110, 145), 0.7))
            painter.drawRect(QRectF(-14.0, -5.0, 28.0, 10.0))
            painter.restore()

        painter.restore()

    def _paint_aux_pod(self, painter: QPainter, rect: QRectF, *, is_left: bool) -> None:
        split_y = rect.top() + rect.height() * 0.54
        top_box = QRectF(rect.left(), rect.top(), rect.width(), split_y - rect.top() - 6.0)
        bot_box = QRectF(rect.left(), split_y + 2.0, rect.width(), rect.bottom() - split_y - 2.0)

        for box in (top_box, bot_box):
            painter.setBrush(QColor("#171a20"))
            painter.setPen(QPen(QColor("#383e47"), 1.1))
            painter.drawRoundedRect(box, 4.0, 4.0)
            self._paint_corner_screws(painter, box, inset=5.0)

        scr = top_box.adjusted(8.0, 10.0, -8.0, -8.0)
        painter.setBrush(QColor("#07090c"))
        painter.setPen(QPen(QColor("#282d35"), 1.0))
        painter.drawRect(scr)

        cols = 4
        col_w = max(8.0, (scr.width() - 16.0) / cols)
        vals = (0.85, 0.72, 0.90, 0.62) if is_left else (0.58, 0.88, 0.74, 0.94)
        for i in range(cols):
            cx = scr.left() + 8.0 + i * col_w
            track = QRectF(cx + 2.0, scr.top() + 8.0, col_w - 6.0, scr.height() - 16.0)
            painter.setBrush(QColor("#11151b"))
            painter.setPen(QPen(QColor("#333a45"), 0.8))
            painter.drawRect(track)
            painter.setPen(QPen(QColor("#6b7280"), 0.8))
            for t in range(1, 5):
                ty = track.top() + track.height() * (t / 5.0)
                painter.drawLine(QPointF(track.left(), ty), QPointF(track.left() + 4.0, ty))
            fill_h = (track.height() - 2.0) * vals[i]
            bar_col = QColor("#22c55e") if i % 2 == 0 else QColor("#f59e0b")
            painter.setBrush(bar_col)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRect(QRectF(track.left() + 2.0, track.bottom() - fill_h - 1.0, track.width() - 4.0, fill_h))

        lcd_h = (bot_box.height() - 18.0) * 0.5
        if lcd_h >= 20.0:
            nums = ("00.0", "01.4") if is_left else ("04.2", "178.6")
            for idx, txt in enumerate(nums):
                lcd = QRectF(bot_box.left() + 9.0, bot_box.top() + 7.0 + idx * (lcd_h + 4.0), bot_box.width() - 18.0, lcd_h)
                painter.setBrush(QColor("#06080a"))
                painter.setPen(QPen(QColor("#2f3540"), 1.0))
                painter.drawRect(lcd)
                self._paint_seven_seg(painter, lcd.adjusted(6.0, 4.0, -6.0, -4.0), txt)

    def _paint_seven_seg(self, painter: QPainter, rect: QRectF, text: str) -> None:
        chars = [c for c in text if c != "."]
        if not chars:
            return
        step_w = rect.width() / max(1, len(chars))
        dw = min(step_w * 0.68, rect.height() * 0.52)
        dh = rect.height() * 0.86
        y0 = rect.center().y() - dh * 0.5
        seg_col = QColor("#e5e7eb")
        dim_col = QColor(45, 52, 62, 110)

        x_cursor = rect.right() - len(chars) * step_w + (step_w - dw) * 0.5
        for ch in text:
            if ch == ".":
                painter.setBrush(seg_col)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(QPointF(x_cursor - 3.5, y0 + dh - 2.0), 1.6, 1.6)
                continue
            mask = self._SEG_DIGITS.get(ch, (0, 0, 0, 0, 0, 0, 0))
            t = 1.8
            segs = (
                QRectF(x_cursor + t, y0, dw - 2 * t, t),
                QRectF(x_cursor + dw - t, y0 + t, t, dh * 0.5 - 1.5 * t),
                QRectF(x_cursor + dw - t, y0 + dh * 0.5 + 0.5 * t, t, dh * 0.5 - 1.5 * t),
                QRectF(x_cursor + t, y0 + dh - t, dw - 2 * t, t),
                QRectF(x_cursor, y0 + dh * 0.5 + 0.5 * t, t, dh * 0.5 - 1.5 * t),
                QRectF(x_cursor, y0 + t, t, dh * 0.5 - 1.5 * t),
                QRectF(x_cursor + t, y0 + dh * 0.5 - t * 0.5, dw - 2 * t, t),
            )
            painter.setPen(Qt.PenStyle.NoPen)
            for on, sr in zip(mask, segs):
                painter.setBrush(seg_col if on else dim_col)
                painter.drawRoundedRect(sr, 0.8, 0.8)
            x_cursor += step_w

    def _paint_mfd_unit(self, painter: QPainter, rect: QRectF, *, kind: str) -> None:
        mfd_grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        mfd_grad.setColorAt(0.0, QColor("#2a2f37"))
        mfd_grad.setColorAt(1.0, QColor("#181b20"))
        painter.setBrush(mfd_grad)
        painter.setPen(QPen(QColor("#434954"), 1.3))
        painter.drawRoundedRect(rect, 5.0, 5.0)
        self._paint_corner_screws(painter, rect, inset=5.0)

        self._paint_mfd_perimeter_buttons(painter, rect)

        scr = rect.adjusted(18.0, 22.0, -18.0, -22.0)
        painter.setBrush(QColor("#050709"))
        painter.setPen(QPen(QColor("#2c323b"), 1.1))
        painter.drawRoundedRect(scr, 3.0, 3.0)

        if scr.width() < 55.0 or scr.height() < 55.0:
            return

        painter.setPen(QPen(QColor(34, 197, 94, 28), 0.7))
        for i in range(1, 7):
            y = scr.top() + scr.height() * (i / 7.0)
            painter.drawLine(QPointF(scr.left() + 4, y), QPointF(scr.right() - 4, y))
        for i in range(1, 6):
            x = scr.left() + scr.width() * (i / 6.0)
            painter.drawLine(QPointF(x, scr.top() + 4), QPointF(x, scr.bottom() - 4))

        if kind == "resources":
            painter.setBrush(QColor("#0e2b1d"))
            painter.setPen(QPen(QColor("#22c55e"), 0.8))
            painter.drawRect(QRectF(scr.left() + 6, scr.top() + 6, scr.width() - 12, 10))
            bar_ratios = (0.88, 0.64, 0.92, 0.48)
            for idx, ratio in enumerate(bar_ratios):
                by = scr.top() + 24.0 + idx * 14.0
                if by + 10.0 > scr.center().y():
                    break
                bw = scr.width() - 20.0
                painter.setBrush(QColor("#0e141b"))
                painter.setPen(QPen(QColor("#2a3542"), 0.7))
                painter.drawRect(QRectF(scr.left() + 10, by, bw, 8))
                painter.setBrush(QColor("#22c55e") if idx != 3 else QColor("#eab308"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRect(QRectF(scr.left() + 11, by + 1, (bw - 2) * ratio, 6))

            oc = QPointF(scr.center().x(), scr.top() + scr.height() * 0.70)
            orad = min(scr.width() * 0.36, scr.height() * 0.22)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#38bdf8"), 1.1))
            painter.drawEllipse(oc, orad, orad * 0.62)
            painter.setPen(QPen(QColor("#4ade80"), 1.0, Qt.PenStyle.DashLine))
            painter.drawEllipse(oc, orad * 0.68, orad * 0.42)
            painter.setBrush(QColor("#0284c7"))
            painter.setPen(QPen(QColor("#7dd3fc"), 0.8))
            painter.drawEllipse(oc, 5.5, 5.5)
            ang = self._bg_phase * 0.9
            painter.setBrush(QColor("#4ade80"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(oc.x() + math.cos(ang) * orad, oc.y() + math.sin(ang) * orad * 0.62), 2.8, 2.8)
        else:
            cx, cy = scr.center().x(), scr.center().y() - 18.0
            s = min(scr.width(), scr.height()) * 0.27
            painter.setBrush(QColor(34, 197, 94, 38))
            painter.setPen(QPen(QColor("#4ade80"), 1.1))
            painter.drawRect(QRectF(cx - s * 0.55, cy - s * 0.45, s * 1.1, s * 1.0))
            cone = QPolygonF(
                [
                    QPointF(cx - s * 0.42, cy - s * 0.45),
                    QPointF(cx - s * 0.16, cy - s * 0.92),
                    QPointF(cx + s * 0.16, cy - s * 0.92),
                    QPointF(cx + s * 0.42, cy - s * 0.45),
                ]
            )
            painter.drawPolygon(cone)
            painter.setPen(QPen(QColor(226, 232, 240, 125), 0.7))
            for k in range(-2, 3):
                painter.drawLine(QPointF(cx + k * s * 0.22, cy - s * 0.45), QPointF(cx + k * s * 0.22, cy + s * 0.55))
                painter.drawLine(QPointF(cx - s * 0.55, cy + k * s * 0.20), QPointF(cx + s * 0.55, cy + k * s * 0.20))
            painter.setBrush(QColor(148, 163, 184, 55))
            painter.setPen(QPen(QColor("#cbd5e1"), 0.9))
            painter.drawRect(QRectF(cx - s * 0.38, cy + s * 0.55, s * 0.28, s * 0.26))
            painter.drawRect(QRectF(cx + s * 0.10, cy + s * 0.55, s * 0.28, s * 0.26))

    def _paint_mfd_perimeter_buttons(self, painter: QPainter, rect: QRectF) -> None:
        h_count = max(4, min(8, int((rect.width() - 30.0) / 22.0)))
        span_x = rect.width() - 36.0
        for i in range(h_count):
            t = i / max(1, h_count - 1)
            bx = rect.left() + 18.0 + t * span_x - 5.5
            for by in (rect.top() + 5.0, rect.bottom() - 14.0):
                painter.setBrush(QColor("#14171d"))
                painter.setPen(QPen(QColor("#4b525e"), 0.8))
                painter.drawRoundedRect(QRectF(bx, by, 11.0, 9.0), 1.5, 1.5)
                painter.setBrush(QColor("#cbd5e1"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRect(QRectF(bx + 3.5, by + 3.0, 4.0, 3.0))

        v_count = max(3, min(6, int((rect.height() - 48.0) / 28.0)))
        span_y = rect.height() - 56.0
        for i in range(v_count):
            t = i / max(1, v_count - 1)
            by = rect.top() + 28.0 + t * span_y - 5.0
            for bx in (rect.left() + 4.0, rect.right() - 13.0):
                painter.setBrush(QColor("#14171d"))
                painter.setPen(QPen(QColor("#4b525e"), 0.8))
                painter.drawRoundedRect(QRectF(bx, by, 9.0, 10.0), 1.5, 1.5)
                painter.setBrush(QColor("#9ca3af"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRect(QRectF(bx + 3.0, by + 3.5, 3.0, 3.0))

    def _paint_left_console_wing(self, painter: QPainter, rect: QRectF) -> None:
        painter.setBrush(QColor("#171a20"))
        painter.setPen(QPen(QColor("#383e47"), 1.2))
        painter.drawRoundedRect(rect, 6.0, 6.0)
        self._paint_corner_screws(painter, rect, inset=5.0)

        left_zone_w = rect.width()
        if rect.width() > 210.0:
            ball_size = min(rect.height() - 24.0, rect.width() * 0.42)
            ball_box = QRectF(rect.right() - ball_size - 12.0, rect.center().y() - ball_size * 0.5, ball_size, ball_size)
            self._paint_navball(painter, ball_box)
            left_zone_w = ball_box.left() - rect.left() - 8.0

        if left_zone_w > 70.0:
            cols = 4 if left_zone_w > 110.0 else 3
            kw = min(22.0, (left_zone_w - 22.0) / cols)
            for r in range(2):
                for c in range(cols):
                    kx = rect.left() + 12.0 + c * (kw + 4.0)
                    ky = rect.top() + 12.0 + r * 20.0
                    painter.setBrush(QColor("#232830"))
                    painter.setPen(QPen(QColor("#4b525e"), 0.9))
                    painter.drawRoundedRect(QRectF(kx, ky, kw, 15.0), 2.0, 2.0)
                    if r == 0 and c == 0:
                        painter.setBrush(QColor("#22c55e"))
                        painter.setPen(Qt.PenStyle.NoPen)
                        painter.drawRect(QRectF(kx + 3.0, ky + 3.0, kw - 6.0, 3.0))

            slider_top = rect.top() + 58.0
            slider_h = rect.bottom() - slider_top - 12.0
            if slider_h > 36.0:
                for i in range(2):
                    sx = rect.left() + 16.0 + i * 24.0
                    slot = QRectF(sx, slider_top, 8.0, slider_h)
                    painter.setBrush(QColor("#07080a"))
                    painter.setPen(QPen(QColor("#383e47"), 0.8))
                    painter.drawRect(slot)
                    for t in range(5):
                        ty = slot.top() + slot.height() * (t / 4.0)
                        painter.drawLine(QPointF(slot.right() + 2, ty), QPointF(slot.right() + 5, ty))
                    knob_y = slot.top() + slider_h * (0.28 if i == 0 else 0.65)
                    painter.setBrush(QColor("#4b5563"))
                    painter.setPen(QPen(QColor("#9ca3af"), 0.8))
                    painter.drawRoundedRect(QRectF(sx - 4.0, knob_y - 4.0, 16.0, 8.0), 1.5, 1.5)

                if left_zone_w > 95.0:
                    kc = QPointF(rect.left() + min(left_zone_w - 26.0, 92.0), slider_top + slider_h * 0.5)
                    self._paint_rotary_dial(painter, kc, 16.0, angle=-0.7)

    def _paint_right_console_wing(self, painter: QPainter, rect: QRectF) -> None:
        painter.setBrush(QColor("#171a20"))
        painter.setPen(QPen(QColor("#383e47"), 1.2))
        painter.drawRoundedRect(rect, 6.0, 6.0)
        self._paint_corner_screws(painter, rect, inset=5.0)

        # Защищённый красный предохранительный тумблер слева сверху
        guard_x = rect.left() + 14.0
        guard_r = QRectF(guard_x, rect.top() + 14.0, 22.0, 34.0)
        if guard_r.right() < rect.right() - 60.0:
            painter.setBrush(QColor("#7f1d1d"))
            painter.setPen(QPen(QColor("#ef4444"), 1.0))
            painter.drawRoundedRect(guard_r, 3.0, 3.0)
            painter.setBrush(QColor("#dc2626"))
            painter.drawRoundedRect(guard_r.adjusted(3.0, 3.0, -3.0, -10.0), 2.0, 2.0)

        # Ряд тумблеров со скобами
        switch_start_x = guard_x + 38.0
        switch_cols = 3 if rect.width() > 160.0 else 2
        for i in range(switch_cols):
            sx = switch_start_x + i * 24.0
            if sx + 12.0 > rect.right() - 10.0:
                break
            sy = rect.top() + 22.0
            painter.setBrush(QColor("#22c55e") if i != 1 else QColor("#eab308"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(sx, sy - 8.0), 2.3, 2.3)
            painter.setBrush(QColor("#0a0c0f"))
            painter.setPen(QPen(QColor("#525864"), 1.0))
            painter.drawRoundedRect(QRectF(sx - 6.5, sy, 13.0, 24.0), 2.0, 2.0)
            painter.setPen(QPen(QColor("#9ca3af"), 1.1))
            painter.drawLine(QPointF(sx - 6.5, sy + 6.0), QPointF(sx + 6.5, sy + 6.0))
            painter.setBrush(QColor("#d1d5db"))
            painter.drawEllipse(QPointF(sx, sy + (9.0 if i % 2 == 0 else 18.0)), 3.0, 3.0)

        # Аналоговый манометр и поворотный селектор снизу
        bot_y = rect.top() + 66.0
        if bot_y + 38.0 < rect.bottom():
            self._paint_rotary_dial(painter, QPointF(rect.left() + 34.0, bot_y + 20.0), 16.0, angle=0.6)
            gauge_x = rect.left() + 80.0
            if gauge_x + 28.0 < rect.right() - 12.0:
                gc = QPointF(gauge_x, bot_y + 20.0)
                self._paint_analog_gauge(painter, gc, 17.0, angle=-0.9)

            tile_x = gauge_x + 30.0
            if tile_x + 34.0 < rect.right() - 10.0:
                tw = rect.right() - 12.0 - tile_x
                for r in range(3):
                    ty = bot_y + r * 14.0
                    if ty + 11.0 > rect.bottom() - 8.0:
                        break
                    lit = r != 1
                    painter.setBrush(QColor("#14532d") if lit else QColor("#0d1014"))
                    painter.setPen(QPen(QColor("#22c55e") if lit else QColor("#303640"), 0.8))
                    painter.drawRoundedRect(QRectF(tile_x, ty, tw, 10.0), 1.5, 1.5)

    def _paint_analog_gauge(self, painter: QPainter, c: QPointF, r: float, *, angle: float) -> None:
        painter.setBrush(QColor("#07090c"))
        painter.setPen(QPen(QColor("#525864"), 1.3))
        painter.drawEllipse(c, r, r)
        painter.setPen(QPen(QColor("#94a3b8"), 0.9))
        for i in range(7):
            a = math.radians(-200 + i * 36)
            painter.drawLine(
                QPointF(c.x() + math.cos(a) * (r * 0.68), c.y() + math.sin(a) * (r * 0.68)),
                QPointF(c.x() + math.cos(a) * (r * 0.88), c.y() + math.sin(a) * (r * 0.88)),
            )
        painter.setPen(QPen(QColor("#f97316"), 1.6))
        painter.drawLine(c, QPointF(c.x() + math.cos(angle) * r * 0.72, c.y() + math.sin(angle) * r * 0.72))
        painter.setBrush(QColor("#cbd5e1"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(c, 2.2, 2.2)

    def _paint_navball(self, painter: QPainter, box: QRectF) -> None:
        painter.setBrush(QColor("#07090c"))
        painter.setPen(QPen(QColor("#3c434e"), 1.1))
        painter.drawRoundedRect(box, 5.0, 5.0)
        c = box.center()
        r = min(box.width(), box.height()) * 0.40

        clip = QPainterPath()
        clip.addEllipse(c, r, r)
        painter.save()
        painter.setClipPath(clip)
        sky = QLinearGradient(c.x(), c.y() - r, c.x(), c.y())
        sky.setColorAt(0.0, QColor("#0c4a6e"))
        sky.setColorAt(1.0, QColor("#0284c7"))
        gnd = QLinearGradient(c.x(), c.y(), c.x(), c.y() + r)
        gnd.setColorAt(0.0, QColor("#7c2d12"))
        gnd.setColorAt(1.0, QColor("#291206"))
        painter.fillRect(QRectF(c.x() - r, c.y() - r, r * 2.0, r), sky)
        painter.fillRect(QRectF(c.x() - r, c.y(), r * 2.0, r), gnd)
        painter.setPen(QPen(QColor("#f8fafc"), 1.4))
        painter.drawLine(QPointF(c.x() - r, c.y()), QPointF(c.x() + r, c.y()))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(248, 250, 252, 90), 0.8))
        painter.drawEllipse(c, r * 0.52, r)
        for off in (-0.34, -0.66, 0.34, 0.66):
            py = c.y() + r * off
            pw = r * (0.42 if abs(off) < 0.5 else 0.25)
            painter.drawLine(QPointF(c.x() - pw, py), QPointF(c.x() + pw, py))
        painter.restore()

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#6b7280"), 1.5))
        painter.drawEllipse(c, r, r)
        painter.setPen(QPen(QColor("#4ade80"), 1.6))
        painter.drawLine(QPointF(c.x() - 9, c.y()), QPointF(c.x() + 9, c.y()))
        painter.drawLine(QPointF(c.x(), c.y() - 5), QPointF(c.x(), c.y() + 5))

    def _paint_rotary_dial(self, painter: QPainter, c: QPointF, r: float, *, angle: float) -> None:
        painter.setPen(QPen(QColor("#6b7280"), 1.0))
        for i in range(9):
            a = math.radians(-210 + i * 30)
            painter.drawLine(
                QPointF(c.x() + math.cos(a) * (r + 2.0), c.y() + math.sin(a) * (r + 2.0)),
                QPointF(c.x() + math.cos(a) * (r + 5.0), c.y() + math.sin(a) * (r + 5.0)),
            )
        painter.setBrush(QColor("#0a0c10"))
        painter.setPen(QPen(QColor("#4b5563"), 1.1))
        painter.drawEllipse(c, r, r)
        painter.setBrush(QColor("#2c323b"))
        painter.drawEllipse(c, r * 0.72, r * 0.72)
        painter.setPen(QPen(QColor("#e5e7eb"), 2.0))
        painter.drawLine(c, QPointF(c.x() + math.cos(angle) * r * 0.68, c.y() + math.sin(angle) * r * 0.68))

    def _paint_corner_screws(self, painter: QPainter, rect: QRectF, *, inset: float = 6.0) -> None:
        painter.setBrush(QColor("#2f353f"))
        painter.setPen(QPen(QColor("#0a0c0e"), 0.8))
        for sx, sy in (
            (rect.left() + inset, rect.top() + inset),
            (rect.right() - inset, rect.top() + inset),
            (rect.left() + inset, rect.bottom() - inset),
            (rect.right() - inset, rect.bottom() - inset),
        ):
            painter.drawEllipse(QPointF(sx, sy), 2.0, 2.0)

    def _paint_hazard_strip(self, painter: QPainter, rect: QRectF) -> None:
        clip = QPainterPath()
        clip.addRoundedRect(rect, 1.5, 1.5)
        painter.save()
        painter.setClipPath(clip)
        painter.fillRect(rect, QColor("#111317"))
        painter.setBrush(QColor("#eab308"))
        painter.setPen(Qt.PenStyle.NoPen)
        x = rect.left() - 10.0
        while x < rect.right() + 10.0:
            stripe = QPolygonF(
                [
                    QPointF(x, rect.bottom()),
                    QPointF(x + 5.0, rect.bottom()),
                    QPointF(x + 10.0, rect.top()),
                    QPointF(x + 5.0, rect.top()),
                ]
            )
            painter.drawPolygon(stripe)
            x += 11.0
        painter.restore()

    def _paint_porthole(self, painter: QPainter, center: QPointF, radius: float) -> None:
        bezel_r = radius + 18.0
        bezel_grad = QLinearGradient(
            QPointF(center.x() - bezel_r, center.y() - bezel_r),
            QPointF(center.x() + bezel_r, center.y() + bezel_r),
        )
        bezel_grad.setColorAt(0.0, QColor("#434954"))
        bezel_grad.setColorAt(0.5, QColor("#22262e"))
        bezel_grad.setColorAt(1.0, QColor("#0d0f13"))
        painter.setBrush(bezel_grad)
        painter.setPen(QPen(QColor("#525864"), 1.5))
        painter.drawEllipse(center, bezel_r, bezel_r)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#090b0e"), 2.5))
        painter.drawEllipse(center, radius + 4.0, radius + 4.0)

        painter.setBrush(QColor("#2c313a"))
        painter.setPen(QPen(QColor("#6b7280"), 0.8))
        for i in range(16):
            ang = math.radians(i * 22.5)
            bx = center.x() + math.cos(ang) * (radius + 11.0)
            by = center.y() + math.sin(ang) * (radius + 11.0)
            painter.drawEllipse(QPointF(bx, by), 2.1, 2.1)

        clip = QPainterPath()
        clip.addEllipse(center, radius, radius)
        painter.save()
        painter.setClipPath(clip)

        space_grad = QRadialGradient(center + QPointF(-radius * 0.25, -radius * 0.35), radius * 1.45)
        space_grad.setColorAt(0.0, QColor("#081224"))
        space_grad.setColorAt(1.0, QColor("#020408"))
        painter.fillRect(
            QRectF(center.x() - radius, center.y() - radius, radius * 2.0, radius * 2.0),
            space_grad,
        )

        for nx, ny, sz, phase, spd, bright in self._stars:
            sx = center.x() + nx * radius * 0.96
            sy = center.y() + ny * radius * 0.96
            alpha = 85 + int(165 * (0.5 + 0.5 * math.sin(phase + self._bg_phase * spd)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(232, 242, 255, alpha))
            painter.drawEllipse(QPointF(sx, sy), sz, sz)
            if bright:
                painter.setPen(QPen(QColor(200, 230, 255, alpha // 2), 0.85))
                painter.drawLine(QPointF(sx - sz * 2.1, sy), QPointF(sx + sz * 2.1, sy))
                painter.drawLine(QPointF(sx, sy - sz * 2.1), QPointF(sx, sy + sz * 2.1))

        earth_r = radius * 1.55
        earth_c = QPointF(center.x() + radius * 0.14, center.y() + radius * 1.66)

        atmo = QRadialGradient(earth_c, earth_r * 1.12)
        atmo.setColorAt(0.84, QColor(56, 189, 248, 0))
        atmo.setColorAt(0.91, QColor(96, 165, 250, 155))
        atmo.setColorAt(0.97, QColor(186, 230, 253, 75))
        atmo.setColorAt(1.0, QColor(56, 189, 248, 0))
        painter.setBrush(atmo)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(earth_c, earth_r * 1.12, earth_r * 1.12)

        earth_grad = QRadialGradient(
            earth_c + QPointF(-earth_r * 0.35, -earth_r * 0.82),
            earth_r * 1.4,
        )
        earth_grad.setColorAt(0.0, QColor("#60a5fa"))
        earth_grad.setColorAt(0.30, QColor("#0284c7"))
        earth_grad.setColorAt(0.68, QColor("#0c4a6e"))
        earth_grad.setColorAt(1.0, QColor("#030a14"))
        painter.setBrush(earth_grad)
        painter.setPen(QPen(QColor(186, 230, 253, 140), 1.2))
        painter.drawEllipse(earth_c, earth_r, earth_r)

        earth_clip = QPainterPath()
        earth_clip.addEllipse(earth_c, earth_r, earth_r)
        painter.save()
        painter.setClipPath(earth_clip)

        painter.setPen(Qt.PenStyle.NoPen)
        land_grad = QRadialGradient(center + QPointF(-radius * 0.15, radius * 0.55), radius * 0.55)
        land_grad.setColorAt(0.0, QColor(110, 150, 115, 115))
        land_grad.setColorAt(0.6, QColor(65, 120, 95, 70))
        land_grad.setColorAt(1.0, QColor(12, 74, 110, 0))
        painter.setBrush(land_grad)
        painter.drawEllipse(center + QPointF(-radius * 0.15, radius * 0.55), radius * 0.55, radius * 0.35)

        for cx, cy, rx, ry, a in (
            (-0.28, 0.38, 0.42, 0.11, 130),
            (0.18, 0.48, 0.46, 0.12, 115),
            (-0.05, 0.64, 0.55, 0.14, 100),
        ):
            cg = QRadialGradient(QPointF(center.x() + radius * cx, center.y() + radius * cy), radius * rx)
            cg.setColorAt(0.0, QColor(248, 250, 252, a))
            cg.setColorAt(0.55, QColor(226, 232, 240, a // 2))
            cg.setColorAt(1.0, QColor(226, 232, 240, 0))
            painter.setBrush(cg)
            painter.drawEllipse(
                QPointF(center.x() + radius * cx, center.y() + radius * cy),
                radius * rx,
                radius * ry,
            )
        painter.restore()

        sat_p = QPointF(center.x() + radius * 0.28, center.y() - radius * 0.24)
        painter.save()
        painter.translate(sat_p)
        painter.rotate(-22.0)
        painter.setBrush(QColor("#1d4ed8"))
        painter.setPen(QPen(QColor("#93c5fd"), 0.8))
        painter.drawRect(QRectF(-20.0, -4.0, 13.0, 8.0))
        painter.drawRect(QRectF(7.0, -4.0, 13.0, 8.0))
        painter.setBrush(QColor("#d97706"))
        painter.setPen(QPen(QColor("#fbbf24"), 0.9))
        painter.drawRoundedRect(QRectF(-5.5, -5.5, 11.0, 11.0), 2.0, 2.0)
        painter.setPen(QPen(QColor("#cbd5e1"), 1.0))
        painter.drawLine(QPointF(0.0, -5.5), QPointF(0.0, -11.0))
        painter.drawArc(QRectF(-4.5, -14.0, 9.0, 6.0), 0, 180 * 16)
        painter.restore()

        painter.setPen(QPen(QColor(28, 32, 38, 175), 2.4))
        painter.drawLine(
            QPointF(center.x() - radius * 0.78, center.y() - radius * 0.64),
            QPointF(center.x() - radius * 0.50, center.y() - radius * 0.38),
        )
        painter.drawLine(
            QPointF(center.x() + radius * 0.78, center.y() - radius * 0.64),
            QPointF(center.x() + radius * 0.50, center.y() - radius * 0.38),
        )

        glass_alpha = max(0, int(18 * (1.0 - min(1.0, (self._porthole_scale - 1.0) / 1.5))))
        if glass_alpha > 0:
            glare = QLinearGradient(
                QPointF(center.x() - radius * 0.75, center.y() - radius * 0.75),
                QPointF(center.x() + radius * 0.15, center.y() + radius * 0.05),
            )
            glare.setColorAt(0.0, QColor(226, 240, 255, glass_alpha))
            glare.setColorAt(0.55, QColor(226, 240, 255, glass_alpha // 3))
            glare.setColorAt(1.0, QColor(226, 240, 255, 0))
            painter.setBrush(glare)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(center, radius, radius)

        painter.restore()

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#0a0c0e"), 3.0))
        painter.drawEllipse(center, radius, radius)
