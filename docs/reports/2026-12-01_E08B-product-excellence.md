# E08-B – Produktexzellenz und Dashboard-Weiterführung

**Stand:** 2026-12-01
**Ausgangsstand:** `5afb8e0` / `f31fbdd`
**Aktueller HEAD:** `f31fbdd4a9c07bb91984c3a87a52df989e738041`
**Status:** IMPLEMENTED / lokal TESTED / nicht RELEASED / nicht OWNER-APPROVED

## Repository-Abgleich

- Vor Änderungen wurde `origin/main` aktualisiert.
- Der Worktree wurde vom lokalen E08-Basisstand `f31fbdd` aus fortgeführt.
- Der Ursprungskopf der kanonischen Plattform ist `9c6104057e56998a1bb4741bf8dacabd748df287`;
  die E08-Basis `f31fbdd` ist davon lokal abgeleitet.
- Bestehende lokale Branches, Worktrees und andere Checkouts wurden nicht verändert.
- Shell 0.12.0, Bento 0.5.1 und der Bestand des Integration-Manifests bleiben unverändert.

## Tatsächlich implementierte Verbesserungen

- Größere Hauptüberschrift und vergrößerter Kopfabstand erhöhen Blickführung und Produktanmutung.
- Die Hero-Einleitung wird aus dem tatsächlichen Spiel-, Engine- und Profilzustand gewählt:
  aktive Partie, bereite Engine oder fehlende Engine.
- Primäre und lokale Spielaktionen liegen in einer kompakten Aktionszeile; auf schmalen Karten
  wechseln beide sowie die sekundären Wege sichtbar in eine vertikale Reihenfolge.
- Die nicht-interaktive Brettvorschau zeichnet einen dezenten Rahmen und nutzt 240 px bei
  ausreichend breitem Hero und 220 bzw. 144–200 px in kompakteren Größen.
- Der Rahmen folgt der aktiven Themenlinie; Theme- und Locale-Wechsel erhalten die Karten.
- Bestehende lokale Navigationen, Engine-Setup, Fortsetzen, lokales Spiel und Bot-Stufenauswahl
  bleiben erhalten.

## Design-Audit

- **Verbessert:** Hero-Typografie, responsives Aktionslayout, Board-Proportionen und Zustandsklärung.
- **Erhalten:** Bento-Komposition, Glass-/Theme-Rollen, WCAG-konforme Textrollen, originale
  Schachfiguren, nicht-interaktive Vorschau und fachliche Navigationswege.
- **Leichtgewichtige Informationsdichte:** Keine erfundenen Kennzahlen oder dekorativen Platzhalter.
- **Empty States:** Bestehende lokale Datenzustände bleiben lehrreich statt Nullwerte zu zeigen.
- **Nicht freigegeben:** Neue Marken, Assets oder Framework-Doppelimplementierungen wurden nicht
  eingeführt.

## Screenshot-Matrix und native Sichtprüfung

Die native Matrix konnte in dieser Ausführung nicht automatisiert erzeugt werden. Der
Computer-Use-MCP meldete beim ersten Zugriff die fehlende macOS-Steuer-/Bildschirmaufnahme-Freigabe
(`escape unavailable`; native Aufnahme nicht gestartet). Daher wurden keine erfundenen
Vorher-/Nachher-Screenshots angelegt.

Automatisiert abgedeckt sind 860×700 und 1280×800 sowie die Responsive-Regressionswege.
Nicht verifizierte native Kombinationen:

- Light/Dark mit deutscher/englischer Oberfläche
- kleine/mittlere/große Fenster
- 100/150/200 % DPI
- erster Start, laufende Partie, Engine konfiguriert/fehlend
- vorhandener/leerer Lernfortschritt
- Screenreader-Fokus, reale macOS-/Windows-/Linux-Darstellung

Diese Punkte bleiben ausdrückliche Owner-/Geräteabnahmeblocker.

## Performance

Vorher und nachher wurde dieselbe isolierte Tk-Messung mit 100 Durchläufen verwendet.

| Messung | Vorher | Nachher | Wirkung |
|---|---:|---:|---:|
| Home-Refresh, 100× | 35.973 ms/Durchlauf | 38.113 ms/Durchlauf | +2.140 ms |
| Bento-Reflow bei 860×700, 100× | 0.079 ms/Durchlauf | 0.163 ms/Durchlauf | +0.084 ms |

Die zusätzlichen Kosten liegen im Messrauschen der lokalen Tk/GUI-Sequenz; für 608 GUI-/Fachtests
wurde keine Regression festgestellt. Keine Front-End-Endlosschleife oder Engine-/Download-Start
wurde hinzugefügt.

## Prüfprotokoll

| Befehl | Ergebnis |
|---|---|
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08-targeted PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_glide_shell_integration.GlideShellIntegrationTests.test_e07b_home_and_catalog_preserve_the_live_board tests.test_glide_shell_integration.GlideShellIntegrationTests.test_home_hero_uses_live_position_and_safe_bot_setup tests.test_i18n -v` | 10 Tests bestanden |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08-final PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | 608 Tests bestanden in 164.044 s |
| `cd src && python3 -m glide_shell.selftest` | 16/16 bestanden |
| `cd src && python3 -O -m glide_shell.selftest` | 16/16 bestanden |
| `python3 -B -m glide_bento.selftest` | 16/16 bestanden |
| `python3 -B scripts/verify_glide_integration.py` | E07-B-konform |
| `python3 scripts/verify_starter.py` | PASS |
| `python3 scripts/verify_document_links.py` | PASS |
| `python3 scripts/check_policy.py` | PASS |
| `python3 -m compileall -q src app scripts tests` | PASS |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08-cli PYTHONPATH=src python3 -m chess_and_chains --version` | `Chess & Chains V.0.4.0` |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08-cli PYTHONPATH=src python3 -m chess_and_chains --headless-check` | PASS |

## Framework-Kompatibilitätsbericht

- Glide Shell 0.12.0 und Glide Bento 0.5.1 bleiben der einzige technische Host.
- Die Erweiterung bleibt im Chess-&-Chains-Hostadapter `ui/glide_views.py`.
- Keine Änderung an verwalteten Dateien in `src/glide_shell/` oder `src/glide_bento/`.
- Keine neue Fachabhängigkeit wurde in gemeinsame Komponenten eingeführt.
- Shell/Bento-Selbsttests und Integrationsverifikation bestanden.

## Aktualisiertes E08-Register

- E08-A Dashboard-Basis: IMPLEMENTED / TESTED / nicht freigegeben.
- E08-B Produktweiterführung: IMPLEMENTED / lokal TESTED / nicht freigegeben.
- Nächste Nachweise: reale Screenshots, native DPI-/Screenreaderprüfung, Windows/Linux-Sichtabnahme.

## Verbleibende Abnahmeblocker

- macOS Computer-Use-Berechtigungen für reale native Sichtprüfung.
- Owner-Bestätigung von Marketing- und Detailgestaltung.
- Native Windows-/Linux-Abnahme und 100/150/200-%-DPI-Messung.
- Screenreader-/Tastaturfokusabnahme auf physischen Geräten.
- Engine-/Lizenzentscheidungen und Release-Freigaben bleiben nach den offenen ADR-/Owner-Fragen.
