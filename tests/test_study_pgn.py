"""Tests for bounded multi-game study PGN and legal tree editing.

SPDX-License-Identifier: MPL-2.0
"""
import unittest

from chess_and_chains.chess import ChessError, Move, parse_pgn
from chess_and_chains.chess.studies import AnnotationAnchor, StudyAnnotation
from chess_and_chains.chess.study_pgn import PGNLimits, export_study_pgn, parse_study_pgn, study_content_key


FIXTURE = r'''[Event "Übung \"Nord\""]
[Result "*"]
[X_Provenance "lokal \\ PGN"]

{Wurzel [Event "keine Partie"]} 1. {vor e4} e4!? {danach (sicher)}
(1. {Zweig} d4 d5 (1... Nf6 $255) 2. c4) 1... e5 {[%clk 0:04:55] [%echo test]}
2. Nf3 (2. Bc4 ;Kommentare mit } bleiben erhalten
) Nc6 * {nach Resultat}

[Event "Black starts"]
[SetUp "1"]
[FEN "4k3/8/8/8/8/8/p7/4K3 b - - 0 43"]

43... a1=R+ *

1. d4 d5 1/2-1/2
'''


class StudyPGNTests(unittest.TestCase):
    def test_spaced_annotations_in_mainline_and_variations(self):
        for nag, symbol in enumerate(("!", "?", "!!", "??", "!?", "?!"), 1):
            with self.subTest(symbol=symbol):
                preview = parse_study_pgn(f"1. e4 {symbol} (1. d4 {symbol}) e5 *")
                self.assertIsNone(preview.error)
                expected = parse_study_pgn(f"1. e4 ${nag} (1. d4 ${nag}) e5 *")
                self.assertEqual(export_study_pgn(preview.games), export_study_pgn(expected.games))
        for bad in ("!? 1. e4 *", "1. e4 1... ? e5 *", "1. e4 !!! *"):
            self.assertIsNotNone(parse_study_pgn(bad).error)


    def test_multi_game_nested_tree_annotations_and_semantic_roundtrip(self):
        preview = parse_study_pgn(("\ufeff" + FIXTURE).replace("\n", "\r\n").encode("utf-8"))
        self.assertIsNone(preview.error)
        self.assertEqual(len(preview.games), 3)
        study = preview.games[0]
        children = study.children()
        e4, d4 = children[study.root.node_id]
        self.assertEqual((e4.move.to_uci(), d4.move.to_uci()), ("e2e4", "d2d4"))
        d5, nf6 = children[d4.node_id]
        self.assertEqual([node.move.to_uci() for node in children[d5.node_id]], ["c2c4"])
        self.assertEqual(nf6.annotations[0].nag, 255)
        self.assertEqual(e4.annotations[0], StudyAnnotation(AnnotationAnchor.BEFORE, "vor e4"))
        self.assertEqual(e4.annotations[1].nag, 5)
        self.assertEqual(study.root.annotations[-1].anchor, AnnotationAnchor.END)
        self.assertIn("43...", export_study_pgn((preview.games[1],)))
        roundtrip = parse_study_pgn(export_study_pgn(preview.games))
        self.assertIsNone(roundtrip.error)
        self.assertEqual(tuple(map(study_content_key, preview.games)), tuple(map(study_content_key, roundtrip.games)))
        self.assertEqual(dict(roundtrip.games[0].tags)["Event"], 'Übung "Nord"')

    def test_later_invalid_game_has_location_and_keeps_prior_preview(self):
        preview = parse_study_pgn('1. e4 *\n\n1. d4 (1. e5) *')
        self.assertFalse(preview.complete)
        self.assertEqual(len(preview.games), 1)
        self.assertEqual(preview.error.game, 2)
        self.assertEqual(preview.error.token.value, "e5")
        self.assertEqual(preview.error.token.line, 3)
        invalid_header = parse_study_pgn('1. e4 *\n[Event bad]')
        self.assertEqual(len(invalid_header.games), 1)
        self.assertEqual(invalid_header.error.game, 2)

    def test_input_limits_and_cancellation(self):
        for data, limits, text in (
            (b"\xff", PGNLimits(), "decode"),
            ("1. e4 *", PGNLimits(bytes=3), "byte budget"),
            ("1. e4 (1. d4 d5 (1... Nf6)) *", PGNLimits(depth=1), "nested"),
            ("1. e4 e5 *", PGNLimits(nodes_per_game=2), "node limit"),
            ("[SetUp \"1\"]\n*", PGNLimits(), "SetUp"),
            ("[Variant \"Chess960\"]\n*", PGNLimits(), "standard chess"),
            ("1. e4+ *", PGNLimits(), "suffix"),
            ("[Result \"0-1\"]\n1. e4 *", PGNLimits(), "disagree"),
        ):
            with self.subTest(data=data):
                self.assertIn(text, str(parse_study_pgn(data, limits).error))
        self.assertIn("cancelled", str(parse_study_pgn(FIXTURE, cancelled=lambda: True).error))

    def test_tree_editing_changes_mainline_without_changing_node_ids(self):
        game, = parse_study_pgn("1. e4 e5 1-0").games
        e4, e5 = game.mainline()
        edited, c5 = game.insert_line(e4.node_id, (Move.from_uci("c7c5"),))
        self.assertEqual(edited.mainline(), game.mainline())
        again, repeated = edited.insert_line(e4.node_id, (Move.from_uci("c7c5"),))
        self.assertEqual(again, edited)
        self.assertEqual(repeated, c5)
        promoted = edited.move_branch(c5, 0)
        self.assertEqual(promoted.mainline()[-1].node_id, c5)
        self.assertEqual(promoted.original_result, "1-0")
        self.assertEqual(promoted.result, "*")
        removed, parent, count = promoted.remove_branch(e5.node_id)
        self.assertEqual((parent, count), (e4.node_id, 1))
        self.assertEqual(removed.mainline()[-1].node_id, c5)

    def test_legacy_parse_keeps_its_mainline_projection(self):
        legacy = parse_pgn("1. e4 (1. d4 d5) e5 2. Nf3 *")
        game, = parse_study_pgn("1. e4 (1. d4 d5) e5 2. Nf3 *").games
        self.assertEqual(tuple(node.move for node in game.mainline()), legacy.moves)

    def test_insertion_rejects_illegal_move_without_mutating_tree(self):
        game, = parse_study_pgn("1. e4 *").games
        with self.assertRaises(ChessError):
            game.insert_line(game.root.node_id, (Move.from_uci("e7e5"),))
        self.assertEqual(len(game.nodes), 2)


class StudyLibraryTests(unittest.TestCase):
    def test_study_library_atomic_revisions_resume_and_restore(self):
        from contextlib import closing
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from chess_and_chains.storage import Database
        from chess_and_chains.storage.studies import StudyConflict

        with TemporaryDirectory() as folder:
            root = Path(folder)
            with closing(Database.open(root / "db.sqlite")) as database:
                repo = database.studies
                entry = repo.create("Überblick", tags=("Eröffnung",))
                games = parse_study_pgn(FIXTURE).games
                old = entry
                entry, added = repo.import_games(entry, games)
                self.assertEqual(len(added), 3)
                self.assertEqual(repo.get(entry.study_id).node_count, sum(len(game.nodes) for game in games))
                with self.assertRaises(StudyConflict):
                    repo.import_games(old, games)
                entry, repeated = repo.import_games(entry, parse_study_pgn(FIXTURE).games)
                self.assertEqual(repeated, ())
                self.assertEqual(repo.summaries(text="Eröffnung"), (entry,))
                game = repo.load_game(added[0])
                child = game.mainline()[0]
                updated = game.annotate(child.node_id, (StudyAnnotation(AnnotationAnchor.AFTER, "Hinweis"),))
                entry = repo.save_game(entry, updated, child.node_id)
                database.backup(root / "backup.sqlite")
            with closing(Database.open(root / "other.sqlite")) as other:
                other.restore(root / "backup.sqlite")
                restored = other.studies.get(entry.study_id)
                self.assertEqual(restored.selected_node, child.node_id)
                self.assertEqual(other.studies.load_game(added[0]), updated)
                changed, parent, _ = updated.remove_branch(child.node_id)
                after = other.studies.save_game(restored, changed, parent)
                self.assertEqual(after.selected_node, parent)
                self.assertEqual(other.studies.load_game(added[0]), changed)

    def test_board_marks_and_study_game_search(self):
        from contextlib import closing
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from chess_and_chains.chess.annotations import (
            ArrowMark,
            MAX_MARKS_PER_NODE,
            MarkColor,
            SquareMark,
            parse_board_marks,
            update_board_marks,
        )
        from chess_and_chains.storage import Database

        parsed = parse_board_marks("Strong center [%cal Ge2e4,Re4d5,BAD] [%csl Ya1,Bb2,Z9]")
        self.assertEqual(len(parsed.arrows), 2)
        self.assertEqual(parsed.arrows[0], ArrowMark(MarkColor.GREEN, "e2", "e4"))
        self.assertEqual(parsed.squares, (SquareMark(MarkColor.YELLOW, "a1"), SquareMark(MarkColor.BLUE, "b2")))
        self.assertEqual(parsed.malformed, ("BAD", "Z9"))

        updated = update_board_marks(
            "Strong center [%cal Ge2e4] [%clk 0:05:00]",
            (ArrowMark(MarkColor.BLUE, "d2", "d4"),),
            (SquareMark(MarkColor.RED, "f7"),),
        )
        self.assertIn("Strong center", updated)
        self.assertIn("[%clk 0:05:00]", updated)
        self.assertIn("[%cal Bd2d4]", updated)
        self.assertIn("[%csl Rf7]", updated)

        too_many = " ".join(["[%csl Ga1]"] * (MAX_MARKS_PER_NODE + 5))
        bounded = parse_board_marks(too_many)
        self.assertEqual(len(bounded.squares), MAX_MARKS_PER_NODE)
        self.assertEqual(len(bounded.malformed), 5)

        with TemporaryDirectory() as folder:
            with closing(Database.open(Path(folder) / "db.sqlite")) as database:
                repo = database.studies
                s1 = repo.create("Sicilian Study", tags=("e4",))
                s1, _ = repo.import_games(s1, parse_study_pgn(FIXTURE).games)
                s2 = repo.create("Archived Study")
                s2 = repo.update(s2, archived=True)
                s2, _ = repo.import_games(s2, parse_study_pgn("1. d4 d5 1-0").games)
                found = repo.search_games(text="Sicilian")
                self.assertEqual(len(found), 3)
                self.assertEqual(repo.find_game(found[0].game_id), found[0])
                self.assertIsNone(repo.find_game("missing-study-game"))
                self.assertEqual(repo.search_games(result="1-0"), ())
                self.assertEqual(len(repo.search_games(result="1-0", include_archived=True)), 1)
                self.assertEqual(len(repo.search_games(limit=2, offset=1)), 2)
                with self.assertRaises(ValueError):
                    repo.search_games(limit=0)

    def test_notation_cache_returns_copies_and_never_caches_invalid_games(self):
        """Package E: notation() reuses results for identical games only."""
        from dataclasses import replace
        from uuid import UUID

        from chess_and_chains.chess.studies import StudyGame, StudyNode, _cached_notation

        root_id, move_id = str(UUID(int=1)), str(UUID(int=2))
        root = StudyNode(root_id)
        game = StudyGame(str(UUID(int=0)), "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
                         (("Result", "*"),), "*", (root, StudyNode(move_id, root_id, Move.from_uci("e2e4"))), "*")
        first = game.notation()
        first[move_id] = ("x", "tampered")
        self.assertEqual(game.notation(), {move_id: ("1.", "e4")})
        hits = _cached_notation.cache_info().hits
        game.notation()
        self.assertEqual(_cached_notation.cache_info().hits, hits + 1)
        illegal = replace(game, nodes=(root, StudyNode(move_id, root_id, Move.from_uci("e2e5"))))
        for _ in range(2):
            with self.assertRaises(ChessError):
                illegal.notation()
