# Offene Rückfragen & Entscheidungsregister

**Single Source of Truth für offene Owner-Fragen.** Stand V.0.4.1 · 07.12.2026. Entscheidungen nach Owner-Antwort mit Referenz im passenden ADR und hier dokumentieren.

| ID | Priorität | Rückfrage an Owner | Vorgeschlagene Default-Richtung | Gate/Status |
| --- | --- | --- | --- | --- |
| Q-001 | BLOCKER | Welche Lizenz- und Quellenpflichten gelten für die konkrete gebündelte Auslieferung? | Das Komplettpaket mit Stockfish 19 ist seit 02.12.2026 entschieden. Die Einordnung als Aggregat oder kombinierte Arbeit, MPL § 3.3, NNUE-Provenienz und die konkrete Quellenbereitstellung erfordern eine fachkundige Prüfung. Die [Offline-Ressourcenprüfung](../reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md) liefert den technischen Nachweis für die lokalen Dateien. | ADR-001 / OPEN für die konkrete Vertriebsform |
| Q-002 | BLOCKER | Ist ein Bot direkt nach der Erstinstallation erforderlich? | Ja. Stockfish 19 samt NNUE gehört in jedes freigegebene Installationspaket. Bot-Partie und Analyse müssen sofort offline funktionieren. | ADR-001 / CLOSED für die Produktanforderung, Plattformabnahme offen |
| Q-003 | HIGH | Unter welcher Lizenz dürfen die **SVG-Schachfiguren** verwendet und mit der App verteilt werden? | Der Inhaber bestätigt seine Rechte und gibt die Figuren unter MPL-2.0 zur Aufnahme in die App frei. [Master und Provenienz](../../assets/chess_pieces/source_svg/masters/PROVENANCE.md) | ADR-005 / CLOSED am 20.11.2026 für Urheberschaft und App-Lizenz. Die [Einzelgrafiken](../../src/chess_and_chains/ui/piece_assets/PROVENANCE.md) sind lokal integriert. |
| Q-004 | HIGH | Welche **Brettgestaltung, Farben, Schriftstile und Atlas-Regeln** sollen nach dem Review verbindlich werden? | Der Inhaber liefert die Brettdesigns. Manufacturing Consent ist für große Überschriften gesetzt. Konkrete Brettmotive, weitere UI-Schriftrollen und Atlas-Detailabnahme folgen. [Marmor-Kandidat](../../design/source/marmor-3d/README.md) für die lokale 3D-Ansicht. [SVG-Formate](../../assets/boards/source/README.md) | ADR-005 / PARTIALLY DECIDED |
| Q-005 | HIGH | Tk/Tk9 strikt beibehalten oder bei klaren SVG-/DPI-Nachteilen nach prototypischem Vergleich Qt zulassen? | Owner wählte am 20.11.2026 Tk als W06-Basis und beauftragte die CairoSVG-Plattform-/Offline-Paketierungsprüfung; Qt wurde nicht gewählt. Die CairoSVG-Runtime bleibt bis zu vollständiger Paketierungs-, Plattform- und Lizenzprüfung ungeprüft. | ADR-002 / CLOSED für W06-Stackrichtung; CairoSVG-Integration weiterhin gesperrt bis Prüfung |
| Q-006 | HIGH | Soll die Glide-Shell später **eigenes Repository/Paket** werden oder aus Glide in Einzelmodulen übernommen werden? | Owner-Freigabe am 23.11.2026: Übernahme der vollständigen, neutralen Glide Shell `0.6.2` aus `n05a-design/glide-to-do` Tag `v1.0.2` (`7dcd8dc04366f88943fa17827882cef4d81421b8`) nach `src/glide_shell/` über `shell_uebernehmen.py` mit `SHELL_MANIFEST.json`. | ADR-002 / CLOSED für die ursprüngliche Integration. Der E07-B-Inhaberauftrag vom 30.11.2026 setzt Shell 0.12.0 und Bento 0.5.1 als neuen gemeinsamen Pin. |
| Q-007 | MEDIUM | Welche Plattformen haben **Release-Priorität**: Windows x64, Mac ARM64, Mac Intel, Linux? | Windows + Mac zuerst | ADR-006 / OPEN |
| Q-008 | MEDIUM | Welche **Ratingspanne** oberhalb 1000 bevorzugst du (1000–2000 oder offen bis 3000+)? | Filter bis 3000+ | ADR-003 / OPEN |
| Q-009 | MEDIUM | Wie viele Aufgaben enthält die Standardinstallation? | Genau 20.000 kuratierte Lichess-Rätsel im Katalog `lichess-core-20k`. Größe je Installer messen. | ADR-003 / CLOSED für den Umfang am 02.12.2026 |
| Q-010 | MEDIUM | Möchtest du **deutsch/englisch ab Start**, welche Sprache ist Startstandard? | EN + DE; OS-Locale | W10 / OPEN |
| Q-011 | MEDIUM | Welche **Spielzeitmodi** für MVP: ohne Uhr, klassisch, Blitz? | ohne Uhr + 10/15 Minuten | MVP / OPEN |
| Q-012 | MEDIUM | Sind lokale **Spielerprofile** für eine Person oder mehrere Profile auf einem Rechner nötig? | 1 Profil + Erweiterung | ADR-004 / OPEN |
| Q-013 | MEDIUM | Ist ein Onlinezugriff Voraussetzung für reguläre Produktfunktionen? | Der vollständige Erststart und alle regulären Funktionen laufen offline. LM Studio bleibt optional. Künftige optionale Online-Updatewege werden separat entschieden. | ADR-006 / CLOSED für Offline-Pflicht, Updateweg OPEN |
| Q-014 | LOW | Welche Wort-/Bildmarke für `Chess & Chains` und welche Kleingrößenvariante werden für die öffentliche Anwendung freigegeben? | Der Inhaber wählt Connected System und Manufacturing Consent für die Wortmarke. Kleingrößenvariante und Freigabe der konkreten Exporte bleiben offen. [ADR-005](../decisions/ADR-005_BRAND_ASSETS.md) | ADR-005 / PARTIALLY DECIDED |
| Q-015 | HIGH | Wessen Name/Organisation steht im **Copyright-/Marken-/Impressum-Kontext**? | Inhaber und Schachfiguren-Urheber Tim von Trostorff. Herausgeberangabe nach dem öffentlich dokumentierten Glide-Vorbild. Der Inhaber erteilt die Freigaben. Die konkreten Angaben für ein späteres Impressum separat belegen. | ADR-005 / PARTIALLY DECIDED |
| Q-016 | MEDIUM | Ist eine bezahlte **Apple Developer ID** für signierten/notarisierten Mac-Vertrieb vorhanden? | Nicht voraussetzen | Release / OPEN |
| Q-017 | MEDIUM | Ist die öffentliche Repository-Sichtbarkeit im aktuellen Stand ausdrücklich freigegeben? | GitHub führt das Repository als öffentlich. Produktrelease und einzelne Asset-/Lizenzfreigaben werden separat entschieden. | Repo / OPEN für die dokumentierte Owner-Bestätigung |
| Q-018 | MEDIUM | Gibt es einen bestimmten **OneDrive-Quellordner** für editierbare Artwork-/Marketing-Dateien, der ausschließlich verlinkt werden soll? | Local/Cloud nur per explizitem Pfad | Assets / OPEN |
| Q-019 | HIGH | Wer darf pushen und PRs erstellen? | Nach Einzelauftrag. Am 02.12.2026 wurden Push und PR für die Ressourcenintegration und Packaging-Vorbereitung nach bestandener Lizenz- und Integritätsprüfung freigegeben. | Governance / auftragsbezogen entschieden, allgemeine Regel OPEN |
| Q-020 | MEDIUM | Über welche Kanäle soll Chess & Chains entwickelt, vorgestellt und veröffentlicht werden? | GitHub für Entwicklung, Zielbild und fertigen Release. Die fertige App wird im hauseigenen Software-Katalog gemeinsam mit den anderen Programmen kostenlos zum Download angeboten. Launch-Materialien folgen später. | ADR-006 / CLOSED am 20.11.2026 für die Kanalentscheidung |
| Q-021 | HIGH | Welche Rolle hat die projekteigene Mock-Engine? | Entwicklungs- und Testressource. Produktpakete müssen Stockfish 19 für Bot-Spiel und Analyse enthalten. | ADR-001 / CLOSED für Produktpakete |
| Q-022 | MEDIUM | Darf der offizielle CC0-Puzzle-Export verarbeitet und das 20k-Paket integriert werden? | IV-B erlaubte zunächst die lokale Verarbeitung und Abnahme. Am 02.12.2026 folgte die Freigabe zur Ressourcenintegration und Packaging-Vorbereitung. | ADR-003 / DECIDED. Öffentliche Produktveröffentlichung nach ADR-006 separat |
| Q-023 | MEDIUM | Sollen die sechs Bot-Stufen (Level 1–6) nach Kalibrierung mit **gemessenen Elo-Spannen** beschriftet werden oder dauerhaft neutral bleiben? | Neutral bis ein reproduzierbarer Benchmark (`docs/qa/BOT_CALIBRATION_PLAN.md`) vorliegt. | ADR-007 / OPEN (N02) |
| Q-024 | MEDIUM | Darf der Agent den Entwicklungsbranch **pushen und einen PR** nach `main` erstellen (Konkretisierung von Q-019 für N02)? | Nur nach ausdrücklicher Freigabe im Chat; kein Merge. | Governance / CLOSED am 20.11.2026 für Push und PR des N02-Folgebranches. Freigabe im Projektchat. |
| Q-025 | MEDIUM | Soll das Arbeitsrepository **außerhalb von OneDrive** liegen (z. B. `~/Developer/chess-and-chains`) und OneDrive nur noch Design-Masterdateien enthalten? Dürfen die OneDrive-Konfliktkopien (`*-MacBook Pro Max Ultra*`) und die abgeschlossenen lokalen Branches aufgeräumt werden? | Entschieden am 07.12.2026: eigener Git-Klon je Rechner, GitHub kanonisch, gemeinsames OneDrive-`.git` nach vollständiger Sicherung kontrolliert stilllegen. OneDrive bleibt **vollständiger** Projektbestand und wird nicht auf Artwork reduziert. Keine pauschale Löschfreigabe für ungesicherte Inhalte. [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md) | W11 / DECIDED (OWNER APPROVED 07.12.2026) · Migration PARTIAL (Windows- & Mac-Inventare, `39/39` Bundles sowie ADR-009-Backup des lokalen D2B-Bestands `D2B-Reconciliation-2026-12-27` verifiziert; unabhängiger Cloud-Sync-Nachweis und Stilllegung gemeinsames `.git` OPEN) · [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md) · [Ablageaudit](../reports/2026-11-21_W11-dokumentations-und-ablageaudit.md) |

## Owner-Entscheidungen zum Dashboard (07.12.2026, E1-Revision 14.12.2026)

Die fünf Fragen des Dashboard-Konzepts sind entschieden. Führende Quelle mit
Anforderungen und getrennter Statusmatrix (OWNER APPROVED · IMPLEMENTED ·
TESTED · INTEGRATED · visuell abgenommen · native Produktabnahme · rechtliche
Vertriebsfreigabe) ist [ADR-008](../decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md).
Eine Freigabe gilt nicht als Umsetzung oder Abnahme.

| ID | Entscheidung | Status |
| --- | --- | --- |
| E1 | Große Dashboard-Headline in Rubik Bold (700) („Dein nächster Zug.“ / „Your next move.“), linksbündig in kontrastgeprüftem Markenblau als erstes Element innerhalb der Hero-Kachel, Springer unten rechts, ohne Hero-Brettvorschau (Revision 14.12.2026); Manufacturing Consent bleibt auf freigegebenen Markenrollen | OWNER APPROVED (14.12.2026) · IMPLEMENTED / TESTED / INTEGRATED (PR #104) · visuelle und native Produktabnahme offen |
| E2 | Keine Katalogwertung auf „Rätsel des Tages“; Puzzle Lab unverändert | OWNER APPROVED (07.12.2026) · IMPLEMENTED / TESTED / INTEGRATED (PR #55, Regressionen in PR #104) |
| E3 | Tagesrätsel deterministisch nach lokalem Datum aus dem Offline-Katalog | OWNER APPROVED (07.12.2026) · IMPLEMENTED / TESTED / INTEGRATED (PR #55, Regressionen in PR #104) |
| E4 | `DashboardDialog` entfernen, erst nach nachgewiesener Funktionsparität | OWNER APPROVED (07.12.2026) · IMPLEMENTED / TESTED / INTEGRATED (Paritätsmatrix und Entfernung in PR #104) |
| E5 | Kompakte Karte „Weitere Programme“ am Ende des Dashboards nach PR-#53-Vertrag | OWNER APPROVED (07.12.2026) · IMPLEMENTED / TESTED / INTEGRATED (PR #104) |

## Antwort-Format

`Q-XXX | Entscheidung: ... | Begründung: ... | Datum: ... | Entscheider: ... | ADR: ...`.

## Neue Fragen

Bei jeder neuen offenen Frage **ID + Priorität + konkreten Einfluss + Gate + Owner** hinzufügen. Es ist zulässig, mit nicht blockierenden Fragen weiterzuarbeiten; blockierende Fragen dürfen nicht durch Annahmen erledigt werden.
