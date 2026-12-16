from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from interface.ai_adapter import ALGORITHMS, DIFFICULTIES, describe
from interface.components.common import KeyValueRow, label, repolish

TAGLINES = {"Easy": "A strong first step.", "Medium": "Thinking a few moves ahead.",
            "Hard": "More foresight. Less wasted search."}
BULLETS = {
    "Easy": ["Evaluates every legal move.",
             "Picks the move with the highest immediate gain.",
             "Does not explore the opponent's replies."],
    "Medium": ["Explores possible moves.",
               "Considers the opponent's responses.",
               "Evaluates future game states; search depth sets how far ahead it looks."],
    "Hard": ["An optimization of Minimax.",
             "Uses alpha and beta values to drop branches that cannot improve the decision.",
             "Can search deeper without evaluating every branch."],
}


class AIInformationScreen(QWidget):
    choose_challenge = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("page")
        root = QVBoxLayout(self)
        root.setContentsMargins(120, 40, 120, 34)
        root.addWidget(label("Meet your next opponent.", "h2"))
        root.addSpacing(6)
        root.addWidget(label("Three algorithms. Three ways to think. "
                             "Choose the challenge that fits your game.", "muted"))
        root.addSpacing(24)
        self.row = QHBoxLayout()
        self.row.setSpacing(22)
        root.addLayout(self.row, 1)
        self._cards: list[QWidget] = []
        root.addSpacing(18)
        foot = QHBoxLayout()
        col = QVBoxLayout()
        col.addWidget(label("What is a ply?", "h4"))
        col.addWidget(label("One player's move. A deeper search looks further ahead, "
                            "but takes more time.", "small"))
        foot.addLayout(col)
        foot.addStretch(1)
        go = QPushButton("Choose Your Challenge  →")
        go.setObjectName("primary")
        go.clicked.connect(self.choose_challenge.emit)
        foot.addWidget(go)
        root.addLayout(foot)
        self.refresh()

    def refresh(self) -> None:
        for card in self._cards:
            card.setParent(None)
            card.deleteLater()
        self._cards = []
        for i, diff in enumerate(DIFFICULTIES, 1):
            info = ALGORITHMS[diff]
            status = describe(diff)
            agent = status.agent
            card = QFrame()
            card.setObjectName("card")
            card.setProperty("selected", agent is not None)
            lay = QVBoxLayout(card)
            lay.setContentsMargins(28, 26, 28, 24)
            lay.setSpacing(6)
            top = QHBoxLayout()
            top.addWidget(label(f"0{i}", "small"))
            top.addStretch(1)
            tag = label(diff, "tag")
            tag.setProperty("state", "ok" if agent else "")
            top.addWidget(tag)
            lay.addLayout(top)
            lay.addSpacing(8)
            lay.addWidget(label("Greedy Algorithm" if diff == "Easy" else info.algorithm, "h3"))
            lay.addWidget(label(TAGLINES[diff], "small"))
            lay.addSpacing(12)
            lay.addWidget(label(info.description, "muted", wrap=True))
            lay.addSpacing(8)
            for text in BULLETS[diff]:
                lay.addWidget(label("•  " + text, "small", wrap=True))
            lay.addStretch(1)
            lay.addWidget(KeyValueRow("Status", "Available" if agent else "Unavailable"))
            depth = agent.depth_label if agent else "Not available"
            lay.addWidget(KeyValueRow("Search depth", depth))
            if not agent:
                lay.addWidget(label(status.reason, "small", wrap=True))
            self.row.addWidget(card, 1)
            self._cards.append(card)
            repolish(card)
