# Updating an existing shell copy

Status as of 11.12.2026 · Glide 1.3.1 (local development candidate; latest published prerelease v1.2.1) · Glide Shell 0.17.0 (path from 0.6.2) · Glide Bento 0.8.0 · License MPL-2.0 · [Deutsche Fassung](AKTUALISIERUNG.md)

This contract applies to follow-up projects that keep `glide_shell` as a managed copy with `SHELL_MANIFEST.json` (STEPS and Chess & Chains record shell 0.6.2 from Glide commit `7dcd8dc0` in their `SHELL_MANIFEST.json`, checked on 28.11.2026). It describes what changes, how to update and how to return to the previous state.

## 1. Compatibility

- `SHELL_COMPAT_SINCE` stays **0.6.2**. Between 0.6.2 and 0.13.0 no public function, class or method was removed and no parameter was renamed or reordered. The framework checkpoint checks this mechanically (`interface_changes`: `removed` and `changed` are empty).
- A host that uses only the public names of 0.6.2 runs unchanged after the update. T376 proves this with an artificial 0.6.2 host. It is **not** proven for STEPS or Chess & Chains themselves; their E07 tasks check that with their own regression tests.
- New parameters have defaults (`AppHost(on_callback_error=None)`). Behaviour without these arguments is unchanged.
- Data formats of follow-up projects are not affected; the shell writes no application data.

## 2. What is new

| Version | New | For follow-up projects |
|---|---|---|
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
| 0.15.0 | `workspaces`: sidebar contract (D113) with `sidebar_state`, `on_sidebar_state`, `on_settings`, `labels`, `compact_below`, `hide_below`, `make_sidebar_toggle`, `set_sidebar_state`, `set_available_width`, `Workspace.icon`; `ScrollRouter`; `controls.parent_surface` | Replace header buttons for sidebar, narrow sidebar, theme and settings with the Shell toggle and footer; carry over `sidebar_visible`/`sidebar_narrow` with `migrate_sidebar_state`; replace own wheel bindings with `ScrollRouter.register`. All new parameters have defaults. The toggle is the first child of `actionbar`; hosts that look up action buttons by child order skip `sidebar_toggle` (`toggle_in_actionbar=False` keeps the action bar as before). |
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
