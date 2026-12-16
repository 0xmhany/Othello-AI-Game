"""Alpha-Beta Pruning AI (Hard level).

Alpha-Beta is Minimax plus pruning. It returns the SAME value for a position
as plain Minimax searched to the same depth, but it skips branches that cannot
change the decision, so it can search deeper in the same time.

* alpha: the best value MAX (the root player) is already sure to get.
* beta:  the best value MIN (the opponent) is already sure to get.
* When ``alpha >= beta`` the rest of the moves at this node cannot matter: the
  player one level up would never allow this position, so the loop stops.

What is shared with ``algorithms/minimax/minimax.py`` (not copied):
the evaluation function (``_combine``), the terminal score (``final_score``),
the turn / pass rule (``_next_turn``) and the depth check. Because of this,
Minimax and Alpha-Beta evaluate every position identically.

Rules that match Minimax exactly:
* MAX / MIN is decided by WHO moves, never by the level, because after a pass
  the same colour moves again (see ``_next_turn``).
* ``depth`` counts real disc placements; a pass never uses up depth.
* A finished game is scored by ``final_score`` before the depth limit is looked
  at.
* The board passed in is never modified (``make_move`` returns a new board).
* The ROOT moves are tried in row-major order and ties keep the first move, so
  with the same depth Alpha-Beta plays the same move as Minimax. Inside the
  tree, moves are tried best-square-first (``_ordered``): this only makes
  cut-offs happen earlier and never changes a node's value.
"""

from algorithms.minimax.minimax import (
    POSITION_WEIGHTS,
    _check_depth,
    _combine,
    _next_turn,
    final_score,
)
import time

from game.rules import _make_move as make_move, _valid_moves, get_valid_moves

# Hard searches one move deeper than Medium (Minimax, depth 4) and is still
# faster: measured on mid-game positions (see README.md, "Performance"),
# Alpha-Beta at depth 6 is about 5x quicker than Minimax at depth 5.
DEFAULT_DEPTH = 6


def _child_value(child, mover, root_player, depth_left, alpha, beta):
    """Value of ``child`` after ``mover`` moved, searching ``depth_left`` more."""
    next_player, next_moves = _next_turn(child, mover)
    if next_player is None:  # nobody can move: game over
        return final_score(child, root_player)
    if depth_left <= 1:  # horizon reached: reuse the move list for mobility
        other_moves = _valid_moves(child, -next_player)
        if next_player == root_player:
            mobility = len(next_moves) - len(other_moves)
        else:
            mobility = len(other_moves) - len(next_moves)
        return _combine(child, root_player, mobility)
    return _search(child, next_player, next_moves, root_player,
                   depth_left - 1, alpha, beta)


def _ordered(moves):
    """Moves sorted by square value, best first (stable: ties keep row-major).

    Trying strong moves (corners, edges) first makes cut-offs happen earlier.
    Ordering never changes a node's value, only how much of the tree is read.
    """
    return sorted(moves, key=lambda m: -POSITION_WEIGHTS[m[0]][m[1]])


def _search(board, to_move, moves, root_player, depth, alpha, beta):
    """Value (for ``root_player``) of ``board`` with ``to_move`` about to play.

    ``moves`` are the legal moves of ``to_move`` (never empty here).
    """
    moves = _ordered(moves)
    if to_move == root_player:  # MAX node: raise alpha
        best = float("-inf")
        for move in moves:
            child = make_move(board, move, to_move)
            value = _child_value(child, to_move, root_player, depth, alpha, beta)
            best = max(best, value)
            alpha = max(alpha, best)
            if alpha >= beta:  # MIN above already has a better option: prune
                break
        return best

    best = float("inf")  # MIN node: lower beta
    for move in moves:
        child = make_move(board, move, to_move)
        value = _child_value(child, to_move, root_player, depth, alpha, beta)
        best = min(best, value)
        beta = min(beta, best)
        if alpha >= beta:  # MAX above already has a better option: prune
            break
    return best


def get_best_move(board, player, depth=DEFAULT_DEPTH):
    """Return the best legal ``(row, col)`` for ``player`` using Alpha-Beta.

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
        # alpha = best value found so far: later moves only matter if better.
        value = _child_value(child, player, player, depth, best_value, float("inf"))
        if value > best_value:  # strict ">" keeps the first best move
            best_move, best_value = move, value
    return best_move


# ---------------------------------------------------------------------------
# Time-limited search (what the Hard level actually runs)
# ---------------------------------------------------------------------------
# Iterative deepening: search 1 move ahead, then 2, then 3 ... and keep the
# answer of the last depth that finished before the time limit. The first
# MIN_DEPTH levels always finish (so Hard is never weaker than Medium), and
# every level re-uses the previous best move as its first candidate, which
# makes the cut-offs happen earlier. ``get_best_move`` above stays the exact
# fixed-depth reference.

TIME_LIMIT = 0.4  # seconds Hard may think (MIN_DEPTH always finishes)
MIN_DEPTH = 4
MAX_DEPTH = 10


class _OutOfTime(Exception):
    pass


def _timed_child(child, mover, root_player, depth_left, alpha, beta, clock):
    next_player, next_moves = _next_turn(child, mover)
    if next_player is None:
        return final_score(child, root_player)
    if depth_left <= 1:
        other_moves = _valid_moves(child, -next_player)
        if next_player == root_player:
            mobility = len(next_moves) - len(other_moves)
        else:
            mobility = len(other_moves) - len(next_moves)
        return _combine(child, root_player, mobility)
    return _timed_search(child, next_player, next_moves, root_player,
                         depth_left - 1, alpha, beta, clock)


def _timed_search(board, to_move, moves, root_player, depth, alpha, beta,
                  clock):
    clock[0] += 1
    if not clock[0] & 63 and time.perf_counter() > clock[1]:
        raise _OutOfTime
    moves = _ordered(moves)
    if to_move == root_player:
        best = float("-inf")
        for move in moves:
            child = make_move(board, move, to_move)
            value = _timed_child(child, to_move, root_player, depth,
                                 alpha, beta, clock)
            best = max(best, value)
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        return best
    best = float("inf")
    for move in moves:
        child = make_move(board, move, to_move)
        value = _timed_child(child, to_move, root_player, depth,
                             alpha, beta, clock)
        best = min(best, value)
        beta = min(beta, best)
        if alpha >= beta:
            break
    return best


def get_best_move_timed(board, player, time_limit=TIME_LIMIT,
                        min_depth=MIN_DEPTH, max_depth=MAX_DEPTH):
    """Best legal move for ``player``, searching as deep as the time allows.

    Same rules as ``get_best_move``: ``None`` only if there is no legal move,
    the board is never modified, ties keep the first move tried.
    """
    _check_depth(min_depth)
    _check_depth(max_depth)
    moves = get_valid_moves(board, player)  # validates board and player
    if not moves:
        return None
    if len(moves) == 1:
        return moves[0]

    empties = sum(row.count(0) for row in board)
    start = time.perf_counter()
    best_move = moves[0]
    order = list(moves)
    for depth in range(1, max_depth + 1):
        # Up to min_depth there is no deadline: that depth always finishes.
        deadline = float("inf") if depth <= min_depth else start + time_limit
        clock = [0, deadline]
        try:
            move, value = None, float("-inf")
            for candidate in order:
                child = make_move(board, candidate, player)
                v = _timed_child(child, player, player, depth, value,
                                 float("inf"), clock)
                if v > value:
                    move, value = candidate, v
        except _OutOfTime:
            break
        best_move = move
        order = [move] + [m for m in order if m != move]
        if depth >= empties or time.perf_counter() - start > time_limit:
            break  # solved to the end, or no time for one more level
    return best_move
