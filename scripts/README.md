# Prüfscripte

`dev_environment.py check|setup` diagnostiziert bzw. erstellt die lokale `.venv` mit `.[dev]` und verweigert Klone in Sync-Ordnern. Anleitung: [Entwicklungsumgebung](../docs/development/DEVELOPMENT_SETUP.md).

`verify_starter.py` prüft nur Repository-/Prompt-/Manifest-Vollständigkeit. Es testet weder Schachregeln noch GUI, Engines, Lizenzen, Installer oder Plattformkompatibilität. Ziel: Foundation F0 sauber halten. Erweiterungen erst mit neuen getrennten QA-Tools und tatsächlichen Nachweisen.

`build_piece_fallback.py` erzeugt die PNG-Größenbänder aus den autorisierten SVG-Exporten. Werkzeugversionen und Prüfbefehle stehen im [Rendering-Vertrag](../docs/development/PIECE_RENDERING.md). `perf_rendering.py` misst den Brett-, Vorschau- und Startpfad mit nativer Tk-Laufzeit und separaten Prozessen.

## Reproduzierbare Zusatzprüfungen aus Auftrag II

- Mit PYTHONPATH=src erzeugt python scripts/verify_chess_reference.py einen NDJSON-Korpus. node scripts/check_chess_reference.cjs PFAD_ZU_CHESS_JS KORPUS prüft ihn gegen separat installiertes chess.js 1.4.0 (BSD-2-Clause). Das Werkzeug installiert keine Abhängigkeiten. Fehler geben FEN, Seed und kürzesten reproduzierten Halbzugpräfix der verglichenen Partie aus. FEN-Vergleich normalisiert das en-passant-Feld auf legal nutzbare Schläge. [Referenzbibliothek](https://github.com/jhlywa/chess.js)
- python scripts/verify_python_offline.py verwendet einen CPython-Socket-Audit-Hook mit Positivkontrolle. Seine Reichweite und die Voraussetzungen des Betriebssystemnachweises stehen im [Testplan](../docs/qa/TEST_PLAN.md).

- PYTHONPATH=src python scripts/benchmark_archive.py --games 1000 (maximal 10.000)
  vergleicht den vollständigen Zeitfilter-Scan mit der begrenzten Seite
  und prüft Backup und Restore in einem separaten temporären Profil.

- PYTHONPATH=src python scripts/benchmark_study_restore.py --depth 3
  erzeugt aus der Startstellung einen einzelnen 9.323-Knoten-Baum und
  vergleicht Inhaltsschlüssel, Repertoire-PGN und Herkunftsverweise nach
  dem Restore in ein zweites Profil. Tiefe 1 eignet sich als kurzer Smoke.

- PYTHONPATH=src python scripts/audit_puzzle_quality.py PACK --sample-size 50
  validiert ein lokales Pack, meldet exakte Inhaltsduplikate trotz
  verschiedener IDs und prüft für die ersten 50 nach ID sortierten
  Aufgaben alle direkten Mattzüge am Ende der gespeicherten Zugfolge.
  Das JSON-Protokoll ist ein Befund für die Redaktion. Die Prüfung
  lässt Pack und Trainingshistorie unverändert.
  Mit `--prove-mates --node-budget 10000` kommen für dieselbe
  Stichprobe begrenzte Regelbeweise für markierte Matt-in-zwei- und
  Matt-in-drei-Aufgaben hinzu. Das Protokoll führt außerdem getrennte
  Gruppen für exakte FEN-Duplikate und dieselbe spielbare Stellung.

- PYTHONPATH=src python scripts/verify_repertoire_export.py erzeugt
  einen NDJSON-Korpus mit sieben Repertoire-PGNs und erwarteten
  UCI-Pfaden. Installiere `@mliebelt/pgn-parser@1.4.20`,
  `@echecs/pgn@5.0.0` und `chess.js@1.4.0` mit
  `npm install --ignore-scripts --no-audit --no-fund` in einem externen
  Prüfverzeichnis. Kopiere `check_repertoire_readers.mjs` dorthin und
  rufe das Skript mit Node und dem UTF-8-Korpuspfad als Argument auf.
  Die Variantenleser vergleichen jeden Pfad. chess.js spielt die
  geparsten SAN-Züge nach und prüft außerdem den direkten Hauptlinienimport.

- PYTHONPATH=src python -W error::ResourceWarning scripts/benchmark_game_soak.py
  prüft standardmäßig 120 deterministische Partien mit bis zu 40
  Halbzügen, FEN und PGN samt Undo/Redo sowie 100 aufeinanderfolgende
  Start-, Such- und Stoppzyklen des lokalen UCI-Mocks.
