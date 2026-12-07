# Dashboard-Finalisierung E1–E5 und Paritätsmatrix (`DashboardDialog`)

- **Datum:** 2026-12-07
- **Branch:** `feat/v05-dashboard-finalization-e1-e5` (Basis `main` `9aefe73b9478732e7147124b902bfc14bf6ba08b`)
- **Version:** V0.4.1 (keine Versionsanhebung)
- **Referenz:** [ADR-008 – Dashboard-Entscheidungen E1–E5](../decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md)

## Umsetzung E1–E5

- **E1 – Dashboard-Typografie (*Manufacturing Consent Regular*):**
  - DE (`Dein nächster Zug.`) und EN (`Your next move.`) als reine SVG-Pfad-Outlines aus der registrierten Projektquelle `design/brand_exploration/Chess & Chains – Grafik-Elemente/Manufacturing_Consent/ManufacturingConsent-Regular.ttf` (OFL-1.1) unter `src/chess_and_chains/ui/brand_assets/home-headline-de.svg` und `home-headline-en.svg` abgelegt. Kein Font-Binary in der Laufzeit-App, keine Laufzeit-Downloads.
  - Rendering über die vorhandene Standardbibliothek-Pipeline (`ui/brand_raster.py`, `ui/branding.py`: `render_headline_rgba_png`, `home_headline_photo`) in der jeweiligen Theme-Rolle `text_primary` (Light/Dark identisch scharf), skaliert über die aktive Schriftgröße (`font_scale_choice`) und auf verfügbare Kopfbreite begrenzt (kein Abschneiden in 560 px / 860×700 / 1280×860).
  - Das `tk.Label` behält `text=app.t("home.headline")` als zugängliche Textentsprechung und greift bei Rasterfehler sauber auf Text zurück.
  - Registriert in [`docs/design/ASSET_REGISTER.csv`](../design/ASSET_REGISTER.csv) (`BRAND-HOME-HEADLINE-DE`, `BRAND-HOME-HEADLINE-EN`) und `RUNTIME_UNMANAGED` in [`scripts/build_brand_assets.py`](../../scripts/build_brand_assets.py).
- **E2 – Keine Katalogwertung auf „Rätsel des Tages“:**
  - Bestehende Darstellung verifiziert; neuer GUI-Regressionstest `test_e2_daily_puzzle_card_never_shows_catalogue_rating` in [`tests/test_home_experience.py`](../../tests/test_home_experience.py) prüft DE und EN. Puzzle Lab behält Wertung und Filter unverändert.
- **E3 – Deterministische lokale Auswahl des Tagesrätsels:**
  - Bestehende Strategie (`application/daily_puzzle.py`) erhalten; fehlende Regressionstests ergänzt: Neustart-Stabilität und Katalog-Update in [`tests/test_daily_puzzle.py`](../../tests/test_daily_puzzle.py) sowie Unveränderlichkeit einer aktiven Trainingskette in [`tests/test_home_experience.py`](../../tests/test_home_experience.py).
- **E4 – Entfernung des separaten `DashboardDialog` nach Paritätsnachweis:**
  - Vollständige Paritätsmatrix siehe unten. `src/chess_and_chains/ui/dashboard_dialog.py`, `ChessApp._open_dashboard` und der doppelte Menüeintrag wurden entfernt und unter `retired_duplicates` in [`GLIDE_INTEGRATION_MANIFEST.json`](../../GLIDE_INTEGRATION_MANIFEST.json) vermerkt.
- **E5 – Gemeinsamer Software-Katalog als kompakte Bento-Karte:**
  - Kompakte Karte `ecosystem` bleibt am Ende des Dashboards, öffnet `software_view` offline mit Glide, STEPS und Chess & Chains ohne automatische Netzwerkabfragen (`test_e4_dashboard_dialog_retired_and_e5_ecosystem_card_compact_at_end`).

## E4 – Paritätsmatrix (`DashboardDialog` vs. `ChessHome` / Workspaces)

| Bisherige Funktion (`DashboardDialog`) | Bisheriger Einstiegspunkt | Neuer Einstiegspunkt | Gemeinsamer Command-Handler / API | Tastaturzugänglichkeit | Lokalisierung | Fehler- und Leerzustände | Testnachweis | Ergebnis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Engine-Bereitschaftsstatus | `DashboardDialog.refresh` (`dashboard.engine_*`) | `ChessHome` Karte `device` + Vertrauenszeile | `ChessApp._configured_engine`, `classify_engine` | Fokus über ScrollPane & Kartenaktionen | DE/EN (`home.device.*`, `home.trust.*`) | `READY`, `UNVERIFIED`, `CHECKING`, `FAILED`, `MISSING` | `test_unverified_engine_is_never_shown_ready`, `test_running_provisioning_reads_as_checking_and_demo_pack_is_not_the_catalogue` | Parität übertroffen |
| Rätselkatalog-Status | `DashboardDialog.refresh` (`dashboard.pack_*`, `puzzle.pack_loading`) | `ChessHome` Karte `device` + Karte `daily_puzzle` | `classify_catalogue`, `app.pack` | Fokus über Kartenaktionen | DE/EN (`home.device.*`, `home.daily.*`) | `READY`, `CHECKING`, `DEMO`, `MISSING` | `test_running_provisioning_reads_as_checking_and_demo_pack_is_not_the_catalogue` | Parität übertroffen |
| Hinweis laufende Partie | `DashboardDialog.refresh` (`dashboard.active_game`) | `ChessHome` Karte `play` (`hero_meta`, `BoardPreview`, `home.hero.continue`) | `resume_summary`, `ChessApp.open_home_game` | Tab/Return auf primärer Aktion | DE/EN (`home.hero.*`, `home.play.*`) | Startstellung vs. laufende Partie | `test_resume_meta_names_the_live_game` | Parität übertroffen |
| Fällige Wiederholungen & Trainingsfortschritt | `DashboardDialog` (`ProgressBar`, `dashboard.review_due`) | `ChessHome` Karte `training` (`ProgressBar`, `ChainRoute`, `review_action`) | `build_dashboard_view`, `get_statistics`, `update_training_progress` | Tab/Return auf `training_action` / `review_action` | DE/EN (`home.training.*`, `home.chain.*`) | Leerzustand (`home.training.start_hint`) & Datenfehler (`home.data_unavailable`) | `test_chain_route_and_due_reviews_offer_the_real_next_step`, `test_unreadable_data_shows_no_zeros` | Parität übertroffen |
| Zuletzt verwendete Partien, Studien, Stellungen | `DashboardDialog.items` (`<Return>`, `<Double-1>`, `dashboard.reopen`) | `ChessHome` Karte `library` („Zuletzt“) + Gesamtbibliothek (`library.unified_menu`) | `recent_entries`, `ChessHome.open_recent`, `CommandId.LIBRARY_OPEN` | Fokus + `<Return>`/`<space>` auf Zeilen & Buttons | DE/EN (`home.recent.*`, `library.*`) | Leerzustand (`home.recent.empty`), Fehler (`library.error`), DB-Fehler (`home.data_unavailable`) | `test_progress_calendar_and_recent_list_use_stored_data_only`, `test_unreadable_data_shows_no_zeros` | Parität erfüllt |
| Persönliche Repertoires öffnen | `DashboardDialog.items` (`recent_repertoires`) | `ChessHome` Karte `openings` + Menü `opening.repertoire_menu` + Gesamtbibliothek (`library.unified_menu`) | `ChessApp._open_opening_lab(focus_repertoire=True)`, `CommandId.LIBRARY_OPEN` | Menü- & Button-Fokus, Tastaturnavigation | DE/EN (`opening.*`, `library.*`) | Leerzustand in Eröffnungswerkstatt & Bibliothek | `test_application` (`LibraryOpen`), `test_home_experience` | Parität erfüllt |
| Aktualisieren & Schließen | `DashboardDialog` Buttons `dashboard.refresh`, `button.close` | `ChessHome.refresh()` automatisch bei Ansichts-/Datenwechsel; Primärnavigation `home` | `ChessApp.show_home` | Navigationsleiste & Menü | DE/EN (`home.nav`, `home.eyebrow`) | DB-Fehlschutz ohne fiktive Nullen | `test_home_experience`, `test_glide_shell_integration` | Parität erfüllt |

## Nachweise

- Umgebung: macOS, Python 3.14.5, Tk 9.0 (`/Users/shaye/Developer/chess-and-chains/.venv/bin/python`).
- `ruff check .` — PASS.
- `python -B scripts/build_brand_assets.py --check` — PASS (41/41).
- `python scripts/verify_glide_integration.py` — PASS (109 Host-Module).
- `tests.test_daily_puzzle`, `tests.test_brand_assets`, `tests.test_home_experience` — 50/50 OK.
- Vollständige Suite (`headless`, `gui`, Coverage, `pytest`, Link-, Policy-, Starter-, Shell- & Bento-Selbsttests) vor Push ausgeführt.
