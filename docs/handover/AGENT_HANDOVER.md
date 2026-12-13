# Chess & Chains – Agentenübergabe

**Stand 13.12.2026 · Interner Entwicklungsstand V.0.4.1.** V.0.5.0 ist der
Zielmeilenstein. Für die Einrichtung gilt die [Entwicklungsanleitung](../development/DEVELOPMENT_SETUP.md).
Jede Sitzung beginnt mit `python3 scripts/dev_environment.py check`.

## Integrierter Stand

- `main` enthält PQ12 über [PR #101](https://github.com/n05a-design/chess-and-chains/pull/101)
  auf `bcbfb70b` mit [34/34 Main-CI-Jobs](https://github.com/n05a-design/chess-and-chains/actions/runs/49139501845).
- [PQ12](../reports/2026-12-13_V05-brand-consistency-product-candidate.md) dokumentiert den privaten macOS-Kandidaten aus
  `0e3b765` für die PQ12-Produktbasis. Der [PQ13-Nachweis](../reports/2026-12-13_V05-m2-readiness-host-compliance.md)
  führt die Windows-Dialogkorrektur, den ausstehenden M2-Pin
  `d10a92005e2e2c50…`, die isolierten Settings-Befunde und den Rückkehrpfad.
- Navigation und Einstellungen folgen [ADR-010](../decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md).
  Den aktiven Shell-/Bento-Pin führt das [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json).
- Aufgaben und Abhängigkeiten stehen in den [Work Packages](../roadmap/WORK_PACKAGES.md).
  [Berichtsindex](../reports/README.md) und [Änderungsverlauf](../../CHANGELOG.md)
  führen technische Nachweise und abgeschlossene Implementierungen.

## Nächste Schritte

1. M2-Pin freigeben lassen und S01/S03 gemäß PQ13 für E07B qualifizieren.
   Das nächste gemeinsame Paketpaar erst aus dem freigegebenen Produktstand
   erstellen. Der vollständige native Windows-x64-Offline-Installer bleibt
   ein Folgeschnitt. Der Technical Freeze ist offen.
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
