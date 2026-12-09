"""Board representation: constants, creation, copying and validation.

A board is a list of 8 rows of 8 ints, indexed ``board[row][col]``.
Row 0, column 0 is A1 (top-left), so ``(3, 2)`` is C4.
"""

EMPTY = 0
BLACK = 1
WHITE = -1  # The opponent of ``player`` is always ``-player``.

BOARD_SIZE = 8

Board = list[list[int]]
Move = tuple[int, int]  # (row, col), zero-based


def create_board() -> Board:
    """Return a new board with the standard four-disc opening position."""
    board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
    board[3][3] = WHITE  # D4
    board[3][4] = BLACK  # E4
    board[4][3] = BLACK  # D5
    board[4][4] = WHITE  # E5
    return board


def validate_board(board: Board) -> bool:
    """Return True if ``board`` is an 8x8 list of lists of -1, 0 or 1.

    This function never raises. Functions that *use* a board raise
    ``ValueError`` when this returns False.
    """
    if not isinstance(board, list) or len(board) != BOARD_SIZE:
        return False
    return all(
        isinstance(row, list)
        and len(row) == BOARD_SIZE
        # ``type(...) is int`` rejects True, False and 1.0.
        and all(type(cell) is int and cell in (EMPTY, BLACK, WHITE)
                for cell in row)
        for row in board
    )


def require_valid_board(board: Board) -> None:
    """Raise ``ValueError`` if ``board`` is not a valid Othello board."""
    if not validate_board(board):
        raise ValueError("board must be an 8x8 list containing only -1, 0, 1")


def copy_board(board: Board) -> Board:
    """Return an independent copy of ``board``, including every row."""
    require_valid_board(board)
    return [row[:] for row in board]
