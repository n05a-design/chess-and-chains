"""Conservative proof for dead positions behind a closed pawn barrier."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from .model import Color, GameState, PieceType, Square


_KING_NEIGHBORS = tuple(
    tuple(rank * 8 + file
          for rank in range(max(0, square // 8 - 1), min(8, square // 8 + 2))
          for file in range(max(0, square % 8 - 1), min(8, square % 8 + 2))
          if rank * 8 + file != square)
    for square in range(64)
)
_DIAGONAL_NEIGHBORS = tuple(
    tuple(target for target in neighbors if abs(target - square) in (7, 9))
    for square, neighbors in enumerate(_KING_NEIGHBORS)
)


def _reachable_area(
    starts: set[Square], neighbors: tuple[tuple[Square, ...], ...],
    blocked: set[Square], threats: set[Square],
) -> set[Square] | None:
    """Explore a static board until reaching a possible capture or check."""
    if starts & threats:
        return None
    visited = starts.copy()
    frontier = list(starts)
    while frontier:
        square = frontier.pop()
        for target in neighbors[square]:
            if target in visited or target in blocked:
                continue
            if target in threats:
                return None
            visited.add(target)
            frontier.append(target)
    return visited


def closed_pawn_barrier(state: GameState) -> bool:
    """Prove that neither side can give check with only kings, pawns and bishops."""
    if state.en_passant is not None:
        return False
    pawns: dict[Color, set[Square]] = {Color.WHITE: set(), Color.BLACK: set()}
    bishops: dict[Color, set[Square]] = {Color.WHITE: set(), Color.BLACK: set()}
    for square, piece in enumerate(state.board):
        if piece is None or piece.kind is PieceType.KING:
            continue
        if piece.kind is PieceType.PAWN:
            pawns[piece.color].add(square)
        elif piece.kind is PieceType.BISHOP:
            bishops[piece.color].add(square)
        else:
            return False
    if not pawns[Color.WHITE] or not pawns[Color.BLACK]:
        return False

    attacks: dict[Color, set[Square]] = {Color.WHITE: set(), Color.BLACK: set()}
    for color, step in ((Color.WHITE, 8), (Color.BLACK, -8)):
        enemies = pawns[color.opposite]
        for square in pawns[color]:
            front = square + step
            if front not in enemies:
                return False
            if square % 8 > 0:
                attacks[color].add(front - 1)
            if square % 8 < 7:
                attacks[color].add(front + 1)
        if attacks[color] & enemies:
            return False

    # Ignore the other king and all bishops. With the pawn wall intact,
    # this can only enlarge the set of legal king destinations.
    king_areas: dict[Color, set[Square]] = {}
    for color in (Color.WHITE, Color.BLACK):
        enemy = color.opposite
        king = state.king_square(color)
        if king in attacks[enemy]:
            return False
        area = _reachable_area({king}, _KING_NEIGHBORS, pawns[color] | attacks[enemy], pawns[enemy])
        if area is None:
            return False
        king_areas[color] = area
    white, black = king_areas[Color.WHITE], king_areas[Color.BLACK]
    if white & black or any(target in black for square in white for target in _KING_NEIGHBORS[square]):
        return False

    # A bishop ray is a chain of diagonal steps. Ignore movable blockers,
    # including bishops that could later be captured, and stop at own pawns.
    # If a ray can reach any enemy pawn or a possible enemy king square,
    # there is no proof that the wall stays closed or that check is impossible.
    for color in (Color.WHITE, Color.BLACK):
        if not bishops[color]:
            continue
        enemy = color.opposite
        threats = pawns[enemy] | king_areas[enemy]
        if _reachable_area(bishops[color], _DIAGONAL_NEIGHBORS, pawns[color], threats) is None:
            return False
    return True
