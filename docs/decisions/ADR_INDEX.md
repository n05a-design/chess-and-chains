# Architecture & Product Decision Records

Only the owner may change status from **PROPOSED** to **ACCEPTED**. Approved decisions receive an effective date, trade-offs, affected files and a supersession reference if later changed. Open questions: `../questions/OPEN_QUESTIONS.md`.

| ID | Gegenstand | Status | Gate |
| --- | --- | --- | --- |
| ADR-000 | Produktvision / Offline / dauerhaft kostenfrei | PROPOSED | W01 |
| ADR-001 | Engine-, Schachregeln- und Vertriebslizenz | DECIDED (Offline-Bundle) / konkrete Vertriebs-Lizenzprüfung offen | W02/W07/W12 |
| ADR-002 | Python-/Tk-Shell und Glide Shell 0.6.2 (Glide v1.0.2) | DECIDED (23.11.2026; CairoSVG-Runtime separat offen) | W03/W06 |
| ADR-003 | Offline-Puzzle-Datenbank und >=1000 | DECIDED (20.000 im Installer) | W08 |
| ADR-004 | Datenhaltung, Backup und Nutzerpfade | PROPOSED | W09 |
| ADR-005 | Branding, Assets und Design-Eigentum | PARTIALLY DECIDED | W04/W06 |
| ADR-006 | Repository, Ressourcen und Produkt-Releases | DECIDED (Strategie) / Plattformfreigaben offen | W12 |
| ADR-007 | Bot-Profile und Schwierigkeitskalibrierung | OPEN | W07 |
| [ADR-008](ADR-008_DASHBOARD_OWNER_DECISIONS.md) | Dashboard-Entscheidungen E1–E5 | DECIDED (07.12.2026; E4 an Funktionsparität gebunden) / Umsetzung getrennt geführt | W03/W06/W10 |
| [ADR-009](ADR-009_GIT_ONEDRIVE_STORAGE.md) | Git- und OneDrive-Ablagevertrag (Q-025) | DECIDED (07.12.2026) / Migration NOT STARTED | W11 |
| [ADR-010](ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md) | Globale Navigation (Glide Shell) und Brett-Seitenfeld, SettingsView | DECIDED (11.12.2026) / Umsetzung Draft-PR, native Prüfung offen | W03/W06 |

Owner approval of a decision is not implementation, test, integration or acceptance evidence; ADR-008 and ADR-009 keep those states in separate columns. Do not silently treat README suggestions as accepted ADRs. Use `ADR_TEMPLATE.md` for new decisions.
