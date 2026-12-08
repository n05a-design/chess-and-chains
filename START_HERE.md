# Chess & Chains – Einstieg

**V.0.4.1 · Stand 08.12.2026 · Unveröffentlichter Entwicklungsprototyp.**
Das Repository `n05a-design/chess-and-chains` besteht seit dem 20.11.2026.
Gearbeitet wird über Branches und Pull Requests gegen `main`.

## In fünf Minuten startklar

Klon außerhalb von OneDrive/iCloud anlegen (`~/Developer/chess-and-chains`
bzw. `C:\dev\chess-and-chains`), dann:

```bash
python3 scripts/dev_environment.py setup   # .venv + editierbares Paket + pytest
python3 scripts/dev_environment.py check   # Diagnose, ändert nichts
.venv/bin/python -m chess_and_chains       # Windows: .venv\Scripts\python
```

Voraussetzung ist Python 3.11–3.14 mit Tk. Die vollständige Anleitung für
macOS und Windows mit Prüfbefehlen, Offline-Ressourcen und nativen Builds
steht in der [Entwicklungsumgebung](docs/development/DEVELOPMENT_SETUP.md).
Ohne Installation genügt `PYTHONPATH=src`.

## Lesepfad

| Wer | Zuerst lesen | Danach |
| --- | --- | --- |
| Inhaber | [Roadmap](docs/roadmap/ROADMAP.md) mit den nächsten Entscheidungen | [Offene Fragen](docs/questions/OPEN_QUESTIONS.md), [ADR-Index](docs/decisions/ADR_INDEX.md) |
| Entwicklung | [Entwicklungsumgebung](docs/development/DEVELOPMENT_SETUP.md), [README](README.de.md), [Architektur](docs/architecture/ARCHITECTURE.md) | [Datenverträge](docs/architecture/DATA_CONTRACTS.md), [Testplan](docs/qa/TEST_PLAN.md) |
| KI-Agenten | [AGENTS.md](AGENTS.md), [Agentenübergabe](docs/handover/AGENT_HANDOVER.md), [Mastermanifest](MANIFEST.md) | [Work Packages](docs/roadmap/WORK_PACKAGES.md), [Statusmodell](docs/governance/STATUS_MODEL.md), [Übergabevorlage](docs/governance/AGENT_HANDOFF_TEMPLATE.md) |
| Design | [Designsystem](docs/design/DESIGN_SYSTEM_BRIEF.md) | [Assetregister](docs/design/ASSET_REGISTER.csv), [Brett-Lieferformate](assets/boards/source/README.md) |

Alle Dokumente mit Zuständigkeit stehen im [Dokumentationsindex](docs/governance/DOC_INDEX.md).
Prüfnachweise liegen unter [docs/reports](docs/reports/README.md).

## Arbeitsablauf

1. Der [Glide-Entwicklungsvertrag](GLIDE_DEVELOPMENT_CONTRACT.md) gilt für neue Aufträge.
   Den Masterprogramm-Stand des E07-B-Branches vor einer Abzweigung prüfen.
   Vor Änderungen `git fetch origin` ausführen und von aktuellem
   `origin/main` abzweigen. Lokale Branches und der OneDrive-Ordner
   gleichen sich **nicht** automatisch mit GitHub ab.
2. Arbeitspaket (W00–W12) und Gate in den [Work Packages](docs/roadmap/WORK_PACKAGES.md)
   nachschlagen. Owner-Entscheidungen nie selbst setzen.
3. Code, Tests und Dokumentation im selben PR ändern. Die
   [Pflege-Matrix](docs/governance/GOVERNANCE.md#pflege-matrix) sagt, welche
   Dateien mitzuziehen sind.
4. Nachweis unter `docs/reports/JJJJ-MM-TT_Wxx-kurz.md` ablegen und im
   [Berichtsindex](docs/reports/README.md) verlinken.
5. Push und PR nur mit Auftrag im Chat, Merge nur auf ausdrückliche
   Anweisung des Inhabers ([Q-019](docs/questions/OPEN_QUESTIONS.md)).

## Statuskennzeichnung

`PROPOSED` = Arbeitsrichtung, `DECIDED`/`ACCEPTED` = nur durch den Inhaber,
`IMPLEMENTED` = Code vorhanden, `TESTED` = mit Befehl, Umgebung und Exitcode
belegt, `BLOCKED` = wartet auf eine Entscheidung. Einzelheiten im
[Statusmodell](docs/governance/STATUS_MODEL.md). Owner-Entscheidungen führen OWNER APPROVED, IMPLEMENTED, TESTED,
INTEGRATED, visuelle Abnahme, native Produktabnahme und rechtliche
Vertriebsfreigabe getrennt.

## Lokale Ablage und OneDrive

Jeder Rechner hat einen eigenen Git-Klon außerhalb von Sync-Ordnern; der
Abgleich läuft nur über GitHub. Ein `.git` wird nie über OneDrive zwischen
Rechnern geteilt, weil das Konfliktkopien, Moduswechsel und CRLF-Drift
erzeugt. OneDrive bleibt die physische Ablage für Ressourcen, Übergaben und
Archive und wird nicht auf Artwork reduziert. Das gemeinsame OneDrive-`.git`
wird nach [ADR-009](docs/decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md) (Q-025,
entschieden 07.12.2026) erst nach geprüfter Sicherung stillgelegt; die
Migration ist noch nicht erfolgt. Bestehende OneDrive-Checkouts nicht löschen. Regeln und Umzug:
[Entwicklungsumgebung](docs/development/DEVELOPMENT_SETUP.md#1-grundregeln-für-die-ablage) ·
[Dokumentations- und Ablageaudit](docs/reports/2026-11-21_W11-dokumentations-und-ablageaudit.md).
Abgeschlossene übergaberelevante Arbeiten gelten erst nach GitHub-Persistenz,
geprüfter OneDrive-Sicherung und dokumentiertem Synchronisierungsstatus als
`HANDOVER_READY` ([Statusmodell](docs/governance/STATUS_MODEL.md#übergabe--und-persistenzstufen-seit-08122026)).

Die ursprüngliche ZIP-Anleitung zur Neuanlage (F0) ist
[archiviert](docs/archive/f0-2026-11-19/START_HERE_F0.md).
