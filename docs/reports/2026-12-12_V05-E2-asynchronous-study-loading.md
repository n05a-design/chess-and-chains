# Performance E2 – Asynchrones Laden großer Studien

- **Stand** 12.12.2026 · V0.4.1 · Branch `perf/v05-async-study-loading`
- **Basis** `f5aa47014add939110abfac8a127f13bfe29b8da` · [PR #89](https://github.com/n05a-design/chess-and-chains/pull/89), [PR-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48957775540), [Post-Merge-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48959299591)
- **Status** INTEGRATED in Main über PR #90. CI-Ergebnis und Remote-Head sind im Abschnitt zu den Prüfungen verlinkt. Persönliche Produktabnahme offen.

## Ausgangslage und Entscheidung

Auf der Basis wurden SQLite-Lesen, Deserialisierung, Zugvalidierung, SAN und die Tk-Baumoperationen im Tk-Thread ausgeführt. Die bisherigen Untersuchungen erklären den Engpass und die bereits vorhandene Wiederverwendung des Notationscaches. E2 bezeichnet hier das Performance-Paket für Studien. [Phasenmessung Linux](2026-12-10_E-performance-phasenmessung.md) · [Native Windows-Qualifikation](2026-12-11_V05-windows-native-qualification.md)

Die Anwendung verwendet eine eigene, verzögert angelegte Glide-`TaskQueue` mit einem Worker und bindet sie in die bestehende D110-Barriere ein. Der Worker öffnet SQLite im Read-only-Modus, prüft Studie, Partie und Revision in einer Lesetransaktion und deserialisiert die Baumknoten aus diesem Snapshot. Die Verbindung wird auf dem Worker geschlossen, bevor die Zugprüfung und Notation beginnen. Die Hauptverbindung bleibt bei Tk. Fehlerhafte Reihenfolge, Datenlimits, Baumstruktur, FEN, legale Zugfolgen, Annotationen und Ergebnisvalidierung verwenden die bestehenden Prüfpunkte. Der 4er-LRU bleibt für erfolgreich validierte Notation aktiv.

Der Ladeauftrag hält Datenbankpfad, Studien-ID, Spiel-ID, Revision und Knotenanker. Ein Token pro Auftrag und die Identität des geöffneten Profils begrenzen Ergebnisübernahme und Darstellung. Die Worker prüfen das Token und das Shutdown-Signal beim Lesen von Zeilen, bei der Notation und bei der Pfadwiedergabe. Die UI prüft die Revision vor dem Zeichnen und schreibt die Knotenauswahl mit einem atomaren Revisions- und Existenzvergleich nach Fertigstellung des Baums. Weiterhin gilt der vorhandene CAS-Vertrag für Studienänderungen. Ein Wechsel, das Verlassen des Workspace und seine Zerstörung verwerfen den laufenden Auftrag und ausstehende Render-Callbacks. Bei Rückkehr startet der Workspace einen neuen Auftrag mit dem erhaltenen Anker.

Der Editor zeigt den lokalisierten Ladezustand mit Abbruch unter der Partienauswahl. Er zeichnet das gültige Brett vor Abschluss des Variantenbaums. Tk erstellt den Baum über AfterScope in 5-ms-Budgets mit einer zusätzlichen Zeilenobergrenze. Bearbeitungsaktionen werden nach Fertigstellung freigegeben. Der Host behält die normale AppRoute sowie Variantenreihenfolge, Anmerkungen, NAGs, Brettmarkierungen, Analyseübergabe und Connected Learning bei. Branch- und Partiebearbeitung verwenden die bestehenden Pfade. Das Speicherschema und die Profileinstellungen benötigen keine Migration.

## Reproduzierbare Messung

`scripts/perf_phases.py --groups study_ui --runs 3 --out <JSON>` misst denselben gemappten Editor per `open_study()` auf der Basis und auf dem E2-Stand. Apple M2, 8 GB, macOS 27.2.1, CPython 3.14.5, Aqua Tk 9.0.3. Beide Läufe nutzen die deterministischen Studien aus `benchmark_study_restore.make_study` mit 421 und 9.323 Knoten. Jeder Lauf startet einen frischen Interpreter und temporäre SQLite-Profile. Kalt bedeutet geleerter Notations-LRU, warm bedeutet ein erneutes Öffnen im gleichen Prozess. Der Cache des Betriebssystems wird nicht geleert. Angegeben wird der Median aus drei Läufen je Fall.

Quellstand der E2-Messung `fae13826b5537bdc8fd5b5ff1d01f16d50392546`. Rohdaten enthalten alle Einzelmessungen und den Basisstand.

Alle Zeitwerte in ms, jeweils Basis → E2.

| Studie | Erster Idle | Gültiges Brett | Vollständiger Baum | Eventloop p50 | p95 | Max. | Spitzen-RSS (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 421 kalt | 99,8 → 2,7 | 95,7 → 105,1 | 99,6 → 149,0 | 89,6 → 39,5 | 89,6 → 44,8 | 89,6 → 44,8 | 311,5 → 320,2 |
| 421 warm | 7,4 → 2,4 | 6,3 → 40,3 | 7,4 → 55,2 | 4,3 → 23,6 | 4,3 → 28,7 | 4,3 → 28,7 | 311,5 → 321,0 |
| 9.323 kalt | 1.999,3 → 2,3 | 1.996,8 → 2.048,2 | 1.999,2 → 2.353,6 | 1.989,1 → 28,7 | 1.989,1 → 52,2 | 1.989,1 → 63,0 | 311,5 → 321,0 |
| 9.323 warm | 83,9 → 1,9 | 82,6 → 57,7 | 83,8 → 392,9 | 73,8 → 23,1 | 73,8 → 29,4 | 73,8 → 29,4 | 319,9 → 326,6 |

| Studie | SQLite-Lesen | Deserialisierung | Validierung und Notation | Darin Zugprüfung und Anwendung |
| --- | ---: | ---: | ---: | ---: |
| 421 kalt | 0,7 → 0,6 | 1,9 → 1,8 | 83,7 → 89,7 | 44,4 → 47,3 |
| 421 warm | 0,7 → 0,6 | 1,7 → 1,7 | 0,0 → 0,0 | 0,0 → 0,0 |
| 9.323 kalt | 8,2 → 8,2 | 35,4 → 33,9 | 1.913,7 → 1.986,7 | 960,1 → 999,1 |
| 9.323 warm | 8,2 → 8,4 | 34,3 → 34,7 | 0,0 → 0,0 | 0,0 → 0,0 |

Beim kalten großen Öffnen fiel die erste Tk-Reaktion von 1.999,3 auf 2,3 ms. Der langsamste einzelne Timer lag nach E2 über alle Messläufe bei 94,1 ms und damit unter dem 100-ms-Ziel. Der kalte p95 von 52,2 ms blieb über dem Entwicklungsziel von 50 ms. In dieser Phase laufen Python-Zugvalidierung und die native Aqua-Ereignisschleife gleichzeitig. Die Messung trennt ihre jeweiligen Beiträge zur Timerverzögerung nicht. Der vollständige Baum braucht unter Aqua durch die zeitlich verteilten Tk-Callbacks länger, insbesondere beim warmen Öffnen.

Der Phasenwert SQLite misst die separate lokale Zeilenabfrage, Deserialisierung umfasst Node- und StudyGame-Konstruktion. Die separat instrumentierten `ChessGame.play()`-Aufrufe umfassen Zugprüfung und Anwendung und sind im Gesamtwert Validierung/Notation enthalten. Die Messung des Tk-Timers beginnt mit dem Öffnen und verwendet 10-ms-Sollintervalle. Ein synchroner Öffnungspfad kann den Timer bis zum Abschluss blockieren, deshalb enthält die Basis teils nur eine Messung pro Lauf. Der erste Idle ist der beobachtete Tk-Reaktionszeitpunkt, keine Messung des Bildschirm-Compositors. Spitzen-RSS ist der Prozesshöchstwert und umfasst Fixture, App und Editor.

## Prüfungen und Freigabe

- Main wurde am Beginn mit 34/34 erfolgreichen Jobs einschließlich Checks gate verifiziert. PR #88 und #89 waren bereits integriert.
- Lokale gezielte Prüfung auf Aqua Tk 9.0.3 mit `python -m unittest -v tests.test_async_studies …` und sechs vorhandenen Studienregressionen in `tests.test_app_integration`: 14 Tests, Exit 0. Die neuen Tests decken unter anderem die 9.323-Knoten-Fixture, erstes Brett vor Baumabschluss, Revisionsänderung und Löschung, SQLite- und Zugfehler, schnelle Wechsel, Abbruch, Profilbarriere, Neustart und gespeicherte Markierungen ab. Die vorhandenen Tests prüfen unter anderem Analyse und Connected Learning.
- `scripts/ci_tests.py`: Inventar 1.075 Tests, `headless` 726 Tests und `pytest` 11 Tests jeweils Exit 0. Native GUI-Gruppe `shell`: 112 Tests, OK. Native Gruppen `workflows` und `integration` ebenfalls erfolgreich (105 und 121 Tests am ersten E2-Stand). [PR #90](https://github.com/n05a-design/chess-and-chains/pull/90) wurde nach erfolgreicher [PR-CI mit 34/34 Jobs](https://github.com/n05a-design/chess-and-chains/actions/runs/48963992721) am Head `dd034d4c8be2da73f2fbc1a1d92034b1dae2a4e2` gemergt. [Post-Merge-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48965180686) für `7e85bd0` bestand ebenfalls 34/34 Jobs. Das neue Modul gehört einmal zur Gruppe `workflows`.
- Die erste [PR-Matrix](https://github.com/n05a-design/chess-and-chains/actions/runs/48962118443) zeigte auf X11 einen konkurrierenden automatischen Öffnungsauftrag im Test und Tk-Finalisierung außerhalb des Tk-Threads. Der Folgestand plant Render- und Queue-Folgeschritte ohne selbstreferenzielle Closures. Der Test erzeugt einen leeren Workspace und beobachtet die erste Brettdarstellung direkt. Im [zweiten Lauf](https://github.com/n05a-design/chess-and-chains/actions/runs/48962662548) blieb unter X11/Python 3.11 die Finalisierung von Tk-Objekten aus vorigen Testfällen sichtbar. Die E2-Fixture sammelt nach Rückkehr des vorigen Testfalls auf dem Tk-Thread, analog zum Produktionsstart, und wertet unbehandelbare Ausnahmen während der Fixture als Fehler. Im [dritten Lauf](https://github.com/n05a-design/chess-and-chains/actions/runs/48963070120) waren die Plattform-GUI-Gruppen grün. Die instrumentierte große Kaltvalidierung überschritt das 10-Sekunden-Wartefenster des Tests. Das Fenster beträgt für diesen Fall 45 Sekunden. Heartbeat-Assertion, 120-Sekunden-Watchdog, Gruppenbudget und Coverage-Floor gelten weiter.
- Lokale Ruff-, mypy-, Policy-, Dokumentlink-, Starter-, Compile- und Provenienzprüfungen erfolgreich. Glide Shell regulär und mit `-O`, Glide Bento, CLI-Version und Headless-Check erfolgreich.
- Native macOS-Prüfungen mit synthetischen Profilen: 860 × 700 Hell/EN und 1280 × 800 Dunkel/DE, Ladeanzeige und Abbruch, Arbeitsplatzwechsel, SettingsView, Wiederaufnahme und Studien-Shutdown. Native Fensterbilder und die separate D110-Probe mit echten Ressourcen sind im Übergabepaket dokumentiert. Die Automatik erfüllt keine persönliche Bedienabnahme.
- Risiko: Beim kalten Öffnen großer Studien bleibt das Brett bis zur vollständigen Validierung im Ladezustand. Die Navigation ist in dieser Phase bedienbar. Scope dieses Pakets ist der Studien-Öffnungspfad.

## Ablage, Rückkehr und Folgeauftrag

- Rohdaten, Prüfprotokolle, Quellnachtrag, SHA-256 und CI-Zuordnung liegen unter `.integration-handover/V0.5.0-E2-Async-Studies-2026-12-12/`. Der dortige Status nennt lokale Integrität, File-Provider-Status und Cloudabruf getrennt.
- Rückkehr im integrierten Fall per regulärem Revert der E2-Änderungen. `f5aa4701` reproduziert den alten synchronen Pfad mit demselben Studienformat. Zur Prüfung ein temporäres Profil und dieselbe Messfixture verwenden.
- E3 bearbeitet Start- und Ressourcenperformance auf Basis des integrierten E2-Stands. E4 (Rendering), Produktverbesserungen, physische Eingabe, High-DPI, Screenreader und persönliche macOS-/Windows-Abnahme haben eigene Gates.

## Glide-Abschlussvertrag

| Punkte | Befund |
| --- | --- |
| 1–3 | Anforderungen, Host-Implementierung und SQLite-/Thread-Entscheidung oben beschrieben. |
| 4 | Bestehende Glide-Stile, native Widgets, lokalisierter Status und Abbruch. |
| 5–7 | Gezielt getestete Studienabläufe, D110, CAS und Validierung des vorhandenen Formats. |
| 8–9 | Produkt V0.4.1 und aktiver Framework-Pin gelten weiter. Ein Registereintrag für neue gemeinsame Komponenten entfällt, da E2 den Chess-Host und die Studien-Fachlogik betrifft. |
| 10–12 | Bericht, Planung, Handover und Skills nachgeführt. Der sichtbare Ladezustand erklärt die Bedienung direkt im Editor. |
| 13–14 | Provenienzprüfung am bestehenden Checkpoint. Neue Paketressourcen und Änderungen am Datenformat entfallen für E2. |
| 15–18 | Getrennter Arbeitsbaum, Roadmap, Entscheidung im Bericht und CHANGELOG. ADR-009 und ADR-010 gelten als bestehende Owner-Entscheidungen. |
| 19–22 | Native Prüfungen, CI, Übergabe, Sicherung und Lieferstand sind anhand der Protokolle am PR-Head zuzuordnen. Öffentliche Freigabe und Versionswechsel sind separate Aufträge. |

Implementierung, Messskript, Tests und Bericht wurden mit Codex erstellt. Die Produkt- und Merge-Freigaben liegen beim Owner.
