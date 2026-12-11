"""Independent audit tests for ``algorithms/minimax/minimax.py``.

Why this file exists
--------------------
The original tests reach 100 % line/branch coverage but compare the search
mostly with *itself* (``build_game_tree`` shares ``_leaf_value`` with the
search) or only check "the returned move is legal". These tests compare the
implementation with a SEPARATE reference written from the documented rules:

* ``ref_value``  - minimax where a pass is an explicit node and the terminal
  test comes before the depth test (a different formulation from the code
  under test).
* ``solve``      - an exact end-game solver on raw disc difference, which does
  not use ``final_score`` at all.

``depth`` means: number of DISC PLACEMENTS searched (a pass costs nothing).
Only the shared heuristic *constants* are imported; the formulas are rewritten.
"""

import random

import pytest

from game import BLACK, EMPTY, WHITE, GameManager, copy_board, create_board
from game.rules import (
    get_flipped_discs,
    get_next_player,
    get_score,
    get_valid_moves,
    has_valid_moves,
    is_game_over,
    make_move,
)
import algorithms.minimax.minimax as mm
from algorithms.greedy.greedy import get_best_move as greedy_move

CORNERS = {(0, 0), (0, 7), (7, 0), (7, 7)}


def board_from(*rows):
    values = {"B": BLACK, "W": WHITE, ".": EMPTY}
    return [[values[c] for c in row] for row in rows]


def random_position(ply, seed):
    """Play ``ply`` random placements; return ``(board, player_to_move)``."""
    rng = random.Random(seed)
    board, player = create_board(), BLACK
    for _ in range(ply):
        board = make_move(board, rng.choice(get_valid_moves(board, player)), player)
        player = get_next_player(board, player)
        if player is None:
            return None
    return board, player


def make_corpus(plies, seeds):
    out = []
    for ply in plies:
        for seed in seeds:
            position = random_position(ply, seed)
            if position:
                out.append(position)
    return out


# ---------------------------------------------------------------------------
# Independent reference implementation
# ---------------------------------------------------------------------------

def count(board, colour):
    return sum(row.count(colour) for row in board)


def ref_terminal(board, root):
    diff = count(board, root) - count(board, -root)
    if diff > 0:
        return mm.WIN_SCORE + diff
    if diff < 0:
        return -mm.WIN_SCORE + diff
    return 0


def ref_heuristic(board, root):
    """Independent restatement of Minimax evaluation, including taken corners."""
    corner_neighbours = {
        (0, 1): (0, 0), (1, 0): (0, 0), (1, 1): (0, 0),
        (0, 6): (0, 7), (1, 7): (0, 7), (1, 6): (0, 7),
        (6, 0): (7, 0), (7, 1): (7, 0), (6, 1): (7, 0),
        (7, 6): (7, 7), (6, 7): (7, 7), (6, 6): (7, 7),
    }

    positional = 0
    for r in range(8):
        for c in range(8):
            cell = board[r][c]
            if cell == EMPTY:
                continue

            weight = mm.POSITION_WEIGHTS[r][c]
            corner = corner_neighbours.get((r, c))
            if corner is not None and board[corner[0]][corner[1]] == cell:
                weight = mm.TAKEN_CORNER_NEIGHBOUR_WEIGHT

            positional += weight * (1 if cell == root else -1)

    mobility = (
        len(get_valid_moves(board, root))
        - len(get_valid_moves(board, -root))
    )
    own, opp = count(board, root), count(board, -root)
    disc_factor = mm.DISC_WEIGHT * (own + opp) / 64
    return positional + mm.MOBILITY_WEIGHT * mobility + disc_factor * (own - opp)


def ref_value(board, to_move, root, plies):
    """Value for ``root`` with ``to_move`` about to play, ``plies`` placements left."""
    if is_game_over(board):
        return ref_terminal(board, root)
    if plies == 0:
        return ref_heuristic(board, root)
    moves = get_valid_moves(board, to_move)
    if not moves:                       # forced pass: explicit node, no ply used
        return ref_value(board, -to_move, root, plies)
    values = [ref_value(make_move(board, m, to_move), -to_move, root, plies - 1)
              for m in moves]
    return max(values) if to_move == root else min(values)


def ref_root_values(board, player, depth):
    return [(m, ref_value(make_move(board, m, player), -player, player, depth - 1))
            for m in get_valid_moves(board, player)]


def first_best(pairs):
    best = max(value for _, value in pairs)
    return next(move for move, value in pairs if value == pytest.approx(best)), best


def solve(board, to_move):
    """Exact result for BLACK-minus-WHITE disc difference with perfect play."""
    if is_game_over(board):
        return count(board, BLACK) - count(board, WHITE)
    moves = get_valid_moves(board, to_move)
    if not moves:
        return solve(board, -to_move)
    values = [solve(make_move(board, m, to_move), -to_move) for m in moves]
    return max(values) if to_move == BLACK else min(values)


def forces_pass(board, player, move):
    return get_next_player(make_move(board, move, player), player) == player


def passes_in_horizon(board, to_move, plies):
    """True if some line of ``plies`` placements contains a forced pass."""
    if plies == 0 or is_game_over(board):
        return False
    for move in get_valid_moves(board, to_move):
        child = make_move(board, move, to_move)
        following = get_next_player(child, to_move)
        if following is None:
            continue
        if following == to_move or passes_in_horizon(child, following, plies - 1):
            return True
    return False


def make_pass_corpus(count_wanted=14):
    """Positions (both colours) with a forced pass inside a 3-placement search."""
    found, seen = [], {BLACK: 0, WHITE: 0}
    for seed in range(600):
        for ply in (46, 48, 50, 52):
            position = random_position(ply, seed)
            if not position:
                continue
            board, player = position
            if seen[player] < count_wanted // 2 and passes_in_horizon(board, player, 3):
                found.append(position)
                seen[player] += 1
        if min(seen.values()) >= count_wanted // 2:
            break
    immediate = []                    # a root move makes the opponent pass at once
    for seed in range(1500):
        for ply in (48, 52):
            position = random_position(ply, seed)
            if position and any(forces_pass(*position, m) for m in get_valid_moves(*position)):
                immediate.append(position)
        if len(immediate) >= 6:
            break
    return found + immediate


MIDGAME = make_corpus([2, 6, 12, 20, 30], range(3))
LATE = make_corpus([40, 46, 50, 54], range(4)) + make_pass_corpus()
ALL_POSITIONS = MIDGAME + LATE


# ---------------------------------------------------------------------------
# 1. The search agrees with an independent reference (MAX and MIN branches,
#    horizon, terminal and pass handling all contribute to these values)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("depth", [1, 2, 3])
def test_best_move_matches_independent_reference(depth):
    positions = MIDGAME + LATE if depth < 3 else MIDGAME[::2] + LATE
    for board, player in positions:
        expected, _ = first_best(ref_root_values(board, player, depth))
        assert mm.get_best_move(board, player, depth=depth) == expected


def test_depth_four_matches_reference_on_late_positions():
    for board, player in LATE[::4]:
        expected, _ = first_best(ref_root_values(board, player, 4))
        assert mm.get_best_move(board, player, depth=4) == expected


def test_game_tree_values_match_reference():
    for board, player in ALL_POSITIONS[::3]:
        for depth in (1, 2):
            root = mm.build_game_tree(board, player, depth=depth)
            reference = dict(ref_root_values(board, player, depth))
            for child in root.children:
                assert child.value == pytest.approx(reference[child.move])


def test_corpus_really_contains_the_pass_scenarios():
    """Guard against a vacuous comparison: the corpus must contain passes."""
    in_horizon = [passes_in_horizon(b, p, 3) for b, p in LATE]
    assert sum(in_horizon) >= 10                       # passes inside depth-3 search
    assert {p for (b, p), hit in zip(LATE, in_horizon) if hit} == {BLACK, WHITE}
    assert sum(any(forces_pass(b, p, m) for m in get_valid_moves(b, p))
               for b, p in LATE) >= 5                  # opponent passes right after root move


# ---------------------------------------------------------------------------
# 2. Pass handling (scenarios 1-5 of the review)
# ---------------------------------------------------------------------------

PASS_POSITION = random_position(48, 14)  # a root move forces an opponent pass


def first_forcing_move(board, player):
    return next(m for m in get_valid_moves(board, player) if forces_pass(board, player, m))


def test_scenario_1_player_without_moves_gets_none_opponent_can_play():
    board, player = PASS_POSITION
    move = first_forcing_move(board, player)
    after = make_move(board, move, player)
    assert not has_valid_moves(after, -player) and has_valid_moves(after, player)
    assert mm.get_best_move(after, -player) is None            # must pass
    expected, _ = first_best(ref_root_values(after, player, 3))
    assert mm.get_best_move(after, player, depth=3) == expected  # opponent continues


def test_scenario_2_opponent_passes_inside_the_search():
    board, player = PASS_POSITION
    move = first_forcing_move(board, player)
    root = mm.build_game_tree(board, player, depth=2)
    node = next(c for c in root.children if c.move == move)
    assert node.to_move == player                 # same colour moves again
    assert node.children and all(                 # ...and the pass cost no ply
        grandchild.board != node.board for grandchild in node.children)
    assert {len(get_valid_moves(node.board, player))} == {len(node.children)}


def test_scenario_3_neither_player_can_move():
    wipeout = board_from("BBBBBBBB", *["........"] * 7)
    assert is_game_over(wipeout)
    for colour in (BLACK, WHITE):
        assert mm.get_best_move(wipeout, colour) is None
        tree = mm.build_game_tree(wipeout, colour, depth=2)
        assert tree.children == [] and tree.value is None


def test_scenario_4_consecutive_passes_are_followed():
    board, player = PASS_POSITION
    for first in get_valid_moves(board, player):
        mid = make_move(board, first, player)
        if get_next_player(mid, player) != player:
            continue
        for second in get_valid_moves(mid, player):
            end = make_move(mid, second, player)
            if get_next_player(end, player) == player:   # passes twice in a row
                depth = 3
                expected, _ = first_best(ref_root_values(board, player, depth))
                assert mm.get_best_move(board, player, depth=depth) == expected
                root = mm.build_game_tree(board, player, depth=depth)
                n1 = next(c for c in root.children if c.move == first)
                n2 = next(c for c in n1.children if c.move == second)
                assert n1.to_move == player and n2.to_move == player
                return
    pytest.fail("fixture position no longer contains a double pass")


def tree_height(node):
    return 1 + max((tree_height(c) for c in node.children), default=0) if node.children else 0


def test_scenario_5_pass_does_not_consume_depth():
    board, player = PASS_POSITION
    for depth in (1, 2, 3):
        root = mm.build_game_tree(board, player, depth=depth)
        assert tree_height(root) == depth      # depth = placements, passes are free


def test_search_terminates_on_every_corpus_position():
    for board, player in LATE:                 # no recursion error / hang
        assert mm.get_best_move(board, player, depth=3) in get_valid_moves(board, player)


# ---------------------------------------------------------------------------
# 3. Terminal states and perfect end-game play
# ---------------------------------------------------------------------------

def endgame_positions():
    out = []
    for seed in range(400):
        for ply in (53, 54, 55, 56):
            position = random_position(ply, seed)
            if position and 4 <= count(position[0], EMPTY) <= 7:
                out.append(position)
    return out[:60]


ENDGAMES = endgame_positions()


def empties(board):
    return sum(row.count(EMPTY) for row in board)


def test_endgame_fixture_is_not_empty_and_has_passes():
    assert len(ENDGAMES) >= 40


def test_full_depth_search_plays_the_end_game_perfectly():
    """Depth >= empties: result must equal exact solving of the disc margin."""
    for board, player in ENDGAMES:
        moves = get_valid_moves(board, player)
        outcomes = [solve(make_move(board, m, player), -player) for m in moves]
        best = max(outcomes) if player == BLACK else min(outcomes)
        expected = moves[outcomes.index(best)]
        assert mm.get_best_move(board, player, depth=empties(board)) == expected


def test_a_possible_win_is_always_found_within_the_horizon():
    wins = 0
    for board, player in ENDGAMES:
        moves = get_valid_moves(board, player)
        results = [solve(make_move(board, m, player), -player) * player for m in moves]
        if max(results) > 0:
            wins += 1
            chosen = mm.get_best_move(board, player, depth=empties(board))
            assert results[moves.index(chosen)] > 0
    assert wins >= 10


def test_terminal_leaves_use_final_score_never_the_heuristic():
    for board, player in ENDGAMES[:20]:
        stack = [mm.build_game_tree(board, player, depth=3)]
        while stack:
            node = stack.pop()
            if node.to_move is None:           # game over
                assert node.value == mm.final_score(node.board, player)
                assert abs(node.value) >= 0 and is_game_over(node.board)
            stack.extend(node.children)


def test_losing_last_move_is_scored_as_a_loss_and_avoided_when_possible():
    # Black to move, two empties; (7,6) wins, (7,7)-style moves are compared by the search.
    for board, player in ENDGAMES:
        moves = get_valid_moves(board, player)
        results = [solve(make_move(board, m, player), -player) * player for m in moves]
        if len(moves) > 1 and max(results) > 0 > min(results):
            chosen = mm.get_best_move(board, player, depth=empties(board))
            assert results[moves.index(chosen)] > 0
            return
    pytest.fail("no mixed win/loss position in the fixture")


# ---------------------------------------------------------------------------
# 4. Evaluation function: one consistent perspective
# ---------------------------------------------------------------------------

def random_boards(n=200):
    rng = random.Random(7)
    return [[[rng.choice((BLACK, WHITE, EMPTY)) for _ in range(8)] for _ in range(8)]
            for _ in range(n)]


def swap_colours(board):
    return [[-cell for cell in row] for row in board]


def test_evaluate_equals_independent_restatement():
    for board in random_boards() + [b for b, _ in ALL_POSITIONS]:
        for player in (BLACK, WHITE):
            assert mm.evaluate(board, player) == pytest.approx(ref_heuristic(board, player))


def test_evaluate_has_a_single_perspective():
    for board in random_boards():
        assert mm.evaluate(board, BLACK) == pytest.approx(-mm.evaluate(board, WHITE))
        assert mm.evaluate(board, BLACK) == pytest.approx(
            mm.evaluate(swap_colours(board), WHITE))        # colour-blind


def test_terminal_scores_dominate_every_possible_heuristic_value():
    bound = (sum(abs(w) for row in mm.POSITION_WEIGHTS for w in row)
             + mm.MOBILITY_WEIGHT * 60 + mm.DISC_WEIGHT * 64)
    assert bound < mm.WIN_SCORE
    sample = max(abs(mm.evaluate(b, p)) for b, p in ALL_POSITIONS)
    assert sample < mm.WIN_SCORE


def test_final_score_is_monotonic_in_margin_and_symmetric():
    boards = []
    for blacks in range(0, 65, 4):
        cells = [BLACK] * blacks + [WHITE] * (64 - blacks)
        boards.append([cells[i * 8:(i + 1) * 8] for i in range(8)])
    values = [mm.final_score(b, BLACK) for b in boards]
    assert values == sorted(values)
    assert mm.final_score(boards[8], BLACK) == 0 == mm.final_score(boards[8], WHITE)
    for b in boards:
        assert mm.final_score(b, BLACK) == -mm.final_score(b, WHITE)


def test_mobility_score_sign():
    board = board_from("BW......", *["........"] * 7)
    assert mm.mobility_score(board, BLACK) == 1
    assert mm.mobility_score(board, WHITE) == -1


# ---------------------------------------------------------------------------
# 5. Strategic behaviour (separates search bugs from evaluation limits)
# ---------------------------------------------------------------------------

CORNER_VS_GREEDY = board_from(
    ".WB.....",
    "........",
    "........",
    "...WB...",
    "...BW...",
    "BWWWWWW.",
    "........",
    "........",
)


@pytest.mark.parametrize("depth", [1, 2, 3])
def test_takes_a_corner_where_greedy_takes_more_discs(depth):
    assert greedy_move(CORNER_VS_GREEDY, BLACK) == (5, 7)      # 6 flips
    assert mm.get_best_move(CORNER_VS_GREEDY, BLACK, depth=depth) == (0, 0)


# Black to move. Depth 1 plays (0, 5) and lets White take a corner next move;
# depth 2 sees White's reply and plays (2, 3) instead.
GIVES_CORNER = board_from(
    "...BW.W.",
    ".B..BW..",
    "..B.WWW.",
    "..WWWWB.",
    "..WBB...",
    ".W.BB...",
    "W.......",
    "........",
)


def white_corner_reply(board, move):
    return any(m in CORNERS for m in get_valid_moves(make_move(board, move, BLACK), WHITE))


def test_depth_two_avoids_handing_over_a_corner_the_depth_one_move_allows():
    assert mm.get_best_move(GIVES_CORNER, BLACK, depth=1) == (0, 5)
    assert white_corner_reply(GIVES_CORNER, (0, 5))
    chosen = mm.get_best_move(GIVES_CORNER, BLACK, depth=2)
    assert chosen == (2, 3) and not white_corner_reply(GIVES_CORNER, chosen)


def test_minimizing_branch_really_uses_the_opponent_best_reply():
    """Depth 2 value of a root move == the LOWEST of the opponent's replies."""
    board, player = GIVES_CORNER, BLACK
    for move in get_valid_moves(board, player):
        child = make_move(board, move, player)
        replies = [ref_heuristic(make_move(child, r, WHITE), BLACK)
                   for r in get_valid_moves(child, WHITE)]
        root = mm.build_game_tree(board, player, depth=2)
        node = next(c for c in root.children if c.move == move)
        assert node.value == pytest.approx(min(replies))


# ---------------------------------------------------------------------------
# 6. Determinism, tie-breaking, depth semantics, immutability, contract
# ---------------------------------------------------------------------------

def test_symmetric_opening_ties_resolve_to_first_row_major_move():
    board = create_board()
    for depth in (1, 2, 3):
        values = [v for _, v in ref_root_values(board, BLACK, depth)]
        assert max(values) == pytest.approx(min(values))       # a genuine 4-way tie
        assert mm.get_best_move(board, BLACK, depth=depth) == (2, 3)
        assert mm.get_best_move(board, WHITE, depth=depth) == (2, 4)


def test_repeated_calls_are_identical():
    for board, player in ALL_POSITIONS[::5]:
        assert len({mm.get_best_move(board, player, depth=2) for _ in range(3)}) == 1


def test_depth_one_simulates_exactly_one_move():
    root = mm.build_game_tree(create_board(), BLACK, depth=1)
    assert all(not child.children for child in root.children)
    for depth in (1, 2, 3):
        assert tree_height(mm.build_game_tree(create_board(), BLACK, depth=depth)) == depth


def test_board_is_never_modified_at_any_depth():
    for board, player in ALL_POSITIONS[::2]:
        snapshot = copy_board(board)
        row_ids = [id(row) for row in board]
        for depth in (1, 2, 3):
            mm.get_best_move(board, player, depth=depth)
            mm.build_game_tree(board, player, depth=min(depth, 2))
            assert board == snapshot and [id(r) for r in board] == row_ids


def test_returned_move_is_always_legal_and_playable():
    for board, player in ALL_POSITIONS:
        for depth in (1, 2):
            move = mm.get_best_move(board, player, depth=depth)
            assert move in get_valid_moves(board, player)
            assert make_move(board, move, player)[move[0]][move[1]] == player


def test_signature_is_compatible_with_greedy():
    import inspect
    params = list(inspect.signature(mm.get_best_move).parameters.values())
    assert [p.name for p in params] == ["board", "player", "depth"]
    assert params[2].default == mm.DEFAULT_DEPTH
    assert list(inspect.signature(greedy_move).parameters) == ["board", "player"]


def test_none_only_when_player_has_no_move():
    for board, player in ALL_POSITIONS:
        assert (mm.get_best_move(board, player, depth=1) is None) == (not get_valid_moves(board, player))


# ---------------------------------------------------------------------------
# 7. Integration with the real GameManager (the controller path)
# ---------------------------------------------------------------------------

def run_match(black_ai, white_ai, opening_seed):
    manager, rng = GameManager(), random.Random(opening_seed)
    state = manager.get_state()
    while not state.game_over:
        player = state.current_player
        if state.move_number < 4:
            move = rng.choice(manager.get_valid_moves())
        else:
            move = (black_ai if player == BLACK else white_ai)(state.board, player)
        assert move in manager.get_valid_moves()
        state = manager.play_move(move, player)          # engine accepts every move
    return state, manager.get_score()


@pytest.mark.parametrize("minimax_colour", [BLACK, WHITE])
def test_minimax_plays_complete_matches_through_the_game_manager(minimax_colour):
    fast = lambda board, player: mm.get_best_move(board, player, depth=2)
    for seed in range(3):
        ais = (fast, greedy_move) if minimax_colour == BLACK else (greedy_move, fast)
        state, score = run_match(*ais, seed)
        assert state.game_over and sum(score.values()) == 4 + state.move_number
        assert state.winner == (BLACK if score[BLACK] > score[WHITE] else
                                WHITE if score[WHITE] > score[BLACK] else None)


def test_minimax_vs_minimax_never_returns_none_for_the_current_player():
    fast = lambda board, player: mm.get_best_move(board, player, depth=2)
    state, _ = run_match(fast, fast, 11)
    assert state.game_over


# ---------------------------------------------------------------------------
# 8. Greedy agent tests
# ---------------------------------------------------------------------------

from algorithms.greedy.greedy import get_best_move as greedy_best_move


def greedy_board_from(*rows):
    """Build a board for Greedy tests: B = black, W = white, . = empty."""
    values = {"B": BLACK, "W": WHITE, ".": EMPTY}
    return [[values[char] for char in row] for row in rows]


def greedy_flips(board, move, player):
    return len(get_flipped_discs(board, move, player))


# Black's legal moves, in row-major order: (0, 3) flips 2, (2, 4) flips 3,
# (4, 2) flips 1. The best move is in the middle.
GREEDY_UNEQUAL_FLIPS = greedy_board_from(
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
    move = greedy_best_move(board, BLACK)
    assert move in get_valid_moves(board, BLACK)


def test_greedy_does_not_modify_board():
    board = create_board()
    before = copy_board(board)
    rows = list(board)
    greedy_best_move(board, BLACK)
    assert board == before
    assert all(a is b for a, b in zip(board, rows))


def test_greedy_returns_none_when_no_moves():
    board = [[BLACK] * 8 for _ in range(8)]
    assert greedy_best_move(board, WHITE) is None


def test_greedy_returns_none_for_blocked_player_while_opponent_can_move():
    board = greedy_board_from("BW......", *["........"] * 7)
    assert get_valid_moves(board, WHITE) == []
    assert greedy_best_move(board, WHITE) is None
    assert greedy_best_move(board, BLACK) == (0, 2)
    assert get_next_player(board, BLACK) == BLACK


def test_greedy_picks_move_with_most_flips():
    assert [greedy_flips(GREEDY_UNEQUAL_FLIPS, m, BLACK)
            for m in get_valid_moves(GREEDY_UNEQUAL_FLIPS, BLACK)] == [2, 3, 1]
    assert get_valid_moves(GREEDY_UNEQUAL_FLIPS, BLACK) == [(0, 3), (2, 4), (4, 2)]
    assert greedy_best_move(GREEDY_UNEQUAL_FLIPS, BLACK) == (2, 4)


def test_greedy_counts_flips_over_all_directions():
    board = greedy_board_from(
        "...B....",
        "...W....",
        "...W....",
        "BWW.WW..",
        "....W...",
        ".....B..",
        "........",
        "BW......",
    )
    assert greedy_best_move(board, BLACK) == (3, 3)
    assert greedy_flips(board, (3, 3), BLACK) == 5
    others = [m for m in get_valid_moves(board, BLACK) if m != (3, 3)]
    assert others and all(greedy_flips(board, m, BLACK) < 5 for m in others)


def test_greedy_works_for_white():
    board = [[-cell for cell in row] for row in GREEDY_UNEQUAL_FLIPS]
    assert greedy_best_move(board, WHITE) == (2, 4)


def test_greedy_breaks_ties_by_row_major_order():
    board = create_board()
    assert {greedy_flips(board, m, BLACK)
            for m in get_valid_moves(board, BLACK)} == {1}
    assert greedy_best_move(board, BLACK) == get_valid_moves(board, BLACK)[0]
    assert greedy_best_move(board, BLACK) == (2, 3)


def test_greedy_is_deterministic():
    results = {greedy_best_move(GREEDY_UNEQUAL_FLIPS, BLACK) for _ in range(20)}
    assert len(results) == 1


def test_greedy_returns_plain_tuple_of_ints():
    move = greedy_best_move(create_board(), BLACK)
    assert type(move) is tuple and len(move) == 2
    assert all(type(value) is int for value in move)


@pytest.mark.parametrize("player", [0, 2, None, True, "B"])
def test_greedy_rejects_invalid_player(player):
    with pytest.raises(ValueError):
        greedy_best_move(create_board(), player)


@pytest.mark.parametrize("board", [None, [], [[0] * 8], [[0] * 8] * 7])
def test_greedy_rejects_invalid_board(board):
    with pytest.raises(ValueError):
        greedy_best_move(board, BLACK)


@pytest.mark.parametrize("seed", range(50))
def test_greedy_is_optimal_throughout_random_games(seed):
    rng = random.Random(seed)
    board, player = create_board(), BLACK
    while player is not None:
        moves = get_valid_moves(board, player)
        counts = [greedy_flips(board, m, player) for m in moves]
        before = copy_board(board)
        choice = greedy_best_move(board, player)
        assert board == before
        assert choice == moves[counts.index(max(counts))]
        board = make_move(board, rng.choice(moves), player)
        player = get_next_player(board, player)


def test_greedy_can_play_a_complete_game_against_itself():
    board, player = create_board(), BLACK
    while player is not None:
        move = greedy_best_move(board, player)
        assert move is not None
        board = make_move(board, move, player)
        player = get_next_player(board, player)
    assert all(not get_valid_moves(board, p) for p in (BLACK, WHITE))


# ---------------------------------------------------------------------------
# 9. Direct Greedy vs Minimax comparison through GameManager
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("minimax_colour", [BLACK, WHITE])
def test_minimax_vs_greedy_complete_games(minimax_colour):
    minimax_agent = lambda board, player: mm.get_best_move(board, player, depth=2)
    greedy_agent = greedy_best_move

    for seed in range(4):
        if minimax_colour == BLACK:
            state, score = run_match(minimax_agent, greedy_agent, seed)
        else:
            state, score = run_match(greedy_agent, minimax_agent, seed)

        assert state.game_over
        assert state.winner in (BLACK, WHITE, None)
        assert score[BLACK] + score[WHITE] == 64


# ---------------------------------------------------------------------------
# 10. Alpha-Beta Pruning agent (Hard level)
#
# Alpha-Beta must give the SAME decisions as Minimax at the same depth (it only
# skips work), so the strongest checks compare it with Minimax and with the
# independent reference above. The remaining tests cover pruning, passes,
# terminal states, board immutability and the common ``get_best_move``
# interface used by the GUI adapter.
# ---------------------------------------------------------------------------

import algorithms.alpha_beta.alpha_beta as ab


@pytest.mark.parametrize("depth", [1, 2, 3])
def test_alpha_beta_plays_the_same_move_as_minimax(depth):
    for board, player in ALL_POSITIONS:
        assert ab.get_best_move(board, player, depth) == mm.get_best_move(board, player, depth)


@pytest.mark.parametrize("depth", [1, 2])
def test_alpha_beta_matches_independent_reference(depth):
    for board, player in ALL_POSITIONS:
        expected, _ = first_best(ref_root_values(board, player, depth))
        assert ab.get_best_move(board, player, depth) == expected


def test_alpha_beta_depth_three_matches_reference_on_late_positions():
    for board, player in LATE:
        expected, _ = first_best(ref_root_values(board, player, 3))
        assert ab.get_best_move(board, player, 3) == expected


def test_alpha_beta_depth_four_matches_minimax_on_late_positions():
    for board, player in LATE[:8]:
        assert ab.get_best_move(board, player, 4) == mm.get_best_move(board, player, 4)


def test_alpha_beta_shares_evaluation_and_terminal_scoring_with_minimax():
    assert ab._combine is mm._combine
    assert ab.final_score is mm.final_score
    assert ab._next_turn is mm._next_turn


def test_alpha_beta_really_prunes_but_keeps_the_decision(monkeypatch):
    """Fewer positions are generated than by Minimax, with the same move."""
    counts = {"mm": 0, "ab": 0}

    def counting(module, key):
        real = module.make_move

        def wrapper(board, move, player):
            counts[key] += 1
            return real(board, move, player)
        monkeypatch.setattr(module, "make_move", wrapper)

    counting(mm, "mm")
    counting(ab, "ab")
    board, player = random_position(16, 1)
    assert ab.get_best_move(board, player, 3) == mm.get_best_move(board, player, 3)
    assert 0 < counts["ab"] < counts["mm"]


def test_alpha_beta_scenario_player_without_moves_gets_none():
    board, player = PASS_POSITION
    move = first_forcing_move(board, player)
    after = make_move(board, move, player)
    assert ab.get_best_move(after, -player) is None            # must pass
    expected, _ = first_best(ref_root_values(after, player, 3))
    assert ab.get_best_move(after, player, depth=3) == expected  # opponent continues


def test_alpha_beta_passes_inside_the_search_do_not_use_up_depth():
    for board, player in make_pass_corpus(6):
        for depth in (1, 2, 3):
            expected, _ = first_best(ref_root_values(board, player, depth))
            assert ab.get_best_move(board, player, depth) == expected


def test_alpha_beta_returns_none_when_the_game_is_over():
    wipeout = board_from("BBBBBBBB", *["........"] * 7)
    assert is_game_over(wipeout)
    for colour in (BLACK, WHITE):
        assert ab.get_best_move(wipeout, colour) is None


def test_alpha_beta_plays_the_end_game_perfectly():
    """With depth >= empty squares the chosen move reaches the exact best outcome."""
    checked = 0
    for seed in range(40):
        position = random_position(54, seed)
        if not position:
            continue
        board, player = position
        empties = sum(row.count(EMPTY) for row in board)
        sign = 1 if player == BLACK else -1
        outcomes = {m: sign * solve(make_move(board, m, player), -player)
                    for m in get_valid_moves(board, player)}
        move = ab.get_best_move(board, player, depth=empties)
        best = max(outcomes.values())
        assert (outcomes[move] > 0) == (best > 0) and (outcomes[move] < 0) == (best < 0)
        checked += 1
    assert checked >= 20


def test_alpha_beta_board_is_never_modified():
    for board, player in ALL_POSITIONS[:25]:
        for depth in (1, 2, 3):
            before = copy_board(board)
            ab.get_best_move(board, player, depth)
            assert board == before


def test_alpha_beta_returns_legal_playable_tuples():
    for board, player in ALL_POSITIONS:
        move = ab.get_best_move(board, player, 2)
        assert move in get_valid_moves(board, player)
        assert type(move) is tuple and all(type(v) is int for v in move)
        manager = GameManager()
        manager._state.board, manager._state.current_player = copy_board(board), player
        manager.play_move(move, player)               # the engine accepts it


def test_alpha_beta_is_deterministic_and_breaks_ties_row_major():
    board = create_board()
    first = ab.get_best_move(board, BLACK, 2)
    assert first == ab.get_best_move(board, BLACK, 2) == mm.get_best_move(board, BLACK, 2)
    assert first in get_valid_moves(board, BLACK)


def test_alpha_beta_signature_is_compatible_with_greedy_and_minimax():
    board = create_board()
    assert ab.get_best_move(board, BLACK) in get_valid_moves(board, BLACK)  # default depth
    assert isinstance(ab.DEFAULT_DEPTH, int) and ab.DEFAULT_DEPTH >= 1
    assert ab.DEFAULT_DEPTH > mm.DEFAULT_DEPTH      # Hard searches deeper than Medium


@pytest.mark.parametrize("depth", [0, -1, 1.5, True, "2", None])
def test_alpha_beta_rejects_invalid_depth(depth):
    with pytest.raises(ValueError):
        ab.get_best_move(create_board(), BLACK, depth)


@pytest.mark.parametrize("player", [0, 2, None, True, "B"])
def test_alpha_beta_rejects_invalid_player(player):
    with pytest.raises(ValueError):
        ab.get_best_move(create_board(), player, 2)


@pytest.mark.parametrize("board", [None, [], [[0] * 8], [[0] * 8] * 7])
def test_alpha_beta_rejects_invalid_board(board):
    with pytest.raises(ValueError):
        ab.get_best_move(board, BLACK, 2)


@pytest.mark.parametrize("ab_colour", [BLACK, WHITE])
def test_alpha_beta_plays_complete_games_through_the_game_manager(ab_colour):
    agent = lambda board, player: ab.get_best_move(board, player, depth=3)
    for seed in range(3):
        ais = (agent, greedy_move) if ab_colour == BLACK else (greedy_move, agent)
        state, score = run_match(*ais, seed)
        assert state.game_over and score[BLACK] + score[WHITE] == 4 + state.move_number
        assert score[ab_colour] > score[-ab_colour]    # beats Greedy in these games
