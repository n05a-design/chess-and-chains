# E11-I – Integration Checkpoint

**Datum:** 2026-12-02
**Repository:** `n05a-design/chess-and-chains`
**Arbeitsbranch:** `feat/e11-local-chess-coach`
**Ausgangs-HEAD:** `2c50d50a81be0642c8abc945738462b888d1bc1a`
**E09–E11 Feature-Endpunkt:** `2c50d50a81be0642c8abc945738462b888d1bc1a`
**Remote Main:** `b0d063a8eab7cd09919e4011ebadd5fd9e38b8f2`
**Status:** BLOCKED – Main-CI fehlgeschlagen; Push und PRs ausdrücklich
freigegeben, Feature-Branch-CI noch ausstehend.

## GitHub- und Arbeitsbaumabgleich

| Prüfung | Ergebnis |
| --- | --- |
| Repository-Root | `.../it568-jubilant-waffle` |
| Remote | `origin` → `n05a-design/chess-and-chains` |
| Arbeitsbaum vor Bericht | sauber |
| Branch | `feat/e11-local-chess-coach` |
| `origin/main` | `b0d063a8eab7cd09919e4011ebadd5fd9e38b8f2` |
| Ahead/behind gegen Main | 0 behind, 9 ahead |
| Umfang gegen Main | 33 Dateien, +3433 / -221 Zeilen |
| Framework-Code | keine Änderungen unter `src/glide_shell/` oder `src/glide_bento/` |
| Modusänderungen | keine; nur erwartete neue Dateien |

`git fetch origin --prune` wurde ausgeführt. Der Remote-Main blieb auf dem
bekannten Merge von PR #35. Die lokale `main`-Referenz ist separat divergent
(ahead 1 / behind 11); sie wurde nicht ausgecheckt oder verändert. Der E11-
Arbeitsbranch basiert direkt auf dem integrierten `origin/main`.

## E09–E11-Abstammung

Die neun lokalen Feature-Commits bilden eine lineare, fachlich geordnete Kette:

| Phase | Commits |
| --- | --- |
| E09 Connected Learning | `805689e` TaskQueue/UI-Lifecycle-Fix; `7dd13a2` Training-Workspace/Navigationskonsolidierung; `b91552a` Home-Puzzle-Einstieg erhalten |
| E10 Analysis Studio | `4af2230` Analysis Workspace; `8697a79` E10-Nachweis |
| E11 Local Chess Coach | `f80afe2` Coach-Validierung; `0fa4ac2` Provider- und UI-Integration; `2c50d50` E11-Nachweis |

Abstammung: `origin/main` → E09 → E10 → E11. Die Phasegrenzen sind durch
Commits erkennbar. E10- und E11-Commits sind derzeit von ihren jeweiligen
Vorgängercommits abhängig. Es wurden keine vorhandenen E09/E10/E11-PRs oder
Remote-Feature-Branches gefunden; PR #35 betrifft E08 und ist bereits gemergt.
Die lokale Recovery-Branch `backup/e08c2-pre-rewrite-20261201` ist kein Vorfahre
des E11-Branches und liegt außerhalb dieses Commitbereichs.

## Historien- und Datenschutzprüfung

Untersucht wurden alle 9 Commits seit `origin/main`, Dateipfade, Diffs,
Dateimodi und die E11-Rohtext-Erwähnungen. Ein einfacher Marker-Scan fand:

- Keine Treffer für private Schlüssel, Credentials, absolute lokale
  Benutzerpfade oder Modellantwort-Inhalte.
- Einen Code-Identifier-Treffer (`raw_text`) im Coach-Pfad. Der Code reicht die
  Providerantwort direkt an den Validator weiter; ungültige Antworten erhalten
  leeren Rohtext. Keine Modellantwort wird geloggt oder persistent gespeichert.
- Keine Engine-/Modell-Binaries, vollständigen Puzzle-Packs oder Änderungen an
  verwalteten Framework-Kopien.

Dies ist eine gezielte lokale Heuristik, keine umfassende Secret- oder
Lizenzprüfung.

## Lokale Ressourcen

- `lms` nicht im PATH; `/Applications/LM Studio.app` fehlt.
- `stockfish` nicht im PATH.
- `data/puzzle_packs` enthält keine lokalen Pack-Dateien außer README.
- `engines/binaries` enthält keine Engine-Binaries.
- Private App-Profile wurden nicht durchsucht. Kein Modell oder Provider wurde
  kontaktiert.

## GitHub Actions

Aktuellster Main-Checks-Lauf: [46690050432](https://github.com/n05a-design/chess-and-chains/actions/runs/46690050432),
Commit `b0d063a8`, **FAIL**.

- Fehlgeschlagen: native macOS GUI-Integration, Python 3.14.
- Konkreter Test: `tests.test_analysis_explain_ui.AnalysisExplainUITests.test_dialog_with_explain_callback_renders_button_and_appends_explanation`.
- Befund: erwartete Erklärung `e4 kontrolliert das Zentrum.` wurde nicht
  innerhalb des Tests angezeigt; 105 Tests, 1 Fehler.
- Fünf macOS-Jobs wurden abgebrochen. Linux- und Windows-Jobs sowie statische
  Prüfungen in diesem Lauf bestanden.
- Dies ist der Lauf auf Main vor den E09 TaskQueue-Commits. Die lokale E09-
  Änderung und gezielten Folge-Regressionen sind kein Beleg für erfolgreiche
  Remote-CI auf E09–E11. Es gibt keinen CI-Lauf für diese noch unveröffentlichten
  Branches.

## Vorgeschlagene kontrollierte Integration

**PROPOSED:** drei gestapelte Pull Requests in Reihenfolge E09 → E10 → E11.
Das Repository erlaubt Merge-Commit-, Squash- und Rebase-Merges. Um die
vorhandenen unveränderten Commits und deren Abstammung zu erhalten, sollte für
diese gestapelte Integration die Merge-Commit-Methode verwendet werden.

| PR | Head | Zielbasis | Enthaltene Phase |
| --- | --- | --- | --- |
| 1 | `it568-feat-e09-connected-learning-workspace` | `main` | E09 (3 Commits) |
| 2 | `feat/e10-analysis-studio` | E09-Branch | E10 (2 Commits zusätzlich) |
| 3 | `feat/e11-local-chess-coach` | E10-Branch | E11 (3 Commits zusätzlich) |

Nach Merge jedes Vorgängers wird die Basis des Folge-PR auf die integrierte
`main` umgestellt, bevor die nächste Phase gemergt wird. Falls GitHub-Branch-
Policy oder tatsächlicher Mergezustand dies nicht zulassen, vorab stoppen und
die Merge-Strategie neu abstimmen. Keine PR-Erstellung, Pushes, Merges,
Branch-Umschreibungen oder Force-Operationen erfolgten.

## Prüfnachweise und offene Gates

Am 2026-12-02 lief der konkrete Main-CI-Regressionsfall zusätzlich lokal auf
macOS 27.2.1 mit Python 3.14.5:

| Exakter Befehl | Ergebnis |
| --- | --- |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_analysis_explain_ui.AnalysisExplainUITests.test_dialog_with_explain_callback_renders_button_and_appends_explanation -v` | PASS, 1 Test, 0.880 s, Exit 0 |

Der lokale Erfolg widerlegt den Remote-Fehler nicht; die plattformspezifische
Abweichung muss mit Branch-CI untersucht werden.

Nach Erstellung des Berichts wurden folgende Dokumentations-/Foundation-
Prüfungen auf macOS 27.2.1 mit Python 3.14.5 ausgeführt:

| Exakter Befehl | Ergebnis |
| --- | --- |
| `python3 scripts/verify_document_links.py` | PASS, Exit 0 |
| `python3 scripts/verify_starter.py` | PASS, Exit 0 |
| `python3 scripts/check_policy.py` | PASS, Exit 0 |
| `git diff --check` | PASS, Exit 0 |
| Vollständige Code-/GUI-Tests | NOT RUN – nur Dokumentation angepasst; E11-Lauf siehe E11-Bericht |

| Prüfung | Status |
| --- | --- |
| E11 lokale Vollsuite | PASS – 620 Tests, dokumentiert im E11-Bericht |
| Lokale Foundation-/Framework-/Policy-Prüfungen | PASS – dokumentiert im E11-Bericht |
| Remote-CI E09–E11 | BLOCKED – Branches nicht veröffentlicht |
| Aktueller Main-CI-Lauf | FAIL – macOS GUI-Integration |
| Native Sicht-/Bedienabnahme | NOT TESTED |
| Reales LM-Studio-Modell | NOT TESTED |
| Engine-/Puzzle-Distribution | NOT APPLICABLE für diesen Checkpoint; bestehende Lizenz-Gates bleiben offen |
| Push / PR | AUTHORIZED – noch nicht ausgeführt |
| Merge | BLOCKED – keine Merge-Freigabe; CI-Gate offen |
| E12-Implementierung | BLOCKED – E11-I-Integrationsgate noch nicht erreicht |

## Abschlusszustand und nächste Aktionen

Die E09–E11-Featurekette liegt vollständig auf dem lokalen E11-Branch. E12
wurde nicht begonnen; es wurde kein neuer E12-Branch erstellt.
Bericht, Berichtsindex und Work-Package-Status sind lokale Änderungen. Owner-
Freigabe für Push der drei Branches und gestapelte PR-Erstellung wurde am
2026-12-02 erteilt. Noch keine Pushes, PRs oder Merges wurden ausgeführt.
E12 bleibt bis zum bestandenen Integrationsgate gesperrt.

1. Bericht und Dokumentationsupdates lokal committen.
2. E09, E10 und E11 in der dokumentierten Reihenfolge pushen und gestapelte PRs
   eröffnen; keine Merges ausführen.
3. Remote-CI einschließlich macOS-Regression und native Plattform-Jobs
   auswerten. Fehlgeschlagene oder abgebrochene Jobs getrennt dokumentieren.
4. E12 erst nach bestandenem Integrationsgate und auf einer sauberen integrierten
   Basis beginnen. Reale Modell-, Lizenz- und native Sichtabnahmen separat offen
   halten.
