# B – Kollisionssichere Quarantäne beschädigter Einstellungen

Stand 06.12.2026 · Basis `main` `4711789` · Version bleibt 0.4.1 · Status: IMPLEMENTED, TESTED (Linux), Draft-PR

Folgepaket des Randbefunds im Coverage-Bericht [2026-12-06_QA-testabdeckung-coverage](2026-12-06_QA-testabdeckung-coverage.md) (PR #60).

## Befund (reproduziert)

`load_settings` benannte eine defekte Datei nach `settings.json.invalid-<UTC-Zeitstempel>` um.
Bei gleichem Zeitstempel (grobe Windows-Uhr, gleiche Mikrosekunde, Restdatei) gilt:

- **POSIX:** `rename` überschreibt die frühere Quarantänekopie still. Nachgewiesen: Mit eingefrorener
  Uhr bleibt von drei Quarantänen nur die letzte übrig (`test_identical_timestamps_…` auf `main`: FAIL).
- **Windows:** `rename` scheitert, die Datei bleibt liegen (Rückfall wie vorgesehen, aber die Datei wird
  beim nächsten Start erneut gemeldet).

Das widersprach dem Docstring „quarantined, never deleted“.

## Umsetzung

`storage/settings.py`, neue Funktion `_quarantine(path)`:

1. Name bleibt `settings.json.invalid-<Stempel>`; ist er belegt, folgen `-1`, `-2` … (höchstens
   `MAX_QUARANTINE_ATTEMPTS` = 100). Bestehende Muster `settings.json.invalid-*` treffen weiter.
2. Jeder Kandidat wird zuerst mit `os.open(O_CREAT | O_EXCL)` reserviert. Das ist auf POSIX und Windows
   atomar; zwei Prozesse können denselben Namen nicht beide bekommen. Vorhandene Dateien oder Ordner
   werden übersprungen, nie geöffnet oder verändert.
   Windows meldet `O_EXCL` auf einen vorhandenen Ordner als `PermissionError` statt `FileExistsError`
   (gefunden in der Windows-CI); ein belegter Name wird deshalb auch dann übersprungen.
3. `os.replace(path, Kandidat)` ersetzt nur die eigene leere Reservierung. Das verhält sich auf POSIX und
   Windows gleich (Windows `MoveFileEx` mit Ersetzen).
4. Scheitert Reservierung oder Verschieben, bleibt das Original an seinem Platz, die Reservierung wird
   zurückgenommen und die Warnung nennt `settings.json` als Ablageort (bisheriger Vertrag). Scheitert auch
   das Zurücknehmen, bleibt höchstens eine leere Reservierung; es gibt keine Ausnahme.

Unverändert: Rückgabe `(Settings, Warnung)`, Warnungstext, Datenformat, `save_settings`/`update_settings`.

## Tests

Neu in `tests/test_settings_contract.py`, Klasse `SettingsQuarantineCollisionTests` (9 Tests, Uhr eingefroren):

| Fall | Test |
|---|---|
| Identische Zeitstempel | drei Quarantänen → `…`, `…-1`, `…-2`, jeder Inhalt byte-genau erhalten |
| Bereits vorhandene Sicherung | vorhandene Datei und vorhandener Ordner gleichen Namens bleiben unberührt |
| Fehlgeschlagene Umbenennung | `os.replace` wirft → Original und frühere Sicherung unverändert, keine Reste |
| Fehlgeschlagenes Aufräumen | zusätzlich `unlink` wirft → Standardwerte, Original unberührt, nur leere Reservierung |
| Windows-Ordnerantwort | `PermissionError` auf belegten Namen → nächster Suffix |
| Fehlgeschlagene Reservierung | `os.open` wirft → Original bleibt liegen |
| Erschöpfte Suffixe | Obergrenze erreicht → Original bleibt, alle Sicherungen erhalten |
| Wiederholte Recovery | Quarantäne, sauberer Neustart, Speichern, erneute Quarantäne → Verlauf vollständig |
| Plattformverhalten | fünf Quarantänen ohne Dateisystem-Mocks; läuft in der CI auf Linux, macOS und Windows |

Bestehender Test `test_quarantine_rename_failure_keeps_original_in_place`: Der Mock zielt jetzt auf das
neue Verschiebe-Primitiv `os.replace` statt `Path.rename`; die Assertions bleiben und sind um „keine
Restdateien“ ergänzt. Ohne die Änderung schlagen 7 der neuen Tests fehl und 2 enden mit Fehlern.

## Ausgeführte Prüfungen (Linux-Container, künstliche Daten)

| Befehl | Umgebung | Ergebnis |
|---|---|---|
| `unittest tests.test_settings_contract` auf `main`-Code | Python 3.11.15 | 7 F + 2 E (Tests greifen) |
| `unittest tests.test_settings_contract` | Python 3.11.15 | 34 OK |
| `unittest tests.test_settings_contract tests.test_storage` | Python 3.12.3 | OK |
| `scripts/ci_tests.py headless` | Python 3.11.15 | 627 OK, Exit 0 |

Nicht geprüft: macOS/Windows lokal (Headless-Suite läuft dort in der CI), Netzlaufwerke (NFSv2 garantiert
`O_EXCL` nicht; Datenordner liegt laut Setup lokal).

## Randbefund (nicht geändert)

`Database._open` (`storage/database.py`) quarantäniert eine beschädigte Datenbank mit demselben Muster
(`.corrupt-<Stempel>` plus `-journal`/`-wal`/`-shm` per `rename`). Gleiche Kollisionsgefahr, aber mit
Begleitdateien und Rückgabewert `recovered_from`; als eigenes kleines Paket vorgeschlagen.

## Rückbau

PR zurücknehmen; das Datenformat ist unverändert, vorhandene Quarantänedateien bleiben gültig.

KI-gestützt erstellt (Claude Code); fachliche Abnahme bleibt beim Inhaber.
