"""Общие тёмные стили и палитра космического интерфейса (включая выпадающие списки)."""

from PySide6.QtGui import QColor, QPalette

DARK_POPUP_STYLESHEET = """
QComboBox {
    background-color: #131b29;
    color: #f1f5f9;
    border: 1px solid #2d3e55;
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 12px;
}
QComboBox:hover {
    border-color: #38bdf8;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left: 1px solid #243247;
    background-color: #182336;
    border-top-right-radius: 4px;
    border-bottom-right-radius: 4px;
}
QComboBox::down-arrow {
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #93c5fd;
}
QComboBox QAbstractItemView,
QComboBox QListView {
    background-color: #0e1624;
    alternate-background-color: #0e1624;
    color: #f1f5f9;
    border: 1px solid #38bdf8;
    selection-background-color: #1d4ed8;
    selection-color: #ffffff;
    outline: 0px;
    padding: 2px;
}
QComboBox QAbstractItemView::item,
QComboBox QListView::item {
    background-color: #0e1624;
    color: #f1f5f9;
    min-height: 24px;
    padding: 4px 8px;
}
QComboBox QAbstractItemView::item:selected,
QComboBox QAbstractItemView::item:hover,
QComboBox QListView::item:selected,
QComboBox QListView::item:hover {
    background-color: #1d4ed8;
    color: #ffffff;
}
QToolTip {
    background-color: #0d1522;
    color: #f1f5f9;
    border: 1px solid #38bdf8;
    padding: 4px 7px;
}
"""

SIDE_PANEL_STYLESHEET = (
    DARK_POPUP_STYLESHEET
    + """
QFrame#Task1Panel, QFrame#Task3Panel, QFrame#Task4Panel {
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
QSpinBox, QDoubleSpinBox {
    background-color: #131b29;
    color: #f1f5f9;
    border: 1px solid #2d3e55;
    border-radius: 4px;
    padding: 4px 7px;
    font-size: 12px;
}
QSpinBox:hover, QDoubleSpinBox:hover {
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


def build_dark_palette() -> QPalette:
    """Создаёт тёмную системную палитру для корректной отрисовки всплывающих окон и списков."""
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#0b1018"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#e2e8f0"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#0e1624"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#131c2b"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#f1f5f9"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#151e2c"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e2e8f0"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#1d4ed8"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#0d1522"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#f1f5f9"))
    return palette
