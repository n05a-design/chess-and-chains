# W02, W08 und W12 · Offline-Komplettpaket

**Stand 02.12.2026.** KI-unterstützte Änderung auf Basis von `origin/main`
(`e6abd38ac357e1c04507cad92d68d5bce22903a5`). Die lokale OneDrive-Kopie
hat abweichenden Stand und lokale Änderungen. Die Git-Arbeit erfolgte
in einem separaten Worktree. Die vorhandenen Dateien im OneDrive-Checkout
wurden für die Ressourcenablage weder überschrieben noch verschoben.

## Beschlossen und umgesetzt

- Der Inhaber hat das vollständige kostenlose Offline-Paket und die
  Ressourcenintegration/Packaging-Vorbereitung beschlossen. [ADR-001](../decisions/ADR-001_ENGINE_LICENSE.md) · [ADR-003](../decisions/ADR-003_PUZZLE_POLICY.md) · [ADR-006](../decisions/ADR-006_DISTRIBUTION.md)
- Die Ressourcenrevision `2026-12-02` umfasst sechs Build-Eingaben für
  die Kandidaten macOS Universal und Windows x86-64 Universal, zusammen
  583.252.455 Byte. Beide offiziellen Engine-Archive stimmen mit den
  Upstream-Asset-Digests überein. Das vollständige NNUE wurde
  byteidentisch im macOS-Binary und in der Windows-EXE gefunden.
  Beide Archive enthalten das gleiche Upstream-`Copying.txt` und
  Autorenhinweise. Das Quellarchiv verweist auf den bestätigten
  `sf_19`-Commit und enthält u. a. `src/Makefile` und `scripts/net.sh`.
  [Ressourcenmanifest](../../packaging/offline-resources.json)
- Lichess-Rohstand und Puzzle-Paket entsprechen dem IV-B-Snapshot.
  Das neue Paketarchiv enthält die beiden Laufzeitdateien, den
  Importbericht und den offiziellen CC0-Text. Die Rohdatei bleibt ein
  separater Reproduktionseingang. [IV-B](2026-11-28_W08-IV-B-lichess-produktdaten.md) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt)
- OneDrive-Ablage unter `build/offline-resources/2026-12-02/`. Die
  sechs geprüften Build-Eingaben liegen dort mit Manifest, SHA-256-Liste
  und einem Git-Quellarchiv des zugehörigen Arbeitsstands vor. Der Prüfstatus gilt für diesen Mac,
  ein geräteübergreifender OneDrive-Sync wurde nicht verifiziert.
- GitHub Release Assets wurden wegen der LFS-Budgetabhängigkeit
  gewählt. Der Ressourcen-Tag ist vorgesehen. Unveränderliche Releases
  waren bei der Abfrage am 02.12.2026 deaktiviert. Die Prüfung hat diese
  Einstellung nicht verändert. [GitHub zum Schutz von Releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)

## Prüfungen

macOS 27.2.1 (26B131), arm64, Python 3.14.5, Tk 9.0. Testprofile waren
isoliert. Die Prüfungen beziehen sich auf die oben genannte Git-Basis
und auf den Source-Diff dieses Berichts. Sie wurden vor einem
öffentlichen Installer-Build ausgeführt.

| Befehl | Exit | Befund |
| --- | ---: | --- |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | 0 | 628 Tests in 185,946 s, native GUI eingeschlossen |
| `PYTHONPATH=src python3 -m glide_shell.selftest` und `PYTHONPATH=src python3 -O -m glide_shell.selftest` | je 0 | 16/16 je Durchlauf |
| `PYTHONPATH=src python3 -B -m glide_bento.selftest` | 0 | 16/16 |
| `python3 -B scripts/verify_glide_integration.py` | 0 | Zwei Paketmanifeste, Katalog, Skills und 103 Hostmodule |
| `python3 scripts/verify_offline_resources.py <Ressourcenordner>` | 0 | Sechs Größen und SHA-256, 20.000 legale Puzzle-Zugfolgen, lokal und aus dem OneDrive-Bestand |
| Derselbe Prüfer mit fehlendem Eingabeordner und separat mit einer gleich großen Datei mit geändertem Byte | je 1 (erwartet) | Fehlende Ressource bzw. SHA-256-Abweichung erkannt |
| `zstd -qt ../upstream/lichess_db_puzzle-2026-11-28.csv.zst` | 0 | Komprimierter Rohsnapshot lesbar |
| `python3 scripts/verify_lichess_core_pack.py <IV-B-Paketordner> <neues Profil>` | 0 | 20.000 Rätsel. 12 native Prüfpunkte, einschließlich Aufbauzug, Training, Backup/Restore und Neustart |
| `PYTHONPATH=src:. python3 -c '… verify_stockfish(<IV-A-Binary>) …'` | 0 | Stockfish 19. Neun Analysepositionen, Cancel/Restart, vier Halbzüge und Analysebericht-Roundtrip |
| `python3 scripts/verify_starter.py`, `python3 scripts/verify_document_links.py`, `python3 scripts/check_policy.py`, `python3 -m compileall -q src app scripts tests`, `git diff --check` | je 0 | Struktur, Status, interne Markdown-Ziele, Policy, Syntax und Diff |
| `PYTHONPATH=src python3 -m chess_and_chains --version` und `PYTHONPATH=src python3 -m chess_and_chains --headless-check` | je 0 | V.0.4.0, Entwicklungsstand |

## Offene Nachweise und Reihenfolge

1. Fachkundige Prüfung der konkreten öffentlichen Engine-/NNUE-Vertriebsform
   einschließlich MPL/GPL, NNUE-Provenienz und korrespondierendem
   Quellbestand. Die Prüfung von Lizenztext und Integrität der Inputs
   belegt noch keine rechtliche Abnahme der Installer oder Ressourcen-Releases.
2. Zielarchitekturen bestätigen. Paketierung der nativen Runtime mit den
   vorbereiteten Ressourcen umsetzen. Der vorhandene macOS-Entwicklungsbundle
   und ein Profil mit manuell installiertem Pack belegen keine vollständige
   Offline-Installation. Windows wurde nur auf Archivebene geprüft.
3. Pro Artefakt freigegebene Brettfassung, vollständige BOM, Quellen,
   Installer-Inhalt, Signierung, sauberen Offline-Erststart und Upgrade
   prüfen. Den vollständigen OneDrive-Build auf einem isolierten
   Zielsystem nachweisen.
4. Push, PR und versionierte GitHub-Ressourcen nach bestandener
   Lizenz- und Integritätsprüfung durchführen. Für das erste öffentliche fertige
   Produkt-Release die separate Owner-Freigabe einholen.

## Abschlussprüfung und Rückkehr

Anforderungen, Architekturgrenzen, Tests, Datenintegrität, Ressourcen,
Manifeste, Ablage, Planung, ADRs, Changelog, QA und Übergabe sind oben
nachvollzogen. Designsystem, Benutzeroberfläche, Benutzerhandbuch,
App-Version und Skills wurden durch die bereitstellende Vorbereitung
nicht geändert. Die bestehenden Shell-/Bento-Kopien sind über ihre
Teilmanifeste geprüft. Git ist der Rückkehrpunkt für den Source-Diff.
Die lokal hinzugefügte Ressourcenrevision ist von bestehenden
Nutzerprofilen, Git-Objekten und Originalressourcen getrennt.
