# Branch-Konsolidierung und Integrationsmatrix PR #77–83

Stand 11.12.2026 · Basis `origin/main` = `faf99cb` · keine Merges, kein Force-Push, kein History-Rewrite.
Prüfumgebung: Linux-Container (Git/GitHub-API), Mac nur lesend plus Ablage der Bundles.

## 1. Sicherungsbranches

| Prüfpunkt | `backup/e08c2-pre-rewrite-20261201` | `backup/local-main-2026-12-09` |
| --- | --- | --- |
| Remote-SHA (live per `ls-remote`/API, 10.12.) | `3ba1b83c95fb8ce0c670aef8837de01cc3fe3615` | `e4274af7d59eeeb754ba3ed4729036cf6cc6a18e` |
| Lokaler Mac-Ref identisch | ja | ja |
| Exklusive Commits ggü. main | 3 (`6e11cad`, `f57a23e`, `3ba1b83`) | 1 (`e4274af`) |
| `git cherry` | `3ba1b83` patch-äquivalent in main; die zwei anderen Patches sind durch Neustrukturierung ersetzt | `e4274af` nicht patch-äquivalent, inhaltlich ersetzt (s. u.) |
| Offene PRs mit Basis/Head auf dem Branch | keine | keine |
| Exklusive Produktänderung | nein | nein |

**Ersatznachweise**
- `6e11cad` (Bericht E08-C): in main vorhanden; Unterschied nur eine Zeile. Der Backup-Stand enthält einen Benutzer-/Arbeitspfad im Berichtskopf, main hat `$REPO_ROOT`. Der Backup-Stand ist also die schlechtere Fassung.
- `f57a23e` (Hero-Textumbruch `wraplength`): in main als `hero_description.configure(wraplength=…)` in `ui/home.py` (Modul-Umbau), Test in `tests/test_glide_shell_integration.py` vorhanden.
- `3ba1b83` (Bericht E08-C.1): in main byte-identisch.
- `e4274af` (`.gitignore`-Sicherheitsregeln): main enthält bereits die Regelgruppe; die Abweichung (`.env`, `.envrc` explizit) ist durch den vorhandenen Python-Block abgedeckt (Test mit `git check-ignore`: identische Treffermenge in 45 von 45 Testpfaden). PR #80 verfeinert die Regeln weiter und nennt `e4274af` nur als Herkunftsnachweis im Bericht W11, nicht als Basis.
- Lokale Agentenarbeit: Der gemountete OneDrive-Checkout steht auf `chore/port-ahead-commits` (`8f1f317`), Arbeitsbaum sauber, kein Worktree auf einem der beiden Backup-Branches. Windows-Rechner und der historische Checkout auf `e4274af` wurden nicht verändert und nicht eingesehen.

**Bundles (Mac, OneDrive)**
`.integration-handover/V0.5.0-Branch-Consolidation-2026-12-10/Sicherungen/`

| Datei | SHA-256 |
| --- | --- |
| `chess-and-chains_backup-e08c2-pre-rewrite-20261201_3ba1b83.bundle` | `a1f58745c494380d337b452c2986dd0e8464d2a0a3f3ba3b4b183f55812ddc51` |
| `chess-and-chains_backup-local-main-2026-12-09_e4274af.bundle` | `bf64ff187c8e4f0bd6b1f3e915c0de5f0ea7df24f9fc9668a9ed2267c9cbdf25` |

- `git bundle verify`: beide „okay“, vollständige Historie.
- Restore-Test in frischem Testrepo (`git init`, `git fetch <bundle>`): Ref-SHAs identisch zu Remote, `git fsck --full` ohne Befund, Tree-Hashes identisch zum Remote-Stand (e08c2: 894 Dateien / 325 Commits, Tree `fb9e8ac…`; local-main: 890 Dateien / 318 Commits, Tree `fff5aef…`).
- Zusätzlich: Alle vier exklusiven SHAs liegen schon in den bestehenden Sammel-Bundles des Übergabebestands (`…Q025-Git-Ablage…/chess-and-chains-alle-refs.bundle` u. a.), dort aber nur über `refs/codex/*` erreichbar. Die neuen Bundles tragen die Branchnamen.

## 2. Integrationsmatrix

CI-Spalte: letzter Lauf auf dem Head-Commit. „macOS-Abbruch“ = Jobs `cancelled` (kein Testfehler), der „Checks gate“ wird dadurch rot.

| PR | Branch (Basis) | Eigene Commits | Umfang | CI-Stand | Mergebar (GitHub) |
| --- | --- | --- | --- | --- | --- |
| #77 | `fix/chess-d110-glide-checkpoint-adoption` (main) | 3 (D110, Signalbehandlung Aqua-Tk, CI-Skip) | 40 Dateien, +1593/−215 | alles grün | clean |
| #78 | `feat/v05-product-excellence-macos` (main) | 6 (P1.4 A–C: Studienwerkstatt, Startseite, Brettsprache, QA-Berichte) | 17 Dateien, +1301/−156 | grün bis auf macOS-Abbruch (py3.14 core) | blocked (Gate rot) |
| #79 | `codex/chess-logo-v3` (main) | 1 (Logo V.03) | 56 Dateien, +312/−2321 (SVG-Austausch, 1 neue, 0 gelöschte Datei) | alles grün | clean |
| #80 | `chore/port-ahead-commits` (main) | 1 (`.gitignore`, E11-I.2-Bericht, W11-Bericht) | 4 Dateien, +197/−9 | alles grün | clean |
| #81 | `claude/project-thread-sq7qox` (main) | 1 (Dashboard E1–E5) | 12 Dateien, +336/−30 | macOS-Abbruch (py3.11 core/integration) | blocked (Gate rot) |
| #82 | `claude/project-thread-jhgnj3` (main) | 5 (Paket E Messung) | 12 Dateien, +2957/−10 | macOS-Abbruch (py3.14 core) | blocked (Gate rot) |
| #83 | `claude/project-thread-8yt71s` (**#78**) | 4 eigene (+6 aus #78) | 25 Dateien ggü. main, +1997/−238 | macOS-Abbruch (4 Jobs); der frühere Windows-Fehler ist im neuen Head behoben | unstable |

Alle sieben Branches stehen auf aktuellem `main` (0 Commits dahinter).

### Dateiüberschneidungen (relevant)

| Paar | Gemeinsame Dateien | Echter Konflikt |
| --- | --- | --- |
| #77 × #78 | `CHANGELOG.md`, `AGENT_HANDOVER.md`, `ui/app.py` | nein |
| #78 × #83 | 17 (Basis-Abhängigkeit) | nein, #83 enthält #78 |
| #78 × #81 | `ui/home.py`, `ui/app.py`, `i18n/catalog.py`, `tests/test_home_experience.py`, `CHANGELOG.md`, Berichtsindex | **ja: `ui/home.py`**, 2 kleine Hunks (Import-Zeile, Logo-/Button-Schleife) |
| #81 × #83 | wie #78 × #81 | **ja: `ui/home.py`** |
| #77 × #81, #77 × #82, #81 × #82 | `CHANGELOG.md` | ja, nur Changelog |
| #79/#80/#81/#82 untereinander | `docs/reports/README.md` | ja, nur Berichtsindex (Einfügezeilen) |
| #77 × #79, #78 × #79, #79 × #83 | Handover-Dokumente, `glide_views.py`, `test_app_integration.py` | nein |

### Simulierter Merge in Reihenfolge (lokal, nichts gepusht)
`#77 → #79 → #78 → #83 → #81 → #82 → #80`: #77, #79, #78, #83 und #80 laufen konfliktfrei. Konflikte entstehen erst bei #81 (`CHANGELOG.md`, Berichtsindex, `ui/home.py`) und #82 (`CHANGELOG.md`, Berichtsindex).

## 3. PR #80 – `.gitignore`-Sicherheitsregeln

Test: 46 Pfade mit `git check-ignore --no-index` gegen main, PR #80 und `e4274af`. main und `e4274af` ignorieren 45 Pfade identisch, PR #80 31.

**Neu sichtbar mit PR #80** (vorher ignoriert):
- Gewollt (False Positives): `.env.example` (auch in Unterordnern), `design-tokens.txt`, `parser.tmp`, `build.tmp`, `keynote/x.key`.
- **Sicherheitsrelevant** (Zugangsdaten könnten jetzt versehentlich committet werden): `private.key`, `server.key`, `release.key` und `signing/release.key` (die Regel `*.key` gilt nur noch unter `/local-signing/`), `github_token.txt`, `mytoken.txt`, `mycredentials.json`.

Unverändert geschützt: `.env`, `.env.*` (Ausnahme `!.env.example`), `.envrc`, `.netrc`, `*.pem`, `*.p8`, `*.p12`, `*.pfx`, `*.cer`, `*.crt`, Keychain- und Provisioning-Dateien, `credentials.json`, `secret(s).json`, `client_secret_*.json`, `token.txt`, `access/auth/refresh_token.txt`. Nicht ignoriert (auch vorher nicht): `id_ed25519`, `id_rsa` ohne Endung.

Die Verengung ist laut Bericht W11 bewusst (Keynote-`.key`, Design-Tokens, `.env.example`). Das Risiko ist die Lücke bei frei benannten Schlüsseln. Das Repository ist öffentlich.

**Empfehlung vor dem Merge:** Zwei Zeilen ergänzen, ohne die Keynote-Ausnahme zu verlieren, z. B. `private.key`, `*.private.key`, `server.key`, `*-private.key`, sowie `*[-_.]token.txt` und `*[-_.]credentials.json` (deckt `github_token.txt`, `mytoken.txt`, `mycredentials.json` ab, nicht aber `design-tokens.txt`, da dort `tokens` im Plural steht). Alternativ bewusst akzeptieren und `scripts/check_policy.py` um eine Inhaltsprüfung (Private-Key-Header) ergänzen. Das ist eine Owner-Entscheidung; es wurde nichts geändert.

## 4. Noch erforderliche Produktprüfungen

| PR | Offen |
| --- | --- |
| #77 | Aqua-Tk-Start und Signalbehandlung/Profilabbau auf macOS (physisch); Windows-Abbau bestätigen |
| #78 | Native Sichtprüfung macOS (Studienwerkstatt, Startseite, Brettleiste, letzter Zug sichtbar), Tk 8.6 und Tk 9 |
| #79 | Sichtprüfung Logo V.03 in allen Größen (Icon, Favicon, Emblem, Dock/Taskleiste), Light/Dark; Branding-Manifest |
| #80 | Owner-Entscheidung zu `.key`/Token-Regeln (Abschnitt 3); keine Produktprüfung |
| #81 | Dashboard E1–E5 (Zuletzt-Parität, Kopfuntertitel, Leiste 560 px), Sichtprüfung nach Konfliktauflösung `home.py` |
| #82 | Messwerte (Paket E) auf Zielhardware nachmessen; Zugtabelle/Studien-Notation funktional prüfen |
| #83 | Mausrad-Routing (Text, Listen, Dropdown) unter Tk 8.6 und 9 auf macOS und Windows; Einstellungs-Dropdown im Fenster; Glide-Buttons statt ttk |

## 5. Empfohlene Integrationsreihenfolge

1. **#77** (Lifecycle-Fix, grün, bildet Basis für `app.py`-Änderungen).
2. **#79** (Logo, grün, rein Assets, kollidiert nicht fachlich).
3. **#78**, dann sofort **#83**. Die Abhängigkeit bleibt nur erhalten, wenn #78 **nicht per Squash** gemergt wird (oder #83 anschließend auf main umgehängt/neu aufgebaut wird). Empfehlung: Merge-Commit für #78; danach #83 auf `main` umstellen (kein Force-Push nötig, da #78-Commits dann bereits in main liegen).
4. **#81** nach Rebase/Merge von main (Konflikt in `ui/home.py` und Changelog/Index, trivial, vom Thread-Owner aufzulösen).
5. **#82** nach #81 (nur Changelog/Berichtsindex).
6. **#80** nach Owner-Entscheidung zu den `.gitignore`-Regeln; wegen des Berichtsindex als letzter, damit kein weiterer Index-Konflikt entsteht. Vorziehen ist unkritisch.

Vor jedem Merge: macOS-Jobs erneut starten (Abbrüche, kein Testfehler), Gate muss grün sein; Merges nur nach Owner-Freigabe.

## 6. Nicht ausgeführt
- Löschung der beiden Remote-Backup-Branches: Voraussetzungen erfüllt, aber der Container-Zugriff auf GitHub verweigert Ref-Löschungen (HTTP 403 Proxy, Push-Abbruch). Stand siehe Thread.
