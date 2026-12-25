# E07B Etappe A · Checkpoint aus Glide 1.4.1 und begrenzte Dialoge

**25.12.2026 · Chess & Chains V.0.4.1 · KI-unterstützt**

OWNER APPROVED: Der Inhaber gab die Übernahme am 25.12.2026 für Chess & Chains frei.
IMPLEMENTED und in dem unten genannten Umfang TESTED. Nicht INTEGRATED, keine Merge- oder
Releasefreigabe. Grundlage ist der Integrationsauftrag E07B in Glide, Etappe A.

## Übernahme

| | Vorher | Jetzt |
| --- | --- | --- |
| Checkpoint | `6fbd4ecdba38d265…` | `c4f322ae26da1d21b410c47d52525995ed097c2180b85c2d8c5e2cf5adadb4dd` |
| Glide-Quelle | `49f05a1a04bdf74aa5949dd62de8e73613409fe2` | `effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643` (v1.4.1) |
| Shell / Bento | 0.18.0 / 0.9.1 | 0.23.2 / 0.11.0 |
| Glide-System | V1.133.2 | V1.141.21 |

Basis ist Chess-Main `f2148acd5dfcad4365274fcbfba95548b5820988`. Die Übernahme lief ausschließlich über
`shell_uebernehmen.py --mit-bento --sicherung`; die Framework-Kopien sind unverändert. Prüfsummen und
Quelllauf führt das [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json).

## Hoständerungen

- `place_dialog` in [`dialogs.py`](../../src/chess_and_chains/ui/dialogs.py) rechnet Titelleiste und
  Taskleiste ein (`SCREEN_RESERVE` der Shell, mit der Anzeigeskalierung vergrößert) und setzt über
  `window_geometry.place_over`. Dialoge in natürlicher Größe erhalten weiterhin nur eine Position und
  können nachwachsen. Liegt das Hauptfenster auf einem anderen Monitor, gelten wie bisher Tks eigene Grenzen.
- Die Komponentengalerie nutzt denselben Weg statt einer festen Größe.
- Das Einstellungsfenster lässt sich nicht mehr schmaler ziehen als seine Aktionszeile. Bento 0.11.0 setzt
  die Aktionen in eine Karte mit eigenem Rand; bei 560 px, Deutsch und großer Schrift verschwand dadurch
  „Schließen“. Der erste CI-Lauf hat das mit den Schriften der Linux-Runner aufgedeckt. Die Mindestbreite
  folgt jetzt dem tatsächlichen Bedarf der Zeile und beträgt weiterhin mindestens 560 px.
  Die erste Fassung las die Fensterbreite bei jeder Größenänderung und setzte darin die Mindestbreite neu;
  auf dem macOS-Runner (Python 3.14) blieb der zugehörige Test in `update_idletasks` hängen. Jetzt
  zählen nur Anforderungsbreiten, gesetzt wird einmal je Neuaufbau. Unter Linux war der Hänger nicht
  nachstellbar; den Nachweis für macOS liefert erst der CI-Lauf.
- Testerwartungen an den neuen Framework-Stand angepasst: Dateizahl des Checkpoints und
  Mausradtests. Die Shell bewegt eine Fläche nur noch bei Überlauf; ob eine Kategorie überläuft, hängt von der
  Schrift ab. Die Tests erzeugen den Überlauf deshalb selbst. Die Assertions sind unverändert.
- Regeln, Engine, Partien, Studien, Rätsel, Einstellungsschlüssel und Datenformate sind unverändert.

Gemessen bei 1280×720 (Unterkante des Dialoginhalts, Hauptfenster 1000×600 an 100/40):

| Dialog | Vorher | Jetzt |
| --- | --- | --- |
| Einstellungen (980×680) | 690 px | 637 px |
| Komponentengalerie (900×650) | 650 px | 637 px |

Ohne Fenstermanager fehlt in dieser Messung die Titelleiste. Unter Windows kommt sie hinzu; die
Aktionszeile der Einstellungen lag dort bisher rechnerisch hinter der Taskleiste.

## Prüfung

Linux/Tk 8.6, Python 3.12, Xvfb, künstliche Daten.

| Prüfung | Ergebnis |
| --- | --- |
| `ci_tests.py headless` | 733 bestanden |
| `ci_tests.py gui`, Gruppen `shell` und `integration` | 247 Tests, bestanden, ein erwarteter Aqua-Skip |
| `ci_tests.py gui --group workflows` | 118 Tests, ein Skip, eine Abweichung, siehe unten |
| Einstellungen und Shell-Integration bei 1280×720 und 1920×1080 | je 84 bestanden |
| Einstellungen und Dialogplatzierung nach der CI-Korrektur, Tk 8.6 mit zwei Schriftbeständen und Tk 9.0 | je 56 bestanden |
| Selbsttests, auch mit `-O` | Shell 16/16, Bento 16/16 |
| `verify_glide_integration.py` | konform, 113 Hostmodule |
| `verify_starter.py`, `verify_document_links.py`, `check_policy.py`, `ruff`, `mypy` | bestanden |

**Abweichung.** `test_home_board_action_keeps_focus_during_reflow_and_is_in_native_menu` verliert auf einem
virtuellen Bildschirm von 1920×1080 ohne Fenstermanager den Fokus. Das unveränderte Main zeigt dort in sechs
von sechs Läufen dasselbe Ergebnis. Auf dem Standardbildschirm von `xvfb-run`, den auch die CI nutzt, besteht
der Test in sechs von sechs Läufen. Die Übernahme ist damit nicht die Ursache; die Assertion ist unverändert.

In einer Vorabmessung unter Linux startete die Anwendung mit dem neuen Framework rund 100 ms langsamer
(628 bis 646 ms gegenüber 737 bis 742 ms). Für Windows und macOS liegt keine Messung vor.

## Offen

- GitHub-Matrix einschließlich nativer Jobs: siehe Pull Request.
- `verify_integration_gate.py` mit vorbereitetem Datenordner wurde nicht ausgeführt.
- Native Sicht- und Bedienabnahme unter Windows (100 bis 200 %) und macOS, zweiter Monitor, Screenreader.
- Sichtabnahme der Framework-Änderungen: linksbündige Navigation, abgerundete Seitenleiste, Einstellungen
  als Bento-Karten, nach innen gesetzter Fokusrahmen.
- An Glide gemeldet: nutzbare Bildschirmfläche ohne Taskleiste als Shell-Baustein. Er löst danach die
  Berechnung in `place_dialog` ab. Neu gemeldet: Die Aktionszeile der `SettingsView` soll bei wenig Platz umbrechen.

## Rückweg

Pull Request revertieren. Alternativ setzt `shell_uebernehmen.py --mit-bento --zurueck <sicherung> src` beide
Pakete zurück; in der Vorabprobe waren sie danach bytegleich zur Basis. Nutzerdaten sind nicht betroffen,
weil sich kein Format ändert.
