# Owner-Entscheidungen E1–E5 und Q-025 in die Projektverträge übernommen

**Datum:** 2026-12-07 · **Basis:** `main` `75fb0b8` (nach PR #61) ·
**Version:** V0.4.1 (unverändert) · **Art:** Dokumentation, keine Codeänderung.

## Auftrag

Owner-Auftrag „Owner Decisions & V0.5.0 Development Continuation“ vom
07.12.2026, Abschnitt 8: die sechs freigegebenen Entscheidungen E1–E5 und
Q-025 in die zuständigen kanonischen Dokumente übernehmen, Freigabe,
Umsetzung, Prüfung, Integration und Abnahmen getrennt führen, keine
Parallelverträge.

## Ergebnis

| Dokument | Änderung |
| --- | --- |
| `docs/decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md` | Neu: führende Quelle für E1–E5 mit Anforderungen und Statusmatrix (7 Stufen) |
| `docs/decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md` | Neu: Q-025-Entscheidung, Zielarchitektur, vollständiger OneDrive-Bestand, 10-Schritte-Stilllegung, eigener Migrationsstatus (NOT STARTED) |
| `docs/decisions/ADR_INDEX.md` | ADR-008/009 eingetragen |
| `docs/questions/OPEN_QUESTIONS.md` | Q-025 DECIDED mit Migrationsstatus; Abschnitt E1–E5 mit Kurzstatus |
| `docs/governance/STATUS_MODEL.md` | Stufen für Owner-Entscheidungen als einzige Definition |
| `docs/design/DESIGN_SYSTEM_BRIEF.md`, `GLIDE_DESIGN_CONTRACT.md` | E1 als Display-Schriftregel; E2–E5 als Startseitenregel mit Verweis |
| `docs/development/DEVELOPMENT_SETUP.md`, `START_HERE.md`, `AGENTS.md`, `.github/copilot-instructions.md` | Ablage als entschieden, Stilllegung nur nach ADR-009, Stufentrennung |
| `docs/handover/AGENT_HANDOVER.md` | Entscheidungen, offene Migration, nächster Schritt Dashboard-Finalisierung |
| `docs/handover/HUMAN_ACCEPTANCE_PLAN.md` | Szenarien 19–22 für E1–E5 (NOT TESTED) |
| `docs/roadmap/ROADMAP.md`, `WORK_PACKAGES.md` | Q-025 entschieden, Migration und Dashboard-Finalisierung als offene Arbeit |
| `project-manifest.json` | Offene Gate-Punkte in W10 (E1–E5) und W11 (Q-025-Migration); keine Statusänderung |
| `GLIDE_DEVELOPMENT_CONTRACT.md` | E5 bestätigt die Katalogkarte aus dem PR-#53-Vertrag |
| Skills `chess-design-system`, `chess-ui-engineering` (beide Spiegel) | E1/E2-Schriftregel, E4-Paritätsregel |

Bewusst **nicht** geändert: `GLIDE_INTEGRATION_MANIFEST.json` (der
`DashboardDialog` ist noch nicht entfernt; `retired_duplicates` folgt mit E4),
`brand-tokens.json` (`typography.display` nennt Manufacturing Consent bereits),
Code und Tests (Umsetzung im Dashboard-Finalisierungs-PR nach PR #65).

## Bestandsbefund zu E1–E5 (Code auf `main` `75fb0b8`)

- E1: Headline `home.headline` nutzt Systemschrift fett 28 (`ui/glide_views.py`; seit PR #65 `ui/home.py`). Nicht umgesetzt.
- E2: Karte zeigt Seite am Zug, Ziel, Motive, Status; keine Wertung (seit PR #55). Regressionstest dafür fehlt.
- E3: `application/daily_puzzle.py`, 10 Tests in `tests/test_daily_puzzle.py`. Nicht abgedeckt: Neustart, Katalog-Update, unveränderte aktive Kette.
- E4: `DashboardDialog` besteht (Menüeintrag `dashboard.title` → `_open_dashboard`). Paritätsmatrix fehlt.
- E5: Karte `ecosystem` mit Katalogaktion vorhanden; Abgleich mit dem PR-#53-Vertrag offen.

## Prüfungen (Linux-Container, künstliche Daten)

| Befehl | Exitcode |
| --- | --- |
| `python3 -B scripts/verify_starter.py` | 0 |
| `python3 -B scripts/verify_document_links.py` | 0 |
| `python3 -B scripts/check_policy.py` | 0 |
| `python3 -B scripts/verify_glide_integration.py` | 0 |
| `PYTHONPATH=src xvfb-run -a python3.12 -B -m pytest -q tests/test_foundation.py tests/test_glide_shell_integration.py tests/test_dev_environment.py tests/test_bot_presets.py tests/test_brand_assets.py` (Tk 8.6) | 0 (95 passed) |
| `diff -r .claude/skills .agents/skills` | 0 (Spiegel identisch) |

Python 3.13.18 für die Skripte, Python 3.12.3 mit Tk 8.6 für pytest.

## 22-Punkte-Abschluss (Kurzform)

Anforderungen (1), Systemregister (9), Dokumentation (10), Skills (12),
Manifeste (13), Entwicklungsplanung (16), Entscheidungsregister (17),
CHANGELOG (18), QA (19), Übergabe (20), Git (22): bearbeitet wie oben.
Implementierung (2), Architektur (3), Designsystem-Code (4), Tests (5),
Regressionen (6), Datenintegrität (7), Ressourcen (14): nicht anwendbar, reine
Vertragsänderung. Versionierung (8): bleibt V0.4.1. Benutzerhandbücher (11):
keine Nutzertexte betroffen. Projektablage (15) und Sicherung (21): Q-025-
Migration ist entschieden, aber nicht ausgeführt; aus der Cloud nicht prüfbar.

## Nächste Schritte

1. Nach Integration von PR #62–#65: Dashboard-Finalisierungs-PR nach ADR-008.
2. Q-025-Migration nach ADR-009 mit Zugriff auf den Mac des Inhabers.
