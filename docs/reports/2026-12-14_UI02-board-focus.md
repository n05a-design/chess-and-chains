# UI02 – Spielorientierte Brettansicht (14.12.2026)

AI-unterstützter lokaler Kandidat auf `31f2bb246f14167de2e61f2e3bee40356e210a33`. Native Windows-Teilqualifikation; keine Integration/Freigabe.

Brettdesign, Perspektive und Figurensatz bleiben im bestehenden Settings-Bereich Schachbrett. Die redundante Designleiste entfällt; Ansicht > Brettdesign öffnet den Bereich direkt. Textbrett, Drehen, Materialleisten und Spielsteuerung bleiben erhalten. Keine Änderung der Renderer, Assets, Settingsfelder, Engine oder Framework-Pins.

Python 3.14.7, Windows-11-10.0.26300-SP0, Tk 9.0.4 (win32).

| Fenster (angefordert) | Brett vorher | Brett nachher | Gewinn |
|---|---:|---:|---:|
| 860x700 | 304 px | 368 px | +64 px |
| 1280x800 | 432 px | 464 px | +32 px |
| 1400x850 | 496 px | 528 px | +32 px |

32 Figuren in allen Messungen; Fenstermaße vor/nach identisch. Bei breitenlimitiertem Brett kann der Flächengewinn ausbleiben.

## Tatsächlich ausgeführte Prüfungen

| Prüfung | Exitcode | Dauer |
|---|---:|---:|
| environment | 0 | 0.280 s |
| before-geometry | 0 | 2.797 s |
| after-geometry | 0 | 1.893 s |
| board-ui | 0 | 7.166 s |
| settings-ui | 0 | 112.370 s |
| board-integration | 0 | 3.127 s |
| inventory | 0 | 1.465 s |
| ruff | 0 | 0.127 s |
| framework | 0 | 1.595 s |
| policy | 0 | 0.135 s |
| brand-assets | 0 | 5.211 s |

Detaillierte Befehle und Logs lokal im getrennten Prüfverzeichnis (RESULTS.json, before.json, after.json, source.patch). Sichtabnahme, vollständige Produktmatrix und GitHub-/OneDrive-Sicherung offen. UCI-Testnachtrag und FW09-Migration sind separate Kandidaten. Rollback: Kandidat nicht übernehmen; ursprünglicher Worktree und Quellcommit bleiben erhalten.
