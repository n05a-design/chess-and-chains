# ADR-009 – Git- und OneDrive-Ablagevertrag (Q-025)

Status: **DECIDED** (OWNER APPROVED) · Datum: 2026-12-07 · Entscheider: OWNER ·
Referenz: Owner-Auftrag „Owner Decisions & V0.5.0 Development Continuation“ vom
07.12.2026, Abschnitt 7. Beantwortet [Q-025](../questions/OPEN_QUESTIONS.md).

Die Entscheidung ist getroffen. Die praktische Migration hat einen eigenen
Umsetzungs- und Prüfstatus (siehe [Migrationsstatus](#migrationsstatus)) und
gilt erst mit Nachweis als erledigt.

## Kontext und Entscheidungstreiber

Bis 05.12.2026 lag ein aktiver Git-Arbeitsbaum samt `.git` im OneDrive-Ordner
und wurde von mehreren Rechnern genutzt. Befund: 74 Commits Rückstand,
CRLF-Drift, überschriebene Framework-Datei `app_host.py`, Editable-Install im
System-Python ([Entwicklungsumgebung](../development/DEVELOPMENT_SETUP.md)).
Q-025 fragte zusätzlich, ob OneDrive auf Design-Masterdateien reduziert werden
soll. Das hat der Inhaber verworfen.

## Gewählte Entscheidung

### Zielarchitektur

| Ort | Rolle |
| --- | --- |
| GitHub `n05a-design/chess-and-chains` | Kanonischer integrierter Quellcode, Commit-Historie, Entwicklungsbranches, Pull Requests, CI-Nachweise, freigegebene Distributionskanäle |
| Lokaler Git-Klon je Rechner | Eigene Git-Datenbank, eigene virtuelle Umgebung, eigene Worktrees. Kein gleichzeitiger Schreibzugriff mehrerer Rechner auf dasselbe synchronisierte `.git` |
| OneDrive-Projektbestand | Vollständige physische Projektablage, kein aktiver Arbeitsbaum |

Empfohlene Klonpfade, vor Änderungen am jeweiligen Rechner zu verifizieren:
macOS `~/Developer/chess-and-chains/`, separater Abnahme-Checkout
`~/Developer/chess-and-chains-abnahme/`, Windows `C:\dev\chess-and-chains\`.

Kanonischer OneDrive-Projektbestand auf macOS:
`~/Library/CloudStorage/OneDrive-Persönlich/Github/chess-and-chains/`.

### Vollständiger OneDrive-Projektbestand

OneDrive wird **nicht** auf einen Artwork-Ordner reduziert. Dauerhaft dort
verfügbar bleiben: konsolidierter Quellstand, versionierte Quellarchive,
Originalassets, editierbare Designmaster, Markenressourcen,
Entwicklungsdokumentation, Projektverträge, Roadmaps, Skills,
Agentenanweisungen, Offline-Build-Ressourcen, Stockfish- und NNUE-Ressourcen,
Lichess-Rohdaten und kuratierte Rätselpakete, private interne Build-Artefakte,
Packaging-Arbeiten, Prüfprotokolle, Screenshots, Abnahmeprotokolle,
Agentenübergaben und relevante noch nicht integrierte Entwicklungsstände.

Zugangsdaten, Signierungsschlüssel und produktive Benutzerprofile gehören nicht
in allgemein synchronisierte Projektverzeichnisse. Die Anwendung hat keine
Laufzeitabhängigkeit von OneDrive.

### Kontrollierte Stilllegung des gemeinsamen `.git`

Nicht destruktiv, in dieser Reihenfolge:

1. Aktive Agentensitzungen und Schreibzugriffe ermitteln.
2. macOS- und Windows-Worktrees inventarisieren.
3. Branches, Refs, Stashes, lokale Commits und uncommittete Änderungen sichern.
4. Nicht versionierte Projektdateien separat erfassen.
5. Git-Bundle oder gleichwertige vollständige Git-Sicherung erstellen.
6. Sicherungen auf Vollständigkeit und Wiederherstellbarkeit prüfen.
7. Eigenständige lokale Klone je Rechner verifizieren.
8. Unveröffentlichte Arbeiten in die passenden Klone übernehmen.
9. Konsolidierten Quellstand und alle physischen Projektressourcen in OneDrive
   nachweisen.
10. Erst danach das gemeinsam genutzte aktive `.git` stilllegen.

Die Freigabe ist keine pauschale Löschfreigabe für unbekannte oder ungesicherte
Inhalte. Private Recovery-Branches werden nicht öffentlich gepusht. Ist ein
Rechner nicht erreichbar, gelten seine ungesicherten Stände nicht als
konsolidiert.

### Ablage- und Übergabeprozess

Jede Ablage in OneDrive nennt definierten Quellstand und Commit-SHA, enthält
ein Dateimanifest mit SHA-256 für relevante Artefakte, eine eindeutige
Versionszuordnung, eine prüfbare Wiederherstellung und die dokumentierte
Cloud-Synchronisation. Große Dateien nicht unnötig duplizieren. Vorhandene
Werkzeuge nutzen: `scripts/verify_offline_resources.py` und `SHA256SUMS.txt`
für Build-Ressourcen ([ADR-006](ADR-006_DISTRIBUTION.md)).

### Verbindliche Übergabepflicht (Definition of Done)

Kein KI-Agent darf relevante, abgeschlossene Entwicklungsarbeit ausschließlich
in einer lokalen Arbeitsumgebung, einem isolierten Worktree oder einem
Chatverlauf zurücklassen. Eine Entwicklungsarbeit gilt erst dann als
`HANDOVER_READY` ([Statusmodell](../governance/STATUS_MODEL.md#übergabe--und-persistenzstufen-seit-08122026)),
wenn:

1. alle zulässigen versionierbaren Änderungen auf GitHub verfügbar (`PUSHED`)
   sind (Lizenz- und Distributionsgrenzen bleiben gewahrt);
2. nicht versionierbare Projektartefakte, interne Builds, Quellarchive,
   Git-Sicherungen und Prüfprotokolle mit SHA-256-Manifest und
   Wiederherstellungshinweisen in OneDrive gesichert (`ONEDRIVE_SAVED`) sind;
3. der tatsächliche Synchronisierungsstatus getrennt ausgewiesen ist
   (`LOCAL_EXISTS`, `ONEDRIVE_LOCAL_COPY_VERIFIED`,
   `ONEDRIVE_CLOUD_SYNC_PENDING`, `ONEDRIVE_CLOUD_SYNC_VERIFIED`,
   `ONEDRIVE_CLOUD_SYNC_BLOCKED`);
4. Agentenanweisungen, Übergabedokumentation und offene Blocker so aktuell
   sind, dass ein anderer Agent ohne vorherigen Chatkontext weiterarbeiten kann.

Kann eine erforderliche Persistenz nicht abgeschlossen werden, bleibt der
Übergabestatus `PARTIAL` oder `BLOCKED`.

## Migrationsstatus

| Schritt | Status | Nachweis |
| --- | --- | --- |
| Entscheidung | DECIDED 2026-12-07 | dieses ADR |
| Inventar Sitzungen, Worktrees, Branches (1–4) | PARTIAL (Windows-Bestand und Teil-Worktrees gesichert; macOS offen) | Teilbefunde: 05.12. sieben Worktrees; [Bestandsabgleich 06.12.](../reports/2026-12-06_A-bestandsabgleich-v05.md); [Reconciliation 08.12.](../reports/2026-12-08_V05-local-first-reconciliation.md) |
| Git-Sicherung und Wiederherstellungsprobe (5–6) | PARTIAL (Windows-Recovery-Bundles, `Vor-GitHub-Abgleich-2026-12-25` 4/4 SHA-256 & 1+16 Bundles am 27.12.2026 verifiziert; macOS offen) | `local-refs.bundle`, `brand-detached-HEAD.bundle`, `chess-and-chains-alle-refs.bundle`, 16 `V0.5.0-Local-first`-Bundles (`git bundle verify` OK) und `Vor-GitHub-Abgleich-2026-12-25/SHA256SUMS.txt` (4/4 OK) |
| Klone je Rechner (7–8) | PARTIAL (sauberer Windows-Klon `E:\dev\chess-and-chains` außerhalb OneDrive aktiv und am 27.12.2026 geprüft; macOS-Abnahme-Checkout offen) | Separater Windows-Klon außerhalb OneDrive aktiv; macOS-Abgleich ausstehend |
| OneDrive-Bestandsnachweis (9) | PARTIAL (Windows-Übergabe, interner Build & Quellarchiv in OneDrive lokal verifiziert; Cloud-Sync-Nachweis & macOS offen) | `.integration-handover/V0.5.0-Local-first-2026-12-08/` mit SHA-256-Manifesten; OneDrive-Client aktiv (`ONEDRIVE_LOCAL_COPY_VERIFIED`) |
| Stilllegung gemeinsames `.git` (10) | NOT STARTED | Historisches OneDrive-`.git` bleibt unverändert |

Die Schritte 1–10 sind aus einer Cloud-Sitzung nicht prüfbar. Sie brauchen
Zugriff auf die Rechner des Inhabers (Remote Control auf macOS; Windows-PC
derzeit nicht erreichbar) und sind bis dahin BLOCKED/NOT TESTED.

## Auswirkungen, Risiken

- Agenten arbeiten nur in Klonen außerhalb von Sync-Ordnern
  ([AGENTS.md](../../AGENTS.md), Regel 1).
- Risiko: Verlust unveröffentlichter Arbeit auf einem nicht erreichbaren
  Rechner. Gegenmaßnahme: Stilllegung erst nach Schritt 9 und je Rechner.

## Verifikation / Rückbauplan

Je Schritt ein Bericht unter `docs/reports/` mit Rechner, Pfad, Befehl,
Exitcode, Bundle-Prüfsumme und Ergebnis. Rückweg: Wiederherstellung aus dem
geprüften Git-Bundle.

## Abhängige Dokumente und Arbeitspakete

[Entwicklungsumgebung](../development/DEVELOPMENT_SETUP.md) ·
[START_HERE](../../START_HERE.md) · [Agentenübergabe](../handover/AGENT_HANDOVER.md) ·
[Roadmap](../roadmap/ROADMAP.md) · W11.

## Bestätigung des Owners (Datum/Kommentar)

07.12.2026: Q-025 OWNER APPROVED in der oben beschriebenen Form.
