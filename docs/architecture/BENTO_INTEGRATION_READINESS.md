# Fachliche Schnittstellen für Glide Bento

**Status IN_PROGRESS · V.0.3.0 · 27.11.2026.** Die Desktop-App verwendet die bestehende Glide Shell 0.6.2. Das spätere Präsentationssystem kann dieselben fachlichen Operationen aufrufen. [Architektur](ARCHITECTURE.md) · [Datenvertrag](DATA_CONTRACTS.md)

| Bereich | Befehle und Daten | Lebensdauer und Fehler |
| --- | --- | --- |
| Spiel | `GameController.new_game`, `resume_game`, `play_human`, `undo`, `redo`, `claim_draw`, `resign`. `GameView` liefert Stellung, legale Züge, Ergebnis, Bot- und Uhrzustand. | Ein Controller pro aktiver Partie. `ChessError` meldet unzulässige Befehle. `shutdown` beendet Worker und Engine. |
| Zeitkontrolle | `GameSetup.time_control`, `toggle_clock`, `adjudicate_timeout`, `ClockReading`. | Die monotone Uhr gehört dem Controller. Darstellung darf `clock_reading` zwischen Zustandsereignissen lesen. |
| Sitzungen und Bibliothek | `GameSessionSnapshot`, `Database.save_session` und `load_session`, `game_summaries`, `load_game`. | Die Datenbank validiert Zugfolge und Sitzungsformat. Die Präsentation unterscheidet Fortsetzen, Wiedergabe und eine neue Partie ab Stellung. |
| Analyse | `AnalysisService.start(AnalysisRequest)`, `AnalysisJob.progress` und `cancel`. `AnalysisProgress` liefert bestätigte Varianten und einen Jobstatus. `Database.analysis_reports` und `load_analysis_report` lesen abgeschlossene Bibliotheksanalysen. | Eine aktive Analyse pro Dienst. Eigener UCI-Prozess. Der Worker validiert die komplette Zugfolge und jede veröffentlichte Variante. |
| Rätsel und Training | `PuzzleSession`, `TrainingSelection`, `TrainingSession`, `summarize_attempts` und `Database.due_puzzle_ids`. `TrainingCheckpoint` sowie `Database.load_training_checkpoint` und `save_training_checkpoint` erhalten die Mattkette. | Aufgabenschlüssel bestehen aus Paket- und Rätsel-ID. Einzelresultate leben in SQLite. Eine Trainingsstellung verweist auf die Ausgangspartie und den Halbzug. |

Die Präsentation ruft Spielbefehle und `poll` auf ihrem Owner-Thread auf. `subscribe` liefert danach eine neue `GameView`. Bot-Aufträge tragen eine Generation und einen Halbzugindex. Ein Partiewechsel, Undo, Redo oder das Anhalten der Uhr invalidiert alte Aufträge. Analyse verwendet eine eigene Auftrags-ID und liefert nur Daten an den aufrufenden Thread. Beim Schließen des Analysedialogs wird der Auftrag abgebrochen. Die bestehende Shell verwaltet Tk-Timer und Fenster. Die nächste Oberfläche rendert Daten und übergibt Benutzereingaben an diese Befehle.

Der Wechsel in die Bibliothekswiedergabe oder Analyse lässt die aktive Partie als Datenquelle verfügbar. Die Bibliotheksanalyse arbeitet mit einer geladenen Kopie. Die Schachdomäne, der Controller, die Rätseldomäne und die Engine-Adapter lassen sich ohne Tk importieren. Der Foundation-Test prüft die Importgrenze statisch. Headless- und native Tests prüfen Spielfortsetzung, Analyse, Zeitgrenzen und Puzzle-Übergänge mit lokalen Testdaten.

Offen bleiben stabile gemeinsame Ansichtsdaten für Bibliothek, Training und Dashboard, eine Abstraktion der verbleibenden Desktop-Orchestrierung sowie die spätere Abnahme mit Glide Bento.

Auftrag III ergänzt fachliche Schnittstellen außerhalb der Tk-Schicht.
`GameSessionSnapshot` liefert Phase und Engine-Herkunft. `EngineRegistry`
liefert geprüfte Startkonfigurationen. `AnalysisService` liefert fortlaufend
Analyseergebnisse mit Cache-Nachweis und optionaler Vergleichsbewertung.
`Database.analysis_training_candidates()` liefert eigenständige
Trainingskandidaten. Bento kann diese Daten über Anwendungsadapter beziehen.
Die lokale Bedienung verwendet die bestehenden Glide-Dialoge.


Connected Learning erweitert die bestehenden Fachverträge. Ein Adapter
kann die folgenden Abfragen auf dem Besitzerthread der Datenbank
ausführen. Die Ergebnisse enthalten keine Widget-Referenzen.

| Ansicht | Fachlicher Einstieg |
| --- | --- |
| Personal Puzzles | `Database.personal_exercises` mit Revisionsidentität, Kandidatenherkunft und Nachweismethode. `PuzzleSession` spielt die geprüften Zweige offline. |
| Continue Training und Chain Completion | `Database.training_chains`, `load_training_checkpoint`, `completed_training_chains` und `TrainingCatalog.resolve`. `TrainingSession.view()` gibt die aktive Stellung und legalen Züge ohne Lösungspfad aus. |
| Daily Training | `adaptive_queue` liefert Auswahlzeitpunkt, Algorithmusversion, Seed und Gründe je Schlüssel. Die Sitzung bindet die Auswahl in einer dauerhaften Definition. |
| Due Reviews | `review_summary` trennt aktuelle Fälligkeit, Überfälligkeit, lokale Kalendertage und fehlende Aufgaben. |
| Theme Progress und Weakness Overview | `learning_statistics` und `weakness_profile` verwenden dieselbe Versuchshistorie wie die App. |
| Learning History und Training Streak | `learning_history` liefert tägliche Werte sowie leere Tage ohne Erfolgsquote. |
| Recently Analyzed Games | `Database.analysis_reports` und `analysis_training_candidates` liefern die vorhandene Herkunft. |

Der Windows-/Linux-Branchlauf und die spätere visuelle Bento-Abnahme
stehen separat aus. [Lernsystemvertrag](CONNECTED_LEARNING_CONTRACT.md)
