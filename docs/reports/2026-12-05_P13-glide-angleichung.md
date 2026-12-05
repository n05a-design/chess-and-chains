# P1.3 – Glide-Angleichung auf Shell 0.13.0 und Bento 0.5.2

**Datum:** 05.12.2026 · **Basis:** `main` `e1b5140` · **Version:** V.0.4.1 (unverändert)
**Auftrag:** Owner-Entscheidung 1 vom 05.12.2026.
**Status:** IMPLEMENTED; TESTED unter Linux/Tk 8.6 (Xvfb, künstliche Profile). Native macOS-/Windows-Sichtprüfung: NOT TESTED.

## Bestandsaufnahme der drei Repositories (05.12.2026)

| Repository | Stand | Framework |
|---|---|---|
| glide-to-do | `main` `287a3a14afa7` (PR #215, Windows-Rendering-Korrektur) | Shell 0.13.0, Bento 0.5.2, System V1.116, Glide 1.3.0 lokaler Kandidat |
| steps | `main` `04d0f17` | Shell 0.12.0, Bento 0.5.1 (Checkpoint `8a63d166`) |
| chess-and-chains | `main` `e1b5140` | Shell 0.12.0, Bento 0.5.1 (Checkpoint `8a63d166`) |

Stabilität: Die Glide-Main-Prüfung auf `b310520a` war rot (Windows-Vollprüfung).
PR #215 korrigierte das; die Glide-Prüfung auf `287a3a14` lief bei Erstellung
dieses Berichts noch. Der Merge dieses PRs setzt einen grünen Glide-Lauf auf
`287a3a14` voraus (siehe PR-Beschreibung).

## Checkpoint und Übernahme

- `framework_checkpoint.py --commit 287a3a14… --basis e950875…` → Checkpoint
  `b5474990c63092a6…`, 69 Dateien, keine lokalen Abweichungen; `--pruefen`: unverändert.
- `interface_changes`: `removed` und `changed` leer; hinzugefügt `controls.HeaderCard`
  und `spellcheck.SpellCheckController`/`SpellCheckResult`/`analyze`.
- Trockenlauf `shell_uebernehmen.py --pruefen --mit-bento src`: keine Host-Vertragsbefunde.
- Übernahme mit `--sicherung` außerhalb des Arbeitsbaums: Shell 0.13.0 (47 Dateien),
  Bento 0.5.2. Kein manueller Patch in `src/glide_shell` oder `src/glide_bento`.

## Für Chess & Chains relevante Änderungen

| Änderung | Übernahme |
|---|---|
| `HeaderCard` (D112) | Kopfbereich umgestellt; Chess-Identität, Kopfaktionen und Responsive-Logik unverändert. Kopfhöhe +2 px (1-px-Kontur innerhalb der Karte), Sichtvergleich Hell/Dunkel ohne weitere Abweichung. |
| `BentoCard.fill_key` vereinheitlicht | Startseite nutzt Standardrolle `card`; keine Anpassung nötig, Bento-Selbsttest und Startseitentests grün. |
| Spellcheck-Härtung | Nicht genutzt; keine Glide-Produktfunktion übernommen. |

## Prüfungen (Linux, Python 3.12.3, Tk 8.6.14, Xvfb)

| Befehl | Ergebnis |
|---|---|
| `python -B -m glide_shell.selftest` | 16/16, Manifest 47 Dateien (`287a3a14afa7`) |
| `python -B -m glide_bento.selftest` | 16/16 |
| `python -B -m glide_shell.conformance src` | conform |
| `scripts/verify_glide_integration.py` | Exit 0 |
| `scripts/ci_tests.py headless` / `gui --group core` / `gui --group integration` / `pytest` | siehe PR, jeweils Exit 0 |
| `check_policy.py`, `verify_document_links.py`, `verify_starter.py` | Exit 0 |

## Befund an Glide (D110)

HeaderCard folgt wachsendem Slot-Inhalt nicht (feste Body-Fensterhöhe). Hostseitiger
Ausgleich in `ChessApp._settle_header_card`; Portierungsanforderung 5 in der
[Übernahmematrix](../architecture/GLIDE_ADOPTION_MATRIX.md#kanonische-portierungsanforderungen).

## Rückkehr

Revert des Merge-Commits stellt Shell 0.12.0/Bento 0.5.1 mit den alten Manifesten
wieder her; die Checkpoint-Sicherung ist zusätzlich lokal vorhanden.

## Offen

- NOT TESTED: native Sichtprüfung des Kopfbereichs auf macOS/Tk 9 und Windows.
- STEPS steht weiter auf 0.12.0/0.5.1; gemeinsame Angleichung ist dort separat zu beauftragen.
