import pytest

from game.board import (
    BLACK, BOARD_SIZE, EMPTY, WHITE, copy_board, create_board, validate_board,
)


def test_constants():
    assert (EMPTY, BLACK, WHITE, BOARD_SIZE) == (0, 1, -1, 8)


def test_initial_arrangement():
    board = create_board()
    assert len(board) == 8 and all(len(row) == 8 for row in board)
    discs = {(r, c): board[r][c]
             for r in range(8) for c in range(8) if board[r][c] != EMPTY}
    assert discs == {(3, 3): WHITE, (3, 4): BLACK,
                     (4, 3): BLACK, (4, 4): WHITE}
    assert validate_board(board)


def test_rows_are_independent():
    board = create_board()
    board[0][0] = BLACK
    assert board[1][0] == EMPTY
    assert create_board()[0][0] == EMPTY


def test_copy_is_independent():
    original = create_board()
    clone = copy_board(original)
    assert clone == original
    assert all(a is not b for a, b in zip(original, clone))
    clone[3][3] = BLACK
    assert original == create_board()


@pytest.mark.parametrize("board", [
    None,
    [],
    [[0] * 8 for _ in range(7)],
    [[0] * 8 for _ in range(9)],
    [[0] * 7 for _ in range(8)],
    [[0] * 8 for _ in range(7)] + [[0] * 9],
    tuple([0] * 8 for _ in range(8)),    # outer container is not a list
])
def test_invalid_dimensions(board):
    assert validate_board(board) is False
    with pytest.raises(ValueError):
        copy_board(board)


@pytest.mark.parametrize("value", [2, -2, None, "B", 1.0, True])
def test_invalid_cell_values(value):
    board = create_board()
    board[5][5] = value
    assert validate_board(board) is False
    with pytest.raises(ValueError):
        copy_board(board)


@pytest.mark.parametrize("row", [(0,) * 8, "00000000", None, 0, range(8)])
def test_invalid_row_types(row):
    board = create_board()
    board[7] = row
    assert validate_board(board) is False
    with pytest.raises(ValueError):
        copy_board(board)


@pytest.mark.parametrize("cell", [0, 2])
def test_validation_does_not_modify_input(cell):
    board = create_board()
    board[0][0] = cell
    before = [row[:] for row in board]
    rows = list(board)
    validate_board(board)
    assert board == before
    assert all(a is b for a, b in zip(board, rows))


def test_copy_separates_rows_that_were_shared():
    clone = copy_board([[EMPTY] * 8] * 8)
    clone[0][0] = BLACK
    assert clone[1][0] == EMPTY


def test_each_new_board_is_independent():
    first = create_board()
    first[0][0] = BLACK
    assert create_board()[0][0] == EMPTY


def test_copy_keeps_content_and_stays_valid_after_changes():
    board = create_board()
    board[0][0] = WHITE
    duplicate = copy_board(board)
    assert duplicate == board and validate_board(duplicate)
    duplicate[0][0] = BLACK
    assert board[0][0] == WHITE and validate_board(board)
