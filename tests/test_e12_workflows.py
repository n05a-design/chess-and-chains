# SPDX-License-Identifier: MPL-2.0
"""End-to-end user workflow regression tests for E12 (F04, F07, F11, F12).

Exercises the real productive ChessApp, embedded Glide workspaces, and SQLite
profile persistence across clean application restarts.
"""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from chess_and_chains.application.learning import TrainingCatalog  # noqa: E402
from chess_and_chains.application.study_tools import build_study_tree_view  # noqa: E402
from chess_and_chains.chess import ChessGame, Color, GameStatus, Move, parse_fen, parse_square, to_fen  # noqa: E402
from chess_and_chains.chess.openings import RepertoireRole, repertoire_exercise  # noqa: E402
from chess_and_chains.chess.position_identity import PositionPath, opening_position_key  # noqa: E402
from chess_and_chains.chess.studies import StudyGame  # noqa: E402
from chess_and_chains.engines.analysis import (  # noqa: E402
    AnalysisConfiguration,
    AnalysisLine,
    AnalysisProgress,
    AnalysisResult,
    Evaluation,
    EvaluationKind,
    JobStatus,
)
from chess_and_chains.puzzles.personal import ExerciseSource, position_mate_exercise  # noqa: E402
from chess_and_chains.puzzles.training import (  # noqa: E402
    AttemptStatus,
    ChainKind,
    PuzzleKey,
    TrainingChain,
    summarize_attempts,
)
from chess_and_chains.storage import DataLayout  # noqa: E402
from chess_and_chains.ui.app import PUZZLE_RATING_RANGES, ChessApp  # noqa: E402
from chess_and_chains.ui.theme import RoundedButton  # noqa: E402
from tk_support import create_root  # noqa: E402


class E12WorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.layout = DataLayout(Path(self.tmp.name) / "data")

    def _open_app(self) -> tuple[object, ChessApp]:
        root = create_root(self)
        app = ChessApp(root, data_layout=self.layout, home_on_start=True, locale="en")
        root.geometry("1280x860")
        root.update_idletasks()
        return root, app

    @staticmethod
    def _close_app(root, app: ChessApp) -> None:
        app.close()
        try:
            if root.winfo_exists():
                root.destroy()
        except Exception:
            pass

    def test_live_studio_and_puzzle_locale_keeps_product_context(self):
        root, app = self._open_app()
        self.addCleanup(self._close_app, root, app)
        root.deiconify()
        app.apply_appearance(locale="de", persist=True)
        graph = app.db.repertoires.create("Round-trip repertoire", Color.WHITE)
        opening = app._desktop.show("openings")
        lab = opening.lab
        lab._load_repertoires(repertoire_id=graph.metadata.repertoire_id)
        lab.rep_picker.current(0)
        lab._select_repertoire()
        lab.source_box.current(3)
        lab.board._request_move(parse_square("e2"), parse_square("e4"))
        route = app.navigation.current
        settings = self.layout.settings.read_bytes()
        app.apply_appearance(locale="en", persist=False)
        self.assertIs(opening.lab, lab)
        self.assertEqual(lab.move_tree.heading("played", "text"), app.t("opening.column_played"))
        self.assertEqual(lab.source_box.get(), app.t("opening.source_repertoire"))
        self.assertEqual(lab.repertoire.metadata.repertoire_id, graph.metadata.repertoire_id)
        self.assertEqual(lab.path.moves, (Move.from_uci("e2e4"),))
        self.assertEqual(app.navigation.current, route)
        self.assertEqual(self.layout.settings.read_bytes(), settings)

        endgame = app._desktop.show("endgames")
        end = endgame.lab
        end._select_fixture(end.tree.get_children()[-1])
        selected = end._selected
        app.revert_appearance_preview()
        self.assertEqual(end.tree.heading("goal", "text"), app.t("endgame.column_goal"))
        self.assertEqual(end._selected, selected)
        self.assertEqual(self.layout.settings.read_bytes(), settings)

        positions = app._desktop.show("positions")
        self.assertEqual(positions.tree.heading("#0", "text"), app.t("editor.name"))
        analysis = app._desktop.show("analysis")
        game = ChessGame()
        game.play_uci("e2e4")
        game.play_uci("e7e5")
        analysis.set_game(game)
        analysis.show_ply(1)
        app.apply_appearance(locale="en", persist=False)
        self.assertEqual(analysis.index, 1)
        self.assertEqual(analysis.move_list.curselection(), (1,))
        self.assertEqual(analysis.move_list.get(0), app.t("replay.start"))
        self.assertEqual(str(analysis.next_button.cget("state")), "normal")
        self.assertEqual(positions.tree.heading("#0", "text"), app.t("editor.name"))
        app.revert_appearance_preview()

        app.open_puzzle_lab()
        puzzle = app.puzzle.puzzle
        theme = puzzle.themes[0]
        theme_index = app._puzzle_themes.index(theme) + 1
        app.puzzle_theme_filter.current(theme_index)
        rating_index = next(i for i, (lower, upper) in enumerate(PUZZLE_RATING_RANGES, 1)
                            if lower <= puzzle.rating and (upper is None or puzzle.rating <= upper))
        app.puzzle_rating_filter.current(rating_index)
        app.puzzle_status_filter.current(1)
        app._apply_puzzle_filters()
        session = app.puzzle
        self.assertIsNotNone(session)
        app._puzzle_hint()
        hints = session.hints_used
        selection = app._puzzle_selection
        app.apply_appearance(locale="en", persist=False)
        self.assertEqual(app.puzzle_status_filter.get(), app.t("puzzle.status_open"))
        self.assertEqual(app.puzzle_theme_filter.get(), app.t.puzzle_theme_label(theme))
        self.assertEqual(app.puzzle_theme_filter.current(), theme_index)
        self.assertEqual(app.puzzle_rating_filter.current(), rating_index)
        self.assertEqual(app.atlas_title_lbl.cget("text"), app.t("puzzle.atlas_title"))
        self.assertTrue(app.puzzle_feedback_text.get().startswith("Hint:"))
        self.assertIs(app.puzzle, session)
        self.assertIs(app._puzzle_selection, selection)
        self.assertEqual(session.hints_used, hints)

    def test_study_library_can_return_from_narrow_editor_without_losing_context(self) -> None:
        root, app = self._open_app()
        self.addCleanup(self._close_app, root, app)
        root.deiconify()
        root.geometry("860x700")
        app.db.studies.create("P1.4")
        workspace = app.open_study_workspace()
        root.update()
        self.assertTrue(workspace.library_pane.winfo_ismapped())
        self.assertFalse(workspace.editor_host.winfo_ismapped())
        right = workspace.winfo_rootx() + workspace.winfo_width()
        self.assertLessEqual(workspace.search_button.winfo_rootx() + workspace.search_button.winfo_width(), right)
        workspace._open_selected()
        root.update()
        self.assertTrue(workspace.editor_host.winfo_ismapped())
        self.assertTrue(workspace.return_to_library.winfo_ismapped())
        self.assertFalse(workspace.library_pane.winfo_ismapped())

        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)

        right = workspace.editor_host.canvas.winfo_rootx() + workspace.editor_host.canvas.winfo_width()
        command_text = app.t("study.analysis_workspace")
        action = next(
            widget for widget in descendants(workspace.editor.frame)
            if isinstance(widget, RoundedButton) and widget.cget("text") == command_text
        )
        self.assertTrue(action.winfo_ismapped())
        self.assertLessEqual(action.winfo_rootx() + action.winfo_width(), right)
        self.assertGreater(int(action.cget("wraplength")), 0)
        study_id = workspace.editor.study.study_id
        workspace.return_to_library.invoke()
        root.update()
        self.assertTrue(workspace.library_pane.winfo_ismapped())
        self.assertEqual(workspace.tree.selection(), (study_id,))
        self.assertEqual(workspace.editor.study.study_id, study_id)
        if root.winfo_screenwidth() >= 1450:
            root.geometry("1450x800")
            root.update()
        else:
            workspace._layout(workspace.SPLIT_MIN_WIDTH)
            root.update_idletasks()
        self.assertTrue(workspace.editor_host.winfo_ismapped())
        self.assertTrue(workspace.library_pane.winfo_ismapped())
        self.assertFalse(workspace.return_to_library.winfo_ismapped())

    def test_f04_repertoire_crud_transpositions_and_restart(self) -> None:
        """F04: Create, edit, transpose, reorder, duplicate, archive, delete, and reload repertoire."""
        root, app = self._open_app()
        try:
            app._open_opening_lab(focus_repertoire=True)
            root.update_idletasks()
            opening_view = app._desktop.view("openings")
            dialog = opening_view.lab

            # 1. Create a White repertoire through the productive UI handler
            with patch("chess_and_chains.ui.opening_dialog.simpledialog.askstring", return_value="Queen's Gambit E12"), \
                    patch("chess_and_chains.ui.opening_dialog.messagebox.askyesno", return_value=False):
                dialog._new_repertoire()
            self.assertIsNotNone(dialog.repertoire)
            rep_id = dialog.repertoire.metadata.repertoire_id
            self.assertEqual(dialog.repertoire.metadata.title, "Queen's Gambit E12")
            self.assertIs(dialog.repertoire.metadata.color, Color.WHITE)

            # 2. Add two move orders that transpose into the exact same position (1.d4 d5 2.c4 == 1.c4 d5 2.d4)
            graph = dialog.repertoire
            start_state = parse_fen(graph.metadata.root_fen)
            graph, edge_d4 = graph.add_move(start_state, Move.from_uci("d2d4"), RepertoireRole.OWN_MAIN, priority=0)
            graph, edge_c4 = graph.add_move(start_state, Move.from_uci("c2c4"), RepertoireRole.OWN_ALT, priority=1)

            after_d4 = PositionPath(graph.metadata.root_fen, (Move.from_uci("d2d4"),)).replay(historical=True).state
            graph, _ = graph.add_move(after_d4, Move.from_uci("d7d5"), RepertoireRole.OPPONENT_EXPECTED, priority=0)
            after_d4_d5 = PositionPath(
                graph.metadata.root_fen, (Move.from_uci("d2d4"), Move.from_uci("d7d5"))
            ).replay(historical=True).state
            graph, _ = graph.add_move(after_d4_d5, Move.from_uci("c2c4"), RepertoireRole.OWN_MAIN, priority=0)

            after_c4 = PositionPath(graph.metadata.root_fen, (Move.from_uci("c2c4"),)).replay(historical=True).state
            graph, _ = graph.add_move(after_c4, Move.from_uci("d7d5"), RepertoireRole.OPPONENT_EXPECTED, priority=0)
            after_c4_d5 = PositionPath(
                graph.metadata.root_fen, (Move.from_uci("c2c4"), Move.from_uci("d7d5"))
            ).replay(historical=True).state
            graph, _ = graph.add_move(after_c4_d5, Move.from_uci("d2d4"), RepertoireRole.OWN_MAIN, priority=0)

            dialog.repertoire = app.db.repertoires.save(graph)
            dialog._load_repertoires(repertoire_id=rep_id)
            dialog._refresh()

            # Verify transposition is detected at the merged target position
            transposed_state = PositionPath(
                graph.metadata.root_fen,
                (Move.from_uci("d2d4"), Move.from_uci("d7d5"), Move.from_uci("c2c4")),
            ).replay(historical=True).state
            self.assertEqual(dialog.repertoire.view(transposed_state).transposition_count, 1)

            # 3. Reorder root sibling priority via UI handler (move c2c4 up above d2d4)
            dialog.source_box.current(dialog._source_filter_ids.index("repertoire"))
            dialog._refresh()
            self.assertEqual(list(dialog.move_tree.get_children()), ["d2d4", "c2c4"])
            dialog.move_tree.selection_set("c2c4")
            dialog._set_selected_priority(-1)
            self.assertEqual(list(dialog.move_tree.get_children()), ["c2c4", "d2d4"])
            self.assertEqual(
                [e.move_uci for e in dialog.repertoire.edges_from(opening_position_key(start_state))],
                ["c2c4", "d2d4"],
            )

            # 4. Also exercise live repertoire training launch from Opening Lab UI
            dialog._train_repertoire()
            root.update_idletasks()
            self.assertEqual(app.active_panel, "puzzles")
            self.assertIsNotNone(app._chain)
            self.assertEqual(app._desktop.current, "board")
            app._pause_learning_chain()
            root.update_idletasks()

            # 5. Return to Opening Lab, duplicate repertoire via UI handler and verify copy
            app._open_opening_lab(focus_repertoire=True, repertoire_id=rep_id)
            root.update_idletasks()
            dialog = app._desktop.view("openings").lab
            dialog._duplicate_repertoire()
            dup_id = dialog.repertoire.metadata.repertoire_id
            self.assertNotEqual(dup_id, rep_id)
            self.assertIn("(Copy)", dialog.repertoire.metadata.title)
            self.assertEqual(len(dialog.repertoire.edges), 6)

            # 6. Delete duplicate via UI handler
            with patch("chess_and_chains.ui.opening_dialog.messagebox.askyesno", return_value=True):
                dialog._delete_repertoire()
            with self.assertRaises(KeyError):
                app.db.repertoires.load(dup_id)

            # 7. Archive original and verify archive filter behavior
            original = app.db.repertoires.load(rep_id)
            archived = app.db.repertoires.archive(original, archived=True)
            self.assertTrue(archived.metadata.archived)
            self.assertEqual(app.db.repertoires.summaries(archived=False), ())
            self.assertEqual([s.repertoire_id for s in app.db.repertoires.summaries(archived=True)], [rep_id])

            # Restore to active before restart verification
            app.db.repertoires.archive(archived, archived=False)
        finally:
            self._close_app(root, app)

        # 8. Clean restart: verify repertoire, edge order, and transposition persist
        root2, app2 = self._open_app()
        try:
            reloaded = app2.db.repertoires.load(rep_id)
            self.assertEqual(reloaded.metadata.title, "Queen's Gambit E12")
            self.assertFalse(reloaded.metadata.archived)
            self.assertEqual(len(reloaded.edges), 6)
            start_key = opening_position_key(parse_fen(reloaded.metadata.root_fen))
            self.assertEqual([e.move_uci for e in reloaded.edges_from(start_key)], ["c2c4", "d2d4"])
        finally:
            self._close_app(root2, app2)

    def test_f07_endgame_lab_play_to_completion_and_save(self) -> None:
        """F07: Select endgame position, play to checkmate and stalemate, save and reload across restart."""
        root, app = self._open_app()
        try:
            app._open_endgame_lab()
            root.update_idletasks()
            endgame_view = app._desktop.view("endgames")
            dialog = endgame_view.lab

            # Verify embedded _add_to_study does not destroy the embedded Endgame Lab workspace
            dialog._select_fixture("local-krk-backrank-mate")
            dialog._add_to_study()
            root.update_idletasks()
            self.assertTrue(dialog.window.winfo_exists())

            # Return to Endgame Lab, select KRK back-rank mate, and launch playable board
            app._open_endgame_lab()
            root.update_idletasks()
            dialog._select_fixture("local-krk-backrank-mate")
            with patch.object(app, "_choose_item", side_effect=[0, 0]):
                dialog._play_selected()
            root.update_idletasks()
            self.assertEqual(app._desktop.current, "board")
            self.assertEqual(to_fen(app.game.state), "6k1/8/6K1/8/8/8/8/R7 w - - 0 1")

            # Play the winning move through the productive board move handler
            app._play_move(Move.from_uci("a1a8"))
            outcome = app.game.outcome()
            self.assertIs(outcome.status, GameStatus.CHECKMATE)
            self.assertIs(outcome.winner, Color.WHITE)

            mate_game_id = app._save_game()
            self.assertIsNotNone(mate_game_id)

            # Also verify an endgame position played through to draw (stalemate: 1. Qe6 stalemates Kh8)
            app._open_endgame_lab()
            root.update_idletasks()
            dialog._select_fixture("local-kqk-stalemate-trap")
            with patch.object(app, "_choose_item", side_effect=[0, 0]), \
                    patch("chess_and_chains.ui.app.messagebox.askyesnocancel", return_value=False):
                dialog._play_selected()
            root.update_idletasks()
            self.assertEqual(app._desktop.current, "board")
            app._play_move(Move.from_uci("f7e6"))
            draw_outcome = app.game.outcome()
            self.assertIs(draw_outcome.status, GameStatus.STALEMATE)
            draw_game_id = app._save_game()
            self.assertIsNotNone(draw_game_id)

            # Also verify curated endgame training launch and completion (tests learning.proof.curated)
            app._open_endgame_lab()
            root.update_idletasks()
            dialog._select_fixture("local-kpk-promotion-underpromo")
            dialog._create_exercise()
            root.update_idletasks()
            self.assertEqual(app._desktop.current, "board")
            self.assertEqual(app.active_panel, "puzzles")
            self.assertEqual(app.puzzle.puzzle.method.value, "curated")
            app._play_move(Move.from_uci("f7f8r"))
            root.update_idletasks()
            self.assertTrue(app.puzzle.solved)
        finally:
            self._close_app(root, app)

        # Clean restart: verify both saved endgames (checkmate and stalemate) reload intact
        root2, app2 = self._open_app()
        try:
            saved = app2.db.load_game(mate_game_id)
            self.assertEqual(saved.result, "1-0")
            self.assertEqual([m.to_uci() for m in saved.moves], ["a1a8"])
            self.assertEqual(saved.initial_fen, "6k1/8/6K1/8/8/8/8/R7 w - - 0 1")

            saved_draw = app2.db.load_game(draw_game_id)
            self.assertEqual(saved_draw.result, "1/2-1/2")
            self.assertEqual([m.to_uci() for m in saved_draw.moves], ["f7e6"])
        finally:
            self._close_app(root2, app2)

    def test_f11_study_analysis_personal_exercise_progress_restart(self) -> None:
        """F11: Study -> Analysis -> Validated Personal Exercise -> Solve -> Restart persistence."""
        root, app = self._open_app()
        try:
            # 1. Create study and add a study game with a forced mate-in-1 position
            study = app.db.studies.create("E12 Tactics Study", "Endgame mate motif", tags=("endgame", "mate"))
            mate_fen = "7k/5Q2/6K1/8/8/8/8/8 w - - 0 1"
            study_game = StudyGame.from_path(PositionPath(mate_fen, ()))
            study, _ = app.db.studies.import_games(study, (study_game,), origin="authored")
            root_node = study_game.root
            node_path = study_game.path(root_node.node_id)

            # 2. Save a local engine analysis result on the study node
            analysis_result = AnalysisResult(
                initial_fen=mate_fen,
                history=(),
                fen=mate_fen,
                turn=Color.WHITE,
                configuration=AnalysisConfiguration(
                    engine_id="stockfish-19",
                    engine_name="Stockfish 19",
                    engine_version="19",
                    options=(),
                    movetime_ms=150,
                    multipv=1,
                    requested_multipv=1,
                    engine_source="bundled",
                    is_mock=False,
                ),
                lines=(
                    AnalysisLine(
                        rank=1,
                        moves=(Move.from_uci("f7g7"),),
                        evaluation=Evaluation(EvaluationKind.MATE, 1),
                        depth=12,
                    ),
                ),
                best_move=Move.from_uci("f7g7"),
                elapsed_ms=25,
            )
            progress = AnalysisProgress(
                job_id="e12-study-analysis",
                status=JobStatus.COMPLETED,
                total=1,
                results=(analysis_result,),
            )
            stored_analysis = app.db.studies.save_analysis(study_game, root_node.node_id, progress)
            tree_view = build_study_tree_view(
                study_game, root_node.node_id, analyses=(stored_analysis,),
            )
            self.assertTrue(tree_view.selected_view.has_analysis)

            # 3. Validate and save PersonalExercise from the study node
            source = ExerciseSource("study", study_game.game_id, root_node.node_id, study.revision)
            exercise = position_mate_exercise(node_path, source)
            self.assertIsNotNone(exercise)
            saved_exercise = app.db.save_personal_exercise(exercise)

            # 4. Launch and solve the personal exercise through the productive training UI
            started = app._start_personal_exercise_training(saved_exercise)
            self.assertTrue(started)
            self.assertIsNotNone(app._chain)
            self.assertEqual(app.active_panel, "puzzles")

            app._play_move(Move.from_uci("f7g7"))
            root.update_idletasks()
            self.assertTrue(app.puzzle.finished)
            self.assertTrue(app.puzzle.solved)

            # Advance/finish chain so completion is persisted
            app._next_puzzle()
            root.update_idletasks()
            attempts = app.db.training_attempts()
            self.assertEqual(len(attempts), 1)
            self.assertIs(attempts[0].status, AttemptStatus.SOLVED)
            chain_id = f"personal:{saved_exercise.puzzle_id}"
            self.assertIn(chain_id, app.db.completed_training_chains())
        finally:
            self._close_app(root, app)

        # 5. Clean restart: verify study, analysis, exercise, attempt, and completion persist
        root2, app2 = self._open_app()
        try:
            reloaded_study = app2.db.studies.get(study.study_id)
            self.assertEqual(reloaded_study.title, "E12 Tactics Study")
            reloaded_game = app2.db.studies.load_game(study_game.game_id)
            analyses = app2.db.studies.analyses(reloaded_game, root_node.node_id)
            self.assertEqual(len(analyses), 1)
            self.assertEqual(analyses[0].result.configuration.engine_name, "Stockfish 19")

            personal_entries = app2.db.personal_exercises()
            self.assertEqual([e.exercise.exercise_id for e in personal_entries], [saved_exercise.exercise_id])

            reloaded_attempts = app2.db.training_attempts()
            self.assertEqual(len(reloaded_attempts), 1)
            summary = summarize_attempts(reloaded_attempts)
            key = PuzzleKey.personal(saved_exercise.exercise_id, saved_exercise.revision)
            self.assertIn(key, summary)
            self.assertEqual(summary[key].solved, 1)
            self.assertIn(chain_id, app2.db.completed_training_chains())
        finally:
            self._close_app(root2, app2)

    def test_f12_repertoire_training_chain_resume_after_restart(self) -> None:
        """F12: Create 2-task repertoire chain, solve task 1, restart app, resume at task 2, complete."""
        root, app = self._open_app()
        chain_id = "repertoire:e12-two-step-resume"
        try:
            # 1. Build a White repertoire with 2 distinct own-move positions
            graph = app.db.repertoires.create("Italian Drill", Color.WHITE)
            root_fen = graph.metadata.root_fen
            path1 = PositionPath(root_fen, ())
            state1 = path1.replay(historical=True).state
            graph, _ = graph.add_move(state1, Move.from_uci("e2e4"), RepertoireRole.OWN_MAIN, priority=0)

            after_e4 = PositionPath(root_fen, (Move.from_uci("e2e4"),)).replay(historical=True).state
            graph, _ = graph.add_move(after_e4, Move.from_uci("e7e5"), RepertoireRole.OPPONENT_EXPECTED, priority=0)

            path2 = PositionPath(root_fen, (Move.from_uci("e2e4"), Move.from_uci("e7e5")))
            state2 = path2.replay(historical=True).state
            graph, _ = graph.add_move(state2, Move.from_uci("g1f3"), RepertoireRole.OWN_MAIN, priority=0)
            graph = app.db.repertoires.save(graph)

            ex1 = repertoire_exercise(graph, path1, revision=graph.metadata.revision)
            ex2 = repertoire_exercise(graph, path2, revision=graph.metadata.revision)
            self.assertIsNotNone(ex1)
            self.assertIsNotNone(ex2)
            saved_ex1 = app.db.save_personal_exercise(ex1)
            saved_ex2 = app.db.save_personal_exercise(ex2)

            key1 = PuzzleKey.personal(saved_ex1.exercise_id, saved_ex1.revision)
            key2 = PuzzleKey.personal(saved_ex2.exercise_id, saved_ex2.revision)
            chain = TrainingChain(
                chain_id=chain_id,
                name_key="Italian Drill",
                goal_key="Recall main repertoire moves",
                tasks=(key1, key2),
                kind=ChainKind.PERSONAL,
            )
            resolver = TrainingCatalog(app.db, app._pack_library)
            app.db.save_training_chain(chain, resolver.resolve(chain.tasks))

            # 2. Activate chain, solve task 1 (1. e4), advance to task 2, persist checkpoint
            self.assertTrue(app._activate_learning_chain(chain))
            session_id_before = app._chain.checkpoint().session_id
            self.assertEqual(len(app._chain.attempts), 0)
            self.assertEqual(app.puzzle_index, 0)

            app._play_move(Move.from_uci("e2e4"))
            root.update_idletasks()
            self.assertTrue(app.puzzle.finished)

            # Advance to task 2 and save checkpoint before closing app
            app._next_puzzle()
            root.update_idletasks()
            self.assertEqual(len(app._chain.attempts), 1)
            self.assertEqual(app.puzzle_index, 1)
            self.assertFalse(app.puzzle.finished)
            self.assertTrue(app._save_mate_chain())
        finally:
            self._close_app(root, app)

        # 3. Clean restart: resume the exact repertoire chain at task 2
        root2, app2 = self._open_app()
        try:
            saved_chains = [c for c in app2.db.training_chains() if c.chain_id == chain_id]
            self.assertEqual(len(saved_chains), 1)
            reloaded_chain = saved_chains[0]

            self.assertTrue(app2._activate_learning_chain(reloaded_chain))
            self.assertEqual(app2._chain.checkpoint().session_id, session_id_before)
            self.assertEqual(len(app2._chain.attempts), 1)
            self.assertEqual(app2.puzzle_index, 1)
            self.assertFalse(app2.puzzle.finished)
            # Confirm we are on position 2 (after 1. e4 e5, White to move)
            self.assertEqual(to_fen(app2.puzzle.state).split()[:2], [
                "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR", "w",
            ])

            # 4. Solve task 2 (2. Nf3) and complete the chain
            app2._play_move(Move.from_uci("g1f3"))
            root2.update_idletasks()
            self.assertTrue(app2.puzzle.finished)
            app2._next_puzzle()
            root2.update_idletasks()

            self.assertIn(chain_id, app2.db.completed_training_chains())
            attempts = app2.db.training_attempts()
            self.assertEqual(len(attempts), 2)
            self.assertTrue(all(a.status is AttemptStatus.SOLVED for a in attempts))
        finally:
            self._close_app(root2, app2)

    def test_close_during_first_start_provisioning_cancels_and_joins_worker(self):
        import threading
        from chess_and_chains.resources.bundled import BundleLookup
        from chess_and_chains.puzzles.pack import PackCancelled

        root, app = self._open_app()
        started = threading.Event()
        observed = []
        worker_threads: list[threading.Thread] = []

        def fake_provision(*_args, cancel_event=None, **_kwargs):
            worker_threads.append(threading.current_thread())
            started.set()
            assert cancel_event is not None
            cancel_event.wait(timeout=5.0)
            observed.append(cancel_event.is_set())
            raise PackCancelled("cancelled during shutdown test")

        with patch("chess_and_chains.ui.app.provision", side_effect=fake_provision):
            fake_bundle = BundleLookup(bundle=object(), searched=())
            app._start_offline_provisioning(fake_bundle, open_pack=True)
            self.assertTrue(started.wait(timeout=3.0))
            app.close()

        self.assertEqual(observed, [True])
        self.assertEqual(len(worker_threads), 1)
        self.assertFalse(worker_threads[0].is_alive())
        self.assertTrue(app._closed)

    def test_mounted_studio_boards_follow_preview_and_rollback(self):
        root, app = self._open_app()
        self.addCleanup(self._close_app, root, app)
        root.geometry("860x700")
        app.apply_theme("light", persist=True)
        light = app.theme.acetate
        boards = [app._desktop.show(area).lab.board for area in ("openings", "endgames")]

        app.apply_theme("dark", persist=False)
        self.assertNotEqual(app.theme.acetate, light)
        for board in boards:
            self.assertEqual(board.cget("background"), app.theme.acetate)

        app.revert_appearance_preview()
        for board in boards:
            self.assertEqual(board.cget("background"), light)

    def test_theme_and_font_switch_settle_header_card_without_errors(self):
        root, app = self._open_app()
        try:
            app.apply_appearance(theme_id="dark", font_scale_choice="large", persist=False)
            root.update_idletasks()
            app.apply_appearance(theme_id="light", font_scale_choice="standard", persist=False)
            root.update_idletasks()
            self.assertEqual(app.t("learning.workspace.title"), "Lerntraining" if app.t.locale == "de" else "Training")
        finally:
            self._close_app(root, app)


if __name__ == "__main__":
    unittest.main()
