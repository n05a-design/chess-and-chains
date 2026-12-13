# V.0.5.0 · PQ13 – M2-Readiness und Chess-Dialogplatzierung

**13.12.2026 · Interner Entwicklungsstand V.0.4.1 · KI-unterstützt.**

## Ausgangsstand und Liefergrenzen

Chess-Main `bcbfb70bdd5cdbc1ab3baeb263637c43df4c1f0d` enthält PQ12 aus
[PR #101](https://github.com/n05a-design/chess-and-chains/pull/101).
Die [PR-Matrix](https://github.com/n05a-design/chess-and-chains/actions/runs/49138092759)
auf `66b2eb615a6a3e95dbe8f88c85233fce10d560d8` und die
[Main-Matrix](https://github.com/n05a-design/chess-and-chains/actions/runs/49139501845)
bestanden jeweils 34/34. Zum Prüfzeitpunkt war kein Chess-PR offen.
Glide-Main `448515ff31ece5361c863aa0130e9a8097bdf7b1` bestand seine
[Vollmatrix einschließlich Windows-Paket und Merge-Tor](https://github.com/n05a-design/glide-to-do/actions/runs/49145025765).
STEPS-Main stand auf `9ecd905a5b4e2b1729ccae72f403d809b87c37cc`.
Beide Projekte dienten PQ13 als lesende Referenz.

Der private [PQ12-macOS-Kandidat](2026-12-13_V05-brand-consistency-product-candidate.md)
stammt aus `0e3b765eea29f11f90314cc9870d266d7267da1c` und ist zur
integrierten PQ12-Produktbasis quelläquivalent. SHA-256 gemäß PQ12
`744f9c1082942e03e77c5c40b5881730cd576fae5cbae2139ce354b95f3f5b5c`.
Das Paket fehlte am angegebenen Pfad des lokalen Windows-OneDrive-Bestands.
Die SHA-Angabe bleibt historischer PQ12-Nachweis. Die neue Dialogplatzierung
wurde im nativen Windows-Quellstart geprüft. Windows-Offline-Paket und
aktualisiertes gemeinsames Paketpaar folgen am freigegebenen Funktionsstand.

## M2-Kandidat und API-Delta

Der aktive Checkout bleibt auf Shell 0.17.0, Bento 0.8.0, System V1.131.0
und `240d2b605216bc2def0dbe99bda8c7cc10f07cea28ac9f41aaddfb1a8726f3b9`
aus `3c43321bc1ffcee34e7ace57e9b0b2d587eb9f01`. Der
[neue technisch qualifizierte Format-2-Kandidat](https://github.com/n05a-design/glide-to-do/blob/7b22b8de576f1eee4a21278f3f287f612fb676cc/01_Repository/Glide/docs/07_QA_BERICHT.md#m2-checkpoint-nach-auftrag-02)
`d10a92005e2e2c50c76d5cadb2049a1c9973d601b14d2b36a80fc12e75ccc6ae`
aus Glide-Main enthält Shell 0.18.0, Bento 0.9.0, System V1.133.1 und
die aktualisierten portablen D115-Dokumente. Shell-Manifest
`5b90a5219d3329019ae1bd3891083b86fcdf7aecc58c041df8e8bae602555b6d`,
Bento-Manifest `1c04e263c35faddca59436187334e2f510f274b1f3b5ed2516fd8b839af76bac`.
Die ausdrückliche M2-Pin-Freigabe steht aus.

| Komponente | Chess heute | Kandidatenvertrag | Anpassungsbedarf | Nachweis |
| --- | --- | --- | --- | --- |
| SettingsRegistry und Entwurf | Registrierte Chess-Schlüssel, skalarer Entwurf, bestehende JSON-Ablage | Bestehende Methoden plus validierte Objekte und Listen, Rohwerte, `accept_saved` | Skalarvertrag unverändert. Strukturierte Werte bleiben für Chess inaktiv | API-Vergleich, Registry- und Persistenztests |
| Validierung, Fehlerfokus, Speichern und Verwerfen | Host-Validierung und eigene Transaktion, Theme-Preview, Escape und WM-Close | `SettingsView.save` mit Fehlerfokus und differenziertem Draft, eingebautes Verwerfen | Bestehende Fachspeicherung und Vorschau beibehalten, Fokusweg im späteren Hostlauf prüfen | Erfolgreiche Fälle im isolierten M2-Lauf, einschließlich Schreibfehler und Neustart |
| Host-Aktionen und Konfliktabgleich | Chess-Aktionen über Renderer und bestehende App-Kommandos | Strukturierte Aktions- und Sync-Hooks für bestätigte Hoständerungen | Bestehende Pfade kompatibel. Strukturierte Aktionen nur bei konkretem Fachbedarf | Codeabgleich und Engine-/Appearance-Einstieg |
| Scrollrouting | Host deaktiviert alte globale Bento-0.8-Rad-Hooks und registriert einen Inhaltscanvas | Bento 0.9 registriert Navigation und Inhalt beim selben Fenster-Router, globale private `_wheel`-Methode entfällt | E07B ersetzt die alten Instanz-Hooks. Tests müssen einen Router, zwei legitime Bereiche und genau einen Scrollvorgang pro Ereignis prüfen. Fremdbindungen und Lifecycle-Abdeckung erhalten | Vier Assertions erwarten noch einen Bereich, ein Alt-Test ruft `_wheel` auf |
| Settings-Kopf | Chess passt Suchfeldbreite über vorhandene Widgets an | Neuer Bento-Kopf mit geänderten responsiven Eigenschaften | E07B prüft den realen 560-px-Zustand und den vorhandenen `_fit_header`-Hostpfad. Die bisherige Geometrie-Assertion scheitert im Kandidatentest | S03 bei 560 px |
| Produktinformationen | Chess-About über `ProductAboutView` und eigenen offiziellen Icon-Provider | Bestehende Produktseiten-API, gemeinsamer Katalog | Chess-Provider unverändert. Katalog-Upstream weiter offen | Kandidat und aktiver Pin haben SVG `e8ed1d28…`, autorisierte Chess-Datei `cf0603b2…` |
| WorkspaceHost und NavigationHistory | ADR-010, fachlicher Brettkontext und unabhängige Seitenfeld-Zustände | Öffentliche Workspace- und History-Einstiege erhalten | Unverändert | Native Navigations- und E12-Szenarien in der isolierten Probe |
| Fensterlebenszyklus | `AfterScope`, AppHost und modale Shell-Einstiege | Bestehende öffentliche Lifecycle- und Geometrie-Einstiege | Unverändert für die Übernahme. Neue Platzierung ist ein Chess-Host-Aufruf | Nativer Quellstart und Tests auf bestehendem Pin |

Der Kandidat wurde aus dem geprüften Archiv in einen exportierten
Chess-Main ohne Git-Metadaten übernommen. In einem zu flach abgelegten
Windows-Prüfpfad brach das mitgelieferte Übernahmewerkzeug an
`REPO.parents[1]` ab. Der unveränderte Checkpoint funktionierte in einem
tiefer verschachtelten Pfad. Die mitgelieferte Übernahmeprüfung war grün.
Die 64 nativen Kompatibilitätsfälle meldeten **58 erfolgreich, fünf
Assertions und einen Fehler** aus S01/S03. Globale Fremdhandler, einfache
Vorschau, Schreiben, Rücknahme, Navigation und Studiozustände sind durch
die jeweils ausgeführten Tests belegt. Der Lauf qualifiziert den
Checkpoint als Chess-Übernahmepin noch nicht.

**E07B nach Freigabe.** SHA-256 und vollständigen Pin prüfen. Den
regulären Übernahmeweg aus einem hinreichend tiefen Checkpoint-Pfad
mit `--mit-bento --sicherung` verwenden. S01 auf werkseitiges
Scrollrouting umstellen und S03 am responsiven Bento-Kopf absichern.
Danach Provenienz aus den erzeugten Manifesten nachführen und Host-,
Settings-, E12-, Lifecycle- und Pflichtprüfungen ausführen. In der
Probe spielte `--zurueck` **71 verwaltete Dateien bytegleich** zum
ursprünglich exportierten Chess-Stand zurück. Rückkehr und Vergleich
verwenden künstliche Daten.

## Chess-PQ13-Korrektur

Native Windows-x64-Quellprobe unter CPython 3.14.7 und Tk 9.0.4. Bei
einem versetzten Hauptfenster mit Clientursprung `448,251` öffneten
Einstellungen, Engine, Bibliothek und Studienverwaltung bei `8,31`.
About lag schon am Elternfenster. Chess verwendet jetzt dieselbe
anfängliche Elternplatzierung für die app-eigenen Dialoge einschließlich
Positionseditor. Vorgesehene feste Größen bleiben angefordert.
Natürlich dimensionierte Dialoge können auf ihre Inhalte reagieren.
Die Platzierung verwendet die vorhandene öffentliche
`glide_shell.window_geometry`-API. Die allgemeine Mehrmonitor-Workarea
bleibt ein Framework-Thema.

Bei 860 × 700, breitem und maximiertem Fenster, DE/EN, Hell/Dunkel und
großer Schrift wurden die sechs Dialoge über ihre echten Konstruktoren
geprüft. Die Layout-Regressionen für das 12-px-Raster, Fußnavigation,
breite und schmale Studioaktionen sowie lokalisierte Tabellen gehören
zum gezielten Testlauf. **77/77** Fälle auf dem aktiven Pin bestanden.
Die neue Geometrieprobe scheiterte auf der Ausgangsrevision mit
120 px horizontaler Abweichung und bestand nach dem Fix.
Das bestehende Raster und die fachlichen
Ausnahmen für Figuren, Brettkoordinaten, Symbole und Vergleichsspalten
gelten weiter. Die Upstream-Befunde für generische Button-/Fokusflächen
und das Softwarekataloglogo bleiben gemäß PQ12 offen. Die drei
Logo-Master, verwalteten Framework-Dateien und Engine-Ressourcen sind
unverändert.

## Begrenzter V.0.6.0-Folgeauftrag F03/W05

**Nachweisbar unbeweglicher Springer hinter einer geschlossenen
Bauernsperre.** Der vorhandene Sperrbeweis akzeptiert nur Könige,
Bauern und Läufer. Er lehnt folgende synthetische Stellung bereits
wegen des Springers ab. `ChessGame.outcome()` liefert derzeit `ACTIVE`.

| Fixture | FEN | Erwartung im Folgeauftrag |
| --- | --- | --- |
| Eigene Bauern sperren beide Sprünge von a1 | `7k/8/8/8/1p1p1p1p/pPpPpPpP/P1P1P1P1/N6K w - - 0 1` | `DRAW_DEAD_POSITION`, auch mit schwarzem Zugrecht und Farbspiegelung |
| Springer b1 kann a3 oder c3 schlagen | `7k/8/8/8/1p1p1p1p/pPpPpPpP/P1P1P1P1/1N5K w - - 0 1` | Der neue Sperrbeweis greift nicht. Ausbruchzüge bleiben legal |
| Beweglicher Bauer, Königsschlag, en passant und Läufer-Ausbruch | Bestehende [W05-Golden-Fixtures](../../tests/test_chess_golden.py) | Bisherige Gegenproben und Kennzeichnung bleiben wirksam |

Ein vom Chess-Regelkern unabhängiger statischer Graph prüfte beide
Zugrechte der ersten Stellung. Die Könige erreichten **448 Zustände und
1.700 Übergänge**, ohne Schach oder Schlag. Die beiden Sprungziele des
Springers sind von unbeweglichen eigenen Bauern besetzt. Der spätere
Schnitt soll ausschließlich diese beweisbare Klasse erfassen, sofern
sämtliche Invarianten über jede legale Folge gelten. Gegenproben sollen
auch negative oder unbestimmte Fälle ohne automatisches Remis prüfen.
Eine Engine-Bewertung ist kein Beweis. Undo/Redo, PGN, Partieabschluss
und historischer Replay bleiben Teil der Qualifikation. PQ13
implementiert keine neue Schachregel.

## Restgates

M2-Pin-Freigabe, Anpassung und eigenständige Host-Qualifikation folgen
in E07B. Das Paketpaar folgt auf den freigegebenen Produktstand.
[Persönliche Bedienabnahme](../handover/HUMAN_ACCEPTANCE_PLAN.md),
Technical Freeze und V.0.5.0-Freigabe bleiben getrennte Entscheidungen.

