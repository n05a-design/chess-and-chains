# V.0.5.0 · PQ08 – Technische Abschlussqualifikation

**13.12.2026 · Interner Kandidat V.0.4.1 · KI-unterstützt.** Windows 11 x64
(Build 26300, 96 DPI) war für die neue installierte Probe verfügbar. Die
macOS-Nachweise stammen aus dem bestehenden Apple-Silicon-Lauf.

## Übernahme und Paketparität

Der einmalig verifizierte Ausgangs-Main und die Windows-Bauquelle sind
`daaf84d643e94dea79342dc80ae549d019713cfc` (Tree
`d85c5bc8c8392ff1e01e2db19404196345d95cbd`, sauber). [PR #96](https://github.com/n05a-design/chess-and-chains/pull/96)
integrierte den Opening-Fix `b7c008e` nach PQ06/PQ07 aus PR #95. Die
[PR-Matrix](https://github.com/n05a-design/chess-and-chains/actions/runs/49076129859)
bestand 34/34, das [native Build-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/49076618787)
2/2 und die [Post-Merge-Matrix](https://github.com/n05a-design/chess-and-chains/actions/runs/49104650306)
34/34. Zum Prüfzeitpunkt war `main` der einzige Remote-Branch, ohne offene PRs.

| Kandidat | Baucommit und Toolchain | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `ChessAndChains-0.4.1-windows-x64-offline.exe` | `daaf84d643e94dea79342dc80ae549d019713cfc`, CPython 3.14.7, Tk 9.0.4, PyInstaller 6.22.3, Inno Setup 6.7.4 | 172605433 | `b05bc88a1f9156f1d8cbc475db41875de8064153b708d89005dca6fa775e4f5e` |
| `ChessAndChains-0.4.1-macos-arm64-offline.dmg` | `b7c008ecfbf6ffa32758953bb20659817afed89a`, Tree `a5ec0171c5079dad0d9018b922a04b38cc380323`, sauber, CPython 3.14.5, Tk 9.0.3, PyInstaller 6.22.3 | 189677122 | `4aeb8851f877f0e40f4a4e05d6358e4721c4da1a4105ffb38210153a94f793e6` |

`git diff --name-status b7c008e..daaf84d` ergibt fünf Dokumentationspfade.
Produktcode, Repository-Ressourcen und Paketdefinitionen sind quellenidentisch.
NNUE- und Katalog-Hashes stimmen in den Receipts überein. Laufzeiten und
Stockfish-Binärdateien sind plattformspezifisch. Der bestehende DMG wurde in
der kanonischen OneDrive-Ablage vollständig gelesen und gegen die SHA-256 geprüft.

Der Windows-Build lief mit `packaging/build_native.py <Ausgabe> --offline-bundle <geprüfter Bestand> --require-offline --require-installer`.
Erstinstallation pro Benutzer in ein isoliertes Ziel. Alle 259 Nutzdateien
stimmen per Datei-SHA-256 mit dem Staging überein. Das installierte Inventar
umfasst zusätzlich zwei Inno-Deinstallationsdateien. Es enthält Stockfish 19,
das gepinnte NNUE, `lichess-core-20k`, 36 Figuren-SVGs, 63 Größenband-PNGs,
das Figurenmanifest, Laufzeitbibliotheken und Lizenztexte. Das Manifest
entspricht lokal dem LF-Git-Blob `dbd52e2a12b172fddf5d388a8e3c2f35b0547422`.
Quellstart-Tests (`tests.test_e12_workflows`, `tests.test_navigation_architecture`,
`tests.test_spacing_design_compliance`) bestanden 28/28 auf Windows mit Tk 9.0.4.
Die installierte Anwendung wurde mit Windows-Systempfaden und isoliertem Profil
gestartet. Der Windows-Paketnachweis umfasst die neue Installation und die
folgenden gezielten Abläufe. Der allgemeine UX-Audit bleibt in PQ06/PQ07 belegt.

## Technische Plattformmatrix

I = installierte Anwendung, Q = nativer Quellstart mit automatisierter UI-Probe,
A = automatisierte Prüfung, H = persönliche Bedienung. Für historische I- und
Q-Befunde gelten die tatsächlich angegebenen Bauquellen.

| Prüfbereich | Windows x64 | macOS arm64 | Tatsächlicher Baucommit Win / Mac | Nachweis | Offener Punkt |
| --- | --- | --- | --- | --- | --- |
| Private Pakete, Receipts, SHA-256 | A: EXE und Receipt, 259 identische Nutzdateien | A: vorhandener DMG und Receipt lokal geprüft, Paketprüfung vom Apple-Silicon-Lauf | `daaf84d` / `b7c008e` | Receipt, Windows-Inventar, Mac-Abschlussnachtrag | Signierung, Notarisierung |
| CLI, Engine, Katalog, Erststart | I: alle drei CLI-Optionen Exit 0, automatische Bereitstellung, 20.000 SQLite-Zeilen | I: alle drei CLI-Optionen, Bundle und Katalog geprüft. GUI-Erststart auf vorherigem gemeinsamen Stand | `daaf84d` / `b7c008e`, Erststart `94fce37` | Installationsprotokoll, Offline-JSON, Mac-Abschlussnachtrag | Systemseitig netzloser Lauf |
| Lokale Partie, Bot-Partie | I: lokale Partie und Bibliothek, Bot-Antwort mit Stockfish | I: lokale Partie und Bot-Partie mit Stockfish gespeichert | `94fce37` / `94fce37` | PQ06/PQ07, Mac-Abschlussnachtrag | H |
| Analysebericht | I: Stockfish-Analyse gespeichert, ein Bericht im Testprofil nachgewiesen | I: Mehrvariantenanalyse am Brett. Q: Bericht gespeichert | `94fce37` / `94fce37` | SQLite-Stichprobe, Mac-Abschlussnachtrag | Mac: Bericht aus Bibliothek speichern und nach Neustart öffnen |
| Puzzle Lab | I: Lichess-Rätsel `Jn9x1` gelöst, Hinweis verwendet, Versuch gespeichert | I: Tagesrätsel `9VN0L` gelöst, nach DE → EN weiter aktiv | `94fce37` / `94fce37` | PQ06/PQ07, Mac-Abschlussnachtrag | Mac: abweichender Ratingbereich und Thema |
| Connected Learning | A/Q: Workflowtests. Historisches Windows-Testprofil ohne abgeschlossenes Kettenergebnis | I: persönliche Mattübung gelöst, Fortschritt nachgewiesen | A/Q `daaf84d` / I `94fce37` | E12 und Mac-Abschlussnachtrag | Windows: persönlicher vollständiger Ablauf |
| Studien | I: PGN importiert, Varianten und Kommentar bearbeitet, sieben Knoten in SQLite | I: wiederhergestellte Studie editiert, Knoten 1 → 2 | `94fce37` / `b7c008e` | SQLite-Stichprobe, Mac-Abschlussnachtrag | H |
| Opening Studio | I: Repertoire angelegt, Brettzug `e2e4` zeigt `1. e4`, Pfad und Auswahl bei EN → DE erhalten, Repertoire nach Neustart erneut ausgewählt. Historisches I: Repertoirekante gespeichert | I: Brettzug `e2e4` mit Repertoire, Anzeige `1. e4` | `daaf84d`, Kante `94fce37` / `b7c008e` | Installierte Screenshots, E12, Mac-Abschlussnachtrag | P2: Spaltenbeschriftung |
| Endgame und Position Studio | Q: E12-Fachabläufe | I: Arbeitsbereiche geöffnet, Q: ergänzende Fachabläufe | Q `daaf84d` / `94fce37` | E12, Mac-Abschlussnachtrag | H und vertiefte Bedienung am Paket |
| Appearance und Sprachwechsel | I: EN/DE live, Hell/Dunkel, gespeicherte Sprache und Theme nach Neustart | I: Sprachauswahl im geöffneten Studio einschließlich Verwerfen und Speichern | `daaf84d` / `94fce37` | Bilder und Einstellungsprüfung, Mac-Abschlussnachtrag | Mac: Theme-Vorschau, Verwerfen, Speichern und Neustart |
| Restore | I: früherer gezielter Restore, Q: aktuelle Regressionen der Fachbasis | I: separates Restore-Profil geladen und Studie weiterbearbeitet | früherer Windows-Beleg siehe PQ01 / `b7c008e` | PQ01, Mac-Abschlussnachtrag | Vollständigen Owner-Ablauf auf Paketpaar protokollieren |
| Neustart, SQLite, Profilsperre, Shutdown | I: normaler Fensterclose und Neustart. A: Integrität und Fremdschlüssel fehlerfrei, Schema 15. Exklusive Lease während GUI blockiert und nach Close verfügbar | I: App-Menü beendet regulär, Neustart und Restore. A: Integrität, Fremdschlüssel und Profilsperre geprüft | `daaf84d` / `94fce37`, wiederhergestellte Studie `b7c008e` | Profil- und SQLite-Protokoll, Mac-Abschlussnachtrag | H |

Quellen für historische Befunde sind der [PQ06/PQ07-Bericht](2026-12-13_V05-localization-cross-platform-acceptance.md),
der [macOS-Abschlussnachtrag](2026-12-13_V05-consolidation-macos-closeout.md)
und der [PQ01-Produktbericht](2026-12-12_V05-product-qualification.md).
Die erneute Windows-Stichprobe las ausschließlich isolierte Testdaten und
protokollierte frühere Partie, Bericht, Rätselversuch, Studie und Repertoirekante.

### Sichtprüfung und Befunde

Native installierte Ansichten geprüft bei 96 DPI mit äußeren Fenstermaßen
1296 × 859 und 876 × 759 (ca. 1280 × 800 und 860 × 700 Clientbereich), mit
Hell/Dunkel und EN/DE in gezielten Ansichten. Die 28 Quelltests ergänzen
die Geometrie- und Navigationsprüfung. Der Dashboard-Abstand aus PQ03 und
responsive Studioaktionen aus PQ04 sind integriert. Der Opening-Callback
aus PR #96 funktioniert im Windows-Paket über das echte Brett.

**P2:** Die Spalte „Gespielt“ wird in der deutschen Eröffnungswerkstatt
beschnitten, auch in der breiten Paketansicht. Die Bedienung und der
Zugpfad blieben nutzbar. Die bereits lokal vorbereitete Spaltenkorrektur
ist außerhalb von Main erhalten und bleibt für einen gezielten späteren
Studio-Fix im Backlog. PQ08 enthält keine Produktcodeänderung. Die
ausgeführten Proben ergaben keinen neuen P0- oder P1-Befund.

## Offene Plattform- und Owner-Prüfungen

1. **Apple Silicon:** Den vorhandenen geprüften DMG installieren, mit einem
   isolierten Profil aus dem [Owner-Plan](../handover/HUMAN_ACCEPTANCE_PLAN.md)
   starten und drei Abläufe protokollieren. Gespeicherte Partie aus der
   Bibliothek öffnen, mit Stockfish analysieren, Bericht speichern, nach
   Neustart öffnen und Partie sowie Position zuordnen. Danach im Puzzle
   Lab von der Voreinstellung abweichenden Ratingbereich und ein Thema
   wählen, DE ↔ EN wechseln und Filteridentitäten, aktives Rätsel und
   vorgesehene Persistenz prüfen. Schließlich gespeichertes Theme und eine
   weitere Appearance-Einstellung live ändern, verwerfen, Ausgangszustand
   prüfen, erneut ändern und speichern, neu starten. Paket-SHA, Plattform,
   Profil und Ergebnis pro Ablauf festhalten.
2. **Systemseitig netzlos:** Geprüftes Paket samt SHA vorab in eine
   autorisierte isolierte Testumgebung kopieren. Die Host-Verbindung
   bleibt aktiv. Netzwerkadapter der dedizierten VM oder Testmaschine
   für die Probe trennen und die Trennung dort dokumentieren. Mit
   frischem Profil starten, die drei CLI-Checks und Erstbereitstellung
   protokollieren, Stockfish-Partie, 20k-Katalog, Analyse, gespeicherte
   Studie und Lernfortschritt einschließlich Neustart prüfen. Den
   Ablauf ohne Anmeldung oder Aktivierung protokollieren. Diese Prüfung
   steht auf beiden Plattformen aus.
3. **Persönliche Bedienung:** 22 Szenarien je Plattform, einschließlich
   physischer Tastatur, Ziffernblock, Mausrad, Trackpad, Fokusrückgabe,
   DPI/Skalierung, persönlicher Sichtprüfung und Screenreader. Die im
   Owner-Plan dokumentierten Tk-Grenzen gelten weiter.

## Meilenstein und Übergabe

| Gate | Status | Nachweis | Restaufwand | Verantwortlicher |
| --- | --- | --- | --- | --- |
| Implementiert | Erreicht | Opening-Fix `b7c008e`, PQ01–PQ07 integriert | P2 im Backlog | Entwicklung |
| Technisch getestet | Erreicht für die ausgeführten Bereiche | 28/28 fokussiert, 34/34 Pflichtjobs, 2/2 native Build-Jobs der integrierten Basis | Offene Paketproben separat | QA |
| Integriert | Produktbasis in Main | PR #96, Post-Merge 34/34 | PQ08-Dokumentation über separaten PR | Maintainer |
| Installierte Produktqualifikation | Windows gezielte PQ08-Probe belegt, macOS PARTIAL | Private Pakete und Matrix | Drei Mac-Fachproben und systemseitig getrennte Läufe | QA auf beiden Plattformen |
| Persönliche Produktabnahme | Offen | Aktueller [22-Szenarien-Plan](../handover/HUMAN_ACCEPTANCE_PLAN.md) | Physische und visuelle Bedienung | Owner |
| Rechtliche Distributionsfreigabe | Offen | Paket-Receipt und Datei-Inventar, [Lizenzstrategie](../legal/LICENSE_STRATEGY.md) | Stockfish Corresponding Source, NNUE-Rechte, Runtime-Notices, Marken-/Assetfreigaben | Owner und Lizenzprüfung |
| Öffentliche Veröffentlichung | Offen | [Distributionsstrategie](../release/RELEASE_STRATEGY.md) | Signierung, Notarisierung, öffentliche Erstfreigabe und separate Versionsentscheidung | Owner |

Privater Nachtrag im kanonischen OneDrive-Projektordner unter
`.integration-handover/V0.5.0-Product-Qualification-2026-12-12/PQ08-Final-Technical-Acceptance/`.
Das lokale SHA-256-Manifest, das installierte Lieferinventar, die neue
Windows-Probe und der CI-Nachweis liegen dort. Vorhandene Mac-Dateien
bleiben am referenzierten Pfad. Lokale Integrität, Clientinformationen
und unabhängiger Cloudabruf sind getrennt zu protokollieren.

**Prioritäten nach Abschluss der V.0.5.0-Gates** gemäß
[Roadmap](../roadmap/ROADMAP.md) und [Funktionsinventar](../roadmap/FUNCTIONAL_CORE.md):

1. **Schachregeln (F03/W05):** weitere nachweisbar tote Stellungsklassen
   und unabhängige Golden Fixtures für Mattmöglichkeit priorisieren.
2. **Studios (F24/F25):** lokalisierte Spaltenbreiten bei schmalen Fenstern
   und großen Schriften korrigieren. Den vorhandenen P2-Befund als Testfall
   verwenden.
3. **Training und Analyse (F24):** mit Owner-Beobachtungen entscheiden,
   welche Übergänge von eigenen Analyseberichten zu bestehenden persönlichen
   Übungen verbessert werden sollen.
4. **Produktkomfort und technische Schulden (W09–W11):** physische
   Fokus-/Skalierungsbefunde nach ihrer Auswirkung abarbeiten und die
   überprüfbare Zuordnung von Paket-Receipt, Build-Commit und Probe erhalten.

