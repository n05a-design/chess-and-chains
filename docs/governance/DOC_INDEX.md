# Dokumentations-Index und SSOT-Pflegeregeln

`MANIFEST.md` definiert die autoritativen Dokumente. Dieser Index dient als Navigations-/Review-Liste für Agenten und Maintainer.

**V.0.4.1 · Aktueller Stand** [Agentenübergabe](../handover/AGENT_HANDOVER.md) · [Version und Pflege](GOVERNANCE.md#projektversion) · [Änderungsverlauf](../../CHANGELOG.md). **Frühere Bestandsaufnahmen:** [W00–W12-Konsolidierungsaudit](../reports/2026-12-04_W00-W12-consolidation-audit.md) · [R02-Abschlussbericht](../reports/2026-12-04_R02-resource-handover-closure.md) · [Dokumentations- und Ablageaudit](../reports/2026-11-21_W11-dokumentations-und-ablageaudit.md) · [Paketabgleich W00–W12](../reports/2026-11-21_W00-W12-paketabgleich.md)

**Einstieg:** [Start](../../START_HERE.md) · [Mastermanifest](../../MANIFEST.md) · [Agentenregeln](../../AGENTS.md) · [Maschinenmanifest](../../project-manifest.json). Die [GitHub-Einrichtung](../../GITHUB_SETUP.md) enthält zusätzlich die historische Neuanlage.

**Produkt:** `docs/product/PRODUCT_BRIEF.md` · `docs/product/MVP_CONTRACT.md` · `docs/product/FEATURE_BACKLOG.md`.

**Technik:** [Entwicklungsumgebung macOS/Windows](../development/DEVELOPMENT_SETUP.md) · `docs/architecture/ARCHITECTURE.md` · `DATA_CONTRACTS.md` · `UCI_CONTRACT.md` · `integrations/glide_shell/INTEGRATION_GATE.md` · [Glide-/Bento-Integration](../architecture/GLIDE_ECOSYSTEM_HANDOVER.md).

**Entscheiden:** `docs/questions/OPEN_QUESTIONS.md` · `docs/decisions/ADR_INDEX.md` · `docs/legal/LICENSE_STRATEGY.md`.

**Design & Marke:** `docs/design/DESIGN_SYSTEM_BRIEF.md` · [Assetregister](../design/ASSET_REGISTER.csv) · [Historische Designquellen](../../design/brand_exploration/README.md) · `docs/marketing/LAUNCH_COPY.md` · `references/inspiration/REFERENCE_BOARD.md`.

**Steuerung:** [Aktuelle Roadmap](../roadmap/ROADMAP.md) · [Work Packages](../roadmap/WORK_PACKAGES.md) · [Statusmodell](STATUS_MODEL.md) · [Governance](GOVERNANCE.md) · [Prompt-Aufträge](../../prompts/README.md) · [Nachweise](../reports/README.md) · [Übergabevorlage](AGENT_HANDOFF_TEMPLATE.md) · [Kanonische Agentenübergabe](../handover/AGENT_HANDOVER.md) · [Menschlicher Abnahmeplan](../handover/HUMAN_ACCEPTANCE_PLAN.md).

**Prüfen & veröffentlichen:** `docs/qa/TEST_PLAN.md` · `docs/release/RELEASE_STRATEGY.md` · `THIRD_PARTY_NOTICES.md`.

**Historische Arbeitsstände:** [OneDrive-Ablage und Prüfsummen](../archive/onedrive-2026-11-21/README.md) · [Einstiegsanleitung F0](../archive/f0-2026-11-19/START_HERE_F0.md).

**GitHub:** [Issue-Vorlagen](../../.github/ISSUE_TEMPLATE/) · [PR-Vorlage](../../.github/pull_request_template.md) · [CI-Workflow](../../.github/workflows/checks.yml).

Die [Glide-Entwicklungsregeln](../../GLIDE_DEVELOPMENT_CONTRACT.md),
die [Übernahmematrix](../architecture/GLIDE_ADOPTION_MATRIX.md) und der
[E07-B-Prüfbericht](../reports/2026-11-30_E07B-glide-integration.md) führen
Framework-Stand, Nachweise und offene Portierungen.

## Pflege nach Änderungen

Jeder PR hat mindestens Produkt-/Technik-/Lizenz-/Design-/Test-/Release-Auswirkungen als `keine` oder konkrete Pfade zu dokumentieren. Neue aktive Soll-Vorgaben nur in einer kanonischen Datei, übrige Dateien verlinken statt längere widersprüchliche Kopien anzulegen. Datierte Berichte halten den Stand ihrer Prüfung fest. Bei einer Änderung des aktiven Status die kanonische Datei aktualisieren und die Nachweise verlinken. Überholte Übergabesnapshots können über einen vollständigen Git-Commit archiviert werden, sobald offene Punkte und relevante Einstiegspfade übernommen sind. Agenten dürfen Statusentscheidungen nur mit dokumentiertem Owner-Beschluss übernehmen.

Datierte F0/N02-Berichte, ursprüngliche SVG-Studien und frühere Nachweise
behalten ihre Standnummern. Dokumente mit **PROPOSED** beschreiben den
Entscheidungsgegenstand. Die technische Quellversion gilt für Laufzeit und
aktuelle Übersichten, unabhängig von Dokumententwürfen und Dateiformaten.
