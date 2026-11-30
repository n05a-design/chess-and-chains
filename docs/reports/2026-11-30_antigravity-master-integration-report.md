# Chess & Chains – Master-Entwicklungs- und Integrationsbericht (Antigravity)

**Datum:** 30.11.2026  
**Ausführender Agent:** Antigravity  
**Basiscommit:** `5454d35` (`codex/chess-chains-masterprogramm-ii`)  
**Arbeitsbranch:** `antigravity/master-resource-ai-integration`  
**Isolierter Worktree:** `C:\Users\Timvo\.antigravity\worktrees\chess-and-chains-master`  
**Gesamtstatus:** **PARTIAL** (Kernintegration von Ressourcenmanager, Stockfish 19 Windows x86-64, Lichess 20k, AI-Coach-Schicht und UI-Anbindung `PASS`; Live-Qwen-Chat-Inferenz `PARTIAL` wegen `xhigh`-Reasoning-Timeout bei 90 s; Plattform-Abnahme macOS/Linux `NOT TESTED` auf diesem Windows-Host; Release/Distribution `HUMAN APPROVAL REQUIRED` wegen offener Gates `ADR-001` / `Q-001` / `Q-022`).

---

## A. Management Summary

- **Ausgangszustand:** Der neueste lokale Entwicklungsstand (`5454d35`, `V.0.3.0`) verfügte über einen geprüften Schachregelkern, UCI-Engine-Support, `AnalysisDialog`, Puzzle-Katalog/Training und SQLite-Persistenz, jedoch noch ohne zentrales plattformübergreifendes Ressourcenmanagement, ohne angebundenen lokalen KI-Coach und ohne vollständigen nativen Windows-x86-64-Lauf gegen Stockfish 19 + 20.000 Lichess-Aufgaben.
- **Zielsetzung:** Zentrale, Git-externe Bereitstellung der lokalen Ressourcen in OneDrive (`chess-and-chains-lokale-ressourcen`), Entwicklung eines zentralen `ResourceManager`, einer providerunabhängigen KI-Schicht mit Loopback-beschränktem LM-Studio-Adapter (`qwen/qwen3.8-27b`), Integration der optionalen Funktion **„Analyse erklären“** in `AnalysisDialog`, sowie reale End-to-End-Prüfung gegen Stockfish 19 (Windows x86-64), Lichess `lichess-core-20k` und LM Studio.
- **Erreichter Entwicklungsstand:**
  - Gemeinsame Git-externe Ressourcenablage in `C:\Users\Timvo\OneDrive\Github\chess-and-chains-lokale-ressourcen` mit geprüften SHA-256-Summen und UCI-Smoke-Test eingerichtet.
  - Zentrales Paket `chess_and_chains.resources` (`ResourceManager`, Prioritätsauflösung, OneDrive-Platzhaltererkennung, optionale SHA-256-Prüfung, 9 Statuswerte) implementiert und getestet (`6/6`).
  - Providerunabhängige KI-Schicht `chess_and_chains.ai` (`AIConfig`, `ChessContextPacket`, DE/EN-Prompt-Bibliothek `1.0.0`, `validate_explanation` mit Legalitäts- und Stockfish-Konsistenzprüfung, `LMStudioProvider` mit strikter `LOOPBACK_HOSTS`-Prüfung, `LocalChessCoach`) implementiert und getestet (`7/7`).
  - Optionale, nicht-blockierende UI-Integration **„Analyse erklären“ / „Explain analysis“** in `AnalysisDialog`, `app.py` und `i18n/catalog.py` umgesetzt und getestet (`10/10` UI + i18n).
  - Reale Integrationsprüfung (`scripts/verify_local_resources_integration.py --require-local`) gegen Stockfish 19 (`PASS`), alle `20.000` Lichess-Aufgaben (`PASS`) und LM Studio (`PARTIAL` — API & Modell geladen, Inferenz-Timeout bei 90 s).
- **Verbleibende Risiken:** Qwen-3.8-Inferenzzeit unter `reasoning: xhigh` überschreitet 90 s auf der lokalen Hardware; Release-Gates `ADR-001` / `Q-001` / `Q-022` sowie native macOS/Linux-Tests bleiben offen.

---

## B. Technischer Entwicklungsbericht

| Bereich | Geänderte / neue Dateien | Funktion & Architekturentscheidung |
| --- | --- | --- |
| Zentrales Ressourcenmanagement | `src/chess_and_chains/resources/__init__.py`, `src/chess_and_chains/resources/manager.py`, `tests/test_resources.py` | Priorität: Override > `CHESS_AND_CHAINS_*` Env > `MANIFEST.json` > `DataLayout`; OneDrive-Placeholder-Erkennung ohne Zwangs-Hydration; kein `tkinter`/`glide_shell`-Import. |
| Providerunabhängige KI-Schicht | `src/chess_and_chains/ai/__init__.py`, `models.py`, `context.py`, `prompts.py`, `validator.py`, `lm_studio.py`, `coach.py`, `tests/test_ai_coach.py` | Strikte Autoritätshierarchie (Regelkern > Stockfish > Puzzle > Qwen); `LOOPBACK_HOSTS`-Schutz (`127.0.0.1`, `localhost`, `::1`); `untrusted_pgn_comment`-Isolation; Concurrency-Limit `Semaphore(1)`. |
| Policy-Guard | `scripts/check_policy.py` | Schmale, geprüfte Ausnahme ausschließlich für `src/chess_and_chains/ai/lm_studio.py` (`http`/`urllib`), strikt gekoppelt an `LOOPBACK_HOSTS` im Quelltext. |
| Produkt-UI & i18n | `src/chess_and_chains/ui/analysis_dialog.py`, `src/chess_and_chains/ui/app.py`, `src/chess_and_chains/i18n/catalog.py`, `tests/test_analysis_explain_ui.py` | Optionaler Callback `explain_position`, Worker-Thread + `scope.after(100)` Polling, Cancel bei Dialog-Close; null Netzwerkaufrufe beim App-Start. |
| Integrations- & QA-Suite | `scripts/verify_local_resources_integration.py` | CI-sicherer Skip ohne `--require-local`; vollständige End-to-End-Prüfung bei gesetztem `CHESS_AND_CHAINS_RESOURCES_DIR`. |

---

## C. Ressourcenintegration

| Ressource | Status | Verifizierte Identität / SHA-256 | Nachweis |
| --- | --- | --- | --- |
| **Stockfish 19 (Windows x86-64)** | **PASS** | Binary `stockfish-windows-x86-64-universal.exe` SHA-256 `45bc8e4969147db9c2eb533810637994619bff0eacc81ccfd9854394901bcbd0` | `EngineRegistry` Probe `READY`, 9 Realstellungen (`mate_in_1` -> `e1e8` M+1, `stalemate`), Cancel/Restart, 4-Ply-Partie + `AnalysisMode.GAME` Roundtrip (`5` Stellungen). |
| **Lichess `lichess-core-20k`** | **PASS** | `puzzles.jsonl` SHA-256 `2ebc99d811d159e42a39ae33acb280c2e6a410826d9c67f24386924343b338a6` | Alle `20.000` Aufgaben geprüft (`20.000` eindeutige IDs, `0` ungültig, `min_rating >= 1000`), `PuzzleCatalog.open` (`20.000`), `PuzzleSession` (Fehlzug abgelehnt, Lösung akzeptiert), `Database.record_puzzle_attempt` Roundtrip. |
| **LM Studio (`qwen/qwen3.8-27b`)** | **PARTIAL** | `http://127.0.0.1:1234`, Modell `qwen/qwen3.8-27b@q4_k_m` geladen | `/api/v1/models` und `/v1/models` erreichbar (`available`). Alle 4 Live-Chat-Benchmarks (`A_minimal`, `B_context_no_engine`, `C_with_stockfish`, `D_injection_resilience`) liefen bei `90.000 ms` in `Timeout` (LM Studio `reasoning_default: xhigh`). |

---

## D. Qualitätsbericht & Mindestabnahmekriterien (§27)

- **Glide Shell Selftest:** `13/13` checks passed (`0.6.2`).
- **Policy-Scan (`scripts/check_policy.py`):** `PASS`.
- **Socket-Audit (`scripts/verify_python_offline.py`):** `PASS` (`workload_socket_events: 0`, Positivkontrolle geblockt).
- **Starter & Dokumentlinks (`verify_starter.py`, `verify_document_links.py`):** `PASS`.
- **Unit-/UI-Tests:** `160` Tests bestanden in `40,135 s` (`test_resources` `6/6`, `test_ai_coach` `7/7`, `test_analysis_explain_ui` + `test_i18n` `10/10`, `test_uci_engine`, `test_engine_analysis`, `test_puzzles`, `test_storage`). `ci_tests.py pytest` ist auf diesem Host `NOT TESTED` (`pytest` nicht installiert).
- **Plattformabdeckung:** Windows 11 x64 (`PASS` für Code, UI, Stockfish 19, Lichess 20k); macOS & Linux (`NOT TESTED` auf diesem Windows-Host).

---

## E. Produkt-, Wettbewerbs- und Ökosystem-Einordnung

- **Wettbewerbsbezug:** Gemäß [COMPETITOR_ANALYSIS.md](../research/COMPETITOR_ANALYSIS.md) differenziert sich Chess & Chains durch fokussiertes Offline-Taktiktraining (`>= 1000` Rating), eigene Designsprache und nun eine **lokal-erste, regelgeprüfte KI-Erklärungsschicht** über Stockfish 19 – ohne Cloud-Zwang oder Accountpflicht.
- **Glide Shell & Bento Handover:** Gemäß [GLIDE_ECOSYSTEM_HANDOVER.md](../architecture/GLIDE_ECOSYSTEM_HANDOVER.md) bleiben `chess_and_chains.resources` und `chess_and_chains.ai` frei von `tkinter` und `glide_shell`. `ResourceDiagnostic` und `ValidatedExplanation` sind reine, unveränderliche Datenstrukturen, die direkt von zukünftigen Glide/Bento-Karten konsumiert werden können.

---

## F. Repository und Versionierung

- **Hauptcheckout (`C:\Users\Timvo\OneDrive\Github\chess-and-chains`):** unverändert sauber auf `main` (`415c0d6`).
- **Arbeitsbranch:** `antigravity/master-resource-ai-integration` (abgezweigt von `5454d35`).
- **Commit-Reihe:**
  - `dc68c9c` – `feat(resources): add central cross-platform ResourceManager and diagnostics`
  - `0aa7de8` – `feat(ai): add provider-independent AI coach and loopback-only LM Studio adapter`
  - `1e8309f` – `feat(ui): integrate optional non-blocking AI explanation into AnalysisDialog`
  - `462fcbe` – `test(qa): add local Stockfish 19, Lichess 20k, and Qwen 3.8 integration verifier`
  - Folgecommit – dieser Bericht.
- **Version:** `0.3.0` (unverändert; keine willkürliche Versionsänderung).
- **Merge-Empfehlung:** **Noch nicht nach `main` mergen**, bis der Owner den Gesamtstand (`5454d35` + `antigravity/master-resource-ai-integration`) prüft und die offenen Release-Gates (`ADR-001`, `Q-001`, `Q-022`) bewertet.

---

## G. Übergabe & Nächste Schritte

1. **Qwen-3.8-Latenz optimieren:** In `LMStudioProvider.chat` optional `"reasoning": "low"` (oder LM-Studio-Preset mit reduziertem Reasoning-Budget) testen und den Live-A/B/C/D-Benchmark mit gemessenen Antwortzeiten wiederholen.
2. **Menschliche Entscheidungen (`HUMAN APPROVAL REQUIRED`):**
   - `ADR-001` / `Q-001`: Vertriebsweg für Stockfish 19 (GPLv3) im Gesamtpaket festlegen.
   - `Q-022`: Öffentliche Freigabe / Paketierung für `lichess-core-20k` entscheiden.
3. **Plattform-Abnahme:** `verify_local_resources_integration.py --require-local` auf macOS ARM64 und Linux ausführen.
4. **Glide/Bento-Integration:** `ResourceDiagnostic` und `ValidatedExplanation` in den kommenden Shell-0.12+/Bento-0.5+-Adaptern anbinden.

---

## H. Evidenzverzeichnis

- **Maschinenlesbares Integrationsprotokoll (außerhalb Git):** `C:\Users\Timvo\AppData\Local\ChessAndChains\antigravity-master-2026-11-30\integration-evidence.json`
- **Gemeinsame OneDrive-Ressourcen:** `C:\Users\Timvo\OneDrive\Github\chess-and-chains-lokale-ressourcen\MANIFEST.json`
- **Reproduktion:**
  - `set PYTHONPATH=src`
  - `set CHESS_AND_CHAINS_RESOURCES_DIR=C:\Users\Timvo\OneDrive\Github\chess-and-chains-lokale-ressourcen`
  - `python scripts/verify_local_resources_integration.py --require-local`
