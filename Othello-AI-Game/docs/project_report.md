# Othello AI Game: Project Report

## 1. Project overview

A desktop Othello (Reversi) game in Python. A person plays on an 8×8 board either
against a computer opponent (three difficulty levels, each backed by a different
search algorithm) or against another person. The interface includes legal-move hints,
last-move highlighting, automatic forced-pass handling, move history, pause and resume,
restart, and results, settings, How to Play and AI Information screens. The project is built as a university
Artificial Intelligence course project, so the priority is correct rules, clear
architecture and understandable AI algorithms rather than production optimisation.

## 2. Problem description

Othello is a two-player, zero-sum game with perfect information. Each turn a player
must place a disc that traps at least one opponent disc; if no such move exists the
turn is passed. The task is to implement the rules once, and to build computer
players of increasing strength on top of them, then connect everything to a GUI.

## 3. Objectives

- Implement standard Othello rules in one place (the game engine).
- Implement three AI algorithms: Greedy (Easy), Minimax (Medium) and Minimax
  with Alpha-Beta Pruning (Hard), sharing the same interface.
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
| Hard | Minimax + Alpha-Beta Pruning + Heuristic Evaluation, depth 5 | same value as Minimax, skipping branches that cannot change the decision |

Minimax and Alpha-Beta score leaves with the same evaluation function (square
values, mobility, disc difference) and finished games with the same win/loss/draw
score. Alpha-Beta imports that code from the Minimax module instead of copying it.
Passes never consume search depth. Full description: [algorithms.md](algorithms.md).

## 7. Difficulty levels

| Difficulty | Algorithm | Depth | Measured time per move (mid-game, see 9.1) |
|---|---|---|---|
| Easy | Greedy | none | negligible |
| Medium | Minimax | 4 | avg 2.04 s, max 3.69 s |
| Hard | Minimax + Alpha-Beta Pruning + Heuristic Evaluation | 5 | avg 2.04 s, max 3.48 s |

The times above are the original measurements. In the later final audit, on a different
set of positions and after move ordering was added, Alpha-Beta at depth 5 averaged
0.56 s (max 0.99 s) and Minimax at depth 4 averaged 2.78 s (max 6.06 s).

Hard was set to depth 5 because, in the original measurements, Alpha-Beta at depth 5 costs about the same time as Minimax
at depth 4, while depth 6 was too slow (average 9.56 s, max 15.90 s).

## 8. Testing strategy and actual results

Final audit environment: Python 3.12.3, PySide6 6.12.1, pytest 9.2.0, Linux,
Qt `offscreen`. Command: `python -m pytest`.

| File | Tests | What it covers |
|---|---|---|
| `tests/test_board.py` | 27 | board creation, copy, validation |
| `tests/test_rules.py` | 392 | legal moves, flipping, passes, game over, winner |
| `tests/test_game_manager.py` | 142 | turns, history, snapshots, errors |
| `tests/test_engine_reference.py` | 66 | perft node counts and full random games checked against an independent implementation |
| `tests/test_agents.py` | 143 | Greedy; Minimax compared with an independent reference search and an exact end-game solver; Alpha-Beta equal to Minimax and to the reference, pruning, passes, terminal states, immutability |
| `tests/test_alpha_beta_stress.py` | 58 | Alpha-Beta against an independent Minimax on random positions, passes, invalid input, move ordering |
| `tests/test_gui.py` | 49 | adapter loading and error reporting, controller (Human vs Human, Human vs AI at all difficulties, stale results after restart, pause, full games), window navigation, dialogs, results screen, responsiveness |
| **Total** | **877** | |

**Result of the final run: 877 passed, 0 failed, 0 skipped.**

The team also successfully performed practical testing of the Windows executable and
the GUI on a real display.

Earlier checks, made before the final audit: Alpha-Beta chose the same move as Minimax
on 144 sampled positions at depths 1 to 3 (and on late positions at depth 4 in the test
suite); with a real depth-4 Minimax search in the worker thread, the Qt event loop's
longest gap was 20 ms (test asserts under 0.5 s).

Not covered by automated tests: real mouse clicks on a display, other operating
systems and Python versions.

## 9. Benchmarking methodology and results

All numbers below are the original measurements, taken in this project's environment (Python 3.12.3, one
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

- Search is plain Python without a transposition table or iterative deepening
  (Alpha-Beta orders moves best-square-first inside the tree only); moves at depth 4
  and 5 can take up to several seconds in the middle game.
- The evaluation weights are hand-chosen and were not tuned.
- The AI runs in a thread; Python's GIL still shares one core, but the GUI stayed
  responsive in the measurement above.
- No undo, saved games, custom positions or timers.
- Automated GUI tests run headless only; the Inter font is not bundled.
- Benchmarks are small single runs on one machine.

## 11. Future improvements

- Better move ordering and a transposition table to deepen Hard.
- Tune the evaluation weights by self-play; add stability and frontier terms.
- An exact end-game solver for the last empty squares.
- Larger, repeated benchmarks with statistics.
- Undo, game saving and an AI-vs-AI demonstration mode.
- Check the GUI on other operating systems and Python versions.

## Team Organization and Individual Contributions

### Team and distribution of responsibilities

The project was developed by a team of six students. Work was divided along the
architecture described in section 4: the game engine, the graphical interface, and
the AI algorithms, with a clearly defined
responsibility for each member. The parts communicate through small, fixed interfaces (the `GameManager`
API for the engine, `get_best_move(board, player)` for every algorithm, and the
adapter and controller on the GUI side; see `integration_contracts.md`), so members
could develop their parts independently and bring them together afterwards.

| Team Member | Role | Main Contribution |
|---|---|---|
| Mohammed Hany | Game Engine, Integration & QA | Core game engine and game logic, board and rules implementation, move validation, disc flipping, turn management, pass handling, game termination, integration between the engine, AI, and GUI, testing, debugging, code review, and quality assurance. |
| Mohammed Abdel Hakim | GUI Development | Graphical user interface implementation, screens, visual components, dialogs, and user interaction. |
| Mohammed Waleed | Greedy AI Implementation | Greedy algorithm implementation, Easy difficulty, and validation of the Greedy strategy. |
| Abdulrahman Ahmed | Minimax AI Implementation | Minimax search implementation, Medium difficulty, and validation of Minimax decision-making. |
| Elsaied Salem | Alpha-Beta Pruning Implementation | Alpha-Beta pruning implementation, search optimization through pruning, and contribution to the Hard difficulty. |
| Ibrahim Hany | Heuristic Evaluation & AI Performance | Heuristic evaluation, positional and strategic evaluation, AI decision quality, and performance improvements supporting the advanced difficulty. |

### Mohammed Hany: Game Engine, Integration & QA

Mohammed Hany's contribution has two distinct parts: **individual ownership of the game
engine**, and **project-wide integration, review, testing, debugging and support** that
involved the work of the other members.

*Game engine (individual ownership).* He designed and implemented the engine in
`game/`: board representation and initial position (`board.py`), the pure rule
functions for legal moves, capturing in eight directions, forced passes, game end,
score and winner (`rules.py`), and the `GameState` / `GameManager` layer that applies
moves, advances the turn, and records move and pass history separately
(`game_manager.py`). The engine follows the immutable-style design in which a valid
move returns a new board and never modifies the old one, and it exposes the interface
that the algorithms and the GUI depend on.

*Integration.* He worked on bringing the engine, the three algorithms and the GUI
together into one application: making the engine's interface fit the algorithms'
`get_best_move(board, player)` contract and the GUI's controller, and checking that
the parts agreed on the board representation, player identities and turn and pass
handling. The result is the structure described in section 4 and in
`integration_contracts.md`: the GUI never contains rules, the algorithms never use the
game manager, and the engine does not depend on either.

*Review, testing and quality assurance.* He reviewed the implementation of the
different parts, tested components individually, and tested the integrated application
to confirm that the parts worked correctly together. This work is reflected in the
automated pytest suite (877 tests at the final review; see section 8) and in the final
verification review, which checked the engine against published Othello node counts
and an independent reference implementation, checked that Alpha-Beta returns the same
decisions as Minimax, and exercised the GUI controller, worker thread and window
headlessly. That review found and corrected several defects (a stale illegal-move
message after Restart, a pass message that disappeared too early, Restart waiting
behind an old AI search, and minor text and documentation issues) and added
regression tests for them.

*Debugging and team support.* He identified, debugged and fixed issues found during
implementation and integration, and helped other members with technical problems in
their own components, contributing to the stability, correctness and consistency of
the final application.

These responsibilities should be read as a combination of Game Engine Development,
System Integration, Testing, Code Review, Debugging, Quality Assurance and Team
Support. The GUI, the AI algorithms and the heuristic evaluation were the responsibility of
the members below, and his role with respect to them was integration,
review, testing and support.

### Mohammed Abdel Hakim: GUI Development

Responsible for the graphical user interface and the interaction between the player
and the game (`interface/`). The GUI is a PySide6 application with a main menu, game
setup, game screen with the board, player cards and move history, a results screen,
and pause, settings and how-to-play dialogs. It reads the game state through the GUI
controller and runs the AI in a worker thread so that the window stays responsive.
Full description: [GUI_README.md](GUI_README.md).

### Mohammed Waleed: Greedy AI Implementation

Responsible for the Greedy algorithm used at the Easy level
(`algorithms/greedy/greedy.py`): from the legal moves of the current player it
selects the move that flips the most discs immediately, without looking ahead. He was also
responsible for validating the Greedy strategy.

### Abdulrahman Ahmed: Minimax AI Implementation

Responsible for the Minimax algorithm used at the Medium level
(`algorithms/minimax/minimax.py`, default depth 4): a depth-limited game-tree search
that alternates maximising and minimising players, handles passes without consuming
depth, and scores finished games separately from heuristic leaf evaluations. He was also responsible for validating Minimax
decision-making.

### Elsaied Salem: Alpha-Beta Pruning Implementation

Responsible for Alpha-Beta Pruning (`algorithms/alpha_beta/alpha_beta.py`, default
depth 6) and for search optimisation through pruning. The algorithm returns the same
decision as Minimax at equal depth while skipping branches that cannot change the
result.

### Ibrahim Hany: Heuristic Evaluation & AI Performance

Responsible for the heuristic evaluation (square weights, mobility and disc
difference), covering positional and strategic assessment, AI decision quality and
performance improvements supporting the advanced difficulty. The evaluation is
implemented in the Minimax module and imported by Alpha-Beta, so both algorithms
evaluate every position identically.

### The Hard difficulty

The Hard level is a collaborative result. It combines Alpha-Beta Pruning (Elsaied
Salem), which makes the deeper search affordable, with Heuristic Evaluation (Ibrahim
Hany), which judges the positions that the search reaches.

### Individual ownership and collaborative work

| Area | Individual ownership | Collaborative work |
|---|---|---|
| Game engine | Mohammed Hany | Interface agreed with the AI and GUI members |
| GUI | Mohammed Abdel Hakim | Connection to the engine and the AI through the controller and adapter |
| Greedy, Minimax, Alpha-Beta | Mohammed Waleed, Abdulrahman Ahmed, Elsaied Salem | Shared `get_best_move(board, player)` contract |
| Heuristic evaluation | Ibrahim Hany | Shared by Minimax and Alpha-Beta; combined with pruning in the Hard level |
| Integration of all parts | | Mohammed Hany, with the owners of each part |
| Testing and review | | Mohammed Hany for the integrated application; each member for their own component |
| Documentation | | The team |

### How the components were brought together

1. The engine fixes the rules and the state model (`GameState`, `GameManager`).
2. Each algorithm module takes a board and a player and returns a legal move, using
   only the engine's pure rule functions.
3. The GUI adapter maps each difficulty to its algorithm and reports whether it can be
   loaded; the GUI controller is the only GUI code that calls the engine.
4. The integrated application was then tested as a whole (all difficulties, both
   modes, passes, pause and restart, game end), and defects found at this stage were
   debugged and fixed together with the owners of the affected parts.
