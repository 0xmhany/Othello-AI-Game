from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from game import BLACK, WHITE
from interface.components.common import DiscIcon, RatioBar, label, repolish


class ResultsScreen(QWidget):
    play_again = Signal()
    new_game = Signal()
    main_menu = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("page")
        root = QHBoxLayout(self)
        root.setContentsMargins(165, 40, 165, 40)
        root.setSpacing(60)

        left = QVBoxLayout()
        left.addStretch(1)
        self.icon = label("✓", "iconbox", align=Qt.AlignmentFlag.AlignCenter)
        self.icon.setFixedSize(84, 84)
        left.addWidget(self.icon)
        left.addSpacing(18)
        left.addWidget(label("MATCH COMPLETE", "eyebrow"))
        left.addSpacing(10)
        self.title = label("Victory.", "h1")
        self.subtitle = label("", "h3")
        self.detail = label("", "muted", wrap=True)
        left.addWidget(self.title)
        left.addWidget(self.subtitle)
        left.addSpacing(10)
        left.addWidget(self.detail)
        left.addSpacing(18)
        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        for text, name, sig in (("Play Again  →", "primary", self.play_again),
                                ("New Game", "secondary", self.new_game),
                                ("Main Menu", "secondary", self.main_menu)):
            b = QPushButton(text)
            b.setObjectName(name)
            b.clicked.connect(sig.emit)
            buttons.addWidget(b)
        left.addLayout(buttons)
        left.addStretch(1)
        root.addLayout(left, 1)

        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(34, 30, 34, 28)
        cl.setSpacing(14)
        head = QHBoxLayout()
        head.addWidget(label("FINAL SCORE", "tiny"))
        head.addStretch(1)
        self.tag = label("", "accent")
        head.addWidget(self.tag)
        cl.addLayout(head)
        scores = QHBoxLayout()
        scores.setSpacing(14)
        self.cells = {}
        for color, caption in ((BLACK, "BLACK DISCS"), (WHITE, "WHITE DISCS")):
            box = QFrame()
            box.setObjectName("card")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(24, 22, 24, 20)
            top = QHBoxLayout()
            disc = DiscIcon(color, 44)
            name = label("", "h4")
            top.addWidget(disc)
            top.addWidget(name)
            top.addStretch(1)
            bl.addLayout(top)
            score = label("0", "bigscore")
            bl.addWidget(score)
            bl.addWidget(label(caption, "tiny"))
            scores.addWidget(box)
            self.cells[color] = (box, name, score)
        cl.addLayout(scores)
        self.ratio = RatioBar()
        cl.addWidget(self.ratio)
        foot = QHBoxLayout()
        self.foot_left = label("", "small")
        self.foot_right = label("", "h4")
        self.foot_right.setStyleSheet("font-size: 13px;")
        foot.addWidget(self.foot_left)
        foot.addStretch(1)
        foot.addWidget(self.foot_right)
        cl.addLayout(foot)
        self.moves = label("", "small")
        cl.addWidget(self.moves)
        root.addWidget(card, 1, Qt.AlignmentFlag.AlignVCenter)

    def show_result(self, result) -> None:
        """``result`` is a MatchResult built from the engine's final state."""
        self.icon.setText(result.icon)
        self.title.setText(result.title)
        self.subtitle.setText(result.subtitle)
        self.detail.setText(result.detail)
        self.tag.setText(result.tag)
        names = {BLACK: result.black_name, WHITE: result.white_name}
        scores = {BLACK: result.black_score, WHITE: result.white_score}
        for color, (box, name, score) in self.cells.items():
            name.setText(names[color])
            score.setText(str(scores[color]))
            box.setProperty("selected", result.winner == color)
            repolish(box)
        self.ratio.set_values(result.black_score, result.white_score)
        self.foot_left.setText(result.footer_left)
        self.foot_right.setText(result.footer_right)
        self.moves.setText(f"Total moves: {result.total_moves}")
