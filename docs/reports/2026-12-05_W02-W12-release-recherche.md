# W02/W12 – Release-Recherche: Lizenzen, Signierung, Distribution, Positionierung

**Stand 05.12.2026 · V.0.4.1 · Basis `main` 5c23d5a · reine Recherche, keine Produktcode-Änderung.**
Owner-Ziel: kostenlose, öffentlich verfügbare, offline-fähige Desktop-App mit nativen
Installern (Priorität macOS Apple Silicon, dann Windows x64; PyInstaller, DMG, Inno Setup),
Stockfish 19 mit NNUE und `lichess-core-20k` im Lieferumfang.

**Kennzeichnung:** **[Beleg]** = aus der verlinkten Primär- oder Herstellerquelle am
05.12.2026 gelesen. **[Einschätzung]** = eigene Bewertung bzw. Empfehlung dieses Berichts.
Keine Aussage hier ist eine Rechtsberatung oder ersetzt die in
[ADR-001](../decisions/ADR-001_ENGINE_LICENSE.md) verlangte fachkundige Prüfung.

## Kurzfassung und Empfehlungen

| # | Thema | Empfehlung | Kosten |
| --- | --- | --- | --- |
| E1 | Stockfish/GPL | Weg A (GPL-konformer Gesamtvertrieb) beibehalten. Quellbestand **selbst** im Ressourcen-Release hosten (sf_19-Quellarchiv **plus** NNUE plus Build-Hinweis), Link und Lizenztexte in Installer und Download-Seite. Eigener Code ist bereits öffentlich (MPL-2.0), dadurch ist das Restrisiko der Aggregat-Frage gering. | 0 € |
| E2 | NNUE/ODbL | Vorsorglich ODbL-Hinweis „Contains information from Leela Chess Zero training data …“ in `THIRD_PARTY_NOTICES.md` und die Lizenzansicht aufnehmen. | 0 € |
| E3 | Lichess CC0 | Keine Pflicht. Freiwillige Quellenangabe und Snapshot-Pin beibehalten, keine Lichess-Marke/Logo verwenden. | 0 € |
| E4 | macOS | Vor der ersten öffentlichen Version Apple Developer Program (Einzelperson) abschließen, Developer-ID-Signatur mit Hardened Runtime, Notarisierung und Stapling. Ohne das ist die App für normale Nutzer auf macOS 15+ faktisch nicht startbar. | 99 USD/Jahr bzw. regionaler Preis |
| E5 | Windows | Certum „Open Source Code Signing in the Cloud“ (Personenzertifikat) als Hauptweg; parallel SignPath Foundation (kostenlos) beantragen, Eignung aber unsicher. Azure Artifact Signing scheidet für Einzelpersonen in Deutschland aus. | 49 € (Certum) bzw. 0 € |
| E6 | Kanäle | Reihenfolge: GitHub Release (immutable, SHA-256, Attestierung) → eigener Homebrew-Tap → winget. Offizielles `homebrew/cask` erst bei Bekanntheit. | 0 € |
| E7 | Updates | Phase 1: opt-in Update-Prüfung gegen die GitHub-Releases-API mit Download-Link, keine Selbstinstallation. Paketmanager übernehmen Updates für ihre Nutzer. Sparkle/WinSparkle erst nach stabiler Signierung. | 0 € |
| E8 | Positionierung | „Spielen, analysieren und trainieren – direkt nach der Installation, komplett offline, ohne Konto.“ Keine geprüfte kostenlose Desktop-Alternative liefert Engine **und** Rätselkatalog fertig mit (Einschätzung, siehe §4). | – |

**Realistisches Jahresbudget für signierte Releases auf beiden Plattformen:** rund 99 USD
(Apple) plus 49 € (Certum) **[Einschätzung, Preise Beleg]**. Eine Rechtsprüfung durch
Fachanwalt ist darin nicht enthalten und bleibt ein Owner-Gate.

### Owner-Entscheidungen, die dieser Bericht vorbereitet

- **O1** Apple-Konto als Einzelperson (persönlicher Name sichtbar) oder Organisation (D-U-N-S, eigene juristische Person, Domain-Website nötig).
- **O2** Windows-Signaturweg: Certum (49 €, Name mit Präfix „Open Source Developer“ im Zertifikat) und/oder SignPath-Antrag.
- **O3** Externe Rechtsprüfung zu Q-001 beauftragen oder auf Basis von E1 mit dokumentiertem Restrisiko veröffentlichen.
- **O4** Update-Prüfung standardmäßig aus oder Abfrage beim ersten Start (Datenschutz/Offline-Versprechen).

## 1 Lizenzpflichten und Abgleich mit `docs/legal`

### 1.1 Stockfish 19 (GPLv3)

- **[Beleg]** Stockfish-README am gepinnten Commit `edb0d9d…`: „whenever you distribute Stockfish in some way, you MUST always include the license and the full source code (or a pointer to where the source code can be found) to generate the exact binary you are distributing.“ Verkauf und Weitergabe „as part of some bigger software package“ sind ausdrücklich erlaubt. [README @ sf_19](https://github.com/official-stockfish/Stockfish/blob/edb0d9db6731067ec50ce619ff372b463bc4dd5d/README.md)
- **[Beleg]** Dieselbe README: Binärdistributionen haben das `.nnue` eingebettet. Der Quellcode verweist mit `EvalFileDefaultName "nn-1a298aa575a0.nnue"` auf das Netz ([evaluate.h](https://github.com/official-stockfish/Stockfish/blob/edb0d9db6731067ec50ce619ff372b463bc4dd5d/src/evaluate.h)); ab sf_19 baut Stockfish universelle Binaries mit CPU-Erkennung ([Stockfish 19, 05.09.2026](https://stockfishchess.org/blog/2026/stockfish-19/)).
- **[Beleg]** GPLv3 §6(d): Objektcode darf mit gleichwertigem Quellzugang „from the same place“ angeboten werden; auch bei Fremdserver bleibt der Verbreiter verpflichtet, die Verfügbarkeit so lange sicherzustellen, wie der Objektcode angeboten wird. [GPLv3](https://www.gnu.org/licenses/gpl-3.0.en.html)
- **[Einschätzung]** Das GitHub-Quellarchiv des Commits enthält das NNUE **nicht** (es wird beim Bauen geladen). Der vollständige korrespondierende Quellbestand ist daher: `stockfish-sf_19-source.tar.gz` + `nn-1a298aa575a0.nnue` + kurzer Build-Hinweis (Upstream-Makefile-Ziel der universellen Binary). Genau diese Dateien führt das [Ressourcenmanifest](../../packaging/offline-resources.json) bereits. Es fehlt nur die Veröffentlichung im geplanten Release `resources-2026-12-02` und ein Link darauf im Installer. Ein reiner Verweis auf Upstream-GitHub reicht formal, verlagert aber die Verfügbarkeitspflicht auf einen Dritten; selbst hosten ist sicherer und kostet nichts.
- **[Einschätzung]** Zur offenen Aggregat-Frage (Q-001): Stockfish läuft unverändert als eigener Prozess. Selbst wenn man die Kombination ungünstig als „kombinierte Arbeit“ einstuft, liegt der gesamte eigene Code öffentlich unter MPL-2.0 vor, und MPL §3.3 erlaubt die Weitergabe unter GPL. Das praktische Risiko ist gering, solange (a) das Repo öffentlich bleibt, (b) keine MPL-Datei als „Incompatible With Secondary Licenses“ markiert ist und (c) Quellbestand pro Release verfügbar bleibt. Das ist die Bewertung des Berichts, keine fachkundige Freigabe.

### 1.2 NNUE und Trainingsdaten (ODbL)

- **[Beleg]** Stockfish-README: Netze sind auf Daten des Leela-Chess-Zero-Projekts trainiert, „made available under the Open Database License (ODbL)“.
- **[Beleg]** ODbL §4.3: Wer ein „Produced Work“ öffentlich nutzt, muss einen Hinweis anbringen, dass Inhalte aus der Datenbank stammen und unter ODbL verfügbar sind; Musterformel „Contains information from DATABASE NAME, which is made available here under the Open Database License (ODbL).“ [ODbL 1.0](https://opendatacommons.org/licenses/odbl/odbl-10.txt)
- **[Einschätzung]** Ob ein trainiertes Netz ein „Produced Work“ ist, ist nicht geklärt. Der Hinweis kostet nichts und schließt die Lücke vorsorglich. Stockfish selbst gibt den Hinweis in der README; ein gleichlautender Eintrag in den eigenen Notices genügt.

### 1.3 Lichess-Rätsel (CC0)

- **[Beleg]** „Database exports are released under the Creative Commons CC0 license … Use them for research, commercial purpose, publication, anything you like.“ Aktuell 6.217.718 Rätsel. [Lichess Open Database](https://database.lichess.org/#puzzles)
- **[Einschätzung]** Keine Pflicht zu Nennung oder Lizenztext. Die freiwillige Quellenangabe bleibt guter Stil. „Lichess“ nur beschreibend nennen, kein Logo und keine Markenoptik. Eine Sekundärquelle (discochess.com) bezeichnet Lichess-Dumps fälschlich als ODbL; maßgeblich ist die Primärquelle.

### 1.4 Laufzeit und Buildwerkzeuge

- **[Beleg]** PyInstaller steht unter GPLv2+ mit Bootloader-Ausnahme: eingebetteter Bootloader darf ohne GPL-Einschränkung mitverteilt werden. [COPYING.txt](https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt)
- **[Beleg im Repo]** `packaging/license_notices.py` sammelt bereits Python-, Tcl/Tk- und PyInstaller-Lizenztexte für die Bundles.

### 1.5 Abgleich mit `docs/legal` und Notices

| Fundstelle | Befund | Empfehlung |
| --- | --- | --- |
| [LICENSE_STRATEGY](../legal/LICENSE_STRATEGY.md), [ADR-001](../decisions/ADR-001_ENGINE_LICENSE.md) | Inhaltlich deckungsgleich mit den Belegen: Quellbindung je Binary, §6(d)-Weg, MPL §3.3 als Mechanik. | Keine Korrektur. Bei Freigabe O3 den Status „Lizenzprüfung offen“ fortschreiben. |
| [THIRD_PARTY_NOTICES](../../THIRD_PARTY_NOTICES.md), Zeile Stockfish | ODbL-Hinweis fehlt; nur im SBOM-Kommentar und in LICENSE_STRATEGY als offene Prüfung. | ODbL-Satz nach E2 ergänzen. |
| THIRD_PARTY_NOTICES, Glide-Zeile | Nennt Shell 0.12.0 / Bento 0.5.1 – auf `main` korrekt; nach Merge von PR #50 veraltet. | Mit #50 nachziehen. |
| THIRD_PARTY_NOTICES, Laufzeit | Python/Tcl/Tk/PyInstaller nur als „noch nicht fixiert“ erwähnt, obwohl `license_notices.py` sie einsammelt. Inno Setup (eigene Lizenz) fehlt. | Nach erstem nativen Build die realen Dateien eintragen; Inno Setup als Buildwerkzeug vermerken. |
| Programmoberfläche | Keine Lizenz-/Über-Ansicht mit Stockfish-GPL-Hinweis gefunden (`grep GPL src/` leer). | In der geplanten Über-Ansicht (Owner-Text „Über/Katalog“) Lizenzen, Stockfish-Version und Quelllink zeigen. |
| [ADR-005](../decisions/ADR-005_BRAND_ASSETS.md) | Logo nur mit Owner-Erlaubnis, keine offene Lizenz. | Relevant für SignPath-Eignung (§2.2). |

## 2 Signierung und Notarisierung

### 2.1 macOS

- **[Beleg]** Seit macOS Sequoia gibt es keinen Ctrl-Klick-Bypass mehr; Nutzer müssen nicht korrekt signierte oder nicht notarisierte Software in „Systemeinstellungen > Datenschutz & Sicherheit“ freigeben. [Apple, 06.08.2024](https://developer.apple.com/news/?id=saqachfa)
- **[Beleg]** Apple Developer Program: 99 USD pro Jahr, in Landeswährung angezeigt. Einzelpersonen erscheinen mit persönlichem Rechtsnamen; Organisationen brauchen eine D-U-N-S-Nummer, eigene juristische Person (keine DBA/Handelsnamen), Domain-E-Mail und Website. [Apple Enrollment](https://developer.apple.com/support/enrollment/)
- **[Beleg]** Notarisierung verlangt signierten Code mit Hardened Runtime und sicherem Zeitstempel; Apple rät von `codesign --deep` beim Signieren ab und empfiehlt, verschachtelten Code einzeln von innen nach außen zu signieren. [Notarizing macOS software](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) · [„--deep Considered Harmful“](https://developer.apple.com/forums/thread/129980)
- **[Einschätzung, Repo-Befund]** `packaging/build_native.py` signiert aktuell ad hoc mit `codesign --force --deep --sign -`. Für den Developer-ID-Schritt braucht es eine eigene Signierroutine: zuerst `stockfish`, Python-/Tcl-/Tk-Dylibs und `.so` einzeln mit `--options runtime --timestamp`, dann die App, dann das DMG; `notarytool submit --wait` und `stapler staple`. Stockfish benötigt voraussichtlich keine besonderen Entitlements; das ist bei der ersten Notarisierung zu belegen.
- **Kostenlose Alternative:** keine gleichwertige. Unsigniert verteilen heißt: Download → Startversuch scheitert → Systemeinstellungen → „Trotzdem öffnen“. Für eine öffentliche Zielgruppe ist das nicht tragfähig **[Einschätzung]**.

### 2.2 Windows

**[Beleg]** Microsoft-Übersicht der Signaturoptionen, Stand 10.11.2026 ([Code signing options](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options)):

| Option | Kosten | Einzelperson in DE | SmartScreen |
| --- | --- | --- | --- |
| Azure Artifact Signing | ca. 9,99 USD/Monat | **Nein** (Einzelpersonen nur USA/Kanada; Organisationen auch EU) | Reputation baut sich auf |
| OV-Zertifikat (DigiCert, Sectigo …) | 150–300 USD/Jahr | Ja | Reputation baut sich auf |
| EV-Zertifikat | ab 400 USD/Jahr | Ja | seit 2024 kein Sofortvertrauen mehr |
| SignPath Foundation | kostenlos | Ja, bei Eignung | wie OV |
| Unsigniert | 0 | – | starke Warnung, in Firmen ggf. blockiert |

- **[Beleg]** Certum „Open Source Code Signing in the Cloud“: 49 € (laut Shop netto = brutto), Personenzertifikat mit Präfix „Open Source Developer“, Schlüssel im Cloud-HSM (SimplySign-App nötig), Limit 5.000 Signaturen/Monat. [Certum Shop](https://shop.certum.eu/open-source-code-signing-on-simplysign.html)
- **[Beleg]** SignPath Foundation: alle Komponenten unter OSI-Lizenz, keine proprietären Bestandteile, Projekt bereits in der zu signierenden Form veröffentlicht, nachvollziehbarer CI-Build, manuelle Freigabe je Signatur, Abschnitt „Code signing policy“ auf der Projektseite, MFA für alle. [SignPath-Bedingungen](https://signpath.org/terms)
- **[Einschätzung]** SignPath ist wegen der nur per Owner-Erlaubnis lizenzierten Logo-/Markendateien (ADR-005) und der Bedingung „bereits veröffentlicht“ unsicher; ein Antrag kostet nichts. Certum ist der planbare Weg. Nachteil: SimplySign verlangt einen Code aus der Handy-App; vollautomatisches Signieren in GitHub Actions ist damit umständlich, lokales Signieren auf dem Windows-PC ist realistisch.
- **[Einschätzung]** Unabhängig vom Zertifikat zeigt SmartScreen bei den ersten Downloads eine Warnung, bis Reputation entsteht. Gleiche Signaturidentität über alle Releases beibehalten.

## 3 Distribution und Updates

### 3.1 GitHub Releases

- **[Beleg]** Dateien unter 2 GiB, bis 1.000 Assets pro Release, keine Grenze für Gesamtgröße oder Bandbreite; Downloadzahlen über die API. [About releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)
- **[Beleg]** Immutable Releases sind seit 28.10.2025 allgemein verfügbar. [GitHub Changelog](https://github.blog/changelog/2025-10-28-immutable-releases-are-now-generally-available/) · [Doku](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)
- **[Einschätzung]** Pro Produkt-Release: DMG (arm64), Inno-Setup-EXE (x64), `SHA256SUMS.txt`, SBOM, Lizenzpaket, Link auf das Ressourcen-Release mit Stockfish-Quellbestand. Immutable aktivieren, Artefakt-Attestierung im getrennten Release-Workflow. Passt zu ADR-006 und RELEASE_STRATEGY.

### 3.2 Homebrew

- **[Beleg]** Offizielles `homebrew/cask`: Apps müssen Homebrews Gatekeeper-Prüfungen bestehen und dürfen keine Deaktivierung von SIP/Gatekeeper verlangen; außerdem gelten Bekanntheitskriterien. [Acceptable Casks](https://docs.brew.sh/Acceptable-Casks)
- **[Beleg]** Casks, die Gatekeeper nicht bestehen, wurden mit 5.0.0 abgekündigt und sollten im September 2026 deaktiviert werden. Homebrew 6.0.0 führt „Tap Trust“ ein: Drittanbieter-Taps müssen ausdrücklich vertraut werden. [Homebrew 6.0.0](https://brew.sh/2026/06/11/homebrew-6.0.0/)
- **[Einschätzung]** Eigener Tap `n05a-design/homebrew-tap` mit Cask erst nach notarisiertem DMG; Installationshinweis enthält den Trust-Schritt. Einreichung ins offizielle Repo, sobald Bekanntheit messbar ist.

### 3.3 winget

- **[Beleg]** `winget-pkgs` verlangt u. a.: nicht-interaktive Installation, Installation und Deinstallation für Admins und Nicht-Admins, `InstallerUrl` direkt vom Herausgeber per HTTPS, passende SHA-256, AV-Scan mehrerer Hersteller und dynamische Defender-Prüfung, manuelle Moderation. Eine Signaturpflicht nennt die Seite nicht. [Submit your manifest](https://learn.microsoft.com/windows/package-manager/package/repository)
- **[Einschätzung]** Inno Setup bringt `/VERYSILENT` mit; die geplante Per-User-Installation mit optionaler Per-Machine-Variante passt. Einreichung nach dem ersten signierten Release, damit AV-/SmartScreen-Reibung gering bleibt. Manifest mit `wingetcreate` aus der Release-URL erzeugen.

### 3.4 Auto-Update

- **[Beleg]** Sparkle (macOS) verlangt EdDSA-signierte Updates, ein Appcast-Feed und eine Developer-ID-signierte, notarisierte App; Einbindung ohne Xcode ist möglich, aber für Nicht-Cocoa-Apps aufwendig. [Sparkle-Doku](https://sparkle-project.github.io/documentation/)
- **[Einschätzung]** Für eine Tk/PyInstaller-App mit Offline-Versprechen ist eine schlanke Lösung besser: optionale Prüfung von `releases/latest` über die GitHub-API, Hinweis mit Link, Installation durch den Nutzer bzw. `brew upgrade` / `winget upgrade`. Kein Netzwerkzugriff ohne Zustimmung (O4). Sparkle/WinSparkle erst prüfen, wenn Signierung stabil läuft und Nutzer es nachfragen.

## 4 Wettbewerb und Positionierung

Quellen sind Herstellerseiten und Vergleichsartikel von 2026; keine eigene Installation. Angaben „nicht belegt“ heißen: in der Quelle nicht genannt.

| Produkt | Preis / Lizenz | Plattformen | Engine mitgeliefert | Offline-Rätsel | Quelle |
| --- | --- | --- | --- | --- | --- |
| En Croissant | kostenlos, Open Source | Cross-Platform | nein, Download-Manager | nicht belegt | [encroissant.org](https://encroissant.org/), [discochess](https://www.discochess.com/blog/comparisons/chessbase-alternatives-for-mac-2026) (v0.15.1, 05.09.2026) |
| Lucas Chess | kostenlos, Open Source | laut chessdir Windows/Linux | 57 Engines | ja, umfangreiche Taktik | [Lucas Chess](https://lucaschess.pythonanywhere.com/index?lang=en), [chessdir](https://chessdir.app/guides/chess-apps-offline) |
| ChessX | kostenlos, Open Source | Win/macOS/Linux | nicht belegt | Datenbank, kein Trainingsfokus | discochess (v1.6.10, 12.03.2026) |
| Scid vs. PC | kostenlos, Open Source | Win/macOS/Linux, macOS schwach | externe UCI-Engine | nicht belegt | chessdir |
| Arena | kostenlos | Windows/Linux, kein macOS | externe Engines | nicht belegt | chessdir (letzte Windows-Version 2015) |
| Shredder Chess | ab 7,99 USD | alle | eigene Engine | 1.000 Rätsel | chessdir |
| Manifest Chess Studio / Lite | 129 € / 19 €, Mac App Store | macOS Apple Silicon | Stockfish 18 | Find-the-move-Trainer | discochess |
| HIARCS Chess Explorer | ab 79,95 USD | macOS/Windows | HIARCS | nicht belegt | discochess |

**[Einschätzung] Lücke:** Unter den kostenlosen, auf macOS **und** Windows verfügbaren
Programmen liefert in den gesichteten Quellen keines eine aktuelle Engine und einen
fertigen Rätselkatalog direkt nach der Installation mit. Kostenpflichtige Mac-Apps
(Manifest, Shredder) zeigen, dass „ready-to-run, signiert, offline“ als Kaufargument
genutzt wird. Lucas Chess ist beim Training am nächsten, wirkt aber dicht und ist für
macOS in den Quellen nicht ausgewiesen.

**Positionierungsvorschlag (zur Validierung):**

- Claim DE: „Schach, das sofort da ist. Spielen, analysieren, trainieren – offline, kostenlos, ohne Konto.“
- Claim EN: „Chess that’s ready the moment it’s installed. Play, analyse and train – offline, free, no account.“
- Belegbare Fakten für Store-Texte: Stockfish 19, 20.000 geprüfte Lichess-Rätsel ab Wertung 1000, keine Netzverbindung nötig, Daten bleiben auf dem Gerät, signiert und notarisiert (erst nach E4/E5 verwenden).
- **Dashboard-Konsequenz:** Die Karte `device` sollte diese drei Belege sichtbar machen (Engine bereit, Rätselzahl, „offline bereit“). Das stützt das Versprechen beim ersten Start und liefert dieselben Begriffe wie die Download-Seite.
- Nicht behaupten: „besser als X“, „einzige App“ ohne Test; keine fremden Screenshots oder Marken.

## 5 Nächste Schritte

1. Owner entscheidet O1–O4.
2. Apple Developer Program abschließen (Vorlauf: Identitätsprüfung) und Certum bestellen bzw. SignPath beantragen.
3. Eigenes Paket „Signierung macOS“: Signierroutine von innen nach außen statt `--deep`, Notarisierung, Stapling, Gatekeeper-Test auf sauberem Mac.
4. Notices-Paket: ODbL-Satz, Laufzeitlizenzen, Inno Setup, Über-Ansicht mit Lizenzen und Quelllink.
5. Ressourcen-Release `resources-2026-12-02` nach Owner-Freigabe veröffentlichen (immutable).
6. Erstes Produkt-Release nach **PUBLIC RELEASE APPROVED**; danach Homebrew-Tap und winget.

## Grenzen

Keine Installation von Wettbewerbsprodukten, kein Test von Signatur, Notarisierung oder
SmartScreen, keine Rechtsberatung. Preise sind Herstellerangaben vom 05.12.2026 und
können sich ändern. Die ODbL-Seite wurde über einen zwischengespeicherten Abruf gelesen.
