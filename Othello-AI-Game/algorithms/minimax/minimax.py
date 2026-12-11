"""Minimax AI (Medium level).

How it works, in short
----------------------
1. Game tree: every position is a node, every legal move is an edge to a child
   position. The tree is built ``depth`` moves deep (``build_game_tree`` builds
   it explicitly; ``get_best_move`` walks the same tree without storing it, to
   save memory).
2. Maximizing / Minimizing: on the AI's turn it picks the child with the
   HIGHEST value (MAX). On the opponent's turn it assumes the opponent picks the
   child with the LOWEST value for the AI (MIN).
3. Leaves: when the depth is reached, the position is scored by ``evaluate``.
   When the game is over, it is scored by ``final_score`` (win / loss / draw).
4. No legal move: if the player to move has no move, the engine's pass rule
   (``get_next_player``) says who moves next, so MAX / MIN is decided from WHO
   moves, never from the level of the tree.

There is no pruning: every branch is visited (Alpha-Beta, the Hard level, adds
pruning on top of this).

Speed: ``get_best_move`` generates the legal moves of each position once and
reuses them for the next level and for the mobility term of the leaf
evaluation. The decisions are identical to the version that asks the engine
again (see ``_next_turn``).
"""

from dataclasses import dataclass, field

from game.board import BLACK, BOARD_SIZE, EMPTY, WHITE
from game.rules import (
    get_next_player,
    get_score,
    get_valid_moves,
    make_move,
)

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

DEFAULT_DEPTH = 4  # about 1 second per move on average (measure on your PC)

# Value of every square. Corners can never be flipped (very good); the squares
# next to a corner give the corner to the opponent (bad); edges are good.
# The table is symmetric, so it is the same for both colours.
POSITION_WEIGHTS = (
    (100, -20, 10, 5, 5, 10, -20, 100),
    (-20, -50, -2, -2, -2, -2, -50, -20),
    (10, -2, 1, 1, 1, 1, -2, 10),
    (5, -2, 1, 0, 0, 1, -2, 5),
    (5, -2, 1, 0, 0, 1, -2, 5),
    (10, -2, 1, 1, 1, 1, -2, 10),
    (-20, -50, -2, -2, -2, -2, -50, -20),
    (100, -20, 10, 5, 5, 10, -20, 100),
)

# The three squares next to each corner. Their negative weight above only makes
# sense while the corner is still free: a disc there can give the corner away.
CORNER_NEIGHBOURS = {
    (0, 0): ((0, 1), (1, 0), (1, 1)),
    (0, 7): ((0, 6), (1, 7), (1, 6)),
    (7, 0): ((6, 0), (7, 1), (6, 1)),
    (7, 7): ((7, 6), (6, 7), (6, 6)),
}
# Weight of such a square once its corner belongs to the SAME player as the
# disc on it. 0 would only switch the penalty off.
TAKEN_CORNER_NEIGHBOUR_WEIGHT = 2

_NEIGHBOUR_CORNER = {
    square: corner
    for corner, squares in CORNER_NEIGHBOURS.items()
    for square in squares
}

MOBILITY_WEIGHT = 5
DISC_WEIGHT = 1
# Score of a finished game. Bigger than any heuristic value, so a real win is
# always preferred to a "good looking" position.
WIN_SCORE = 10_000


# ---------------------------------------------------------------------------
# Evaluation function (always from the point of view of ``player``)
# ---------------------------------------------------------------------------

def positional_score(board, player):
    """Sum of square values: own discs count +, opponent discs count -.

    A corner-neighbour square uses ``TAKEN_CORNER_NEIGHBOUR_WEIGHT`` instead of
    its table value when the corner next to it holds a disc of the same colour.
    The rule only looks at colours, so BLACK and WHITE are treated the same.
    """
    total = 0
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            cell = board[row][col]
            if cell == EMPTY:
                continue
            weight = POSITION_WEIGHTS[row][col]
            corner = _NEIGHBOUR_CORNER.get((row, col))
            if corner is not None and board[corner[0]][corner[1]] == cell:
                weight = TAKEN_CORNER_NEIGHBOUR_WEIGHT
            total += weight * (1 if cell == player else -1)
    return total


def mobility_score(board, player):
    """Legal moves of ``player`` minus legal moves of the opponent."""
    return len(get_valid_moves(board, player)) - len(
        get_valid_moves(board, -player)
    )


def final_score(board, player):
    """Score of a FINISHED game: win +WIN_SCORE, loss -WIN_SCORE, draw 0.

    The disc margin is added so a bigger win is better than a narrow one.
    """
    score = get_score(board)
    margin = score[player] - score[-player]
    if margin > 0:
        return WIN_SCORE + margin
    if margin < 0:
        return -WIN_SCORE + margin
    return 0


def _combine(board, player, mobility):
    """Position + mobility + disc parts, given the mobility difference."""
    score = get_score(board)
    discs = score[player] - score[-player]
    filled = score[BLACK] + score[WHITE]
    disc_factor = DISC_WEIGHT * filled / (BOARD_SIZE * BOARD_SIZE)
    return (
        positional_score(board, player)
        + MOBILITY_WEIGHT * mobility
        + disc_factor * discs
    )


def evaluate(board, player):
    """Heuristic value of an UNFINISHED position for ``player``.

    Positive = good for ``player``. It adds three parts:
    * position: square values (corners great, next-to-corner bad until the
      corner is taken);
    * mobility: more legal moves than the opponent is an advantage;
    * discs: disc difference, weighted by how full the board is, so discs
      matter little at the start and a lot at the end.
    """
    return _combine(board, player, mobility_score(board, player))


# ---------------------------------------------------------------------------
# Minimax search
# ---------------------------------------------------------------------------

def _check_depth(depth):
    if type(depth) is not int or depth < 1:
        raise ValueError(f"depth must be an int >= 1: {depth!r}")


def _next_turn(board, mover):
    """``(next_player, its_legal_moves)`` after ``mover`` has just moved.

    Same rule as ``get_next_player`` (the opponent if it can move, else
    ``mover`` again, else the game is over -> ``(None, [])``), but it keeps the
    move list so the caller does not have to generate it a second time.
    """
    opponent = -mover
    moves = get_valid_moves(board, opponent)
    if moves:
        return opponent, moves
    moves = get_valid_moves(board, mover)
    if moves:
        return mover, moves
    return None, []


def _child_value(child, mover, root_player, depth_left):
    """Value of ``child`` after ``mover`` moved, searching ``depth_left`` more.

    ``depth_left`` counts real moves: a pass never uses up depth.
    """
    next_player, next_moves = _next_turn(child, mover)
    if next_player is None:  # nobody can move: game over
        return final_score(child, root_player)
    if depth_left <= 1:  # horizon reached: reuse the move list for mobility
        other_moves = get_valid_moves(child, -next_player)
        if next_player == root_player:
            mobility = len(next_moves) - len(other_moves)
        else:
            mobility = len(other_moves) - len(next_moves)
        return _combine(child, root_player, mobility)
    return _search(child, next_player, next_moves, root_player, depth_left - 1)


def _search(board, to_move, moves, root_player, depth):
    """Value (for ``root_player``) of ``board`` with ``to_move`` about to play.

    ``moves`` are the legal moves of ``to_move`` (never empty here).
    """
    maximizing = to_move == root_player
    best = float("-inf") if maximizing else float("inf")

    for move in moves:
        child = make_move(board, move, to_move)
        value = _child_value(child, to_move, root_player, depth)
        best = max(best, value) if maximizing else min(best, value)
    return best


def get_best_move(board, player, depth=DEFAULT_DEPTH):
    """Return the best legal ``(row, col)`` for ``player`` using Minimax.

    * Returns ``None`` only when ``player`` has no legal move (the engine
      handles the pass).
    * Never modifies ``board``.
    * Ties go to the first move in row-major order (deterministic).
    * Raises ``ValueError`` for an invalid board, player or depth.
    """
    _check_depth(depth)
    moves = get_valid_moves(board, player)  # validates board and player
    if not moves:
        return None

    best_move, best_value = None, float("-inf")
    for move in moves:
        child = make_move(board, move, player)
        value = _child_value(child, player, player, depth)
        if value > best_value:  # strict ">" keeps the first best move
            best_move, best_value = move, value
    return best_move


# ---------------------------------------------------------------------------
# Explicit game tree (for explanation, debugging and the project report)
# ---------------------------------------------------------------------------

def _leaf_value(child, mover, root_player, depth_left):
    """Value of ``child`` if it is a leaf, else ``None`` (keep searching).

    Returns ``(next_player, value)``; ``value`` is ``None`` if not a leaf.
    Used by the explicit tree; ``get_best_move`` uses ``_child_value``.
    """
    next_player = get_next_player(child, mover)
    if next_player is None:  # nobody can move: game over
        return next_player, final_score(child, root_player)
    if depth_left <= 1:  # horizon reached
        return next_player, evaluate(child, root_player)
    return next_player, None


@dataclass
class GameNode:
    """One position of the game tree.

    Attributes:
        board: the position.
        to_move: colour about to move, or ``None`` if the game is over.
        move: the move that led here from the parent (``None`` for the root).
        value: Minimax value for the root player (filled by the builder).
        children: child nodes, one per legal move, in row-major order.
    """

    board: list
    to_move: int | None
    move: tuple | None = None
    value: float | None = None
    children: list = field(default_factory=list)


def build_game_tree(board, player, depth=2):
    """Build the game tree explicitly and fill in the Minimax values.

    ``player`` is the root player (the one the values are computed for).
    The value of every node follows the same rules as ``get_best_move``, so
    ``max(root.children, key=value).move`` is the move Minimax would play.
    Use a small depth (1 to 3): the tree grows about 8 times per level.
    """
    _check_depth(depth)
    get_valid_moves(board, player)  # validates board and player
    root = GameNode(board=board, to_move=player)
    _expand(root, player, depth)
    return root


def _expand(node, root_player, depth):
    moves = get_valid_moves(node.board, node.to_move)
    for move in moves:
        child_board = make_move(node.board, move, node.to_move)
        next_player, value = _leaf_value(
            child_board, node.to_move, root_player, depth
        )
        child = GameNode(board=child_board, to_move=next_player, move=move,
                         value=value)
        if value is None:
            _expand(child, root_player, depth - 1)
        node.children.append(child)

    if not node.children:  # root with no move
        node.value = None
        return
    values = [child.value for child in node.children]
    node.value = max(values) if node.to_move == root_player else min(values)
