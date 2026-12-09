"""Match flow: game state, turns, forced passes and history."""

from copy import deepcopy
from dataclasses import dataclass, field

from game import rules
from game.board import BLACK, Board, Move, create_board


@dataclass
class GameState:
    """Everything that describes a match at one moment.

    Attributes:
        board: Current 8x8 board.
        current_player: BLACK or WHITE. Meaningless once ``game_over`` is True.
        last_move: Last disc placed as ``(row, col)``; passes do not change it.
        move_number: Number of moves COMPLETED (0 at the start).
        move_history: One dict per move: move_number, player, move,
            flipped_positions, flipped_count.
        pass_history: One dict per forced pass: event, player, move_number.
            ``move_number`` is the move that caused the pass.
        game_over: True once neither player can move.
        winner: BLACK, WHITE, or None (draw, or game still running).
    """

    board: Board = field(default_factory=create_board)
    current_player: int = BLACK
    last_move: Move | None = None
    move_number: int = 0
    move_history: list[dict] = field(default_factory=list)
    pass_history: list[dict] = field(default_factory=list)
    game_over: bool = False
    winner: int | None = None


class GameManager:
    """Controls one match. The GUI and the application talk to this class."""

    def __init__(self) -> None:
        self._state = GameState()

    def reset(self) -> None:
        """Start a new game."""
        self._state = GameState()

    def get_state(self) -> GameState:
        """Return a snapshot. Changing it does not affect the real match."""
        return deepcopy(self._state)

    def get_valid_moves(self) -> list[Move]:
        """Return legal moves for the current player (``[]`` after the end)."""
        if self._state.game_over:
            return []
        return rules.get_valid_moves(
            self._state.board, self._state.current_player
        )

    def get_score(self) -> dict[int, int]:
        """Return ``{BLACK: count, WHITE: count}`` for the current board."""
        return rules.get_score(self._state.board)

    def play_move(self, move: Move, player: int) -> GameState:
        """Play ``move`` for ``player`` and return the new state snapshot.

        Raises ``ValueError`` if the game is over, it is not ``player``'s turn,
        or the move is illegal. A rejected call leaves the state unchanged.
        """
        state = self._state
        if state.game_over:
            raise ValueError("the game is already over")
        if player != state.current_player:
            raise ValueError(f"it is not player {player!r}'s turn")

        # Both calls run before any state change, so errors are harmless.
        flipped = rules.get_flipped_discs(state.board, move, player)
        new_board = rules.make_move(state.board, move, player)

        state.board = new_board
        state.last_move = move
        state.move_number += 1
        state.move_history.append({
            "move_number": state.move_number,
            "player": player,
            "move": move,
            "flipped_positions": flipped,
            "flipped_count": len(flipped),
        })
        self._advance_turn(player)
        return self.get_state()

    def _advance_turn(self, mover: int) -> None:
        state = self._state
        next_player = rules.get_next_player(state.board, mover)
        if next_player is None:
            # No pass is recorded: there is no turn left to pass.
            state.game_over = True
            state.winner = rules.get_winner(state.board)
            return
        if next_player == mover:
            state.pass_history.append({
                "event": "PASS",
                "player": -mover,
                "move_number": state.move_number,
            })
        state.current_player = next_player
