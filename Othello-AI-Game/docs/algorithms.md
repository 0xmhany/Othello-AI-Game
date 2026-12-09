## Greedy AI (Easy level)


The Greedy AI is the Easy opponent. It looks at every legal move and
plays the one that flips the most opponent discs. It does not look ahead.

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
