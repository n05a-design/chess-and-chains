# E11-I – Integration Checkpoint

**Datum:** 2026-12-02
**Repository:** `n05a-design/chess-and-chains`
**Arbeitsbranch:** `feat/e11-local-chess-coach`
**Ausgangs-HEAD:** `2c50d50a81be0642c8abc945738462b888d1bc1a`
**Ursprünglicher E09–E11 Feature-Endpunkt:** `2c50d50a81be0642c8abc945738462b888d1bc1a`
**E11-Code-Stack-Stand vor diesem Bericht-Follow-up:** `cc99d99`
**Remote Main:** `b0d063a8eab7cd09919e4011ebadd5fd9e38b8f2`
**Status:** BLOCKED – die E09- und E11-PR-Matrizen bestehen; die E10-PR-Matrix
wartet noch auf einen macOS-Core-Job.
Pushes und PR-Erstellung wurden ausdrücklich freigegeben; kein PR wurde gemergt.

## GitHub- und Arbeitsbaumabgleich

| Prüfung | Ergebnis |
| --- | --- |
| Repository-Root | `.../it568-jubilant-waffle` |
| Remote | `origin` → `n05a-design/chess-and-chains` |
| Branch | `feat/e11-local-chess-coach` |
| `origin/main` | `b0d063a8eab7cd09919e4011ebadd5fd9e38b8f2` |
| Ahead/behind gegen Main | 0 behind, 15 ahead |
| Umfang gegen Main | 34 Dateien, +3644 / -230 Zeilen |
| Framework-Code | keine Änderungen unter `src/glide_shell/` oder `src/glide_bento/` |
| Modusänderungen | keine; nur erwartete neue Dateien |
| Remote-Feature-Tips | E09 `45fd4dc`; E10 `f80b792`; E11 `cc99d99` |
| Arbeitsbaum nach Stack-Merges, vor diesem Bericht-Follow-up | sauber |

`git fetch origin --prune` wurde ausgeführt. Der Remote-Main blieb auf dem
bekannten Merge von PR #35. Die lokale `main`-Referenz ist separat divergent
(ahead 1 / behind 11); sie wurde nicht ausgecheckt oder verändert. Der E11-
Arbeitsbranch basiert direkt auf dem integrierten `origin/main`.

## E09–E11-Abstammung

Die ursprünglichen neun Feature-Commits bilden eine fachlich geordnete Kette:

| Phase | Commits |
| --- | --- |
| E09 Connected Learning | `805689e` TaskQueue/UI-Lifecycle-Fix; `7dd13a2` Training-Workspace/Navigationskonsolidierung; `b91552a` Home-Puzzle-Einstieg erhalten |
| E10 Analysis Studio | `4af2230` Analysis Workspace; `8697a79` E10-Nachweis |
| E11 Local Chess Coach | `f80afe2` Coach-Validierung; `0fa4ac2` Provider- und UI-Integration; `2c50d50` E11-Nachweis |

Abstammung: `origin/main` → E09 → E10 → E11. Nach dem initialen Branch-Abgleich
wurde die E09-Regression in `4fec02e` repariert und der E09-Nachweis in
`45fd4dc` aktualisiert. Der E09-Branch wurde per Merge-Commit `f80b792` in E10
und E10 per Merge-Commit `cc99d99` in E11 übernommen. Die Feature-Commits
blieben erhalten; es gab keine Rebase- oder Force-Push-Operation.
PR #35 betrifft E08 und ist bereits gemergt.
Die lokale Recovery-Branch `backup/e08c2-pre-rewrite-20261201` ist kein Vorfahre
des E11-Branches und liegt außerhalb dieses Commitbereichs.

## Historien- und Datenschutzprüfung

Die initiale Prüfung untersuchte die ursprünglichen 9 Feature-Commits seit
`origin/main`, Dateipfade, Diffs, Dateimodi und die E11-Rohtext-Erwähnungen.
Der zusätzliche E09-Follow-up-Diff wurde separat geprüft; er ändert nur den
Tk-Test und dessen Bericht. Ein einfacher Marker-Scan fand:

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
- Dies ist der Lauf auf Main vor den E09 TaskQueue-Commits.

Der erste E09-Push-Lauf [46775443198](https://github.com/n05a-design/chess-and-chains/actions/runs/46775443198)
reproduzierte denselben GUI-Testfehler auf macOS/Aqua, Python 3.14.10 und Tk
9.0.5. Im neuen E09-PR-Lauf
[46776773230](https://github.com/n05a-design/chess-and-chains/actions/runs/46776773230)
bestand der native macOS/Python-3.14-Integrationsjob (`143104276701`),
einschließlich des betroffenen Regressionstests. Zum letzten Statusabruf waren
alle 20 Jobs abgeschlossen. Der macOS/Python-3.14-Integrationsjob und damit
der betroffene Regressionstest bestanden.

Die PR-Läufe stehen derzeit wie folgt:

| PR | Lauf | Zuletzt beobachteter Stand |
| --- | --- | --- |
| #38 E09 | `46776773230` | PASS, 20/20 abgeschlossen; keine Fehler/Abbrüche |
| #36 E10 | `46776828360` | 19/20 abgeschlossen, `Core / UCI / Puzzle / Storage (macos-latest, py3.11)` wartend; keine Fehler/Abbrüche |
| #37 E11 | `46776839331` | PASS, 20/20 abgeschlossen; keine Fehler/Abbrüche |

Die parallelen Push-Event-Läufe sind
`46776765214` (E09), `46776806748` (E10) und `46776827485` (E11); sie
erzeugten zusätzliche Warteschlangen. Ein Workflowstatus `queued` bei bereits
laufenden Jobs wird als „noch nicht abgeschlossen“ gewertet, nicht als Erfolg.
Native Windows-/macOS- sowie Linux/Xvfb-Matrixresultate sind getrennt zu
bewerten, sobald alle PR-Läufe abgeschlossen sind.

## Vorgeschlagene kontrollierte Integration

Die drei gestapelten Pull Requests wurden nach ausdrücklicher Nutzerfreigabe
erstellt. E09→E10→E11 ist weiterhin die vorgesehene Integrationsreihenfolge.
Merge-Commits erhalten die Feature-Abstammung; PR-Merges selbst sind nicht
freigegeben und wurden nicht ausgeführt.

| PR | Head → Zielbasis | URL | Status |
| --- | --- | --- | --- |
| #38 | `it568-feat-e09-connected-learning-workspace` → `main` | https://github.com/n05a-design/chess-and-chains/pull/38 | OPEN; CI PASS |
| #36 | `feat/e10-analysis-studio` → E09-Branch | https://github.com/n05a-design/chess-and-chains/pull/36 | OPEN; CI pending one macOS job |
| #37 | `feat/e11-local-chess-coach` → E10-Branch | https://github.com/n05a-design/chess-and-chains/pull/37 | OPEN; CI PASS |

Nach Merge jedes Vorgängers muss die Basis des Folge-PR auf die integrierte
`main` umgestellt werden, bevor die nächste Phase gemergt wird. Falls GitHub-
Branch-Policy oder tatsächlicher Mergezustand dies nicht zulassen, vorab
stoppen und die Merge-Strategie neu abstimmen. Bislang wurden keine PRs
gemergt, Branches umgeschrieben oder Force-Operationen ausgeführt.

## Prüfnachweise und offene Gates

Am 2026-12-02 liefen die gezielten E09-Erklärungstests lokal auf macOS 27.2.1
mit Python 3.14.5:

| Exakter Befehl | Ergebnis |
| --- | --- |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_analysis_explain_ui.AnalysisExplainUITests.test_dialog_with_explain_callback_renders_button_and_appends_explanation -q` | PASS, 10 getrennte sequenzielle Läufe, je 1 Test, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_analysis_explain_ui -v` | PASS, 3 Tests, Exit 0 |

Der E09-PR-Lauf bestätigte inzwischen den nativen macOS/Python-3.14-
Integrationsjob. Weitere Plattformmatrizen bleiben ausstehend.

Folgende Foundation-/Syntaxprüfungen liefen lokal auf macOS 27.2.1 mit
Python 3.14.5:

| Exakter Befehl | Ergebnis |
| --- | --- |
| `python3 scripts/verify_document_links.py` | PASS, Exit 0 |
| `python3 scripts/verify_starter.py` | PASS, Exit 0 |
| `python3 scripts/check_policy.py` | PASS, Exit 0 |
| `python3 -m compileall -q tests/test_analysis_explain_ui.py` | PASS, Exit 0 |
| `git diff --check` | PASS, Exit 0 |
| Vollständige Code-/GUI-Tests nach Regressionstest-Änderung | NOT RUN – E11-Baseline siehe E11-Bericht |

| Prüfung | Status |
| --- | --- |
| E11 lokale Vollsuite | PASS – 620 Tests, dokumentiert im E11-Bericht |
| E09 gezielte GUI-Regression | PASS lokal, 10 Wiederholungen plus 3 GUI-Tests; PASS auf E09-PR macOS/Python 3.14 Integrationsjob |
| Lokale Foundation-/Framework-/Policy-Prüfungen | PASS – dokumentiert im E11-Bericht |
| Remote-CI E09–E11 | BLOCKED – E09/E11 PASS; E10 wartet auf einen macOS-Core-Job; keine Fehler zum letzten Statusabruf |
| Aktueller Main-CI-Lauf | FAIL – macOS GUI-Integration |
| Native Sicht-/Bedienabnahme | NOT TESTED |
| Reales LM-Studio-Modell | NOT TESTED |
| Engine-/Puzzle-Distribution | NOT APPLICABLE für diesen Checkpoint; bestehende Lizenz-Gates bleiben offen |
| Push / PR | PASS – drei Branches gepusht, PRs #38/#36/#37 offen |
| Merge | BLOCKED – keine Merge-Freigabe; CI-Gate offen |
| E12-Implementierung | BLOCKED – E11-I-Integrationsgate noch nicht erreicht |

## Abschlusszustand und nächste Aktionen

Die E09–E11-Featurekette liegt vollständig auf dem lokalen E11-Branch. E12
wurde nicht begonnen; es wurde kein neuer E12-Branch erstellt.
Die drei Branches sind gepusht; PRs #38, #36 und #37 sind offen. Die ursprüngliche
Nutzerfreigabe deckt Push und PR-Erstellung ab, nicht das Mergen. E12 wurde
nicht begonnen und bleibt bis zum vollständig bestandenen Integrationsgate
gesperrt.

1. Ausstehende PR-Matrixjobs beenden lassen; fehlgeschlagene, abgebrochene,
   übersprungene und erfolgreiche Jobs je Plattform getrennt erfassen.
2. E09–E11-Berichte und Work-Package-Status anhand der endgültigen CI-Ergebnisse
   synchronisieren, ohne E12 zu beginnen.
3. E12 erst nach bestandenem Integrationsgate und auf einer sauberen integrierten
   Basis beginnen. Reale Modell-, Lizenz- und native Sichtabnahmen separat offen
   halten.
