# Packaging

[ADR-006](../docs/decisions/ADR-006_DISTRIBUTION.md) verlangt einen
vollständigen Offline-Installer je freigegebener Zielplattform. Die
[Release-Strategie](../docs/release/RELEASE_STRATEGY.md) beschreibt die
Artefaktabnahme. Das vorhandene Wheel und der macOS-Entwicklungsbundle
sind Entwicklungsartefakte.

## Gepinnte Offline-Build-Eingaben

Das [Ressourcenmanifest](offline-resources.json) benennt die Revision,
die vorgesehenen Release-Asset-Namen, Ursprung, Byte-Länge und SHA-256.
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

Die lokal vorhandenen Dateien in einem Ordner bereitstellen. Im
OneDrive-Projektbestand liegt Revision `2026-12-02` unter
`build/offline-resources/2026-12-02/`, zusammen mit dem archivierten
Git-Quellstand und einer SHA-256-Liste für die Ablage. Das Quellarchiv
enthält die im Commit erfassten editierbaren Originale, Build-Skripte
und Rechtehinweise. Prüfung aus dem zugehörigen Quellstand mit Python ab 3.11

```bash
python3 scripts/verify_offline_resources.py build/offline-resources/2026-12-02
```

Der Prüfer arbeitet ohne Netzwerk und vergleicht Dateigrößen, SHA-256,
Version und Anzahl. Für jedes Rätsel validiert er den Aufbauzug und alle
Lösungszüge. Die Prüfung umfasst die Build-Eingaben. In der späteren
Paketierung müssen sie in plattformlokale Laufzeitpfade überführt
werden. Die App muss Engine und Rätselkatalog ab dem ersten normalen
Start ohne Konfiguration finden. Korrespondierender Quellbestand,
Lizenztexte und Notices werden dem jeweiligen Artefakt zugeordnet.
Die Aufbereitung des Rätselpacks ist im
[IV-B-Bericht](../docs/reports/2026-11-28_W08-IV-B-lichess-produktdaten.md)
beschrieben.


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
