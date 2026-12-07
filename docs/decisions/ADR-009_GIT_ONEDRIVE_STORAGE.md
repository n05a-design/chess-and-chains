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

## Migrationsstatus

| Schritt | Status | Nachweis |
| --- | --- | --- |
| Entscheidung | DECIDED 2026-12-07 | dieses ADR |
| Inventar Sitzungen, Worktrees, Branches (1–4) | PARTIAL (macOS teilweise inventarisiert, Windows offen, keine Sicherung) | Teilbefunde: 05.12. sieben Worktrees, Windows-PC des Inhabers als möglicher Besitzer; [Bestandsabgleich 06.12.](../reports/2026-12-06_A-bestandsabgleich-v05.md) (Abnahme-Checkout vorhanden, OneDrive-Arbeitsbaum 127 Commits zurück) |
| Git-Sicherung und Wiederherstellungsprobe (5–6) | NOT STARTED | – |
| Klone je Rechner (7–8) | NOT STARTED; macOS-Abnahme-Checkout vom Inhaber angefordert | – |
| OneDrive-Bestandsnachweis (9) | NOT STARTED | – |
| Stilllegung gemeinsames `.git` (10) | NOT STARTED | – |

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
