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
