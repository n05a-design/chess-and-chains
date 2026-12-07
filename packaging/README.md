# Packaging

[ADR-006](../docs/decisions/ADR-006_DISTRIBUTION.md) verlangt einen
vollständigen Offline-Installer je freigegebener Zielplattform. Die
[Release-Strategie](../docs/release/RELEASE_STRATEGY.md) beschreibt die
Artefaktabnahme. Das vorhandene Wheel und der macOS-Entwicklungsbundle
sind Entwicklungsartefakte.

## Gepinnte Offline-Build-Eingaben

Das [Ressourcenmanifest](offline-resources.json) benennt die Revision,
Ressourcen-ID, Zielplattform/Architektur, erwartete Dateinamen, Ursprung,
Byte-Länge, SHA-256, GPL-Quellzuordnung, relativen Buildpfad und den
geplanten Release-Asset-Namen. `url: null` und
`PLANNED_NOT_UPLOADED` bedeuten, dass es kein veröffentlichtes Release-Asset
und keine Release-URL gibt. Am 04.12.2026 stimmten Größe und SHA-256 aller
sechs lokalen OneDrive-Dateien mit dem Git-Manifest überein. Das 20k-Pack
und Stockfish 19 mit separatem NNUE auf macOS arm64 wurden geprüft.
[Prüfbericht](../docs/reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md)

Der SPDX-2.3-Entwurf in [offline-sbom.spdx.json](offline-sbom.spdx.json)
beschreibt die geplante Stückliste. Er ist **kein Installer-SBOM**: Python-,
Tcl/Tk- und native Runtime-Versionen sowie tatsächliche Installer-Inhalte,
Hashes und Notices können erst nach Erstellung der Plattformpakete final
inventarisiert werden.
Der derzeit eingecheckte Entwurf bildet weiterhin den Quellstand `0.4.0` ab.
Für `0.4.1` oder einen späteren Release muss er nach Festlegung des exakten
Quell-Commits und der tatsächlich gebauten Artefakte neu erzeugt und geprüft
werden; bis dahin darf er nicht als aktuelle Stückliste ausgegeben werden.

Der Tag `resources-2026-12-02` ist für die Ressourcenablage vorgesehen.
Die GitHub-Einstellung für unveränderliche Releases muss vor der
Veröffentlichung dieser Assets aktiviert werden. Pro Revision gilt

- Stockfish-19-Upstream-Archive für die aktuellen Build-Kandidaten macOS
  Universal und Windows x86-64 Universal. Beide Archive enthalten die
  Upstream-Lizenz und Autorenliste. Weitere Architekturen benötigen eigene
  Prüfsummen und native Nachweise.
- Gepinnter Stockfish-Quellstand und das passende NNUE für den Build und
  die Prüfung des korrespondierenden Quellbestands. Das enthaltene Netz der
  installierten Engine ist pro Zielplattform zu belegen.
- Vollständiges `lichess-core-20k`-Archiv mit Manifest, JSONL, Importbericht
  und CC0-Lizenztext. Der separate CC0-Rohsnapshot dient der Reproduktion.
  Der laufend aktualisierte Upstream-Export ersetzt den gepinnten Snapshot
  erst mit einer neuen, separat geprüften Ressourcenrevision.

Die sechs Eingaben werden im Build unter
`build/offline-resources/2026-12-02/` erwartet. Diese Ablage ist
Build-Eingabe und Sicherung, keine Runtime-Abhängigkeit; der Build darf keine
absoluten Ablagepfade benötigen. Für die Revision ist ein SHA-256-Listenfile
vorgesehen. Der Ressourcenpfadvertrag ist im Manifest festgehalten:
`CHESS_AND_CHAINS_BUILD_RESOURCES_DIR` kann auf ein gemeinsam genutztes,
versionsspezifisches Verzeichnis außerhalb von Git zeigen. Ohne Variable
nutzt der Prüfer `relative_build_root` relativ zum Repository; auch relative
Overrides werden am Repository-Root aufgelöst. Ein explizites Verzeichnis
als Positionsargument überschreibt die Umgebungsvariable. Das gewählte
Verzeichnis muss alle sechs Dateien und `SHA256SUMS.txt` enthalten. Jede
gepinnte Ressource muss genau einmal gelistet sein und gegen Dateigröße,
Manifest-SHA-256 und Listen-SHA-256 bestehen. Zusätzlich akzeptiert der
Vertrag ausdrücklich nur `offline-resources.json` und ein lokales
Quellarchiv, dessen Name den historischen Commit-Präfix `aa3358ebb460` und
eine freigegebene Archiv-Endung enthält. Diese Ergänzungen werden ebenfalls
auf sichere Einzeldateinamen, Existenz und tatsächlichen SHA-256 geprüft;
sie bleiben lokale Nachweise und sind weder Build-/Installer-Ressourcen noch
GitHub-Release-Assets. Jeder andere zusätzliche Eintrag, ein fehlender oder
doppelter Eintrag, ein ungültiger Digest, ein absoluter Pfad oder
Pfadtraversal wird abgelehnt. Die Prüfsummenliste ist kein Ersatz für den
manifestgepinnten Hash der sechs Build-Eingaben.

Der Prüfer lädt niemals Ressourcen herunter. Lokale und automatisierte
Paketierung soll diesen Vertrag nutzen; ein GitHub-Release-Asset-Downloader
ist nicht implementiert.

Direkte Prüfung mit Python ab 3.11:

```bash
CHESS_AND_CHAINS_BUILD_RESOURCES_DIR=/path/to/offline-resources/2026-12-02 \
  python3 scripts/verify_offline_resources.py
```

Der Prüfer arbeitet ohne Netzwerk und vergleicht Dateigrößen und SHA-256
gegen Manifest und `SHA256SUMS.txt`, danach Paketversion und Rätselanzahl.
Für jedes Rätsel validiert er den Aufbauzug und alle Lösungszüge. Der Prüfer
belegt nicht allein die Engine-Archive: deren Inhalte, Architekturen,
eingebettetes NNUE, Lizenzdateien und Quellzuordnung müssen zusätzlich pro
Archiv kontrolliert werden. Für Paketstruktur und vorgeschlagene
Runtime-Pfade siehe `package_layout` im Ressourcenmanifest. Die App muss
Engine und Rätselkatalog ab dem ersten normalen Start ohne Konfiguration
finden. Korrespondierender Quellbestand, Lizenztexte und Notices müssen der
konkreten Binary zugeordnet werden.
Die Aufbereitung des Rätselpacks ist im
[IV-B-Bericht](../docs/reports/2026-11-28_W08-IV-B-lichess-produktdaten.md)
beschrieben.


## Offline-Bundle und Erststart (Paket 3.4)

`scripts/stage_offline_bundle.py` erzeugt aus den geprüften Build-Eingaben das
Plattform-Bundle, das jedes Produktpaket als `offline/` einbettet:

```text
offline/
  OFFLINE_RESOURCES_MANIFEST.json      # SHA-256 aller Laufzeitdateien
  engine/stockfish/stockfish[.exe]
  engine/stockfish/nnue/nn-1a298aa575a0.nnue
  puzzles/lichess-core-20k/{manifest.json,puzzles.jsonl,...}
  licenses/stockfish/ (Copying.txt, AUTHORS, …)
  licenses/source/stockfish-sf_19-source.tar.gz
```

```bash
python3 scripts/stage_offline_bundle.py            # Plattform dieses Systems
python3 scripts/stage_offline_bundle.py --platform windows-x86-64
```

Der Quellstart findet `build/offline-bundle/<plattform>` ohne Konfiguration.
Beim ersten Start registriert die App Stockfish mit NNUE, prüft die Hashes und
installiert den Rätselkatalog ins Profil. Das Installationsverzeichnis darf
schreibgeschützt sein. Linux hat noch kein gepinntes Stockfish-Artefakt und
deshalb kein Bundle (späteres Arbeitspaket).

Ein erneutes Staging ersetzt ein vorhandenes Bundle erst nach vollständiger
Prüfung. Scheitert der abschließende Verzeichniswechsel, stellt das Skript das
bisherige Bundle wieder her; gelingt auch das nicht, bleibt es unverändert
unter `<ziel>.previous` und die Fehlermeldung nennt diesen Ort.

`chess-and-chains --offline-check` prüft das gefundene Bundle ohne Fenster und
ohne Profilschreibzugriff: alle SHA-256-Werte, UCI-Bereitschaft von Stockfish
mit NNUE und den vollständigen Rätselkatalog. Ausgabe ist JSON, Exitcode 0 bei
Erfolg, sonst 2. Die nativen Builds (Paket 4.1) nutzen das als Paket-Smoke.
## Native Builds (Paket 4.1)

Ein Skript für alle Zielplattformen, PyInstaller-Einordner, nur interne Builds:

```bash
python -m venv ../cc-build-venv && ../cc-build-venv/bin/pip install -r packaging/native-build-requirements.txt
../cc-build-venv/bin/python packaging/build_native.py ../cc-native                      # Entwicklungsbuild
../cc-build-venv/bin/python packaging/build_native.py ../cc-native \
    --offline-bundle build/offline-bundle/macos-universal --require-offline            # Produktkandidat
```

| Ziel | Ergebnis | Bundle-Ort |
| --- | --- | --- |
| macOS (P1 Apple Silicon, P3 Intel) | `Chess & Chains.app`, ad-hoc signiert, DMG | `Contents/Resources/offline` |
| Windows x64 (P2) | `ChessAndChains\ChessAndChains.exe`, Inno-Setup-Installer ([Skript](windows/chess-and-chains.iss)), ohne ISCC ZIP; mit `--require-installer` bricht der Build ohne ISCC ab (CI) | `offline\` neben der EXE |
| Linux (P4, später) | Ordner und `.tar.gz`, nur Entwicklung | `offline/` neben der Programmdatei |

Das Skript prüft vor dem Verpacken, dass alle Paketdaten (Figuren, Marke,
Kataloge, Shell/Bento) hashgleich enthalten sind, startet die eingefrorene App
mit frischem, isoliertem Profil (`--headless-check`, mit Bundle zusätzlich
`--offline-check` aus Paket 3.4) und schreibt eine quellgebundene Quittung
(`*.receipt.json`: Commit, Python, Tcl/Tk, PyInstaller, Shell/Bento,
Bundle-Hashes, Lizenzhinweise, Smoke-Ergebnis, offene Gates). Lizenztexte von
Python, Tcl/Tk, PyInstaller und Chess & Chains landen in `licenses/`, die der
Offline-Ressourcen in `offline/licenses/`. Cross-Builds gibt es nicht.

Der Workflow [Native internal builds](../.github/workflows/native-builds.yml)
baut macOS arm64 (DMG) und Windows x64 (Inno Setup) ohne Offline-Bundle und
lädt nur die Quittungen hoch, weil das Repository öffentlich ist.
Signierung, Notarisierung, Universal-Build und Veröffentlichung bleiben
getrennte Owner-Gates.

## E07-B und der Release-Entwurf

Das Wheel erfasst beide verwalteten Framework-Pakete, die Teilmanifeste,
den Katalog sowie sechs SVG- und PNG-Markenressourcen. Der MPL-2.0-Lizenztext
liegt zugleich als Meta-Lizenz und im Shell-Paket vor.

Der lokale Generator scripts/render_release_draft.py rendert das veröffentlichte
SHAYE-Format von [Glide v1.2.1](https://github.com/n05a-design/glide-to-do/releases/tag/v1.2.1)
als Chess-&-Chains-Entwurf. Der Release-Body wurde am 30.11.2026 aus GitHub
abgerufen. Gib den vollständigen Quellcommit, die tatsächlich gebauten Dateien
und deren jeweiligen Signierungsstatus an. Die Prüfsummen ermittelt der Generator
aus den Dateien. Installer und Links auf Artefakte erscheinen entsprechend der
bereitgestellten Paketliste. Die Freigabe und Veröffentlichung bleiben getrennt.
