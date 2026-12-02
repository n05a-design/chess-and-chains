# E11-I – Integration Checkpoint

**Datum:** 2026-12-02
**Repository:** `n05a-design/chess-and-chains`
**Arbeitsbranch:** `feat/e10-analysis-studio`
**E11-Code-Stack vor dem aktuellen Validierungsfix:** `71373b3b5d91d022e97d8043d50ff209571b2eaa`
**Lokaler Validierungsfix:** `ca1be9f`
**Ursprünglicher E09–E11 Feature-Endpunkt:** `2c50d50a81be0642c8abc945738462b888d1bc1a`
**Remote Main:** `ab9d6df58b835e713af3391457a23f67c9af162b`
**Status:** E09/E10 integriert; E11 ist im E10-Branch enthalten, aber noch nicht
in `main`. PR #37 wurde in E10 gemergt, nicht in `main`. Lokale E11-Prüfungen
bestanden; ein neuer PR zu `main` wird nach Korrektur des Providerfehlers erstellt.
Merge in `main` bleibt ausschließlich Owner-Entscheidung.

## GitHub- und Arbeitsbaumabgleich

| Prüfung | Ergebnis |
| --- | --- |
| Repository-Root | `.../it568-jubilant-waffle` |
| Remote | `origin` → `n05a-design/chess-and-chains` |
| Branch | `feat/e10-analysis-studio` |
| `origin/main` | `ab9d6df58b835e713af3391457a23f67c9af162b` |
| E10-Branch vor aktuellem Fix | `71373b3b5d91d022e97d8043d50ff209571b2eaa` |
| Ahead/behind gegen Main (vor aktuellem Fix) | 2 behind, 9 ahead |
| Umfang gegen Main (vor aktuellem Fix) | 27 Dateien, +2342 / -206 Zeilen |
| Framework-Code | keine Änderungen unter `src/glide_shell/` oder `src/glide_bento/` |
| Modusänderungen | keine; nur erwartete neue Dateien |
| Remote-Feature-Tips | E10 `71373b3`; E09/E11-Branches nach Nutzerbereinigung gelöscht |
| Änderungen dieses Follow-ups | `ca1be9f` (Provider-Antwortvalidierung); Bericht-/Roadmap-Anpassungen in Arbeit |

`git fetch origin --prune` wurde ausgeführt. Der Remote-Main ist jetzt
`ab9d6df`, Merge von PR #38. Die lokale `main`-Referenz ist separat divergent
und wurde nicht ausgecheckt oder verändert. Der aktuelle Arbeitsbranch ist
der verbliebene Remote-Branch `feat/e10-analysis-studio`; sein Head enthält den
E11-Stack und lässt sich ohne History-Rewrite von `origin/main` abzweigen.

## E09–E11-Abstammung

Die ursprünglichen neun Feature-Commits bilden eine fachlich geordnete Kette:

| Phase | Commits |
| --- | --- |
| E09 Connected Learning | `805689e` TaskQueue/UI-Lifecycle-Fix; `7dd13a2` Training-Workspace/Navigationskonsolidierung; `b91552a` Home-Puzzle-Einstieg erhalten |
| E10 Analysis Studio | `4af2230` Analysis Workspace; `8697a79` E10-Nachweis |
| E11 Local Chess Coach | `f80afe2` Coach-Validierung; `0fa4ac2` Provider- und UI-Integration; `2c50d50` E11-Nachweis |

Die E09-Regression wurde in `4fec02e` repariert und ihr Nachweis in `45fd4dc`
aktualisiert. Beim Merge der gestapelten PRs wurde E10 per PR #36 in den E09-
Branch integriert, dann PR #38 mit diesem E09/E10-Stand nach `main` gemergt.
PR #37 wurde in den E10-Branch gemergt, nachdem dessen E10-Änderungen bereits
in E09 integriert waren. Daher enthalten `main` und der entfernte E09-Branch
E09/E10, während der E10-Branch zusätzlich E11 enthält. PR #37s Merge-Status
bedeutet nicht, dass E11 bereits in `main` ist.

Die E11-Feature-Commits blieben erhalten; es gab keine Rebase- oder
Force-Push-Operation. Der neue Ziel-PR muss die Coach-Änderungen gegen `main`
prüfen und integrieren. PR #35 betrifft E08 und ist bereits gemergt.
Die lokale Recovery-Branch `backup/e08c2-pre-rewrite-20261201` ist kein Vorfahre
des E11-Branches und liegt außerhalb dieses Commitbereichs.

## Historien- und Datenschutzprüfung

Die initiale Prüfung untersuchte die ursprünglichen 9 Feature-Commits seit
der damaligen `origin/main`, Dateipfade, Diffs, Dateimodi und E11-
Rohtext-Erwähnungen. E09-Follow-up änderte den Tk-Test und dessen Bericht.
Der aktuelle E11-Fix ändert nur die Formvalidierung einer lokalen Provider-
Antwort und einen Regressionstest. Ein einfacher Marker-Scan fand:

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

Die früheren PR-Checks für #36, #37 und #38 waren grün und alle drei PRs sind
inzwischen gemergt. #38 brachte E09/E10 nach `main`; #37 brachte den danach
gemergten E11-Stand nur in den E10-Branch. Der letzte abgefragte Check-Lauf
[46823691211](https://github.com/n05a-design/chess-and-chains/actions/runs/46823691211)
bezieht sich auf den E10-Branch-Head `71373b3`, also vor dem lokalen
Providervalidierungsfix `ca1be9f`. Beim letzten Statusabruf waren 19 von 20
Jobs erfolgreich; `Core / UCI / Puzzle / Storage (windows-latest, py3.14)` war
noch in Bearbeitung. Es gab zu diesem Zeitpunkt keine fehlgeschlagenen Jobs.
Dieser Lauf bestätigt den lokalen Fix nicht; maßgeblich ist der CI-Lauf des
neuen PRs gegen `main`.

Der ältere Main-Lauf [46690050432](https://github.com/n05a-design/chess-and-chains/actions/runs/46690050432)
auf `b0d063a8` schlug im macOS/Python-3.14-GUI-Test
`test_dialog_with_explain_callback_renders_button_and_appends_explanation`
fehl. Der Fehler wurde durch den E09-TaskQueue-Fix adressiert; E09-PR-CI
bestätigte den Regressionstest. Dieser historische Main-Fehler ist kein
Nachweis für den Status des aktuellen E11-PRs.

## Vorgeschlagene kontrollierte Integration

Die vorgesehene Reihenfolge E09→E10→E11 ist abgeschlossen. Die tatsächliche
Integration:

| PR | Head → Zielbasis | Status |
| --- | --- | --- |
| #38 | `it568-feat-e09-connected-learning-workspace` → `main` | MERGED |
| #36 | `feat/e10-analysis-studio` → E09-Branch | MERGED |
| #37 | `feat/e11-local-chess-coach` → E10-Branch | MERGED, aber E11 dadurch nicht in `main` |

Der verbliebene Branch `feat/e10-analysis-studio` enthält E10 und E11. Der
neue PR wird direkt von diesem Branch nach `main` erstellt; kein Rebase oder
Force-Push ist dafür vorgesehen. PR-Erstellung und Push sind vom Nutzer
autorisiert. Merge bleibt nicht autorisiert und wird nicht ausgeführt.

## Prüfnachweise und offene Gates

Am 2026-12-02 lief die E11-Verifikation lokal auf macOS 27.2.1 mit Python
3.14.5/Tk 9.0 in einem isolierten `CHESS_AND_CHAINS_DATA_DIR`. Der
Providerparser-Fix in `ca1be9f` behandelt fehlerhafte OpenAI-kompatible
Antwortformen als `AIStatus.ERROR`; unbrauchbare Token-Metadaten werden nicht
übernommen. Regressionen prüfen strukturell ungültige Antworten.

| Exakter Befehl | Ergebnis |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest tests.test_ai_coach.LMStudioProviderTests.test_malformed_openai_response_returns_provider_error -v` | PASS, 2 gezielte Fälle, Exit 0 |
| `PYTHONPATH=src python3 -m unittest tests.test_ai_coach -v` | PASS, 21 Tests, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | PASS, 621 Tests, 165.658 s, Exit 0 |
| `cd src && python3 -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `cd src && python3 -O -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `python3 -B -m glide_bento.selftest` | PASS, 16/16, Exit 0 |
| `python3 -B scripts/verify_glide_integration.py` | PASS, Exit 0 |
| `python3 scripts/verify_starter.py` | PASS, Exit 0 |
| `python3 scripts/verify_document_links.py` | PASS, Exit 0 |
| `python3 scripts/check_policy.py` | PASS, Exit 0 |
| `python3 -m compileall -q src app scripts tests` | PASS, Exit 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --version` | PASS, V.0.4.0, Exit 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --headless-check` | PASS, Exit 0 |
| `git diff --check` | PASS for code commit; rerun after final docs edits |

| Prüfung | Status |
| --- | --- |
| E11 lokale Vollsuite und Providerregression | PASS – 621 Tests; 21 Coach-Tests |
| Lokale Foundation-/Framework-/Policy-Prüfungen | PASS – Befehle oben |
| CI auf E10-Branch `71373b3` | IN_PROGRESS zum letzten Abruf – 19/20 erfolgreich, 1 Windows/Python-3.14-Core-Job lief; bezieht sich nicht auf `ca1be9f` |
| CI für neuen E11-zu-main-PR | NOT RUN – PR noch nicht erstellt |
| Historischer Main-CI-Lauf | FAIL auf altem Main-Stand `b0d063a8`; E09-Fix seither durch CI geprüft |
| Native Sicht-/Bedienabnahme | NOT TESTED |
| Reales LM-Studio-Modell | NOT TESTED |
| Engine-/Puzzle-Distribution | NOT APPLICABLE für diesen Checkpoint; bestehende Lizenz-Gates bleiben offen |
| Push / PR | IN_PROGRESS – neuer PR nach `main` autorisiert; aktueller Fix und Abschlussnachweise lokal |
| Merge | BLOCKED – nicht angefragt; CI-/Review-Gate bleibt ausstehend |
| E12-Implementierung | BLOCKED – E11-I-Integrationsgate noch nicht erreicht |

## Abschlusszustand und nächste Aktionen

E09/E10 sind in `main`; E11 ist auf dem E10-Branch und wartet auf die
Integration über einen separaten PR nach `main`. Der lokale Parserfix besteht
die vollständige Suite, ist aber noch nicht durch Remote-CI geprüft. E12 wurde
nicht begonnen und bleibt bis zum integrierten E11-PR und bestandenen
Integrationsgate gesperrt. Reale Modell-, Lizenz- und native Sichtabnahmen
bleiben unabhängig davon offene Gates.

1. Abschluss des E10-Branch-Push-Laufs und CI des neuen E11-PRs abwarten; Jobs
   pro Plattform differenziert bewerten.
2. E11-Bericht, Work Packages und Roadmap mit dem PR-Ergebnis aktualisieren.
3. E12 erst nach bestandenem Integrationsgate beginnen.
