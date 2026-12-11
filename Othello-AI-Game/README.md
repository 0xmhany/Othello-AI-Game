# Othello AI Game

A university Artificial Intelligence project: a desktop Othello (Reversi) game in
Python where you play against a computer opponent at three difficulty levels, or
against another person on the same board.

> **Status:** complete and playable. Game engine, three AI algorithms (Greedy,
> Minimax, Alpha-Beta Pruning), the PySide6 GUI and the integration between them
> are implemented and tested (see [Known limitations](#known-limitations)).

## Main Features

- Standard Othello rules on an 8×8 board with automatic passes and game-over detection
- **Human vs AI** (choose difficulty and your colour) and **Human vs Human**
- Three AI levels backed by real algorithms (no fake or random moves)
- AI thinks in a worker thread, so the window never freezes
- Legal-move hints, board coordinates, sound toggle, pause / restart, move history
- Match results screen and an AI information screen

## AI Difficulty Levels

| Level | Algorithm | Search depth | Module |
|---|---|---|---|
| Easy | Greedy Search | none (best immediate move) | `algorithms/greedy/greedy.py` |
| Medium | Minimax | 4 plies (`DEFAULT_DEPTH`) | `algorithms/minimax/minimax.py` |
| Hard | Alpha-Beta Pruning | 5 plies (`DEFAULT_DEPTH`) | `algorithms/alpha_beta/alpha_beta.py` |

All three expose the same function, used by the GUI adapter:

```python
from algorithms.alpha_beta.alpha_beta import get_best_move

move = get_best_move(board, player)   # (row, col), or None if player has no legal move
move = get_best_move(board, player, depth=3)  # Minimax and Alpha-Beta accept a depth
```

- **Greedy** plays the legal move that flips the most discs. It never looks ahead.
- **Minimax** searches `depth` moves ahead, assuming the opponent always replies
  with the move that is worst for the AI. Positions are scored by an evaluation
  function (square values, mobility, disc difference).
- **Alpha-Beta Pruning** is Minimax plus pruning: it returns the same decision as
  Minimax at the same depth but skips branches that cannot change it, so it can
  search deeper in similar time. It reuses Minimax's evaluation function.

Every algorithm never modifies the board it receives and breaks ties by the first
move in row-major order, so results are reproducible. Details and measurements:
[docs/algorithms.md](docs/algorithms.md) and [docs/project_report.md](docs/project_report.md).

## Game Rules

1. The game starts with two black and two white discs in the centre.
2. Black moves first.
3. A move must trap at least one opponent disc in a straight line (horizontal,
   vertical or diagonal) between the new disc and another disc of your colour.
4. All trapped discs, in every direction, are flipped.
5. A player with no legal move passes automatically. Passing is not optional.
6. The game ends when the board is full or neither player can move.
7. The player with more discs wins. Equal counts are a draw.

## Project Structure

```text
Othello-AI-Game/
├── main.py                  # Starts the GUI
├── requirements.txt
├── pytest.ini
├── .gitignore
├── README.md
├── game/                    # Game engine (standard library only)
│   ├── board.py             #   board constants, creation, validation
│   ├── rules.py             #   legal moves, flipping, passes, winner
│   └── game_manager.py      #   turns, history, result
├── algorithms/
│   ├── greedy/greedy.py             # Easy
│   ├── minimax/minimax.py           # Medium + evaluation function
│   └── alpha_beta/alpha_beta.py     # Hard
├── interface/               # PySide6 GUI
│   ├── gui.py               #   main window, navigation, run()
│   ├── controller.py        #   only GUI code that talks to GameManager
│   ├── ai_adapter.py        #   difficulty -> algorithm module
│   ├── ai_worker.py         #   runs the AI in a worker thread
│   ├── settings.py, theme.py
│   ├── components/          #   board widget, player card, move history, common widgets
│   ├── screens/             #   main menu, setup, game, results, AI information
│   └── dialogs/             #   how to play, settings, pause
├── tests/                   # test_board, test_rules, test_game_manager,
│                            # test_agents, test_gui, conftest
└── docs/                    # game_engine, algorithms, integration_contracts,
                             # project_report, minimax_explanation (Arabic)
```

Dependency direction: GUI → controller → engine ← algorithms. The GUI never imports
an algorithm directly; `interface/ai_adapter.py` is the only place that does.

## Technologies Used

- Python 3.10 or newer
- PySide6 (graphical interface)
- pytest (testing)
- Python standard library (engine and algorithms)

## Installation

Open a terminal in the project folder (the one containing `main.py`).

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## How to Run

```bash
python main.py
```

Choose **Play Game**, then the mode (Human vs AI or Human vs Human), the
difficulty and your colour, and press **Start Game**. Press `Esc` during a match to
pause. If the GUI cannot start, `main.py` prints the reason.

## How to Run Tests

```bash
python -m pytest
```

The full suite takes two to three minutes because the Minimax and Alpha-Beta tests
search real positions. Run `python -m pytest tests/test_gui.py` for the GUI tests
only (they run without a display). Add `-v` to see each test.

## Documentation

| File | Content |
|---|---|
| [docs/game_engine.md](docs/game_engine.md) | Engine API, board representation, passes, history |
| [docs/algorithms.md](docs/algorithms.md) | Greedy, Minimax, Alpha-Beta, evaluation, depths, complexity |
| [docs/integration_contracts.md](docs/integration_contracts.md) | GUI / controller / adapter / worker / engine / algorithms interfaces, how to add an algorithm |
| [docs/project_report.md](docs/project_report.md) | Project report, test results, benchmarks, limitations |
| [docs/minimax_explanation.md](docs/minimax_explanation.md) | Minimax and the evaluation function explained (Arabic) |

## Known Limitations

- Minimax and Alpha-Beta are plain depth-limited searches in Python; at depth 4/5 a
  move can take a few seconds in the middle of a game (see the report for measurements).
- The evaluation function is a hand-tuned heuristic; the weights were not tuned by
  self-play. Deeper search does not guarantee a win over a shallower one.
- No undo, saved games or custom start positions (the engine does not provide them).
- The GUI was tested headless (no display) with automated tests; it has not been
  checked on every operating system or Python version. It was developed with Python
  3.12 and PySide6 6.12.
- The Inter font is not bundled; the GUI falls back to a system font.

## Team Contributions

The team has six members. Fill in names as responsibilities are confirmed.

| Area | Member |
|---|---|
| Game engine | _TBD_ |
| AI algorithms (Greedy, Minimax, Alpha-Beta) | _TBD_ |
| Graphical interface | _TBD_ |
| Integration | Mohammed |
