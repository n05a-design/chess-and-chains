# E11 – Local Chess Coach

**Datum:** 2026-12-01
**Branch:** `feat/e11-local-chess-coach`
**Basis:** `8697a7982e32a3910c5c596484448848c14a41a7`
**Abhängigkeit:** E10 `feat/e10-analysis-studio`; E09-Commit `78345c2`
**Origin Main:** `b0d063a8eab7cd09919e4011ebadd5fd9e38b8f2`
**Status:** IMPLEMENTED / LOCALLY TESTED

## Implementierungsumfang

- Deaktivierter Coach als Standard; keine Provideranfrage ohne explizite Aktivierung oder Abfrage.
- Strikte Validierung strukturierter Modellantworten, mit Ablehnung unstrukturierter,
  mehrdeutiger, gedoppelter, falscher oder übersetzter Daten.
- Loopback-only-LM-Studio-Verbindung mit gepinnter Auflösung, Redirect-/URL-Schutz,
  Antwortgrößenlimit und Timeoutprofilen.
- Context-bound Coach-Inspector im Analysis Studio, kanonischer Glide-TaskQueue,
  Stale-Result-Verwerfung und Dialogschließung.
- Puzzle-Lösungserklärung erst nach gelöster oder ausdrücklich aufgehobener Aufgabe
  mit hinterlegter, schrittweise geprüfter Lösungsfolge.
- Deterministische Offline-Zusammenfassung und 32-Einträge-Sitzungscache.

## E11-Nachweismatrix

| ID | Szenario | Nachweis | Status |
| --- | --- | --- | --- |
| E11-01 | Deaktiviert | `test_coach_disabled_and_offline_fallback` | LOCAL TESTED |
| E11-02 | Deaktiviert erzeugt keine Anfrage | `test_default_configuration_is_opt_in_and_does_not_call_provider` | LOCAL TESTED |
| E11-03 | Nicht lokaler Endpoint abgelehnt | `test_non_loopback_urls_rejected`, `test_security_rejects_userinfo_and_bad_ports` | LOCAL TESTED |
| E11-04 | Lokale Verbindung prüfbar | Setup-Dialog und Provider-Health; fixture-/UI-Ausführung | IMPLEMENTED / NOT REAL-MODEL TESTED |
| E11-05 | Verfügbare Modelle auswählbar | Setup-Dialog `list_models`; LM-Studio-Fixtures | IMPLEMENTED / NOT REAL-MODEL TESTED |
| E11-06 | Fehlendes Modell | `AIStatus.MODEL_NOT_LOADED`, deterministischer Fallback | LOCAL TESTED |
| E11-07 | Gültige strukturierte Erklärung | `test_coach_end_to_end_with_fake_provider` | LOCAL TESTED |
| E11-08 | Ungültiges JSON | `test_unstructured_and_ambiguous_json_are_rejected_without_raw_text` | LOCAL TESTED |
| E11-09 | Falsche Typen | `test_schema_rejects_unknown_nested_and_wrong_typed_values` | LOCAL TESTED |
| E11-10 | Illegale Zugreferenzen | `test_illegal_moves_are_blocked_and_legal_moves_kept` | LOCAL TESTED |
| E11-11 | Mehrzügige Variante | `test_move_references_can_be_validated_along_engine_pv_and_history` | LOCAL TESTED |
| E11-12 | Widersprüchliche Scores | `test_stockfish_mate_contradiction_flagged` plus Score-Validator | LOCAL TESTED |
| E11-13 | Matt ohne Quelle | `test_stockfish_mate_contradiction_flagged` | LOCAL TESTED |
| E11-14 | Prompt Injection | `test_prompt_injection_contained_in_context` | LOCAL TESTED |
| E11-15 | Stellungswechsel verwirft Resultat | AnalysisStudio-Generation/Cancel; Puzzle-/Context-Identity | IMPLEMENTED / LOCAL GUI COVERAGE PARTIAL |
| E11-16 | Dialogschließung | TaskQueue owner destroy/cancel and `_on_destroy` | LOCAL TESTED for existing analysis flow |
| E11-17 | Erklärungsebenen | Settings-Choices und Prompt-Test | LOCAL TESTED |
| E11-18 | DE/EN | i18n catalogue parity plus coach templates | LOCAL TESTED |
| E11-19 | Puzzle-Hinweisgrade | bestehende deterministische `_puzzle_hint`-Stufen; neue KI-Hinweise werden nicht freigegeben | LOCAL TESTED |
| E11-20 | Abgeschlossene Aufgabe erklärbar | `test_completed_puzzle_explanation_uses_verified_line_without_provider_when_disabled` | LOCAL TESTED |
| E11-21 | Deterministischer Fallback | `test_deterministic_fallback_is_distinct_and_uses_only_available_facts` | LOCAL TESTED |
| E11-22 | Keine Datenmutation | Puzzle-/Analysis-Context copy and existing replay tests | LOCAL TESTED |
| E11-23 | Cache-Kontextwechsel | `test_session_cache_is_bounded_and_context_identity_changes_key` | LOCAL TESTED |
| E11-24 | E09/E10-Funktionsschutz | 620-test local complete suite | LOCAL TESTED |
| E11-25 | Keine externen Verbindungen | loopback/provider tests and policy check | LOCAL TESTED |

## Ausführte Befehle

| Befehl | Ergebnis |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest tests.test_ai_coach tests.test_analysis_explain_ui -v` | 23 Tests, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_app_integration.PuzzleUiTests.test_completed_puzzle_explanation_uses_verified_line_without_provider_when_disabled -v` | 1 Test, Exit 0 |
| `PYTHONPATH=src python3 -m unittest tests.test_i18n tests.test_ai_coach tests.test_analysis_explain_ui -v` | 31 Tests, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | 620 Tests, 169.128 s, Exit 0 |
| `python3 -m compileall -q src app scripts tests` | Exit 0 |
| `git diff --check` | Exit 0 |
| `cd src && python3 -m glide_shell.selftest` | 16/16, Exit 0 |
| `cd src && python3 -O -m glide_shell.selftest` | 16/16, Exit 0 |
| `python3 -B -m glide_bento.selftest` | 16/16, Exit 0 |
| `python3 scripts/verify_starter.py` | PASS |
| `python3 scripts/verify_document_links.py` | PASS |
| `python3 scripts/check_policy.py` | PASS after loopback socket allowlist correction |
| `python3 -B scripts/verify_glide_integration.py` | PASS |
| `PYTHONPATH=src python3 -m chess_and_chains --version` | V.0.4.0, Exit 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --headless-check` | Available prototype, Exit 0 |

## Offene Gates

- **Reales LM-Studio-Modell:** BLOCKED/NOT TESTED. LM Studio/LMS-App war auf dem
  Entwicklungsrechner nicht verfügbar.
- **Remote-CI:** Der Main-CI-Lauf `46690050432` auf `b0d063a8` ist ein
  historischer, inzwischen durch E09-Follow-up adressierter GUI-Fehler. Die
  E11-Feature-Matrix von PR #37 bestand, aber dessen Ziel war E10 und nicht
  `main`. PR #39 wurde inzwischen nach `main` geöffnet; seine vollständige
  Plattform-CI läuft noch.
- **Native Sicht-/Tastatur-/Themeprüfung:** nicht als reale Plattformabnahme
  ausgeführt; keine Screenshots oder UI-Behauptungen als Ersatz.
- **Live-Provider-Fixture:** Implementierung ist fixture-/loopback-abgedeckt,
  aber kein reales Providermodell wurde kontaktiert.

## Änderungen

Zentrale Implementationen liegen in `src/chess_and_chains/ai/`, Settings,
Analysis-Inspector, Puzzle-UI, i18n und den korrespondierenden Tests. Keine
Frameworkverwalteten Shell-/Bento-Dateien wurden manuell geändert.

## Nachtrag – 2026-12-02

Nach Merge der PRs #36–#38 wurde festgestellt, dass PR #37 E11 in den
E10-Branch, nicht in `main`, integriert hatte. Der verbliebene
`feat/e10-analysis-studio`-Branch enthält daher E10 und E11; E11 ist nicht
Bestandteil von `origin/main` (`ab9d6df`).

Eine fehlerhafte OpenAI-kompatible Antwortstruktur konnte beim Lesen der
Providerantwort eine Exception auslösen. Commit `ca1be9f` behandelt ungültige
Antwortformen als `AIStatus.ERROR` und verwirft nicht verwendbare
Token-Metadaten. Der Test `test_malformed_openai_response_returns_provider_error`
deckt fehlerhafte Strukturen ab.

Die aktualisierte lokale Regression auf macOS 27.2.1 / Python 3.14.5 bestand:

| Exakter Befehl | Ergebnis |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest tests.test_ai_coach -v` | PASS, 21 Tests, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | PASS, 621 Tests, 165.658 s, Exit 0 |

Der GitHub-Checks-Lauf `46823691211` auf Branch-Head `71373b3` wurde abgebrochen
und ging dem lokalen Fix voraus. PR #39 gegen `main` ist geöffnet; seine
Remote-CI war beim letzten Abruf noch teilweise queued/in progress. Der
Providerfix `ca1be9f` ist damit noch nicht vollständig remote validiert.
Reales Modell, native Sichtabnahme und separate Lizenz-/Release-Gates bleiben
offen.
