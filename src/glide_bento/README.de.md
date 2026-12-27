# Glide Bento Box System – Anleitung für Folgeprojekte

Bento 0.12.0 benötigt Glide Shell `0.24.0`.

Bento 0.10.2 korrigiert die interne Bereinigung der Einstellungs-Scrollbereiche beim Destroy-Ereignis. Die öffentliche Schnittstelle, der Entwurf und die Speicherung über den Host bleiben unverändert. Übernahme nur aus qualifiziertem, freigegebenem Checkpoint.

**Wiederverwendbare UI-Kompositionsschicht (Ebene B) für Python/Tkinter**

Seit Bento 0.6.0 (D114) ist `glide_bento.settings_view.SettingsView` die gemeinsame kategorisierte Einstellungsoberfläche aller Hosts: Kopfzeile mit lokaler Suche, Kategorienavigation mit festem unterem Block (Lizenz, Über, Weitere Projekte), ein Inhaltsbereich, der sich beim Kategoriewechsel allein ändert, eine Bento-Karte je registrierter Gruppe und Speichern/Verwerfen/Standard wiederherstellen. Sie zeigt, was der Host in `glide_shell.settings_registry` registriert hat, und speichert nur über `on_save` des Hosts; Änderungen bleiben im `SettingsDraft` über Kategoriewechsel erhalten. Explizit importieren.

Seit Bento 0.7.0 (D114, G2) liefert `settings_view.product_pages(catalog, current_id, app_info, on_link=...)` die Seiten des unteren Blocks *Über diese App* (`ProductAboutView` ohne Produktfamilie, optionale Open-Source-Komponentenliste aus Host-Angaben) und *Weitere Projekte* (`PortfolioView` mit der aktuellen App, markiert als *Diese Anwendung*; entfällt bei leerem Katalog). Beide entstehen offline; Links öffnen erst nach Klick über `on_link` des Hosts. Native Info-Menüeinträge rufen den Host-Befehl `open_settings("about")`, damit es nur eine Informationsfläche gibt.

Seit Bento 0.8.0 (D114, G3) liefert `license_view.license_pages(entitlements, on_import=..., on_remove=...)` die Seite *Lizenz und Premium*. Sie zeigt, was `glide_shell.licensing.Entitlements` entschieden hat, und behauptet nie einen Kauf; `SettingsView(is_entitled=entitlements.is_entitled)` sperrt nur Einstellungen mit `requires`, `SettingsView.refresh()` folgt einer geänderten Lizenz.

Seit Bento 0.5.6 stellt `glide_bento.marketing.ProductAboutView` die gemeinsame, portierbare Über- und Produktfamilienansicht (Hauptprodukt-Hero-Karte, weitere Programme ohne Doppelung und technische Informationen als Tabelle) samt dynamischem Themewechsel (`update_theme`) bereit. Seit Bento 0.5.4 bleibt ein nachträglich gesetzter oder ersetzter Kartenkopf über Body und Footer. Die Aktionsknöpfe wechseln Farbe und Schrift mit dem Theme.

Stand 27.12.2026 · Glide 1.4.4 · Bento 0.12.0 · Glide Shell ≥ 0.24.0 · Glide-System V1.141.43 · Ebene B (D100)

**Seit 0.5.1 (Python-3.11-Kompatibilität für Glide, STEPS und Chess & Chains):** `layout.py` importiert `BentoCardSpec`/`BentoTokens` wieder vor `effective_span`, und `card.py` (`BentoCard.set_theme`) nutzt `str | None` statt unimportiertem `Optional[str]`, damit das Paket auch unter Python 3.11 (sofortige Auswertung von Typannotationen vor PEP 649) fehlerfrei importiert.

**Seit 0.5.2:** `BentoCard.fill_key` steuert einheitlich die gerundete Außenfläche und den inneren Inhaltsbereich einschließlich Kopf-, Haupt- und Fußbereich. `set_theme()` aktualisiert alle Flächen gemeinsam.

**Gemeinsame Flächensprache (D112):** Bento-Inhaltskarten und die strukturelle Shell-`HeaderCard` verwenden semantische Karten-/Konturrollen, Rundungen, Innenabstände und gemeinsame Außenfluchten. Die Kopfkarte ist keine Bento-Karte; dieses System importiert keine Shell-Widgets und besitzt nicht den Anwendungskopf. Die verpflichtende Host-Integration und Geometrieprüfung stehen im [portablen Designvertrag](BENTO_DESIGN_CONTRACT.md#kopffläche-und-inhaltskarten).

**Seit 0.5.0 (Ecosystem E06-M):** `glide_bento.marketing` lädt die offiziellen Produktlogos über `CatalogLogoProvider` (mit `glide_shell.resources.BoundedCache`, strenger SVG-/PNG-Prüfung, DPI-Skalierung und PNG-Fallback) aus `glide_shell/brand_assets/`. `ProductCard` zeigt 80-px-Originallogo, Produktname, Kennzeichnung „Diese Anwendung“ / „This app“ im Host-Akzent (ohne Abschneiden), vollständige offizielle GitHub-Beschreibung (DE/EN), Kurzbeschreibung, Funktionsliste, Lizenz und Klick-Links. `PortfolioView` zeigt standardmäßig alle Produkte einschließlich der eigenen Anwendung (`include_current=True`; `include_current=False` bleibt für reine „weitere Programme“-Ansichten erhalten). Verlangt Shell ≥ `0.12.0`.

**Seit 0.4.0 (Ecosystem E03/E04):** `glide_bento.data` (Tk-freie Datenverträge: Punkte, Reihen, Knoten, Kanten, Spannen; fehlende Werte bleiben fehlend und werden nie als null gezeichnet), `glide_bento.charts` (Basisklasse `BentoChart` + 17 Bausteine: Balken, Linien mit Zoom/Pan, Punkte, Kreis/Ring, Sparkline, Heatmap, Kalender-Heatmap, Fortschritt linear/segmentiert/radial, Zeitachse, Graph/Baum, Radar, Tabelle, Badge, Status, Trendkennzahl – alle mit Theme-Rollen, gebündeltem Neuzeichnen, Hover, Auswahl-Rückruf und Tastatur), `glide_bento.marketing` (Produktkarten und Portfolio aus dem Softwarekatalog der Shell) und `glide_bento.gallery` (55 dokumentierte Kompositionen). Explizit importieren wie `glide_bento.showcase`. Verlangt Shell ≥ 0.11.0. `BentoCard` überspringt unveränderte Größen und zeichnet seine Fläche einmal je Leerlauf.

**Seit 0.11.0 (D115, M3.2):** `glide_bento.design_projection.contract_values()` projiziert den Shell-Gestaltungsvertrag (`glide_shell.design_contract`, Shell ≥ 0.22.1) auf die Bento-Tokennamen. Die Projektion entspricht `DEFAULT_TOKENS`; sie ändert weder Bento-Standardwerte noch Host-Overrides.

**Seit 0.12.0 (M3.4.3):** `BentoTable` kürzt in schmalen Karten die breitesten Textspalten mit Auslassungszeichen, Zahlen und kurze Werte bleiben ganz. Diagrammbeschriftungen halten bei großer Schrift Abstand. Kartentitel, Trendunterschriften und die Lizenzseite brechen an ihrer Breite um. `components.ButtonRow` setzt Aktionen in weitere Zeilen, statt sie abzuschneiden; `SettingsView` nutzt sie. Auswahlfelder mit mehr als vier Optionen zeigen übersetzte Beschriftungen. Die Tk-freien Regeln sind `data.fit_columns` und `data.button_rows`. Verlangt Shell ≥ 0.24.0. Keine öffentliche Schnittstelle entfällt.

**Versionsprüfung & Übernahme (seit 0.3.0, aktualisiert 0.5.0):** Bento prüft beim Import `SHELL_MIN_VERSION` (`0.12.0`; in 0.4.0 `0.11.0`, in 0.3.0 noch `0.7.0`) gegen die installierte Shell und bricht mit `ShellVersionError` ab, wenn sie zu alt oder inkompatibel ist. Übernahme zusammen mit der Shell: `shell_uebernehmen.py --mit-bento` (schreibt `BENTO_MANIFEST.json`). `glide_bento.showcase.bento_entries()` liefert alle 62 Bento-Galerieeinträge (7 Kernkomponenten + 55 Kompositionen) für einen `glide_shell.showcase.ShowcaseRegistry`; Glide zeigt sie unter Hilfe › „Komponenten-Galerie …“.

---


D115 gilt für Texte und semantische Abstände in Karten, Aktionen und SettingsView. [Bento-Designvertrag](BENTO_DESIGN_CONTRACT.md#d115--alignment-and-semantic-spacing).

## 1. Übersicht (15 Module)

Das **Glide Bento Box System** (`glide_bento`) ist ein modulares, portables, Tkinter-natives System zur UI-Komposition nach modernen Bento-Grid-Prinzipien (Apple HIG, Dashboard-Gestaltung, D100).

Es stellt bereit:
- **`tokens.py` (`BentoTokens`)**: Semantische Design-Tokens für Abstände, Eckenradien, Schriftgrößen und Schwellenwerte.
- **`context.py` (`BentoContext`)**: Kontext- und Dependency-Injection-Behälter für Farbpaletten (Themes), Icon-Provider, Schriften, Glas-Effekte und Tooltips.
- **`specs.py` (`BentoCardSpec`, `BentoGridSpec`, `BentoLane`, `BentoBand`, `BentoLayoutPlan`)**: Unveränderliche Layout- und Kartenspezifikationen.
- **`layout.py` (`BentoLayoutPlanner`, `effective_span`)**: Tk-freier deterministischer Layout-Planner (inkl. Multi-Span) zur mathematischen Vorberechnung von Spalten, Spaltenbreiten und Greedy-Gewichtsverteilung.
- **`card.py` (`BentoCard`, `BentoHeader`)**: Universeller abgerundeter Kartencontainer mit automatischer Höhenanpassung, Tastaturfokus, Hover-Zuständen und Unterstrukturen.
- **`grid.py` (`BentoGrid`)**: Adaptiver Tkinter-Container, der Karten dynamisch über 1, 2 oder 3 Spalten verteilt.
- **`components.py` (`BentoMetric`, `BentoActions`, `BentoEmptyState`, `BentoDivider`)**: Vorgefertigte, konsistente Inhaltskomponenten für Bento-Karten.
- **`settings_view.py`**: kategorisierte Einstellungsoberfläche (`SettingsView`, 0.6.0; `product_pages` 0.7.0).
- **`license_view.py`**: Lizenzseite für die Einstellungskategorie `license` (`LicenseView`, `license_pages`, 0.8.0).
- **`data.py`, `charts.py`, `marketing.py`, `gallery.py`, `showcase.py`, `demo.py`, `selftest.py`**: Visualisierungsdatenverträge, 17 Diagramm-/Kennzahlbausteine, Ökosystem-Produktkarten, 55 Kompositionen, Galerie-Register, Referenzhost und 16/16 Selbsttest.

---

## 2. Architektur & Schichtentrennung (D100)

Glide folgt einer strikten 3-Ebenen-Architektur:
- **Ebene A (Glide-Anwendung):** `app.pyw`, Fachlogik, Aufgabenverwaltung, Benutzereinstellungen.
- **Ebene B (Bento-System):** `glide_bento` (generische UI-Komposition, frei von Anwendungslogik).
- **Ebene C (Framework Shell):** `glide_shell` (portabler Desktop-Adapter, Fensterlebensdauer, Modalität).

```
Ebene A: Glide-Anwendung (Startseite, Dialoge, Editoren)
   │
   ▼
Ebene B: Bento-System (glide_bento: BentoCard, BentoGrid, BentoLayoutPlanner)
   │
   ▼
Ebene C: Framework Shell (glide_shell: custom_controls, motion, window_lifetime)
```

**Verbindliche Grenzregeln:**
- `glide_bento` darf NIEMALS Module aus Ebene A importieren (erzwungen durch `tests/unit/test_bento_importregel.py`).
- `glide_shell` darf KEIN `glide_bento` importieren.
- Wiederverwendbarkeit: `glide_bento` kann gemeinsam mit `glide_shell` in jedem beliebigen neuen Tkinter-Projekt ohne Glide-Abhängigkeiten eingesetzt werden.

---

## 3. Schnellstart

```python
import tkinter as tk
from glide_bento import BentoContext, BentoGrid, BentoCard, BentoCardSpec, BentoMetric

root = tk.Tk()
root.geometry("800x600")

# Kontext initialisieren
context = BentoContext(
    theme={"bg": "#F5F5F7", "card": "#FFFFFF", "line": "#E5E5E7", "text": "#1D1D1F", "accent": "#0071E3"}
)

# Responsives Raster anlegen
grid = BentoGrid(root, context=context)
grid.pack(fill="both", expand=True)

# Karten hinzufügen
k1 = BentoCard(grid, context=context, title="Projektfortschritt", icon="★")
BentoMetric(k1.body, context=context, value="87%", label="Erledigt", trend="+5%").pack()
grid.add_card(k1)

k2 = BentoCard(grid, context=context, title="Hinweis", spec=BentoCardSpec(key="hinweis", span="wide"))
tk.Label(k2.body, text="Wartungsfenster heute Nacht.", bg="#FFFFFF").pack()
grid.add_card(k2)

root.mainloop()
```

---

## 4. Selbsttest und Demo-Galerie

- **Autonomer Selbsttest:**
  ```bash
  python3 -B -m glide_bento.selftest
  ```
  Führt 13 automatisierte Prüfungen für Tokens, Fallbacks, Greedy-Algorithmus und Komponenten aus.

- **Eigenständige Demo-Galerie:**
  ```bash
  python3 -B -m glide_bento.demo
  ```
  Interaktive Komponentengalerie mit Umschaltung für Hell/Dunkel/Kontrast und 1/2/3/Auto-Spalten.

---

## 5. Designvertrag

Siehe [`BENTO_DESIGN_CONTRACT.md`](BENTO_DESIGN_CONTRACT.md) für den vollständigen Designvertrag, Skalen, Barrierefreiheit und Token-Definitionen.
