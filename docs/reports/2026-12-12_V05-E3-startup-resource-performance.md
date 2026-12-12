# Performance E3 – Start und Offline-Ressourcen

**Stand 12.12.2026 · V0.4.1 · Basis `7e85bd0671328dcde29c14e1dcd86d4b5bb92e2b` · gemessener Produktcommit `f157bfdf84360a5bdc2d534f9538fc01707a7951`**

E3 bearbeitet den regulären Windows-Start mit Stockfish 19, dem echten NNUE und dem Offlinekatalog `lichess-core-20k` mit 20.000 Rätseln. Der historische Windows-Bericht führte 197,6 ms Eventloop-p95 und 30 Verzögerungen über 100 ms an. Auf dem aktuellen E2-Main war der Befund mit 166,6 ms p95 und 84 Verzögerungen über 100 ms im Median reproduzierbar. [Historische Windows-Qualifikation](2026-12-11_V05-windows-native-qualification.md)

## Ursache und Eingriff

- Die Rätsel-Zugprüfung dominierte den Erststart. Im Profil entfielen rund 12,6 s auf rund 219.000 Aufrufe der Zugkandidatenerzeugung. Der bisherige Pfad erzeugte alle Kandidaten sowohl für die Prüfung, ob die Partie noch legal fortsetzbar war, als auch beim Ausführen eines einzelnen Zuges. Die Kandidatenerzeugung liefert jetzt Figuren einzeln. Die Existenzprüfung endet beim ersten legalen Zug, und die Prüfung eines konkreten Zugs erzeugt Kandidaten nur für dessen Ausgangsfeld. `ChessGame.play` prüft weiterhin Partieende, Legalität und den resultierenden Zustand.
- Die hohe Zahl langer Eventloop-Verzögerungen trat während des Worker-Abschnitts auf. Ein Abschluss-Callback dauerte in der getrennten Baseline-Spur rund 62–80 ms kalt. Er erklärt die wiederkehrenden Aussetzer während der Validierung nicht. Der abbrechbare Parser gibt Tk alle 16 Zeilen eine kurze Ausführungszeit (1 ms per `sleep`). Er prüft das Abbruchsignal weiterhin in jedem Block und vor der Veröffentlichung. Das Vorabexperiment mit `Event.wait(0.001)` verhinderte Aussetzer, dauerte beim Windows-Timer aber etwa 15 ms pro Pause. Ein separater Messprozess oder Änderungen am Interpreter-Scheduler waren für die Implementierung entbehrlich.
- Home baut beim ersten Öffnen die Datenprojektion einmal auf. Beim Abschluss von Provisionierung und Katalogwechsel aktualisiert der Host Ressourcenzustand, Tagesrätsel und Engine-Aktionen gezielt und spart den erneuten Aufbau der übrigen Karten und des Spielbretts. Home zeigt auch Bereitstellungsprobleme neben dem Ressourcen-Einstieg. Der Nachweis einer erfolgreichen Registry-Prüfung genügt für den Status »Bereit«, weil UCI eine Versionsangabe optional lässt.

## Vergleich unter Windows

Windows 11 Build 26300, Ryzen 7 5800X3D mit 16 logischen CPUs, CPython 3.14.7 und Tk 9.0.4. Beide Revisionen liefen am selben Rechner und im selben Worktree mit derselben lokalen Bundle-Kopie, je drei Prozesspaare mit frischem Profil und anschließendem Neustart auf diesem Profil. Der System-Dateicache blieb unter Windows-Verwaltung. Die lokale Einrichtung der Test-venv überlappte einen Teil der ersten Serie. Beide Messreihen verwendeten direkt denselben CPython-Interpreter. Die separate Tk-Ablaufspur wurde durchgängig nach der Einrichtung erhoben. Der Test misst Startseite und Fenster des realen Entwicklungsstarts, einschließlich Prozessstart; der native D110-Test nutzt ebenfalls echte Ressourcen. Die Werte zeigen den Median mit den drei Einzelmessungen in Laufreihenfolge. Der erste E3-Vergleich lief vollständig auf `e5be9bb1566997cacca9d3948136d0f895cd8ce9`. Die Warmstart-Spur zeigte zwei Home-Aktualisierungen mit identischem Tagesrätsel. Am finalen Produktcommit wurde die Tk-Gruppe mit unveränderter Messmethode wiederholt, nachdem Home das Tagesrätsel nur noch bei geändertem Katalogstatus oder Pack aktualisiert und der Host eine unveränderte Engine-Auswahl nicht mehr zurückschreibt. Die isolierten Messphasen betreffen den unveränderten Schach- und Provisionierungskern.

```text
py -3.14 scripts/perf_phases.py --bundle auto --runs 3 --out <JSON>
py -3.14 scripts/perf_phases.py --bundle auto --groups ui --runs 3 --out <JSON>
```

| Regulärer Tk-Start | Main | E3 |
| --- | ---: | ---: |
| Kalt · Interpreter bis Importbeginn, s (Differenz) | **0,143** (0,143 / 0,169 / 0,121) | **0,130** (0,127 / 0,130 / 0,147) |
| Kalt · UI-Importe, ms | **441,1** (441,1 / 519,8 / 388,0) | **398,2** (398,2 / 399,4 / 391,5) |
| Kalt · Tk-Root seit Prozessstart, s | **0,675** (0,675 / 0,797 / 0,591) | **0,627** (0,619 / 0,675 / 0,627) |
| Kalt · Fenster sichtbar, s | **1,649** (1,649 / 1,802 / 1,393) | **1,897** (1,897 / 1,920 / 1,761) |
| Kalt · Dashboard bedienbar, s | **1,656** (1,656 / 1,809 / 1,399) | **1,908** (1,908 / 1,929 / 1,770) |
| Kalt · Ressourcen in UI bereit, s | **19,988** (19,988 / 21,411 / 16,108) | **15,094** (18,535 / 15,094 / 14,704) |
| Kalt · Eventloop p50, ms | **12,0** (12,0 / 12,1 / 12,0) | **9,9** (9,9 / 10,8 / 8,9) |
| Kalt · Eventloop p95, ms | **166,6** (166,6 / 195,5 / 166,4) | **18,9** (21,0 / 18,9 / 17,4) |
| Kalt · Eventloop max., ms | **215,1** (215,1 / 536,7 / 215,1) | **151,5** (170,0 / 151,5 / 117,1) |
| Kalt · Verzögerungen >100 ms | **84** (85 / 84 / 71) | **2** (5 / 2 / 1) |
| Warm · UI-Importe, ms | **406,9** (510,0 / 406,9 / 397,7) | **388,6** (388,6 / 392,8 / 375,2) |
| Warm · Tk-Root seit Prozessstart, s | **0,636** (0,782 / 0,636 / 0,632) | **0,604** (0,604 / 0,613 / 0,577) |
| Warm · Fenster sichtbar, s | **1,419** (1,796 / 1,419 / 1,403) | **1,333** (1,824 / 1,316 / 1,333) |
| Warm · Dashboard bedienbar, s | **1,555** (1,999 / 1,555 / 1,525) | **1,388** (1,882 / 1,376 / 1,388) |
| Warm · Ressourcen in UI bereit, s | **1,610** (2,066 / 1,610 / 1,583) | **1,450** (1,972 / 1,438 / 1,450) |
| Warm · Eventloop p50, ms | **12,9** (13,0 / 12,9 / 11,5) | **9,5** (21,0 / 9,5 / 5,8) |
| Warm · Eventloop p95, ms | **19,7** (19,7 / 19,4 / 20,2) | **28,6** (31,6 / 28,6 / 17,6) |
| Warm · Eventloop max., ms | **20,3** (22,0 / 20,0 / 20,3) | **33,1** (33,1 / 46,9 / 19,9) |
| Warm · Verzögerungen >100 ms | **0** (0 / 0 / 0) | **0** (0 / 0 / 0) |

| Isolierte Phasen (ms) | Main | E3 |
| --- | ---: | ---: |
| Engine SHA-256 | **88,1** (111,7 / 88,1 / 78,3) | **77,5** (83,3 / 77,4 / 77,5) |
| NNUE SHA-256 | **77,8** (84,0 / 77,8 / 74,1) | **73,2** (74,6 / 73,2 / 70,8) |
| Rätseldatei SHA-256 | **9,5** (18,1 / 9,5 / 8,8) | **8,4** (8,8 / 8,4 / 8,3) |
| Registry-UCI-Probe einschließlich ihrer Integritätsprüfungen | **1062,7** (1062,7 / 1083,9 / 916,5) | **921,7** (897,9 / 921,7 / 942,2) |
| Engine-Prozessstart und `uciok`, erster Start | **312,8** (266,8 / 312,8 / 363,7) | **265,2** (265,2 / 298,9 / 263,3) |
| `EvalFile` / `isready`, erster Start | **275,1** (244,2 / 275,1 / 310,9) | **249,9** (249,9 / 275,5 / 239,0) |
| Deserialisierung ohne Zugreplay | **704,4** (760,3 / 704,4 / 523,7) | **509,1** (575,0 / 490,9 / 509,1) |
| Zugreplay (Differenz zur Deserialisierung) | **13743,0** (13743,0 / 15609,6 / 10978,1) | **8373,2** (10079,6 / 8146,7 / 8373,2) |
| SQLite-Index erstellen | **2316,6** (2316,6 / 3221,1 / 2176,0) | **2348,8** (2163,0 / 2682,9 / 2348,8) |
| Engine-Provisionierung, kalt | **1122,8** (1122,8 / 1278,9 / 1077,2) | **1127,8** (1127,8 / 1179,6 / 1066,7) |
| Engine-Provisionierung, warm | **176,3** (148,0 / 186,9 / 176,3) | **148,0** (148,0 / 155,6 / 145,2) |
| Rätselpaket-Provisionierung, kalt | **14270,1** (14270,1 / 18747,9 / 14029,3) | **10790,6** (10772,9 / 11668,1 / 10790,6) |
| Rätselpaket-Provisionierung, warm | **48,4** (41,2 / 48,4 / 77,2) | **37,6** (37,6 / 44,1 / 35,8) |

| Ergänzende Tk-Ablaufspur | Main | E3 |
| --- | ---: | ---: |
| Tk-Konstruktor kalt, ms | **51,2** (56,7 / 51,2 / 47,7) | **49,5** (46,3 / 49,5 / 62,4) |
| Engine-Worker bis zum Prüfergebnis kalt, ms | **1086,5** (1342,0 / 1086,5 / 1069,7) | **1291,5** (1062,0 / 1291,5 / 1293,7) |
| Rätselkatalog-Worker bis zum Prüfergebnis kalt, ms | **16110,5** (17458,9 / 16110,5 / 13801,6) | **15178,0** (14204,5 / 15178,0 / 15532,5) |
| Rätselabschluss-Callback kalt, ms | **71,1** (71,1 / 79,7 / 62,4) | **75,2** (50,4 / 75,9 / 75,2) |
| Rätselabschluss-Callback warm, ms | **69,0** (65,5 / 103,4 / 69,0) | **74,6** (75,9 / 74,6 / 63,2) |
| Peak Working Set kalt, MiB | **143,0** (140,8 / 143,1 / 143,0) | **140,7** (143,3 / 140,7 / 140,6) |
| Peak Working Set warm, MiB | **83,8** (83,8 / 81,3 / 83,9) | **81,6** (81,5 / 81,6 / 81,9) |

Der Erststart erreicht im Median 18,9 ms Eventloop-p95. Das Maximum über alle drei Läufe liegt bei 170,0 ms. Das Dashboard ist nach 1,908 s im Median bedienbar. Die vollständige Ressourcenbereitschaft verschiebt sich von 19,988 auf 15,094 s kalt und von 1,610 auf 1,450 s warm.

Die Ziele von 1,5 s bis zur Bedienbarkeit und höchstens 100 ms maximaler Verzögerung bleiben im abschließenden kalten Vergleich offen. Der größte Unterschied bis zum ersten Fenster liegt zwischen fertig gebauter App und Sichtbarkeit (im Median etwa 0,58 s statt 0,38 s innerhalb der jeweiligen Läufe). Hier fallen native Layout- und Zeichenvorgänge an. Die getrennte Ablaufspur dokumentiert die in dieser Serie verbleibenden Schwankungen der Tk-Phasen. Warm waren Dashboard und Ressourcen im Median früher verfügbar. Die kurze Warmstart-Messung hatte dennoch einen höheren p95, mit null Verzögerungen über 100 ms in beiden Serien.

Die separate Tk-Ablaufspur setzt Funktions-Timer und ergänzt Windows Peak Working Set, das `perf_phases.py` auf Windows leer lässt. Ihre Zeiten dienen der Zuordnung zu Worker und Tk. Der uninstrumentierte Vergleich bestimmt die Latenz und Gesamtdauer. UCI-Probe, Hashing und SQLite-Indizierung sind zusätzlich in isolierten Phasen enthalten. Der Vergleich gilt für dieses Windows-System.

## Native Windows-Shutdown-Probe

`py -3.14 scripts/probe_native_shutdown.py <Scratch> --runs 3` bestand 3/3 Läufe auf `f157bfdf84360a5bdc2d534f9538fc01707a7951`. Jeder Lauf brach während des aktiven Stockfish-Hashings ab und öffnete danach dasselbe Profil mit vollständigem Katalog erneut. Abbruch-Schließdauer 441,98, 452,89, 258,58 ms, Wiederanlauf-Schließdauer 358,81, 301,99, 292,72 ms. Alle sechs Schließvorgänge meldeten null verbleibende Worker und `integrity_check=ok` für die Profildatenbank. Die zusätzliche Prüfung fand nach der Probe null Prozesse des Bundle-Stockfish und konnte pro Profil die exklusive Sperre erwerben. Jeder SQLite-Katalog bestand `integrity_check` mit exakt 20.000 Rätseln.

## Integrität, Regressionen und Rückkehr

- SHA-256 für Engine/NNUE und Katalog, UCI-Handshake, Manifest- und vollständige Zugvalidierung, atomare Bereitstellung und die SQLite-Zuständigkeit gelten weiter. Die Datenbank der Anwendung bleibt in Tk-Hand. Die jeweiligen Worker besitzen ihre Katalog- oder Studienverbindungen. Glide TaskQueue und die D110-Barriere decken Abbruch, Callback-Verwerfung und Schließreihenfolge ab.
- Der gezielte GUI-Test hält die Provisionierung deterministisch an, startet ein lokales Spiel, öffnet eine Studie vollständig und prüft nach Freigabe den sichtbaren Bereitschaftsstatus. Weitere vorhandene Prüfungen decken fehlendes oder beschädigtes Bundle, Engine, NNUE, Rätsel, Abbruch, Wiederanlauf und Unified Appearance ab. Die Pflichtmatrix und der Coverage-Floor werden durch `Checks gate` am PR-Head dokumentiert.
- Rückkehr nach einer Integration über einen regulären Revert der E3-Commits. Der belegte Ausgangsstand `7e85bd0` kann mit derselben Bundle-Kopie und separaten temporären Profilen erneut gemessen werden. Das Profil- und Katalogformat ist kompatibel.

## Nachweise und Übergabe

In OneDrive unter `.integration-handover/V0.5.0-E3-Startup-Performance-2026-12-12/` liegen Rohdaten, Profiling, Logs, native D110-Protokolle, CI-Status und der Git-Quellnachtrag mit SHA-256-Manifest. Das Übergabeprotokoll weist lokale Integrität, OneDrive-Client und unabhängigen Cloudabruf getrennt aus.

Der Glide-Abschlussvertrag ist auf Anforderungen, Implementierung, Widgetstatus, Prüfungen, Profilintegrität sowie Roadmap, Skills, CHANGELOG, Übergabe und Quellnachweis angewandt. Framework-Register, Manifeste, Version, Ressourcenbestand und Produktfreigabe gehören zu bestehenden Verträgen. E4 und eine persönliche native Produktabnahme erfolgen separat. Umsetzung und Qualitätssicherung mit Codex.
