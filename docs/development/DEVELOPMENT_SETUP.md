# Entwicklungsumgebung einrichten (macOS und Windows)

**Stand 05.12.2026 · `main` nach PR #54 · gilt für jedes Werkzeug und jeden
Menschen.** Diese Datei ist die kanonische Anleitung für eine reproduzierbare,
agentenunabhängige Entwicklungsumgebung. Andere Dokumente verlinken hierher,
statt Befehle zu kopieren. Plattformpriorität: macOS Apple Silicon, dann
Windows x64. Linux dient nur als CI- und Container-Umgebung.

## 1. Grundregeln für die Ablage

1. **Ein eigener Git-Klon pro Rechner.** Der Abgleich zwischen Rechnern läuft
   ausschließlich über GitHub (`git fetch`, `git push`, Pull Requests). Ein
   `.git`-Verzeichnis darf nie über OneDrive, iCloud Drive, Dropbox oder
   Google Drive zwischen Rechnern geteilt werden. Sync-Clients erzeugen dort
   Konfliktkopien, ändern Dateirechte und Zeilenenden und können Objekte
   halb synchronisieren. Genau das ist im OneDrive-Arbeitsbaum geschehen:
   74 Commits Rückstand, CRLF-Drift und überschriebene Framework-Dateien.
2. **Arbeitsbaum außerhalb von Sync-Ordnern.** Empfohlen sind
   `~/Developer/chess-and-chains` auf macOS und `C:\dev\chess-and-chains` auf
   Windows. Unter Windows kann OneDrive die Ordner *Dokumente* und *Desktop*
   umleiten; deshalb einen kurzen Pfad direkt unter `C:\` wählen. Der
   Inhaber hat die Ablage am 07.12.2026 entschieden
   ([ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md), Q-025). Die
   tatsächlichen Pfade vor Änderungen am jeweiligen Rechner prüfen.
3. **OneDrive bleibt Datenablage, nicht Arbeitsbaum.** Der vom Inhaber
   bestimmte OneDrive-Projektordner bleibt die vollständige physische Kopie
   des Projekts (Quellstand, Ressourcen, Master, Verträge, Übergaben,
   Protokolle und Archive; Liste in ADR-009) und wird nicht auf Artwork
   reduziert ([AGENTS.md](../../AGENTS.md),
   Regel 1). Build-Ressourcen werden von dort **kopiert** (Abschnitt 6),
   nicht aus dem Arbeitsbaum heraus referenziert. Die App hat keine
   Laufzeitabhängigkeit von OneDrive.
4. **Bestehende OneDrive-Checkouts nicht löschen.** Vorhandene Branches,
   Worktrees und Konfliktkopien zuerst inventarisieren und nicht gemergte
   Arbeit über einen Branch nach GitHub bringen. Das gemeinsame `.git` wird
   nur nach der nicht destruktiven Reihenfolge aus ADR-009 (Sicherung,
   Wiederherstellungsprobe, Klone je Rechner, Bestandsnachweis) stillgelegt.
   Das ist keine Löschfreigabe für ungesicherte Inhalte.
5. **Nie echte Nutzerdaten.** Für manuelle Läufe ein temporäres Profil über
   `CHESS_AND_CHAINS_DATA_DIR` setzen (Abschnitt 5). Die App lehnt Profile im
   Checkout oder in Programmordnern ab.

## 2. Voraussetzungen

| Werkzeug | macOS | Windows |
| --- | --- | --- |
| Git | Xcode Command Line Tools (`xcode-select --install`) oder Homebrew | [Git for Windows](https://git-scm.com/download/win) |
| Python 3.11–3.14 mit Tk | Installer von [python.org](https://www.python.org/downloads/macos/) (universal2, bringt Tcl/Tk mit). Alternativ Homebrew `python@3.14` **plus** `python-tk@3.14` | Installer von [python.org](https://www.python.org/downloads/windows/) mit der Option *tcl/tk and IDLE* |
| Optional für Builds | `codesign`, `hdiutil` (im System) | [Inno Setup 6](https://jrsoftware.org/isinfo.php) |

Die CI prüft Python 3.11 und 3.14 auf Linux, macOS und Windows. Neuere
Versionen (zum Beispiel 3.15) funktionieren meist, gelten aber als
ungeprüft und sind im Nachweis so zu kennzeichnen. Für spätere
Universal-Builds auf macOS ist das universal2-Python von python.org nötig;
Homebrew-Python baut nur für die eigene Architektur.

Tk 9 rendert die Figuren direkt aus SVG, ältere Tk-Versionen nutzen den
[PNG-Größenbänder](PIECE_RENDERING.md). Beides ist unterstützt; `check` (Abschnitt 4) meldet die Version.
Python 3.11/3.12 mit Tk 9 braucht für Combobox-Auswahlen den Helfer aus
[Tk-9-Kompatibilität](TK9_COMPATIBILITY.md); dort steht auch die lokale Tk-9-Prüfung.

## 3. Klonen

macOS (Terminal):

```bash
mkdir -p ~/Developer && cd ~/Developer
git clone https://github.com/n05a-design/chess-and-chains.git
cd chess-and-chains
```

Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force C:\dev | Out-Null; Set-Location C:\dev
git clone -c core.autocrlf=false https://github.com/n05a-design/chess-and-chains.git
Set-Location chess-and-chains
```

`core.autocrlf=false` verhindert, dass Git for Windows Textdateien beim
Auschecken in CRLF umwandelt. Prüfsummenpflichtige Dateien sind zusätzlich
über [`.gitattributes`](../../.gitattributes) geschützt. Einen bestehenden
Windows-Klon stellt `git config core.autocrlf false` um; danach zeigt
`git status` keine reinen Zeilenendenänderungen mehr, wenn die Dateien frisch
ausgecheckt wurden.

Für parallele Aufgaben auf einem Rechner `git worktree add ../cc-<thema> -b <branch> origin/main`
verwenden, ebenfalls außerhalb von Sync-Ordnern.

## 4. Umgebung anlegen

Ein Befehl legt `.venv` an, installiert das Paket editierbar mit den
Entwicklungswerkzeugen (`.[dev]`: pytest, coverage, ruff) und prüft danach die
Umgebung:

```bash
python3 scripts/dev_environment.py setup      # macOS
py -3.14 scripts\dev_environment.py setup     # Windows (oder python …)
```

`setup` bricht ab, wenn der Klon in einem Sync-Ordner liegt. Die reine
Diagnose ändert nichts und eignet sich auch für Agenten zu Beginn einer
Sitzung:

```bash
python3 scripts/dev_environment.py check
```

Sie prüft Python-Version, Tk, Git-Checkout, Ablageort, `.venv`, pytest und
die Importierbarkeit von `chess_and_chains`. Exitcode 1 bedeutet mindestens
einen Fehler.

Manuell entspricht `setup` diesen Schritten:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"          # Windows: .venv\Scripts\python
```

Die Laufzeit hat **keine** Drittabhängigkeiten. `pip install -e` braucht
einmalig Netzwerk für das Build-Backend (setuptools ≥ 77) und die Entwicklungswerkzeuge. Ohne
Netzwerk läuft alles außer den pytest-Schritten auch mit `PYTHONPATH=src`
ohne Installation. Ein Editable-Install ins System-Python ist zu vermeiden,
weil er still einen anderen Checkout importieren kann.

Danach die venv aktivieren (`source .venv/bin/activate` bzw.
`.venv\Scripts\Activate.ps1`) oder ihren Interpreter direkt aufrufen. Die
folgenden Befehle setzen eine aktive venv voraus.

## 5. Starten und testen

```bash
python -m chess_and_chains --version
python -m chess_and_chains --headless-check
python -m chess_and_chains                     # Tk-Oberfläche
```

Manuelle Läufe immer mit isoliertem Profil:

```bash
CHESS_AND_CHAINS_DATA_DIR="$(mktemp -d)" python -m chess_and_chains        # macOS
```

```powershell
$env:CHESS_AND_CHAINS_DATA_DIR = (New-Item -ItemType Directory "$env:TEMP\cc-$(Get-Random)").FullName
python -m chess_and_chains
```

Die Prüfungen entsprechen den CI-Jobs in
[`.github/workflows/checks.yml`](../../.github/workflows/checks.yml). Mit
aktiver venv ist `PYTHONPATH` nicht nötig; die CI setzt `PYTHONPATH=src`.

| Prüfung | Befehl | Dauer (Richtwert) |
| --- | --- | --- |
| Struktur und Status | `python scripts/verify_starter.py` | Sekunden |
| Glide-Pins | `python -B scripts/verify_glide_integration.py` | Sekunden |
| Dokumentlinks | `python scripts/verify_document_links.py` | Sekunden |
| Testinventar | `python scripts/ci_tests.py inventory` | Sekunden |
| Headless-Suiten | `python scripts/ci_tests.py headless` | Minuten |
| pytest-Suite | `python scripts/ci_tests.py pytest` | Sekunden |
| Tk-Suiten | `python scripts/ci_tests.py gui --group shell`, `--group workflows` und `--group integration` ([Architektur](CI_GUI_TEST_ARCHITECTURE.md)) | Minuten, braucht Display |
| Framework-Selbsttests | `python -B -m glide_shell.selftest`, `python -B -m glide_bento.selftest` (je 16/16) | Sekunden |
| Lint-Gate (F + E9) | `python -m ruff check .` (Konfiguration in `pyproject.toml`, Glide-Kopien ausgenommen) | Sekunden |
| Policy und Offline-Audit | `python scripts/check_policy.py`, `python scripts/verify_python_offline.py` | Sekunden |
| Markenableitungen | `python -B scripts/build_brand_assets.py --check` | Sekunden |

`CHESS_AND_CHAINS_REQUIRE_DISPLAY=1` lässt Tk-Tests fehlschlagen statt sie
zu überspringen, wenn kein Display verfügbar ist. Unter Linux ohne Display
die Tk-Suiten mit `xvfb-run -a` starten. Ergebnisse gehören mit Befehl,
Plattform, Python-/Tk-Version, Commit und Exitcode in einen datierten
Bericht unter [`docs/reports/`](../reports/README.md).

## 6. Offline-Ressourcen (Build-Eingaben)

Stockfish 19, das NNUE und das 20k-Rätselpaket liegen **nicht** in Git. Die
sechs gepinnten Dateien stehen im
[Ressourcenmanifest](../../packaging/offline-resources.json) (Revision
`2026-12-02`). Die geprüfte Kopie liegt im OneDrive-Projektordner unter
`chess-and-chains/build/offline-resources/2026-12-02/`.

1. In OneDrive die Dateien lokal verfügbar machen („Immer auf diesem Gerät
   behalten“), damit keine Platzhalter kopiert werden.
2. Den ganzen Ordner einschließlich `SHA256SUMS.txt` in eine Ablage außerhalb
   von Sync-Ordnern kopieren, zum Beispiel
   `~/Developer/cc-resources/2026-12-02` bzw. `C:\dev\cc-resources\2026-12-02`.
   Mehrere Klone und Worktrees teilen sich diese Kopie.
3. Prüfen, ohne Netzwerk:

   ```bash
   export CHESS_AND_CHAINS_BUILD_RESOURCES_DIR=~/Developer/cc-resources/2026-12-02
   python scripts/verify_offline_resources.py
   ```

   ```powershell
   $env:CHESS_AND_CHAINS_BUILD_RESOURCES_DIR = "C:\dev\cc-resources\2026-12-02"
   python scripts\verify_offline_resources.py
   ```

Alternativ den Ordner nach `build/offline-resources/2026-12-02/` im Klon
kopieren; `build/` ist von Git ausgeschlossen, dann ist keine Variable nötig.
Der Prüfer lädt nie etwas herunter. Vertrag und Prüfumfang:
[Packaging](../../packaging/README.md#gepinnte-offline-build-eingaben).
Die Ressourcen sind lokale Build-Eingaben; Weitergabe und Upload bleiben
hinter dem Lizenz-Gate Q-001.

## 7. Native Builds

Builds laufen in einer **eigenen** venv mit gepinnten Werkzeugen, getrennt
von `.venv`:

```bash
python3 -m venv ../cc-build-venv
../cc-build-venv/bin/python -m pip install -r packaging/native-build-requirements.txt
../cc-build-venv/bin/python packaging/build_native.py ../cc-native
```

Unter Windows `..\cc-build-venv\Scripts\python` verwenden; ist Inno Setup
installiert, entsteht zusätzlich der Installer, sonst ein ZIP. Das Skript
startet die eingefrorene App mit frischem Profil und schreibt eine
quellgebundene Quittung `*.receipt.json`.

Ein **Produktkandidat mit Offline-Bundle** (`--offline-bundle … --require-offline`)
braucht `scripts/stage_offline_bundle.py` und den Startmodus
`--offline-check` aus Paket 3.4 ([PR #49](https://github.com/n05a-design/chess-and-chains/pull/49)).
Beide sind am 05.12.2026 noch nicht in `main`. Bis dahin entstehen nur
Entwicklungsbuilds ohne Engine und Rätselkatalog. Signierung, Notarisierung,
Universal-Build und Veröffentlichung sind getrennte Owner-Gates. Details:
[Packaging](../../packaging/README.md#native-builds-paket-41).

Der schnelle macOS-Entwicklungsweg mit dem lokalen python.org-Framework
bleibt `python3 packaging/macos/build_app.py`
([Anleitung](../../packaging/macos/README.md)).

## 8. Täglicher Ablauf

```bash
git fetch origin
git switch -c <thema> origin/main        # neuer Branch je Arbeitspaket
python3 scripts/dev_environment.py check
# … ändern, testen …
git status                               # keine Moduswechsel oder CRLF-Reste
git push -u origin <thema>               # PR gegen main, Merge nur durch den Inhaber
```

Abhängigkeiten ändern sich selten. Nach einem Wechsel von `pyproject.toml`
`setup` erneut ausführen. Die Arbeitsregeln für Branches, Nachweise und
Owner-Gates stehen in [START_HERE.md](../../START_HERE.md#arbeitsablauf) und
[AGENTS.md](../../AGENTS.md).

## 9. Fehlerbilder

| Symptom | Ursache und Abhilfe |
| --- | --- |
| `No module named 'tkinter'` | Python ohne Tk. python.org-Installer verwenden oder `brew install python-tk@3.x` passend zur Python-Version. |
| Tests importieren alten Code | Editable-Install eines anderen Checkouts im System-Python. `python -m pip uninstall chess-and-chains` im System-Python, dann nur die venv nutzen. |
| `git status` zeigt hunderte geänderte Dateien ohne Inhaltsänderung | Zeilenenden oder Dateirechte durch Sync oder `autocrlf`. Klon außerhalb von OneDrive neu anlegen, unter Windows `core.autocrlf=false`. |
| Dateien mit Gerätenamen im Namen | OneDrive-Konfliktkopien. Nicht committen; inventarisieren und nach ADR-009 behandeln. |
| `verify_offline_resources.py` meldet Größenabweichung | Datei war nur ein OneDrive-Platzhalter. Lokal verfügbar machen und erneut kopieren. |
| `setup` bricht mit Sync-Ordner ab | Gewollt. Neu klonen nach Abschnitt 3. `--allow-cloud-path` nur für eine bewusste Ausnahme. |
