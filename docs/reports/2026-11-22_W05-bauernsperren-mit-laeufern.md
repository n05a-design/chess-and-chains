# W05 – Bauernsperren mit Läufern (Nachtrag)

Status: **TESTED** (nur Windows, lokal). AI-assisted (Antigravity); menschliche Prüfung offen.

## Herkunft

Die Erkennung toter Stellungen mit geschlossener Bauernsperre wurde um Läufer erweitert (`src/chess_and_chains/chess/dead_positions.py`, Golden-Tests in `tests/test_chess_golden.py`). Der Code stammt aus dem Sicherungsbranch `backup/chess-chains-connected-system-2026-12-01` (WIP vom Gerätewechsel, Commit `43b6a9d`). Der ursprüngliche Arbeitsbericht dieses Pakets wurde nie committet und ging verloren. Dieser Bericht ersetzt ihn und belegt nur den hier nachgeprüften Stand.

## Nachweis

| Befehl | Ergebnis |
|---|---|
| `python -m unittest tests.test_chess_golden tests.test_game_controller` | 61 Tests OK |
| `scripts/check_policy.py` | PASS |

Windows, Python-venv `.venv`, Merge-Commit `5a56795`.

## Offen

- Fachliche Review der Läufer-Logik (Beweisidee: Läufer auf Feldern, die nie eine Bedrohung erreichen können) durch den Owner.
- Rekonstruktion des verlorenen Originalberichts, falls auf anderen Geräten vorhanden.
