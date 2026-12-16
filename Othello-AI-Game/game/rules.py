"""Pure Othello rules.

Every function depends only on its arguments, and none of them modifies the
board it receives.
This module knows nothing about turn history, the GUI or the AI.
"""

from game.board import (
    BLACK,
    BOARD_SIZE,
    EMPTY,
    WHITE,
    Board,
    Move,
    copy_board,
    require_valid_board,
)

DIRECTIONS = (
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1), (0, 1),
    (1, -1), (1, 0), (1, 1),
)


def _rays(row: int, col: int) -> tuple:
    """Lines from a square that are long enough (2+) to capture something."""
    rays = []
    for row_step, col_step in DIRECTIONS:
        ray = []
        r, c = row + row_step, col + col_step
        while 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE:
            ray.append((r, c))
            r, c = r + row_step, c + col_step
        if len(ray) > 1:
            rays.append((ray[0][0], ray[0][1], tuple(ray)))
    return tuple(rays)


# Computed once, so the search never repeats bounds checks.
_SQUARES = tuple(
    (row, col, _rays(row, col))
    for row in range(BOARD_SIZE)
    for col in range(BOARD_SIZE)
)


def _require_player(player: int) -> None:
    if type(player) is not int or player not in (BLACK, WHITE):
        raise ValueError(f"player must be BLACK (1) or WHITE (-1): {player!r}")


def _is_inside(row: int, col: int) -> bool:
    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE


def _captures(board: Board, move: Move, player: int) -> list[Move]:
    """Capture logic without input validation (board must already be valid)."""
    if not (isinstance(move, tuple) and len(move) == 2
            and all(type(value) is int for value in move)):
        return []
    row, col = move
    # The bounds check also stops negative indexes wrapping around.
    if not _is_inside(row, col) or board[row][col] != EMPTY:
        return []

    captured: list[Move] = []
    for row_step, col_step in DIRECTIONS:
        line: list[Move] = []
        r, c = row + row_step, col + col_step
        while _is_inside(r, c) and board[r][c] == -player:
            line.append((r, c))
            r, c = r + row_step, c + col_step
        # The line counts only if it is closed by the player's own disc.
        if line and _is_inside(r, c) and board[r][c] == player:
            captured.extend(line)
    return captured


def _valid_moves(board: Board, player: int) -> list[Move]:
    """Legal moves without input validation (board must already be valid)."""
    opponent = -player
    moves = []
    append = moves.append
    for row, col, rays in _SQUARES:
        if board[row][col]:  # occupied
            continue
        for first_row, first_col, ray in rays:
            if board[first_row][first_col] != opponent:
                continue
            for r, c in ray:
                value = board[r][c]
                if value != opponent:
                    break
            if value == player:
                append((row, col))
                break  # one capturing line is enough
    return moves


def _make_move(board: Board, move: Move, player: int) -> Board:
    """``make_move`` without validation, for AI search on legal moves."""
    new_board = [line[:] for line in board]
    row, col = move
    for r, c in _captures(board, move, player):
        new_board[r][c] = player
    new_board[row][col] = player
    return new_board


def get_flipped_discs(board: Board, move: Move, player: int) -> list[Move]:
    """Return the positions ``move`` would flip, or ``[]`` if it is illegal.

    Raises ``ValueError`` for an invalid board or player.
    """
    require_valid_board(board)
    _require_player(player)
    return _captures(board, move, player)


def is_valid_move(board: Board, move: Move, player: int) -> bool:
    """Return True if ``player`` may legally play ``move``."""
    return bool(get_flipped_discs(board, move, player))


def get_valid_moves(board: Board, player: int) -> list[Move]:
    """Return all legal moves in row-major order (``[]`` if there are none)."""
    require_valid_board(board)
    _require_player(player)
    return _valid_moves(board, player)


def has_valid_moves(board: Board, player: int) -> bool:
    """Return True if ``player`` has at least one legal move."""
    require_valid_board(board)
    _require_player(player)
    return any(
        _captures(board, (row, col), player)
        for row in range(BOARD_SIZE)
        for col in range(BOARD_SIZE)
    )


def make_move(board: Board, move: Move, player: int) -> Board:
    """Return a NEW board with ``move`` played and all captures flipped.

    Raises ``ValueError`` if the move is illegal. ``board`` is never changed.
    """
    captured = get_flipped_discs(board, move, player)
    if not captured:
        raise ValueError(f"illegal move {move!r} for player {player}")
    new_board = copy_board(board)
    for row, col in [move, *captured]:
        new_board[row][col] = player
    return new_board


def get_score(board: Board) -> dict[int, int]:
    """Return ``{BLACK: black_count, WHITE: white_count}``."""
    require_valid_board(board)
    return {
        player: sum(row.count(player) for row in board)
        for player in (BLACK, WHITE)
    }


def is_game_over(board: Board) -> bool:
    """Return True if neither player can move (this includes a full board)."""
    return not has_valid_moves(board, BLACK) and not has_valid_moves(
        board, WHITE
    )


def get_next_player(board: Board, last_player: int) -> int | None:
    """Return who moves after ``last_player``, applying the pass rule.

    * the opponent, if the opponent has a legal move;
    * ``last_player`` again, if only they can move (the opponent passes);
    * ``None``, if neither can move (game over).

    Shared by the GameManager and AI search so both treat passes identically.
    Raises ``ValueError`` for an invalid board or player.
    """
    # Check before negating: -True is a valid int and -None is a TypeError.
    _require_player(last_player)
    if has_valid_moves(board, -last_player):
        return -last_player
    if has_valid_moves(board, last_player):
        return last_player
    return None


def get_winner(board: Board) -> int | None:
    """Return the colour with more discs, or ``None`` if the counts are equal.

    This only compares disc counts, so calling it before the game ends gives
    the current leader, not a winner. Check ``is_game_over`` first.
    """
    score = get_score(board)
    if score[BLACK] > score[WHITE]:
        return BLACK
    if score[WHITE] > score[BLACK]:
        return WHITE
    return None
