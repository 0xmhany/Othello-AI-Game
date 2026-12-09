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

| `GameManager` method | Returns | Behaviour |
|---|---|---|
| `GameManager()` | manager | new match, Black to move |
| `play_move(move, player)` | snapshot | applies the move and any pass; raises if the game is over, wrong turn or illegal move, leaving the state unchanged |
| `get_state()` | `GameState` | deep copy |
| `get_valid_moves()` | `list[(row, col)]` | for the current player; `[]` after the end |
| `get_score()` | `{BLACK: n, WHITE: m}` | current board |
| `reset()` | `None` | new match; older snapshots are unaffected |

There is no `pass` method: passing is automatic and cannot be chosen.

`GameState` fields: `board`, `current_player`, `last_move`, `move_number`,
`move_history`, `pass_history`, `game_over`, `winner`. Scores are not stored.
- `move_history` entry: `{"move_number", "player", "move", "flipped_positions",
  "flipped_count"}`
- `pass_history` entry: `{"event": "PASS", "player", "move_number"}`, where
  `player` is who passed and `move_number` is the move that caused it.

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
