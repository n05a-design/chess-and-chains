# Chess & Chains – Agentenübergabe

**Stand 13.12.2026 · Interner Entwicklungsstand V.0.4.1.** V.0.5.0 ist der
Zielmeilenstein. Für die Einrichtung gilt die [Entwicklungsanleitung](../development/DEVELOPMENT_SETUP.md).
Jede Sitzung beginnt mit `python3 scripts/dev_environment.py check`.

## Integrierter Stand

- GitHub-`main` enthält [PR #96](https://github.com/n05a-design/chess-and-chains/pull/96)
  auf `daaf84d643e94dea79342dc80ae549d019713cfc`.
  Der [Post-Merge-Lauf](https://github.com/n05a-design/chess-and-chains/actions/runs/49104650306)
  bestand 34/34. Der [PQ08-Bericht](../reports/2026-12-13_V05-final-technical-acceptance.md)
  führt den installierten Windows-Nachweis, die Parität mit dem macOS-Korrekturkandidaten
  und die offenen Plattformprüfungen. Beide Pakete enthalten den Opening-Brettfix.
- Navigation und Einstellungen folgen [ADR-010](../decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md).
  Den aktiven Shell-/Bento-Pin führt das [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json).
- Aufgaben und Abhängigkeiten stehen in den [Work Packages](../roadmap/WORK_PACKAGES.md).
  [Berichtsindex](../reports/README.md) und [Änderungsverlauf](../../CHANGELOG.md)
  führen technische Nachweise und abgeschlossene Implementierungen.

## Nächste Schritte

1. Auf Apple Silicon den installierten Analysebericht aus der Bibliothek,
   abweichende Puzzle-Filter und Theme-Vorschau mit Rollback abschließen.
   Der PQ08-Bericht führt den ausführbaren Folgeauftrag. Die aktuellen
   Kandidaten und SHA-256 stehen im Abnahmeplan.
2. Den [persönlichen Abnahmeplan](HUMAN_ACCEPTANCE_PLAN.md) je Plattform
   durchführen. Physisch getrennten Offlinelauf, DPI und Screenreader belegen.
3. Konkrete Lieferinventare, Corresponding Source, Lizenzfreigabe,
   Signierung, Notarisierung und öffentliche Erstfreigabe nach der
   [Lizenzstrategie](../legal/LICENSE_STRATEGY.md) und dem
   [Distributionsvertrag](../decisions/ADR-006_DISTRIBUTION.md) klären.
4. Die Ablagemigration nach [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md)
   mit nachgewiesenen Sicherungen fortsetzen. Die private Projektkopie führt
   die Artefakte unter `.integration-handover/INDEX.md`. Lokale Integrität,
   optionalen unabhängigen Cloudabruf und GitHub-Persistenz gemäß [Statusmodell](../governance/STATUS_MODEL.md) belegen.

## Logo V.03 · Übergabe (09.12.2026)

Die drei neuen Chess-&-Chains-Master sind in der [Logo-Referenz](../../design/01_Logo/README.md)
dokumentiert. **Offener Folgeauftrag:** Chess-&-Chains-Kataloglogo und PNG-Fallback
in **Glide und STEPS** aus V.03-03 übernehmen. Der Logo-Vertrag nennt den
Austauschpfad und die Framework-Grenze.

## Historische Übergaben

Die [Übergabechronik bis einschließlich PR #95](https://github.com/n05a-design/chess-and-chains/blob/424f5553a65c739729d65fb507d8df4898e27639/docs/handover/AGENT_HANDOVER.md)
liegt unverändert in Git. Sie enthält frühere Branchstände, CI-Läufe,
Ressourcenprüfsummen und die ursprünglichen Übergaben zu D110, E2–E4 und
P1.4-B/C. Für die Fortsetzung gelten die Schritte oben.
