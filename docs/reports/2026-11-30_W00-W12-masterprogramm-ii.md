# Masterprogramm II · technische Abnahme und Wiederaufnahme

**30.11.2026 · V.0.3.0 · lokaler Entwicklungsnachweis, teilweise abgeschlossen**

Der bestehende isolierte Worktree war sauber auf d80d7465306bfac6eab0c42ece8a57f30e4bc0b2. Der Zweig codex/chess-chains-masterprogramm-ii wurde daraus erstellt. Der lokale Vorgängerstand bleibt über seinen eigenen Branch adressierbar. Beim lesenden Fetch lag origin/main auf 415c0d6487d6e29fcc3a9a44eaf0b7b4d5c2dfcd. Der vorherige [Nachtbericht](2026-11-30_W00-W12-nachtauftrag.md) belegt 570 Tests auf dem Vorgängerstand. Für Auftrag II gelten die Prüfungen in diesem Bericht. Die Implementierung umfasst bestätigte lokale Fehler in Regelkern, Analyse, Bestandspfaden und Umwandlungsdialog sowie einen Querschnitt der übrigen Pakete. Die volle Tiefe aller 50 Pakete und alle zusätzlichen Abnahmerunden wurden in dieser Etappe nicht erreicht.

### Kanonisches Arbeitsregister und Feature-Inventar

Das [Master-Arbeitsregister](../roadmap/MASTER_PROGRAM_II.json) enthält alle 50 IDs, Status, Ziele, Zuordnungen zu W/F/P/ADR/Q, Nachweise und nächste Aktionen. Es führt den belegten Teilumfang getrennt vom Rest. [Funktionsinventar F01–F26](../roadmap/FUNCTIONAL_CORE.md), [VII+-Produkt-Traceability](../qa/PRODUCT_INTEGRITY_MATRIX.md), [Work Packages W00–W12](../roadmap/WORK_PACKAGES.md), [Architektur](../architecture/ARCHITECTURE.md) und [Fragenregister](../questions/OPEN_QUESTIONS.md) bleiben maßgeblich für Produktumfang und Freigaben.

## Abschlussmatrix

| Arbeitsbereich | Ausgangsstand | Identifizierte Defizite | Implementierte Verbesserungen | Geprüfter Endstand | Nachweis | Commit | Offener Restumfang | Blocker | Owner-Entscheidung | Glide-Abhängigkeit | Release-Relevanz |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A01–A04 Schach und Austausch | Standardregeln, begrenzte Suche, PGN/FEN vorhanden | Tiefensuche konnte direktes Matt übergehen. Hauptvarianten-PGN akzeptierte BOM/Escapezeilen unvollständig. | Wurzelprüfung direkter Mattzüge, PGN-Eingabe korrigiert, externer Differentialrunner | 3.480 Stellungen, 3.579 SAN-Vergleiche und 3.450 Undo-Zyklen im separaten Orakel. | [Regel-Traceability](../architecture/DATA_CONTRACTS.md), [Korpuswerkzeug](../../scripts/verify_chess_reference.py) | Implementierung, unten | Allgemeine tote Stellungen, Suchbudgets, tiefe Fremd-PGN-Abnahme | Vollständiger mathematischer Nachweis offen | Fachliche Behandlung unbekannter Fälle | unabhängig | hoch |
| B01–B05 Engine und Analyse | Mock- und Mac-IV-A-Nachweise, begrenzte Analyse und Cache | Bereitschafts-Timeout hinterließ Prozess. Sekundenauflösung verursachte falsche Cache-Verdrängung. Schreibsperre maskierte einen Cache-Treffer. | Prozessgeneration beendet, Reader-Queue an Generation gebunden. Cache-Zugriff sortiert strikt, lesbarer Treffer bei Schreibkonflikt verwertbar | Timeouts, Restart, Eviction und konkurrierender Writer reproduziert | [UCI-Tests](../../tests/test_uci_engine.py), [Analysetests](../../tests/test_engine_analysis.py) | Implementierung, unten | Kindprozesse, Kalibrierung, echte Analyse | Freigegebene Windows-Engine/Registry | ADR-001, Q-023 | unabhängig | hoch |
| C01–C06 Daten und Lernen | Demo und historischer 20k-Mac-Nachweis | Realdaten auf Zielhost fehlen. Große lokale Lernhistorie und Index brauchten getrennte Messung. | Messungen, Audit-Pfade und Datenstatus erfasst | 20k synthetische Aufgaben, 100k synthetische Lernereignisse und fünf Demos | Benchmark unten, [Lernvertrag](../architecture/CONNECTED_LEARNING_CONTRACT.md) | Implementierung, unten | Taktische Stichprobe, Qualitätsregister, Lern-Workflows, Benchmarks bei größeren Katalogen | Freigegebenes 20k-Artefakt | Q-022 und Pack-Vertrieb | Fachpfad unabhängig | hoch |
| D01–D05 Studien, Repertoire, Endspiele | Studienvarianten, Repertoire und Endgame Lab vorhanden | Export versteckte Nebenlinien in Kommentaren und erzeugte bei bestimmten Titeln ungültige PGNs. | Repertoire schreibt spielbare Studien-PGN-Varianten mit kanonischen Tags. | PGN-Reimport, SQLite-Restore und Herkunft von 20 Repertoirezügen aus der 9.323-Knoten-Studie. | [Studienvertrag](../architecture/STUDY_POSITION_CONTRACT.md), [Tests](../../tests/test_study_pgn.py) | 35f1f6f | Variantenpriorität an Transpositionen, breite Fremd-PGN-Abnahme, Tablebase-Provenienz | Reale Assets für externe Daten optional | Scope der Wissensdaten | Analyseansicht später Bento | mittel |
| E01–E05 Bibliothek, Daten und Sitzungen | SQLite V15 mit CAS und Wiederaufnahme | Workflow-Kombinationen mit echten Ressourcen und großem Archiv offen | PGN- und Uhrkorrektur nutzt bestehende Pfade. Lokale Archive im Offline-Smoke geprüft. | Restore-/Migrationssuite, Archiv und Clock in Tests | [Storage-Tests](../../tests/test_storage.py), [Session-Tests](../../tests/test_game_session.py) | e1ed393 | Lange Archivpartien, Restore-Faults und Altprofil auf Zielgerät | reale Windows-Engine für Ablauf | Mehrprofile Q-012 | Settings-Adapter später | hoch |
| F01–F07 Architektur, QA und Sicherheit | Headless-Port, native Tk-Tests, Strict-Runner | Windows-Loopback-Verweigerung war kein Isolationsnachweis. Regressionstests benötigten Gegenprobe. | Prozesslokaler Socket-Audit als separater Prüfumfang, fünf Gegenproben auf eingefrorenem Altcode | Positivkontrolle geblockt, null auditierte Netzwerkereignisse im Workload. Strict bricht auf Windows ab. | [Testplan](../qa/TEST_PLAN.md) | 0da71e5, faadd93 | OS-Isolation, breitere Mutation, Rendering, Langlauf | Gastumgebung und reale Artefakte | Native Abnahme | Renderer separat | hoch |
| G01–G04 Wettbewerb und Produkt | bisherige qualitative Recherche | Breite Abdeckung und Nutzertests ausstehend | 15 Angebote mit Primärquellen sowie Feature-Gaps und überprüfbare Nutzungshypothesen | dokumentarischer Vergleich | [Wettbewerbs- und Gap-Matrix](../research/COMPETITOR_ANALYSIS.md) | Dokumentationscheckpoint | Produktinstallationen und vollständige Lizenz-/DPI-/Preismatrix | Zielgruppen und Zielgeräte | Positionierung und Scope | unabhängig | mittel |
| H01–H04 Kommunikation und Katalog | ältere Planungsclaims, Markenregister vorhanden | aktuelle Texte und neutraler Datensatz fehlten | DE/EN, SEO/FAQ, Katalogentwurf und Launch-Checkliste | 41 Markenoutputs belegt. Entwürfe lokal. | [Launch-Entwurf](../marketing/LAUNCH_COPY.md), [Katalog](../marketing/CATALOG_DRAFT.json) | Dokumentationscheckpoint | freigegebene reale Screenshots, finaler Katalogvertrag, Launchmaterial | Design-/Releasefreigabe | Bild-/Textfreigabe | Katalogworkflow | mittel |
| I01–I06 Paketierung und Vertrieb | zuvor Entwickler-Wheel. Separate Pläne für Windows, macOS und Linux | Third-Party Notices fehlten in sdist und Wheel, kein veröffentlichbares Paket | deklarierte License-Files, zwei Reproduktionsbuilds aus sdist, Signierungs- und Vertriebsoptionen | Lizenzdateien und installierter Wheel-Start außerhalb des Workspace | [Releaseplan](../release/RELEASE_STRATEGY.md), [Lizenzentscheidung](../legal/LICENSE_STRATEGY.md) | Implementierung + Dokumentationscheckpoint | Installer, Signaturen, getrennte OS-Builds, separate sdist-Reproduzierbarkeit | Builder, Artefakt- und Vertriebsfreigabe | ADR-001/005/006, Q-007/Q-016 | spätere Versionskonsolidierung | hoch |
| J01–J04 Entwicklung und Integration | bestehende Read-only-CI und GitHub-Entwicklung | Tags in Actions waren bewegliche Referenzen. API-Übergabe brauchte konkrete Aufrufstellen. | SHA-Pins, Jobgrenzen, Socket-Smoke im statischen Job, API- und Katalogabgleich | YAML lokal geparst, Main-CI historisch geprüft, lokaler Branch unveröffentlicht | [Workflow](../../.github/workflows/checks.yml), [API-Matrix](../architecture/GLIDE_ECOSYSTEM_HANDOVER.md) | Implementierung + Dokumentationscheckpoint | vollständiger API-Vergleich, Branch-CI und Zielgeräte | autorisierter Remote-/Integrationsstand | VIII-Freigabe, Q-019 | Shell/Bento | hoch |

## Technische Prüfungen und Gegenprobe

Windows 11 Pro x64, Build 10.0.26300, CPython 3.14.7, Tcl/Tk 9.0.4, pytest 9.2.0. Isolierte Temp-Profile. GitHub-Belege sind lesend abgefragt. Die lokal verwendeten Testtools liegen außerhalb des Repositorys. Für den unabhängigen Vergleich wurden Node v26.13.1 und chess.js 1.4.0 (BSD-2-Clause) separat installiert. Der Upstream-Code ist weder Bestandteil der Anwendung noch des Repositorys. Paketintegrität laut Lockfile sha512-BBJgrrtKQOzFLonR0l+k64A98NLemPwNsCskwb+29bRwobUa4iTm51E1kwGPbWXAcfdDa18nad6vpPPKPWarqw==. [chess.js](https://github.com/jhlywa/chess.js)

| Prüfung/Befehl | Ergebnis |
| --- | --- |
| PYTHONPATH=src, CHESS_AND_CHAINS_REQUIRE_DISPLAY=1, python -m pytest -ra | Erster Implementierungscheckpoint 0da71e5: Exit 0, 575 Tests in 513,09 s. Zweiter Lauf auf e1ed393: Exit 1, 575 bestanden und 1 nativer Escape-Fall rot nach 519,83 s. Dritter Lauf mit Umwandlungskorrektur und vor Aufnahme des neuen Repertoiretests: Exit 1, 576 bestanden, einzig die About-Escape-Probe rot in 522,29 s. Die Umwandlungsprobe bestand. |
| python -m unittest tests.test_game_clock tests.test_chess_golden.NotationGoldenTests tests.test_engine_analysis tests.test_uci_engine -q | Exit 0, 60 Tests in 6,446 s |
| python scripts/verify_chess_reference.py und node scripts/check_chess_reference.cjs | Exit 0, 3.480 Stellungen, 3.579 SAN-Vergleiche, 3.450 Undo-Zyklen. 20 Seeds mit maximal 180 Halbzügen und 10 feste Stellungen. Schach, Matt, Patt und alle legalen Züge verglichen. En passant für den FEN-Abgleich normalisiert. |
| Gegenprobe auf d80d746, aktuelle fünf gezielte Testmethoden gegen Baseline-Code | Erwartet Exit 1, 4 Assertions fehlgeschlagen und 1 PGN-Ausnahme. Damit belegt jeder neue Test einen konkreten alten Defekt. Die fünf Methoden laufen im aktuellen 60er-Lauf grün. |
| python scripts/verify_python_offline.py unter ResourceWarning=error sowie python -O | Exit 0. Socket-Positivkontrolle blockiert, PGN/SQLite-Roundtrip, fünf gelöste Demos, keine auditierten Socket-Operationen im Workload. |
| python scripts/verify_application_integration.py --strict und python scripts/verify_study_position_tools.py bei jeweils fehlenden lokalen Artefakten | Je Exit 1 vor dem Workflow. WinError 10061 ist ein nicht erreichbarer Loopback-Dienst. Äußere Netzisolation und Kindprozesse sind damit unbelegt. |
| python scripts/verify_starter.py, python scripts/verify_document_links.py, python scripts/check_policy.py, python -m compileall -q src app scripts tests | Je Exit 0 im Entwicklungsstand. Der Linkscan prüft relative Pfade. |
| python -m glide_shell.selftest und python -O -m glide_shell.selftest | Je Exit 0, 13/13 und 23/23 Manifestressourcen. |
| python scripts/build_brand_assets.py --check | Exit 0, 41 Ressourcen passen zu 3 Masterdateien. |
| python scripts/benchmark_svg_backends.py --repeats 1 | Exit 1 wegen fehlendem CairoSVG im Host-Runtime. Kein Rendering-Vergleich mit der optionalen Entwicklungsumgebung. |
| python scripts/benchmark_engines.py --smoke --max-plies 4 --nodes 128 | Exit 0, zwei Fixture-Partien mit Farbwechsel über je vier Halbzüge, beide als ungewertete Abbrüche. Keine Spielstärkemessung. |
| sdist mit setuptools.build_meta, zwei python -m pip wheel --no-index --no-deps --no-cache-dir --no-build-isolation gegen dieselbe sdist | Exit 0. SOURCE_DATE_EPOCH=1795996800. sdist SHA-256 E4DE9056E0F1328C852D3FA9C8778FA697D73E32EA239022FAF8D6DA5D83800D. Beide Wheels SHA-256 52AF0A8E0BFE6CC27831C3B30C78F2C510B0C1C092CF780B34F8A273EF98CC63. |
| Installation des letzten Wheels außerhalb des Checkout und python -m chess_and_chains --headless-check | Exit 0, Version 0.3.0, fünf Demo-Aufgaben, LICENSE und THIRD_PARTY_NOTICES.md in den License-File-Metadaten. Der vorangegangene Wheel-Lauf mit gleichem Anwendungscode lieferte auch Shell 13/13 aus der Installation. |
| YAML-Parser 2.8.1, lokale Assertions für Actions-Workflow | Exit 0, fünf Jobs mit Laufzeitgrenzen, SHA-Pins und contents: read. Lauffähigkeit auf GitHub für diesen Branch offen. |

Implementierungscheckpoint **0da71e5b0aca3c691122eba88afd50883f054538**. Zweiter Checkpoint für Archiv und Lastprofil **e1ed393c03176589d9a53adae0a41bcaddb610f8**. Das Reproduktions-Wheel aus diesem zweiten Stand wurde zweimal mit SHA-256 42797198A3863F1FDA2B44AC4D6DC49AEA7BDBC298A2BCFE484FB0D8D2AF7DD2 gebaut. Seine sdist hat SHA-256 7A4F7C56B69C02BDE44A99C4C3EB62F516DEF70D021825EE701DEDC2D05D7136. Beide Artefakte liegen lokal in build/masterprogramm-ii (Git-ignoriert). Die separat installierte Wheel-Fassung meldete Version 0.3.0, enthielt beide License-File-Einträge und lud fünf Demo-Aufgaben. Isolierte Storage-/Session-Suite Exit 0 mit 63 Tests in 27,163 s. UCI-/Analysesuite mit ResourceWarning als Fehler Exit 0, 39 Tests in 7,282 s.

Der Python-3.11-Grammatikcheck erfasste 103 Python-Quellen. Diese Syntaxprüfung ersetzt keinen Lauf auf diesem Interpreter. Die gezielte Secret-Musterprüfung meldete für typische Schlüsseltypen in den getrackten Datei-Inhalten keine Treffer. Die Git-Prüfung der geschützten Verzeichnisse src/glide_shell, assets und design ergab keine Änderung. Die Windows-Sandbox-Vorlage wurde als XML auf deaktiviertes Networking, Read-only-Mount und das Fehlen eines automatischen Logon-Kommandos geprüft. Der Gast war nicht auf diesem Host verfügbar. Der neutrale Katalog wurde gegen seine lokalen Links und leeren Releasefelder geprüft.

Der vorangegangene lokal gebaute Stand mit Repertoire und Umwandlungsdialog ist
**faadd93a8fd0b837940635aa2fd23491597f6dcb**. Er liegt als zwei
bytegleiche Entwickler-Wheels mit SHA-256
80D6C87645A37087BB2AD7ED5597B10AF596F849568D4827A19A1CC8090932F7 vor.
Die verwendete sdist hat SHA-256
4399E3D22A88D3BC9ADF37B8D0C16255B2F6D7D01A28D0DAD0632B2504CBFE47.
Die installierte Fassung bestand den Headless-Check außerhalb des
Checkout und las beide Lizenzdateien und fünf Demo-Aufgaben. Der
bereitgestellte lokale Satz liegt in build/masterprogramm-ii/final.
Der aktualisierte Entwicklerbuild wurde aus einem Git-Archiv von
**a2820039fac92858cc350416fd696bc9585699ec** mit CPython 3.15.1 und
setuptools 84.2.1 erzeugt. Zwei Offline-Wheel-Builds aus einer sdist
lieferten SHA-256
46E4DC968F170E6D5B4979FCC4074737D236A8445B694FDEC18C89A979403975.
Die sdist hat SHA-256
7C2F67ED244EAA9A256CBD2860D0AC0E0396E44EC811684CB52389C52D86558B.
Die Installation mit CPython 3.14.7 außerhalb des Checkouts, beide
License-File-Einträge und die Headless-Probe waren erfolgreich. Der
aktuelle lokale Satz liegt in build/masterprogramm-ii/priority-review.
Der erste neue sdist-Aufruf mit CPython 3.14.7 scheiterte an fehlendem
setuptools. Die Wiederholung verwendete die vorhandene Build-Umgebung.
Das CI-Inventar sammelt 578 Testmethoden.
Auf dem Prüfcheckpoint **a0473e6ed283a1fba628f9c657218f854f48ca00** endeten
`py -3.14 scripts/ci_tests.py gui --group core` mit 84 Tests in 68,613 s
und `py -3.14 scripts/ci_tests.py gui --group integration` mit 100 Tests
in 172,826 s. `py -3.14 scripts/ci_tests.py headless` lief mit 383
Tests in 280,793 s und `py -3.14 scripts/ci_tests.py pytest` mit 11
Tests in 0,58 s. Alle vier Gruppen lieferten Exit 0.

Der letzte beobachtete Main-CI-Lauf war auf 415c0d6 erfolgreich. Lesend gelistete offene Issues und PRs waren bei der Abfrage leer. Der klassische Branch-Protection-Endpunkt meldete HTTP 404 „Branch not protected“. Der lesende Rules-Endpunkt lieferte für main null Regeln. Das ist der beobachtete Remote-Stand der Abfrage. Ausstehend sind Strict-Engine-/Puzzle-, User-Journey-, Original-Workflow-, Connected-Learning- und Study-Position-Produktläufe mit freigegebenen echten Artefakten. Native macOS-/Linux-Abnahme, menschliche Windows-DPI-/Mehrmonitor-/Screenreader-Prüfung und Signaturen bleiben separat. [Main-Checks](https://github.com/n05a-design/chess-and-chains/actions/runs/46311174943)

### Operative Gegenprüfung von Bedienung und Repertoire

Der rote Windows-Volltest protokollierte bei einem Escape-Abbruch
einen Damenzug. Der genaue Ausgang ließ sich isoliert nicht
wiederholen. Der native Test wartet jetzt auf Sichtbarkeit und
bestätigten Fokus, stellt Escape in die Ereigniswarteschlange und
meldet eine Zeitüberschreitung als Fehler. Die Prüfung auf null
ausgeführte Züge bleibt erhalten. Der Gegentest bestätigte separat
einen reproduzierbaren Zustandsfehler: Ein noch offener Dialog konnte
einen gewählten Turmzug in eine zwischenzeitlich gestartete Partie mit
derselben FEN übernehmen. Die UI bindet die Auswahl jetzt an den
vorherigen Partie- oder Aufgabenkontext und ignoriert verspätete
Abschlüsse. Checkpoint **faadd93a8fd0b837940635aa2fd23491597f6dcb**.

Der Repertoire-Gegentest scheiterte mit einem legalen Titel aus
Anführungszeichen und Backslash. Der kanonische Studienexporter
liefert jetzt spielbare Nebenvarianten. Checkpoint
**35f1f6f005d6e2230ef6bd36d5ae3110fec69672**. Nach beiden Änderungen
bestanden gezielt 17 Tests und 12 Subtests in 11,36 s, einschließlich
Escape, Auswahl, Kontrast, Fokus, Repertoire und Studien. Der
Shell-Selbsttest bestand davor, danach und im optimierten Modus mit
13/13. Im dritten Volltest war die Umwandlung grün. Die getrennte About-Probe
unterstellte noch sofortigen Fokus und blieb dort einmal rot.
**a0473e6ed283a1fba628f9c657218f854f48ca00** fordert beobachteten Fokus,
sendet Escape an das fokussierte Widget und hält zwei begrenzte Fristen
ein. Dieser Commit ändert den Test. About und Umwandlung bestanden
anschließend gezielt mit zwei Tests und vier Subtests. Eine
menschliche Bedien- und Zielgeräteabnahme steht aus.

Eine zweite Export-Gegenprobe lieferte auf a0473e6 die kürzere
Nebenvariante als PGN-Hauptlinie. **a2820039fac92858cc350416fd696bc9585699ec**
ordnet die ausgewählten Linien anhand ihrer Repertoirepriorität, bevor
der Studienbaum aufgebaut wird. Die Testgruppe für Repertoire und
Studien bestand auf diesem Stand mit 13 Tests in 2,637 s. Sie prüft
auch einen einfachen Transpositionsgraphen. Die größeren begrenzten
Graphprojektionen bleiben ein eigener Prüfpunkt.

Der erste erneute Headless-Aufruf auf a282003 startete versehentlich
ohne PYTHONPATH. Der Import eines Testmoduls und eines Kindprozesses
scheiterte. Der vorgesehenen CI-Konfiguration entsprechend wurde
die Prüfung mit aufgelöstem src-Pfad neu gestartet.
Die beiden nativen Gruppen auf a282003 bestanden mit 84 Tests in
59,055 s und 100 Tests in 170,475 s. Der Headless-Neulauf bestand mit
383 Tests in 289,047 s. Nach Einbinden der isoliert installierten
pytest-Version 9.2.0 bestand auch die vierte Gruppe mit 11 Tests in
0,59 s. Jeweils Exit 0. Damit sind alle 578 gesammelten Methoden
auf demselben Anwendungs- und Teststand belegt. Die folgenden
Commits ergänzen lokale Prüftools und Dokumentation.

### Last- und Benchmarkregister

Der Studien-Runner `py -3.14 scripts/benchmark_study_restore.py --depth 1`
lieferte Exit 0, 21 Knoten und 20 Herkunftsverweise. Der wiederholte Lauf
mit `--depth 3` lieferte Exit 0, 9.323 Knoten und 20 Herkunftsverweise.
Speicherung 18,168 s, Backup 0,173 s bei 286.232 Bytes, Restore mit
semantischem Abgleich und PGN-Reimport 54,366 s.

- **10.000 Archivpartien** mit zwei legalen Halbzügen und wechselnden Zeitprofilen. Die erste Seite mit 20 Treffern lieferte identische IDs. Der komplette Scan mit abschließendem Slicing entspricht dem alten zeitgefilterten Codepfad und brauchte im Median **151,902 ms**. Die früh abbrechende Seite brauchte **0,895 ms**. Befüllen 31,997 s, Backup 0,106 s und 77.832 Bytes, Restore und erneutes Partieladen 44,429 s bei 3.170.304 DB-Bytes. Die Datenprüfung las den jüngsten Partiedatensatz aus dem getrennten Zielprofil. Der reproduzierbare Runner scripts/benchmark_archive.py --games 10000 hat im 100er-Smoke Exit 0 geliefert. Der 10.000er-Lauf verwendete dieselbe Teststruktur vor Auslagerung in das Skript.

- **20.000 synthetische Aufgaben** mit python scripts/benchmark_puzzle_catalog.py 20000. 7.787 Filtertreffer. Vollvalidierung 44.033 ms, Indexpublikation 4.049 ms, Wiederöffnen 119 ms, kombinierter Filter 28,1 ms, ID-Suche 0,98 ms. Die Messung liefert unter Windows keinen Peak-RSS. Der Korpus belegt Pipeline-Last, keine didaktischen oder realen Lichess-Eigenschaften.
- **100.000 Lernereignisse** aus einer temporären SQLite-Datenbank. 5.000 wiederverwendete Aufgaben-IDs, drei Themen, UTC-Zeitabstand je eine Sekunde, wechselnder Fehlerzähler. Geprüfte Aufrufe: Database.record_training_attempt innerhalb einer Transaktion, Database.training_attempts und learning_statistics. Befüllen 4,053 s, Lesen 2,188 s, Aggregation 1,555 s, DB 15.740.928 Bytes. Selektive Indexnutzung, parallele Lesezugriffe und Backup/Restore unter Last sind eigene Folgemessungen.
- **Studienbaum** mit allen legalen Varianten der ersten drei Halbzüge aus der Startstellung. 9.323 Knoten in einem Spiel, 95.472 UTF-8-Bytes, Export 11,443 s, Import 21,787 s. Der semantische Inhaltsschlüssel war nach Reimport identisch. Erzeugung durch Tiefentraversierung mit ChessRules.legal_moves und apply, Einfügen eines StudyNode je legalem Zug, Export und Reimport über die produktiven Funktionen. Ein zweiter Lauf speicherte den Baum mit Zeitkommentaren und einem Repertoire aus 20 Wurzelzügen in SQLite. Import und Speicherung 16,904 s, Backup 0,198 s bei 286.225 Bytes, Restore mit Rückleseprobe 50,263 s. Inhaltsschlüssel, Knotenzahl und Repertoire-Verweise auf die ursprüngliche Studie stimmten überein.
- **Puzzle-Qualitätsprobe** mit python scripts/build_puzzle_pack.py tests/fixtures/puzzles_sample.csv AUSGABE --pack-id master-ii-fixture --version 1 --source "Repository fixture" --license MPL-2.0 --min-rating 1000. Exit 0, 6 von 15 Zeilen akzeptiert, neun Zeilen aus neun unterschiedlichen Gründen eingestuft. Korpus-SHA-256 BDA6AE46971409194781AD3877FF487A90092A05B1AFFD9D671A4C3BE41286C2. Das Pack verblieb im temporären Prüfbereich.
- **Inhaltsduplikate und Mattalternativen.** `py -3.14 scripts/audit_puzzle_quality.py PACK` validierte sechs Fixture-Aufgaben und meldete eine Gruppe mit identischer Startstellung nach Setup und identischer Lösung unter zwei IDs. Alle sechs gespeicherten Schlusszüge waren Matt. Eine getrennte Positivkontrolle erkannte c1c8 neben b1b8 als legales Matt und bestätigte die Annahme im laufenden Trainingsmodus. Die Prüfung deckt direkte Schlusszüge ab. Mehrzügige Alternativen und redaktionelle Bewertungen stehen weiterhin aus. Checkpoint **5388a9661da7d249dd8b1a332f0edea1b985dbe7**.
- **Adaptive Lernlogik.** `py -3.14 -m unittest tests.test_training -q` lieferte Exit 0 mit 25 Tests in 1,022 s. Diese Proben decken deterministische synthetische Lernpfade ab. Für die SQLite-Übergänge las die Headless-Gruppe die synthetischen V1–V14-Profile mit gesichertem Partiedatensatz nach Upgrade auf V15 zurück.
- **Partie- und Engine-Wiederholungsprobe.** `py -3.14 -W error::ResourceWarning scripts/benchmark_game_soak.py --games 120 --plies 40 --mock-cycles 100` lieferte Exit 0 mit 120 PGN- und 4.800 FEN-Rundläufen sowie Undo/Redo am Ende jeder Partie in 37,431 s. Es folgten 100 Start-, UCI-Handshake-, Such- und Stopzyklen desselben Adapters mit lokalem Programm-Mock in 31,424 s.
- **Cache** mit auf zwei Einträge gesetztem Testlimit. Der alte Cache verdrängt bei gleicher Zeitmarke den gerade gelesenen älteren Eintrag. Der neue prüfbare Zustand hält ihn. Unter einer echten konkurrierenden SQLite-Schreibsperre liefert der neue Code den bereits validierten Treffer. Die Probe misst Funktion unter Konkurrenz. Eine reale Analyse-Durchsatzmessung bleibt offen.

### Kennzahlen und Grenzen

50 Einträge wurden im Arbeitsregister mit Befund oder Teilprüfung versehen. Fünf produktive Defekte sind durch alte rote und neue grüne Tests abgegrenzt. Die weiteren Runden korrigierten den vollständigen Scan hinter einer begrenzten Zeitfilterseite, fehlende Paket-Notices, den veralteten Umwandlungskontext sowie Syntax und Zugpriorität beim Repertoire-PGN. Der vorhandene Prototyp ist weiter unter V.0.3.0 dokumentiert. Die Prüfwerkzeuge, der neutrale Katalogdatensatz und die korrigierte Paketlieferung sind lokal verfügbar. Die vorhandenen V1–V14-Migrationspfade führen weiter nach V15. Lokaler Vergleich und Benchmarks liefen mit künstlichen Profilen. Die menschliche Zielgeräteabnahme steht aus.

## Wiederaufnahmeauftrag

**Branch** codex/chess-chains-masterprogramm-ii. **Basis** d80d746. **Letztes abgeschlossenes Paket** lokale Regel-, UCI-, Cache-, PGN- und Entwicklertest-Artefakte auf dem Implementierungscheckpoint. **Aktiver Restblock** C02/C03, D02/D03 und F06 mit Validierungs-/Restore-Profilen. Nachgehend F07 und die strikten Produktworkflows.

1. Beginne mit dem [Arbeitsregister](../roadmap/MASTER_PROGRAM_II.json) und dem tatsächlichen HEAD. Verifiziere W-/F-/Q-Bezüge, ohne den ersten Differential- und Wheel-Nachweis als neues Gate erneut zu erfinden.
2. Setze beim belegten 10.000-Partien-Archivprofil an. Erweitere es um lange Partien, große annotierte Variantenbäume und Fehlerunterbrechungen. Wiederhole Transaktions-, Such-, Backup- und Restore-Messungen und validiere Integrität an künstlichen lokalen Profildaten. Korrigiere belegte Defekte, teste erneut und sichere den nächsten Commit.
3. Erweitere dann Puzzle-Qualitätsregister, Varianten- und Repertoire-Übergaben auf produktiven Pfaden. Präzisiere Lernalgorithmusgrenzen mit kleinen deterministischen Fixtures, bevor größere Profile verarbeitet werden.
4. Für Windows-Strict zuerst einen bereits isolierten Gast mit freigegebener Engine und Pack finden. Gastnetz, Kindprozesse und Gegenprobe vorab dokumentieren. Keine produktiven Profile oder Host-Firewall ändern. Ohne Artefakte an den unabhängigen Paketen weiterarbeiten.
5. Native Signierung, veröffentlichte Downloads und Shell-/Bento-Migration folgen eigenen Owner-Freigaben. Die [API-Matrix](../architecture/GLIDE_ECOSYSTEM_HANDOVER.md) enthält die bereits geprüften Signaturen. Der Softwarekatalog bleibt bis zur Freigabe des Zielvertrags ein lokaler Datensatz.

Die UI-Korrektur nutzt den vorhandenen Umwandlungsdialog, das bestehende Design und die gepinnte Runtime-Shell 0.6.2. KI-unterstützte Implementierung und Dokumentation.

## Lokale Review- und Issue-Entwürfe

Titelvorschlag für einen später autorisierten PR: **Härte Regelkern, UCI und Archiv und belege die lokale Freigabegrundlage**. Die technischen Änderungen schützen Endwertung, PGN, Engine-Lifecycle, Cache und begrenzte Archivseiten. Der CI-Workflow behält lesende Berechtigungen und verwendet feste Upstream-Commits. Die Build-Artefakte bleiben lokal. Die Prüfmatrix gibt ausgeführte Befehle und offene Plattformen an. Der Rollback der Archivoptimierung gelingt durch Revert des separaten Commits e1ed393 ohne Änderung von Datenformaten. Die übrigen Codeänderungen sind in 0da71e5, 35f1f6f und faadd93 getrennt wiederauffindbar. Eine Rücknahme benötigt keine Datenmigration. Auslieferung und Zusammenführung setzen separate Freigaben voraus. **Review-Einschätzung:** bedingt merge-bereit nach Review und Branch-CI. Release-Freigabe liegt außerhalb dieses Prüfumfangs.

Priorisierte Issue-Entwürfe für einen späteren externen Auftrag:

1. Windows-Strict mit nachgewiesener Gastisolation und freigegebenen IV-A-/IV-B-Artefakten. Abnahme pro Child-Prozess und pro produktivem Workflow.
2. FIDE-Mattmöglichkeit bei langen oder zyklischen legalen Fortsetzungen. Abnahme mit beweisbaren Gegenbeispielen und expliziter Behandlung unbekannter Fälle.
3. Nativer Vorab-Installer und vollständige Lizenzstückliste. Abnahme mit echtem Offline-Erststart, Upgrade, Rollback, Signaturprüfung und getrennten Downloadhashes.

## Folgeprüfung C02, D02 und F06

Basis war der saubere lokale Entwicklerstand **867ba407ceeb5c41ba2162f0d2ef30c2e8b69892**. Geprüft wurde auf Windows mit CPython 3.14.7 und isolierten Profilen. Die folgenden Befunde betreffen den Schachkern und die Datenspeicherung. KI-unterstützt entwickelt und dokumentiert.

### C02 · Regelbewiesene Mattalternativen

Ein persönliches Matt in zwei mit der Startstellung
`k7/3Q4/8/K7/8/8/8/8 w - - 0 1` lehnte nach `a5a6 a8b8`
das legale Matt `d7d8` ab, weil als Beispiel `d7b7` gespeichert
war. Die neue Lösung prüft alternative Schlusszüge direkt auf Matt
und verbindet das Ergebnis mit der bereits gespeicherten Auswahl
bewiesener Erstzüge. Der Regressionstest prüft die kodierte und
erneut geladene persönliche Aufgabe. Er meldete auf der Basis
`WRONG` und nach der Korrektur `SOLVED`. Die Gruppe
`py -3.14 -m unittest tests.test_puzzles tests.test_training tests.test_study_position -q`
bestand 71 Tests in 5,858 s, Exit 0.

Die opt-in CLI `py -3.14 scripts/audit_puzzle_quality.py PACK --prove-mates`
prüfte ein projekteigenes Matt-in-zwei mit sechs gleich schnellen
Erstzügen und 779 geprüften Positionen. Eine Gegenprobe mit einem
Knotenbudget von eins ergab `unresolved_within_limits`. Ein synthetisches
Matt-in-drei ergab vier gleich schnelle Erstzüge und 22.769 geprüfte
Positionen bei einem Budget von 50.000. Die mitgelieferte Demoaufgabe
`ccSM02` bestätigte ihren Erstzug in 1.903 geprüften Positionen.
Die fachliche Sichtung des Realdatenkatalogs bleibt offen.
Der Katalogspieler verwendet für frühe Züge weiterhin die mitgelieferte
Lösung. Das Werkzeug dokumentiert alternative Erstzüge für die Redaktion.

### D02 · Größere Transpositionsgraphen

Der alte Export hatte eine globale Menge bereits besuchter Züge.
Dadurch fehlten gemeinsame Fortsetzungen in späteren Zugfolgen.
Außerdem konnte die Begrenzung auf 200 Blattvarianten eine lange
Hauptlinie vorzeitig verdrängen. Der neue Export läuft in Prioritätsreihenfolge
und sperrt wiederholte Stellungen je Pfad. Eine Adjazenzliste vermeidet
die erneute Suche im gesamten Graph je Stellung.

Der Gegentest mit den sechs Permutationen von d4, e4 und f4 gegen
a6, b6 und c6 zeigte den fehlenden Zug auf der Basis. Die größere
221-Blatt-Probe zeigte die abgeschnittene Hauptlinie. Ergänzt wurde
die Prüfung einer Springer-Zugschleife bei drei Tiefengrenzen.
Ein synthetischer Graph aus den ersten drei legalen Halbzügen der
Startstellung ergab 9.322 Kanten und 3.500 Stellungen mit mehreren
eingehenden Kanten. Der Export erzeugte in 0,561 s einen PGN-Baum
mit 212 Knoten und exakt 200 Blättern. Der Reimport bestätigte
für jeden exportierten Zug eine zugehörige Kante des Quellgraphen.

### F06 · Unterbrochener Profil-Restore

Nach einem simulierten Fehler zwischen Einstellungswechsel und
Phasenmarker lieferte die Basis eine neu serialisierte Datei mit
verlorenem JSON-Feld. Die Sicherheitskopie übernimmt nun die
tatsächlichen Eingabebytes. Der Test verlangt identische Bytes und
den vorherigen Partiedatensatz. Ein Fehler unmittelbar nach dem
geschriebenen Commitmarker hatte irrtümlich Rollback gemeldet.
Der neue Fehlertext nennt die bereits erfolgte Anwendung. Beim
erneuten Öffnen werden Profil und Einstellungen überprüft und das
Journal abgeschlossen. Ein weiterer Test beschädigt die Sicherheitskopie,
bestätigt den Stopp der Wiederaufnahme und weist nach Austausch
gegen ihre ursprünglichen Bytes die Wiederherstellung nach.
Der aggregierte Testlauf für Repertoire, Studien-PGN und Profilbackup
bestand 26 Tests in 19,829 s, Exit 0. Bei einer großformatigen
Fehlerprobe nach dem Einstellungswechsel wurde ein kommentierter
Baum mit 9.323 Knoten aus der Sicherheitskopie geladen. Sein
Inhaltsschlüssel und die 50 ursprünglichen Einstellungsbytes waren
identisch. Aufbau, Fehlerprobe, Rollback und Vergleich dauerten
95,398 s. Der Markerfehler ist injiziert. Reale Stromausfälle
und die Dateisystem-Dauerhaftigkeit auf anderen Plattformen bleiben offen.

### Vollprüfung und Wiederaufnahme

Die produktiven Änderungen liegen in **3afaa37** (Puzzle), **285799d**
(Repertoire) und **f44eb76** (Restore). Auf diesem kombinierten
Quell- und Teststand sind alle 585 gesammelten Tests belegt.
`PYTHONPATH` enthielt den absoluten src-Pfad und für die pytest-Gruppe
pytest 9.2.0 aus einem temporären Pfad. Die GUI-Gruppen liefen mit
`CHESS_AND_CHAINS_REQUIRE_DISPLAY=1`, Tcl/Tk 9.0.4 und eigenem Profil.

| Befehl mit `py -3.14 scripts/ci_tests.py` | Ergebnis |
| --- | --- |
| `headless` | Exit 0, 390 Tests in 295,613 s |
| `gui --group core` | Exit 0, 84 Tests in 69,646 s |
| `gui --group integration` | Exit 0, 100 Tests in 160,146 s |
| `pytest` | Exit 0, 11 Tests in 0,52 s |
| `inventory` | Exit 0, 585 gesammelt |

Starter-, Link- und Policy-Prüfung, `compileall`, CLI-Version und
Headless-Start lieferten jeweils Exit 0. Beide Shell-Selbsttests
meldeten 13/13. Künftige C02-Realdatenprüfungen beginnen mit einem
verfügbaren freigegebenen Pack. Im normalen lokalen Profil und in
den geprüften Workspace-Ablagen lag kein `lichess-core-20k` vor.
Für D02 untersuche bei Bedarf professionelle Fremd-PGN und Abdeckungsbedarf
jenseits der Exportgrenze. Für F06 folgen reale Plattform- und
Stromausfallproben getrennt von der reproduzierbaren Fehlerinjektion.

## Folgeprüfung mit externen PGN-Lesern, Restore und Puzzle-Audit

Geprüfte Basis **3a283a79f331452e002b878bfa89029a30d78e55**.
Windows, CPython 3.14.7 und Node.js 26.13.1. Alle zusätzlichen
Abhängigkeiten und Profile lagen in lokalen temporären Verzeichnissen.
KI-unterstützt entwickelt und dokumentiert.

### D02 · Unabhängige PGN-Leser

Die alte 200-Varianten-Probe erzeugte eine 2.594 Zeichen lange
Zugtextzeile. Der neue Export begrenzt Zugtextzeilen auf 79 Zeichen
und führt den Repertoirehinweis als optionalen Header
`RepertoireNotice`. Der Meta-Hinweis war vorher ein Kommentar
vor dem ersten Zug und ließ `@echecs/pgn` den gesamten Export
übergehen. Ein minimaler Fremdtest reproduzierte diese
Parsergrenze. Die neue Darstellung erhielt Titel, Start-FEN,
SetUp, Hinweis, Resultat und Zugfolgen. [PGN-Spezifikation §8.2.1](https://github.com/mliebelt/pgn-spec-commented/blob/main/pgn-specification.md#821-movetext-line-justification)

Die sieben Dateien decken leeres Repertoire, verschachtelte Varianten
und einen Titel mit Anführungszeichen und Backslash, Transpositionen,
schwarze Rochade aus Start-FEN, en passant, Umwandlung und die
200-Varianten-Grenze ab. Beide externen Bäume reproduzierten
alle 214 nichtleeren Varianten mit identischer Reihenfolge. chess.js
spielte das SAN aller geparsten Pfade strikt nach. Sechs der sieben
Dateien bestanden auch den direkten chess.js-Hauptlinienimport.
Mit korrekt maskierten Anführungszeichen im Titel scheiterte dessen
PGN-Parser bereits am Tag. Der Titel bleibt in beiden vollwertigen
Variantenlesern erhalten. [mliebelt 1.4.20](https://github.com/mliebelt/pgn-parser) · [echecs 5.0.0](https://github.com/echecsjs/pgn) · [chess.js 1.4.0](https://github.com/jhlywa/chess.js/tree/v1.4.0)

Reproduktion mit [Korpusgenerator](../../scripts/verify_repertoire_export.py),
[Node-Vergleich](../../scripts/check_repertoire_readers.mjs) und
[Prüfanleitung](../../scripts/README.md). Der erwartete Fehler im
direkten chess.js-Titeltest ist auf Version 1.4.0 festgelegt.

### F06 · Restore-Finalisierung und Prozessabbrüche

Ein Löschfehler am COMMITTED-Journal meldete auf der Basis einen
allgemeinen Restore-Fehler, obwohl Partie und Einstellungen bereits
übernommen waren. Der Test erzwingt die korrekte Meldung und öffnet das
Profil erneut. Ein zusätzlich injizierter JSON-Nestungsfehler bestätigt
eine kontrollierte Fehlermeldung mit erhaltenem Journal, SQLite-Datei
und Einstellungen.

Eine separate Windows-Kindprozessprobe beendete je einen Restore
unmittelbar nach dem Schreiben der Phasen BACKUP_DURABLE, APPLYING,
DATABASE_APPLIED, SETTINGS_APPLIED und COMMITTED mit Exit 17.
Nach den vier frühen Abbrüchen war das Altprofil verfügbar. Nach
COMMITTED war das neue Profil verfügbar. Zwei Wiederöffnungen je
Phase prüften Zug, Einstellungen und `PRAGMA quick_check`.
Die gesamte Probe dauerte 7,306 s. Sie prüft Prozessabbrüche unter
Windows. Dateisystem-Dauerhaftigkeit bei Stromausfall bleibt offen.
Eine weitere Probe veränderte die Einstellungsbytes nach COMMITTED.
Das Öffnen hielt den abweichenden Stand und das Journal fest.
Nach Wiedereinsetzen der verifizierten Bytes ließ sich die neue
Partie erneut öffnen. Das Journal wurde abgeschlossen.

### C02 · Puzzle-Audit unter Last

Der Audit vergleicht die vollständige FEN sowie zusätzlich die
spielbare Positionsidentität und Lösung nach demselben Schlüssel wie
der Produktpack-Builder. Dadurch erscheinen abweichende Zugzähler
bei gleicher Stellung in der spielgleichen Gruppe. Unterschiedliche
Matt-Distanztags werden auch dann gemeldet, wenn eine Distanz oberhalb
der Suchgrenze liegt. Auf der Basis blieb der Konflikt zwischen
`mateIn2` und `mateIn4` unerkannt.

Die CLI validierte 20.000 synthetische Datensätze aus fünf
Demo-Vorlagen mit jeweils 20 Zählervarianten. Sie fand
100 exakte Gruppen und fünf spielgleiche Gruppen mit je 4.000 IDs.
Aus zehn Schlusszugproben enthielt die Stichprobe zwei korrekt
bewiesene Matt-in-zwei-Einträge. Exit 0 nach 49,180 s.
Der zusätzliche optimierte Python-Lauf validierte fünf Demo-Aufgaben
und bestätigte den Beweis für `ccSM02`.
Der lokale Produktkatalog stand im Standardprofil nicht zur Verfügung.

### Vollprüfung und Wiederaufnahme

Die Änderungen sind in **a8b0e80** (Repertoire), **d905007** (Restore)
und **184e7fa** (Puzzle-Audit) lokal gesichert. Auf dem kombinierten
Quell- und Teststand wurden 589 Tests gesammelt und über die vier
CI-Gruppen ausgeführt. `PYTHONPATH` enthielt den absoluten src-Pfad
und für die pytest-Gruppe pytest 9.2.0 aus einem temporären Pfad.
Die GUI-Gruppen liefen mit `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1`,
Tcl/Tk 9.0.4 und eigenem Profil.

| Befehl mit `py -3.14 scripts/ci_tests.py` | Ergebnis |
| --- | --- |
| `headless` | Exit 0, 394 Tests in 281,804 s |
| `gui --group core` | Exit 0, 84 Tests in 67,382 s |
| `gui --group integration` | Exit 0, 100 Tests in 161,244 s |
| `pytest` | Exit 0, 11 Tests in 0,57 s |
| `inventory` | Exit 0, 589 gesammelt |

Die separate Fachgruppe für Puzzles, Training, Repertoire, Studien-PGN
und Backup bestand 94 Tests in 28,334 s. Starter, Links, Policy,
`compileall`, Node-Syntax, CLI-Version und Headless-Start bestanden.
Beide Shell-Selbsttests meldeten 13/13. Für weitere Prüfungen
bleiben der freigegebene Realdatenkatalog, native Zielplattformen
und Stromausfallproben offen. Auf dem Host war kein WSL-Gast verfügbar.

## IV-B-Folgeprüfung unter Windows

Arbeitsbasis **1daefd2dfa7165c26b9bc9302914d7ded08be887**.
Der im [IV-B-Nachweis](2026-11-28_W08-IV-B-lichess-produktdaten.md)
verzeichnete offizielle Export wurde am 30.11.2026 erneut lokal geladen.
HTTP 200 lieferte 309.751.173 Byte in 48,119 s. Der gemessene
komprimierte SHA-256
`7b0d235fa40cfd7fdb7df1fec56a96b3b6ee1496b32ed2eb05be90d0ebf94253`
entspricht dem freigegebenen Snapshot. Der Build verwendet deshalb
das historische Snapshot-Label `2026-11-28`. Rohdaten, Paket,
Prüfausgaben und isolierte Prüfprofile liegen außerhalb von Git.
[Offizielle Quelle und CC0-Freigabe](https://database.lichess.org/#puzzles)

### Reproduziertes Paket

`py -3.14 -u scripts/build_lichess_core_pack.py QUELLE ZIEL --expected-sha256 HASH --snapshot 2026-11-28`
lief mit Exit 0. Es profilierte 6.193.530 CSV-Zeilen in 206,216 s
und prüfte 20.001 Kandidaten in 97,744 s. Ein Duplikat wurde
in der 3000+-Schicht durch den nächsten Kandidaten ersetzt.
Alle sieben vorgesehenen Quoten wurden gefüllt. Schema 1,
Revision `2026-11-28-7b0d235fa40c`, 20.000 Aufgaben und 10.818.647
Bytes JSONL. SHA-256
`2ebc99d811d159e42a39ae33acb280c2e6a410826d9c67f24386924343b338a6`
entspricht dem früheren macOS-Payload bytegenau. Das neu erzeugte
Manifest und Importprotokoll tragen eigene Erstellungszeiten.
Das Pack wurde über die reguläre `PackLibrary.install` im konfigurierten
Windows-Standardkatalog installiert. Der Index wurde geöffnet und die
installierte JSONL erneut gegen den historischen SHA-256 abgeglichen.
Die Installation hat die aktive Pack-Auswahl und Lernhistorie nicht geändert.

Ein unabhängiger Lauf mit chess.js 1.4.0 spielte die
108.250 UCI-Halbzüge aller 20.000 Aufgaben aus den ursprünglichen FENs
nach. Er meldete keine illegalen Züge und erkannte in 2.916
Datensätzen am Ende ein Matt. Der Lauf dauerte 27,425 s
und endete mit Exit 0. [chess.js](https://github.com/jhlywa/chess.js)

### Stichprobe aus Realdaten

Die Auswahl enthält 84 reproduzierbar ausgewählte Aufgaben, je zwölf
pro Ratingband, und 22 gezielte Ergänzungen mit Matt-in-zwei- oder
Matt-in-drei-Tags. Der Seed `IVB-real-audit-2026-11-30` sortiert
die IDs pro Band nach SHA-256. Ausgewählt wurden zusätzlich bis zu
zwei Aufgaben je Mattdistanz und Band. Damit umfasst die Stichprobe
106 Aufgaben. Sie enthält bewusst überproportional viele Mattaufgaben.

Alle 106 Datensätze stimmten nach der Normalisierung feldweise mit
ihren Zeilen im offiziellen CSV überein und ließen sich im regulären
PuzzleSession-Pfad lösen. Der zweite Regelkern bestätigte 614
Halbzüge und die drei alternativen Schlussmattzüge, die auch der
Katalogspieler als gelöst wertete. Der vollständige Pack-Audit fand
null exakte und null spielgleiche Duplikatgruppen.

Die Suche mit höchstens 20.000 Knoten pro Aufgabe bewies alle 14
geprüften Matt-in-zwei-Lösungen und zwei der 13 Matt-in-drei-Lösungen.
Alle 16 vollständigen Beweise bestätigten den gespeicherten Erstzug
als einzigen gleich schnellen Erstzug. Bei elf Matt-in-drei-Aufgaben
blieb das Ergebnis innerhalb der Prüflimits offen. Der Lauf dauerte
583,475 s und endete mit Exit 0, ebenso der nachfolgende unabhängige
Regelabgleich. Die Einzelergebnisse und die lokalen Reproduktionsskripte
liegen neben dem Pack unter `AppData/Local/ChessAndChains/IV-B/2026-11-30`.
Die Folgeprüfung ergab keinen bestätigten Produktfehler.

### Plattform- und Runtime-Proben

Verfügbar war Windows 11 Pro x64 Build 26300. Die 12 bestehenden
Profilbackup- und Restore-Tests liefen mit
`py -3.14 -W error::ResourceWarning -m unittest tests.test_storage.BackupBundleTests -q`
in 10,477 s unter CPython 3.14.7 und SQLite 3.50.4 sowie
mit `py -3.15` in 10,463 s unter CPython 3.15.1 und SQLite 3.53.4.
Beide Durchläufe endeten mit Exit 0. WSL meldete fehlende Installation.
Windows Sandbox und ein lokaler macOS-Host standen für diese Prüfung
nicht zur Verfügung.

Der native Windows-Produktlauf mit
`scripts/verify_lichess_core_pack.py PACK PRÜFPROFIL` bestand in einem
frischen Profil. Verifikation und lokale Installation dauerten 92,601 s,
Index-Erzeugung 3,959 s, Warmstart des Index 127,311 ms. Der
kombinierte Filter fand 4.920 Aufgaben. Der Index mit 15.495.168 Byte
lieferte denselben SHA-256 wie der frühere IV-B-Lauf.
Die Desktop-Probe bestand alle zwölf Prüfungen, darunter Fehler,
Hinweise, erneute saubere Lösung, getrennte Pack-Historie und
Wiederöffnung nach Restore. Backup 113,676 ms, Restore 255,181 ms.
Ein CPython-Audit-Hook war während dieses Laufs aktiv und ließ keine
Socket-Operationen des Python-Prozesses zu. Eine Isolation des
Betriebssystems wurde in diesem Lauf nicht zertifiziert.

Das vom Desktop erzeugte reale Prüfbackup ließ sich anschließend unter
CPython 3.15.1 / SQLite 3.53.4 öffnen und neu sichern. Ein erneuter
Restore des dabei erzeugten Backups unter 3.14.7 / SQLite 3.50.4
erhielt alle drei Versuchsdaten einschließlich Lösung, Fehlern und
Hinweisen. Beide Zielprofile meldeten das dort fehlende Pack und
bestanden `PRAGMA quick_check`. Restore und Vergleich dauerten
0,566 s bzw. 0,559 s.

### Regressionen und Prüfumgebung

| Befehl mit `py -3.14 scripts/ci_tests.py` | Ergebnis |
| --- | --- |
| `headless` | Exit 0, 394 Tests in 289,990 s |
| `gui --group core` | Exit 0, 84 Tests in 74,043 s |
| `gui --group integration` | Exit 0, 100 Tests in 171,749 s |
| `pytest` | Exit 0, 11 Tests in 0,52 s |
| `inventory` | Exit 0, 589 gesammelt |

CPython 3.14.7, Tcl/Tk 9.0.4, pytest 9.2.0 aus einem
temporären Verzeichnis. Beide Shell-Selbsttests meldeten 13/13.
CLI-Versionsabfrage und Headless-Start bestanden.

## Elf zuvor offene Matt-in-drei-Aufgaben

Basis **5c1aced29cd85f697d61536c58143e3754ef7879**. Aus dem lokalen
IV-B-Audit wurden die elf Einträge mit offenem Matt-in-drei-Befund
übernommen. FEN, Rating und UCI-Züge stimmten mit den Datensätzen
des installierten Pakets überein. Der Pack-Hash blieb
`2ebc99d811d159e42a39ae33acb280c2e6a410826d9c67f24386924343b338a6`.
Alle elf mitgelieferten Linien wurden in `PuzzleSession` ohne Hilfe
oder Fehlzug gelöst.

Ein separater Tiefensuchlauf mit den legalen Zuglisten und Mattzuständen
von chess.js 1.4.0 prüfte nach dem Gegner-Setupzug nacheinander Matt
in eins, zwei und drei. Auf Verteidigerzügen muss jede legale Antwort
zum Matt führen. Geprüft wurden alle legalen Erstzüge sowie alle drei
Angreiferzüge der gespeicherten Lösung. Vergleichsproben deckten ein
Matt in eins, ein Matt in zwei mit sechs Erstzügen und ein Patt ab.
Die Suchhorizonte der elf geprüften Stellungen konnten ab ihrem
Setupzug aufgrund der Halbzugzähler (0 bis 14) und der kurzen
erfassten Zuggeschichte weder die 50-Züge- noch die dreifache
Wiederholungsregel erreichen. Damit durfte der Referenzlauf
Stellungsergebnisse innerhalb dieses Horizonts wiederverwenden.
[chess.js](https://github.com/jhlywa/chess.js) · [Lichess-Puzzleformat](https://database.lichess.org/#puzzles)

Der Referenzlauf prüfte insgesamt 543.735 Knoten und bestätigte
für alle elf Stellungen Matt in genau drei mit genau einem
schnellsten Erstzug. Dieser stimmt jeweils mit der Kataloglösung
überein. Auch alle 33 Angreiferzüge der elf aufgezeichneten Linien
halten das jeweilige Matt innerhalb der verbleibenden Züge.
Die Referenzsuche lief in Node.js 26.13.1 in 12,033 s über alle
elf Fälle mit einem Limit von fünf Millionen Knoten je Fall.

Der reguläre Projektbeweis `prove_forced_mate` lief unter
CPython 3.14.7 mit `max_moves=3` und 300.000 statt 20.000 Knoten
je Fall. Zehn Beweise waren vollständig. Sie benötigten je
27.805 bis 108.713 Knoten und bestätigten denselben Erstzug und
dieselbe Distanz wie die Referenz. chess.js konnte die zehn
ausgegebenen Beispiellinien separat bis zum Matt nachspielen.
Der elfte Fall blieb im regulären Lauf nach 658,222 s innerhalb
dieses Budgets offen.

Für den letzten Fall bestätigte eine separate Tiefensuche direkt
mit `ChessRules` nach 470.189 ausgewerteten Stellungen bei
einem Limit von 1.500.000 dasselbe Ergebnis. Die Suche verwendete
einen Cache und denselben begrenzten, remisanspruchsfreien Horizont.
Sie lief in 159,639 s mit Exit 0.

Der maschinelle Vergleich bestätigte **11 von 11** Übereinstimmungen
bei Mattdistanz und eindeutigem Katalogerstzug. Die elf fachlichen
Prüffälle sind damit geklärt. Die Projektprüfung ergab keinen
bestätigten Produktfehler. Die lokalen Eingaben, Suchskripte und
`comparison.json` liegen unter
`AppData/Local/ChessAndChains/IV-B/2026-11-30/mate-in-three-followup`.
Die Änderungen am Repository beschränken sich auf die Prüfnachweise.

### Regressionen

Unter Windows 11 mit CPython 3.14.7 und Tcl/Tk 9.0.4 liefen erneut
die vier lokalen CI-Testgruppen. Die Headless-Gruppe bestand
394 Tests in 289,903 s, die beiden nativen Gruppen 84 Tests in
61,586 s und 100 Tests in 171,004 s. Die Figurensatzgruppe
bestand elf Tests in 0,59 s. Alle vier Aufrufe von
`py -3.14 scripts/ci_tests.py` endeten mit Exit 0. Das Inventar
bestätigte 589 Tests. Beide Shell-Selbsttests meldeten 13/13.
CLI-Version und Headless-Start liefen mit Exit 0.
