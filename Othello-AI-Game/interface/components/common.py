"""Small reusable widgets: labels, selectable cards, discs, toggle, ratio bar."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import (QCheckBox, QFrame, QHBoxLayout, QLabel,
                               QSizePolicy, QVBoxLayout, QWidget)

from game import BLACK
from interface import theme


def repolish(widget: QWidget) -> None:
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def label(text: str = "", name: str | None = None, wrap: bool = False,
          align=None) -> QLabel:
    lab = QLabel(text)
    if name:
        lab.setObjectName(name)
    lab.setWordWrap(wrap)
    if align is not None:
        lab.setAlignment(align)
    return lab


def paint_disc(p: QPainter, center: QPointF, radius: float, color: int,
               shadow: bool = True) -> None:
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    if shadow:
        p.setBrush(QColor(0, 0, 0, 70))
        p.drawEllipse(QPointF(center.x() + radius * 0.06, center.y() + radius * 0.12),
                      radius, radius)
    grad = QRadialGradient(QPointF(center.x() - radius * 0.3, center.y() - radius * 0.35),
                           radius * 1.5)
    if color == BLACK:
        grad.setColorAt(0.0, QColor("#4A5058"))
        grad.setColorAt(0.55, QColor("#15181C"))
        grad.setColorAt(1.0, QColor("#08090B"))
    else:
        grad.setColorAt(0.0, QColor("#FFFFFF"))
        grad.setColorAt(0.7, QColor("#F1F3F6"))
        grad.setColorAt(1.0, QColor("#CDD2DA"))
    p.setBrush(QBrush(grad))
    p.drawEllipse(center, radius, radius)
    p.restore()


class DiscIcon(QWidget):
    def __init__(self, color: int, size: int = 48, parent=None) -> None:
        super().__init__(parent)
        self._color = color
        self._size = size
        self.setFixedSize(size, size)

    def set_color(self, color: int) -> None:
        self._color = color
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self._size / 2 - 2
        paint_disc(p, QPointF(self._size / 2, self._size / 2), r, self._color, False)
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(self._size / 2, self._size / 2), r, r)


class ClickableCard(QFrame):
    clicked = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setProperty("selected", False)
        self.setProperty("active", False)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_selected(self, value: bool) -> None:
        self.setProperty("selected", value)
        repolish(self)

    def set_available(self, value: bool) -> None:
        self.setEnabled(value)
        self.setCursor(Qt.CursorShape.PointingHandCursor if value
                       else Qt.CursorShape.ForbiddenCursor)

    def mouseReleaseEvent(self, event) -> None:
        if (self.isEnabled() and event.button() == Qt.MouseButton.LeftButton
                and self.rect().contains(event.position().toPoint())):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class ToggleSwitch(QCheckBox):
    def __init__(self, checked: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.setChecked(checked)
        self.setFixedSize(54, 30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def sizeHint(self) -> QSize:
        return QSize(54, 30)

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.ACCENT if self.isChecked() else "#4A5C7A"))
        p.drawRoundedRect(QRectF(0, 0, 54, 30), 15, 15)
        x = 28 if self.isChecked() else 4
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(x, 4, 22, 22))


class RatioBar(QWidget):
    """Black/white share of the discs on the board."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._black = 2
        self._white = 2
        self.setFixedHeight(8)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_values(self, black: int, white: int) -> None:
        self._black, self._white = black, white
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        total = max(1, self._black + self._white)
        split = w * self._black / total
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#030405"))
        p.drawRoundedRect(QRectF(0, 0, split + h, h), h / 2, h / 2)
        p.setBrush(QColor("#F4F6F9"))
        p.drawRoundedRect(QRectF(split, 0, w - split, h), h / 2, h / 2)
        p.setBrush(QColor("#030405"))
        p.drawRoundedRect(QRectF(0, 0, max(split, h), h), h / 2, h / 2)


class KeyValueRow(QFrame):
    def __init__(self, key: str, value: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("row")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 5, 0, 5)
        self._key = label(key, "small")
        self._value = label(value, "h4")
        self._value.setStyleSheet("font-size: 14px;")
        self._value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self._key)
        lay.addStretch(1)
        lay.addWidget(self._value)

    def set(self, key: str | None = None, value: str | None = None) -> None:
        if key is not None:
            self._key.setText(key)
        if value is not None:
            self._value.setText(value)


def vbox(parent: QWidget | None = None, margins=(0, 0, 0, 0), spacing: int = 0) -> QVBoxLayout:
    lay = QVBoxLayout(parent) if parent is not None else QVBoxLayout()
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return lay


def hbox(parent: QWidget | None = None, margins=(0, 0, 0, 0), spacing: int = 0) -> QHBoxLayout:
    lay = QHBoxLayout(parent) if parent is not None else QHBoxLayout()
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return lay
