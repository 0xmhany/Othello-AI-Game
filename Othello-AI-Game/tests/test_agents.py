from game import create_board, copy_board, BLACK, WHITE
from game.rules import get_valid_moves, get_flipped_discs
from algorithms.greedy.greedy import get_best_move


def test_greedy_returns_legal_move():
    board = create_board()
    move = get_best_move(board, BLACK)
    assert move in get_valid_moves(board, BLACK)


def test_greedy_does_not_modify_board():
    board = create_board()
    before = copy_board(board)
    get_best_move(board, BLACK)
    assert board == before


def test_greedy_returns_none_when_no_moves():
    board = [[BLACK] * 8 for _ in range(8)]
    assert get_best_move(board, WHITE) is None


def test_greedy_picks_max_flips():
    board = create_board()
    move = get_best_move(board, BLACK)
    best = max(len(get_flipped_discs(board, m, BLACK))
               for m in get_valid_moves(board, BLACK))
    assert len(get_flipped_discs(board, move, BLACK)) == best