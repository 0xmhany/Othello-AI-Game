from game import BOARD_SIZE, EMPTY

# Positional weights (8x8): corners are high, squares next to corners are negative
POSITION_WEIGHTS = [
    [100, -20,  10,   5,   5,  10, -20, 100],
    [-20, -50,  -2,  -2,  -2,  -2, -50, -20],
    [ 10,  -2,   5,   1,   1,   5,  -2,  10],
    [  5,  -2,   1,   0,   0,   1,  -2,   5],
    [  5,  -2,   1,   0,   0,   1,  -2,   5],
    [ 10,  -2,   5,   1,   1,   5,  -2,  10],
    [-20, -50,  -2,  -2,  -2,  -2, -50, -20],
    [100, -20,  10,   5,   5,  10, -20, 100],
]


def positional_score(board, player):
    """Sum of the player's square weights minus the opponent's."""
    total = 0
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if board[r][c] == player:
                total += POSITION_WEIGHTS[r][c]
            elif board[r][c] == -player:
                total -= POSITION_WEIGHTS[r][c]
    return total


def disc_difference(board, player):
    """Player's disc count minus the opponent's."""
    mine = sum(row.count(player) for row in board)
    theirs = sum(row.count(-player) for row in board)
    return mine - theirs


def evaluate(board, player):
    """Board value from player's point of view (higher = better for player).
    Does not handle game over: the search must check is_game_over first."""
    empties = sum(row.count(EMPTY) for row in board)
    # Disc difference matters little early and more as the board fills up
    disc_weight = (64 - empties) / 64
    return positional_score(board, player) + 10 * disc_weight * disc_difference(board, player)