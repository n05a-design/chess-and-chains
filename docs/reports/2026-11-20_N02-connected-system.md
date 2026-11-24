# Connected System · Design- und Integrationsnachweis

**20.11.2026 · Codex · Windows 11 Pro x64, Build 26300 · Python 3.15.1 x64 · Tk 9.0.4 · Chrome 158.0.8127.37**

## Auftrag und Ausgangsstand

Direkter Auftrag „Markenkonstruktion → Variantenvergleich → deine Auswahl → Finalisierung der SVGs → Integration in die App“. Das angehängte Langbriefing diente als Designreferenz. Die Arbeitsauswahl wurde für die lokale App vorgenommen. Die Rechte- und Veröffentlichungsgates in ADR-005 bleiben offen.

| Inventar | Geprüfter Stand |
| --- | --- |
| Checkout | `C:/Users/Timvo/OneDrive/Github/chess-and-chains` |
| Branch und HEAD | `codex/chess-and-chains-n02-functional-core` · `046bc2504c75126e2743e9ebbe41647bb4700ea1` |
| Remote | `origin` zeigt auf `n05a-design/chess-and-chains`. Die lokale Remote-Tracking-Referenz `origin/main` lag bei `df5e5d75922a85432a1cee645a89cb2be96f4c58`. |
| Arbeitsbaum vor Änderungen | 169 bereits sichtbare Modusänderungen `100755 → 100644` im Windows-Checkout und ein unversionierter Quellordner. Der inhaltliche Diff war vor Arbeitsbeginn mit `git -c core.filemode=false -c core.safecrlf=false status --short` leer außer diesem Quellordner. |
| Rechte | Proj eigener Code unter MPL-2.0 nach Projektvertrag. Artwork und Marke separat nach ADR-005. Quellen, Hashes, Dateistatus und Schriftverweise im [Assetregister](../design/ASSET_REGISTER.csv). |

Das angehängte Langbriefing nannte abweichende Dateinamen. Tatsächlich lagen Link Lab, Atlas, Moodboard, Prompt und die Vektorübersicht vor. Affinity-Datei und Rasteransicht wurden ergänzend inventarisiert. Während der Arbeit erschien der PNG-Export im Ordner `Archiv` und ein JPG-Export am bisherigen Ort. Die sichtbaren Dateien wurden im Register erfasst. Änderungen im Referenzordner wurden nicht durch diesen Auftrag ausgeführt.

## Lieferstand

- **PROPOSED** · Fünf grafisch eigenständige [Brandboards und eine Vergleichstafel](../../design/concepts/connected-system-v01/) mit vergleichbaren Signets, App-Icons, Knoten, Brett und Bedienfläche. Die [Designentscheidung](../design/CONNECTED_SYSTEM.md) dokumentiert Synthese, Geometrie und Trade-offs.
- **PROPOSED** · [Editierbare SVG-Master](../../design/source/connected-system/), [Farb-, Geometrie- und Typografie-Tokens](../design/brand-tokens.json) und vier [Marketing-Anwendungen](../../marketing/source/). SVG-Texte bleiben editierbar. PNG-Vorschauen verwenden die verfügbaren System-Fallbacks.
- **Lokal im Arbeitsbaum implementiert** · [Tk-App](../../src/chess_and_chains/ui/app.py) mit sichtbarem Signet, Fenster-Icon, horizontalen nativen Register-Buttons, harmonisierter Palette und [Atlas](../../src/chess_and_chains/ui/atlas.py) mit lokalen Zustandsdaten. Die bestehenden Platzhalterfiguren und Brettkoordinaten werden relativ zur Pixelgröße der Felder gesetzt. Der Spiel- und Rätselbereich nutzt dieselbe Scroll-/Fokuslogik. Die Paneele stammen aus der bestehenden Tk-App.
- **OPEN** · Owner-Review, Marken-, Artwork- und Veröffentlichungsrechte, Originalfiguren, native macOS-/Linux-Prüfung, Betriebssystem- und Monitor-DPI-Wechsel, Screenreader und öffentliche Release-Abnahme. Dark Mode, Appearance und Home liegen als Designstudien vor.

## Ausgeführte Prüfungen

Alle Befehle liefen im oben genannten Arbeitsbaum auf dem genannten Windows-System. Der Git-SHA bezeichnet die Basis der lokalen Änderungen.

| Zeitpunkt | Befehl / Verfahren | Exitcode und Ergebnis |
| --- | --- | --- |
| Baseline vor Änderungen | `python -m unittest discover -s tests -v` | 1. 170 Tests, 1 Fehler. `test_tk_event_loop_keeps_running_while_bot_thinks` maß ein Maximum von 0,316 s gegen 0,250 s. |
| Frühe Integration | `python -m unittest discover -s tests -p test_app_integration.py -v` | 0. 25 Tests erfolgreich. |
| Zwischenstand vor Lebenszykluskorrektur | `python -m unittest discover -s tests -v` | 1. 172 Tests, 2 Fehler. `test_close_terminates_engine_process` überschritt 3 s mit 13,932 s, begleitet von Tk-Destruktorwarnungen im Worker. Der Bot-Zeittest maß 0,721 s. |
| Nach Lebenszykluskorrektur, parallel zum visuellen Smoke | `python -m unittest tests.test_app_integration -v` | 1. 27 Tests, 1 Fehler. Der Bot-Zeittest maß 0,726 s. Der Engine-Shutdown-Test bestand. |
| Isolierter Gegencheck | `python -m unittest tests.test_app_integration.BotVerticalSliceTests.test_tk_event_loop_keeps_running_while_bot_thinks tests.test_app_integration.BotVerticalSliceTests.test_close_terminates_engine_process -v` | 0. Beide Tests erfolgreich. |
| Windows-Vorschaulauf | `python %TEMP%/chess-chains-brand-smoke.py` | 0. Tk-Fenster in Deutsch, Registerwechsel mit Pfeiltaste, Haken nach gelöster Aufgabe, Kreuz nach aufgedeckter Lösung und Fokus-Scrollen im Rätselpanel. Mit je neuer Tk-Instanz wurden 100/150/200 % Tk-Skalierung bei 860 × 700 geprüft. |

Die erste Sichtprüfung bei 150/200 % zeigte abgeschnittene Registertexte und bei 200 % übergroße Figurenbuchstaben. Größere Registerflächen, gemischte Schreibweise und feldbezogene Pixelgrößen wurden im Wiederholungslauf geprüft. [Spielansicht](../../design/concepts/connected-system-v01/previews/app-windows-spiel.png), [Atlas](../../design/concepts/connected-system-v01/previews/app-windows-atlas.png), [200-%-Vorschau](../../design/concepts/connected-system-v01/previews/app-windows-200.png)

## Übergabe

1. [Owner-Review](../design/OWNER_DESIGN_REVIEW.md) am Variantenvergleich und in der App durchführen. Abnahme und Nutzungsrechte je Asset in ADR-005 dokumentieren.
2. Nach Rechteentscheidung ein Figurenset mit getrennten Ressourcen je Figur und Seite ausarbeiten und gegen die 12-Dateien-Schnittstelle prüfen. Lesbarkeit von Turm/Läufer und Dame/König in realen kleinen Feldern prüfen.
3. Vor öffentlicher Übernahme die native Windows/macOS/Linux-Matrix ausführen und die Markenassets im tatsächlichen Lieferformat inventarisieren.

**Git** · Änderungen im lokalen Arbeitsbaum. Externe Veröffentlichung und lokale Commits sind ausstehend. Rückbau kann auf die Dateien dieses Designkandidaten und dessen UI-Änderungen begrenzt werden. Die ursprünglichen Referenzen und bestehende Nutzerdaten liegen außerhalb dieses Rückbaus.
