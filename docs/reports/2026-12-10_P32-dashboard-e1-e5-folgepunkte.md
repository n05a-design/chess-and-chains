# Dashboard E1–E5: Folgepunkte nach PR #68

- **Datum:** 2026-12-10 · **Basis:** `main` `faf99cb` · **Version:** V0.4.1 (unverändert)
- **Referenz:** [ADR-008](../decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md), [Finalisierungsbericht #68](2026-12-07_E1-E5-dashboard-finalisierung.md), [P3.2-Bericht](2026-12-06_P32-dashboard-experience.md) (C1-7, C1-8)

PR #68 hat E1–E5 umgesetzt. Beim Abgleich gegen den Code blieben fünf Punkte offen. Dieser Bericht schließt sie und ändert keine Owner-Entscheidung.

## Befunde und Änderungen

| Punkt | Befund auf `main` | Änderung |
| --- | --- | --- |
| E4 Parität „Zuletzt“ | Die Paritätsmatrix aus #68 nennt `CommandId.LIBRARY_OPEN` als gemeinsamen Handler. `ChessHome.open_recent` rief die Öffner aber direkt auf, ohne Revisionsprüfung. Repertoires, die der alte Dialog listete, fehlten in „Zuletzt“. | `open_recent` nutzt für Partie, Studie, Stellung und Repertoire `LIBRARY_OPEN` (Revisionsprüfung inklusive). Analyseberichte behalten ihren Dialog. `recent_entries` nimmt Repertoires samt Revision auf. Leertext nennt Repertoires. |
| E3 aktive Kette | Der Hinweis „Beende oder verlasse die aktive Kette …“ wurde sofort von der Fokusansage des Bretts überschrieben und war nicht lesbar. | Der Hinweis überdauert die erste Fokusansage (`_held_notice`). Die Kette bleibt unverändert. |
| E5 Karte | Kartentext war fest im Katalog codiert („Chess & Chains, Glide und STEPS.“). | Namen und Logos kommen aus dem gebündelten `ECOSYSTEM_CATALOG.json` (Glide Shell), lokal über `CatalogLogoProvider`. Links öffnen nur im Katalogdialog nach Klick. |
| C1-7 Kopfuntertitel | Auf der Startseite stand der Brettstatus („LOKALE PARTIE · ZWEI PERSONEN“). | Außerhalb des Bretts nennt der Untertitel den Workspace („STARTSEITE“); auf dem Brett bleibt der Spielstatus. |
| C1-8 Leiste bei 560 px | Die Workspace-Leiste ignorierte die vorhandene Auto-Schmal-Schwelle (760 px) und blieb 200 px breit. | Die Leiste folgt `sidebar_narrow()` und wird so schmal, wie das längste Label erlaubt (144–200 px, ohne Abschneiden). |

## Nachweise (Linux/Tk 8.6, Xvfb, künstliche Daten)

| Befehl | Ergebnis |
| --- | --- |
| `python -m pytest -q tests` | 948 passed, 1 skipped (Exit 0) |
| `ruff check .` | PASS |
| `python -B scripts/build_brand_assets.py --check` | PASS (41 Ausgaben) |
| `python -B scripts/verify_glide_integration.py` | PASS (109 Host-Module) |

Neue Tests: `tests/test_home_experience.py` (Datumswechsel, Neustart als frisch geladenes Paket – eine zweite `ChessApp` im selben Prozess blockiert natives macOS-Tk mit py3.11 –, Öffnen bei aktiver Kette, fehlender Katalog, Repertoire über `LIBRARY_OPEN` mit veralteter Revision, E5-Kartendaten ohne Netzwerk, Kopfuntertitel und Leiste bei 560 px) und `tests/test_home_dashboard.py` (Repertoire-Eintrag mit Revision).

Sicht: [hell, DE, 560 px](assets/2026-12-10-dashboard-followup/hell-de-560.png) · [hell, EN, 1280 px, unten](assets/2026-12-10-dashboard-followup/hell-en-1280-unten.png)

**Nicht getestet:** macOS/Tk 9 und Windows nativ, Screenreader, `verify_original_application_workflows.py` (braucht Stockfish und 20k-Paket). Die visuelle Abnahme bleibt beim Owner.
