# ADR-010 – Globale Navigation und Brett-Seitenfeld

Status: **DECIDED** (OWNER APPROVED) · Datum: 2026-12-11 · Entscheider: OWNER ·
Referenz: Owner-Entscheidung „Chess & Chains – Owner-Entscheidung zur Navigation
und Workspace-Architektur“ vom 11.12.2026.

Die Entscheidung ist getroffen. Umsetzung, Prüfung und Abnahme haben eigene
Stände (siehe [Umsetzungsstand](#umsetzungsstand)); die Owner-Freigabe ist kein
Prüf- oder Abnahmenachweis.

## Kontext

Bis Glide Shell 0.14 trug das Hauptfenster zwei Seitenleisten-Begriffe: die
Shell-Workspace-Leiste und das fachliche Seitenfeld am Brett. Beide hingen an
`sidebar_visible`/`sidebar_narrow`. Shell 0.15.1 bis 0.17.0 liefern eine
gemeinsame Seitenleiste mit drei Zuständen (D113), `Workspace.sidebar=False`
für Bereiche mit eigenem Seitenfeld, einen Fenster-ScrollRouter und die
gemeinsame `SettingsView` mit „Über diese App“, „Weitere Projekte“ und
„Lizenz und Premium“.

## Entscheidung

1. **Globale Navigation** kommt ausschließlich aus Glide Shell 0.17.0
   (`WorkspaceHost`): Zustände `expanded`, `compact`, `hidden`; der
   Einstellungsknopf steht dauerhaft unten in der Navigation. Chess & Chains
   baut keine eigene Zustandsmaschine für die Hauptnavigation.
2. **Brett** (`board`) bringt ein eigenes Kontext-Seitenfeld mit Spielerinfo,
   Uhren, Zugnotation, Partiestatus, geschlagenen Figuren und Materialbilanz,
   Partieaktionen sowie kontextbezogenen Analyse- und Trainingsaktionen. Die
   Schachlogik bleibt in Chess & Chains; nichts davon wandert in die Shell.
3. Das Brett nutzt `Workspace.sidebar=False`. Der gespeicherte globale Zustand
   (`nav_sidebar_state`) bleibt unverändert; beim Verlassen des Bretts kehrt die
   vorherige Navigation zurück. Seit PR #124
   (02.01.2027) führt der Navigationsknopf am Brett zur Startseite und zeigt dort
   die Navigation. Nur eine ausgeblendete Navigation wird dabei ausgeklappt.
4. Das Brett-Seitenfeld hat eigene Zustände (`sidebar_visible`,
   `sidebar_narrow`). Globale Seitenleiste und Brett-Seitenfeld werden nicht
   vermischt. Seit PR #126 (02.01.2027, Vorgabe des Inhabers) steuern nur der Pfeil
   im Seitenfeld und das Menü „Ansicht“ das Feld, nicht mehr die Kopfzeile.
5. Rückweg: Kopfzeile (Startseite, Navigation), Menü „Ansicht“ und
   Befehle; Einstellungen bleiben über Navigationsfuß, `Cmd/Ctrl+,` und Menü
   erreichbar. Die Kopfzeile hat seit PR #124 keinen Design- und Einstellungsknopf mehr.
6. Navigation setzt keinen Zustand zurück: Stellung, Partieverlauf, Uhren,
   gewählte Variante, Zugposition, Brettorientierung und Arbeitskontext bleiben.
7. Brettgröße hat Vorrang. Prüfgrößen 480×560, 860×700, 1280×800 und
   maximiert, Light/Dark, DE/EN, Windows und macOS nativ.
8. Framework-Übernahme nur aus Checkpoint 240d2b60 nach vollständiger
   Upstream-Qualifikation, genau ein ScrollRouter je Fenster, keine direkten
   Änderungen an verwalteten Frameworkdateien. `SettingsView` mit Über, Weitere
   Projekte und Lizenz über die Frameworkverträge; alle Schachfunktionen
   bleiben kostenlos, keine Premium-Sperren.
9. Endqualifikation und Merge erst auf stabilisiertem `main` nach PR #86 (CI; erfüllt: PR #86 integriert, PR #87 auf `main` 774c76eb).
   Keine konkurrierenden Änderungen an der CI-Architektur, keine automatische
   Merge-Freigabe, keine Änderungen an Glide oder STEPS in diesem Auftrag.

## Umsetzung (Abbildung im Code)

| Regel | Ort |
| --- | --- |
| 1 | `ui/app.py`: `WorkspaceHost(... sidebar_state=_initial_nav_state(), on_sidebar_state=_store_nav_state, on_settings=open_settings, compact_below=SIDEBAR_AUTO_NARROW_WIDTH, toggle_in_actionbar=False)` |
| 2, 4 | `OWN_SIDE_PANEL_WORKSPACES = {"board"}`; `toggle_sidebar`/`toggle_sidebar_narrow` steuern nur das Brett-Seitenfeld |
| 3 | `_build_workspace_registry`: `sidebar=workspace_id not in OWN_SIDE_PANEL_WORKSPACES`; Migration einmalig aus `sidebar_visible`/`sidebar_narrow` per `workspaces.migrate_sidebar_state` |
| 3 | `set_nav_state` aus dem Einstellungsfenster am Brett: gespeichert, wirksam beim Verlassen; `toggle_nav_sidebar` führt dort zur Startseite |
| 5 | `pack_header_controls` kontextabhängig; Menü „Ansicht → Navigation“, Überlaufmenü „Startseite“ |
| 8 | `ui/scroll_routing.py` re-exportiert `glide_shell.workspaces`; `ui/settings_window.py` (`SettingsView`, `product_pages`, `license_pages`, keine Premium-Funktion) |

## Umsetzungsstand

| Stufe | Stand |
| --- | --- |
| Entscheidung | DECIDED (11.12.2026) |
| Umsetzung | PR #87 (gemergt, Main `90b8a464`) und PR #88 (Nachführung der drei nach dem Merge fehlenden Commits, Draft, Merge nur durch den Owner) |
| Automatisierte Prüfung | Linux/Tk 8.6, künstliche Daten: `tests/test_navigation_architecture.py`, `tests/test_settings_window.py`, volle Suite |
| Native Prüfung Windows | AUSGEFÜHRT auf TVT0325 (Python 3.14.7, Tk 9.0.4, 100 % Skalierung), Fensteraufnahmen per `PrintWindow`; kein High-DPI, kein Screenreader, keine physische Tastatur; Details im [Integrationsbericht](../reports/2026-12-12_V05-final-integration-gate.md) |
| Native Prüfung macOS | OFFEN (kein Mac verfügbar) |
| Owner-Abnahme | OFFEN |

## Folgen

- Neue Workspaces mit eigenem Seitenfeld tragen sich in
  `OWN_SIDE_PANEL_WORKSPACES` ein, statt eine zweite Navigation zu bauen.
- V.0.5.0: Die Paritätsprüfung (Live-Vorschau, Figurenvorschau, Brettbild,
  Engine-Einstieg) ist erfolgt ([Bericht](../reports/2026-12-12_V050-unified-appearance-integration.md)).
  „Erscheinungsbild…“ öffnet die Kategorie `appearance` des Einstellungsfensters;
  der `AppearanceDialog` ist nicht mehr erreichbar und bleibt nur als
  Kompatibilitätsmodul, bis das verwaltete Manifest ihn nicht mehr führt. Die
  globale Navigationspräferenz und das Brett-Seitenfeld bleiben unabhängig von
  rein visuellen Einstellungen.
- Upstream-Befunde für Glide (nicht in diesem Auftrag behoben): `SettingsView`
  bindet das Mausrad zusätzlich per `bind_all`/`unbind_all` statt über den
  ScrollRouter; Auswahllisten über vier Einträge zeigen im eingebauten
  `OptionMenu` Roh-IDs statt `choice_labels`; unter etwa 600 px Breite
  überlappt das Suchfeld den Titel. Chess & Chains umgeht die ersten beiden
  über die Verträge (`ScrollRouter.register`, `renderers=`); die Kopfzeile
  bleibt Upstream-Befund.
- Das Brett erzwingt wie auf `main` eine Mindestfenstergröße von 860×700; die
  Prüfgröße 480×560 gilt deshalb nur außerhalb des Bretts (vorbestehend, kein
  Teil dieser Änderung).
