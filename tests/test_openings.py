"""Tests for local Opening Explorer and Personal Repertoire (F24.1-F24.2).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from contextlib import closing
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from chess_and_chains.chess import ChessGame, ChessRules, Color, GameState, Move, parse_fen, to_fen
from chess_and_chains.chess.openings import (
    OpeningObservation,
    OpeningSourceKind,
    RepertoireRole,
    explore_opening_position,
    repertoire_exercise,
)
from chess_and_chains.chess.position_identity import PositionPath, opening_position_key
from chess_and_chains.chess.study_pgn import parse_study_pgn
from chess_and_chains.puzzles.training import PuzzleKey
from chess_and_chains.storage import Database
from chess_and_chains.storage.openings import RepertoireConflict


class OpeningExplorerTests(unittest.TestCase):
    def test_explorer_counts_denominators_open_results_and_variants_separately(self):
        start = to_fen(ChessGame().initial_state)
        observations = (
            OpeningObservation(
                OpeningSourceKind.PLAYED, "game:1", "G1", start,
                tuple(Move.from_uci(u) for u in ("e2e4", "e7e5", "g1f3")),
                result="1-0", tags=(("ECO", "C20"), ("Opening", "King's Pawn")),
            ),
            OpeningObservation(
                OpeningSourceKind.PLAYED, "game:2", "G2", start,
                tuple(Move.from_uci(u) for u in ("e2e4", "c7c5")),
                result="*", tags=(("ECO", "B20"),),
            ),
            OpeningObservation(
                OpeningSourceKind.PLAYED, "game:3", "G3", start,
                tuple(Move.from_uci(u) for u in ("d2d4", "d7d5")),
                result="1/2-1/2", tags=(),
            ),
            # Study variant must not count as a played win/loss or inflate played_denominator
            OpeningObservation(
                OpeningSourceKind.STUDY_VARIANT, "study:1:n1", "Study", start,
                tuple(Move.from_uci(u) for u in ("e2e4", "e7e5")),
                result="1-0", tags=(),
            ),
        )
        root_view = explore_opening_position(observations, PositionPath(start, ()))
        self.assertEqual(root_view.played_denominator, 3)
        by_uci = {stat.uci: stat for stat in root_view.moves}
        self.assertEqual(by_uci["e2e4"].played_games, 2)
        self.assertEqual(by_uci["e2e4"].played_wins_white, 1)
        self.assertEqual(by_uci["e2e4"].played_unknown, 1)
        self.assertEqual(by_uci["e2e4"].played_draws, 0)
        self.assertEqual(by_uci["e2e4"].study_variants, 1)
        self.assertAlmostEqual(by_uci["e2e4"].played_share, 2 / 3)
        self.assertEqual(by_uci["d2d4"].played_draws, 1)
        self.assertAlmostEqual(by_uci["d2d4"].played_share, 1 / 3)

        # Empty denominator -> None share, not 0.0
        empty_view = explore_opening_position(observations, PositionPath(start, (Move.from_uci("h2h4"),)))
        self.assertEqual(empty_view.played_denominator, 0)
        self.assertEqual(empty_view.moves, ())

    def test_transpositions_share_key_and_keep_rights_distinct(self):
        start = to_fen(ChessGame().initial_state)
        path_a = PositionPath(start, tuple(Move.from_uci(u) for u in ("d2d4", "g8f6", "c2c4")))
        path_b = PositionPath(start, tuple(Move.from_uci(u) for u in ("c2c4", "g8f6", "d2d4")))
        self.assertEqual(
            opening_position_key(path_a.replay().state),
            opening_position_key(path_b.replay().state),
        )
        obs = (
            OpeningObservation(OpeningSourceKind.PLAYED, "g1", "A", start, (*path_a.moves, Move.from_uci("e7e6")), "1-0"),
            OpeningObservation(OpeningSourceKind.PLAYED, "g2", "B", start, (*path_b.moves, Move.from_uci("g7g6")), "0-1"),
        )
        view = explore_opening_position(obs, path_a)
        self.assertEqual(view.played_denominator, 2)
        self.assertEqual({m.uci for m in view.moves}, {"e7e6", "g7g6"})

        # Different castling rights must stay distinct
        no_castle = parse_fen("rnbqkb1r/pppppppp/5n2/8/2PP4/8/PP2PPPP/RNBQKBNR b - - 0 2")
        self.assertNotEqual(
            opening_position_key(path_a.replay().state),
            opening_position_key(no_castle),
        )

    def test_repertoire_priority_is_visible_and_reorderable(self):
        with TemporaryDirectory() as folder, closing(Database.open(Path(folder) / "db.sqlite")) as db:
            start = ChessGame().initial_state
            path = PositionPath(to_fen(start), ())
            graph = db.repertoires.create("Priority", Color.WHITE)
            graph, first = graph.add_move(start, Move.from_uci("e2e4"), RepertoireRole.OWN_MAIN)
            graph, second = graph.add_move(
                start, Move.from_uci("d2d4"), RepertoireRole.OWN_ALT, priority=1,
            )
            reordered = graph.reorder_edge(first.edge_id, 1)
            view = explore_opening_position((), path, repertoire=reordered, source_filter="repertoire")

            self.assertEqual([item.uci for item in view.moves], ["d2d4", "e2e4"])
            self.assertEqual([item.repertoire_priority for item in view.moves], [0, 1])
            self.assertEqual(graph.reorder_edge(first.edge_id, -1), graph)
            with self.assertRaises(ValueError):
                graph.reorder_edge(second.edge_id, 0)


class PersonalRepertoireTests(unittest.TestCase):
    def test_repertoire_export_cuts_cycles_and_honors_the_ply_limit(self):
        with TemporaryDirectory() as folder, closing(Database.open(Path(folder) / "db.sqlite")) as db:
            repertoire = db.repertoires.create("Cyclic", Color.WHITE)
            rules = ChessRules()
            state = rules.initial_state()
            for text in ("g1f3", "g8f6", "f3g1", "f6g8"):
                move = Move.from_uci(text)
                repertoire, _ = repertoire.add_move(state, move)
                state = rules.apply(state, move)
            self.assertEqual(opening_position_key(state), repertoire.root_key)
            for max_plies, expected_nodes in ((0, 1), (2, 3), (40, 4)):
                with self.subTest(max_plies=max_plies):
                    preview = parse_study_pgn(repertoire.export_pgn(max_plies=max_plies))
                    self.assertIsNone(preview.error)
                    (study,) = preview.games
                    self.assertEqual(len(study.nodes), expected_nodes)

    def test_repertoire_export_keeps_deeper_main_line_at_leaf_limit(self):
        with TemporaryDirectory() as folder, closing(Database.open(Path(folder) / "db.sqlite")) as db:
            repertoire = db.repertoires.create("Limited export", Color.WHITE)
            rules = ChessRules()
            initial = rules.initial_state()
            first_move = rules.legal_moves(initial)[0]
            for priority, move in enumerate(rules.legal_moves(initial)):
                repertoire, _ = repertoire.add_move(initial, move, priority=priority)
                state = rules.apply(initial, move)
                for reply_priority, reply in enumerate(rules.legal_moves(state)[:11]):
                    repertoire, _ = repertoire.add_move(state, reply, priority=reply_priority)
                    if move == first_move and reply_priority == 0:
                        next_state = rules.apply(state, reply)
                        continuation = rules.legal_moves(next_state)[0]
                        repertoire, _ = repertoire.add_move(next_state, continuation)

            pgn = repertoire.export_pgn()
            _, _, movetext = pgn.partition("\n\n")
            self.assertTrue(movetext)
            self.assertLess(max(map(len, movetext.splitlines())), 80)
            preview = parse_study_pgn(pgn)
            self.assertIsNone(preview.error)
            (study,) = preview.games
            children = study.children()
            first = children[study.root.node_id][0]
            reply = children[first.node_id][0]
            self.assertEqual(first.move, first_move)
            self.assertEqual(children[reply.node_id][0].move, continuation)
            self.assertEqual(sum(node.node_id not in children for node in study.nodes), 200)

    def test_repertoire_export_retains_shared_continuations_for_six_move_orders(self):
        with TemporaryDirectory() as folder, closing(Database.open(Path(folder) / "db.sqlite")) as db:
            repertoire = db.repertoires.create("Six transpositions", Color.WHITE)
            rules = ChessRules()
            paths = [
                tuple(Move.from_uci(move) for pair in zip(order, ("a7a6", "b7b6", "c7c6")) for move in pair)
                for order in permutations(("d2d4", "e2e4", "f2f4"))
            ]
            for path in paths:
                state = rules.initial_state()
                for move in path:
                    repertoire, _ = repertoire.add_move(state, move)
                    state = rules.apply(state, move)
            for priority, move in enumerate(("g1f3", "b1c3")):
                repertoire, _ = repertoire.add_move(state, Move.from_uci(move), priority=priority)
            preview = parse_study_pgn(repertoire.export_pgn())
            self.assertIsNone(preview.error)
            (study,) = preview.games
            children = study.children()
            for path in paths:
                parent = study.root
                for move in path:
                    node = next((node for node in children.get(parent.node_id, ()) if node.move == move), None)
                    self.assertIsNotNone(node, f"Missing {move.to_uci()} in {path}")
                    parent = node
                self.assertEqual(
                    [node.move.to_uci() for node in children.get(parent.node_id, ())],
                    ["g1f3", "b1c3"],
                )

    def test_repertoire_pgn_roundtrips_quoted_title_and_playable_variations(self):
        with TemporaryDirectory() as folder, closing(Database.open(Path(folder) / "db.sqlite")) as db:
            title = 'Club "Sicilian" \\ Rapid'
            repertoire = db.repertoires.create(title, Color.WHITE)
            position = ChessGame().initial_state
            repertoire, _ = repertoire.add_move(position, Move.from_uci("e2e4"), RepertoireRole.OWN_MAIN)
            repertoire, _ = repertoire.add_move(position, Move.from_uci("d2d4"), RepertoireRole.OWN_ALT, priority=1)
            after_e4 = PositionPath(to_fen(position), (Move.from_uci("e2e4"),)).replay().state
            repertoire, _ = repertoire.add_move(after_e4, Move.from_uci("e7e5"))
            repertoire, _ = repertoire.add_move(after_e4, Move.from_uci("c7c5"), RepertoireRole.SIDELINE, priority=1)
            preview = parse_study_pgn(repertoire.export_pgn())
            self.assertIsNone(preview.error)
            (study,) = preview.games
            self.assertEqual(dict(study.tags)["Event"], title)
            self.assertIn("internal roles and notes", dict(study.tags)["RepertoireNotice"])
            children = study.children()
            main, alternate = children[study.root.node_id]
            self.assertEqual((main.move.to_uci(), alternate.move.to_uci()), ("e2e4", "d2d4"))
            self.assertEqual(
                [node.move.to_uci() for node in children[main.node_id]],
                ["e7e5", "c7c5"],
            )

    def test_repertoire_transposition_edge_removal_training_and_restore(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            with closing(Database.open(root / "db.sqlite")) as db:
                rep = db.repertoires.create("Queen's Gambit", Color.WHITE)
                start_state = ChessGame().initial_state
                # Path 1: 1. d4 Nf6 2. c4
                rep, e_d4 = rep.add_move(start_state, Move.from_uci("d2d4"), RepertoireRole.OWN_MAIN)
                s_d4 = PositionPath(to_fen(start_state), (Move.from_uci("d2d4"),)).replay().state
                rep, e_nf6 = rep.add_move(s_d4, Move.from_uci("g8f6"), RepertoireRole.OPPONENT_EXPECTED)
                s_d4_nf6 = PositionPath(to_fen(start_state), (Move.from_uci("d2d4"), Move.from_uci("g8f6"))).replay().state
                rep, e_c4 = rep.add_move(s_d4_nf6, Move.from_uci("c2c4"), RepertoireRole.OWN_MAIN)

                # Path 2: 1. c4 Nf6 2. d4 (transposes to same position!)
                rep, e_c4_1 = rep.add_move(start_state, Move.from_uci("c2c4"), RepertoireRole.OWN_ALT, priority=1)
                s_c4 = PositionPath(to_fen(start_state), (Move.from_uci("c2c4"),)).replay().state
                rep, _ = rep.add_move(s_c4, Move.from_uci("g8f6"), RepertoireRole.OPPONENT_EXPECTED)
                s_c4_nf6 = PositionPath(to_fen(start_state), (Move.from_uci("c2c4"), Move.from_uci("g8f6"))).replay().state
                rep, _ = rep.add_move(s_c4_nf6, Move.from_uci("d2d4"), RepertoireRole.OWN_MAIN)

                # Move after transposition: 2... e6 3. Nc3
                trans_path = PositionPath(
                    to_fen(start_state),
                    tuple(Move.from_uci(u) for u in ("d2d4", "g8f6", "c2c4")),
                )
                s_trans = trans_path.replay().state
                rep, _ = rep.add_move(s_trans, Move.from_uci("e7e6"), RepertoireRole.OPPONENT_EXPECTED)
                s_trans_e6 = PositionPath(
                    trans_path.initial_fen, (*trans_path.moves, Move.from_uci("e7e6")),
                ).replay().state
                rep, _ = rep.add_move(s_trans_e6, Move.from_uci("b1c3"), RepertoireRole.OWN_MAIN)

                saved = db.repertoires.save(rep)
                preview = parse_study_pgn(saved.export_pgn())
                self.assertIsNone(preview.error)
                (study,) = preview.games
                children = study.children()
                self.assertEqual(
                    [node.move.to_uci() for node in children[study.root.node_id]],
                    ["d2d4", "c2c4"],
                )
                # Removing one incoming edge keeps the other path and shared node intact
                trimmed = saved.remove_edge(e_c4_1.edge_id)
                saved2 = db.repertoires.save(trimmed)
                self.assertEqual(len(saved2.own_moves_at(s_trans_e6)), 1)

                # CAS conflict check
                with self.assertRaises(RepertoireConflict):
                    db.repertoires.save(saved)

                # Create V-compatible repertoire exercise from own turn
                ex_path = PositionPath(to_fen(start_state), ())
                exercise = repertoire_exercise(saved2, ex_path, revision=saved2.metadata.revision)
                self.assertIsNotNone(exercise)
                saved_ex = db.save_personal_exercise(exercise)
                key = PuzzleKey.personal(saved_ex.exercise_id, saved_ex.revision)

                # PGN export contains moves and metadata notice
                pgn = saved2.export_pgn()
                self.assertIn("Repertoire export:", pgn)
                self.assertIn("1. d4", pgn)

                backup = db.backup(root / "backup.sqlite")

            with closing(Database.open(root / "restored.sqlite")) as other:
                other.restore(backup)
                restored_rep = other.repertoires.load(saved2.metadata.repertoire_id)
                self.assertEqual(len(restored_rep.edges), len(saved2.edges))
                self.assertEqual(other.personal_exercise(key).exercise, saved_ex)

    def test_import_study_into_repertoire(self):
        with TemporaryDirectory() as folder:
            with closing(Database.open(Path(folder) / "db.sqlite")) as db:
                rep = db.repertoires.create("Sicilian", Color.BLACK)
                study_game = parse_study_pgn("1. e4 c5 (1... e5) 2. Nf3 d6 *").games[0]
                imported = rep.import_study_game(study_game)
                saved = db.repertoires.save(imported)
                after_e4 = PositionPath(to_fen(ChessGame().initial_state), (Move.from_uci("e2e4"),)).replay().state
                self.assertEqual({m.to_uci() for m in saved.own_moves_at(after_e4)}, {"c7c5", "e7e5"})
