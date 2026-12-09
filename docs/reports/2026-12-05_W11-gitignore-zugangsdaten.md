<!-- SPDX-License-Identifier: MPL-2.0 -->
# W11 – Lokale Ignore-Regeln für Zugangsdaten prüfen

**05.12.2026 · Grundlage `5c23d5a0d1464160417941c4840ebfc2c79c0fd7` (PR #51 integriert) · lokaler Branch
`codex/chess-chains-gitignore-sicherheit`.** Ausgangspunkt ist der gesicherte lokale
Commit `e4274af7d59eeeb754ba3ed4729036cf6cc6a18e`. Der eigenständige Änderungsstand
wurde mit KI-Unterstützung vorbereitet. GitHub-`main` wurde über `git ls-remote`
abgeglichen.

## Entscheidung zu den Mustern

- Die vorhandenen `.env`- und `.envrc`-Regeln bleiben an ihrem bisherigen Ort.
  `.env.*` deckt weitere lokale Varianten ab. `.env.example` bleibt als
  öffentliche Vorlage sichtbar.
- Schlüssel-, Zertifikats-, Keychain- und Provisioning-Endungen sowie `.netrc`
  werden übernommen. `.key`-Dateien werden ausschließlich unter dem lokalen
  Verzeichnis `local-signing/` am Repository-Stamm ignoriert. Für ein künftig benötigtes öffentliches Zertifikat
  oder eine Fixture ist gegebenenfalls eine enge Pfadausnahme zu prüfen.
- JSON-Regeln orientieren sich an Dateinamen und Trennzeichen um
  `credentials`, `secret` und `secrets` sowie an der verbreiteten
  `client_secret_…`-Form. Token-Textdateien haben konkrete Dateinamen
  für Token, Zugriff, Authentifizierung und Refresh.
- Die pauschale Regel `*.tmp` entfällt. Temporäre Build-Dateien sind in
  vorhandenen Build-Verzeichnissen bereits erfasst. Test-Fixtures mit dieser
  Endung bleiben sichtbar.
- Die Regeln sind eine Hilfe beim Hinzufügen von Dateien. Frei benannte
  Zugangsdaten und bereits versionierte Inhalte erfordern eine eigene Prüfung.

## Prüfungen

Windows x86-64, CPython 3.14.7, Tcl/Tk 9.0.4 und separater Testdatenpfad.
Prüfstand war der genannte Basiscommit mit der lokalen `.gitignore`-Änderung.

| Prüfung | Ergebnis |
| --- | --- |
| `git check-ignore --no-index --stdin -z` gegen Basis, Originalcommit und Entwurf in isoliertem Git-Repository | Exit 0 des Vergleichsskripts. 926 bestehende Pfade ohne neue Treffer. 46 synthetische Pfade, davon 33 wie erwartet ignoriert und 13 sichtbar. Die ursprünglichen Muster hätten acht der 13 sichtbaren Beispiele ausgeblendet, darunter beide `.env.example`-Pfade, Design-Tokens und `parser.tmp`. |
| `py -3.14 -B -m glide_shell.selftest`, `py -3.14 -BO -m glide_shell.selftest`, `py -3.14 -B -m glide_bento.selftest` | Je Exit 0 und je 16/16. |
| `py -3.14 -B scripts/verify_glide_integration.py`, `verify_starter.py`, `verify_document_links.py`, `check_policy.py` | Je Exit 0. |
| `py -3.14 -m compileall -q src app scripts tests`, `py -3.14 -B -m chess_and_chains --version` und `--headless-check` | Je Exit 0. CLI-Version V.0.4.1. |
| `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 PYTHONPATH=src py -3.14 -B -m unittest discover -s tests -v` | Auf der ursprünglichen Basis `e1b5140`: 647 Tests erfolgreich, ein Importfehler des separaten pytest-Moduls und Exit 1. `pytest` war in diesem Interpreter nicht installiert. Der kombinierte Lauf wurde auf `5c23d5a` nicht wiederholt. |

| Temporäre CPython-3.14.7-Umgebung mit pytest 9.2.0, `python -B scripts/ci_tests.py pytest` | Auf der aktuellen Basis Exit 0, 11/11 Figurensatz-Tests bestanden. |
| `py -3.14 -B -m unittest tests.test_native_packaging` | Auf der aktuellen Basis Exit 0, 11/11 mit PR #51 hinzugekommene Packaging-Tests bestanden. |
| `git diff --cached --check` | Exit 0. |

### Nachprüfung für den lokalen Signierordner

`git check-ignore --no-index --stdin -z` bestätigte alle neun synthetischen
Pfadfälle. `local-signing/release.key` und `local-signing/windows/release.key`
werden ignoriert. Keynote-Beispiele am Repository-Stamm, unter `marketing/`
und unter `design/Keynote/` bleiben sichtbar. Ein gleichnamiger Ordner
unter `marketing/` fällt nicht unter die Regel. `design-tokens.txt`
bleibt am Stamm und unter `docs/design/` sichtbar, `auth/access_token.txt`
wird weiterhin ignoriert.

## Übergabe

Der fachliche Diff besteht aus `.gitignore` und diesem datierten
Prüfnachweis samt Berichtsindex. Rückkehr durch Revert des Folgecommits.
GitHub-CI und Review folgen beim Anlegen des Draft-PRs nach separatem Auftrag.
Der ursprüngliche lokale Commit und die bestehenden Git-Arbeitsstände
bleiben als Herkunfts- und Rückkehrnachweis verfügbar.
