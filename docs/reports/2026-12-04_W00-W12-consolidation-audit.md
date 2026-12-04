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
geöffnet. Die Änderungen sind noch nicht in `main` integriert und stellen
keinen Release dar.

Der geprüfte 0.4.1-Patch ist lokal als Commit
`a444b8d35c6a9fdcbefef605c118b1e5fdadf139` gesichert. Er ist nicht gepusht;
die aktive GitHub-Identität hat für das Basisrepository nur Leserechte (siehe
[Zugriffsgrenze](#nicht-verifiziert--offene-gates)).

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
- **Neue Remote-CI und PR:** Für diesen 0.4.1-Diff noch nicht verfügbar; sie
  sind nach Veröffentlichung des Branches zu prüfen. Es wurde nichts
  gemergt, veröffentlicht oder als Release markiert.
- **GitHub-Schreibzugriff: BLOCKED.** Die aktive CLI-Identität ist
  `timvontrostorff`; `gh repo view n05a-design/chess-and-chains` meldete
  `viewerPermission: READ`. Für den bei PR #42 verwendeten Fork
  `design-by-shaye/chess-and-chains` meldete die aktive Identität ebenfalls
  nur `READ`; unter `timvontrostorff` wurde kein eigener Fork gefunden. Es
  wurde kein Push versucht und kein anderer konfigurierter Account aktiviert.

## Geordnete nächste Schritte

1. Schreibzugriff für die aktive Identität auf das Basisrepository
   autorisieren oder einen ausdrücklich autorisierten, für die aktive
   Identität beschreibbaren Fork bereitstellen.
2. Den peer-reviewten lokalen Patch committen, den autorisierten Branch
   pushen und einen PR gegen `main` öffnen; Remote-CI und Merge-Konflikte
   anhand des tatsächlichen PR-Heads prüfen.
3. Die Änderungen im autorisierten kanonischen OneDrive-Projektbestand
   konsolidieren, ohne bestehende Nutzeränderungen zu überschreiben; danach
   Synchronisierung nicht ohne eigenen Nachweis behaupten.
4. Den Ressourcenverifier im autorisierten Checkout direkt gegen den
   vollständigen kanonischen Ressourcenpfad ausführen und Ergebnisse sowie
   Hashes dokumentieren.
5. Die offenen fachkundigen, nativen und menschlichen Produkt-/Installer-
   Abnahmen durch die jeweils zuständigen Personen durchführen lassen.

**Keine Merge-, Release-, Tag-, Ressourcen-Upload- oder Installerfreigabe
wird durch dieses Audit erteilt.**
