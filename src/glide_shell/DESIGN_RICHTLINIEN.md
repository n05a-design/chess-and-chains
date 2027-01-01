# Portabler Designvertrag für Folgeprojekte der Glide Shell

Stand 01.01.2027 · Glide 1.4.5 · Glide Shell 0.27.2 · Lizenz MPL-2.0

Dieses Dokument definiert den verbindlichen, transportablen Gestaltungs- und Interaktionsvertrag für alle Anwendungen, die die **Glide Shell** als UI-Fundament einsetzen. Es ist offline-fähig und unabhängig vom Glide-Hauptrepository nutzbar.

---

Für gefüllte Aktionen auf ausdrücklich farbigen Karten liefert `color_roles.card_action_colors()` Farben für Ruhe, Hover, Drücken, Text und Fokus. `ShellButton` nutzt die Regel für `primary` und `secondary`, sobald eine nächstgelegene Bento-Karte eine Akzentfläche meldet oder der Host die Rolle `action_surface` übergibt. Eine neutrale Bento-Karte beendet eine geerbte Fläche.

## 1. Universelle Gestaltungsgrundsätze P1–P6

Jedes Projekt, das auf der Glide Shell aufbaut, wendet die sechs fundamentalen Gestaltungsprinzipien an:

| Grundsatz | Bedeutung für die Oberfläche | Konkrete Richtlinie |
|---|---|---|
| **P1 Funktioniert selbstverständlich** | Die naheliegende Handlung führt ohne Hinweistexte zum Ziel. Systemkonventionen (Hell/Dunkel, Escape zum Schließen, Tab zur Navigation, Standardkürzel) werden gewahrt. | Keine überflüssigen Erklärtexte für Standard-Aktionen. |
| **P2 Form folgt Funktion** | Farbe kennzeichnet Rolle, Größe drückt Wichtigkeit aus, Position zeigt Zusammengehörigkeit. Keine rein dekorativen Elemente im Standard. | Visuelle Hierarchie statt Schmuckelementen. |
| **P3 Keine Funktion doppelt** | Für jede Absicht existiert genau ein primärer interaktiver Weg. Menüleiste, Tastaturkürzel und Befehlsauswahl spiegeln denselben Weg. | Redundante Parallelsteuerungen vermeiden. |
| **P4 Kein Platz verschwenden** | Inhalt hat stets Vorrang vor der Bedienoberfläche. Feste Werkzeug- und Kopfleisten bleiben kompakt und einzeilig. | Maximale Nutzfläche für Arbeitsinhalte. |
| **P5 Nur das Wesentliche** | Der Standardzustand zeigt die für den aktuellen Kontext notwendigen Informationen. | Fortgeschrittene Aktionen nach Bedarf einblenden oder in Menüs führen. |
| **P6 Geringe Komplexität** | Stabile, verständliche Begriffe und logische visuelle Gruppen. | Wiedererkennbare Muster über alle Fenster hinweg. |

---

## 2. Verbindliche Einzelvorgaben für Oberflächen

### B15 – Bedienelemente schützen (Button-Schutz)
- **Regel:** Jeder interaktive Button und jedes Steuerelement muss in den vorgesehenen Fenstergrößen vollständig sichtbar, lesbar und erreichbar bleiben.
- **Konsequenz:** Texte, Hinweisfelder, Statusmeldungen oder Bilder dürfen Bedienflächen weder überdecken noch abschneiden. Reicht der Platz nicht aus, müssen Layout, Umbruch oder Scrollbereich dynamisch reagieren.
- **Mindestgröße:** Haupt- und Dialogfenster sind über `window_geometry.clamp` auf ergonomische Mindestmaße begrenzt.

### B11 – Informationshierarchie vor starrer Metadatenbreite
- **Regel:** Primäre Inhaltsinformationen (z. B. Titel, Arbeitsinhalte) haben stets Vorrang vor nachrangigen Metadaten (z. B. Zeitstempel, Tags, IDs).
- **Konsequenz:** Metadaten beanspruchen nur so viel Breite wie ihr tatsächlicher Inhalt. Bei Platzmangel weichen Metadaten oder werden ausgeblendet; primäre Titel werden mit `text_fit.clip` oder `text_fit.fit` ergonomisch gekürzt, nicht blind abgeschnitten.

### B01 / B16 – Unmittelbare Rückmeldung
- **Regel:** Jede Interaktion (Klick, Tastendruck, Scrollen) erfordert eine sofortige Rückmeldung im selben Tk-Ereigniszyklus.
- **Konsequenz:** Keine blockierenden Schlafzeiten (`time.sleep`) im UI-Thread. Längere Operationen entkoppeln oder asynchron ausführen.

### B03 – Ergonomische Bewegung & Übergänge
- **Regel:** Visuelle Übergänge (Animationen, Statuswechsel) dauern höchstens 150 ms und unterstützen das Begreifen der Zustandsänderung.
- **Konsequenz:** Übergänge sind über `motion.Transitions` jederzeit unterbrechbar (schnelles Wiederholen bricht Vorläufer sauber ab) und respektieren Benutzereinstellungen für reduzierte Bewegung.

### B10 / B12 / B14 – Semantische Symbole
- **Regel:** Symbole tragen eine eindeutige, feste Bedeutung (z. B. ◂/▸ zum Blättern, ▸/▾ zum Aufklappen).
- **Konsequenz:** Standard-Unicode-Symbole oder konsistente Systemglyphen verwenden. Keine mehrdeutigen oder rein dekorativen Piktogramme.

### D115 – Left-aligned text and shared spacing

Regular UI text is left-aligned with consistent leading text axes within related groups. Shared components use the same semantic spacing reference values in every host and theme. Apply logical-unit scaling once. Preserve D112 HeaderCard padding and content gap and D113 sidebar geometry. Functional board and chart coordinates, native OS elements, user-formatted documents and right-aligned numeric comparison columns retain their documented roles. Geometric centering of windows, logos and icon-only elements is permitted. Shell remains independent of Bento. These D115 reference values are normative for shared components. Themes and host adapters preserve them.

| Semantic spacing role | Logical UI units |
|---|---:|
| Header icon-to-text gap, `header_icon_gap` | 6 |
| Compact gap, header gap and footer gap, `gap_compact`, `header_gap`, `footer_gap` | 8 |
| Header and toolbar surface to content card, `CONTENT_TOOLBAR_GAP` (D112) | 10 |
| Default gap, `gap_default` | 12 |
| Relaxed gap and grid margin, `gap_relaxed`, `grid_margin` | 16 |
| Regular cards and HeaderCard (including its compact layout), `card_padding_x/y` | 18 × 15 |
| Explicitly compact content cards, `card_compact_padding_x/y` | 12 × 10 |

D112 padding is applied once, with a single 10-unit gap to the content card. D113 sidebar measurements retain their own roles. A responsive variant has its own documented role. The table records the agreed contract. The runtime token source and further roles are decided in M3.

### D115 – Architecture decision on the token source (owner decision 19 Dec 2026)

Variant A is binding: Glide Shell owns the neutral, Tk-free design contract `glide_shell/design_contract.py` as the canonical source of the roles products share (spacing, insets, type, component metrics, icon size, radii, borders, scaling rules, a reasoned exclusion list). Bento projects the roles onto its token names through `glide_bento/design_projection.py`. Limits: the Shell imports no Bento; the contract imports only the standard library, creates no widgets and knows no Glide domain logic or user data; there is no third separately distributed component and no competing definition of a role (drift test T409). Introducing the contract changes no surface by itself: hosts adopt roles explicitly, view by view, with before/after measurement. Zero spacings, canvas and board coordinates, native platform geometry and computed widths stay outside the contract.

### Kontrast & Typografie (WCAG 2.2 AA)
- **Mindestkontrast:** Normaler Text muss ein Kontrastverhältnis von mindestens 4,5:1 zum Hintergrund aufweisen; große Schriften (ab 18 pt bzw. 14 pt fett) mindestens 3:1.
- **Farbunabhängigkeit:** Informationen dürfen nicht ausschließlich über Farbnuancen transportiert werden; stets Form, Text oder Symbole zur Verstärkung einsetzen.

### Fokus & Tastaturbedienbarkeit
- **Vollständigkeit:** Alle interaktiven Elemente müssen über die Tastatur (Tab, Shift+Tab, Pfeiltasten, Enter, Leertaste) bedienbar sein.
- **Sichtbarkeit:** Fokussierte Elemente zeigen einen deutlich wahrnehmbaren Fokusindikator.
- **Abbruch:** Modale Dialoge und temporäre Ansichten lassen sich jederzeit mit Escape schließen.

---

## 3. Technischer Schnittstellenvertrag der Shell

Die Glide Shell stellt neutrale Mechanismen bereit, die der Host mit seinen spezifischen Werten versorgt:

| Schnittstelle | Modul | Zweck & Nutzung durch den Host |
|---|---|---|
| `set_font_provider(fn)` | `custom_controls` | Registriert Host-Schriftauflösung `fn(size, *styles) -> tkFont`. |
| `set_ink_provider(fn)` | `custom_controls` | Registriert Host-Metrikrechner für genaue Textpositionierung und optische Mitte. |
| `set_backdrop_painter(fn)` | `custom_controls` | Registriert Zeichenfunktion für themenabhängige Hintergründe auf Canvas-Widgets. |
| `system_appearance.resolve` | `system_appearance` | Löst ein Farbwörterbuch `{"light": {...}, "dark": {...}}` systemkonform auf. |
| `primary_shortcuts` | `app_host` | Liefert plattformkonforme Kürzel (macOS Cmd vs. Windows/Linux Strg). |
| `bind_shortcuts` | `app_host` | Bindet eine Liste von Kürzeln an ein Fenster. |
| `install_close` | `app_host` | Richtet sauberes Fensterschließen und macOS-Quit-Handler ein. |
| `create_dialog` / `run_modal` | `modal_session` | Einheitliche, sichere Modalsitzungen mit Fokusspeicher und -rückgabe. |
| `Transitions` | `motion` | Verwaltete, unterbrechbare UI-Übergänge im Lebenszyklus eines Widgets (`AfterScope`). |
| `CommandHistory` | `command_history` | Universelle Undo/Redo-Verwaltung für Befehlsobjekte oder Zustandsschnappschüsse. |
| `clamp` / `format_geometry` | `window_geometry` | Begrenzt Fenstermaße auf Bildschirmgrenzen und Mindestgrößen. |
| `require_shell` / `compatible` | `compat` | Verbraucher (Bento, Hosts) prüfen beim Import ihre Shell-Mindestversion (seit 0.7.0). |
| `check_project` | `conformance` | Prüft Schichten, öffentliche Module, Zyklen und Versionen eines Hosts (seit 0.7.0). |
| `misspelled` / `LayeredChecker` | `spellcheck` | Rechtschreibvertrag: Host liefert Engine und Wörterbuch, markiert Befunde mit eigener Farbe (seit 0.8.0). |
| `ShowcaseRegistry` / `shell_entries` | `showcase` | Galerie-Register: jede allgemeine Komponente mit Builder, Zuständen und Einsatzort (seit 0.7.0). |
| `ThemeProvider` / `validate` / `with_accent` | `color_roles` | Farbrollen (14 Kernrollen im Glide-Vokabular), neutrale Hell-/Dunkelthemen, eigene Markenfarbe, WCAG-2.2-AA-Prüfung, Benachrichtigung bei Themenwechsel (seit 0.10.0). |
| `SettingsRegistry` / `shell_settings` | `settings_registry` | Einstellungen beschreiben, prüfen, gruppieren; Speicherformat bleibt beim Host (seit 0.10.0). Kategorien, Karten, Entwurf, Navigation und Suche seit 0.16.0 (D114); Oberfläche `glide_bento.settings_view.SettingsView`. |
| `ShellButton` / `SearchField` / `Tooltip` / `Toolbar` | `controls` | Allgemeine Knöpfe (feste Größen 28/34/42 px, sichtbarer Fokus), Suchfeld, Tooltip, gruppierte Werkzeugleiste mit Umbruch (seit 0.10.0). |
| `HeaderCard` | `controls` | Gemeinsame, neutrale Kartenfläche mit Slots für Identität, vorhandene Kompaktidentität und optionale Werkzeuge; dynamische Höhe, semantische Karten-/Konturrollen, Host-Geometrie und Inhalte (seit 0.13.0). |
| `WorkspaceHost` / `Workspace` | `workspaces` | Arbeitsbereiche des Hosts mit Navigation, Statuszeile, Kürzeln, langlebiger optionaler `navigation_factory` (seit 0.20.0) und Abbau; kein Datenmodell (seit 0.10.0). |
| `add_shutdown` / `shutdown` | `app_host` | Geordnetes Beenden: Aufräumschritte rückwärts, danach Zeitgeber und Fenster (seit 0.10.0). |
| `load_ecosystem` / `AppInfo` / `system_info` | `software_catalog` | Produktkatalog des Ökosystems und Laufzeitangaben für „Über“ und „Weitere Programme“; nur bekannte Angaben, keine Netzabfrage, Links nur über den Host-Öffner (seit 0.11.0). |
| `SymbolRegistry` / `SymbolPicker` | `symbols`, `symbol_picker` | Gemeinsame Symbolauswahl; fachliche Sammlungen (Notation, Figuren, Pixelzeichnungen) kommen als Anbieter des Hosts; SVG/PNG sind nicht vertrauenswürdige Eingaben (seit 0.11.0). |
| `BoundedCache` / `TaskQueue` | `resources`, `background` | Begrenzte Caches nur für abgeleitete Daten; Hintergrundarbeit mit Zustellung im Tk-Thread und Ende mit dem Besitzer (seit 0.11.0). |

---

## 4. Gestaltungsfreiheit des Hosts (Produktspezifische Grenzen)

Folgende Bereiche gehören ausdrücklich zur **Domäne des Host-Projekts** und werden **nicht** aus Glide übernommen:
1. **Markenidentität:** Produktname, Logo, Anwendungs-Icon, Markenzeichen und produktspezifische Farbtöne (z. B. Glides Violett `#9E4AC8`).
2. **Maskottchen & spielerische Elemente:** Charaktere, Maskottchen (z. B. Gismo) oder themenfremde Illustrationen.
3. **Fachlayouts:** Spezifische Inhaltsanordnungen wie Kanban-Boards, Kachel-Dashboards, Notizeditoren oder Tabellenraster.
4. **Fachbegriffe & Lokalisierung:** Anwendungsfachsprache, Fachkataloge und Übersetzungen.

---

## 5. Shell-First-Vertrag (D105, D106)

Die Glide Shell ist das verbindliche technische und gestalterische Fundament jeder Anwendung, die auf ihr aufbaut (Glide, STEPS, Chess & Chains und künftige Desktopanwendungen). Die Fachanwendung entsteht in dieser Architektur; ein eigenes allgemeines UI-System daneben ist nicht vorgesehen.

### 5.1 Abhängigkeiten

| Richtung | Zulässig | Prüfung |
|---|---|---|
| Fachanwendung → Glide Shell | nur öffentliche Module aus `glide_shell.__all__` | `python -m glide_shell.conformance <Quellordner>` (Regel `public-api`) |
| Fachanwendung → Glide Bento | öffentliche Exporte aus `glide_bento.__all__` | Import, Selbsttest |
| Glide Bento → Glide Shell | öffentliche Shell-Module; `SHELL_MIN_VERSION` muss passen | Regeln `bento-imports`, `versions`; Abbruch mit `ShellVersionError` beim Import |
| Glide Shell → Standardbibliothek, `tkinter` | ja | Regel `shell-imports` |
| Shell → Bento oder Fachlogik, Bento → Fachlogik, Zyklen | **nie** | Regeln `shell-imports`, `bento-imports`, `cycles` |

Ein natives Tk-Widget in der Fachanwendung ist kein Verstoß. Entscheidend ist, ob es allgemeine Framework-Arbeit leistet, also in die Shell oder nach Bento gehört, oder fachspezifisch ist.

### 5.2 Entscheidungsreihenfolge für Entwicklungsagenten

1. Verbindliche Anforderung des Nutzers bzw. Inhabers.
2. Aktuelle Architekturentscheidungen des Projekts.
3. Shell- und Bento-Verträge (dieses Dokument, [Bento-Designvertrag](../glide_bento/BENTO_DESIGN_CONTRACT.md), Anleitungen im Paket).
4. Gemeinsames Designsystem: P1–P6, Abschnitte 2 und 3 dieses Dokuments.
5. Vorhandene Komponenten: Bausteintabelle im [README](README.de.md), Galerie-Register `glide_shell.showcase` und `glide_bento.showcase`.
6. Fachspezifische Projektregeln.
7. Begründete projektspezifische Ausnahme nach 5.5.
8. Neuentwicklung nur bei tatsächlichem Bedarf, und zuerst als allgemeine Framework-Erweiterung, wenn mehrere Anwendungen sie brauchen.

Fragen wie „Wie sieht ein Knopf aus?“, „Wie baue ich einen Dialog?“, „Wie reagiert eine Komponente auf die Themenfarbe?“ oder „Wie starte ich die Anwendung?“ beantwortet zuerst dieser Vertrag mit den Shell-Bausteinen. Ein eigener allgemeiner Entwurf ist nicht der Standard.

### 5.3 Gemeinsame Grundsätze

| Grundsatz | Bedeutung | Bestehende Regel |
|---|---|---|
| Shell First | Das Framework ist der Ausgangspunkt jeder allgemeinen Lösung | D86, D95, D105 |
| Glide as Showcase | Jede freigegebene allgemeine Komponente ist in Glide erreichbar und vorführbar | D105, Galerie in Glide |
| Reuse Before Creation | Vor jeder neuen Komponente prüfen, ob ein Baustein existiert | P3, Abschnitt 5.2 |
| Visual Consistency | Vergleichbare Komponenten haben gleiche Maße, Zustände und Interaktionen | P2, B10/B12/B14 |
| Pixel Precision | Abweichungen in Geometrie und Flucht werden an der Ursache behoben | B02, B05, B07–B09 |
| Direct Interaction | Arbeit beginnt unmittelbar, etwa mit direkter Eingabe in der Liste | P1, D105 |
| Feature Discoverability | Kernfunktionen sind sichtbar und verständlich erreichbar | P1, P5, B06 |
| Contextual Tools | Werkzeuge stehen gruppiert dort, wo sie wirken | P4, D61 |
| Predictable Drag & Drop | Die Ablagestelle ist vor der Mutation sichtbar | B01/B16 |
| Multiple Views, One Data Model | Ansichten teilen Objekte und Identitäten | P3, P6 |
| User-Controlled Workspace | Nutzer bestimmen Organisation, Sichtbarkeit und Navigation | P5 |
| Data Safety First | Integrität und Wiederherstellbarkeit haben Vorrang | D105 |
| Functional Completion | Fertig heißt erreichbar, nutzbar und geprüft | D105 |
| Versioned Evolution | Weiterentwickelte Bausteine erhalten eine neue Version | D104 |

### 5.4 Individualisierung

Über Schnittstellen und Werte des Hosts frei wählbar: Anwendungsname, Logo, App-Icon, Markenfarbe, fachliche Inhalte, Arbeitsbereiche, Visualisierungen und Navigationsinhalte (Abschnitt 4). Farben kommen als Rollenwörterbuch, Schriften über `set_font_provider`, Bento-Werte über `BentoContext.for_host`. Ändert sich die Themenfarbe, baut der Host mit dem neuen Rollenwörterbuch neu auf oder ruft `refresh_from_host`/`update_theme`; eine Komponente liest Farben nie aus eigenen Konstanten.

### 5.5 Ausnahmen

Eine Abweichung vom gemeinsamen Standard braucht einen Eintrag im Projekt mit: betroffenem Bereich, konkreter Anforderung, Begründung, geprüften vorhandenen Alternativen, technischen und Wartungsfolgen, Geltungsbereich und Prüfstatus. Profitieren mehrere Anwendungen davon, wird daraus eine Framework-Erweiterung statt einer Ausnahme.

### HeaderCard (Shell 0.13.0)

`glide_shell.controls.HeaderCard(master, roles, radius, padding_x, padding_y)` stellt die gemeinsame strukturelle Fläche für eine Host-Kopfzeile und deren bereits vorhandene Such-/Werkzeugzeile bereit. Der Host belegt `identity`, optional `compact` und optional `tools`; nicht verwendete Slots nehmen keinen Platz ein. `set_theme(roles)` aktualisiert die semantischen Flächenrollen. Radius, Innenabstände, Titel, Logo, Aktionen und Inhalte bleiben Host-Verantwortung.

Die Shell besitzt weder Bento-Komponenten noch Produktlogik. Eine Bento-Karte ist keine Voraussetzung für die Kopfkarte und wird nicht in sie eingebettet. Hosts richten die Außenkanten bündig an ihrem Inhaltsbereich aus und halten den bestehenden Inhalt-Werkzeug-Abstand ein. Für Glide verwendet der Host denselben globalen Karten-Innenabstand wie für seine Bento-Inhaltskacheln (`HOME_CARD_PAD_X/Y`: 18 × 15 px), auch im Kompaktslot; allgemeine Hosts leiten beide Werte aus ihren gemeinsamen Karten-Tokens ab, statt eigene Kopf-Innenränder einzuführen. Alle Überschrift-Widgets im Kopf übernehmen die semantische Kartenfläche ihrer Träger, auch nach einem Laufzeit-Themenwechsel; die Host-Fensterfläche darf nicht hinter einem Text-Widget sichtbar werden. Responsive Organisation und Fokus-/Theme-Verhalten bleiben in der Shell; die Host-Anwendung entscheidet, welche vorhandenen Inhalte sichtbar sind. Im Kompaktmodus belegt der Host den Kompaktslot der bestehenden einzeiligen Struktur; `HeaderCard` erzeugt keine zusätzliche Zeile.

Abnahme umfasst Themewechsel, dynamisches Ein-/Ausblenden vorhandener Zeilen, mindestens breite und schmale Größen, Tastatur-/Fokuszugänglichkeit, Fluchten mit dem Inhaltsbereich, keine Restflächen sowie Erhalt der Host-Such- und Aktionssemantik. Das komponentenspezifische Glide-Verhalten und dessen Messwerte stehen im [D112-Entscheidungsnachweis](../../../docs/ARBEITSRICHTUNG.md#d112--unified-header-card-inhaberauftrag-04122026); portable Implementierungs- und Plattformstände stehen im [Systemregister und QA-Bericht](../../../src/glide/README.md#framework-komponenten-und-showcase-abdeckung).

### Globaler Außenfluchtenvertrag und Scrollbar-Viewport-Vertrag (30.12.2026)

- **Gemeinsame Außenfluchten (Sollwert `0` logische Einheiten Versatz):** Die sichtbaren Außenkanten der `HeaderCard` definieren die globale Bezugsfläche. Bei sichtbarer Navigation bilden Navigation und Content gemeinsam die vorgesehene Gesamtbreite (linke Navigationskante fluchtet links, rechte Content-Kartenkante fluchtet rechts mit der `HeaderCard`); bei ausgeblendeter Navigation nutzt der Hauptinhalt die vollständige vorgesehene Breite. Globale Footer-Flächen folgen denselben Außenfluchten. Native Rundungseffekte werden gesondert nachvollziehbar dokumentiert; pauschale Toleranzerhöhungen und willkürliche optische Kompensationen sind unzulässig.
- **Zehn verbindliche Viewport-Größen:** Globale Host-Breite, Workspace-Margin, BentoGrid-Margin, Karteninnenabstand, Canvas-Border (`borderwidth`), `highlightthickness`, tatsächliche Viewport-Breite, eingebettete Content-Breite, Scrollbar-Gutter sowie physische vs. logische Koordinaten werden sauber getrennt. Eine bereits reservierte äußere Abstandsspur darf nicht mehrfach von der Inhaltsbreite abgezogen werden.
- **Scrollbar-Gutter-Schnittstelle:** `ThemedAutoScrollbar.place_in_margin` und `margin_scrollbar_geometry` platzieren Scrollbars in der vorhandenen äußeren Abstandsspur, sodass `0 px` Layoutsprung bei wechselndem Scrollbedarf, ausreichende Klick-/Ziehflächen, keine Kartenüberlagerung, kein horizontales Clipping sowie Tastatur-, Mausrad- und Trackpad-Bedienbarkeit gewahrt bleiben.
- **Leere Container:** Leere `WorkspaceHost.actionbar`-Leisten und leere Kompatibilitätsrahmen beanspruchen `0 px` Höhe.

### Globales dimensionales Designsystem (D125, Shell 0.27.1)

- **Kanonischer Vertrag:** `glide_shell.design_contract` (`DESIGN_CONTRACT_VERSION = 2`) definiert die verbindlichen Rollen für Abstände (`space.*`, `inset.*`), Typografie (`type.*`), Zeilenhöhen (`row.compact` `28`, `row.navigation` `30`, `row.standard` `34`, `row.task` `36`, `row.table` `38`, `row.expanded` `48`), Bedienflächen (`control.*`, `chrome.*`, `surface.*`), Breiten (`width.*`) und Breakpoints (`breakpoint.*`).
- **Verbindliche Zeilenhöhenberechnung:** `design_contract.row_height(role_name, *, linespace=0, icon_height=0, padding_y=None, focus_width=None)` berechnet `max(Rollen-Mindesthöhe, max(linespace, icon_height) + 2*padding_y + 2*focus_width)`. Zeilen dürfen Text, Symbole und Fokusrahmen niemals abschneiden und wachsen bei größerer Schrift/DPI automatisch.
- **Skalierung & Übertragbarkeit:** Hosts und Consumer übernehmen Rollen direkt über `design_contract` bzw. `glide_bento.design_projection`, unterscheiden strikt zwischen `geometry`, `font` und `fixed` und prüfen gerenderte Geometrie sowie negative Regressionen.

### Gemeinsame Karten- und Seitenleistenflächen (FW01–FW07, Entwicklungskandidat)

Die Shell stellt `custom_controls.card_surface_geometry` und `update_card_surface` als fachlogikfreie gemeinsame Geometrie bereit. Konturen bleiben innerhalb der Zeichenfläche; Radius 0 bleibt eckig, größere Radien werden auf die tatsächliche Fläche begrenzt. Ein optionaler `card_shadow`-Farbwert des Hosts aktiviert eine um 2 px versetzte Silhouette innerhalb der Fläche; ohne diese Rolle bleibt die Oberfläche flach. Keine Unschärfe, kein zusätzlicher Außenrand, keine erzwungene Schattenfarbe. Bento kann dieselbe Geometrie verwenden, ohne eine Rückabhängigkeit der Shell zu erzeugen.

`HeaderCard` erhält den optionalen Schlüsselwortparameter `border_width=1`. `SidebarSurface(master, *, background, fill, outline, radius=12, width=200, shadow=None, border_width=1, minimum_pad_y=2)` trägt echte Kindwidgets auf einer abgerundeten Fläche; `set_radius` und `set_surface` aktualisieren ihre Darstellung. `WorkspaceHost` erhält `sidebar_radius=12` und `sidebar_minimum_pad_y=2` als optionale Schlüsselwortargumente. `set_sidebar_radius(radius)` bindet den aktuellen Host-Radius ohne Aufbau einer neuen Navigation. Expanded, Compact, Hidden, Scroll-Routing und fester Einstellungsfuß bleiben erhalten. Die Fußtrennlinie liegt oberhalb der Einstellungsaktion.

`ShellButton` ergänzt `text_anchor="center"` und `text_inset=10` als optionale Schlüsselwortargumente. Mit `text_anchor="w"` werden Navigationsbeschriftungen linksbündig und bei Platzmangel visuell gekürzt; der vollständige logische Text bleibt erhalten und ist in der Navigation per Tooltip erreichbar. Symbolknöpfe bleiben zentriert. Der Tastaturfokus wird vollständig innerhalb der Zeichenfläche gezeichnet und bei Bedarf kontrastabhängig angepasst. Bestehende Aufrufe, Zustände und Aktionen bleiben kompatibel.

Dieser Abschnitt dokumentiert den lokalen Kandidaten, keine Freigabe für einen neuen Framework-Pin. Versions-, Galerie-/Systemregisterpflege und plattformübergreifende Freigabe folgen dem bestehenden D104-Vertrag.

### Einstellungen (Shell 0.16.0, Bento 0.6.0, D114)

Verbindlich für jede Glide-Anwendung. Die Einstellungen sind eine kategorisierte Oberfläche, keine lange Einzelseite. Die Shell beschreibt (`settings_registry`), Bento zeigt (`glide_bento.settings_view.SettingsView`), der Host registriert nur seine tatsächlichen Einstellungen und speichert selbst.

- **Anatomie:** Kopfzeile (Titel, lokale Suche, Status ungespeicherter Änderungen) · Kategorienavigation links, Hauptblock oben, unterer Block (Lizenz und Premium, Über diese App, Weitere Projekte) fest am unteren Rand und immer erreichbar · Inhaltsbereich mit Kategorietitel, Kurzbeschreibung und einer Bento-Karte je Gruppe · Aktionsleiste (Schließen links; Standard wiederherstellen, Verwerfen, Speichern rechts).
- **Zielmodell:** `general`, `appearance`, `interaction`, `accessibility`, `app`, `data`, `privacy`, `license`, `about`, `ecosystem` (`STANDARD_CATEGORIES`, Texte DE/EN in `SETTINGS_TEXTS.json`). Kategorien ohne Einstellung oder Host-Seite erscheinen nicht. Produktkategorien registriert der Host mit eigener ID und Reihenfolge; Fachlogik bleibt im Host.
- **Wechsel:** Nur der Inhaltsbereich wird neu aufgebaut; Navigation, Kopf und Aktionsleiste bleiben stehen. Kein zusätzlicher Dialog. Pfeil hoch/runter, Pos1/Ende wechseln mit Umlauf; Return/Leertaste wählen.
- **Speichern:** Änderungen liegen im `SettingsDraft` und überleben Kategoriewechsel; ein Punkt am Kategorienamen zeigt ungespeicherte Änderungen. Nur „Speichern“ übergibt an den Host; ein Speicherfehler lässt alle Eingaben stehen. „Standard wiederherstellen“ wirkt auf die aktive Kategorie und erst mit Speichern. Ungültige Eingaben stehen direkt unter dem Feld, ohne technischen Schlüssel.
- **Karten:** eine klar abgegrenzte Gruppe je Karte, keine verschachtelten Rahmen, Beschreibung kurz und unter dem Feld; eine Spalte bei schmalem, zwei bis drei bei breitem Inhalt; Inhalt scrollt bei kleinen Fenstern, Knöpfe werden nicht abgeschnitten.
- **Suche:** sucht Beschriftung, Beschreibung, Karte und Kategorie in der aktiven Sprache; ein Treffer wählt die Kategorie und setzt den Fokus auf das Feld.
- **Lizenzseite (Shell 0.17.0, Bento 0.8.0, G3):** `glide_shell.licensing.Entitlements` entscheidet, `glide_bento.license_view` zeigt Stufe, Grund einer Ablehnung, Lizenznehmer, Laufzeit und Premium-Funktionen. Kein Kaufknopf, kein Preis, keine Erfolgsmeldung ohne geprüfte Lizenzdatei; Hinweis, dass heutige Funktionen kostenlos bleiben. Import und Entfernen über Host-Rückrufe. Grenzen und Schlüsselregeln: [Veröffentlichung](../../../docs/10_VEROEFFENTLICHUNG.md#premium-lizenzen-schlüssel-prüfung-und-grenzen-d114-g3-11122026).
- **Lizenz:** `requires` kennzeichnet eine Einstellung als lizenzpflichtig; gesperrt wird nur, wenn der Host `is_entitled` übergibt und die Berechtigung fehlt. Die geschützte Aktion prüft die Berechtigung selbst erneut; bestehende kostenlose Funktionen werden nie gesperrt.
- **Einstieg:** Fußzeile der Seitenleiste (D113), Cmd/Strg+, und App-Menü rufen denselben Host-Befehl `open_settings(category=None)`; Info-Menüeinträge öffnen `about` bzw. `ecosystem` direkt.
- **Über diese App / Weitere Projekte (Bento 0.7.0, G2):** Seiten aus `glide_bento.settings_view.product_pages` mit dem gemeinsamen Katalog. „Über diese App“ zeigt Produktinformation, technische Angaben und optional Open-Source-Komponenten nur aus Host-Angaben, aber keine Produktfamilie; die steht allein unter „Weitere Projekte“ (alle Katalogprodukte, aktuelle App markiert). Keine zweite Info-Oberfläche, kein Netzwerkzugriff beim Aufbau, keine Telemetrie, Links erst nach Klick. „Standard wiederherstellen“ ist auf diesen Seiten deaktiviert. Eine bestehende kompakte Ökosystemkarte des Hosts (z. B. Chess & Chains) bleibt nach Inhaberentscheidung erhalten und verweist auf dieselbe Kategorie.

### Seitenleiste, Einstellungs-Fußzeile und Scrollen (Shell 0.16.0, D113)

`glide_shell.workspaces.WorkspaceHost` führt die gemeinsame Seitenleiste aller Shell-Anwendungen. Verbindlich:

| Zustand | Leiste | Umschalter-Hinweis (DE/EN) | Einstellungen |
|---|---|---|---|
| `expanded` | Symbol und Beschriftung je Arbeitsbereich, Gruppen getrennt | „Leiste verschmälern“ / „Collapse sidebar“ | Fußzeile: Zahnrad mit Beschriftung |
| `compact` | nur zentrierte Symbole (`Workspace.icon`, sonst Anfangsbuchstabe), Name als Hinweis | „Leiste ausblenden“ / „Hide sidebar“ | Fußzeile: zentriertes Zahnrad mit Hinweis |
| `hidden` | nicht sichtbar, Fokus wandert auf den Umschalter | „Leiste einblenden“ / „Show sidebar“ | App-Menü und Cmd/Strg+, |

- **Ein Umschalter:** `make_sidebar_toggle(master)` erzeugt genau einen Umschalter; mit `toggle_in_actionbar=True` sitzt er in der Aktionsleiste und bleibt damit auch bei ausgeblendeter Leiste erreichbar. `toggle_sidebar()` folgt `next_sidebar_state` vom **angezeigten** Zustand aus.
- **Responsiv getrennt von der Nutzerwahl:** `compact_below`/`hide_below` (Pixel) und `set_available_width(width)` bestimmen nur den angezeigten Zustand (`effective_sidebar_state`). `on_sidebar_state(state)` meldet ausschließlich bewusste Nutzerwechsel zur Speicherung; die responsive Verschmälerung speichert nie.
- **Migration:** `migrate_sidebar_state(visible, narrow, stored)` übernimmt alte Schalter `sidebar_visible`/`sidebar_narrow` verlustfrei; ein gültiger gespeicherter Zustand hat Vorrang.
- **Anatomie:** Navigation oben, scrollbarer Mittelbereich (Bildlaufleiste nur bei Bedarf), feste Fußzeile mit Trennlinie. Die Fußzeile ruft `on_settings` – den bestehenden zentralen Einstellungsbefehl des Hosts; die Shell baut keinen zweiten Einstellungsdialog. Ohne `on_settings` entfällt die Fußzeile.
- **Kein Theme-Schnellschalter:** Hosts führen keine separaten Theme-Umschalter oder Kopf-Einstellungsknöpfe neben der Fußzeile; das Theme wird nur in den Einstellungen gewählt.
- **Arbeitsbereich mit eigenem Seitenfeld (0.15.1):** `Workspace.sidebar=False` blendet die Shell-Leiste dort aus. Umschalter (deaktiviert) und `set_sidebar_state` sind dort wirkungslos, die gespeicherte Wahl bleibt unverändert und kommt beim Rückwechsel unverändert zurück; der Fokus wandert aus der Leiste auf den Arbeitsbereich.
- **Kontext bleibt:** Zustandswechsel erhalten aktiven Arbeitsbereich, Navigation und Inhalt; nur die Leiste wird neu aufgebaut.
- **Texte:** `labels` überschreibt die englischen Vorgaben (`collapse`, `hide`, `show`, `settings`); der Host übergibt übersetzte Texte.

**Scrollen:** `ScrollRouter.for_widget(widget)` hängt einen Router an das Toplevel und bindet Mausrad und Trackpad (`<MouseWheel>`, X11 `<Button-4/5>`, Tk 9 `<TouchpadScroll>`) einmal am Toplevel-Bindtag, das jedes Kind trägt. Ein Ereignis scrollt den nächsten registrierten Bereich (`register(area, scroll=None, target=None)`); Widgets mit eigener Mausradbindung und scrollfähige native Text-/Listen-/Baumwidgets behalten Vorrang. Bereiche werden beim Zerstören vergessen, der Router beim Zerstören des Toplevels geschlossen. Hosts binden Mausrad nicht je Widget und nicht über `bind_all`.

**Knopfflächen:** `ShellButton` übernimmt ohne `action_surface` die Fläche seines Elternelements (`controls.parent_surface`: Tk-Hintergrund oder ttk-Stilhintergrund) statt fest der Kartenfläche; so entstehen auf Fenster-, Leisten- oder Akzentflächen keine rechteckigen Restflächen. Gefüllte Varianten behalten ihre Füllfarbe.

Abnahme: Zyklus in beiden Sprachen, Umschalter bei ausgeblendeter Leiste per Tastatur erreichbar, Fußzeile bleibt fest, während die Navigation scrollt, Theme-Wechsel in allen drei Zuständen, responsive Breiten ohne Speicherung, Mausrad über späten Kindern und verschachtelten Textfeldern (T393). Native Prüfung unter macOS/Tk 9 (Trackpad) und Windows ist Teil der Plattformqualifikation.

### 5.6 Noch nicht in der Shell

Seit 0.10.0 und 0.11.0 liegen allgemeine Knöpfe, Suchfelder, Tooltips, Werkzeugleisten, Theme-Provider, Einstellungsregister, Arbeitsbereiche, Softwarekatalog, Symbolauswahl, begrenzte Caches und Hintergrundaufträge in der Shell; Diagramme, Tabellen, Fortschritt, Zeitachsen, Graphen und Produktkarten in Glide Bento 0.4.0. Folgeprojekte nutzen diese statt eigener allgemeiner Fassungen.

Noch nicht vorhanden: segmentierte Auswahl, Inline-Eingabe, aufklappbare Abschnitte, fertige Fortschritts- und Dateidialoge, virtualisierte Listen. Bedarf meldet ein Folgeprojekt über den Rückmeldevertrag (Entwicklungsplan §4.8.2); eine eigene allgemeine Komponente baut es dafür nicht.

### Aktionsgriff und Ablageanzeige (Shell 0.9.0)

`ActionHandle` nimmt die Glyphe, Farbrollen, Schrift und Innenabstände vom Host entgegen. Klick, Tastatur und Ziehen haben klar abgegrenzte Aufgaben. Nur wenn der Host eine Bewegung anbietet, erhält der Griff Drag-Bindungen. Leseränder in Texteditoren und der kompakte Griff vor der Aufgaben-Checkbox werden vom Host bemessen. **Griffachse:** Innerhalb einer Liste stehen alle Zeilengriffe einer Ansicht bündig auf einer senkrechten Achse. Der Host erzeugt sie über genau eine Griff-Fabrik (gleiche Breite, Schrift und Zeichnung) und richtet sie an der Listenkante aus, nicht an Zellkanten; Text und Markierung folgen dem gemessenen Textbeginn der Zeile. Vorbild ist Glide (`make_row_grip`, T360).

`DropIndicator` zeichnet über dem vorhandenen Ziel und belegt keinen Platz im Layout. Vor und nach einer Zeile steht eine horizontale Linie, im Zielcontainer und bei einem ungültigen Ziel eine Seitenmarkierung. Der Host liefert Zielrechteck, Einrückung, Themenfarbe und Gültigkeit.

Vergleichbare Symbolknöpfe erhalten feste quadratische Außenmaße und sichtbaren Tastaturfokus. `symbol_ink_offset` berechnet den Versatz aus Glyphenbegrenzung, Vorschub und Zeilenmetriken. Die App liefert die tatsächliche Schrift und ihre Skalierung.


### Owner-Nachtrag 15.12.2026 – sichtbare Aktionstexte

Statische sichtbare Button-, Menü- und Dialogbeschriftungen enden nicht mit `...` oder `…`.
Aktionen klar benennen, auch wenn sie ein weiteres Fenster öffnen. Das gilt für Deutsch
und Englisch in Glide, Chess & Chains und STEPS. Ein eigenständiges Mehr-Symbol,
semantische Auslassungen in Inhalten, Benutzerdaten und tatsächlich notwendige dynamische
Textkürzung sind keine Aktionssuffixe und werden nicht pauschal ersetzt. Frühere Beispiele
mit Aktionssuffix sind insoweit durch diese Owner-Klarstellung abgelöst.

### Inhaberabnahme M3.3 (19.12.2026)

Persönliche Inhaberabnahme am 19.12.2026 (macOS, visuell): Der lokale Integrationskandidat `881ef70a` (damals System V1.140.9, Shell 0.22.1, Bento 0.11.0, App 1.3.1, Formate 27/2/2/2) wurde ohne weitere Beanstandung abgenommen und zur technischen Integration freigegeben; sie umfasst VIS-01 bis VIS-06, UX-01 bis UX-03, den 8-px-Abstand der Kopfkachel, den 12-px-Abstand über dem Einstellungsfuß, die Auffindbarkeit der Sicherungsaktionen, die zusammengeführte Herzzeile und die macOS-Symbolkorrektur. Übertragbarkeit: Die Neubasierung auf den gepushten Windows-Teststand `5d978254` (Versionsfolge V1.140.6 bis V1.140.10, dann V1.141.1 für diese Dokumentation) ändert gegenüber `881ef70a` ausschließlich Versionsdatei, Testdatei `test_eingabe3333.py` und Dokumente (geprüft mit `git diff --name-only`, kein Produktcode, keine Ressource); die visuelle Freigabe bleibt damit übertragbar. Nicht abgedeckt und weiter offen: persönliche Windows-DPI-Abnahme (A10), Screenreader-Abnahme, Windows-Vollprüfung, native macOS-Qualifizierung des zusammengeführten Trees, Paketierungen, CodeQL, Merge-Gate; die heutige Freigabe ersetzt keine davon.

### Visuelle Produktabnahme VIS-01 bis VIS-05 (Inhaberabnahme 19.12.2026, V1.140.14, Shell 0.22.1)

Fünf Befunde aus dem macOS-Screenshot; jeder wird in der verantwortlichen Schicht gelöst und gilt für alle Verbraucher.

- **VIS-01 Umschalter der Kopfkachel:** Rahmen und Flächen einer Werkzeuggruppe tragen die Rolle der umgebenden Fläche (`card`). Ein Frame mit Rolle `bg` in einer Kachel erzeugt einen grauen Streifen und färbt die Eckenfläche der Knöpfe falsch. Knopfränder, Radien und Zustände bleiben.
- **VIS-02 Kopfkachel:** Die Kopfkachel (`HeaderCard`) behält ihre Rolle, trägt aber denselben Glasrand wie Inhaltskacheln (außen `glass_shadow`, innen `glass_highlight`, 2 px und 1 px), solange das Design Glas führt (`set_glass`). Rahmenfarbe, Radius und Innenabstände bleiben Rollenwerte des Vertrags.
- **VIS-03 Seitenleistenende:** Die letzte Navigationsgruppe steht nicht am Trenner über dem Einstellungsfuß. `WorkspaceHost(sidebar_end_gap=…)` legt einen eigenen Endabstand fest (Rolle `space.group`, 12 px). Er ist weder Zeilenpolster (D112) noch Fußabstand (D113); der Fuß bleibt unten fest, die Navigation scrollt bei niedriger Höhe weiter.
- **VIS-04 Lupe:** Das Suchsymbol wird nicht mehr als Systemglyphe gesetzt, sondern aus `symbol_policy.search_icon_geometry` gezeichnet: gleichmäßiger Ring, Griff im 45°-Winkel außen am Ring, gleiche Strichstärke, optisch zentrierte Hüllbox. Schriftglyphen unterscheiden sich je System (Apple Symbols mit eindringendem Griff, DejaVu zu schwer).
- **VIS-05 Titelgruppe:** Titel und Unterzeile bilden eine Gruppe; zwischen ihr und der Eingabe-/Werkzeugzeile steht der Steuerabstand (`space.control`, 8 px, `ui_design.header_layout()["tools_gap"]`; Inhaberentscheidung 19.12.2026, Kartenhöhe 134 px, das globale `space.group` bleibt 12), nie eine leere Zeile oder ein freier Pixelwert.
