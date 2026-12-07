# B – Tk-9-Kompatibilität (V0.5.0-Programm, Abschnitt B)

Stand 06.12.2026 · Basis `main` `4711789` · Version bleibt 0.4.1 · Status: IMPLEMENTED, TESTED (Linux), Draft-PR

Folgepaket des Coverage-Berichts [2026-12-06_QA-testabdeckung-coverage](2026-12-06_QA-testabdeckung-coverage.md)
(PR #60), dort als „sechs GUI-Abweichungen unter Tk 9.0.3“ notiert.

## Ergebnis

Die sechs Abweichungen haben **zwei** Ursachen:

| # | Test | Ursache |
|---|---|---|
| 1 | `ProductIntegrityUiTests.test_study_position_accepts_completed_saved_analysis_and_rejects_foreign_provenance` | A: `variant_choice.current()` in `glide_views.show_ply` |
| 2 | `PuzzleUiTests.test_rating_ranges_separate_2500_band_and_3000_plus` | A: `puzzle_status_filter.current()` in `app._matching_puzzles` |
| 3 | `PuzzleUiTests.test_german_puzzle_themes_show_localized_labels_and_filter_by_id` | A: gleiche Stelle, als Tk-Callback-Ausnahme verschluckt, daher falsches Rätsel |
| 4 | `StorageAndLocaleUiTests.test_library_keyboard_import_and_export_restore_focus` | A: `selection.current()` in `app._choose_item.accept`, Callback-Ausnahme, Dialog bleibt offen |
| 5 | `StorageAndLocaleUiTests.test_library_search_keeps_open_and_export_bound_to_filtered_game` | A: `selection.current()` in `_choose_item.filter_games` |
| 6 | `GlideShellIntegrationTests.test_31_monochrome_header_logo_all_themes_accents_and_font_scales` | B: Prüfumgebung, kein Produktfehler |

**A – Produktfehler.** Tk 9 meldet „keine Auswahl“ als `""` statt `-1`.
CPython 3.13+ normalisiert das in `ttk.Combobox.current()`, CPython 3.11/3.12
werfen `TclError`. Belegt durch Sonde (`ttk::combobox current` nach Neuanlage,
`set("zz")`, `set("")`, leeren und geänderten `values`: Tk 9.0.3 `''`,
Tk 8.6.14 `-1`) und den Quelltext von `Lib/tkinter/ttk.py` (3.12 ohne, 3.13/3.14/main
mit `if res == '': return -1`). Betroffen sind Nutzer mit Python 3.11/3.12 und
Tk 9, zum Beispiel uv/python-build-standalone oder Homebrew `python-tk@3.11/3.12`.

**Warum die CI grün war:** macOS und Windows laufen mit Python 3.14 auf Tk 9.0.5/9.0.4
(dort normalisiert CPython), mit Python 3.11 auf Tk 8.6; Linux nutzt Tk 8.6.17.
Das gefährdete Paar hatte keinen Job. Belegt aus den Job-Logs von Main-CI `47614386588` (`GUI runtime:`-Zeilen).

**B – Umgebung.** Das uv-Python bringt Tk 9 **ohne Xft** (`::tk::pkgconfig get fontsystem` = `x11`,
nur 8 Kernschriftfamilien). Jede benannte Schrift fällt auf `fixed` 9 pt zurück,
`header_logo_metrics()` landet für alle Schriftstufen auf der Untergrenze 24 px.
Mit Xft (Tk 8.6.14 lokal, CI Tk 8.6.17) und nativ (Aqua/Win32, Tk 9) ist der Test grün.

## Umsetzung

- Neuer Helfer [`ui/tk_compat.py`](../../src/chess_and_chains/ui/tk_compat.py):
  `combobox_index` übersetzt nur `""` nach `-1`, alles andere Nicht-Ganzzahlige wirft weiter;
  `combobox_selection(box, count)` liefert `None` außerhalb von `0..count-1`.
- Alle 25 Lesestellen in 9 Modulen umgestellt (`app.py` 9 Zeilen plus Import,
  `glide_views`, `study_dialog`, `opening_dialog`, `endgame_dialog`,
  `library_dialog`, `analysis_dialog`, `position_editor`).
- Drei latente Folgefehler mitbehoben, die auch unter Tk 8.6 bestanden:
  `entries[picker.current()]` (Showcase in `glide_views`, „Gespeicherte Stellung öffnen“
  im Stellungseditor) und `("date_desc", "title_asc")[sort_box.current()]` hätten bei `-1`
  still das **letzte** Element gewählt. Jetzt: keine Aktion bzw. dokumentierter Standard `date_desc`.
- Vertrag: [`docs/development/TK9_COMPATIBILITY.md`](../development/TK9_COMPATIBILITY.md).

## Tests

- `tests/test_tk_compat.py` (headless, 6 Tests): Tk-9- und Tk-8.6-Antworten, Durchreichen gültiger
  Indizes, Fehler bei anderen Nicht-Ganzzahlen, Grenzen von `combobox_selection`, AST-Sperre gegen
  `.current()` ohne Argumente in `src/chess_and_chains` und `app`.
- `tests/test_tk_compat_ui.py` (GUI-Gruppe `core`, 6 Tests): echte Combobox (frisch, Auswahl,
  unbekannter/leerer Wert, `values`-Wechsel, Folgengrenze) und `ChessApp._matching_puzzles` mit
  geleerten Filtern. Ohne den Fix unter Tk 9.0.3: `TclError: expected integer but got ""`.
- Die fünf bestehenden Tests unter A bleiben unverändert und sind jetzt unter Tk 9 grün.
- `test_31`: Die Schriftgrößen-Proportionalität wird nur übersprungen, wenn Tk unter X11 ohne Xft
  läuft; der Skip kommt erst am Testende, alle übrigen Prüfungen laufen. `ci_tests.py` erlaubt ihn
  nur unter Linux. Keine Assertion entfernt oder gelockert.

## CI-Strategie Tk 9

Neuer Job `gui-linux-tk9` (Python 3.11 und 3.12 aus python-build-standalone via `uv==0.11.32`,
Gruppen `core`/`integration`, Xvfb). Er bricht ab, wenn nicht Tk 9 läuft. Kein neues Drittanbieter-Action,
uv kommt per `pip` aus PyPI. Damit sind alle vier Kombinationen abgedeckt: Tk 8.6 Linux/nativ,
Tk 9 nativ (3.14), Tk 9 mit Python 3.11/3.12. Option für später: macOS-Job mit Homebrew
`python-tk@3.12` (natives Aqua mit Tk 9, ohne die Schriftlücke); nicht umgesetzt,
weil der Linux-Job das Fehlerbild bereits trifft und Homebrew-Läufe langsam sind.

## Ausgeführte Prüfungen (Linux-Container, Xvfb, künstliche Daten)

| Befehl | Umgebung | Ergebnis |
|---|---|---|
| `scripts/ci_tests.py gui` auf `main` (vorher) | Python 3.11.15, Tk 9.0.3 | 205 Tests, 4 F + 2 E, Exit 1 |
| `scripts/ci_tests.py gui` | Python 3.11.15, Tk 9.0.3 | 211 Tests, OK, 1 erlaubter Skip (`test_31`, ohne Xft), Exit 0 |
| `scripts/ci_tests.py gui` | Python 3.12.13, Tk 9.0.3 | 211 Tests, OK, 1 erlaubter Skip, Exit 0 |
| `scripts/ci_tests.py gui` | Python 3.12.3, Tk 8.6.14 (Xft) | 211 Tests, OK, 1 erlaubter Skip (SVG, vorbestehend), `test_31` voll grün, Exit 0 |
| `scripts/ci_tests.py headless` | Python 3.11.15 | 625 Tests, OK, Exit 0 |
| `scripts/ci_tests.py inventory` | Python 3.11.15 | 847 Tests gesammelt, Exit 0 |
| `tests.test_tk_compat_ui.PuzzleFilterWithoutSelectionTests` ohne `app.py`-Fix | Python 3.11.15, Tk 9.0.3 | TclError, Exit 1 (Regressionstest greift) |

Nicht geprüft: macOS/Windows nativ lokal (läuft in der CI), Homebrew-Tk 9, Bundles, physische Bedienung.

## Randbefund (nicht geändert)

Produktcode übergibt Schriften als `("TkDefaultFont", size, …)`. Tk liest das als Familienname
„TkDefaultFont“, nicht als benannte Schrift; es funktioniert nur, weil Tk unbekannte Familien auf die
Standardschrift abbildet. Gehört in den Design-/Typografie-Strang, nicht in dieses Paket.

## Rückbau

PR zurücknehmen; Datenformate und Verträge sind unberührt.

KI-gestützt erstellt (Claude Code); fachliche Abnahme bleibt beim Inhaber.
