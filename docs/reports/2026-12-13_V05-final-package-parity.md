# V.0.5.0 · PQ10 – Windows-Paketparität

**13.12.2026 · V.0.4.1 · BLOCKED · KI-unterstützt.**

Ausgangs-Main `cf119e57a56f493e64b758171c61cb2ab291a770` nach PR #98.
Der Vergleich von `a4c60c808e7068c60e626f1b9eb808ae4810b26f` mit
diesem Main ergibt ausschließlich Dokumentationspfade. Produktcode,
Laufzeitressourcen und Paketdefinitionen entsprechen damit der Bauquelle
des [PQ09-Mac-DMGs](2026-12-13_V05-macos-technical-closeout.md). Die
lokal gelesene DMG-Datei stimmt mit der SHA-256 im Receipt überein
(`5ad777dc68ed389ea6b33beff68f83e61b3ffde5d06a6259f3efdc5bd6fb24e1`).

| Prüfung | Status | Nachweis |
| --- | --- | --- |
| Windows-Offline-Eingaben | PASS | Die gepinnten Ressourcen wurden mit `scripts/stage_offline_bundle.py --platform windows-x86-64` bereitgestellt. 20.000 Rätsel validiert. Katalog und NNUE entsprechen den Mac-Receipt-Hashes. |
| Windows-Offline-Installer | BLOCKED | Der verfügbare Host ist Darwin arm64. Der native Windows-Build wurde mit Exitcode 1 am Cross-Build-Gate abgewiesen. Eine erreichbare native Windows-x64-Umgebung mit lokaler Toolchain steht in dieser Sitzung aus. |
| Installierte Canvas-Prüfung | NOT TESTED | Sie benötigt den neuen Windows-Installer. Die installierten Mac-Nachweise und die bisherigen Windows-PQ08-Nachweise bleiben referenziert. |
| Korrigierte Paketparität | BLOCKED | Äquivalenz der Build-Quellen belegt. Windows-Artefakt, Receipt und installierter Lauf stehen aus. |
| Physisch getrennter Offlinelauf | BLOCKED | Keine ausdrücklich dafür autorisierte isolierte Umgebung. [Vorhandene Prüfanleitung](2026-12-13_V05-macos-technical-closeout.md#paketfolgen-und-offline-probe). |

## Fortsetzung auf dem nativen Windows-Rechner

Sauberen Checkout von `cf119e5` oder einen auf Produktäquivalenz geprüften
späteren Dokumentationscommit verwenden. Den LF-Bytevertrag beibehalten.
In der vorhandenen Windows-Build-Umgebung das bereits verifizierte
Windows-Bundle bereitstellen und aus dem Checkout ausführen:

```powershell
python scripts/dev_environment.py check
python packaging/build_native.py $output --target windows --offline-bundle $offlineBundle --require-offline --require-installer
```

`$output` ist ein neuer Ausgabeordner außerhalb des Checkouts und
`$offlineBundle` der Pfad des bereitgestellten Windows-Bundles.
Receipt, tatsächlich installierte Dateien und CLI im isolierten Profil prüfen.
Opening und Endgame jeweils bei 860 × 700 und 1280 × 800 mit Dark-Vorschau,
Verwerfen, Speichern, Workspace-Wechsel und Neustart verifizieren. Den
Canvas-Hintergrund getrennt von den Spielfeldfarben bewerten.

Der [Owner-Abnahmeplan](../handover/HUMAN_ACCEPTANCE_PLAN.md) behält die
bestehenden Kandidaten und 22 Szenarien bei. Technical Freeze für die gemeinsame
Abnahme nach erfolgreicher Windows-Qualifikation bestätigen. V.0.5.0, die
persönliche Abnahme sowie die Lizenz- und Vertriebsfreigaben bleiben offen.
