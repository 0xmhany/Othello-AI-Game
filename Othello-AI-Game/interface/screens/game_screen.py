from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from game import BLACK, WHITE
from interface.components.board_widget import BoardWidget
from interface.components.common import KeyValueRow, RatioBar, label
from interface.components.move_history import MoveHistory
from interface.components.player_card import PlayerCard
from interface.controller import COLOR_NAMES, MODE_AI, format_move


class GameScreen(QWidget):
    pause_requested = Signal()

    def __init__(self, controller, settings, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("page")
        self.controller = controller
        self.settings = settings
        self._dots = 0
        self._reject_text = ""
        self._reject_match = -1   # match id the rejection message belongs to

        root = QHBoxLayout(self)
        root.setContentsMargins(52, 26, 52, 22)
        root.setSpacing(30)

        # left: players
        left = QVBoxLayout()
        left.setSpacing(14)
        left.addWidget(label("THE PLAYERS", "tiny"))
        self.cards = [PlayerCard(BLACK), PlayerCard(WHITE)]
        for c in self.cards:
            left.addWidget(c)
        left.addSpacing(12)
        left.addWidget(label("A LITTLE STRATEGY", "tiny"))
        left.addWidget(label("Corners are powerful. Once claimed, they can't be flipped.",
                             "small", wrap=True))
        left.addStretch(1)
        side = QWidget()
        side.setFixedWidth(270)
        side.setLayout(left)
        root.addWidget(side)

        # center: board
        center = QVBoxLayout()
        head = QHBoxLayout()
        self.headline = label("", "h3")
        self.move_label = label("", "accent")
        head.addWidget(self.headline)
        head.addStretch(1)
        head.addWidget(self.move_label)
        center.addLayout(head)
        self.notice = label("", "notice")
        center.addWidget(self.notice)
        self.board = BoardWidget()
        self.board.cell_clicked.connect(self._on_cell)
        center.addWidget(self.board, 1)
        root.addLayout(center, 1)

        # right: overview + history + buttons
        right = QVBoxLayout()
        right.setSpacing(14)
        right.addWidget(label("MATCH OVERVIEW", "tiny"))
        box = QFrame()
        box.setObjectName("card")
        bl = QVBoxLayout(box)
        bl.setContentsMargins(22, 18, 22, 16)
        bl.setSpacing(4)
        top = QHBoxLayout()
        self.status = label("In progress", "h4")
        self.turn_tag = label("", "accent")
        top.addWidget(self.status)
        top.addStretch(1)
        top.addWidget(self.turn_tag)
        bl.addLayout(top)
        bl.addSpacing(6)
        self.ratio = RatioBar()
        bl.addWidget(self.ratio)
        bl.addSpacing(6)
        self.row_black = KeyValueRow("Black discs")
        self.row_white = KeyValueRow("White discs")
        self.row_move = KeyValueRow("Move number")
        self.row_algo = KeyValueRow("Algorithm")
        for r in (self.row_black, self.row_white, self.row_move, self.row_algo):
            bl.addWidget(r)
        right.addWidget(box)
        self.history = MoveHistory()
        right.addWidget(self.history)
        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.pause_btn = QPushButton("Pause")
        self.restart_btn = QPushButton("Restart")
        for b in (self.pause_btn, self.restart_btn):
            b.setObjectName("small")
            buttons.addWidget(b)
        self.pause_btn.clicked.connect(self.pause_requested.emit)
        self.restart_btn.clicked.connect(self.controller.restart)
        right.addLayout(buttons)
        right.addStretch(1)
        side2 = QWidget()
        side2.setFixedWidth(330)
        side2.setLayout(right)
        root.addWidget(side2)

        self._timer = QTimer(self)
        self._timer.setInterval(380)
        self._timer.timeout.connect(self._tick)
        controller.state_changed.connect(self.refresh)
        controller.thinking_changed.connect(self._thinking)
        controller.rejected.connect(self._reject)
        controller.move_played.connect(self._clear_reject)
        settings.changed.connect(self.refresh)
        self.refresh()

    # ---- interaction ---------------------------------------------------
    def _on_cell(self, row: int, col: int) -> None:
        self.controller.human_move(row, col)

    def _reject(self, message: str) -> None:
        self._reject_text = message
        self._reject_match = self.controller.match_id
        self.refresh()

    def _clear_reject(self, _player: int = 0) -> None:
        self._reject_text = ""

    def _thinking(self, on: bool) -> None:
        if on:
            self._timer.start()
        else:
            self._timer.stop()
            self._dots = 0
        self.refresh()

    def _tick(self) -> None:
        self._dots = (self._dots + 1) % 4
        self.refresh()

    # ---- rendering (reads engine state through the controller) ----------
    def refresh(self) -> None:
        ctl = self.controller
        if ctl.config is None:
            return
        if self._reject_match != ctl.match_id:   # message from an earlier match
            self._reject_text = ""
        state = ctl.state
        score = ctl.manager.get_score()
        running = ctl.active and not state.game_over
        self.board.set_options(self.settings.show_legal_moves, self.settings.show_coordinates)
        self.board.set_position(state.board, ctl.hint_moves(), state.last_move)
        self.board.set_interactive(ctl.can_human_move)

        headline = ctl.headline()
        if ctl.thinking:
            headline = "AI is thinking" + "." * self._dots
        self.headline.setText(headline)
        self.move_label.setText(f"MOVE {state.move_number + 1}" if running else
                                f"{state.move_number} MOVES")
        self.notice.setText(ctl.notice or self._reject_text)
        self.notice.setVisible(bool(self.notice.text()))

        for card, info in zip(self.cards, ctl.players()):
            current = running and state.current_player == info.color
            if info.is_ai:
                detail = ctl.difficulty_line
                status = ("Thinking" + "." * self._dots) if ctl.thinking else \
                    ("Waiting for your move" if running else "")
                accent = True
            else:
                detail = ""
                if ctl.paused:
                    status, accent = "Paused", False
                elif current:
                    status, accent = "Your turn · Make a move", True
                elif running:
                    status, accent = "Waiting for opponent", False
                else:
                    status, accent = "", False
            if (current and not info.is_ai and ctl.config.mode != MODE_AI
                    and not ctl.paused):
                status = "Make a move"
            card.update_card(info.color, info.name, info.subtitle, score[info.color],
                             detail, status, current, accent)

        self.status.setText("Paused" if ctl.paused else
                            "Match complete" if state.game_over else "In progress")
        self.turn_tag.setText(ctl.status_tag())
        self.ratio.set_values(score[BLACK], score[WHITE])
        self.row_black.set(value=str(score[BLACK]))
        self.row_white.set(value=str(score[WHITE]))
        self.row_move.set(value=str(state.move_number + 1 if running else state.move_number))
        if ctl.config.mode == MODE_AI:
            self.row_algo.set("Algorithm", ctl.algorithm_name or "")
        else:
            self.row_algo.set("Mode", "Human vs Human")
        self.pause_btn.setEnabled(running)

        rows = []
        for e in reversed(ctl.timeline()[-5:]):
            if "event" in e:
                rows.append(("—", ctl.player_name(e["player"]), "Pass", ""))
            else:
                rows.append((str(e["move_number"]), ctl.player_name(e["player"]),
                             format_move(e["move"]), f"+{e['flipped_count']}"))
        footer = ""
        if state.move_history:
            last = state.move_history[-1]
            n = last["flipped_count"]
            who = ctl.player_name(last["player"])
            footer = (f"Last: {who} played {format_move(last['move'])} · "
                      f"{n} flipped")
        self.history.set_events(rows, footer)
