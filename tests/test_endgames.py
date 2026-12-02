"""Tests for Endgame Lab and Connected Learning mixed chains (F24.3-F24.4).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from chess_and_chains.application.learning import TrainingCatalog, adaptive_queue
from chess_and_chains.application.learning_analytics import learning_statistics, review_summary
from chess_and_chains.chess import Move, parse_fen, to_fen
from chess_and_chains.chess.endgames import (
    LOCAL_ENDGAME_FIXTURES,
    EndgameCategory,
    EndgameEvidence,
    assess_endgame_position,
    build_endgame_collection,
    classify_endgame_material,
    endgame_exercise,
)
from chess_and_chains.chess.openings import RepertoireRole
from chess_and_chains.chess.position_identity import PositionPath
from chess_and_chains.chess.study_pgn import parse_study_pgn
from chess_and_chains.engines.uci import UCIEngine
from chess_and_chains.puzzles import DEMO_PACK_ID, PackLibrary, load_demo_pack
from chess_and_chains.puzzles.personal import ExerciseSource, position_mate_exercise
from chess_and_chains.puzzles.training import ChainKind, PuzzleKey, TrainingChain, TrainingSession
from chess_and_chains.storage import Database


class EndgameLabTests(unittest.TestCase):
    def test_material_classification_and_evidence_levels(self):
        kqk = parse_fen("7k/5Q2/6K1/8/8/8/8/8 w - - 0 1")
        self.assertEqual(classify_endgame_material(kqk), EndgameCategory.KQK)
        self.assertEqual(assess_endgame_position(kqk).evidence, EndgameEvidence.BOUNDED_RULE_PROOF)
        self.assertGreaterEqual(len(assess_endgame_position(kqk).mate_lines), 2)

        krk = parse_fen("6k1/8/6K1/8/8/8/8/R7 w - - 0 1")
        self.assertEqual(classify_endgame_material(krk), EndgameCategory.KRK)

        kpk = parse_fen("7k/5P2/5K2/8/8/8/8/8 w - - 0 1")
        self.assertEqual(classify_endgame_material(kpk), EndgameCategory.KPK)

        bare = parse_fen("8/8/4k3/8/8/4K3/8/8 w - - 0 1")
        self.assertEqual(assess_endgame_position(bare).evidence, EndgameEvidence.RULES_STATE)

        collection = build_endgame_collection()
        self.assertEqual(collection.total_count, len(LOCAL_ENDGAME_FIXTURES))
        queen_endgames = build_endgame_collection(theme_filter="queenEndgame")
        self.assertEqual(
            {item.endgame_id for item in queen_endgames.items},
            {"local-kqk-dual-mate", "local-kqk-stalemate-trap"},
        )
        self.assertEqual(queen_endgames.theme_filter, "queenEndgame")
        underpromo = next(item for item in LOCAL_ENDGAME_FIXTURES if item.endgame_id == "local-kpk-promotion-underpromo")
        ex = endgame_exercise(underpromo)
        self.assertIsNotNone(ex)
        self.assertEqual(ex.lines[0][0].to_uci(), "f7f8r")

        free_item = next(item for item in LOCAL_ENDGAME_FIXTURES if item.endgame_id == "local-kpk-opposition")
        self.assertIsNone(endgame_exercise(free_item))


class ConnectedLearningMixedChainTests(unittest.TestCase):
    def test_mixed_chain_across_study_repertoire_endgame_and_catalog_without_uci(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            with closing(Database.open(root / "db.sqlite")) as db:
                # 1. Study mate exercise
                study = db.studies.create("Endgame Study")
                study_pgn = '[SetUp "1"]\n[FEN "7k/5Q2/6K1/8/8/8/8/8 w - - 0 1"]\n\n*\n'
                study, added = db.studies.import_games(study, parse_study_pgn(study_pgn).games)
                sgame = db.studies.load_game(added[0])
                study_ex = position_mate_exercise(
                    sgame.path(sgame.root.node_id),
                    ExerciseSource("study", sgame.game_id, sgame.root.node_id, study.revision),
                )
                saved_study = db.save_personal_exercise(study_ex)
                key_study = PuzzleKey.personal(saved_study.exercise_id, saved_study.revision)

                # 2. Repertoire exercise
                from chess_and_chains.chess import ChessGame, Color
                from chess_and_chains.chess.openings import repertoire_exercise
                rep = db.repertoires.create("White 1.e4", Color.WHITE)
                rep, _ = rep.add_move(ChessGame().initial_state, Move.from_uci("e2e4"), RepertoireRole.OWN_MAIN)
                rep = db.repertoires.save(rep)
                rep_ex = repertoire_exercise(rep, PositionPath(to_fen(ChessGame().initial_state), ()), revision=rep.metadata.revision)
                saved_rep = db.save_personal_exercise(rep_ex)
                key_rep = PuzzleKey.personal(saved_rep.exercise_id, saved_rep.revision)

                # 3. Endgame exercise (underpromotion)
                underpromo = next(item for item in LOCAL_ENDGAME_FIXTURES if item.endgame_id == "local-kpk-promotion-underpromo")
                saved_end = db.save_personal_exercise(endgame_exercise(underpromo))
                key_end = PuzzleKey.personal(saved_end.exercise_id, saved_end.revision)

                # 4. Catalog task from demo pack
                demo_puzzle = load_demo_pack().puzzles[0]
                key_cat = PuzzleKey(DEMO_PACK_ID, demo_puzzle.puzzle_id)

                packs = PackLibrary(root / "packs")
                resolver = TrainingCatalog(db, packs)
                now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
                queue = adaptive_queue(resolver, as_of=now, seed=42, limit=10)
                queued_keys = {item.key for item in queue.items}
                self.assertTrue({key_study, key_rep, key_end, key_cat}.issubset(queued_keys))

                tasks = resolver.resolve((key_study, key_rep, key_end, key_cat))
                chain = TrainingChain(
                    "mixed-vi-chain",
                    "chain.mixed",
                    "chain.mixed.goal",
                    (key_study, key_rep, key_end, key_cat),
                    kind=ChainKind.MIXED,
                    selected_at=now,
                )
                db.save_training_chain(chain, tasks)
                with patch.object(UCIEngine, "_send", side_effect=AssertionError("UCI must not run during solving")):
                    session = chain.open(tasks)
                    session.start_next(now)
                    session.current.submit(Move.from_uci("f7f8"))
                    session.finish_current(now + timedelta(seconds=2))
                    checkpoint = session.checkpoint()
                    rev1 = db.save_training_checkpoint(checkpoint, expected_revision=0, hint_stage=0, catalog=tasks)
                    backup = db.backup(root / "backup.sqlite")

            with closing(Database.open(root / "restored.sqlite")) as restored:
                restored.restore(backup)
                restored_cp = restored.load_training_checkpoint(chain.chain_id)
                self.assertIsNotNone(restored_cp)
                tasks2 = TrainingCatalog(restored, PackLibrary(root / "packs")).resolve(chain.tasks)
                with patch.object(UCIEngine, "_send", side_effect=AssertionError("UCI must not run after restore")):
                    resumed = chain.resume(tasks2, restored_cp[0])
                    resumed.start_next(now + timedelta(seconds=10))
                    resumed.current.submit(Move.from_uci("e2e4"))
                    resumed.finish_current(now + timedelta(seconds=12))

                    resumed.start_next(now + timedelta(seconds=13))
                    resumed.current.submit(Move.from_uci("f7f8r"))
                    resumed.finish_current(now + timedelta(seconds=14))

                    resumed.start_next(now + timedelta(seconds=15))
                    cat_solution = tasks2[key_cat].puzzle.solution
                    for idx, move in enumerate(cat_solution):
                        if idx % 2 == 0:
                            resumed.current.submit(move)
                    resumed.finish_current(now + timedelta(seconds=20))
                    restored.save_training_checkpoint(
                        resumed.checkpoint(), expected_revision=rev1, hint_stage=0, catalog=tasks2,
                    )

                stats = learning_statistics(restored.training_attempts())
                self.assertEqual(stats.overall.graded, 4)
                self.assertEqual(stats.overall.solved, 4)
                rev = review_summary(restored.training_attempts(), now=now + timedelta(days=2))
                self.assertEqual(len(rev.now), 4)

                from chess_and_chains.application.study_tools import (
                    bento_points_for_opening_moves,
                    build_study_learning_link,
                    build_study_tree_view,
                )
                from chess_and_chains.chess import ChessGame
                from chess_and_chains.chess.openings import explore_opening_position

                link = build_study_learning_link(saved_end)
                self.assertIsNotNone(link)
                self.assertEqual(link.source_kind, "endgame")
                empty_explorer = explore_opening_position((), PositionPath(to_fen(ChessGame().initial_state), ()))
                self.assertEqual(bento_points_for_opening_moves(empty_explorer), ())
                restored_study = restored.studies.load_game(added[0])
                tree_view = build_study_tree_view(restored_study, restored_study.root.node_id)
                self.assertEqual(tree_view.game_id, restored_study.game_id)
