# Connected Learning · Arbeitsstand

**Status:** V-A lokal geprüft. V-B begonnen. Die verbleibenden
Abnahmekriterien für V-B bis V-G müssen aus dem vollständigen Auftrag
übernommen werden.

## Ausgangsbasis

Der lokale Worktree liegt unter
`~/.codex/worktrees/chess-and-chains-connected-learning` auf
`codex/connected-learning`. Ausgangscommit und verifizierter Stand von
`origin/main` ist `d434286a5ab60eb65c2c4b21a1dcd2de5eda88ee`.
[PR #28](https://github.com/n05a-design/chess-and-chains/pull/28) ist
gemergt. Der [Main-Lauf](https://github.com/n05a-design/chess-and-chains/actions/runs/46185911020)
meldet 14/14 erfolgreiche Jobs. Der separate Worktree enthält keine
Owner-Designänderungen.

Die Pfade und SHA-256-Werte des vorhandenen Stockfish-Archivs, der
Binary, des exportierten NNUE-Netzes sowie des produktiven Lichess-JSONL
und seines validierten SQLite-Index stimmen mit dem
[IV-A-Abschlussbericht](2026-11-28_IV-A-stockfish-integration-compliance.md)
überein. Es erfolgte ein Dateiabgleich mit `shasum -a 256` ohne erneute
Beschaffung. IV-A und IV-B wurden dafür nicht erneut ausgeführt.

## Gesicherter Umfang

- `3022763` erweitert den vorhandenen `PuzzleKey` um die typisierte
  Quelle und eine revisionsgebundene persönliche Aufgabenidentität.
  Das bereits gespeicherte Schlüssel- und Checkpoint-Format bleibt
  kompatibel. Eine neue persönliche Revision erbt keine früheren Wertungen.
- `0799f9d` ergänzt einen begrenzten Mattbeweis auf dem bestehenden
  Chess-Core. Ein Kandidat kann seine eingebettete Zuggeschichte zur
  Prüfung nutzen. Der Suchlauf findet alle gleichwertigen Erstzüge
  zur kürzesten nachgewiesenen Mattdistanz. Bei längeren Mattaufgaben
  berücksichtigt die Prüfung auch Verteidigungen und Remisansprüche.
  Diese Grundlage ist noch keine bewertbare persönliche Sammlung.

## Prüfungen

Umgebung macOS 27.2.1, Apple Silicon, Python 3.14.5. Python-Prüfungen
verwendeten `PYTHONPATH=src` und je Abschnitt ein temporäres Verzeichnis
für `CHESS_AND_CHAINS_DATA_DIR`.

| Stand | Befehl | Ergebnis | Exitcode |
| --- | --- | --- | ---: |
| `3022763` | `python3 -m unittest tests.test_training -v` | 17 Tests | 0 |
| `0799f9d` | `python3 -m unittest tests.test_training tests.test_engine_analysis` | 41 Tests | 0 |
| `0799f9d` | `python3 -m unittest tests.test_storage tests.test_puzzles -q` | 85 Tests | 0 |
| Beide Funktionscommits | `python3 scripts/verify_document_links.py`, `python3 scripts/check_policy.py` | bestanden | 0 |
| `0799f9d` | `python3 scripts/verify_starter.py`, `git diff --check d434286...HEAD` | bestanden | 0 |

Der End-to-End-Lauf und die vollständige Regression folgen auf dem
fertigen Funktionsstand. Die hier ausgeführten Analysetests verwenden
Fixtures.

## Nächster ausführbarer Schritt

Die Historie des Projektchats lieferte den Master-Prompt bis Abschnitt
8.3. Die anschließenden Anforderungen und Abnahmekriterien wurden über
eine Nachfrage angefordert. Nach Erhalt zuerst V-A mit dem vollständigen
Vertrag abgleichen. Danach V-B über den bestehenden Kandidatenvertrag
fortsetzen. Frische Vergleichssuchen müssen die Auswahl exakter Werte
aus IV-A übernehmen und Altbestände mit inkompatiblem Vergleichscache
ausschließen. Anschließend V-C bis V-G in der vorgegebenen Reihenfolge
abarbeiten.

ADR-001, Q-001 und Q-023 bleiben offen. Der Arbeitsstand wurde lokal
gesichert. Entwicklung und Dokumentation sind KI-unterstützt.
