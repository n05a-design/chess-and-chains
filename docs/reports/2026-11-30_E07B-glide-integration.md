# E07-B · Glide-Integration und lokale Abnahme

**Stand 30.11.2026 · Chess & Chains V.0.4.0 · Lokaler Integrationsstand.**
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
| PGN, FEN, GameSession, Studien und Lernformate | Masterprogramm | Keine Formatmigration |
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
Der gemeinsame PNG-Fallback hat SHA-256
468460fbe8fc68da22cfc79e4b86c1bd98862184b678855d248dbf0c4aef2ded.
Die jeweiligen Fassungen bleiben in ihren vorgesehenen Einsatzorten.
Glide soll Herkunft und Geometrie im nächsten gemeinsamen Checkpoint abgleichen.

## Qualitätsnachweise

- Shell-Selbsttest normal und mit -O sowie Bento-Selbsttest liefen lokal mit jeweils
  16/16 und Exitcode 0. Die Konformitätsprüfung einschließlich rekursivem
  Host-Inventar meldete Exitcode 0.
- Die isolierte Windows-GUI-Probe prüfte den normalen Startpfad mit Bento,
  ein, zwei und drei Spalten, den Erhalt der aktiven Partie nach Rückkehr
  und drei Katalogprodukte mit Originalgrafik und korrekter Eigenmarkierung
  in DE und EN. Ein gezielter Test lief mit Exitcode 0.
- Die Ausgabe für den gesamten Prüfstand, Wheel, Sichtnachweise und Leistung
  wird nach den laufenden Prüfungen ergänzt.

## Offene Tore und Übergabe

1. Kanonische Portierung der vollständigen Seitenliste mit Hierarchie, DnD,
   Ordnung, Tastaturalternative und eigener Datenhoheit des Schach-Hosts.
2. Restliche Einstellungsgruppen, generische Altwidgets, Symbolauswahl und
   weitere produktive Bento-Visualisierungen. Die Matrix nennt die Übergänge.
3. Freigegebenen gemeinsamen Checkpoint mit atomarer Shell-/Bento-Rückkehr
   und Fehlerproben in Glide abstimmen.
4. Native Plattformen, Screenreader, Accessibility, menschliche Sichtabnahme,
   native Installations- und Lieferwege sowie Lizenz- und Freigabeentscheidungen prüfen.
5. Die lokalen QA-Nachweise zu diesem Branch abgleichen. Eine spätere
   Veröffentlichung setzt eine gesonderte Inhaberfreigabe voraus.

KI-gestützte Integration. Die fachliche, gestalterische und lizenzbezogene
Freigabe obliegt dem Inhaber.
