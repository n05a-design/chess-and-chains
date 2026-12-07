# E12 – Durchgängige Nutzerabläufe F04, F07, F11 und F12 (2026-12-07)

**Status:** `IMPLEMENTED` / `TESTED` (Entwicklungsversion V0.4.1, Zielmeilenstein V0.5.0).

## 1. Geprüfte Abläufe über produktive Einstiegspunkte

Die End-to-End-Suite `tests/test_e12_workflows.py` (registriert unter `GUI_GROUPS["integration"]` in `scripts/ci_tests.py`) startet wiederholt eine echte `ChessApp` gegen eine SQLite-Profildatenbank und schließt sie zwischen den Phasen sauber, um tatsächliche Neustarts zu prüfen:

1. **F04 – Repertoire-CRUD, Zugumstellungen, Priorität, Training & Neustart**
   - Anlage über `OpeningLabDialog._new_repertoire()`, Zug- und Variantenaufnahme über `RepertoireGraph.add_move()` einschließlich Zugumstellung (`1. d4 d5 2. c4` vs. `1. c4 d5 2. d4` → `transposition_count == 1`).
   - Prioritäten-Sortierung per `_set_selected_priority(-1)`, Live-Start des Repertoire-Trainings (`_train_repertoire()`), Duplikation (`_duplicate_repertoire()`), Löschen (`_delete_repertoire()`), Archivierung (`RepertoireRepository.archive()`), saubere Persistenz über App-Neustart.
2. **F07 – Endspielwerkstatt auswählen, bis Matt/Patt ausspielen, Übung starten & speichern**
   - Auswahl realer Endspielpositionen in `EndgameWorkspace`/`EndgameLabDialog`, Übernahme ins Brett (`_play_selected()`), Ausspielen bis Schachmatt (`local-krk-backrank-mate` → `1-0`) und Patt (`local-kqk-stalemate-trap` → `1/2-1/2`) über `_play_move()`, Speichern (`_save_game()`) und Neuladen nach Neustart.
   - Zusätzlicher Start und Lösung einer kuratierten Endspielübung (`local-kpk-promotion-underpromo` → `_create_exercise()`).
3. **F11 – Studie → Engine-Analyse → Validierte persönliche Übung → Lösen → Fortschritt → Neustart**
   - Studie anlegen und Spielbaum importieren (`StudyRepository`), lokales Engine-Analyseergebnis speichern (`save_analysis()`), regelbewiesene persönliche Übung erzeugen (`position_mate_exercise()`), im Trainingsbereich lösen (`_start_personal_exercise_training()` / `_play_move()`), Abschluss der Trainingskette sowie vollständige Persistenz nach App-Neustart verifiziert.
4. **F12 – Repertoire-Trainingskette nach App-Neustart exakt fortsetzen**
   - Mehrteilige Repertoire-Trainingskette (`TrainingChain`) anlegen, Aufgabe 1 (`1. e4`) lösen, Checkpoint speichern, Anwendung schließen, nach Neustart exakten Stand (`session_id`, Aufgabe 2 nach `1. e4 e5`, `puzzle_index == 1`) wiederaufnehmen und Kette mit Aufgabe 2 (`2. Nf3`) abschließen.

## 2. Aufgedeckte und behobene Produktlücken

| Fundstelle | Symptom vor Behebung | Korrektur |
| :--- | :--- | :--- |
| `src/chess_and_chains/ui/app.py` (`_start_editor_game`) | Start einer Partie aus Endspielwerkstatt oder Stellungseditor startete das Spiel verdeckt auf `"board"`, ohne von `"endgames"`/`"positions"` auf die Brettansicht umzuschalten. | `self.show_board()` vor `self.start_game(...)` ergänzt. |
| `src/chess_and_chains/i18n/catalog.py` (`en` & `de`) | `ProofMethod.REPERTOIRE` (`repertoire`) und `ProofMethod.CURATED` (`curated`) fehlten im Übersetzungskatalog; Start eines Repertoire- oder kuratierten Endspieltrainings löste in `_refresh_puzzle()` `KeyError` aus. | `learning.proof.repertoire` und `learning.proof.curated` für Deutsch und Englisch ergänzt. |
| `src/chess_and_chains/ui/endgame_dialog.py` (`_add_to_study`) | „Zur Studie hinzufügen“ rief `self.window.destroy()` auch im eingebetteten `EndgameWorkspace` auf und zerstörte dessen Host-Container vorzeitig. | Guard `if not self.embedded:` ergänzt (konsistent zu `_play_selected` und `_open_in_editor`). |

## 3. Nachweise

Die konkreten Prüfkommandos, Umgebungsdaten und Ergebnisse liegen im zugehörigen PR- und Übergabenachweis dieses Zweigs (`feat/v05-e12-end-to-end-workflows`).
