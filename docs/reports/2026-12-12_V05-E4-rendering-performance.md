# V.0.5.0 · E4 Rendering und Figurenatlanten

**12.12.2026 · Produkt V.0.4.1 · Implementiert und auf Aqua gemessen.** Basis ist `e3363548865ff721cbbf8609ab48aa57d80d81f7` mit dem integrierten E3 aus [PR #91](https://github.com/n05a-design/chess-and-chains/pull/91) und [Post-Merge-CI 34/34](https://github.com/n05a-design/chess-and-chains/actions/runs/48970361824). E4 liegt auf `perf/v05-adaptive-piece-atlas`. Technischer Prüfstand der nativen Pakete und des SVG-Vergleichs ist `8589ead`. Der PR und die OneDrive-Übergabe führen den exakten Remote-Head und die Pflichtmatrix nach.

## Rendering, Generator und Pixelidentität

Der bisherige Tk-8.6-Pfad dekodierte 1.536 × 2.968 RGBA-Pixel pro Figurensatz. Für E4 genügen 6 × 2 Kacheln im jeweils angeforderten Größenband. Die Wahl der 21 Bänder, die drei Set-IDs und die autorisierten SVGs bleiben erhalten. Tk 9 lädt SVGs auf Anforderung und behält seine Invalidierung bei einem Setwechsel. Der PNG-Pfad nutzt einen begrenzten, root-eigenen Atlas-LRU und teilt bereits gehaltene Figurenbilder schwach zwischen Verbrauchern. Falls eine Banddatei fehlt oder beschädigt ist, nennt der Fehler Satz und Datei. [Rendering-Vertrag](../development/PIECE_RENDERING.md)

Generator 2 leitet alle PNGs mit CairoSVG 2.8.2, Cairo 1.18.6 und Pillow 12.2.0 aus den autorisierten SVG-Exporten ab. Die historische Draufsicht nutzt 3× Supersampling und Lanczos. Bei Klassisch 256 px stellt die Cairo-Kurvenauflösung 0,0999 die frühere Unterteilung der Kurven wieder her. Beim Cairo-Standardwert wich die Rasterung zweier Bauern in einem kleinen Bereich von der Referenz ab. Der Generator überprüft alle 756 Kacheln bytegenau über RGBA, einschließlich transparenter Pixel. Die Quellen, Paketdateien und dekodierten Raster stehen mit SHA-256 im [Figurenmanifest](../../src/chess_and_chains/ui/piece_assets/fallback-manifest.json) und [Assetregister](../design/ASSET_REGISTER.csv).

`python scripts/build_piece_fallback.py --check --compare-legacy PFAD` bestand (Exit 0) mit den drei per Git extrahierten Altatlanten. Der vierte Gesamtatlas im Ressourcenwurzelordner war die bytegleiche Spiegelung von Original. Runtime, Generator, alte Existenzprüfung und Assetregister waren die einzigen aktiven Verbraucher. Die vier alten PNGs sind im Basiscommit wiederherstellbar. Für einen Rollback Runtime, Paketdefinition, Generator und Ressourcen gemeinsam zurückführen.

## Vergleich auf macOS

Apple Silicon, macOS 27.2.1, CPython 3.11.11 mit Aqua Tk 8.6.14 und CPython 3.14.5 mit Aqua Tk 9.0.3. Beide Revisionen liefen je Set, Pfad und Szenario in drei frischen Prozessen mit derselben Messdatei `scripts/perf_rendering.py`. Das Brett wechselte zwischen 74 und 94 px Feldgröße. Der Betriebssystem-Dateicache blieb unter Systemverwaltung. Angegeben sind Mediane in Millisekunden, außer beim Prozessspeicher. Die Rohdaten führen jeden Lauf, Tcl/Tk-Pfad, Banddatei, Decode-Zahl, Cache-Statistik und Quell-SHA. Die PNG-Nachher-Serie auf `781cabc` enthält dieselbe PNG-Implementierung wie `8589ead`. Der Folgecommit stellte die separate SVG-Invalidierung wieder her.

| Aqua Tk 8.6, PNG | Original | Draufsicht | Klassisch |
| --- | ---: | ---: | ---: |
| Erster PNG-Decode | 557,15 → 2,30 | 2.718,08 → 8,00 | 809,04 → 3,10 |
| Erstes vollständiges Brett | 559,17 → 4,41 | 2.722,21 → 10,99 | 811,57 → 5,55 |
| Wiederholtes Brett | 0,73 → 0,81 | 0,83 → 0,82 | 0,84 → 0,83 |
| Nächster Setwechsel, zyklisch | 2.556,19 → 10,62 | 794,76 → 5,12 | 598,38 → 4,56 |
| Warmer Rückwechsel | 2,15 → 1,23 | 3,05 → 1,45 | 2,52 → 1,37 |
| Resize auf größeres Band | 2,84 → 5,82 | 5,35 → 13,62 | 2,98 → 6,76 |
| Resize zurück | 1,62 → 1,98 | 2,55 → 2,09 | 2,21 → 1,92 |
| Erste Settings-Figurenvorschau | 3,59 → 5,91 | 6,65 → 12,99 | 4,57 → 6,52 |
| Erste gefüllte Materialleiste | 2,77 → 3,25 | 3,71 → 3,67 | 2,92 → 3,93 |
| Materialleiste wiederholt | 0,43 → 0,50 | 0,56 → 0,47 | 0,55 → 0,49 |
| Tk-Timer-Verspätung beim ersten Brett | 573,74 → 3,52 | 2.740,13 → 10,10 | 826,96 → 4,68 |
| Peak RSS je Messprozess, MiB | 235,9 → 195,0 | 223,0 → 195,4 | 222,0 → 190,4 |

Alle wiederholten Brett- und Materialdarstellungen lösen null PNG-Decodes aus. Die ersten zusätzlichen Bänder für Resize, Vorschau und Materialleiste kosten beim ersten Zugriff eigene Decodes. In der alten Implementierung waren sie nach dem initialen Gesamtatlas bereits dekodiert. Der erhöhte Median von 18 auf 59 sichtbare Tk-Bildnamen nach der Sequenz schließt kleinere, für Wiederverwendung gehaltene Bilder ein. Der Peak RSS sank trotzdem. Der Atlas-LRU rechnet höchstens 4 MiB Pixelnutzdaten und acht Bänder pro Interpreter an. Ein Gesamtatlas allein belegte rechnerisch 17,39 MiB RGBA. 48 Figurenbilder je Renderer sind davon getrennt begrenzt.

| Aqua Tk 9, natives SVG | Original | Draufsicht | Klassisch |
| --- | ---: | ---: | ---: |
| Erstes vollständiges Brett | 38,69 → 39,96 | 32,24 → 33,37 | 39,63 → 38,35 |
| Wiederholtes Brett | 26,82 → 25,44 | 26,21 → 24,27 | 25,92 → 24,46 |
| Nächster Setwechsel | 32,75 → 31,03 | 38,09 → 36,46 | 34,90 → 30,72 |
| Resize | 50,62 → 50,18 | 52,35 → 46,17 | 54,52 → 52,29 |
| Vorschau | 108,27 → 94,79 | 99,68 → 91,48 | 107,27 → 100,90 |
| Materialleiste | 18,65 → 17,80 | 17,98 → 17,70 | 18,68 → 18,11 |
| Peak RSS, MiB | 190,3 → 194,2 | 199,8 → 200,1 | 205,1 → 203,8 |

Auf Tk 9 bleibt die Zahl der Tk-Bilder nach der Sequenz bei 28. Mit zusätzlich erzwungenem Tk-9-PNG-Fallback sank die erste atlasbezogene Decode-Zeit von 680,81 / 2.907,91 / 908,27 auf 4,69 / 11,66 / 4,21 ms. Die erste Brettdarstellung sank von 712,25 / 2.966,69 / 944,95 auf 41,19 / 46,98 / 36,50 ms. Diese Zusatzmessung hat eigenen Aussagebereich.

Drei Starts je Revision und Runtime mit frischem Profil und demselben geprüften macOS-Offline-Bundle. Erster gemappter Idle-Zeitpunkt nach Aufbau unter Tk 8.6 1.662 → 887 ms, unter Tk 9 1.161 → 838 ms. Diese begrenzte Serie zeigt Laufzeitstreuung. Beim regulären Start auf Home dauerten die zwei instrumentierten 2D-Brettaufrufe zusammen etwa 0,02 ms. Das reicht als Erklärung für eine Startdifferenz in dieser Größenordnung nicht aus. Der E3-Windows-Befund bleibt eine separate Referenz. E4 ändert keinen Startup- oder D110-Vertrag.

## Paket- und Regressionstests

- Vier Gesamt-PNGs mit 2.582.459 Bytes wurden durch 63 Band-PNGs mit 1.956.097 Bytes ersetzt. Das Manifest umfasst 25.495 Bytes. Im gepackten Wheel sinkt der Gesamtumfang um rund 0,52 MB. Source-Checkout, Wheel-Muster und die rekursive PyInstaller-Datenerfassung führen alle Bänder mit.
- Privater macOS-arm64-Offline-Build mit PyInstaller 6.22.3 am sauberen Quellstand `8589ead` erfolgreich (Exit 0). Der Datentest prüft sämtliche Paketressourcen im eingefrorenen Bundle. Die eingefrorene App bestätigt Engine, NNUE und 20.000 Rätsel. Die DMG-Prüfsumme ist gültig. Entwicklungs-App und Wheel werden getrennt inventarisiert.
- Windows x64 Offline-Eingaben wurden lokal aus den gepinnten Quellen verifiziert und gestagt. Die unveränderte Inno-Regel übernimmt den geprüften PyInstaller-Ordner rekursiv. Ein neuer tatsächlicher Windows-Installer und seine Installation brauchen die Windows-Umgebung. Der native Windows-GUI-Test der CI ist ein eigener Nachweis.
- Die vier gezielten `PieceAtlasUiTests` und die 11 Tests in `test_piece_sets.py` bestanden lokal (Exit 0). Sie decken Größenwahl, Interpreter-Isolation, Freigabe, fehlerhafte Ressourcen, native SVG-Präferenz und das Manifest ab. Die ergänzenden Testlogs und Ergebnisse der vollständigen Pflichtmatrix liegen in der OneDrive-Übergabe und im zugehörigen Draft-PR.

## Native Sicht- und Lifecycle-Proben

Die automatisierten Aqua-Fensterproben bestanden auf Main und E4 mit beiden Tk-Versionen. Sie öffneten das Standardbrett Original in Light bei 860 × 700 mit gefüllter Materialleiste, das Marmorbrett Draufsicht in Dark in 2D bei 1280 × 800 und in 3D im Zoom-Zustand sowie die Klassisch-Vorschau in SettingsView. Die Proben prüften anschließend mehrfaches Öffnen, Setwechsel, Rollback, Analyse-/Studiennavigation und Shutdown ohne Tk-Callbackfehler. Der Atlas-Cache war nach dem Abbau leer. Die Rohdaten führen native Screenshots und etwaige Grenzen der Fensteraufnahme separat.

## Restpunkte zur Produktqualifikation V.0.5.0

- E2, E3 und E4 im vorgesehenen Windows- und macOS-Offline-Installer mit realem Katalog erneut im Produktfluss prüfen. Große Studien, Startzustände, Brett, Materialleisten, Modellwechsel der Darstellung und Appearance-Rollback stehen im Human Acceptance Plan.
- Auf beiden Plattformen High-DPI, Screenreader, Fokus, physische Tastatur und Mausrad durch den Inhaber prüfen. Aktuelle native Testautomation und Screenshots ergänzen diese Abnahme.
- Installer und Upgrade von V.0.4.1 im isolierten Profil mit vollständiger Ressourcenintegrität, Wiederanlauf und entferntem Netzwerk prüfen. Versions- und öffentliche Erstfreigabe sind eigene Entscheidungen.
- Stockfish-19-/NNUE-Distribution, Corresponding Source, Lizenzumfang der aktuellen Figurenmeister und offene Assetentscheidungen anhand des konkreten Installers abschließen.

Die OneDrive-Übergabe `.integration-handover/V0.5.0-E4-Rendering-Performance-2026-12-12/` enthält Rohdaten, Generator, Paketprüfung, native Nachweise, Quell- und CI-Referenz sowie ein SHA-256-Manifest. Die lokale Dateiintegrität, der Zustand des OneDrive-Clients und ein unabhängiger Cloudabruf haben getrennte Nachweise. Umsetzung und technische Prüfung mit Codex.
