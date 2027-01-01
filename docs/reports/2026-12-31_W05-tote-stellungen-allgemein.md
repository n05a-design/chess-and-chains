# W05 – Tote Stellungen allgemein

**31.12.2026 · KI-gestützt.** Status: IMPLEMENTED und TESTED für den unten
belegten Umfang, INTEGRATED in `main` seit dem 01.01.2027
([PR #119](https://github.com/n05a-design/chess-and-chains/pull/119), Merge
`9e717130`). Die Owner-Abnahme steht aus.

## Regelfall

Nach Art. 5.2.2 endet eine Partie sofort remis, wenn keine Seite mehr durch
irgendeine legale Zugfolge mattsetzen kann.
[FIDE-Regelwerk](https://handbook.fide.com/chapter/e012023)
Ein falsches Remis würde eine laufende Partie beenden. Deshalb gilt weiterhin:
Der Kern wertet nur, was er beweisen kann. Alles andere bleibt spielbar.

## Umsetzung

Beide Beweise stehen in `src/chess_and_chains/chess/dead_positions.py`.

**Blockierte Stellungen (`blocked_position_is_dead`).** Der Beweis sammelt
Schritt für Schritt alle Felder, die eine Figur je erreichen könnte, und alle
Figuren, die ihr Feld verlassen oder geschlagen werden könnten. Zugreihenfolge,
Fesselungen und Schachgebote bleiben außer Acht. Das kann Möglichkeiten nur
hinzufügen. Was danach unbeweglich ist, bleibt es für immer. Tot ist die
Stellung, wenn es für keinen König ein erreichbares Feld gibt, auf dem er
angegriffen und zugleich jedes Fluchtfeld genommen werden könnte. Eine mögliche
Umwandlung oder ein Rochaderecht beendet den Versuch ohne Beweis. Der Ansatz
entspricht der semistatischen Analyse von Miguel Ambrona,
[A Practical Algorithm for Chess Unwinnability](https://chasolver.org/FUN22-full.pdf)
(FUN 2022). Der Code ist eigenständig geschrieben, fremder Code wurde nicht
übernommen.

Neu erkannt werden damit Sperren mit Springern, Türmen und Damen,
Bauern mit restlichen Tempozügen, Könige, die sich an der Sperre begegnen, und
Läufer, die Schach geben, aber nie mattsetzen können.

**Zugfolgen (`every_line_ends_without_mate`).** Statt vier Halbzügen verfolgt
die Suche jetzt alle legalen Züge über höchstens 128 verschiedene Stellungen,
auch bei freier Zugwahl. Wiederkehrende Stellungen zählen einmal. Bei mehr als
16 legalen Zügen bricht sie ohne Beweis ab.

`mate_possibility` nutzt den ersten Beweis ebenfalls. Bei Aufgabe oder
Zeitablauf in einer solchen Stellung lautet das Ergebnis damit remis.
Gespeicherte Partien und PGN-Dateien werden unverändert wiedergegeben.
Datenformate ändern sich nicht.

## Geänderte Erwartung

`test_bishop_with_a_route_to_give_check_keeps_game_active` erwartete für
`7k/8/1p1p1pBp/pPpPpPpP/P1P1P1P1/8/8/K7 b` eine laufende Partie, weil der alte
Beweis jedes mögliche Schach ausschließen musste. Die Stellung ist tot. Die
vollständige Suche über alle 8.880 erreichbaren Stellungen findet kein Matt. Der
Test heißt jetzt
`test_bishop_check_without_a_possible_mate_does_not_keep_the_game_active`.

## Prüfung gegen falsche Remis

Ein zweites, unabhängig geschriebenes C++-Programm mit eigenem Zuggenerator
(Perft 674.624 und 182.838 auf zwei Referenzstellungen) durchsuchte Stellungen,
die der Kern als tot wertet, über alle erreichbaren Folgestellungen. Das
Programm war ein Wegwerfwerkzeug und liegt nicht im Repository.

| Menge | Als tot gewertet | Vollständig durchsucht | Matt gefunden |
| --- | --- | --- | --- |
| 79.000 Zufallsstellungen (Bauernsperren und figurenarme Eckstellungen) | 809 | 806 | 0 |
| Gezielt veränderte tote Stellungen, 41 % mit en passant | 9.000 | 8.328 | 0 |

Bei den übrigen Stellungen erreichte die Suche ihre Obergrenze, bevor sie
fertig war. Diese 675 Stellungen sind seit dem 01.01.2027 einzeln nachgewiesen,
siehe unten. Die 79.000 Zufallsstellungen wurden außerdem mit dem alten Stand
verglichen: Jede dort als tot erkannte Stellung wird weiterhin erkannt.

Die Fixtures stehen mit Quelle in `tests/test_dead_positions.py`. Eine stammt
aus einer gemeldeten Online-Partie, die übrigen sind eigene Stellungen und durch
die vollständige Suche bestätigt. Vier Gegenbeispiele mit nachgewiesenem Matt
sichern die andere Richtung ab.

### Nachweis der 675 offenen Stellungen (01.01.2027)

Ein falsches Remis ist hier der einzige schwere Fehler. Statt die Suche nur zu
verlängern, wurde der Beweis selbst geprüft.

**Warum der Beweis trägt.** Er ordnet jeder Figur eine Menge von Feldern zu.
Die Anfangsstellung liegt in diesen Mengen. Kein einzelner Zug führt aus ihnen
heraus, gleichgültig wo die anderen Figuren in ihren Mengen stehen. Damit liegt
jede erreichbare Stellung darin. Lässt dann kein Königsfeld ein Matt zu, gibt es
keines.

**Maschinelle Prüfung.** Für jede Stellung wurden die Mengen aus dem Kern
ausgegeben. Ein getrennt geschriebenes C++-Programm prüfte Anfang,
Abgeschlossenheit unter allen Zügen einschließlich en passant und das Fehlen
eines Mattfelds. Es verwendet keinen Produktcode und hat keine Obergrenze.

| Menge | Ergebnis |
| --- | --- |
| 672 der 675 Stellungen | Mengen vollständig bestätigt |
| 3 der 675 Stellungen (erzwungener Schlag, danach Läufer gegen Läufer) | vollständig durchsucht, je 6.242.373 Stellungen, kein Matt |
| Alle 9.715 über Bauernsperren als tot gewerteten Stellungen, auch die 672 | Mengen vollständig bestätigt |
| Gegenprobe: 9.715 Nachweise mit je einem entfernten Feld | alle abgelehnt |
| Gegenprobe: 1.011 Stellungen, die der Kern nicht als tot wertet | alle abgelehnt, Matt nicht ausgeschlossen |

Die übrigen 94 der 9.809 Stellungen entscheidet die Zugfolgensuche. Alle 94 sind
vollständig durchsucht. Damit ist keine als tot gewertete Stellung der Stichprobe
mehr ungeprüft. Das gilt für diese Stichprobe und den beschriebenen Beweis, nicht
für künftige Änderungen am Kern.

## Laufzeit

`ChessGame.outcome()`, Linux, Python 3.13, Bestwert aus fünf Läufen:

| Stellung | Vorher | Nachher |
| --- | --- | --- |
| Grundstellung mit Rochaderechten | 0,09 ms | 0,2 ms |
| Mittelspiel nach Rochade | 0,13 ms | 0,9 ms |
| König und Bauer je Seite | 0,05 ms | 3,7 ms |
| Geschlossene Bauernsperre | 0,05 ms | 0,2 ms |

## Grenzen

Unerkannt bleiben tote Stellungen, wenn ein Bauer rechnerisch noch umwandeln
könnte, wenn Rochaderechte bestehen, wenn das Matt nur an der Zugfolge oder am
Zusammenspiel mehrerer Figuren scheitert oder wenn die Zugfolge das Suchbudget
übersteigt. Die Partie läuft dann weiter und endet wie bisher durch
Vereinbarung, Wiederholung oder die 50- und 75-Züge-Regel.

## Prüfläufe

Linux-Container, Python 3.12.3/Tk 8.6 unter Xvfb, künstliche Daten:

| Prüfung | Ergebnis |
| --- | --- |
| `ci_tests.py headless` | 753 Tests, Exitcode 0 |
| `ci_tests.py pytest` | 11 Tests, Exitcode 0 |
| `ci_tests.py gui --group workflows` | 118 Tests, 1 übersprungen, Exitcode 0 |
| `ci_tests.py gui --group integration` | 124 Tests, 1 übersprungen, Exitcode 0 |
| `ci_tests.py gui --group shell` | 139 Tests, 1 Fehler, Exitcode 1 |
| Ruff, mypy, Struktur-, Link- und Policy-Prüfung | bestanden |

Der Fehler in der Shell-Gruppe
(`test_19_agent_bootstrap_skills_and_20_design_contract_layouts`) tritt auf der
unveränderten Basis `ade0b4e` ebenso auf. Der Test prüft einen Skill-Link samt
Sprungmarke als Dateipfad. Die Korrektur `0811bef` aus `work/product` ist
eingebunden, der Test besteht damit. macOS und Windows wurden lokal nicht geprüft.

## Übergabe

Die Änderung ist über PR #117 und PR #119 in `main`. Rollback: Commit
zurücknehmen, Nutzerdaten sind nicht betroffen.
