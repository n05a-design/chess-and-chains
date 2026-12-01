# E07-B · Glide-Integration und lokale Abnahme

**Stand 01.12.2026 · Chess & Chains V.0.4.0 · Lokaler Integrationsstand.**
Der Arbeitsstand umfasst die produktive Bento-Startseite, Workspaces, die
gemeinsame Softwareübersicht und die geprüfte Framework-Übernahme.
Die vollständige E07-B-Produktabnahme steht aus.

## Ausgangsstand und Preservation

| Gegenstand | Beobachtet |
| --- | --- |
| GitHub main | 415c0d6487d6e29fcc3a9a44eaf0b7b4d5c2dfcd, mit git ls-remote bestätigt |
| Ausgangspunkt E07-B | 710c605ffa59a07019cd32b8f0d539ac59451067, 33 Commits über main und 0 dahinter |
| Branch | feat/chess-and-chains-glide-ecosystem-integration, neuer Codex-Worktree außerhalb von OneDrive |
| OneDrive | integration/masterprogramm-v mit Änderungen in CONTRIBUTING.md, scripts/ci_tests.py und scripts/verify_local_resources_integration.py |
| Antigravity | antigravity/master-resource-ai-integration auf 710c605, sauber |
| Weitere lokale Stände | Codex-W05 und frühe Marmor-Vorbereitung mit lokalen Änderungen, späterer Marmor-Arbeitsbaum sauber, Claude-Branding-Arbeitsbaum mit lokalen Löschungen und Änderungen. Ältere macOS-Pfade sind lokal als Git-Metadaten sichtbar. |
| Sicherungen | OneDrive-Sicherung auf 9209e3d mit lokalen Logo-Dateien, IV-A-Arbeitsstand und lokales Ressourcenverzeichnis vorhanden |

Die 33 bereits in diesem Masterzweig festgeschriebenen Commits sind der
Ausgangspunkt. Damit fließen vorhandene Schach-, Trainings-, Ressourcen- und
Analysefunktionen ohne Branch-Merge in den E07-B-Arbeitsbaum ein. Die
CI-Testzuordnung entspricht der im OneDrive-Arbeitsbaum bereits sichtbaren
Reparatur. Die fremden Checkouts wurden zur Bestandsaufnahme gelesen.

Der saubere Basisexport, die isolierte Sicherung und die Prüfprotokolle liegen
unter dem lokalen Nachweisverzeichnis ChessAndChains-E07B-20261130 in LocalAppData.
Git meldete beim automatischen Aufräumen eines alten Worktree-Verzeichnisses
eine Zugriffsverweigerung. Der Commit und der anschließende Readback waren möglich.

## Versionen und Provenienz

| Vertrag | Ausgang | E07-B |
| --- | --- | --- |
| Chess-&-Chains-App | 0.3.0 | 0.4.0, Entwicklungsstand |
| SQLite | 15 | 15 |
| Einstellungen | 1 | 1 |
| FEN, PGN, Studien | Fachverträge des Masterprogramms | Keine Formatmigration |
| GameSession, Rätselpack, Rätselkatalog, persönliche Übung, Trainingscheckpoint, Backup, Restore-Marker | Jeweils Schema 1 | Jeweils Schema 1 |
| Shell | 0.6.2 | 0.12.0, kompatibel seit 0.6.2 |
| Bento | – | 0.5.0, benötigt Shell 0.12.0 |
| Glide-Systemregister | historisches W03 | V1.103 |
| Softwarekatalog | – | 2026.11.29 |
| Framework-Pin | früherer Glide-Tag v1.0.2 | 75ec9e4f27811ea072702c1a6ab42e32e9a7034efb8abd27092593723a1f4c27 |
| Design und Entwicklungsprozess | W03 | Bindender GitHub-Stand 9ec8f323709de1fe16f89d05de62b21a32e4115a |
| Release-Vertrag | Vorbereitungsdokumentation | SHAYE aus veröffentlichtem Glide-v1.2.1-Body, am 30.11.2026 über GitHub API gelesen |
| Skills und Governance | Schach- und Shell-Skills | Vier hostbezogene Glide-Skills plus drei Fachskills in beiden Ablagen. Integrationsmanifest Schema 1. |

Aktuelle Paketkennung, Dateihashes, produktive Einstiegspunkte und Ausnahmen
stehen im [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json).
Schnittstellen und Ablösung sind in der [Übernahmematrix](../architecture/GLIDE_ADOPTION_MATRIX.md) erfasst.

## Checkpoint und Rückkehr

Umgebung Windows, CPython 3.14.7 x64, Tk 9.0.4. Künstliche Profile, von den
bestehenden Chess-&-Chains-Daten getrennt.

- Der kanonische Checkpoint-Test meldete Exitcode 0. Alle 69 Dateien stimmten
  mit Pfad, Länge und SHA-256 im Checkpoint überein. 67 Nutzdateien wurden
  zusätzlich gegen die Git-Blobs von Glide-Commit
  93bd1124a8d5e275edbe3d09365154b9ce327049 geprüft. Die zwei generierten
  Teilmanifeste wurden gegen den Checkpoint geprüft.
- Vor der Übernahme wurden 99 produktive Host-Module rekursiv gegen die
  öffentliche Shell-API geprüft. Beim Abstieg wurden Symlinks und Windows-
  Reparse Points abgewiesen. Das alte Shell-Teilmanifest und dessen Nutzdateien
  stimmten bytegleich. Bento war beim Ausgangsstand nicht vorhanden.
- Eine isolierte Fehlereinbringung nach erfolgreicher Shell-Übernahme
  unterbrach das Schreiben des Bento-Manifests. Die kanonische Rückkehr
  verweigerte die Änderung des unvollständigen Bento-Baums. Nach dessen
  Erhalt außerhalb des Ziels stellte die Rückkehr alte Shell und Manifest
  bytegenau wieder her. Headless-CLI und Tk-Host der Baseline starteten.
- Eine reguläre Erstübernahme mit anschließender Standard-Rückkehr entfernte
  die unveränderte Bento-Kopie und stellte exakt denselben alten Shell-Baum
  wieder her. Der alte Tk-Host startete und schloss erneut. Beide Pakete
  wurden anschließend mit der unveränderten Checkpoint-CLI in den E07-B-
  Arbeitsbaum übernommen. Readback und Vergleich mit dem Git-Index waren grün.
- Die produktive Übernahme erfolgte aus dem freigegebenen Checkpoint. Es
  gab keinen manuellen Patch innerhalb der verwalteten Pakete.

## Markenabweichung zur kanonischen Pflege

Der Katalog führt für Logo 03 den Quell-Master mit SHA-256
228a289fade583e92206aa9b69cd9f7b329640809f593a250373192fbb637618.
Der lokale Inhaber-Master unter design/01_Logo/svg/Logo_Chess-&-Chains-03.svg
hat SHA-256 81026097772f53ab0dfcb7c41d1dcc0a755948e18c252fe00dea8788c721baf4.
Die freigegebene, sanitierte Katalog-SVG hat SHA-256
e8ed1d28ec9cac923a3d6819d81b6ffd1bc0cfdaebf5ce76d45a8a0ecf49bc89.
Die beiden SVG-Dateien haben dieselbe viewBox, aber 216 beziehungsweise 217 XML-Elemente. Eine geometrische Gleichheit wurde damit nicht festgestellt.
Der gemeinsame PNG-Fallback hat SHA-256
468460fbe8fc68da22cfc79e4b86c1bd98862184b678855d248dbf0c4aef2ded.
Der Snapshot-Katalog führt außerdem die am 29.11.2026 erfasste Chess-App-Version 0.3.0. Der lokale Entwicklungsstand meldet 0.4.0. Die jeweiligen Angaben gelten für ihren dokumentierten Stand.
Glide soll Herkunft und Geometrie im nächsten gemeinsamen Checkpoint abgleichen.

## Qualitätsnachweise

- Shell-Selbsttest normal und mit -O sowie Bento-Selbsttest liefen lokal mit jeweils
  16/16 und Exitcode 0. Die Konformitätsprüfung einschließlich rekursivem
  Host-Inventar meldete Exitcode 0.
- Die isolierte Windows-GUI-Probe prüfte den normalen Startpfad mit Bento,
  ein, zwei und drei Spalten, den Erhalt der aktiven Partie nach Rückkehr
  und drei Katalogprodukte mit Originalgrafik und korrekter Eigenmarkierung
  in DE und EN. Ein gezielter Test lief mit Exitcode 0.
- Der erste Vollversuch am Ausgangscommit 710c605 zählte 603 Unittest-Einträge.
  Er hatte einen Fehler bei den Unicode-Dateinamen des Windows-Tar-Exports,
  zwei Fehler beim Unterprozess-Encoding, einen fehlenden Pytest-Import
  und einen Skip. Die Tests für den Assetbestand und die Headless-CLI bestanden
  beim gezielten Wiederlauf aus einem UTF-8-Export mit korrekt eingerichteter Umgebung.
  Auch die zweite CLI-Probe und alle elf Pytest-Fälle bestanden gezielt.
- Der Integrationscommit 8510a90 bestand alle 190 Windows-GUI-Tests. Der
  Headless-Lauf mit 413 Tests deckte einen Fehler auf. Deutsch und Englisch
  nutzten unverändert Training als Kartentitel, was die katalogweite
  Übersetzungsregel verletzt. a2ad867 verwendet im Deutschen Üben.
  Alle acht Katalogtests liefen danach gezielt grün. Auf a2ad867 liefen
  zusätzlich alle 413 Headless- und 190 GUI-Tests grün. 3f1a6de korrigiert
  danach den Home-Rückweg vom sichtbaren Rätsel zur laufenden Partie.
- Zehn Gegenproben in einer temporären Kopie erkannten unerlaubte Ausnahme,
  falsche Release-Quelle, falsche Framework-Version, geändertes Modul,
  fehlende Marke, fehlenden Skill, divergierende Design-Skills, unzulässigen
  Fachimport, fehlenden Startpfad und fehlendes BentoGrid. Die jeweils
  wiederhergestellte Kopie bestand danach erneut.
- Der Windows-Sichtlauf prüfte DE/EN, hell/dunkel, schmal/breit, drei Logos,
  vollständige Beschreibungen, einen abgefangenen Link-Callback, Escape
  sowie die Komponenten-Galerie. Die Aufnahmen liegen im Nachweisordner.
  Die Produktivität der Figurenauswahl ist im GUI-Test des Stellungseditors
  belegt, einschließlich Originalbild, Lizenzmetadaten und platzierter Figur.

### Prüfungen auf dem eingefrorenen Code-Commit

Die folgenden Prüfungen gehören zum Code-Commit 3f1a6de847d03de96a2acda828be54fdf3185649.
Umgebung war Windows 11 26300 x64 mit CPython 3.14.7, Tk 9.0.4 und Pytest 9.2.0.
Für Python und Unterprozesse war PYTHONUTF8=1 gesetzt. Tk wurde mit
CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 erzwungen. Datenprofile und Artefakte lagen
außerhalb des Repository-Quellbaums.

| Prüfung | Befehl | Ergebnis |
| --- | --- | --- |
| Fachsuite | python -B scripts/ci_tests.py headless | 413 bestanden, 261,453 s, Exit 0 |
| Tk und Fachabläufe | python -B scripts/ci_tests.py gui | 190 bestanden, 174,261 s, Exit 0 |
| Pytest und Inventar | python -B scripts/ci_tests.py pytest und inventory | 11 bestanden, 614 erfasst, jeweils Exit 0 |
| Installierte Shell | python -I -B -m glide_shell.selftest, auch mit -O | Zweimal 16/16, jeweils Exit 0 |
| Installiertes Bento | python -I -B -m glide_bento.selftest | 16/16, Exit 0 |
| Architektur und Manifeste | python -B scripts/verify_glide_integration.py | Beide Manifeste, Katalog, Skills und 100 Hostmodule geprüft, Exit 0 |
| Policy und Socket-Smoke | python -B scripts/check_policy.py und python -B scripts/verify_python_offline.py | Exit 0. Netz-Gegenprobe blockiert, im geprüften Python-Fachpfad keine Socket-Ereignisse. |
| Syntax | python -B -m compileall -q src app scripts tests | Exit 0 |
| Paket-Smoke | python -I -m pip install --no-index --no-deps, danach --version, --headless-check und Tk-Host | Version 0.4.0, Startseite, drei Kataloglogos und geordnetes Schließen aus dem installierten Wheel, Exit 0 |
| Dokumentation | python -B scripts/verify_document_links.py und python -B scripts/verify_starter.py | Separater Lauf nach dem Paketbau Exit 0. Ein paralleler früherer Linklauf erfasste einen vorübergehenden Build-Ordner und wurde getrennt wiederholt. |

## Paket und SHAYE-Entwurf

Das Quellpaket und Wheel wurden aus dem eingefrorenen Git-Export von
3f1a6de847d03de96a2acda828be54fdf3185649 mit Python 3.14.7 und setuptools
84.2.1 gebaut. Der Paketvergleich prüfte 148 Dateien bytegenau in beiden
Archiven. Er bezieht beide Framework-Pakete, die Teilmanifeste, alle sechs
Kataloggrafiken sowie die mitgelieferten Schachressourcen ein. Die
Wheel-Metadaten enthalten Projektlizenz und Drittkomponentenhinweise.
Der Build und der Paketvergleich hatten Exitcode 0.

| Paket im Nachweisordner 3f1a6de/dist | Größe in Byte | SHA-256 |
| --- | ---: | --- |
| chess_and_chains-0.4.0-py3-none-any.whl | 7.300.725 | a2ae197877efd51c89c9bb445d4ae9c7523ac203384bae8a3e58dfb2255c58d8 |
| chess_and_chains-0.4.0.tar.gz | 7.241.838 | 1724618d65de94150a1e84731fb5b87a93f501a0a46c4f659745323ebdbe076a |

Der [Release-Generator](../../scripts/render_release_draft.py) nutzt die
bereitgestellten Paketdateien und berechnet deren SHA-256. Die Release-Probe
prüfte vorhandene Links gegen den lokalen Git-Commit, drei falsche
Paketkennungen sowie die Darstellung ohne Downloads. Die GitHub-URLs für
den lokalen Commit und die Entwurfsartefakte sind erst mit einer späteren
Freigabe als öffentliche Links erreichbar. Die Plattformpaketierung und
deren Signierung sind eigene Abnahmen.

## Leistung und Ressourcen

Die [Benchmark-Probe](../../scripts/benchmark_e07b_gui.py) lief gegen die eingefrorenen Stände 710c605 und 3f1a6de und nutzt pro Iteration
ein frisches Profil. Acht Läufe je Stand spielen sechs feste Halbzüge,
ändern das Fenster viermal und schließen den Host. Beide Stände erzeugten
denselben PGN-SHA-256
c8986bee6b6912e4b2c9ed90a38465c9e25c450e2b954163d9d173d3e0745ea8.
Die Fachsuite verwendet getrennt die mitgelieferte Mock-UCI-Engine für
Protokoll, Abbruch und Wiederanlauf. Die Tk-Messung umfasst dabei keine Engine-Suche.

| Phase | 710c605, Median ms | E07-B, Median ms |
| --- | ---: | ---: |
| Regulärer Start, Oberfläche angezeigt | 600,535 | 656,898 |
| Vom Startzustand zum sichtbaren Brett | 0,013 | 132,218 |
| Sechs feste Halbzüge | 283,264 | 275,507 |
| Vier Größenwechsel | 560,788 | 649,644 |
| Schließen | 133,418 | 139,924 |
| Maximaler Working Set des Messprozesses, MiB | 84,30 | 90,72 |

Der alte Host zeigte zum Ende der ersten Messphase bereits das Brett. Der
E07-B-Host zeigte die neue Startseite. Das Fenster-Resize dauerte in dieser
Messung rund 16 Prozent länger, der Working Set stieg um rund 6,4 MiB.
Die Messung verwendet einen einzelnen Windows-Host und belegt weder
interaktive DPI-Wechsel noch einen Langzeit- oder Plattformvergleich.

## Offene Tore und Übergabe

1. Kanonische Portierung der vollständigen Seitenliste mit Hierarchie, DnD,
   Ordnung, Tastaturalternative und eigener Datenhoheit des Schach-Hosts.
2. Restliche Einstellungsgruppen, generische Altwidgets, Symbolauswahl und
   weitere produktive Bento-Visualisierungen. Die Matrix nennt die Übergänge.
3. Freigegebenen gemeinsamen Checkpoint mit atomarer Shell-/Bento-Rückkehr
   und Fehlerproben in Glide abstimmen.
4. Native Plattformen, Screenreader, Accessibility, menschliche Sichtabnahme,
   native Installations- und Lieferwege sowie Lizenz- und Freigabeentscheidungen prüfen.
5. Resize-Kosten von Board, Host und systembezogenen Repaints getrennt messen. DPI und lange Sitzungen gesondert prüfen.
6. Die lokalen QA-Nachweise zu diesem Branch abgleichen. Eine spätere
   Veröffentlichung setzt eine gesonderte Inhaberfreigabe voraus.

KI-gestützte Integration. Die fachliche, gestalterische und lizenzbezogene
Freigabe obliegt dem Inhaber.
