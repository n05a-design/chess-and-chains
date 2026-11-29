# Connected Learning · lokale Abnahme

Dieser Bericht hält die Erstabnahme fest. Die späteren Korrekturen und
Prüfungen stehen im [Final Integration Gate](2026-11-29_V-final-integration-gate.md).

## A. Basis und Arbeitsumgebung

Implementierungsbasis ist `origin/main` bei
`d434286a5ab60eb65c2c4b21a1dcd2de5eda88ee` nach PR #28. Der separate
Worktree befindet sich unter
`~/.codex/worktrees/chess-and-chains-connected-learning` auf
`codex/connected-learning`. Die führende Spezifikation ist
`Chess-and-Chains_Master-Prompt-V_Connected-Learning.md`, 2.734 Zeilen,
SHA-256 `644399f66d306bc6037a2ea81a1dd22683fd1812131d67c0e0bfd3c39bdb0c4e`.
Der frühere [Arbeitsstand](2026-11-28_V-connected-learning-arbeitsstand.md)
dokumentiert die Wiederaufnahme. Die Baseline-CI und der IV-A-Bericht
bleiben als historische Nachweise erhalten.
[Main-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/46185911020) ·
[IV-A](2026-11-28_IV-A-stockfish-integration-compliance.md)

## B. Umsetzungsmatrix

| Arbeitspaket | Umgesetzter und geprüfter Umfang |
| --- | --- |
| F19.1 | Kandidatenstatus, regelbasierte Mattaufgaben und begrenzte Engine-Übungen mit historischer Ausgangsstellung |
| F19.2 | Legale Lösungszweige, mehrere Erstzüge, geprüfte Gegnerantworten und separates Feedback für ungeprüfte Züge |
| F19.3 | Persönliche Revisionssammlung, Favorit, Archiv, Entfernen mit erhaltener Historie und erneute Validierung |
| F20.1 | Unabhängige, fortsetzbare Ketten mit fester Auswahl und transaktionalen Checkpoints |
| F20.2 | Deterministische Quotenauswahl mit Gründen, Filter und Angebot eines Ratingbereichs |
| F20.3 | UTC-basierte Fälligkeitsabfragen samt lokaler Tagesgrenzen und einmaliger Wertung |
| F20.4 | Gemeinsamer Resolver für persönliche Revisionen und Katalogschlüssel |
| F21.1 | Themen und Gesamtstatistik aus derselben Versuchshistorie |
| F21.2 | Heuristisches Schwächenprofil mit Mindestdatenbasis und Einbindung in die Auswahl |
| F21.3 | Tagesverlauf und getrennte Erst- und Wiederholungsquoten |
| F21.4 | Tk-freie Fachverträge und bestehende Tk-App mit Menü „Vernetztes Lernen“ |

## C. Persönliche Übungen

Die vorhandene Analyse-Registry liefert eine freigegebene Konfiguration.
Ein frischer MultiPV-Auftrag und gezielte UCI-Zugvergleiche verwenden
die exakte Bewertungswahl aus IV-A. Persönliche Übungen zeichnen Methode,
Quelle, Binary-Hash, Referenz, effektive Optionen und Suchbudget auf.
Bewertete Aufgaben sind aus dem gespeicherten Lösungsbaum trainierbar.
Alternative Lösungen erhalten passende eigene Zweige. Regelbeweise
werden vor der Rücksicherung erneut geprüft. Ungeprüfte legale Züge
werden gesondert angezeigt.

## D. Trainingssystem

Ketten können kuratiert, persönlich, gemischt, thematisch, fälligkeits-
oder schwächenorientiert erstellt werden. Eine Inhaltsrevision
erhält einen eigenen Kettenstand. Fortsetzung bindet die ursprüngliche
Aufgabenreihenfolge, Lösungsidentitäten und Auswahlgründe. Der
Kettencheckpoint erhält die aktive Aufgabe samt Zügen, Fehlern,
Hinweisen und aktiver Zeit. Eine Abfrage nach fehlenden Quellen
lässt den Stand zur späteren Fortsetzung erhalten.

## E. Statistik

Die wiederholbare Berechnung verwendet historische Themen aus neuen
Versuchen. Dieselbe Aufgabe mit altem und neuem Inhalt besitzt
unterschiedliche Schlüssel. Historische Einträge ohne Themen werden
als eingeschränkte Datenlage ausgewiesen. Die Gesamtstatistik zählt
einen Versuch einmal, während Themen jeweils ihren eigenen Anteil
erhalten. Nenner, Policy und Schwellen stehen im
[Lernsystemvertrag](../architecture/CONNECTED_LEARNING_CONTRACT.md).

## F. Migration und Sicherung

SQLite v9, v10 und v11 ergänzen Aufgabenrevisionen, Kettendefinitionen,
Abschlüsse sowie historische Versuchszustände. Die bestehende
Migrationslogik erzeugt eine Sicherung vor der Migration und prüft die
Schema-Schritte transaktional. Die bestehende Profilsicherung übernimmt
persönliche Inhalte und historisch referenzierte externe Pack-IDs.
Der produktive Katalog und lokale Registry-Dateien bleiben getrennte
Artefakte. Für eine Rückkehr zum älteren Programmstand ist die
Vormigrationssicherung zu verwenden und der neue Profilstand separat
aufzubewahren.

## G. Reale Abnahme auf Apple Silicon

Der Prüfprozess lief in einem eigenen Profil unter `sandbox-exec`
mit `deny network*` und prüfte den Netzblock per Socket. Er übernahm
die freigegebene IV-A-Registry per SQLite-Backup und kopierte das
bereits indizierte IV-B-Pack. Der Prüfer verglich die Quellen davor
und danach. Neue externe Daten oder Binaries waren nicht Teil des Laufs.

Alle zehn Szenarien V01–V10 bestanden im Headless-Prüfer (Exitcode 0).
Stockfish 19 führte 17 UCI-Suchen aus. Beim späteren
Lösen und im Zielprofil nach Restore waren es 0.
Akzeptierte Erstzüge der Engine-Übung waren
`b1c3`, `e2e3`, `e2e4`. Der getrennte
Regelbeweis akzeptierte `f4b8` und `f4f8`. Die Kette enthielt die fällige
Aufgabe, eine persönliche Revision und eine neue Katalogaufgabe. Das
Backup bewahrte 21 Lernversuche. Das isolierte Zielprofil
erkannte den fehlenden Katalog und konnte die gespeicherte persönliche
Aufgabe ohne Engine lösen.

- Engine-Binary SHA-256 `8eed61129d1493c5d1f2fd9323f0c54c47ac49319911fbde18c6b9c87e8b13c5`.
- Lichess-Payload SHA-256 `2ebc99d811d159e42a39ae33acb280c2e6a410826d9c67f24386924343b338a6`.

| Messpunkt | Erste Messung | Median aus drei Messungen |
| --- | ---: | ---: |
| Validierten Index öffnen | 17,88 ms | 13,57 ms |
| Persönliche Sammlung laden | 8,23 ms | 8,01 ms |
| Revision laden | 8,39 ms | 8,39 ms |
| Adaptive Auswahl mit 10 Aufgaben | 73,58 ms | 69,09 ms |
| Adaptive Auswahl mit 50 Aufgaben | 68,10 ms | 68,10 ms |
| Kette starten | 0,16 ms | 0,11 ms |
| Kette fortsetzen | 3,10 ms | 3,10 ms |

Einzelschreibmessung 0,92 ms, Backup
5,85 ms und Restore 259,32 ms. Die erste
Messung ist der erste Aufruf im Prozess. Der OS-Dateicache wurde nicht geleert.

| Synthetische Historie | Lesen | Fälligkeit einschließlich Lesen | Themen/Gesamtstatistik | 30-Tage-Historie |
| --- | ---: | ---: | ---: | ---: |
| 100 | 1,34 ms | 1,51 ms | 0,34 ms | 0,87 ms |
| 1.000 | 10,71 ms | 16,46 ms | 4,53 ms | 3,66 ms |
| 10.000 | 82,75 ms | 94,27 ms | 29,60 ms | 19,26 ms |

Das Schwächenprofil wird aus der berechneten Statistik abgeleitet.
Das gemessene Zeitintervall lag bei den drei synthetischen Historien
unter der Auflösung von 0,01 ms. Die Rohmessungen und die konkreten
Aufgaben-IDs stehen im lokalen `offline.json`.

Reproduktionsbefehl im Worktree:

```sh
iva="$HOME/.local/share/chess-and-chains-iv-a/2026-11-28/stockfish-19"
PYTHONPATH=src PYTHONWARNINGS=error::ResourceWarning \
  sandbox-exec -p '(version 1) (allow default) (deny network*)' \
  python3 scripts/verify_connected_learning.py \
  --artifact-root "$HOME/.local/share/chess-and-chains-iv-b/2026-11-28" \
  --registry "$iva/test-profile/learning/engine_registry.sqlite3" \
  --engine-id "$(cat "$iva/provenance/engine-id.txt")"
```

## H. Qualitätssicherung

Der geprüfte Funktionscommit ist
`a0fdca2e7cea2e1de2657163d270f78725664722`. Umgebung macOS 27.2.1
(26B131), Apple Silicon und Python 3.14.5. Die App-Tests verwendeten
`CHESS_AND_CHAINS_DATA_DIR` mit temporärem Profil,
`PYTHONPATH=src` und native Anzeige für die GUI-Suite.

| Prüfung | Ergebnis | Exitcode |
| --- | --- | ---: |
| `python3 scripts/ci_tests.py inventory` | 497 Tests mit Runner-Zuordnung | 0 |
| `python3 scripts/ci_tests.py headless` | 325 Tests | 0 |
| `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 scripts/ci_tests.py gui` | 161 native Tk-Tests | 0 |
| `python3 scripts/ci_tests.py pytest` | 11 Figurensatztests | 0 |
| `python3 -m glide_shell.selftest` und `python3 -O -m glide_shell.selftest` | je 13/13 | 0 |
| `verify_starter.py`, `verify_document_links.py`, `check_policy.py` | Projektstruktur, Links und Policy | 0 |
| `python3 -B scripts/build_brand_assets.py --check` | 41 Markenexporte aus drei Mastern geprüft | 0 |
| `python3 -m compileall -q src app scripts tests` | Python-Quellen kompiliert | 0 |
| `python3 -m chess_and_chains --version` und `--headless-check` | V.0.3.0 und Headless-Start | 0 |

Die Runner-Logs, Exitcodes und der JSON-Bericht wurden unter
`~/.local/share/chess-and-chains-v/2026-11-28/qa/final.dVIVkp`
abgelegt. Die anschließenden Dokumentationsänderungen verändern den
geprüften Funktionscode nicht.

## I. Geschützte Bestandteile und Prüflücken

Glide Shell, Markenassets, Figurensets, Projektlizenz und CI-Workflow
wurden im Diff gegen Main geprüft. Der OneDrive-Checkout war kein
Entwicklungsworktree. Der Branch bleibt lokal. Die plattformübergreifende
Matrix für diesen Branch und native Stockfish-Abnahmen außerhalb
Apple Silicon stehen aus. ADR-001, Q-001 und Q-023 bleiben offen.

Die Engine-Prüfung ist bewusst auf ihre untersuchten Erstzüge beschränkt.
Die Statistikansicht zeigt einen Wochenverlauf. Ausführlichere
Vergleichszeiträume benötigen weitere Bedienintegration. Persönliche
Titel und Notizen sind im Datenvertrag vorhanden. Die Sammlung
bearbeitet aktuell Favorit, Archivstatus und Entfernen direkt.
Nicht jeder im Master-Prompt aufgezählte Sonderfall wurde als eigener
nativer UI-Ablauf geprüft. Die zehn Offline-Szenarien laufen über die
Headless-Fachverträge. Die ergänzende native Prüfung deckt Öffnen,
Pause, Fortsetzen, alternative Lösung und gespeicherte Wertung ab.

## J. Übergabe

Die konkrete Anwendungsschnittstelle steht im
[Bento-Vertrag](../architecture/BENTO_INTEGRATION_READINESS.md).
Der geordnete nächste Prüfschritt ist die Branch-Matrix mit
Python 3.11 und 3.14 auf Windows, Linux und macOS nach Freigabe einer
Veröffentlichung. Danach die verbleibenden Bedien- und
Auswertungsdetails anhand des Master-Prompts abgleichen. Native
Stockfish-Prüfungen und die öffentliche Distribution bleiben eigene
Entscheidungen. Die Änderungen wurden KI-unterstützt erstellt.
