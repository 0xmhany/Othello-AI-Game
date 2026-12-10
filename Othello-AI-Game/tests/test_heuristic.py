from game import create_board, BLACK, WHITE
from evaluation.heuristic import evaluate


def test_opening_is_balanced():
    board = create_board()
    assert evaluate(board, BLACK) == 0


def test_symmetry_between_players():
    board = create_board()
    board[0][0] = BLACK
    assert evaluate(board, BLACK) == -evaluate(board, WHITE)


def test_corner_is_good_for_owner():
    board = create_board()
    board[0][0] = BLACK
    assert evaluate(board, BLACK) > 0