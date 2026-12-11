# Zielarchitektur – Chess & Chains

**V.0.4.1 · Stand 07.12.2026 · Glide Shell 0.15.0 und Bento 0.5.7 (Checkpoint `2a133b9494309034`).**

```text
Chess & Chains Host (Tk, AppHost, Fach- und UI-Adapter)
    ├── chess / game / engines / puzzles / storage / application
    └── Glide Bento 0.5.7 (Startseite, Visualisierung, About- und Produktfamilienansicht)
        └── Glide Shell 0.13.3 (Fenster, Laufzeitlebensdauer und öffentliche Controls)
```

Der Host kann auch direkt öffentliche Shell-Schnittstellen nutzen. Der
[Glide-Entwicklungsvertrag](../../GLIDE_DEVELOPMENT_CONTRACT.md) führt Pin,
Schichtenverträge und Rückmeldung. Für die fachliche Persistenz gelten weiterhin
die [Datenverträge](DATA_CONTRACTS.md).


## Implementierte Schichten

| Paket | Verantwortung | Darf importieren |
| --- | --- | --- |
| `glide_shell/` | Neutrales Tk-Fundament, Shell 0.13.3 | Standardbibliothek und Tk |
| glide_bento/ | Responsive Startseite, Diagramme und Softwarekatalog, Bento 0.5.7 | Öffentliche Shell-Schnittstellen und Tk |
| `chess/` | Regeln, FEN/SAN/PGN, Historie | nur stdlib |
| `engines/` | UCI-Prozess, Mock-Engine, Presets, MoveProvider | `chess` |
| `game/` | GameController, Worker, Spielmodi, Schachuhr, Sitzungsmodell | `chess`, `engines` |
| `puzzles/` | Modell, Importer, Packs, Session | `chess` |
| `storage/` | Pfade (`runtime_paths`), SQLite (`V1`–`V15`), Settings (`window_geometry`), Backup/Restore | `chess`, `game`, `puzzles`, `glide_shell.runtime_paths`, `glide_shell.window_geometry` |
| `application/` | Tk-freie Befehle (`commands`), Fehler (`errors`), Navigation (`navigation`), Unified Library (`library`), ViewModels (`viewmodels`), Analytik (`learning*`), Bento-DTOs (`study_tools`) | `chess`, `game`, `engines`, `puzzles`, `storage` (nie `tkinter` oder `glide_shell`) |
| `i18n/` | DE/EN-Kataloge | stdlib |
| `ui/` | Tk-App auf `AppHost`, Brett, Renderer, `modal_session`-Dialoge, Themes | alle obigen |

## E12 Studio Workspaces

Die Arbeitsbereiche für Studien, Eröffnungen, Endspiele und Stellungen sind
Host-Ansichten, keine neuen Fachimplementierungen. Opening Explorer und
Repertoire verwenden `chess.openings` und das bestehende Repertoire-Repository;
die Endspielklassifikation nutzt `chess.endgames`; gespeicherte Stellungen
verwenden `PositionDraft`, `PositionEditor` und die vorhandene Speicherung.
Die Tk-Ansichten betten `OpeningLabDialog`, `EndgameLabDialog` und
`PositionEditorDialog` ein. Übergaben an Studie, Analyse und Connected Learning
bleiben durch `NavigationState`, `AnalysisService`, bestehende Validatoren und
Trainingsverträge geregelt. Eine neue Datenbankmigration oder Änderung
frameworkverwalteter Dateien war nicht erforderlich.

Die anwendungsweite Befehls- und Ansichtsgrenze liegt in `application/`. Die Partielogik liegt in `game/`. `storage/` bündelt Datenbank und Einstellungen. Die Partiebibliothek reicht eine validierte `ChessGame` an den Controller. Ein Partiewechsel invalidiert dort ausstehende Bot-Aufträge.

`app/main.py` und das installierte Konsolenskript delegieren an
`src/chess_and_chains/__main__.py`. Die Tk-Runtime verwendet die Figurensets Original V.06, Draufsicht V.04.2
und Klassisch V.05.1. `--piece-set` wählt das Set für den jeweiligen Aufruf. Tk 9 liest Figuren und
optionale Brettvorschau direkt als SVG. Für die Figuren gibt es PNG-Atlanten
für Tk ohne SVG-Leser; für das 2D-Marmorbrett existiert ein vollständiger
Raster-Fallback (`_checkerboard_fallback`), der bei fehlender nativer
SVG-Unterstützung (vanilla Tk 8.6 auf Linux/Windows) ein getöntes Schachbrett
ohne neue externe Bibliotheken bereitstellt. Der Engine-Verbindungstest
übermittelt Daten aus dem Worker per Queue an den Tk-Thread. [UCI-Vertrag](UCI_CONTRACT.md)

## Vertragsgrenzen

1. Chess-Domäne hängt weder von Tkinter noch von Glide/Steps ab. UI hängt an typisierten Services, nicht an der Engine-Binärdatei.
2. Engine-Adapter spricht *UCI* zu einem separaten Prozess. Keine Engine-Library-API im Domain Core. Engine-Version, Dateipfad, CPU-Kompatibilität und Timeouts als konfigurierte Daten behandeln.
3. Züge intern UCI und objektbasierter Spielzustand, serialisiert FEN/PGN über den typisierten Rules-Port. Keine Schachregeln in Canvas-Event-Callbacks implementieren.
4. Puzzle-Import ist offline reproduzierbar: FEN vor dem ersten Zug; zuerst den ersten Gegnerzug anwenden, danach Nutzeraufgabe; alle Schritte validieren.
5. Runtime-Daten **außerhalb** Installations- und Git-Verzeichnissen unter geeigneten OS-Benutzerpfaden. Migrationsnummern und Rücksicherung.
6. Locale, Asset-Varianten und UI sind eigene Einstellungen. Fehlende Übersetzungen müssen auffallen.
7. Kein verpflichtender Server, Telemetrie, Update-Check oder ungefragter Download. Online-Funktion später nur mit transparenter Opt-in-Konfiguration.
8. Anbieterbibliotheken, Shell-Code, originale Artwork-Quellen, Rohdaten und gebaute Installer haben getrennte Herkunfts-/Rechtseinträge.

## Vorläufiger Stack

Python 3.11+ und Tk sind die Basis des Prototyps. Die CI prüft Python 3.11
und 3.14 auf Windows, macOS und Linux. Tk 9 mit SVG wurde auch lokal geprüft.
CairoSVG bleibt ein separater Forschungspfad gemäß ADR-002. Native
Installer- und Plattformabnahmen folgen dem [Testplan](../qa/TEST_PLAN.md).

## Schachkern – begrenzte W05-Entscheidung

Der Owner hat am 2026-11-20 einen eigenständig implementierten Regelkern
unter MPL-2.0 für W05 autorisiert. Die Domain bleibt ohne Drittanbieter-
Schachbibliothek, Tk, UCI und Dateisystem. `python-chess` ist GPLv3 und wird
nicht verwendet; `Chessnut` wird ebenfalls nicht übernommen. Diese begrenzte
Entscheidung klärt nicht die Stockfish-/Engine-Distribution. Der Owner wählte
zunächst Weg B für die UCI-Implementierung, bestätigte danach den
Sofortstart-Bot als Anforderung und beauftragte die Prüfung von Weg A. Diese
Prüfung ist keine Vertriebsfreigabe. Bis zur fachkundigen Prüfung bleiben
Gebündelte Stockfish-19-Ressourcen werden lokal vorbereitet. Öffentliche Weitergabe und Installer-Abnahme folgen [ADR-001](../decisions/ADR-001_ENGINE_LICENSE.md) und [ADR-006](../decisions/ADR-006_DISTRIBUTION.md).

## Zu verifizierende Testfälle

Königs- und Bauernzüge, Schachabdeckung, Umwandlung in alle Figuren, EP-Entzug der Deckung, beidseitige Rochaden, unzulässige Rochade durch Angriff, Zugwiederholung und 50/75-Züge-Regel, Patt, unzureichendes Material, FEN-Castling/EP, PGN-Roundtrip, Engine-Hänger, Engine-Absturz, Zug während Berechnung, Undo, Katalog-Integrität, native Skalierung.

Die typisierten Befehle und Ansichten für eine spätere Oberfläche stehen im [Bento-Integrationsvertrag](BENTO_INTEGRATION_READINESS.md).


Connected Learning ergänzt die Tk-freie Anwendungsschicht
`chess_and_chains.application`. Katalogauflösung, adaptive Auswahl und
Statistik verwenden die vorhandenen Puzzle-, Trainings- und
SQLite-Verträge. Die Tk-App bindet diese Dienste über vorhandene
Menüs und Dialoge ein. [Lernsystemvertrag](CONNECTED_LEARNING_CONTRACT.md)

Das E10 Analysis Studio läuft als zusätzlicher `WorkspaceHost`-Arbeitbereich.
Sein Tk-freies Readmodel kombiniert bestehende `AnalysisProgress`-, Varianten-
und Critical-Moment-Daten. Das visuelle Host-Widget besitzt keinen eigenen
Schachzustand: Originalstellungen und Engine-Varianten werden aus den
`ChessGame`-/`AnalysisResult`-Verträgen projektiert. Keine Engine-Suche,
Bewertungsumrechnung oder Trainingsvalidierung wird im Präsentationscode
dupliziert.
