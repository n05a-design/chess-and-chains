# MASTER MANIFEST – Chess & Chains

**V.0.4.1 · Stand 08.12.2026 · Entwicklungsprototyp, nicht veröffentlicht.** `main` (`baf2cbd`) enthält E12, D2-Core-Typing sowie PR #74 (Glide Shell 0.13.3/Bento 0.5.6) und PR #75 (Shutdown-Stabilität, Caching, i18n, `Checks gate` und Agentenübergabe). Der Prototyp umfasst den lokalen Regelkern, Tk mit Glide Shell 0.13.3/Bento 0.5.6, drei Figurensets, Mock-UCI, Demo-Puzzle-Lab, SQLite-Bibliothek und lokale Workspace-Einstiege für Studien, Eröffnungen, Endspiele und gespeicherte Stellungen. Die 26-Job-CI inklusive `Checks gate` (`48005261019`) ist grün und `main` durch das Repository Ruleset `Main Branch Protection` (`ID 28999036`) geschützt; Owner-/Native-Abnahmen, die konkrete Lizenz- und Installerprüfung sowie die öffentliche Produktfreigabe bleiben offen. [Work Packages](docs/roadmap/WORK_PACKAGES.md), [Statusmodell](docs/governance/STATUS_MODEL.md) und [Reconciliation-Nachweis](docs/reports/2026-12-08_V05-local-first-reconciliation.md) führen Evidenz und offene Gates. `foundation_baseline` im Maschinenmanifest bleibt der historische Planungsstand.


Der [qualifizierte Framework-Pin](GLIDE_INTEGRATION_MANIFEST.json) steht auf dem
Integrationsbranch (Stand 11.12.2026) bei Shell 0.17.0 / Bento 0.8.0 / V1.131.0
(Checkpoint 240d2b60, [ADR-010](docs/decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md)). Der Chess-Merge und die Produktabnahme
werden [separat nachgewiesen](docs/reports/2026-12-08_V05-local-first-reconciliation.md#d110-übernahme-und-produktprüfung).

## Single Sources of Truth (SSOT)

| Gegenstand | Kanonische Datei |
| --- | --- |
| Produktvision, Zielgruppen, Scope | `docs/product/PRODUCT_BRIEF.md` |
| Scope und Abgrenzung MVP/Später | `docs/product/MVP_CONTRACT.md` |
| Architektur-/Schnittstellengrenzen | `docs/architecture/ARCHITECTURE.md` |
| Historische Glide-Shell-Integration | `integrations/glide_shell/INTEGRATION_GATE.md` + `src/glide_shell/SHELL_MANIFEST.json` |
| Aktiver Framework-Pin und Entwicklung | [GLIDE_INTEGRATION_MANIFEST.json](GLIDE_INTEGRATION_MANIFEST.json) · [GLIDE_DEVELOPMENT_CONTRACT.md](GLIDE_DEVELOPMENT_CONTRACT.md) |
| Produkt-/Technik-/Lizenzentscheidungen | `docs/decisions/ADR_INDEX.md` + ADR-Dateien |
| Nicht entschiedene Fragen | `docs/questions/OPEN_QUESTIONS.md` |
| Aktive Aufträge und Abnahmen | `docs/roadmap/WORK_PACKAGES.md` |
| Roadmap, Releases | `docs/roadmap/ROADMAP.md` |
| Gestaltung und Herkunft | `docs/design/DESIGN_SYSTEM_BRIEF.md`, `docs/design/ASSET_REGISTER.csv` |
| Drittkomponenten, Lizenzfreigabe | `docs/legal/LICENSE_STRATEGY.md` + `THIRD_PARTY_NOTICES.md` |
| Markt-/Konkurrenzrecherche | `docs/research/COMPETITOR_ANALYSIS.md` |
| Quellen (mit Datum) | `docs/research/SOURCES.md` |
| Releases / Paketmanager | `docs/release/RELEASE_STRATEGY.md` |
| Branch-/PR-/Dokumentationspflege | `docs/governance/GOVERNANCE.md` |
| Projektversion und Änderungen | `src/chess_and_chains/__init__.py`, `CHANGELOG.md` |
| Arbeitsverträge für Agenten | `AGENTS.md` + `.github/copilot-instructions.md` |
| Agentenübergabe und menschliche Produktabnahme | `docs/handover/AGENT_HANDOVER.md` + `docs/handover/HUMAN_ACCEPTANCE_PLAN.md` |
| Maschinenlesbares Paketverzeichnis | `project-manifest.json` |
| Statusmodell und Nachweispflichten | `docs/governance/STATUS_MODEL.md` |

## Reifegrad und Definitionen

- **IDEA**: Anforderungsidee; darf ohne Owner-Freigabe nicht als Produktentscheidung gelten.
- **PROPOSED**: begründete Empfehlung; noch nicht beschlossene Ausgestaltung.
- **DECIDED**: Owner-Entscheidung mit datiertem ADR.
- **IMPLEMENTED**: Code auf überprüftem Commit vorhanden; Funktion noch nicht zwingend geprüft.
- **TESTED**: mit Kommandos, Umgebung, Exitcode und Befund nachgewiesen.
- **RELEASED**: herunterladbares, korrekt paketiertes und getestetes Artefakt, separat öffentlich freigegeben.
- **BLOCKED**: Sicherheits-, Lizenz- oder Qualitätsgate offen.

## Abhängigkeiten

`W00` (Repository/SSOT) → `W01` (Owner-Fragen und MVP) → `W02` (Rechte & Engine-Strategie) / `W03` (Shell-Audit) / `W04` (Konkurrenz & UX) → `W05` (Schachregeln) → `W06` (UI-Board) → `W07` (lokale UCI-Engine) → `W08` (Rätselimport) → `W09` (Lokalspeicher) → `W10` (i18n/Accessibility) → `W11` (CI/Sicherheit/QA) → `W12` (Release-Vorbereitung).

**Regel:** Die Freigabe für den eigenen MPL-2.0-Regelkern und die Entwicklung mit projekteigener Mock-Engine sind in der [Lizenzstrategie](docs/legal/LICENSE_STRATEGY.md) dokumentiert. Die verbindliche Bündelung von Stockfish 19, NNUE, Lichess 20k und Originalassets steht in [ADR-006](docs/decisions/ADR-006_DISTRIBUTION.md). Für Lieferartefakte gelten Lizenzprüfung, Plattformabnahme und separate öffentliche Erstfreigabe. Die [Nacharbeit zu N02](docs/reports/2026-11-20_N02-follow-up.md) dokumentiert die lokale Implementierung und die Baseline-CI getrennt.

Die [Roadmap](docs/roadmap/ROADMAP.md) führt die nächsten Aufgaben in ihrer aktuellen Reihenfolge. Die Datenformate behalten ihre eigenen Schemaversionen. [Versionspflege](docs/governance/GOVERNANCE.md#projektversion)

## Artefaktgrenzen

`design/source/` = editierbare Originaldateien, `assets/` = ausgewählte Laufzeitressourcen, `references/inspiration/` = nur Linklisten & Notizen, `marketing/` = eigene Marken-/PR-Unterlagen, `data/source/` = Rohdaten (externe Datensätze nicht versionieren; nur kleine projekteigene Demo-CSV), `integrations/glide_shell/` = dokumentierte, freigegebene Wiederverwendung. **Keine automatischen OneDrive-Kopien, keine fremden Repo-Kopien in diesem Repository.**

## Historische Foundation-Baseline (F0)

- Dokumentationsgrundlagen und Copilot-Prompts: **enthalten**.
- Minimales Python-Paket, Testbasis und GitHub-Prüfworkflow: **enthalten**, aber erst lokal/CI auf realen Systemen verifizieren.
- Vollständige App, Engines, Rätsel, Designassets, Installer: **nicht enthalten**.
- Das Vorhandensein eines Ordners oder einer Beispielkonfiguration bedeutet **keine fachliche Umsetzung**.
