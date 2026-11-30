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
    POSITIONAL = "positional"
    PAWN_STRUCTURES = "pawn_structures"
    OPENINGS = "openings"
    MIDDLEGAME = "middlegame"
    ENDGAMES = "endgames"
    DECISION_MAKING = "decision_making"
    # Backwards-compatible alias for earlier callers
    STRATEGY = "positional"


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
    typical_mistakes_de: tuple[str, ...] = ()
    typical_mistakes_en: tuple[str, ...] = ()
    learning_goal_de: str = ""
    learning_goal_en: str = ""
    puzzle_themes: tuple[str, ...] = ()
    prerequisites: tuple[str, ...] = ()


_TOPICS: tuple[KnowledgeTopic, ...] = (
    # --- A: BASICS (4) ---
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
        typical_mistakes_de=("Brett falsch herum aufstellen (h1 dunkel).",),
        typical_mistakes_en=("Setting up the board rotated (h1 dark).",),
        learning_goal_de="Jedes Feld und jeden Zug sicher in SAN benennen.",
        learning_goal_en="Name every square and move accurately in SAN.",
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
        typical_mistakes_de=("Turm gegen Leichtfigur ohne Kompensation abgeben (Qualitätsverlust).",),
        typical_mistakes_en=("Giving up a rook for a minor piece without compensation.",),
        learning_goal_de="Vorteilhafte von nachteiligen Abtauschen unterscheiden.",
        learning_goal_en="Distinguish favorable from unfavorable trades.",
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
        typical_mistakes_de=("Rochade zu lange aufschieben bei offenem Zentrum.",),
        typical_mistakes_en=("Delaying castling while the center opens.",),
        learning_goal_de="Königssicherheit frühzeitig durch Rochade herstellen.",
        learning_goal_en="Secure the king early via castling.",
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
        typical_mistakes_de=("Automatische Damenumwandlung in Pattstellungen.",),
        typical_mistakes_en=("Auto-promoting to a queen into stalemate.",),
        learning_goal_de="Sonderzüge regelkonform und taktisch nutzen.",
        learning_goal_en="Apply special pawn rules accurately.",
        puzzle_themes=("promotion", "underPromotion"),
        prerequisites=("basics.board_coordinates",),
    ),
    # --- B: TACTICS (4) ---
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
    # --- C: POSITIONAL (4) ---
    KnowledgeTopic(
        topic_id="positional.center_control",
        category=KnowledgeCategory.POSITIONAL,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Zentrumskontrolle & Raum",
        title_en="Center Control & Space",
        summary_de="Figuren im Zentrum entfalten maximale Reichweite und Flexibilität.",
        summary_en="Pieces in or aimed at the center achieve maximum reach and flexibility.",
        example_fen="rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2",
        facts_de=("Die vier Zentralfelder sind d4, e4, d5, e5.", "Raumvorteil erleichtert das Umgruppieren hinter den eigenen Bauern."),
        facts_en=("The four central squares are d4, e4, d5, e5.", "Space advantage eases maneuvering behind your pawns."),
        prerequisites=("basics.castling_and_safety",),
    ),
    KnowledgeTopic(
        topic_id="positional.open_files",
        category=KnowledgeCategory.POSITIONAL,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Offene Linien & 7. Reihe",
        title_en="Open Files & 7th Rank",
        summary_de="Türme gehören auf offene oder halboffene Linien mit Eindringfeldern auf der 7. Reihe.",
        summary_en="Rooks belong on open or semi-open files targeting the 7th/2nd rank.",
        example_fen="2r3k1/5ppp/8/8/8/8/5PPP/2R3K1 w - - 0 1",
        facts_de=("Verdopple Türme auf der offenen Linie, um die 7. Reihe zu besetzen.", "Ein Turm auf der 7. Reihe greift Bauern an ihrer Basis an."),
        facts_en=("Double rooks on open files to invade the 7th rank.", "A rook on the 7th rank attacks pawns at their base."),
        prerequisites=("positional.center_control",),
    ),
    KnowledgeTopic(
        topic_id="positional.outposts",
        category=KnowledgeCategory.POSITIONAL,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Schwache Felder & Vorposten",
        title_en="Weak Squares & Outposts",
        summary_de="Ein Vorposten ist ein von eigenen Bauern gedecktes Feld, von dem keine gegnerischen Bauern vertreiben können.",
        summary_en="An outpost is a pawn-protected square that cannot be attacked by enemy pawns.",
        example_fen="r1bq1rk1/pp3ppp/2np1n2/2b1p3/2B1P3/2NP1N2/PP3PPP/R1BQ1RK1 w - - 0 9",
        facts_de=("Springer sind besonders starke Besetzer zentraler Vorposten.", "Jeder Bauernzug schwächt dauerhaft die Felder seitlich hinter ihm."),
        facts_en=("Knights excel on central outposts.", "Every pawn advance permanently weakens the squares beside it."),
        prerequisites=("positional.center_control",),
    ),
    KnowledgeTopic(
        topic_id="positional.prophylaxis",
        category=KnowledgeCategory.POSITIONAL,
        difficulty=KnowledgeDifficulty.ADVANCED,
        title_de="Prophylaxe & Zugzwang",
        title_en="Prophylaxis & Zugzwang",
        summary_de="Prophylaxe verhindert den gegnerischen Plan, bevor er entsteht.",
        summary_en="Prophylaxis neutralizes the opponent's plan before it materializes.",
        example_fen="r2q1rk1/ppp2ppp/2np1n2/2b1p1B1/2B1P1b1/2NP1N2/PPP2PPP/R2Q1RK1 w - - 6 8",
        facts_de=("Frage vor jedem eigenen Plan: Was will mein Gegner als Nächstes?", "Kleine Präventivzüge (z. B. h3, a4) können ganze Gegenchancen ersticken."),
        facts_en=("Ask before every plan: What does my opponent want next?", "Small preventive moves (e.g., h3, a4) can shut down counterplay."),
        prerequisites=("positional.outposts",),
    ),
    # --- D: PAWN STRUCTURES (4) ---
    KnowledgeTopic(
        topic_id="pawns.isolated_pawn",
        category=KnowledgeCategory.PAWN_STRUCTURES,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Isolierter Damenbauer (Isolani)",
        title_en="Isolated Queen's Pawn (IQP)",
        summary_de="Ein Bauer ohne Nachbarbauern bietet Aktivität und offene Linien, ist aber im Endspiel anfällig.",
        summary_en="A pawn without neighboring pawns offers activity and open lines, yet becomes vulnerable in endgames.",
        example_fen="r2q1rk1/pp1n1ppp/2pbpn2/3p4/3P4/2NBPN2/PP3PPP/R1BQ1RK1 w - - 0 10",
        facts_de=("Der Verteidiger blockiert das Feld vor dem Isolani (oft d5/d4).", "Der Angreifer sucht Figurenaktivität und Königsangriff im Mittelspiel."),
        facts_en=("The defender blockades the square in front of the IQP.", "The IQP side seeks piece activity and kingside attack in the middlegame."),
        prerequisites=("positional.center_control",),
    ),
    KnowledgeTopic(
        topic_id="pawns.doubled_backward",
        category=KnowledgeCategory.PAWN_STRUCTURES,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Doppel- & rückständige Bauern",
        title_en="Doubled & Backward Pawns",
        summary_de="Doppelbauern können offene Linien für Türme liefern, erschweren aber die Beweglichkeit.",
        summary_en="Doubled pawns can open files for rooks but reduce pawn mobility.",
        example_fen="r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2P2N2/PP1P1PPP/RNBQK2R b KQkq - 0 5",
        facts_de=("Ein rückständiger Bauer steht auf einer halboffenen Linie und kann nicht gedeckt vorrücken.", "Prüfe stets, ob der Doppelbauer durch Abtausch auflösbar ist."),
        facts_en=("A backward pawn sits on a half-open file and cannot advance safely.", "Check whether doubled pawns can be dissolved via a break."),
        prerequisites=("pawns.isolated_pawn",),
    ),
    KnowledgeTopic(
        topic_id="pawns.passed_pawns",
        category=KnowledgeCategory.PAWN_STRUCTURES,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Freibauern & verbundene Freibauern",
        title_en="Passed & Connected Passed Pawns",
        summary_de="Ein Freibauer hat keinen gegnerischen Bauern mehr vor sich oder auf den Nachbarlinien.",
        summary_en="A passed pawn has no enemy pawns ahead of it on its own or adjacent files.",
        example_fen="8/5pk1/6p1/3P4/3K4/8/5PPP/8 w - - 0 1",
        facts_de=("Ein gedeckter Freibauer bindet gegnerische Figuren dauerhaft.", "Zwei verbundene Freibauern schützen sich gegenseitig beim Vormarsch."),
        facts_en=("A protected passed pawn ties down enemy defenders.", "Two connected passed pawns support each other's advance."),
        puzzle_themes=("advancedPawn",),
        prerequisites=("basics.special_moves",),
    ),
    KnowledgeTopic(
        topic_id="pawns.chains_breaks",
        category=KnowledgeCategory.PAWN_STRUCTURES,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Bauernketten & Bauernhebel",
        title_en="Pawn Chains & Pawn Breaks",
        summary_de="Greife eine Bauernkette bevorzugt an ihrer Basis an; Bauernhebel öffnen Linien.",
        summary_en="Attack a pawn chain at its base; pawn breaks open files for pieces.",
        example_fen="rnbqkbnr/pp3ppp/4p3/2ppP3/3P4/8/PPP2PPP/RNBQKBNR w KQkq - 0 4",
        facts_de=("Die Basis ist das hinterste, ungedeckte Glied der Kette.", "Typische Hebel sind c4/c5 oder f4/f5 gegen geschlossene Zentren."),
        facts_en=("The base is the rearmost undefended pawn in the chain.", "Typical breaks include c4/c5 or f4/f5 against closed centers."),
        prerequisites=("positional.center_control",),
    ),
    # --- E: OPENINGS (4) ---
    KnowledgeTopic(
        topic_id="openings.development_principles",
        category=KnowledgeCategory.OPENINGS,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Eröffnungsprinzipien",
        title_en="Opening Principles",
        summary_de="Zentrum besetzen, Leichtfiguren entwickeln, früh rochieren, Dame nicht zu früh exponieren.",
        summary_en="Claim the center, develop minor pieces, castle early, and avoid premature queen sorties.",
        example_fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
        facts_de=("Ziehe jede Figur in der Eröffnung möglichst nur einmal.", "Verbinde die Türme durch Entwickeln aller Leichtfiguren und der Dame."),
        facts_en=("Avoid moving the same piece twice without a concrete reason.", "Connect your rooks by developing all minor pieces and the queen."),
        prerequisites=("basics.castling_and_safety",),
    ),
    KnowledgeTopic(
        topic_id="openings.open_games",
        category=KnowledgeCategory.OPENINGS,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Offene Spiele (1. e4 e5)",
        title_en="Open Games (1. e4 e5)",
        summary_de="Offene Linien und schnelle Entwicklung führen zu direktem Taktik- und Zentrumskampf.",
        summary_en="Open lines and rapid development create direct tactical and central battles.",
        example_fen="r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
        facts_de=("Spanisch (3. Lb5) und Italienisch (3. Lc4) zielen beide auf e5 bzw. f7.", "Frühe Kontrolle von d4 öffnet das Zentrum."),
        facts_en=("Ruy Lopez (3. Bb5) and Italian (3. Bc4) target e5 and f7 respectively.", "Early d4 preparation challenges Black's center."),
        prerequisites=("openings.development_principles",),
    ),
    KnowledgeTopic(
        topic_id="openings.semi_open_games",
        category=KnowledgeCategory.OPENINGS,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Halboffene Spiele (Sizilianisch, Französisch, Caro-Kann)",
        title_en="Semi-Open Games (Sicilian, French, Caro-Kann)",
        summary_de="Schwarz kämpft asymmetrisch um Gegenchancen statt symmetrisch 1...e5 zu spielen.",
        summary_en="Black seeks asymmetrical counterplay rather than mirroring with 1...e5.",
        example_fen="rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq c6 0 2",
        facts_de=("1...c5 bekämpft d4 asymmetrisch und öffnet die c-Linie.", "Caro-Kann (1...c6) und Französisch (1...e6) bereiten ...d5 vor."),
        facts_en=("1...c5 fights d4 asymmetrically and opens the c-file.", "Caro-Kann (1...c6) and French (1...e6) prepare ...d5."),
        prerequisites=("openings.development_principles",),
    ),
    KnowledgeTopic(
        topic_id="openings.closed_games",
        category=KnowledgeCategory.OPENINGS,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Geschlossene Spiele (1. d4 d5 / Indisch)",
        title_en="Closed Games (1. d4 d5 / Indian)",
        summary_de="Langsamerer strategischer Aufbau mit Fokus auf Bauernhebeln wie c4, e4 oder ...c5.",
        summary_en="Slower strategic buildup centered around pawn breaks like c4, e4, or ...c5.",
        example_fen="rnbqkbnr/ppp1pppp/8/3p4/2PP4/8/PP2PPPP/RNBQKBNR b KQkq c3 0 2",
        facts_de=("Im Damengambit (2. c4) greift Weiß sofort das Zentrum d5 an.", "Königsindisch überlässt Weiß zunächst Raum für späteren Königsangriff."),
        facts_en=("In the Queen's Gambit (2. c4), White immediately pressures d5.", "King's Indian concedes space early for a later kingside counterattack."),
        prerequisites=("openings.development_principles", "pawns.chains_breaks"),
    ),
    # --- F: MIDDLEGAME (4) ---
    KnowledgeTopic(
        topic_id="middlegame.candidate_moves",
        category=KnowledgeCategory.MIDDLEGAME,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Kandidatenzüge & Variantenberechnung",
        title_en="Candidate Moves & Calculation",
        summary_de="Sammle zuerst 2–4 Kandidatenzüge, bevor du einzelne Varianten tief berechnest.",
        summary_en="Collect 2–4 candidate moves before calculating lines deeply.",
        example_fen="r2q1rk1/ppp2ppp/2np1n2/2b1p1B1/2B1P1b1/2NP1N2/PPP2PPP/R2Q1RK1 w - - 6 8",
        facts_de=("Prüfe forcierende Züge (Schach, Schlagen, Drohung) immer zuerst.", "Vergiss nicht die stärkste gegnerische Antwort am Ende der Variante."),
        facts_en=("Always check forcing moves (checks, captures, threats) first.", "Never skip the opponent's strongest reply at the end of a line."),
        prerequisites=("tactics.fork", "positional.center_control"),
    ),
    KnowledgeTopic(
        topic_id="middlegame.kingside_attack",
        category=KnowledgeCategory.MIDDLEGAME,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Königsangriff & Linienöffnung",
        title_en="Kingside Attack & Opening Lines",
        summary_de="Ein erfolgreicher Königsangriff braucht Überzahl der Angreifer, offene Linien und sichere eigene Basis.",
        summary_en="A sound kingside attack requires attacker surplus, open lines, and a secure own king.",
        example_fen="r1bq1rk1/ppp2ppp/2n2n2/2b1p3/2B1P3/2NP1N2/PPP2PPP/R1BQ1RK1 w - - 0 8",
        facts_de=("Entgegengesetzte Rochaden führen oft zu beiderseitigen Bauernstürmen.", "Ein geschlossenes Zentrum begünstigt Flügelangriffe."),
        facts_en=("Opposite-side castling often sparks mutual pawn storms.", "A locked center supports flank attacks."),
        puzzle_themes=("kingsideAttack",),
        prerequisites=("middlegame.candidate_moves",),
    ),
    KnowledgeTopic(
        topic_id="middlegame.defense_counterplay",
        category=KnowledgeCategory.MIDDLEGAME,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Verteidigung & aktives Gegenspiel",
        title_en="Defense & Active Counterplay",
        summary_de="Passives Abwarten verliert oft; suche aktives Gegenspiel oder Tausch gefährlicher Angreifer.",
        summary_en="Passive waiting often loses; seek active counterplay or trade dangerous attackers.",
        example_fen="r2q1rk1/1pp2ppp/p1np1n2/2b1p1B1/2B1P3/2NP1N2/PPP2PPP/R2Q1RK1 b - - 0 8",
        facts_de=("Tausche die stärkste Angriffsfigur des Gegners ab.", "Gegenangriff im Zentrum bremst Flügelangriffe aus."),
        facts_en=("Trade off the opponent's most dangerous attacking piece.", "Central counterplay slows down flank attacks."),
        puzzle_themes=("defensiveMove",),
        prerequisites=("middlegame.candidate_moves",),
    ),
    KnowledgeTopic(
        topic_id="middlegame.simplification",
        category=KnowledgeCategory.MIDDLEGAME,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Vereinfachung & Übergang ins Endspiel",
        title_en="Simplification & Endgame Transition",
        summary_de="Mit Material- oder Strukturvorteil vereinfacht der Tausch von Damen und Schwerfiguren die Verwertung.",
        summary_en="With a material or structural edge, trading queens and heavy pieces simplifies conversion.",
        example_fen="2r2rk1/pp3ppp/2n1p3/3p4/3P4/2N1P3/PP3PPP/2R2RK1 w - - 0 16",
        facts_de=("Tausche Figuren, nicht Bauern, wenn du Material voraus bist.", "Bewerte vor dem Damentausch die entstehenden Bauernstruktur-Chancen."),
        facts_en=("Trade pieces, not pawns, when ahead in material.", "Evaluate the resulting pawn endgame before trading queens."),
        prerequisites=("basics.material_values",),
    ),
    # --- G: ENDGAMES (4) ---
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
        prerequisites=("endgames.king_activity_opposition", "positional.open_files"),
    ),
    KnowledgeTopic(
        topic_id="endgames.minor_piece_endgames",
        category=KnowledgeCategory.ENDGAMES,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Ungleichfarbige Läufer & Leichtfiguren",
        title_en="Opposite-Colored Bishops & Minor Pieces",
        summary_de="Ungleichfarbige Läufer erhöhen die Remistendenz im reinen Endspiel, verstärken aber Angriffe mit Schwerfiguren.",
        summary_en="Opposite-colored bishops increase drawing chances in pure endgames, yet sharpen attacks with heavy pieces.",
        example_fen="8/5pk1/8/3B4/8/8/4bPPP/6K1 w - - 0 1",
        facts_de=("Der Verteidiger stellt seine Bauern auf die Farbe des gegnerischen Läufers, wenn nötig zur Blockade auf der eigenen Farbe.", "Springer sind im Endspiel mit Bauern auf nur einem Flügel oft stärker."),
        facts_en=("Opposite-colored bishops allow blockades on one color complex.", "Knights often outperform bishops when pawns are on a single wing."),
        puzzle_themes=("endgame", "bishopEndgame", "knightEndgame"),
        prerequisites=("endgames.king_activity_opposition",),
    ),
    # --- H: DECISION MAKING (4) ---
    KnowledgeTopic(
        topic_id="decision.checks_captures_threats",
        category=KnowledgeCategory.DECISION_MAKING,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Schachgebote, Schlagzüge, Drohungen",
        title_en="Checks, Captures, Threats",
        summary_de="Die systematische Reihenfolge zur Fehlervermeidung und Taktikfindung.",
        summary_en="The systematic checklist to avoid blunders and spot tactics.",
        example_fen="r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4",
        facts_de=("Prüfe in jeder Stellung eigene und gegnerische Schachgebote, Schlagzüge und Drohungen.", "Dieser Dreischritt verhindert die Mehrheit grober Einsteller."),
        facts_en=("Check both sides' checks, captures, and threats in every position.", "This three-step habit prevents the majority of tactical blunders."),
        prerequisites=("tactics.fork",),
    ),
    KnowledgeTopic(
        topic_id="decision.blunder_check",
        category=KnowledgeCategory.DECISION_MAKING,
        difficulty=KnowledgeDifficulty.BEGINNER,
        title_de="Blunder-Check vor der Zugausführung",
        title_en="Pre-Move Blunder Check",
        summary_de="Prüfe vor dem Ziehen, welche Felder oder Figuren der geplante Zug ungedeckt zurücklässt.",
        summary_en="Before playing a move, check which squares or pieces it leaves undefended.",
        example_fen="rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2",
        facts_de=("Jeder Zug öffnet neue Linien und verlässt alte Schutzfelder.", "Achte besonders auf ungedeckte Figuren (LPDO – Loose Pieces Drop Off)."),
        facts_en=("Every move opens new lines and vacates previous defensive posts.", "Watch out for loose, undefended pieces."),
        prerequisites=("decision.checks_captures_threats",),
    ),
    KnowledgeTopic(
        topic_id="decision.time_management",
        category=KnowledgeCategory.DECISION_MAKING,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Zeitmanagement in der Partie",
        title_en="In-Game Time Management",
        summary_de="Investiere Bedenkzeit in kritische Wendepunkte statt in selbstverständliche Züge.",
        summary_en="Invest clock time in critical turning points rather than routine moves.",
        example_fen="r1bq1rk1/ppp2ppp/2np1n2/2b1p3/2B1P3/2NP1N2/PPP2PPP/R1BQ1RK1 w - - 0 8",
        facts_de=("Erkenne kritische Momente: Bauernhebel, Figurenopfer, Übergang ins Endspiel.", "Vermeide Zeitnot durch zügige Reaktion auf forcierte Rückschläge."),
        facts_en=("Spot critical moments: pawn breaks, sacrifices, endgame transitions.", "Save time on forced recaptures to avoid time trouble."),
        prerequisites=("middlegame.candidate_moves",),
    ),
    KnowledgeTopic(
        topic_id="decision.post_game_review",
        category=KnowledgeCategory.DECISION_MAKING,
        difficulty=KnowledgeDifficulty.INTERMEDIATE,
        title_de="Systematische Partienachbereitung",
        title_en="Systematic Post-Game Review",
        summary_de="Analysiere zuerst ohne Engine, identifiziere eigene Denkfehler und prüfe danach mit Stockfish.",
        summary_en="Review without the engine first, identify your thought-process errors, then verify with Stockfish.",
        example_fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        facts_de=("Suche gezielt nach dem ersten kritischen Wendepunkt der Partie.", "Speichere lehrreiche Stellungen als Trainings- oder Studieneintrag."),
        facts_en=("Locate the first critical turning point of the game.", "Save instructive positions as training or study entries."),
        prerequisites=("decision.blunder_check",),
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


def search_topics(
    query: str = "",
    *,
    category: KnowledgeCategory | None = None,
    difficulty: KnowledgeDifficulty | None = None,
) -> tuple[KnowledgeTopic, ...]:
    q = query.strip().casefold()
    out: list[KnowledgeTopic] = []
    for topic in _TOPICS:
        if category is not None and topic.category is not category:
            continue
        if difficulty is not None and topic.difficulty is not difficulty:
            continue
        if q:
            haystack = " ".join((
                topic.topic_id,
                topic.title_de,
                topic.title_en,
                topic.summary_de,
                topic.summary_en,
                " ".join(topic.puzzle_themes),
            )).casefold()
            if q not in haystack:
                continue
        out.append(topic)
    return tuple(out)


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
