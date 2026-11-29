# Auftrag VII – Delta-Audit & Ausgangsbaseline (VII-A)

**Datum:** 2026-11-29  
**Basis (`origin/main`):** `6084e89b858ad1bc8f518e01c8a79a414bfc8edb` (PR #31 gemergt, Main-CI `46231260092` 14/14)  
**Branch / Worktree:** `codex/application-integration-completion` · `/Users/shaye/.codex/worktrees/chess-and-chains-application-integration`  
**SQLite-Ausgangsschema:** V14 (`saved_positions` V12, `studies`/`study_games`/`study_nodes`/`study_analyses` V13, `repertoires`/`repertoire_edges` V14)  
**Testinventar:** 529 Tests (347 Headless, 171 GUI, 11 Pytest Figurensätze)  
**Glide Upstream (lesend geprüft):** `n05a-design/glide-to-do` `main` `e8eee5911bed6b76363b259a9f64296572e93014`, PR #201 `a5662506b91182d00697811366e12b955429a8f2` (System 1.98, Shell 0.11.0, Bento 0.4.0); Chess & Chains bleibt auf Shell 0.6.2 (13/13 Selftest).

| ID | Bisheriger Code / Beleg | Konkrete Lücke | Geplante Änderung | Test-ID | Ergebnis | Gate |
| --- | --- | --- | --- | --- | --- | --- |
| F25.1 | `ui/app.py`, `application/study_tools.py` | UI-Orchestrierung direkt in Widgets; kein gemeinsamer Command-Dispatcher | `application/commands.py` (`CommandId`, `CommandContext`, `CommandResult`, `ApplicationBus`) | `A25.1-01..05` | `OPEN` | VII-B |
| F25.2 | `GameView`, `TrainingSessionView`, `study_tools.py` | Kein konsolidiertes `DashboardView`, `StatusNotice`, `JobView` | `application/viewmodels.py` mit Statussemantik & Nenner-/None-Schutz | `A25.2-01..05` | `OPEN` | VII-B |
| F25.3 | `ui/app.py` Menüs/Dialoge | Keine typisierten `AppRoute`/`OpenIntent`-Modelle und Rückkehr-Guard | `application/navigation.py` (`AppRoute`, `OpenIntent`, `NavigationState`) | `A25.3-01..05` | `OPEN` | VII-C |
| F25.4 | `PositionLaunchRequest`, `ExerciseSource`, `TrainingCatalog` | Übergänge lose in Dialogen verdrahtet | Durchgängige Workflow-Handler & UI-Anbindung | `A25.4-01..05` | `OPEN` | VII-C |
| F25.5 | `Database.game_summaries`, `saved_positions`, `StudyRepository`, `RepertoireRepository` | Vier getrennte Listen ohne gemeinsame Query/Pagination | `application/library.py` (`UnifiedLibrary`) + `ui/library_dialog.py` | `A25.5-01..05` | `OPEN` | VII-C |
| F25.6 | Verstreute `except`-Blöcke in `ui/*.py` | Keine einheitliche `ErrorCategory`/`RecoveryAction`/Shutdown-Orchestrierung | `application/errors.py` (`ErrorCategory`, `AppErrorInfo`, `map_exception`) | `A25.6-01..05` | `OPEN` | VII-B |
| F25.7 | `application/study_tools.py`, `BENTO_INTEGRATION_READINESS.md` | Noch kein vollständiges F25.7-Adapter-Mapping für alle VII-DTOs | Neutrale Adapter-Projektionen & Consumer-Probe | `A25.7-01..05` | `OPEN` | VII-G |
| V-R1 | `TrainingChain.prerequisites`, `completed_training_chains()` | `save_training_chain` verlangt sofortige Öffnungsfähigkeit (`chain.open`) | Definition != Eligibility (`ChainEligibility`), DAG-Prüfung | `AVR1-01..05` | `OPEN` | VII-D |
| V-R2 | `save_training_checkpoint`, `AttemptStatus` | Kein expliziter transaktionaler Abbruch-/Neustart-Pfad | `abort_training_session` + `restart_training_chain` + `ChainSessionOutcome` | `AVR2-01..05` | `OPEN` | VII-D |
| V-R3 | `learning_analytics.py`, `adaptive_queue` | Keine vergleichbaren Quellen-/Ratingkohorten (`unrated`, Bänder) | `LearningFilter`, `CohortKey`, `cohort_weakness_profile` | `AVR3-01..06` | `OPEN` | VII-E |
| V-R4 | `training_chain_completions`, `compare_learning_periods` | Keine historischen Abschlusszählungen / erweiterten Zeitraumfilter | `ChainCompletionSummary`, `compare_learning_periods` + Abschlussprojektion | `AVR4-01..06` | `OPEN` | VII-E |
| V-R5 | `Database.edit_personal_exercise_details` | Bearbeitung nicht aus allen Sammlungs-/Bibliothekspfaden erreichbar | Einheitlicher `EDIT_METADATA`-Command & UI-Zugänge | `AVR5-01..04` | `OPEN` | VII-D |
| VI-R1 | `StudyAnnotation`, `StudyDialog`, `BoardCanvas` | `%cal`/`%csl` nur als Rohtext, kein strukturierter Overlay/Editor | `chess/annotations.py` (`ArrowMark`, `SquareMark`) + Board-Overlay + Editor | `AVI1-01..05` | `OPEN` | VII-F |
| VI-R2 | `StudyRepository.summaries`, `StudyGameSummary.tags` | Keine gezielte Partietag-/Metadatensuche ohne Vollbaumladung | `StudyRepository.search_games(...)` mit Tag-Filter & Pagination | `AVI2-01..04` | `OPEN` | VII-F |
| CORE-R | `chess/rules.py`, `mating.py`, `dead_positions.py`, `game/clock.py` | Gezielte Sonderfall- und Uhr-/Accessibility-Lücken prüfen | Verifizierte Sonderfall-Tests, Clock-/DST-/Standby-Checks | `ACORE-01..06` | `OPEN` | VII-F |
| F26.1 | `docs/roadmap/FUNCTIONAL_CORE.md` | Keine konsolidierte F01–F26 + VII-Produktabnahmematrix | `docs/qa/PRODUCT_ACCEPTANCE_MATRIX.md` | `A26.1-01..04` | `OPEN` | VII-H |
| F26.2 | `storage/database.py` (V14), `backup_bundle.py` | Additive Migration (falls benötigt) & Fault-Injection-Nachweise | V15 (falls nötig) + V1–V15-Upgrade/Restore/Fault-Tests | `A26.2-01..06` | `OPEN` | VII-G |
| F26.3 | `verify_connected_learning.py`, `verify_study_position_tools.py` | Keine übergreifende VII01–VII16 Offline-Abnahme | `scripts/verify_application_integration.py` (VII01–VII16 + V/VI) | `A26.3-01..04` | `OPEN` | VII-H |
| F26.4 | `scripts/ci_tests.py` (Windows 3.11 Reserve 10,432 s) | GUI-Suite nähert sich 270-s-Watchdog; kein Sharding | Deterministische GUI-Prozessgruppen + Performance-/Atlas-Messung | `A26.4-01..05` | `OPEN` | VII-G |
| F26.5 | `ROADMAP.md`, `FUNCTIONAL_CORE.md`, `ARCHITECTURE.md`, `DATA_CONTRACTS.md` | Historische Angaben zu aktualisieren | Konsolidierter SSOT + Abschlussbericht | `A26.5-01..04` | `OPEN` | VII-H |
| F26.6 | `BENTO_INTEGRATION_READINESS.md` | Kein vollständiges VIII-Übergabepaket | `docs/architecture/GLIDE_ECOSYSTEM_HANDOVER.md` + lokaler PR-Entwurf | `A26.6-01..04` | `OPEN` | VII-H |
