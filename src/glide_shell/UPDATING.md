# Updating an existing shell copy

Shell 0.21.2 / Bento 0.10.2: local G6.2 extension and hardening (R01–R10) of `WorkspaceHost` (`navigation_factory`, `show_actionbar`, `show_status` omitting the unused `rechts` wrapper when both are false plus protecting a factory returning `host.area` directly, `set_labels()`, central temporary suppression via `set_sidebar_suppressed()`, external navigation restore via `_nav_state`, `_restore_nav_map()` on `sidebar_canvas` `<Map>`, transactional `on_sidebar_state`) and bindtag-compliant `ScrollRouter` routing with pre-class boundary ownership for native widgets (including horizontal `<TouchpadScroll>`), fully backward compatible since `0.6.2`. Adopt only from a qualified, approved Git-blob checkpoint. Historical checkpoints remain unchanged.

Status as of 01.01.2027 · Glide 1.4.5 (development state after the published prerelease 1.4.5) · Glide Shell 0.27.2 (path from 0.6.2) · Glide Bento 0.16.2 · License MPL-2.0 · [Deutsche Fassung](AKTUALISIERUNG.md)

This contract applies to follow-up projects that keep `glide_shell` as a managed copy with `SHELL_MANIFEST.json` (STEPS and Chess & Chains record shell 0.6.2 from Glide commit `7dcd8dc0` in their `SHELL_MANIFEST.json`, checked on 28.11.2026). It describes what changes, how to update and how to return to the previous state.

## 1. Compatibility

- `SHELL_COMPAT_SINCE` stays **0.6.2**. Between 0.6.2 and 0.13.0 no public function, class or method was removed and no parameter was renamed or reordered. The framework checkpoint checks this mechanically (`interface_changes`: `removed` and `changed` are empty).
- A host that uses only the public names of 0.6.2 runs unchanged after the update. T376 proves this with an artificial 0.6.2 host. It is **not** proven for STEPS or Chess & Chains themselves; their E07 tasks check that with their own regression tests.
- New parameters have defaults (`AppHost(on_callback_error=None)`). Behaviour without these arguments is unchanged.
- Data formats of follow-up projects are not affected; the shell writes no application data.

## 2. What is new

| Version | New | For follow-up projects |
|---|---|---|
| 0.27.2 | `ScrollRouter` binds only wheel sequences known to the running Tk. Closed toplevels are fully released on Tk 8.6. | No change needed. Tk 9 behaviour and the public interface are unchanged. |
| 0.27.1 | `widget_focus_inset`, `margin_scrollbar_geometry(..., right_inset=0)` and `ThemedAutoScrollbar.place_in_margin(..., inset=0, top_inset=None, bottom_inset=None, right_inset=None, min_width=8)` preserving canvas focus borders (`highlightthickness=2`) and defining `extra_inset`; `design_contract` V2 (55 semantic layout roles + `row_height()`); checkpoints bundle `tools/glide_layout_qa.py` (`QA_CONTRACT_VERSION = "1.1.0"`, 16 error classes) revision-bound. | Hosts can migrate `ScrollPane`/`BentoViewport` workarounds to `place_in_margin(..., inset=widget_focus_inset(canvas))` without removing focus rings and verify against `tools/glide_layout_qa.py`. |
| 0.25.0 | `margin_scrollbar_geometry` and `ThemedAutoScrollbar.place_in_margin` place scrollbars inside the outer margin lane without shrinking content width; `WorkspaceHost._sync_actionbar` collapses empty `actionbar` rows to `0 px`. | Hosts can replace manual `ScrollPane`/`BentoViewport` margin workarounds with `place_in_margin` and avoid double margins. |
| 0.24.2 | Conformance checks include relative imports. Windows adopt only active timers owned by their widget. | No host API change. |
| 0.24.1 | Default navigation keeps the focused row fully visible even at the end of the scroll range. | No migration needed. External navigation is unchanged. |
| 0.24.0 | `window_geometry.usable_area(parent)` returns the usable screen area without taskbar or Dock plus the title bar height, `window_rectangle(window)` the position of a window. `text_fit.follow_width(label)` wraps a label to its own width. `Workspace(listed=False)` opens an area without a navigation entry. Group headings in the navigation start on the text axis of the entries (D115). `shell_uebernehmen.py --host-auslassen PATH` skips folders without application code; files that Python cannot read become a finding instead of stopping the run. | Optional; hosts with their own screen area or wrapping code can drop it. Check the navigation once by eye: group headings move by a few pixels. |
| 0.23.2 | `modal_session.bring_to_front` focuses the dialog's remembered input field instead of the window and waits briefly until the field is displayed. A third window that takes the focus meanwhile keeps it. New: `window_geometry.place_over` keeps a dialog including its title bar inside the usable screen area. | No change required. |
| 0.23.1 | Settings button factories can supply tooltip text through `tooltip_text()`. Empty text suppresses the tooltip. | Optional. |
| 0.23.0 | Optional `settings_button_factory(parent, host)` on `WorkspaceHost` for styling and laying out the Settings row. | The shell manages the divider, tooltip and widget lifetime. The factory defaults to the standard appearance. |
| 0.22.1 | New module `design_contract` (Shell package 31, D115): Tk-free semantic design contract with 26 roles (spacing, insets, type, component metrics, icon size, radii, borders), scaling rules (`geometry`, `font`, `fixed`), `EXCLUDED` list, `scaled_font_size`, `validate` | Purely additive, backward compatible. Adopting hosts read roles via `design_contract.value(name)`; nothing changes until a host uses them |
| 0.21.2 | `WorkspaceHost._restore_nav_map()` binds `<Map>` on `sidebar_canvas` and reconfigures `_nav_window` and `scrollregion` when remapped at unchanged size (X11/Xvfb fix for Tk Canvas missing a `MapNotify` handler) | Compatible bugfix, backward compatible since `0.6.2` |
| 0.21.1 | `WorkspaceHost._build_right_area()` omits the unused `rechts` container when `show_actionbar=False`/`show_status=False`; `show()`, `set_theme()`, `close()` preserve a directly returned `host.area` | Pure layout flattening & lifecycle guard, backward compatible since `0.6.2` |
| 0.21.0 | `WorkspaceHost.set_sidebar_suppressed(suppressed)` integrated centrally into `sidebar_applies()`/`_apply_sidebar()`; `ScrollRouter`: pre-class boundary probe prevents single-event double-scrolling at native `Text`/`Listbox`/`Treeview` limits | Purely additive, backward compatible since `0.6.2`; existing callers unaffected |
| 0.20.1 | `WorkspaceHost`: external navigation restore via `_nav_state` after `sidebar=False`/compact window, transactional `on_sidebar_state` before state mutation; `ScrollRouter`: actual `bindtags()` evaluation & horizontal `<TouchpadScroll>` handling | Standard callers (including `None`-returning persistence hooks) stay backward compatible |
| 0.20.0 | `WorkspaceHost(..., navigation_factory=None, show_actionbar=True, show_status=True)`, `WorkspaceHost.set_labels()`, `ScrollRouter` ancestor guard | Optional persistent domain navigation adapter without destruction on state or theme changes; standard callers and Bento 0.10.2 unaffected |
| 0.7.0 | `compat`, `conformance`, `showcase` | version check, architecture check, gallery registry |
| 0.8.0 | `spellcheck` | spell-checking contract without an engine |
| 0.9.0 | `ActionHandle`, `DropIndicator`, `symbol_ink_offset` | handles, drop feedback, optical glyph centre |
| 0.9.1 | handle-axis rule (D108) | design rule, no code |
| 0.10.0 | `color_roles`, `settings_registry`, `controls`, `workspaces`; `AppHost.add_shutdown`/`shutdown`/`on_callback_error`; conformance rule `host-api` | theme provider, settings, button/search field/tooltip/toolbar, workspaces, ordered shutdown |
| 0.11.0 | `software_catalog` (with `ECOSYSTEM_CATALOG.json`), `symbols`, `symbol_picker`, `resources`, `background`; `showcase` with category and search | software catalogue and more programs, shared symbol picker, bounded caches, background jobs |
| 0.12.0 | `brand_assets/*.{svg,png}`, `validate_asset_path`, `resolve_logo_path`, `Catalog.logo_path`, complete `ECOSYSTEM_CATALOG.json` (`2026.11.29`) | Official product logos (Glide, STEPS, Chess & Chains) and full GitHub descriptions EN/DE offline across all hosts |
| 0.13.2 | HeaderCard | HeaderCard follows growing and shrinking slot content. Python source encodings remain supported by the host scan. |
| 0.13.1 | Hostscan | The host scan follows Python source-encoding rules, including a BOM or an encoding declaration. Invalid source and missing Shell names still produce findings. |
| 0.17.0 | `licensing`: offline licence and entitlement contract (`Entitlements`, `License`, format `glide-license` v1, tiers free/premium/ecosystem_premium/development, clock skew and last-seen time), no own cryptography; the host injects the signature verifier (D114 G3); Bento 0.8.0 `license_view` | Optional: create `Entitlements`, inject a verifier with a public key, guard protected actions with `require`. Without a verifier everything stays free |
| 0.16.0 | `settings_registry`: categories, cards, target model `STANDARD_CATEGORIES` (`SETTINGS_TEXTS.json`), `SettingsDraft`, `SettingsNavigation`, search, visibility, feature ids, host validation (D114); Bento 0.6.0 `settings_view.SettingsView` | Optional: replace an own settings page with `SettingsView`; register settings with `category` and cards, pass storage as `on_save`. All new fields have defaults; `normalize` also runs host validators (an invalid accent falls back to empty). |
| 0.15.1 | `Workspace.sidebar`, `WorkspaceHost.sidebar_applies()` | A workspace with its own side panel sets `sidebar=False`; the Shell sidebar stays hidden there while the stored choice and the toggle stay unchanged. Default `True`, existing hosts are unaffected. |
| 0.16.0 | `workspaces`: sidebar contract (D113) with `sidebar_state`, `on_sidebar_state`, `on_settings`, `labels`, `compact_below`, `hide_below`, `make_sidebar_toggle`, `set_sidebar_state`, `set_available_width`, `Workspace.icon`; `ScrollRouter`; `controls.parent_surface` | Replace header buttons for sidebar, narrow sidebar, theme and settings with the Shell toggle and footer; carry over `sidebar_visible`/`sidebar_narrow` with `migrate_sidebar_state`; replace own wheel bindings with `ScrollRouter.register`. All new parameters have defaults. The toggle is the first child of `actionbar`; hosts that look up action buttons by child order skip `sidebar_toggle` (`toggle_in_actionbar=False` keeps the action bar as before). |
| 0.13.0 | `controls.HeaderCard` with `identity`, `compact` and `tools` areas | Shared neutral header/tools surface; identity and tools remain host-owned content |

Glide Bento 0.5.2 requires shell ≥ 0.12.0. The tool refuses a Bento copy next to an older shell, so shell and Bento are updated together. For STEPS and Chess & Chains it is the first Bento adoption.

## 3. Host requirements from 0.10.0

- Colours: a role dictionary with `color_roles.CORE_ROLES`. `color_roles.validate` reports missing roles and contrast below WCAG 2.2 AA. A brand colour comes through `with_accent` or `ThemeProvider(accent=...)`, never through constants inside components.
- Fonts: `custom_controls.set_font_provider`, as before.
- Header: `HeaderCard` (since 0.13.0) provides `identity`, `compact` and `tools` areas. The host chooses their content and actions; the shell remains product-neutral and independent of Bento.
- Settings: the host keeps its own storage format. `SettingsRegistry` only describes, validates and groups; unknown keys are kept.
- Workspaces: product views are registered as `Workspace(id, title, factory)`. The shell knows no data model.

## 4. Procedure

1. Secure the follow-up project's working state (Git commit or copy).
2. Check without writing:
   `python3 -B tools/shell_uebernehmen.py --pruefen --mit-bento <project>/src`
   The output lists outdated, missing and locally modified files. "Host-Vertrag" lists every import of a name the new shell does not have (recursively across all host modules under `<project>/src`, excluding managed framework folders).
3. Update with a backup:
   `python3 -B tools/shell_uebernehmen.py --mit-bento --sicherung <folder-outside> <project>/src`
   The tool refuses on local changes to the copy, on a downgrade, on host imports of missing names, on an incompatible shell/Bento combination and on foreign files with the same name. Host product files are never overwritten; if a step fails – including a failure during the subsequent Bento adoption – the entire previous state of shell and Bento is rolled back automatically.
4. Verify: `python -m glide_shell.selftest` (16/16), `python -m glide_bento.selftest` (16/16), `python -m glide_shell.conformance <src>` (conform) and the project's own regression tests.
5. Return if needed: `python3 -B tools/shell_uebernehmen.py --zurueck <backup-folder> <project>/src` restores the backed-up state byte for byte. A modified backup is refused. When returning to a backup without Bento, the tool removes the subsequently installed Bento package if its manifest matches the files. Local changes or unmanaged files block this rollback. Use the backup directory printed during adoption.

## 5. Limits

- Verified on Windows 11 with Tk 9 and artificial data. Native macOS and Linux and the real follow-up projects are open (E06, E07).
- `--commit` reads an older source; the host contract is not checked in that case.
- The shell is pre-1.0. Compatible additions remain possible until stabilisation after E07; breaking changes only with a raised `SHELL_COMPAT_SINCE` and an entry here.
