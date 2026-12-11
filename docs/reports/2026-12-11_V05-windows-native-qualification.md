# V.0.5.0 · Windows Native Qualification (11.12.2026)

**Stand:** Quellcommit des Installers `f9a67fe3b080fea89b1374485cac6f090d7794a1`
(Branch `fix/v05-windows-native-qualification`, Basis `main` `b2dbf26`).
Entwicklungsversion **V.0.4.1**, **nicht freigegeben**. Rohdaten, Logs und
Screenshots liegen im OneDrive-Übergabeabschnitt
`.integration-handover/V0.5.0-Local-first-2026-12-08/Windows-Native-Qualification-2026-12-11/`.

## Umgebung

| | |
|---|---|
| Rechner | TVT0325, Windows 11 Pro 26H2 (10.0.26300), AMD64, 32 logische CPUs |
| Python / Tk | 3.14.7 (CI-gedeckt) / Tk 9.0.4 (SVG-Figuren direkt) |
| Anzeige | Systemskalierung 100 % (DPI 96); 3072×1728 und 1920×1080 |
| Git | Eigenständiger Klon `C:\workspace\chess-v05` außerhalb OneDrive, `core.autocrlf=false` |
| Inno Setup | 6.7.3 (winget `JRSoftware.InnoSetup`, Pro-Benutzer ohne Adminrechte, Installer-Hash von winget geprüft) |
| PyInstaller | 6.22.3 (Produkt-Pin) |
| Main-CI | Run `48773706838`, 26/26 grün (nicht erneut gestartet) |

`scripts/dev_environment.py check`: 0 Fehler, 0 Warnungen.

## P0-Ergebnisse

| Prüfung | Ergebnis |
|---|---|
| OneDrive-Abruf | Alle 18 SHA256-Manifeste im Handover-Baum geprüft (Rohdaten `onedrive-sha256-verification.json`): alle Einträge stimmen, ausgenommen `2026-12-08_V05-local-first-reconciliation.md` in `SHA256SUMS.txt` (Datei wurde nach dem Manifest fortgeschrieben, historische Drift, kein Datenverlust). D110-DMG `fb6daaf`: 189 587 980 Bytes, SHA-256 `5cb2d12c…053e00` stimmt. Vier Git-Bundles bestehen `git bundle verify`; Backup-Branches `e4274af` und `3ba1b83` sind weiterhin darin enthalten. |
| Einordnung | (1) lokal vorhanden: ja. (2) lokale Integrität: SHA-256 bestätigt. (3) Client-Sync: OneDrive-Client läuft, alle 327 Dateien „immer auf diesem Gerät verfügbar"; Erstellungszeit auf diesem Gerät liegt nach der Änderungszeit der Quelle, das Konto ist ein anderes Gerät/Profil als der Ersteller (`C:\Users\Timvo` in älteren Berichten). (4) **Cloudseitig/Web bestätigt: nein**, nicht geprüft. |
| Offline-Ressourcen | Stockfish 19 (SHA `45bc8e49…`), NNUE `nn-1a298aa575a0` (SHA `1a298aa5…`), `lichess-core-20k` mit 20 000 Rätseln (SHA `2ebc99d8…`) stimmen mit den gepinnten Werten. Bereitstellung: das bereits gestagte, 36/36 geprüfte Bundle `staged-windows-x86-64/` wurde nach `build/offline-bundle/windows-x86-64` kopiert und mit `verify_bundle` geprüft. `stage_offline_bundle.py` wurde **nicht** erneut ausgeführt, weil der vollständige Sechser-Ressourcenordner (u. a. macOS-Archiv, 310-MB-Rohdaten) auf diesem Rechner nicht als geprüfter Satz vorliegt. |
| D110-Probe | `probe_native_shutdown.py --runs 3`: Lauf 1 scheiterte nativ (siehe Produktfehler 1). Nach Korrektur: Exit 0. Abbruch-Schließen 329,8 / 205,5 / 164,0 ms, Wiederanlauf-Schließen 335,7 / 182,3 / 162,7 ms. In jedem Lauf `remaining []`, SQLite `integrity ok`, Worker `glide-shell-task-0` aktiv beim Abbruch, danach keine Worker, keine Stockfish-Prozesse, Profil im selben Prozess wieder geöffnet (Sperre frei), keine Tk-Fehler, Tk 9.0.4. Logs: `d110-shutdown-probe.log` (rot) und `d110-shutdown-probe-run2.log` (grün). |
| WinError 1314 | **Nicht reproduzierbar.** Entwicklermodus ist aktiv (`AllowDevelopmentWithoutDevLicense=1`), `Path.symlink_to()` für Datei und Verzeichnis sowie `New-Item -ItemType SymbolicLink` gelingen ohne Erhöhung. Die zwei Schutztests bestehen. Umgebungsproblem des früheren Kontos, keine Produktregression. Keine Änderung an Registry oder Richtlinien. Auf Rechnern ohne Entwicklermodus bleibt die Berechtigung eine Benutzerfreigabe. |
| Installer | `ChessAndChains-0.4.1-windows-x64-offline.exe`, 171 683 804 Bytes, SHA-256 `1859e5d286cc883d0837c6e16466577e1251ac5af73010cdb094909844c026a1`, aus sauberem Commit `f9a67fe` (`dirty:false`), mit `--offline-bundle --require-offline --require-installer`, unsigniert. Kennzeichnung: INTERNAL DEVELOPMENT BUILD – V.0.4.1 – NOT RELEASED. Enthält Stockfish 19, NNUE, 20 000 Rätsel, Lizenzen, Receipt mit Ressourcenmanifest. Ein früherer Installer aus `9ac8d46` (SHA `97b4b9d4…`) fehlte die Startseitenkorrektur und ist überholt. |
| Installationsabnahme | Per-User-Installation in isolierten Ordner ohne Entwicklungsumgebung (PATH auf System32 reduziert): `--version`, `--headless-check`, `--offline-check` ok. Erststart mit isoliertem Profil provisioniert Engine und Katalog offline. Regulärer Shutdown über Fensterschließen (Exit sauber), Wiederanlauf, SQLite `integrity ok`. Deinstallation entfernt Programm, Startmenü- und Desktop-Verknüpfung, **lässt das Profil unberührt**. Neuinstallation des Final-Installers und Startseite: Engine „Stockfish 19", Rätselkatalog „Bereit · 20 000 Rätsel". |
| Netzwerk | Prozess und Kindprozesse 24 s nach Start: 0 TCP-Verbindungen zu Remote-Adressen, 0 UDP-Endpunkte (**gemessen**, 3-Sekunden-Takt). Es wurde keine Netzwerktrennung durchgeführt; „funktioniert ohne Netzwerkverbindung" ist damit nicht durch Trennung bewiesen. |

## Produktfehler (nativ gefunden, behoben, mit Regressionstest)

1. **`TclError: can't determine container window` beim Schließen** (Tk 9, Windows). `_reflow_board_selectors` ordnete bei `<Configure>` während des Abbaus des Wurzelfensters Widgets neu an. Die Shutdown-Probe meldete zwei Fehler je Lauf. Korrektur: Abbruch bei `_closed` oder bereits zerstörten Widgets. Test `test_close_after_first_layout_leaves_no_tk_callback_errors` (vorher rot). Commit `9ac8d46`.
2. **Startseite blieb auf „Engine fehlt" / „Nur Demo"**, obwohl Engine und 20k-Katalog aktiv waren (Bildschirmfoto der ersten Installation, erst nach erneutem Seitenwechsel korrekt). Ursache: `_finish_pack_task` und die Provisionierung frischten die sichtbare Startseite nicht auf. Korrektur `_refresh_home_status()`. Test `test_finished_pack_load_repaints_visible_start_page`. Commit `08197ec`. Verifiziert am installierten Final-Build.

## Native Testläufe (Python 3.14.7, Tk 9.0.4)

| Suite | Ergebnis |
|---|---|
| ruff, mypy (38 Dateien), `check_policy`, `verify_starter`, `verify_glide_integration`, `verify_document_links`, Testinventar (987) | grün |
| `ci_tests.py gui` | 275 Tests OK (1 Skip, macOS-spezifisch) |
| `ci_tests.py headless` | 700/701 grün. Ein Fehler in `test_overlong_output_line_aborts_the_handshake`: `PermissionError WinError 32` beim Aufräumen des Temp-Ordners; der Test besteht einzeln dreimal, der Fehler tritt nur im vollen Lauf auf. Vermutete Dateisperre durch Virenscanner/Indexer, nicht als Produktfehler eingestuft, **nicht behoben**, in der Folgearbeit zu beobachten. |
| Hinweis | Ein im Checkout gestagtes `build/offline-bundle` lässt drei Tests in `test_resources.py` fehlschlagen (Tests setzen kein Bundle voraus). Für die sauberen Läufe wurde das Bundle zeitweise verschoben; der Rechner-Checkout ist davon nicht betroffen. |

## Performance-Paket E (`perf_phases.py --bundle auto --runs 3`, Commit `08197ec`)

Echtes Bundle, Windows 11, 32 CPUs, Python 3.14.7, Tk 9.0.4. Medianwerte, Rohdaten
`perf-phases-windows.json`. Nur mit Windows-Messungen gleicher Grenzen vergleichbar,
**kein** plattformübergreifender Geschwindigkeitsvergleich.

| Phase | Median |
|---|---|
| UI-Importe / Tk-Root / App gebaut | 0,79 s / 0,92 s / 1,48 s |
| Hauptfenster sichtbar / Dashboard bedienbar (Erststart) | 1,92 s / 1,93 s |
| Ressourcen bereit Erststart / Warmstart | 10,65 s / 2,16 s |
| Warmstart: Fenster sichtbar / Dashboard bedienbar | 2,02 s / 2,11 s |
| Engine-SHA (103 MB) / NNUE-SHA (98,5 MB) | 94,6 ms / 93,0 ms |
| UCI-Probe / Engine `uciok` / `isready` / erste Analyse (250 ms) | 1 152 ms / 335 ms / 368 ms / 250 ms |
| Rätselpaket parsen / Zugfolgen validieren / SQLite-Index | 595 ms / 11 736 ms / 2 419 ms |
| Paket-Provisionierung gesamt / Warmstart | 16 255 ms / 44 ms |
| Hauptthread-Latenz Erststart (p50 / p95 / max) | 11,5 / 197,6 / 275,5 ms, 30 Aussetzer > 100 ms |
| Hauptthread-Latenz Warmstart (p50 / p95 / max) | 8,8 / 12,1 / 12,5 ms, 0 Aussetzer |
| Studie 421 Knoten: Import / Laden | 175 ms / 112 ms |
| Studie 9 323 Knoten: Import / Laden | 4 072 ms / 3 947 ms |
| Figurenatlas 36 Bilder kalt / gecacht | 8,0 ms / 0,02 ms |
| Dashboard-Abfrage (6 Statements) wiederholt | 27,8 ms |

**E-1 Figurenatlas:** unter Tk 9 wird SVG direkt gerendert, der PNG-Atlas nicht geladen.
Der Befund (Tk 8.6) ist auf diesem System **nicht prüfbar**; keine Umsetzung.
**E-2 Große Studien:** bestätigt. Das Öffnen von 9 323 Knoten blockiert den Hauptthread
rund 3,9 s. Es wurde bewusst **keine** Optimierung umgesetzt: ein Hintergrundauftrag muss
die Lifecycle- und Cancellation-Verträge des `TaskQueue` erhalten und braucht eigenen
Entwurf und Nativ-Nachweis; das ist als nächster Entwicklungsschritt vorgemerkt. Der
Erststart-Hauptthread zeigt 30 Aussetzer > 100 ms während der Provisionierung
(vermutlich Abschluss-Callbacks auf dem Tk-Thread), ebenfalls Folgebefund. Engine-Hash,
Threads und Prozesswiederverwendung unverändert.

## Nicht ausgeführt oder offen (konkrete Blocker)

- **Interaktive Oberflächenprüfung (Scroll-Matrix, Buttons, Figurensets, Logo-Sichtprüfung, 22 Abnahmeszenarien):** nicht manuell durchgeführt. Bildschirmfoto der Startseite des installierten Builds liegt vor; das Fenstersymbol und das Signet sind dort sichtbar. Die automatisierten GUI-Tests (275) decken Scrollrouting, Brett, Figuren und E12-Abläufe ab, ersetzen aber **keine** persönliche Abnahme.
- **High-DPI:** nur 100 % tatsächlich vorhanden. 125/150/200 % nicht geprüft; Systemskalierung wurde ohne Freigabe nicht verändert.
- **Screenreader/NVDA, Ziffernblock:** nicht geprüft, bleiben persönliche Abnahme.
- **Netzwerktrennung:** nicht durchgeführt.
- **Cloud-Web-Verifikation von OneDrive:** nicht durchgeführt.

## Framework

Shell 0.14.0 und Bento 0.5.6 bleiben. Kein neuer kanonischer Checkpoint in Glide-`main`
(`72ffe6dc`, Shell 0.15.1). G1–G3 liegen in offenen Glide-PRs #239–241, die
Integrationsprobe #244 ist „nicht mergen". Chess-Übernahmematrix:
[G4/G6-Übernahmematrix](2026-12-11_G4-G6-uebernahmematrix.md). Zwischencheckpoint
`2a133b94` wurde nicht übernommen. Glide und STEPS wurden nur lesend abgefragt.

## Owner-Gates (offen)

Persönliche Abnahme (Oberfläche, Logo, Figuren, Screenreader, High-DPI), Stockfish/NNUE-
Rechtsprüfung (ADR-001/005/006), Signierung, Veröffentlichung, Merge des PR dieses
Branches, Koordination mit Draft-PR #84.
