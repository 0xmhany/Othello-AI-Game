# Algorithms
 
## Greedy AI (Easy level)
 
 
The Greedy AI is the Easy opponent. It looks at every legal move and
plays the one with the greatest immediate gain: the most opponent discs flipped.
It does not look ahead.
 
### Usage
```python
from algorithms.greedy.greedy import get_best_move
 
move = get_best_move(board, player)   # (row, col), or None if no legal move
```
- `board`: 8x8 list (`EMPTY=0`, `BLACK=1`, `WHITE=-1`)
- `player`: `BLACK` or `WHITE`
- Returns a legal `(row, col)` (zero-based, `A1 = (0, 0)`), or `None` only
  when the player has no legal move.
 
With the game manager:
```python
state = manager.get_state()
move = get_best_move(state.board, state.current_player)
manager.play_move(move, state.current_player)
```
 
### Behaviour
- Maximises the number of discs flipped by the move.
- Ties are broken by the first move in row-major order (deterministic).
- Never modifies the board.
- Passes are handled by the game engine; the AI only returns `None` when
  it has no move.
 
### Files
- `algorithms/greedy/greedy.py`: the AI
- `tests/test_agents.py`: tests (`python -m pytest tests/test_agents.py -v`)
- `docs/algorithms.md`: detailed explanation
 
 
## Minimax AI (Medium level)
 
The Medium opponent searches the game tree: it tries every legal move, then every
reply of the opponent, and so on, up to `depth` moves. It assumes the opponent
always plays the reply that is worst for the AI. It searches to a default depth
of 4 and scores positions with the heuristic evaluation.
 
### Usage
```python
from algorithms.minimax.minimax import get_best_move
 
move = get_best_move(board, player)             # depth = DEFAULT_DEPTH (4)
move = get_best_move(board, player, depth=2)    # faster, weaker
```
- `board` and `player`: same as Greedy.
- `depth`: int >= 1, otherwise `ValueError`. It counts disc placements; a pass
  costs nothing.
- Returns a legal `(row, col)`, or `None` only when the player has no legal move.
 
### How it works
- **MAX / MIN:** on the AI's turn it keeps the highest value, on the opponent's
  turn the lowest. Who is MAX or MIN is decided by *who moves*, not by the level,
  because after a pass the same colour moves twice (`get_next_player`).
- **Game over inside the search:** the result is scored by `final_score`
  (`+10000` plus disc margin for a win, `-10000` plus margin for a loss, `0` for a
  draw), so a real win beats any "nice looking" position.
- **Leaf positions** (depth reached) are scored with the evaluation function.
- No pruning: every branch is visited.
- Never modifies the board; ties go to the first move in row-major order.
 
### Evaluation function (shared by Minimax and Alpha-Beta)
`evaluate(board, player)` in `algorithms/minimax/minimax.py`, positive = good for `player`:
 
1. **Position:** a table of square values (corners +100, squares next to corners
   -20 / -50, edges positive). A square next to a corner uses weight 2 instead once
   that corner belongs to the same player.
2. **Mobility:** own legal moves minus opponent legal moves, weight 5.
3. **Discs:** disc difference, weighted by how full the board is (weight 1 x filled/64).
 
The search computes the same value through `_combine`, which reuses the move lists
it already generated; the result is identical to `evaluate`.
 
### Files
- `algorithms/minimax/minimax.py`: the search, the evaluation function and
  `build_game_tree` (explicit tree for explanation and the report)
- `tests/test_agents.py`: tests (compared against an independent reference search)
 
 
## Alpha-Beta Pruning AI (Hard level)
 
The Hard opponent combines Minimax search, Alpha-Beta pruning and the heuristic
evaluation, with a default depth of 5.
 
Alpha-Beta is Minimax plus pruning. It returns the same value for a position as
Minimax searched to the same depth, but it stops looking at the remaining moves of
a node as soon as they cannot change the decision.
 
### Usage
```python
from algorithms.alpha_beta.alpha_beta import get_best_move
 
move = get_best_move(board, player)             # depth = DEFAULT_DEPTH (5)
move = get_best_move(board, player, depth=3)
```
Same contract as Greedy and Minimax.
 
### How it works
- **alpha** is the best value the AI (MAX) is already sure to get; **beta** is the
  best value the opponent (MIN) is already sure to get.
- At a MAX node alpha is raised, at a MIN node beta is lowered. When
  `alpha >= beta` the loop stops (a cut-off): the player one level up would never
  allow this position.
- The root passes the best value found so far as alpha, so later root moves only
  matter if they are strictly better. This keeps "first best move wins ties".
- **Shared with Minimax (imported, not copied):** `_combine` (evaluation),
  `final_score` (terminal score), `_next_turn` (turn and pass rule) and the depth
  check. Both algorithms therefore evaluate every position identically.
- Passes never use up depth; the board is never modified.
- Root moves are tried in row-major order (this keeps the tie-break identical to
  Minimax). Inside the tree, moves are tried best-square-first (`_ordered`, using
  the same `POSITION_WEIGHTS` table): this only makes cut-offs earlier and never
  changes a value. No transposition table or iterative deepening was added.
 
### Search depth
`DEFAULT_DEPTH = 5` (one more than Medium). It was chosen by measurement; with the
internal move ordering, mid-game Alpha-Beta at depth 5 is several times faster per
move than Minimax at depth 4.
 
| Algorithm | Depth | Average | Maximum |
|---|---|---|---|
| Minimax (Medium) | 4 | 2.78 s | 6.06 s |
| Alpha-Beta (Hard) | 4 | 0.13 s | 0.21 s |
| Alpha-Beta (Hard, default) | 5 | 0.56 s | 0.99 s |
| Alpha-Beta | 6 | 2.12 s | 5.15 s |
 
Measured in the final audit on six mid-game positions, one machine, single run (see
the root `README.md`, "Performance").
 
### Files
- `algorithms/alpha_beta/alpha_beta.py`
- `tests/test_agents.py` (section 10: equality with Minimax and with the reference
  search, pruning, passes, terminal positions, end-game, immutability, input checks)
 
 
## Difficulty mapping
 
| Difficulty | Algorithm | Module | Depth |
|---|---|---|---|
| Easy | Greedy | `algorithms.greedy.greedy` | none |
| Medium | Minimax | `algorithms.minimax.minimax` | 4 |
| Hard | Minimax + Alpha-Beta Pruning + Heuristic Evaluation | `algorithms.alpha_beta.alpha_beta` | 5 |
 
The mapping lives in one place: `ALGORITHMS` in `interface/ai_adapter.py`. The
adapter checks that each module imports and exposes `get_best_move(board, player)`;
otherwise the difficulty is shown as unavailable together with the reason.
 
## How the algorithms use the Game Engine
 
All algorithms read the position through `game.rules` only: `get_valid_moves` for
legal moves, `make_move` for a child board (a new board, the input is untouched),
`get_next_player` for the turn and pass rule, `get_score` for disc counts. They do
not use `GameManager` and contain no copy of the rules.
 
## Complexity
 
With branching factor `b` (about 8 to 10 legal moves in the middle of Othello) and
depth `d`:
 
- **Greedy:** `O(b)` per move (one pass over the legal moves).
- **Minimax:** `O(b^d)` positions per move.
- **Alpha-Beta:** the same result with at best about `O(b^(d/2))` positions (perfect
  move ordering) and at worst `O(b^d)`. Without move ordering the saving is in
  between; measured times are in the project report.
 
## Minimax vs Alpha-Beta
 
| | Minimax | Alpha-Beta |
|---|---|---|
| Decision at the same depth | reference | identical (tested) |
| Branches visited | all | skips branches that cannot matter |
| Evaluation function | `evaluate` / `_combine` | the same (imported) |
| Used for | Medium (depth 4) | Hard (depth 5) |
 
## Implementation status
 
All three algorithms are implemented and tested. Nothing in this document is
planned-only.
 
