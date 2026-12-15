"""Contract tests for the UCI adapter boundary and the project-owned mock engine.

The UCI tests drive a tiny scripted engine subprocess (Python, no shell, no
network) and record every command it receives in a temporary log. The mock
engine is exercised in-process through ``run`` with in-memory streams, so its
fault modes are covered without process timing.

SPDX-License-Identifier: MPL-2.0
"""
import io
from pathlib import Path
import random
import sys
import tempfile
import threading
import unittest
import unittest.mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.chess import INITIAL_FEN, ChessRules, Move, parse_fen  # noqa: E402
from chess_and_chains.engines import mock_engine  # noqa: E402
from chess_and_chains.engines.uci import (  # noqa: E402
    EngineLaunchError,
    EngineProtocolError,
    EngineStateError,
    UCIEngine,
)

SCRIPT = r"""
import sys

mode, log = sys.argv[1], sys.argv[2]
def say(text):
    sys.stdout.write(text + "\n")
    sys.stdout.flush()
with open(log, "a", encoding="utf-8") as record:
    for raw in sys.stdin:
        command = raw.strip()
        record.write(command + "\n")
        record.flush()
        if command == "uci":
            say("id name Scripted")
            say("id author Test Author")
            say("id version 9.9")
            say("info string handshake noise")
            if mode == "bad-option":
                say("option name Broken type wheel")
            elif mode == "bad-option-field":
                say("option name Hash type spin stray default 1")
            elif mode == "bad-option-bounds":
                say("option name Hash type spin default 1 min low max 2")
            elif mode == "long-line":
                say("x" * 20000)
            say("option name Hash type spin default 16 min 1 max 64")
            say("option name Ponder type check default false")
            say("option name Clear Hash type button")
            say("option name Book File type string default <empty>")
            say("option name Style type combo default Solid var Solid var Wild Ride")
            say("option name Free type spin default 3")
            say("uciok")
        elif command == "isready":
            say("readyok")
        elif command.startswith("go"):
            if mode.startswith("reply:"):
                say(mode.removeprefix("reply:").replace("_", " "))
            else:
                say("info depth 1 score cp 10 pv e2e4")
                say("bestmove e2e4")
        elif command == "quit":
            break
"""

E2E4 = Move.from_uci("e2e4")


class ScriptedEngineCase(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.script = directory / "engine.py"
        self.script.write_text(SCRIPT, encoding="utf-8")
        self.log = directory / "commands.log"
        self.legal = tuple(ChessRules().legal_moves(parse_fen(INITIAL_FEN)))

    def engine(self, mode="normal", **kwargs):
        # Windows venv redirectors can leave the actual fixture child alive
        # after Popen.terminate()/wait(); this stdlib-only script needs no venv.
        executable = (sys._base_executable if sys.platform == "win32"
                      and sys.prefix != sys.base_prefix else sys.executable)
        engine = UCIEngine([executable, "-u", str(self.script), mode, str(self.log)],
                           startup_timeout=10, command_timeout=10, **kwargs)
        self.addCleanup(engine.close)
        return engine

    def commands(self):
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []


class ConstructorAndStateTests(unittest.TestCase):
    def test_command_must_be_a_sequence_of_non_empty_arguments(self):
        for command in ("engine", b"engine", (), ["engine", ""], ["engine", 3]):
            with self.subTest(command=command), self.assertRaises(ValueError):
                UCIEngine(command)

    def test_timeouts_must_be_positive_finite_numbers(self):
        for value in (0, -1, float("inf"), float("nan"), True, "1"):
            for name in ("startup_timeout", "command_timeout", "shutdown_timeout"):
                with self.subTest(name=name, value=value), self.assertRaisesRegex(ValueError, "timeouts"):
                    UCIEngine(["engine"], **{name: value})

    def test_commands_require_a_running_engine(self):
        engine = UCIEngine(["engine"])
        self.assertFalse(engine.running)
        self.assertFalse(engine.searching)
        self.assertFalse(engine.stop_search())
        for call in (engine.is_ready, engine.new_game, lambda: engine.set_option("Hash", 1),
                     engine.set_position, lambda: engine.go_nodes(1, ())):
            with self.assertRaises(EngineStateError):
                call()
        engine.kill()     # no process: nothing to do
        engine.close()    # idempotent without a process

    def test_search_arguments_are_validated_before_any_process_io(self):
        engine = UCIEngine(["engine"])
        for value in (0, -5, True, 1.5):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Move time"):
                engine.go_movetime(value, ())
        with self.assertRaisesRegex(ValueError, "Node limit"):
            engine.go_nodes(0, ())
        with self.assertRaisesRegex(ValueError, "clock values"):
            engine.go_clock(1000, -1, 0, 0, ())
        with self.assertRaisesRegex(ValueError, "Search moves"):
            engine.go_movetime(10, (E2E4,), search_moves=(Move.from_uci("d2d4"),))
        with self.assertRaisesRegex(TypeError, "Legal moves"):
            engine.go_nodes(1, ("e2e4",))
        with self.assertRaisesRegex(ValueError, "response timeouts"):
            engine.go_nodes(1, (), timeout=0)

    def test_before_launch_failure_is_reported_as_launch_error(self):
        def refuse():
            raise OSError("verification failed")

        engine = UCIEngine([sys.executable, "-c", "pass"], before_launch=refuse)
        with self.assertRaisesRegex(EngineLaunchError, "verification failed"):
            engine.start()
        self.assertFalse(engine.running)


class HandshakeAndOptionTests(ScriptedEngineCase):
    def test_identity_and_all_option_kinds_are_recorded(self):
        with self.engine() as engine:
            self.assertEqual((engine.name, engine.author, engine.version), ("Scripted", "Test Author", "9.9"))
            options = engine.options
            self.assertEqual(options["Hash"].kind, "spin")
            self.assertEqual((options["Hash"].minimum, options["Hash"].maximum, options["Hash"].default),
                             (1, 64, "16"))
            self.assertEqual(options["Style"].choices, ("Solid", "Wild Ride"))
            self.assertEqual(options["Book File"].default, "<empty>")
            self.assertIsNone(options["Clear Hash"].default)
            self.assertEqual((options["Free"].minimum, options["Free"].maximum), (None, None))
            with self.assertRaisesRegex(EngineStateError, "already running"):
                engine.start()

    def test_set_option_validates_each_kind_and_sends_one_line(self):
        with self.engine() as engine:
            engine.set_option("Hash", 32)
            engine.set_option("Ponder", True)
            engine.set_option("Ponder", "false")
            engine.set_option("Clear Hash")
            engine.set_option("Book File", "/books/main.bin")
            engine.set_option("Style", "Wild Ride")
            engine.set_option("Free", 10**6)
            for name, value, pattern in (
                ("Missing", 1, "did not advertise"),
                ("Hash", 0, "outside"),
                ("Hash", 65, "outside"),
                ("Hash", True, "integer"),
                ("Hash", "16", "integer"),
                ("Ponder", 1, "boolean"),
                ("Ponder", "yes", "boolean"),
                ("Clear Hash", True, "Button"),
                ("Book File", 5, "string"),
                ("Book File", "a\nquit", "line breaks"),
                ("Style", "Calm", "advertised choice"),
            ):
                with self.subTest(name=name, value=value), self.assertRaisesRegex(ValueError, pattern):
                    engine.set_option(name, value)
            engine.is_ready()
        sent = [line for line in self.commands() if line.startswith("setoption")]
        self.assertEqual(sent, [
            "setoption name Hash value 32",
            "setoption name Ponder value true",
            "setoption name Ponder value false",
            "setoption name Clear Hash",
            "setoption name Book File value /books/main.bin",
            "setoption name Style value Wild Ride",
            "setoption name Free value 1000000",
        ])

    def test_malformed_option_declarations_abort_the_handshake(self):
        for mode, pattern in (
            ("bad-option", "Malformed UCI option declaration"),
            ("bad-option-field", "Malformed UCI option declaration"),
            ("bad-option-bounds", "bounds"),
        ):
            with self.subTest(mode=mode):
                engine = self.engine(mode)
                with self.assertRaisesRegex(EngineProtocolError, pattern):
                    engine.start()
                self.assertFalse(engine.running)

    def test_overlong_output_line_aborts_the_handshake(self):
        engine = self.engine("long-line")
        with self.assertRaisesRegex(EngineProtocolError, "protocol limit"):
            engine.start()
        self.assertFalse(engine.running)

    def test_unread_output_flood_ends_with_the_limit_marker(self):
        # Whether a live engine outruns the consumer depends on scheduling, so the
        # reader is driven directly with a bounded queue and no consumer.
        import queue
        from types import SimpleNamespace
        from chess_and_chains.engines import uci

        output = queue.Queue(maxsize=3)
        process = SimpleNamespace(stdout=io.StringIO("info\n" * 10))
        UCIEngine(["engine"])._read_output(process, output)
        items = [output.get_nowait() for _ in range(output.qsize())]
        self.assertEqual(items[-1], uci._OUTPUT_LIMIT)
        self.assertEqual(len(items), 3)


class PositionAndSearchTests(ScriptedEngineCase):
    def test_position_commands_and_validation(self):
        with self.engine() as engine:
            engine.new_game()
            engine.set_position()
            engine.set_position(INITIAL_FEN, (E2E4,))
            engine.set_position("  " + INITIAL_FEN.replace(" ", "   ") + " ")
            with self.assertRaises(Exception):
                engine.set_position("not a fen")
            with self.assertRaisesRegex(TypeError, "Move values"):
                engine.set_position(None, ("e2e4",))
            engine.is_ready()
        positions = [line for line in self.commands() if line.startswith("position")]
        self.assertEqual(positions, [
            "position startpos",
            f"position fen {INITIAL_FEN} moves e2e4",
            f"position fen {INITIAL_FEN}",
        ])
        self.assertIn("ucinewgame", self.commands())

    def test_node_search_forwards_info_only_to_callbacks(self):
        with self.engine() as engine:
            self.assertEqual(engine.go_nodes(500, self.legal), E2E4)
            seen = []
            self.assertEqual(engine.go_movetime(5, self.legal, on_info=seen.append), E2E4)
            self.assertEqual(seen, ["info depth 1 score cp 10 pv e2e4"])
            cancelled = threading.Event()
            cancelled.set()
            self.assertIsNone(engine.go_movetime(5, self.legal, cancelled=cancelled))
        self.assertIn("go nodes 500", self.commands())
        self.assertEqual(sum(line.startswith("go ") for line in self.commands()), 2)

    def test_bestmove_formats(self):
        for reply, legal, expected in (
            ("bestmove_e2e4_ponder_e7e5", True, E2E4),
            ("bestmove_0000", False, None),
            ("bestmove_(none)", False, None),
        ):
            with self.subTest(reply=reply), self.engine(f"reply:{reply}") as engine:
                self.assertEqual(engine.go_nodes(1, self.legal if legal else ()), expected)

    def test_malformed_bestmoves_terminate_the_engine(self):
        for reply, pattern in (
            ("bestmove_e2e4_extra", "Malformed bestmove"),
            ("bestmove_e2e4_ponder_zz", "Malformed bestmove"),
            ("bestmove_e2e4_resign_e7e5", "Malformed bestmove"),
            ("bestmove_0000", "no move while legal"),
        ):
            with self.subTest(reply=reply):
                engine = self.engine(f"reply:{reply}")
                engine.start()
                with self.assertRaisesRegex(EngineProtocolError, pattern):
                    engine.go_nodes(1, self.legal)
                self.assertFalse(engine.running)

    def test_kill_ends_a_running_process_and_close_releases_it(self):
        engine = self.engine()
        engine.start()
        engine.kill()
        engine.close()
        self.assertFalse(engine.running)
        engine.start()   # restart after a kill uses a fresh process
        self.assertTrue(engine.running)


class MockEngineTests(unittest.TestCase):
    def run_engine(self, commands, mode="normal", delay_ms=0):
        stdout = io.StringIO()
        code = mock_engine.run(mode, 1, delay_ms, stdin=io.StringIO("\n".join(commands) + "\n"), stdout=stdout)
        return code, stdout.getvalue().splitlines()

    def test_handshake_advertises_identity_and_options(self):
        code, lines = self.run_engine(["uci", "isready", "quit"])
        self.assertEqual(code, 0)
        self.assertEqual(lines[0], f"id name {mock_engine.ENGINE_NAME}")
        self.assertEqual(lines[2:2 + len(mock_engine.OPTIONS)], list(mock_engine.OPTIONS))
        self.assertEqual(lines[-2:], ["uciok", "readyok"])

    def test_search_answers_a_legal_move_after_position_commands(self):
        code, lines = self.run_engine([
            "ucinewgame", "setoption name Hash value 8", "position bogus",
            "position startpos moves e2e4", "go movetime 1", "stop",
            f"position fen {INITIAL_FEN} moves d2d4", "go movetime x", "stop", "quit",
        ])
        self.assertEqual(code, 0)
        moves = [line.split()[1] for line in lines if line.startswith("bestmove")]
        self.assertEqual(len(moves), 2)
        rules = ChessRules()
        for prefix, move in zip(("e2e4", "d2d4"), moves):
            state = rules.apply(parse_fen(INITIAL_FEN), Move.from_uci(prefix))
            self.assertIn(Move.from_uci(move), rules.legal_moves(state))

    def test_fault_modes(self):
        self.assertEqual(self.run_engine(["uci"], "crash-on-start")[0], 3)
        self.assertEqual(self.run_engine(["uci", "isready"], "crash-on-ready")[0], 5)
        self.assertEqual(self.run_engine(["uci", "go movetime 1"], "crash")[0], 7)
        self.assertNotIn("bestmove", " ".join(self.run_engine(["go movetime 1", "quit"], "stall")[1]))
        self.assertIn("bestmove a1a1", self.run_engine(["go", "quit"], "illegal")[1])
        self.assertIn("bestmove zz", self.run_engine(["go", "quit"], "garbage")[1])

    def test_choose_move_prefers_mate_then_capture_and_reports_no_move(self):
        rules = ChessRules()
        rng = random.Random(0)
        mate_fen = "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"
        self.assertEqual(mock_engine.choose_move(rules, mate_fen, [], rng), Move.from_uci("a1a8"))
        capture_fen = "4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1"
        self.assertEqual(mock_engine.choose_move(rules, capture_fen, [], rng), Move.from_uci("e4d5"))
        mated = "R5k1/5ppp/8/8/8/8/8/6K1 b - - 1 1"
        self.assertIsNone(mock_engine.choose_move(rules, mated, [], rng))

    def test_no_move_position_answers_none(self):
        _, lines = self.run_engine(["position fen R5k1/5ppp/8/8/8/8/8/6K1 b - - 1 1", "go movetime 1", "quit"])
        self.assertIn("bestmove (none)", lines)

    def test_main_parses_arguments(self):
        stdout = io.StringIO()
        with unittest.mock.patch.object(sys, "stdin", io.StringIO("uci\nquit\n")), \
                unittest.mock.patch.object(sys, "stdout", stdout):
            # ``run`` binds sys.stdin/sys.stdout as defaults at import time, so patch run instead.
            with unittest.mock.patch.object(mock_engine, "run", return_value=0) as run:
                self.assertEqual(mock_engine.main(["--mode", "stall", "--seed", "4", "--delay-ms", "7"]), 0)
        run.assert_called_once_with("stall", 4, 7)


if __name__ == "__main__":
    unittest.main()
