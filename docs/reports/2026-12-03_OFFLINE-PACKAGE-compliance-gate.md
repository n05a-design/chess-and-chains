# W02 / W08 / W12 · Offline package compliance gate

**Stand: 03.12.2026 · Status: PARTIAL; W02 bleibt IN_PROGRESS, W12 BLOCKED.** Dies ist
eine technische Bestandsaufnahme und Vorbereitung für fachkundige
Open-Source-Lizenzberatung, keine anwaltliche Rechtsmeinung oder
Vertriebsfreigabe. Es wurden keine Ressourcen heruntergeladen, veröffentlicht,
verschoben oder überschrieben.

**Nachtrag vom 04.12.2026:** Die lokale Inhaltsprüfung wurde im OneDrive-Hauptcheckout nachgeholt. [Prüfnachweis](2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md)

## Repository, Owner-Entscheidung und E12

- `origin/main` wurde am 03.12.2026 abgerufen und stand bei
  `e6abd38ac357e1c04507cad92d68d5bce22903a5`. Das ist der E12-Merge-Stand
  nach PR #40; der E11-I-Checkpoint ist in `WORK_PACKAGES.md` als COMPLETE
  eingetragen. E12 bleibt IMPLEMENTED, die dort benannten nativen,
  plattform- und visuellen Abnahmen bleiben offen.
- Der aktuelle Session-Branch ist
  `design-by-shaye-offline-package-compliance` auf
  `aa3358ebb460c9506b0b8db6a488ea5b1f558d45`; dieser Commit ist direkter
  Nachfolger von `origin/main`. Der Branchname
  `codex/offline-komplettpaket` verweist ebenfalls auf `aa3358e`, ist aber
  einem anderen Worktree zugeordnet. Dort wurde ausschließlich der
  angeforderte Ressourcenpfad read-only geprüft; Quellcode wurde nicht
  gelesen oder verändert. Ausgangs-SHA für diese Ergänzung:
  `aa3358ebb460c9506b0b8db6a488ea5b1f558d45`.
- Der Commit ändert 30 Dateien (493 Einfügungen, 173 Löschungen). Er verankert
  insbesondere in ADR-001 das kostenlose Offline-Paket mit Stockfish 19 und
  NNUE, in ADR-003 das `lichess-core-20k`-Paket, in ADR-006 getrennte
  Ressourcen-Releases und vollständige Produktinstaller sowie in ADR-005
  den vorgesehenen Assetumfang. Er aktualisiert Lizenzstrategie,
  Lizenzhinweise, Produktverträge, Q-001/Q-022, W02/W08/W12, QA- und
  Packaging-Dokumente, Ressourcenmanifest und Offline-Ressourcenprüfer.
- Die Entscheidung über den Produktumfang ist DECIDED und wird hier nicht
  erneut zur Diskussion gestellt. Sie ersetzt nicht die konkreten
  Lizenz-, Rechte-, Quellcode-, Paket- oder Release-Gates. ADR-001/Q-001 und
  W12 bleiben für die tatsächliche Weitergabe gesperrt.

## Beginn der Prüfung: sechs Build-Eingaben

Das Manifest erwartet zusammen **583.252.455 Byte** über sechs Eingaben.
`build/offline-resources/2026-12-02/` existiert in diesem Session-Worktree
nicht; daher waren weder Dateien noch ein `SHA256SUMS.txt` aus dieser Ablage
für eine aktuelle lokale Prüfung verfügbar. Das Ressourcenverzeichnis ist
unter `build/` ignoriert. Gemäß Auftrag wurden die Dateien nicht erneut
heruntergeladen. `CHESS_AND_CHAINS_BUILD_RESOURCES_DIR` war nicht gesetzt.
Der im Auftrag angegebene OneDrive-Ordner wurde gezielt anhand NFC-
normalisierter Verzeichnisnamen gefunden. Der erwartete Ressourcenordner
existiert im OneDrive-Hauptcheckout und enthält alle sechs Manifestnamen
sowie `SHA256SUMS.txt` (7/7 erwartete Einträge). Nur Verzeichnis- und
Dateimetadaten wurden gelesen; die Datei-Inhalte nicht. Im getrennten
`codex/offline-komplettpaket`-Worktree existiert der Ressourcenordner nicht.
Andere Worktrees wurden nicht geprüft.
Der Bericht vom 02.12.2026 dokumentiert frühere lokale Prüfungen; sie sind
hier als Vorbefund gekennzeichnet, nicht als am 03.12. erneut ausgeführte
Prüfung.

Die sechs OneDrive-Dateien sind reguläre, nicht-symlinkte Dateien. Ihre
Metadaten-Größen stimmen einzeln mit dem Ressourcenmanifest überein; alle
haben zugewiesene lokale Datenblöcke. `SHA256SUMS.txt` existiert und ist
800 Byte groß. Die sichtbaren xattr-Namen waren nur
`com.apple.lastuseddate#PS` und `com.apple.provenance`; ein
OneDrive/File-Provider-Attribut wurde nicht beobachtet. Der Python-Build
dieser Umgebung stellt kein `UF_DATALESS`-Flag bereit. Daher liegt kein
erkannter Cloud-Platzhalterhinweis vor, aber eine vollständige
Hydrierungs-/Inhaltsprüfung ist ohne Lesen der Datei nicht belegt.

**Zugriffsgrenze:** Der Ressourcenordner liegt im Hauptcheckout, dessen
Datei-Inhalte diese Session nicht lesen darf. Daher wurden weder
`SHA256SUMS.txt`-Zeilen noch tatsächliche SHA-256-Werte geöffnet oder
gemessen; der Offline-Verifier wurde nicht gegen diese Dateien ausgeführt.
Das ist eine Worktree-Zugriffsgrenze, kein gemeldeter OS-Berechtigungsfehler.
Für die Prüfung muss genau dieser vorhandene Ordner
`build/offline-resources/2026-12-02/` mit den sechs Dateien und
`SHA256SUMS.txt` in einem für diese Session freigegebenen, lesbaren Pfad
außerhalb des Hauptcheckouts geteilt oder bereitgestellt werden. Danach
`CHESS_AND_CHAINS_BUILD_RESOURCES_DIR` auf diesen Ordner setzen; eine Kopie
pro Worktree ist nicht erforderlich.

Der Ressourcenpfadvertrag ist jetzt im Manifest und Prüfer umgesetzt:
`CHESS_AND_CHAINS_BUILD_RESOURCES_DIR` verweist auf das Verzeichnis genau
dieser Revision mit sechs Artefakten und `SHA256SUMS.txt`; ohne Variable
nutzt der Prüfer den Manifestpfad relativ zum Repository. Ein Positions-
argument überschreibt die Variable. Der Prüfer prüft jede Datei gegen
Manifest und Prüfsummenliste und lädt nichts herunter. Die Resolver- und
Prüfsummenlogik ist mit isolierten temporären Dateien getestet; eine
tatsächliche externe Ressourcenwurzel ist für den Verifier in diesem
Worktree nicht freigegeben.

**Manuelle Bereitstellung:** Teile den vorhandenen Ordner
`build/offline-resources/2026-12-02/` aus dem OneDrive-Hauptcheckout mit
dieser Session an einem lesbaren Pfad außerhalb dieses Checkouts. Er muss die
sechs Manifestdateien und `SHA256SUMS.txt` enthalten. Setze danach
`CHESS_AND_CHAINS_BUILD_RESOURCES_DIR` auf diesen Ordner und führe
`python3 scripts/verify_offline_resources.py` aus. Nicht die Sollprüfsummen
an abweichende Dateien anpassen.

| Erwartete Build-Eingabe | Manifest-Bytes | OneDrive-Metadaten-Bytes | dokumentierte SHA-256 (nicht erneut gemessen) | Plattform / Zuordnung | Inhaltsprüfung |
| --- | ---: | ---: | --- | --- | --- |
| `stockfish-macos-universal.tar.gz` | 82.323.876 | 82.323.876 | `a1f0e3bcc5a6927a11fe6fc8e54a779754645f3c2bae2cf13420fd1957adaa77` | macOS arm64 + x86_64; `sf_19` | NOT TESTED: Inhalte/Hash nicht gelesen |
| `stockfish-windows-x86-64-universal.zip` | 81.431.614 | 81.431.614 | `3c8bf1f9ea66a09350a40df4f632288285ac206d99f33ab5842c408fc30b48a7` | Windows x86_64; `sf_19` | NOT TESTED: Inhalte/Hash/native Lauf nicht geprüft |
| `stockfish-sf_19-source.tar.gz` | 291.397 | 291.397 | `4fc20699a5ecf7883b036ce180020f5e57979623ad719fd2a52839209521581b` | GPL Corresponding Source candidate | NOT TESTED: Archivinhalt/Hash nicht gelesen |
| `nn-1a298aa575a0.nnue` | 98.511.183 | 98.511.183 | `1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2` | SFNNv16; für beide Engine-Ziele | NOT TESTED / LEGAL REVIEW REQUIRED: Bytes/Embed nicht erneut verglichen |
| `lichess_db_puzzle-2026-11-28.csv.zst` | 309.751.173 | 309.751.173 | `7b0d235fa40cfd7fdb7df1fec56a96b3b6ee1496b32ed2eb05be90d0ebf94253` | CC0 Build-/Reproduktionsinput, nicht Installer-Runtime | NOT TESTED: Inhalt/Hash nicht gelesen |
| `lichess-core-20k-2026-11-28-7b0d235fa40c.zip` | 10.943.212 | 10.943.212 | `94c19c73f1244069c074552f96f2a0309ac1c0dfba56acde95ea549f41794475` | CC0 Laufzeitpaket | NOT TESTED: Inhalt/Hash nicht gelesen |

Die beiden Stockfish-Archive wurden gegen Metadaten des offiziellen Release
`sf_19` abgeglichen. Der GitHub-Release-Endpunkt meldete für macOS den
Digest `a1f0…daa77` und 82.323.876 Byte, für Windows
`3c8b…b48a7` und 81.431.614 Byte; beide stimmen mit den Erwartungswerten
im Manifest überein. Das bestätigt Upstream-Metadaten, **nicht** die Bytes
oder Mitglieder der lokal vorhandenen, aber nicht geöffneten Archive. Das
Quellarchiv, NNUE und beide Puzzledateien haben in dieser Prüfung keinen
entsprechenden Upstream-Assetdigest erhalten.

Das Manifest führt die erwarteten `resource_id`, Lizenz-/Herkunftsangaben,
Quellcodezuordnung, relativen Buildpfad, geplanten Installerpfad und
GitHub-Assetnamen. Alle geplanten Asset-URLs sind `null`; es gibt keine
behaupteten Release-URLs. Tag `resources-2026-12-02` ist
`PLANNED_NOT_UPLOADED`. Die separate `SHA256SUMS.txt` der Ablage sowie der
OneDrive-Sync auf ein weiteres Gerät wurden nicht geprüft. Die Werte im
Manifest sind nicht der Beleg, dass eine Datei aktuell vorhanden ist.

## Stockfish 19, Archive und Corresponding Source

Der offizielle GitHub-Tag `sf_19` verweist laut API direkt auf Commit
`edb0d9db6731067ec50ce619ff372b463bc4dd5d`. Die Commit-API bezeichnet ihn
als Stockfish 19. `Copying.txt` (Git-Blob-ID
`f288702d2fa16d3cdf0035b15a9fcbc552cd88e7`, 35.149 Byte) enthält die GNU
GPL Version 3. `AUTHORS` (Git-Blob-ID
`b5ad83d591e343df95cf6b82ee27d8f7640f170a`, 6.922 Byte) ist die zu
erhaltende Autorenliste. Das sind Git-Blob-IDs, keine SHA-256-Angaben für
die lokalen Archivmitglieder. `src/evaluate.h` kennzeichnet Stockfish als
Copyright der Stockfish developers, verweist auf AUTHORS und kennzeichnet
den Code als GPLv3-or-later.

Die Release-README nennt `README.md`, `Copying.txt`, `AUTHORS`, das
vollständige `src` einschließlich Makefile und eine `.nnue`-Datei als
Bestandteile der Distribution. Sie sagt, dass Binärdistributionen das Netz
einbetten. `evaluate.h` pinnt den Defaultnamen
`nn-1a298aa575a0.nnue`; `scripts/net.sh` beschreibt den Abruf und die
Namens-/SHA-Prüfung. Das belegt upstream Herkunft und Dateizuordnung. Die
Archive und der separate Netzdump liegen im OneDrive-Hauptcheckout, wurden
hier aber nicht inhaltlich geöffnet; deshalb sind folgende Aussagen nur
**Vorbericht** und nicht neu verifiziert:

- Der Bericht vom 02.12. meldet identische `Copying.txt`- und
  Autorenhinweise in beiden Archiven, passende Mach-O/Windows-Artefakte,
  sowie bytegleiche NNUE-Inhalte in beiden Engines.
- Der Bericht vom 28.11. meldet für das macOS-Binary SHA-256
  `8eed61129d1493c5d1f2fd9323f0c54c47ac49319911fbde18c6b9c87e8b13c5`
  und für den exportierten Netzdump
  `1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2`.
- In den verfügbaren Berichten steht keine extrahierte Windows-EXE-SHA-256.
  Eine erfolgreiche Prüfung des ZIP-Archivs oder eine native Windows-Ausführung
  wäre kein Ersatz dafür und ist in dieser Session nicht belegt.

Das gepinnte GitHub-Quellarchiv ist der passende **Quellstand-Kandidat** für
beide Binary-Releases. Der Vorbericht nennt darin `src/Makefile`,
`scripts/net.sh` und die Netzzugriff-/Einbettungsskripte. Für eine
rechtlich ausreichende Zuordnung fehlt noch die direkte Prüfung des
Quellarchivs gegen den Commit sowie ein reproduzierbarer Nachweis, welcher
Buildvorgang jedes macOS-/Windows-Binary erzeugt. Zu erfassen sind C++,
Header, Makefiles, relevante Build-/Installationsskripte, exakte
Netzdatei, zusätzliche build-only Komponenten und etwaige Patches.
Es ist kein Stockfish-Patch im App-Repository dokumentiert; das ersetzt
keine Prüfung des tatsächlichen Upstream-Archives und Buildprozesses.

Die offizielle README führt außerdem Leela Chess Zero Trainingsdaten unter
ODbL an. Das ist ein eigener Provenienz-/Rechtepunkt für das konkrete
NNUE-Artefakt. Upstream-Netzname oder Übereinstimmung mit einem Binary
beweisen weder eine eigenständige Netzlizenz noch die rechtliche Einordnung
des Trainingsmaterials. Das NNUE bleibt deshalb `LEGAL REVIEW REQUIRED`.

## `lichess-core-20k`

Die offiziellen Lichess Open Database Angaben beschreiben CSV-Schema,
Ratingfelder, Aufbauzug und CC0. Der IV-B-Bericht vom 28.11. hält für den
damaligen Export den Stand 11.11.2026, 6.193.530 Quellzeilen, Download- und
Rohdatenhash fest. Die aktuelle Datenbankseite war bei dieser Prüfung bereits
auf 02.12.2026 aktualisiert; sie ist nicht die unveränderliche Quelle des
gepinnten 28.11.-Snapshots.

Der vorherige IV-B-Nachweis dokumentiert für `lichess-core-20k` Version
`2026-11-28-7b0d235fa40c`:

- exakt 20.000 eindeutige Rätsel, Ratings 1000–3330 und sieben Ratingbänder;
  Quoten 2.500 / 4.000 / 4.500 / 3.800 / 2.700 / 1.800 / 700;
- Filter Popularität ≥ 60, Ratingabweichung ≤ 125, mindestens 10 Versuche;
  SHA-256-Auswahl anhand Seed `20261128`, Nachrücken innerhalb desselben Bands
  und Duplikatprüfung auf spielbarer Stellung plus Lösung;
- vollständige Zugprüfung des erstellten Pakets und eines Ersatzkandidaten;
  die 20.001 untersuchten Kandidaten enthielten nach Bericht keine illegale
  Zugfolge;
- JSONL-Hash `2ebc99d811d159e42a39ae33acb280c2e6a410826d9c67f24386924343b338a6`,
  IV-B-Manifest-Hash `b7fb664de2a74492b202657d48f17d24cf05d436c709f35b03d4a87217573147`,
  Importbericht-Hash `f4b351620cbd2673ccb21d5b031166b0dd298dd3d31e622dbe6933c2d84cec60`
  und installierter Index-Hash
  `eacede1d861a23ab06035fbcc58c7ad60e7ce34b485329d93dc38a395379d0e2`;
- Buildskript `scripts/build_lichess_core_pack.py`; die Paketdatei soll
  Manifest, JSONL, Importbericht und CC0-Lizenztext enthalten.

Diese Angaben sind durch IV-B- und den 02.12.-Bericht dokumentierte
Vorbefunde. Das aktuelle Archiv, seine Mitgliedsliste, SHA256SUMS-Liste und
alle Zugfolgen wurden am 03.12. nicht erneut geprüft. Die Ressourcenprüfung
ist daher nicht als aktuelle `VERIFIED`-Abnahme zu lesen. Der Rohsnapshot ist
ein Reproduktionsinput; im Installer soll nur das fertige, validierte
20k-Paket liegen. Keine Neuerzeugung wurde vorgenommen.

## Lizenzinventar, Notices und Paketstruktur

Ein vorläufiger SPDX-2.3-Entwurf liegt in
[`packaging/offline-sbom.spdx.json`](../../packaging/offline-sbom.spdx.json).
Er hält bekannte Komponenten, dokumentierte Hashes, geplante Pfade und
Unbekanntes als `NOASSERTION` fest. Es ist ausdrücklich **kein**
Release-SBOM: Runtime-Paket, native Abhängigkeiten, Installer-Dateiliste,
Hashwerte und endgültige Notices können erst nach echten Builds abgeschlossen
werden. Die SPDX-Datei wurde syntaktisch als JSON, aber nicht mit einem
SPDX-Schema-/Lizenzvalidator geprüft. `pyproject.toml` deklariert keine
Python-Runtime-Abhängigkeiten; die native Packaging-Lieferkette ist damit
nicht inventarisiert.

Die gezielte Suche nach dem MPL-Exhibit-B-Hinweis in `src/` fand diesen nur
im Text der mitgelieferten MPL-Lizenzdateien, nicht in den gesuchten
Quellheadern. Das ist kein vollständiger urheberrechtlicher oder
dateiübergreifender Lizenznachweis; Counsel soll die tatsächliche
Covered-Software-Dateiliste, Erstbeiträge und Notices je Framework/App
prüfen.

| Komponente | Nachweis / Status | Noch erforderlich |
| --- | --- | --- |
| Chess & Chains / eigener Chess Core | MPL-2.0 in Projektmetadaten und Quellen; kein `python-chess` als Runtime-Dependency. PARTIAL für das Produktpaket | Datei-genaue Quell-/Binary-Zuordnung und Erhalt der Notices im echten Installer |
| Glide Shell 0.12.0 / Bento 0.5.1 | Pins, Quellanker, Teilmanifeste und MPL-Lizenzen im Repository. PARTIAL | Im Installer enthaltene Dateien und Lizenzhinweise nochmals gegen tatsächlich gebautes Artefakt inventarisieren |
| Stockfish Binaries | GPLv3-or-later laut gepinntem Upstream-README/Source-Header; zwei offizielle Archive. PARTIAL | Lokale Archive/Mitglieder, Binärhashes, `AUTHORS`, `Copying.txt`, Architektur/Version und konkrete source-to-binary Zuordnung |
| Stockfish source | Gepinnter Commit, GitHub-Quellarchiv-URL, vorheriger Hash und Build-Inputs dokumentiert. PARTIAL | Archiv direkt prüfen, vollständige Build-/Installationsquellen und Plattform-Buildkette nachweisen |
| NNUE und Trainingsdaten | Netzname, Fetch-Skript und Hash im Vorbericht. LEGAL REVIEW REQUIRED | Exakte Netzdatei, Herkunft, gesonderter Lizenzstatus, LCZero/ODbL-Bezug und erforderlicher Source-/Datenumfang |
| Python | Mindestversion >=3.11; offizieller Python-Lizenztext nennt PSF License Version 2. NOT TESTED als Installerbestandteil | Exakte Distribution/Version/Architektur und deren vollständige Notices im macOS- und Windows-Paket |
| Tcl/Tk | Offizielle Tcl/Tk-Seite nennt Lizenzbedingungen und `license.terms`. NOT TESTED als Installerbestandteil | Exakte Builds, native Bibliotheken/Dateien und mitgelieferte Lizenztexte je Plattform |
| Puzzle-Daten | Offizielle Lichess CC0-Quelle und IV-B-Pipeline dokumentiert. PARTIAL | Aktuelle Eingaben, Paketmitglieder und Zugprüfung erneut lokal ausführen; Pack in echte Installer aufnehmen |
| Schachfiguren | Eigentümer- und MPL-2.0-Freigabe in ADR-005/Assetregister. PARTIAL | Finale Installerdateien, SHA-256 und Notice-Mapping belegen |
| Logo/Marke | Owner-Master und Projekt-/Produktnutzungsumfang dokumentiert. PARTIAL | Produkt-/Installerumfang und Markenabgrenzung prüfen; keine Drittmarkennutzungsrechte ableiten |
| Brett | `ASSET-TBD-BOARD` im Register `NOT_PROVIDED` / `NOT_DECIDED`; BLOCKED | Originalquelle, Rechte/Provenienz und Owner-Auswahl vor vollständigem Assetpaket |
| Manufacturing Consent / Wortmarke | Fontquelle OFL-1.1; Font-Binary laut Register nicht Runtime. Der abgeleitete Wortmarken-Export ist `PENDING_ADR_005`. PARTIAL | Rechtliche Behandlung des abgeleiteten SVG/PNG und ggf. Notice |
| Weitere Python/native Komponenten | Keine Runtime-Abhängigkeiten im `pyproject.toml`, aber keine Installer-BOM. NOT TESTED | Bundler, Runtime, Tcl/Tk, tatsächlich gebündelte Module und native Bibliotheken identifizieren und prüfen |

Vorgeschlagene Offline-Zielpfade sind in
`packaging/offline-resources.json` unter `package_layout` erfasst: macOS
Universal nutzt App-Bundle-Ressourcen, Windows x86_64 nutzt relative
`runtime/`, `engine/`, `data/`, `assets/` und `licenses/` Ordner. Stockfish-
Quellarchiv/Lizenztexte werden unter `licenses/` vorgesehen; Engine und Netz
unter `engine/stockfish/`; `lichess-core-20k` unter `puzzles/`.
Python und Tcl/Tk bleiben in eigenen Runtime-Verzeichnissen. Das sind
PROPOSED-Pfade, keine gepackten oder gestarteten Installer.

Die Laufzeitpfade für Benutzerdaten verwenden `runtime_paths.py` mit
macOS Application Support bzw. Windows LOCALAPPDATA außerhalb des
Installationsverzeichnisses. Diese Hilfsfunktion ist IMPLEMENTED; die
Trennung im unveränderlichen Installationspaket und die persistente Nutzung
aus einem sauberen Installer wurden NOT TESTED.

## Distribution und Compliance-Gate

Es gilt die vom Owner festgelegte Trennung:

- **A – Quellcode-Repository:** vollständiger Quellcode, Buildskripte,
  freigegebene editierbare Assetmaster, Lizenztexte, Notices, Resource-
  Manifest und Prüfsummen; keine großen Binärinputs im normalen Git.
- **B – Build-Ressourcen:** pro unveränderlicher Revision separate,
  versionierte GitHub Release Assets mit korrespondierendem Source und
  gepinntem Datensatz; Git LFS wird nicht eingeführt. Der vorgesehene Tag
  ist noch nicht veröffentlicht.
- **C – Stockfish-/NNUE-Binaries und Sourcearchive:** enthalten
  lizenzpflichtige Drittkomponenten; zurückgehalten bis Artefaktzuordnung,
  Integrität und Lizenzprüfung abgeschlossen sind.
- **D – Lichess-Puzzlepaket:** früherer CC0- und Zugvalidierungsnachweis
  bleibt als Vorbefund erhalten; das konkrete Archiv wird bis zur erneuten
  Ressourcenprüfung nicht veröffentlicht.
- **E – fertige Produktinstaller:** vollständige Offline-Pakete je
  freigegebener Plattform; bleiben bis zu Paket-, Lizenz- und separater
  Owner-Releasefreigabe zurückgehalten.

**Integrationsvorschlag:** A und B sind technisch unabhängig vom Vorhandensein
der großen Ressourcen und können in getrennten Quellcode-/Dokumentations-
änderungen weiterbearbeitet werden. Die neuen Resource-Resolver- und
Checksum-Tests betreffen nur den Build-Prüfer; Anwendungscode blieb
unverändert. C, D und E bleiben bis zu den jeweils erforderlichen Gates
zurückgehalten. Diese Empfehlung ist keine Freigabe zum Push, PR oder Upload.

GitHub Assetmetadaten am 03.12. bestätigen die beiden erwarteten
Stockfish-Release-Digests und Größen. Die Ressourcendateien wurden nicht
hochgeladen. Die zuvor dokumentierte OneDrive-Kopie und SHA256SUMS.txt
wurden in diesem Worktree nicht gefunden; Vollständigkeit und geräteweiter
Sync sind daher für diese Abnahme BLOCKED, nicht widerlegt. Außer dem
angeforderten Ressourcenpfad im `codex/offline-komplettpaket`-Worktree
wurden keine weiteren Worktrees geöffnet.

## Kompakte Vorlage für fachkundige Open-Source-Lizenzberatung

### Technische Tatsachen (keine rechtlichen Bewertungen)

- Owner-Entscheidung: kostenloses Offline-Komplettpaket, dokumentiert auf
  `aa3358e`; der Commit folgt direkt auf `origin/main` `e6abd38`.
- Offizieller Stockfish-Tag `sf_19` verweist auf
  `edb0d9db6731067ec50ce619ff372b463bc4dd5d`. Die erwarteten macOS- und
  Windows-Archivhashes stimmen mit den Upstream-Release-Metadaten überein;
  lokale Archivbytes konnten in diesem Worktree nicht geprüft werden.
- Die sechs gepinnten Builddateien und `SHA256SUMS.txt` fehlen am
  Manifestpfad in diesem Worktree; die konfigurierte Ressourcenwurzel war
  nicht gesetzt. Frühere Berichte dokumentieren technische Prüfungen von
  Engine und Paket, die hier nicht erneut durchgeführt wurden.
- Anwendungscode wurde nicht geändert. Native Windows-Ausführung, finale
  Installer und externe Lizenzfreigabe bleiben unbelegt.

1. Ist die konkrete gemeinsame Distribution von Chess & Chains und Stockfish
   als getrennte Programme/Mere Aggregation oder als kombiniertes Werk
   einzuordnen, wenn App, gezielter UCI-Prozess, Ressourcen und Installer
   zusammen ausgeliefert werden? Welche konkreten Architektur- und
   Interaktionsmerkmale sind dafür entscheidend?
2. Sind MPL-2.0 und GPLv3 für alle tatsächlich betroffenen Dateien und die
   geplante Distribution kompatibel? Welche Anforderungen entstehen aus
   MPL §3.3, Secondary-License-Ausschlüssen, Dateiheadern und Beitragsrechten?
3. Sind die konkret zugeordneten Quellarchive, C++-Quellen/Header,
   Makefiles, Buildskripte, Buildabhängigkeiten und etwaige Änderungen
   vollständiger Corresponding Source für jedes vorgesehene macOS- und
   Windows-Binary? Welche Reproduzierbarkeits- und Zuordnungsbelege fehlen?
4. Welche Lizenz- und Weitergaberechte gelten für das konkrete
   `nn-1a298aa575a0.nnue`-Netz, einschließlich Stockfishs ODbL-Verweis auf
   Leela-Chess-Zero-Trainingsdaten? Welche getrennten Source-/Noticepflichten
   treffen Netzdatei und Engine?
5. Welche konkreten GPLv3-Pflichten gelten in den geplanten macOS- und
   Windows-Installern, einschließlich §§4–6, §5(d)-Hinweisen und möglicher
   §6-Installationsinformation für ein User Product? Können Ressourcen-
   Release-Assets genügen, oder muss Quelle/Information zusätzlich lokal im
   Installer enthalten sein?
6. Welche exakten Lizenztexte, Copyright-/Autorenhinweise und
   Corresponding-Source-Angebote müssen je Installer und Ressourcen-Release
   beigefügt bzw. dauerhaft öffentlich erreichbar sein? Wie sind
   `lichess-core-20k`/CC0, tatsächliche Laufzeitkomponenten und die
   ausgewählten Originalassets getrennt zu kennzeichnen?

## Prüfung, Status und nächste Aktionen

Die historische Baseline beträgt **628 bestandene Tests** laut Bericht vom
02.12.2026. Die Vollsuite wurde für diese Resource-Resolver-Änderung nicht
erneut ausgeführt, da Anwendungscode unverändert blieb. Der gezielte neue
Prüfer-Test lief separat; die Baseline ist kein Beleg für Windows-Engine-
Ausführung, Installertests oder Rechtsfreigabe.

Prüfumgebung: macOS 27.2.1, Python 3.14.5. Ein temporäres, isoliertes
`CHESS_AND_CHAINS_DATA_DIR` wurde während der Prüfungen gesetzt. Exitcodes
und Ergebnisse:

| Exakter Befehl | Ergebnis | Exit |
| --- | --- | ---: |
| `cd src && python3 -m glide_shell.selftest` | Glide Shell 0.12.0, 16/16 | 0 |
| `cd src && python3 -O -m glide_shell.selftest` | Glide Shell 0.12.0, 16/16 | 0 |
| `cd src && python3 -B -m glide_bento.selftest` | Bento, 16/16 | 0 |
| `python3 -B scripts/verify_glide_integration.py` | Beide Manifeste, Katalog, Skills und 103 Hostmodule | 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | 628 Tests in 186.307 s | 0 |
| `python3 scripts/verify_starter.py` | Foundation-/Statusprüfung PASS | 0 |
| `python3 scripts/verify_document_links.py` | Relative Markdown-Ziele PASS | 0 |
| `python3 scripts/check_policy.py` | Policy PASS | 0 |
| `python3 -m compileall -q src app scripts tests` | Kompilierung | 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --version` | Chess & Chains V.0.4.0 | 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --headless-check` | Erwarteter Prototyp-Headlesscheck | 0 |
| `python3 -m json.tool packaging/offline-resources.json` | JSON-Syntax | 0 |
| `python3 -m json.tool packaging/offline-sbom.spdx.json` | SPDX-Dokument-JSON-Syntax | 0 |
| `python3 -c 'import json,re; d=json.load(open("packaging/offline-sbom.spdx.json")); p=d["packages"]; ids={x["SPDXID"] for x in p}|{"SPDXRef-DOCUMENT"}; assert d["spdxVersion"]=="SPDX-2.3" and len(ids)==len(p)+1; assert all(k in x for x in p for k in ("SPDXID","name","versionInfo","downloadLocation","licenseConcluded","licenseDeclared","copyrightText")); assert all(r["spdxElementId"] in ids and r["relatedSpdxElement"] in ids for r in d["relationships"]); assert all(c["algorithm"]=="SHA256" and re.fullmatch(r"[0-9a-f]{64}",c["checksumValue"]) for x in p for c in x.get("checksums",[])); print("SPDX 2.3 draft package IDs, relationships, and SHA-256 fields structurally consistent")'` | SPDX-Draft-Struktur und interne Referenzen (kein offizieller Schema-/Lizenzvalidator) | 0 |
| `python3 -m unittest discover -s tests -p 'test_offline_resource_verifier.py' -v` | 10 Resolver-/Prüfsummentests | 0 |
| `python3 scripts/verify_offline_resources.py` | Mit nicht gesetzter Variable Manifest-default im Session-Worktree gewählt; dort fehlt der Ressourcenordner, daher hilfreicher Hinweis auf Umgebungsvariable/CLI | 1 (erwartet; nicht gegen OneDrive-Hauptcheckout ausgeführt) |
| Read-only Python-Metadatenabfrage: NFC-normalisierter `CloudStorage`-Eintrag, `os.scandir`, `lstat`/`stat`, `xattr` | OneDrive-Ordner gefunden; 7/7 Einträge, 6/6 Dateigrößen passend, reguläre Dateien mit zugewiesenen Datenblöcken; keine Dateiinhalte gelesen | 0 |
| `python3 scripts/verify_document_links.py` | Relative Markdown-Ziele PASS nach Änderung | 0 |
| `python3 scripts/check_policy.py` | Policy PASS nach Änderung | 0 |
| `python3 -c 'import json,pathlib; p=json.loads(pathlib.Path("packaging/offline-resources.json").read_text()); rows=p["resource_inventory"]; assert len(rows)==6; assert len(p["assets"])==6; assert {r["asset_key"] for r in rows}==set(p["assets"]); assert all(r["expected_filename"]==r["asset_key"] and r["planned_github_release_asset"]["url"] is None and r["relative_build_path"].startswith(p["relative_build_root"]+"/") for r in rows); assert all(p["assets"][r["asset_key"]]["bytes"]>0 and len(p["assets"][r["asset_key"]]["sha256"])==64 for r in rows); print("6 resources: unique manifest links, relative build paths, planned-only release URLs, sizes and SHA-256 formats verified")'` | Sechs Ressourcenverweise, relative Pfade, geplante Asset-URLs, Größen und Hashformate | 0 |
| `git diff --check` | Whitespaceprüfung | 0 |
| `git ls-remote origin refs/heads/main` | `e6abd38ac357e1c04507cad92d68d5bce22903a5` | 0 |
| `gh release view sf_19 -R official-stockfish/Stockfish --json tagName,publishedAt,assets` | Beide erwarteten Upstream-Binary-Digests und Größen bestätigt | 0 |
| `gh api repos/official-stockfish/Stockfish/git/ref/tags/sf_19` | Tag zeigt direkt auf `edb0d9db6731067ec50ce619ff372b463bc4dd5d` | 0 |
| `gh api repos/official-stockfish/Stockfish/commits/edb0d9db6731067ec50ce619ff372b463bc4dd5d --jq '{sha: .sha, message: .commit.message, tree: .commit.tree.sha}'` | Commit-Metadaten und Stockfish-19-Meldung | 0 |
| `gh api repos/official-stockfish/Stockfish/contents/Copying.txt?ref=edb0d9db6731067ec50ce619ff372b463bc4dd5d --jq '{path: .path, sha: .sha, size: .size}'` | GPLv3-Textdatei am gepinnten Commit | 0 |
| `gh api repos/official-stockfish/Stockfish/contents/AUTHORS?ref=edb0d9db6731067ec50ce619ff372b463bc4dd5d --jq '{path: .path, sha: .sha, size: .size}'` | Autorenliste am gepinnten Commit | 0 |

Die Inhalte/Hashes der sechs OneDrive-Ressourcen, `SHA256SUMS.txt`, deren
Archiveinträge, Zstandard-Test, Puzzle-Zugvalidierung, macOS-UCI-Smoke,
NNUE-Vergleich, Windows-Engine-Lauf und Installer-Offlinestart wurden in
diesem Lauf **nicht** getestet. Die Ressourcen sind als Dateien vorhanden,
aber nur im geschützten Hauptcheckout; der Installer fehlt. Frühere lokale
Nachweise bleiben ausdrücklich als Vorberichte referenziert.

| Gate | Status | Nachweis / nächster konkreter Schritt |
| --- | --- | --- |
| Owner-Produktumfang und Commit-Abgleich | VERIFIED | ADRs im `aa3358e`-Commit; Commit ist direkter Nachfolger des frisch geholten `origin/main` |
| Offizielle Stockfish-Tag-/Commitzuordnung | VERIFIED | GitHub API: `sf_19` verweist auf `edb0d9…`; offizielle README, `evaluate.h`, `Copying.txt` und `AUTHORS` am Commit gelesen |
| Offizielle Hash-/Größenmetadaten der beiden Binary-Archive | VERIFIED | `gh release view sf_19 -R official-stockfish/Stockfish --json tagName,publishedAt,assets`; lokale Bytes nicht revalidiert |
| Tatsächliche sechs Ressourcen und SHA256SUMS | BLOCKED | OneDrive-Ordner und alle sieben Einträge gefunden; Metadaten-Größen passen, Inhalte/Hashliste wegen Hauptcheckout-Zugriffsgrenze nicht gelesen. Ressourcenordner in einem freigegebenen Pfad außerhalb des Hauptcheckouts bereitstellen |
| Ressourcenpfadvertrag / Prüfsummenliste | VERIFIED | Manifestpfad, Umgebungsvariable, Positionsargument und genaue SHA256SUMS/Manifest-Kreuzprüfung; fokussierte Unit-Tests PASS. OneDrive-Ressourcenpfad ist vorhanden, aber für Datei-Inhalte nicht freigegeben |
| Archivmitglieder / Windows-Binary- und NNUE-Vergleich | NOT TESTED | Lesbaren Ressourcenordner bereitstellen; `tar`/`unzip` prüfen, Memberlisten, Binary-Hashes, Lizenzdateien, Architekturen und NNUE-Zuordnung protokollieren |
| Vollständiger Corresponding Source / Rebuild | PARTIAL | Source-Commit gepinnt; konkretes Archiv, Buildumgebung und source-to-binary Reproduktion je Plattform prüfen |
| NNUE-Rechte und Trainingsdatenprovenienz | LEGAL REVIEW REQUIRED | Fachkundige Prüfung der separaten Datei, Lc0/ODbL-Verbindung und GPL-Quellzuordnung |
| Lichess-Paket und vollständige Zugvalidierung | PARTIAL | Frühere IV-B-Abnahme dokumentiert; Originaleingaben und ZIP sind im OneDrive-Verzeichnis vorhanden, ihre Inhalte konnten nicht erneut geprüft werden |
| SPDX / Third-Party Notices | PARTIAL | SPDX-2.3-Draft: JSON-Syntax und interne IDs/Beziehungen/Hashfelder strukturell geprüft; kein offizieller Schema-/Lizenzvalidator. Finale Installer-BOM und Daten zu Runtime/native Abhängigkeiten fehlen |
| Python/Tcl/Tk-Runtime im Installer | NOT TESTED | Runtime-Auswahl und echte macOS-/Windows-Pakete fehlen |
| Originalbretter und ausgewählte Runtimeassets | BLOCKED | Finale Brettquelle fehlt laut Assetregister; Wortmarkenexport und finale Assetlisten klären |
| MPL §3.3, GPL-Aggregat/kombiniertes Werk und Pflichten | LEGAL REVIEW REQUIRED | Fragen oben an spezialisierte Rechtsberatung geben; keine KI-/Automatikprüfung ist Freigabe |
| macOS Engine-Lauf | PARTIAL | Frühere native macOS-arm64 IV-A-Prüfung; erneute Ausführung in diesem Task mangels Zugriff auf Archivinhalte nicht möglich |
| Native Windows Engine-Lauf | NOT TESTED | Windows-Archivmetadaten sind kein nativer Windows-Lauf |
| Vollständiger Offline-Installer/Erststart | NOT TESTED | Installer, sauberes Offline-Zielsystem, Signaturen, Upgrade und Deinstallation fehlen |
| Öffentliche Ressourcen/Produktveröffentlichung | BLOCKED | Kein Upload, Release oder Push in diesem Auftrag; erst Lizenz-, Ressourcen- und Owner-Gates schließen |

Nächste Schritte in Reihenfolge: (1) die sechs vorhandenen Ressourcen und
SHA256SUMS in einem autorisiert zugänglichen Arbeitsbereich bereitstellen und
ohne Änderung erneut prüfen; (2) konkrete Mitgliederlisten, Binär-/NNUE-
Hashes, Sourcebestand und Buildzuordnung aufnehmen, einschließlich nativer
Windows-Ausführung durch eine Windows-Umgebung; (3) die genannten Fragen samt
diesem Bericht, gepinntem Source, Assetregister und Lizenzdateien an
fachkundige Rechtsberatung geben; (4) fehlende Board-/Wordmark- und
Runtime-Auswahlen entscheiden; (5) erst danach Paketbuild, vollständige
Notices/SBOM, Offline-Erststart und gesonderte Owner-Releasefreigabe.

### Zusammenfassung für die externe Rechtsprüfung

Der Inhaber hat das kostenlose Komplettpaket mit App, Stockfish 19 als
separatem lokalem UCI-Prozess, NNUE, 20.000 kuratierten Lichess-CC0-Rätseln
und vollständiger Offline-Runtime entschieden. Stockfish `sf_19` wurde
technisch auf Commit `edb0d9db6731067ec50ce619ff372b463bc4dd5d` gepinnt;
offizielle Upstream-Digests bestätigen die erwarteten macOS-Universal- und
Windows-x86_64-Archive. Alle sechs Ressourcen sind im OneDrive-Hauptcheckout
als reguläre Dateien mit passenden Größenmetadaten vorhanden; die Session
konnte deren Inhalte nicht lesen und daher keine tatsächlichen Hashes
bestätigen. Windows Engine und Installer wurden nicht nativ getestet.
Der App-/Chess-Core und Glide Shell/Bento stehen unter MPL-2.0, Stockfish
unter GPLv3-or-later; die
Netzdatei hat einen getrennt zu prüfenden Lizenz-/Trainingsdatenbezug
(Upstream verweist auf ODbL-lizenzierte LCZero-Daten). Das
`lichess-core-20k`-Paket ist anhand früherer IV-B-Berichte vollständig
validiert, in dieser Session aber nicht erneut vorhanden. Bitte die
konkrete Gesamtwerk-/Aggregat-Einordnung, MPL §3.3, GPLv3 §§4–6,
Corresponding Source und Installationsinformationen, §5(d)-UI-Hinweise,
Netzrechte, Daten-/Assetrechte und per Installer erforderlichen Notices
anhand der konkreten Archive und Builds beantworten. Es wird keine
Rechtsfreigabe vorweggenommen.
