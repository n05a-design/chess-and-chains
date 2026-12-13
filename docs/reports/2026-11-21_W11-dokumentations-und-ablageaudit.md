# W11 – Dokumentations- und Ablageaudit

## Nachprüfung und Bereinigung am 13.12.2026

**Basis:** GitHub-`main` `424f5553a65c739729d65fb507d8df4898e27639`
nach PR #95. `git ls-remote --heads origin` zeigte ausschließlich `main`.
`gh pr list --state all` ergab 92 gemergte, drei geschlossene und null offene
PRs. Der [Post-Merge-Lauf](https://github.com/n05a-design/chess-and-chains/actions/runs/49049103510)
bestand 34/34 Jobs. Der lokale Entwicklungsklon lag 115, der lokale
OneDrive-Main 104 Commits zurück, jeweils ohne eigene Main-Commits.
Der freie Main-Branch im Entwicklungsklon wurde per Fast-Forward auf
den GitHub-Stand aktualisiert. Der OneDrive-Main bleibt Teil des ADR-009-Altbestands.

| Kategorie | Befund und Maßnahme |
| --- | --- |
| AKTIV | 1.092 versionierte Dateien der GitHub-Basis per SHA-256 abgeglichen. 53 Gleichheitsgruppen mit 115 Pfaden. Getrennte Eigentümer-Master, Runtime-Exporte, Paketquellen und werkzeuggebundene Skill-Pfade bleiben wegen ihrer jeweiligen Rolle erhalten. |
| AKTUALISIEREN / KONSOLIDIEREN | Manifest, Einstieg, Roadmap, Paketmatrix und Architektur verweisen für Integration auf die Agentenübergabe und für Pins auf das Integrationsmanifest. Der Setup-Leitfaden beschreibt den integrierten Offline-Build. Der PQ06/PQ07-Bericht weist den Sprachfix als integriert aus. |
| ARCHIVIEREN | Frühere Agentenübergabe über den vollständigen Git-Commit der Basis archiviert. Aktiver Einstieg von 310 auf 49 Zeilen gekürzt. Dokumentationsindex regelt Verweise auf archivierte Übergaben. |
| LÖSCHEN | Überzählige Kopie des V.02-Maßprüfbogens in `design/brand_exploration/` (32.504 B) entfernt. Keine Referenz auf diesen Ablagepfad in den versionierten Dateien. Kanonischer Design-Master und Assetregister bleiben erhalten, SHA-256 `e0a6733c3420393bb72436c12ea9618d7d44c9d8f6a0137036d92908c33c3d65`. |
| LÖSCHEN | Detached-Worktree `chess-d110-abnahme` auf `2e7e7aa7b8d2a71b01620e68bd23abb684ab6672` nach Ancestry- und Statusprüfung entfernt. Entfernt wurden 988 versionierte Arbeitsbaumdateien (46.850.894 B laut Git-Baum) und 72 reproduzierbare Bytecode-Dateien (1.475.505 B). Die Werte sind logische Dateigrößen. Lokalen Branch `feat/v05-dashboard-finalization-e1-e5` auf `1ee9a92429cdbdb54749e30d8ee170216eb8fd23` nach Ancestry- und Worktree-Prüfung gelöscht. Beide Spitzen sind über `main` erreichbar. |
| GESCHÜTZT | OneDrive-Baum per Verzeichnislauf inventarisiert (9.276 Datei- und 1.540 Verzeichniseinträge einschließlich versteckter Ablagen). Eine spätere Metadatenprobe fand 17 OneDrive-Platzhalter. Der SHA-256-Abgleich lesbarer gleich großer Dateikandidaten ohne Git-Metadaten, virtuelle Umgebung und Toolcaches ergab 1.188 Gleichheitsgruppen mit 4.045 Pfaden und null Lesefehlern. Gleiche Bytes kommen unter anderem in Ressourcen, Staging, Übergaben und Fremd-Referenzfixtures vor. Auf `e6db8bc0` entsprechen 77 Git-Änderungsmeldungen Zeilenenden und Dateimodi. Vier ungetrackte Design-Dateien, Stashes, private Übergaben, Build-Ressourcen und weitere lokale Arbeitsstände bleiben erhalten. Projektbezogene lokale Klone und Worktrees wurden zusätzlich über Git-Status und erreichbare Spitzen abgeglichen. Fehlende oder ungültige Worktree-Verweise und Windows-Arbeitsstände bleiben geschützt. |

Von 15 OneDrive-Branches enden fünf außerhalb des kanonischen Main.
Die fünf Spitzen enthalten zusammen sieben außerhalb von Main liegende
Commits. Zwei davon sind über veröffentlichte GitHub-Archivtags erreichbar.
Alle fünf Spitzen sind im Bundle gesichert.

Der Entwicklungsklon (D2B) sowie die Worktrees für V0.5.0-Performance,
Shutdown und E3 enthalten Arbeitsbaumfassungen mit Abweichungen zur
entsprechenden Main-Datei. Die Vergleichsbasis war der GitHub-Inhalt des
jeweiligen Pfads mit normalisierten Zeilenenden. Die Änderungen bleiben
zur fachlichen Übernahme erhalten.
Das veränderte Skript der E2-Messbasis stimmt mit Main überein. Die
historische Kombination aus E2-Basis und Messskript bleibt nachvollziehbar.
Die vorhandenen Ignore-Regeln erfassen Build-Ausgaben, virtuelle Umgebungen,
Bytecode und Prüfcaches bereits.

**Wiederherstellung:** Die lokale ADR-009-Zwischensicherung außerhalb von
OneDrive enthält die erreichbaren OneDrive-Refs als Git-Bundle, beide
Stash-Spitzen in einem Zusatzbundle, den binären Arbeitsbaum-Patch und die vier
Design-Dateien. `git bundle verify`
und `shasum -a 256 -c SHA256SUMS` bestanden. Im Probeklon stimmen
wiederhergestellter Patch und Git-Status bytegenau. Beide Stash-Spitzen sind
in einem unabhängigen Probeklon lesbar. Die Sicherung belegt lokal 108 MiB.
Die Teilsicherung deckt die regulären Git-Refs, Stashes und Änderungen ab.
Eine vollständige Sicherung der ignorierten Ressourcen, Reflogs und
Dateisystemmetadaten bleibt für die Migration erforderlich.

**Validierung:** macOS 27.2.1 arm64, CPython 3.14.5, Tk 9.0.3. Der
Umgebungscheck im neuen Worktree, Markdown-Zielpfade, Foundation, Policy,
Glide-Integrationsprüfung, Ruff, mypy (38 Module), Compileall und
`git fsck --full --no-dangling` bestanden. Der Ressourcenprüfer validierte die sechs gepinnten
OneDrive-Eingaben und alle 20.000 Rätsel mit Exitcode 0. Die gezielten
Asset-/Setup-Tests bestanden mit 44 Tests und 17 Subtests. Glide Shell
normal und optimiert sowie Bento jeweils 16/16.
CLI meldet V.0.4.1 und startet die Headless-Prüfung. Das gepinnte
`packaging/build_native.py AUSGABE` erzeugte ein natives arm64-Entwicklungs-DMG
und Receipt auf der obigen Basis mit Arbeitsbaumänderungen. Der eingefrorene
Headless-Smoke und die Abbildprüfung mit `hdiutil` bestanden. Das interne
DMG (22.579.314 B) hat SHA-256
`5622d96b08ea0442d12f31f5bfa0b71e8507d70bd36416d9a9623e8a9d190f5b`.
Das Entwicklungs-DMG enthält kein Offline-Produktbundle.

Die CI-Testaufteilung lief lokal mit isoliertem Profil und Exitcode 0 je
Aufruf von `python -B scripts/ci_tests.py`. Headless 726, GUI `shell` 119,
`workflows` 112, `integration` 122 und pytest 11. Die Summe entspricht den
1.090 Tests im Inventar. Der zuvor ungeteilte
`python -m unittest discover -s tests -q`-Lauf wurde nach rund sieben Minuten
im Tk-Ereignisloop manuell beendet. Der isolierte Home-/Catalog-Test auf der
unveränderten GitHub-Basis bestand, ebenso der entsprechende Test in der
CI-Gruppe `shell`.

**Grenzen:** Tiefe Inhalts- und Abhängigkeitsprüfung betraf die geänderten
Dokumente, Dubletten-Kandidaten und entfernten Pfade. Private Alt-Builds,
Archive und nicht lesbare Worktree-Verweise sind noch nicht vollständig
inhaltlich und über alle Geräte abgeglichen. Der OneDrive-Index enthält einen
älteren Snapshot. Eine Dateipfadprüfung in 584 lesbaren privaten
Übergabe-Markdowns fand 320 lokal fehlende Ziele unter 2.567 relativen
Links. Die historischen Kopien benötigen Kontext, bevor Links umgeschrieben
werden können. Physischer Cloudabruf, Ablagemigration, Offline-Installer
und persönliche Plattformabnahme bleiben offen. Die konsolidierte Fassung
ist ein interner Git-Stand auf `codex/lokale-ablage`. Der Auftrag legt keine
öffentliche Release- oder Merge-Freigabe fest. KI-unterstützte Umsetzung mit Codex.

## Ursprüngliche Bestandsaufnahme vom 21.11.2026

**21.11.2026 · Claude Code (KI-gestützt) · macOS 27.2.1, Python 3.14.5, Tk 9.0 · Branch `claude/lokale-ablage-dokumentation-2fe48f` · Basis `origin/main` = `1acd9bd` (PR #17)**

Auftrag des Inhabers im Chat: lokale Ablage und Dokumentation vollständig prüfen, Lücken schließen, danach GitHub korrigieren und verbessern, Roadmaps und Unterlagen überarbeiten. Push und PR sind für diesen Auftrag freigegeben. Ein Merge ist nicht beauftragt.

## Inventar vor der Arbeit

| Punkt | Befund |
| --- | --- |
| Remote | `https://github.com/n05a-design/chess-and-chains.git`, öffentlich, nur Branch `main` |
| Arbeitsbranch | lag 88 Commits hinter `origin/main` (Basis PR #1). Per Fast-Forward auf `1acd9bd` gebracht, keine eigenen Commits verloren |
| `git fetch` | scheiterte mit `bad object refs/remotes/origin/main-MacBook Pro Max Ultra` |
| CI auf `main` | Merge-Läufe von PR #9 bis #17 jeweils 14/14 Jobs erfolgreich ([PR #17](https://github.com/n05a-design/chess-and-chains/actions/runs/44932980772)) |
| Offene PRs, Issues, Releases | keine |

## Befunde zur lokalen Ablage

1. **OneDrive-Konfliktkopien in `.git`.** OneDrive legte Kopien mit Gerätenamen an: `refs/remotes/origin/main-MacBook Pro Max Ultra`, `config-…`, `index-…`, `FETCH_HEAD-…` und zwei Reflog-Kopien. Der Ref-Name mit Leerzeichen blockierte jeden `git fetch`. **Behoben:** nur diese eine Ref-Datei wurde nach `.git/onedrive-conflict-quarantine/refs/remotes/origin/` verschoben, nicht gelöscht. Danach lief `git fetch --prune` fehlerfrei. Die übrigen Kopien sind unverändert (Q-025).
2. **Phantom-Änderungen durch Dateirechte.** Im Worktree meldete Git 156 Dateien als geändert, ausschließlich Moduswechsel `100644 → 100755` ohne Inhaltsänderung. OneDrive setzt Ausführungsrechte. Diese Moduswechsel sind **nicht** Teil dieses PRs. Staging erfolgte mit `git -c core.fileMode=false`.
3. **Hauptcheckout im OneDrive-Ordner veraltet.** `…/Github/chess-and-chains` steht auf `codex/chess-and-chains-n02-functional-core` (`f8c3005`, 55 Commits hinter `main`) mit 12 geänderten und mehreren nicht versionierten Dateien. Die geänderten Dateien sind ältere Zwischenstände (gegenüber `main` überwiegend Löschungen), die nicht versionierten Designdateien sind bereits in `main` oder im [OneDrive-Archiv](../archive/onedrive-2026-11-21/README.md). Nichts davon wurde verändert.
4. **Nicht versionierter Bericht.** `docs/reports/2026-11-21_W04_plattenfiguren-svg.md` (7479 Byte, 21.11.2026 14:40) existiert nur im Hauptcheckout. Er beschreibt sechs Plattenfiguren-SVGs, die auf einem Windows-Rechner unter `Downloads` liegen und nicht im Repository sind. Bewusst **nicht** übernommen, weil Herkunft und Abschluss der Arbeit vom Inhaber zu bestätigen sind (Q-025).
5. **Konfliktkopien im Arbeitsbaum des Hauptcheckouts:** `src/chess_and_chains/ui/app-MacBook Pro Max Ultra.py`, `tests/test_app_integration-MacBook Pro Max Ultra.py`, `docs/questions/OPEN_QUESTIONS-MacBook Pro Max Ultra.md` und eine `.af~lock~`-Datei. Unverändert belassen.
6. **Lokale Branches.** 24 lokale Branches, alle vollständig in `origin/main` enthalten. Auf GitHub existiert nur noch `main`. Zusätzlich verwaiste Worktree-Einträge (`prunable`, Windows-Pfad) und zwei Copilot-Worktrees auf alten Ständen. Aufräumen nur nach Owner-Freigabe (Q-025).
7. **Lokaler `main`** stand 97 Commits hinter `origin/main`.

## Befunde zur Dokumentation und behobene Lücken

| Befund | Korrektur |
| --- | --- |
| Roadmap führte erledigte Arbeit (PR #13–#17) als offene Aufgaben; CI-Abschnitt endete bei PR #12 | [Roadmap](../roadmap/ROADMAP.md) neu gegliedert: Stand je Bereich, Owner-Entscheidungen nach Hebel, nur offene Aufgaben, Meilensteinvorschlag 0.1.0–1.0.0 mit Ausgangskriterien, Liste der abgeschlossenen PRs mit Merge-Läufen, Risiken |
| W06/W11 nannten „CI für den W06-Folgebranch“ als offen, obwohl PR #13 die Matrix bestand | Offene Punkte in [Work Packages](../roadmap/WORK_PACKAGES.md) und `project-manifest.json` entfernt, Belege ergänzt |
| W09/W10 ohne Bibliothekssuche (PR #16) und Brett als Text (PR #15) | Umfang und Belege ergänzt |
| Kein nächster Schritt je Paket | Tabelle „Nächster Schritt je Paket“ mit Wartegrund |
| MVP-Vertrag ohne Erfüllungsstand | Abschnitt „Erfüllungsstand V.0.0.1“ für P-01 bis P-10 im [MVP-Vertrag](../product/MVP_CONTRACT.md) |
| `START_HERE.md` bestand überwiegend aus der ZIP-Anleitung zur Neuanlage | Neuer Einstieg mit Schnellstart, Lesepfad, Arbeitsablauf und OneDrive-Hinweis. F0-Text [archiviert](../archive/f0-2026-11-19/START_HERE_F0.md) |
| 8 Berichte (W00–W07 vom 20.11.) fehlten im [Berichtsindex](README.md) | Index vollständig nach Paketen gegliedert |
| README: Zeile „Scaffolded / proposed“ veraltet, Bauernsperren fehlten (EN und DE) | Beide READMEs angeglichen |
| `CONTRIBUTING.md` und `SECURITY.md` nannten „Foundation stage“ | Auf Prototypstand gebracht, alle vier Prüfbefehle genannt |
| Keine GitHub-Issue- und PR-Vorlagen | `.github/ISSUE_TEMPLATE/` (Fehler, Idee, Owner-Entscheidung) und `.github/pull_request_template.md` |
| GitHub-Konfiguration nirgends dokumentiert | Tabelle mit Stand und Empfehlungen in [GITHUB_SETUP.md](../../GITHUB_SETUP.md) |
| Q-019 ohne Hinweis auf die gelebte Praxis der Einzelfreigaben | Ergänzt, bleibt OPEN. Neue Frage Q-025 zur Ablage außerhalb von OneDrive |

## Behobener Fehler

`tests.test_foundation.FoundationTests.test_asset_register_rejects_missing_paths_and_changed_bytes` schlug unter macOS fehl. `scripts/verify_starter.py` verglich einen aufgelösten Pfad (`/private/var/…`) mit dem nicht aufgelösten `ROOT` (`/var/…`). Korrektur: Vergleich gegen `ROOT.resolve()`. Die Foundation-Tests liefen in CI nur auf Ubuntu. Sie laufen jetzt zusätzlich in jeder Zelle der Plattformmatrix.

## GitHub

- Topics gesetzt: `chess`, `offline-first`, `python`, `desktop-app`, `chess-puzzles`, `tkinter`, `uci`, `open-source` (Vorschlag aus `GITHUB_SETUP.md`).
- Nicht geändert, da Owner-Entscheidung: Branch-Schutz, automatisches Löschen nach Merge, private Sicherheitsmeldungen, Wiki, Sichtbarkeit.

## Nachweise

Lokal auf macOS 27.2.1, Python 3.14.5, Tk 9.0, Arbeitsstand auf Basis `1acd9bd` mit den Änderungen dieses PRs, `PYTHONPATH=src`:

| Befehl | Exitcode | Ergebnis |
| --- | --- | --- |
| `python -m unittest discover -s tests` vor der Korrektur | 1 | 237 Tests, 1 Fehlschlag (Assetregister-Pfadprüfung, siehe oben) |
| `python -m unittest discover -s tests` nach der Korrektur | 0 | 237 Tests OK in 65 s, keine übersprungenen |
| `python scripts/verify_starter.py` | 0 | PASS |
| `python scripts/verify_document_links.py` | 0 | PASS |
| `python scripts/check_policy.py` | 0 | PASS |

Die CI-Ergebnisse des PRs werden im PR verlinkt. Native Sichtprüfungen gehörten nicht zu diesem Auftrag.

## Offene Punkte und nächste Schritte

1. Inhaber: Q-025 beantworten (Ablage außerhalb von OneDrive, Aufräumen der Konfliktkopien und Branches, Umgang mit dem W04-Plattenfiguren-Bericht).
2. Inhaber: GitHub-Schutzeinstellungen nach [GITHUB_SETUP.md](../../GITHUB_SETUP.md) prüfen.
3. Inhaber: Meilensteinvorschlag in der Roadmap bestätigen oder anpassen.
4. Entwicklung: Priorität 1 der Roadmap (native Bedienabnahme W10/W11).

## Rollback

Der PR ändert nur Dokumentation, Vorlagen, einen Prüfschritt im Workflow und eine Zeile in `scripts/verify_starter.py`. Rücknahme per Revert des Merge-Commits. Die verschobene Ref-Datei liegt unverändert in `.git/onedrive-conflict-quarantine/` und lässt sich zurückverschieben.
