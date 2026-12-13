# V.0.5.0 · PQ09 – Technischer macOS-Abschluss

**13.12.2026 · V.0.4.1 · Apple Silicon · KI-unterstützt.**
Ausgangsbasis `b16431314d280965716b18162a50df9d7db677d4` nach PR #97.
[Post-Merge-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/49107619706)
erfolgreich. Produktbaum und Paketdefinitionen entsprechen der Mac-Bauquelle
`b7c008ecfbf6ffa32758953bb20659817afed89a`. Die geprüfte Original-DMG
(189.677.122 Bytes) hat SHA-256
`4aeb8851f877f0e40f4a4e05d6358e4721c4da1a4105ffb38210153a94f793e6`.
Die App wurde aus dem schreibgeschützt eingehängten DMG kopiert und aus einem
privaten Ordner mit einem isolierten, synthetischen Testprofil gestartet.

## Ergänzung zur PQ08-Plattformmatrix

Die [PQ08-Matrix](2026-12-13_V05-final-technical-acceptance.md#technische-plattformmatrix)
führt die bisherigen Windows-Nachweise und Paketdaten. Hier stehen nur die
neuen Mac-Ergebnisse.

| Prüfung | Art | Status | Nachweis |
| --- | --- | --- | --- |
| PQ09.1 · Bibliotheksanalyse | Installiert, `b7c008e` | PASS | Bibliothek über die Brettschaltfläche geöffnet. Stockfish 19 speicherte den Bericht automatisch. Nach regulärem Neustart in „Saved analyses“ geöffnet. Fünf Positionen für Partie 1. Zugliste e4/e5/Nf3/Nc6 und Stellung am Anfang bestätigt. SQLite zeigte einen zusätzlichen Bericht für dieselbe Partie, unveränderte gespeicherte Zugfolge, `integrity_check=ok`, keine Fremdschlüsselfehler. |
| PQ09.2 · Puzzle-Filter | Installiert, `b7c008e` | PASS | Katalog lichess-core-20k. Rating 1000–1199 und Theme-ID `advancedPawn` ergaben 88 Aufgaben. `1y9S4` und beide Filter blieben über EN → DE → EN erhalten. Die Oberfläche wechselte u. a. „Tag“ ↔ „Kennung“. Diffs der SQLite-Exporte für Versuche und Fortschritt waren leer. Nach Neustart blieben Sprache und Katalog gespeichert. Filter setzen sich gemäß Sitzungsverhalten zurück. |
| PQ09.3 · Erscheinungsbild | Installiert, `b7c008e` | PASS | Hell und Eckenradius 6 px live im Opening Studio. Verwerfen stellte Dunkel und den vorherigen Radius wieder her. Einstellungs-SHA vor Vorschau, währenddessen und nach Verwerfen identisch. Explizites Speichern von Hell/6 px und Neustart bestätigt. Reguläres Beenden ausgeführt. |
| Schmaler Canvas | Installiert, `b7c008e` | FAIL | Bei 860 × 700 Tk-Inhalt blieb der Hintergrund um das Opening-Brett nach Hell → Dunkel hell, auch nach Abwarten des Layouts. Spielfeldfarben sind davon getrennt. |
| Canvas nach Korrektur | Installiert, `a4c60c8` und nativer Quelltest | PASS | Opening und Endgame geben die Palette an montierte Brett-Canvases weiter. Regression vor dem Fix: `#FFFFFF` statt `#1C1C1E`. Danach 9 E12-Tests und gezielte Callback-Lifecycle-Probe erfolgreich. In der installierten App Vorschau, Verwerfen und Workspace-Wechsel bei schmaler Geometrie geprüft. |
| Physisch getrennter Offlinelauf | Netzgetrennte Installation | BLOCKED | Keine ausdrücklich dafür autorisierte isolierte Umgebung verfügbar. Die Paket-Offline-CLI bestätigte Stockfish 19 und 20.000 Rätsel. |
| Persönliche Abnahme | Owner | NOT TESTED | Bestehende 22 Szenarien je Plattform. |

## Paketfolgen und Offline-Probe

Nur wegen des reproduzierten Canvas-Fehlers wurde ein privater Apple-Silicon-DMG
auf `a4c60c808e7068c60e626f1b9eb808ae4810b26f` gebaut. SHA-256
`5ad777dc68ed389ea6b33beff68f83e61b3ffde5d06a6259f3efdc5bd6fb24e1`.
Die neu aus dem Abbild kopierte App bestand `--offline-check`. Plattformpakete
aus PQ08 bleiben gültig für ihren gemeinsamen Funktionsstand. Der korrigierte
Mac-DMG weicht durch die Studio-Canvas-Korrektur vom vorhandenen
Windows-Offline-Installer ab. Der Windows-Paketstand wurde in PQ09 nicht erneut geprüft.

Für den netzlosen Nachweis den geprüften DMG vorab auf eine dafür freigegebene
VM oder einen separaten Mac übertragen. Nur dort den Netzwerkadapter trennen
und den Zustand protokollieren. Die App aus dem DMG kopieren und starten:

```bash
export CHESS_AND_CHAINS_DATA_DIR="$(mktemp -d)"
bin="$PWD/Chess & Chains.app/Contents/MacOS/Chess & Chains"
"$bin" --version && "$bin" --headless-check && "$bin" --offline-check && "$bin"
```

Stockfish und 20k-Katalog abwarten. Lokale Partie, Bot-Partie, Analyse, Rätsel,
Studie und Lernfortschritt ausführen. Regulär beenden und mit demselben Profil
neu starten. macOS und Windows getrennt protokollieren.

Privater Nachtrag: `.integration-handover/V0.5.0-Product-Qualification-2026-12-12/PQ09-MacOS-Technical-Closeout/`.
Die Spalte „Gespielt“ bleibt als P2 für die spätere Studio-Phase vorgemerkt.
Physische Bedienung, DPI, Screenreader, visuelle Abnahme, Corresponding Source,
NNUE-Rechte, Notices, Marke, Signierung, Notarisierung und Erstfreigabe bleiben offen.
