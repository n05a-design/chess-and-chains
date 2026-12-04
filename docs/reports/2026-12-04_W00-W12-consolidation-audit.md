# W00–W12 – Konsolidierungs-, Versions- und Abnahmeaudit

**Stand:** 04.12.2026 · **Zielversion:** V.0.4.1 (Entwicklungs-Patch,
nicht veröffentlicht) · **Auditbasis:** `origin/main`
`8b4ae29932b7aa07111d099b99225ae1d2f3d700` · Arbeitsbranch
`fix/r02-resource-handover-closure`

## Ergebnis und Umfang

Der integrierte Repository-Stand wurde mit der Dokumentation, dem
Projektmanifest, den Glide-Pins, der Laufzeitversion und den bestehenden
Abnahmegrenzen abgeglichen. Der Arbeitsdiff setzt die App-/Projektversion auf
0.4.1, aktualisiert den Konsolidierungs- und Handover-Status und kennzeichnet
historische Prüfmatrizen sowie den noch auf 0.4.0 basierenden SPDX-Entwurf.
Es wurden keine Produktfunktionen, Datenformate, Ressourcen-Hashes oder
Releasefreigaben geändert.

**Status:** Die in diesem Worktree ausgeführten Arbeiten sind lokal
implementiert und werden mit diesem Bericht dokumentiert. Die vollständige
Konsolidierung aller Arbeiten in anderen lokalen Worktrees oder im
kanonischen OneDrive-Hauptcheckout ist **nicht verifiziert**. Diese Umgebung
ist ein separater `copilot-worktrees`-Checkout; andere Checkouts wurden nicht
geöffnet. PR #46 integrierte die hier geprüfte Version 0.4.1 anschließend in
`main`; dies ist weiterhin kein Produktrelease.

Der geprüfte 0.4.1-Patch ist lokal als Commit
`a444b8d35c6a9fdcbefef605c118b1e5fdadf139` gesichert und wurde als
[PR #46](https://github.com/n05a-design/chess-and-chains/pull/46) gegen
`main` veröffentlicht. GitHub meldet den PR-Merge in
`b6200b335e59797d3c9f44f70761d8363730a5e9`; dieser Agent hat keinen Merge
ausgelöst.

## Abgeglichen

- `origin/main` enthält den integrierten R02-Stand `8b4ae29932b7`; PR #44 und
  #45 sind gemergt. Der historische Main-CI-Lauf #47336904077 bestand laut
  GitHub mit 20/20 Jobs. Diese CI-Aussage bezieht sich nicht auf den neuen
  0.4.1-Diff.
- Laufzeit-, Projektmanifest-, Katalog-, Changelog-, Start-, Produkt-,
  Roadmap-, Governance-, QA- und Handover-Angaben wurden auf den
  Entwicklungsstand 0.4.1 abgestimmt. Das CLI und das gebaute Wheel melden
  0.4.1.
- Aktive Glide-Pins sind Shell 0.12.0 und Bento 0.5.1. Frühere
  Shell-0.6.2-/Bento-0.4.0-Prüfstände bleiben als historische Evidenz
  erhalten und sind in den betroffenen aktiven Dokumenten ausdrücklich als
  historisch abgegrenzt.
- Das vorhandene SPDX-Dokument ist weiterhin ein Entwurf für 0.4.0 und kein
  0.4.1- oder Installer-SBOM. `packaging/README.md` dokumentiert die
  erforderliche Neuerstellung nach Festlegung des exakten Release-Commits
  und der tatsächlichen Artefakte.

## Lokale Prüfergebnisse

Ausführung auf macOS 27.2.1 mit Python 3.14.5. Tests mit Anwendungsprofil
verwendeten jeweils ein temporäres, isoliertes `CHESS_AND_CHAINS_DATA_DIR`.

| Prüfung | Ergebnis |
| --- | --- |
| `python3 scripts/verify_starter.py` | PASS, Exit 0 |
| `python3 scripts/verify_document_links.py` | PASS, Exit 0 |
| `python3 scripts/check_policy.py` | PASS, Exit 0 |
| `python3 -m compileall -q src app scripts tests` | PASS, Exit 0 |
| `git diff --check` | PASS, Exit 0 |
| `cd src && python3 -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `cd src && python3 -O -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `cd src && python3 -B -m glide_bento.selftest` | PASS, 16/16, Exit 0 |
| `python3 -B scripts/verify_glide_integration.py` | PASS, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 CHESS_AND_CHAINS_DATA_DIR=<temporär> python3 -m unittest discover -s tests -v` | PASS, 647 Tests in 190.369 s, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=<temporär> python3 -m chess_and_chains --version` | PASS, `Chess & Chains V.0.4.1`, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=<temporär> python3 -m chess_and_chains --headless-check` | PASS, lokaler GUI-Prototyp, keine Engine gebündelt, Exit 0 |
| `python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir <temporär> .` | PASS, Wheel-Metadaten `Version: 0.4.1`, Exit 0 |

Der vollständige lokale Testlauf prüfte den Working Tree auf der Basis
`30f79170b4107384337682fdd35df67fcad1d531` plus den damals uncommitteten
Änderungen. Er ist keine Remote-CI und keine menschliche Produktabnahme.
Nach dem vollständigen Lauf wurden nur Dokumentationskorrekturen aus dem
Peer Review vorgenommen; Laufzeitcode und Tests blieben unverändert.

## Peer Review

Eine unabhängige Read-only-Prüfung des Diffs fand zwei mittlere
Dokumentationsbefunde: `main` war vorzeitig als V.0.4.1 bezeichnet, und die
historische PR-#21-CI stand unter einem V.0.4.1-Label. Beides wurde korrigiert:
die Baseline ist nun ausdrücklich V.0.4.0, V.0.4.1 ist der Stand dieses
Arbeitsdiffs, und die alten CI-/620-Testbelege sind als historische V.0.4.0-
Ergebnisse markiert. Die Reviewprüfung inspizierte weder OneDrive noch GitHub-CI erneut.

## Nachtrag nach PR #46

GitHub meldet PR #46 am 04.12.2026 um 13:41:07Z als durch `n05a-design`
gemergt. Merge-Commit: `b6200b335e59797d3c9f44f70761d8363730a5e9`. Der
PR-Lauf [47344533364](https://github.com/n05a-design/chess-and-chains/actions/runs/47344533364)
bestand 20/20 Jobs. Der Main-Lauf
[47346179334](https://github.com/n05a-design/chess-and-chains/actions/runs/47346179334)
bestand ebenfalls 20/20 Jobs. Der getrennte Push-Lauf
[47344523026](https://github.com/n05a-design/chess-and-chains/actions/runs/47344523026)
hatte in zwei Versuchen einen wegen macOS-Runner-Kapazität nicht gestarteten
Core-Job für Python 3.11, der als `cancelled` endete; derselbe Job bestand im
PR-Lauf. Es wurde kein Testfehler festgestellt. PR- und Main-Matrizen waren
vollständig grün; der separate Push-Workflow war wegen des Kapazitätsabbruchs
nicht vollständig grün.

## Nachtrag nach PR #47

PR #47 wurde am 04.12.2026 um 15:10:47Z gemergt. Der Merge-Commit ist
`ae8cd3796ef3d96ae4838056337ada8f284acdfc`; PR #47 enthielt die aktualisierte
Handover-, Roadmap-, QA- und Statusdokumentation, keine Laufzeitänderung. Der
PR-CI-Lauf
[47352232862](https://github.com/n05a-design/chess-and-chains/actions/runs/47352232862)
bestand 20/20 Jobs. Der Main-CI-Lauf
[47361932405](https://github.com/n05a-design/chess-and-chains/actions/runs/47361932405)
bestand ebenfalls 20/20 Jobs.

Der separate Push-Lauf
[47352196675](https://github.com/n05a-design/chess-and-chains/actions/runs/47352196675)
endete mit `failure`, weil `Tk GUI tests native (macos-latest, py3.14,
integration)` nach 15:02 als `cancelled` markiert wurde; `gh run watch
--exit-status` gab Exitcode 1 zurück. Der Job-Log war bei der Prüfung nicht
verfügbar. Das belegt einen abgebrochenen Job, aber keinen Testfehler oder
dessen Ursache. Derselbe Job bestand im PR-CI-Lauf; der resultierende
Main-CI-Lauf ist vollständig grün. Der lokale Branch wurde per Fast-Forward
auf den Merge-Commit aktualisiert.

### Lokale Gegenprüfung des Status-Follow-ups

Ausführung am 04.12.2026 auf macOS 27.2.1 / Python 3.14.5, auf
`ae8cd3796ef3d96ae4838056337ada8f284acdfc` plus den sechs unten genannten
Dokumentänderungen. Die Anwendungstests verwendeten isolierte Profile.

| Prüfung | Ergebnis |
| --- | --- |
| `python3 scripts/verify_starter.py` | PASS, Exit 0 |
| `python3 scripts/verify_document_links.py` | PASS, Exit 0 |
| `python3 scripts/check_policy.py` | PASS, Exit 0 |
| `python3 -m compileall -q src app scripts tests` | PASS, Exit 0 |
| `git diff --check` | PASS, Exit 0 |
| `cd src && python3 -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `cd src && python3 -O -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `cd src && python3 -B -m glide_bento.selftest` | PASS, 16/16, Exit 0 |
| `python3 -B scripts/verify_glide_integration.py` | PASS, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-chains-qa-final.N30Orn python3 -m unittest discover -s tests -v` | PASS, 647 Tests in 188.852 s, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-chains-cli-final.Q5lf7R python3 -m chess_and_chains --version` | PASS, `Chess & Chains V.0.4.1`, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-chains-cli-final.Q5lf7R python3 -m chess_and_chains --headless-check` | PASS, Exit 0 |
| `python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir /tmp/chess-chains-wheel-final.Ajl7kQ .` | PASS, wheel `chess_and_chains-0.4.1-py3-none-any.whl`, Exit 0 |

Der Follow-up ändert ausschließlich Status- und Handover-Dokumentation; es
enthält keine Laufzeit- oder Testcodeänderungen. Die isolierten Profile und
Wheel-Ausgabe lagen außerhalb des Repositorys. Die geprüften Änderungen
wurden anschließend als Commit
`251dfddad265af3e1cd8d364020738b200b290e7` gesichert; der Testlauf erfolgte
auf dem identischen Arbeitsbaum unmittelbar vor diesem Commit.

## Nicht verifiziert / offene Gates

- **Direkter Ressourcenverifier: BLOCKED / NOT TESTED.** Das Verzeichnis
  `build/offline-resources/2026-12-02/` ist in diesem Worktree nicht
  vorhanden. Der kanonische Ressourcenbestand wurde hier weder gelesen noch
  erneut gehasht; es gab keine Downloads. Die erfolgreiche Prüfung vom
  04.12.2026 bleibt ein historischer Nachweis für die damals geprüften
  Dateien.
- **Kanonischer OneDrive-Hauptcheckout und Synchronisierung: NOT VERIFIED.**
  Keine Aussage über dessen vollständige lokale Verfügbarkeit, Hashes,
  Synchronisierung oder andere Geräte. Es wurden keine fremden Worktrees
  untersucht oder verändert.
- **Vollständigkeit aller lokalen Arbeiten: NOT VERIFIED.** Änderungen
  außerhalb dieses Worktrees sind nicht in diesem Diff enthalten. Der
  physische OneDrive-Projektbestand und ein explizit autorisierter Transfer
  dieser Änderungen sind erforderlich, bevor „alles konsolidiert“ behauptet
  werden kann.
- **Fachkundige Lizenz- und NNUE-Rechteprüfung, vollständiges
  App-/Engine-Paket, native Plattform-/Barrierefreiheitsabnahme,
  Installerabnahmen und menschliche Produktabnahme: OPEN.** Grüne lokale
  Tests schließen diese Owner- und Fachgates nicht.
- **Release-SBOM: OPEN.** Der vorhandene Entwurf ist ausdrücklich nicht auf
  den neuen Quellstand oder tatsächliche Installerartefakte aktualisiert.
- **Remote-CI:** PR #47 und Main bestanden jeweils 20/20 Jobs. Ein separater
  Push-Lauf hatte den oben dokumentierten abgebrochenen macOS-Job; kein
  Testfehler wurde nachgewiesen. Es wurde kein Release markiert.
- **GitHub-Schreibzugriff:** Die zuerst aktive Identität
  `timvontrostorff` hatte `READ` auf `n05a-design/chess-and-chains` und auf
  den früheren Fork `design-by-shaye/chess-and-chains`; unter diesem Konto
  wurde kein eigener Fork gefunden. Auf ausdrückliche Nutzerfreigabe wurde
  anschließend `n05a-design` als aktive CLI-Identität ausgewählt; sie hat
  `ADMIN` auf dem Basisrepository. PR #46 wurde veröffentlicht und laut
  GitHub durch `n05a-design` gemergt; dieser Agent hat keinen Merge-Aufruf
  ausgeführt.

## Geordnete nächste Schritte

1. Die Änderungen im autorisierten kanonischen OneDrive-Projektbestand
   konsolidieren, ohne bestehende Nutzeränderungen zu überschreiben; danach
   Synchronisierung nicht ohne eigenen Nachweis behaupten.
2. Den Ressourcenverifier im autorisierten Checkout direkt gegen den
   vollständigen kanonischen Ressourcenpfad ausführen und Ergebnisse sowie
   Hashes dokumentieren.
3. Die offenen fachkundigen, nativen und menschlichen Produkt-/Installer-
   Abnahmen durch die jeweils zuständigen Personen durchführen lassen.

**Keine Merge-, Release-, Tag-, Ressourcen-Upload- oder Installerfreigabe
wird durch dieses Audit erteilt.**
