"""Contract tests for the versioned game-session snapshot (game/session.py).

The snapshot is the recovery format for interrupted games. These tests pin
its derived phase, its restore-time consistency checks and every rejection
branch of ``GameSessionSnapshot.decode`` without touching storage or Tk.

SPDX-License-Identifier: MPL-2.0
"""
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.chess import ChessGame, Color, parse_fen, to_fen  # noqa: E402
from chess_and_chains.engines.bot import EngineProvenance  # noqa: E402
from chess_and_chains.game import GameSetup  # noqa: E402
from chess_and_chains.game.clock import ClockReading, ClockTimeline, TimeControl  # noqa: E402
from chess_and_chains.game.session import (  # noqa: E402
    MAX_SESSION_PLIES,
    MAX_SNAPSHOT_BYTES,
    EngineChange,
    GameSessionSnapshot,
    SessionLifecycle,
    SessionPhase,
)

CREATED = "2026-11-27T12:00:00+00:00"
UPDATED = "2026-11-27T12:30:00+00:00"
SHA_A = "a" * 64
SHA_B = "b" * 64
REF_A = f"uci1:{uuid4()}:{SHA_A}"
REF_B = f"uci1:{uuid4()}:{SHA_B}"
SECOND = 1_000_000_000


def snapshot(game=None, setup=GameSetup.two_players(), **overrides):
    game = game or ChessGame()
    lifecycle = SessionLifecycle.ACTIVE if game.outcome().status.name == "ACTIVE" else SessionLifecycle.FINISHED
    base = GameSessionSnapshot(
        str(uuid4()), CREATED, UPDATED, setup, to_fen(game.initial_state), game.timeline(), lifecycle,
    )
    return replace(base, **overrides)


def clocked(moves=("e2e4",), white=60 * SECOND, black=60 * SECOND):
    game = ChessGame()
    for move in moves:
        game.play_uci(move)
    turn = Color.WHITE
    positions = []
    for _ in range(len(moves) + 1):
        positions.append(ClockReading(white, black, turn))
        turn = turn.opposite
    clock = ClockTimeline(positions[-1], tuple(positions), active_ns=5 * SECOND, paused_ns=0)
    setup = GameSetup(time_control=TimeControl(60_000, 1_000))
    return game, snapshot(game, setup, clock=clock)


def bot_snapshot(**overrides):
    game = ChessGame()
    game.play_uci("e2e4")
    return snapshot(game, GameSetup.against_bot(Color.WHITE), engine_ref=REF_A, bot_preset="level-3", **overrides)


def mutated(base: GameSessionSnapshot, **changes) -> str:
    data = json.loads(base.encode())
    for key, value in changes.items():
        if value is KeyError:
            data.pop(key, None)
        else:
            data[key] = value
    return json.dumps(data)


class SessionPhaseTests(unittest.TestCase):
    def test_derived_phase_follows_moves_outcome_and_flag(self):
        self.assertIs(snapshot().session_phase, SessionPhase.CREATED)
        game = ChessGame()
        game.play_uci("e2e4")
        self.assertIs(snapshot(game).session_phase, SessionPhase.ACTIVE)
        game.resign(Color.BLACK)
        self.assertIs(snapshot(game).session_phase, SessionPhase.FINISHED)
        _, flagged = clocked()
        current = ClockReading(60 * SECOND, 0, Color.BLACK)
        flagged = replace(flagged, clock=replace(flagged.clock, current=current))
        self.assertIs(flagged.session_phase, SessionPhase.TIMEOUT_PENDING)

    def test_explicit_phase_wins_and_roundtrips(self):
        _, base = clocked()
        paused = replace(base, phase=SessionPhase.PAUSED)
        self.assertIs(paused.session_phase, SessionPhase.PAUSED)
        self.assertEqual(GameSessionSnapshot.decode(paused.encode()), paused)


class RestoreConsistencyTests(unittest.TestCase):
    def test_lifecycle_must_match_outcome(self):
        game = ChessGame()
        game.play_uci("e2e4")
        with self.assertRaisesRegex(ValueError, "lifecycle"):
            snapshot(game, lifecycle=SessionLifecycle.FINISHED).restore_game()

    def test_clock_and_time_control_must_agree(self):
        game, base = clocked()
        with self.assertRaisesRegex(ValueError, "time control"):
            replace(base, setup=GameSetup.two_players()).restore_game()
        with self.assertRaisesRegex(ValueError, "time control"):
            replace(base, clock=None).restore_game()

    def test_clock_turn_and_history_length_must_match_moves(self):
        _, base = clocked()
        wrong_turn = replace(base.clock, current=ClockReading(SECOND, SECOND, Color.WHITE))
        with self.assertRaisesRegex(ValueError, "move history"):
            replace(base, clock=wrong_turn).restore_game()
        short = replace(base.clock, positions=base.clock.positions[:1])
        with self.assertRaisesRegex(ValueError, "move history"):
            replace(base, clock=short).restore_game()

    def test_historical_readings_must_alternate_and_never_be_flagged(self):
        _, base = clocked()
        first, second = base.clock.positions
        swapped = replace(base.clock, positions=(replace(first, turn=Color.BLACK), second))
        with self.assertRaisesRegex(ValueError, "historical"):
            replace(base, clock=swapped).restore_game()
        flagged = replace(base.clock, positions=(replace(first, white_ns=0), second))
        with self.assertRaisesRegex(ValueError, "historical"):
            replace(base, clock=flagged).restore_game()

    def test_valid_clocked_session_restores_position(self):
        game, base = clocked(("e2e4", "e7e5"))
        restored = GameSessionSnapshot.decode(base.encode()).restore_game()
        self.assertEqual(restored.state, game.state)


class EngineChangeTests(unittest.TestCase):
    def change(self, **overrides):
        values = dict(previous=REF_A, replacement=REF_B, changed_utc=UPDATED, ply=1, reason="engine crashed")
        values.update(overrides)
        return EngineChange(**values)

    def test_valid_change_with_matching_previous_provenance(self):
        change = self.change(previous_engine=EngineProvenance(REF_A, SHA_A, name="Engine A"))
        self.assertEqual(change.previous_engine.engine_id, REF_A.split(":")[1])

    def test_invalid_changes_are_rejected(self):
        for overrides in (
            {"previous": ""},
            {"reason": "x" * 257},
            {"replacement": REF_A},                  # same as previous
            {"replacement": "mock"},                 # the mock never replaces a real engine
            {"ply": -1},
            {"ply": MAX_SESSION_PLIES + 1},
            {"ply": True},
            {"changed_utc": "2026-11-27T12:00:00"},  # naive timestamp
            {"previous_engine": EngineProvenance(REF_B, SHA_B)},
        ):
            with self.subTest(overrides=overrides), self.assertRaisesRegex(ValueError, "engine change"):
                self.change(**overrides)


class SnapshotDecodeTests(unittest.TestCase):
    def assertRejected(self, payload, pattern="."):
        with self.assertRaisesRegex(ValueError, pattern):
            GameSessionSnapshot.decode(payload)

    def test_roundtrip_with_engine_history_and_provenance(self):
        change = EngineChange(REF_B, REF_A, UPDATED, 1, "user switched engine", EngineProvenance(REF_B, SHA_B))
        base = bot_snapshot(engine_changes=(change,), engine_provenance=EngineProvenance(REF_A, SHA_A, version="1"))
        self.assertEqual(GameSessionSnapshot.decode(base.encode()), base)

    def test_size_limit_counts_characters_and_utf8_bytes(self):
        self.assertRejected(" " * (MAX_SNAPSHOT_BYTES + 1), "size limit")
        self.assertRejected("é" * (MAX_SNAPSHOT_BYTES // 2 + 1), "size limit")

    def test_schema_must_be_the_current_integer(self):
        base = snapshot()
        for schema in (2, "1", True, None):
            with self.subTest(schema=schema):
                self.assertRejected(mutated(base, schema=schema), "schema")
        self.assertRejected("[]", "schema")

    def test_identity_timestamps_and_profile(self):
        base = snapshot()
        for changes in (
            {"id": "nope"},
            {"created": "2026-11-27T12:00:00"},
            {"updated": "2026-11-27T11:00:00+00:00"},  # before creation
            {"profile": "cloud"},
        ):
            with self.subTest(changes=changes):
                self.assertRejected(mutated(base, **changes))

    def test_bot_configuration_must_match_mode(self):
        self.assertRejected(mutated(snapshot(), engine=REF_A), "two-player")
        self.assertRejected(mutated(snapshot(), preset="level-3"), "two-player")
        self.assertRejected(mutated(bot_snapshot(), engine=None), "engine reference")
        self.assertRejected(mutated(bot_snapshot(), preset=""), "engine reference")

    def test_move_line_headers_fen_and_result(self):
        base = snapshot()
        for changes, pattern in (
            ({"moves": "e2e4"}, "move line"),
            ({"moves": ["e2e4"] * (MAX_SESSION_PLIES + 1)}, "move line"),
            ({"cursor": "0"}, "move line"),
            ({"headers": []}, "headers"),
            ({"headers": {"Event": 1}}, "headers"),
            ({"fen": 1}, "FEN"),
            ({"fen": "x" * 4097}, "FEN"),
            ({"result": "2-0"}, "result"),
            ({"agreed_draw": "yes"}, "draw agreement"),
        ):
            with self.subTest(changes=str(changes)[:40]):
                self.assertRejected(mutated(base, **changes), pattern)

    def test_draw_agreement_is_two_player_only(self):
        self.assertRejected(mutated(bot_snapshot(), agreed_draw=True), "draw agreement")

    def test_missing_required_keys_become_value_errors(self):
        base = snapshot()
        for key in ("id", "moves", "headers", "fen", "mode"):
            with self.subTest(key=key):
                self.assertRejected(mutated(base, **{key: KeyError}), "Invalid session data")

    def test_engine_change_history_must_be_consistent(self):
        base = bot_snapshot()
        good = {"previous": REF_B, "replacement": REF_A, "changed_utc": UPDATED, "ply": 1, "reason": "swap"}
        self.assertRejected(mutated(base, engine_changes="swap"), "engine change history")
        self.assertRejected(mutated(base, engine_changes=[good] * 129), "engine change history")
        # Last replacement must be the active engine.
        self.assertRejected(mutated(base, engine_changes=[good | {"replacement": REF_B, "previous": REF_A}]),
                            "Inconsistent")
        # Changes must lie within the session lifetime.
        self.assertRejected(mutated(base, engine_changes=[good | {"changed_utc": "2026-11-27T13:00:00+00:00"}]),
                            "Inconsistent")
        self.assertRejected(mutated(base, engine_changes=[good | {"changed_utc": "2026-11-27T11:00:00+00:00"}]),
                            "Inconsistent")
        # Consecutive changes must chain and be ordered.
        ref_c = f"uci1:{uuid4()}:{'c' * 64}"
        first = good | {"previous": ref_c, "replacement": REF_B, "changed_utc": UPDATED}
        second = good | {"changed_utc": CREATED}
        self.assertRejected(mutated(base, engine_changes=[first, second]), "Inconsistent")
        broken_chain = good | {"previous": ref_c}
        self.assertRejected(mutated(base, engine_changes=[good | {"replacement": REF_B, "previous": ref_c}, broken_chain]),
                            "Inconsistent")
        # Two-player sessions never record engine changes.
        self.assertRejected(mutated(snapshot(), engine_changes=[good]), "Inconsistent")

    def test_engine_provenance_must_match_reference(self):
        base = bot_snapshot()
        provenance = {"reference": REF_B, "binary_sha256": SHA_B}
        self.assertRejected(mutated(base, engine_provenance=provenance), "provenance")

    def test_clock_payload_validation(self):
        _, base = clocked()
        data = json.loads(base.encode())
        short = dict(data["clock"], positions=data["clock"]["positions"][:1])
        self.assertRejected(mutated(base, clock=short), "clock history")
        for key in ("active_ns", "paused_ns"):
            for value in (-1, 1.5, True):
                with self.subTest(key=key, value=value):
                    self.assertRejected(mutated(base, clock=dict(data["clock"], **{key: value})), "play duration")
        self.assertRejected(mutated(base, clock=dict(data["clock"], current=[1, 2, "purple"])))

    def test_phase_must_agree_with_lifecycle_and_clock(self):
        _, clock_base = clocked()
        self.assertRejected(mutated(snapshot(), phase="finished"), "phase")
        self.assertRejected(mutated(clock_base, phase="timeout-pending"), "phase")
        self.assertRejected(mutated(snapshot(), phase="paused"), "phase")
        game = ChessGame()
        game.resign(Color.WHITE)
        self.assertRejected(mutated(snapshot(game), phase="active"), "phase")
        self.assertRejected(mutated(snapshot(), phase="sleeping"))

    def test_timeout_pending_roundtrips_when_flag_has_fallen(self):
        _, base = clocked()
        flagged = replace(base, clock=replace(base.clock, current=ClockReading(SECOND, 0, Color.BLACK)),
                          phase=SessionPhase.TIMEOUT_PENDING)
        self.assertEqual(GameSessionSnapshot.decode(flagged.encode()), flagged)

    def test_custom_start_position_roundtrips(self):
        game = ChessGame(parse_fen("4k3/P7/8/8/8/8/8/4K3 w - - 0 1"))
        game.play_uci("a7a8q")
        base = snapshot(game)
        decoded = GameSessionSnapshot.decode(base.encode())
        self.assertEqual(decoded.restore_game().state, game.state)


if __name__ == "__main__":
    unittest.main()
