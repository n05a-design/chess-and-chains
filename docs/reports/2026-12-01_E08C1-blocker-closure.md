# E08-C.1 – Blocker Closure & Integration Readiness

**Stand:** 2026-12-01

**Entscheidung:** **NOT INTEGRATION READY**

**E08-C-Abnahme:** weiterhin teilweise abgeschlossen; die native Sicht- und Accessibility-Abnahme ist offen.

**Kontextabgleich:** `START_HERE.md`, `AGENTS.md`, `MANIFEST.md`, `docs/questions/OPEN_QUESTIONS.md`, `docs/roadmap/WORK_PACKAGES.md`, `docs/roadmap/ROADMAP.md`, die E08-B- und E08-C-Berichte, `GLIDE_INTEGRATION_MANIFEST.json`, `GLIDE_DEVELOPMENT_CONTRACT.md`, Shell-/Bento-Manifeste sowie ADR-001 und ADR-006 wurden geprüft. Die Lizenz- und Vertriebsentscheidung bleibt gemäß ADR-001/Q-001 offen.

## Ausgangsbasis und GitHub-Abgleich

| Prüfung | Ergebnis |
| --- | --- |
| Repository / Remote | `n05a-design/chess-and-chains`, `origin` zeigt auf das angegebene GitHub-Repository |
| Ausgangsbranch / SHA | `alexmendler333-lang-chess-product-experience-3c3` / `6e11cadfb48c43db55f52963b0703aeb87876e68` |
| Arbeitsbaum vor Änderung | PASS – sauber |
| Fetch | PASS – `git fetch origin` erfolgreich; kein neuer `origin/main`-Stand |
| Ausgangsvergleich | `origin/main` (`9c6104057e56998a1bb4741bf8dacabd748df287`): 0 Commits behind, 4 ahead |
| Ausgangscommits | PASS – `5afb8e0`, `f31fbdd`, `6317669`, `6e11cad` vorhanden |
| Remote-Featurebranch | NOT FOUND – kein passender Remote-Branch |
| Abschlussstand Produktcode | `f57a23e7feeda25dc832c044425483eb00a0d59a`; 0 behind, 5 ahead |
| Änderungen außerhalb des Umfangs | Keine festgestellt |
| Externe GitHub-Aktionen | Keine; kein Push, PR, Merge, Tag oder Release |

Der Abschlusscommit korrigiert die nach dem nativen Screenshot reproduzierte Hero-Textabschneidung und ergänzt eine Regression. Er redigiert außerdem den persönlichen Workspace-Pfad im aktuellen E08-C-Bericht. **Der Pfad bleibt jedoch in der lokalen Commit-Historie enthalten, einschließlich des früheren E08-C-Commits und des Redaktions-Diffs.** Das ist kein Credential, aber persönliche lokale Metadaten. Die Historie wurde nicht umgeschrieben. Den aktuellen Branch deshalb nicht unverändert veröffentlichen.

## Nativen Start diagnostizieren

**PASS – Anwendung gestartet:** Im angemeldeten macOS-Desktop wurde aus dem Repository mit `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08c1-native-profile PYTHONPATH=src python3 -m chess_and_chains` ein echtes Tk/Aqua-Fenster geöffnet. Der Fenstertitel lautete „Chess & Chains — Local Prototype · V.0.4.0“. Der Python-Prozess blieb mit aktivem Tk-Fenster bis zum gezielten Stop bestehen; stdout und stderr waren leer. Das isolierte Profil wurde anschließend entfernt.

**Ergebnis zur früheren Nichterkennung:** Das war in diesem Lauf kein reproduzierbarer App-Start- oder Mainloop-Fehler. Die CUA-Erkennung war durch mehrere Python-Anwendungen und eine mehrdeutige Bundle-ID erschwert; mit Bindung an das konkrete Fenster und den absoluten `Python.app`-Pfad gelang die Beobachtung. Die exakte Ursache des früheren Fehlschlags lässt sich rückwirkend nicht sicher beweisen. `DISPLAY` und `TERM_PROGRAM` waren leer, verhinderten den Aqua-Start aber nicht. Es erschien kein Berechtigungsfehler.

Die native Accessibility-Auflistung enthielt das Fenster und Titelzeilen-Elemente, aber nicht die Dashboard-Widgets. Eine vollständige VoiceOver- oder Screenreader-Prüfung wurde daraus nicht abgeleitet. Nach einer echten Benutzereingabeunterbrechung wurde die UI-Steuerung beendet; die fehlenden Varianten wurden nicht durch Wiederholungen oder simulierte Resultate ersetzt.

## Engine und Offline-Partie

| Prüfung | Status | Nachweis |
| --- | --- | --- |
| Vorhandene Installation | PASS | Lokales Stockfish-19-Binary vorhanden und ausführbar; `command -v stockfish` sowie Homebrew-Paketabfrage fanden keine registrierte Installation |
| Architektur / Identität | PASS | Universal Binary für `arm64` und `x86_64`; UCI meldet `Stockfish 19`, 19 Optionen; separates UCI-Versionsfeld nicht vorhanden |
| UCI-Handshake / Initialisierung | PASS | Handshake und produktive Registry-Probe erfolgreich |
| Vorhandene Konfiguration | PASS | Ein früheres isoliertes Testprofil enthielt Engine-Pfad und NNUE-Ressource; das Standardprofil wurde nicht verändert |
| Engine-Ressource | PASS | NNUE-Ressource lokal vorhanden und für den Ressourcen-Test verifiziert |
| Bot gegen GameController | PASS | Offline-gesperrter produktiver Lauf erzeugte legale Stockfish-Züge; der Test mit Pfad-only-Konfiguration startete die Engine ebenfalls erfolgreich |
| Persistenz im Standardprofil | NOT TESTED | Das Standardprofil wurde nicht verändert. Der produktive Engine-Dialog und das Speichern einer Benutzereinstellung wurden nicht per UI abgenommen |
| Distribution / Lizenzfreigabe | BLOCKED | Keine Binärdatei wurde ins Repository aufgenommen. Die bestehende Owner-/Lizenzentscheidung nach ADR-001 bleibt unverändert offen |

Verifizierte lokale Hashes: Binary `8eed61129d1493c5d1f2fd9323f0c54c47ac49319911fbde18c6b9c87e8b13c5`; NNUE `1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2`. Die Engine-Prüfungen liefen gegen die lokal vorhandene Installation; es wurde nichts heruntergeladen oder installiert. Die Testprofile und temporären Dateien unter `/tmp/chess-e08c1-*` waren nach der Prüfung nicht mehr vorhanden.

Der Engine-End-to-End-Lauf wurde als isolierter Inline-Test ausgeführt; sein vollständiger Kommando-/Skripttext wurde nicht als Repository-Artefakt gespeichert. Ergebnis und Engine-Identität sind festgehalten, der Lauf ist daher nicht direkt über eine gespeicherte Testdatei reproduzierbar.

## Native Produktmatrix

| Prüfpunkt | Status | Ergebnis |
| --- | --- | --- |
| App-Start, native Aqua-Darstellung | PASS | Echtes Fenster beobachtet |
| Light / Englisch / leeres Profil, 1180 × 852 | PASS | Ein nativer Screenshot wurde in der Sitzung aufgenommen; nicht als Repository-Datei exportiert |
| Hero und Brettvorschau | PASS | Im Screenshot sichtbar; Beschreibung endete vor dem Fix abgeschnitten |
| Hero nach dem Fix | BLOCKED | Codekorrektur und Regression bestanden; kein Nachher-Screenshot |
| Dark Mode | NOT TESTED | Keine belastbare native Aufnahme |
| Deutsch | NOT TESTED | Keine belastbare native Aufnahme |
| Kompakt / groß | NOT TESTED | Keine native Prüfung bei 1024 × 768 bzw. 1440 × 900 |
| Tastaturfokus / vollständige Tab-Reihenfolge | BLOCKED | Ein Fokuszustand war sichtbar; vollständige Navigation wurde nicht abgeschlossen |
| VoiceOver / semantische Widget-Namen | NOT TESTED | Kein vollständiger VoiceOver-Durchlauf |
| Retina-/DPI | NOT TESTED | Keine native Skalierungsvariation nachgewiesen |
| Engine-Dialog und Bot-Spiel per UI | NOT TESTED | Engine separat über produktive Registry-/Controller-Pfade geprüft |
| Verhalten laufender Partie im Dashboard | PASS | Vorhandener Test stellt sicher, dass Dashboard-Projektion die Partie nicht verändert |

Der Screenshot vor dem Fix zeigte die Hero-Beschreibung in einem verfügbaren Fensterbereich abgeschnitten. `_layout_hero` berechnet die Text-Umbruchbreite jetzt aus dem neben der Brettvorschau verfügbaren Bereich. Ein Regressionstest prüft 860 × 700 und 1280 × 800. Mangels nativer Nachher-Aufnahme ist die visuelle Wirkung dieser Änderung weiterhin offen.

## Implementierung und Framework-Kompatibilität

- `src/chess_and_chains/ui/glide_views.py`: responsive Umbruchbreite der Hero-Beschreibung.
- `tests/test_glide_shell_integration.py`: Regression zur Umbruchbreite bei zwei Geometrien.
- `docs/reports/2026-12-01_E08C-native-product-acceptance.md`: Workspace-Pfad aus dem aktuellen Dateistand entfernt.
- Glide Shell- und Bento-Dateien sowie deren Manifeste wurden nicht verändert; die gepinnten Versionen bleiben Shell 0.12.0 und Bento 0.5.1. **PASS**
- Keine neue Domain-Abhängigkeit, kein Framework-Fork, keine Engine-Binärdatei und kein neues Paket. **PASS**

## Automatisierte Verifikation

Alle folgenden Ergebnisse beziehen sich auf den geprüften E08-C.1-Produktcodecommit `f57a23e7feeda25dc832c044425483eb00a0d59a`. Die Dokumentationsänderungen dieses Berichts wurden danach vorgenommen.

| Prüfung / Befehl | Ergebnis |
| --- | --- |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_glide_shell_integration.GlideShellIntegrationTests.test_home_hero_uses_live_position_and_safe_bot_setup -v` | PASS, 1 Test, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | PASS, 608 Tests, Exit 0; 161.713 s |
| `cd src && python3 -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `cd src && python3 -O -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `cd src && python3 -B -m glide_bento.selftest` | PASS, 16/16, Exit 0 |
| `python3 -B scripts/verify_glide_integration.py` | PASS, Exit 0 |
| `python3 scripts/verify_starter.py` | PASS, Exit 0 |
| `python3 scripts/verify_document_links.py` | PASS nach Erstellung dieses Berichts, Exit 0 |
| `python3 scripts/check_policy.py` | PASS, Exit 0 |
| `python3 -m compileall -q src app scripts tests` | PASS, Exit 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --version` | PASS, Exit 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --headless-check` | PASS mit isoliertem Datenspeicher, Exit 0 |
| Offline-Engine-/GameController-Test | PASS, Netzwerkzugriffe im Testlauf gesperrt; vollständiger Inline-Testbefehl nicht archiviert |
| Vorhandene 120 Theme-/Sprach-/Geometrie-Kombinationen | ÜBERNOMMEN aus dem E08-C-Nachweis vor dem E08-C.1-Layoutfix; nicht als erneute Prüfung dieses Fixes gewertet |

Laufzeit der Regression: macOS 27.2.1, arm64, Python 3.14.5, Tcl/Tk 9.0.3 Aqua. Die 608 bestandenen Tests sind ein tatsächlich ausgeführtes Ergebnis, nicht die frühere Vergleichszahl.

## Konkrete manuelle Abnahme für den Benutzer

Diese Schritte sind nötig, bevor E08-C als vollständig nativ abgenommen gelten kann:

1. Im angemeldeten macOS-Desktop aus dem Repository mit einem frischen, isolierten Profil starten:

   `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08c1-manual-profile PYTHONPATH=src python3 -m chess_and_chains`
2. Im nicht konfigurierten Zustand Dashboard in Light/DE und Dark/EN bei 1024 × 768 und 1440 × 900 prüfen. Native Screenshots mit Fenstergröße, Theme, Sprache und Commit festhalten. Erwartung: Hero-Text vollständig, Brettvorschau proportional, keine Überlappungen oder abgeschnittenen Aktionen.
3. Vor dem Engine-Setup den Empty State dokumentieren. Im produktiven Engine-Dialog den vorhandenen lokalen Stockfish-19-Executable-Pfad eingeben, **Test engine** ausführen und erst nach erfolgreicher Identifikation speichern. Danach eine Bot-Partie starten und auf einen legalen Engine-Zug warten. Erwartung: Engine-Status bleibt nach Neustart erhalten; kein Download oder Netzwerkzugriff.
4. Mit laufender Partie zum Dashboard zurückkehren. Erwartung: Brett-/Partiestatus bleibt unverändert; Aktionen und Fortschritt stimmen mit den tatsächlich gespeicherten lokalen Daten überein.
5. In „Systemeinstellungen → Displays“ Standard und „Mehr Fläche“ prüfen, sofern verfügbar; keine nicht unterstützten 100/150/200-%-Werte behaupten. Screenshots jeweils mit tatsächlicher Auflösung und Skalierungswahl beschriften.
6. VoiceOver über `⌘F5` aktivieren und mit `VO`+Pfeil rechts durch Überschrift, Status und Aktionen gehen. Erwartung: verständliche Namen und logische Reihenfolge, kein ausschließlich farbcodierter Status und keine unbeschrifteten interaktiven Elemente. Nach Prüfung VoiceOver wieder ausschalten.

Accessibility-/Retina-Berechtigungen waren für den erfolgreichen Screenshot-Lauf nicht blockiert. Falls macOS sie bei einer späteren CUA-Prüfung anfordert, muss der Benutzer sie selbst unter **Systemeinstellungen → Datenschutz & Sicherheit → Bedienungshilfen** bzw. **Bildschirmaufnahme** freigeben; es gibt keinen Umgehungsweg.

## Integrationsempfehlung und Abschlussstatus

**NOT INTEGRATION READY.** Der technische Produktfix ist getestet und committed, aber die Historie enthält weiterhin einen absoluten persönlichen Workspace-Pfad. Keine Historienumschreibung wurde ohne ausdrückliche Autorisierung vorgenommen. Den aktuellen Branch nicht pushen oder unverändert in einen PR übernehmen.

Vorgeschlagene Reihenfolge: erst mit dem Owner klären, ob die lokale Historie bereinigt bzw. als neue, saubere Historie aufgebaut werden soll; danach den bereinigten Stand erneut auf Pfade, Geheimnisse, Binärdateien und Manifeste prüfen. Erst dann eine Integration gegen `origin/main` erwägen. Native E08-C-Prüfungen (Dark/DE, Nachher-Screenshot, Tastatur, VoiceOver und DPI) bleiben ein getrenntes Produktabnahme-Gate; ihr offener Status ist keine Behauptung, dass automatisierte Tests fehlgeschlagen seien.

**Git-Status beim Berichtabschluss:** Bericht und Index werden gemeinsam mit dem Code lokal committed. Danach ist ein sauberer Arbeitsbaum zu erwarten; der endgültige lokale HEAD ist im Abschluss des Arbeitslaufs angegeben. Kein Push, PR, Merge, Tag oder Release.
