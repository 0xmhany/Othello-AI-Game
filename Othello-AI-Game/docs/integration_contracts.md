# Integration Contracts

The stable interface between the **Game Engine** (`game/`), the **AI algorithms**
and the **GUI controller**. Source of truth: the code in `game/`; behaviour is
pinned by `tests/`. Details of each function are in `docs/game_engine.md`.

**Status legend:** ✅ implemented and tested.

## 1. Layers and who owns what

| Concern | Owner | Status |
|---|---|---|
| Board, rules, turns, passes, history, result | Game Engine (`game/`) | ✅ |
| Which colour is human or AI, "Player 1/2", colour choice | Controller (`interface/controller.py`) | ✅ |
| Choosing a move (`get_best_move`) | AI modules | Greedy ✅ · Minimax ✅ · Alpha-Beta ✅ |
| Difficulty → algorithm module, availability, depth label | AI adapter (`interface/ai_adapter.py`) | ✅ |
| Running the AI without freezing the window | AI worker (`interface/ai_worker.py`) | ✅ |
| Drawing, clicks, sound, coordinates, settings (no animation) | GUI (`interface/`) | ✅ |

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
not use a `GameManager` inside the search. Greedy, Minimax and Alpha-Beta all follow
this. Minimax and Alpha-Beta also accept an optional `depth` argument
(`get_best_move(board, player, depth=DEFAULT_DEPTH)`) and define a module-level
`DEFAULT_DEPTH` that the adapter shows as "N plies". Alpha-Beta imports its
evaluation and terminal scoring from `algorithms/minimax/minimax.py`.

Search rule: after `make_move`, call `get_next_player`; the result can equal the
mover (a pass), so decide max/min from that value instead of alternating levels.

## 4. GUI layers ✅

```text
main.py -> interface/gui.py (MainWindow, screens, dialogs)
                 |
                 v
        interface/controller.py (GameController)
           |                 |
           v                 v
   game.GameManager    interface/ai_adapter.py -> algorithms.* (get_best_move)
                             |
                             v
                   interface/ai_worker.py (worker thread)
```

| Component | Responsibility | Interface (direction of calls) |
|---|---|---|
| GUI (`gui.py`, `screens/`, `dialogs/`, `components/`) | Draw state, turn clicks into intents | calls `controller.start_match(GameConfig)`, `human_move(row, col)`, `pause()`, `resume()`, `restart()`, `leave_match()`; reads `controller.state`, `hint_moves()`, `result()`, `players()`; listens to signals `state_changed`, `thinking_changed`, `move_played`, `rejected`, `error`, `match_finished` |
| Controller | Owns the one `GameManager`; maps colours to Player 1/2 or human/AI; decides who moves next; applies every move through `play_move`; discards stale AI results (match id) | calls `agent_loader(difficulty)` (default `load_agent`), starts `AIWorker`, calls `manager.play_move(move, player)` |
| AI adapter | The single mapping difficulty → module | `describe(difficulty) -> AgentStatus(agent, reason)`, `load_agent(d) -> Agent | None`, `is_available(d)`, `unavailable_reason(d)`; `Agent.choose_move(board, player)`, `Agent.info`, `Agent.depth_label` |
| AI worker | Run `choose_move` on a COPY of the board in a `QRunnable` | signals `finished(match_id, move, player)` and `failed(match_id, message)`; never touches `GameManager` |
| Game engine | Single source of truth for rules and state | see section 2 |
| AI algorithms | Choose a move from `(board, player)` | see section 3 |

Move flow: the GUI reports a click → controller checks it is a human turn and calls
`play_move` (the engine accepts or raises `ValueError`) → `state_changed` → the
controller reads `current_player`; if it is the AI's colour it starts a worker with
a board copy → the worker returns a move through a signal → the controller checks
the match id, applies it with `play_move` and repeats. Pause holds a finished AI
move until Resume. An AI move rejected by the engine is reported through `error`,
never replaced by another move.

### Adding another algorithm without touching the GUI

1. Create the module, e.g. `algorithms/my_algo/my_algo.py`, exposing
   `get_best_move(board, player)` (and optionally `DEFAULT_DEPTH = <int>`), using
   only `game.rules` functions and never modifying `board`.
2. Edit the `ALGORITHMS` entry of the difficulty it should serve in
   `interface/ai_adapter.py` (module path, display name, texts).
3. Add tests to `tests/test_agents.py`. No screen, controller or worker changes are
   needed: the setup screen, the AI information screen and the controller read the
   adapter.

If a module is missing, fails to import or has the wrong signature, `describe()`
returns the reason, the card is disabled with the text "UNAVAILABLE" and the reason
as tooltip, and the GUI keeps working.

## 5. Not provided by the engine

Undo/redo, custom start positions, timers, saving/loading, player identities or
types, `HumanPlayer`/`AIPlayer` classes, a manual pass command, scores stored in
state, GUI coordinates or labels, sound, animation, settings.

## 6. Changing this contract

Treat these as breaking changes: renaming or removing a `GameManager` method or
`GameState` field, changing a return type or an entry key in the histories,
changing what `winner` or `current_player` mean, or letting a function modify its
input. Update the tests that pin the contract and this document in the same commit.
