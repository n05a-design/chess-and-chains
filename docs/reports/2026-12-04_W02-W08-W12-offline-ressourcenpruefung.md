# Offline-Ressourcenprüfung vom 04.12.2026

**TESTED:** lokale Ressourcenintegrität, Produkt-Rätselpaket und nativer
Stockfish-/NNUE-Einzeltest auf Apple Silicon.
**IMPLEMENTED / NOT TESTED:** Der Verifier-Vertrag trennt manifestierte
Build-Ressourcen von ausdrücklich erlaubten lokalen Zusatznachweisen. Ein
direkter Wiederholungslauf am kanonischen OneDrive-Verzeichnis ist in dieser
isolierten Sitzung nicht erfolgt. **OPEN:** fachkundige Vertriebsprüfung
sowie Produkt- und Installerabnahme.

## Ausgangslage

Geprüfter Manifest- und Verifier-Stand: `4e5341cde6700e19b8f068e43a673ece6a0703da`
(Merge PR #42, durch Abfrage von `refs/heads/main` bei `origin` bestätigt).
Umgebung: macOS 27.2.1, arm64, Python 3.14.5. Physischer Bestand:
`chess-and-chains/build/offline-resources/2026-12-02` im OneDrive-Hauptcheckout.
Der separate Nachweis-Worktree liegt ebenfalls unter OneDrive. Der
Synchronisierungsstand zu anderen Geräten wurde nicht geprüft.

## Prüfungen

| Prüfung | Ergebnis |
| --- | --- |
| `shasum -a 256 -c SHA256SUMS.txt` im Ressourcenordner | Exit 0, alle acht Einträge stimmen einschließlich lokalem Manifest und App-Quellarchiv. |
| `python3 scripts/verify_offline_resources.py <Ressourcenordner>` vom Merge-Commit | Exit 1. Zeile 7 listet das lokale `offline-resources.json`. Zeile 8 listet das App-Quellarchiv. Der Verifier erwartet exakt die sechs im Git-Manifest gepinnten Dateien. |
| Derselbe Verifier über ein temporäres Eingabeverzeichnis mit den sechs Originaldateien und den unveränderten zugehörigen Prüfsummenzeilen | Exit 0. Alle sechs Dateigrößen und SHA-256 stimmen mit dem Git-Manifest überein. Alle 20.000 Rätsel wurden revalidiert, einschließlich Pack-Metadaten und Mindestwertung 1000. |
| Native UCI-Prüfung mit `/usr/bin/arch -arm64 <extrahiertes Stockfish-Binary>` | Exit 0. `lipo -archs` meldete `x86_64 arm64`. UCI meldete `Stockfish 19`, `uciok`, `readyok` und die Verwendung der separaten OneDrive-Datei `nn-1a298aa575a0.nnue`. Die Suche erreichte Tiefe 8 und lieferte `bestmove e2e4`. |

Für den UCI-Test nur `stockfish/stockfish-macos-universal` aus dem geprüften
Archiv in ein temporäres Verzeichnis extrahieren und ausführbar machen.
Dann interaktiv `uci`, `setoption name Threads value 1`,
`setoption name EvalFile value <absoluter NNUE-Pfad>`, `isready`,
`position startpos` und `go depth 8` senden. Nach `bestmove` mit
`quit` beenden. Im ersten Versuch gab es durch den ungeeigneten Befehl
`wait` und sofortiges `quit` nur Tiefe 1. Der erfolgreiche Lauf wartete
explizit auf die Engine-Ausgabe.

## Erneute Verifikation

Aus einem Checkout des geprüften Merge-Commits ausführen, der zum Lesen des
OneDrive-Hauptbestands autorisiert ist. Die temporären Verweise dienen der
Auswahl der sechs Build-Ressourcen im bereits autorisierten Prozess.

```bash
python3 - '/absoluter/OneDrive-Pfad/chess-and-chains/build/offline-resources/2026-12-02' <<'PYTHON'
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

source = Path(sys.argv[1]).resolve(strict=True)
assets = json.loads(Path("packaging/offline-resources.json").read_text())["assets"]
with TemporaryDirectory(prefix="chess-resource-verification-") as directory:
    inputs = Path(directory)
    for name in assets:
        (inputs / name).symlink_to(source / name)
    lines = (source / "SHA256SUMS.txt").read_text().splitlines(keepends=True)
    (inputs / "SHA256SUMS.txt").write_text("".join(
        line for line in lines if line.strip() and line.split(maxsplit=1)[1].strip() in assets
    ))
    subprocess.run(
        [sys.executable, "-B", "scripts/verify_offline_resources.py", str(inputs)],
        check=True,
    )
PYTHON
```

## Übergabe

1. Für weitere lokale Prüfungen den kanonischen OneDrive-Bestand aus einem dafür
   autorisierten Checkout verwenden. Das App-Quellarchiv in dieser Ablage hat
   den früheren Stand `aa3358ebb460` im Namen. Es wurde hier nur gegen seine
   Prüfsumme geprüft und ist kein Quellnachweis für den Merge-Stand.
2. macOS-Installer und freigegebene weitere Plattformen separat abnehmen.
   Der UCI-Test deckt die Produktintegration, Windows-Ausführung und den
   Erststart auf einem frischen System nicht ab.
3. Q-001 bleibt gemäß [ADR-001](../decisions/ADR-001_ENGINE_LICENSE.md)
   offen. Für die fachkundige Prüfung die konkrete NNUE-/Trainingsdaten-
   Provenienz, den korrespondierenden Quell- und Buildbestand und die konkrete
   Paketform vorlegen. Die lokalen Hash-Vergleiche sind kein unabhängiger
   Abgleich der Artefakte mit Upstream-Signaturen.
4. Rechte- und Integritätsprüfung vor der öffentlichen Ressourcenablage
   abschließen. Für die Distribution sind gemäß
   [ADR-006](../decisions/ADR-006_DISTRIBUTION.md) versionierte GitHub
   Release Assets vorgesehen. Dieser Auftrag hat keine Ressourcen veröffentlicht.

KI-gestützte technische Prüfung und Dokumentation. Die Bewertung des konkreten
Vertriebs und die Freigabe bleiben bei den zuständigen Personen.

## R02-Nachtrag (2026-12-04)

Der Fehler im damaligen Verifier-Stand wurde auf Branch
`fix/r02-resource-handover-closure` behoben: die sechs manifestierten
Build-Eingaben bleiben exakt erforderlich; nur das lokale Manifest und ein
historisches App-Quellarchiv mit dem dokumentierten alten Commit-Präfix sind
als lokale, nicht distributierbare Prüfsummeneinträge zugelassen. Beide
Zusatzdateien werden vorhandenheits- und hashgeprüft; andere Extras werden
abgelehnt. Die fokussierten Regressionen laufen gegen isolierte Testdaten.

Der historische Exitcode 1 oben bleibt ein korrekter Nachweis für den
damaligen Merge-Commit. **NOT TESTED:** Der neue Verifier wurde von diesem
Worktree aus nicht gegen den konkreten OneDrive-Ordner erneut ausgeführt,
weil der zentrale Hauptcheckout nicht zur zugänglichen Arbeitsfläche gehört.
Siehe den [R02-Bericht](2026-12-04_R02-resource-handover-closure.md) für
den aktuellen Commit, die Tests und die Zugriffsgrenze.
