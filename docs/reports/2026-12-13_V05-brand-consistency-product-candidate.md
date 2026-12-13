# V.0.5.0 · PQ12 – Markenidentität und privater macOS-Kandidat

**13.12.2026 · interner Entwicklungsstand V.0.4.1 · KI-unterstützte Umsetzung**

PQ11 ist seit [PR #100](https://github.com/n05a-design/chess-and-chains/pull/100)
in `main` auf `e7e47787165989613bcf6b8ea87e75e745f94b2a` integriert.
Die [Post-Merge-Matrix](https://github.com/n05a-design/chess-and-chains/actions/runs/49127774182)
bestand 34/34. Der alte PQ11-DMG aus `c144938` enthält die spätere native
Tk-Hysterese nicht. Er bleibt ein historischer Zwischenkandidat.

## Produkt und Marketing

Die [Owner-Entscheidung vom 13.12.2026](../decisions/ADR-005_BRAND_ASSETS.md)
weist About und aktiven Produktflächen Logo V.03-03 zu. About und sein Fallback
verwenden die volle quadratische Grafik, auf Tk 9 per SVG und unter Tk ohne SVG
per generiertem 96-px-PNG. Native macOS-Icon-Ressourcen behalten das Apple-Raster.
Die drei Master und das dynamische Signet sind bytegleich mit Main.
About hat einen erreichbaren Schließen-Fuß und eine scrollbare Inhaltsfläche.
Ein beim installierten Vorabtest reproduzierter Tcl-Fehler nach dem modalen
Schließen wurde an der Reihenfolge von Dialogreferenz, Destroy-Bindung und
modalem Warten korrigiert.

Die [zehn aktuellen Aufnahmen](../../marketing/screenshots/2026-12-13-pq12/)
entstanden im Aqua-Tk-Quellstart mit isoliertem Showcase-Profil, Stockfish 19,
20.000 lokalen Rätseln und einer importierten Beispielpartie. Die
[Social Preview](../../marketing/social/chess-and-chains-social-preview.png)
hat 1280 × 640 Pixel und 183.102 Bytes. Sie verwendet `DISPLAY_VERSION`,
Logo 03 und das echte Bot-Partie-Bild. Die [editierbare Quelle](../../marketing/source/chess-and-chains-social-preview.svg)
und das [DE-/EN-Presskit](../../marketing/presskit/README.md) sind aktualisiert.
Der manuelle Upload in GitHubs Social-Preview-Einstellung bleibt offen.

## Privater macOS-Kandidat

- Baucommit `0e3b765eea29f11f90314cc9870d266d7267da1c`, sauberer Tree `7fce688b5f2d827a23af83e70a7c9d9a7c445b57`.
- `ChessAndChains-0.4.1-macos-arm64-offline.dmg`, 189.718.409 Bytes.
- SHA-256 `744f9c1082942e03e77c5c40b5881730cd576fae5cbae2139ce354b95f3f5b5c`.
- Python 3.14.5, Tcl/Tk 9.0.3, PyInstaller 6.22.3.
- `packaging/build_native.py --target macos --offline-bundle … --require-offline`.
  Der Receipt meldet 168 geprüfte Paketdatendateien, Stockfish 19 bereit
  und `lichess-core-20k` mit exakt 20.000 Rätseln. Das Image bestand `hdiutil verify`.
- Private Ablage relativ zum kanonischen OneDrive-Projektordner
  `.integration-handover/V0.5.0-Product-Qualification-2026-12-12/PQ12-Brand-and-Product-Candidate/`.
  Das private Manifest führt Receipt, Paket und Prüfnachweise.

## Native Prüfungen und Grenzen

Gezielte Branding-, About-, Navigations- und Abstandsprüfungen liefen auf
Apple Silicon mit Aqua Tk 9. Die Layoutprobe bei 1280 × 800 und großer Schrift
erreichte beide Studios in DE/Dark und EN/Light. Die Navigation begann jeweils
bei x = 12 px. About blieb bei 560 × 480 im gemessenen Arbeitsbereich, der
Inhalt erreichte das Scrollende und der Abschlussknopf blieb sichtbar.
Der separate modale Wiederöffnungstest prüft zwei Schließvorgänge.
Eine lokale native Tk-8.6-Laufzeit war nicht verfügbar. Der generierte
PNG-Fallback unterliegt der unveränderten Pixel- und Provenienzprüfung.

## Installierte Prüfung und Endgame-Nachkorrektur

Die App aus dem vorherigen PQ12-Baucommit `85fa141` wurde vom schreibgeschützt eingehängten DMG in eine private Testablage
kopiert. Native Codesign-Integrität, `--version`, `--headless-check` und
`--offline-check` bestanden. Im frischen Profil spielte Stockfish 19 ohne
manuelle Auswahl `e7e5` auf `e2e4` und schloss eine Analyse ab. About
zeigte Logo 03 und ließ sich ohne den zuvor beobachteten Tcl-Fehler schließen.

Nach regulärem Schließen wurde die App in einen neuen Ordner verschoben.
Der alte Pfad war weg. Mit demselben Profil blieben die Engine-Referenz und
die Partie erhalten. Auf `g1f3` folgte `d7d5` aus der neuen Installation.
SQLite meldete `integrity_check = ok`, die Fremdschlüsselprüfung lieferte
keine Zeilen. Der installierte Kandidat öffnete Opening und Endgame bei
1280 × 800 und großer deutscher Schrift. Dabei war die Endgame-Überschrift
„Materialklasse“ sichtbar gekürzt. Der neue Baucommit berechnet die
Mindestbreite aller Endgame-Spalten aus den lokalisierten Überschriften,
der aktuellen ttk-Schriftmetrik und dem vorhandenen 12-px-Raster. Der
horizontale Scrollbereich und die Detailanzeige bleiben verfügbar.
Das gezielte native Regressionsszenario mit großer deutscher Schrift bestand.
Rohbelege und die nachgezogenen Prüfschritte am aktuellen Paket liegen im
privaten Nachtrag.

## Glide-Upstream und Windows

Der gepinnte `ShellButton` zeichnet Text fest zentriert. Auch die geprüfte
[Glide-Quelle auf 6b886eb](https://github.com/n05a-design/glide-to-do/blob/6b886eb15390fe680c515bb17378e2c2f7cda0dd/07_Python-Versionen/glide_shell/controls.py)
bietet dafür keinen öffentlichen Parameter. Upstream soll eine optionale
Textausrichtung für reguläre Navigation, einen einheitlichen semantischen
Icon-Slot sowie gemeinsame Text- und Seitenabstände anbieten. Kompakte Icons,
Tooltip/Klartext, Hover, Fokus und Tastaturreihenfolge bleiben erhalten. Die
Regressionen müssen DE/EN, größere Schrift, alle drei Nav-Zustände und
Tastatur-/Screenreader-Zugänglichkeit abdecken.

Der gepinnte Katalog hat für Chess & Chains SVG `e8ed1d28…` und PNG
`468460fb…`. Upstream soll den Eintrag mit [V.03-03-SVG](../../assets/branding/icons/chess-and-chains.svg)
(`cf0603b2df50a71e58288496ff041bd4ce7728911b0debb89dba22e30eed325b`)
und [512-px-PNG](../../assets/branding/icons/chess-and-chains-512.png)
(`e2b37a7a4328e87c6cbff852d7f4946d9aaded3ff945b9919dc0fbaf0fb6eb74`)
samt Katalog-Provenienz qualifizieren. Den regulären Checkpoint und die
autorisierten Integrationsprozesse von Glide, STEPS und Chess & Chains nutzen.

Windows-Agent: denselben Produktquellstand aus dem vollständigen Windows-x64-Bundle
nativ mit `--target windows --require-offline --require-installer` bauen.
Receipt und Produktäquivalenz abgleichen. CLI, Stockfish, 20k-Katalog,
gespeicherte Bot-Partie nach Installationspfadwechsel, Studio-Layout und
About einschließlich Logo-03-PNG prüfen. Paketparität, tatsächlich
netzgetrennter Lauf, persönliche Abnahme, Freigaben und Technical Freeze bleiben offen.
