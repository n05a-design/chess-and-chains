# Performance E2 – Asynchrones Laden großer Studien

- **Stand** 12.12.2026 · V0.4.1 · Branch `perf/v05-async-study-loading`
- **Basis** `f5aa47014add939110abfac8a127f13bfe29b8da` · [PR #89](https://github.com/n05a-design/chess-and-chains/pull/89), [PR-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48957775540), [Post-Merge-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48959299591)
- **Status** IMPLEMENTED und lokal TESTED. CI-Ergebnis und der geprüfte Remote-Head stehen im PR und im OneDrive-Nachweis. Persönliche Produktabnahme offen.

## Ausgangslage und Entscheidung

Auf der Basis wurden SQLite-Lesen, Deserialisierung, Zugvalidierung, SAN und die Tk-Baumoperationen im Tk-Thread ausgeführt. Die bisherigen Untersuchungen erklären den Engpass und die bereits vorhandene Wiederverwendung des Notationscaches. E2 bezeichnet hier das Performance-Paket für Studien. [Phasenmessung Linux](2026-12-10_E-performance-phasenmessung.md) · [Native Windows-Qualifikation](2026-12-11_V05-windows-native-qualification.md)

Die Anwendung verwendet eine eigene, verzögert angelegte Glide-`TaskQueue` mit einem Worker und bindet sie in die bestehende D110-Barriere ein. Der Worker öffnet SQLite im Read-only-Modus, prüft Studie, Partie und Revision in einer Lesetransaktion und deserialisiert die Baumknoten aus diesem Snapshot. Die Verbindung wird auf dem Worker geschlossen, bevor die Zugprüfung und Notation beginnen. Die Hauptverbindung bleibt bei Tk. Fehlerhafte Reihenfolge, Datenlimits, Baumstruktur, FEN, legale Zugfolgen, Annotationen und Ergebnisvalidierung verwenden die bestehenden Prüfpunkte. Der 4er-LRU bleibt für erfolgreich validierte Notation aktiv.

Der Ladeauftrag hält Datenbankpfad, Studien-ID, Spiel-ID, Revision und Knotenanker. Ein Token pro Auftrag und die Identität des geöffneten Profils begrenzen Ergebnisübernahme und Darstellung. Die Worker prüfen das Token und das Shutdown-Signal beim Lesen von Zeilen, bei der Notation und bei der Pfadwiedergabe. Die UI prüft die Revision vor dem Zeichnen und schreibt die Knotenauswahl mit einem atomaren Revisions- und Existenzvergleich nach Fertigstellung des Baums. Weiterhin gilt der vorhandene CAS-Vertrag für Studienänderungen. Ein Wechsel, das Verlassen des Workspace und seine Zerstörung verwerfen den laufenden Auftrag und ausstehende Render-Callbacks. Bei Rückkehr startet der Workspace einen neuen Auftrag mit dem erhaltenen Anker.

Der Editor zeigt den lokalisierten Ladezustand mit Abbruch unter der Partienauswahl. Er zeichnet das gültige Brett vor Abschluss des Variantenbaums. Tk erstellt den Baum über AfterScope in 5-ms-Budgets mit einer zusätzlichen Zeilenobergrenze. Bearbeitungsaktionen werden nach Fertigstellung freigegeben. Der Host behält die normale AppRoute sowie Variantenreihenfolge, Anmerkungen, NAGs, Brettmarkierungen, Analyseübergabe und Connected Learning bei. Branch- und Partiebearbeitung verwenden die bestehenden Pfade. Das Speicherschema und die Profileinstellungen benötigen keine Migration.

## Reproduzierbare Messung

`scripts/perf_phases.py --groups study_ui --runs 3 --out <JSON>` misst denselben gemappten Editor per `open_study()` auf der Basis und auf dem E2-Stand. Apple M2, 8 GB, macOS 27.2.1, CPython 3.14.5, Aqua Tk 9.0.3. Beide Läufe nutzen die deterministischen Studien aus `benchmark_study_restore.make_study` mit 421 und 9.323 Knoten. Jeder Lauf startet einen frischen Interpreter und temporäre SQLite-Profile. Kalt bedeutet geleerter Notations-LRU, warm bedeutet ein erneutes Öffnen im gleichen Prozess. Der Cache des Betriebssystems wird nicht geleert. Angegeben wird der Median aus drei Läufen je Fall.

Quellstand der E2-Messung `a0c1e3ded29604c0b1f4f4bea7849bc3087f442e`. Rohdaten enthalten alle Einzelmessungen und den Basisstand.

Alle Zeitwerte in ms, jeweils Basis → E2.

| Studie | Erster Idle | Gültiges Brett | Vollständiger Baum | Eventloop p50 | p95 | Max. | Spitzen-RSS (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 421 kalt | 99,8 → 2,5 | 95,7 → 105,8 | 99,6 → 147,7 | 89,6 → 39,1 | 89,6 → 45,6 | 89,6 → 45,6 | 311,5 → 320,6 |
| 421 warm | 7,4 → 2,2 | 6,3 → 39,7 | 7,4 → 54,0 | 4,3 → 23,1 | 4,3 → 28,1 | 4,3 → 28,1 | 311,5 → 321,7 |
| 9.323 kalt | 1999,3 → 2,6 | 1996,8 → 2015,9 | 1999,2 → 2336,6 | 1989,1 → 33,5 | 1989,1 → 65,0 | 1989,1 → 71,4 | 311,5 → 322,0 |
| 9.323 warm | 83,9 → 1,9 | 82,6 → 79,7 | 83,8 → 391,7 | 73,8 → 23,2 | 73,8 → 30,3 | 73,8 → 30,3 | 319,9 → 325,8 |

| Studie | SQLite-Lesen | Deserialisierung | Validierung und Notation | Darin Zugprüfung und Anwendung |
| --- | ---: | ---: | ---: | ---: |
| 421 kalt | 0,7 → 0,7 | 1,9 → 1,8 | 83,7 → 90,6 | 44,4 → 47,8 |
| 421 warm | 0,7 → 0,7 | 1,7 → 1,7 | 0,0 → 0,0 | 0,0 → 0,0 |
| 9.323 kalt | 8,2 → 9,5 | 35,4 → 34,1 | 1913,7 → 1951,7 | 960,1 → 979,3 |
| 9.323 warm | 8,2 → 9,2 | 34,3 → 34,5 | 0,0 → 0,0 | 0,0 → 0,0 |

Beim kalten großen Öffnen fiel die erste Tk-Reaktion von 1.999,3 auf 2,6 ms. Der langsamste einzelne Timer lag nach E2 über alle Messläufe bei 99,2 ms. Der kalte p95 von 65,0 ms blieb über dem Entwicklungsziel von 50 ms. In dieser Phase laufen Python-Zugvalidierung und die native Aqua-Ereignisschleife gleichzeitig. Die Messung trennt ihre jeweiligen Beiträge zur Timerverzögerung nicht. Der vollständige Baum braucht unter Aqua durch die zeitlich verteilten Tk-Callbacks länger, insbesondere beim warmen Öffnen.

Der Phasenwert SQLite misst die separate lokale Zeilenabfrage, Deserialisierung umfasst Node- und StudyGame-Konstruktion. Die separat instrumentierten `ChessGame.play()`-Aufrufe umfassen Zugprüfung und Anwendung und sind im Gesamtwert Validierung/Notation enthalten. Die Messung des Tk-Timers beginnt mit dem Öffnen und verwendet 10-ms-Sollintervalle. Ein synchroner Öffnungspfad kann den Timer bis zum Abschluss blockieren, deshalb enthält die Basis teils nur eine Messung pro Lauf. Der erste Idle ist der beobachtete Tk-Reaktionszeitpunkt, keine Messung des Bildschirm-Compositors. Spitzen-RSS ist der Prozesshöchstwert und umfasst Fixture, App und Editor.

## Prüfungen und Freigabe

- Main wurde am Beginn mit 34/34 erfolgreichen Jobs einschließlich Checks gate verifiziert. PR #88 und #89 waren bereits integriert.
- Lokale gezielte Prüfung auf Aqua Tk 9.0.3 mit `python -m unittest -v tests.test_async_studies …` und sechs vorhandenen Studienregressionen in `tests.test_app_integration`: 14 Tests, Exit 0. Die neuen Tests decken unter anderem die 9.323-Knoten-Fixture, erstes Brett vor Baumabschluss, Revisionsänderung und Löschung, SQLite- und Zugfehler, schnelle Wechsel, Abbruch, Profilbarriere, Neustart und gespeicherte Markierungen ab. Die vorhandenen Tests prüfen unter anderem Analyse und Connected Learning.
- `scripts/ci_tests.py`: Inventar 1.075 Tests, `headless` 726 Tests und `pytest` 11 Tests jeweils Exit 0. Native GUI-Gruppe `shell`: 112 Tests, OK. Die vollständige Plattformmatrix folgt im PR. Das neue Modul gehört einmal zur Gruppe `workflows`.
- Lokale Ruff-, mypy-, Policy-, Dokumentlink-, Starter-, Compile- und Provenienzprüfungen erfolgreich. Glide Shell regulär und mit `-O`, Glide Bento, CLI-Version und Headless-Check erfolgreich.
- Native macOS-Prüfungen mit synthetischen Profilen: 860 × 700 Hell/EN und 1280 × 800 Dunkel/DE, Ladeanzeige und Abbruch, Arbeitsplatzwechsel, SettingsView, Wiederaufnahme und Studien-Shutdown. Native Fensterbilder und die separate D110-Probe mit echten Ressourcen sind im Übergabepaket dokumentiert. Die Automatik erfüllt keine persönliche Bedienabnahme.
- Risiko: Beim kalten Öffnen großer Studien bleibt das Brett bis zur vollständigen Validierung im Ladezustand. Die Navigation ist in dieser Phase bedienbar. Scope dieses Pakets ist der Studien-Öffnungspfad.

## Ablage, Rückkehr und Folgeauftrag

- Rohdaten, Prüfprotokolle, Quellnachtrag, SHA-256 und CI-Zuordnung liegen unter `.integration-handover/V0.5.0-E2-Async-Studies-2026-12-12/`. Der dortige Status nennt lokale Integrität, File-Provider-Status und Cloudabruf getrennt.
- Rückkehr im integrierten Fall per regulärem Revert der E2-Änderungen. `f5aa4701` reproduziert den alten synchronen Pfad mit demselben Studienformat. Zur Prüfung ein temporäres Profil und dieselbe Messfixture verwenden.
- Nach Owner-Review folgt E3 für Start- und Ressourcenperformance. E4 (Rendering), Produktverbesserungen, physische Eingabe, High-DPI, Screenreader und persönliche macOS-/Windows-Abnahme haben eigene Gates.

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
