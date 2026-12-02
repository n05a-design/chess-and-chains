# Connected Learning

Katalogaufgaben behalten die Identität aus Pack-ID und Rätsel-ID.
Persönliche Übungen verwenden den reservierten Namensraum
`personal:local` und eine aus Kandidat und Lernziel abgeleitete logische
ID mit angehängter Inhaltsrevision. SQLite trennt Revisionen von
Titel, Notiz, Favorit und Archivstatus. Explizites Entfernen blendet
die Aufgabe aus und erhält die historischen Revisionen und Versuche.
Archivierte Aufgaben erscheinen in keiner neuen Auswahl. Gespeicherte
Ketten mit einer nicht verfügbaren Quelle bleiben erhalten.

Für eine Mattübung durchsucht der Chess-Core die Ausgangshistorie bis
zur kürzesten bewiesenen Distanz. Schulungszweige enthalten je
gleichwertigem Erstzug eine geprüfte Verteidigungsvariante. Die
Engine-Methode prüft eine begrenzte MultiPV-Auswahl einschließlich des
historisch gespielten Zugs. Sie führt vergleichbare einzelne
`searchmoves`-Suchen aus und akzeptiert nur exakte Bewertungen. Gleichartige
Centipawn-Werte innerhalb von 25 cp gelten hier als gleichwertig.
Für eine persönliche Fehlerkorrektur verlangt der Centipawn-Vergleich
mindestens 80 cp Abstand. Eine Verteidigungsübung verlangt in V1 ein
vermeidbares Matt. Die Schwellen sind Produktheuristiken. Ungeprüfte
legale Züge bleiben von abgelehnten Zügen unterscheidbar. Die
Validierungsbits sind unabhängig vom Analyse-Cache.

`TrainingChain` persistiert die konkrete Auswahl und ihre Gründe.
`TrainingSession` verwendet denselben Checkpoint- und Lösungsvertrag
für beide Quellen. Eine Kettenrevision mit anderer Auswahl behält
ihren separaten Sitzungsstand. SQLite schreibt Checkpoint und
abgeschlossene Versuche atomar. Der Attempt-Schlüssel verhindert
doppelte Wertung bei erneuter Speicherung.

Opening- und Endgame-Studios speichern geeignete Aufgaben als bestehende
versionierte `PersonalExercise`. Der Einstieg in Repertoiretraining bildet
deren `PuzzleKey.personal` in eine einzelne persönliche `TrainingChain`
(`personal:<puzzle_id>`) ab und verwendet denselben Katalog-, Lösungs- und
Checkpointpfad wie die übrigen persönlichen Aufgaben. Es gibt keine zweite
Wiederholungs- oder Fortschrittspolitik; vorhandene Checkpoints werden über
die normale Chain-Resume-Logik fortgesetzt.

Die Wiederholungspolitik `clean-streak` v1 bleibt bei 1, 3, 7, 14 und
30 Tagen oder einer frühen Wiederholung nach 15 Minuten. Entscheidungs-
und Versuchsdaten sind UTC-basiert. Die Darstellung der Kalendergrenzen
verwendet die Zeitzone des Abfragezeitpunkts. Unterbrechungen und
Überspringen zählen als Aktivität. Für Wiederholungsintervalle und
Lösungsquoten zählen nur bewertete Versuche.

Die adaptive Policy v1 verwendet stabile IDs, Zeitbezug und einen Seed.
Sie priorisiert fällige Aufgaben, neue persönliche Aufgaben,
ausreichend beobachtete Schwerpunktthemen und neue kuratierte Aufgaben.
Die Standardquoten sind 4, 3, 2 und 1. Freie Plätze werden in derselben
Gruppenreihenfolge gefüllt. Filter werden beibehalten. Katalogobjekte
werden erst für die ausgewählten Aufgaben geladen.

Die globale Statistik zählt jeden Versuch einmal. Ein Versuch zählt
in jedem gespeicherten Thema einmal. Erste und weitere Versuche
werden anhand der konkreten Aufgabenrevision unterschieden. Ein
fehlender Nenner oder eine nicht gemessene Dauer bleibt leer.
Ältere Versuche besitzen teilweise keine historischen Themen.
Schwächenmeldungen sind Trainingsheuristiken und berücksichtigen
mindestens fünf unabhängige Aufgaben. Eine hohe Priorität erfordert
mindestens zehn unabhängige Aufgaben und eine niedrige Quote sauberer
Erstlösungen. Die spätere Oberfläche nutzt dieselben Headless-Dienste.
[Bento-Vertrag](BENTO_INTEGRATION_READINESS.md)


Zeitraumvergleiche verwenden zwei gleich lange, vollständig
abgelaufene UTC-Fenster mit exklusiver Obergrenze. Die verfügbare
Vorgeschichte bestimmt, ob ein Versuch ein Erstversuch oder eine
Wiederholung ist. Für die Mindestdatenbasis eines Themas zählen nur
tatsächliche Erstversuche mit diesem historischen Thema. Stichtagsabfragen
zur Fälligkeit verwenden die bis dahin erfassten Versuche.

## Abgrenzung der Chains-Mechaniken

„Chains“ bezeichnet nach dem [Produktbrief](../product/PRODUCT_BRIEF.md) taktische Folgen, Denkketten und Fortschritt. Die dokumentierte Spielmechanik liegt im Lernmodus. Eine kuratierte Mattkette, persönliche Übungen, gemischte Ketten und adaptive Lernwarteschlangen verwenden klassische legale Züge.

| Fachschritt | Vertrag |
| --- | --- |
| Einstieg | Eine stabile Ketten-ID mit Definitionsrevision und geordneten Aufgabenreferenzen. Katalog- und persönliche Aufgaben behalten Herkunft und jeweilige Revision. |
| Voraussetzungen | Der versionierte Kettenstand liefert fällige, erfüllte und fehlende Aufgaben. Abhängigkeiten werden als azyklischer Graph geprüft. Fehlende Quellen bleiben in der Definition sichtbar. |
| Zug und Abschluss | PuzzleSession prüft die legale Lösung mit den für die Aufgabe vorgesehenen Antwortzweigen. TrainingSession führt den Versuch und entscheidet Fortsetzung, Abschluss oder Unterbrechung. |
| Speicherung und Wiederaufnahme | SQLite speichert Checkpoints und bestätigte Versuche atomar. Historie und Quellenstand bleiben nach Abbruch oder Neustart für die Auswertung verfügbar. |
| Rücknahme und Wiedergabe | Partie-Undo/Redo und Replay bleiben bei GameController und ChessGame. Für das Lernen gelten eigener Checkpoint, Versuchshistorie und expliziter Neustart. |
| Datenaustausch | Standard-PGN und FEN tragen die Schachpartie oder Stellung. Ketten- und Lerndaten liegen in den eigenen SQLite-Verträgen und der Profilrücksicherung. |

Ein zusätzliches Regelwerk für eine Chains-Partie ist fachlich offen. Ein konkreter Vorschlag müsste Regelversion, Auslöser, Zustandsübergänge, Spielende, Replay, Speicherformat und Engine-Fähigkeiten festlegen. Die bestehenden Grenzen RulesPort, TrainingSession und ApplicationBus sind Anknüpfungspunkte für eine spätere Freigabe.

## Qualitätsregister für Aufgaben · Auftrag II

Das Importprotokoll hält Eingabehash, Mindest-Rating, akzeptierte Zeilen,
Verteilungen und Beispiele für abgewiesene Zeilen fest. Bewertungsebenen
werden getrennt geführt. Fachliche Doppellösungen sollen nur mit einem
nachvollziehbaren Regel- oder Engine-Nachweis eingestuft werden.

| Befund | Nachweis | Umgang |
| --- | --- | --- |
| Valide Struktur und Lösungskette | Legales FEN, legaler Gegner-Setupzug, vollständige legale Lösung, Rating und Metadaten | In strukturell geprüftes lokales Pack übernehmen. Der pädagogische Befund bleibt separat. |
| Ungültig, doppelt oder fehlerhafte Metadaten | Importgrund wie bad_fen, illegal_move, duplicate_id oder number_out_of_range | In den Abweisungszählern und limitierten Beispiel-IDs erfassen. Korrigierte Eingangsdaten unter neuer Prüfsumme erneut importieren. |
| Mehrdeutig oder mehrere plausible Lösungen | Gegentest mit dokumentierter Stellung, Methode und geprüften Erstzügen | Als Prüfbestand außerhalb des aktiven Lernkatalogs halten, bis ein Redaktionsentscheid vorliegt. |
| Alternative Mattfolge | Katalogaufgaben und regelbewiesene persönliche Mattübungen akzeptieren am letzten Spielerzug ein anderes legales Matt. Bei regelbewiesenen Übungen sind gleich schnelle bewiesene Erstzüge spielbar. | Original, alternative Fortsetzung und geprüfte Gegenwehr dokumentieren. |
| Ungeeignete Bewertung oder pädagogisches Ziel | Ausgewiesene Stichprobe, historische Ratings/Anzahl Spiele, menschliche Sichtung | Befund als Einstufung mit Methode festhalten. Rating nicht aus kurzer Engine-Prüfung umetikettieren. |
| Engine-Prüfung ausstehend | Herkunft und strukturelle Prüfungen verfügbar | Engine-Identität, Suchbudget und Ergebnis separat nachtragen. |

Alternativen und unbearbeitete Qualitätsbefunde verändern bestehende
Trainingsereignisse und Aufgabenrevisionen erst nach einem ausdrücklichen
Ersatzvorgang. Der lokale Fixture-Probelauf akzeptierte sechs von 15 Zeilen
und wies neun Zeilen mit neun verschiedenen strukturellen Gründen ab. Der
Realdatenkatalog 20k bleibt ein gesonderter Abnahmeumfang.

Das lokale [Auditwerkzeug](../../scripts/audit_puzzle_quality.py) meldet
exakte Duplikatgruppen anhand der vollständigen FEN nach dem
Gegner-Setupzug und der gespeicherten Lösung. Zusätzlich gibt es
Gruppen für dieselbe spielbare Stellung und Lösung. Deren Schlüssel
verwendet dieselbe Positionsidentität wie der Produktpack-Builder.
Die Zähler der FEN werden dort ausgeblendet. Die Stichprobe erfasst
weitere legale Mattzüge am letzten Spielerzug. Mit `--prove-mates`
prüft dasselbe Werkzeug markierte Matt-in-zwei- und Matt-in-drei-Aufgaben
offline gegen alle legalen Verteidigungen und mögliche Remisansprüche.
Es protokolliert je gleich schnellem Erstzug eine repräsentative
längste Verteidigung. Ohne abgeschlossenen Beweis bleibt der Befund offen.
Einander widersprechende Matt-Distanztags erhalten einen eigenen
Befund, auch wenn eines außerhalb der Suchgrenze liegt.
Der Lauf ändert weder die Kataloglösung noch die Lernhistorie.
