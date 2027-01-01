# Glide Shell – guide for follow-up projects

Status as of 01.01.2027 · Glide 1.4.5 · Glide Shell 0.27.2 (compatible since 0.6.2) · Software catalog 2026.12.25

**Software catalog & brand asset maintenance (since 0.12.0):** `ECOSYSTEM_CATALOG.json` and the shared brand logos under `glide_shell/brand_assets/<id>.{svg,png}` are maintained offline as versioned framework assets (no GitHub requests at runtime). Updates or new ecosystem products follow a four-step workflow in Glide: (1) fetch official GitHub description with fetch date and update EN + DE entries, (2) verify master SVG SHA-256, strip any external `<!DOCTYPE>` (`symbols.inspect_svg` must pass) and render a 256 px PNG fallback (`symbols.inspect_png` must pass), (3) bump `catalog_version`, (4) verify T375/T376/T378 and roll out via a new framework checkpoint.

<p align="right"><a href="README.de.md">Deutsch</a></p>

The Glide Shell is the reusable Tk foundation from [Glide](../../../README.md): dialogs, timer ownership, transitions, controls including the neutral `HeaderCard` for identity and existing tool rows, menu bar, window geometry, system appearance, a redo stack, text fitting, a searchable action picker and data folder resolution. It knows nothing about Glide content. Your application supplies texts, colours, fonts and action IDs.

This guide is a **controlled translation** of [`README.de.md`](README.de.md). The German text applies if the two ever differ. Limits and decisions are set in the [shell concept §7](../../../docs/GLIDE_SHELL_FRAMEWORK_KONZEPT.md#7-paket-glide_shell-und-übernahme-in-folgeprojekte-d95-20112026) (German).


D115 requires left-aligned text and shared semantic spacing for downstream hosts. [Portable design contract](DESIGN_RICHTLINIEN.md#d115--left-aligned-text-and-shared-spacing). Since Shell 0.27.1, `ThemedAutoScrollbar.place_in_margin` and `margin_scrollbar_geometry` place scrollbars inside the existing outer margin lane (0 px content offset), and `WorkspaceHost` collapses empty `actionbar` containers.

## Requirements

- Python 3 with `tkinter`; tested with Python 3.14.5 and Tk 9.1.0 on macOS, Linux and Windows.
- No other dependency. Every file is licensed under `MPL-2.0`.

## Adopting the shell

From a Glide checkout, with your project's source folder as the target:

```bash
python3 -B 01_Repository/Glide/scripts/pflege/shell_uebernehmen.py <your-project>/src
```

The tool copies `glide_shell/` including this guide and writes `glide_shell/SHELL_MANIFEST.json` (package version, source commit, SHA-256 per file).

- `--pruefen` (check) reports each file as `aktuell` (current), `veraltet` (outdated) or `verändert` (changed) and writes nothing.
- If you changed files in your copy, an update stops; only `--ersetzen` (replace) overwrites them.
- Your own files in the folder stay where they are.
- `--mit-bento` also takes over `glide_bento/` with `BENTO_MANIFEST.json`; the tool creates it only when the shell satisfies `SHELL_MIN_VERSION`.
- Then run `python3 -m glide_shell.conformance <your-project>/src`: checks layers, public modules, cycles and versions.

New project: [AI_GUIDE_NEW_PROJECTS.md](AI_GUIDE_NEW_PROJECTS.md). Moving an existing application: [AI_MIGRATION_EXISTING_APPS.md](AI_MIGRATION_EXISTING_APPS.md). Binding for both: [shell-first contract](DESIGN_RICHTLINIEN.md#5-shell-first-vertrag-d105-d106).

## Checking it on the target machine

```bash
cd <your-project>/src
python3 -m glide_shell.selftest
```

The self-test briefly opens a hidden Tk window and checks every building block with real Tk. Each line starts with `ok` or `FAIL`. Exit code 0 means everything passed; 2 means Tk could not open a window (for example without a display).

## Seeing an example

```bash
python3 -m glide_shell.demo
```

The demo host is a small app built only from shell building blocks: `HeaderCard` groups product identity and an existing action row on one card surface; the app also demonstrates a menu bar, a clock in its own timer scope with a short transition, a checkbox, a modal dialog, a counter with undo and redo as commands (`command_history`), a start through `app_host`, a window position kept on screen and light/dark following the system. Its source [`demo.py`](demo.py) shows the usage pattern.

## Building blocks

Import the building blocks one by one, for example `from glide_shell import modal_session, window_lifetime`. The package loads nothing on import.

| Module | Purpose | Main names |
|---|---|---|
| `modal_session` | Create dialogs, wait modally, return focus | `create_dialog`, `run_modal`, `wait_modal`, `modal_over` |
| `window_lifetime` | Timers belong to a widget and end with it | `scope_for`, `AfterScope` |
| `motion` | Short, interruptible transitions (at most 150 ms) | `Transitions`, `progress` |
| `custom_controls` | Theme-aware canvas controls | `GlideCheckbutton`, `GlideRadiobutton`, `GlideListbox`, `GlideScale`, `ThemedAutoScrollbar` |
| `desktop_adapter` | Menu bar, keyboard shortcuts, platform, clipboard | `build_menu_tree`, `format_accelerator`, `platform_name`, `launch_path` |
| `window_geometry` | Geometry strings, keep windows on the work area | `parse`, `format_geometry`, `clamp`, `keep_visible`, `place_over`, `usable_area`, `window_rectangle` (0.24.0) |
| `system_appearance` | Interpret the system's light/dark mode | `tk_is_dark`, `windows_is_dark`, `linux_is_dark`, `resolve` |
| `redo_history` | Redo stack next to your undo stack | `RedoHistory` |
| `text_fit` | Fit text to a character limit or pixel width, align marker widths | `clip`, `fit`, `settled_wrap_width`, `follow_width` (0.24.0), `aligned_markers` |
| `action_picker` | Searchable picker over the entries of an existing menu | `entries`, `search`, `grouped`, `first_enabled` |
| `runtime_paths` | Data and cache folders by platform convention, environment variable and pointer file | `platform_data_dir`, `platform_cache_dir`, `resolve_base` |
| `command_history` | Undo and redo for command objects or state snapshots, with a rollback path on failure | `Command`, `CommandHistory` (`execute`, `record`, `undo`, `redo_step`) |
| `app_host` | Start the main window: steps before Tk, startup checks, placeholder, controller, menu bar, shortcuts, close path, `SIGTERM` shutdown | `AppHost`, `bind_shortcuts`, `primary_shortcuts`, `attach_menubar`, `install_close`, `install_signal_shutdown` |

Since Shell 0.14.3, a new installation replaces the previous process signal owner. A cancelled close rearms graceful handling. A second signal during a blocked cleanup callback still forces process termination.
| `compat` | Version checks for consumers (since 0.7.0) | `require_shell`, `compatible`, `ShellVersionError` |
| `conformance` | Architecture check of your project (layers, public modules, cycles, versions) | `check_project`, `python -m glide_shell.conformance <folder>` |
| `showcase` | Gallery registry: every general component with builder, states and usage | `ShowcaseRegistry`, `ShowcaseEntry`, `shell_entries` |
| `custom_controls` (0.9.0) | Action target, drop feedback and optical glyph positioning | `ActionHandle`, `DropIndicator`, `symbol_ink_offset` |
| `spellcheck` | Spell-checking contract without its own engine; the host chooses the engine (since 0.8.0) | `SpellChecker`, `WordListChecker`, `LayeredChecker`, `words`, `misspelled`, `probe_backends` |
| `design_contract` (0.22.1) | Neutral Tk-free semantic design contract (D115): canonical roles for spacing, insets, type, component metrics, icon size, radii and borders with scaling rules and a reasoned exclusion list; Bento projects the roles, hosts adopt them explicitly |
| `color_roles` (0.10.0) | Colour-role contract and theme provider: neutral light/dark, brand accent, WCAG check | `CORE_ROLES`, `neutral_theme`, `with_accent`, `validate`, `ThemeProvider` |
| `settings_registry` (0.10.0, categories 0.16.0) | Describe, validate and group settings; categories, cards, draft, navigation and search for the shared settings surface (`glide_bento.settings_view`); the host keeps its own storage | `Setting`, `SettingsRegistry`, `shell_settings`, `framework_info` |
| `licensing` (0.17.0) | Offline licence and entitlement contract: tiers, `glide-license` document, `Entitlements` (`is_entitled`, `require`); no own cryptography, the host injects the signature verifier with a public key |
| `controls` (0.10.0; `HeaderCard` 0.13.0) | General controls and a shared header-card surface with colour roles | `ShellButton`, `SearchField`, `Tooltip`, `Toolbar`, `HeaderCard` |
| `workspaces` (0.10.0, sidebar 0.16.0, host adapter 0.20.0–0.21.2) | Product areas as workspaces: navigation, lazy views, actions, status line, teardown; shared sidebar Expanded → Compact → Hidden with one toggle, fixed settings footer, optional `navigation_factory`/`show_actionbar`/`show_status` (without empty `rechts` wrapper from 0.21.2)/`set_labels()`, central temporary suppression (`set_sidebar_suppressed`), `_nav_state` restore, transactional `set_sidebar_state`, responsive narrowing kept apart from the stored choice; bindtag-compliant wheel and trackpad routing with pre-class native boundary ownership (preserving horizontal `<TouchpadScroll>`). Since 0.23.0, optional `settings_button_factory(parent, host)` to style and lay out the Settings button inside the fixed footer. | `Workspace`, `WorkspaceRegistry`, `WorkspaceHost`, `next_sidebar_state`, `effective_sidebar_state`, `migrate_sidebar_state`, `ScrollRouter` |
| `software_catalog` (0.11.0) | Software catalogue and product manifests (`ECOSYSTEM_CATALOG.json`), app and system information, no network | `load_ecosystem`, `Product`, `Catalog`, `AppInfo`, `system_info`, `open_link` |
| `symbols` (0.11.0) | Symbol contract, providers, favourites, safe SVG/PNG checks | `Symbol`, `SymbolRegistry`, `SymbolState`, `inspect_svg`, `inspect_png` |
| `symbol_picker` (0.11.0) | Symbol picker with categories, search, favourites, preview and bounded cache | `SymbolPicker` |
| `resources` (0.11.0) | Bounded caches with key, budget, eviction and statistics | `BoundedCache`, `cache_key` |
| `background` (0.11.0) | Bounded background jobs delivered on the Tk thread | `TaskQueue`, `Job` |

Updating an existing copy from 0.6.2: [UPDATING.md](UPDATING.md).

A start with app host and command history, as in the demo host:

```python
from glide_shell import app_host, command_history

class App:
    def __init__(self, root):
        self.history = command_history.CommandHistory()
        platform = app_host.platform_of(root.tk.call("tk", "windowingsystem"))
        app_host.bind_shortcuts(root, app_host.primary_shortcuts("z", lambda _e: self.history.undo(), platform), platform)
        app_host.install_close(root, root.destroy, platform)
        app_host.install_signal_shutdown(root, root.destroy)

app_host.AppHost(preflight=(lambda root: None,)).run(App)
```

For AI agents building a new project on the shell, the complete workflow with processes, design rules and checks is in [`AI_GUIDE_NEW_PROJECTS.md`](AI_GUIDE_NEW_PROJECTS.md) (German: [`KI_ANLEITUNG_NEUE_PROJEKTE.md`](KI_ANLEITUNG_NEUE_PROJEKTE.md)); a ready start prompt for the first session is in [`STARTPROMPT_KI.md`](STARTPROMPT_KI.md).

A pattern from the demo host: schedule a window's timers and transitions through the same scope so that nothing keeps running after it closes.

```python
from glide_shell import motion, window_lifetime

scope = window_lifetime.scope_for(root)
transitions = motion.Transitions(scope.after, scope.cancel)
transitions.start("clock", lambda value: label.configure(fg=accent if value < 1 else text))
```

## Limits

- No separate repository and no separate release. Changes are made in Glide; you take over new versions with the tool above.
- Some names carry `glide` for compatibility (`_glide_after_scope`, `GlideCheckbutton` …).
- The shell's runtime messages for developers are in English.
