# Glide Bento Box System – guide for follow-up projects

Bento 0.16.2 requires Glide Shell `0.27.1`.

Bento 0.10.2 corrects internal settings scroll-region cleanup during Destroy dispatch. The public interface, draft and host-owned persistence remain unchanged. Adopt only from a qualified, approved checkpoint.

**Layer B Component & Composition System for Python/Tkinter**

Since Bento 0.6.0 (D114), `glide_bento.settings_view.SettingsView` is the shared categorised settings surface for every host: header with local search, category navigation with a pinned lower block (licence, about, more projects), a content area that alone changes on category switches, one Bento card per registered group and save/discard/restore-defaults actions. It renders what the host registered in `glide_shell.settings_registry` and saves only through the host's `on_save`; edits survive category switches in a `SettingsDraft`. Import it explicitly.

Since Bento 0.7.0 (D114, G2), `settings_view.product_pages(catalog, current_id, app_info, on_link=...)` supplies the lower-block pages *About this app* (`ProductAboutView` without the product family, optional open-source component list from host data) and *More projects* (`PortfolioView` including the current app, marked *This app*; omitted for an empty catalogue). Both render offline; links open only after a click through the host's `on_link`. Native *About* menu entries call the host command `open_settings("about")`, so there is one information surface.

Since Bento 0.8.0 (D114, G3), `license_view.license_pages(entitlements, on_import=..., on_remove=...)` supplies the *Licence and Premium* page. It shows what `glide_shell.licensing.Entitlements` decided and never claims a purchase; `SettingsView(is_entitled=entitlements.is_entitled)` locks only settings marked with `requires`, and `SettingsView.refresh()` follows a changed licence.

Since Bento 0.5.6, `glide_bento.marketing.ProductAboutView` provides the unified, portable About & Ecosystem Product Family view (hero card, sibling ecosystem products without duplication, and runtime technical details table) with dynamic theme switching (`update_theme`). Since Bento 0.5.4, a header added or replaced later stays above the card body and footer. Header action buttons follow theme colors and fonts.

Status as of 31.12.2026 · Glide 1.4.5 · Bento 0.16.2 · Glide Shell ≥ 0.27.1 · Glide-System V1.141.53 · Layer B (D100)

**Since 0.5.1 (Python 3.11 compatibility for Glide, STEPS, and Chess & Chains):** `layout.py` imports `BentoCardSpec`/`BentoTokens` before `effective_span`, and `card.py` (`BentoCard.set_theme`) uses `str | None` instead of unimported `Optional[str]`, ensuring clean imports on Python 3.11 (eager annotation evaluation before PEP 649).

**Since 0.5.2:** `BentoCard.fill_key` consistently controls the rounded outer surface and inner content areas, including header, body, and footer. `set_theme()` updates all these surfaces together.

**Shared surface language (D112):** Bento content cards and the structural Shell `HeaderCard` use the same semantic card/outline roles, corner radii, inner spacing and shared outer alignment. The header card is not a Bento card; this system imports no Shell widgets and does not own the application header. The required host integration and geometry checks are defined in the [portable design contract](BENTO_DESIGN_CONTRACT.md#kopffläche-und-inhaltskarten).

**Since 0.5.0 (Ecosystem E06-M):** `glide_bento.marketing` loads official product logos via `CatalogLogoProvider` (backed by `glide_shell.resources.BoundedCache`, strict SVG/PNG inspection, DPI scaling and PNG fallback) from `glide_shell/brand_assets/`. `ProductCard` renders the 80 px original logo, product name, non-clipping "This app" / "Diese Anwendung" badge in the host accent, full official GitHub description (EN/DE), concise summary, feature overview, licence and click-only links. `PortfolioView` defaults to `include_current=True` (preserving `include_current=False` for other-programs-only views). Requires shell ≥ `0.12.0`.

**Since 0.4.0 (Ecosystem E03/E04):** `glide_bento.data` (Tk-free data contracts: points, series, nodes, edges, spans; missing values stay missing and are never drawn as zero), `glide_bento.charts` (base `BentoChart` + 17 building blocks: bar, line with zoom/pan, scatter, pie/donut, sparkline, heatmap, calendar heatmap, linear/segmented/radial progress, timeline, graph/tree, radar, table, badge, status, metric trend – all with theme roles, coalesced redraw, hover, selection callback and keyboard), `glide_bento.marketing` (product cards and portfolio from the shell's software catalogue) and `glide_bento.gallery` (55 documented compositions). Import them explicitly like `glide_bento.showcase`. Requires shell ≥ 0.11.0. `BentoCard` skips unchanged sizes and draws its surface once per idle cycle.

**Since 0.11.0 (D115, M3.2):** `glide_bento.design_projection.contract_values()` projects the Shell design contract (`glide_shell.design_contract`, Shell ≥ 0.22.1) onto the Bento token names. The projection equals `DEFAULT_TOKENS`; it changes no Bento default and no host override.

**Since 0.12.0 (M3.4.3):** In narrow cards `BentoTable` shortens the widest text columns with an ellipsis; numbers and short values stay whole. Chart labels keep clear of each other at large fonts. Card titles, trend captions and the licence page wrap to their width. `components.ButtonRow` moves actions to further rows instead of cutting them, `SettingsView` uses it. Choice fields with more than four options show translated labels. The Tk-free rules are `data.fit_columns` and `data.button_rows`. Requires shell ≥ 0.24.0. No public interface was removed.

**Version check & adoption (since 0.3.0, updated 0.5.0):** on import Bento checks `SHELL_MIN_VERSION` (`0.12.0`; `0.11.0` in 0.4.0, `0.7.0` in 0.3.0) against the installed shell and stops with `ShellVersionError` when it is too old or incompatible. Take it over together with the shell: `shell_uebernehmen.py --mit-bento` (writes `BENTO_MANIFEST.json`). `glide_bento.showcase.bento_entries()` returns all 62 Bento gallery entries (7 core + 55 compositions) for a `glide_shell.showcase.ShowcaseRegistry`; Glide shows them under Help › "Component gallery …".

---


D115 applies to text alignment and semantic spacing in cards, actions and SettingsView. [Bento design contract](BENTO_DESIGN_CONTRACT.md#d115--alignment-and-semantic-spacing).

## 1. Overview (15 modules)

The **Glide Bento Box System** (`glide_bento`) is a modular, portable, Tkinter-native UI composition system inspired by modern Bento Grid patterns (Apple HIG, modern dashboard designs).

It provides:
- **`tokens.py` (`BentoTokens`)**: Semantic design tokens (spacing, corner radiuses, typography scales, responsive breakpoints).
- **`context.py` (`BentoContext`)**: Dependency injection container for theme palettes, icon providers, font providers, glass styling, and tooltips.
- **`specs.py` (`BentoCardSpec`, `BentoGridSpec`, `BentoLane`, `BentoBand`, `BentoLayoutPlan`)**: Immutable layout and card specifications.
- **`layout.py` (`BentoLayoutPlanner`, `effective_span`)**: Pure, Tk-free deterministic layout engine (with multi-span) calculating columns, column widths, and greedy weight distribution.
- **`card.py` (`BentoCard`, `BentoHeader`)**: Composable rounded card container with auto-height synchronization, focus ring, hover styling, and semantic sub-areas.
- **`grid.py` (`BentoGrid`)**: Responsive Tkinter container automatically reflowing child cards across 1, 2, or 3 columns based on measured width.
- **`components.py` (`BentoMetric`, `BentoActions`, `BentoEmptyState`, `BentoDivider`)**: Reusable card content widgets.
- **`settings_view.py`**: categorised settings surface (`SettingsView`, 0.6.0; `product_pages` 0.7.0).
- **`license_view.py`**: licence page for the `license` settings category (`LicenseView`, `license_pages`, 0.8.0).
- **`data.py`, `charts.py`, `marketing.py`, `gallery.py`, `showcase.py`, `demo.py`, `selftest.py`**: Visualisation data contracts, 17 chart/metric widgets, ecosystem product cards, 55 compositions, gallery registry, reference host and 16/16 self-test.

---

## 2. Architecture & Layer Separation (D100)

Glide follows a strict 3-tier architectural layering:
- **Layer A (Application):** `app.pyw`, domain entities, task management, user workflows.
- **Layer B (Bento System):** `glide_bento` (generic card & grid composition, zero domain knowledge).
- **Layer C (Framework Shell):** `glide_shell` (portable desktop adapter, window lifetime, modal session).

```
Layer A: Application (Glide Home, Dialogs, Workspaces)
   │
   ▼
Layer B: Bento System (glide_bento: BentoCard, BentoGrid, BentoLayoutPlanner)
   │
   ▼
Layer C: Framework Shell (glide_shell: custom_controls, motion, window_lifetime)
```

**Boundary Rules:**
- `glide_bento` MUST NEVER import any module from Layer A (`app.pyw`, `home_tiles.py`, etc.).
- `glide_shell` MUST NEVER import `glide_bento`.
- Reusability: `glide_bento` can be copied and used in any standalone Python/Tkinter application alongside `glide_shell`.

---

## 3. Quickstart

```python
import tkinter as tk
from glide_bento import BentoContext, BentoGrid, BentoCard, BentoCardSpec, BentoMetric

root = tk.Tk()
root.geometry("800x600")

# Setup context
context = BentoContext(
    theme={"bg": "#F5F5F7", "card": "#FFFFFF", "line": "#E5E5E7", "text": "#1D1D1F", "accent": "#0071E3"}
)

# Create responsive grid
grid = BentoGrid(root, context=context)
grid.pack(fill="both", expand=True)

# Add cards
card1 = BentoCard(grid, context=context, title="System Status", icon="●")
BentoMetric(card1.body, context=context, value="99.9%", label="Uptime", trend="+0.2%").pack()
grid.add_card(card1)

card2 = BentoCard(grid, context=context, title="Full Width Alert", spec=BentoCardSpec(key="alert", span="wide"))
tk.Label(card2.body, text="All systems operational.", bg="#FFFFFF").pack()
grid.add_card(card2)

root.mainloop()
```

---

## 4. Selftest and Demo Gallery

- **Autonomous Selftest:**
  ```bash
  python3 -B -m glide_bento.selftest
  ```
  Executes 13 automated checks verifying token ranges, context fallbacks, greedy layout math, and component lifecycles.

- **Standalone Gallery Demo:**
  ```bash
  python3 -B -m glide_bento.demo
  ```
  Interactive component gallery with Light/Dark/Contrast theme switcher and Auto/1/2/3 column layout controls.

---

## 5. Design Contract

See [`BENTO_DESIGN_CONTRACT.md`](BENTO_DESIGN_CONTRACT.md) for the complete design contract, scale definitions, accessibility rules, and token specifications.
