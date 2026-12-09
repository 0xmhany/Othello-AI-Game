"""GameManager tests. Positions are reached by playing real games."""

import random

import pytest

import game
from game import rules
from game.board import BLACK, EMPTY, WHITE, create_board
from game.game_manager import GameManager, GameState

# Black has no reply to move 8, so Black passes and White moves again.
FIRST_PASS = "D3 C3 E6 D2 D1 E1 B2 C1"
# Black passes after move 14 and again after move 15.
DOUBLE_PASS = "F5 F6 F7 G5 D3 E7 H5 F8 G7 H4 D7 H8 H7 H6 C7"
# Black wins 13-0 after nine moves, with most of the board still empty.
WIPEOUT = "D3 C3 F5 F4 F3 D2 D1 E3 B3"
DRAW = (
    "D3 C5 F6 E3 F3 G7 C6 F2 E6 C3 B5 F5 G5 G6 G4 G3 E2 F4 B3 A3 "
    "H2 H3 H8 E7 D6 F1 B2 B7 D7 D8 B4 H1 E1 C1 C2 A5 A1 B1 A4 D2 "
    "H5 B6 F7 H6 H7 D1 A2 G8 F8 E8 A7 C4 C8 A6 C7 A8 H4 B8 G1 G2"
)
WHITE_WINS = (
    "E6 D6 C3 F4 D7 C5 G4 G3 C4 G5 B5 C7 F5 A5 A6 D8 A4 F7 F6 D3 "
    "H4 C2 E7 E3 G6 F8 B4 B3 E2 H5 B6 F3 H6 G7 C6 A7 D2 D1 C1 B1 "
    "C8 B2 H7 H8 H2 A3 H3 H1 F2 G2 F1 G1 E8 G8 A2 A1 B7 B8 A8 E1"
)


def square(name):
    """'C4' -> (3, 2)."""
    return int(name[1]) - 1, "ABCDEFGH".index(name[0])


def replay(moves):
    """Return a manager after playing ``moves`` through the public API."""
    manager = GameManager()
    for name in moves.split():
        manager.play_move(square(name), manager.get_state().current_player)
    return manager


def assert_consistent(state):
    """Rebuild the match from its histories and compare with the state."""
    board, player, passes = create_board(), BLACK, []
    for number, entry in enumerate(state.move_history, start=1):
        assert entry["move_number"] == number
        assert entry["player"] == player
        flipped = rules.get_flipped_discs(board, entry["move"], player)
        assert entry["flipped_positions"] == flipped
        assert entry["flipped_count"] == len(flipped)
        board = rules.make_move(board, entry["move"], player)
        following = rules.get_next_player(board, player)
        if following == player:
            passes.append(
                {"event": "PASS", "player": -player, "move_number": number})
        player = following or player
    assert state.board == board
    assert state.current_player == player
    assert state.pass_history == passes
    assert state.move_number == len(state.move_history)
    history = state.move_history
    assert state.last_move == (history[-1]["move"] if history else None)
    assert state.game_over == rules.is_game_over(board)
    assert state.winner == (
        rules.get_winner(board) if state.game_over else None)


def test_initial_state():
    manager = GameManager()
    state = manager.get_state()
    assert state == GameState()
    assert state.board == create_board()
    assert state.current_player == BLACK
    assert state.last_move is None and state.move_number == 0
    assert state.move_history == [] and state.pass_history == []
    assert state.game_over is False and state.winner is None
    assert manager.get_score() == {BLACK: 2, WHITE: 2}


def test_move_updates_state_and_history():
    manager = GameManager()
    before = manager.get_state()
    state = manager.play_move((2, 3), BLACK)
    assert before == GameState()  # an earlier snapshot never changes
    assert state == manager.get_state()
    assert state.current_player == WHITE
    assert state.last_move == (2, 3) and state.move_number == 1
    assert state.move_history == [{
        "move_number": 1, "player": BLACK, "move": (2, 3),
        "flipped_positions": [(3, 3)], "flipped_count": 1,
    }]
    assert manager.get_score() == {BLACK: 4, WHITE: 1}
    state = manager.play_move(manager.get_valid_moves()[0], WHITE)
    assert state.current_player == BLACK and state.move_number == 2
    assert_consistent(state)


@pytest.mark.parametrize("move, player", [
    ((0, 0), WHITE),   # captures nothing
    ((2, 3), WHITE),   # occupied after D3
    ((9, 9), WHITE),   # outside
    ((-1, 0), WHITE),  # negative index
    ([2, 2], WHITE),   # list instead of tuple
    (None, WHITE),     # "no move" cannot be used to pass
    ((2, 2), BLACK),   # wrong player
    ((2, 2), 5),       # invalid player
    ((2, 2), None),
])
def test_rejected_move_changes_nothing(move, player):
    manager = replay("D3")
    before = manager.get_state()
    with pytest.raises(ValueError):
        manager.play_move(move, player)
    assert manager.get_state() == before


def test_cannot_move_out_of_turn_even_with_a_capturing_move():
    manager = replay("D3")  # White's turn
    before = manager.get_state()
    move = rules.get_valid_moves(before.board, BLACK)[0]  # fine on the board
    with pytest.raises(ValueError):
        manager.play_move(move, BLACK)
    assert manager.get_state() == before


def test_forced_pass_is_automatic():
    manager = replay(FIRST_PASS)
    state = manager.get_state()
    assert not state.game_over
    assert state.current_player == WHITE
    assert state.move_number == 8 and len(state.move_history) == 8
    assert state.last_move == square("C1")  # the pass did not change it
    assert state.pass_history == [
        {"event": "PASS", "player": BLACK, "move_number": 8}]
    assert not rules.has_valid_moves(state.board, BLACK)
    with pytest.raises(ValueError):
        manager.play_move(manager.get_valid_moves()[0], BLACK)
    assert manager.get_state() == state


def test_player_moves_again_after_passing():
    manager = replay(FIRST_PASS)
    state = manager.play_move(manager.get_valid_moves()[0], WHITE)
    assert state.current_player == BLACK
    state = manager.play_move(manager.get_valid_moves()[0], BLACK)
    assert state.move_number == 10 and len(state.pass_history) == 1
    assert_consistent(state)


def test_same_player_passes_after_consecutive_moves():
    state = replay(DOUBLE_PASS).get_state()
    assert state.pass_history == [
        {"event": "PASS", "player": BLACK, "move_number": 14},
        {"event": "PASS", "player": BLACK, "move_number": 15},
    ]
    assert state.current_player == WHITE and state.move_number == 15
    assert_consistent(state)


def test_moves_and_passes_can_be_ordered():
    """The ordering key documented in docs/game_engine.md."""
    state = replay(DOUBLE_PASS).get_state()
    events = sorted(state.pass_history + state.move_history,
                    key=lambda e: (e["move_number"], "event" in e))
    tail = [(e["move_number"], "event" in e) for e in events[-4:]]
    assert tail == [(14, False), (14, True), (15, False), (15, True)]


@pytest.mark.parametrize("moves, winner, score, full", [
    (WIPEOUT, BLACK, {BLACK: 13, WHITE: 0}, False),
    (WHITE_WINS, WHITE, {BLACK: 12, WHITE: 52}, True),
    (DRAW, None, {BLACK: 32, WHITE: 32}, True),
])
def test_game_end(moves, winner, score, full):
    manager = replay(moves)
    state = manager.get_state()
    assert state.game_over and state.winner == winner
    assert manager.get_score() == score
    assert all(EMPTY not in row for row in state.board) is full
    assert state.pass_history == []  # nothing is recorded at game end
    assert manager.get_valid_moves() == []
    for player in (BLACK, WHITE):
        with pytest.raises(ValueError):
            manager.play_move((0, 0), player)
    assert manager.get_state() == state
    assert_consistent(state)


@pytest.mark.parametrize("moves", [FIRST_PASS, WIPEOUT])
def test_reset(moves):
    manager = replay(moves)
    old = manager.get_state()
    kept = manager.get_state()
    manager.reset()
    assert manager.get_state() == GameState()
    assert old == kept  # snapshots survive a reset
    assert manager.play_move((2, 3), BLACK).move_number == 1


def test_snapshot_cannot_corrupt_match():
    manager = replay(FIRST_PASS)
    expected = manager.get_state()
    returned = manager.play_move(manager.get_valid_moves()[0], WHITE)
    for snapshot in (expected, returned):
        snapshot.board[0][0] = 99
        snapshot.board.pop()
        snapshot.move_history[0]["flipped_positions"].clear()
        snapshot.move_history.clear()
        snapshot.pass_history[0]["player"] = WHITE
        snapshot.pass_history.append({})
        snapshot.current_player = WHITE
        snapshot.game_over = True
    manager.get_valid_moves().clear()
    manager.get_score()[BLACK] = 99
    assert_consistent(manager.get_state())
    assert manager.get_state().move_number == 9


def test_search_on_a_snapshot_leaves_match_unchanged():
    manager = replay(FIRST_PASS)
    expected = manager.get_state()
    state = manager.get_state()

    def explore(board, player, depth):
        if depth == 0 or player is None:
            return
        for move in rules.get_valid_moves(board, player):
            child = rules.make_move(board, move, player)
            explore(child, rules.get_next_player(child, player), depth - 1)

    explore(state.board, state.current_player, 3)
    assert state == expected
    assert manager.get_state() == expected


@pytest.mark.parametrize("seed", range(100))
def test_complete_matches(seed):
    rng = random.Random(seed)
    manager = GameManager()
    state = manager.get_state()
    while not state.game_over:
        legal = manager.get_valid_moves()
        assert legal  # a player without moves is never given the turn
        state = manager.play_move(rng.choice(legal), state.current_player)
    assert_consistent(state)
    assert sum(manager.get_score().values()) == 4 + state.move_number


def test_package_exports():
    assert len(game.__all__) == len(set(game.__all__))
    assert all(hasattr(game, name) for name in game.__all__)
    for module in (game.board, game.rules, game.game_manager):
        public = {
            name for name, value in vars(module).items()
            if not name.startswith("_")
            and getattr(value, "__module__", None) == module.__name__
            and name != "require_valid_board"  # internal helper
        }
        assert public <= set(game.__all__)
