from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QVBoxLayout

from interface.components.common import label


class MoveHistory(QFrame):
    """Shows the last five events (moves and passes), newest first."""
    ROWS = 5

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(10)
        lay.addWidget(label("Recent moves", "h4"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(9)
        grid.setColumnStretch(1, 1)
        self._cells = []
        for r in range(self.ROWS):
            cells = [label("", "small"), label("", "small"), label("", "h4"), label("", "accent")]
            cells[2].setStyleSheet("font-size: 13px;")
            cells[3].setAlignment(Qt.AlignmentFlag.AlignRight)
            for c, w in enumerate(cells):
                grid.addWidget(w, r, c)
            self._cells.append(cells)
        lay.addLayout(grid)
        self._empty = label("No moves yet.", "small")
        self._footer = label("", "small")
        lay.addWidget(self._empty)
        lay.addWidget(self._footer)

    def set_events(self, rows: list[tuple], footer: str) -> None:
        """rows: (number, player name, position, flips text), newest first."""
        self._empty.setVisible(not rows)
        for i, cells in enumerate(self._cells):
            data = rows[i] if i < len(rows) else None
            for w, text in zip(cells, data or ("", "", "", "")):
                w.setText(text)
        self._footer.setText(footer)
        self._footer.setVisible(bool(footer))
