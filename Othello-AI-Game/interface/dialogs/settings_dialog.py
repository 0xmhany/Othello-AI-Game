from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout

from interface.components.common import ToggleSwitch, label
from interface.dialogs.base import ModalDialog

OPTIONS = [
    ("show_legal_moves", "Show legal moves", "Mark available squares on the board."),
    ("show_coordinates", "Board coordinates", "Show row numbers and column letters."),
    ("sound_enabled", "Sound effects", "Play a soft sound when a disc is placed."),
]


class SettingsDialog(ModalDialog):
    def __init__(self, settings, parent=None) -> None:
        super().__init__(parent, 520)
        head = QHBoxLayout()
        head.addWidget(label("Settings", "h2"))
        close = QPushButton("Close")
        close.setObjectName("close")
        close.clicked.connect(self.accept)
        head.addStretch(1)
        head.addWidget(close, 0, Qt.AlignmentFlag.AlignTop)
        self.body.addLayout(head)
        self.body.addWidget(label("Keep your focus on the game.", "muted"))
        self.body.addSpacing(10)
        self.toggles = {}
        for attr, title, text in OPTIONS:
            row = QHBoxLayout()
            col = QVBoxLayout()
            col.setSpacing(2)
            col.addWidget(label(title, "h4"))
            col.addWidget(label(text, "small"))
            toggle = ToggleSwitch(getattr(settings, attr))
            toggle.toggled.connect(lambda on, a=attr: settings.set(a, on))
            self.toggles[attr] = toggle
            row.addLayout(col, 1)
            row.addWidget(toggle)
            self.body.addLayout(row)
            self.body.addSpacing(10)
        self.body.addWidget(label("Dark appearance · Optimized for desktop", "small"))
        done = QPushButton("Done")
        done.setObjectName("primary")
        done.clicked.connect(self.accept)
        self.body.addSpacing(8)
        self.body.addWidget(done)
