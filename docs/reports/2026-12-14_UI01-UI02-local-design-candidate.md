# UI01/UI02 – Lokaler Designkandidat (14.12.2026)

Basis `47b67a45e761959cd3b8ab4ce0cba905462060f6`, E07B-Pin unverändert (Shell 0.18.0 / Bento 0.9.1).
Status: LOCAL, nicht committed, nicht gepusht, nicht gemergt, nicht released.

## Umsetzung und bisheriger Nachweis

- Rubik 700 DE/EN, Headline in der Hero-Kachel, originaler Springer unten bündig.
- Hero-Brettvorschau entfernt, Tagesrätsel-Brett und tatsächliche Spielaktionen erhalten.
- Dynamische Spielstatus-Titel; reduzierte redundante Texte; responsive Bento-Bänder.
- Tagesrätsel reflow anhand tatsächlicher Textbreite; Höhenangleichung in Training und Analyse.
- Vor diesem Dokumentationsschnitt: 29 Home-, 13 Spacing- und 36 Shell-Integrationstests bestanden (78/78), 47 Geometriemessungen ohne gemeldete Kandidaten oder Laufzeitfehler, sechs dreispaltige Bänder mit identischen Ober-/Unterkanten. Quelle: lokale Windows-Ausführung vom 14.12.2026, Evidenzordner `ui02-workspace-bands-xfw5rhu0`.
- 42 bestehende Logo-Ausgaben geprüft; neue Assets separat im Assetregister nachgewiesen. Keine neue Runtime-Abhängigkeit.

## Grenzen und Folgeauftrag

Die bisherige Prüfung erfasst nicht alle visuellen Defekte, Plattformen oder
installierten Pakete. Main-Nachqualifikation, persönliche Sichtabnahme,
vollständige Offline-/DPI-/Screenreader-Abnahme und Vertriebsrechte sind offen.
Gemeinsame Button-Randartefakte, Fokusumrisse und Sidebar-Oberflächen sind ein
separater Glide-Quellauftrag. Kein Host-Hotfix an Framework-Lieferkopien.
M3-Freigaben und gemeinsame Tests vor einem neuen Pin beachten.

## Vollständiger lokaler Prüflauf

Ergebnisse werden nach Durchführung in diesem Bericht ergänzt.

| Prüfung | Exit |
|---|---:|
| `-B scripts/verify_starter.py` | 0 |
| `-B scripts/verify_glide_integration.py` | 0 |
| `-B scripts/verify_document_links.py` | 0 |
| `-B scripts/build_brand_assets.py --check` | 0 |
| `-B scripts/check_policy.py` | 0 |
| `-B scripts/verify_python_offline.py` | 0 |
| `-B scripts/ci_tests.py inventory` | 0 |
| `-B -m ruff check .` | 0 |
| `-B -m mypy` | 0 |
| `-B scripts/ci_tests.py headless` | 0 |
| `-B scripts/ci_tests.py pytest` | 0 |
| `-B scripts/ci_tests.py gui --group shell` | 0 |
| `-B scripts/ci_tests.py gui --group workflows` | 0 |
| `-B scripts/ci_tests.py gui --group integration` | 0 |
| `-B -m glide_shell.selftest` | 0 |
| `-B -m glide_bento.selftest` | 0 |

Alle Exitcodes 0: ja.
Prüfprotokolle lokal im Ordner `ui02-local-qualification-vvbpe72q`. Der Policy-Check erfasst nach seinem bestehenden Vertrag primär Git-Index-Dateien; neue ungetrackte Assets erfordern vor dem Commit eine separate Prüfung. Kein Nachweis einer Installerversion oder anderer Plattformen.
