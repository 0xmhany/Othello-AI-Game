"""Stress/audit tests for the project's Alpha-Beta implementation.

Run from the project root:
    python -m pytest -q tests/test_alpha_beta_stress.py

The oracle below is a separate, unpruned Minimax implementation. It shares
only the project's public rules and evaluation functions, not Alpha-Beta's
private search helpers.
"""
import random

import pytest

from game.board import BLACK, WHITE, create_board
from game.rules import get_valid_moves, make_move, get_next_player
from algorithms.minimax.minimax import evaluate, final_score
from algorithms.alpha_beta.alpha_beta import get_best_move as alpha_beta_move


def oracle_value(board, to_move, root_player, depth):
    moves = get_valid_moves(board, to_move)
    maximizing = (to_move == root_player)

    if not moves:
        next_player = get_next_player(board, -to_move)
        if next_player is None:
            return final_score(board, root_player)
        return oracle_value(board, next_player, root_player, depth)

    values = []
    for move in moves:
        child = make_move(board, move, to_move)
        next_player = get_next_player(child, to_move)
        if next_player is None:
            value = final_score(child, root_player)
        elif depth <= 1:
            value = evaluate(child, root_player)
        else:
            value = oracle_value(child, next_player, root_player, depth - 1)
        values.append(value)
    return max(values) if maximizing else min(values)


def oracle_best_move(board, player, depth):
    moves = get_valid_moves(board, player)
    if not moves:
        return None
    best_move, best_value = None, float("-inf")
    for move in moves:
        child = make_move(board, move, player)
        next_player = get_next_player(child, player)
        if next_player is None:
            value = final_score(child, player)
        elif depth <= 1:
            value = evaluate(child, player)
        else:
            value = oracle_value(child, next_player, player, depth - 1)
        if value > best_value:
            best_move, best_value = move, value
    return best_move


def reachable_positions(seed, wanted=8):
    """Return reproducible legal positions sampled along a complete game."""
    rng = random.Random(seed)
    board, player = create_board(), BLACK
    positions = []
    for _ in range(120):
        moves = get_valid_moves(board, player)
        if not moves:
            nxt = get_next_player(board, player)
            if nxt is None:
                break
            player = nxt
            continue
        if len(positions) < wanted:
            positions.append((board, player))
        board = make_move(board, rng.choice(moves), player)
        nxt = get_next_player(board, player)
        if nxt is None:
            break
        player = nxt
        if len(positions) >= wanted and rng.random() < 0.18:
            # Keep sampling spread across early, middle and late game.
            continue
    return positions


@pytest.mark.parametrize("seed", range(12))
@pytest.mark.parametrize("depth", [1, 2, 3])
def test_alpha_beta_matches_independent_minimax(seed, depth):
    positions = reachable_positions(seed + 101, wanted=8)
    assert len(positions) >= 5
    for board, player in positions:
        expected = oracle_best_move(board, player, depth)
        actual = alpha_beta_move(board, player, depth=depth)
        assert actual == expected, (
            f"seed={seed}, depth={depth}, player={player}, "
            f"expected={expected}, actual={actual}"
        )


@pytest.mark.parametrize("seed", [5, 17, 29, 41, 53, 67])
def test_search_does_not_mutate_board(seed):
    for board, player in reachable_positions(seed, wanted=8):
        before = [row[:] for row in board]
        alpha_beta_move(board, player, depth=3)
        assert board == before


def test_opening_move_is_legal_and_repeatable():
    board = create_board()
    for player in (BLACK, WHITE):
        first = alpha_beta_move(board, player, depth=3)
        assert first in get_valid_moves(board, player)
        assert alpha_beta_move(board, player, depth=3) == first


def test_no_legal_move_returns_none():
    # A full board is terminal and has no legal moves for either side.
    board = [[BLACK if (r + c) % 2 else WHITE for c in range(8)]
             for r in range(8)]
    assert alpha_beta_move(board, BLACK, depth=2) is None
    assert alpha_beta_move(board, WHITE, depth=2) is None


@pytest.mark.parametrize("bad_depth", [0, -1, 1.5, True, None, "3"])
def test_invalid_depth_is_rejected(bad_depth):
    with pytest.raises(ValueError):
        alpha_beta_move(create_board(), BLACK, depth=bad_depth)


@pytest.mark.parametrize("bad_player", [0, 2, -2, True, None, "BLACK"])
def test_invalid_player_is_rejected(bad_player):
    with pytest.raises(ValueError):
        alpha_beta_move(create_board(), bad_player, depth=2)


def test_forced_pass_positions_are_handled_inside_search():
    """Find reachable positions where a move forces the opponent to pass."""
    found = 0
    for seed in range(40):
        rng = random.Random(seed + 900)
        board, player = create_board(), BLACK
        for _ in range(120):
            moves = get_valid_moves(board, player)
            if not moves:
                nxt = get_next_player(board, player)
                if nxt is None:
                    break
                player = nxt
                continue
            for move in moves:
                child = make_move(board, move, player)
                if not get_valid_moves(child, -player) and get_valid_moves(child, player):
                    # Search from the position before the forcing move.
                    expected = oracle_best_move(board, player, 3)
                    actual = alpha_beta_move(board, player, depth=3)
                    assert actual == expected
                    found += 1
                    break
            board = make_move(board, rng.choice(moves), player)
            nxt = get_next_player(board, player)
            if nxt is None:
                break
            player = nxt
            if found >= 10:
                return
    assert found >= 5, f"Only found {found} forced-pass examples"


def test_internal_move_ordering_is_a_stable_permutation():
    from algorithms.alpha_beta.alpha_beta import _ordered
    from algorithms.minimax.minimax import POSITION_WEIGHTS
    moves = [(0, 1), (1, 1), (0, 0), (3, 3), (2, 0), (0, 2)]
    ordered = _ordered(moves)
    assert sorted(ordered) == sorted(moves)                       # nothing lost
    weights = [POSITION_WEIGHTS[r][c] for r, c in ordered]
    assert weights == sorted(weights, reverse=True)               # best square first
    assert ordered[0] == (0, 0) and ordered[-1] == (1, 1)
    assert _ordered([(2, 0), (0, 2)]) == [(2, 0), (0, 2)]         # tie keeps row-major
