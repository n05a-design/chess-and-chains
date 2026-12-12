# V.0.5.0 · E4 Rendering und Figurenatlanten

**12.12.2026 · Produkt V.0.4.1 · Implementiert und auf Aqua gemessen.** Basis ist `e3363548865ff721cbbf8609ab48aa57d80d81f7` mit dem integrierten E3 aus [PR #91](https://github.com/n05a-design/chess-and-chains/pull/91) und [Post-Merge-CI 34/34](https://github.com/n05a-design/chess-and-chains/actions/runs/48970361824). E4 ist über [PR #92](https://github.com/n05a-design/chess-and-chains/pull/92) in `main` `e5a3b72289e2e70afe9ab632288ee32a4120323e` integriert. Technischer Prüfstand der aktualisierten Rendering-Vergleiche ist `0a41fe4`. Qualifizierter PR-Head `fa41e2c130025c740c3f214b0abb3a70aab21f31`. [Pflichtmatrix](https://github.com/n05a-design/chess-and-chains/actions/runs/48980178383), [Native Build-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48980178397) und [Post-Merge-CI 34/34](https://github.com/n05a-design/chess-and-chains/actions/runs/48981186923) sind erfolgreich. Die [Produktqualifikation](2026-12-12_V05-product-qualification.md) führt neue Windows-Nachweise nach.

## Rendering, Generator und Pixelidentität

Der bisherige Tk-8.6-Pfad dekodierte 1.536 × 2.968 RGBA-Pixel pro Figurensatz. Für E4 genügen 6 × 2 Kacheln im jeweils angeforderten Größenband. Die Wahl der 21 Bänder, die drei Set-IDs und die autorisierten SVGs bleiben erhalten. Tk 9 lädt SVGs auf Anforderung und behält seine Invalidierung bei einem Setwechsel. Der PNG-Pfad nutzt einen begrenzten, root-eigenen Atlas-LRU und teilt bereits gehaltene Figurenbilder schwach zwischen Verbrauchern. Falls eine Banddatei fehlt oder beschädigt ist, nennt der Fehler Satz und Datei. [Rendering-Vertrag](../development/PIECE_RENDERING.md)

Generator 2 leitet alle PNGs mit CairoSVG 2.8.2, Cairo 1.18.6 und Pillow 12.2.0 aus den autorisierten SVG-Exporten ab. Die historische Draufsicht nutzt 3× Supersampling und Lanczos. Bei Klassisch 256 px stellt die Cairo-Kurvenauflösung 0,0999 die frühere Unterteilung der Kurven wieder her. Beim Cairo-Standardwert wich die Rasterung zweier Bauern in einem kleinen Bereich von der Referenz ab. Der Generator überprüft alle 756 Kacheln bytegenau über RGBA, einschließlich transparenter Pixel. Die Quellen, Paketdateien und dekodierten Raster stehen mit SHA-256 im [Figurenmanifest](../../src/chess_and_chains/ui/piece_assets/fallback-manifest.json) und [Assetregister](../design/ASSET_REGISTER.csv).

`python scripts/build_piece_fallback.py --check --compare-legacy PFAD` bestand (Exit 0) mit den drei per Git extrahierten Altatlanten. Der vierte Gesamtatlas im Ressourcenwurzelordner war die bytegleiche Spiegelung von Original. Runtime, Generator, alte Existenzprüfung und Assetregister waren die einzigen aktiven Verbraucher. Die vier alten PNGs sind im Basiscommit wiederherstellbar. Für einen Rollback Runtime, Paketdefinition, Generator und Ressourcen gemeinsam zurückführen.

## Vergleich auf macOS

Apple Silicon, macOS 27.2.1, CPython 3.11.11 mit Aqua Tk 8.6.14 und CPython 3.14.5 mit Aqua Tk 9.0.3. Beide Revisionen liefen je Set, Pfad und Szenario in drei frischen Prozessen mit derselben Messdatei `scripts/perf_rendering.py`. Das Brett wechselte zwischen 74 und 94 px Feldgröße. Der Betriebssystem-Dateicache blieb unter Systemverwaltung. Angegeben sind Mediane in Millisekunden, außer beim Prozessspeicher. Die Rohdaten führen jeden Lauf, Tcl/Tk-Pfad, Banddatei, Decode-Zahl, Cache-Statistik und Quell-SHA. Nach einem Befund im bestehenden SettingsView-Ressourcentest geben Renderer beim Schließen verwaiste Bänder frei. Der Nachher-Vergleich enthält diese Korrektur. Die vorgelagerte Startmessung auf `8589ead` betrifft den Home-Start vor einem SettingsView-Lifecycle.

| Aqua Tk 8.6, PNG | Original | Draufsicht | Klassisch |
| --- | ---: | ---: | ---: |
| Erster PNG-Decode | 557,15 → 2,29 | 2.718,08 → 7,54 | 809,04 → 2,67 |
| Erstes vollständiges Brett | 559,17 → 4,36 | 2.722,21 → 10,09 | 811,57 → 4,59 |
| Wiederholtes Brett | 0,73 → 0,71 | 0,83 → 0,64 | 0,84 → 0,68 |
| Nächster Setwechsel, zyklisch | 2.556,19 → 10,10 | 794,76 → 4,35 | 598,38 → 3,93 |
| Warmer Rückwechsel | 2,15 → 1,60 | 3,05 → 2,45 | 2,52 → 1,65 |
| Resize auf größeres Band | 2,84 → 5,27 | 5,35 → 12,10 | 2,98 → 6,02 |
| Resize zurück | 1,62 → 1,65 | 2,55 → 1,55 | 2,21 → 1,60 |
| Erste Settings-Figurenvorschau | 3,59 → 5,89 | 6,65 → 11,48 | 4,57 → 6,02 |
| Erste gefüllte Materialleiste | 2,77 → 3,01 | 3,71 → 3,15 | 2,92 → 2,82 |
| Materialleiste wiederholt | 0,43 → 0,39 | 0,56 → 0,41 | 0,55 → 0,38 |
| Tk-Timer-Verspätung beim ersten Brett | 573,74 → 3,46 | 2.740,13 → 9,18 | 826,96 → 3,68 |
| Peak RSS je Messprozess, MiB | 235,9 → 188,2 | 223,0 → 188,2 | 222,0 → 187,6 |

Alle wiederholten Brett- und Materialdarstellungen lösen null PNG-Decodes aus. Die ersten zusätzlichen Bänder für Resize, Vorschau und Materialleiste kosten beim ersten Zugriff eigene Decodes. In der alten Implementierung waren sie nach dem initialen Gesamtatlas bereits dekodiert. Der erhöhte Median von 18 auf 22 Tk-Bildnamen nach der Sequenz schließt kleinere, für Wiederverwendung gehaltene Bilder ein. Der Peak RSS sank trotzdem. Der Atlas-LRU rechnet höchstens 4 MiB Pixelnutzdaten und acht Bänder pro Interpreter an. Ein Gesamtatlas allein belegte rechnerisch 17,39 MiB RGBA. 48 Figurenbilder je Renderer sind davon getrennt begrenzt.

| Aqua Tk 9, natives SVG | Original | Draufsicht | Klassisch |
| --- | ---: | ---: | ---: |
| Erstes vollständiges Brett | 38,69 → 35,51 | 32,24 → 32,78 | 39,63 → 37,62 |
| Wiederholtes Brett | 26,82 → 24,50 | 26,21 → 23,79 | 25,92 → 24,77 |
| Nächster Setwechsel | 32,75 → 33,92 | 38,09 → 38,11 | 34,90 → 30,69 |
| Resize | 50,62 → 50,19 | 52,35 → 46,08 | 54,52 → 53,10 |
| Vorschau | 108,27 → 109,38 | 99,68 → 106,88 | 107,27 → 100,47 |
| Materialleiste | 18,65 → 19,52 | 17,98 → 17,88 | 18,68 → 18,30 |
| Peak RSS, MiB | 190,3 → 197,4 | 199,8 → 198,5 | 205,1 → 202,7 |

Auf Tk 9 beträgt die Zahl der Tk-Bilder nach der Sequenz 28 → 28. Mit erzwungenem Tk-9-PNG-Fallback sank die erste atlasbezogene Decode-Zeit von 680,81 / 2.907,91 / 908,27 auf 3,62 / 9,19 / 4,18 ms. Die erste Brettdarstellung sank von 712,25 / 2.966,69 / 944,95 auf 31,06 / 37,66 / 32,65 ms. Diese Zusatzmessung hat eigenen Aussagebereich.

Drei Starts je Revision und Runtime mit frischem Profil und demselben geprüften macOS-Offline-Bundle. Erster gemappter Idle-Zeitpunkt nach Aufbau unter Tk 8.6 1.662 → 887 ms, unter Tk 9 1.161 → 838 ms. Diese begrenzte Serie zeigt Laufzeitstreuung. Beim regulären Start auf Home dauerten die zwei instrumentierten 2D-Brettaufrufe zusammen etwa 0,02 ms. Das reicht als Erklärung für eine Startdifferenz in dieser Größenordnung nicht aus. Der E3-Windows-Befund bleibt eine separate Referenz. E4 ändert keinen Startup- oder D110-Vertrag.

## Paket- und Regressionstests

- Vier Gesamt-PNGs mit 2.582.459 Bytes wurden durch 63 Band-PNGs mit 1.956.097 Bytes ersetzt. Das Manifest umfasst 25.495 Bytes. Im gepackten Wheel sinkt der Gesamtumfang um rund 0,52 MB. Source-Checkout, Wheel-Muster und die rekursive PyInstaller-Datenerfassung führen alle Bänder mit.
- Privater macOS-arm64-Offline-Build mit PyInstaller 6.22.3 am sauberen Quellstand `8589ead` erfolgreich (Exit 0). Der Datentest prüft sämtliche Paketressourcen im eingefrorenen Bundle. Die eingefrorene App bestätigt Engine, NNUE und 20.000 Rätsel. Die DMG-Prüfsumme ist gültig. Entwicklungs-App und Wheel werden getrennt inventarisiert.
- Windows x64 Offline-Eingaben wurden lokal aus den gepinnten Quellen verifiziert und gestagt. Die unveränderte Inno-Regel übernimmt den geprüften PyInstaller-Ordner rekursiv. Der native Inno-Entwicklungsinstaller aus der CI erfasst die Paketdaten. Der Offline-Installer mit realem Bundle und seine Installation brauchen eine private Windows-Umgebung. Die Windows-GUI-Tests der CI sind ein eigener Nachweis.
- Die vier gezielten `PieceAtlasUiTests` und die 11 Tests in `test_piece_sets.py` bestanden lokal (Exit 0). Sie decken Größenwahl, Interpreter-Isolation, Freigabe, fehlerhafte Ressourcen, native SVG-Präferenz und das Manifest ab. Die ergänzenden Testlogs und Ergebnisse der vollständigen Pflichtmatrix liegen in der OneDrive-Übergabe und im zugehörigen Draft-PR.

Der erste vollständige Matrixlauf der überarbeiteten Runtime fand unter beiden Windows-Python-Versionen eine abweichende SHA-256 des Figurenmanifests. Die Ursachenprüfung bestätigte CRLF-Konvertierung beim Git-Checkout. `.gitattributes` pinnt das Manifest auf LF und der Generator schreibt LF ausdrücklich. Ein lokaler Git-Checkout mit `core.autocrlf=true` prüft die Bytegleichheit vor dem erneuten Matrixlauf.

## Native Sicht- und Lifecycle-Proben

Die automatisierten Aqua-Fensterproben bestanden auf Main und E4 mit beiden Tk-Versionen. Sie öffneten das Standardbrett Original in Light bei 860 × 700 mit gefüllter Materialleiste, das Marmorbrett Draufsicht in Dark in 2D bei 1280 × 800 und in 3D im Zoom-Zustand sowie die Klassisch-Vorschau in SettingsView. Die Proben prüften anschließend mehrfaches Öffnen, Setwechsel, Rollback, Analyse-/Studiennavigation und Shutdown ohne Tk-Callbackfehler. Der Atlas-Cache war nach dem Abbau leer. Der bestehende Grenzwerttest für wiederholtes Schließen der SettingsView bestand auf Tk 8.6 und Tk 9, nachdem ungenutzte Bänder beim Abbau freigegeben wurden. Die Rohdaten führen native Screenshots und etwaige Grenzen der Fensteraufnahme separat.

## Restpunkte zur Produktqualifikation V.0.5.0

- E2, E3 und E4 im vorgesehenen Windows- und macOS-Offline-Installer mit realem Katalog erneut im Produktfluss prüfen. Große Studien, Startzustände, Brett, Materialleisten, Modellwechsel der Darstellung und Appearance-Rollback stehen im [Human Acceptance Plan](../handover/HUMAN_ACCEPTANCE_PLAN.md).
- Auf beiden Plattformen High-DPI, Screenreader, Fokus, physische Tastatur und Mausrad durch den Inhaber prüfen. Aktuelle native Testautomation und Screenshots ergänzen diese Abnahme.
- Installer und Upgrade von V.0.4.1 im isolierten Profil mit vollständiger Ressourcenintegrität, Wiederanlauf und entferntem Netzwerk prüfen. Versions- und öffentliche Erstfreigabe sind eigene Entscheidungen.
- Stockfish-19-/NNUE-Distribution, Corresponding Source, Lizenzumfang der aktuellen Figurenmeister und offene Assetentscheidungen anhand des konkreten Installers abschließen.

Die OneDrive-Übergabe `.integration-handover/V0.5.0-E4-Rendering-Performance-2026-12-12/` enthält Rohdaten, Generator, Paketprüfung, native Nachweise, Quell- und CI-Referenz sowie ein SHA-256-Manifest. Die lokale Dateiintegrität, der Zustand des OneDrive-Clients und ein unabhängiger Cloudabruf haben getrennte Nachweise. Umsetzung und technische Prüfung mit Codex.
