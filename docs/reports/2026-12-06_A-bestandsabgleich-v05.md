# V0.5.0-A – Bestandsabgleich, Installer-Pflicht und Bundle-Recovery

**Stand:** 06.12.2026 · **Basis:** `main` `471178947464edf98c9c2839f2d34ff9fb94fdd1` · **Version:** 0.4.1 (unverändert) ·
**Umgebung:** macOS 27.2 arm64, Python 3.14.5, Tk 9.0.3, separater Klon außerhalb von OneDrive ·
KI-unterstützte Arbeit (Claude), menschliche Prüfung offen.

Abschnitt A des V0.5.0-Masterprogramms: nicht destruktiver Bestandsabgleich und
Übernahme der vier Codex-Altarbeiten. Das vollständige Inventar mit lokalen
Pfaden steht in der privaten OneDrive-Übergabe
(`.integration-handover/V0.5.0-A-Bestandsabgleich-2026-12-06/`), nicht im
öffentlichen Repository.

## 1. Bestand (Kurzfassung)

| Bereich | Befund | Status |
| --- | --- | --- |
| `origin/main` | `4711789`, 0 offene PRs, auf GitHub nur `main` | geprüft |
| Abnahme-Checkout `~/Developer/chess-and-chains-abnahme` | vorhanden, sauber, von `9473473` (#50) per Fast-Forward auf `4711789` gebracht | geprüft |
| OneDrive-Arbeitsbaum | 1 lokaler Commit (durch #52 überholt), 127 Commits hinter `main`, 259 geänderte Dateien: 258 reine Zeilenenden/Modus, 1 inhaltlich (`src/glide_shell/app_host.py` = ältere Shell-Fassung, keine Arbeit), 2 unversionierte P11-Berichte (gesichert) | nur erfasst |
| Geteiltes `.git` in OneDrive | 11 Worktrees, davon 8 auf dem Windows-PC (`C:/Users/…`) bzw. temporär und `prunable`; OneDrive-Konfliktkopien `index-<PC>`, `config-<Mac>` | nur erfasst, Q-025 |
| Lokale Branches | 26; mit eigenen, nicht in `main` enthaltenen Patches nur: `codex/chess-chains-gitignore-sicherheit` (2, Alternative zu #52), `backup/e08c2-pre-rewrite-20261201` (2), `integrate/e11-main-closure` (1, Doku), `alexmendler…-3c3` (1, geschlossener PR #41), lokaler `main` (1, durch #52 überholt) | nur erfasst |
| Stash | 1 (20.11.2026, Bootstrap, 3 leere Dateien) | nur erfasst |
| Offline-Ressourcen `build/offline-resources/2026-12-02` | `verify_offline_resources.py` Exit 0, 7/7 SHA-256, 20 000 Rätsel validiert | TESTED |
| Interner macOS-Build | DMG von `9473473`, bereits in der OneDrive-Übergabe `V0.4.1-Final-55-60` | gesichert |

## 2. Die vier Codex-Altarbeiten

| Arbeit | Ergebnis | Status |
| --- | --- | --- |
| 1. Inno-Setup-Pflicht statt ZIP-Rückfall | Auf `main` fehlte sie; als Datei weder auf dem Mac noch in OneDrive vorhanden (Ursprung vermutlich Windows-Worktree). Neu umgesetzt, siehe 3. | IMPLEMENTED, TESTED (Unit), CI offen |
| 2. Recovery beim Bundle-Austausch | Auf `main` fehlte sie (`stage()` stellte das alte Bundle nach gescheitertem `rename` nicht wieder her); nicht als Datei auffindbar. Neu umgesetzt, siehe 3. | IMPLEMENTED, TESTED (Unit) |
| 3. Windows-Vollbundle mit Stockfish und 20k-Katalog | Kein Artefakt auf dem Mac oder in OneDrive; der CI-Windows-Build ist ein `dev`-Build ohne Offline-Bundle. Eingaben (Stockfish-Windows-ZIP, NNUE, Katalog) liegen geprüft vor. | BLOCKED (Windows-PC nötig), NOT TESTED |
| 4. Kombinierte Vorschau #49/#50 | Gesicherte Vorschau `4a1f86f` (Bundle in der Master-Übergabe): Quellcode in `src/`, `scripts/`, `tests/` ist mit `main` identisch; #49, #50 und #56 sind gemergt. | INTEGRATED |

Die Korrektur zu #49 (`877656d`, Engine-Hash vor jeder Freigabe prüfen) ist in
`main` enthalten und dort weiterentwickelt.

## 3. Umgesetzte Korrekturen

- **Installer-Pflicht:** `packaging/build_native.py` erhält
  `--require-installer` (schließt `--no-installer` aus). Ohne ISCC bricht der
  Windows-Build vor PyInstaller ab; auf anderen Zielen wird die Option
  abgewiesen. Der Windows-Job in `.github/workflows/native-builds.yml` setzt
  sie. Lokale Builds behalten den dokumentierten ZIP-Rückfall.
- **Bundle-Recovery:** `scripts/stage_offline_bundle.py` tauscht über
  `replace_directory()`. Scheitert der letzte `rename`, wird das alte Bundle
  zurückbenannt; scheitert auch das, bleibt es unter `<ziel>.previous`, die
  Meldung nennt den Ort, und kein Folgelauf löscht es. Das Aufräumen der
  Sicherung nach gelungenem Austausch ist fehlertolerant.

## 4. Prüfungen

Befehle, Exitcodes und Logs stehen in der OneDrive-Übergabe. Gegenprobe: Drei
der fünf neuen Recovery-Tests schlagen mit der alten Austauschlogik fehl.

## 5. Offen

- Windows-Vollbundle und echter Inno-Lauf mit `--require-installer` auf dem
  Windows-PC (G).
- Abgleich mit der ursprünglichen Codex-Fassung, falls sie im Windows-Worktree
  noch existiert; bei Abweichungen gilt die geprüfte Fassung.
- Aufräumen der Worktrees, Branches und des OneDrive-Arbeitsbaums: Owner-
  Entscheidung Q-025; nichts wurde gelöscht.
