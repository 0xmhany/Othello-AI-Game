# Othello AI Game

A desktop Othello (Reversi) game written in Python. A person plays on an 8×8 board
against a computer opponent with three difficulty levels, each backed by a different
search algorithm, or against another person on the same machine. The graphical
interface is built with PySide6 (Qt).

> GUI documentation lives in [Othello-AI-Game/docs/GUI_README.md](Othello-AI-Game/docs/GUI_README.md). This file covers
> the project as a whole: rules, engine, algorithms, installation and testing.

---

## Table of contents

1. [Project overview](#1-project-overview)
2. [Objectives](#2-objectives)
3. [Features](#3-features)
4. [Othello rules](#4-othello-rules)
5. [Architecture](#5-architecture)
6. [Directory structure](#6-directory-structure)
7. [Game engine](#7-game-engine)
8. [AI algorithms](#8-ai-algorithms)
9. [GUI overview and integration](#9-gui-overview-and-integration)
10. [Game execution flow](#10-game-execution-flow)
11. [Technologies and dependencies](#11-technologies-and-dependencies)
12. [Installation and running](#12-installation-and-running)
13. [Testing](#13-testing)
14. [Performance](#14-performance)
15. [Known limitations](#15-known-limitations)
16. [Future improvements](#16-future-improvements)
17. [Existing documents in `docs/`](#17-existing-documents-in-docs)
18. [Team members and contributions](#18-team-members-and-contributions)
19. [Academic context](#19-academic-context)

---

## 1. Project overview

The project is a university Artificial Intelligence course project. The priority is
correct rules, a clear architecture and understandable AI algorithms rather than
production-level optimisation.

The code is split into three layers that depend on each other in one direction only:

| Layer | Directory | Knows about |
|---|---|---|
| Game engine | `game/` | the standard library only |
| AI algorithms | `algorithms/` | the engine's pure rule functions |
| Interface (GUI) | `interface/` | the engine, and the algorithms through one adapter |

The rules exist in exactly one place (`game/rules.py`). The AI modules and the GUI
never re-implement them.

## 2. Objectives

- Implement standard Othello rules once, in an engine with no GUI or AI dependency.
- Implement three AI algorithms with one common interface: Greedy (Easy), Minimax
  (Medium) and Minimax with Alpha-Beta Pruning (Hard).
- Provide a GUI for Human vs AI and Human vs Human that never duplicates rules or AI
  logic and does not freeze while the AI is thinking.
- Test every layer, and verify that Alpha-Beta returns the same decisions as Minimax.

## 3. Features

- Human vs AI (play Black or White) and Human vs Human.
- Three difficulty levels: Easy (Greedy), Medium (Minimax, depth 4), Hard (Minimax with Alpha-Beta Pruning and heuristic evaluation, depth 5).
- Legal-move hints, last-move highlight, optional board coordinates.
- Automatic handling of forced passes, with an on-screen message.
- Recent-moves panel (the last five events: moves and passes).
- Pause / resume, restart, return to the main menu (`Esc` opens the pause dialog).
- Results screen with the final score and winner.
- Settings (legal-move hints, coordinates, sound), How to Play and AI Information screens.
- AI runs in a worker thread, so the window stays responsive.

## 4. Othello rules

As implemented by the engine:

1. The board is 8×8. The four centre squares start as: D4 white, E4 black, D5 black,
   E5 white. **Black moves first.**
2. A move places one disc on an empty square. It is legal only if it traps at least one
   opponent disc in a straight line (horizontal, vertical or diagonal — eight
   directions) between the new disc and another disc of the mover.
3. All trapped discs in every such line flip to the mover's colour.
4. A player with no legal move **passes**; the opponent moves again.
5. The game ends when **neither** player can move (this includes a full board).
6. The player with more discs wins; equal counts are a draw.

## 5. Architecture

```mermaid
flowchart TD
    main["main.py"] --> gui["interface/gui.py<br/>MainWindow, screens, dialogs"]
    gui --> ctl["interface/controller.py<br/>GameController"]
    ctl -->|"play_move, get_state,<br/>get_valid_moves, get_score"| gm["game/game_manager.py<br/>GameManager, GameState"]
    gm --> rules["game/rules.py<br/>pure rule functions"]
    rules --> board["game/board.py<br/>constants, board helpers"]
    ctl -->|"load_agent(difficulty)"| adapter["interface/ai_adapter.py<br/>difficulty to algorithm"]
    ctl -->|"AIWorker(board copy)"| worker["interface/ai_worker.py<br/>QRunnable, Qt signals"]
    worker --> algos["algorithms/*<br/>get_best_move(board, player)"]
    adapter -.->|"imports"| algos
    algos --> rules
```

Responsibilities:

| Component | Responsibility |
|---|---|
| `GameState` | Everything that describes a match at one moment: board, current player, last move, move number, move history, pass history, game-over flag, winner. |
| `game.rules` | Pure functions: legal moves, flips, `make_move` (returns a **new** board), pass rule, score, winner. |
| `GameManager` | Owns one `GameState`. Validates whose turn it is, applies the move through `rules`, records history, advances the turn (applying the pass rule), detects the end. |
| `GameController` (GUI side) | The only GUI code that talks to `GameManager`. Maps colours to Player 1/2 and human/AI, decides who moves next, runs the AI off the GUI thread, discards stale AI results. |
| AI modules | Choose a move from `(board, player)`. They never use a `GameManager`. |
| `ai_adapter` | The single place that maps a difficulty to an algorithm module and reports availability. |
| GUI | Draws the state it is given and turns clicks into controller calls. |

**Design note — who updates `GameState`.** Executing a valid move returns a new board
(`rules.make_move` never modifies its input), and `GameManager.play_move` replaces
`state.board` with it. The *engine's* `GameManager` (not the GUI's `GameController`)
updates `GameState` after every move or pass, and `GameManager.get_state()` always
returns a deep copy. This is intentional: the GUI controller calls
`play_move` and reads the result, so the rules cannot be bypassed.

## 6. Directory structure

The repository root contains this `README.md` and one folder, `Othello-AI-Game/`, which holds the whole project. **All paths in this document (for example `game/rules.py` or `docs/GUI_README.md`) are relative to that inner `Othello-AI-Game/` folder**, the one that contains `main.py`.

```text
<repository-root>/                # The GitHub repository
├── README.md                     # Main documentation entry point
└── Othello-AI-Game/               # The project itself (everything below lives here)
    ├── main.py                       # Application entry point (starts the GUI)
    ├── requirements.txt              # Project dependencies (pytest, PySide6)
    ├── pytest.ini                    # Pytest configuration (pythonpath = ., testpaths = tests)
    ├── .gitignore                    # Git ignore rules
    │
    ├── othello_icon/                 # Application icon assets
    │   └── othello.ico               # Custom Othello application icon
    │
    ├── game/                         # Game engine (Python standard library only)
    │   ├── __init__.py               # Public API re-exports
    │   ├── board.py                  # Board constants, creation, copying, and validation
    │   ├── rules.py                  # Pure Othello game rules and move validation
    │   └── game_manager.py           # GameState and GameManager (turns, passes, move history)
    │
    ├── algorithms/                   # AI opponents, organized into separate modules
    │   ├── greedy/
    │   │   └── greedy.py             # Easy: Greedy algorithm (maximizes immediate flips)
    │   ├── minimax/
    │   │   └── minimax.py            # Medium: Minimax with heuristic evaluation
    │   └── alpha_beta/
    │       └── alpha_beta.py         # Hard: Alpha-Beta pruning (reuses Minimax evaluation)
    │
    ├── interface/                    # PySide6 graphical user interface (GUI)
    │   ├── gui.py                    # MainWindow, navigation bar, and application run()
    │   ├── controller.py             # GameController, GameConfig, and MatchResult
    │   ├── ai_adapter.py             # Maps difficulty levels to AI algorithms
    │   ├── ai_worker.py              # AIWorker (QRunnable) and worker signals
    │   ├── settings.py               # Application settings (toggles and sound effects)
    │   ├── theme.py                  # Application colors and global stylesheet
    │   │
    │   ├── screens/                  # Main application screens
    │   │   ├── main_menu              # Main menu screen
    │   │   ├── game_setup             # Game configuration and setup screen
    │   │   ├── game_screen            # Main gameplay screen
    │   │   ├── results_screen         # Match results screen
    │   │   └── ai_information         # AI algorithms and difficulty information screen
    │   │
    │   ├── dialogs/                  # Dialog windows and user interactions
    │   │   ├── base                   # Base dialog components
    │   │   ├── pause_dialog           # Pause menu dialog
    │   │   ├── settings_dialog        # Settings dialog
    │   │   └── how_to_play            # Game instructions dialog
    │   │
    │   └── components/               # Reusable GUI components
    │       ├── board_widget           # Interactive Othello board widget
    │       ├── common                 # Shared GUI components and utilities
    │       ├── player_card            # Player information card
    │       └── move_history           # Move history display component
    │
    ├── tests/                        # Automated test suite (877 tests)
    │   ├── conftest.py               # Shared pytest configuration (forces Qt offscreen platform)
    │   ├── test_board.py             # Board creation and validation tests
    │   ├── test_rules.py             # Othello rules and legal move tests
    │   ├── test_game_manager.py      # Game state, turns, passes, and history tests
    │   ├── test_engine_reference.py  # Perft tests and independent reference implementation
    │   ├── test_agents.py            # Greedy, Minimax, and Alpha-Beta tests
    │   ├── test_alpha_beta_stress.py # Alpha-Beta stress and correctness tests
    │   └── test_gui.py               # Controller, adapter, window, and dialog tests
    │
    └── docs/                         # Project documentation and technical references
        ├── GUI_README.md             # Detailed GUI documentation (second authoritative README)
        ├── game_engine.md            # Game engine architecture and API reference
        ├── algorithms.md             # AI algorithms, evaluation, and implementation notes
        ├── integration_contracts.md  # Engine, AI, and GUI integration contracts
        └── project_report.md         # Original university project report (see section 17)
```

## 7. Game engine

### Board representation

`game/board.py`: a board is a list of 8 rows of 8 integers, indexed `board[row][col]`.

| Constant | Value | Note |
|---|---|---|
| `EMPTY` | `0` | |
| `BLACK` | `1` | Moves first |
| `WHITE` | `-1` | The opponent of `player` is always `-player` |

A move is a zero-based `(row, col)` tuple. `(0, 0)` is A1 (top-left), `(3, 2)` is C4.
Moves must be tuples of two Python `int`s; lists, floats and NumPy integers are
treated as illegal.

Helpers: `create_board()`, `copy_board(board)`, `validate_board(board)` (never raises),
`require_valid_board(board)` (raises `ValueError`).

### Move validation and execution (`game/rules.py`)

| Function | Purpose |
|---|---|
| `get_flipped_discs(board, move, player)` | Discs the move would flip; `[]` if illegal |
| `is_valid_move(board, move, player)` | `True` if the flip list is non-empty |
| `get_valid_moves(board, player)` | All legal moves, row-major order |
| `has_valid_moves(board, player)` | `True` if any legal move exists |
| `make_move(board, move, player)` | Returns a **new** board; raises `ValueError` if illegal |
| `get_score(board)` | `{BLACK: n, WHITE: m}` counted from the board |
| `get_next_player(board, last_player)` | Opponent if they can move, else `last_player` (the opponent passes), else `None` (game over) |
| `is_game_over(board)` | Neither player can move |
| `get_winner(board)` | Colour with more discs, or `None` if equal |

Capture logic scans the eight directions from the chosen square. A direction counts
only if it contains at least one opponent disc and is closed by a disc of the mover.
Bounds are checked before every access, so negative indexes cannot wrap around.

### State management (`game/game_manager.py`)

`GameManager.play_move(move, player)` runs in a fixed order: (1) reject if the game
is over; (2) reject if it is not `player`'s turn; (3) compute the flips and the new
board (raises for an illegal move); (4) only then update `board`, `last_move`,
`move_number` and `move_history`; (5) advance the turn and detect the end. Steps 1-3
run before any change, so a rejected call leaves the match untouched.

| `GameManager` method | Returns |
|---|---|
| `reset()` | Starts a new match |
| `get_state()` | Deep-copied `GameState` snapshot |
| `get_valid_moves()` | Legal moves for the current player (`[]` after the end) |
| `get_score()` | `{BLACK: n, WHITE: m}` |
| `play_move(move, player)` | New `GameState` snapshot; `ValueError` on any rejection |

There is no `pass` method: passing is automatic.

### Move history and pass history

Moves and passes are stored in **separate** lists, so a pass is never mistaken for a
board move.

```python
# state.move_history entry
{"move_number": 12, "player": 1, "move": (2, 3),
 "flipped_positions": [(3, 3)], "flipped_count": 1}

# state.pass_history entry
{"event": "PASS", "player": -1, "move_number": 12}
# "player" is who passed; "move_number" is the move that caused the pass.
```

No pass is recorded when the game ends (there is no turn left to pass).
After a pass, `current_player` is already the player who moves next. The GUI merges
both lists with `GameController.timeline()`.

### Termination and winner

After every move, `rules.get_next_player` decides who moves next. If it returns
`None`, `game_over` becomes `True` and `winner` is set (`BLACK`, `WHITE`, or `None`
for a draw). While the game runs, `winner` is `None`; use `game_over` to tell a draw
from a running game.

## 8. AI algorithms

All three modules expose `get_best_move(board, player)` and return a legal
`(row, col)`, or `None` only when the player has no legal move. None of them modifies
its input board. Ties are broken by the first move in row-major order, so every
algorithm is deterministic.

| Difficulty | Algorithm | Module | Depth |
|---|---|---|---|
| Easy | Greedy | `algorithms/greedy/greedy.py` | none (immediate move) |
| Medium | Minimax | `algorithms/minimax/minimax.py` | `DEFAULT_DEPTH = 4` |
| Hard | Minimax + Alpha-Beta Pruning + Heuristic Evaluation | `algorithms/alpha_beta/alpha_beta.py` | `DEFAULT_DEPTH = 5` |

Easy chooses by immediate gain. Medium and Hard are adversarial searches that share the
same heuristic evaluation; Hard adds Alpha-Beta pruning to search one level deeper.

The mapping lives in one place: `ALGORITHMS` in `interface/ai_adapter.py`. The adapter
imports each module and checks that it exposes a callable `get_best_move(board,
player)`; otherwise the difficulty is shown as unavailable together with the reason.
A test verifies that each difficulty really calls its own algorithm function.

### Greedy (Easy)

Looks at every legal move and plays the one that flips the most discs right now. It
does not look ahead or consider the opponent's reply. Complexity: `O(b)` per move
(`b` is the number of legal moves).

### Minimax (Medium)

Searches the game tree `depth` moves deep.

- **MAX / MIN** is decided by *who moves*, never by the tree level, because after a
  pass the same colour moves twice. The root player maximises; the opponent is assumed
  to choose the reply that is worst for the root player.
- **Depth** counts real disc placements. A pass never uses up depth.
- **Terminal positions** (nobody can move) are scored by `final_score` *before* the
  depth limit is checked: `±10 000` plus the disc margin for a win or loss, `0` for a
  draw. A real win therefore always beats a "good-looking" position.
- **Leaves** (depth reached) are scored by the heuristic evaluation below.
- Complexity: `O(b^d)` positions per move.

`build_game_tree(board, player, depth)` builds the same tree explicitly (as `GameNode`
objects) for explanation and debugging; it is not used during play.

### Alpha-Beta Pruning (Hard)

Minimax plus pruning. `alpha` is the best value the maximiser is already sure to get,
`beta` the best value the minimiser is already sure to get. When `alpha >= beta` the
remaining moves of that node cannot change the decision and the loop stops.

- It returns the **same decision as Minimax** at the same depth. Tests verify this on
  random positions, late-game positions, positions with passes, and against an
  independent reference search.
- It **imports** the evaluation (`_combine`), terminal scoring (`final_score`), turn
  rule (`_next_turn`) and depth check from the Minimax module instead of copying
  them, so both algorithms evaluate every position identically.
- The root passes the best value found so far as `alpha` and keeps the first best
  move on ties. Inside the tree, moves are tried best-square-first (`_ordered`, using
  the position-weight table). This only makes cut-offs earlier; it never changes a
  node's value, so decisions stay identical to Minimax.
- No transposition table and no iterative deepening.

### Heuristic evaluation

Used at leaf positions, always from the point of view of the root player
(`algorithms/minimax/minimax.py`):

```text
value = positional_score + MOBILITY_WEIGHT * mobility + disc_factor * disc_difference
```

| Term | Definition |
|---|---|
| Positional score | Sum of square weights (`POSITION_WEIGHTS`): own discs count `+`, opponent discs `-`. Corners `+100`; squares diagonal to a corner `-50`; squares next to a corner on an edge `-20`; edges positive. A corner-adjacent square uses weight `2` once the adjacent corner holds a disc of the **same** colour. |
| Mobility | `MOBILITY_WEIGHT` (5) × (own legal moves − opponent legal moves) |
| Discs | Disc difference × `DISC_WEIGHT` (1) × (filled squares / 64), so discs matter little early and more late |

`evaluate(board, player)` is the readable version; the search uses `_combine`, which
computes the identical value while reusing already generated move lists.
`WIN_SCORE = 10 000` is larger than any heuristic value.

The heuristic lives inside `minimax.py`; there is no separate `evaluation/` package.

## 9. GUI overview and integration

The GUI is a PySide6 application: a `MainWindow` with a navigation bar and five
stacked screens (main menu, game setup, game, AI information, results), three modal
dialogs (pause, settings, how to play) and a few reusable widgets.

The GUI never contains rules. It reads the engine's state through
`GameController`, which:

1. calls `GameManager.play_move` for every human or AI move;
2. runs the AI in an `AIWorker` (`QRunnable`) on a **copy** of the board;
3. returns the AI's move to the GUI thread through a Qt signal, tags it with a match
   id, and ignores results that belong to an earlier match (Restart / Main Menu);
4. reports engine rejections and AI failures through the `rejected` and `error`
   signals instead of crashing.

Full GUI documentation: **[Othello-AI-Game/docs/GUI_README.md](Othello-AI-Game/docs/GUI_README.md)**.

## 10. Game execution flow

```mermaid
sequenceDiagram
    participant U as Human
    participant W as MainWindow / GameScreen
    participant C as GameController
    participant M as GameManager
    participant T as AIWorker thread
    participant A as get_best_move

    U->>W: click a square
    W->>C: human_move(row, col)
    C->>M: play_move(move, player)
    M-->>C: new GameState (or ValueError)
    C-->>W: state_changed, move_played
    C->>C: _advance(): whose turn now?
    alt AI to move
        C->>T: start AIWorker(match_id, board copy, player)
        T->>A: choose_move(board, player)
        A-->>T: (row, col)
        T-->>C: finished(match_id, move, player) via Qt signal
        C->>C: ignore if match_id is stale, else wait ai_delay_ms
        C->>M: play_move(move, player)
        M-->>C: new GameState
        C-->>W: state_changed
        C->>C: _advance() again
    else human to move (or game over)
        C-->>W: wait for input / match_finished
    end
```

From `main.py` to the end of a game:

1. `main.py` imports `interface.gui.run` and calls it (prints an install hint and
   returns 1 if PySide6 is missing).
2. `run()` creates the `QApplication`, applies the stylesheet and shows `MainWindow`.
3. The player picks a mode on the setup screen; `GameSetupScreen.config()` builds a
   `GameConfig` and `MainWindow._start_match` calls `GameController.start_match`.
4. `start_match` loads the agent through the adapter, resets the engine and calls
   `_advance()`. If the AI plays Black it starts thinking immediately.
5. Each move goes through `GameManager.play_move`; after every move `_advance()`
   reads `state.current_player` (the same colour can move twice after a pass).
6. When the engine reports `game_over`, the controller emits `match_finished`;
   `MainWindow` shows the results screen after 900 ms.

## 11. Technologies and dependencies

| Item | Notes |
|---|---|
| Python | 3.10 or newer (the code uses `X \| None` annotations). Tested on 3.12.3. |
| PySide6 | GUI (Qt 6). Tested with 6.12.1. `requirements.txt` does not pin a version. |
| pytest | Test runner. |
| pytest-cov | Optional, only for coverage figures. |

The engine and the algorithms use the standard library only (a test checks that the
engine imports nothing from the GUI or the AI).

## 12. Installation and running

Run all commands from the inner `Othello-AI-Game/` folder (the one that contains `main.py`).

```bash
# 0. get the code and enter the project folder
git clone <repository-url>
cd <repository-root>/Othello-AI-Game

# 1. (optional but recommended) create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1

# 2. install dependencies
python -m pip install -r requirements.txt

# 3. start the game
python main.py
```

The first start opens the main menu: choose **Play Game**, then a mode, difficulty
and colour, then **Start Game**.

On a server without a display, the GUI cannot be shown, but all tests run because
`tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen`.

## 13. Testing

```bash
python -m pytest -v        # verbose, one line per test
python -m pytest -q        # compact
python -m pytest tests/test_agents.py -v   # one file
```

The full suite takes about two minutes (most of it is `test_agents.py`, which
searches many positions).

### Results of the final audit

Environment: Python 3.12.3, PySide6 6.12.1, pytest 9.2.0, Linux, Qt `offscreen`.

| Command | Passed | Failed | Skipped | Errors | Warnings | Time |
|---|---|---|---|---|---|---|
| `pytest -v` | 877 | 0 | 0 | 0 | 0 | 129 s |
| `pytest -q` | 877 | 0 | 0 | 0 | 0 | 132 s |

| File | Tests | What it covers |
|---|---|---|
| `test_board.py` | 27 | Board creation, copy, validation |
| `test_rules.py` | 392 | Legal moves, all eight capture directions, multi-disc flips, edges and corners, passes, game over, winner, immutability, invalid input |
| `test_game_manager.py` | 142 | Turns, history, pass history, snapshots, errors, reset |
| `test_engine_reference.py` | 66 | Perft node counts (depth 1-6) and 60 full random games checked move by move against an independent implementation |
| `test_agents.py` | 143 | Greedy; Minimax against an independent reference search and an exact end-game solver; Alpha-Beta equals Minimax and the reference; pass scenarios; terminal scoring; immutability |
| `test_alpha_beta_stress.py` | 58 | Alpha-Beta against an independent Minimax on random positions, passes, invalid input, move ordering |
| `test_gui.py` | 49 | Adapter, controller (both modes, all difficulties, stale results, pause, restart, passes), window navigation, dialogs, results screen, responsiveness |
| **Total** | **877** | |

Statement coverage measured with `pytest-cov` (`game/`, `algorithms/`, `interface/`):
**94 %** overall. Lowest: `interface/settings.py` 50 % (the sound effect needs an
audio device), `interface/components/board_widget.py` 80 % (painting and hover code).

### Practical testing by the team

The team also successfully performed practical testing of the Windows executable and
the GUI on a real display. This is separate from the automated audit above.

### What the audit verified, and how

- **Engine rules**: perft values (`4, 12, 56, 244, 1396, 8200` at depths 1-6, also
  checked up to depth 8: `55 092`, `390 216`) match the published Othello counts;
  1 500 random games (≈ 90 000 moves, 659 passes) matched an independent
  implementation for legal moves, flipped discs, history, scores and winner.
- **Algorithms**: Alpha-Beta chose the same move as Minimax at depth 4 on the six
  mid-game positions used for the timings in section 14, and passes the existing
  equivalence tests (random, late-game and pass positions, plus an independent
  reference search); each difficulty invokes its own function
  (`test_each_difficulty_loads_its_real_algorithm`).
- **GUI**: controller, worker thread and window were exercised headlessly with the
  real engine and real algorithms, including a measurement that the Qt event loop
  stays responsive during a real depth-4 search (see `test_gui.py`).

### Bugs found and fixed in the final audit

| # | Problem | Fix |
|---|---|---|
| 1 | After an illegal click ("That square isn't a legal move") and a Restart, the old message stayed on screen in the new match. | `GameScreen` remembers the match id of a rejection message and clears it for any other match. |
| 2 | When the human had to pass, the "no legal moves" message disappeared as soon as the AI made its extra move, so the player could not see why the AI moved twice. | The message now stays until a human moves (`GameController._play`). |
| 3 | Pressing Restart while the AI was thinking made the new match wait behind the old, uncancellable search (3.7 s instead of 2.0 s in the audit's test). | The pool has two threads and `_invalidate` removes queued workers. |
| 4 | Result text said "1 discs ahead". | Singular/plural handled. |
| 5 | In Human vs Human the player card said "Make a move" while the game was paused. | Paused state takes precedence. |
| 6 | Hard (Alpha-Beta) was slower than necessary. | Best-square-first move ordering inside the tree (decisions unchanged): depth 5 averaged 1.55 s before and 0.56 s after on the audit's positions. |
| 7 | Documentation had stale facts (a reference to a non-existent `docs/minimax_explanation.md`, outdated test counts, a "needs team approval" note, a mention of animation). | Corrected; see section 17. |

Each of bugs 1-4 and the ordering change has a regression test, confirmed to fail on
the original code.

### What the automated audit did not cover

- Real display behaviour: the audit ran the GUI only with Qt's offscreen platform. The
  Windows executable and GUI were tested on a real display by the team (see above).
- Sound output (`QSoundEffect`): no audio device in the audit environment.
- macOS and other Python/PySide6 versions.

## 14. Performance

Measured during the audit on six mid-game positions (12 to 32 random plies, fixed
seeds), one search per position, Python 3.12.3, one machine, single run. Absolute
times depend on your computer; use the ratios.

| Algorithm | Depth | Average | Maximum |
|---|---|---|---|
| Minimax (Medium) | 4 | 2.78 s | 6.06 s |
| Alpha-Beta (Hard) | 4 | 0.13 s | 0.21 s |
| Alpha-Beta (Hard, default) | 5 | 0.56 s | 0.99 s |
| Alpha-Beta | 6 | 2.12 s | 5.15 s |

At the same depth Minimax and Alpha-Beta chose identical moves on these positions.
Hard is not necessarily *stronger* than Medium: the original report's small
experiment (6 games, Hard depth 5 vs Medium depth 4) ended 3 wins, 2 losses, 1 draw,
which is too few games to conclude anything.

## 15. Known limitations

- **No undo, replay, save/load, timers or custom start positions.**
- **Move history in the GUI shows only the last five events.** The engine keeps the
  full history.
- **The AI cannot be cancelled.** After Restart, a search that was already running
  finishes in the background (its result is discarded). Closing the window while a
  long search runs can delay the process exit by the remaining search time.
- **Medium searches several seconds in the middle game** (up to about 6 s in the
  audit's measurements).
- **Heuristic weights are hand-chosen and untuned.** No stability or frontier terms.
- **The main window's minimum size is 1180×760**, which may not fit small laptop
  screens with display scaling (for example 1366×768 at 125 %). Check on the
  demonstration computer.
- **Settings are not saved** between runs; sound is off by default.
- **If an AI search raises an exception or returns an illegal move, the game shows a
  warning and waits;** use Restart or Main Menu to continue. This cannot happen with
  the three bundled algorithms (they are tested to always return legal moves).
- No keyboard control of the board; the Inter font is not bundled (the stylesheet
  falls back to system fonts).
- `GameManager` is not thread-safe; it is only ever called from the GUI thread.
- `requirements.txt` does not pin versions.

## 16. Future improvements

- Cancellable searches (a stop flag checked inside the search) and iterative deepening
  with a time limit.
- Transposition table and better move ordering for a deeper Hard level.
- Tune the evaluation weights by self-play; add stability and frontier terms.
- An exact end-game solver for the last empty squares.
- Undo/redo, game saving, a scrollable full move list.
- Persisting settings.
- Larger, repeated benchmarks with statistics.
- Verification on macOS and automated CI.

## 17. Existing documents in `docs/`

These were reviewed against the code during the audit and kept. They are detailed
references; where they overlap with this README, the code and this README win.

| File | Status |
|---|---|
| `docs/game_engine.md` | Accurate engine API reference (one outdated sentence corrected). |
| `docs/algorithms.md` | Accurate; the reference to a non-existent file and the description of move ordering were corrected. |
| `docs/integration_contracts.md` | Accurate interface contract (a mention of animation corrected). |
| `docs/project_report.md` | Academic project report. Testing results match section 13; its timings and game results are the original measurements, and section 14 above has the later audit timings. |

## 18. Team members and contributions

The project was built by a team of six. The table gives each member's main area; the
full description is in [Othello-AI-Game/docs/project_report.md](Othello-AI-Game/docs/project_report.md),
section "Team Organization and Individual Contributions".

| Team Member | Role | Main Contribution |
|---|---|---|
| Mohammed Hany | Game Engine, Integration & QA | Core game engine and game logic, board and rules implementation, move validation, disc flipping, turn management, pass handling, game termination, integration between the engine, AI, and GUI, testing, debugging, code review, and quality assurance. |
| Mohammed Abdel Hakim | GUI Development | Graphical user interface implementation, screens, visual components, dialogs, and user interaction. |
| Mohammed Waleed | Greedy AI Implementation | Greedy algorithm implementation, Easy difficulty, and validation of the Greedy strategy. |
| Abdulrahman Ahmed | Minimax AI Implementation | Minimax search implementation, Medium difficulty, and validation of Minimax decision-making. |
| Elsaied Salem | Alpha-Beta Pruning Implementation | Alpha-Beta pruning implementation, search optimization through pruning, and contribution to the Hard difficulty. |
| Ibrahim Hany | Heuristic Evaluation & AI Performance | Heuristic evaluation, positional and strategic evaluation, AI decision quality, and performance improvements supporting the advanced difficulty. |

The **Hard** level is a collaborative result: it combines Elsaied Salem's Alpha-Beta
Pruning with Ibrahim Hany's heuristic evaluation, on top of the Minimax search.

Mohammed Hany's role has two parts. He was responsible for the core game engine
(`game/`). In addition, across the whole project he took part in integrating the
engine, the AI algorithms and the GUI, in reviewing, testing and debugging, and in
quality assurance. The GUI, the AI algorithms and the heuristic evaluation are the
responsibility of the members named above.

The heuristic evaluation (square weights, mobility, disc difference) is implemented in
the Minimax module and reused by Alpha-Beta, so both score positions identically.

## 19. Academic context

University Artificial Intelligence course project (Othello with Greedy, Minimax and
Alpha-Beta Pruning).
