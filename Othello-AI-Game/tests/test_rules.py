import random

import pytest

from game import rules
from game.board import BLACK, EMPTY, WHITE, copy_board, create_board

INITIAL_BLACK_MOVES = [(2, 3), (3, 2), (4, 5), (5, 4)]


def board_from(*rows):
    """Build a board from 8 strings: B = black, W = white, . = empty."""
    values = {"B": BLACK, "W": WHITE, ".": EMPTY}
    return [[values[char] for char in row] for row in rows]


def empty_board():
    return [[EMPTY] * 8 for _ in range(8)]


def test_initial_legal_moves_are_exactly_four():
    board = create_board()
    assert rules.get_valid_moves(board, BLACK) == INITIAL_BLACK_MOVES
    for row in range(8):
        for col in range(8):
            expected = (row, col) in INITIAL_BLACK_MOVES
            assert rules.is_valid_move(board, (row, col), BLACK) is expected


@pytest.mark.parametrize("move", [
    (3, 3),                              # occupied
    (-1, 0), (0, -1), (8, 0), (0, 8),    # outside
    (0, 0), (2, 2),                      # captures nothing
    None, (1,), (1, 2, 3), (2.0, 3),     # malformed
])
def test_illegal_moves(move):
    board = create_board()
    assert rules.get_flipped_discs(board, move, BLACK) == []
    assert rules.is_valid_move(board, move, BLACK) is False
    with pytest.raises(ValueError):
        rules.make_move(board, move, BLACK)
    assert board == create_board()


@pytest.mark.parametrize("player", [0, 2, None, True, 1.0, "B"])
@pytest.mark.parametrize("call", [
    lambda b, p: rules.get_flipped_discs(b, (2, 3), p),
    lambda b, p: rules.is_valid_move(b, (2, 3), p),
    lambda b, p: rules.get_valid_moves(b, p),
    lambda b, p: rules.has_valid_moves(b, p),
    lambda b, p: rules.make_move(b, (2, 3), p),
    lambda b, p: rules.get_next_player(b, p),
])
def test_invalid_player(call, player):
    with pytest.raises(ValueError):
        call(create_board(), player)


@pytest.mark.parametrize("call", [
    lambda b: rules.get_valid_moves(b, BLACK),
    lambda b: rules.make_move(b, (2, 3), BLACK),
    lambda b: rules.get_flipped_discs(b, (2, 3), BLACK),
    lambda b: rules.is_valid_move(b, (2, 3), BLACK),
    lambda b: rules.has_valid_moves(b, BLACK),
    lambda b: rules.get_next_player(b, BLACK),
    rules.get_score, rules.is_game_over, rules.get_winner,
])
def test_invalid_board(call):
    with pytest.raises(ValueError):
        call([[0] * 8])


@pytest.mark.parametrize("player", [BLACK, WHITE])
@pytest.mark.parametrize("step", rules.DIRECTIONS)
def test_each_direction(step, player):
    board = empty_board()
    near = (3 + step[0], 3 + step[1])
    far = (3 + 2 * step[0], 3 + 2 * step[1])
    board[near[0]][near[1]] = -player
    board[far[0]][far[1]] = player
    assert rules.get_flipped_discs(board, (3, 3), player) == [near]
    after = rules.make_move(board, (3, 3), player)
    assert after[3][3] == after[near[0]][near[1]] == player


def test_all_eight_directions_at_once():
    board = empty_board()
    near = set()
    for row_step, col_step in rules.DIRECTIONS:
        for distance in (1, 2):
            r, c = 3 + distance * row_step, 3 + distance * col_step
            board[r][c] = WHITE
            near.add((r, c))
        board[3 + 3 * row_step][3 + 3 * col_step] = BLACK
    assert set(rules.get_flipped_discs(board, (3, 3), BLACK)) == near
    after = rules.make_move(board, (3, 3), BLACK)
    assert rules.get_score(after) == {BLACK: 25, WHITE: 0}


def test_multiple_directions_flip_only_closed_lines():
    board = board_from(
        "...B....",
        "...W....",
        "...W....",
        "BWW.WW..",  # right-hand line ends in an empty cell: not captured
        "....W...",
        ".....B..",
        "........",
        "........",
    )
    before = copy_board(board)
    expected = {(1, 3), (2, 3), (3, 1), (3, 2), (4, 4)}
    assert set(rules.get_flipped_discs(board, (3, 3), BLACK)) == expected
    after = rules.make_move(board, (3, 3), BLACK)
    assert board == before and after is not board
    assert all(a is not b for a, b in zip(board, after))
    changed = {(r, c) for r in range(8) for c in range(8)
               if after[r][c] != before[r][c]}
    assert changed == expected | {(3, 3)}


def test_no_chain_reaction():
    # Flipping (0,1) must not then cause (1,1) to flip.
    board = board_from(
        ".WB.....",
        ".W......",
        ".B......",
        "........",
        "........",
        "........",
        "........",
        "........",
    )
    after = rules.make_move(board, (0, 0), BLACK)
    assert after[0][1] == BLACK
    assert after[1][1] == WHITE


def test_no_wrap_around_edges():
    board = empty_board()
    board[3][7] = WHITE
    board[3][6] = BLACK
    assert rules.get_flipped_discs(board, (4, 0), BLACK) == []


def test_score():
    assert rules.get_score(create_board()) == {BLACK: 2, WHITE: 2}
    after = rules.make_move(create_board(), (2, 3), BLACK)
    assert rules.get_score(after) == {BLACK: 4, WHITE: 1}


def test_full_board_is_over():
    board = [[BLACK] * 8 for _ in range(8)]
    assert rules.is_game_over(board)
    assert rules.get_next_player(board, BLACK) is None
    assert rules.get_winner(board) == BLACK


def test_no_legal_moves_with_empty_cells_is_over():
    board = empty_board()
    board[0][0] = BLACK
    board[7][7] = WHITE
    assert rules.is_game_over(board)


def test_one_side_blocked_is_not_over():
    board = empty_board()
    board[0][0] = WHITE
    board[0][1] = BLACK
    assert not rules.has_valid_moves(board, BLACK)
    assert rules.has_valid_moves(board, WHITE)
    assert not rules.is_game_over(board)
    assert rules.get_next_player(board, WHITE) == WHITE
    assert rules.get_next_player(board, BLACK) == WHITE


@pytest.mark.parametrize("black_rows, winner", [
    (5, BLACK), (3, WHITE), (4, None),
])
def test_winner_and_draw(black_rows, winner):
    board = ([[BLACK] * 8 for _ in range(black_rows)]
             + [[WHITE] * 8 for _ in range(8 - black_rows)])
    assert rules.get_winner(board) == winner


def test_position_from_gui_mockup():
    """Move 23 screenshot: the engine must agree with the drawn legal moves."""
    board = board_from(
        "........",
        "W.W.....",
        "WWBBB...",
        "WWWBBW..",
        "W.BBBWW.",
        ".BBBW...",
        "B..W....",
        "..W.....",
    )
    assert rules.get_score(board) == {BLACK: 12, WHITE: 14}
    dots = ("B1 C1 G3 G4 B5 H5 F6 G6 H6 E7 F7 D8 E8").split()
    expected = sorted((int(d[1]) - 1, ord(d[0]) - ord("A")) for d in dots)
    assert rules.get_valid_moves(board, BLACK) == expected


@pytest.mark.parametrize("seed", range(200))
def test_random_game_invariants(seed):
    rng = random.Random(seed)
    board, player, discs = create_board(), BLACK, 4
    while player is not None:
        move = rng.choice(rules.get_valid_moves(board, player))
        flipped = rules.get_flipped_discs(board, move, player)
        after = rules.make_move(board, move, player)
        discs += 1
        assert sum(rules.get_score(after).values()) == discs
        changed = {(r, c) for r in range(8) for c in range(8)
                   if board[r][c] != after[r][c]}
        assert changed == set(flipped) | {move}
        board, player = after, rules.get_next_player(after, player)
    assert rules.is_game_over(board)


@pytest.mark.parametrize("gap", ["before_run", "inside_run", "no_closer"])
@pytest.mark.parametrize("step", rules.DIRECTIONS)
def test_broken_line_captures_nothing(step, gap):
    # Starting at D4: distances 1..3 along ``step`` stay on the board.
    cells = {"before_run": (EMPTY, WHITE, BLACK),
             "inside_run": (WHITE, EMPTY, BLACK),
             "no_closer": (WHITE, WHITE, EMPTY)}[gap]
    board = empty_board()
    for distance, value in enumerate(cells, start=1):
        board[3 + distance * step[0]][3 + distance * step[1]] = value
    assert rules.get_flipped_discs(board, (3, 3), BLACK) == []


@pytest.mark.parametrize("step", rules.DIRECTIONS)
def test_run_reaching_the_edge_is_not_captured(step):
    board = empty_board()
    r, c = 3 + step[0], 3 + step[1]
    while 0 <= r < 8 and 0 <= c < 8:
        board[r][c] = WHITE
        r, c = r + step[0], c + step[1]
    assert rules.get_flipped_discs(board, (3, 3), BLACK) == []


@pytest.mark.parametrize("call", [
    lambda b: rules.get_flipped_discs(b, (2, 3), BLACK),
    lambda b: rules.is_valid_move(b, (2, 3), BLACK),
    lambda b: rules.get_valid_moves(b, BLACK),
    lambda b: rules.has_valid_moves(b, BLACK),
    lambda b: rules.make_move(b, (2, 3), BLACK),
    lambda b: rules.get_next_player(b, BLACK),
    rules.get_score, rules.is_game_over, rules.get_winner,
])
def test_functions_never_modify_the_board(call):
    board = create_board()
    rows = list(board)
    call(board)
    assert board == create_board()
    assert all(a is b for a, b in zip(board, rows))


# Published Othello "perft" counts: move sequences of each length from the
# opening. An outside reference, so the engine is not only checked on itself.
@pytest.mark.parametrize("depth, expected", [
    (1, 4), (2, 12), (3, 56), (4, 244), (5, 1396), (6, 8200),
])
def test_perft_from_opening(depth, expected):
    def count(board, player, remaining):
        if remaining == 0 or player is None:
            return 1
        total = 0
        for move in rules.get_valid_moves(board, player):
            child = rules.make_move(board, move, player)
            total += count(child, rules.get_next_player(child, player),
                           remaining - 1)
        return total

    assert count(create_board(), BLACK, depth) == expected


CORNERS = [(0, 0), (0, 7), (7, 0), (7, 7)]


@pytest.mark.parametrize("player", [BLACK, WHITE])
@pytest.mark.parametrize("corner", CORNERS)
def test_corner_move_captures_along_all_three_lines(corner, player):
    row_step = 1 if corner[0] == 0 else -1
    col_step = 1 if corner[1] == 0 else -1
    board, near_cells = empty_board(), []
    for row_dir, col_dir in ((row_step, 0), (0, col_step), (row_step, col_step)):
        near = (corner[0] + row_dir, corner[1] + col_dir)
        far = (corner[0] + 2 * row_dir, corner[1] + 2 * col_dir)
        board[near[0]][near[1]] = -player
        board[far[0]][far[1]] = player
        near_cells.append(near)
    assert sorted(rules.get_flipped_discs(board, corner, player)) == sorted(near_cells)
    after = rules.make_move(board, corner, player)
    assert all(after[r][c] == player for r, c in [corner, *near_cells])


def test_capture_along_the_board_edge():
    board = board_from(
        "BWW.....", "........", "........", "........",
        "........", "........", "........", "........",
    )
    assert rules.get_valid_moves(board, BLACK) == [(0, 3)]
    after = rules.make_move(board, (0, 3), BLACK)
    assert after[0][:4] == [BLACK] * 4


@pytest.mark.parametrize("seed", range(50))
def test_corner_discs_are_never_flipped(seed):
    rng = random.Random(seed)
    board, player, owners = create_board(), BLACK, {}
    while player is not None:
        move = rng.choice(rules.get_valid_moves(board, player))
        board = rules.make_move(board, move, player)
        for row, col in CORNERS:
            value = board[row][col]
            if (row, col) in owners:
                assert value == owners[(row, col)]
            elif value != EMPTY:
                owners[(row, col)] = value
        player = rules.get_next_player(board, player)


def test_full_board_offers_no_moves_and_rejects_every_move():
    board = [[BLACK if (r + c) % 2 else WHITE for c in range(8)] for r in range(8)]
    for player in (BLACK, WHITE):
        assert rules.get_valid_moves(board, player) == []
        assert not rules.has_valid_moves(board, player)
        with pytest.raises(ValueError):
            rules.make_move(board, (0, 0), player)
    assert rules.get_next_player(board, BLACK) is None
    assert rules.is_game_over(board)
