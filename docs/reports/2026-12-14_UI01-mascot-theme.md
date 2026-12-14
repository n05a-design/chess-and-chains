# UI01 – Dashboard-Springer: Themenfarbe, Dark Mode und Skalierung

Stand 14.12.2026. Quellbasis `04798e80bb8d29e8a7f9981433c66b7a43b448b1`; lokaler, nicht freigegebener Host-Nachtrag. SHA-256 des vor der Dokumentation gesicherten Quellpatches: `784eda16a43f0fedb77a59439d9a0f2f1e08c7c1ec1df49c02c36424a6ced94c`.

## Umsetzung

- Kontur folgt `ThemePalette.view_title`; neutrale Füllung und Schatten wechseln mit `is_dark` (hell `#F5F5F5`/`#D8D8D9`, dunkel `#30343B`/`#202329`).
- Laufzeit-Rasterisierung des unveränderten Original-SVG über den bestehenden Standardbibliothek-Renderer; 208/312 px statt 160/240 px, Anker unten rechts.
- GUI-Regression prüft Farbwechsel, Rastergrößen, Transparenz, Kartenidentität und Spielzustand; keine Änderung an Shell/Bento oder Datenformaten.

## Übermittelter lokaler Prüfstand

Windows, Python 3.14, Tk 9.0 laut Entwicklungsumgebungsprüfung. Nachweis durch die am 14.12.2026 vom Nutzer übermittelten Terminalprotokolle (nicht durch erneute Ausführung auf dem Agentensystem).

| Befehl | Ergebnis |
|---|---|
| `python -B scripts/verify_starter.py` | PASS, Struktur/Status |
| `python -B scripts/verify_glide_integration.py` | PASS, 113 Host-Module |
| `python -B scripts/verify_document_links.py` | PASS, relative Dateilinks |
| `python -B scripts/check_policy.py` | PASS |
| `python -B scripts/build_brand_assets.py --check` | PASS, 42 Markenableitungen |
| `python -B -m ruff check .` | PASS |
| `python -B scripts/ci_tests.py gui --group shell` | 124/124, 178.031 s, Exitcode 0 |
| `git diff --check` | PASS |

GUI-Teilgruppen: 36 Shell-Integration, 9 Navigation, 48 Einstellungen, 13 Designkonformität, 12 Scroll/Controls, 6 Tk-Kompatibilität. Quelländerungen vor Dokumentation: vier Dateien, +75/-9. Die Screenshots belegen das Aussehen im hellen und dunklen Design bei einer Fenstergröße; sie ersetzen keine vollständige Owner-Abnahme.

## Prüfgrenzen und nächste Schritte

Shell 0.18.0 / Bento 0.9.1 bleiben gepinnt. Keine Aussage über die vollständige Produktmatrix, macOS, Installer, Offline-Bundle, GitHub-CI oder unabhängige OneDrive-Cloud-Verifikation. Keine Merge-, Release- oder Vertriebsfreigabe. Der lokale Nachtrag wird getrennt von FW09 und dem späteren Chess-Host-Adapter gesichert. Nach Review und gesondertem Push-Auftrag auf PR #104 übertragen; danach CI und freigegebene Framework-Migration mit eigener Regression. AI-unterstützte Änderung; menschliche Prüfung erforderlich.

## CI-Nachlauf (14.12.2026)

GitHub Checks auf `3572a3c1` meldeten in Workflow-/Coverage-Jobs den alten Sollwert 160/240 statt 208/312 sowie in zwei Windows-Core-Jobs SHA-256-Abweichungen bei `design/source/rubik-OFL.txt` und `design/source/dashboard-mascot.svg`. Vier Test-Sollwerte einschliesslich des mittleren Breakpoints korrigiert; Geometrie-, Anker- und Ueberlappungsasserts bleiben erhalten. Uebermittelter Windows-Nachlauf: Workflows 118/118, Shell 124/124, Integration 122 bestanden/1 Aqua-spezifischer Skip, Headless 726/726; gezielter Geometrietest separat gruen. Insgesamt 1090 bestanden, 1 Skip.

Byte-Gegenprobe: 2/2 alte Checkout-Filter mit `core.autocrlf=true` lieferten abweichende SHA-256. Zwei gezielte `-text`-Regeln hinzugefuegt. Danach beide Quellen bei `core.autocrlf=true/false` mit registriertem Hash identisch; Originaldateien und Register unveraendert. Foundation, Markenableitungen, Framework, Policy und Ruff erneut bestanden. Neue Remote-CI und Owner-Freigabe offen. Kein Framework-Pin-Wechsel, Merge oder Release.
