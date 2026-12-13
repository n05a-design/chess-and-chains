---
name: chess-ui-engineering
description: UI engineering contract for Chess & Chains built on Glide Shell 0.17.0 and Glide Bento 0.8.0 (AppHost, single Tk root, window_lifetime.AfterScope, modal_session dialogs, GameController authority, runtime_paths). Use when editing src/chess_and_chains/ui/ or storage/paths.py.
---

# Chess & Chains UI Engineering

Chess & Chains uses **Glide Shell 0.17.0 and Glide Bento 0.8.0** (`src/glide_shell/`) as its neutral desktop host layer.

## References

- Glide Shell Guide: [KI_ANLEITUNG_NEUE_PROJEKTE.md](../../../src/glide_shell/KI_ANLEITUNG_NEUE_PROJEKTE.md)
- Application Host & UI: [app.py](../../../src/chess_and_chains/ui/app.py)
- Architecture Boundaries: [ARCHITECTURE.md](../../../docs/architecture/ARCHITECTURE.md)

## Rules

- Use `OwnerSvgPieces` for board, material and appearance artwork. It selects the floor band for PNG and shares assets per Tk root. Create and release images on the Tk thread. Keep caches bounded and clear renderer-owned references through the existing window lifecycle. See the [rendering contract](../../../docs/development/PIECE_RENDERING.md).

- Always launch through `glide_shell.app_host.AppHost` (`create_app_host` / `launch`) with a single `tk.Tk` root.
- Manage all UI timers through `window_lifetime.AfterScope` (`self.scope.after(...)`), never raw unowned `root.after` loops that survive destruction.
- Use the application-owned Glide TaskQueue for study opening. Workers own short-lived read-only SQLite snapshots. Window or workspace cancellation stops per-request work, and the D110 barrier waits before releasing the profile. Check the revision again before persisting a node selection. Keep the requested node in the request, use AfterScope for tree batches, and keep edits disabled until the current tree is ready.
- Update only the resource status, daily puzzle and engine actions from provisioning callbacks. Keep the error detail visible on Home, and use the D110 barrier for pack and provisioning jobs. See the [startup performance report](../../../docs/reports/2026-12-12_V05-E3-startup-resource-performance.md).
- Run all modal dialogs through `glide_shell.modal_session` (`create_dialog`, `run_modal`, `wait_modal`, `remember_focus`, `return_focus`).
- Keep `GameController` as the single authoritative source of truth for chess move undo/redo; never maintain a second conflicting move undo stack.
- Keep `chess_and_chains.chess`, `game`, `engines`, and `puzzles` completely free of `tkinter` and `glide_shell` imports.
- Never edit files inside `src/glide_shell/` manually; update only via `shell_uebernehmen.py`.
- Global navigation is the Glide Shell sidebar (three states, settings button at the bottom). Workspaces with their own side panel go into `OWN_SIDE_PANEL_WORKSPACES` (`Workspace.sidebar=False`); never build a second navigation state machine and never mix `nav_sidebar_state` with the board panel (`sidebar_visible`, `sidebar_narrow`). Navigation must not reset game, clocks, variation, ply or orientation ([ADR-010](../../../docs/decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md)).
- One scroll router per window: register scroll areas with `glide_shell.workspaces.ScrollRouter` (`ui/scroll_routing.py` is only a re-export).
- `SettingsView` (managed Bento file) binds the wheel app-wide and rebuilds its canvas on theme/language change: the host (`SettingsWindow._adopt_scroll_router`) re-registers the current canvas with the window's one ScrollRouter after every rebuild and replaces the view's `_wheel_on`/`_wheel_off` hooks so only the view's own app-wide wheel binding is ever removed (never a blanket `unbind_all`, which would drop foreign bindings; regression test in `tests/test_settings_window.py`); `_fit_header` narrows the search field on small windows. Never edit the managed file; report generic defects upstream.
- Appearance is transactional (V0.5.0): stored state, draft, visible preview and saved end state are separate. `apply_appearance(persist=False)` only previews (`ChessApp._preview_baseline` remembers the stored value per key); `_store_settings` never writes preview values; `apply_appearance(persist=True)` writes every explicitly passed key even when the preview already shows it; `revert_appearance_preview()` rolls back. `SettingsWindow` shows the draft live (coalesced `after`, Tk main thread), discards on Discard/close/Escape, keeps the draft on save errors, and releases listeners and preview images on destroy. Never write a second settings architecture; renderers (`theme_id`, `piece_set`, `board_perspective`, `board_design_choice`, `engine_settings`) follow the draft.
- Opening and Endgame Studio use the host scroll pane and retain their existing button order when action rows wrap. Keep table columns reachable by horizontal scrolling and prove that focused actions scroll into view.
- Apply locale previews through `ChessApp.apply_appearance()`. Relabel mounted controls in place, keep combobox ID order and selections, and avoid restarting study workers, resetting analysis or saving puzzle progress. Use the existing WorkspaceHost live views and SettingsView rollback path. [PQ06/PQ07](../../../docs/reports/2026-12-13_V05-localization-cross-platform-acceptance.md).
- Settings go through `ui/settings_window.py` (`SettingsView`, `product_pages`, `license_pages`); add a preference as a `Setting` in an existing category, never an empty category, never a premium lock on an existing free function.
- Remove `DashboardDialog` (`ui/dashboard_dialog.py`) only after a documented parity matrix proves every function, entry point, shortcut and empty/error state is available on Home or in a workspace (owner decision E4, [ADR-008](../../../docs/decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md)). Visual similarity alone is no reason to remove it.

The [Glide development contract](../../../GLIDE_DEVELOPMENT_CONTRACT.md) governs shared components and the 22-point closeout.

## App-owned dialog placement

Use the host's [place_dialog](../../../src/chess_and_chains/ui/dialogs.py)
with the existing Shell geometry API. Place a new dialog before mapping
it to preserve the owning window's context. Keep OS file and message
dialogs on their native parent path. Monitor work areas remain a Shell
responsibility.
