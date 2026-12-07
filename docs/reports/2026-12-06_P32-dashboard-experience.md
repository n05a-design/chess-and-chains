# P3.2 – Startseite: Product Experience (V0.5.0, Abschnitt C)

**Stand 06.12.2026 · Basis `main` 4711789 · Branch `claude/project-thread-hauara` · Status IMPLEMENTED, TESTED (Linux/Tk 8.6, künstliche Daten). Nicht OWNER APPROVED, nicht nativ abgenommen. Version bleibt 0.4.1.**

Zuordnung: Roadmap-Paket **3.2 „Dashboard, Kopfbereich und Produktwirkung“** des freigegebenen Entwicklungsplans; Auftrag „V0.5.0 Master Program“, Abschnitte C1–C4. Konzeptgrundlage: Dashboard-Konzept vom 05.12.2026 (PROPOSED), Prototyp aus PR #55.

## 1. Ausgangsstand (C1)

Die Anwendung wurde im Container unter Xvfb gestartet (Python 3.12.3, Tk 8.6, temporäres Profil, `home_on_start=True`), jeweils leer und mit künstlichen Testdaten (3 Partien, 9 Rätselversuche, 1 Studie, 1 Stellung).

| Vorher | |
| --- | --- |
| ![Erststart 1280 × 860](assets/2026-12-06-dashboard/vorher-hell-1280-erststart.png) | ![Testdaten, unterer Teil](assets/2026-12-06-dashboard/vorher-hell-1280-testdaten-unten.png) |
| ![Dunkel 560 × 600](assets/2026-12-06-dashboard/vorher-dunkel-560-erststart.png) | |

| # | Befund | Ursache |
| --- | --- | --- |
| C1-1 | Engine-Zeile meldet „Bereit“ für jede nicht-Mock-Konfiguration, auch für einen nie geprüften Pfad aus `CHESS_AND_CHAINS_ENGINE`. | `_engine_status` prüfte nur `is_mock`. Verstößt gegen C2 („ungeprüfte Engine nicht als bereit“). |
| C1-2 | Während der Offline-Bereitstellung zeigt der Rätselkatalog das 5er-Demopaket als „Bereit“; die Engine als „Fehlt“. | Laufende Bereitstellung wurde nicht ausgewertet. |
| C1-3 | Kopfzeile und Headline werden in schmalen Fenstern abgeschnitten („Dein nächster Zu…“). | Feste `wraplength=560` im Kopfband, keine Größenanpassung. |
| C1-4 | Navigation „Eröffnungswerkstatt & Repertoire“ beidseitig abgeschnitten (Konzeptbefund B3, weiterhin offen). | Langer Workspace-Titel in 200-px-Leiste. |
| C1-5 | Nach Sprachwechsel bleiben sechs der acht Navigationslabels in der alten Sprache. | `apply_appearance` aktualisierte nur `home` und `board`. |
| C1-6 | Training, Fortschritt, Bibliothek und Analyse sind Karten mit Beschreibung und Knopf, ohne Vorschau oder echten nächsten Schritt (Konzept B5). Keine Zuletzt-Liste, kein Kalender, keine Atlas-Route, keine Wiederaufnahme-Information. | Ausbaustufe aus #55 offen. |
| C1-7 | Der App-Kopf zeigt auf der Startseite den Status des Brettbereichs („LOKALE PARTIE · ZWEI PERSONEN“ bzw. „PUZZLE LAB · DEMO“). | Kopfuntertitel in `ui/app.py`. **Nicht geändert** (zentrale Datei, Parallelarbeit), als Folgepunkt erfasst. |
| C1-8 | Bei 560 px bleibt die 200-px-Leiste sichtbar und lässt der Startseite wenig Breite. | Shell-/Host-Schwelle für schmale Leiste. **Nicht geändert**, Folgepunkt. |

## 2. Umgesetzt (C2, C3)

Reihenfolge der Startseite: **Weitermachen → Heute neu → Dranbleiben → Wiederfinden → Entdecken.** Karten-IDs bleiben stabil; neu ist `endgames`, `library` wird zur Zuletzt-Karte (span 2).

| Bereich | Änderung | Datenquelle |
| --- | --- | --- |
| Weitermachen | Hero zeigt bei laufender Partie „Du (Weiß) gegen den Bot · Zug n · Schwarz am Zug“ bzw. „Zu zweit an diesem Gerät · …“. | `controller.view()` |
| Heute neu | Rätsel des Tages unverändert; Fußzeile unterscheidet Demo-Katalog vom vollständigen Katalog. | lokales Pack |
| Dranbleiben – Training | Atlas-Route der Kette mit dem neuesten Checkpoint (gelöst, aufgedeckt, übersprungen, aktuell), „Kette fortsetzen“, „Wiederholen (n)“ nur bei fälligen Aufgaben. | `training_chains`, `load_training_checkpoint`, `ReviewSummary` |
| Dranbleiben – Fortschritt | Kennzahlen Partien · Gelöst · Ohne Hilfe, Aktivitätskalender über 12 Wochen (vier feste Stufen), Zeile „Nur lokal gespeicherte Versuche. Keine Wertungszahl, keine Serien.“ | `training_attempts`, `list_games` |
| Wiederfinden | Zuletzt-Liste mit bis zu 4 Einträgen aus Partien, Analysen, Studien, Stellungen, nach Zeit sortiert. „Öffnen“ ist nicht destruktiv: Partie → Wiedergabe, Analyse → Analysedialog, Studie → Studienwerkstatt, Stellung → Positionseditor. Die laufende Partie bleibt unangetastet. | Storage-Summaries |
| Wiederfinden – Analyse | Letzte gespeicherte Analyse mit Partie, Engine, Stellungsanzahl, Datum und Direktaufruf. | `analysis_reports` |
| Entdecken | Neue kompakte Karte Endspielwerkstatt; Eröffnungen und Weitere Programme bleiben (E5 unverändert offen). | statisch |
| Gerätestatus | Engine: Bereit nur nach erfolgreichem UCI-Probe eines Registry-Profils; sonst Ungeprüft, Prüfung …, Fehler oder Fehlt. Katalog: Bereit, Nur Demo, Prüfung …, Fehlt. Teilzustand als Ring mit Punkt, nie nur über Farbe. Engine-Chip in der Vertrauenszeile nur bei geprüfter Engine. | `EngineConfig.registry_reference/verified_version`, `EngineRegistry.availability`, Bereitstellungsqueue |
| Erststart | Neue Hero-Zeile während der Bereitstellung: „Die mitgelieferte Engine wird eingerichtet … Lokal zu zweit kannst du sofort spielen.“ | Bereitstellungsqueue |
| Leere/Fehlerzustände | Unlesbare Daten zeigen „Lokale Startseitendaten sind nicht verfügbar.“ ohne Nullen, keine Zuletzt-Zeilen, leeren Kalender. Leere Daten laden zum ersten Schritt ein. | – |
| Responsiv | Kopfband bricht an der tatsächlichen Breite um, Headline 28 → 22 pt unter 520 px; Kennzahlen umbrechen. | – |
| Navigation | Kurzlabel „Eröffnungswerkstatt“ in der Leiste; alle acht Labels folgen dem Sprachwechsel (`NAV_LABEL_KEYS`). | – |

Bewusst **nicht** umgesetzt: Fraktur-Headline (E1), Katalogwertung (E2), Entfernen des `DashboardDialog` (E4; Funktionsparität ist jetzt weitgehend gegeben, Entfernung braucht Freigabe), Manifest-Abschnitt `home` (D4 des Konzepts).

| Nachher | |
| --- | --- |
| ![Testdaten 1280 × 860](assets/2026-12-06-dashboard/nachher-hell-1280-testdaten.png) | ![Testdaten, unterer Teil](assets/2026-12-06-dashboard/nachher-hell-1280-testdaten-unten.png) |
| ![Dunkel, unterer Teil](assets/2026-12-06-dashboard/nachher-dunkel-1280-testdaten-unten.png) | ![Englisch, unterer Teil](assets/2026-12-06-dashboard/nachher-hell-1280-testdaten-en-unten.png) |
| ![Dunkel 560 × 600, Erststart](assets/2026-12-06-dashboard/nachher-dunkel-560-erststart.png) | |

Im Container fehlt Stockfish; deshalb zeigen alle Aufnahmen „Engine fehlt“ und das Demo-Paket. Die Atlas-Route ist durch GUI-Test belegt, nicht durch Aufnahme.

## 3. Betroffene Dateien

- `src/chess_and_chains/application/home_dashboard.py` (neu, Tk-frei): Engine-/Katalogzustand, Wiederaufnahme, Kettenroute, Aktivitätskalender, Zuletzt-Liste.
- `src/chess_and_chains/ui/home.py` (neu): `ChessHome` aus `glide_views.py` herausgelöst und ausgebaut; `glide_views.ChessHome` bleibt über ein Modul-`__getattr__` importierbar. So bleibt die Startseite getrennt von den parallel bearbeiteten Dateien.
- `src/chess_and_chains/ui/glide_views.py`: `ChessHome` entfernt, nur dadurch ungenutzte Importe entfernt.
- `src/chess_and_chains/ui/app.py`: nur `NAV_LABEL_KEYS` und die zwei betroffenen Stellen (Navigationslabels).
- `src/chess_and_chains/i18n/catalog.py`: 33 neue Schlüssel DE/EN.
- Tests: `tests/test_home_dashboard.py` (17, headless), `tests/test_home_experience.py` (8, Tk), Anpassung `tests/test_glide_shell_integration.py` (neue Kartenreihenfolge; „Bereit“ verlangt jetzt eine geprüfte Engine), `scripts/ci_tests.py` (Inventar).

## 4. Tests und Exitcodes

Linux-Container, Python 3.12.3, Tk 8.6, Xvfb, `PYTHONPATH=src`, `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1`, künstliche Daten:

| Prüfung | Ergebnis |
| --- | --- |
| `scripts/ci_tests.py inventory` | Exit 0 |
| `scripts/ci_tests.py headless` | 636 Tests OK, Exit 0 (erster Lauf: 1 Fehler, deutscher Text „Bot“ gleich Englisch; behoben) |
| `scripts/ci_tests.py gui --group core` | 95 Tests OK (1 skipped), Exit 0 |
| `scripts/ci_tests.py gui --group integration` | 118 Tests OK, Exit 0 |
| `scripts/ci_tests.py pytest` | 11 passed, Exit 0 |
| Shell- / Bento-Selbsttest | 16/16 / 16/16 |
| `verify_glide_integration.py`, `verify_starter.py`, `verify_document_links.py`, `check_policy.py`, `verify_python_offline.py` | je Exit 0 |
| `ruff check --select F` auf neue/geänderte Module | nur 2 vorbestehende Befunde in `glide_views.py` (`Move`, `AnalysisResult`), Teil des Lint-Pakets D1 |

Coverage: siehe Abschnitt 6. Nicht geprüft: macOS/Windows nativ, Tk 9, echter Stockfish, 20k-Katalog, Screenreader.

## 5. C4 – Framework-Rückkopplung

Glide `main` am 06.12.2026: `b914da6`. Die Git-Baum-Hashes von `src/glide/glide_shell` (`af385c43…`) und `src/glide/glide_bento` (`5376f86c…`) sind **identisch** mit dem Pin `287a3a14afa7`; `glide_shell/controls.py` und `glide_bento/card.py` sind byte-gleich mit der Chess-Kopie. Glide hat seit dem Pin nichts an Shell oder Bento geändert. Eine Migration ist weder nötig noch möglich.

| Befund | Stand | Reproduktion |
| --- | --- | --- |
| HeaderCard folgt wachsendem Slot-Inhalt nicht | **offen** | Label in einem Frame im `identity`-Slot von 1 auf 4 Zeilen: Body-Bedarf 22 → 76 px, Kartenhöhe bleibt 54 px. Ursache: `_layout` setzt die Höhe des Canvas-Fensters fest; Änderungen in Enkel-Widgets lösen kein `<Configure>` an `body` oder den Slots aus. |
| Bento `set_header()` packt ersetzten Kopf unter den Inhalt | **offen** | `set_header` zerstört den Kopf und packt ihn mit `side="top"` ohne `before=` ans Ende. Chess korrigiert hostseitig mit `pack_configure(before=card.body)` (seit #55, beibehalten). |

Nach D110 gehören beide Korrekturen in die kanonische Glide-Quelle (Vorschlag: HeaderCard ohne feste Fensterhöhe bzw. mit Höhenabgleich bei `reqheight`-Änderung; `set_header` mit `before=self.body`, falls vorhanden). Ein Glide-PR ist nicht Teil dieses Pakets und braucht die 22-Punkte-Abschlussregel im Glide-Repository.

## 6. Coverage

Messmethode wie CI-Job „Coverage“ (`coverage run scripts/ci_tests.py headless` + `gui` unter Xvfb, `combine`, Zeilen + Zweige), Python 3.12.3 statt 3.11:

| Bereich | Abdeckung |
| --- | --- |
| Gesamt | 79,8 % (Untergrenze 78 %) |
| `ui/home.py` | 89 % |
| `application/home_dashboard.py` | 98 % |

Unter Coverage liefen 636 headless- und 213 GUI-Tests grün. Ein Vorher-Wert mit identischer Methode liegt in diesem Lauf nicht vor; die Zahl ist kein Vorher/Nachher-Vergleich.

## 7. Offene Entscheidungen und Risiken

- E1 Fraktur-Headline, E2 Katalogwertung, E3 Tagesrätsel per Datum (umgesetzt wie empfohlen, Bestätigung offen), E4 `DashboardDialog` entfernen, E5 Weitere Programme behalten.
- Die Zuletzt-Liste öffnet Partien als Wiedergabe statt sie ins Brett zu laden, damit die laufende Partie nie ersetzt wird. Fortsetzen bleibt in der Partiebibliothek.
- Kalender zählt Rätselversuche und gespeicherte Partien je lokalem Tag; laufende Versuche zählen nicht.
- C1-7 (Kopfuntertitel) und C1-8 (Leistenschwelle) liegen in `ui/app.py` bzw. der Shell und folgen nach dem Tk-9- und Lint-Paket.

## 8. Nächste Schritte

1. Owner-Sichtprüfung der Aufnahmen und E1–E5 entscheiden.
2. Native Prüfung auf macOS (Tk 9) mit echtem Stockfish und 20k-Katalog: Gerätestatus während Erstbereitstellung, Kalender, Zuletzt-Liste.
3. Glide-PR für HeaderCard und `set_header` (D110), danach Host-Ausgleich entfernen.
4. C1-7/C1-8 nach Merge der parallelen `ui/app.py`-Pakete.
