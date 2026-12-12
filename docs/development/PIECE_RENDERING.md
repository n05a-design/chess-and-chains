# Figurenrendering unter Tk 8.6 und Tk 9

Die Set-IDs `original`, `top` und `classic` verweisen auf die autorisierten SVG-Exporte V.06, V.04.2 und V.05.1. Die Master sind über die Provenienzdateien im [Manifest](../../src/chess_and_chains/ui/piece_assets/fallback-manifest.json) nachvollziehbar. Tk 9 lädt SVGs auf Anforderung und skaliert auf die gewünschte Größe. Eine Ablehnung des SVG-Formats führt zum PNG-Pfad.

Tk 8.6 rundet auf das vorhandene Größenband nach unten (4 px Minimum, 256 px Maximum). Ein Atlas pro Set und Band enthält zwölf quadratische Kacheln, sechs pro Reihe, Weiß vor Schwarz. `OwnerSvgPieces` hält je Renderer höchstens 48 Figurenbilder. Set, Assetversion, Figur, Größe, Bildformat und Tk-Interpreter sind Bestandteile der Cache-Identität. Ein erneuter Zugriff kann ein Figurenbild aus dem lokalen Cache oder ein von einem anderen Renderer gehaltenes PNG-Bild verwenden. Das Dekodieren weiterer Größen ist erst bei einem Bandmiss nötig.

Ein Tk-Root hält höchstens acht dekodierte Bänder mit zusammen höchstens 4 MiB RGBA-Pixelbudget. Ein 256-px-Band benötigt 3 MiB. Das Budget lässt daneben mehrere typische Brett-, Material- und Vorschaugrößen zu. Das Budget bemisst Pixelnutzdaten. Tk-internes Raster, Plattformspeicher und ausgeschnittene Figurenbilder sind separate Kosten. Beim Satzwechsel leert der Renderer seine Figurenbilder. Gemeinsam gehaltene Bänder stehen für einen Rückwechsel zur Verfügung. Beim Schließen der Vorschau fallen Bänder ohne verbliebene Kachelreferenz aus dem Cache. Der Root leert den Atlas-Cache beim Abbau. Zwischen Renderern geteilte Kacheln haben eine schwache Referenz. Renderer und ihre Tk-Aufrufer behalten Bilder auf dem Tk-Hauptthread. Fehler nennen Set und Banddatei. Nach einem Lesefehler ist ein erneuter Zugriff möglich.

## Generieren und prüfen

Generator 2 verwendet CairoSVG 2.8.2, Cairo 1.18.6 und Pillow 12.2.0 als Entwicklungswerkzeuge. Cairo muss im Bibliothekssuchpfad liegen. Unter macOS mit vorhandenem Homebrew-Cairo kann der Prozess mit `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/opt/cairo/lib` gestartet werden. Ein Tk-Display ist für den Generator entbehrlich.

```sh
python -m pip install CairoSVG==2.8.2 Pillow==12.2.0
python scripts/build_piece_fallback.py
python scripts/build_piece_fallback.py --check
```

Draufsicht behält 3× Supersampling und Lanczos-Downsampling. Original und Klassisch rastert CairoSVG direkt. Bei Klassisch 256 px setzt der Generator die Cairo-Kurvenauflösung auf 0,0999, um die Kurvenunterteilung des bisherigen Rasters exakt zu reproduzieren. Der Vergleich bleibt für alle vier Kanäle bytegenau. Eingangsdateien, Toolchain, Dateigrößen, PNG- und RGBA-SHA-256 stehen im Manifest. Der [Assetregister](../design/ASSET_REGISTER.csv)-Eintrag referenziert dessen SHA-256. Wheel und native Paketierung führen Manifest und Bänder mit.

Für den E4-Altvergleich die drei bisherigen `<set>/fallback.png` aus `e336354` in ein separates Prüfverzeichnis extrahieren. `python scripts/build_piece_fallback.py --check --compare-legacy PFAD` vergleicht alle alten Ausschnitte mit der SVG-Ableitung und den eingecheckten PNGs. Das alte Wurzel-PNG war eine Kopie des Original-Atlas. E4 ersetzt die vier Gesamtatlanten. Für einen Rollback Runtime, Paketdaten, Generator und Manifest gemeinsam auf die integrierte E3-Basis zurückführen.

Für einen Laufzeitvergleich `python scripts/perf_rendering.py --out result.json` unter beiden nativen Tk-Versionen ausführen. `--source` erlaubt denselben Treiber gegen einen separaten Quellstand, `--startup` misst das reale Hauptfenster und `--force-png` kennzeichnet einen zusätzlichen PNG-Pfad auf Tk 9. [E4-Messbericht](../reports/2026-12-12_V05-E4-rendering-performance.md)
