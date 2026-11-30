"""Deterministic, AI-independent chess knowledge library and learning paths."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class KnowledgeCategory(StrEnum):
    BASICS = "basics"
    TACTICS = "tactics"
    STRATEGY = "strategy"
    ENDGAMES = "endgames"


class KnowledgeDifficulty(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


@dataclass(frozen=True, slots=True)
class KnowledgeTopic:
    topic_id: str
    category: KnowledgeCategory
    difficulty: KnowledgeDifficulty
    title_de: str
    title_en: str
    summary_de: str
    summary_en: str
    example_fen: str
    facts_de: tuple[str, ...]
    facts_en: tuple[str, ...]
    puzzle_themes: tuple[str, ...] = ()
    prerequisites: tuple[str, ...] = ()


_TOPICS: tuple[KnowledgeTopic, ...] = (
    # --- BASICS ---
    KnowledgeTopic(
        topic_id="basics.board_coordinates",
        category=KnowledgeCategory.BASICS,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Schachbrett & Koordinaten",
        title_en="Chessboard & Coordinates",
        summary_de="Das 8x8-Brett besteht aus Linien (a–h) und Reihen (1–8); h1 ist immer ein helles Feld.",
        summary_en="The 8x8 board has files (a–h) and ranks (1–8); h1 is always a light square.",
        example_fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        facts_de=("64 Felder: 32 helle und 32 dunkle.", "SAN-Notation nutzt internationale Figurenbuchstaben K, Q, R, B, N."),
        facts_en=("64 squares: 32 light and 32 dark.", "SAN notation uses international piece letters K, Q, R, B, N."),
    ),
    KnowledgeTopic(
        topic_id="basics.material_values",
        category=KnowledgeCategory.BASICS,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Materialwerte & Tausch",
        title_en="Material Values & Exchanges",
        summary_de="Orientierungswerte: Bauer 1, Springer/Läufer 3, Turm 5, Dame 9.",
        summary_en="Reference values: Pawn 1, Knight/Bishop 3, Rook 5, Queen 9.",
        example_fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
        facts_de=("Der König ist unersetzlich und hat keinen Tauschwert.", "Aktivität kann einen Bauern Unterschied ausgleichen."),
        facts_en=("The king is invaluable and cannot be traded.", "Piece activity can compensate for a pawn."),
        prerequisites=("basics.board_coordinates",),
    ),
    KnowledgeTopic(
        topic_id="basics.castling_and_safety",
        category=KnowledgeCategory.BASICS,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Rochade & Königssicherheit",
        title_en="Castling & King Safety",
        summary_de="Die Rochade bringt den König in Sicherheit und aktiviert einen Turm in einem Zug.",
        summary_en="Castling shelters the king and activates a rook in a single move.",
        example_fen="r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
        facts_de=("Weder König noch beteiligter Turm dürfen vorher gezogen haben.", "Der König darf nicht durch oder ins Schach rochieren."),
        facts_en=("Neither the king nor the castling rook may have moved previously.", "The king cannot castle through or into check."),
        prerequisites=("basics.board_coordinates",),
    ),
    KnowledgeTopic(
        topic_id="basics.special_moves",
        category=KnowledgeCategory.BASICS,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="En passant & Bauernumwandlung",
        title_en="En Passant & Pawn Promotion",
        summary_de="Sonderregeln für Bauern: Schlagen im Vorübergehen und Umwandlung auf der 8./1. Reihe.",
        summary_en="Special pawn rules: capturing en passant and promoting on the 8th/1st rank.",
        example_fen="8/4P1k1/8/8/8/8/6K1/8 w - - 0 1",
        facts_de=("En passant ist nur unmittelbar im nächsten Zug erlaubt.", "Unterverwandlung in Springer, Turm oder Läufer kann Matt oder Patt vermeiden."),
        facts_en=("En passant is legal only on the immediately following move.", "Underpromotion to knight, rook, or bishop can deliver mate or avoid stalemate."),
        puzzle_themes=("promotion", "underPromotion"),
        prerequisites=("basics.board_coordinates",),
    ),
    # --- TACTICS ---
    KnowledgeTopic(
        topic_id="tactics.fork",
        category=KnowledgeCategory.TACTICS,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Gabel (Doppelangriff)",
        title_en="Fork (Double Attack)",
        summary_de="Eine Figur greift gleichzeitig zwei oder mehr gegnerische Ziele an.",
        summary_en="One piece attacks two or more enemy targets simultaneously.",
        example_fen="r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
        facts_de=("Springer sind wegen ihres Sprungmusters besonders häufige Gabelfiguren.", "Auch Bauern und Könige können wirksame Gabeln bilden."),
        facts_en=("Knights are frequent forkers because they jump over pieces.", "Pawns and kings can also execute decisive forks."),
        puzzle_themes=("fork", "doubleAttack"),
        prerequisites=("basics.material_values",),
    ),
    KnowledgeTopic(
        topic_id="tactics.pin",
        category=KnowledgeCategory.TACTICS,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Fesselung",
        title_en="Pin",
        summary_de="Eine angegriffene Figur darf oder sollte nicht ziehen, weil dahinter ein wertvolleres Ziel steht.",
        summary_en="An attacked piece cannot or should not move because a more valuable target sits behind it.",
        example_fen="r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
        facts_de=("Bei einer absoluten Fesselung steht der König dahinter – Wegziehen ist illegal.", "Gefesselte Figuren verlieren ihre Verteidigungskraft."),
        facts_en=("An absolute pin shields the king, making moving the pinned piece illegal.", "Pinned pieces lose their defensive control."),
        puzzle_themes=("pin",),
        prerequisites=("basics.material_values",),
    ),
    KnowledgeTopic(
        topic_id="tactics.skewer",
        category=KnowledgeCategory.TACTICS,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Spieß",
        title_en="Skewer",
        summary_de="Ein Linienangriff auf eine wertvolle Figur, die ausweichen muss und eine Figur dahinter freigibt.",
        summary_en="A line attack against a high-value piece that must move, exposing a piece behind it.",
        example_fen="4q3/4k3/8/8/8/8/4R3/4K3 b - - 0 1",
        facts_de=("Das Gegenstück zur Fesselung: die wertvollere Figur steht vorne.", "Nur Damen, Türme und Läufer können spießen."),
        facts_en=("The inverse of a pin: the more valuable piece is in front.", "Only queens, rooks, and bishops can skewer."),
        puzzle_themes=("skewer",),
        prerequisites=("tactics.pin",),
    ),
    KnowledgeTopic(
        topic_id="tactics.discovered_attack",
        category=KnowledgeCategory.TACTICS,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Abzugsangriff & Abzugsschach",
        title_en="Discovered Attack & Check",
        summary_de="Durch das Wegziehen einer Figur öffnet sich die Angriffslinie einer dahinterstehenden Figur.",
        summary_en="Moving one piece uncovers an attack line from a piece behind it.",
        example_fen="rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2",
        facts_de=("Ein Abzugsschach zwingt zur Abwehr des Schachs und gewinnt oft Material.", "Doppelschach ist nur durch Königszug abwehrbar."),
        facts_en=("A discovered check forces a king response, often winning material elsewhere.", "Double check can only be met by moving the king."),
        puzzle_themes=("discoveredAttack", "doubleCheck"),
        prerequisites=("tactics.fork",),
    ),
    KnowledgeTopic(
        topic_id="tactics.deflection_overloading",
        category=KnowledgeCategory.TACTICS,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Ablenkung & Überlastung",
        title_en="Deflection & Overloading",
        summary_de="Eine Verteidigungsfigur wird von ihrer Aufgabe weggelockt oder mit mehreren Aufgaben überfordert.",
        summary_en="A defender is lured away from its duty or burdened with more tasks than it can hold.",
        example_fen="6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1",
        facts_de=("Prüfe stets, welche Figuren eine kritische Drohung allein decken.", "Opfer zur Ablenkung erzwingen das Verlassen des Schutzfeldes."),
        facts_en=("Always identify pieces carrying sole defensive responsibility.", "Deflection sacrifices force the defender off its post."),
        puzzle_themes=("deflection", "overloadedPiece", "attraction"),
        prerequisites=("tactics.pin",),
    ),
    KnowledgeTopic(
        topic_id="tactics.mate_motifs",
        category=KnowledgeCategory.TACTICS,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Grundreihenmatt & Mattmotive",
        title_en="Back-Rank & Mating Motifs",
        summary_de="Typische Mattbilder wie Grundreihenmatt, Ersticktes Matt und Treppenmatt.",
        summary_en="Classic mating patterns such as back-rank mate, smothered mate, and ladder mate.",
        example_fen="6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1",
        facts_de=("Ein Luftloch (z. B. h3/h6) schützt vor dem Grundreihenmatt.", "Doppelte Türme oder Dame+Turm dominieren offene Linien."),
        facts_en=("Creating luft (e.g., h3/h6) prevents back-rank mates.", "Doubled rooks or queen+rook dominate open files."),
        puzzle_themes=("mate", "mateIn1", "mateIn2", "backRankMate", "smotheredMate"),
        prerequisites=("basics.castling_and_safety",),
    ),
    # --- STRATEGY ---
    KnowledgeTopic(
        topic_id="strategy.center_development",
        category=KnowledgeCategory.STRATEGY,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Zentrum & Entwicklung",
        title_en="Center Control & Development",
        summary_de="Besetze oder kontrolliere das Zentrum und entwickle Leichtfiguren zügig.",
        summary_en="Occupy or control the center and develop minor pieces promptly.",
        example_fen="rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2",
        facts_de=("Ziehe in der Eröffnung jede Figur möglichst nur einmal.", "Frühe Damenausflüge kosten oft Entwicklungszeit."),
        facts_en=("Avoid moving the same piece multiple times in the opening without reason.", "Early queen sorties often lose tempo."),
        prerequisites=("basics.castling_and_safety",),
    ),
    KnowledgeTopic(
        topic_id="strategy.pawn_structure",
        category=KnowledgeCategory.STRATEGY,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Bauernstrukturen & Schwächen",
        title_en="Pawn Structure & Weaknesses",
        summary_de="Bauern können nicht rückwärts ziehen; Doppel-, Isolani- und Freibauern prägen den Plan.",
        summary_en="Pawns cannot move backward; doubled, isolated, and passed pawns shape long-term plans.",
        example_fen="r2q1rk1/ppp2ppp/2np1n2/2b1p1B1/2B1P1b1/2NP1N2/PPP2PPP/R2Q1RK1 w - - 6 8",
        facts_de=("Ein Freibauer bindet gegnerische Figuren an die Blockade.", "Felder vor einem rückständigen Bauern sind ideale Vorposten."),
        facts_en=("A passed pawn ties down enemy pieces to blockade it.", "Squares in front of a backward pawn make ideal outposts."),
        prerequisites=("strategy.center_development",),
    ),
    KnowledgeTopic(
        topic_id="strategy.open_files_activity",
        category=KnowledgeCategory.STRATEGY,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Offene Linien & Figurenaktivität",
        title_en="Open Files & Piece Activity",
        summary_de="Türme gehören auf offene oder halboffene Linien mit Eindringfeldern auf der 7. Reihe.",
        summary_en="Rooks belong on open or semi-open files targeting the 7th/2nd rank.",
        example_fen="2r3k1/5ppp/8/8/8/8/5PPP/2R3K1 w - - 0 1",
        facts_de=("Verdopple Türme auf der offenen Linie, um die 7. Reihe zu besetzen.", "Aktive Türme sind im Endspiel oft einen Bauern wert."),
        facts_en=("Double rooks on open files to invade the 7th rank.", "Active rooks in endgames are often worth a pawn."),
        prerequisites=("strategy.pawn_structure",),
    ),
    # --- ENDGAMES ---
    KnowledgeTopic(
        topic_id="endgames.king_activity_opposition",
        category=KnowledgeCategory.ENDGAMES,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Königsaktivität & Opposition",
        title_en="King Activity & Opposition",
        summary_de="Im Endspiel wird der König zur aktiven Kampffigur; die Opposition entscheidet Bauernendspiele.",
        summary_en="In the endgame the king becomes an active fighter; opposition decides pawn endings.",
        example_fen="8/8/4k3/8/4P3/4K3/8/8 w - - 0 1",
        facts_de=("Direkte Opposition: beide Könige stehen sich mit genau einem Feld Abstand gegenüber.", "Zugzwang zwingt den Gegner, das Schlüsselfeld freizugeben."),
        facts_en=("Direct opposition: kings face each other with one square between them.", "Zugzwang forces the opponent to yield key squares."),
        puzzle_themes=("endgame", "pawnEndgame"),
        prerequisites=("basics.material_values",),
    ),
    KnowledgeTopic(
        topic_id="endgames.square_rule",
        category=KnowledgeCategory.ENDGAMES,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Quadratregel für Freibauern",
        title_en="Rule of the Square",
        summary_de="Erreicht der verteidigende König das Quadrat des Freibauern, hält er ihn ohne Hilfe auf.",
        summary_en="If the defending king can step into the passed pawn's square, it stops the pawn alone.",
        example_fen="8/8/8/P7/8/8/6k1/4K3 w - - 0 1",
        facts_de=("Die Quadratseite entspricht der Entfernung des Bauern zum Umwandlungsfeld.", "Auf der Grundreihe zählt ein möglicher Doppelschritt des Bauern."),
        facts_en=("The square side equals the pawn's distance to its promotion square.", "Account for the pawn's initial two-square advance if still on rank 2/7."),
        puzzle_themes=("endgame", "pawnEndgame"),
        prerequisites=("basics.special_moves",),
    ),
    KnowledgeTopic(
        topic_id="endgames.rook_endgames",
        category=KnowledgeCategory.ENDGAMES,
        difficulty=KnowledgeDifficulty.ADVANCED,
        title_de="Turmendspiele (Lucena & Philidor)",
        title_en="Rook Endgames (Lucena & Philidor)",
        summary_de="Lucena zeigt die Gewinnbrücke mit dem Turm, Philidor die passive Verteidigung auf der 6. Reihe.",
        summary_en="Lucena demonstrates the winning bridge; Philidor shows the 6th-rank drawing defense.",
        example_fen="4k3/8/4P3/8/8/8/4R3/4K3 w - - 0 1",
        facts_de=("Türme gehören hinter den Freibauern – sowohl eigene als auch gegnerische.", "Bei der Philidor-Stellung hält der Verteidiger die 6. Reihe, bis der Bauer vorrückt."),
        facts_en=("Rooks belong behind passed pawns, whether yours or your opponent's.", "In Philidor's defense, hold the 6th rank until the pawn advances, then check from behind."),
        puzzle_themes=("endgame", "rookEndgame"),
        prerequisites=("endgames.king_activity_opposition", "strategy.open_files_activity"),
    ),
)

_BY_ID: dict[str, KnowledgeTopic] = {topic.topic_id: topic for topic in _TOPICS}


def all_topics() -> tuple[KnowledgeTopic, ...]:
    return _TOPICS


def get_topic(topic_id: str) -> KnowledgeTopic | None:
    return _BY_ID.get(topic_id)


def topics_by_category(category: KnowledgeCategory) -> tuple[KnowledgeTopic, ...]:
    return tuple(t for t in _TOPICS if t.category is category)


def topics_for_puzzle_themes(themes: tuple[str, ...] | list[str]) -> tuple[KnowledgeTopic, ...]:
    wanted = {t.casefold() for t in themes if t}
    if not wanted:
        return ()
    return tuple(t for t in _TOPICS if any(pt.casefold() in wanted for pt in t.puzzle_themes))


def learning_path(difficulty: KnowledgeDifficulty | None = None) -> tuple[KnowledgeTopic, ...]:
    """Return topics topologically ordered by prerequisites."""
    candidates = _TOPICS if difficulty is None else tuple(t for t in _TOPICS if t.difficulty is difficulty)
    allowed = {t.topic_id for t in candidates}
    ordered: list[KnowledgeTopic] = []
    visited: set[str] = set()

    def visit(topic: KnowledgeTopic) -> None:
        if topic.topic_id in visited:
            return
        for prereq_id in topic.prerequisites:
            prereq = _BY_ID.get(prereq_id)
            if prereq is not None and prereq.topic_id in allowed:
                visit(prereq)
        visited.add(topic.topic_id)
        ordered.append(topic)

    for item in candidates:
        visit(item)
    return tuple(ordered)
