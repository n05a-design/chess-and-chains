# E08-C.2 – Git Hygiene & Final Closure

**Stand:** 2026-12-01

**Rewritten six-commit HEAD (vor diesem Abschlussbericht):** `1c88c56f7b2361a70050af7c69e9e65fe1fac487`
**Ursprünglicher HEAD:** `3ba1b83c95fb8ce0c670aef8837de01cc3fe3615`

## Abschlussentscheidung

| Gate | Ergebnis |
| --- | --- |
| Git Hygiene | **PASS** |
| Technical Regression | **PASS** – bestehender Nachweis übernommen, nicht erneut ausgeführt |
| Framework Compliance | **PASS** |
| Native Acceptance | **PARTIAL** |
| Integration Readiness | **READY WITH DOCUMENTED LIMITATIONS** – als Integrationsvorschlag, ohne externe Aktion |
| Release Readiness | **NOT READY** |

Die Datenschutz- und Trailer-Blocker in der für Integration vorgesehenen Branch-Historie sind beseitigt. Die native Abnahme bleibt teilweise offen; ADR-001/Q-001 und die Vertriebsfreigabe bleiben verbindliche Release-Gates. Dieser Bericht erklärt weder E08-C für vollständig abgenommen noch das Produkt für releasebereit.

## GitHub-Abgleich und Wiederherstellung

| Prüfung | Ergebnis |
| --- | --- |
| Repository / Branch | `n05a-design/chess-and-chains` / `alexmendler333-lang-chess-product-experience-3c3` |
| `origin/main` | `9c6104057e56998a1bb4741bf8dacabd748df287` |
| Ursprünglicher HEAD | `3ba1b83c95fb8ce0c670aef8837de01cc3fe3615` |
| Vor Umschreibung | sauberer Arbeitsbaum, 0 behind / 6 ahead |
| Remote-Prüfung | Fetch erfolgreich; alle sechs ursprünglichen Commits gegen 3 gefetchte Remote-Tracking-/Tag-Refs geprüft, keiner erreichbar |
| Lokale Sicherung | `backup/e08c2-pre-rewrite-20261201` → ursprünglicher HEAD `3ba1b83c95fb8ce0c670aef8837de01cc3fe3615` |
| Sicherung/Reflogs | Bleiben lokal erhalten und enthalten die ursprüngliche Historie. Nicht veröffentlichen; keine Garbage Collection oder Löschung ausgeführt |
| Externe Aktionen | Keine; kein Push, PR, Merge, Tag oder Release |

Die lokale Sicherungs-Branch ist bewusst eine Wiederherstellungsoption, nicht Teil der Integrationshistorie. Vor einer späteren Veröffentlichung ausschließlich den bereinigten Arbeitsbranch verwenden.

## History-Bereinigung und Commit-Zuordnung

Die sechs unveröffentlichten Commits wurden lokal mit interaktiver Rebase umgeschrieben. Commit-Reihenfolge, Autorenschaft und fachliche Trennung blieben erhalten. Die drei ersten Commits waren inhaltlich bereits sauber und behalten ihre IDs.

| Ursprüngliche ID | Bereinigte ID | Änderung |
| --- | --- | --- |
| `5afb8e0e25c4` | `5afb8e0e25c4` | unverändert |
| `f31fbdd4a9c0` | `f31fbdd4a9c0` | unverändert |
| `6317669e9b51` | `6317669e9b51` | unverändert |
| `6e11cadfb48c` | `77e4453d6f3c` | persönlicher Workspace-Pfad im E08-C-Bericht durch `$REPO_ROOT` ersetzt |
| `f57a23e7feed` | `6029479142e0` | sauber neu aufgebaut; Code- und Teständerung erhalten |
| `3ba1b83c95fb` | `1c88c56f7b23` | sauber neu aufgebaut; E08-C.1-Bericht erhalten |

Die letzten beiden Commit-Nachrichten enthielten in der Ausgangsversion wörtliche Backslash-n-Sequenzen. Sie wurden in reguläre Absätze mit tatsächlichem abschließendem Trailer umgewandelt. `git interpret-trailers --parse` meldet für alle sechs bereinigten Commits jeweils genau den vorgesehenen Trailer:

`Co-authored-by: Copilot App <223556219+Copilot@users.noreply.github.com>`

Es wurden keine weiteren Autor:innen ergänzt. Die ursprüngliche Historie bleibt über die lokale Sicherungs-Branch und Git-Reflogs erreichbar.

## Datenschutz- und Datei-Inventar

- Die Historie enthielt einen personenbezogenen absoluten Workspace-Pfad im E08-C-Bericht. Er wurde in der ursprünglichen E08-C-Revision direkt durch `$REPO_ROOT` ersetzt; keine Historienrevision der Veröffentlichungskette enthält ihn danach.
- Alle 22 neu erreichbaren eindeutigen Blob-Objekte der sechs umgeschriebenen Commits (ohne diesen Abschlussbericht) wurden auf absolute Unix-/Windows-Pfadformen geprüft: **0 Treffer**. Commit-Nachrichten wurden ebenfalls auf Pfade und wörtliche Escape-Sequenzen geprüft.
- Die einzige Abweichung im Produkt-Dateibaum gegenüber dem ursprünglichen HEAD ist die eine bereinigte Zeile in `docs/reports/2026-12-01_E08C-native-product-acceptance.md`. Alle Quellcode-, Test-, Konfigurations- und übrigen Dokumentdateien stimmen mit dem ursprünglichen Dateibaum überein.
- Der E08-C.2-Bericht und sein Indexeintrag sind zusätzliche, angeforderte Dokumentation und gehören nicht zu dieser Ein-Zeilen-Bereinigung.
- Kein Screenshot oder anderes neu hinzugefügtes Bild-/Binärartefakt in der Branch-Differenz; `git diff --numstat` meldet keine Binärdatei. Die Policy-Prüfung meldet keine Engine-Binärdateien oder großen Dateien und besteht.
- Hochsichere Credential-Muster (Private-Key-Header sowie gängige GitHub-, AWS- und Slack-Tokenformen) wurden in diesen 22 Blob-Objekten geprüft: **0 Treffer**. Das ist eine Musterprüfung, kein Beweis für die Abwesenheit beliebiger Geheimnisse. Die Repository-Policy-Prüfung besteht ebenfalls. Kein verwalteter Glide-Code und kein Framework-Manifest geändert.

**Vergleichswerte:** ursprünglicher HEAD-Baum `fb9e8ac6e9460f837a369830d28cde2cd3102710`; bereinigter Sechs-Commit-Baum `23eeea24dc877848d489afa07c80f9c12ebfdb2c`. Der Code-/Testbestand ist identisch; der Baumhash unterscheidet sich ausschließlich durch die dokumentierte redigierte Berichtszeile.

## Tests und Framework-Prüfungen

**Neu in diesem Auftrag ausgeführt:**

| Befehl | Ergebnis |
| --- | --- |
| `python3 scripts/verify_document_links.py` | PASS, Exit 0 |
| `python3 scripts/check_policy.py` | PASS, Exit 0 |
| `python3 -B scripts/verify_glide_integration.py` | PASS, Exit 0 – beide Paketmanifeste, Ecosystem Catalog, Skills und Host-Module geprüft |
| `git diff --check origin/main...HEAD` | PASS |
| `git diff --check backup/e08c2-pre-rewrite-20261201..HEAD` | PASS |
| History-Suche auf Pfadformen / Commit-Nachrichten | PASS, kein Treffer in den sechs bereinigten Commits bzw. ihren neu erreichbaren Blobs |
| Trailer-Auswertung via `git interpret-trailers --parse` | PASS, ein vorgesehener Trailer pro Commit |
| Binär-/Framework-Diff-Inventar | PASS, keine Binärdateien; `GLIDE_INTEGRATION_MANIFEST.json`, `src/glide_shell/` und `src/glide_bento/` unverändert zu `origin/main` |

**Übernommener Regressionserfolg, nicht erneut ausgeführt:** vollständige Suite `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v`, **608/608 bestanden, Exit 0**, auf der ursprünglichen Code-/Testrevision `f57a23e7feeda25dc832c044425483eb00a0d59a`. Das E08-C.2-Inventar bestätigt, dass Quellcode- und Testdateien gegenüber diesem ursprünglichen Dateibaum unverändert sind; ausschließlich die E08-C-Berichtszeile wurde datenschutzgerecht geändert. Deshalb keine vollständige Wiederholung.

Die zugehörigen Shell-, Bento-, CLI-, Compile- und Offline-Engine-Ergebnisse sind ebenfalls aus E08-C.1 übernommen, nicht in diesem History-/Dokumentationsauftrag wiederholt. Der lokale Stockfish-19-Test gegen produktive Registry/GameController-Pfade war PASS; Engine-Konfiguration und Partiestart über die native UI bleiben NOT TESTED. ADR-001/Q-001 erlaubt keine Schlussfolgerung zur Distribution.

## Verbleibende native Abnahmelücken

**Native Acceptance: PARTIAL.** E08-C.1 belegt einen echten Aqua-Start und einen nativen Screenshot für Light/Englisch/leeres Profil bei 1180 × 852. Der Screenshot nach dem Hero-Fix ist nicht vorhanden. Weiterhin NOT TESTED bzw. offen:

- native Dark-/Light- und Deutsch-/Englisch-Kombinationen sowie kompakte/große Fenster;
- Nachher-Screenshot des Hero-Fixes;
- vollständige Tab-Reihenfolge und Tastaturbedienung;
- VoiceOver-Semantik und Widget-Namen;
- native Retina-/DPI-Varianten;
- Engine-Dialog, Speichern der Engine-Einstellung und Bot-Spiel über die UI.

Es wurden keine weiteren Computer-Use-Versuche unternommen und keine simulierten nativen Resultate verwendet.

## Kurzer manueller Abnahmeplan

Aus dem Repository-Root in einer angemeldeten macOS-Desktop-Sitzung mit einem frischen, isolierten Profil starten:

```bash
CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08c2-manual-profile PYTHONPATH=src python3 -m chess_and_chains
```

Danach Light/DE und Dark/EN bei 1024 × 768 und 1440 × 900 prüfen; Screenshots mit Auflösung, Sprache, Theme und Commit zuordnen. Den Engine-Dialog mit der bereits lokal geprüften Engine öffnen, **Test engine** ausführen und erst bei erfolgreicher Identifikation speichern; Bot-Partie starten und legalen Engine-Zug verifizieren. Mit laufender Partie zum Dashboard zurückkehren und unveränderten Partiestatus prüfen. Für DPI die tatsächliche macOS-Display-Einstellung („Standard“/„Mehr Fläche“, sofern vorhanden) dokumentieren, keine nicht verfügbaren Skalierungsprozente behaupten. VoiceOver per `⌘F5` aktivieren und mit `VO`+Pfeil rechts die logische Reihenfolge und verständliche Namen prüfen; anschließend wieder deaktivieren.

## Empfehlung und tatsächlicher Branch-Abschluss

**Integration Readiness: READY WITH DOCUMENTED LIMITATIONS.** Die technische Git-Hygiene ist bereinigt, die sechs Commits sind unveröffentlicht und der Code-/Testbaum blieb unverändert. Eine spätere Integration kann nach ausdrücklicher Nutzerfreigabe mit dem dokumentierten Status **Native Acceptance: PARTIAL** vorgeschlagen werden. Native Abnahme und Release-Freigabe bleiben getrennte Gates.

**Release Readiness: NOT READY.** ADR-001/Q-001 zur Engine-/Lizenz- und Vertriebsform bleibt offen; die nativen Produktprüfungen sind nicht vollständig. Die Integrationsbewertung hebt diese Gates nicht auf.

Der E08-C.2-Abschlussbericht ist ein zusätzlicher lokaler Dokumentationscommit auf dem bereinigten Sechs-Commit-Stand. Der abschließende Abgleich ergibt 0 behind / 7 ahead gegenüber `origin/main` und einen sauberen Arbeitsbaum. Die lokale Sicherungs-Branch bleibt bestehen und darf nicht veröffentlicht werden.
