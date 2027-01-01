<p align="right"><a href="README.md">English</a> · <strong>Deutsch</strong></p>

<p align="center">
  <img src="assets/branding/icons/chess-and-chains-512.png" alt="App-Symbol von Chess &amp; Chains" width="96" height="96">
</p>

<h1 align="center">Chess &amp; Chains</h1>

<p align="center">
  <strong>Play. Think. Connect.</strong><br>
  Eine kostenlose, quelloffene und offlinefähige Desktop-Schach-App. Lokale Partien spielen, im Puzzle Lab trainieren und Brett, Figuren und Erscheinungsbild anpassen – ohne Konto und ohne Cloud.
</p>

<p align="center">
  <img alt="Status: Entwicklungsstand V.0.4.1" src="https://img.shields.io/badge/Status-V.0.4.1%20Entwicklungsstand-555">
  <img alt="Python 3.11 bis 3.14" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-2447D8">
  <a href="LICENSE"><img alt="Lizenz MPL-2.0" src="https://img.shields.io/badge/Lizenz-MPL--2.0-2447D8"></a>
  <img alt="CI: Windows, macOS, Linux" src="https://img.shields.io/badge/CI-Windows%20%C2%B7%20macOS%20%C2%B7%20Linux-171920">
  <a href="https://github.com/n05a-design/chess-and-chains/actions/workflows/checks.yml"><img alt="Checks" src="https://github.com/n05a-design/chess-and-chains/actions/workflows/checks.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#bildschirmfotos"><strong>Bildschirmfotos</strong></a> ·
  <a href="#entwicklerstart">Schnellstart</a> ·
  <a href="#geplanter-funktionsumfang">Funktionen</a> ·
  <a href="#was-bereits-vorhanden-ist">Projektstand</a> ·
  <a href="docs/roadmap/ROADMAP.md">Roadmap</a> ·
  <a href="CONTRIBUTING.md">Mitwirken</a> ·
  <a href="README.md">English</a>
</p>

<p align="center"><sub>V.0.4.1 (04.12.2026) · Glide Shell 0.27.3 · Glide Bento 0.16.2 (Glide-System V1.141.56) · <a href="CHANGELOG.md">Änderungsverlauf</a> · <a href="docs/governance/GOVERNANCE.md#projektversion">Versionspflege</a> · <a href="START_HERE.md">Einstieg</a> · <a href="MANIFEST.md">Manifest</a> · <a href="docs/questions/OPEN_QUESTIONS.md">Offene Fragen</a></sub></p>

Im Menü **Vernetztes Lernen** lassen sich persönliche Übungen prüfen, Ketten fortsetzen und Lernstatistiken einsehen.
Der optionale lokale Schach-Coach ist standardmäßig deaktiviert. Das Analysis
Studio zeigt auch ohne Modell geprüfte deterministische Fakten; LM-Studio-
Einrichtung und Modellauswahl erfolgen nur als ausdrückliche Loopback-Aktionen.

Die **Studienwerkstatt** ist über die Startseite oder das Spielmenü erreichbar.
Sie durchsucht lokale Studien, filtert Favoriten und archivierte Inhalte und
bearbeitet ausgewählte Studien direkt im integrierten Arbeitsbereich. Brett und
Variantenbaum bleiben synchron; der vorhandene Editor verarbeitet Kommentare
und Annotationen. Analyse und validierte persönliche Übungen übernehmen den
Kontext der gewählten Studienstellung. Die Arbeitsbereichsleiste bietet
außerdem **Eröffnungen**, **Endspiele** und **Stellungen**: Der Opening
Explorer verwendet ausschließlich lokale Partien, Studien und Repertoires und
zeigt nur tatsächlich vorhandene Zählwerte. Das Endgame Lab trennt
regelbewiesene Ergebnisse und begrenzte Beweise von kuratierten oder
unbewiesenen Übungen. Engine-Einschätzungen bleiben getrennt; Tablebase- oder
Theorieergebnisse werden nur mit lokaler Quelle behauptet. Gespeicherte
Stellungen lassen sich im vorhandenen Editor prüfen, speichern, analysieren,
spielen und als Übung verwenden.
Import/Export und spezielle Werkzeuge können weiterhin eigene Dialoge öffnen;
alle Daten bleiben lokal.

## Bildschirmfotos

Echte Aufnahmen der laufenden Tk-App (Entwicklungsstand V.0.3.0 mit den neuen Logos, Windows 11, Tk 9.0.4, 26.11.2026). Das Signet in der Kopfzeile übernimmt die gewählte Themenfarbe.

<p align="center">
  <img src="marketing/screenshots/2026-11-26/main-cobalt-original.png" alt="Hauptfenster, helles Design, Kobaltblau, Figurenset Original V.06" width="49%">
  <img src="marketing/screenshots/2026-11-26/main-dark-classic.png" alt="Hauptfenster, dunkles Design, Figurenset Klassisch V.05.1" width="49%">
</p>
<p align="center">
  <img src="marketing/screenshots/2026-11-26/main-sky-top.png" alt="Hauptfenster, helles Design, Himmelblau, Figurenset Draufsicht V.04.2" width="49%">
  <img src="marketing/screenshots/2026-11-26/about-dialog.png" alt="Info-Dialog mit dem vollfarbigen Markenemblem" width="34%">
</p>

## Geplanter Funktionsumfang

- Offline gegen lokale UCI-Engines spielen, ohne Benutzerkonto oder Pflichtserver.
- Mehrere einstellbare Spielstärken und später unterschiedliche Bot-Charakteristiken.
- Lokale Rätselpakete mit **Lichess-Puzzle-Rating ab 1000**; das Rating ist nicht mit persönlicher Schach-Elo gleichzusetzen.
- Eigenes visuelles Erscheinungsbild mit modularen SVG-Figurensets, Brettdesigns und Themes.
- Lokale Partien, Trainingsverlauf, PGN/FEN und langfristig eine Taktik-Analyse.
- Windows und macOS zuerst, Linux nach gesonderter Qualitätssicherung.

GitHub ist der Entwicklungsort und beschreibt, wie das fertige Produkt funktionieren soll. Nach Fertigstellung und Freigabe erscheint die App auch auf GitHub und steht zusammen mit den anderen Programmen im hauseigenen Software-Katalog kostenlos zum Download bereit.

## Was bereits vorhanden ist

Der **GUI-freie Python-Regelkern** unterstützt legale Züge, FEN/SAN/PGN, Remisregeln und Rückgängig/Wiederholen. Die Tk-Desktop-Anwendung nutzt **Glide Shell 0.27.3 und Glide Bento 0.16.2** aus dem gemeinsamen [E07-Checkpoint](GLIDE_INTEGRATION_MANIFEST.json) als technisches Fundament (`AppHost`, `window_lifetime`, `modal_session`, `desktop_adapter`, `action_picker`, `window_geometry`, `system_appearance`, `motion`, `runtime_paths`, `command_history`, `text_fit`, `custom_controls`) bei voller Wahrung der Markenidentität **Connected System** (Light-/Dark-/System-Theme mit WCAG 2.2 AA Kontrast). Perft- und Golden-Tests decken die Umsetzung ab. Der Regelkern erkennt tote Stellungen in blockierten Bauernstrukturen und in begrenzten, auch verzweigten Zugfolgen und bestimmt das Ergebnis nach Zeitablauf. Was sich nicht beweisen lässt, bleibt spielbar. Die Inhaberabnahme steht aus.

Der lokale Tk-Prototyp umfasst folgende Funktionen.

- Partie für zwei Personen und **Bot-Modus** (Bot spielt Weiß oder Schwarz) über einen asynchronen Game-Controller,
- **Connected System** mit eigener Wortmarke, drei auswählbaren Figurensets (Original V.06, Draufsicht V.04.2, Klassisch V.05.1) als Original-SVGs (je 12 Einzelfiguren + PNG-Atlas-Fallback),
- asynchroner UCI-Prozessadapter mit projekteigener Mock-Engine für Tests und separat lokal geprüftem Stockfish 19 auf macOS,
- sechs datengetriebenen Bot-Stufen (Optionen nur, wenn die Engine sie anbietet; Spielstärke **nicht kalibriert**),
- **Puzzle Lab** mit fünf projekteigenen Demo-Rätseln und Import eigener Paketordner. Unter **Rätselpakete…** lassen sich lokale Pakete öffnen. Die App merkt sich das zuletzt geöffnete Paket und speichert den Fortschritt je Paket. Der [Offline-Builder](data/puzzle_packs/README.md) verarbeitet CSV im Lichess-Format ab Rating 1000,
- Remisanspruch bei dreifacher Wiederholung oder nach der 50-Züge-Regel, auch durch Ansage eines legalen Zugs,
- lokaler SQLite-Speicherung für Rätselfortschritt und Partien. Die Partiebibliothek öffnet gespeicherte Partien im Zweispielermodus und übernimmt das PGN-Ergebnis. Bei neu gespeicherten Partien bleiben Aufgabe, Remisanspruch und ein eventuell angesagter Zug erhalten. Über die Bibliothek lässt sich pro Vorgang eine UTF-8-PGN-Datei importieren oder exportieren. Einstellungen liegen in JSON, die Oberfläche ist auf Deutsch und Englisch verfügbar.
- Stellungsaustausch unter „Spielen“ → „Stellung austauschen…“. Die aktuelle FEN steht beim Öffnen im Eingabefeld. Eine FEN lässt sich einfügen, kopieren oder als `.fen` öffnen und speichern. „Stellung spielen“ startet eine lokale Partie zu zweit ab dieser Position mit neuem Zugverlauf.

Der Inhaber hat die Original-SVG-Figuren unter MPL-2.0 freigegeben. Tk 9 zeichnet ihre SVGs direkt. Ältere Tk-Versionen verwenden die daraus erzeugte PNG-Grafiktafel. Zeitkontrollen, Analyse, Studien und verbundene Lernketten sind im [Funktionsinventar](docs/roadmap/FUNCTIONAL_CORE.md) erfasst. Die sechs Offline-Build-Eingaben und alle 20.000 Lichess-Aufgaben wurden lokal geprüft. Stockfish 19 lud auf macOS arm64 das separate NNUE. [Prüfnachweis](docs/reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md) Die [beschlossene Vertriebsstrategie](docs/decisions/ADR-006_DISTRIBUTION.md) verlangt kostenlose vollständige Offline-Installer mit Stockfish 19, NNUE, 20.000 Lichess-Rätseln und Originalassets. LM Studio bleibt optional. Konkrete Lizenzprüfung, native Installer-Abnahmen und die öffentliche Erstfreigabe stehen aus.

Über „Brett als Text…“ lassen sich in Partien und Rätseln besetzte Felder
und legale Zielfelder als Listen lesen. Pfeiltasten wählen einen Eintrag.
Enter wechselt von der Figur zum Ziel und spielt den dort gewählten Zug.
Escape schließt das Textbrett.

In der Partiebibliothek können mehrere Suchbegriffe kombiniert werden,
etwa ein Spielername und eine Veranstaltung. Enter wechselt vom Suchfeld
zur Trefferliste. Öffnen und PGN-Export verwenden die ausgewählte Partie.

Im Rätsellabor zeigt „Lernstand“ alle Aufgaben, ungelöste Aufgaben oder
bereits versuchte Aufgaben ohne fehlerfreie Lösung. Pro Aufgabe bleiben
Versuchsanzahl, beste Lösungszeit und die Angaben zum letzten Versuch
lokal verfügbar.

„Rätsel neu starten“ setzt dieselbe Aufgabe auf die Startstellung nach dem
Aufbauzug zurück. Hinweise zeigen zuerst die Figur und dann das Zielfeld.
Unter „Züge“ oder in der Partiebibliothek öffnet „Partie nachspielen…“ eine
eigene Ansicht. Die Zugliste und die Links-/Rechts-Tasten wechseln die Stellung.

Über dem Brett schaltet **Marmorbrett in 3D** die schräge Marmoransicht
ein und aus. Beide Ansichten spielen dieselbe Partie. Die Ansicht
übernimmt Zugrechte, Orientierung, Zugliste und Rückgängig-Verlauf.

## Anwendung bedienen

Die Bento-Startseite führt zum Brett, zum Archiv, zu Studien und zum Training.
Die Studienwerkstatt bündelt Studien, Eröffnungen, Endspiele und gespeicherte
Stellungen in eigenen Arbeitsbereichen.
Öffne das Brett, um zu spielen oder zur laufenden Partie zurückzukehren.
Über **Startseite** im Spielmenü wechselst du zurück zur Übersicht.
**Weitere Programme** und **Systeminformationen** zeigen den mitgelieferten
Katalog offline. Ein ausgewählter Link öffnet sich im Browser.

## Entwicklerstart

Python 3.11–3.14 mit Tk. Klon außerhalb von OneDrive/iCloud anlegen und der
[Entwicklungsumgebung](docs/development/DEVELOPMENT_SETUP.md) folgen
(macOS und Windows).

```bash
python3 scripts/dev_environment.py setup   # .venv mit editierbarem Paket und pytest
source .venv/bin/activate                  # Windows: .venv\Scripts\Activate.ps1
python scripts/ci_tests.py headless
python -m chess_and_chains --version
python -m chess_and_chains --headless-check
python -m chess_and_chains
```

Für einen sauberen Start außerhalb einer IDE oder eines Editors:

```bash
python3 start_chess_and_chains.py          # isoliert Bytecode-Cache und startet ohne PYTHONPATH
# oder per Doppelklick auf "Start Chess & Chains.command" im macOS-Finder
# oder als eigenständiges macOS-Bundle bauen und starten:
python3 packaging/macos/build_app.py && open "build/macos/Chess & Chains.app"
```

In der aktivierten `.venv` funktionieren `chess-and-chains` und `python -m chess_and_chains` aus jedem Verzeichnis ohne `PYTHONPATH=src`.

Eine bereits lokal installierte UCI-Engine kann zur Entwicklung über `CHESS_AND_CHAINS_ENGINE=/pfad/zur/engine` oder *Engine-Einstellungen…* genutzt werden; die App lädt niemals Engines herunter. Der Standardaufruf öffnet den lokalen Tk-Prototyp; `--headless-check` prüft die Verfügbarkeit ohne Fenster. Für Tk-Unterstützung muss die Python-Installation Tk enthalten. Der Regeldomänenkern hat keine Laufzeitabhängigkeit auf eine Schachbibliothek.

*Engine testen* prüft den UCI-Handshake und wartet auf `readyok`. Bei Erfolg zeigt der Dialog den Namen und die Zahl der gemeldeten Optionen. Der Testlauf beendet seinen Prozess. Die Schaltfläche *Speichern* übernimmt den Pfad.

Mit Tk 9 lässt sich ein lokaler Brettentwurf für einen Programmaufruf in der App anzeigen. Beispiel: `python -m chess_and_chains --board-design assets/boards/source/board-template.svg`. Die [SVG-Lieferanleitung](assets/boards/source/README.md) beschreibt die Formate für Gesamtbretter und einzelne Felder.

`python -m chess_and_chains --piece-set original|top|classic` wählt das Figurenset für die Sitzung. `--piece-set original` (V.06, Vorderansicht-Design) ist der Standard. `--piece-set top` lädt die Draufsicht-Figuren (V.04.2) und `--piece-set classic` die klassischen Silhouetten (V.05.1). Das veraltete Argument `--piece-view top` bleibt unterstützt. Alle drei Sets nutzen [editierbare Einzel-SVGs](assets/chess_pieces/source_svg/README.md) und einen per-Set PNG-Atlas-Fallback für Tk ohne SVG-Unterstützung. Das Figurenset lässt sich auch zur Laufzeit im Dialog **Darstellung…** oder über das Menü wechseln.

Der [lokale 3D-Prototyp mit kühlem Marmor](app/marble_3d/README.md) startet
im Checkout mit `python app/marble_3d/server.py`. Zwei Personen spielen
am selben Gerät über den vorhandenen Regelkern. Die Partie lässt sich als
PGN speichern. [Editierbarer Spielsatz und Grafikstudien](design/source/marmor-3d/README.md)

## Lizenz

Eigene Quelltexte sind als **MPL-2.0** vorgesehen. Der W05-Regelkern wird eigenständig implementiert. **Stockfish ist GPLv3**, ebenso sind weitere Drittkomponenten separat zu prüfen. Für die öffentliche Weitergabe gelten die konkreten Lizenz-, Quellen- und Artefaktprüfungen nach [ADR-001](docs/decisions/ADR-001_ENGINE_LICENSE.md). Die offiziellen Downloads sollen stets kostenlos bleiben; MPL/GPL verbieten Dritten jedoch keine entgeltliche Weitergabe.

[Rechte- und Lizenzstrategie](docs/legal/LICENSE_STRATEGY.md) · [Dritthinweise](THIRD_PARTY_NOTICES.md) · [Design-/Asset-Verzeichnis](docs/design/ASSET_REGISTER.csv) · [Copilot-Aufträge](prompts/README.md)

*Chess & Chains ist ein unabhängiges Projekt und nicht mit Lichess, Stockfish oder Drittanbietern verbunden.*
