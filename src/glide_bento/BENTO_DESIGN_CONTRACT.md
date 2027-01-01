# Bento Design Contract – Portabler Gestaltungsvertrag

Bento 0.16.2 benötigt Glide Shell `0.27.1`.

Stand 01.01.2027 · Glide 1.4.5 · Bento Version 0.16.2 · Glide Shell ≥ 0.27.1 · Glide-System V1.141.55 · Entscheidungen D100, D106, D110, D112, D115, D125

Ergänzend gilt der [Shell-First-Vertrag](../glide_shell/DESIGN_RICHTLINIEN.md#5-shell-first-vertrag-d105-d106) sowie das globale dimensionale Designsystem (D125) in [`glide_shell/design_contract.py`](../glide_shell/design_contract.py): Bento projiziert die gemeinsamen Rollen über `design_projection.contract_values()` (inkl. `card_min_width`, `two_column_min_width`, `three_column_min_width`), deklariert `SHELL_MIN_VERSION` und beschreibt jede Komponente in `glide_bento.showcase`.

Dieser Gestaltungsvertrag definiert die verbindlichen visuellen und interaktiven Standards für alle Bento-Komponenten (`glide_bento`). Er gilt gleichermaßen für Glide als Host sowie für jedes Folgeprojekt, das Bento übernimmt.

---


## Verhalten bei wenig Platz (seit 0.12.0)

Kein Baustein schneidet Text oder Aktionen am Kartenrand ab. Titel und Unterschriften brechen um. Tabellen kürzen zuerst die breitesten Textspalten sichtbar mit „…“, der vollständige Wert bleibt in den Daten. Aktionen wechseln in weitere Zeilen, die Hauptaktion steht unten rechts. Diagramme lassen eine Beschriftung eher weg, als sie über eine andere zu zeichnen.

## D115 – Alignment and semantic spacing

Regular UI text, including card titles, subtitles, metrics, empty states and labelled actions, follows a shared left text axis within each content group. Shared spacing roles use the same logical-unit reference values across hosts and themes. Host token providers preserve these reference values and apply scaling once. The D112 compact HeaderCard keeps 18 × 15 padding. The 12 × 10 variant applies to compact content cards. See the [portable D115 role table and exceptions](../glide_shell/DESIGN_RICHTLINIEN.md#d115--left-aligned-text-and-shared-spacing).


## Aktionen auf farbigen Kacheln

Gilt für Glide, STEPS und Chess & Chains ab dem gemeinsamen Checkpoint mit **Shell 0.13.4 und Bento 0.5.7**. BentoCard gibt ihre tatsächliche Füllfarbe an untergeordnete Aktionen weiter. Eine neutrale Karte beendet die Vererbung. Der Host benennt die Hauptaktion und setzt weitere Aktionen als sekundär. Ein unabhängiger Host-Kontext kann eine gleichartige Fläche über die Shell-Rolle `action_surface` übergeben.

- Die primäre Aktion erhält die kontraststärkere neutrale Fläche. Sekundäre Aktionen erhalten eine leichte Tönung der Kachel, soweit die Mindestwerte gehalten werden.
- Fläche zu Kachel mindestens 3:1. Text zu Schaltfläche mindestens 4,5:1. Diese Werte gelten auch für Hover und Drücken.
- Der Tastaturfokus erhält einen eigenen, zur Füllung kontrastierenden Innenring. Der Aktivierungs-, Deaktivierungs- und Auswahlvertrag des Controls bleibt erhalten. Destruktive Aktionen, Symbolknöpfe und unauffällige Werkzeugaktionen behalten ihre fachliche Rolle.
- Nach Themewechsel gilt die neu gemalte Oberfläche. ShellButton und die Glide-Schaltfläche zeichnen die Zustände mit derselben Farbregel. Produktive Kopien werden aus einem kanonischen Framework-Checkpoint übernommen.

## 1. Gestaltungsleitsätze (P1–P6)

1. **P1 – Funktioniert selbstverständlich:** Vorhersagbare Ausrichtung, stabiler Tastaturfokus und deterministische Platzierung.
2. **P2 – Form folgt Funktion:** Karten dienen der Gliederung relevanter Inhalte; keine rein dekorativen Rahmen oder künstlichen Freiflächen.
3. **P3 – Keine Funktion doppelt:** Header-Aktionen, Kontextmenüs und Inhaltsknöpfe haben eindeutige, sich nicht überschneidende Aufgaben.
4. **P4 – Kein Platz verschwenden:** Ruhige, aber informationsdichte Flächen; leere Footer oder Header verbrauchen 0 px zusätzlichen Raum.
5. **P5 – Nur das Wesentliche:** Titel sind auf maximal 40 Zeichen begrenzt; Metadaten ordnen sich visuell dem Hauptinhalt unter.
6. **P6 – Geringe Komplexität:** Einfache, typisierte Datenklassen und klare Provider-Schnittstellen statt verschachtelter Widget-Hierarchien.

---

## 2. Kartenanatomie

Jede Bento-Karte (`BentoCard`) folgt einer dreiteiligen Grundstruktur:

```text
┌────────────────────────────────────────────────────────┐  ◄── card.radius (18 px), border_width (1 px)
│  [Icon]  Kartentitel               [Aktion / Status]   │  ◄── BentoHeader
│  Optionaler Untertitel                                 │
├────────────────────────────────────────────────────────┤  ◄── header_gap (8 px)
│                                                        │
│  Primärer Inhaltsbereich (BentoBody)                   │  ◄── padding_x (18 px), padding_y (15 px)
│  - Text, Kennzahlen (BentoMetric), Listen              │
│  - Aktionsreihen (BentoActions)                        │
│  - Eingebettete Host-Widgets                           │
│                                                        │
├────────────────────────────────────────────────────────┤  ◄── footer_gap (8 px)
│  Zusatzinformation / Sekundäraktion                    │  ◄── BentoFooter (optional)
└────────────────────────────────────────────────────────┘
```

### Regeln zur Anatomie:
- **Fluchten:** Header-Icons und Titel liegen auf einer gemeinsamen horizontalen Grundlinie.
- **Header-Aktionen:** Knöpfe im Header stehen rechtsbündig (`side="right"`) und haben eine Höhe von 28–32 px.
- **Buttonschutz (B15):** Interaktive Elemente dürfen bei Breitenänderungen niemals abgeschnitten oder überdeckt werden. Bei Platzmangel umbrechen Aktionen oder ordnen sich vertikal an.
- **Informationshierarchie (B11):** Primärinhalt (Body) ist visuell dominant. Sekundäre Texte nutzen `text_muted` und Schriftgröße 9–10 pt.
- **Füllrolle:** `BentoCard.fill_key` steuert sowohl die gerundete Canvas-Außenfläche als auch den inneren Inhaltsbereich einschließlich Header, Body und Footer. Ein Themewechsel aktualisiert diese Flächen gemeinsam; die Standardrolle `card` bleibt unverändert.

## Kopffläche und Inhaltskarten

Die Shell-Kopfkarte aus D112 ist eine strukturelle Hostfläche, keine Bento-Dashboardkarte und kein Element des Bento-Layouts. `glide_bento` importiert weder `HeaderCard` noch ein anderes Shell-UI-Widget; Shell und Bento bleiben über dem Host voneinander unabhängig. Der Host setzt beide Komponenten zusammen.

Für eine erkennbare gemeinsame Kartenfamilie liefert der Host in beiden Ebenen dieselben semantischen Rollen: `card` für die zusammenhängende Fläche und `line` für die Außenkontur. Konturbreite und Radius richten sich nach dem jeweils gültigen Host-Token-/Designvertrag; Bento hält seine Tokenwerte, Shell erhält Radius und Innenabstände als Hostparameter. Im Glide-Host entsprechen die `HeaderCard`-Innenabstände denselben `HOME_CARD_PAD_X/Y`-Werten wie die Inhaltskacheln (18 × 15 px); diese gemeinsame Skala gilt auch im Kompaktmodus. Andere Hosts leiten beide Kartenarten aus ihren gemeinsamen Host-Tokens ab. Die Komponenten teilen keine Bento-Implementierung, kein Layoutmodell und keine importierte Token-Skala. Dekorative Schatten, Verläufe oder Sonderfarben entstehen nicht automatisch. Im lokalen FW01–FW07-Entwicklungskandidaten ist ein expliziter semantischer Host-Schatten `card_shadow` (beziehungsweise der vorhandene aktivierte `glass_shadow` im Bento-Kontext) zulässig; die gemeinsame Shell-Geometrie reserviert dafür 2 px innerhalb der Fläche. Ohne Schattenvorgabe bleibt die Fläche flach.

Die äußeren Kanten der Kopfkarte und des Hauptinhalts fluchten links und rechts. Der Abstand zur Inhaltskarte folgt dem bereits gültigen Hostvertrag (in Glide `CONTENT_TOOLBAR_GAP = 10 px`) und darf nicht durch zusätzliche Packränder oder eine künstliche Kopfzeile vergrößert werden. Themewechsel müssen beide semantischen Flächenrollen synchron aktualisieren; Titel- und Überschrift-Widgets verwenden jeweils dieselbe semantische Kartenfläche wie ihr Träger, statt im Light-/Dark-Theme die Fensterfläche durchscheinen zu lassen. Responsive Layouts bleiben Host-/Shell-Verantwortung und verändern nicht die fachliche Konfiguration dynamischer Bento-Karten. Im Kompaktmodus entsteht keine zusätzliche Werkzeugzeile.

Prüfbar sind gemeinsame Rollen und Kontur, linke/rechte Außenflucht (`0` logische Einheiten Sollversatz anhand tatsächlicher sichtbarer Kartenaußenkanten, nicht bloßer Tokenwerte), Abstand zur Inhaltskarte, dynamischer Themewechsel, sichtbare vorhandene Aktionen, keine leeren Zeilen (`BentoGrid._header_frame` beansprucht im Leerzustand `0 px`), `SettingsView`-Scrollbar im äußeren `grid_margin`-Gutter ohne Breitenabzug (`place_in_margin`) und die unveränderte Bento-Unabhängigkeit. Die konkrete Glide-Geometrie gehört in den [D112-QA-Nachweis](https://github.com/n05a-design/glide-to-do/blob/b914da634b60314c054a4ea6c742e3179414dcaf/01_Repository/Glide/docs/07_QA_BERICHT.md#unified-header-card-d112); der Shell-Containervertrag steht im [Shell-Designvertrag](../glide_shell/DESIGN_RICHTLINIEN.md#headercard-shell-0130).

---

## 3. Semantische Token-Skalen

Bento-Komponenten verwenden ausschließlich semantische Tokens aus `glide_bento.tokens`:

| Kategorie | Token-Name | Standardwert | Zweck |
|---|---|---|---|
| **Abstände** | `gap_compact` | 8 px | Kompakter Komponentenabstand |
| | `gap_default` | 12 px | Standardabstand zwischen Karten (`HOME_CARD_GAP`) |
| | `gap_relaxed` | 16 px | Spaltenabstand im Raster (`HOME_TILE_GAP`) |
| | `grid_margin` | 16 px | Außenabstand des BentoGrid |
| **Innenabstand** | `card_padding_x` | 18 px | Horizontaler Innenabstand (`HOME_CARD_PAD_X`) |
| | `card_padding_y` | 15 px | Vertikaler Innenabstand (`HOME_CARD_PAD_Y`) |
| | `header_gap` | 8 px | Abstand zwischen Header und Body |
| | `footer_gap` | 8 px | Abstand zwischen Body und Footer |
| **Radien** | `card_radius` | 18 px | Eckenrundung von Bento-Karten |
| | `field_radius` | 16 px | Eckenrundung von Eingabefeldern |
| | `badge_radius` | 8 px | Eckenrundung von Markern und Kennzahlen |
| **Schriftgrößen** | `font_size_caption` | 9 pt | Metadaten, Quellen, kleine Zähler |
| | `font_size_small` | 10 pt | Kompakte Zeilen, Tabellenwerte |
| | `font_size_body` | 12 pt | Fließtext und primäre Aufgaben |
| | `font_size_subtitle`| 13 pt | Kartentitel im Standard-Header |
| | `font_size_title` | 16 pt | Abschnittsüberschriften |
| | `font_size_headline`| 22 pt | Hervorgehobene Kennzahlen |

---

## 4. Responsive Raster- und Spaltenregeln

Das Bento-Raster berechnet die Spaltenanzahl dynamisch aus der tatsächlich verfügbaren Inhaltsbreite:

$$\text{Spalten} = \begin{cases} 
1 & \text{für } \text{Breite} < 616\text{ px} \\
2 & \text{für } 616\text{ px} \le \text{Breite} < 932\text{ px} \\
3 & \text{für } \text{Breite} \ge 932\text{ px}
\end{cases}$$

- **Mindestkartenbreite:** Jede Standardkarte hat eine garantierte Mindestbreite von 300 px (`HOME_TILE_MIN_WIDTH`).
- **Greedy-Spaltenverteilung:** Karten mit normaler Breite werden deterministisch in die Spalte mit dem aktuell geringsten kumulierten Gewicht eingefügt. Dies verhindert einseitige Leerspalten neben hohen Karten.
- **Karten voller Breite:** Karten mit `span="full"` oder Variante `full_width` sitzen oberhalb des mehrspaltigen Rasters über die gesamte Inhaltsbreite.

---

### Produktive Startseiten in Host-Anwendungen

Für einen produktiven Startseiteneinstieg gilt der [gemeinsame Startseitenvertrag, Version 1](https://github.com/n05a-design/glide-to-do/blob/main/01_Repository/Glide/docs/GLIDE_BENTO_SYSTEM_KONZEPT.md#verbindlicher-startseitenvertrag). Der Host führt ein Integrationsmanifest mit Herkunft, produktivem Einstieg, geordneten und stabilen Kartenkennungen, Rollen der Kernfunktionen, Daten-/Aktionsprovidern und Prüfpfaden. Er verwendet den vorhandenen Planner und die gemeinsamen Karten- und Kopfrollen. Fachzustand, Navigation, persönliche Konfiguration und Mutationen werden vom Host bereitgestellt. Referenzdaten bleiben auf Galerie und Prüfhost begrenzt. Die Vertragsfassung und die Framework-Kompatibilität werden getrennt geführt.

## 5. Tastaturbedienung und Barrierefreiheit

- **Tastatur-Navigation:** 
  - Nur interaktive Karten oder Karten mit Fokus-Steuerelementen erhalten einen Tab-Stopp (`takefocus=True`). Rein informative Textkarten überspringen den Tab-Fokus.
  - Mit `Tab` und `Shift+Tab` wird zwischen interaktiven Elementen navigiert.
  - `Enter` und `Leertaste` lösen fokussierte Kartenaktionen aus.
- **Fokusring:** Ein fokussiertes Element zeigt einen deutlichen Fokusring mit 2 px Stärke (`focus_width`) in der Kontrastfarbe `theme["focus"]`.
- **Kontraste (WCAG 2.1 AA):**
  - Text zu Hintergrund: Mindestens 4,5:1 für Standardtext (12 pt), mindestens 3:1 für Überschriften (ab 16 pt fett).
  - UI-Bedienelemente und Rahmen zu Hintergrund: Mindestens 3:1.
  - Informationen werden niemals ausschließlich durch Farbe kodiert (immer Symbol oder Textbeistellung).

---

## 6. Host-Grenzen & Wiederverwendbarkeit

- `glide_bento` enthält **keine fest codierten Farbcodes** (#hex) in den Komponenten.
- Sämtliche Farben stammen aus `context.resolve_color(role)`.
- Texte, Icons und Tooltips werden vollständig vom Host übergeben.
- Keine Abhängigkeit von `ListApp`, SQLite, Persistenzformaten oder Anwendungsdaten.

## Visualisierungen (Bento 0.4.0)

- **Daten beim Host:** Bento berechnet keine fachlichen Kennzahlen. Werte kommen als `glide_bento.data`-Verträge; fehlende Werte (`None`) bleiben Lücken oder werden ausgelassen, ungültige Werte werden gemeldet und wie fehlende behandelt.
- **Farben aus Rollen:** Diagramme lesen `accent`, `confirm`, `warning`, `danger`, `text_secondary` und leiten weitere Reihenfarben aus der Kartenfarbe ab; ausgewählte und hervorgehobene Elemente nutzen `focus`/`hover` des Hosts. Keine feste Glide-Farbe in portablen Komponenten; die Markenfarbe eines Produkts erscheint nur auf seinem Monogramm.
- **Interaktion ehrlich:** Hover zeigt den Wert, `on_select(element_id)` meldet die stabile Kennung, Tastatur (Pfeile, Eingabe, Escape) bewegt die Auswahl; Zoom/Pan nur im Liniendiagramm. Bedeutung nie nur über Farbe (Beschriftung, Muster, Text).
- **Layout ohne Kaskaden:** Neuzeichnen einmal je Leerlauf; unveränderte Größen lösen nichts aus.
- **Galerie:** Jede Komposition nennt Kategorie, Grundkomponenten, Datenvertrag, Interaktion und Einsatz; Beispieldaten sind künstlich und nur in der Galerie.

## Gemeinsame Über- und Produktfamilienansicht (Bento 0.5.6)

`glide_bento.marketing.ProductAboutView` bündelt die Produktidentität, die weiteren Programme der Glide-Produktfamilie und die technischen Laufzeitangaben in einer portierbaren Bento-Komponente:

1. **Hauptprodukt-Hero-Karte (volle Breite):** offizielles Produktlogo (`CatalogLogoProvider` mit Monogramm-Rückfall), Produktname, tatsächliche Laufzeitversion und Status aus `AppInfo`, Lizenz, Claim/Kurzbeschreibung, Host-Credits sowie validierte Klick-Links (`software_catalog.open_link`).
2. **Weitere Programme des Ökosystems (`PortfolioView` mit `include_current=False`):** stellt ausschließlich die Schwesterprodukte der Produktfamilie ohne Doppelung der eigenen Anwendung dar und bewahrt je Produkt eigenes Logo, Markenfarbe und verifizierte Katalogangaben.
3. **Technische Informationen (volle Breite, `BentoTable`):** laufende App-Version, Glide Shell, Glide Bento, Python, Tk, Betriebssystem, Lizenz sowie optionale Host-Zusatzzeilen.
4. **Host-Neutralität & Offline-Vertrag:** keine hartkodierten Produkttexte oder Netzabfragen; vollständige DE/EN-Lokalisierung, dynamischer Themewechsel (`update_theme`) und sichere Ressourcenfreigabe bei `<Destroy>`.

### Gemeinsame Flächengeometrie (FW01–FW07, Entwicklungskandidat)

`BentoCard` verwendet die gemeinsame Geometrie aus der Shell. Kontur und Fokus folgen den vorhandenen Tokens, die Fläche ihrer semantischen Füllrolle. Der Radius folgt bei einem Themewechsel `context.tokens.card_radius`, sofern der Host nicht ausdrücklich einen eigenen Radius am Kartenkonstruktor übergeben hat. Ein expliziter Radius bleibt erhalten. Der Wert 0 bleibt eckig.

`SettingsView` verwendet `SidebarSurface` mit den Karten-, Kontur- und Abstandstokens des Kontextes. Die Kategoriezeilen besitzen eine abgerundete Auswahlfläche und eine kontrastabhängige innere Fokusmarkierung; ihre Rundung überschreitet weder Karten- noch Button-Radius. Text, Umbruch, Tastaturfolge, Kategorienwechsel, Entwurfsmarkierung, Scroll-Routing und untere Kategorien bleiben erhalten. Das native Suchfeld bleibt unverändert. Eine Screenreader-Gesamtabnahme ist dadurch nicht nachgewiesen.

Diese Regeln beschreiben den lokalen Kandidaten. Die erforderliche Shell-Mindestversion wird erst mit der formalen D104-Versionspflege festgelegt; keine Übernahme aus einem unqualifizierten Entwicklungscheckpoint.

### Einstellungen seit Bento 0.9.0

Suchfeld und Titel haben eigene Zeilen. Der Kartenbereich scrollt im Fenster des Hosts. Host-Aktionen erscheinen in ihrer jeweiligen Karte. Modale Hosts können die gemeinsame Leiste für Standard, Abbrechen und Speichern verwenden. Vor einem Schreibversuch führt der Validierungsrückruf zu Kategorie und Feld. Die Mindestversion der Shell ist 0.18.0.

### FW09 – visuelle Nacharbeit der Einstellungen (14.12.2026)

Kopf mit Titel und Suche, Kategorienüberschrift, Suchergebnis/Leerzustand und feste Aktionsfläche verwenden BentoCard; die Seitenleiste bleibt SidebarSurface. Die Suchbeschriftung beginnt links an der Kopfkarten-Innenkante; das Feld fluchtet mit der ersten Formular-Eingabeachse. Formularkarten behalten den gemeinsamen Innenrand und erhalten am Inhaltsende den kompakten Abstand. Host-Seiten behalten ihren bestehenden Kompositionsvertrag. Karten und Textträger verwenden dieselbe semantische Kartenfarbe; die Auswahl folgt den Host-Rollen selection und selection_text mit neutralem Fallback. Die Galerie-Abnahme bleibt unverändert. Keine Freigabe, keine neue Verbraucherpinnung und keine Änderung der Datenformate.

### FW09 – gemeinsame Feld- und Aktionsflächen (Entwicklungskandidat 14.12.2026)

Einzeilige Standard-Formularfelder nutzen 42 px Mindesthöhe bzw. Schriftzeilenhöhe plus 18 px, 12 px horizontalen Textinnenrand und semantische Host-Feld-/Fokusrollen. Kompakte Filter 34 px und Hauptwerkzeugleisten 38 px sind getrennte Dichtestufen; keine feste Höhe für mehrzeilige Inhalte. Native Editorfunktion, Auswahl, Validierung und Tastaturfokus bleiben erhalten. Aktionsflächen verwenden den regulären Karteninnenrand, Menütitel im Ruhezustand die tatsächliche Kartenfarbe. Scrollbereiche mindestens so groß wie ihr Viewport; Mausrad nur bei Überlauf in der jeweiligen Richtung. Appweite Übernahme wird pro Aufrufstelle und mit nativer Regression nachgewiesen; keine Vollabnahme allein aus dem Inventar.
