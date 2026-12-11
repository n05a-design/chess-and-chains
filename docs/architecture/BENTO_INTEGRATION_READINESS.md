# Fachliche Schnittstellen für Glide Bento

**Status: INTEGRIERT / native und fachliche Abnahme teilweise offen · V.0.4.1 · 07.12.2026.** Die Desktop-App verwendet Glide Shell 0.15.0 und Glide Bento 0.5.7 gemäß [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json). Dieser Vertrag beschreibt weiterhin die Tk-freien Fachschnittstellen; frühere Bento-Übernahme- und Upstream-Vergleiche weiter unten sind historische Planung, keine offene Framework-Migration. [Architektur](ARCHITECTURE.md) · [Datenvertrag](DATA_CONTRACTS.md) · [E07-B-Nachweis](../reports/2026-11-30_E07B-glide-integration.md)

| Bereich | Befehle und Daten | Lebensdauer und Fehler |
| --- | --- | --- |
| Spiel | `GameController.new_game`, `resume_game`, `play_human`, `undo`, `redo`, `claim_draw`, `resign`. `GameView` liefert Stellung, legale Züge, Ergebnis, Bot- und Uhrzustand. | Ein Controller pro aktiver Partie. `ChessError` meldet unzulässige Befehle. `shutdown` beendet Worker und Engine. |
| Zeitkontrolle | `GameSetup.time_control`, `toggle_clock`, `adjudicate_timeout`, `ClockReading`. | Die monotone Uhr gehört dem Controller. Darstellung darf `clock_reading` zwischen Zustandsereignissen lesen. |
| Sitzungen und Bibliothek | `GameSessionSnapshot`, `Database.save_session` und `load_session`, `game_summaries`, `load_game`. | Die Datenbank validiert Zugfolge und Sitzungsformat. Die Präsentation unterscheidet Fortsetzen, Wiedergabe und eine neue Partie ab Stellung. |
| Analyse | `AnalysisService.start(AnalysisRequest)`, `AnalysisJob.progress` und `cancel`. `AnalysisProgress` liefert bestätigte Varianten und einen Jobstatus. `Database.analysis_reports` und `load_analysis_report` lesen abgeschlossene Bibliotheksanalysen. | Eine aktive Analyse pro Dienst. Eigener UCI-Prozess. Der Worker validiert die komplette Zugfolge und jede veröffentlichte Variante. |
| Rätsel und Training | `PuzzleSession`, `TrainingSelection`, `TrainingSession`, `summarize_attempts` und `Database.due_puzzle_ids`. `TrainingCheckpoint` sowie `Database.load_training_checkpoint` und `save_training_checkpoint` erhalten die Mattkette. | Aufgabenschlüssel bestehen aus Paket- und Rätsel-ID. Einzelresultate leben in SQLite. Eine Trainingsstellung verweist auf die Ausgangspartie und den Halbzug. |

Die Präsentation ruft Spielbefehle und `poll` auf ihrem Owner-Thread auf. `subscribe` liefert danach eine neue `GameView`. Bot-Aufträge tragen eine Generation und einen Halbzugindex. Ein Partiewechsel, Undo, Redo oder das Anhalten der Uhr invalidiert alte Aufträge. Analyse verwendet eine eigene Auftrags-ID und liefert nur Daten an den aufrufenden Thread. Beim Schließen des Analysedialogs wird der Auftrag abgebrochen. Die bestehende Shell verwaltet Tk-Timer und Fenster. Die nächste Oberfläche rendert Daten und übergibt Benutzereingaben an diese Befehle.

Der Wechsel in die Bibliothekswiedergabe oder Analyse lässt die aktive Partie als Datenquelle verfügbar. Die Bibliotheksanalyse arbeitet mit einer geladenen Kopie. Die Schachdomäne, der Controller, die Rätseldomäne und die Engine-Adapter lassen sich ohne Tk importieren. Der Foundation-Test prüft die Importgrenze statisch. Headless- und native Tests prüfen Spielfortsetzung, Analyse, Zeitgrenzen und Puzzle-Übergänge mit lokalen Testdaten.

Offen bleiben die vollständige fachliche Zuordnung jeder Ansicht und die
Owner-/Native-Sicht- und Barrierefreiheitsabnahme mit den integrierten Bento-
Komponenten. Eine zweite Präsentationsruntime oder Bento-Übernahme ist nicht
mehr geplant.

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

Der aktuelle `main`-CI-Lauf bestand die Windows-, macOS- und Linux-Testjobs.
Das belegt keine native Linux-GUI-Sitzung und keine Owner-Sicht- oder
Barrierefreiheitsabnahme; diese bleiben separat offen.
[Lernsystemvertrag](CONNECTED_LEARNING_CONTRACT.md)

## Historischer Upstream-Abgleich vom 29.11.2026

Der aktuelle Abgleich und die Freigabegrenze stehen in der
[Glide-Übergabe für Auftrag VIII](GLIDE_ECOSYSTEM_HANDOVER.md).
Die folgende Tabelle beschreibt die Quellstände der ursprünglichen DTO-Zuordnung.

| Quelle | Glide-System | Glide Shell | Bento |
| --- | --- | --- | --- |
| Glide `main` `e8eee591`, App 1.0.3 | 1.88 | 0.6.2 | 0.2.0 |
| Entwicklungs-PR #201 `a5662506` | 1.98 | 0.11.0 | 0.4.0 |

Die Versionskonstanten stammen aus den jeweils gepinnten Quellen.
Bento 0.4.0 verlangt mindestens Shell 0.11.0. Chess & Chains bleibt
auf der verwalteten Shell 0.6.2. Die folgenden Zuordnungen beziehen
sich auf die Entwicklungsfassungen der Komponenten.
[Glide main](https://github.com/n05a-design/glide-to-do/tree/e8eee5911bed6b76363b259a9f64296572e93014) ·
[Entwicklungs-PR #201](https://github.com/n05a-design/glide-to-do/pull/201) ·
[Bento-Versionsgrenze](https://github.com/n05a-design/glide-to-do/blob/a5662506b91182d00697811366e12b955429a8f2/01_Repository/Glide/src/glide/glide_bento/__init__.py)

| Connected-Learning-Schnittstelle | Adapter für spätere Bento-Ansicht |
| --- | --- |
| `learning_statistics` → `LearningStatistics`, `ThemeStatistics`, `Performance` | `BentoMetric` für Aktivität und Nenner, `BentoTable` für Themenzeilen und Stichprobenumfang. Balkenwerte als `Series` mit Themen-ID je `Point`. |
| `weakness_profile` → `Weakness` mit Erstaufgaben, Priorität, Begründung und Quote | Priorität als Text oder Badge neben Evidenzumfang. Bei `insufficient-data` eine beschreibende Zeile oder `BentoEmptyState`. Auswahl über `adaptive_queue`, die Schwellen verbleiben in der Fachschicht. |
| `learning_history` und `compare_learning_periods` → `LearningPoint`, `LearningComparison`, `LearningPeriod` | `LineChart` für getrennte Erst- und Wiederholungsquoten, `CalendarHeatmap` für Aktivitätszählungen. UTC-Datum als Punkt-ID, Periode und Nenner als Metadaten. |
| `review_summary` → `ReviewSummary` | `BentoMetric` für jetzt fällige, überfällige und kommende Aufgaben. Fehlende Quellen als eigenständiger Status. Die Präsentation übergibt die Menge verfügbarer Aufgaben an die Fachabfrage. |
| `TrainingSession.view` → `TrainingSessionView`, Checkpoint aus der Datenbank | `ProgressBar` mit Index und Umfang, `BentoActions` für Fortsetzen, Pause und Wiederholungen. Die Ansicht enthält keine Lösung. |
| `Database.personal_exercises`, `adaptive_queue` | `BentoTable` mit Revisionsschlüssel, Kenntnisstand und Auswahlgrund. Anzeige und Befehle bleiben über identische Aufgaben-IDs gekoppelt. |

`None` bleibt ein fehlender Wert. Die Upstream-`Point`-Implementierung
unterscheidet ihn von einer numerischen Null. Eine Aktivität ohne
gewerteten Versuch kann deshalb sichtbar sein, ohne eine Quote
vorzutäuschen. Anteile aus Chess & Chains liegen zwischen 0 und 1.
Der spätere Adapter übernimmt die Prozentdarstellung, lokale Labels
und eine explizite Zeitzone für Kalenderansichten.
[Bento-Datenvertrag](https://github.com/n05a-design/glide-to-do/blob/a5662506b91182d00697811366e12b955429a8f2/01_Repository/Glide/src/glide/glide_bento/data.py) ·
[Diagrammkomponenten](https://github.com/n05a-design/glide-to-do/blob/a5662506b91182d00697811366e12b955429a8f2/01_Repository/Glide/src/glide/glide_bento/charts.py)

## Auftrag VI – Study & Position Tools (`application/study_tools.py`)

| Fach-DTO | Inhalt & Identität | Spätere Bento-Zuordnung |
| --- | --- | --- |
| `PositionEditorView`, `PositionSummary` | Draft-ID/Revision, 64 Felder, Validierungsbefunde | `BentoCard`, Status-Badge, Aktionsleiste |
| `StudyLibrarySummary`, `StudyTreeView`, `StudyNodeView`, `StudyAnalysisView` | Stabile Study-/Game-/Node-IDs, `PositionPath.fingerprint`, gespeicherte Analysen | `BentoTable`, Baum/Zugliste, Bewertungsdiagramm |
| `OpeningExplorerView`, `BentoPointData` | `opening_position_key`, `played_denominator`, `played_share` (`None` bei Nenner 0), getrennte `study_variants` | `BentoTable`, `Series`/`Point` mit erhaltenem `None` |
| `RepertoireGraphView`, `RepertoireSummary` | Gerichteter Positionsgraph mit Zyklen- und Revisionsschutz | Graph-/Baumansicht, Fortschrittskarte |
| `EndgameCollectionView`, `EndgameItemView` | Board-abgeleitete Materialklasse, Evidenzstufe, Lernziel | Filterliste, Evidenz-Badge |
| `StudyLearningLink` | Verknüpfung auf V-`PersonalExercise` mit `ExerciseSource` und Revision | Gemeinsame Trainingskette & Statistik |
