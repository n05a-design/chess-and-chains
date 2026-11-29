# Windows-Tk-Laufzeit nach PR #29

Basis `1fdd8cc33ab699aec4c6cbd81fd1b01c31b5d3c1`. Korrektur auf
`fix/windows-tk-ci-runtime`. Status **lokal geprüft**. Native
Windows-Abnahme der Korrektur steht aus.

## Befund auf GitHub Actions

| Windows, native Tk | Python | Tests | Serielle Laufzeit | Ergebnis |
| --- | --- | ---: | ---: | --- |
| IV-A Main | 3.11 | 160 | 257,996 s | Erfolgreich |
| PR #29 | 3.11 | 163 | 164,025 s | Erfolgreich |
| PR #29 Branch-Push, erster Versuch | 3.11 | 163 gesammelt | 270 s | Zeitlimit bei Live-Preview |
| PR #29 Branch-Push, Wiederholung | 3.11 | 163 | 192,612 s | Erfolgreich |
| Main nach PR #29 | 3.11.9 | 163 gesammelt | 270 s | Zeitlimit bei der Vorschau vor Save |
| Main nach PR #29 | 3.14.10 | 163 | 117,404 s | Erfolgreich |

Quellen: [IV-A Main](https://github.com/n05a-design/chess-and-chains/actions/runs/46185911020),
[PR #29](https://github.com/n05a-design/chess-and-chains/actions/runs/46208852254),
[Branch-Push](https://github.com/n05a-design/chess-and-chains/actions/runs/46208824359),
[Main nach PR #29](https://github.com/n05a-design/chess-and-chains/actions/runs/46213346004),
[Main Windows Python 3.11](https://github.com/n05a-design/chess-and-chains/actions/runs/46213346004/job/141191749132).
Der Main-Runner meldete Windows Server 2025 mit Image
`windows-2025-vs2026`. Die einzelnen Support-Skips bleiben dem
bestehenden CI-Vertrag unterworfen.
Die native SVG-Probe wurde unter Windows 3.11 übersprungen und unter 3.14 ausgeführt.

Aus den Startzeiten aufeinanderfolgender Tests ergeben sich für den Main-Lauf
ungefähre Modulzeiten. Beim abgebrochenen Lauf reicht das letzte Intervall
bis zum Zeitlimit. Diese Differenzen enthalten auch
Cleanup und Log-Ausgabe.

| Modul | PR Windows 3.11 | Main Windows 3.11 | Main Windows 3.14 |
| --- | ---: | ---: | ---: |
| `test_board_ui` | 4,2 s | 7,7 s | 6,8 s |
| `test_app_integration` | 84,4 s | 145,6 s | 82,2 s |
| `test_final_audit` | 1,3 s | 0,9 s | 0,7 s |
| `test_glide_shell_integration` | 46,1 s | 63,6 s | 23,2 s |
| `test_regression_audit` | 28,1 s | 50,3 s | 4,4 s |

Teure Einzeltests im abgebrochenen Lauf waren die Logo-Rollen mit
Theme-Wechsel (19,9 s), der Materialleisten-Kontrast über alle Themes
(19,8 s), Figurenwiederverwendung in Spiel und Rätseln (14,0 s),
das monochrome Header-Logo über alle Themes (11,2 s) und der erzwungene
PNG-Atlas-Test (9,7 s). Der zuletzt gestartete Save-Test lief rund 3,8 s
bis zum globalen Zeitlimit. In beiden Timeout-Stacks war die vollständige
PNG-Atlas-Erzeugung in `PhotoImage` aktiv.

Die Figurenvorschau erzeugte pro Aktualisierung einen vollständigen
Renderer, auch bei unverändertem Figurensatz. Der PNG-Pfad las und
Base64-kodierte dabei den gesamten Atlas neu. Der Atlas misst je Satz
1536 × 2968 Pixel, entsprechend rund 17,4 MiB RGBA-Nutzdaten vor
Tk-internen Zusatzkosten. Der lokal gemessene Anteil dieser
Operation erklärt einen konkreten, vermeidbaren Kostenblock. Die
Laufzeitstreuung auf Windows und weitere besonders langsame Vorgänge
sind aus den Zeitstempeln allein nicht vollständig erklärbar.

Im Windows-3.11-Main- und im erfolgreichen 3.11-PR-Lauf traten jeweils
24 Tcl-Hintergrundwarnungen aus `ttk::ThemeChanged` auf. Im 3.14-Main-Lauf
trat keine auf. Tk plant die Theme-Benachrichtigung als internen
Idle-Callback ein. Tk 8.6.13 lässt ihn bei der Fensterzerstörung ausstehen,
Tk 8.6.14 bricht ihn beim Abbau ab. Diese Arbeit liegt außerhalb der
Python-Timerverwaltung von `AfterScope`. Die vorhandenen Windows-Logs
weisen die genaue Tk-Patchversion nicht aus. Die Warnungen allein sind
kein Nachweis für den Laufzeitunterschied.
[Tk 8.6.13](https://github.com/tcltk/tk/blob/core-8-6-13/generic/ttk/ttkTheme.c) ·
[Tk 8.6.14](https://github.com/tcltk/tk/blob/core-8-6-14/generic/ttk/ttkTheme.c)

## Korrektur

- Die Erscheinungsvorschau hält sechs Bilder für die Lebensdauer des
  Dialogs. Theme-Wechsel färben die Vorschaufelder im Canvas um, Änderungen
  ohne visuelle Auswirkung behalten das vorhandene Layout. Der Wechsel
  des Figurensatzes ersetzt die Bilder, das Schließen gibt sie frei.
- Tk lädt den vorhandenen PNG-Atlas direkt aus der Paketressource.
  Renderer desselben Tk-Interpreters teilen den unveränderten Atlas
  nach Satz und Asset-Version. Eine schwache Referenz hält keinen
  Atlas nach Ende seiner Nutzung am Leben. Einzelbilder bleiben
  nach Größe beziehungsweise PNG-Band getrennt und der Cache bleibt
  begrenzt. Ein anderer Interpreter lädt seinen eigenen Atlas.
- Die Hauptanwendung vermeidet wiederholte Set-, Design- und
  Perspektivwechsel bei identischen Werten. Ttk-Stile werden nur bei
  neuer Palette oder Typografie installiert. Das Dreifach-Alias der
  Figurenrenderer am Brett entfällt, damit ein Rückwechsel wieder
  tatsächlich den gewünschten Satz rendert.
- Legacy-Tk verarbeitet die wartende Theme-Arbeit als Idle-Arbeit vor
  der Zerstörung des Roots. Die eigenen App-Timer und Transitionen sind
  zu diesem Zeitpunkt geschlossen. Die nativen Tests teilen die
  Root-Verwaltung und sammeln Widget-Zyklen im Tk-Thread ein.
- Der serielle CI-Runner gibt auf beiden Python-Versionen Tcl- und
  Tk-Patchversion, Modulzeiten und die zehn langsamsten Tests inklusive
  Cleanup aus. Job-Matrix, 270-Sekunden-Watchdog und fachliche Prüfschritte
  bleiben erhalten.

## Prüfung und Reproduktion

macOS 27.2.1 (Build 26B131), Apple Silicon, Python 3.14.5,
Tk 9.0.3. Zwei getrennte Arbeitsbäume und isolierte Daten.
Die gezielte Messung öffnet fünf Erscheinungsdialoge nacheinander,
ändert pro Dialog zehnmal das Theme und zehnmal die Hinweisanzeige
und schließt den Dialog. Im PNG-Lauf wird der vorhandene Fallback
erzwungen. Gezählt wurden echte `PhotoImage`-Konstruktionen. Die
Speicherwerte sind Peak RSS des jeweiligen Prozesses aus
`/usr/bin/time -l`.

| Messung | Basis | Korrektur |
| --- | ---: | ---: |
| Vorschau, native SVG-Laufzeit | 0,536 s | 0,192 s |
| Vorschau, native SVG-Bilder | 630 | 30 |
| Vorschau, erzwungene PNG-Laufzeit | 67,036 s | 3,334 s |
| Vorschau, vollständige PNG-Atlas-Ladevorgänge | 105 | 5 |
| Vorschau, PNG-Teilbilder | 630 | 30 |
| Vorschau, Peak RSS im PNG-Lauf | 170,7 MiB | 167,5 MiB |
| Serielle native GUI-Suite | 89,064 s für 163 Tests | 95,141 s für 167 Tests |
| GUI-Suite, Peak RSS | 520,1 MiB | 600,1 MiB |

Im PNG-Versuch entfielen 66,601 s vorher und 3,163 s nachher auf
die vollständige Atlas-Erzeugung. Der Gewinn kommt in dieser
Messung aus vermiedenen Initialisierungen. Die einzelne
Atlas-Dekodierung beschleunigte sich nicht messbar. Diese Werte
sind je ein Kontrolllauf pro Variante auf macOS. Die vollständige
Suite mit vier zusätzlichen Tests war im lokalen Lauf rund sechs
Sekunden länger und benötigte im Peak rund 80 MiB mehr. Einer der
neuen Tests lädt absichtlich drei Atlanten in zwei Interpretern.
Die Suite-Zahlen belegen keinen globalen Geschwindigkeits- oder
Speichergewinn. Live-Preview-Zeiten und Peak RSS für Windows
erfordern eine Messung unter Windows.

Die Regressionstests prüfen die tatsächlichen Tk-Bildnamen über
Themewechsel hinweg, Rückwechsel des Figurensatzes, getrennte
Interpreterspeicher und Wiederverwendung im selben Root. Bestehende
Tests verifizieren PNG-Transparenz und Bandwiederverwendung sowie
Save/Cancel. Ein Tcl-Hintergrundfehler-Recorder prüft das
Fensterende mit wartender Theme-Aktualisierung und zweitem Root.
Der lokale App-Test nutzt natives Tk 9.0.3. Der isolierte
Tcl-Gegenversuch auf demselben Mac mit System-Python 3.9.6 und
Tk 8.5.9 reproduzierte den Hintergrundfehler bei unmittelbarem
Fensterabbau. Mit `update idletasks` vor `destroy` blieb das
Fehlerprotokoll des Folgefensters leer. Beide Proben endeten mit
Exitcode 0. Der Gegenversuch ist eine Probe der Tcl-Mechanik.

Für den seriellen Vergleich an beiden Arbeitsbäumen auf macOS
jeweils separat ausführen. Der Repo-Runner sammelt auf der
Korrektur-Basis zusätzlich Laufzeiten je Modul und Test.

```sh
export PYTHONPATH=src
export CHESS_AND_CHAINS_REQUIRE_DISPLAY=1
export CHESS_AND_CHAINS_DATA_DIR="$(mktemp -d)"
/usr/bin/time -l python3 scripts/ci_tests.py gui
python3 scripts/ci_tests.py inventory
python3 scripts/ci_tests.py headless
python3 scripts/ci_tests.py pytest
```

Der CI-Runner sammelte 505 Tests. Erfolgreich mit Exitcode 0 waren
327 Headless-, 167 native Tk- und elf Figurensatztests, einschließlich
der 501 bisherigen Tests. Der zusätzliche Lauf mit
`python3 -m unittest discover -s tests -v` bestand 494 Tests mit
Exitcode 0. Die beiden Glide-Selbsttests erreichten
normal und mit `-O` je 13/13. `verify_starter.py`,
`verify_document_links.py`, `check_policy.py`, Kompilierung, CLI
`--version` und CLI `--headless-check` endeten ebenfalls mit Exitcode 0.
Die Logs, das Vergleichsskript und der lokale PR-Entwurf liegen
unter `~/.local/share/chess-and-chains-v/2026-11-29/windows-tk-ci/`.

## Schutz und Übergabe

Die Glide Shell 0.6.2, Logo-Master, Figurensets, SVG- und PNG-Atlanten,
Lizenz, Workflow-Matrix und Connected-Learning-Fachverträge bleiben
unverändert. Die Arbeit liegt in einer separaten Arbeitskopie.

Nach Owner-Freigabe den Korrektur-PR veröffentlichen und auf dem
tatsächlichen Branch-Head beide nativen Windows-Jobs samt Tk-Patchversion,
Laufzeit und Hintergrundwarnungen prüfen. Der 3.11-Lauf soll wiederholt
werden, um die vorherige Streuung zu berücksichtigen. Anschließend
vollständige PR- und Main-Matrix prüfen. Für Auftrag VI gelten SQLite V11
und die Verträge aus PR #29. Die dort dokumentierten V-Restanforderungen
bleiben offen. [Übergabe aus Auftrag V](2026-11-29_V-final-integration-gate.md#übergabe-vi-und-glide)
