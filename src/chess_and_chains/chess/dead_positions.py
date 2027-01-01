"""Conservative proofs that no legal continuation can end in checkmate.

Both proofs only ever answer "dead" or "not proven". They ignore the move
counters and the repetition history, so a proof holds for every continuation.
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from collections.abc import Iterator

from .model import CastlingRights, Color, GameState, PieceType, Square
from .rules import RulesPort


_MAX_BRANCHES = 16  # more legal moves than this is free play, not a forced line
# Square sets are 64-bit masks: bit n stands for square n (a1 = 0, h8 = 63).
_LAST_RANKS = 0xFF000000000000FF
_KNIGHT_STEPS = ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1))
_DIAGONALS = ((1, 1), (-1, 1), (1, -1), (-1, -1))
_ORTHOGONALS = ((1, 0), (-1, 0), (0, 1), (0, -1))
_SLIDES = {
    PieceType.BISHOP: _DIAGONALS,
    PieceType.ROOK: _ORTHOGONALS,
    PieceType.QUEEN: _DIAGONALS + _ORTHOGONALS,
}


def _steps(directions: tuple[tuple[int, int], ...]) -> tuple[int, ...]:
    """Squares one step away, as a mask per origin square."""
    return tuple(
        sum(1 << (rank + dr) * 8 + file + df for df, dr in directions
            if 0 <= file + df < 8 and 0 <= rank + dr < 8)
        for rank in range(8) for file in range(8)
    )


_KING_MASKS = _steps(_DIAGONALS + _ORTHOGONALS)
_KNIGHT_MASKS = _steps(_KNIGHT_STEPS)
_SLIDE_STEPS = {kind: _steps(directions) for kind, directions in _SLIDES.items()}
_PAWN_PUSHES = {Color.WHITE: _steps(((0, 1),)), Color.BLACK: _steps(((0, -1),))}
_PAWN_ATTACKS = {
    Color.WHITE: _steps(((-1, 1), (1, 1))),
    Color.BLACK: _steps(((-1, -1), (1, -1))),
}


def _squares(mask: int) -> Iterator[Square]:
    while mask:
        lowest = mask & -mask
        yield lowest.bit_length() - 1
        mask ^= lowest


def _rays(kind: PieceType) -> tuple[tuple[tuple[Square, ...], ...], ...]:
    rays = []
    for square in range(64):
        origin = []
        for df, dr in _SLIDES[kind]:
            file, rank = square % 8 + df, square // 8 + dr
            ray = []
            while 0 <= file < 8 and 0 <= rank < 8:
                ray.append(rank * 8 + file)
                file, rank = file + df, rank + dr
            origin.append(tuple(ray))
        rays.append(tuple(origin))
    return tuple(rays)


_RAYS = {kind: _rays(kind) for kind in _SLIDES}


class _Unit:
    """A piece of the diagram with every square it could ever stand on."""

    __slots__ = ("color", "kind", "origin", "reach")

    def __init__(self, color: Color, kind: PieceType, origin: Square) -> None:
        self.color = color
        self.kind = kind
        self.origin = origin
        self.reach = 1 << origin


def _pawns_face_each_other(state: GameState) -> bool:
    """Cheap filter: every pawn has an enemy pawn somewhere ahead on its file."""
    found = False
    for file in range(8):
        column = [piece.color for piece in state.board[file::8] if piece is not None and piece.kind is PieceType.PAWN]
        if column:
            found = True
            if column[0] is not Color.WHITE or column[-1] is not Color.BLACK:
                return False
    return found


def _attacked_squares(units: list[_Unit], fixed: int) -> int:
    """Every square the units could ever attack; only fixed pieces stop a ray."""
    attacked = 0
    for unit in units:
        for square in _squares(unit.reach):
            if unit.kind is PieceType.PAWN:
                attacked |= _PAWN_ATTACKS[unit.color][square]
            elif unit.kind is PieceType.KNIGHT:
                attacked |= _KNIGHT_MASKS[square]
            elif unit.kind is PieceType.KING:
                attacked |= _KING_MASKS[square]
            else:
                for ray in _RAYS[unit.kind][square]:
                    for target in ray:
                        attacked |= 1 << target
                        if fixed >> target & 1:
                            break
    return attacked


def blocked_position_is_dead(state: GameState) -> bool:
    """Prove that neither side can ever checkmate behind a blocked pawn structure.

    The proof enlarges the real possibilities step by step until nothing new
    appears: where each piece could ever stand, and which pieces could ever
    leave their square or be captured there. Turn order, pins, checks and the
    cost of a move are ignored, which can only add possibilities. A piece that
    still cannot move or be captured is fixed for good. Only then does it block
    lines and, as a pawn or knight, keep the enemy king off attacked squares.
    A possible promotion ends the attempt without a proof.
    """
    if state.castling_rights != CastlingRights.NONE or not _pawns_face_each_other(state):
        return False

    units = [_Unit(piece.color, piece.kind, square)
             for square, piece in enumerate(state.board) if piece is not None]
    # Pawn facts are the ones that end most attempts, so collect them first.
    units.sort(key=lambda unit: unit.kind is not PieceType.PAWN)
    side_units = {color: [unit for unit in units if unit.color is color] for color in Color}
    soldiers = {color: [unit for unit in side_units[color] if unit.kind is not PieceType.KING] for color in Color}
    kings = {color: next(unit for unit in side_units[color] if unit.kind is PieceType.KING) for color in Color}
    # Kings never block and are never captured in this model.
    fixed = {color: sum(1 << unit.origin for unit in soldiers[color]) for color in Color}
    if state.en_passant is not None:
        # A pawn that can be taken en passant is neither fixed nor only on its square.
        victim = state.en_passant + (8 if state.en_passant // 8 == 2 else -8)
        for unit in units:
            if unit.origin == victim and any(
                hunter.kind is PieceType.PAWN and _PAWN_ATTACKS[hunter.color][hunter.origin] >> state.en_passant & 1
                for hunter in side_units[unit.color.opposite]
            ):
                unit.reach |= 1 << state.en_passant
                fixed[unit.color] &= ~(1 << victim)

    changed = True
    while changed:
        changed = False
        presence = {color: 0 for color in Color}
        guarded = {color: 0 for color in Color}
        for color in Color:
            for unit in soldiers[color]:
                presence[color] |= unit.reach
                if fixed[color] >> unit.origin & 1:
                    if unit.kind is PieceType.PAWN:
                        guarded[color] |= _PAWN_ATTACKS[color][unit.origin]
                    elif unit.kind is PieceType.KNIGHT:
                        guarded[color] |= _KNIGHT_MASKS[unit.origin]
        for unit in units:
            enemy = unit.color.opposite
            own_blocks = fixed[unit.color]
            targets = 0
            for square in _squares(unit.reach):
                if unit.kind is PieceType.PAWN:
                    targets |= _PAWN_PUSHES[unit.color][square] & ~fixed[enemy]
                    targets |= _PAWN_ATTACKS[unit.color][square] & presence[enemy]
                elif unit.kind is PieceType.KNIGHT:
                    targets |= _KNIGHT_MASKS[square]
                elif unit.kind is PieceType.KING:
                    targets |= _KING_MASKS[square] & ~guarded[enemy]
                else:
                    targets |= _SLIDE_STEPS[unit.kind][square]
            targets &= ~own_blocks
            if not targets:
                continue
            if unit.kind is PieceType.PAWN and targets & _LAST_RANKS:
                return False
            # A unit that can step anywhere no longer holds its square, and an
            # enemy piece on a square it can step to can be captured there.
            origin = 1 << unit.origin
            if targets & ~unit.reach or fixed[unit.color] & origin or fixed[enemy] & targets:
                changed = True
                unit.reach |= targets
                fixed[unit.color] &= ~origin
                fixed[enemy] &= ~targets

    blockers = fixed[Color.WHITE] | fixed[Color.BLACK]
    for color in Color:
        enemy = color.opposite
        checks = _attacked_squares(soldiers[color], blockers)
        mating_squares = kings[enemy].reach & checks
        if not mating_squares:
            continue
        # A mate also takes away every flight square, by attack or by a piece
        # of the mated side that stands in the way.
        denied = checks | _attacked_squares([kings[color]], blockers)
        for unit in soldiers[enemy]:
            denied |= unit.reach
        if any(not _KING_MASKS[square] & ~denied for square in _squares(mating_squares)):
            return False
    return True


def every_line_ends_without_mate(state: GameState, rules: RulesPort, *, max_positions: int) -> bool:
    """Follow every legal move and prove that no reachable position is checkmate.

    Lines end in stalemate, insufficient material, a blocked dead position or a
    position that was already followed. Exceeding the budget proves nothing.
    """
    # The built-in rules already validated each move in legal_moves().
    advance = getattr(rules, "_apply_unchecked", rules.apply)
    seen = {rules.position_key(state)}
    pending = [state]
    while pending:
        position = pending.pop()
        legal = rules.legal_moves(position)
        if not legal:
            if rules.is_in_check(position):
                return False
            continue
        if rules.insufficient_material(position) or blocked_position_is_dead(position):
            continue
        # Free positions branch far beyond the budget. Stop before expanding them.
        if len(legal) > _MAX_BRANCHES or len(seen) + len(legal) > max_positions:
            return False
        for move in legal:
            child = advance(position, move)
            key = rules.position_key(child)
            if key not in seen:
                seen.add(key)
                pending.append(child)
    return True
