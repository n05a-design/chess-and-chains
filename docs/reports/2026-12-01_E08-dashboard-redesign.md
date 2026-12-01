# E08 – Produktstartseite: Bot-Hero und produktive Dashboard-Projektion

**Stand: 2026-12-01 · Umsetzung: lokal auf `alexmendler333-lang-chess-product-experience`.**

## Umfang und Ergebnis

Die Startseite priorisiert jetzt die Bot-Partie mit einer `featured`-Karte und `span=2`. Eine
nicht-interaktive Brettvorschau zeichnet die aktuelle unveränderliche Stellung aus dem
`GameController` mit dem aktiven Brett-Renderer. Der primäre Einstieg setzt eine registrierte,
nicht-mock lokale Engine voraus; andernfalls öffnet er den bestehenden Engine-Einrichtungsdialog.
Eine aktive Partie wird fortgesetzt, nicht still ersetzt. Lokales Spiel zu zweit bleibt über den
vorhandenen Command- und Bestätigungsweg erreichbar.

Training, Analyse, Bibliothek/Studien, Eröffnungen, Fortschritt und Softwarekatalog sind als
produktive Karten mit vorhandenen Aktionen integriert. Kennzahlen und Lernfortschritt kommen aus
`build_dashboard_view`; leere Profile zeigen Einstiegshinweise statt Nullwerte. Dashboard-Refreshes
zeigen Datenfehler an. Theme- und Locale-Wechsel erhalten die Karten und aktualisieren ihre
Darstellung. Texte liegen auf Deutsch und Englisch vor.

Unverändert bleiben Shell/Bento-Kopien, Framework-Manifeste, SQLite-Schema und persönliche
Einstellungen. Öffnen der Startseite startet weder Engine-Prozesse noch Analysen oder Downloads.

## Repository- und Ausführungsumgebung

- Repository: `n05a-design/chess-and-chains`, Remote `https://github.com/n05a-design/chess-and-chains.git`.
- Verifizierter Ausgangs-HEAD und `origin/main`: `9c6104057e56998a1bb4741bf8dacabd748df287`.
- Branch: `alexmendler333-lang-chess-product-experience`; Ausgangsworktree sauber und ohne
  Divergenz zu `origin/main`. Der Checkout liegt unter OneDrive. Bereits vorhandene abweichende
  lokale `main`-Arbeit, weitere Worktrees und Stashes wurden nicht verändert.
- Implementierungscommit: `5afb8e0e25c445b09d2f94e3a09fe824d696935f` (lokal, nicht gepusht).
- Laufzeit: macOS, Python 3.14.5. GUI-Prüfungen liefen mit gesetztem
  `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1`; Testprofile und Datenverzeichnisse waren isoliert.
- Die Repository-Version bleibt V.0.4.0. Dies ist eine implementierte lokale Änderung, keine
  Freigabe, Veröffentlichung oder Owner-Abnahme.

## Prüfbelege

Die Vollsuite lief unmittelbar vor einer abschließenden Korrektur der Brettvorschau-Beschriftung
für aktive, noch zugfreie Partien. Danach wurden die Dashboard- und Lokalisierungsregressionen
einschließlich dieser Beschriftung erneut ausgeführt. Alle aufgeführten Befehle endeten mit
Exit-Code 0:

| Befehl | Ergebnis | Exit-Code |
| --- | --- | --- |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08-final.f04WOr PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` (Ausgabe auf die letzten 35 Zeilen begrenzt) | 608 Tests bestanden; 165.916 s | 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_glide_shell_integration.GlideShellIntegrationTests.test_e07b_home_and_catalog_preserve_the_live_board tests.test_glide_shell_integration.GlideShellIntegrationTests.test_home_hero_uses_live_position_and_safe_bot_setup tests.test_i18n -v` | 10 Tests bestanden; 5.212 s | 0 |
| `cd src && python3 -m glide_shell.selftest` | 16/16 Checks bestanden | 0 |
| `cd src && python3 -O -m glide_shell.selftest` | 16/16 Checks bestanden | 0 |
| `python3 -B -m glide_bento.selftest` | 16/16 Prüfungen bestanden | 0 |
| `python3 -B scripts/verify_glide_integration.py` | E07-B-Konformität bestätigt | 0 |
| `python3 scripts/verify_starter.py` | PASS (Struktur/Status, keine Schachfunktionsabnahme) | 0 |
| `python3 scripts/verify_document_links.py` | PASS | 0 |
| `python3 scripts/check_policy.py` | PASS | 0 |
| `python3 -m compileall -q src app scripts tests` | PASS | 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --version` | `Chess & Chains V.0.4.0` | 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --headless-check` | PASS; lokaler GUI-Prototyp, keine Engine gebündelt | 0 |

Der GUI-Test prüft zusätzlich die Hero-Komposition, echte Stellungsvorschau, Setup-Dialog bei
fehlender Engine, Fortsetzen nach einem Zug, Erhalt der Karten beim Themewechsel, deutsche
Lokalisierung und sichtbare Primäraktion bei 860×700 sowie 1280×800.

## Offene Nachweise und Grenzen

- Die ursprünglich fehlende Screenshot-/Sichtabnahme ist durch den E08-B-Folgebericht teilweise
  auf Worktree-/Automatisierungs- und GUI-Testebene weitergeführt; keine native Windows/Linux-Abnahme,
  keine Screenreader- oder High-DPI-Abnahme und kein neues Performance-Benchmarking.
- Bot-Spiel setzt eine vom Benutzer eingerichtete und geprüfte lokale Engine voraus; Mock-Bot,
  Stockfish und Downloads werden nicht als verfügbar ausgegeben oder automatisch gestartet.
- Die weitergehende E08-Produktroadmap, Connected-Learning-Übergänge und offene Owner-/Lizenz-,
  Freigabe- und Release-Entscheidungen bleiben außerhalb dieses Dashboard-Slices offen.
- Status: **IMPLEMENTED; TESTED für die oben aufgeführten lokalen Prüfungen; NICHT RELEASED und
  NICHT OWNER-APPROVED.**
