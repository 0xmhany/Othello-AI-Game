"""Independent checks of the engine: known node counts and a from-scratch
reference implementation. Nothing here imports the code under test to compute
the expected values."""

import random

import pytest

from game import BLACK, WHITE, GameManager, create_board
from game.rules import get_next_player, get_valid_moves, make_move

# Number of distinct move sequences from the opening position (OEIS A124004;
# a forced pass does not use up a ply).
PERFT = {1: 4, 2: 12, 3: 56, 4: 244, 5: 1396, 6: 8200}


def _perft(board, player, depth):
    if depth == 0:
        return 1
    total = 0
    for move in get_valid_moves(board, player):
        child = make_move(board, move, player)
        if depth == 1:
            total += 1
            continue
        nxt = get_next_player(child, player)
        if nxt is not None:
            total += _perft(child, nxt, depth - 1)
    return total


@pytest.mark.parametrize("depth", sorted(PERFT))
def test_perft_matches_published_node_counts(depth):
    assert _perft(create_board(), BLACK, depth) == PERFT[depth]


_DIRS = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)]


def _reference_flips(board, row, col, player):
    if board[row][col] != 0:
        return set()
    out = set()
    for dr, dc in _DIRS:
        line, r, c = [], row + dr, col + dc
        while 0 <= r < 8 and 0 <= c < 8 and board[r][c] == -player:
            line.append((r, c))
            r, c = r + dr, c + dc
        if line and 0 <= r < 8 and 0 <= c < 8 and board[r][c] == player:
            out |= set(line)
    return out


@pytest.mark.parametrize("seed", range(60))
def test_random_game_agrees_with_reference_implementation(seed):
    rng = random.Random(seed)
    gm = GameManager()
    while not gm.get_state().game_over:
        state = gm.get_state()
        player = state.current_player
        expected_moves = [(r, c) for r in range(8) for c in range(8)
                          if _reference_flips(state.board, r, c, player)]
        assert gm.get_valid_moves() == expected_moves
        assert expected_moves, "the current player always has a move"
        move = rng.choice(expected_moves)
        flips = _reference_flips(state.board, move[0], move[1], player)
        new = gm.play_move(move, player)
        entry = new.move_history[-1]
        assert set(entry["flipped_positions"]) == flips
        assert entry["flipped_count"] == len(flips) and entry["player"] == player
        expected_board = [row[:] for row in state.board]
        expected_board[move[0]][move[1]] = player
        for r, c in flips:
            expected_board[r][c] = player
        assert new.board == expected_board
        assert state.board != new.board          # the old snapshot is untouched
    final = gm.get_state()
    score = gm.get_score()
    leader = BLACK if score[BLACK] > score[WHITE] else WHITE if score[WHITE] > score[BLACK] else None
    assert final.winner == leader
    assert all(not _reference_flips(final.board, r, c, p)
               for r in range(8) for c in range(8) for p in (BLACK, WHITE))
    assert len(final.move_history) == final.move_number
    assert all("event" not in e for e in final.move_history)
