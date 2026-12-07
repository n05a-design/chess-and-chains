# ADR-008 – Dashboard-Entscheidungen E1–E5

Status: **DECIDED** (OWNER APPROVED) · Datum: 2026-12-07 · Entscheider: OWNER ·
Referenz: Owner-Auftrag „Owner Decisions & V0.5.0 Development Continuation“ vom
07.12.2026 im Projektchat.

Dieses ADR ist die führende Quelle für die fünf Dashboard-Entscheidungen. Andere
Dokumente verlinken hierher und wiederholen nur die für sie nötige Regel. Die
Freigabe betrifft die Entscheidung. Umsetzung, Prüfung, Integration und Abnahme
werden getrennt in der [Statusmatrix](#statusmatrix) geführt.

## Kontext und Entscheidungstreiber

Das Dashboard-Konzept vom 05.12.2026 (PROPOSED) und der Prototyp aus PR #55
ließen fünf Fragen offen: Fraktur-Headline (E1), Katalogwertung auf der
Tagesrätsel-Karte (E2), Auswahlregel des Tagesrätsels (E3), Entfernung des
separaten `DashboardDialog` (E4) und Erhalt der Karte „Weitere Programme“ (E5).
PR #65 (Paket 3.2, Dashboard Experience) hat diese Punkte bewusst nicht
entschieden.

## Gewählte Entscheidung

### E1 – Dashboard-Typografie

- Die große Dashboard-Headline verwendet *Manufacturing Consent Regular*.
  Text DE „Dein nächster Zug.“, EN „Your next move.“ (vorhandene
  Katalogschlüssel `home.headline`).
- Manufacturing Consent ist ausschließlich Display-Schrift: Wortmarke und
  diese Headline. Nicht für Fließtext, Tabellen, Eingabefelder oder
  gewöhnliche Bedienelemente. Alle übrigen Schriftrollen folgen dem
  [Designvertrag](../design/GLIDE_DESIGN_CONTRACT.md) und den gemeinsamen
  Glide-Designrichtlinien.
- Anforderungen an die Umsetzung: gleiche Darstellung in Light und Dark,
  saubere Skalierung bei 100/150/200 %, kein Abschneiden oder Überlauf in
  kleinen Fenstern (B11, B15), DE- und EN-Fassung, zugängliche Textentsprechung
  für assistive Technologien, Integration in die vorhandene Asset- und
  Rendering-Pipeline (`scripts/build_brand_assets.py`, `ui/brand_assets/`).
- Keine Schrift-Downloads zur Laufzeit. Die Schrift steht unter OFL-1.1
  ([Assetregister](../design/ASSET_REGISTER.csv), `FONT-MANUFACTURING-CONSENT`).
  Ob Pfadexport (wie die Wortmarke) oder gebündelte Schriftdatei: die
  Lizenzpflichten der gewählten Einbettungs- und Distributionsform werden vor
  der Integration geprüft und im Assetregister belegt.
- Die konkrete visuelle Ausführung bleibt Teil der persönlichen
  Produktabnahme.

### E2 – Keine Katalogwertung auf „Rätsel des Tages“

- Die Dashboard-Karte zeigt keine Katalogwertung. Zulässig sind nur
  tatsächliche Angaben: Brettvorschau, Seite am Zug, Aufgabenmotiv,
  Bearbeitungsstatus sowie Zuglänge oder Mattangabe, sofern fachlich korrekt.
- Puzzle Lab behält die Katalogwertung, Ratingfilter, Metadaten und
  Trainingsfunktionen unverändert.
- Keine erfundenen Schwierigkeits- oder Leistungskennzahlen.

### E3 – Deterministische lokale Auswahl des Tagesrätsels

- Auswahl anhand des lokalen Datums aus dem vorhandenen Offline-Katalog. Die
  implementierte Strategie (`application/daily_puzzle.py`, `daily_index`) bleibt
  erhalten; keine Neuentwicklung.
- Vollständig offline, keine externe API, keine Kontoanmeldung.
- Gleiches Datum und gleicher Katalogstand ergeben dasselbe Rätsel, auch nach
  Neustart. Datumswechsel und Katalog-Updates verhalten sich nachvollziehbar.
  Bereits bearbeitete Tagesrätsel werden korrekt als gelöst oder zu
  wiederholen gekennzeichnet. Fehlt der Katalog, erscheint ein verständlicher
  Leerzustand.
- Die bloße Auswahl verändert keine aktive Trainingskette.
- Ergänzt werden nur tatsächlich fehlende Regressionstests oder notwendige
  Korrekturen.

### E4 – Übersichtsdialog nur nach nachgewiesener Funktionsparität entfernen

- Der separate `DashboardDialog` (`ui/dashboard_dialog.py`, Aufruf
  `ChessApp._open_dashboard`) wird entfernt, **sobald** alle Funktionen,
  Informationen und Einstiegspunkte gleichwertig in Startseite oder Workspaces
  verfügbar sind. Die Freigabe ist an diese Bedingung gebunden.
- Vor der Entfernung entsteht eine Paritätsmatrix mit den Spalten: bisherige
  Funktion, bisheriger Einstiegspunkt, neuer Einstiegspunkt, gemeinsamer
  Command-Handler, Tastaturzugänglichkeit, Lokalisierung, Fehler- und
  Leerzustände, Testnachweis, Ergebnis.
- Zusätzlich geprüft werden Menüeinträge, Symbolleisten, Tastaturkürzel,
  Navigation, Dialogaufrufe, gespeicherte Einstellungen, Command-Registry,
  historische Nutzerabläufe sowie Verweise in Dokumentation und Hilfetexten.
- Keine Funktion geht verloren. Doppelte Einstiegspunkte bleiben nur mit
  fachlichem Grund. Optische Ähnlichkeit allein rechtfertigt keine Entfernung.
- Nach der Entfernung wird der Dialog in `retired_duplicates` des
  [Integrationsmanifests](../../GLIDE_INTEGRATION_MANIFEST.json) eingetragen.

### E5 – Gemeinsamer Software-Katalog bleibt als kompakte Bento-Karte

- Die Karte „Weitere Programme“ bleibt kompakt am Ende des Dashboards.
- Inhalt: Glide, STEPS, Chess & Chains und weitere Programme nur gemäß dem
  tatsächlichen gemeinsamen Produktkatalog. Grundlage ist der Owner-Vertrag aus
  PR #53 im [Glide-Entwicklungsvertrag](../../GLIDE_DEVELOPMENT_CONTRACT.md#über-chess--chains-und-gemeinsamer-produktkatalog).
- Visuell konsistent mit dem Ökosystem, ohne Dominanz gegenüber den
  Schachfunktionen und unter Wahrung der Chess-&-Chains-Identität. Nur
  tatsächliche Produktinformationen, gemeinsame Markenassets, korrekte
  Produktnamen und freigegebene Links.
- Offline darstellbar. Externe Seiten öffnen nur nach bewusster
  Benutzeraktion. Keine automatischen Netzwerkabfragen, keine Telemetrie.

## Statusmatrix

Spalten nach dem Owner-Auftrag vom 07.12.2026. Ein Eintrag gilt erst mit Beleg.
`–` heißt: nicht erreicht. Stand: `main` `5c69036` (nach PR #65). PR #65 hat
die Startseite nach `ui/home.py` verlegt und die Headline an schmale Fenster
angepasst, E1–E5 aber nicht entschieden.

| ID | Owner approved | Implemented | Tested | Integrated (`main`) | Visuell abgenommen | Native Produktabnahme | Rechtliche Vertriebsfreigabe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | 2026-12-07 | Ja (`home-headline-de.svg`/`en.svg` aus Manufacturing Consent Regular, `ui/branding.py`, `ui/home.py`, kein Font-Binary in der App) | Ja (`test_e1_manufacturing_consent_headline_renders_light_dark_locales_and_scaling`, `build_brand_assets.py --check`) | – (in Finalisierungs-PR) | – | – | OFL-1.1 Pfad-Outline dokumentiert (`ASSET_REGISTER.csv`) |
| E2 | 2026-12-07 | Ja, seit PR #55: Karte zeigt Seite, Ziel, Motive, Status, keine Wertung | Ja (`tests/test_daily_puzzle.py`, `test_e2_daily_puzzle_card_never_shows_catalogue_rating`) | Ja (PR #55, `7511e53`; Test im Finalisierungs-PR) | – | – | nicht erforderlich |
| E3 | 2026-12-07 | Ja, seit PR #55: `application/daily_puzzle.py` | Ja (inkl. Neustart, Katalog-Update, unveränderte aktive Kette) | Ja (PR #55, `7511e53`; Tests im Finalisierungs-PR) | – | – | nicht erforderlich |
| E4 | 2026-12-07 (bedingt) | Ja (`DashboardDialog` entfernt, `retired_duplicates` aktualisiert, Paritätsmatrix in `docs/reports/2026-12-07_E1-E5-dashboard-finalisierung.md`) | Ja (`test_e4_dashboard_dialog_retired_and_e5_ecosystem_card_compact_at_end`, `verify_glide_integration.py`) | – (in Finalisierungs-PR) | – | – | nicht erforderlich |
| E5 | 2026-12-07 | Ja: kompakte Karte `ecosystem` öffnet den gemeinsamen Produktkatalog (`show_software`) offline | Ja (`test_e4_dashboard_dialog_retired_and_e5_ecosystem_card_compact_at_end`) | Ja (Karte; Test im Finalisierungs-PR) | – | – | Markenexporte nach ADR-005 |

## Auswirkungen, Lizenzen, Risiken

- E1 berührt Asset- und Lizenzbestand (OFL-1.1). Ein Pfadexport vermeidet ein
  Schrift-Binary in der App, verlangt aber je Sprache und Skalierung einen
  Export. Eine gebündelte TTF verlangt OFL-Hinweis im Paket und eine Tk-seitige
  Ladeweise ohne Netzwerk. Die Wahl trifft die Umsetzung mit Nachweis.
- E4 birgt das Risiko verlorener Einstiegspunkte. Die Paritätsmatrix ist
  deshalb Abnahmevoraussetzung.
- Version bleibt V0.4.1. Eine Anhebung auf V0.5.0 braucht eine eigene
  Meilensteinprüfung und Freigabe.

## Verifikation / Rückbauplan

Umsetzung in einem abgegrenzten Dashboard-Finalisierungs-PR auf Basis von
`main` nach PR #65. Nachweis unter `docs/reports/` mit Befehl, Umgebung, Exitcode und
Commit; Sichtnachweise Light/Dark, DE/EN, 560 px und 1280 px. Rückbau über Revert
des Finalisierungs-PR; E2/E3 bleiben dabei unverändert.

## Abhängige Dokumente und Arbeitspakete

[Designsystem](../design/DESIGN_SYSTEM_BRIEF.md) ·
[Designvertrag](../design/GLIDE_DESIGN_CONTRACT.md) ·
[Abnahmeplan](../handover/HUMAN_ACCEPTANCE_PLAN.md) ·
[Roadmap](../roadmap/ROADMAP.md) · [Work Packages](../roadmap/WORK_PACKAGES.md) ·
W03, W06, W10.

## Bestätigung des Owners (Datum/Kommentar)

07.12.2026: E1, E2, E3, E5 OWNER APPROVED; E4 OWNER APPROVED unter der
verbindlichen Abnahmebedingung vollständiger Funktionsparität. Keine erneute
Freigabe der Entscheidungen nötig. Merges von Umsetzungs-PRs brauchen weiterhin
die jeweilige Freigabe.
