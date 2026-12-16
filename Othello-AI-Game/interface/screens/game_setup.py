from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from game import BLACK, WHITE
from interface.ai_adapter import ALGORITHMS, DIFFICULTIES, describe
from interface.components.common import (ClickableCard, DiscIcon, KeyValueRow,
                                         label, repolish)
from interface.controller import MODE_AI, MODE_PVP, GameConfig

MODES = (
    (MODE_AI, "Human vs AI", "Play against the computer."),
    (MODE_PVP, "Human vs Human", "Two players, one board."),
)


class GameSetupScreen(QWidget):
    start_requested = Signal(object)  # GameConfig

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("page")
        self.mode = MODE_AI
        self.difficulty = "Easy"
        self.color = BLACK
        self._agents = {}

        root = QHBoxLayout(self)
        root.setContentsMargins(118, 40, 118, 30)
        root.setSpacing(36)
        left = QVBoxLayout()
        left.setSpacing(0)
        left.addWidget(label("Make your opening move.", "h2"))
        left.addSpacing(6)
        left.addWidget(label("Choose your opponent, set the challenge, and take your side.", "muted"))
        left.addSpacing(22)

        # 01 mode
        left.addWidget(self._section("01", "Game mode"))
        row = QHBoxLayout()
        row.setSpacing(14)
        self.mode_cards = {}
        for key, title, text in MODES:
            card = ClickableCard()
            lay = QVBoxLayout(card)
            lay.setContentsMargins(20, 16, 20, 16)
            lay.setSpacing(2)
            lay.addWidget(label(title, "h4"))
            lay.addWidget(label(text, "small"))
            card.clicked.connect(lambda k=key: self._set_mode(k))
            self.mode_cards[key] = card
            row.addWidget(card)
        left.addLayout(row)
        left.addSpacing(22)

        # 02 difficulty
        self.diff_title = self._section("02", "AI difficulty")
        left.addWidget(self.diff_title)
        row = QHBoxLayout()
        row.setSpacing(14)
        self.diff_cards = {}
        self.diff_tags = {}
        for diff in DIFFICULTIES:
            info = ALGORITHMS[diff]
            card = ClickableCard()
            lay = QVBoxLayout(card)
            lay.setContentsMargins(20, 18, 20, 18)
            lay.setSpacing(4)
            top = QHBoxLayout()
            top.addWidget(label(diff, "h3"))
            top.addStretch(1)
            tag = label("", "tag")
            self.diff_tags[diff] = tag
            top.addWidget(tag)
            lay.addLayout(top)
            lay.addWidget(label(f"{info.algorithm} Algorithm" if diff == "Easy" else info.algorithm, "h4"))
            lay.addWidget(label(info.tagline, "small", wrap=True))
            lay.addStretch(1)
            card.setMinimumHeight(150)
            card.clicked.connect(lambda d=diff: self._set_difficulty(d))
            self.diff_cards[diff] = card
            row.addWidget(card)
        left.addLayout(row)
        left.addSpacing(22)

        # 03 colour
        self.color_title = self._section("03", "Player color")
        left.addWidget(self.color_title)
        row = QHBoxLayout()
        row.setSpacing(14)
        self.color_cards = {}
        self.color_subs = {}
        for col, name in ((BLACK, "Black"), (WHITE, "White")):
            card = ClickableCard()
            lay = QHBoxLayout(card)
            lay.setContentsMargins(20, 14, 20, 14)
            lay.setSpacing(14)
            lay.addWidget(DiscIcon(col, 34))
            col_lay = QVBoxLayout()
            col_lay.setSpacing(0)
            self.color_subs[col] = label("", "small")
            col_lay.addWidget(label("", "h4"))
            col_lay.addWidget(self.color_subs[col])
            lay.addLayout(col_lay, 1)
            card.clicked.connect(lambda c=col: self._set_color(c))
            self.color_cards[col] = (card, col_lay.itemAt(0).widget(), name)
            row.addWidget(card)
        left.addLayout(row)
        left.addStretch(1)
        root.addLayout(left, 6)

        # overview
        panel = QFrame()
        panel.setObjectName("card")
        panel.setFixedWidth(380)
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(28, 26, 28, 26)
        pl.setSpacing(4)
        pl.addWidget(label("YOUR MATCH", "eyebrow"))
        pl.addSpacing(10)
        duel = QHBoxLayout()
        self.left_disc = DiscIcon(BLACK, 54)
        self.right_disc = DiscIcon(WHITE, 54)
        self.left_name = label("You", "h4")
        self.right_name = label("AI Opponent", "h4")
        for disc, name, align in ((self.left_disc, self.left_name, Qt.AlignmentFlag.AlignLeft),
                                  (self.right_disc, self.right_name, Qt.AlignmentFlag.AlignRight)):
            col = QVBoxLayout()
            col.setSpacing(6)
            col.addWidget(disc, 0, align)
            col.addWidget(name, 0, align)
            duel.addLayout(col)
            if disc is self.left_disc:
                duel.addStretch(1)
                duel.addWidget(label("vs", "small"))
                duel.addStretch(1)
        pl.addLayout(duel)
        pl.addSpacing(10)
        self.row_mode = KeyValueRow("Mode")
        self.row_diff = KeyValueRow("Difficulty")
        self.row_algo = KeyValueRow("Algorithm")
        self.row_depth = KeyValueRow("Search depth")
        self.row_first = KeyValueRow("First move")
        for r in (self.row_mode, self.row_diff, self.row_algo, self.row_depth, self.row_first):
            pl.addWidget(r)
        pl.addSpacing(14)
        self.start_btn = QPushButton("Start Game  →")
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self._start)
        pl.addWidget(self.start_btn)
        pl.addSpacing(8)
        self.note = label("Black moves first. Let the strategy begin.", "small", wrap=True)
        pl.addWidget(self.note)
        pl.addStretch(1)
        root.addWidget(panel, 0, Qt.AlignmentFlag.AlignTop)
        self.refresh()

    @staticmethod
    def _section(num: str, title: str) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 8)
        lay.setSpacing(10)
        lay.addWidget(label(num, "num"))
        lay.addWidget(label(title, "h4"))
        lay.addStretch(1)
        return w

    # ---- state ---------------------------------------------------------
    def _set_mode(self, mode: str) -> None:
        self.mode = mode
        self.refresh()

    def _set_difficulty(self, diff: str) -> None:
        self.difficulty = diff
        self.refresh()

    def _set_color(self, color: int) -> None:
        self.color = color
        self.refresh()

    def refresh(self) -> None:
        """Re-read which algorithms exist (so newly merged ones appear)."""
        ai = self.mode == MODE_AI
        statuses = {d: describe(d) for d in DIFFICULTIES}
        self._agents = {d: st.agent for d, st in statuses.items()}
        if ai and self._agents.get(self.difficulty) is None:
            self.difficulty = next((d for d in DIFFICULTIES if self._agents[d]), self.difficulty)

        for key, card in self.mode_cards.items():
            card.set_selected(key == self.mode)
        self.diff_title.setEnabled(ai)
        for diff, card in self.diff_cards.items():
            available = self._agents[diff] is not None
            card.set_available(ai and available)
            card.set_selected(ai and available and diff == self.difficulty)
            tag = self.diff_tags[diff]
            card.setToolTip("" if available else statuses[diff].reason)
            if not available:
                tag.setText("UNAVAILABLE")
                tag.setProperty("state", "")
            elif ai and diff == self.difficulty:
                tag.setText("SELECTED")
                tag.setProperty("state", "ok")
            else:
                tag.setText("AVAILABLE")
                tag.setProperty("state", "")
            repolish(tag)
            if not ai:
                card.setEnabled(False)
                card.setCursor(Qt.CursorShape.ArrowCursor)

        names = {True: ("Play as Black", "Play as White"), False: ("Black", "White")}
        for col, (card, title, name) in self.color_cards.items():
            card.set_selected(col == self.color)
            title.setText(f"Play as {name}" if ai else f"Player 1 plays {name}")
            if ai:
                sub = "You make the first move" if col == BLACK else "AI makes the first move"
            else:
                sub = "Player 1 moves first" if col == BLACK else "Player 2 moves first"
            self.color_subs[col].setText(sub)
        self.color_title.layout().itemAt(1).widget().setText(
            "Player color" if ai else "Player 1 color")

        # overview
        first = "You" if ai else "Player 1"
        second = "AI Opponent" if ai else "Player 2"
        human_is_black = self.color == BLACK
        self.left_disc.set_color(self.color)
        self.right_disc.set_color(-self.color)
        self.left_name.setText(first)
        self.right_name.setText(second)
        self.row_mode.set(value="Human vs AI" if ai else "Human vs Human")
        for r in (self.row_diff, self.row_algo, self.row_depth):
            r.setVisible(ai)
        agent = self._agents.get(self.difficulty)
        if ai and agent:
            self.row_diff.set(value=self.difficulty)
            self.row_algo.set(value=agent.info.algorithm)
            self.row_depth.set(value=agent.depth_label)
        who = first if human_is_black else second
        self.row_first.set(value=f"{who} · Black")
        can_start = (not ai) or agent is not None
        self.start_btn.setEnabled(can_start)
        self.note.setText("Black moves first. Let the strategy begin." if can_start
                          else "No AI algorithm is available yet.")

    def config(self) -> GameConfig:
        ai = self.mode == MODE_AI
        return GameConfig(self.mode, self.color, self.difficulty if ai else None)

    def _start(self) -> None:
        self.start_requested.emit(self.config())
