import random

import pytest

from game import BLACK, EMPTY, WHITE, copy_board, create_board
from game.rules import (
    get_flipped_discs,
    get_next_player,
    get_valid_moves,
    make_move,
)
from algorithms.greedy.greedy import get_best_move


def board_from(*rows):
    """Build a board from 8 strings: B = black, W = white, . = empty."""
    values = {"B": BLACK, "W": WHITE, ".": EMPTY}
    return [[values[char] for char in row] for row in rows]


def flips(board, move, player):
    return len(get_flipped_discs(board, move, player))


# Black's legal moves, in row-major order: (0, 3) flips 2, (2, 4) flips 3,
# (4, 2) flips 1. The best move is in the middle, so picking the first or
# the last legal move would fail.
UNEQUAL_FLIPS = board_from(
    "BWW.....",
    "........",
    "BWWW....",
    "........",
    "BW......",
    "........",
    "........",
    "........",
)


def test_greedy_returns_legal_move():
    board = create_board()
    move = get_best_move(board, BLACK)
    assert move in get_valid_moves(board, BLACK)


def test_greedy_does_not_modify_board():
    board = create_board()
    before = copy_board(board)
    rows = list(board)
    get_best_move(board, BLACK)
    assert board == before
    assert all(a is b for a, b in zip(board, rows))


def test_greedy_returns_none_when_no_moves():
    board = [[BLACK] * 8 for _ in range(8)]
    assert get_best_move(board, WHITE) is None


def test_greedy_returns_none_for_blocked_player_while_opponent_can_move():
    # None means "no legal move", not "game over": Black can still play.
    board = board_from("BW......", *["........"] * 7)
    assert get_valid_moves(board, WHITE) == []
    assert get_best_move(board, WHITE) is None
    assert get_best_move(board, BLACK) == (0, 2)
    assert get_next_player(board, BLACK) == BLACK  # White passes


def test_greedy_picks_move_with_most_flips():
    assert [flips(UNEQUAL_FLIPS, m, BLACK)
            for m in get_valid_moves(UNEQUAL_FLIPS, BLACK)] == [2, 3, 1]
    assert get_valid_moves(UNEQUAL_FLIPS, BLACK) == [(0, 3), (2, 4), (4, 2)]
    assert get_best_move(UNEQUAL_FLIPS, BLACK) == (2, 4)


def test_greedy_counts_flips_over_all_directions():
    # (3, 3) flips five discs in three directions; (7, 2) flips only one.
    board = board_from(
        "...B....",
        "...W....",
        "...W....",
        "BWW.WW..",
        "....W...",
        ".....B..",
        "........",
        "BW......",  # a second, weaker move: (7, 2) flips one disc
    )
    assert get_best_move(board, BLACK) == (3, 3)
    assert flips(board, (3, 3), BLACK) == 5
    others = [m for m in get_valid_moves(board, BLACK) if m != (3, 3)]
    assert others and all(flips(board, m, BLACK) < 5 for m in others)


def test_greedy_works_for_white():
    # Same layout as UNEQUAL_FLIPS with the colours swapped.
    board = [[-cell for cell in row] for row in UNEQUAL_FLIPS]
    assert get_best_move(board, WHITE) == (2, 4)


def test_greedy_breaks_ties_by_row_major_order():
    board = create_board()  # all four opening moves flip one disc
    assert {flips(board, m, BLACK) for m in get_valid_moves(board, BLACK)} == {1}
    assert get_best_move(board, BLACK) == get_valid_moves(board, BLACK)[0]
    assert get_best_move(board, BLACK) == (2, 3)


def test_greedy_is_deterministic():
    results = {get_best_move(UNEQUAL_FLIPS, BLACK) for _ in range(20)}
    assert len(results) == 1


def test_greedy_returns_plain_tuple_of_ints():
    move = get_best_move(create_board(), BLACK)
    assert type(move) is tuple and len(move) == 2
    assert all(type(value) is int for value in move)


@pytest.mark.parametrize("player", [0, 2, None, True, "B"])
def test_greedy_rejects_invalid_player(player):
    with pytest.raises(ValueError):
        get_best_move(create_board(), player)


@pytest.mark.parametrize("board", [None, [], [[0] * 8], [[0] * 8] * 7])
def test_greedy_rejects_invalid_board(board):
    with pytest.raises(ValueError):
        get_best_move(board, BLACK)


@pytest.mark.parametrize("seed", range(50))
def test_greedy_is_optimal_throughout_random_games(seed):
    rng = random.Random(seed)
    board, player = create_board(), BLACK
    while player is not None:
        moves = get_valid_moves(board, player)
        counts = [flips(board, m, player) for m in moves]
        before = copy_board(board)
        choice = get_best_move(board, player)
        assert board == before
        assert choice == moves[counts.index(max(counts))]  # first best, row-major
        board = make_move(board, rng.choice(moves), player)
        player = get_next_player(board, player)


def test_greedy_can_play_a_complete_game_against_itself():
    board, player = create_board(), BLACK
    while player is not None:
        move = get_best_move(board, player)
        assert move is not None
        board = make_move(board, move, player)
        player = get_next_player(board, player)
    assert all(
        not get_valid_moves(board, p) for p in (BLACK, WHITE)
    )
