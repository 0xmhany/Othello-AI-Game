from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton

from interface.components.common import label
from interface.dialogs.base import ModalDialog

STEPS = [
    ("Take your turn", "Black moves first. Place one disc on an empty square."),
    ("Make a capture", "Your move must trap at least one opponent disc between "
                       "your new disc and another of yours, in any straight line."),
    ("Flip the line", "All trapped discs flip to your color. If you have no "
                      "legal move, your turn passes automatically."),
    ("Control the board", "The match ends when neither player can move. "
                          "The player with the most discs wins; equal counts are a draw."),
]


class HowToPlayDialog(ModalDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent, 600)
        head = QHBoxLayout()
        head.addWidget(label("How to Play", "h2"))
        close = QPushButton("Close")
        close.setObjectName("close")
        close.clicked.connect(self.reject)
        head.addStretch(1)
        head.addWidget(close, 0, Qt.AlignmentFlag.AlignTop)
        self.body.addLayout(head)
        self.body.addWidget(label("Simple rules. Deep strategy.", "muted"))
        self.body.addSpacing(8)
        for i, (title, text) in enumerate(STEPS, 1):
            row = QHBoxLayout()
            row.setSpacing(14)
            row.addWidget(label(f"{i:02d}", "num"), 0, Qt.AlignmentFlag.AlignTop)
            col = self.body.__class__()
            col.setSpacing(2)
            col.addWidget(label(title, "h4"))
            col.addWidget(label(text, "small", wrap=True))
            row.addLayout(col, 1)
            self.body.addLayout(row)
            self.body.addSpacing(6)
        go = QPushButton("Let's Play  →")
        go.setObjectName("primary")
        go.clicked.connect(self.accept)
        self.body.addSpacing(6)
        self.body.addWidget(go)
