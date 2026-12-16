"""Interactive 8x8 board. Pure drawing: it shows the engine's board and
reports clicks; it knows nothing about Othello rules."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from game import BOARD_SIZE, EMPTY
from interface import theme
from interface.components.common import paint_disc

LETTERS = "ABCDEFGH"


class BoardWidget(QWidget):
    cell_clicked = Signal(int, int)

    def __init__(self, tilt: float = 0.0, parent=None) -> None:
        super().__init__(parent)
        self._tilt = tilt
        self._board = None
        self._legal: set = set()
        self._last = None
        self._show_legal = True
        self._show_coords = tilt == 0.0
        self._interactive = False
        self._hover = None
        self.setMouseTracking(True)
        self.setMinimumSize(380, 380)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    # ---- state pushed in by the screens -------------------------------
    def set_position(self, board, legal_moves=(), last_move=None) -> None:
        self._board = board
        self._legal = set(legal_moves)
        self._last = last_move
        self.update()

    def set_options(self, show_legal: bool, show_coords: bool) -> None:
        self._show_legal = show_legal
        self._show_coords = show_coords and self._tilt == 0.0
        self.update()

    def set_interactive(self, value: bool) -> None:
        self._interactive = value
        if not value:
            self._hover = None
        self.unsetCursor()
        self.update()

    # ---- geometry -----------------------------------------------------
    def _layout(self):
        if self._tilt:
            margin = int(min(self.width(), self.height()) * 0.09)  # room for rotation
        else:
            margin = 30 if self._show_coords else 4
        side = min(self.width(), self.height()) - 2 * margin
        frame = max(8.0, side * 0.025)
        cell = (side - 2 * frame) / BOARD_SIZE
        x0 = (self.width() - side) / 2
        y0 = (self.height() - side) / 2
        return x0, y0, side, frame, cell

    def _cell_at(self, pos):
        x0, y0, side, frame, cell = self._layout()
        col = int((pos.x() - x0 - frame) // cell)
        row = int((pos.y() - y0 - frame) // cell)
        if 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE and pos.x() - x0 - frame >= 0 \
                and pos.y() - y0 - frame >= 0:
            return row, col
        return None

    # ---- events -------------------------------------------------------
    def mouseMoveEvent(self, event) -> None:
        if not self._interactive:
            return
        cell = self._cell_at(event.position())
        if cell != self._hover:
            self._hover = cell
            self.setCursor(Qt.CursorShape.PointingHandCursor if cell in self._legal
                           else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, _event) -> None:
        self._hover = None
        self.update()

    def mousePressEvent(self, event) -> None:
        if self._interactive and event.button() == Qt.MouseButton.LeftButton:
            cell = self._cell_at(event.position())
            if cell is not None:
                self.cell_clicked.emit(*cell)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        x0, y0, side, frame, cell = self._layout()
        if self._tilt:
            p.translate(self.width() / 2, self.height() / 2)
            p.rotate(self._tilt)
            p.translate(-self.width() / 2, -self.height() / 2)

        p.setPen(QPen(QColor("#0B3D22"), 1))
        p.setBrush(QColor(theme.BOARD_FRAME))
        p.drawRoundedRect(QRectF(x0, y0, side, side), frame * 1.8, frame * 1.8)
        gx, gy = x0 + frame, y0 + frame

        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                rect = QRectF(gx + c * cell, gy + r * cell, cell, cell)
                p.setPen(QPen(QColor(theme.GRID), 1))
                p.setBrush(QColor(theme.CELL_A if (r + c) % 2 == 0 else theme.CELL_B))
                p.drawRect(rect)
                if self._hover == (r, c) and (r, c) in self._legal and self._interactive:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(255, 255, 255, 34))
                    p.drawRect(rect)

        if self._board is not None:
            for r in range(BOARD_SIZE):
                for c in range(BOARD_SIZE):
                    center = QPointF(gx + (c + 0.5) * cell, gy + (r + 0.5) * cell)
                    value = self._board[r][c]
                    if value != EMPTY:
                        paint_disc(p, center, cell * 0.39, value)
                    elif self._show_legal and (r, c) in self._legal:
                        p.setPen(Qt.PenStyle.NoPen)
                        p.setBrush(QColor(theme.LEGAL_DOT))
                        p.drawEllipse(center, cell * 0.09, cell * 0.09)

        if self._last is not None:
            r, c = self._last
            p.setPen(QPen(QColor("#FFFFFF"), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(QRectF(gx + c * cell + 2, gy + r * cell + 2, cell - 4, cell - 4))

        if self._show_coords:
            p.setPen(QColor(theme.MUTED))
            font = QFont(p.font())
            font.setPixelSize(13)
            p.setFont(font)
            for i in range(BOARD_SIZE):
                p.drawText(QRectF(gx + i * cell, y0 - 26, cell, 22),
                           Qt.AlignmentFlag.AlignCenter, LETTERS[i])
                p.drawText(QRectF(x0 - 28, gy + i * cell, 22, cell),
                           Qt.AlignmentFlag.AlignCenter, str(i + 1))
