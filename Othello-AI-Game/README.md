# Othello AI Game

A university project implementing Othello (Reversi) in Python, with a planned
computer opponent.

> **Status:** the game engine and the Greedy AI (Easy) are complete. Minimax,
> Alpha-Beta, the GUI and final integration have not been implemented, so
> **the game cannot be played yet**.

## Project Overview

The goal is a Human vs AI Othello game with three difficulty levels. The project
keeps game rules, AI, interface and application startup in separate parts, so
each can be developed on its own.

| Part | Status |
|---|---|
| Game engine | ✅ Complete |
| AI algorithms | 🔄 In progress (Greedy done) |
| Graphical interface | ⏳ Planned |
| Integration | ⏳ Planned |

## Game Description

Othello is a two-player strategy game on an 8×8 board. Black and White take
turns placing discs, trapping the opponent's discs to flip them to their own
colour.

The engine currently provides:

- Standard Othello rules on an 8×8 board
- Legal move detection and disc flipping
- Automatic handling of forced passes
- Game-over, winner and draw detection
- Move history and pass history

## Game Rules

1. The game starts with two black and two white discs in the centre.
2. Black moves first.
3. A move must trap at least one opponent disc in a straight line (horizontal,
   vertical or diagonal) between the new disc and another disc of your colour.
4. All trapped discs, in every direction, are flipped.
5. A player with no legal move passes automatically. Passing is not optional.
6. The game ends when the board is full or neither player can move.
7. The player with more discs wins. Equal counts are a draw.

## AI Difficulty Levels

Only Greedy Search is implemented so far.

| Level | Algorithm | Status |
|---|---|---|
| Easy | Greedy Search | ✅ Complete |
| Medium | Minimax | ⏳ Planned |
| Hard | Alpha-Beta Pruning | ⏳ Planned |

### Greedy Search (Easy)

The Greedy AI looks at every legal move and plays the one that flips the most
opponent discs. It does not look ahead, so it is the weakest level.

```python
from algorithms.greedy.greedy import get_best_move

move = get_best_move(board, player)   # (row, col), or None if no legal move
```

- `board` is the 8×8 list and `player` is `BLACK` or `WHITE`.
- Ties go to the first move in row-major order, so results are reproducible.
- It never modifies the board and always returns a legal move, or `None` only
  when the player has no legal move. Passes are handled by the engine.
- The name `get_best_move` is still waiting for team approval.

Details: [docs/algorithms.md](docs/algorithms.md).

## Project Structure

### Current

```text
Othello-AI-Game/
├── .gitignore
├── README.md
├── requirements.txt
├── main.py              # Entry point (prints project status for now)
├── pytest.ini
├── docs/
│   ├── game_engine.md   # Engine API and integration guide
│   └── algorithms.md    # Algorithm documentation (Greedy so far)
├── algorithms/
│   ├── __init__.py
│   └── greedy/
│       ├── __init__.py
│       └── greedy.py    # Greedy Search (Easy)
├── game/
│   ├── __init__.py
│   ├── board.py         # Board constants, creation, validation
│   ├── rules.py         # Othello rules
│   └── game_manager.py  # Turns, passes, history, result
└── tests/
    ├── test_board.py
    ├── test_rules.py
    ├── test_game_manager.py
    └── test_agents.py   # AI tests (Greedy so far)
```

### Planned (not created yet)

| Path | Purpose |
|---|---|
| `algorithms/minimax/`, `algorithms/alpha_beta/` | Medium and Hard AI |
| `interface/` | Graphical interface |
| `evaluation/` | Heuristics, metrics and algorithm comparison |
| `docs/project_report.md` | Project report |

The GUI talks to the game through `GameManager`. AI algorithms use the engine's
rule functions. Neither reimplements the rules. See the
[integration guide](docs/game_engine.md).

## Technologies Used

- Python 3.10 or newer
- Python standard library (game engine)
- pytest (testing)

The GUI library will be listed here once it is chosen.

## Installation

Download or clone the project, then open a terminal in `Othello-AI-Game/`.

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

For now this only prints the project status. It does not start a game.

## How to Run Tests

```bash
python -m pytest
```

Add `-v` to see each test.

## Development Roadmap

- [x] Game engine: board, rules, game manager
- [x] Engine tests and integration guide
- [x] Greedy Search (Easy)
- [ ] Minimax (Medium)
- [ ] Alpha-Beta Pruning (Hard)
- [ ] Evaluation and algorithm comparison
- [ ] Graphical interface
- [ ] Integration in `main.py`
- [ ] Final testing and project report

## Team Contributions

The team has six members. Fill in names as responsibilities are confirmed.

| Area | Member | What to update when done |
|---|---|---|
| Game engine | _TBD_ | Engine sections, `docs/game_engine.md` |
| AI algorithms | Greedy: <your name>; Minimax and Alpha-Beta: _TBD_ | Difficulty levels, results, `requirements.txt` if needed |
| Graphical interface | _TBD_ | Technologies, run instructions, `requirements.txt` |
| Evaluation | _TBD_ | Comparison results |
| Integration | Mohammed | `main.py`, How to Run, overall status |

**Maintenance rules**

- Update the parts of this README that belong to your area.
- Add a package to `requirements.txt` only when project code imports it.
- `main.py` is edited only by the integration owner, during integration.
