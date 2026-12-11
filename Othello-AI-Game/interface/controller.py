"""Game controller: the only GUI-side code that talks to GameManager.

Responsibilities (see docs/integration_contracts.md):
* maps colours to Player 1 / Player 2 / human / AI,
* asks the right source for the next move after every play_move,
* runs the AI in a worker thread with a COPY of the board,
* discards AI results that belong to an earlier match (match id),
* validates every move through GameManager.play_move (no rules here).

Game mode changes only this class's behaviour, never the engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from PySide6.QtCore import QObject, QThreadPool, QTimer, Signal

from game import BLACK, WHITE, GameManager, copy_board
from interface.ai_adapter import Agent, load_agent, unavailable_reason
from interface.ai_worker import AIWorker

MODE_AI = "ai"
MODE_PVP = "pvp"
COLOR_NAMES = {BLACK: "Black", WHITE: "White"}
COLUMNS = "ABCDEFGH"


def format_move(move) -> str:
    row, col = move
    return f"{COLUMNS[col]}{row + 1}"


@dataclass(frozen=True)
class GameConfig:
    mode: str                      # MODE_AI or MODE_PVP
    player_color: int              # colour of the human / Player 1
    difficulty: Optional[str] = None


@dataclass(frozen=True)
class PlayerInfo:
    color: int
    name: str
    subtitle: str
    is_ai: bool


@dataclass(frozen=True)
class MatchResult:
    eyebrow: str
    title: str
    subtitle: str
    detail: str
    tag: str
    icon: str
    black_name: str
    white_name: str
    black_score: int
    white_score: int
    winner: Optional[int]
    total_moves: int
    footer_left: str
    footer_right: str


class GameController(QObject):
    state_changed = Signal()
    thinking_changed = Signal(bool)
    move_played = Signal(int)
    match_finished = Signal()
    rejected = Signal(str)
    error = Signal(str)

    def __init__(self, agent_loader: Callable[[str], Optional[Agent]] = load_agent,
                 ai_delay_ms: int = 350, parent=None) -> None:
        super().__init__(parent)
        self.manager = GameManager()
        self.config: Optional[GameConfig] = None
        self.match_id = 0
        self.active = False       # a match is in progress (not over)
        self.paused = False
        self.thinking = False
        self.notice = ""
        self._agent: Optional[Agent] = None
        self._agent_loader = agent_loader
        self._ai_delay_ms = ai_delay_ms
        self._pending: Optional[tuple] = None  # AI move waiting for Resume
        self._workers: list[AIWorker] = []
        self._pool = QThreadPool(self)
        # Two threads: after Restart the new match's search must not wait for
        # a stale search that cannot be cancelled (see _invalidate).
        self._pool.setMaxThreadCount(2)

    # ---- match lifecycle -------------------------------------------------
    def start_match(self, config: GameConfig) -> None:
        agent = None
        if config.mode == MODE_AI:
            if config.difficulty is None:
                raise ValueError("a difficulty is required for Human vs AI")
            agent = self._agent_loader(config.difficulty)
            if agent is None:
                reason = unavailable_reason(config.difficulty)
                raise ValueError(f"{config.difficulty} is not available"
                                 + (f": {reason}" if reason else ""))
        elif config.mode != MODE_PVP:
            raise ValueError(f"unknown game mode {config.mode!r}")
        if config.player_color not in (BLACK, WHITE):
            raise ValueError("player_color must be BLACK or WHITE")
        self._invalidate()
        self.config = config
        self._agent = agent
        self.manager.reset()
        self.notice = ""
        self.active = True
        self.state_changed.emit()
        self._advance()

    def restart(self) -> None:
        if self.config is not None:
            self.start_match(self.config)

    def leave_match(self) -> None:
        """Main Menu: abandon the match and ignore any in-flight AI result."""
        self._invalidate()
        self.active = False
        self.state_changed.emit()

    def _invalidate(self) -> None:
        self.match_id += 1
        self._pending = None
        # Drop searches that were queued but have not started. A search that
        # is already running cannot be cancelled; its result is ignored by
        # the match-id check in _on_ai_result.
        self._workers = [w for w in self._workers if not self._pool.tryTake(w)]
        self.paused = False
        if self.thinking:
            self.thinking = False
            self.thinking_changed.emit(False)

    def pause(self) -> None:
        if self.active and not self.paused:
            self.paused = True
            self.state_changed.emit()

    def resume(self) -> None:
        if not self.paused:
            return
        self.paused = False
        self.state_changed.emit()
        if self._pending is not None:
            mid = self.match_id
            QTimer.singleShot(0, lambda: self._apply_pending(mid))
        else:
            self._advance()

    # ---- identities ------------------------------------------------------
    def is_ai(self, color: int) -> bool:
        c = self.config
        return bool(c and c.mode == MODE_AI and color == -c.player_color)

    def player_name(self, color: int) -> str:
        c = self.config
        if c is None:
            return COLOR_NAMES[color]
        if c.mode == MODE_AI:
            return "AI Opponent" if self.is_ai(color) else "You"
        return "Player 1" if color == c.player_color else "Player 2"

    def players(self) -> list[PlayerInfo]:
        """Both players in display order (human / Player 1 first)."""
        c = self.config
        first = c.player_color if c else BLACK
        return [PlayerInfo(col, self.player_name(col),
                           f"{COLOR_NAMES[col]} discs", self.is_ai(col))
                for col in (first, -first)]

    @property
    def algorithm_name(self) -> Optional[str]:
        return self._agent.info.algorithm if self._agent else None

    @property
    def difficulty_line(self) -> str:
        if not self._agent:
            return ""
        return f"{self._agent.info.difficulty} · {self._agent.info.algorithm}"

    # ---- read-only views for the GUI (all data comes from the engine) -----
    @property
    def state(self):
        return self.manager.get_state()

    @property
    def can_human_move(self) -> bool:
        if not (self.active and not self.paused and not self.thinking):
            return False
        state = self.manager.get_state()
        return not state.game_over and not self.is_ai(state.current_player)

    def hint_moves(self) -> list:
        return self.manager.get_valid_moves() if self.can_human_move else []

    def headline(self) -> str:
        state = self.manager.get_state()
        if state.game_over:
            return "Match complete."
        if self.paused:
            return "Game paused."
        if self.thinking or self.is_ai(state.current_player):
            return "AI is thinking…"
        if self.config and self.config.mode == MODE_AI:
            return "Your turn. Make it count."
        return f"{self.player_name(state.current_player)}'s turn. Make it count."

    def status_tag(self) -> str:
        state = self.manager.get_state()
        if state.game_over:
            return "FINISHED"
        if self.paused:
            return "PAUSED"
        if self.thinking or self.is_ai(state.current_player):
            return "AI THINKING"
        if self.config and self.config.mode == MODE_AI:
            return "YOUR TURN"
        return f"{self.player_name(state.current_player).upper()}'S TURN"

    def timeline(self) -> list[dict]:
        state = self.manager.get_state()
        events = state.move_history + state.pass_history
        return sorted(events, key=lambda e: (e["move_number"], "event" in e))

    def result(self) -> Optional[MatchResult]:
        state = self.manager.get_state()
        if not state.game_over or self.config is None:
            return None
        score = self.manager.get_score()
        black, white = score[BLACK], score[WHITE]
        diff = abs(black - white)
        discs = "disc" if diff == 1 else "discs"
        winner = state.winner
        c = self.config
        if c.mode == MODE_AI:
            right = self._agent.info.algorithm if self._agent else ""
            left = f"{self._agent.info.difficulty} difficulty" if self._agent else ""
            if winner is None:
                data = ("Draw.", "Evenly matched.", "You and the AI finished "
                        "with the same number of discs.", "DRAW", "=")
            elif winner == c.player_color:
                data = ("Victory.", "Beautifully played.",
                        f"You outplayed the AI and finished {diff} {discs} ahead. "
                        "A sharp strategy deserves another round.", "YOU WIN", "✓")
            else:
                data = ("Defeat.", "Not this time.",
                        f"The AI finished {diff} {discs} ahead. Every game "
                        "teaches something.", "AI WINS", "✕")
        else:
            left, right = "Human vs Human", "Standard rules"
            if winner is None:
                data = ("Draw.", "Evenly matched.", "Both players finished "
                        "with the same number of discs.", "DRAW", "=")
            else:
                who = self.player_name(winner)
                data = (f"{who} wins.", "Well played.",
                        f"{who} ({COLOR_NAMES[winner]}) finished {diff} {discs} "
                        "ahead.", f"{who.upper()} WINS", "✓")
        title, subtitle, detail, tag, icon = data
        return MatchResult(
            "MATCH COMPLETE", title, subtitle, detail, tag, icon,
            self.player_name(BLACK), self.player_name(WHITE), black, white,
            winner, state.move_number, left, right)

    # ---- input -----------------------------------------------------------
    def human_move(self, row: int, col: int) -> bool:
        """Handle a click. Returns True if the engine accepted the move."""
        if not self.can_human_move:
            return False
        player = self.manager.get_state().current_player
        try:
            self._play((row, col), player)
        except ValueError:
            self.rejected.emit("That square isn't a legal move.")
            return False
        return True

    # ---- turn flow -------------------------------------------------------
    def _play(self, move, player: int) -> None:
        before = len(self.manager.get_state().pass_history)
        state = self.manager.play_move(move, player)  # raises ValueError
        passes = state.pass_history[before:]
        # A pass message stays until a HUMAN moves, so it is still on screen
        # when the AI plays twice in a row after the human's pass.
        if not self.is_ai(player):
            self.notice = ""
        for p in passes:
            who = p["player"]
            verb = "have" if self.player_name(who) == "You" else "has"
            self.notice = (f"{self.player_name(who)} ({COLOR_NAMES[who]}) {verb} "
                           f"no legal moves. Turn passes to "
                           f"{self.player_name(-who)}.")
        self.move_played.emit(player)
        self.state_changed.emit()
        self._advance()

    def _advance(self) -> None:
        if not self.active or self.paused or self.thinking:
            return
        state = self.manager.get_state()
        if state.game_over:
            self.active = False
            self.state_changed.emit()
            self.match_finished.emit()
            return
        if self.is_ai(state.current_player):
            self._request_ai(state)

    def _request_ai(self, state) -> None:
        self.thinking = True
        self.thinking_changed.emit(True)
        self.state_changed.emit()
        worker = AIWorker(self.match_id, copy_board(state.board),
                          state.current_player, self._agent.choose_move)
        worker.signals.finished.connect(self._on_ai_result)
        worker.signals.failed.connect(self._on_ai_failed)
        self._workers.append(worker)
        self._pool.start(worker)

    def _on_ai_result(self, match_id: int, move, player: int) -> None:
        self._workers = [w for w in self._workers if w._match_id != match_id
                         or w.signals is not self.sender()]
        if match_id != self.match_id:
            return  # computed for an earlier match
        self._pending = (move, player)
        QTimer.singleShot(self._ai_delay_ms, lambda: self._apply_pending(match_id))

    def _on_ai_failed(self, match_id: int, message: str) -> None:
        self._workers = [w for w in self._workers if w.signals is not self.sender()]
        if match_id != self.match_id:
            return
        self.thinking = False
        self.thinking_changed.emit(False)
        self.state_changed.emit()
        self.error.emit(f"The AI failed: {message}")

    def _apply_pending(self, match_id: int) -> None:
        if match_id != self.match_id or self._pending is None or self.paused:
            return  # stale, nothing to do, or waiting for Resume
        move, player = self._pending
        self._pending = None
        self.thinking = False
        self.thinking_changed.emit(False)
        try:
            if move is None:
                raise ValueError("the AI returned no move")
            self._play(tuple(move), player)
        except ValueError as exc:  # the engine is the judge of legality
            self.state_changed.emit()
            self.error.emit(f"The engine rejected the AI move: {exc}")
