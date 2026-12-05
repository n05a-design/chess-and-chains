# Audit – Code-Basis und Optimierungsmöglichkeiten (05.12.2026)

**Status:** TESTED (Messungen) · PROPOSED (Empfehlungen). Keine Owner-Entscheidung vorweggenommen.
**Basis:** `main` @ `5c23d5a` (nach PR #51), Nachträge bis `d82ef33` (PR #54).
**Umgebung:** Linux-Container, Python 3.12.3, Tk 8.6 unter Xvfb, künstliche Daten. Nicht geprüft: macOS/Windows nativ, Tk 9, Bundles, physische Bedienung.
**KI-Unterstützung:** Claude Code (Opus 5.5). Menschliche Prüfung für Priorisierung und Produktentscheidungen erforderlich.

## 1. Ergebnis in Kürze

- Die Codebasis ist gesund: 459 Headless- und 199 GUI-Tests grün, keine Laufzeitabhängigkeiten, Policy-/Link-/Glide-Prüfungen grün, Fachkern ohne Tk.
- **Zwei echte Absturzfehler** gefunden und behoben (PR #54, gemergt): fehlender `simpledialog`-Import (Lernstatistik → „Zeitraum & Filter“) und fehlender `JobStatus`-Import (Studie → Analyse mit gespeicherter Analyse). Beide waren durch keinen Test abgedeckt.
- **Größte strukturelle Schuld:** `ui/app.py` mit 6.307 Zeilen (God-Class `ChessApp`), dazu `glide_views.py` (1.916) und `theme.py` (1.828). Dort sitzen 200 der 513 mypy-Befunde.
- **Größter schneller Gewinn:** ein Lint-Gate (`ruff --select F`) in CI hätte beide Abstürze verhindert.

## 2. Messwerte (Baseline)

| Bereich | Messung | Befehl |
| --- | --- | --- |
| Headless-Suite | 459 Tests, 3.298 Subtests, 94–100 s | `python scripts/ci_tests.py headless` |
| GUI core | 86 Tests (1 skip), 48 s | `xvfb-run -a python scripts/ci_tests.py gui --group core` |
| GUI integration | 113 Tests, 116 s | `… gui --group integration` |
| Import `chess_and_chains.ui.app` | ~256 ms kumulativ | `python -X importtime -c "import chess_and_chains.ui.app"` |
| Ruff (F, B, UP, SIM, PERF, RUF) | 552 Befunde, davon 86 ungenutzte Importe, 88 überflüssige `noqa` | `ruff check --select … src/chess_and_chains app scripts tests` |
| Ruff F821 (undefinierte Namen) | 2 echte Fehler (behoben), 3 Fehlalarme (`del` + Lambda, Test-Closure) | `ruff check --select F821` |
| mypy (`--ignore-missing-imports`) | 513 Befunde; Fachkern (chess, game, engines, puzzles, storage, application, ai) ≈ 86 | `MYPYPATH=src mypy -p chess_and_chains` |
| vulture (≥ 60 %) | 229 Kandidaten, überwiegend Datenklassenfelder/Enums; echte Kandidaten s. 3.2 | `vulture src/chess_and_chains --min-confidence 60` |

Langsamste Headless-Tests: `test_brand_assets` 2 × 15 s (identisches Rendering doppelt, behoben in PR #58), `test_library_sweep_finds_10000_metadata_entries…` 15 s, Perft-Referenzen 4–5 s je Test.
Langsamste GUI-Tests: `test_study_tree_shows_more_than_previous_display_limit` 25,6 s, `test_logo_roles_signet_follows_theme…` 12,9 s.

## 3. Befunde

### 3.1 Korrektheit

| ID | Befund | Stand |
| --- | --- | --- |
| A01 | `ui/app.py`: `simpledialog` nicht importiert → `NameError` bei „Zeitraum & Filter“; Prompt hart englisch | behoben, PR #54 |
| A02 | `ui/glide_views.py`: `JobStatus` nicht importiert → `NameError` in `set_study_position(progress=…)` | behoben, PR #54 |
| A03 | `ai/lm_studio.py`: unerreichbarer Doppel-`except` für `LMStudioSecurityError` | behoben, PR #54 |
| A04 | `engines/analysis.py:477`: Closure `receive` bindet Schleifenvariable `root_move`; wird synchron in derselben Iteration genutzt, daher aktuell korrekt, aber fragil | offen, Default-Argument binden |
| A05 | `tests/test_regression_audit.py:64`: `CapturedGroup`, `Piece`, `PieceType` doppelt importiert | offen, Lint-PR |
| A06 | Fachkern-mypy: `to_san`/`parse_san` erwarten `ChessRules`, Aufrufer übergeben `RulesPort` (6 Stellen); `Optional`-Narrowing in `study_pgn`, `studies`, `personal`, `uci.py:481` | offen, Typisierungs-PR |

### 3.2 Toter Code (Kandidaten, vor Entfernung prüfen)

Ohne Aufrufer in `src`, `app`, `scripts`, `tests`: `ChessApp._sheet`, `ChessApp._bind_button_hover`, `viewmodels.ActionState`, `viewmodels.JobView`, `puzzles.session.is_game_over`, `openings.opponent_replies_at`, `board.set_artwork`, `dropdown.set_options`, `branding.tinted_signet_svg`, `lm_studio.load_model`/`download_status`. 19 ungenutzte Importe allein in `ui/app.py` (u. a. `compare_learning_periods`, `apply_listbox_theme`, fünf Theme-Konstanten).

### 3.3 Duplikate

- `_style_listbox_from_ttk` identisch in `ui/text_board.py` und `ui/replay.py` → in `ui/theme.py` zusammenführen.
- `_now()` dreifach in `storage/` (`database.py` mit Sekunden-, `studies.py`/`openings.py` mit Mikrosekundenauflösung). Bewusst unterschiedlich? Wenn ja, benennen; sonst ein Helfer in `storage/`.
- `simpledialog.askstring/askinteger` an 15 Stellen statt eines Glide-`modal_session`-Eingabedialogs (Design-, Fokus- und Theme-Bruch gegenüber den übrigen Dialogen).

### 3.4 Architektur

- `ChessApp` (6.307 Zeilen) bündelt Spiel, Rätsel, Lernstatistik, Studien, Einstellungen, Menüs und Dialogorchestrierung. Empfehlung: schrittweise Presenter je Bereich (`LearningPresenter`, `PuzzlePresenter`, …) im `application`-Layer, die UI-frei testbar sind; `ChessApp` nur noch Verdrahtung. Jeder Schritt ein eigener PR mit unveränderten GUI-Tests.
- `ai/lm_studio.py` lädt `http.client` beim App-Start mit (über `ui/analysis_dialog` → `ai.models`). Lazy-Import der KI-Schicht spart Startzeit und macht die Offline-Grenze sichtbarer.
- `GameController` als einzige Undo-Quelle ist sauber eingehalten; Fachkern ohne Tk bestätigt (`check_policy.py`).

### 3.5 Engine-Anbindung

- Analyse startet pro Auftrag einen neuen UCI-Prozess (`engines/analysis.py:341`) mit festen `Threads=1`, `Hash=16`. Für Stockfish 19 mit NNUE bedeutet das spürbare Startkosten pro Analyse und schwache Tiefe auf Mehrkernrechnern. Vorschlag: Einstellung „Analyse-Ressourcen“ (Threads ≤ `os.cpu_count() - 1`, Hash 64–256 MB) und Wiederverwendung eines Analyseprozesses mit `ucinewgame`. Owner-Entscheidung, da Ressourcenverbrauch und Determinismus betroffen.
- Lesethread + begrenzte Queue in `uci.py` ist robust (Timeouts, Abbruch, Neustart getestet).

### 3.6 Tests und CI

- CI läuft auf `push` **und** `pull_request` für jeden Branch: 20 Jobs je Ereignis, bei PR-Branches doppelt. `push` auf `main` beschränken halbiert die CI-Minuten ohne Abdeckungsverlust.
- `build_brand_assets.build()` lief pro Headless-Job zweimal (zwei Tests), zusätzlich einmal im Foundation-Job (`--check`). PR #58 reduziert die Tests auf ein Rendering pro Testprozess.
- Kein Lint-/Typ-Gate in CI. Vorschlag: `ruff check --select F,E9` als Pflicht (null Befunde nach Bereinigung), mypy für den Fachkern als zweiter Schritt.
- GUI-Ausreißer: `test_study_tree_shows_more_than_previous_display_limit` (25,6 s) – Datensatzgröße oder Tree-Befüllung prüfen; ggf. ist das auch ein reales Performanceproblem im Studienbaum.
- Keine Coverage-Messung. `coverage run` einmalig ausführen, um ungetestete UI-Pfade wie A01/A02 systematisch zu finden.

### 3.7 Abhängigkeiten

Keine Laufzeitabhängigkeiten (stdlib + Tk). pytest als Dev-Extra kommt mit PR #56. Workflow-Actions sind per SHA gepinnt, Dependabot ist konfiguriert. Kein Handlungsbedarf.

### 3.8 Accessibility

- Tk-Canvas-Brett ist für Screenreader unsichtbar; „Brett als Text“ (W10) ist der vorhandene Ersatz. Empfehlung: Zugtext-Ankündigung nach jedem Zug in einer Live-Statuszeile, die per Tastatur erreichbar ist.
- `simpledialog`-Eingaben (3.3) erben weder Theme noch Skalierung; Kontrast im Dunkelmodus und Schriftskalierung dort prüfen.
- Englische Restliterale in Prompts: `"Q / R / B / N"`, `"MultiPV"`, `"0–255"` (Studieneditor) – fachlich vertretbar, aber für DE-Nutzer prüfen.

### 3.9 Produktideen (für den Backlog, keine Umsetzung ohne Owner)

1. Rätsel des Tages / Tagesziel (teilweise in PR #55 als Prototyp).
2. Fehleranalyse eigener Partien → automatisch persönliche Rätsel (Grundlage vorhanden: `puzzles/personal.py`, Mattbeweis).
3. Eröffnungstrainer mit Spaced Repetition auf Repertoire-Basis (Repertoire und Wiederholtraining existieren getrennt).
4. Analyse-Ressourcenprofil (3.5) als sichtbare Einstellung „Schnell / Gründlich“.
5. PGN-Massenimport mit Fortschrittsanzeige und Duplikaterkennung für die Bibliothek.

## 4. Priorisierte Maßnahmen

| Rang | Maßnahme | Nutzen | Aufwand | Risiko | Stand |
| --- | --- | --- | --- | --- | --- |
| 1 | Absturzfehler A01–A03 | hoch | S | gering | erledigt (#54) |
| 2 | Lint-Bereinigung F401/F811/RUF100 + `ruff --select F,E9` als CI-Gate | hoch | S | gering | vorgeschlagen |
| 3 | CI `push` nur auf `main` | mittel (CI-Minuten −50 %) | S | gering | Owner-Freigabe (Workflow-Policy) |
| 4 | Brand-Asset-Tests einmal rendern | mittel (−15 s je Headless-Job) | S | gering | PR #58 |
| 5 | Fachkern-Typisierung (A06), mypy-Gate für `chess`, `game`, `engines`, `puzzles` | mittel | M | gering | vorgeschlagen |
| 6 | Duplikate 3.3 zusammenführen, toter Code 3.2 entfernen | mittel | S–M | gering | vorgeschlagen |
| 7 | Einheitlicher Glide-Eingabedialog statt `simpledialog` | mittel (Design/A11y) | M | mittel (UI) | Owner/Design-Entscheidung |
| 8 | Engine-Ressourcen und Prozesswiederverwendung (3.5) | hoch (Analysequalität) | M | mittel | Owner-Entscheidung |
| 9 | Lazy-Import der KI-Schicht | gering–mittel (Start) | S | gering | vorgeschlagen |
| 10 | `ChessApp` in Presenter aufteilen | hoch (Wartbarkeit) | L | mittel | eigenes Paket nach Framework-Angleichung (#50) |

S = < ½ Tag, M = 1–2 Tage, L = mehrere Tage. Rang 2, 5, 6 und 9 berühren keine Owner-Entscheidung und können als kleine Draft-PRs folgen, sobald #49/#50 gemergt sind (Konfliktvermeidung in `ui/app.py`).

## 5. Nächste Schritte

1. Owner: PR #58 prüfen; Entscheidungen zu Rang 3, 7 und 8.
2. Nach Merge von #49/#50: Lint-PR (Rang 2) auf aktuellem `main`.
3. Danach Typisierungs-PR Fachkern (Rang 5) und Duplikat-PR (Rang 6).
4. Rang 10 als eigenes Arbeitspaket in `docs/roadmap/WORK_PACKAGES.md` aufnehmen, wenn freigegeben.
