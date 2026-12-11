# Othello AI Game: Project Report

## 1. Project overview

A desktop Othello (Reversi) game in Python. A person plays on an 8×8 board either
against a computer opponent (three difficulty levels, each backed by a different
search algorithm) or against another person. The project is built as a university
Artificial Intelligence course project, so the priority is correct rules, clear
architecture and understandable AI algorithms rather than production optimisation.

## 2. Problem description

Othello is a two-player, zero-sum game with perfect information. Each turn a player
must place a disc that traps at least one opponent disc; if no such move exists the
turn is passed. The task is to implement the rules once, and to build computer
players of increasing strength on top of them, then connect everything to a GUI.

## 3. Objectives

- Implement standard Othello rules in one place (the game engine).
- Implement three AI algorithms: Greedy (Easy), Minimax (Medium) and Alpha-Beta
  Pruning (Hard), sharing the same interface.
- Provide a GUI for Human vs AI and Human vs Human that never duplicates rules or
  AI logic and never freezes while the AI thinks.
- Test each layer and compare the algorithms.

## 4. Architecture

```text
main.py -> interface/gui.py -> interface/controller.py -> game.GameManager
                                       |
                                       v
                        interface/ai_adapter.py -> algorithms/*  (get_best_move)
                                       |
                                       v
                        interface/ai_worker.py (worker thread, board copy)
```

- `game/`: board, rules and `GameManager` (standard library only).
- `algorithms/`: one module per algorithm, all exposing `get_best_move(board, player)`.
- `interface/`: PySide6 GUI. The controller is the only GUI code that calls
  `GameManager`; the adapter is the only code that imports algorithms.

Interfaces and how to add an algorithm: [integration_contracts.md](integration_contracts.md).

## 5. Game rules and implementation

The engine represents the board as an 8×8 list (`EMPTY = 0`, `BLACK = 1`,
`WHITE = -1`; the opponent of `p` is `-p`). A move is a zero-based `(row, col)`
tuple. Legal moves, flipped discs, passes and game-over detection are pure functions
in `game/rules.py`; `make_move` returns a new board and never modifies its input.
`GameManager` applies moves, handles forced passes automatically and keeps separate
move and pass histories. Details: [game_engine.md](game_engine.md).

## 6. AI algorithms

| Level | Algorithm | Idea |
|---|---|---|
| Easy | Greedy | play the move that flips the most discs now |
| Medium | Minimax, depth 4 | search all moves and replies 4 placements deep, assume the opponent minimises the AI's value |
| Hard | Alpha-Beta, depth 5 | same value as Minimax, skipping branches that cannot change the decision |

Minimax and Alpha-Beta score leaves with the same evaluation function (square
values, mobility, disc difference) and finished games with the same win/loss/draw
score. Alpha-Beta imports that code from the Minimax module instead of copying it.
Passes never consume search depth. Full description: [algorithms.md](algorithms.md).

## 7. Difficulty levels

| Difficulty | Algorithm | Depth | Measured time per move (mid-game, see 9.1) |
|---|---|---|---|
| Easy | Greedy | none | negligible |
| Medium | Minimax | 4 | avg 2.04 s, max 3.69 s |
| Hard | Alpha-Beta | 5 | avg 2.04 s, max 3.48 s |

Hard uses depth 5 because Alpha-Beta at depth 5 costs about the same time as Minimax
at depth 4, while depth 6 was too slow (average 9.56 s, max 15.90 s).

## 8. Testing strategy and actual results

> **Superseded figures.** The test counts and timings in sections 7-9 are the
> original measurements. The final audit re-ran everything: the current test
> totals and timings are in the root `README.md` ("Testing" and "Performance").
> Notably, `tests/test_alpha_beta_stress.py` (57 tests) was missing from the table
> below, and Alpha-Beta later gained internal move ordering, which made depth 5
> faster than the times listed here.

Command: `python -m pytest` (Python 3.12.3, PySide6 6.12.1, offscreen Qt).

| File | Tests | What it covers |
|---|---|---|
| `tests/test_board.py` | 27 | board creation, copy, validation |
| `tests/test_rules.py` | 392 | legal moves, flipping, passes, game over, winner |
| `tests/test_game_manager.py` | 142 | turns, history, snapshots, errors |
| `tests/test_agents.py` | 143 | Greedy; Minimax compared with an independent reference search and an exact end-game solver; Alpha-Beta equal to Minimax and to the reference, pruning, passes, terminal states, immutability |
| `tests/test_gui.py` | 37 | adapter loading and error reporting, controller (Human vs Human, Human vs AI at all difficulties, stale results after restart, pause, full games), window navigation, responsiveness |
| **Total** | **741** | |

**Result of the final run: 741 passed, 0 failed, 0 skipped** (161 s).
Before integration the original project (engine + GUI + Greedy) had 649 passing
tests and the Minimax project 670; these are separate earlier runs.

Specific checks: Alpha-Beta chose the same move as Minimax on 144 sampled positions
at depths 1 to 3 (and on late positions at depth 4 in the test suite); with a real
depth-4 Minimax search in the worker thread, the Qt event loop's longest gap was
20 ms (test asserts under 0.5 s).

Not covered by automated tests: real mouse clicks on a display, other operating
systems and Python versions.

## 9. Benchmarking methodology and results

All numbers below were measured in this project's environment (Python 3.12.3, one
machine, single run, no repetition), so they show relative behaviour, not absolute
speed on other computers.

### 9.1 Time per move

Six mid-game positions (random legal play, 16 and 28 placements, fixed seeds),
one search per position, wall-clock time.

| Algorithm | Depth | Average (s) | Maximum (s) |
|---|---|---|---|
| Minimax | 3 | 0.197 | 0.384 |
| Alpha-Beta | 3 | 0.073 | 0.120 |
| Minimax | 4 | 2.036 | 3.687 |
| Alpha-Beta | 4 | 0.396 | 0.675 |
| Alpha-Beta | 5 | 2.038 | 3.480 |
| Alpha-Beta | 6 | 9.555 | 15.897 |

### 9.2 Games

Each game starts from a seeded 4-placement random opening; each opening is played
once with the tested algorithm as Black and once as White. "Margin" is the average
final disc difference from the tested algorithm's side.

| Tested | Opponent | Games | Won / Lost / Drawn | Avg margin | Avg / max own move time (s) |
|---|---|---|---|---|---|
| Minimax d2 | Greedy | 8 | 7 / 1 / 0 | +25.5 | 0.013 / 0.04 |
| Minimax d3 | Greedy | 8 | 8 / 0 / 0 | +39.9 | 0.135 / 0.74 |
| Minimax d4 | Greedy | 4 | 4 / 0 / 0 | +43 | 0.906 / 6.26 |
| Alpha-Beta d2 | Greedy | 8 | 7 / 1 / 0 | +25.5 | 0.006 / 0.02 |
| Alpha-Beta d3 | Greedy | 8 | 8 / 0 / 0 | +39.9 | 0.042 / 0.26 |
| Alpha-Beta d4 | Greedy | 8 | 8 / 0 / 0 | +44 | 0.134 / 1.17 |
| Alpha-Beta d5 | Greedy | 4 | 4 / 0 / 0 | +48.5 | 0.575 / 3.45 |
| Alpha-Beta d5 | Minimax d4 | 6 | 3 / 2 / 1 | +7.5 | about 1.3 / 10.99 |

Observations (not conclusions): Minimax and Alpha-Beta at the same depth play
identical games (same results and margins) and Alpha-Beta is faster. Both beat
Greedy in most games. In the 6 games between Hard (depth 5) and Medium (depth 4)
Hard won 3, lost 2 and drew 1, which is too small a sample to claim Hard is
stronger; with a hand-tuned heuristic a deeper search does not guarantee a win.
An earlier, separate benchmark of the Minimax project reported Minimax winning all
8 games against Greedy at depths 2, 3 and 4; it was not reproduced here (a 4-opening
depth-2 run gave 7 wins and 1 loss), probably because the openings differ.

## 10. Limitations

- Search is plain Python without move ordering, transposition tables or iterative
  deepening; moves at depth 4 and 5 can take several seconds in the middle game.
- The evaluation weights are hand-chosen and were not tuned.
- The AI runs in a thread; Python's GIL still shares one core, but the GUI stayed
  responsive in the measurement above.
- No undo, saved games, custom positions or timers.
- GUI tested headless only; the Inter font is not bundled.
- Benchmarks are small single runs on one machine.

## 11. Future improvements

- Move ordering (corners first) and a transposition table to deepen Hard.
- Tune the evaluation weights by self-play; add stability and frontier terms.
- An exact end-game solver for the last empty squares.
- Larger, repeated benchmarks with statistics.
- Undo, game saving and an AI-vs-AI demonstration mode.
- Check the GUI on other operating systems and Python versions.
