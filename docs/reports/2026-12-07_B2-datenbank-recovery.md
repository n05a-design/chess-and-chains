# B2 – Kollisionssichere Quarantäne beschädigter Datenbanken

Stand 07.12.2026 · Basis `main` `8879747` (nach #61, #62, #64) · Version bleibt 0.4.1 · Status: IMPLEMENTED, TESTED (Linux), Draft-PR

Folgepaket des Randbefunds aus [B – Settings-Quarantäne](2026-12-06_B-settings-quarantaene.md) (PR #64).

## Befund (reproduziert, Linux, künstliche Daten)

`Database._open` benannte eine beschädigte Datenbank per `Path.rename` nach `<name>.corrupt-<UTC-Stempel>` um und
verschob `-journal`/`-wal`/`-shm` danach einzeln.

| # | Fehler | Folge |
|---|---|---|
| F1 | Gleicher Stempel (grobe Windows-Uhr, schnelle Wiederholung, zweiter Prozess): `rename` ersetzt auf POSIX das Ziel still | Frühere Quarantäne **samt WAL** überschrieben. Nachweis: zwei Recoveries mit eingefrorener Uhr, nur die zweite bleibt. Auf Windows scheitert `rename` stattdessen, die App startet nicht. |
| F2 | `quick_check` öffnet die beschädigte Datei mit ihren Begleitdateien | SQLite löscht eine nicht verwendbare WAL/SHM beim Schließen; sie fehlt danach in der Quarantäne. |
| F3 | Unterbrechung nach dem Verschieben der Hauptdatei | Die zurückgebliebene WAL wird beim Anlegen der neuen Datenbank von SQLite **gelöscht**. Nachweis: WAL mit einer nur dort gespeicherten Zeile ist nach dem nächsten Start verschwunden. |
| F4 | Zwischen fehlgeschlagener Prüfung und `rename` ersetzt ein anderer Prozess die Datei | Eine fremde, gesunde Datenbank würde in Quarantäne verschoben. |
| F5 | Migrations- und Restore-Sicherungen `*.pre-v<N>-<Stempel>.bak` / `*.pre-restore-<Stempel>.bak` per `replace` | Gleicher Stempel überschreibt eine frühere Sicherung. |

## Umsetzung

- **Neues Modul `storage/unique_names.py`:** `reserve_group(stem, suffixes)` reserviert alle Namen einer Gruppe mit
  `O_CREAT | O_EXCL` unter einem gemeinsamen Suffix (`""`, `-1`, `-2` …, höchstens 100). Belegte Dateien und Ordner
  werden übersprungen, nie geöffnet; Windows-`EACCES` auf Ordner gilt als belegt. Die Settings-Quarantäne aus #64
  nutzt jetzt denselben Helfer (Verhalten und Tests unverändert).
- **Gruppe statt Einzeldateien:** `<name>.corrupt-<Stempel>[-n]` plus `…-journal`, `…-wal`, `…-shm`. Die Namen
  bleiben paarig, sodass SQLite-Werkzeuge die Quarantäne mit ihrer WAL öffnen können.
- **Zustand wie vorgefunden:** Vorhandene Begleitdateien werden vor der Prüfung in versteckte Kopien
  (`.<name>-wal.precheck-<uuid>`) gesichert und bei Beschädigung in die Gruppe übernommen. Was SQLite nach der
  Prüfung übrig ließ, bleibt als `…-wal.after-check`. Bei gesunder Datenbank werden die Kopien sofort entfernt. Im
  Normalbetrieb (Rollback-Journal, keine Begleitdatei) entstehen keine Kopien.
- **Reihenfolge und Unterbrechung:** Erst alle Namen reservieren, dann Hauptdatei, dann Begleitdateien auf die eigenen
  leeren Reservierungen verschieben (`os.replace`). Scheitert das Verschieben der Hauptdatei, bleibt alles am Platz
  und die Reservierungen werden entfernt. Verwaiste Begleitdateien (Hauptdatei fehlt oder ist leer) werden **vor**
  dem ersten SQLite-Zugriff gesichert: zurück in die neueste Gruppe mit passenden leeren Reservierungen, sonst als
  `<name>.orphan-<Stempel>[-n]-wal` usw. `recovered_from` nennt die Gruppe; die App meldet sie wie bisher.
- **Gleichzeitige Recovery:** Geräte- und Dateikennung (`st_dev`, `st_ino`) werden vor der Prüfung erfasst und vor
  dem Verschieben verglichen. Wurde die Datei ersetzt, wird nichts verschoben und einmal neu geöffnet.
- **Fehlgeschlagene Wiederherstellung:** Scheitert das Anlegen der neuen Datenbank, bleibt die Quarantäne vollständig;
  der nächste Start legt neu an, ohne die Gruppe anzufassen.
- **Sicherungen:** `_stamped_copy` reserviert `<name>.<label>-<Stempel>[-n].bak` und schreibt atomar darauf.
  `Database.backup(Ziel)` mit vom Nutzer gewähltem Ziel bleibt unverändert.

Unverändert: Schema (v15), Datenformat, Rückgabewerte, Warnungstexte, bestehende Muster `*.corrupt-*`,
`*.pre-restore-*.bak`.

## Tests

Neu `tests/test_database_recovery.py` (15 Tests, Uhr eingefroren, CI-Läufer `headless`):

| Bereich | Fälle |
|---|---|
| Kollision | drei Recoveries mit gleichem Stempel inkl. WAL/Journal; vorhandene Datei, Begleitdatei und Ordner gleichen Namens; Windows-`EACCES`; SHM/after-check; Restore-Sicherungen |
| WAL-Daten | WAL der beschädigten Datei bleibt erhalten; verwaiste WAL kehrt in ihre Gruppe zurück und ist mit der Hauptdatei lesbar; verwaiste WAL ohne Gruppe wird gesichert; gesunde Datei mit Journal hinterlässt keine Kopien |
| Fehler | Verschieben der Hauptdatei scheitert; Unterbrechung beim Begleitdatei-Verschieben wird beim nächsten Start vervollständigt; neue Datenbank scheitert; keine freien Namen |
| Gleichzeitigkeit | Datei während der Prüfung von anderem Prozess ersetzt; zwei Reservierungen mit gleichem Stempel disjunkt |

Auf dem `main`-Code scheitern 12 der 15 Tests (die drei übrigen prüfen Eigenschaften, die `main` schon erfüllt).

## Ausgeführte Prüfungen (Linux-Container, künstliche Daten)

| Befehl | Umgebung | Ergebnis |
|---|---|---|
| `pytest tests/test_database_recovery.py` auf `main`-Code | Python 3.13 | 12 F, 3 OK (Tests greifen) |
| `pytest tests/test_database_recovery.py tests/test_storage.py tests/test_settings_contract.py` | Python 3.13 | 108 OK |
| `scripts/ci_tests.py inventory` | Python 3.12.3, Tk 8.6 | OK (873 Tests) |
| `coverage run scripts/ci_tests.py headless` | Python 3.12.3, Tk 8.6 | 651 OK |
| `xvfb-run coverage run scripts/ci_tests.py gui` | Python 3.12.3, Tk 8.6 | 211 OK, 1 Skip |
| `coverage report --format=total` | kombiniert | 79,6 % (Untergrenze 78 %) |
| `ruff check .` | ruff 0.17.6 | OK |

Nicht geprüft: macOS/Windows lokal (laufen in der CI-Matrix), Netzlaufwerke (NFSv2 garantiert `O_EXCL` nicht; der
Datenordner liegt laut Setup lokal). Restrisiko F4: Ein Ersatz der Datei zwischen Kennungsvergleich und `os.replace`
(Mikrosekunden) ist nicht ausgeschlossen; das Profil-Lock der App verhindert parallele Instanzen ohnehin.

## Rückbau

PR zurücknehmen; Datenformat unverändert, vorhandene Quarantäne- und Sicherungsdateien bleiben gültig.

KI-gestützt erstellt (Claude Code); fachliche Abnahme bleibt beim Inhaber.
