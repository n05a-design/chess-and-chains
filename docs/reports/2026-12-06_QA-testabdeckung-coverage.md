# QA – Testabdeckung, Coverage-Messung und Flaky-Analyse

**Stand 06.12.2026 · Basis `main` d82ef33 · Status: IMPLEMENTED, lokal TESTED (Linux), CI-Nachweis im Draft-PR.**
Umgebung der lokalen Messung: Linux-Container, CPython 3.11.15 (uv-Build) mit **Tk 9.0.3** unter Xvfb, künstliche Daten. Nicht geprüft: macOS/Windows nativ, Tk 8.6 lokal (läuft in der CI), Bundles, physische Bedienung.

## Ergebnis

| Messung (Zeilen + Zweige) | vorher | nachher |
|---|---:|---:|
| Gesamt (`src/chess_and_chains`, `app`) | 77 % | 79,5 % |
| Kernlogik ohne `ui/` | – | 87,4 % |
| Tk-UI (`ui/`) | – | 71,9 % |

Die Vorher-Zahl misst ohne Subprozesse; die Nachher-Zahl schließt Engine-Fixtures und die Mock-Engine ein (`patch = ["subprocess"]`). Beide Läufe enthalten dieselben sechs Tk-9-Abweichungen (siehe unten), die CI-Zahl unter Tk 8.6 liegt deshalb eher höher.

| Modul | vorher | nachher | neues Testmodul |
|---|---:|---:|---|
| `storage/settings.py` | 78 % | 100 % | `test_settings_contract` |
| `game/session.py` | 79 % | 99 % | `test_session_snapshot_contract` |
| `engines/analysis_report.py` | 70 % | 100 % | `test_analysis_persistence_contract` |
| `storage/analysis_candidate.py` | 54 % | 99 % | `test_analysis_persistence_contract` |
| `puzzles/personal.py` | 78 % | 98 % | `test_analysis_persistence_contract` |
| `engines/uci.py` | 75 % | 93 % | `test_engine_adapter_contract` |
| `engines/mock_engine.py` | 9 % | 97 % | `test_engine_adapter_contract` |
| `puzzles/pack.py` | 79 % | 94 % | `test_puzzle_pack_contract` |
| `application/library.py` | 65 % | 98 % | `test_library_contract` |

Die neuen Module sind Tk-frei, laufen in der Headless-Suite (`scripts/ci_tests.py`) und prüfen vor allem Ablehnungszweige: Schema, Größenlimits, Typen, Provenienz, Atomarität beim Schreiben, Quarantäne defekter Einstellungen, UCI-Optionstypen, fehlerhafte `bestmove`-Antworten und Ausgabelimits. Produktcode bleibt bis auf den unten beschriebenen Fix unverändert.

## Flaky-Analyse (CI-Historie ab 01.12.2026)

| Fundstelle | Ursache | Stand |
|---|---|---|
| `test_marble_3d …file_routes…` (Windows, py3.14, 02.12.) `WinError 10053` | Der lokale Marble-Server antwortete bei zu großem oder falsch typisiertem POST mit 400, **ohne den Körper zu lesen**. Windows beantwortet das Schließen mit ungelesenen Daten mit einem TCP-Reset, der Client verliert die Antwort. | **Behoben** in `app/marble_3d/server.py` (`_drain_body()` vor der Ablehnung, wie bei den übrigen Ablehnungen). Statuscodes und Grenzen unverändert. Regressionstest `test_rejected_uploads_are_consumed_before_the_reply` schlägt ohne Fix fehl. |
| `test_analysis_explain_ui …explain_callback…` (macOS, 01.12.) Timeout bzw. leere Ausgabe | Wartelogik ohne echten Tcl-Wait-Loop | Bereits am 02.12. mit 4fec02e behoben; seitdem keine Wiederholung. |

## Befund außerhalb des Auftrags (nicht geändert)

Unter **Tk 9.0.3** schlagen lokal sechs GUI-Tests fehl, die in der CI (Tk 8.6) grün sind. Zwei davon zeigen eine echte Kompatibilitätslücke: `ttk.Combobox.current()` liefert in Tk 9 ohne Auswahl `""` statt `-1`, `tkinter` wirft dann `TclError: expected integer but got ""` (`ui/app.py` `_matching_puzzles`, `ui/glide_views.py` `show_ply`). Relevant, sobald ein Zielsystem Tk 9 mitbringt. Vorschlag: eigenes Paket mit Tk-9-Matrix in der CI; hier bewusst nicht angefasst (Produktverhalten, parallele Glide-Angleichung #50).

Zweiter Randbefund aus der Windows-CI: `load_settings` benennt eine defekte Einstellungsdatei nach `settings.json.invalid-<UTC-Zeitstempel mit Mikrosekunden>` um. Unter Windows ist die Uhrauflösung grob; zwei Quarantänen kurz hintereinander erhalten denselben Namen, die zweite Umbenennung scheitert und die Datei bleibt an ihrem Ort (Rückfall wie vorgesehen). Unter POSIX würde `rename` die frühere Quarantänekopie still überschreiben. Praktisch selten (zwei defekte Dateien in derselben Mikrosekunde), widerspricht aber dem Docstring „never deleted“. Nicht geändert; Vorschlag: eindeutiger Suffix oder `os.link`-basiertes exklusives Anlegen.

## Coverage in der CI

Neuer Job **„Coverage (headless + Tk GUI under Xvfb, py3.11)“** in `.github/workflows/checks.yml`: misst Headless- und GUI-Suite, schreibt eine Tabelle in die Job-Zusammenfassung, lädt `coverage.xml` und `htmlcov/` als Artefakt (14 Tage) hoch und erzwingt eine Untergrenze (`COVERAGE_FLOOR`, Start 78 %). Die Grenze nur anheben. Konfiguration in `pyproject.toml` unter `[tool.coverage.*]`; `coverage` ist reines Entwicklungswerkzeug und keine Laufzeitabhängigkeit.

Lokal reproduzieren:

```bash
python -m pip install "pytest>=8.4,<10" "coverage>=7.10,<8"
export PYTHONPATH=src
python -m coverage run scripts/ci_tests.py headless
xvfb-run -a python -m coverage run scripts/ci_tests.py gui   # Linux; nativ ohne xvfb-run
python -m coverage combine && python -m coverage report
```

## Ausgeführte Prüfungen (lokal, Linux/Tk 9.0.3, künstliche Daten)

| Befehl | Ergebnis |
|---|---|
| `coverage run scripts/ci_tests.py headless` | 577 Tests, OK, Exit 0 |
| `xvfb-run coverage run scripts/ci_tests.py gui` | 201 Tests, 6 Tk-9-Abweichungen (identisch auf `main` ohne diese Änderung), Exit 1 |
| `scripts/ci_tests.py inventory` | 789 Tests gesammelt, Exit 0 |
| `verify_starter.py`, `verify_glide_integration.py`, `verify_document_links.py`, `check_policy.py`, `verify_python_offline.py`, `compileall` | PASS, Exit 0 |
| Neue Module 5× wiederholt (`test_engine_adapter_contract`) | 5/5 OK |

## Nächste Schritte

1. CI-Ergebnis des Draft-PR abwarten, Untergrenze danach auf den gemessenen CI-Wert minus 1 Punkt setzen.
2. Tk-9-Kompatibilität (Combobox `current()`) als eigenes Paket beauftragen.
3. Nächste Coverage-Lücken: `ai/lm_studio.py` (36 %), `ai/validator.py` (70 %), `storage/studies.py` (76 %), `engines/analysis.py` (81 %).

KI-gestützt erstellt (Claude Code); fachliche Abnahme bleibt beim Inhaber.
