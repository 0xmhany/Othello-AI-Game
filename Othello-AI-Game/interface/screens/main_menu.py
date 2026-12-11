from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from game import create_board
from interface.components.board_widget import BoardWidget
from interface.components.common import label


class MainMenuScreen(QWidget):
    play = Signal()
    how_to_play = Signal()
    ai_info = Signal()
    settings = Signal()
    exit_app = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("page")
        root = QHBoxLayout(self)
        root.setContentsMargins(110, 40, 90, 30)
        root.setSpacing(40)

        left = QVBoxLayout()
        left.addStretch(2)
        left.addWidget(label("HUMAN INTUITION. MACHINE INTELLIGENCE.", "eyebrow"))
        left.addSpacing(14)
        left.addWidget(label("Challenge\nYour Strategy", "h1"))
        left.addSpacing(16)
        left.addWidget(label("A classic game. A smarter opponent.\n"
                             "Find your edge on the board, one move at a time.", "muted"))
        left.addSpacing(26)
        for text, name, sig in (("Play Game  →", "primary", self.play),
                                ("How to Play", "secondary", self.how_to_play)):
            btn = QPushButton(text)
            btn.setObjectName(name)
            btn.setFixedWidth(430)
            btn.clicked.connect(sig.emit)
            left.addWidget(btn)
            left.addSpacing(10)
        links = QHBoxLayout()
        links.setContentsMargins(0, 4, 0, 0)
        for text, sig in (("AI Information", self.ai_info), ("Settings", self.settings),
                          ("Exit", self.exit_app)):
            b = QPushButton(text)
            b.setObjectName("link")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(sig.emit)
            links.addWidget(b)
            if text != "Exit":
                links.addStretch(1)
        wrap = QWidget()
        wrap.setFixedWidth(430)
        wrap.setLayout(links)
        left.addWidget(wrap)
        left.addSpacing(24)
        left.addWidget(label("GREEDY  /  MINIMAX  /  ALPHA-BETA", "tiny"))
        left.addStretch(2)
        root.addLayout(left, 5)

        right = QVBoxLayout()
        board = BoardWidget(tilt=4.0)
        board.set_position(create_board())  # the engine's opening position
        right.addWidget(board, 1)
        right.addWidget(label("64 SQUARES  ·  INFINITE POSSIBILITIES", "tiny",
                              align=Qt.AlignmentFlag.AlignCenter))
        root.addLayout(right, 5)
