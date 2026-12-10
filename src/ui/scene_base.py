"""Общая база космической сцены: вершины-спутники, связи-рёбра, перетаскивание и анимации."""

from __future__ import annotations

import math
import random
from typing import Literal, Optional

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QGraphicsItem, QGraphicsScene, QGraphicsView, QStyleOptionGraphicsItem, QWidget

VertexState = Literal["untouched", "queued", "processed"]
EdgeState = Literal["normal", "active", "selected", "dimmed"]
NodeShape = Literal["solar", "antenna", "cylinder", "sphere", "planet", "source", "sink"]
EdgeStyle = Literal["beam", "cable", "corridor", "pipe"]


VERTEX_COLORS: dict[VertexState, tuple[QColor, QColor]] = {
    "untouched": (QColor("#6e7887"), QColor("#3e4654")),
    "queued": (QColor("#ffd166"), QColor("#b88214")),
    "processed": (QColor("#4ade80"), QColor("#15803d")),
}

EDGE_COLORS: dict[EdgeState, QColor] = {
    "normal": QColor(120, 145, 175, 175),
    "active": QColor(255, 209, 102, 235),
    "selected": QColor(74, 222, 128, 245),
    "dimmed": QColor(80, 92, 110, 80),
}


class SpaceEdgeItem(QGraphicsItem):
    """Космическое ребро между двумя вершинами-спутниками."""

    def __init__(
        self,
        u_node: SpaceNodeItem,
        v_node: SpaceNodeItem,
        *,
        directed: bool = False,
        weight: Optional[float] = None,
        style_kind: EdgeStyle = "cable",
        capacity: float = 1.0,
        flow: float = 0.0,
    ) -> None:
        super().__init__()
        self.u_node = u_node
        self.v_node = v_node
        self.directed = directed
        self.weight = weight
        self.style_kind = style_kind
        self.capacity = max(1.0, float(capacity))
        self.flow = max(0.0, float(flow))
        self.state: EdgeState = "normal"
        self.flow_phase: float = 0.0
        self.badge_text: Optional[str] = None

        self.setZValue(1.0)
        self.u_node.attach_edge(self)
        self.v_node.attach_edge(self)
        self.update_geometry()

    def set_state(self, state: EdgeState) -> None:
        if self.state != state:
            self.state = state
            self.update()

    def set_flow(self, flow: float) -> None:
        self.flow = max(0.0, float(flow))
        self.update()

    def set_badge(self, text: Optional[str]) -> None:
        self.badge_text = text
        self.update()

    def advance_flow(self, dt: float) -> None:
        if self.style_kind == "pipe" and (self.flow > 0 or self.state == "active"):
            speed = 0.55 + 0.12 * min(self.flow, 12.0)
            self.flow_phase = (self.flow_phase + dt * speed) % 1.0
            self.update()
        elif self.style_kind in ("beam", "corridor") and self.state in ("active", "selected"):
            self.flow_phase = (self.flow_phase + dt * 0.7) % 1.0
            self.update()

    def update_geometry(self) -> None:
        self.prepareGeometryChange()
        self.update()

    def _endpoints(self) -> tuple[QPointF, QPointF, QPointF, float]:
        p1 = self.u_node.pos()
        p2 = self.v_node.pos()
        dx = p2.x() - p1.x()
        dy = p2.y() - p1.y()
        dist = math.hypot(dx, dy)
        if dist < 1e-3:
            return p1, p2, QPointF(1.0, 0.0), 0.0
        ux, uy = dx / dist, dy / dist
        margin_u = self.u_node.radius + 5.0
        margin_v = self.v_node.radius + 5.0
        if dist <= margin_u + margin_v + 4.0:
            return p1, p2, QPointF(ux, uy), dist
        start = QPointF(p1.x() + ux * margin_u, p1.y() + uy * margin_u)
        end = QPointF(p2.x() - ux * margin_v, p2.y() - uy * margin_v)
        return start, end, QPointF(ux, uy), dist

    def boundingRect(self) -> QRectF:
        p1 = self.u_node.pos()
        p2 = self.v_node.pos()
        pad = 34.0
        return QRectF(p1, p2).normalized().adjusted(-pad, -pad, pad, pad)

    def _base_width(self) -> float:
        if self.style_kind == "pipe":
            cap_width = 4.0 + min(14.0, math.sqrt(self.capacity) * 2.4)
            return cap_width + (2.0 if self.state in ("active", "selected") else 0.0)
        if self.state == "selected":
            return 4.0
        if self.state == "active":
            return 3.4
        if self.state == "dimmed":
            return 1.3
        return 2.1

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: Optional[QWidget] = None,
    ) -> None:
        start, end, unit, dist = self._endpoints()
        if dist < 8.0:
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        color = EDGE_COLORS[self.state]
        width = self._base_width()

        if self.style_kind == "pipe":
            self._paint_pipe(painter, start, end, unit, color, width)
        elif self.style_kind == "beam":
            self._paint_beam(painter, start, end, unit, color, width)
        elif self.style_kind == "corridor":
            self._paint_corridor(painter, start, end, unit, color, width)
        else:
            self._paint_cable(painter, start, end, unit, color, width)

        label = self.badge_text
        if label is None and self.weight is not None:
            label = f"{self.weight:g}"
        if label is not None:
            self._paint_weight_badge(painter, start, end, label)

        painter.restore()

    def _paint_beam(
        self,
        painter: QPainter,
        start: QPointF,
        end: QPointF,
        unit: QPointF,
        color: QColor,
        width: float,
    ) -> None:
        if self.state in ("active", "selected"):
            glow = QColor(color.red(), color.green(), color.blue(), 65)
            painter.setPen(QPen(glow, width + 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(start, end)

        pen = QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(start, end)

        if self.state in ("active", "selected"):
            pulse_pt = QPointF(
                start.x() + (end.x() - start.x()) * self.flow_phase,
                start.y() + (end.y() - start.y()) * self.flow_phase,
            )
            painter.setBrush(QColor(255, 255, 255, 220))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(pulse_pt, 3.2, 3.2)

        if self.directed:
            self._paint_arrow(painter, end, unit, color, size=9.0 + width * 0.7)

    def _paint_cable(
        self,
        painter: QPainter,
        start: QPointF,
        end: QPointF,
        unit: QPointF,
        color: QColor,
        width: float,
    ) -> None:
        outer = QColor(28, 36, 48, 220)
        painter.setPen(QPen(outer, width + 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(start, end)

        if self.state in ("active", "selected"):
            glow = QColor(color.red(), color.green(), color.blue(), 75)
            painter.setPen(QPen(glow, width + 6.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(start, end)

        style = Qt.PenStyle.SolidLine if self.state != "dimmed" else Qt.PenStyle.DashLine
        painter.setPen(QPen(color, width, style, Qt.PenCapStyle.RoundCap))
        painter.drawLine(start, end)

    def _paint_corridor(
        self,
        painter: QPainter,
        start: QPointF,
        end: QPointF,
        unit: QPointF,
        color: QColor,
        width: float,
    ) -> None:
        nx, ny = -unit.y(), unit.x()
        offset = 3.2
        rail_color = QColor(color.red(), color.green(), color.blue(), max(45, color.alpha() // 2))
        painter.setPen(QPen(rail_color, 1.0, Qt.PenStyle.DashLine))
        painter.drawLine(
            QPointF(start.x() + nx * offset, start.y() + ny * offset),
            QPointF(end.x() + nx * offset, end.y() + ny * offset),
        )
        painter.drawLine(
            QPointF(start.x() - nx * offset, start.y() - ny * offset),
            QPointF(end.x() - nx * offset, end.y() - ny * offset),
        )

        if self.state in ("active", "selected"):
            glow = QColor(color.red(), color.green(), color.blue(), 80)
            painter.setPen(QPen(glow, width + 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(start, end)

        painter.setPen(QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(start, end)

        if self.directed:
            self._paint_arrow(painter, end, unit, color, size=8.5 + width * 0.6)

    def _paint_pipe(
        self,
        painter: QPainter,
        start: QPointF,
        end: QPointF,
        unit: QPointF,
        color: QColor,
        width: float,
    ) -> None:
        # Внешний корпус трубы (толщина зависит от пропускной способности)
        shell_color = QColor(34, 46, 64, 215)
        border_color = QColor(100, 130, 165, 160) if self.state == "normal" else color
        painter.setPen(QPen(border_color, width + 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(start, end)
        painter.setPen(QPen(shell_color, max(2.0, width - 0.8), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(start, end)

        # Световой поток внутри трубы
        ratio = min(1.0, self.flow / self.capacity) if self.capacity > 0 else 0.0
        if ratio > 0.0 or self.state == "active":
            inner_width = max(2.2, (width - 2.0) * max(0.32, ratio))
            stream_color = QColor(56, 189, 248, 210) if self.state != "selected" else QColor(74, 222, 128, 230)
            if self.state == "active":
                stream_color = QColor(255, 209, 102, 230)
            painter.setPen(QPen(stream_color, inner_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(start, end)

            # Движущиеся импульсы света внутри трубы
            num_pulses = 3
            painter.setPen(Qt.PenStyle.NoPen)
            for i in range(num_pulses):
                t = (self.flow_phase + i / num_pulses) % 1.0
                pt = QPointF(
                    start.x() + (end.x() - start.x()) * t,
                    start.y() + (end.y() - start.y()) * t,
                )
                r = max(2.2, inner_width * 0.55)
                painter.setBrush(QColor(225, 248, 255, 225))
                painter.drawEllipse(pt, r, r)

        if self.directed:
            self._paint_arrow(painter, end, unit, border_color, size=8.0 + width * 0.45)

    def _paint_arrow(
        self,
        painter: QPainter,
        tip: QPointF,
        unit: QPointF,
        color: QColor,
        size: float = 10.0,
    ) -> None:
        nx, ny = -unit.y(), unit.x()
        back = QPointF(tip.x() - unit.x() * size, tip.y() - unit.y() * size)
        left = QPointF(back.x() + nx * (size * 0.44), back.y() + ny * (size * 0.44))
        right = QPointF(back.x() - nx * (size * 0.44), back.y() - ny * (size * 0.44))
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(QPolygonF([tip, left, right]))

    def _paint_weight_badge(
        self,
        painter: QPainter,
        start: QPointF,
        end: QPointF,
        text: str,
    ) -> None:
        mid = QPointF((start.x() + end.x()) * 0.5, (start.y() + end.y()) * 0.5)
        font = QFont("Monospace", 8, QFont.Weight.Bold)
        painter.setFont(font)
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(text) + 10
        th = fm.height() + 4
        rect = QRectF(mid.x() - tw * 0.5, mid.y() - th * 0.5, tw, th)

        painter.setBrush(QColor(13, 18, 28, 220))
        border = EDGE_COLORS[self.state]
        painter.setPen(QPen(QColor(border.red(), border.green(), border.blue(), 170), 1.0))
        painter.drawRoundedRect(rect, 4.0, 4.0)
        painter.setPen(QColor("#e2e8f0"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)


class SpaceNodeItem(QGraphicsItem):
    """Перетаскиваемая вершина-спутник с медленным вращением и мерцанием."""

    def __init__(
        self,
        vertex_id: int,
        label: str,
        x: float,
        y: float,
        *,
        shape_kind: NodeShape = "solar",
        radius: float = 24.0,
        rotation_speed: Optional[float] = None,
    ) -> None:
        super().__init__()
        self.vertex_id = vertex_id
        self.label = label
        self.shape_kind: NodeShape = shape_kind
        self.radius = radius
        self.state: VertexState = "untouched"
        self.edges: list[SpaceEdgeItem] = []
        self.sublabel: Optional[str] = None

        rng = random.Random(vertex_id * 7919 + 17)
        self.rotation_angle = rng.uniform(0.0, 360.0)
        if rotation_speed is None:
            direction = 1.0 if vertex_id % 2 == 0 else -1.0
            self.rotation_speed = direction * rng.uniform(7.0, 15.0)
        else:
            self.rotation_speed = rotation_speed
        self.twinkle_phase = rng.uniform(0.0, math.tau)

        self.setPos(x, y)
        self.setZValue(3.0)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def attach_edge(self, edge: SpaceEdgeItem) -> None:
        if edge not in self.edges:
            self.edges.append(edge)

    def set_state(self, state: VertexState) -> None:
        if self.state != state:
            self.state = state
            self.update()

    def set_sublabel(self, text: Optional[str]) -> None:
        self.sublabel = text
        self.update()

    def advance_motion(self, dt: float) -> None:
        self.rotation_angle = (self.rotation_angle + self.rotation_speed * dt) % 360.0
        self.twinkle_phase = (self.twinkle_phase + dt * 2.8) % math.tau
        self.update()

    def boundingRect(self) -> QRectF:
        pad = self.radius + 22.0
        return QRectF(-pad, -pad, pad * 2.0, pad * 2.0 + 18.0)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value):  # type: ignore[override]
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            for edge in self.edges:
                edge.update_geometry()
            scene = self.scene()
            if isinstance(scene, SpaceScene):
                scene.on_node_moved(self)
        return super().itemChange(change, value)

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: Optional[QWidget] = None,
    ) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        main_color, dark_color = VERTEX_COLORS[self.state]
        twinkle = 0.5 + 0.5 * math.sin(self.twinkle_phase)

        # Свечение состояния вершины
        aura_alpha = 42 + int(36 * twinkle) if self.state != "untouched" else 22 + int(14 * twinkle)
        aura = QRadialGradient(0.0, 0.0, self.radius + 14.0)
        aura.setColorAt(0.0, QColor(main_color.red(), main_color.green(), main_color.blue(), aura_alpha))
        aura.setColorAt(1.0, QColor(main_color.red(), main_color.green(), main_color.blue(), 0))
        painter.setBrush(aura)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(0.0, 0.0), self.radius + 14.0, self.radius + 14.0)

        # Медленно вращающаяся конструкция спутника/станции
        painter.save()
        painter.rotate(self.rotation_angle)
        self._paint_shape(painter, main_color, dark_color, twinkle)
        painter.restore()

        # Неподвижная подпись вершины
        self._paint_label(painter, main_color)
        painter.restore()

    def _paint_shape(
        self,
        painter: QPainter,
        main_color: QColor,
        dark_color: QColor,
        twinkle: float,
    ) -> None:
        r = self.radius
        beacon_color = QColor(
            min(255, main_color.red() + 60),
            min(255, main_color.green() + 60),
            min(255, main_color.blue() + 60),
            120 + int(135 * twinkle),
        )

        if self.shape_kind == "solar":
            # Солнечные панели слева и справа с ячейками фотоэлементов
            panel_grad = QLinearGradient(-r - 11, -7, -r + 4, 7)
            panel_grad.setColorAt(0.0, QColor("#1d4ed8"))
            panel_grad.setColorAt(1.0, QColor("#0f172a"))
            painter.setBrush(panel_grad)
            painter.setPen(QPen(QColor("#60a5fa"), 1.0))
            painter.drawRoundedRect(QRectF(-r - 11, -7, 14, 14), 2, 2)
            painter.drawRoundedRect(QRectF(r - 3, -7, 14, 14), 2, 2)
            painter.setPen(QPen(QColor(147, 197, 253, 120), 0.7))
            painter.drawLine(QPointF(-r - 4, -7), QPointF(-r - 4, 7))
            painter.drawLine(QPointF(r + 4, -7), QPointF(r + 4, 7))
            painter.setPen(QPen(main_color, 1.2))
            painter.drawLine(QPointF(-r + 3, 0), QPointF(r - 3, 0))

            poly = QPolygonF()
            for i in range(6):
                a = math.radians(i * 60)
                poly.append(QPointF(math.cos(a) * (r * 0.68), math.sin(a) * (r * 0.68)))
            painter.setBrush(dark_color)
            painter.setPen(QPen(main_color, 2.0))
            painter.drawPolygon(poly)

            painter.setBrush(beacon_color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(0, -r * 0.42), 2.5, 2.5)

        elif self.shape_kind == "antenna":
            painter.setPen(QPen(main_color, 1.6))
            painter.drawLine(QPointF(-r * 0.9, 0), QPointF(r * 0.9, 0))
            painter.drawLine(QPointF(0, -r * 0.9), QPointF(0, r * 0.9))

            painter.setBrush(dark_color)
            painter.setPen(QPen(main_color, 1.8))
            painter.drawArc(QRectF(-r * 0.85, -r * 0.85, r * 1.7, r * 1.7), 35 * 16, 110 * 16)
            painter.drawEllipse(QPointF(0, 0), r * 0.46, r * 0.46)

            painter.setBrush(beacon_color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(0, -r * 0.92), 3.0, 3.0)

        elif self.shape_kind == "cylinder":
            painter.setBrush(dark_color)
            painter.setPen(QPen(main_color, 2.0))
            painter.drawRoundedRect(QRectF(-r * 0.85, -r * 0.48, r * 1.7, r * 0.96), 6, 6)
            painter.setPen(QPen(main_color.lighter(120), 1.1))
            painter.drawLine(QPointF(-r * 0.35, -r * 0.46), QPointF(-r * 0.35, r * 0.46))
            painter.drawLine(QPointF(r * 0.35, -r * 0.46), QPointF(r * 0.35, r * 0.46))
            painter.setBrush(beacon_color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(r * 0.62, 0), 2.7, 2.7)

        elif self.shape_kind == "sphere":
            painter.setPen(QPen(main_color.lighter(125), 1.3, Qt.PenStyle.DashLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(0, 0), r * 0.96, r * 0.45)

            grad = QRadialGradient(-r * 0.25, -r * 0.25, r * 0.9)
            grad.setColorAt(0.0, main_color.lighter(130))
            grad.setColorAt(1.0, dark_color)
            painter.setBrush(grad)
            painter.setPen(QPen(main_color, 1.8))
            painter.drawEllipse(QPointF(0, 0), r * 0.62, r * 0.62)

            painter.setBrush(beacon_color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(r * 0.85, 0), 2.6, 2.6)

        elif self.shape_kind == "planet":
            planet_grad = QRadialGradient(-r * 0.3, -r * 0.3, r * 1.15)
            planet_grad.setColorAt(0.0, main_color.lighter(135))
            planet_grad.setColorAt(0.65, dark_color)
            planet_grad.setColorAt(1.0, QColor("#0b1220"))
            painter.setBrush(planet_grad)
            painter.setPen(QPen(main_color, 1.8))
            painter.drawEllipse(QPointF(0, 0), r * 0.78, r * 0.78)

            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(186, 230, 253, 180), 1.6))
            painter.drawEllipse(QPointF(0, 0), r * 1.18, r * 0.36)

        elif self.shape_kind in ("source", "sink"):
            accent = QColor("#38bdf8") if self.shape_kind == "source" else QColor("#f472b6")
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(accent, 1.5, Qt.PenStyle.DashLine))
            painter.drawEllipse(QPointF(0, 0), r * 1.05, r * 1.05)

            poly = QPolygonF()
            sides = 4 if self.shape_kind == "source" else 8
            for i in range(sides):
                a = math.radians(i * (360.0 / sides))
                poly.append(QPointF(math.cos(a) * (r * 0.82), math.sin(a) * (r * 0.82)))
            painter.setBrush(dark_color)
            painter.setPen(QPen(main_color if self.state != "untouched" else accent, 2.2))
            painter.drawPolygon(poly)

            painter.setBrush(beacon_color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(r * 0.92, 0), 3.0, 3.0)

    def _paint_label(self, painter: QPainter, main_color: QColor) -> None:
        font = QFont("Monospace", 9, QFont.Weight.Bold)
        painter.setFont(font)
        # Контрастная подложка по центру
        painter.setBrush(QColor(10, 15, 24, 210))
        painter.setPen(QPen(main_color, 1.1))
        badge_r = 11.5 if len(self.label) <= 2 else 14.5
        painter.drawEllipse(QPointF(0.0, 0.0), badge_r, 11.0)
        painter.setPen(QColor("#f8fafc"))
        painter.drawText(QRectF(-badge_r, -11.0, badge_r * 2, 22.0), Qt.AlignmentFlag.AlignCenter, self.label)

        if self.sublabel:
            sub_font = QFont("Sans Serif", 7, QFont.Weight.Medium)
            painter.setFont(sub_font)
            fm = painter.fontMetrics()
            tw = fm.horizontalAdvance(self.sublabel) + 10
            rect = QRectF(-tw * 0.5, self.radius + 4.0, tw, 16.0)
            painter.setBrush(QColor(10, 15, 24, 195))
            painter.setPen(QPen(QColor(148, 163, 184, 130), 0.8))
            painter.drawRoundedRect(rect, 3.0, 3.0)
            painter.setPen(QColor("#cbd5e1"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.sublabel)


class SpaceScene(QGraphicsScene):
    """Базовый класс космической сцены для визуализации графов."""

    statusChanged = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setSceneRect(-520.0, -310.0, 1040.0, 620.0)
        self.nodes: dict[int, SpaceNodeItem] = {}
        self.edges: list[SpaceEdgeItem] = []

        rng = random.Random(42)
        self._stars: list[tuple[float, float, float, float, float, QColor, bool]] = []
        star_tints = (
            QColor(232, 242, 255),
            QColor(200, 224, 255),
            QColor(255, 244, 220),
            QColor(186, 230, 253),
        )
        for _ in range(260):
            is_hero = rng.random() > 0.90
            size = rng.uniform(1.8, 3.0) if is_hero else rng.uniform(0.7, 1.9)
            self._stars.append(
                (
                    rng.uniform(-880.0, 880.0),
                    rng.uniform(-520.0, 520.0),
                    size,
                    rng.uniform(0.0, math.tau),
                    rng.uniform(1.0, 3.4),
                    rng.choice(star_tints),
                    is_hero,
                )
            )
        self._bg_phase = 0.0

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(33)
        self._anim_timer.timeout.connect(self._on_anim_tick)
        self._anim_timer.start()

    def clear_graph(self) -> None:
        self.nodes.clear()
        self.edges.clear()
        self.clear()

    def add_node(
        self,
        vertex_id: int,
        label: str,
        x: float,
        y: float,
        *,
        shape_kind: NodeShape = "solar",
        radius: float = 24.0,
    ) -> SpaceNodeItem:
        node = SpaceNodeItem(vertex_id, label, x, y, shape_kind=shape_kind, radius=radius)
        self.addItem(node)
        self.nodes[vertex_id] = node
        return node

    def add_edge(
        self,
        u: int,
        v: int,
        *,
        directed: bool = False,
        weight: Optional[float] = None,
        style_kind: EdgeStyle = "cable",
        capacity: float = 1.0,
        flow: float = 0.0,
    ) -> SpaceEdgeItem:
        edge = SpaceEdgeItem(
            self.nodes[u],
            self.nodes[v],
            directed=directed,
            weight=weight,
            style_kind=style_kind,
            capacity=capacity,
            flow=flow,
        )
        self.addItem(edge)
        self.edges.append(edge)
        return edge

    def _on_anim_tick(self) -> None:
        dt = 0.033
        self._bg_phase += dt
        for node in self.nodes.values():
            node.advance_motion(dt)
        for edge in self.edges:
            edge.advance_flow(dt)
        self.advance_custom_animation(dt)
        self.invalidate(self.sceneRect().adjusted(-400.0, -250.0, 400.0, 250.0), QGraphicsScene.SceneLayer.BackgroundLayer)

    def advance_custom_animation(self, dt: float) -> None:
        """Хук для анимаций конкретного задания (например, полёт корабля)."""

    def on_node_moved(self, node: SpaceNodeItem) -> None:
        """Хук при перетаскивании вершины пользователем."""

    def reset_visualization(self) -> str:
        """Сбрасывает сцену в начальное состояние и возвращает строку статуса."""
        for node in self.nodes.values():
            node.set_state("untouched")
        for edge in self.edges:
            edge.set_state("normal")
        return "Заглушка: нажмите «Шаг» или «Авто»."

    def step_forward(self) -> tuple[bool, str]:
        """Выполняет один шаг визуализации. Возвращает (есть_ли_ещё_шаги, статус)."""
        return False, "Готово."

    def create_control_panel(self, parent: Optional[QWidget] = None) -> Optional[QWidget]:
        """Возвращает виджет-меню задания для боковой панели или None."""
        _ = parent
        return None

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        painter.save()
        full = rect.united(self.sceneRect())

        # Глубокий космос по всей видимой области
        bg = QLinearGradient(full.topLeft(), full.bottomRight())
        bg.setColorAt(0.0, QColor("#04070f"))
        bg.setColorAt(0.5, QColor("#081021"))
        bg.setColorAt(1.0, QColor("#050914"))
        painter.fillRect(full, bg)

        # Космические туманности
        nebula1 = QRadialGradient(190.0, -95.0, 440.0)
        nebula1.setColorAt(0.0, QColor(37, 99, 235, 42))
        nebula1.setColorAt(0.55, QColor(30, 58, 138, 18))
        nebula1.setColorAt(1.0, QColor(10, 20, 45, 0))
        painter.fillRect(full, nebula1)

        nebula2 = QRadialGradient(-240.0, 130.0, 380.0)
        nebula2.setColorAt(0.0, QColor(14, 116, 144, 34))
        nebula2.setColorAt(1.0, QColor(10, 20, 45, 0))
        painter.fillRect(full, nebula2)

        # Едва заметная орбитальная сетка
        painter.setPen(QPen(QColor(56, 189, 248, 22), 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for r in (130.0, 250.0, 380.0):
            painter.drawEllipse(QPointF(0.0, 0.0), r, r)

        # Мерцающие звёзды разных величин и яркие звёзды с ореолом и лучами
        for sx, sy, size, phase, speed, tint, is_hero in self._stars:
            if not full.adjusted(-16.0, -16.0, 16.0, 16.0).contains(sx, sy):
                continue
            tw = 0.5 + 0.5 * math.sin(phase + self._bg_phase * speed)
            alpha = 95 + int(155 * tw)
            if is_hero:
                glow = QRadialGradient(sx, sy, size * 4.2)
                glow.setColorAt(0.0, QColor(tint.red(), tint.green(), tint.blue(), int(alpha * 0.65)))
                glow.setColorAt(1.0, QColor(tint.red(), tint.green(), tint.blue(), 0))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(glow)
                painter.drawEllipse(QPointF(sx, sy), size * 4.2, size * 4.2)

                painter.setPen(QPen(QColor(tint.red(), tint.green(), tint.blue(), int(alpha * 0.55)), 0.85))
                spike = size * 2.8
                painter.drawLine(QPointF(sx - spike, sy), QPointF(sx + spike, sy))
                painter.drawLine(QPointF(sx, sy - spike), QPointF(sx, sy + spike))

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(tint.red(), tint.green(), tint.blue(), alpha))
            painter.drawEllipse(QPointF(sx, sy), size, size)

        painter.restore()


class SpaceGraphicsView(QGraphicsView):
    """QGraphicsView с автоподгонкой границ сцены и плавным сглаживанием."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)

    def setScene(self, scene: Optional[QGraphicsScene]) -> None:  # type: ignore[override]
        super().setScene(scene)
        if scene is not None:
            self.fitInView(scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if self.scene() is not None:
            self.fitInView(self.scene().sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
