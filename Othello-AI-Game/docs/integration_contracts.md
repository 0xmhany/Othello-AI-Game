# Integration Contracts

The stable interface between the **Game Engine** (`game/`), the **AI algorithms**
and the **GUI controller**. Source of truth: the code in `game/`; behaviour is
pinned by `tests/`. Details of each function are in `docs/game_engine.md`.

**Status legend:** ✅ implemented and tested · 🔜 planned (does not exist yet).

## 1. Layers and who owns what

| Concern | Owner | Status |
|---|---|---|
| Board, rules, turns, passes, history, result | Game Engine (`game/`) | ✅ |
| Which colour is human or AI, "Player 1/2", colour choice | Controller (application layer) | 🔜 |
| Choosing a move (`get_best_move`) | AI modules | Greedy ✅ · Minimax 🔜 · Alpha-Beta 🔜 |
| Drawing, clicks, sound, animation, coordinates, settings | GUI (`interface/`) | 🔜 |

Dependency direction: GUI/controller → engine ← AI. The engine imports only the
standard library (checked by a test) and never imports GUI, AI, evaluation or
interface code.

## 2. Engine ↔ GUI controller ✅

Import: `from game import GameManager, BLACK, WHITE`.

| Call | Parameters | Returns | Raises | Modifies match | Result safe to modify |
|---|---|---|---|---|---|
| `GameManager()` | - | manager | - | new match | n/a |
| `reset()` | - | `None` | - | yes (new match) | n/a |
| `get_state()` | - | `GameState` | - | no | yes (deep copy) |
| `get_valid_moves()` | - | `list[(row, col)]` | - | no | yes |
| `play_move(move, player)` | `(row, col)`, `BLACK`/`WHITE` | new `GameState` | `ValueError` | yes, on success only | yes (deep copy) |
| `get_score()` | - | `{BLACK: n, WHITE: m}` | - | no | yes |

`GameState` fields (order and names are pinned by a test): `board`,
`current_player`, `last_move`, `move_number`, `move_history`, `pass_history`,
`game_over`, `winner`.

- Current player: `state.current_player` (valid only while `not state.game_over`).
- Game over / winner: `state.game_over`, then `state.winner` (`None` = draw when over).
- Move entry: `{"move_number", "player", "move", "flipped_positions", "flipped_count"}`.
- Pass entry: `{"event": "PASS", "player", "move_number"}`; `player` is who passed.
  Message example: `f"{name[e['player']]} has no legal moves. {name[-e['player']]}'s turn."`
- Moves and passes are separate lists; merge with the `timeline()` helper in
  `docs/game_engine.md` if one list is needed.

Guarantees (each covered by tests):
1. A rejected `play_move` (game over, wrong player, occupied, outside the board,
   non-capturing, malformed move or player) raises `ValueError` and changes nothing.
2. Passing is automatic; after a pass the same colour is simply `current_player` again.
3. Human vs Human, Human vs AI and any colour choice use the same `GameManager`
   and the same `play_move(move, player)` call. Black always starts.
4. Snapshots are independent of the live match and of each other, also across `reset()`.

Controller responsibilities (not engine features):
- Keep the colour ↔ Player 1/Player 2 ↔ human/AI mapping. Example: if Player 1
  picks White, the controller maps White → Player 1 and still sees Black as the
  first `current_player`.
- Read `current_player` after every `play_move` and ask that colour's source for
  the next move, because the same colour can move twice in a row.
- Call the engine from one thread; when an AI runs in a worker, discard results
  from an earlier match (match-id pattern in `docs/game_engine.md`).

## 3. Engine ↔ AI algorithms

Implemented ✅ (all pure, none modify the board they receive, all raise
`ValueError` for an invalid board or player), from `game.rules`:
`get_valid_moves(board, player)`, `make_move(board, move, player)` (returns a new
board), `get_next_player(board, last_player)` (applies the pass rule; `None` =
terminal), `get_score(board)`, `is_game_over(board)`, `get_winner(board)`,
`get_flipped_discs(board, move, player)`, `is_valid_move(...)`, `has_valid_moves(...)`.

Agent contract: `get_best_move(board, player)` returns a legal `(row, col)`, or
`None` only when the player has no legal move. It must not modify `board` and must
not use a `GameManager` inside the search. The Greedy module follows this today.
Minimax and Alpha-Beta are 🔜: their files are not in the repository yet, so
nothing here is verified for them.

Search rule: after `make_move`, call `get_next_player`; the result can equal the
mover (a pass), so decide max/min from that value instead of alternating levels.

## 4. Not provided by the engine

Undo/redo, custom start positions, timers, saving/loading, player identities or
types, `HumanPlayer`/`AIPlayer` classes, a manual pass command, scores stored in
state, GUI coordinates or labels, sound, animation, settings.

## 5. Changing this contract

Treat these as breaking changes: renaming or removing a `GameManager` method or
`GameState` field, changing a return type or an entry key in the histories,
changing what `winner` or `current_player` mean, or letting a function modify its
input. Update the tests that pin the contract and this document in the same commit.
