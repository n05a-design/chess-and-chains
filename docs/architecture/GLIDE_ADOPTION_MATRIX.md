# E07-B-Übernahmematrix

Maßgeblich ist das [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json). Die Übernahme von Shell 0.27.2 und Bento 0.16.2 steht im [Bericht vom 31.12.2026](../reports/2026-12-31_E07B-checkpoint-0c663925.md). Der frühere Checkpoint 75ec9e4f27811ea0 ist die historische Basis dieser Matrix. Die M2-Übernahme steht im [E07B-Bericht](../reports/2026-12-13_E07B-glide-m2-integration.md), die damalige Übernahme mit Rückweg im [Bericht zu Etappe A](../reports/2026-12-25_E07B-etappe-a-checkpoint-c4f322ae.md). Der Stand der allgemeinen Standards
und die vollständige Quellkennung stehen im [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json).
Die Matrix klassifiziert den untersuchten Bestand. Ein unverändert kopiertes Paketmodul und seine
produktive Verwendung sind getrennte Nachweise. Einzelprüfungen stehen im verlinkten
[E07-B-Bericht](../reports/2026-11-30_E07B-glide-integration.md).

A übernimmt die Komponente unverändert. B verwendet einen Host-Adapter. C parametrisiert einen
gemeinsamen Standard. D fordert eine kanonische Portierung. E kennzeichnet Glide-Fachlogik.
F setzt eine ausdrücklich freigegebene Ausnahme voraus. Der aktuelle Stand enthält keine F-Freigabe.

## Shell-Module

| Herkunft | Klasse | Chess-Bestand | Ziel und Ablösung | Prüfbezug |
| --- | --- | --- | --- | --- |
| [action_picker](../../src/glide_shell/action_picker.py) | A | Befehlsmenü und Suchliste | Weiter produktiv an Menüs | UI-Regression |
| [app_host](../../src/glide_shell/app_host.py) | B | AppHost mit Host-eigenem Aufräumen | AppHost führt registrierte Host-Freigabe nach Speichergate aus | Start, Close und Fehlerprobe |
| [background](../../src/glide_shell/background.py) | B | Thread und Polling für lokale Rätselpakete | TaskQueue löst Paket-Thread und dessen Polling ab. Laufende UCI-Jobs behalten das Fachprotokoll | Paket-GUI und Abbruch |
| [color_roles](../../src/glide_shell/color_roles.py) | B | ThemePalette mit Schach- und UI-Rollen | ThemeProvider übersetzt UI-Rollen für Workspaces und Bento. Übrige Oberflächen schrittweise migrieren | Hell/Dunkel und Kontrast |
| [command_history](../../src/glide_shell/command_history.py) | A | Shell-Verlauf für UI-Bedienung | Bestehende produktive Verwendung. Spielzugverlauf bleibt GameController | Undo-Regression |
| [compat](../../src/glide_shell/compat.py) | A | Altmanifest und manuelle Kontrolle | Bento-Kompatibilität beim Import und in Teilmanifesten | Selbsttest |
| [conformance](../../src/glide_shell/conformance.py) | B | Projekt-Policy und AST-Tests | Rekursiver Host-Scan ergänzt Shell-Prüfung | Konformitätsprüfung |
| [controls](../../src/glide_shell/controls.py) | B | RoundedButton, eigene Tooltips und Filter | ShellButton für Startseite, Software und Workspace. Altdialog-Controls und Suche offen | Bedienung, Fokus, Beschriftung |
| [controls.HeaderCard](../../src/glide_shell/controls.py) | B | Eigene `RoundedSurfaceCard` als Kopfkarte | Seit P1.3 (Shell 0.13.0) trägt `HeaderCard` den Kopfbereich; Logo, Titel und Kopfaktionen bleiben Chess-Inhalt im `identity`-Slot | `test_glide_shell_integration` (Rollen, Radius, Logo-Skalierung) |
| [custom_controls](../../src/glide_shell/custom_controls.py) | A | Bereits genutzte Shell-Primitiven | Weiteranwendung in UI und Framework | Layout und Theme |
| [demo](../../src/glide_shell/demo.py) | A | Shell-Referenzlauf | Als Referenz übernehmen | Shell-Selbsttest |
| [desktop_adapter](../../src/glide_shell/desktop_adapter.py) | A | Plattformmenüs und Tastatur | Weiter produktiv | Plattformprüfungen |
| [modal_session](../../src/glide_shell/modal_session.py) | A | Bestehende zentrale Dialogfabrik | Weiter produktiv einschließlich Software, Systeminformation und Galerie | Escape, Fokus und Modalität |
| [motion](../../src/glide_shell/motion.py) | A | Unterbrechbare Übergänge | Weiter produktiv. Bewegungspräferenz bleibt Host-Einstellung | Animationsregression |
| [redo_history](../../src/glide_shell/redo_history.py) | A | Shell-Modul im Bestand | Für allgemeine lineare Verläufe. Bestehende CommandHistory und Schach-Undo weiter getrennt | Selbsttest |
| [resources](../../src/glide_shell/resources.py) | B | LRU für Figurenbilder | BoundedCache ersetzt lokale LRU. Atlas und Bildgrößen bleiben Host-Vertrag | Figurensets und Tk-Benchmark |
| [runtime_paths](../../src/glide_shell/runtime_paths.py) | B | Storage-Pfade und Profile | Bestehender Adapter bleibt Einstieg. Profilbezogene Schreibsperre bleibt Host-Aufgabe | Isoliertes Profil und Backup |
| [selftest](../../src/glide_shell/selftest.py) | A | Shell-Selbsttest 13 Punkte | Beide Framework-Selbsttests 16 Punkte | Windows und CI |
| [settings_registry](../../src/glide_shell/settings_registry.py) | B | Settings-Dataclass und AppearanceDialog | Darstellung, Typografie und Sprache über Registry. Restliche Gruppen und Controls offen | Einstellungen, Persistenz |
| [showcase](../../src/glide_shell/showcase.py) | B | Kein gemeinsamer Einstieg | Kanonische Shell- und Bento-Einträge unter Komponenten-Galerie | Galerie-Smoke |
| [software_catalog](../../src/glide_shell/software_catalog.py) | B | Eigenes About ohne Ökosystem | Drei Einträge lokal in About-Folgeansicht, Weitere Programme und Systeminformation | Logo, Beschreibungen, Fokus und Klick |
| [spellcheck](../../src/glide_shell/spellcheck.py) | A | Keine gemeinsame Rechtschreibprüfung | Vertrag für Freitext übernehmen. Produktaktivierung setzt Wörterbuch und Rechte voraus | Referenzansicht. Kein Host-Wörterbuch |
| [symbol_picker](../../src/glide_shell/symbol_picker.py) | B | Textauswahl im Stellungseditor | Kanonisches SymbolPicker-Fenster als visuelle Figurenauswahl. Textwahl bleibt als zugänglicher Eingabeweg | Figurenwahl und vorhandene Editor-Regression |
| [symbols](../../src/glide_shell/symbols.py) | B | Branding und Fachzeichen | Lizenzierter Host-Anbieter für die 12 Figuren des aktuellen Sets. Allgemeine Navigationsglyphen offen | Offen |
| [system_appearance](../../src/glide_shell/system_appearance.py) | A | Host-Fallback und Shell-Abfrage | Weiter produktiv | Systemmodus und Plattform |
| [text_fit](../../src/glide_shell/text_fit.py) | A | Host-Schrift und Tinting | Weiter produktiv über vorhandene Provider | Beschriftung und Fokus |
| [window_geometry](../../src/glide_shell/window_geometry.py) | A | Normal- und Kompaktfenster | Weiter produktiv und zusätzliche Mindestgröße für Home | Größen- und Resize-Prüfung |
| [window_lifetime](../../src/glide_shell/window_lifetime.py) | A | AfterScope im Brett und Modalen | Weiter produktiv. Queue und Bento-Kontext an Lebenszeit gebunden | Shutdown und Timer |
| [workspaces](../../src/glide_shell/workspaces.py) | B | Brett und schachbezogene Tab-Leiste | WorkspaceHost für Start/Brett. Fachliche Tab-Leiste, Zustände und Modale bleiben erreichbar | Ansichtswechsel und Spielzustand |

## Bento-Module

| Herkunft | Klasse | Chess-Bestand | Ziel und Ablösung | Prüfbezug |
| --- | --- | --- | --- | --- |
| [card](../../src/glide_bento/card.py) | B | Einzelne lokale Oberflächenkarten | Kanonische Startseiten-Karten und Produktkarten. Migration übriger Oberflächen offen | Breiten, Themes |
| [charts](../../src/glide_bento/charts.py) | B | Fachauswertungen und Listen | Fortschrittsbalken für gelöste von versuchten Rätseln im Dashboard. Bibliothek und Galerie übernommen | Galerie und Selftest |
| [components](../../src/glide_bento/components.py) | B | Kennzahlen im bestehenden Dashboard | BentoMetric für Speicher- und Rätselzahlen der Startseite. Weitere Stellen offen | Künstliches Profil |
| [context](../../src/glide_bento/context.py) | B | ThemePalette und Host-Typografie | BentoContext erhält Farben, Schrift, Buttons und AfterScope | Themewechsel |
| [data](../../src/glide_bento/data.py) | B | Readmodel-DTOs | Formatadapter für weitere Diagramme offen. Kein Ersatz der Fachaggregate | Fachdaten-Gegenproben offen |
| [demo](../../src/glide_bento/demo.py) | A | Keine Bento-Demo | Übernommen als separate Referenz | Selbsttest |
| [gallery](../../src/glide_bento/gallery.py) | B | Noch keine Referenzgalerie | Kanonische Kompositionen im Komponentenmenü | Galerie-Smoke |
| [grid](../../src/glide_bento/grid.py) | B | Lokales Raster in Brett- und Dialogoberflächen | Produktiv in Home und Softwarekatalog | 1/2/3 Spalten |
| [layout](../../src/glide_bento/layout.py) | A | Keine allgemeine Bento-Planung | BentoGrid verwendet denselben Planner | Breakpoints und Span 2 |
| [marketing](../../src/glide_bento/marketing.py) | B | Lokales About-Emblem | `ProductAboutView` (`include_current_in_family=False`), `PortfolioView`, `CatalogLogoProvider` und `ProductCard`. App-Emblem im About bleibt erhalten | Drei Produktidentitäten |
| [selftest](../../src/glide_bento/selftest.py) | A | Kein Bento-Test | 16 Prüfungen ergänzt | Windows und CI |
| [showcase](../../src/glide_bento/showcase.py) | A | Keine gemeinsame Galerie | Kanonische Registry für den Chess-Host | Galerie-Smoke |
| [specs](../../src/glide_bento/specs.py) | A | Fachliche Navigation und Listen | BentoCardSpec mit unterschiedlich gewichteten Aktionen und Kennzahlen | Produktive Größe/Hierarchie |
| [tokens](../../src/glide_bento/tokens.py) | B | Host-Skala und UI-Farben | Geometrie aus Bento-Tokens, Schrift und Farbe über Host-Kontext | Responsive Tests |

## System- und Lieferbestand

| Systemregister / Quelle | Klasse | Chess-Bestand | Ziel und Ablösung | Prüfbezug | Status |
| --- | --- | --- | --- | --- | --- |
| Glide-Seitenliste, Hierarchie, DnD, Einfügeindikatoren | D | Workspaces für Start/Brett, Fachrail für Spielzustände | Portierung siehe unten | Anforderungsprobe | Offen |
| Glide-Einstellungen, SearchField, Toolbar und Dialogkompositionen | D | AppearanceDialog und Registry für sieben UI-Auswahlen | Gemeinsame Szenarien portieren und Altwidgets einzeln ablösen | Kontrast, Tastatur, Persistenz | Teilumfang |
| Ressourcen/Icons außerhalb des freigegebenen Ökosystems | C | Eigene drei Original-Logos, Figurensätze und Marmor | Markenherkunft und Fachgrafiken im Assetregister, Shell-Rollen für generische UI | Assetmanifest | Teilumfang |
| Katalog, Logo-SVG/PNG und Produktmarketing | A | Inhaber-Emblem und lokales About | Sechs unveränderte Checkpoint-Dateien und vollständige Katalogbeschreibungen | SHA-256 und UI | Implementiert |
| Dokumente, P1–P6, B11, B15 und KI-Handbuch | C | Chess-Designvertrag, Fachregeln | Checkgepunktete portable Kopien und gepinnte Verweise auf übrige führende Dokumente | Link- und Ankerprüfung | Teilumfang |
| Skills, Zusammenarbeit und Austauschformat-Pflege | C | Drei Schach-Skills und Shell-Skill | Vier hostbezogene Glide-Skills in beiden Ablagen, Schach-Skills referenzieren Vertrag | Mirror und Referenzen | Teilumfang |
| ci_grundstufe, pruefen, standpruefung | C | CI-Matrix, ci_tests, verify_starter, check_policy | Konformität und Selbsttests in derselben Matrix. Fachliche Prüfungen beibehalten | Lokale Läufe und native CI | Teilumfang |
| gesichert_pruefen, arbeitsstand_sichern, versionswechsel | C | Git-Sicherung, Backups, Versionsmanifest | Checkpoint-Sicherung und Byte-Rollback nachgewiesen. Vollständiger portabler Ablauf offen | Fehlerprobe, Versionsgleichheit | Teilumfang |
| D51, D104–106, D109–110 und Abschlussregel | C | Eigene Governance und Pflegematrix | Verbindlicher Vertrag mit unabhängigen Versionen und 22 Punkten | Manifest/Konformität | Implementiert |
| Source Distribution und Wheel | C | Setuptools mit Shell-Paketdaten | Shell, Bento, Marken und Paketdokumente aufgenommen | Installierter Start und Ressourcen | Implementiert |
| Windows Installer/Portable, macOS App Bundle/DMG, TAR.GZ, Linux | C | Mac App-Skript, Plattformdokumentation | Mac-Skript erfasst beide Pakete. Weitere Lieferwege und Signierung offen | Native Artefakte pro Plattform | Offen |
| GitHub-Workflows und Standards | C | Vorhandene Checks, PR- und Issue-Templates, README | Vorhandene Checks um E07 erweitert. Weitere workflowbezogene Anpassungen offen | Inventar und Plattformmatrix | Teilumfang |
| SHAYE-Release v1.2.1 | C | Release-Strategie, kein lokaler Notes-Generator | Entwurf aus echten Artefakten und Hashes, Projektlogo und More from SHAYE | Release-Defektgegenproben | Implementiert |
| Glide-Aufgaben-, Kalender-, Zeichen- und To-do-Fachfunktionen | E | Eigenständige Schachformate | Nur allgemeine Gestaltung und technische Schnittstellen anwendbar | Importgrenzen | Fachlich getrennt |

## Allgemeine Bausteine im Glide-Systemregister

Diese Zuordnung ergänzt die Tabellen nach den Kennungen des [Glide-Systemregisters V1.103](https://github.com/n05a-design/glide-to-do/blob/93bd1124a8d5e275edbe3d09365154b9ce327049/01_Repository/Glide/src/glide/README.md).
Alle 318 Modul- und Feature-Kennungen des Registers sind in diesen Zeilen erfasst. Die Klassifizierung gilt der jeweiligen Verantwortung. Funktionen im Glide-Anwendungsmodul
M001 sind nach ihren Bausteinen bewertet. Das Modul selbst enthält Aufgaben- und Kalenderlogik.

| Register | Klasse | Chess-Bestand und Ziel | Prüfbezug und Status |
| --- | --- | --- | --- |
| M016, M096–M099, M101–M121, M127–M130, M132, M139–M147, M150–M153 · Verwaltete Shell- und Bento-Module | A/B | Die Modulzeilen oben führen jede Übernahme und jeden Host-Einsatz. Die Paketinitialisierungen M101 und M112 gehören zum verwalteten API-Pin. | Manifestvergleich, Host-API und beide Selbsttests. |
| M002–M005, M095, F142, F146 · Start, Laufzeit, Kompatibilität, Release | C | Eigene CLI und Tk-Preflight, vorhandene Speicherformate, neuer SHAYE-Entwurf. Prozess und Diagnose für Chess parametrisieren. | CLI und Wheel geprüft, native Installationswege offen. |
| M006–M014, M019, M100, F107–F110, F112–F115, F117–F120, F124, F127, F136 · Design, Pfade, Sprache und Icons | C | Shell-Rollen, Hostlokalisierung, Systemmodus, Fenstervertrag und Inhaber-SVGs. Die projektspezifische Typografie und die drei Markenrollen sind Bestandteile der Chess-Identität. | DE/EN, hell/dunkel, Größen und Paketressourcen geprüft. Native DPI- und Screenreader-Abnahme offen. |
| M015, F111, F121 · Backdrop, Verläufe und gemeinsame Scrollflächen | D | Bestehende Theme- und Tk-Scrollflächen bilden den Hostbestand. Öffentliche Backdrop- und Scroll-Kompositionen mit Kontrast- und Resize-Vertrag in Glide klären. | Portierung offen. |
| M017–M018, M020–M025, M124, F011–F019, F156 · Navigation, Interaktion und Render-Retention | D | WorkspaceHost, Brettabschnitt und Aktionseinträge decken Basisnavigation ab. Hierarchie, DnD, Reihenfolge, Wiederanlauf der Ansicht, Selektion und Texteditor-Regeln brauchen eine neutrale Schnittstelle. | Start/Brett, Fokus und bestehende Navigation geprüft. Vollständige Portierung offen. |
| M026–M028, M122, M126, M149, F020, F063–F064, F066–F068, F122, F149–F150, F153, F165–F166 · Startseite, Galerie und Übersichten | B | Produktive Bento-Startseite mit priorisiertem Bot-Hero, read-only Vorschau des `GameController`-Zustands, Trainingsfortschritt und Kennzahlen aus `DashboardView`; vorhandene Analyse-, Bibliotheks-, Studien-, Eröffnungs- und Softwareaktionen. Glide-Listen und Aufgabenaggregate bleiben Modell-Referenz. | Responsive Spalten/Span 2, leere Werte, Engine-Einrichtungsweg, Theme-/Sprachwechsel und Spielzustand geprüft. Visuelle Abnahme in weiteren DPI-Stufen und Screenreader-Abnahme offen. |
| M035–M037, M072–M074, M081, F092, F123, F133–F134 · Referenzen, Indizes, Pfade und Suche | D | SQLite-Fachsuche, PGN/FEN-/Puzzle-Quellen und Direktpfade vorhanden. Neutrale Suche und Ressourcenprüfung mit stabiler fachlicher ID parametrisieren, wenn die Schnittstelle veröffentlicht ist. | Fach- und Datenregression vorhanden. Gemeinsame Suche/Attachment-UI offen. |
| M047, M055–M069, M133–M136, F095, F100, F106, F128–F132, F139, F157 · Zeit, Dateiverträge und Schutz | C | Host nutzt SQLite, atomare JSON-Settings, Prozesssperre, Dateigrenzen und Wiederherstellung. Import, Commitgrenzen und Sicherungen bleiben fachlich. Methoden für Validierung, Fehlerklassifikation und Diagnose übernehmen. | Vorhandene Backup-, Restore-, Migrations- und Schutztests. Parität zu sämtlichen Glide-Pflegewerkzeugen offen. |
| M137–M138, F101–F103, F148, F159–F161 · Agentenfähigkeiten, Austausch und Arbeitskontexte | C | Lokaler Analyse-Coach und native Schachformate bestehen. Glide-Skill liefert Dokumentations-, Abdeckungs- und Validierungsmuster für PGN/FEN und Lernobjekte. | Keine Übernahme von Glide-Aufgaben- oder Kontextformaten. Fachliche Austauschabdeckung und Pflegewerkzeug offen. |
| M087–M088, M091, F137 · Medienkonvertierung, Vorschau und Abbruch | D | Fachrenderer für Brett und Figuren, Tk-Fallback und Cache vorhanden. Portierbare Medienverarbeitung immer mit Größenlimit, Provenienz und Abbruch. | Brett und Figurensets geprüft. Kein produktiver allgemeiner Medieneditor erforderlich. |
| M092–M094, F110, F118, F126 · Accessibility und Fokus | C | Textbrett, Feld-/Figurennamen und Tastaturinteraktion bleiben fachlich. Modale Sitzungen und die Shell-Navigation nutzen gemeinsame Bedienverträge. | Windows-Tastaturtests vorhanden. Native Screenreader-Abnahme offen. |
| M148, F164 · Symbolbibliothek | B | Stellungseditor nutzt Shell SymbolPicker und den lizenzierten Anbieter des aktiven Figurensatzes. | Visueller Picker, Originalbild und Textauswahl geprüft. Produktweite gemeinsame Symbolsammlung offen. |
| F007–F010, F093, F116, F135, F138, F162–F163 · Befehle, Verlauf, Lebensdauer, Cache und Ökosystem | B | Shell-Module bedienen Produktmenüs, Lebensdauer, Katalog, allgemeine UI-Aktionen und Ressourcen. Spielzugverlauf und Wiederanlauf bleiben bei GameController und Datenmodell. | Windows-GUI und Framework-Selbsttests. |
| F140–F145, F147 · QA, Lieferstand, Provenienz und Governance | C | Bestehende CI-Matrix und Fachtests um E07-Abnahme ergänzt. Versionen, Verträge und Wartung führen die Single Sources of Truth weiter. | Lokale Nachweise. Plattformübergreifende Vollprüfung und Lieferfreigabe offen. |
| M001, M029–M034, M038–M046, M048–M054, M070–M071, M075–M080, M082–M086, M089–M090, M123, M131 · Aufgaben, Kalender, Zeichnen, Notizseiten und produktspezifischer Austausch | E | Aufgabentypen, Kalenderintegration, Notizverknüpfungen, Pixelwerkstatt und Blatt-Import sind Glides Fachlogik. Vergleichbare technische Anteile stehen in den übrigen Zeilen. | Importgrenzen. Keine Ablösung der Schachobjekte durch Glide-Formate. |
| F001–F006, F021–F062, F065, F069–F091, F094, F096–F099, F104–F105, F125, F151–F152, F154–F155, F158 · Glide-Produktfeatures | E | Glides Begriffe, Planung, Aufgabenerfassung, Pinnwand- und Pixelobjekte bleiben im Glide-Produkt. Responsive Bedienung, Navigation und Datenprovenienz werden anhand der allgemeinen Verträge beurteilt. | Keine Aufgaben-Fixtures oder Glide-Produktimporte. |

## Kanonische Portierungsanforderungen

Diese Anforderungen stammen aus Chess & Chains auf Snapshot 75ec9e4f27811ea0. Sie sind lokal
für Glide dokumentiert.

1. **Hierarchische Seitenliste.** Der vorhandene Shell WorkspaceHost stellt eine flache,
   gruppierbare Navigation mit beibehaltenen Views bereit. Die allgemeine Glide-Seitenliste soll
   ein öffentliches Modell mit stabilen IDs, Parent-ID, Titel, Symbolkennung, Auswahl, Ein- und
   Ausklappzustand und Reihenfolge erhalten. Host-Callbacks entscheiden über Sichtbarkeit,
   mögliche Ziele und Persistenz. Erforderlich sind Kontextmenü, Einfügeindikator, tastaturbasierte
   Umsortierung, Scrollpositionswiederherstellung und Abbruch einer Ziehoperation beim
   Fensterwechsel. Abnahme unter Windows, macOS und Linux mit Tastatur, Maus und Trackpad.
   Schachuhren, Studienzustände und Laufzeitjobs dürfen beim Ansichtswechsel weiter bestehen.
2. **Portable Einstellungs-Komposition.** SettingsRegistry liefert typisierte Daten und Gruppen.
   Benötigt wird eine gemeinsame Tk-Oberfläche mit sprachabhängigen Labels, Fontwahl, Preview,
   Commit- und Abbruch-Callbacks, Bindung an Host-Validierung und Fokus bei fehlgeschlagenem
   Speichern. Identische Daten bleiben während der Vorschau im Host. Abnahme mit großer
   Schrift, Escape, Tab, Hell/Dunkel und fehlgeschlagenem Speichern in einem künstlichen Profil.
3. **Atomare Erst- und Wiederübernahme.** Vor dem ersten Dateischreiben beide Pakete validieren
   und Pfade rekursiv auf Symlinks/Junctions prüfen. Bei einem Bento-Schreibfehler nach der Shell-
   Übernahme beide Paketbäume als Transaktion zurückführen. Abnahme per injiziertem Fehler vor
   dem Bento-Manifest, danach vollständiger SHA-256-Vergleich und Start des alten Hosts. Eine
   unbekannte Bento-Kopie muss weiterhin erhalten bleiben. Der korrigierte Mechanismus braucht
   einen gemeinsamen, ausdrücklich freigegebenen Checkpoint für Folgeprojekte.
4. **Symbolanbieter und Fachrollen.** Das Shell-Symbolsystem soll allgemeine Navigation und
   Bedienelemente übernehmen. Schachfiguren bleiben unter eigener Provenienz und eigener
   Größeneinheit. Erforderlich ist ein stabiler Host-Anbieter für fachliche Symbole mit
   Lizenzmetadaten, Textalternative und DPI-Anpassung. Abnahme umfasst alte gespeicherte IDs
   und Fallback bei nicht verfügbarer Darstellung.
5. **HeaderCard folgt wachsendem Inhalt nicht (Shell 0.13.0, P1.3).** `HeaderCard._layout`
   setzt die Höhe des Body-Fensters fest. Wächst danach die angeforderte Höhe verschachtelter
   Inhalte (Schriftskala, Logo), erhält die Karte kein `<Configure>` und bleibt zu niedrig.
   Chess & Chains gleicht das hostseitig mit `update_idletasks()` und `schedule_layout()` nach
   Darstellungswechseln aus. Vorschlag: Die Shell beobachtet die angeforderte Höhe der Slots
   (z. B. über `<Configure>` des Bodys ohne feste Fensterhöhe oder eine Prüfung nach
   Geometrieweitergabe). Abnahme: Schriftskala klein → mittel → groß ohne Beschnitt, Hell/Dunkel.

