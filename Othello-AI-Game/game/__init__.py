"""Othello game engine: standard library only, no GUI or AI imports."""

from game.board import (
    BLACK,
    BOARD_SIZE,
    EMPTY,
    WHITE,
    copy_board,
    create_board,
    validate_board,
)
from game.game_manager import GameManager, GameState
from game.rules import (
    DIRECTIONS,
    get_flipped_discs,
    get_next_player,
    get_score,
    get_valid_moves,
    get_winner,
    has_valid_moves,
    is_game_over,
    is_valid_move,
    make_move,
)

__all__ = [
    "BLACK", "BOARD_SIZE", "DIRECTIONS", "EMPTY", "WHITE",
    "GameManager", "GameState",
    "copy_board", "create_board", "validate_board",
    "get_flipped_discs", "get_next_player", "get_score", "get_valid_moves",
    "get_winner", "has_valid_moves", "is_game_over", "is_valid_move",
    "make_move",
]
