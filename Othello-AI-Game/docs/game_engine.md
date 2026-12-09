# Game Engine: Integration Guide

## Modules
| File | Responsibility |
|---|---|
| `game/board.py` | Constants, create / copy / validate board |
| `game/rules.py` | Pure rules (no turn, history, GUI or AI) |
| `game/game_manager.py` | `GameState`, `GameManager`: turns, passes, history, result |

Dependencies point one way: `game_manager -> rules -> board`.
Requires Python 3.10 or newer; no third-party packages (pytest for tests only).
Everything listed under "API contract" can be imported from `game`.

## Data
- `board[row][col]`: `EMPTY = 0`, `BLACK = 1`, `WHITE = -1`.
- Move: tuple `(row, col)`, zero-based. `(0, 0)` = A1, `(3, 2)` = C4.
- A move must be a tuple of two Python `int`s. Lists, floats and NumPy integers
  are treated as illegal: convert with `(int(row), int(col))`.
- Invalid board, player or move raises `ValueError`
  (`get_flipped_discs` / `is_valid_move` return `[]` / `False` for a bad move).

## API contract
No function modifies a board passed to it. "Raises" means `ValueError`.

| Function | Returns | Raises for |
|---|---|---|
| `create_board()` | new opening board | never |
| `validate_board(board)` | `bool` | never |
| `copy_board(board)` | independent copy | bad board |
| `get_flipped_discs(board, move, player)` | `list[(row, col)]`, `[]` if illegal | bad board or player |
| `is_valid_move(board, move, player)` | `bool` | bad board or player |
| `get_valid_moves(board, player)` | `list[(row, col)]`, row-major | bad board or player |
| `has_valid_moves(board, player)` | `bool` | bad board or player |
| `make_move(board, move, player)` | new board | bad board, player or move |
| `get_score(board)` | `{BLACK: n, WHITE: m}` | bad board |
| `is_game_over(board)` | `bool` | bad board |
| `get_next_player(board, last_player)` | `BLACK`, `WHITE` or `None` (game over) | bad board or player |
| `get_winner(board)` | `BLACK`, `WHITE` or `None` (equal) | bad board |

`DIRECTIONS` is a tuple of the eight `(row_step, col_step)` pairs.

| `GameManager` method | Parameters | Returns | Raises (`ValueError`) | Modifies match | Returned data safe to modify |
|---|---|---|---|---|---|
| `GameManager()` | none | manager, Black to move | never | creates a new match | n/a |
| `play_move(move, player)` | `move: (row, col)`, `player: BLACK \| WHITE` | `GameState` snapshot | game over, not `player`'s turn, illegal or malformed move, invalid player | yes, only if it succeeds (a rejected call changes nothing) | yes (deep copy) |
| `get_state()` | none | `GameState` snapshot | never | no | yes (deep copy) |
| `get_valid_moves()` | none | `list[(row, col)]` for the current player, row-major; `[]` after the end | never | no | yes (new list) |
| `get_score()` | none | `{BLACK: n, WHITE: m}` counted from the board | never | no | yes (new dict) |
| `reset()` | none | `None` | never | yes: starts a new match | n/a (older snapshots are unaffected) |

There is no `pass` method: passing is automatic and cannot be chosen.
The engine does not know who (human or AI) controls a colour, and it does not
store which colour belongs to "Player 1". It accepts `play_move(move, player)`
from any source, as long as `player` is the colour whose turn it is.

`GameState` fields: `board`, `current_player`, `last_move`, `move_number`,
`move_history`, `pass_history`, `game_over`, `winner`. Scores are not stored.
- `move_history` entry: `{"move_number", "player", "move", "flipped_positions",
  "flipped_count"}`
- `pass_history` entry: `{"event": "PASS", "player", "move_number"}`, where
  `player` is who passed and `move_number` is the move that caused it.

## Behaviour in detail

**Rules implemented (standard Othello).** 8x8 board; Black moves first; a move
must flip at least one opponent disc in a straight line (8 directions) closed by
the mover's own disc; occupied squares and non-capturing moves are illegal;
a player with no legal move passes; the game ends when neither player can move
(this includes a full board); more discs wins, equal counts is a draw.

**`GameManager` responsibilities.** It owns one `GameState`, validates who may
move, applies the move through `rules`, records history, advances the turn
(applying the pass rule) and detects the end. It contains no disc-flipping logic
(that is `rules.py`) and no player-type logic.

**Move execution (`play_move`) order.** (1) reject if the game is over;
(2) reject if `player` is not the current player; (3) compute flips and the new
board (raises for an illegal or malformed move); (4) only then update board,
`last_move`, `move_number` and `move_history`; (5) advance the turn and detect
the end. Steps 1 to 3 run before any state change, so a rejected call leaves the
match untouched.

**Automatic pass.** After each move the engine uses `rules.get_next_player`:
the opponent moves if they can; otherwise the same player moves again and one
entry is added to `pass_history` (`player` = who passed, `move_number` = the
move that caused it); if neither can move, the game ends. A pass is never a board
move: it does not change `board`, `last_move` or `move_number` and never appears
in `move_history`. No pass is recorded at the end of the game. After a pass,
`current_player` is already the player who moves next (`-entry["player"]`).

**History.** `move_history` has one entry per successful move only (never
rejected moves). `pass_history` is kept separate; combine them with `timeline()`
below if the GUI needs a single list.

**Score.** Not stored. `get_score()` counts discs on the current board, so it
cannot disagree with `board`.

**Termination.** `game_over` becomes `True` when neither player can move, and
`winner` is set at that moment: `BLACK`, `WHITE`, or `None` for a draw. While the
game runs, `winner` is `None` (use `game_over` to tell "draw" from "running").
After the end, `play_move` raises, `get_valid_moves()` returns `[]`, and
`current_player` still holds the last mover (meaningless).

**Reset.** `reset()` replaces the whole state with a fresh `GameState()`:
opening board, Black to move, no last move, move number 0, empty histories,
`game_over=False`, `winner=None`. Nothing from the previous match survives.

**Known limitations.** No undo, no custom starting position, no timer, no
serialization. `GameManager` is not thread-safe. Moves must be tuples of two
Python `int`s.

## For AI developers
Contract: receive `(board, player)`, return a legal `(row, col)`, or `None` only
when `get_valid_moves(board, player)` is empty. `None` is not a pass command and
`play_move(None, ...)` raises. In a running match the current player always has
a move, so `None` there means an AI bug.
Suggested method name (needs team approval): `get_best_move(board, player)`.

```python
from game.rules import (get_valid_moves, make_move,
                        get_next_player, get_score)

for move in get_valid_moves(board, player):
    child = make_move(board, move, player)      # board is unchanged
    next_player = get_next_player(child, player)
    if next_player is None:
        ...  # terminal position: score it with get_score(child)
    else:
        ...  # search (child, next_player)
```

**Pass rule in search:** `next_player` can equal `player`. Choose max or min
from `next_player`, never by simply alternating levels. In negamax form,
negate the child value (and swap alpha/beta) only if the player changed.

- Search with the `rules` functions, starting from `state.board` and
  `state.current_player`. Do not use a `GameManager` inside the search.
- At a depth limit, check `next_player is None` before using a heuristic.
- A pass is not a node of its own: `get_next_player` has already applied it.
- Row-major move order is for reproducibility only, not move quality.

## For the GUI developer
```python
from game import GameManager, BLACK, WHITE

manager = GameManager()
state = manager.get_state()          # a copy: safe to read
legal = manager.get_valid_moves()    # dots on the board
score = manager.get_score()          # {BLACK: n, WHITE: m}
manager.play_move((2, 3), state.current_player)
manager.reset()                      # "Restart Game" / "Play Again"
```

| Screen element | Source |
|---|---|
| Discs | `state.board` |
| Turn banner | `state.current_player`, only while `not state.game_over` (afterwards it still holds the last mover) |
| "MOVE 23" | `state.move_number + 1` while running; after the end there is no next move |
| Score | `manager.get_score()` |
| Highlighted square | `state.last_move` |
| Recent moves, `+3` | `state.move_history[-5:]`, `flipped_count` |
| Pass message | `state.pass_history` |
| Result screen | `state.game_over`, then `state.winner` (`None` = draw) |
| You / AI Opponent, difficulty, depth | GUI / application settings |

```python
def square_name(move):               # (1, 0) -> "A2"
    row, col = move
    return f"{'ABCDEFGH'[col]}{row + 1}"

def timeline(state):                 # moves and passes in the order they happened
    events = state.move_history + state.pass_history
    return sorted(events, key=lambda e: (e["move_number"], "event" in e))
```

- `winner` is also `None` while the game is running, so check `game_over` first.
- Detect a new pass by checking whether `pass_history` grew after `play_move`.
- `GameManager` is not thread-safe: call it from the GUI thread only.
- If the AI runs in a thread, ignore its result after Restart or Main Menu.
  The engine cannot detect it, and an old move that is legal in the new match
  **will be accepted**. Comparing `move_number` is not enough; keep a match id:

```python
match_id = 0                      # add 1 on every Restart and Main Menu

def request_ai_move():
    state = manager.get_state()
    start_worker(match_id, state.board, state.current_player)

def on_ai_result(result_id, move, player):   # runs on the GUI thread
    if result_id != match_id:
        return                    # computed for an earlier match
    manager.play_move(move, player)
    # If it is still the AI's turn (the human passed), request again.
```
- Pause, sound, coordinates and "show legal moves" are GUI-only settings.

## Tests
Run `pytest -v` from the repository root (`pytest.ini` sets the import path).
The tests also pin the public surface (the `GameState` field list and the
`GameManager` method list), so an accidental API change fails a test.
See `docs/integration_contracts.md` for the Engine / AI / GUI contract.
