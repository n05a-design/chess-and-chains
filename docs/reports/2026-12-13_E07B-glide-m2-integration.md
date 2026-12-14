# E07B · Glide-M2-Übernahme und Settings-Host

**13.12.2026 · Chess & Chains V.0.4.1 · KI-unterstützt**

Der Owner gab den Format-2-Checkpoint
`d10a92005e2e2c50c76d5cadb2049a1c9973d601b14d2b36a80fc12e75ccc6ae`
aus Glide `448515ff31ece5361c863aa0130e9a8097bdf7b1` für M2 und den
Chess-E07B-Start ausdrücklich frei. Chess-Basis
`a3d820ed2ca69c2fa653775dbd70c40c241159d6` nach PR #102, [34/34 Main-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/49156837298).
Glide belegt die Basis mit seiner [Vollmatrix](https://github.com/n05a-design/glide-to-do/actions/runs/49145025765).

## Übernahme und Rückkehr

Vorhandenes ZIP `b425ace3993ebec312bcf1a6216318e8b40f28ee99d7b83acbd1d9434b646c4a` und alle 73 Nutzdateien geprüft.
Archiv-Shell-Manifest `5b90a5219d3329019ae1bd3891083b86fcdf7aecc58c041df8e8bae602555b6d`,
Archiv-Bento-Manifest `1c04e263c35faddca59436187334e2f510f274b1f3b5ed2516fd8b839af76bac`.
Das mitgelieferte `shell_uebernehmen.py --mit-bento --sicherung` installierte
Shell 0.18.0 und Bento 0.9.0 (Glide-System V1.133.1). Checkout und Archiv
sind eigenständige Nachweise. Das erzeugte Shell-Manifest enthält den
Host-Snapshot. Die [aktive Provenienz](../../GLIDE_INTEGRATION_MANIFEST.json)
führt beide Archiv- und beide installierten Manifestbezüge. Der aktiv
referenzierte alte Pin war `240d2b605216bc2def0dbe99bda8c7cc10f07cea28ac9f41aaddfb1a8726f3b9`.

Rückkehr im separaten Export von Chess-Main mit derselben externen
Framework-Sicherung und dem Checkpoint-Werkzeug
`--zurueck <Sicherungsordner> --mit-bento src`. Der Export kombiniert alten
Host und altes Integrationsmanifest. Der Verifizierer des alten Hosts
akzeptierte die restaurierten Dateien und Teilmanifeste. Der aktive
E07B-Worktree blieb während der Rückkehr auf M2.

## Settings und Design

- S01. Bento registriert die beiden legitimen Canvas-Bereiche Navigation
  und Inhalt am gemeinsamen Fenster-Router. Alte Host-Hooks für globale
  Radbindungen sind entfernt. Neue Tests lösen tatsächliche Tk-Ereignisse
  in beiden Bereichen aus und prüfen genau eine Aktion, intakte fremde
  Bindungen sowie die Registrierung nach Neubau und Freigabe.
- S03. Bento ordnet den Titel oberhalb seiner Suchzeile an. Chess verwendet
  diese Anordnung und Bentos Layout-Tokens ohne die frühere
  Suchfeld-Verkleinerung. Der Test misst Bildschirmkoordinaten, Schriftbedarf,
  sichtbare Aktionen und stabile Geometrie beim Rücksprung auf 560 px.
- Die Settings-Transaktion behält Vorschau, Verwerfen, Escape, Speicherfehler
  und Fachzustände. Beim Neubau stellt Chess beide Scrollpositionen sowie
  Such-, Kategorien- oder Feldfokus wieder her. Beim Schließen gilt die
  öffentliche Shell-Fokusrückgabe.
- D115 ist als portabler Vertrag Bestandteil der Übernahme. Globale
  Nav-Ausrichtung, ShellButton-Flächen und Fokusartefakte sowie
  Mehrmonitor-Workarea bleiben Framework-Befunde. Das gemeinsame
  Kataloglogo führt weiterhin den bisherigen Stand. Chess-About verwendet
  Logo 03 und die Kopfleiste Logo 01. D116 ist ein Glide-Folgeauftrag.

## Qualifikation und Liefergrenzen

**Merge-Blocker in Bento 0.9.0.** Die native macOS/Python-3.11-Prüfung
`test_native_loading_feedback_cancel_and_settings_after_navigation`
öffnet nach dem Wechsel aus der Studienwerkstatt die Appearance-Kategorie.
Der [zweite CI-Lauf](https://github.com/n05a-design/chess-and-chains/actions/runs/49173944513/job/151271200556)
lokalisiert den Callbackfehler nachweislich in `glide_bento/settings_view.py:253`.
`SettingsView._wrap` ruft `int(label.cget("wraplength"))` auf. Aqua liefert
einen `_tkinter.Tcl_Obj`. Der versuchsweise Chess-Patch ist zurückgenommen.
Der bestehende Test protokolliert jetzt vollständige Callback-Tracebacks.
Im Glide-Folgeauftrag den Tk-Abstand über Tks Pixelumrechnung lesen und
die Korrektur mit derselben nativen Prüfumgebung und normaler Übernahme belegen.
Bis ein korrigierter Checkpoint ausdrücklich freigegeben ist, bleibt der
autorisierte M2-Stand unverändert im E07B-PR.

Nativen Windows-Quellstart, gezielte Tests, CI und Rückkehrprotokolle führt
der private E07B-Nachtrag. GitHub-Matrix und lokale Bedienproben werden
getrennt geführt. Ein installiertes Paketpaar für E07B steht aus. Der
PQ12-DMG bleibt historischer Kandidat. Persönliche Abnahme, DPI,
Screenreader, systemseitig getrennter Offlinelauf, Lizenz-/Distribution,
Technical Freeze und Meilensteinfreigabe bleiben getrennte Gates.

Die 22-Punkte-Prüfung umfasst den freigegebenen Auftrag, Framework- und
Hostgrenzen, D115, Tests und Regressionen, Provenienz und Versionen,
Dokumentation, Skills und Spiegel, Ressourcenintegrität, Projektplanung,
Changelog, Übergabe, Rückkehr und Git-/Ablagenachweise. Fachcode,
Schemaformate, Produktversion, Benutzerhandbücher sowie Branding- und
Engine-Ressourcen erfordern durch diesen Settings- und Framework-Schnitt
keine Änderung. Historische Berichte behalten ihre Quellbezüge.

**Nächster Schnitt:** Den Bento-Blocker in Glide beheben und einen dafür
qualifizierten und ausdrücklich freigegebenen Pin regulär übernehmen.
Nach grüner Pflichtmatrix und separater Merge-Freigabe E07B-Main mit dem
aktiven Pin nachqualifizieren. UI01 startet danach auf eigenem Branch.
Die Owner-Entscheidung zu Rubik, Markenblau und Platzierung innerhalb der
Hero-Kachel ist für UI01 erteilt. Der Dashboard-Umbau gehört zu diesem
Folgeschnitt.

## E07B-Recovery – 14.12.2026

**KI-unterstützt. OWNER_APPROVED, lokal implementiert und unter Windows getestet.**

Der Owner gab am 14.12.2026 die Integration in Chess E07B, Dokumentation,
Regressionstests, Commit und regulären Push auf den bestehenden Branch frei.
STEPS, Merge, Technical Freeze und Release sind ausgeschlossen.

- Checkpoint: `6fbd4ecdba38d26541b34b4172958b9a340b264e8fa86e86828b46ad73f2a28d`; Quellcommit: `49f05a1a04bdf74aa5949dd62de8e73613409fe2`.
- Shell 0.18.0, Bento 0.9.1, Glide-System V1.133.2, Format 2.
- ZIP SHA-256: `f66f9197153292a2e8ae33384d1ffe41e333791fddd81c2a4dbe50b798349473`.
- CHECKPOINT.json SHA-256: `722715c37ef304da9161678998b146d96cd5aaa752b25b40f40c457732bd2292`.
- Qualifizierte Glide-Main-Läufe: [Vollprüfung 49190764118](https://github.com/n05a-design/glide-to-do/actions/runs/49190764118),
  [macOS 49190764165](https://github.com/n05a-design/glide-to-do/actions/runs/49190764165),
  [Dokumentation 49190764037](https://github.com/n05a-design/glide-to-do/actions/runs/49190764037).
- Zwei Exporte mit identischer Snapshot-ID und 73/73 identischen Nutzdateien;
  15 geänderte, 58 unveränderte Dateien, keine Zu- oder Abgänge.
- Neue native Selbsttests: Shell 16/16, Bento 16/16; isolierte reguläre
  Übernahme und Rückkehr: 71/71 Framework-Dateien byteidentisch.
- Windows-Checkout: nachgewiesene CRLF-Umwandlung des Checkpoint-Manifests;
  ursprüngliche Git-Bytes wiederhergestellt, LF-Schutz in `.gitattributes` ergänzt.
- Freigegebener Checkpoint über das mitgelieferte Werkzeug mit `--mit-bento`
  und `--sicherung` übernommen. Keine manuellen Änderungen der Framework-Dateien.
  Archiv- und Host-Manifeste getrennt im [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json)
  gepinnt; strenge Provenienzprüfung: 113 Host-Module, bestanden.
- Windows, Python 3.14.7 / Tk 9, Arbeitsbaum auf Basis `49e55ecbdfeb93f586b1a9f9612881be4cdd6a9f`:
  `scripts/ci_tests.py gui --group shell`: 123/123 (141,146 s);
  `gui --group workflows`: 113/113 (60,521 s);
  `gui --group integration`: 122 bestanden, ein erwarteter Aqua-Skip (64,609 s).
  `scripts/ci_tests.py headless`: 726/726 (133,688 s);
  `scripts/ci_tests.py pytest`: 11/11 (0,21 s).
  Insgesamt 1095 bestanden, ein erwarteter plattformspezifischer Skip, keine Fehler.
  Beide Framework-Selbsttests erneut 16/16. Headless-Start bestanden;
  kein Offline-Bundle im Quellcheckout vorhanden. Kein Installer-Nachweis.
  Grundlage: lokale Terminalprotokolle des Owners; Prüfungen vor dem Commit.
- OneDrive: `glide-archiv-2026-12-11/e07b-aqua-recovery-2026-12-14/m2-checkpoint-6fbd4ecdba38d265`;
  lokale Archivintegrität 6/6 Dateien bestätigt, unabhängiger Cloudabruf offen.
  Die Qualifikationsdateien im ursprünglichen Archiv dokumentieren den damaligen
  Freigabestatus; die spätere Owner-Freigabe gilt gemäß diesem Nachtrag.

Der macOS-Settings-Fehler wurde upstream korrigiert; Windows bestätigt die
Host-Regressionen einschließlich S01/S03, Studienknoten und Bot-Timing.
Die native Chess-macOS-Matrix bleibt offen. Der frühere Timing-Ausreißer und
separate Studienknotenbefund gelten nicht ohne native Nachweise als erledigt.
Keine spekulative Änderung am Fachcode, keine Lockerung von Testgrenzen.

Offen: GitHub-Pflichtmatrix, gesonderte Merge-Freigabe, Main-Nachqualifikation,
UI01, finale native Pakete, persönliche Abnahme, physisch getrennter Offlinelauf,
DPI/Screenreader, Lizenz- und Distributionsgates. Produktversion, Datenformate,
Fachkern und Markenressourcen bleiben unverändert. Historische Nachweise oben
behalten ihre Gültigkeit für den jeweils bezeichneten Stand.
