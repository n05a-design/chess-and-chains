# F03/F06 – Ergebnis nach Zeitablauf

**01.01.2027 · KI-gestützt.** Status: IMPLEMENTED und TESTED für den unten
belegten Umfang, nicht INTEGRATED. Branch `claude/project-thread-t7mwpb` ab
`work/product` `eb9dbd9`. Die Owner-Abnahme steht aus.

## Ausgangslage

Nach Art. 6.9 verliert, wessen Zeit abläuft, außer die Gegenseite kann durch
keine legale Zugfolge mehr mattsetzen. Dann ist die Partie remis.
[FIDE-Regelwerk](https://handbook.fide.com/chapter/E012023)
Der Regelkern suchte bisher höchstens drei Halbzüge tief. Fast jede normale
Stellung blieb damit ungeklärt, und die App fragte die Spielenden nach dem
Ergebnis.

## Umsetzung

`decide_mate_possibility` in `src/chess_and_chains/chess/mating.py` verbindet
drei Schritte:

1. **Material (`lacks_mating_material`).** Ein einzelner König, ein einzelner
   Springer gegen ausschließlich Damen und ein einzelner Läufer gegen
   ausschließlich Türme und Damen können nie mattsetzen. Das Ergebnis ist remis.
2. **Gezielte Mattsuche (`find_cooperative_mate`, neu in `chess/helpmate.py`).**
   Beide Seiten arbeiten zusammen. Fünf Gewichtungen untersuchen nacheinander je
   höchstens 300 Stellungen. Eine gefundene Folge legaler Züge bis zum Matt
   belegt den Sieg auf Zeit. Die Gewichte beeinflussen nur die Geschwindigkeit.
   Eine erfolglose Suche belegt nichts.
3. **Bisherige vollständige Suche** über drei Halbzüge. Sie beweist weiterhin
   erzwungene Remisfälle.

Die Mattfolge führt nie durch eine Stellung, in der die Partie nach der
75-Züge-Regel oder fünffacher Wiederholung schon beendet wäre. Bleibt die Frage
offen, entscheiden die Spielenden wie bisher von Hand.

Der Materialbeweis gilt auch bei Aufgabe: Gegen Läufer oder Springer allein
ergibt die Aufgabe mit Turm oder Dame nach Art. 5.1.2 remis statt Niederlage.
Datenformate, gespeicherte Ergebnisse und die Oberfläche ändern sich nicht.

## Wirkung

Künstliche Stellungen, beide Farben, jeweils alte und neue Entscheidung:

| Menge | Fälle | Ungeklärt vorher | Ungeklärt nachher |
| --- | --- | --- | --- |
| Zufällige Eröffnungsphase, bis 40 Halbzüge | 600 | 596 | 0 |
| Gemischte Partien und Endspiele | 1.600 | 1.534 | 14 |

Laufzeit von `decide_mate_possibility` an 2.100 Stellungen im Linux-Container,
vier parallele Prozesse: Median 21 ms, 90 % unter 127 ms, 99 % unter 342 ms,
Höchstwert 968 ms. Die Berechnung läuft einmal je Zeitablauf im
Oberflächen-Thread. Auf langsameren Geräten kann die Anzeige in ungeklärten
Stellungen kurz stehen bleiben. Native Messungen auf Windows und macOS fehlen.

## Prüfung gegen eine unabhängige Implementierung

2.100 Stellungen wurden mit python-chess (`chess` 2.1.0) in einer getrennten
Umgebung verglichen. Die GPL-Bibliothek war ein Wegwerfwerkzeug, ist keine
Abhängigkeit und wurde nicht übernommen.

| Vergleich | Abweichungen |
| --- | --- |
| Legale Züge und Schach | 0 |
| Gefundene Mattfolgen nachgespielt, Endstellung Matt | 0 |
| Als mattunfähig gewertetes Material | 0 |

Eine Stellung war bereits beendet und deshalb ohne Referenzwert unmöglich
gewertet; das Ergebnis stimmt.

Dass das genannte Material nie mattsetzt, prüft
`test_no_checkmate_exists_with_a_lone_minor_against_heavy_pieces` über alle
Königsfelder bis auf Symmetrie. Zusätzlich blieben rund 1,13 Millionen
Zufallsstellungen mit Schach durch eine einzelne Leichtfigur ohne Matt.

## Geänderte Erwartung

`test_illegal_move_does_not_switch_clock_and_deadline_beats_move` erwartete nach
Zeitablauf in der Grundstellung eine offene Partie. Sie ist jetzt automatisch
verloren. Die Entscheidung von Hand prüft
`test_undecided_flag_waits_for_a_manual_result`.

## Grenzen

Ungeklärt bleiben vor allem Endspiele mit sehr wenig Material, etwa zwei
Springer gegen den König (19 von 100 Zufallsstellungen) oder eine einzelne
Leichtfigur gegen einen Randbauern, sowie weitgehend verschlossene Stellungen.
Der Beweis für mehrere gleichfarbige Läufer gegen Schwerfiguren fehlt.

## Prüfläufe

Linux-Container, Python 3.12.3/Tk 8.6 unter Xvfb, künstliche Daten:

| Prüfung | Ergebnis |
| --- | --- |
| `ci_tests.py headless` | 760 Tests, Exitcode 0 |
| `ci_tests.py pytest` | 11 Tests, Exitcode 0 |
| `ci_tests.py gui --group workflows` | 118 Tests, 1 übersprungen, Exitcode 0 |
| `ci_tests.py gui --group integration` | 124 Tests, 1 übersprungen, Exitcode 0 |
| `ci_tests.py gui --group shell` | 139 Tests, Exitcode 0 |
| Ruff, mypy, Struktur-, Link- und Policy-Prüfung | bestanden |

macOS und Windows wurden lokal nicht geprüft.

## Übergabe

Changelog, Agentenübergabe, Berichtsindex, README und Arbeitspaketliste ändert
gerade PR #115. Sie sind hier bewusst unberührt und nach dessen Integration
nachzuziehen. Rollback: Commit zurücknehmen, Nutzerdaten sind nicht betroffen.
