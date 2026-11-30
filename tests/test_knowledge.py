"""Tests for deterministic 8-category chess knowledge library."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import unittest

from chess_and_chains.chess import parse_fen
from chess_and_chains.chess.knowledge import (
    KnowledgeCategory,
    KnowledgeDifficulty,
    all_topics,
    get_topic,
    learning_path,
    search_topics,
    topics_by_category,
    topics_for_puzzle_themes,
)


class KnowledgeLibraryTests(unittest.TestCase):
    def test_catalog_integrity_and_valid_fens(self) -> None:
        topics = all_topics()
        self.assertGreaterEqual(len(topics), 32)
        ids = [t.topic_id for t in topics]
        self.assertEqual(len(ids), len(set(ids)))

        for cat in KnowledgeCategory:
            self.assertGreaterEqual(len(topics_by_category(cat)), 4)

        for topic in topics:
            self.assertTrue(topic.title_de.strip())
            self.assertTrue(topic.title_en.strip())
            self.assertTrue(topic.summary_de.strip())
            self.assertTrue(topic.summary_en.strip())
            self.assertTrue(topic.facts_de)
            self.assertTrue(topic.facts_en)
            state = parse_fen(topic.example_fen)
            self.assertIsNotNone(state)
            for prereq in topic.prerequisites:
                self.assertIsNotNone(get_topic(prereq), f"Missing prereq {prereq}")

    def test_learning_path_search_and_theme_lookup(self) -> None:
        path = learning_path()
        seen: set[str] = set()
        for topic in path:
            for prereq in topic.prerequisites:
                self.assertIn(prereq, seen)
            seen.add(topic.topic_id)
        self.assertEqual(len(path), len(all_topics()))

        beginner_path = learning_path(KnowledgeDifficulty.BEGINNER)
        self.assertTrue(all(t.difficulty is KnowledgeDifficulty.BEGINNER for t in beginner_path))

        fork_topics = topics_for_puzzle_themes(["fork"])
        self.assertTrue(any(t.topic_id == "tactics.fork" for t in fork_topics))

        isolani = search_topics("Isolani", category=KnowledgeCategory.PAWN_STRUCTURES)
        self.assertEqual(len(isolani), 1)
        self.assertEqual(isolani[0].topic_id, "pawns.isolated_pawn")


if __name__ == "__main__":
    unittest.main()
