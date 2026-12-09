from game.rules import get_valid_moves, get_flipped_discs


def get_best_move(board, player):
   
    moves = get_valid_moves(board, player)
    if not moves:
        return None
    return max(moves, key=lambda m: len(get_flipped_discs(board, m, player)))