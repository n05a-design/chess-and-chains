"""Offline Tk desktop prototype: two players, bot mode (mock/user engine), puzzles.

The UI never talks to a UCI process directly: all game flow goes through
``game.GameController``; bot searches run on its worker thread and results
are applied by polling on the Tk main thread.
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import gc
import logging
import signal
import sqlite3
import threading
import time
import tkinter as tk
from functools import partial
from queue import Empty, SimpleQueue
from weakref import proxy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tkinter import filedialog, font, messagebox, simpledialog, ttk
from typing import Callable, Sequence
from uuid import uuid4

from glide_shell import (
    action_picker,
    app_host,
    background,
    command_history,
    desktop_adapter,
    modal_session,
    motion,
    window_geometry,
    workspaces,
    window_lifetime,
)
from glide_bento.tokens import BentoTokens
from glide_shell.controls import HeaderCard
from glide_shell.custom_controls import (
    GlideCheckbutton,
    GlideListbox,
    GlideRadiobutton,
    ThemedAutoScrollbar,
)

from .. import DISPLAY_VERSION
from ..application.commands import (
    ApplicationBus, CommandAvailability, CommandContext, CommandId, CommandResult, CommandStatus, ConfirmationPrompt,
)
from ..application.errors import AppErrorInfo, CommandInputError, ErrorCategory, map_exception
from ..application.learning import TrainingCatalog, adaptive_queue
from ..application.library import LibraryKind, LibraryQuery, query_unified_library, require_library_revision
from ..application.navigation import AppRoute, NavigationState, OpenIntent, WorkspaceArea
from ..application.learning_analytics import (
    LearningFilter, cohort_weakness_profile, compare_custom_periods,
    difficulty_advice, learning_statistics, review_summary, summarize_chain_outcomes, weakness_profile,
)
from ..chess import (
    CapturedMaterial,
    ChessError,
    ChessGame,
    Color,
    GameStatus,
    Move,
    export_pgn,
    parse_fen,
    square_name,
    to_fen,
    to_san,
)
from ..chess.endgames import LocalEndgamePosition, endgame_exercise
from ..chess.position_identity import PositionPath
from ..chess.positions import PositionDraft, PositionIntent, PositionLaunchRequest
from ..chess.studies import StudyGame
from ..engines.analysis import AnalysisJob, AnalysisMode, AnalysisProgress, AnalysisRequest, AnalysisResult, AnalysisService, JobStatus
from ..engines.bot import EngineConfig, EngineConfigError, MoveProvider, UCIBot, resolve_engine_config
from ..engines.registry import EngineAvailability, EngineProfile, EngineRegistry
from ..engines.presets import BotPreset, load_presets
from ..engines.uci import UCIEngineError
from ..game import BotStatus, GameController, GameSetup, GameView, PlayMode
from ..game.clock import ClockTimeline, TimeControl
from ..game.session import EngineChange, GameSessionSnapshot, SessionLifecycle, SessionPhase
from ..i18n import Translator
from ..resources.bundled import BundleLookup, discover_bundle, is_product_package
from ..resources.provisioning import BUNDLED_ORIGIN, ProvisioningResult, matches_bundled_relocation, provision
from ..puzzles import (
    DEMO_PACK_ID, PackCancelled, PackError, PackLibrary, Puzzle, PuzzlePack, PuzzleSession, Verdict, load_demo_pack,
)
from ..puzzles.catalog import IndexedPuzzlePack, PuzzleSelection
from ..puzzles.personal import ExerciseGoal, ExerciseSource, PersonalExercise, position_mate_exercise
from ..puzzles.training import (
    AttemptStatus, ChainKind, DEMO_MATE_CHAIN, PuzzleKey, PuzzleSource, TrainingAttempt, TrainingChain, TrainingSession,
    demo_chain_catalog,
)
from ..storage.analysis_candidate import AnalysisTrainingCandidate
from ..storage.backup_bundle import open_profile, restore_backup, write_backup
from ..storage import Database, DataLayout, SavedGame, SessionConflict, Settings, SettingsError, StorageError, load_settings, save_settings
from .analysis_dialog import AnalysisDialog
from .appearance_dialog import AppearanceDialog
from .settings_window import SettingsWindow
from .atlas import PuzzleAtlas
from .board import BoardCanvas, Orientation
from .board_artwork import BoardArtwork, BoardArtworkError, BoardDesign
from .branding import apply_window_icon, draw_signet_canvas
from .captured_material import CapturedMaterialBar
from .coach_setup_dialog import CoachSetupDialog
from .glide_views import (
    AnalysisStudio, ChessHome, ConnectedLearningWorkspace, StudyWorkspace,
    component_gallery, shell_roles, software_view,
)
from .dialogs import (
    PositionDialog, ask_archive_tag, ask_exercise_details, ask_time_control,
    bind_button_enter as _bind_button_enter, place_dialog,
)
from .knowledge_dialog import KnowledgeDialog
from .library_dialog import UnifiedLibraryDialog
from .resources_dialog import ResourcesDialog
from .marble_board import MarbleBoardCanvas
from .pieces import OwnerSvgPieces, PieceRenderer, get_piece_set
from .position_editor import PositionEditorDialog, position_outcome_label
from .replay import ReplayDialog
from .studio_views import EndgameWorkspace, OpeningWorkspace, PositionWorkspace
from .text_board import TextBoardDialog
from .tk_compat import combobox_index, combobox_selection, relabel_combobox
from .scroll_routing import ScrollRouter
from .theme import (
    ACCENT_CHOICES,
    BACKGROUND_CHOICES,
    BUTTON_ROLES,
    COMPACT_DEFAULT_HEIGHT,
    COMPACT_DEFAULT_WIDTH,
    COMPACT_MIN,
    FONT_SCALE_CHOICES,
    FONT_WEIGHT_CHOICES,
    HEADER_DENSITY_COMPACT,
    HEADER_DENSITY_FULL,
    HEIGHT_DENSITY_COMPACT,
    HEIGHT_DENSITY_FULL,
    LIGHT_THEME,
    NORMAL_MIN,
    RADII,
    RADIUS_CHOICES,
    RADIUS_MAP,
    SIDEBAR_AUTO_NARROW_WIDTH,
    SIDEBAR_AUTO_RESTORE_WIDTH,
    SIDEBAR_RAIL_WIDTH,
    SIDEBAR_WIDTH,
    SPACING,
    THEME_OPTIONS,
    RoundedButton,
    RoundedSurfaceCard,
    ThemePalette,
    apply_optionmenu_theme,
    clip_button_text,
    flush_legacy_ttk_events,
    font_spec,
    install_shell_providers,
    install_ttk_theme,
    resolve_theme,
    toggle_partner_theme,
)

POLL_MS = 40
# Sidebar labels; the long workspace names stay as page titles (B11, dashboard finding B3).
NAV_LABEL_KEYS = {
    "home": "home.title", "board": "home.open_board", "training": "learning.workspace.title",
    "analysis": "analysis.workspace.title", "studies": "study.workspace.title",
    "openings": "opening.menu", "endgames": "endgame.title", "positions": "editor.title",
}
# Compact-state symbols of the global navigation (Glide Shell D113 nav contract).
NAV_ICONS = {
    "home": "\u2302", "board": "\u265E", "training": "\u25CE", "analysis": "\u2315",
    "studies": "\u25A4", "openings": "\u2659", "endgames": "\u265A", "positions": "\u229E",
}
# Workspaces that bring their own context side panel hide the global navigation
# there (Workspace.sidebar=False, Shell 0.15.1); owner decision 11.12.2026.
OWN_SIDE_PANEL_WORKSPACES = frozenset({"board"})
BOARD_PANEL_GLYPH = "\u25EB"  # board context side panel; the navigation keeps the Shell glyph
PANEL_GAP = SPACING[12]  # 12 px uniform outer margin and inter-card gap (Glide layout parity)
PUZZLE_RATING_RANGES: tuple[tuple[int, int | None], ...] = (
    (1000, 1199), (1200, 1599), (1600, 1999), (2000, None), (2500, 2999), (3000, None),
)
ProviderFactory = Callable[[BotPreset, Settings], MoveProvider]


def default_provider_factory(preset: BotPreset, settings: Settings) -> MoveProvider:
    config, _warning = resolve_engine_config(settings.engine_path)
    return UCIBot(config, preset)


class HeaderLogoCanvas(tk.Canvas):
    """Borderless monochrome header logo canvas matching Glide's header logo anatomy."""

    def __init__(self, master: tk.Misc, *, on_invoke: Callable[[], object], **kwargs) -> None:
        super().__init__(master, width=1, height=1, **kwargs)
        self._on_invoke = on_invoke
        self.bind("<Button-1>", self._handle_invoke)
        self.bind("<Return>", self._handle_invoke)
        self.bind("<space>", self._handle_invoke)

    def _handle_invoke(self, _event: tk.Event | None = None) -> str:
        self._on_invoke()
        return "break"

    def invoke(self) -> None:
        self._on_invoke()


class TabRail(tk.Frame):
    """The three workspace views as Glide rounded Canvas pills."""

    def __init__(
        self,
        master: tk.Misc,
        on_change,
        tabs: Sequence[tuple[str, str]],
        theme: ThemePalette = LIGHT_THEME,
        *,
        radius: int = RADII["chip"],
        scale_choice: str = "standard",
        weight_choice: str = "standard",
    ) -> None:
        super().__init__(master, background=theme.acetate, bd=0, highlightthickness=0)
        self._on_change = on_change
        self._tabs = tuple(name for name, _ in tabs)
        self._active = self._tabs[0]
        self._theme = theme
        self._radius = min(max(0, int(radius)), RADII["chip"])
        self._scale_choice = scale_choice
        self._weight_choice = weight_choice
        for index, (name, label) in enumerate(tabs):
            button = RoundedButton(
                self, name=name, text=label, command=lambda tab=name: self.set_active(tab),
                foreground=theme.ink, activeforeground=theme.paper, activebackground=theme.ink,
                hover_bg=theme.hover, border_color=theme.line, focus_color=theme.focus_ink,
                carrier_bg=theme.acetate, radius=self._radius,
                padx=4, pady=7, takefocus=True, width=1,
            )
            self.grid_columnconfigure(index, weight=1)
            button.grid(row=0, column=index, sticky="ew", padx=(0, 4 if index < len(tabs) - 1 else 0))
            button.bind("<Return>", lambda _event, tab=name: self._activate(tab))
            button.bind("<KP_Enter>", lambda _event, tab=name: self._activate(tab))
            for key, step in (("Left", -1), ("Right", 1), ("Up", -1), ("Down", 1)):
                target = self._tabs[(index + step) % len(self._tabs)]
                button.bind(f"<{key}>", lambda _event, tab=target: self._activate(tab))
        self._paint()

    @property
    def active(self) -> str:
        return self._active

    def update_theme(
        self,
        theme: ThemePalette,
        *,
        radius: int | None = None,
        scale_choice: str | None = None,
        weight_choice: str | None = None,
    ) -> None:
        self._theme = theme
        if radius is not None:
            self._radius = min(max(0, int(radius)), RADII["chip"])
        if scale_choice is not None:
            self._scale_choice = scale_choice
        if weight_choice is not None:
            self._weight_choice = weight_choice
        self.configure(background=theme.acetate)
        self._paint()

    def _paint(self) -> None:
        theme = self._theme
        for name, button in self.children.items():
            selected = name == self._active
            styles = ("bold",) if selected else ()
            button.configure(
                background=theme.action_new_bg if selected else theme.tab_idle,
                foreground=theme.action_new_fg if selected else theme.ink,
                activeforeground=theme.acetate,
                activebackground=theme.ink,
                hover_bg=theme.action_new_bg if selected else theme.hover,
                border_color=theme.action_new_bg if selected else theme.line,
                focus_color=theme.focus_ink,
                carrier_bg=theme.acetate,
                radius=self._radius,
                font=font_spec(
                    "caption", *styles,
                    scale_choice=self._scale_choice, weight_choice=self._weight_choice,
                ),
            )

    def set_active(self, tab: str) -> None:
        if tab not in self._tabs:
            raise ValueError(f"Unknown game panel: {tab}")
        self._active = tab
        self._paint()
        self._on_change(tab)

    def _activate(self, tab: str) -> str:
        self.children[tab].focus_set()
        self.set_active(tab)
        return "break"



def flow_cells(widths: Sequence[int], available: int, gap: int) -> tuple[tuple[int, int], ...]:
    """Place items left to right and wrap before an item would exceed ``available``.

    Returns ``(row, column)`` per item. An item wider than the row starts its own
    row; nothing is clipped, the text stays complete (B15).
    """
    cells: list[tuple[int, int]] = []
    row = column = 0
    used = 0
    for width in widths:
        needed = width if column == 0 else used + gap + width
        if column > 0 and needed > available:
            row, column, used = row + 1, 0, width
        else:
            used = needed
        cells.append((row, column))
        column += 1
    return tuple(cells)


def board_title_key(design: str, perspective: str, piece_set: str) -> str:
    """Catalog key of the board heading for the active design and piece set.

    Each registered set names itself; before P1.4-C the classic set was shown
    as "Original" because only the top view had its own heading.
    """
    if perspective == "3d" and design == "marble":
        return "board.marble_pieces"
    if design == "custom":
        return "board.custom_pieces"
    suffix = {"top": "top_pieces", "classic": "classic_pieces"}.get(get_piece_set(piece_set).set_id, "pieces")
    return f"board.marble_2d_{suffix}" if design == "marble" else f"board.{suffix}"

class ChessApp:
    def __init__(
        self,
        root: tk.Tk,
        *,
        data_layout: DataLayout | None = None,
        provider_factory: ProviderFactory = default_provider_factory,
        locale: str | None = None,
        puzzle_pack: PuzzlePack | None = None,
        board_artwork: BoardArtwork | None = None,
        piece_renderer: PieceRenderer | None = None,
        host: app_host.AppHost | None = None,
        home_on_start: bool = False,
        offline_bundle: BundleLookup | None = None,
    ) -> None:
        self.root = root
        self._host = host
        install_shell_providers()
        self.scope = window_lifetime.scope_for(root)
        self.transitions = motion.Transitions(self.scope.after, self.scope.cancel)
        self.ui_history = command_history.CommandHistory(limit=50)
        self.navigation = NavigationState()
        self._analysis_dialog_job: AnalysisJob | None = None
        self.command_bus = self._build_command_bus()
        self.platform = app_host.platform_of(str(root.tk.call("tk", "windowingsystem")))
        self._board_artwork = board_artwork
        self._custom_board_artwork = board_artwork
        self._cli_piece_override = piece_renderer is not None
        self.layout = data_layout
        self.settings_warning: str | None = None
        self._preview_baseline: dict[str, object] = {}  # unsaved live-preview keys -> stored values
        database_warning: str | None = None
        self._profile_lock = open_profile(data_layout) if data_layout is not None else None
        if data_layout is not None:
            self.settings, self.settings_warning = load_settings(data_layout.settings)
            try:
                self.db: Database | None = Database.open(data_layout.database)
            except StorageError as error:
                # Never modify a database we cannot handle; run without persistence.
                self.db = None
                database_warning = str(error)
        else:
            self.settings, self.db = Settings(), None
        self._corner_radius: int = RADIUS_MAP.get(self.settings.radius_choice, 12)
        self.theme = resolve_theme(
            self.settings.theme_id,
            root,
            accent=self.settings.accent_choice,
            background=self.settings.background_choice,
        )
        install_ttk_theme(
            root,
            self.theme,
            scale_choice=self.settings.font_scale_choice,
            weight_choice=self.settings.font_weight_choice,
        )
        self._theme_callbacks: list[Callable[[ThemePalette], None]] = []
        self._menus: list[tk.Menu] = []
        self._overflow_menu: tk.Menu | None = None
        self.sidebar_visible: bool = self.settings.sidebar_visible
        self._sidebar_narrow: bool = self.settings.sidebar_narrow
        self._sidebar_auto_narrow: bool = False
        self._board_focus: tk.Misc | None = None
        self._compact_mode: bool = False
        self._compact_normal_geometry: str = ""
        self._header_density: str = "full"
        self._height_density: str = "full"
        self.t = Translator(locale or self.settings.locale)
        self.presets = load_presets()
        self._provider_factory = self._create_provider if provider_factory is default_provider_factory else provider_factory
        engine_warning = None
        try:
            self.engine_registry = EngineRegistry(data_layout.engine_registry if data_layout else None)
            legacy_paths = {Path(path).expanduser().absolute() for path in self.settings.registered_engine_paths}
            selected = self.settings.engine_profile_id
            if selected is None and self.settings.engine_path:
                path = Path(self.settings.engine_path).expanduser().absolute()
                selected = self._register_engine_path(path).engine_id
            for path in sorted(legacy_paths):
                self._register_engine_path(path)
            if legacy_paths or selected != self.settings.engine_profile_id:
                self._store_settings(engine_profile_id=selected, registered_engine_paths=())
        except (EngineConfigError, OSError) as error:
            self.engine_registry = EngineRegistry()
            engine_warning = str(error)
        self._analysis: tuple[str, AnalysisService] | None = None
        self._last_analysis_progress: AnalysisProgress | None = None
        from ..ai import ExplanationSessionCache
        self._coach_cache = ExplanationSessionCache(maximum_entries=32)
        self._puzzle_coach_queue: background.TaskQueue | None = None
        self._study_queue: background.TaskQueue | None = None
        self._puzzle_coach_job = None
        self._puzzle_coach_generation = 0
        self._puzzle_coach_cancel_event: threading.Event | None = None
        self._exercise_job: AnalysisJob | None = None
        self._exercise_generation = 0
        self.controller = GameController()
        self._unsubscribe_view = self.controller.subscribe(self._on_view)
        self._session_game = self.game
        self._saved_session: GameSessionSnapshot | None = None
        self._session_payload: str | None = None
        self._session_blocked = False
        self._session_conflict = False
        self._restoring_checkpoint = False
        self._library_favorites = False
        self._library_tag: str | None = None
        self.orientation: Orientation = "white"
        self.active_panel = "play"
        self._pack_library = PackLibrary(data_layout.packs) if data_layout is not None else None
        self._pack_queue: background.TaskQueue | None = None
        self._pack_cancel_event: threading.Event | None = None
        self._provisioning_queue: background.TaskQueue | None = None
        self._provisioning_cancel_event: threading.Event | None = None
        self._shutdown_requested = threading.Event()
        self._shutdown_poll_job = None
        self.offline_problems: tuple[str, ...] = ()
        self._offline_engine_failed = False
        self._offline_lookup = offline_bundle
        self._offline_pending = bool(offline_bundle and offline_bundle.bundle and self.layout is not None)
        self._bundled_engine_id: str | None = None
        self._session_waits_for_bundle = False
        self._pack_loading = False
        self.pack = puzzle_pack or load_demo_pack()
        self._puzzle_selection = self.pack.puzzles
        self._puzzle_themes = sorted({theme for puzzle in self.pack.puzzles for theme in puzzle.themes})
        self.puzzle_index = 0
        self.puzzle: PuzzleSession | None = None
        self._puzzle_recorded = False
        self._chain: TrainingSession | None = None
        self._chain_revision = 0
        self._puzzle_hint_stage = 0
        self._solved_puzzle_ids: set[str] = set()
        self._review_puzzle_ids: set[str] = set()
        self._provider_stale = False
        self._game_headers: dict[str, str] = {}
        self._closed = False
        self._resources_released = False
        self._text_board: TextBoardDialog | None = None
        self.interaction_text = tk.StringVar(root)
        self._board_feedback = ""
        self.panel_text = tk.StringVar(root)
        self.header_mode_text = tk.StringVar(root)
        self.action_state_text = tk.StringVar(root)
        self.clock_text = tk.StringVar(root)
        self.bot_text = tk.StringVar(root)
        self.puzzle_title_text = tk.StringVar(root)
        self.puzzle_meta_text = tk.StringVar(root)
        self.puzzle_feedback_text = tk.StringVar(root)
        self._puzzle_feedback: tuple[str, dict[str, object]] | None = None
        self.puzzle_coach_text = tk.StringVar(root)
        self.puzzle_progress_text = tk.StringVar(root)
        self.puzzle_history_text = tk.StringVar(root)
        self.puzzle_pack_text = tk.StringVar(root)
        self.puzzle_pack_feedback = tk.StringVar(root)
        self.mode_var = tk.StringVar(root, value=self.settings.play_mode)
        preset_ids = [p.id for p in self.presets]
        initial_preset = self.settings.bot_preset_id if self.settings.bot_preset_id in preset_ids else preset_ids[2]
        self.preset_var = tk.StringVar(root, value=self._preset_label(initial_preset))
        self._tooltip_window: tk.Toplevel | None = None
        self._tooltip_job: str | None = None
        self._play_button_keys: list[tuple[RoundedButton, str]] = []
        self._relayout_play_panel: Callable[[], None] | None = None
        self._wrap_labels: list[tk.Label] = []
        effective_renderer = (
            piece_renderer
            if piece_renderer is not None
            else OwnerSvgPieces(piece_set=self.settings.piece_set)
        )
        self._build(effective_renderer)
        self._build_menubar()
        if self._host is not None:
            self._host.add_shutdown(self._release_resources)
        self._bind_shortcuts()
        app_host.install_close(self.root, self.close, self.platform, scope=self.scope)
        self._refresh()
        self._poll_job = self.scope.after(POLL_MS, self._poll)
        if self.db is not None and self.db.recovered_from is not None:
            database_warning = self.t("library.recovered", file=self.db.recovered_from.name)
        session_message = self._restore_session()
        startup_messages = (database_warning, self.settings_warning, engine_warning, session_message)
        self.interaction_text.set("\n".join(message for message in startup_messages if message))
        if home_on_start:
            self.show_home()
        saved_pack = self.settings.last_pack_id
        if puzzle_pack is None and self._pack_library is not None and saved_pack not in (None, DEMO_PACK_ID):
            cancel_event = threading.Event()
            self._start_pack_task(partial(self._pack_library.open_catalog, saved_pack, cancel_event=cancel_event),
                                  cancel_event=cancel_event)
        if offline_bundle is not None:
            self._start_offline_provisioning(offline_bundle, open_pack=puzzle_pack is None)

    # ----- compatibility with W06 API ---------------------------------
    @property
    def game(self) -> ChessGame:
        return self.controller.game

    @property
    def redo_count(self) -> int:
        return int(self.controller.view().can_redo)

    # ----- construction ------------------------------------------------
    def _field_radius(self) -> int:
        if self._corner_radius <= 0:
            return 0
        if self._corner_radius >= 16:
            return 14
        return self._corner_radius

    def _register_theme(self, callback: Callable[[ThemePalette], None]) -> None:
        self._theme_callbacks.append(callback)
        callback(self.theme)

    def apply_appearance(
        self,
        *,
        theme_id: str | None = None,
        background_choice: str | None = None,
        accent_choice: str | None = None,
        radius_choice: str | None = None,
        font_scale_choice: str | None = None,
        font_weight_choice: str | None = None,
        animations_enabled: bool | None = None,
        hints_visible: bool | None = None,
        locale: str | None = None,
        sidebar_visible: bool | None = None,
        sidebar_narrow: bool | None = None,
        board_design_choice: str | None = None,
        board_perspective: str | None = None,
        piece_set: str | None = None,
        piece_view: str | None = None,
        persist: bool = True,
    ) -> ThemePalette:
        """Apply Glide theme, Themenfarbe, background, typography, and decoupled board settings."""
        previous_font = (self.settings.font_scale_choice, self.settings.font_weight_choice)
        changes: dict[str, object] = {}
        eff_theme = self.settings.theme_id if theme_id is None else theme_id
        eff_bg = self.settings.background_choice if background_choice is None else background_choice
        eff_acc = self.settings.accent_choice if accent_choice is None else accent_choice
        eff_rad = self.settings.radius_choice if radius_choice is None else radius_choice
        eff_scale = self.settings.font_scale_choice if font_scale_choice is None else font_scale_choice
        eff_weight = self.settings.font_weight_choice if font_weight_choice is None else font_weight_choice
        eff_anim = self.settings.animations_enabled if animations_enabled is None else bool(animations_enabled)
        eff_hints = self.settings.hints_visible if hints_visible is None else bool(hints_visible)
        eff_locale = self.settings.locale if locale is None else locale
        eff_sidebar_vis = self.sidebar_visible if sidebar_visible is None else bool(sidebar_visible)
        eff_sidebar_narrow = self._sidebar_narrow if sidebar_narrow is None else bool(sidebar_narrow)

        requested_set = piece_set
        if requested_set is None and piece_view is not None:
            if piece_view not in ("front", "top"):
                raise ValueError(f"Unknown piece view: {piece_view}")
            requested_set = "top" if piece_view == "top" else "original"
        if requested_set is not None and hasattr(self, "board"):
            target_set = get_piece_set(requested_set).set_id
            if target_set != self.board.piece_set:
                self.board.set_piece_set(target_set)
                self.top_material_bar.set_piece_set(target_set)
                self.bottom_material_bar.set_piece_set(target_set)
        if (
            board_design_choice is not None and hasattr(self, "board")
            and board_design_choice != self.board.board_design
        ):
            try:
                self.board.set_board_design(board_design_choice)  # type: ignore[arg-type]
            except (OSError, tk.TclError):
                self.board.set_board_design("standard")
                self.interaction_text.set(self.t("board.marble_unavailable"))
        if (
            board_perspective is not None and hasattr(self, "board")
            and board_perspective != self.board.perspective
        ):
            try:
                self.board.set_perspective(board_perspective)  # type: ignore[arg-type]
            except (OSError, tk.TclError):
                self.board.set_perspective("2d")
                self.interaction_text.set(self.t("board.marble_unavailable"))

        eff_design = (
            self.board.board_design
            if hasattr(self, "board") and self.board.board_design in ("standard", "marble")
            else self.settings.board_design_choice
        )
        eff_persp = (
            self.board.perspective
            if hasattr(self, "board") and self.board.board_design in ("standard", "marble")
            else self.settings.board_perspective
        )
        eff_piece_set = getattr(self.board, "piece_set", self.settings.piece_set)
        eff_piece = self.board.piece_view if hasattr(self, "board") else self.settings.piece_view

        effective: dict[str, object] = {}
        for key, val in (
            ("theme_id", eff_theme),
            ("background_choice", eff_bg),
            ("accent_choice", eff_acc),
            ("radius_choice", eff_rad),
            ("font_scale_choice", eff_scale),
            ("font_weight_choice", eff_weight),
            ("animations_enabled", eff_anim),
            ("hints_visible", eff_hints),
            ("locale", eff_locale),
            ("sidebar_visible", eff_sidebar_vis),
            ("sidebar_narrow", eff_sidebar_narrow),
            ("board_design_choice", eff_design),
            ("board_perspective", eff_persp),
            ("piece_set", eff_piece_set),
            ("piece_view", eff_piece),
        ):
            effective[key] = val
            if getattr(self.settings, key) != val:
                changes[key] = val

        locale_changed = locale is not None and locale != self.t.locale
        sidebar_changed = (sidebar_visible is not None and eff_sidebar_vis != self.sidebar_visible) or (
            sidebar_narrow is not None and eff_sidebar_narrow != self._sidebar_narrow
        )

        if persist:
            # Explicitly requested keys are always written, even when a live preview
            # already shows them in memory (the preview is not the stored state).
            # Preview keys that were not requested stay unsaved.
            requested = {
                key for key, given in (
                    ("theme_id", theme_id), ("background_choice", background_choice),
                    ("accent_choice", accent_choice), ("radius_choice", radius_choice),
                    ("font_scale_choice", font_scale_choice), ("font_weight_choice", font_weight_choice),
                    ("animations_enabled", animations_enabled), ("hints_visible", hints_visible),
                    ("locale", locale), ("sidebar_visible", sidebar_visible), ("sidebar_narrow", sidebar_narrow),
                    ("board_design_choice", board_design_choice), ("board_perspective", board_perspective),
                    ("piece_set", piece_set), ("piece_view", piece_view),
                ) if given is not None
            }
            if requested & {"piece_set", "piece_view"}:
                requested |= {"piece_set", "piece_view"}
            for key in requested & set(self._preview_baseline):
                changes[key] = effective[key]
            self._store_settings(**changes)
        elif changes:
            for key in changes:
                self._preview_baseline.setdefault(key, getattr(self.settings, key))
            self.settings = replace(self.settings, **changes)
            for key in [k for k, base in self._preview_baseline.items() if getattr(self.settings, k) == base]:
                del self._preview_baseline[key]

        if locale_changed:
            selected_preset = self._selected_preset()
            self.t = Translator(eff_locale)
            if hasattr(self, "board"):
                self.board.t = self.t
            self.root.title(f'{self.t("app.window_title")} · {DISPLAY_VERSION}')
        if sidebar_changed:
            self.sidebar_visible = eff_sidebar_vis
            self._sidebar_narrow = eff_sidebar_narrow
            if self._compact_mode and self.sidebar_visible:
                self.leave_compact_mode()

        self._corner_radius = RADIUS_MAP.get(eff_rad, 12)
        palette = resolve_theme(
            eff_theme,
            self.root,
            accent=eff_acc,
            background=eff_bg,
        )
        if palette != self.theme or previous_font != (eff_scale, eff_weight):
            install_ttk_theme(
                self.root,
                palette,
                scale_choice=eff_scale,
                weight_choice=eff_weight,
            )
        self.theme = palette
        self.root.configure(background=palette.window)
        for callback in self._theme_callbacks:
            callback(palette)
        self.tab_rail.update_theme(
            palette,
            radius=self._field_radius(),
            scale_choice=eff_scale,
            weight_choice=eff_weight,
        )
        if locale_changed:
            self._relabel_navigation()
        else:
            self._desktop.set_theme(shell_roles(palette))
        self._workspace_changed(self._desktop.current)
        self._sync_board_controls()
        if sidebar_changed:
            self._apply_sidebar_visibility()
        else:
            self.refresh_sidebar_rail()
        if locale_changed:
            self.pack_header_controls()
            self._refresh_play_locale(selected_preset.id)
            self._refresh_puzzle_locale()
            self._refresh()
        if self._relayout_play_panel is not None:
            self._relayout_play_panel()
        if hasattr(self, "menubar"):
            self._build_menubar()
        self._settle_header_card()
        return palette

    def _settle_header_card(self) -> None:
        """Schedule a HeaderCard relayout after font, radius, or theme changes.

        Shell 0.13.3 sets ``HeaderCard._body_window`` to ``height=0`` so dynamic
        height growth propagates naturally without a synchronous ``update_idletasks()``.
        """
        self.header_card.schedule_layout()

    def apply_theme(self, theme_id: str, *, persist: bool = True) -> ThemePalette:
        """Apply light, dark, glass, dopamine, pixel, contrast, minimal, or system theme."""
        return self.apply_appearance(theme_id=theme_id, persist=persist)

    def open_appearance_dialog(self, *, modal: bool = True) -> AppearanceDialog:
        """Deprecated legacy dialog; the UI opens ``open_settings("appearance")`` instead."""
        cur_design = self.board.board_design if hasattr(self, "board") else self.settings.board_design_choice
        cur_persp = self.board.perspective if hasattr(self, "board") else self.settings.board_perspective
        cur_piece_set = getattr(self.board, "piece_set", self.settings.piece_set)
        cur_piece = self.board.piece_view if hasattr(self, "board") else self.settings.piece_view
        return AppearanceDialog(
            self.root,
            self.t,
            self.theme,
            theme_id=self.settings.theme_id,
            background_choice=self.settings.background_choice,
            accent_choice=self.settings.accent_choice,
            radius_choice=self.settings.radius_choice,
            font_scale_choice=self.settings.font_scale_choice,
            font_weight_choice=self.settings.font_weight_choice,
            animations_enabled=self.settings.animations_enabled,
            hints_visible=self.settings.hints_visible,
            locale=self.t.locale,
            sidebar_visible=self.sidebar_visible,
            sidebar_narrow=self._sidebar_narrow,
            board_design_choice=cur_design,
            board_perspective=cur_persp,
            piece_set=cur_piece_set,
            piece_view=cur_piece,
            has_custom_board=self._custom_board_artwork is not None,
            on_open_engine=self._open_engine_dialog,
            on_apply=lambda **kw: self.apply_appearance(**kw, persist=True),
            on_preview=lambda **kw: self.apply_appearance(**{k: v for k, v in kw.items() if k != "persist"}, persist=False),
            modal=modal,
        )

    def _theme_menu_entries(self) -> list[tuple]:
        t = self.t
        chk = action_picker.check_label
        current_theme = self.settings.theme_id
        current_accent = self.settings.accent_choice
        current_bg = self.settings.background_choice
        current_rad = self.settings.radius_choice
        current_scale = self.settings.font_scale_choice
        current_weight = self.settings.font_weight_choice

        theme_items: list[tuple | None] = []
        for tid, tkey in THEME_OPTIONS:
            active = (current_theme in ("light", "w06-provisional")) if tid == "light" else (current_theme == tid)
            theme_items.append((chk(t(tkey), active), lambda selected=tid: self.apply_theme(selected), "", f"theme_{tid}"))
            if tid == "system":
                theme_items.append(None)

        return [
            (t("header.settings"), self.open_settings, desktop_adapter.format_accelerator(","), "settings"),
            (t("menu.appearance"), lambda: self.open_settings("appearance"), "", "appearance"),
            None,
            (t("menu.theme"), theme_items),
            (t("theme.accent.menu"), [
                (chk(t(akey), current_accent == aid), lambda selected=aid: self.apply_appearance(accent_choice=selected), "", f"accent_{aid}")
                for aid, akey in ACCENT_CHOICES
            ]),
            (t("theme.background.menu"), [
                (chk(t(bkey), current_bg == bid), lambda selected=bid: self.apply_appearance(background_choice=selected), "", f"bg_{bid}")
                for bid, bkey in BACKGROUND_CHOICES
            ]),
            (t("theme.radius.menu"), [
                (chk(t(rkey), current_rad == rid), lambda selected=rid: self.apply_appearance(radius_choice=selected), "", f"radius_{rid}")
                for rid, rkey, _ in RADIUS_CHOICES
            ]),
            (t("theme.font_scale.menu"), [
                (chk(t(skey), current_scale == sid), lambda selected=sid: self.apply_appearance(font_scale_choice=selected), "", f"scale_{sid}")
                for sid, skey, _ in FONT_SCALE_CHOICES
            ]),
            (t("theme.font_weight.menu"), [
                (chk(t(wkey), current_weight == wid), lambda selected=wid: self.apply_appearance(font_weight_choice=selected), "", f"weight_{wid}")
                for wid, wkey in FONT_WEIGHT_CHOICES
            ]),
        ]

    def _build_menubar(self) -> None:
        t = self.t
        self._menus.clear()
        chk = action_picker.check_label
        entries = [
            (t("menu.game"), [
                (t("home.title"), self.show_home, "", "home"),
                (t("button.new_game"), self._new_game, desktop_adapter.format_accelerator("N"), "new_game"),
                (t("clock.new"), self._new_timed_game, "", "new_timed_game"),
                (t("clock.toggle"), self.controller.toggle_clock, "", "toggle_clock"),
                (t("clock.decide"), self._decide_timeout, "", "decide_timeout"),
                (t("draw.offer"), self._offer_draw, "", "offer_draw"),
                (t("session.resume"), self._resume_session, "", "resume_session"),
                (t("session.discard"), self._discard_session, "", "discard_session"),
                (t("button.save_game"), self._save_game, "", "save_game"),
                (t("button.library"), self._open_library, "", "open_library"),
                (t("analysis.training_positions"), self._open_training_positions, "", "open_training_positions"),
                (t("training.chain.demo_mate.name"), self._open_mate_chain, "", "open_mate_chain"),
                (t("learning.menu"), self._open_connected_learning, "", "open_connected_learning"),
                (t("position.button"), self._open_position, "", "open_position"),
                (t("editor.title"), self._open_position_editor, "", "position_editor"),
                (t("study.title"), self.open_study_workspace, "", "studies"),
                (t("opening.menu"), lambda: self._open_opening_lab(focus_repertoire=False), "", "opening_lab"),
                (t("opening.repertoire_menu"), lambda: self._open_opening_lab(focus_repertoire=True), "", "personal_repertoire"),
                (t("endgame.menu"), lambda: self._open_endgame_lab(), "", "endgame_lab"),
                (t("knowledge.menu"), self._open_knowledge_library, "", "knowledge_library"),
                (t("library.unified_menu"), self._open_unified_library, "", "unified_library"),
                (t("analysis.position"), self._analyse_position, "", "analyse_position"),
                (t("analysis.archive"), self._open_analysis_reports, "", "analysis_reports"),
                None,
                (t("button.engine"), self._open_engine_dialog, "", "engine_settings"),
                (t("resources.menu"), self._open_resources_dialog, "", "local_resources"),
                None,
                (t("about.title"), self.show_about_dialog, "", "about"),
                (t("home.software"), self.show_software, "", "ecosystem"),
                (t("home.system"), lambda: self.show_software(system=True), "", "system_info"),
                (t("home.gallery"), lambda: component_gallery(self), "", "component_gallery"),
            ]),
            (t("menu.edit"), [
                (t("button.undo"), self._undo, desktop_adapter.format_accelerator("Z"), "undo"),
                (t("button.redo"), self._redo, desktop_adapter.format_redo_accelerator(), "redo"),
                (t("button.copy_pgn"), self._copy_pgn, "", "copy_pgn"),
            ]),
            (t("menu.view"), [
                (t("home.open_board"), self.open_home_game, "", "open_board"),
                (chk(t("view.compact_mode"), self._compact_mode), self.toggle_compact_mode, "", "compact_mode"),
                (chk(t("view.navigation"), self._desktop.sidebar_user_state != "hidden"), self.toggle_nav_sidebar, "", "toggle_navigation"),
                (chk(t("view.sidebar"), self.sidebar_visible and not self._compact_mode), self.toggle_sidebar, "", "toggle_sidebar"),
                (chk(t("view.sidebar_narrow"), self.sidebar_narrow() and self.sidebar_visible), self.toggle_sidebar_narrow, "", "toggle_sidebar_narrow"),
                None,
                (t("button.flip"), self._flip_board, "", "flip_board"),
                (t("board.design.label"), [
                    (chk(t("board.design.standard"), self.board.board_design == "standard"), lambda: self.set_board_design("standard"), "", "design_standard"),
                    (chk(t("board.design.marble"), self.board.board_design == "marble"), lambda: self.set_board_design("marble"), "", "design_marble"),
                    *([(chk(t("board.design.custom"), self.board.board_design == "custom"), lambda: self.set_board_design("custom"), "", "design_custom")] if self._custom_board_artwork is not None else []),
                ]),
                (t("board.perspective.label"), [
                    (chk(t("board.perspective.2d"), self.board.perspective == "2d"), lambda: self.set_board_perspective("2d"), "", "persp_2d"),
                    (chk(t("board.perspective.3d"), self.board.perspective == "3d"), lambda: self.set_board_perspective("3d"), "", "persp_3d"),
                ]),
                (t("board.piece_set.label"), [
                    (chk(t("board.piece_set.original"), getattr(self.board, "piece_set", "original") == "original"), lambda: self.set_piece_set("original"), "", "piece_set_original"),
                    (chk(t("board.piece_set.top"), getattr(self.board, "piece_set", "original") == "top"), lambda: self.set_piece_set("top"), "", "piece_set_top"),
                    (chk(t("board.piece_set.classic"), getattr(self.board, "piece_set", "original") == "classic"), lambda: self.set_piece_set("classic"), "", "piece_set_classic"),
                ]),
                (t("text_board.button"), self._open_text_board, "", "text_board"),
                None,
                (chk(t("tab.play"), self.active_panel == "play"), lambda: self.tab_rail.set_active("play"), "", "tab_play"),
                (chk(t("tab.moves"), self.active_panel == "moves"), lambda: self.tab_rail.set_active("moves"), "", "tab_moves"),
                (chk(t("tab.puzzles"), self.active_panel == "puzzles"), lambda: self.tab_rail.set_active("puzzles"), "", "tab_puzzles"),
                None,
                *self._theme_menu_entries(),
            ]),
        ]
        previous = getattr(self, "menubar", None)
        self.menubar = desktop_adapter.build_menu_tree(self.root, entries, menus_out=self._menus)
        app_host.attach_menubar(self.root, self.menubar)
        if previous is not None and previous is not self.menubar:
            try:  # the replaced menu tree would keep its entry commands for the whole session
                previous.destroy()
            except tk.TclError:
                pass

    def available_menu_actions(self, query: str = "") -> list[action_picker.Entry]:
        """Collect searchable actions from the live menu tree via ``action_picker``."""
        rows = []
        top_count = self.menubar.index("end")
        if top_count is None:
            return []
        sections = []
        for top_idx in range(top_count + 1):
            if self.menubar.type(top_idx) != "cascade":
                continue
            section_name = self.menubar.entrycget(top_idx, "label")
            sections.append(section_name)
            submenu = self.menubar.nametowidget(self.menubar.entrycget(top_idx, "menu"))
            sub_end = submenu.index("end")
            if sub_end is None:
                continue
            group = 0
            for item_idx in range(sub_end + 1):
                kind = submenu.type(item_idx)
                if kind == "separator":
                    group += 1
                    continue
                if kind == "command":
                    rows.append((
                        (top_idx, item_idx),
                        submenu.entrycget(item_idx, "label"),
                        (section_name,),
                        submenu.entrycget(item_idx, "state") != "disabled",
                        group,
                        "command",
                    ))
        parsed = action_picker.entries(rows, tuple(sections))
        return action_picker.search(parsed, query)

    def _initial_geometry(self) -> str:
        parsed = window_geometry.parse(self.settings.window_geometry)
        width, height, x, y = parsed if parsed is not None else (1180, 820, None, None)
        clamped = window_geometry.clamp(
            width, height, x, y,
            self.root.winfo_screenwidth(), self.root.winfo_screenheight(),
            NORMAL_MIN,
        )
        return window_geometry.format_geometry(*clamped)

    def _build(self, piece_renderer: PieceRenderer | None) -> None:
        t = self.t
        theme = self.theme
        # Child widgets can outlive the window while a worker is winding down.
        app = proxy(self)
        self.root.title(f'{t("app.window_title")} · {DISPLAY_VERSION}')
        # Logo 03 (official app icon, never tinted) for window, dialogs, taskbar and Dock.
        self._window_icons = apply_window_icon(self.root)
        self._window_icon = self._window_icons[0]
        self.root.configure(background=theme.window)
        initial_geom = self._initial_geometry()
        self.root.geometry(initial_geom)
        self.root.minsize(*NORMAL_MIN)
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self.masthead = masthead = tk.Frame(self.root, background=theme.window, padx=PANEL_GAP, pady=0)
        masthead.grid(row=0, column=0, sticky="ew", pady=(PANEL_GAP, 0))
        # Shell 0.13.0 HeaderCard (D112): neutral structural surface using the canonical
        # global card padding scale (card_padding_x=18, card_padding_y=15), applied once
        # on HeaderCard with zero nested padding on header_frame.
        card_tokens = BentoTokens()
        self.header_card = HeaderCard(
            masthead, shell_roles(theme), self._corner_radius,
            card_tokens.card_padding_x, card_tokens.card_padding_y,
        )
        self.header_card.pack(fill="x", pady=0)
        self.header_frame = header = tk.Frame(self.header_card.identity, background=theme.paper, padx=0, pady=0)
        header.pack(fill="x")

        self.header_logo = HeaderLogoCanvas(
            header,
            on_invoke=self.show_about_dialog,
            background=theme.paper,
            bd=0,
            highlightthickness=0,
            relief="flat",
            cursor="hand2",
            takefocus=0,
        )
        self._attach_tooltip(self.header_logo, lambda: self.t("header.logo_tooltip"))

        self.title_block = tk.Frame(header, background=theme.paper)
        self.title_block.pack(side="left", fill="x", expand=True, anchor="w")
        self.title_row = tk.Label(
            self.title_block, text=t("app.title"), background=theme.paper,
            foreground=theme.view_title,
            font=font_spec("title", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            anchor="w", justify="left", padx=0, pady=0, bd=0, highlightthickness=0,
        )
        self.title_row.pack(fill="x", anchor="w")
        self.subtitle_row = tk.Label(
            self.title_block, textvariable=self.header_mode_text, background=theme.paper,
            foreground=theme.muted_ink,
            font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice, mono=True),
            anchor="w", justify="left", wraplength=480, padx=0, pady=0, bd=0, highlightthickness=0,
        )
        self.subtitle_row.pack(fill="x", anchor="w", pady=(SPACING[2], 0))
        self.title_block.bind(
            "<Configure>",
            lambda event: self.subtitle_row.configure(wraplength=max(160, event.width - SPACING[8])),
        )

        self.header_controls = tk.Frame(header, background=theme.paper, height=38)
        self.header_controls.pack(side="right", anchor="e", padx=(SPACING[12], 0))
        # Global navigation (Shell state machine) and the board's own side panel have
        # separate controls; the board hides the navigation and offers the way home.
        self.nav_toggle_button = self._header_button(self.header_controls, "", self.toggle_nav_sidebar)
        self.nav_home_button = self._header_button(self.header_controls, "", self.show_home)
        self.sidebar_toggle_button = self._header_button(self.header_controls, "", self.toggle_sidebar)
        self.sidebar_narrow_button = self._header_button(self.header_controls, "", self.toggle_sidebar_narrow)
        self.theme_toggle_button = self._header_button(self.header_controls, "", self._toggle_theme_mode)
        self.settings_header_button = self._header_button(self.header_controls, "", self.open_settings)
        self.appearance_header_button = self.settings_header_button
        self.header_overflow_button = self._header_button(self.header_controls, "⋯", self.show_header_overflow_menu)
        self._attach_tooltip(self.nav_toggle_button, lambda: self._nav_labels()[
            workspaces.sidebar_toggle_action(self._desktop.sidebar_state)])
        self._attach_tooltip(self.nav_home_button, lambda: self.t("tooltip.nav_home"))
        self._attach_tooltip(self.sidebar_toggle_button, lambda: self.t("tooltip.sidebar_toggle"))
        self._attach_tooltip(self.sidebar_narrow_button, lambda: self.t("tooltip.sidebar_narrow"))
        self._attach_tooltip(self.theme_toggle_button, lambda: self.t("tooltip.theme_toggle"))
        self._attach_tooltip(self.settings_header_button, lambda: self.t("tooltip.settings"))
        self._attach_tooltip(self.header_overflow_button, lambda: self.t("header.overflow"))
        self.about_dialog: tk.Toplevel | None = None
        self.settings_window: SettingsWindow | None = None
        self.promotion_dialog: tk.Toplevel | None = None

        self._register_theme(lambda p: (
            masthead.configure(background=p.window),
            self._theme_header_card(p),
            header.configure(background=p.paper),
            self.title_block.configure(background=p.paper),
            self.title_row.configure(
                background=p.paper, foreground=p.view_title,
                font=font_spec("title", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ),
            self.subtitle_row.configure(
                background=p.paper, foreground=p.muted_ink,
                font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice, mono=True),
            ),
            self.header_controls.configure(background=p.paper),
            self.sync_header_logo(),
        ))

        self._desktop = workspaces.WorkspaceHost(
            self.root, self._build_workspace_registry(), shell_roles(theme), on_change=self._on_desktop_change,
            sidebar_state=self._initial_nav_state(), on_sidebar_state=self._store_nav_state,
            on_settings=self.open_settings, labels=self._nav_labels(),
            compact_below=SIDEBAR_AUTO_NARROW_WIDTH,
            toggle_in_actionbar=False,
        )
        sidebar = self._desktop.sidebar
        sidebar.configure(pady=PANEL_GAP)
        sidebar.pack_configure(padx=(PANEL_GAP, 0))
        sidebar.bind("<Map>", lambda _event: sidebar.pack_configure(padx=(PANEL_GAP, 0)), add="+")
        self._desktop.grid(row=1, column=0, sticky="nsew", pady=(PANEL_GAP, PANEL_GAP))
        self._desktop.status.pack_forget()
        self._body = body = tk.Frame(self._desktop.area, background=theme.window, padx=PANEL_GAP, pady=0)
        self._desktop.show("board")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=0, minsize=SIDEBAR_WIDTH)
        body.grid_columnconfigure(1, weight=1, minsize=450)
        self._register_theme(lambda p: body.configure(background=p.window))

        # Instantiate the board workspace first so native Tab moves from board -> left tab_rail["play"].
        self._board_slot, self.board_sheet = self._sheet_pair(body, 1, padx=(0, 0))
        board_sheet = self.board_sheet
        board_sheet.grid_rowconfigure(2, weight=1)
        board_sheet.grid_columnconfigure(0, weight=1)
        board_header = tk.Frame(board_sheet, background=theme.acetate)
        board_header.grid(row=0, column=0, sticky="ew")
        board_header.columnconfigure(0, weight=1)
        self.board_title = board_title = tk.Label(
            board_header, text=t("board.pieces"), background=theme.acetate, foreground=theme.ink,
            font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            anchor="w", justify="left", padx=14, pady=9,
        )
        board_title.grid(row=0, column=0, sticky="ew")
        self.text_board_button = self._button(board_header, t("text_board.button"), self._open_text_board, stretch=False)
        self.text_board_button.grid(row=0, column=1, padx=(0, 12), pady=4)
        board_title.bind("<Configure>", lambda event: board_title.configure(wraplength=max(1, event.width - 28)))
        self.marble_view = tk.BooleanVar(self.root, value=False)
        board_controls = tk.Frame(board_header, background=theme.acetate)
        board_controls.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 6))
        # P1.4-C: checkbox and selectors share one wrapping row instead of two fixed rows.
        selector_row = tk.Frame(board_controls, background=theme.acetate)
        selector_row.grid(row=0, column=0, sticky="ew")
        # Row frames exist before the controls: Tk orders keyboard traversal by
        # stacking order, so controls created afterwards keep their Tab sequence.
        selector_lines = [tk.Frame(selector_row, background=theme.acetate) for _ in range(4)]
        self.marble_button = GlideCheckbutton(
            selector_row, text=t("board.marble"), variable=self.marble_view, command=self._toggle_marble_view,
            bg=theme.acetate, fg=theme.ink, selectcolor=theme.paper,
            disabledforeground=theme.disabled_ink,
            highlightthickness=0, highlightbackground=theme.acetate, highlightcolor=theme.focus_ink,
            font=font_spec("body", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
        )
        self.marble_button.grid(row=0, column=0, sticky="w", padx=(0, SPACING[8]))
        _bind_button_enter(self.marble_button)

        def make_selector_btn(command, col: int) -> RoundedButton:
            btn = RoundedButton(
                selector_row,
                text="",
                command=command,
                background=theme.tab_idle,
                foreground=theme.ink,
                activebackground=theme.ink,
                activeforeground=theme.acetate,
                disabledforeground=theme.disabled_ink,
                hover_bg=theme.hover,
                border_color=theme.line,
                focus_color=theme.focus_ink,
                carrier_bg=theme.acetate,
                padx=SPACING[8],
                pady=SPACING[3],
                takefocus=True,
                cursor="hand2",
                font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
                radius=min(self._field_radius(), 10),
            )
            btn.grid(row=0, column=col, sticky="w", padx=(0, SPACING[6]))
            _bind_button_enter(btn)
            self._register_theme(lambda p, b=btn: b.configure(
                background=p.tab_idle,
                foreground=p.ink,
                activebackground=p.ink,
                activeforeground=p.acetate,
                disabledforeground=p.disabled_ink,
                hover_bg=p.hover,
                border_color=p.line,
                focus_color=p.focus_ink,
                carrier_bg=p.acetate,
                radius=min(self._field_radius(), 10),
                font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ))
            return btn

        self.board_design_button = make_selector_btn(self._cycle_board_design, 1)
        self.perspective_button = make_selector_btn(self._cycle_board_perspective, 2)
        self.piece_view_button = make_selector_btn(self._cycle_piece_view, 3)
        self._board_selector_row = selector_row
        self._board_selector_cells: tuple[tuple[int, int], ...] = ()
        self._board_selector_lines = selector_lines
        for line in selector_lines:
            self._register_theme(lambda p, frame=line: frame.configure(background=p.acetate))
        board_controls.bind("<Configure>", lambda _event: self._reflow_board_selectors(), add="+")

        self._register_theme(lambda p: (
            board_controls.configure(background=p.acetate),
            selector_row.configure(background=p.acetate),
            self.marble_button.configure(
                bg=p.acetate, fg=p.ink, selectcolor=p.paper,
                disabledforeground=p.disabled_ink, highlightcolor=p.focus_ink,
                font=font_spec("body", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ),
        ))
        top_color = Color.BLACK if self.orientation == "white" else Color.WHITE
        self.top_material_bar = CapturedMaterialBar(
            board_sheet,
            top_color,
            lambda key, **values: self.t(key, **values),
            piece_renderer=piece_renderer,
            theme=theme,
            font_scale_choice=self.settings.font_scale_choice,
            font_weight_choice=self.settings.font_weight_choice,
        )
        self.top_material_bar.grid(row=1, column=0, sticky="ew", padx=14, pady=(2, 4))

        self.board = MarbleBoardCanvas(
            board_sheet, lambda moves: app._on_move_requested(moves),
            lambda detail: app._on_selection_changed(detail),
            artwork=self._board_artwork, renderer=piece_renderer, translator=t, theme=theme,
        )
        if self._custom_board_artwork is None:
            try:
                if self.settings.board_design_choice != "standard":
                    self.board.set_board_design(self.settings.board_design_choice)  # type: ignore[arg-type]
                if self.settings.board_perspective == "3d":
                    self.board.set_perspective("3d")
            except (OSError, tk.TclError):
                self.board.set_board_design("standard")
        self._sync_board_controls()
        self.board.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 4))

        bottom_color = Color.WHITE if self.orientation == "white" else Color.BLACK
        self.bottom_material_bar = CapturedMaterialBar(
            board_sheet,
            bottom_color,
            lambda key, **values: self.t(key, **values),
            piece_renderer=piece_renderer,
            theme=theme,
            font_scale_choice=self.settings.font_scale_choice,
            font_weight_choice=self.settings.font_weight_choice,
        )
        self.bottom_material_bar.grid(row=3, column=0, sticky="ew", padx=14, pady=(4, 2))

        board_status = tk.Label(
            board_sheet, textvariable=self.interaction_text, background=theme.acetate, foreground=theme.muted_ink,
            font=font_spec("caption", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            anchor="w", justify="left", padx=14, pady=8,
        )
        board_status.grid(row=4, column=0, sticky="ew")
        board_sheet.bind("<Configure>", lambda event: board_status.configure(wraplength=max(1, event.width - 28)))
        self._register_theme(lambda p: (
            board_header.configure(background=p.acetate),
            board_title.configure(
                background=p.acetate, foreground=p.ink,
                font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ),
            self.top_material_bar.set_theme(p),
            self.board.set_theme(p),
            self.bottom_material_bar.set_theme(p),
            board_status.configure(
                background=p.acetate, foreground=p.muted_ink,
                font=font_spec("caption", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ),
        ))

        # Place the wide navigation/control sidebar on the LEFT (column 0).
        self._side_slot, self.side_sheet = self._sheet_pair(body, 0, padx=(0, PANEL_GAP))
        side_sheet = self.side_sheet
        side_sheet.grid_rowconfigure(2, weight=1)
        side_sheet.grid_columnconfigure(0, weight=1)
        side_top = tk.Frame(side_sheet, background=theme.acetate)
        side_top.grid(row=0, column=0, sticky="ew", padx=(SPACING[12], SPACING[9]), pady=(SPACING[12], 0))
        side_top.grid_columnconfigure(0, weight=1)
        self.tab_rail = TabRail(
            side_top, lambda name: app._show_panel(name),
            (("play", t("tab.play")), ("moves", t("tab.moves")), ("puzzles", t("tab.puzzles"))),
            theme=theme,
            radius=self._field_radius(),
            scale_choice=self.settings.font_scale_choice,
            weight_choice=self.settings.font_weight_choice,
        )
        self.tab_rail.grid(row=0, column=0, sticky="ew")
        self.sidebar_collapse_button = self._header_button(
            side_top, "«", self.toggle_sidebar_narrow, pady=5, carrier_bg_role="acetate",
        )
        self.sidebar_collapse_button.grid(row=0, column=1, sticky="ns", padx=(SPACING[6], 0))
        self._register_theme(lambda p: side_top.configure(background=p.acetate))

        status = tk.Label(
            side_sheet, textvariable=self.panel_text, background=theme.acetate, foreground=theme.ink,
            font=font_spec("section", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            anchor="w", justify="left", padx=16, pady=15, wraplength=200,
        )
        status.grid(row=1, column=0, sticky="ew")
        side_sheet.bind("<Configure>", lambda event: status.configure(wraplength=max(1, event.width - 32)))
        self.panel = tk.Frame(side_sheet, background=theme.acetate, padx=10, pady=10)
        self.panel.grid(row=2, column=0, sticky="nsew")
        self.panel.grid_columnconfigure(0, weight=1)
        self.panel.grid_rowconfigure(0, weight=1)
        self._register_theme(lambda p: (
            status.configure(
                background=p.acetate, foreground=p.ink,
                font=font_spec("section", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ),
            self.panel.configure(background=p.acetate),
        ))
        self._build_play_panel()
        self._build_moves_panel()
        self._build_puzzle_panel()
        self.panel.bind("<Configure>", self._update_panel_wraplengths)

        # Narrow 64-px left symbol rail shares column 0 when collapsed/auto-narrowed.
        self._rail_slot, self.sidebar_rail_sheet = self._sheet_pair(body, 0, padx=(0, PANEL_GAP), padding=3)
        self._rail_slot.configure(width=SIDEBAR_RAIL_WIDTH)
        self._rail_slot.grid_propagate(False)
        self._build_sidebar_rail()

        self._show_panel("play")
        parsed_init = window_geometry.parse(initial_geom)
        init_w = parsed_init[0] if parsed_init is not None else 1180
        init_h = parsed_init[1] if parsed_init is not None else 820
        self._last_root_size: tuple[int, int] | None = None
        if init_w < SIDEBAR_AUTO_NARROW_WIDTH:
            self._sidebar_auto_narrow = True
        self._apply_sidebar_visibility()
        self.sync_header_density(init_w)
        self.sync_height_density(init_h)
        self.root.bind("<Configure>", self._on_root_configure, add="+")

    # --- Global navigation (Glide Shell WorkspaceHost, D113) ------------------
    def _build_workspace_registry(self) -> workspaces.WorkspaceRegistry:
        """Workspaces with the current locale's navigation labels.

        Rebuilt on a locale change, because the Shell draws its navigation from the
        registry whenever it rebuilds (state change, theme), not from patched buttons.
        """
        factories = {
            "home": lambda parent, _host: ChessHome(parent, self),
            "board": lambda _parent, _host: self._body,
            "training": lambda parent, _host: ConnectedLearningWorkspace(parent, self),
            "analysis": lambda parent, _host: AnalysisStudio(parent, self),
            "studies": lambda parent, _host: StudyWorkspace(parent, self),
            "openings": lambda parent, _host: OpeningWorkspace(parent, self),
            "endgames": lambda parent, _host: EndgameWorkspace(parent, self),
            "positions": lambda parent, _host: PositionWorkspace(parent, self),
        }
        return workspaces.WorkspaceRegistry(tuple(
            workspaces.Workspace(
                workspace_id, self.t(NAV_LABEL_KEYS[workspace_id]), factory,
                icon=NAV_ICONS[workspace_id], sidebar=workspace_id not in OWN_SIDE_PANEL_WORKSPACES,
            )
            for workspace_id, factory in factories.items()
        ))

    def _nav_labels(self) -> dict[str, str]:
        return {
            "collapse": self.t("nav.collapse"), "hide": self.t("nav.hide"),
            "show": self.t("nav.show"), "settings": self.t("header.settings"),
        }

    def _initial_nav_state(self) -> str:
        """Stored global navigation state; migrated once from the former shared sidebar keys."""
        stored = self.settings.nav_sidebar_state
        if stored is not None:
            return stored
        state = workspaces.migrate_sidebar_state(
            visible=self.settings.sidebar_visible, narrow=self.settings.sidebar_narrow,
        )
        self._store_settings(nav_sidebar_state=state)
        return state

    def _store_nav_state(self, state: str) -> None:
        if self.settings.nav_sidebar_state != state:
            self._store_settings(nav_sidebar_state=state)
        self.pack_header_controls()
        if hasattr(self, "menubar"):
            self._build_menubar()

    def nav_state(self) -> str:
        """The user's stored global navigation choice (independent of the board side panel)."""
        return self._desktop.sidebar_user_state

    def toggle_nav_sidebar(self) -> str:
        """Expanded -> compact -> hidden via the Shell; inert while the board shows its own panel."""
        return self._desktop.toggle_sidebar()

    def set_nav_state(self, state: str) -> str:
        """Explicit preference (settings window). On the board it is stored and applies on leaving it."""
        if self._desktop.sidebar_applies():
            return self._desktop.set_sidebar_state(state)
        if state not in workspaces.SIDEBAR_STATES:
            raise ValueError(f"unknown sidebar state {state!r}")
        self._desktop.sidebar_user_state = state
        self._store_nav_state(state)
        return self._desktop.sidebar_state

    def open_settings(self, category: str | None = None) -> SettingsWindow:
        """Host command for settings (Glide convention ``open_settings(category=None)``).

        Opens the shared Glide SettingsView (About, More projects and Licence in
        its footer); an open window is raised and switched to ``category``.
        """
        window = self.settings_window
        if window is None or not window.dialog.winfo_exists():
            window = self.settings_window = SettingsWindow(self)
        window.open(category)
        return window

    def _relabel_navigation(self) -> None:
        desktop = self._desktop
        focused = self.root.focus_get()
        focused_nav = next((key for key, button in desktop.nav_buttons.items() if button is focused), None)
        focused_settings = focused is not None and focused is desktop.settings_button
        desktop.labels.update(self._nav_labels())
        desktop.registry = self._build_workspace_registry()
        desktop.set_theme(shell_roles(self.theme))
        for view in desktop.live_views().values():
            relabel = getattr(view, "relabel", None)
            if callable(relabel):
                relabel()
        if desktop.sidebar.winfo_ismapped():
            if focused_nav in desktop.nav_buttons:
                desktop.nav_buttons[focused_nav].focus_set()
            elif focused_settings and desktop.settings_button is not None:
                desktop.settings_button.focus_set()

    def _set_board_mode(self, text: str) -> None:
        self._board_mode_text = text
        self._sync_header_subtitle()

    def _sync_header_subtitle(self, workspace_id: str | None = None) -> None:
        """Board status belongs to the board; other workspaces name themselves (#65 C1-7)."""
        desktop = getattr(self, "_desktop", None)
        current = workspace_id or (desktop.current if desktop is not None else "board")
        if current in (None, "board"):
            text = getattr(self, "_board_mode_text", "")
        else:
            key = NAV_LABEL_KEYS.get(current)
            text = self.t(key).upper() if key else ""
        if self.header_mode_text.get() != text:
            self.header_mode_text.set(text)

    def _workspace_changed(self, workspace_id: str) -> None:
        if self._compact_mode:
            minimum = COMPACT_MIN
        else:
            minimum = (480, 440) if workspace_id == "home" else NORMAL_MIN
        self.root.minsize(*minimum)
        # The global navigation is the Shell's: Workspace.sidebar=False hides it for the
        # board and restores the stored choice on leaving (no host-side packing).
        self._sync_header_subtitle(workspace_id)
        self.pack_header_controls()

    def _on_desktop_change(self, workspace_id: str) -> None:
        self._workspace_changed(workspace_id)
        if workspace_id == "board" and hasattr(self, "board"):
            self.scope.after_idle(self._restore_board_focus)
        area_map = {
            "home": WorkspaceArea.HOME,
            "board": WorkspaceArea.PLAY,
            "training": WorkspaceArea.TRAINING,
            "analysis": WorkspaceArea.ANALYSIS,
            "studies": WorkspaceArea.STUDY,
            "openings": WorkspaceArea.OPENING,
            "endgames": WorkspaceArea.ENDGAME,
            "positions": WorkspaceArea.POSITION,
        }
        if workspace_id in area_map:
            area = area_map[workspace_id]
            route = (
                self.navigation.current
                if self.navigation.current.area is area
                else AppRoute(area, OpenIntent.INSPECT)
            )
            if workspace_id == "studies":
                view = self._desktop.view("studies")
                if view is not None and view.navigation_route() is not None:
                    route = view.navigation_route()
            elif workspace_id == "openings":
                view = self._desktop.view("openings")
                if view is not None:
                    view.refresh()
            elif workspace_id == "endgames":
                view = self._desktop.view("endgames")
                if view is not None:
                    view.refresh()
            elif workspace_id == "positions":
                view = self._desktop.view("positions")
                if view is not None:
                    view.refresh()
            if self.navigation.current != route:
                self.navigation.open(route)

    def _restore_board_focus(self) -> None:
        if self._desktop.current != "board":
            return
        saved, self._board_focus = self._board_focus, None
        target = saved if saved is not None and saved.winfo_exists() and saved.winfo_ismapped() else self.board
        target.focus_set()

    def show_home(self) -> None:
        if self._desktop.current == "board":
            focused = self.root.focus_get()
            if focused is not None and str(focused).startswith(f"{self._body}."):
                self._board_focus = focused
        home = self._desktop.show("home")
        home.refresh()
        home.open_board.focus_set()

    def show_board(self) -> None:
        self._desktop.show("board")

    def open_home_game(self) -> None:
        self.show_board()
        if self.active_panel != "play":
            self.tab_rail.set_active("play")

    def open_training(self) -> None:
        view = self._desktop.show("training")
        if view is not None:
            view.refresh()

    def open_analysis(self) -> None:
        view = self._desktop.show("analysis")
        if view is not None:
            view.refresh()

    def open_study_workspace(
        self,
        study_id: str | None = None,
        *,
        game_id: str | None = None,
        node_id: str | None = None,
        incoming: StudyGame | None = None,
        origin: str = "workspace",
    ):
        view = self._desktop.show("studies")
        if view is not None:
            if study_id is not None or game_id is not None or node_id is not None or incoming is not None:
                view.open_study(
                    study_id, game_id=game_id, node_id=node_id, incoming=incoming, origin=origin,
                )
            view.refresh()
        return view

    def open_puzzle_lab(self) -> None:
        self.show_board()
        self.tab_rail.set_active("puzzles")

    def open_home_bot_game(self) -> None:
        view = self.controller.view()
        if view.can_undo or view.can_redo or view.clock is not None or self._saved_session is not None:
            self.open_home_game()
            return
        try:
            engine = self._configured_engine(self.settings)
        except (EngineConfigError, KeyError, OSError, ValueError):
            self._open_engine_dialog()
            return
        if engine.is_mock:
            self._open_engine_dialog()
            return
        self.mode_var.set("human-vs-bot-white")
        self._new_game()

    def open_home_local_game(self) -> None:
        self.mode_var.set("human-vs-human")
        self._new_game()

    def open_home_training(self) -> None:
        self.show_board()
        self.tab_rail.set_active("puzzles")

    def open_daily_puzzle(self, puzzle_id: str) -> None:
        """Open the home card's puzzle of the day in Puzzle Lab without leaving an active chain."""
        self.open_puzzle_lab()
        if self._chain is not None:
            # The board announces its focus square right after the workspace switch;
            # hold this notice over that first announcement so it stays readable (E3).
            message = self.t("home.daily.chain_active")
            self.interaction_text.set(message)
            self._held_notice = message
            return
        for combo in (self.puzzle_theme_filter, self.puzzle_rating_filter, self.puzzle_status_filter):
            combo.current(0)
        self._puzzle_selection = self._matching_puzzles()
        self._update_puzzle_progress()
        if isinstance(self._puzzle_selection, PuzzleSelection):
            ids = self._puzzle_selection.ids
        else:
            ids = tuple(puzzle.puzzle_id for puzzle in self._puzzle_selection)
        try:
            index = ids.index(puzzle_id)
        except ValueError:
            self.interaction_text.set(self.t("home.daily.unavailable"))
            return
        self._start_puzzle(index)

    def show_software(self, *, modal: bool = True, system: bool = False) -> tk.Toplevel:
        return software_view(self, modal=modal, system=system)

    def _sheet_pair(self, master: tk.Misc, column: int, padx=(0, 0), *, padding: int = 6) -> tuple[RoundedSurfaceCard, tk.Frame]:
        theme = self.theme
        slot = RoundedSurfaceCard(
            master,
            bg_color=theme.window,
            fill_color=theme.acetate,
            outline_color=theme.line,
            radius=self._corner_radius,
            padding=padding,
        )
        slot.grid(row=0, column=column, sticky="nsew", padx=padx, pady=0)
        self._register_theme(lambda p, card=slot: card.set_theme(
            bg_color=p.window,
            fill_color=p.acetate,
            outline_color=p.line,
            radius=self._corner_radius,
        ))
        return slot, slot.inner

    def _sheet(self, master: tk.Misc, column: int, padx=(0, 0)) -> tk.Frame:
        return self._sheet_pair(master, column, padx=padx)[1]

    def _theme_header_card(self, palette: ThemePalette) -> None:
        self.header_card.radius = self._corner_radius
        self.header_card.set_theme(shell_roles(palette))

    def _header_button(
        self, master: tk.Misc, label: str, command, *, pady: int = 7, carrier_bg_role: str = "paper",
    ) -> RoundedButton:
        theme = self.theme
        carrier = getattr(theme, carrier_bg_role)
        btn_bg = theme.tab_idle if carrier_bg_role == "paper" else theme.paper
        button = RoundedButton(
            master, text=clip_button_text(label), command=command,
            background=btn_bg, foreground=theme.ink,
            activebackground=theme.ink, activeforeground=theme.acetate,
            disabledforeground=theme.disabled_ink,
            hover_bg=theme.hover,
            border_color=theme.line, focus_color=theme.focus_ink,
            carrier_bg=carrier,
            padx=SPACING[10], pady=pady,
            takefocus=False, cursor="hand2",
            font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            radius=self._field_radius(),
        )
        self._register_theme(lambda p, btn=button, role=carrier_bg_role: btn.configure(
            background=p.tab_idle if role == "paper" else p.paper,
            foreground=p.ink,
            activebackground=p.ink, activeforeground=p.acetate,
            disabledforeground=p.disabled_ink,
            hover_bg=p.hover,
            border_color=p.line, focus_color=p.focus_ink,
            carrier_bg=getattr(p, role),
            radius=self._field_radius(),
            font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
        ))
        _bind_button_enter(button)
        return button

    def _bind_button_hover(self, button: "tk.Button | RoundedButton", role: str, *, surface: str = "paper") -> None:
        def on_enter(_event: tk.Event) -> None:
            if str(button.cget("state")) == "disabled":
                return
            if role == "neutral":
                button.configure(background=self.theme.hover, foreground=self.theme.ink)
            else:
                button.configure(highlightbackground=self.theme.ink)

        def on_leave(_event: tk.Event) -> None:
            if role == "neutral":
                button.configure(
                    background=getattr(self.theme, surface),
                    foreground=self.theme.ink,
                    highlightbackground=self.theme.input_border,
                )
            else:
                bg, fg = self.theme.button_colors(role)
                button.configure(background=bg, foreground=fg, highlightbackground=self.theme.input_border)

        button.bind("<Enter>", on_enter, add="+")
        button.bind("<Leave>", on_leave, add="+")

    def _hide_tooltip(self) -> None:
        if self._tooltip_job is not None:
            try:
                self.scope.cancel(self._tooltip_job)
            except Exception:
                pass
            self._tooltip_job = None
        if self._tooltip_window is not None:
            try:
                self._tooltip_window.destroy()
            except tk.TclError:
                pass
            self._tooltip_window = None

    def _show_tooltip(self, widget: tk.Widget, text_fn: Callable[[], str]) -> None:
        self._tooltip_job = None
        try:
            if self._closed or not widget.winfo_exists():
                return
            text = text_fn().strip()
            if not text:
                return
            self._hide_tooltip()
            tip = tk.Toplevel(widget)
            tip.wm_overrideredirect(True)
            tip.configure(background=self.theme.line, padx=1, pady=1)
            lbl = tk.Label(
                tip,
                text=text,
                background=self.theme.paper,
                foreground=self.theme.ink,
                font=font_spec("caption", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
                padx=SPACING[8],
                pady=SPACING[4],
                wraplength=260,
                justify="left",
            )
            lbl.pack()
            tip.update_idletasks()
            x = min(widget.winfo_rootx() + SPACING[6], max(0, self.root.winfo_screenwidth() - tip.winfo_reqwidth() - 8))
            y = min(widget.winfo_rooty() + widget.winfo_height() + 4, max(0, self.root.winfo_screenheight() - tip.winfo_reqheight() - 8))
            tip.wm_geometry(f"+{x}+{y}")
            self._tooltip_window = tip
        except tk.TclError:
            self._tooltip_window = None

    def _attach_tooltip(self, widget: tk.Widget, text_fn: Callable[[], str]) -> None:
        def on_enter(_event: tk.Event) -> None:
            self._hide_tooltip()
            try:
                self._tooltip_job = self.scope.after(450, lambda: self._show_tooltip(widget, text_fn))
            except Exception:
                self._tooltip_job = None

        def on_leave(_event: tk.Event) -> None:
            self._hide_tooltip()

        widget.bind("<Enter>", on_enter, add="+")
        widget.bind("<Leave>", on_leave, add="+")
        widget.bind("<ButtonPress-1>", on_leave, add="+")
        widget.bind("<Destroy>", on_leave, add="+")

    def _build_sidebar_rail(self) -> None:
        theme = self.theme
        rail = self.sidebar_rail_sheet
        rail.grid_columnconfigure(0, weight=1)
        rail.grid_rowconfigure(8, weight=1)
        self.sidebar_rail_buttons: dict[str, RoundedButton] = {}
        self.sidebar_rail_order: list[str] = []

        def make_rail_btn(key: str, glyph: str, command, row: int, *, pady: tuple[int, int] = (0, SPACING[4])) -> RoundedButton:
            btn = RoundedButton(
                rail, text=glyph, command=command,
                background=theme.tab_idle, foreground=theme.ink,
                activebackground=theme.ink, activeforeground=theme.acetate,
                disabledforeground=theme.disabled_ink,
                hover_bg=theme.hover,
                border_color=theme.line, focus_color=theme.focus_ink,
                carrier_bg=theme.acetate,
                padx=SPACING[4], pady=SPACING[7], takefocus=True, cursor="hand2",
                font=font_spec("section", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
                radius=self._field_radius(),
                width=1,
            )
            btn.grid(row=row, column=0, sticky="ew", padx=SPACING[4], pady=pady)
            btn.bind("<Return>", lambda _e, cmd=command: (cmd(), "break")[1])
            btn.bind("<KP_Enter>", lambda _e, cmd=command: (cmd(), "break")[1])
            btn.bind("<space>", lambda _e, cmd=command: (cmd(), "break")[1])
            self.sidebar_rail_buttons[key] = btn
            self.sidebar_rail_order.append(key)
            return btn

        make_rail_btn("play", "♟", lambda: self._select_rail_panel("play"), 0, pady=(SPACING[10], SPACING[4]))
        make_rail_btn("moves", "≡", lambda: self._select_rail_panel("moves"), 1)
        make_rail_btn("puzzles", "◈", lambda: self._select_rail_panel("puzzles"), 2)
        self._rail_divider = tk.Frame(rail, height=1, background=theme.line)
        self._rail_divider.grid(row=3, column=0, sticky="ew", padx=SPACING[6], pady=SPACING[6])
        make_rail_btn("new_game", "＋", self._new_game, 4)
        make_rail_btn("undo", "↶", self._undo, 5)
        make_rail_btn("redo", "↷", self._redo, 6)
        make_rail_btn("flip", "⇅", self._flip_board, 7)
        make_rail_btn("expand", "»", self.toggle_sidebar_narrow, 9, pady=(SPACING[6], SPACING[10]))
        self._register_theme(lambda p: self._rail_divider.configure(background=p.line))

        for index, key in enumerate(self.sidebar_rail_order):
            btn = self.sidebar_rail_buttons[key]
            prev_key = self.sidebar_rail_order[(index - 1) % len(self.sidebar_rail_order)]
            next_key = self.sidebar_rail_order[(index + 1) % len(self.sidebar_rail_order)]
            btn.bind("<Up>", lambda _e, k=prev_key: self._focus_rail_button(k))
            btn.bind("<Down>", lambda _e, k=next_key: self._focus_rail_button(k))
        self.refresh_sidebar_rail()

    def _focus_rail_button(self, key: str) -> str:
        self.sidebar_rail_buttons[key].focus_set()
        return "break"

    def _select_rail_panel(self, name: str) -> None:
        self.tab_rail.set_active(name)
        self.refresh_sidebar_rail()

    def refresh_sidebar_rail(self) -> None:
        if not hasattr(self, "sidebar_rail_buttons"):
            return
        theme = self.theme
        active = getattr(self, "active_panel", "play")
        view = self.controller.view() if hasattr(self, "controller") else None
        for key, btn in self.sidebar_rail_buttons.items():
            selected = key == active
            bg = theme.action_new_bg if selected else theme.tab_idle
            fg = theme.action_new_fg if selected else theme.ink
            btn.configure(
                background=bg, foreground=fg,
                activebackground=theme.ink, activeforeground=theme.acetate,
                disabledforeground=theme.disabled_ink,
                hover_bg=bg if selected else theme.hover,
                border_color=bg if selected else theme.line,
                focus_color=theme.focus_ink,
                carrier_bg=theme.acetate,
                radius=self._field_radius(),
                font=font_spec("section", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            )
            if key == "undo" and view is not None:
                btn.configure(state=tk.NORMAL if view.can_undo else tk.DISABLED)
            elif key == "redo" and view is not None:
                btn.configure(state=tk.NORMAL if view.can_redo else tk.DISABLED)

    def sidebar_narrow(self) -> bool:
        return bool(self._sidebar_narrow or self._sidebar_auto_narrow)

    def _apply_sidebar_visibility(self) -> None:
        self._workspace_changed(self._desktop.current)
        if not hasattr(self, "_body"):
            return
        visible = self.sidebar_visible and not self._compact_mode
        narrow = visible and self.sidebar_narrow()
        if not visible:
            self._side_slot.grid_remove()
            self._rail_slot.grid_remove()
            self._body.grid_columnconfigure(0, weight=0, minsize=0)
            self._board_slot.grid_configure(padx=(0, 0))
        elif narrow:
            self._side_slot.grid_remove()
            self._rail_slot.grid()
            self._body.grid_columnconfigure(0, weight=0, minsize=SIDEBAR_RAIL_WIDTH)
            self._board_slot.grid_configure(padx=(0, 0))
        else:
            self._rail_slot.grid_remove()
            self._side_slot.grid()
            self._body.grid_columnconfigure(0, weight=0, minsize=SIDEBAR_WIDTH)
            self._board_slot.grid_configure(padx=(0, 0))
        self.refresh_sidebar_rail()
        self.pack_header_controls()

    def toggle_sidebar(self) -> bool:
        if self._compact_mode:
            self.leave_compact_mode()
            self.sidebar_visible = True
        else:
            self.sidebar_visible = not self.sidebar_visible
        self._apply_sidebar_visibility()
        self._store_settings(sidebar_visible=self.sidebar_visible)
        if hasattr(self, "menubar"):
            self._build_menubar()
        return self.sidebar_visible

    def toggle_sidebar_narrow(self) -> bool:
        if self._compact_mode:
            self.leave_compact_mode()
        if not self.sidebar_visible:
            self.sidebar_visible = True
            self._sidebar_narrow = True
        else:
            self._sidebar_narrow = not self._sidebar_narrow
        self._sidebar_auto_narrow = False
        self._apply_sidebar_visibility()
        self._store_settings(sidebar_visible=self.sidebar_visible, sidebar_narrow=self._sidebar_narrow)
        if hasattr(self, "menubar"):
            self._build_menubar()
        return self._sidebar_narrow

    def compact_mode_active(self) -> bool:
        return self._compact_mode

    def toggle_compact_mode(self) -> bool:
        if self._compact_mode:
            self.leave_compact_mode()
        else:
            self.enter_compact_mode()
        return self._compact_mode

    def _current_window_geometry_string(self) -> str:
        parsed = window_geometry.parse(self.root.geometry())
        if parsed is not None:
            w, h, x, y = parsed
            if w > 1 and h > 1:
                return window_geometry.format_geometry(w, h, x, y)
        return self._initial_geometry()

    def enter_compact_mode(self) -> None:
        if self._compact_mode:
            return
        self.show_board()
        normal_geom = self._current_window_geometry_string()
        self._compact_normal_geometry = normal_geom
        self._compact_mode = True
        self.root.minsize(*COMPACT_MIN)
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        remembered = window_geometry.parse(self.settings.compact_window)
        if remembered is not None and remembered[0] >= COMPACT_MIN[0] and remembered[1] >= COMPACT_MIN[1]:
            target = window_geometry.clamp(remembered[0], remembered[1], remembered[2], remembered[3], screen_w, screen_h, COMPACT_MIN)
        else:
            normal = window_geometry.parse(normal_geom)
            if normal is None:
                target = window_geometry.clamp(COMPACT_DEFAULT_WIDTH, COMPACT_DEFAULT_HEIGHT, None, None, screen_w, screen_h, COMPACT_MIN)
            else:
                nw, nh, nx, ny = normal
                new_x = None if nx is None else nx + nw - COMPACT_DEFAULT_WIDTH
                target = window_geometry.clamp(COMPACT_DEFAULT_WIDTH, max(COMPACT_MIN[1], nh), new_x, ny, screen_w, screen_h, COMPACT_MIN)
        self.root.geometry(window_geometry.format_geometry(*target))
        self._apply_sidebar_visibility()
        self.sync_header_density(target[0])
        self.sync_height_density(target[1])
        self._store_settings(window_geometry=normal_geom)
        if hasattr(self, "menubar"):
            self._build_menubar()

    def leave_compact_mode(self) -> None:
        if not self._compact_mode:
            return
        compact_geom = self._current_window_geometry_string()
        self._compact_mode = False
        self.root.minsize(*NORMAL_MIN)
        parsed = window_geometry.parse(self._compact_normal_geometry) or window_geometry.parse(self.settings.window_geometry)
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        if parsed is None:
            restored = window_geometry.clamp(1180, 820, None, None, screen_w, screen_h, NORMAL_MIN)
        else:
            rw, rh, rx, ry = parsed
            restored = window_geometry.clamp(max(NORMAL_MIN[0], rw), max(NORMAL_MIN[1], rh), rx, ry, screen_w, screen_h, NORMAL_MIN)
        self.root.geometry(window_geometry.format_geometry(*restored))
        self._apply_sidebar_visibility()
        self.sync_header_density(restored[0])
        self.sync_height_density(restored[1])
        self._store_settings(compact_window=compact_geom)
        if hasattr(self, "menubar"):
            self._build_menubar()

    def header_density(self, width: int | None = None) -> str:
        if self._compact_mode:
            return "minimal"
        if width is None:
            w = self.root.winfo_width()
            if w <= 1:
                parsed = window_geometry.parse(self._initial_geometry())
                w = parsed[0] if parsed is not None else 1180
        else:
            w = width
        if w >= HEADER_DENSITY_FULL:
            return "full"
        if w >= HEADER_DENSITY_COMPACT:
            return "compact"
        return "minimal"

    def height_density(self, height: int | None = None) -> str:
        if height is None:
            h = self.root.winfo_height()
            if h <= 1:
                parsed = window_geometry.parse(self._initial_geometry())
                h = parsed[1] if parsed is not None else 820
        else:
            h = height
        if h >= HEIGHT_DENSITY_FULL:
            return "full"
        if h >= HEIGHT_DENSITY_COMPACT:
            return "compact"
        return "minimal"

    def header_logo_color(self) -> str:
        """Theme role tinting Logo 01: ``view_title``, the contrast-checked (>= 4.5:1) Themenfarbe."""
        return self.theme.view_title

    def header_logo_metrics(self) -> tuple[int, int, int]:
        """Compute optical ``(height, top_inset, bottom_inset)`` aligned to title + subtitle ink."""
        title_font = font.Font(root=self.root, font=self.title_row.cget("font"))
        sub_font = font.Font(root=self.root, font=self.subtitle_row.cget("font"))
        top_inset = max(1, round(title_font.metrics("ascent") * 0.18))
        bottom_inset = max(1, int(sub_font.metrics("descent")))
        optical_height = max(24, (title_font.metrics("linespace") - top_inset) + SPACING[2] + sub_font.metrics("ascent"))
        return optical_height, top_inset, bottom_inset

    def sync_header_logo(self) -> None:
        if not hasattr(self, "header_logo") or not hasattr(self, "title_row") or not hasattr(self, "subtitle_row"):
            return
        canvas = self.header_logo
        if self._header_density == "minimal" or self._compact_mode:
            if canvas.winfo_manager():
                canvas.pack_forget()
            return
        height, top_inset, bottom_inset = self.header_logo_metrics()
        color = self.header_logo_color()
        carrier_bg = self.theme.paper
        canvas.configure(background=carrier_bg)
        key = (height, color, carrier_bg)
        if key != getattr(self, "_header_logo_key", None):
            self._header_logo_key = key
            draw_signet_canvas(canvas, height, color)
        pack_geom = (top_inset, bottom_inset)
        if not canvas.winfo_manager() or pack_geom != getattr(self, "_header_logo_geom", None):
            canvas.pack(
                side="left",
                anchor="w",
                padx=(0, SPACING[12]),
                pady=(top_inset, bottom_inset),
                before=self.title_block,
            )
            self._header_logo_geom = pack_geom
        self.header_card.schedule_layout()

    def _board_context(self) -> bool:
        """True while the board workspace (with its own side panel) is shown."""
        desktop = getattr(self, "_desktop", None)
        return self._compact_mode or desktop is None or not desktop.sidebar_applies()

    def pack_header_controls(self) -> None:
        if not hasattr(self, "header_controls"):
            return
        t = self.t
        density = self._header_density
        for btn in (
            self.nav_toggle_button,
            self.nav_home_button,
            self.sidebar_toggle_button,
            self.sidebar_narrow_button,
            self.theme_toggle_button,
            self.settings_header_button,
            self.header_overflow_button,
        ):
            btn.pack_forget()

        board = self._board_context()
        nav_glyph = workspaces.TOGGLE_GLYPH
        nav_text = self._nav_labels()[workspaces.sidebar_toggle_action(self._desktop.sidebar_state)] if hasattr(self, "_desktop") else ""
        side_text = t("sidebar.hide") if (self.sidebar_visible and not self._compact_mode) else t("sidebar.show")
        narrow_text = t("sidebar.expand") if self.sidebar_narrow() else t("sidebar.collapse")
        if density == "full":
            self.nav_toggle_button.configure(text=clip_button_text(f"{nav_glyph} {nav_text}"))
            self.nav_home_button.configure(text=clip_button_text(f"{NAV_ICONS['home']} {t('nav.home')}"))
            self.sidebar_toggle_button.configure(text=clip_button_text(f"{BOARD_PANEL_GLYPH} {side_text}"))
            self.sidebar_narrow_button.configure(text=clip_button_text(("» " if self.sidebar_narrow() else "« ") + narrow_text))
            self.theme_toggle_button.configure(text=clip_button_text(f"◐ {t('theme.toggle')}"))
            self.settings_header_button.configure(text=clip_button_text(f"⚙ {t('header.settings')}"))
            lead = [self.nav_home_button, self.sidebar_toggle_button, self.sidebar_narrow_button] if board else [self.nav_toggle_button]
            visible = [*lead, self.theme_toggle_button, self.settings_header_button]
        elif density == "compact":
            self.nav_toggle_button.configure(text=nav_glyph)
            self.nav_home_button.configure(text=NAV_ICONS["home"])
            self.sidebar_toggle_button.configure(text=BOARD_PANEL_GLYPH)
            self.theme_toggle_button.configure(text="◐")
            self.settings_header_button.configure(text="⚙")
            self.header_overflow_button.configure(text="⋯")
            lead = [self.nav_home_button, self.sidebar_toggle_button] if board else [self.nav_toggle_button]
            visible = [*lead, self.theme_toggle_button, self.settings_header_button, self.header_overflow_button]
        else:
            self.nav_toggle_button.configure(text=nav_glyph)
            self.nav_home_button.configure(text=NAV_ICONS["home"])
            self.sidebar_toggle_button.configure(text="▣" if self._compact_mode else BOARD_PANEL_GLYPH)
            self.header_overflow_button.configure(text="⋯")
            lead = [self.nav_home_button, self.sidebar_toggle_button] if board else [self.nav_toggle_button]
            visible = [*lead, self.header_overflow_button]

        for idx, btn in enumerate(visible):
            pad_right = 0 if idx == len(visible) - 1 else SPACING[8]
            btn.pack(side="left", fill="y", padx=(0, pad_right))

    def sync_header_density(self, width: int | None = None) -> str:
        self._header_density = self.header_density(width)
        self.sync_header_logo()
        self.pack_header_controls()
        return self._header_density

    def sync_height_density(self, height: int | None = None) -> str:
        """Track responsive height density while keeping canonical D112 HeaderCard padding."""
        self._height_density = self.height_density(height)
        return self._height_density

    def _on_root_configure(self, event: tk.Event) -> None:
        if event.widget is not self.root:
            return
        width, height = int(event.width), int(event.height)
        if width <= 1 or height <= 1:
            return
        size = (width, height)
        if size == self._last_root_size:
            return
        self._last_root_size = size
        if not self._compact_mode and self.sidebar_visible:
            if width < SIDEBAR_AUTO_NARROW_WIDTH and not self._sidebar_auto_narrow:
                self._sidebar_auto_narrow = True
                self._apply_sidebar_visibility()
            elif width >= SIDEBAR_AUTO_RESTORE_WIDTH and self._sidebar_auto_narrow:
                self._sidebar_auto_narrow = False
                self._apply_sidebar_visibility()
        self.sync_header_density(width)
        self.sync_height_density(height)

    def _toggle_theme_mode(self) -> None:
        self.apply_theme(toggle_partner_theme(self.theme.mode))

    def show_header_overflow_menu(self) -> None:
        t = self.t
        chk = action_picker.check_label
        entries = [
            (chk(t("view.compact_mode"), self._compact_mode), self.toggle_compact_mode, "", "compact_mode"),
            (t("nav.home"), self.show_home, "", "home"),
            (chk(t("view.navigation"), self._desktop.sidebar_user_state != "hidden"), self.toggle_nav_sidebar, "", "toggle_navigation"),
            (chk(t("view.sidebar"), self.sidebar_visible and not self._compact_mode), self.toggle_sidebar, "", "toggle_sidebar"),
            (chk(t("view.sidebar_narrow"), self.sidebar_narrow() and self.sidebar_visible), self.toggle_sidebar_narrow, "", "toggle_sidebar_narrow"),
            None,
            (t("button.engine"), self._open_engine_dialog, "", "engine_settings"),
            (t("text_board.button"), self._open_text_board, "", "text_board"),
            None,
            *self._theme_menu_entries(),
            None,
            (t("about.title"), self.show_about_dialog, "", "about"),
        ]
        if self._overflow_menu is not None:
            try:
                self._overflow_menu.destroy()
            except tk.TclError:
                pass
        menu = tk.Menu(self.root, tearoff=False)
        for item in entries:
            if item is None:
                menu.add_separator()
            elif isinstance(item[1], list):
                sub = tk.Menu(menu, tearoff=False)
                for sub_item in item[1]:
                    if sub_item is None:
                        sub.add_separator()
                    else:
                        sub.add_command(label=sub_item[0], command=sub_item[1])
                menu.add_cascade(label=item[0], menu=sub)
            else:
                menu.add_command(label=item[0], command=item[1])
        self._overflow_menu = menu
        btn = self.header_overflow_button
        try:
            menu.tk_popup(btn.winfo_rootx(), btn.winfo_rooty() + btn.winfo_height())
        finally:
            try:
                menu.grab_release()
            except tk.TclError:
                pass

    def show_about_dialog(self, *, modal: bool = True) -> tk.Toplevel:
        from . import glide_views

        dialog = glide_views.software_view(self, modal=False, system=True)
        self.about_dialog = dialog

        def _cleanup(event: tk.Event) -> None:
            if event.widget is dialog and self.about_dialog is dialog:
                self.about_dialog = None

        dialog.bind("<Destroy>", _cleanup, add="+")
        if modal:
            modal_session.wait_modal(self.root, dialog, parent=self.root)
        return dialog

    def _label(self, master, *, text=None, var=None, role="body", bold=False, muted=False) -> tk.Label:
        theme = self.theme
        styles = ("bold",) if bold else ()
        label = tk.Label(
            master, text=text, textvariable=var, background=theme.acetate,
            foreground=theme.muted_ink if muted else theme.ink,
            font=font_spec(role, *styles, scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            wraplength=250, justify="left", anchor="w",
        )
        self._wrap_labels.append(label)
        self._register_theme(lambda p, lbl=label, is_muted=muted, r=role, st=styles: lbl.configure(
            background=p.acetate, foreground=p.muted_ink if is_muted else p.ink,
            font=font_spec(r, *st, scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
        ))
        return label

    def _build_play_panel(self) -> None:
        t = self.t
        theme = self.theme
        self.play_viewport, self.play_canvas, self.play_panel = self._scrollable_panel()
        canvas, panel = self.play_canvas, self.play_panel
        row = 0
        self.play_mode_label = self._label(panel, text=t("play.mode_label"), role="caption", bold=True)
        self.play_mode_label.grid(row=row, column=0, sticky="ew")
        row += 1
        self.mode_buttons: dict[str, GlideRadiobutton] = {}
        for value, key in (("human-vs-human", "mode.human"), ("human-vs-bot-white", "mode.bot_white"),
                           ("human-vs-bot-black", "mode.bot_black")):
            button = GlideRadiobutton(
                panel, text=t(key), value=value, variable=self.mode_var, anchor="w",
                bg=theme.acetate, fg=theme.ink, selectcolor=theme.paper,
                disabledforeground=theme.disabled_ink,
                highlightthickness=0, highlightbackground=theme.acetate, highlightcolor=theme.focus_ink,
                font=font_spec("body", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            )
            button.grid(row=row, column=0, sticky="ew")
            self.mode_buttons[value] = button
            self._register_theme(lambda p, b=button: b.configure(
                bg=p.acetate, fg=p.ink, selectcolor=p.paper,
                disabledforeground=p.disabled_ink, highlightcolor=p.focus_ink,
                font=font_spec("body", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ))
            row += 1
        level_row = tk.Frame(panel, background=theme.acetate)
        level_row.grid(row=row, column=0, sticky="ew", pady=(4, 8))
        level_row.grid_columnconfigure(1, weight=1)
        self.play_level_label = level_lbl = tk.Label(
            level_row, text=t("play.level_label"), background=theme.acetate, foreground=theme.ink,
            font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
        )
        level_lbl.grid(row=0, column=0, sticky="w")
        self.level_menu = tk.OptionMenu(level_row, self.preset_var, *[self._preset_label(p.id) for p in self.presets],
                                        command=lambda _v: self._on_preset_changed())
        apply_optionmenu_theme(self.level_menu, theme)
        self.level_menu.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self._register_theme(lambda p: (
            level_row.configure(background=p.acetate),
            level_lbl.configure(
                background=p.acetate, foreground=p.ink,
                font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ),
            apply_optionmenu_theme(self.level_menu, p),
        ))
        row += 1
        self.new_game_button = self._button(panel, t("button.new_game"), self._new_game, role="new")
        self.new_game_button.grid(row=row, column=0, sticky="ew", pady=3)
        row += 1
        controls = tk.Frame(panel, background=theme.acetate)
        controls.grid(row=row, column=0, sticky="ew")
        controls.grid_columnconfigure((0, 1), weight=1, uniform="actions")
        self.undo_button = self._button(controls, t("button.undo"), self._undo)
        self.undo_button.grid(row=0, column=0, sticky="ew", pady=3, padx=(0, 3))
        self.redo_button = self._button(controls, t("button.redo"), self._redo)
        self.redo_button.grid(row=0, column=1, sticky="ew", pady=3, padx=(3, 0))
        self.flip_button = self._button(controls, t("button.flip"), self._flip_board)
        self.flip_button.grid(row=1, column=0, sticky="ew", pady=3, padx=(0, 3))
        self.resign_button = self._button(controls, t("button.resign"), self._resign)
        self.resign_button.grid(row=1, column=1, sticky="ew", pady=3, padx=(3, 0))
        self.save_button = self._button(controls, t("button.save_game"), self._save_game)
        self.save_button.grid(row=2, column=0, sticky="ew", pady=3, padx=(0, 3))
        self.copy_pgn_button = self._button(controls, t("button.copy_pgn"), self._copy_pgn)
        self.copy_pgn_button.grid(row=2, column=1, sticky="ew", pady=3, padx=(3, 0))
        self.claim_button = self._button(controls, t("button.claim_draw"), self._claim_draw)
        self.claim_button.grid(row=3, column=0, sticky="ew", pady=3, padx=(0, 3))
        self._attach_tooltip(self.claim_button, lambda: self.t("tooltip.claim_draw"))
        self.library_button = self._button(controls, t("button.library"), self._open_library)
        self.library_button.grid(row=3, column=1, sticky="ew", pady=3, padx=(3, 0))
        row += 1
        self.position_button = self._button(panel, t("position.button"), self._open_position)
        self.position_button.grid(row=row, column=0, sticky="ew", pady=3)
        row += 1
        self._label(panel, var=self.action_state_text, role="caption", muted=True).grid(row=row, column=0, sticky="ew", pady=(6, 0))
        row += 1
        self.clock_label = self._label(panel, var=self.clock_text, role="caption", bold=True)
        self.clock_label.grid(row=row, column=0, sticky="ew", pady=(6, 0))
        self.clock_label.grid_remove()
        row += 1
        divider = tk.Frame(panel, height=1, background=theme.line)
        divider.grid(row=row, column=0, sticky="ew", pady=(12, 8))
        row += 1
        self.bot_label = self._label(panel, var=self.bot_text, role="caption", bold=True)
        self.bot_label.grid(row=row, column=0, sticky="ew")
        row += 1
        bot_controls = tk.Frame(panel, background=theme.acetate)
        bot_controls.grid(row=row, column=0, sticky="ew", pady=(6, 0))
        bot_controls.grid_columnconfigure((0, 1), weight=1, uniform="actions")
        self.retry_bot_button = self._button(bot_controls, t("button.retry_bot"), self._retry_bot)
        self.retry_bot_button.grid(row=0, column=0, sticky="ew", padx=(0, 3))
        self._attach_tooltip(self.retry_bot_button, lambda: self.t("tooltip.retry_bot"))
        self.engine_button = self._button(bot_controls, t("button.engine"), self._open_engine_dialog)
        self.engine_button.grid(row=0, column=1, sticky="ew", padx=(3, 0))
        self._register_theme(lambda p: (
            controls.configure(background=p.acetate),
            divider.configure(background=p.line),
            bot_controls.configure(background=p.acetate),
        ))

        self._play_button_keys = [
            (self.new_game_button, "button.new_game"),
            (self.undo_button, "button.undo"),
            (self.redo_button, "button.redo"),
            (self.flip_button, "button.flip"),
            (self.resign_button, "button.resign"),
            (self.save_button, "button.save_game"),
            (self.copy_pgn_button, "button.copy_pgn"),
            (self.claim_button, "button.claim_draw"),
            (self.library_button, "button.library"),
            (self.position_button, "position.button"),
            (self.retry_bot_button, "button.retry_bot"),
            (self.engine_button, "button.engine"),
        ]
        play_actions = (
            self.undo_button, self.redo_button, self.flip_button, self.resign_button, self.save_button,
            self.copy_pgn_button, self.claim_button, self.library_button,
        )
        bot_actions = (self.retry_bot_button, self.engine_button)
        paired_buttons = (*play_actions, *bot_actions)

        def resize_content(width: int) -> None:
            action_font = font.Font(root=self.root, font=self.undo_button.cget("font"))
            longest_label = max(action_font.measure(button.cget("text")) for button in paired_buttons)
            h_pad = SPACING[6]
            needed_single = longest_label + h_pad * 2 + 12
            col_width = max(1, (width - 6) // 2)
            stacked = col_width < needed_single
            columns = 1 if stacked else 2
            single_col_avail = max(1, width - 6)
            wraplength = 0 if (not stacked or single_col_avail >= needed_single) else max(1, width - 24)
            for actions in (play_actions, bot_actions):
                for index, button in enumerate(actions):
                    r_idx, column = divmod(index, columns)
                    gap = (0, 0) if stacked else ((0, 3) if column == 0 else (3, 0))
                    button.grid_configure(row=r_idx, column=column, columnspan=2 if stacked else 1, padx=gap, pady=3)
                    button.configure(wraplength=wraplength, justify="left", padx=h_pad)
            for button in (*self.mode_buttons.values(), self.position_button):
                button.configure(wraplength=max(1, width - 30), justify="left")

        self._relayout_play_panel = lambda: resize_content(
            canvas.winfo_width() if canvas.winfo_width() > 1 else SIDEBAR_WIDTH - 36
        )

        self._bind_panel_scroll(
            canvas, panel,
            (*paired_buttons, *self.mode_buttons.values(), self.level_menu, self.new_game_button, self.position_button),
            resize_content,
        )

    def _refresh_play_locale(self, preset_id: str) -> None:
        self.text_board_button.configure(text=clip_button_text(self.t("text_board.button")))
        for tab in ("play", "moves", "puzzles"):
            self.tab_rail.children[tab].configure(text=self.t(f"tab.{tab}"))
        self.play_mode_label.configure(text=self.t("play.mode_label"))
        self.play_level_label.configure(text=self.t("play.level_label"))
        for mode, key in (
            ("human-vs-human", "mode.human"),
            ("human-vs-bot-white", "mode.bot_white"),
            ("human-vs-bot-black", "mode.bot_black"),
        ):
            self.mode_buttons[mode].configure(text=self.t(key))
        for button, key in self._play_button_keys:
            button.configure(text=clip_button_text(self.t(key)))

        menu = self.level_menu.nametowidget(self.level_menu.cget("menu"))
        self._level_labels = [self.t(preset.label_key) for preset in self.presets]
        for index, label in enumerate(self._level_labels):
            if not hasattr(self, "_level_menu_bound"):
                # One command per entry for the whole session: configuring a new lambda on
                # every language change would leave the old Tcl commands behind.
                menu.entryconfigure(index, command=lambda i=index: self._select_preset_label(self._level_labels[i]))
            menu.entryconfigure(index, label=label)
        self._level_menu_bound = True
        self.preset_var.set(self._preset_label(preset_id))

    def _select_preset_label(self, label: str) -> None:
        self.preset_var.set(label)
        self._on_preset_changed()

    def _scrollable_panel(self) -> tuple[tk.Frame, tk.Canvas, tk.Frame]:
        theme = self.theme
        viewport = tk.Frame(self.panel, background=theme.acetate)
        viewport.grid(row=0, column=0, sticky="nsew")
        viewport.grid_rowconfigure(0, weight=1)
        viewport.grid_columnconfigure(0, weight=1)
        canvas = tk.Canvas(viewport, background=theme.acetate, highlightthickness=0, borderwidth=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar = ThemedAutoScrollbar(
            viewport,
            bg_color=theme.acetate, track_color=theme.line,
            thumb_color=theme.muted_ink, active_thumb_color=theme.ink,
            width=12,
        )
        scrollbar.set_command(canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=scrollbar.set)
        panel = tk.Frame(canvas, background=theme.acetate)
        panel.grid_columnconfigure(0, weight=1)
        canvas.create_window(0, 0, window=panel, anchor="nw", tags=("panel-content",))
        panel.bind("<Configure>", lambda event: canvas.configure(scrollregion=(0, 0, event.width, event.height)))
        self._register_theme(lambda p: (
            viewport.configure(background=p.acetate),
            canvas.configure(background=p.acetate),
            panel.configure(background=p.acetate),
            scrollbar.set_theme(p.acetate, p.line, p.muted_ink, p.ink),
        ))
        return viewport, canvas, panel

    @staticmethod
    def _bind_panel_scroll(
        canvas: tk.Canvas, panel: tk.Frame, controls: Sequence[tk.Widget], resize_content: Callable[[int], None],
    ) -> None:
        window, = canvas.find_withtag("panel-content")

        def resize(event: tk.Event) -> None:
            if int(canvas.itemcget(window, "width")) == event.width:
                return
            canvas.itemconfigure(window, width=event.width)
            resize_content(event.width)

        canvas.bind("<Configure>", resize)

        def show_focus(event: tk.Event) -> None:
            widget = event.widget
            top = widget.winfo_rooty() - panel.winfo_rooty()
            bottom = top + widget.winfo_height()
            view_top = canvas.canvasy(0)
            view_height = canvas.winfo_height()
            if top < view_top:
                canvas.yview_moveto(top / panel.winfo_height())
            elif bottom > view_top + view_height:
                canvas.yview_moveto((bottom - view_height) / panel.winfo_height())

        for widget in controls:
            widget.bind("<FocusIn>", show_focus, add="+")
        # One router per window reaches every descendant, also later ones (P0 scroll).
        ScrollRouter.for_widget(canvas).register(canvas, target=canvas)

    def _build_moves_panel(self) -> None:
        t = self.t
        theme = self.theme
        panel = self.moves_panel = tk.Frame(self.panel, background=theme.acetate)
        panel.grid(row=0, column=0, sticky="nsew")
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)
        title_lbl = tk.Label(
            panel, text=t("moves.title"), background=theme.acetate, foreground=theme.ink,
            font=font_spec("section", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            anchor="w",
        )
        title_lbl.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.empty_moves_label = self._label(panel, text=t("moves.empty"), muted=True)
        self.empty_moves_label.grid(row=1, column=0, sticky="new")
        list_frame = self.move_list_frame = tk.Frame(panel, background=theme.acetate)
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        self.move_list = GlideListbox(
            list_frame,
            font=font_spec("body", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice, mono=True),
            exportselection=False,
            bg=theme.paper, fg=theme.ink,
            selectbackground=theme.selection, selectforeground=theme.selection_text,
            highlightthickness=1, highlightbackground=theme.input_border,
            highlightcolor=theme.brand_blue,
        )
        self._move_list_scrollbar = ThemedAutoScrollbar(
            list_frame,
            bg_color=theme.acetate, track_color=theme.line,
            thumb_color=theme.muted_ink, active_thumb_color=theme.ink,
            width=12,
        )
        self._move_list_scrollbar.set_command(self.move_list.yview)
        self.move_list.grid(row=0, column=0, sticky="nsew")
        self._move_list_scrollbar.grid(row=0, column=1, sticky="ns")
        self.move_list.configure(yscrollcommand=self._move_list_scrollbar.set)
        list_frame.grid_remove()
        self.replay_button = self._button(panel, t("replay.title"), lambda: self._open_replay(self.game))
        self.replay_button.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        self._register_theme(lambda p: (
            panel.configure(background=p.acetate),
            title_lbl.configure(
                background=p.acetate, foreground=p.ink,
                font=font_spec("section", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ),
            list_frame.configure(background=p.acetate),
            self.move_list.configure(
                bg=p.paper, fg=p.ink,
                selectbackground=p.selection, selectforeground=p.selection_text,
                highlightbackground=p.input_border, highlightcolor=p.brand_blue,
                font=font_spec("body", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice, mono=True),
            ),
            self._move_list_scrollbar.set_theme(p.acetate, p.line, p.muted_ink, p.ink),
        ))

    def _build_puzzle_panel(self) -> None:
        t = self.t
        theme = self.theme
        self.puzzle_viewport, canvas, self.puzzle_panel = self._scrollable_panel()
        panel = self.puzzle_panel
        pack_section = tk.Frame(panel, background=theme.acetate)
        pack_section.grid_columnconfigure(0, weight=1)
        self.puzzle_pack_button = self._button(pack_section, t("puzzle.packs"), self._open_puzzle_packs)
        if self._pack_library is not None:
            pack_section.grid(row=0, column=0, sticky="ew", pady=(0, 8))
            self.puzzle_pack_button.grid(row=0, column=0, sticky="ew")
        self.puzzle_pack_feedback_label = self._label(pack_section, var=self.puzzle_pack_feedback, role="caption")
        self.puzzle_pack_feedback_label.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.puzzle_pack_feedback_label.grid_remove()
        self.puzzle_pack_text.set(self._pack_description())
        self._label(panel, var=self.puzzle_title_text, role="body", bold=True).grid(row=1, column=0, sticky="ew")
        self._label(panel, var=self.puzzle_meta_text, role="caption", muted=True).grid(row=2, column=0, sticky="ew", pady=(2, 8))
        self.puzzle_feedback_label = self._label(panel, var=self.puzzle_feedback_text, role="body")
        self.puzzle_feedback_label.grid(row=3, column=0, sticky="ew", pady=(4, 12))
        self.hint_button = self._button(panel, t("button.hint"), self._puzzle_hint)
        self.hint_button.grid(row=4, column=0, sticky="ew", pady=3)
        self.solution_button = self._button(panel, t("button.solution"), self._puzzle_reveal)
        self.solution_button.grid(row=5, column=0, sticky="ew", pady=3)
        self.explain_solution_button = self._button(
            panel, t("puzzle.explain_solution"), self._explain_puzzle_solution,
        )
        self.explain_solution_button.grid(row=6, column=0, sticky="ew", pady=3)
        self.puzzle_coach_label = self._label(panel, var=self.puzzle_coach_text, role="body")
        self.puzzle_coach_label.grid(row=7, column=0, sticky="ew", pady=(4, 8))
        self.puzzle_coach_label.grid_remove()
        self.next_puzzle_button = self._button(panel, t("button.next_puzzle"), self._next_puzzle, role="new")
        self.next_puzzle_button.grid(row=8, column=0, sticky="ew", pady=3)
        self.retry_puzzle_button = self._button(panel, t("puzzle.retry"), self._retry_puzzle)
        self.retry_puzzle_button.grid(row=9, column=0, sticky="ew", pady=3)
        filters = tk.Frame(panel, background=theme.acetate)
        filters.grid(row=10, column=0, sticky="ew", pady=(8, 0))
        filters.grid_columnconfigure(1, weight=1)
        self._puzzle_filter_labels = []
        filter_keys = ("puzzle.filter_theme", "puzzle.filter_rating")
        if self.db is not None:
            filter_keys += ("puzzle.filter_status",)
        for row, key in enumerate(filter_keys):
            label = self._label(filters, text=t(key), role="caption")
            label.grid(row=row, column=0, sticky="w")
            self._puzzle_filter_labels.append((label, key))
        self.puzzle_theme_filter = ttk.Combobox(
            filters, state="readonly", values=self._puzzle_theme_labels(), width=12, style="Glide.TCombobox",
        )
        self.puzzle_rating_filter = ttk.Combobox(
            filters, state="readonly", values=self._puzzle_rating_labels(), width=12, style="Glide.TCombobox",
        )
        self.puzzle_status_filter = ttk.Combobox(
            filters, state="readonly",
            values=self._puzzle_status_labels(),
            width=12, style="Glide.TCombobox",
        )
        dropdowns = (self.puzzle_theme_filter, self.puzzle_rating_filter)
        if self.db is not None:
            dropdowns += (self.puzzle_status_filter,)
        for row, dropdown in enumerate(dropdowns):
            dropdown.grid(row=row, column=1, sticky="ew", padx=(8, 0), pady=2)
            dropdown.current(0)
            dropdown.bind("<<ComboboxSelected>>", self._apply_puzzle_filters)
        self.atlas_section = RoundedSurfaceCard(
            panel,
            bg_color=theme.acetate,
            fill_color=theme.paper,
            outline_color=theme.line,
            radius=self._corner_radius,
            padding=6,
            auto_height=True,
        )
        self.atlas_section.grid(row=11, column=0, sticky="ew", pady=(12, 0))
        self.atlas_title_lbl = atlas_title_lbl = tk.Label(
            self.atlas_section.inner, text=t("puzzle.atlas_title"), background=theme.paper, foreground=theme.ink, anchor="w",
            font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            padx=6, pady=3,
        )
        atlas_title_lbl.pack(fill="x")
        self.puzzle_atlas = PuzzleAtlas(self.atlas_section.inner, theme=theme)
        self.puzzle_atlas.pack(fill="x")
        self._register_theme(lambda p: (
            pack_section.configure(background=p.acetate),
            filters.configure(background=p.acetate),
            self.atlas_section.set_theme(
                bg_color=p.acetate, fill_color=p.paper, outline_color=p.line, radius=self._corner_radius,
            ),
            atlas_title_lbl.configure(
                background=p.paper, foreground=p.ink,
                font=font_spec("caption", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            ),
            self.puzzle_atlas.set_theme(p),
        ))
        if self.db is not None:
            self._label(panel, var=self.puzzle_progress_text, role="caption", muted=True).grid(
                row=13, column=0, sticky="ew", pady=(6, 0),
            )
            self.puzzle_history_label = self._label(panel, var=self.puzzle_history_text, role="caption", muted=True)
            self.puzzle_history_label.grid(row=12, column=0, sticky="ew", pady=(6, 0))
            self.puzzle_history_label.grid_remove()
        self._label(panel, var=self.puzzle_pack_text, role="caption", muted=True).grid(
            row=14, column=0, sticky="ew", pady=(8, 0),
        )
        buttons = (self.puzzle_pack_button, self.hint_button, self.solution_button,
                   self.explain_solution_button, self.next_puzzle_button, self.retry_puzzle_button)
        controls = (*buttons, *dropdowns)

        def resize_buttons(width: int) -> None:
            for button in buttons:
                button.configure(wraplength=max(1, width - 32), justify="left")

        self._bind_panel_scroll(canvas, panel, controls, resize_buttons)

    def _puzzle_theme_labels(self) -> tuple[str, ...]:
        return (self.t("puzzle.all_themes"), *(self.t.puzzle_theme_label(theme) for theme in self._puzzle_themes))

    def _puzzle_rating_labels(self) -> tuple[str, ...]:
        return (self.t("puzzle.all_ratings"), *(
            self.t("puzzle.rating_from", rating=lower) if upper is None else f"{lower}–{upper}"
            for lower, upper in PUZZLE_RATING_RANGES
        ))

    def _puzzle_status_labels(self) -> tuple[str, ...]:
        return tuple(self.t(f"puzzle.status_{key}") for key in ("all", "open", "review", "due"))

    def _refresh_puzzle_locale(self) -> None:
        for label, key in self._puzzle_filter_labels:
            label.configure(text=self.t(key))
        for button, key in (
            (self.puzzle_pack_button, "puzzle.packs"),
            (self.hint_button, "puzzle.hint_target_button" if self._puzzle_hint_stage else "button.hint"),
            (self.solution_button, "button.solution"),
            (self.explain_solution_button, "puzzle.explain_solution"),
            (self.next_puzzle_button, "button.next_puzzle"),
            (self.retry_puzzle_button, "puzzle.retry"),
        ):
            button.configure(text=clip_button_text(self.t(key)))
        relabel_combobox(self.puzzle_theme_filter, self._puzzle_theme_labels())
        relabel_combobox(self.puzzle_rating_filter, self._puzzle_rating_labels())
        relabel_combobox(self.puzzle_status_filter, self._puzzle_status_labels())
        self.atlas_title_lbl.configure(text=self.t("puzzle.atlas_title"))
        self.puzzle_pack_text.set(self._pack_description())
        self._render_puzzle_feedback()
        self._update_puzzle_history()
        self._update_puzzle_progress()

    def _bind_shortcuts(self) -> None:
        def invoke(action):
            return lambda _e: (action(), "break")[1]

        entries = (
            app_host.primary_shortcuts("z", invoke(self._undo), self.platform)
            + app_host.primary_shortcuts("y", invoke(self._redo), self.platform)
            + app_host.primary_shortcuts("Z", invoke(self._redo), self.platform, shift=True)
            + app_host.primary_shortcuts("n", invoke(self._new_game), self.platform)
            + app_host.primary_shortcuts("comma", invoke(self.open_settings), self.platform)
        )
        app_host.bind_shortcuts(self.root, entries, self.platform)

    def _update_panel_wraplengths(self, _event: tk.Event | None = None) -> None:
        wraplength = max(120, min(320, self.panel.winfo_width() - 40))
        for label in self._wrap_labels:
            label.configure(wraplength=wraplength)

    def _button(self, master: tk.Misc, label: str, command, *, role: str = "neutral", stretch: bool = True) -> RoundedButton:
        if role not in BUTTON_ROLES:
            raise ValueError(f"Unknown button role: {role}")
        background, foreground = self.theme.button_colors(role)
        hover_bg = self.theme.hover if role == "neutral" else self.theme.action_new_bg
        extra = {"width": 1} if stretch else {}
        button = RoundedButton(
            master, text=clip_button_text(label), command=command,
            background=background, foreground=foreground,
            activebackground=self.theme.ink, activeforeground=self.theme.acetate,
            disabledforeground=self.theme.disabled_ink,
            hover_bg=hover_bg,
            border_color=background if role == "new" else self.theme.line,
            focus_color=self.theme.focus_ink,
            carrier_bg=self.theme.acetate,
            padx=SPACING[10], pady=SPACING[7], anchor="w" if stretch else "center",
            font=font_spec("body", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
            radius=self._field_radius(),
            **extra,
        )
        self._register_theme(lambda p, btn=button, btn_role=role: btn.configure(
            background=p.button_colors(btn_role)[0],
            foreground=p.button_colors(btn_role)[1],
            activebackground=p.ink,
            activeforeground=p.acetate,
            disabledforeground=p.disabled_ink,
            hover_bg=p.hover if btn_role == "neutral" else p.action_new_bg,
            border_color=p.action_new_bg if btn_role == "new" else p.line,
            focus_color=p.focus_ink,
            carrier_bg=p.acetate,
            radius=self._field_radius(),
            font=font_spec("body", "bold", scale_choice=self.settings.font_scale_choice, weight_choice=self.settings.font_weight_choice),
        ))
        _bind_button_enter(button)
        return button

    # ----- panels / modes ----------------------------------------------
    def _show_panel(self, name: str) -> None:
        if self._desktop.current == "home":
            self.show_board()
        panels = {"play": self.play_viewport, "moves": self.moves_panel, "puzzles": self.puzzle_viewport}
        if name not in panels:
            raise ValueError(f"Unknown game panel: {name}")
        for panel in panels.values():
            panel.grid_remove()
        panels[name].grid()
        previous, self.active_panel = getattr(self, "active_panel", "play"), name
        area_map = {"play": WorkspaceArea.PLAY, "moves": WorkspaceArea.ANALYZE, "puzzles": WorkspaceArea.PUZZLE}
        self.navigation.open(AppRoute(area_map[name], OpenIntent.INSPECT))
        if name == "puzzles" and previous != "puzzles":
            if self.puzzle is None:
                self._start_puzzle(self.puzzle_index)
            self._update_puzzle_progress()
            self._refresh()
        elif previous == "puzzles" and name != "puzzles":
            if self._chain is not None and self._save_mate_chain():
                self._leave_mate_chain()
            self.board.set_orientation(self.orientation)
            self._refresh()

    def _preset_label(self, preset_id: str) -> str:
        preset = next(p for p in self.presets if p.id == preset_id)
        return self.t(preset.label_key)

    def _selected_preset(self) -> BotPreset:
        label = self.preset_var.get()
        return next((p for p in self.presets if self.t(p.label_key) == label), self.presets[2])

    def _on_preset_changed(self) -> None:
        preset = self._selected_preset()
        provider = self.controller.provider
        if isinstance(provider, UCIBot):
            provider.set_preset(preset)
        self._store_settings(bot_preset_id=preset.id)
        self._autosave_session(self.controller.view())

    def _store_settings(self, **changes) -> None:
        """Persist ``changes``; unsaved live-preview values are never written.

        ``self.settings`` is the effective (visible) state. While a preview is open
        (``apply_appearance(..., persist=False)``) the stored state differs from it by
        ``_preview_baseline``; the file always receives the stored state plus ``changes``.
        """
        updated = replace(self.settings, **changes)
        if self.layout is not None:
            stored = replace(updated, **{k: v for k, v in self._preview_baseline.items() if k not in changes})
            save_settings(self.layout.settings, stored)
        self.settings = updated
        for key in changes:
            self._preview_baseline.pop(key, None)

    @property
    def preview_pending(self) -> dict[str, object]:
        """Settings shown by a live preview but not saved, mapped to their stored values."""
        return dict(self._preview_baseline)

    def revert_appearance_preview(self) -> None:
        """Return every unsaved preview value to its stored state (no disk access)."""
        stored = {k: v for k, v in self._preview_baseline.items() if k != "piece_view"}
        if self._preview_baseline:
            self.apply_appearance(**stored, persist=False)
        self._preview_baseline.clear()

    def _register_engine_path(
        self, executable: Path, arguments: tuple[str, ...] = (), display_name: str | None = None,
    ) -> EngineProfile:
        path = executable.expanduser().absolute()
        existing = self.engine_registry.profile_for_command(path, arguments)
        return existing or self.engine_registry.register(path, arguments=arguments, display_name=display_name)

    def _launch_engine(self, engine_id: str) -> EngineConfig:
        profile = next((p for p in self.engine_registry.profiles() if p.engine_id == engine_id), None)
        if profile is not None and profile.origin == BUNDLED_ORIGIN and self._offline_lookup is not None:
            if self._offline_pending:
                raise EngineConfigError(self.t("offline.preparing"))
            if engine_id != self._bundled_engine_id:
                raise EngineConfigError(self.t("offline.bundle_missing"))
        config = self.engine_registry.launch_configuration(engine_id)
        if config.is_mock and is_product_package():
            raise EngineConfigError(self.t("offline.bundle_missing"))
        return config

    def _configured_engine(self, settings: Settings) -> EngineConfig:
        if settings.engine_profile_id is not None:
            try:
                return self._launch_engine(settings.engine_profile_id)
            except KeyError as error:
                raise EngineConfigError("The selected engine registration is unavailable.") from error
        if settings.engine_path is None:
            if self._offline_pending:
                raise EngineConfigError(self.t("offline.preparing"))
            if is_product_package():
                raise EngineConfigError(self.t("offline.bundle_missing"))
            config, warning = resolve_engine_config(None)
            if warning or (config.is_mock and not settings.development_mock):
                raise EngineConfigError(warning or self.t("engine.missing"))
            return config
        path = Path(settings.engine_path).expanduser().absolute()
        profile = self.engine_registry.profile_for_command(path)
        if profile is None:
            raise EngineConfigError("Register and test the selected engine before use.")
        return self._launch_engine(profile.engine_id)

    def _create_provider(self, preset: BotPreset, settings: Settings) -> MoveProvider:
        return UCIBot(self._configured_engine(settings), preset)

    def _setup_for_mode(self, mode: str) -> GameSetup:
        if mode == "human-vs-bot-white":
            return GameSetup.against_bot(Color.WHITE)
        if mode == "human-vs-bot-black":
            return GameSetup.against_bot(Color.BLACK)
        return GameSetup.two_players()

    # ----- game commands ------------------------------------------------
    def _has_game_to_replace(self) -> bool:
        return (self.game.can_undo or self.game.can_redo or self.controller.clock_reading() is not None
                or self._session_blocked)

    def _game_command_context(self) -> CommandContext:
        snapshot = self._saved_session if self._session_game is self.game else None
        return CommandContext(
            session_id=snapshot.session_id if snapshot is not None else None,
            expected_revision=len(self.game.moves),
            generation=self.controller.generation,
        )

    def _new_game(self, time_control: TimeControl | None = None) -> None:
        context = self._game_command_context()
        payload = {"time_control": time_control}
        result = self.command_bus.dispatch(CommandId.PLAY_NEW, context, payload)
        if result.status is CommandStatus.NEEDS_CONFIRMATION:
            if self._session_conflict:
                accepted = self._confirm_conflict_departure()
            else:
                accepted = messagebox.askyesno(
                    self.t("new_game.confirm_title"), self.t("new_game.confirm_body"), parent=self.root,
                )
            if not accepted:
                return
            result = self.command_bus.dispatch(CommandId.PLAY_NEW, replace(context, confirmed=True), payload)
        if result.error is not None:
            self.interaction_text.set(self.t("engine.test_failed", error=result.error.detail))
        elif result.status is CommandStatus.OK:
            self.show_board()

    def _new_timed_game(self) -> None:
        controls = ((1, 0), (2, 1), (3, 0), (3, 2), (5, 0), (5, 3), (10, 0), (10, 5), (15, 10), (30, 0), (60, 0))
        labels = [f"{minutes}+{increment}" for minutes, increment in controls]
        index = self._choose_item(self.t("clock.new"), [*labels, self.t("clock.custom")], self.t("button.new_game"))
        if index is None:
            return
        if index == len(controls):
            time_control = ask_time_control(self.root, self.t, self.theme)
        else:
            minutes, increment = controls[index]
            time_control = TimeControl(minutes * 60_000, increment * 1000)
        if time_control is not None:
            self._new_game(time_control)

    def _decide_timeout(self) -> None:
        view = self.controller.view()
        if view.flagged is None or view.outcome.status is not GameStatus.ACTIVE:
            return
        choice = messagebox.askyesnocancel(
            self.t("clock.decide"), self.t("clock.decide_prompt", side=self._side(view.flagged.opposite)),
            parent=self.root, default=messagebox.CANCEL,
        )
        if choice is not None:
            self.controller.adjudicate_timeout(draw=not choice)

    def start_game(
        self, mode: str, *, time_control: TimeControl | None = None, initial_fen: str | None = None,
    ) -> None:
        """Start a game in ``mode`` without confirmation (used by tests and New game)."""
        setup = replace(self._setup_for_mode(mode), time_control=time_control, initial_fen=initial_fen)
        if setup.mode is PlayMode.HUMAN_VS_BOT:
            preset = self._selected_preset()
            provider = self.controller.provider
            if provider is None or self._provider_stale:
                self.controller.set_provider(self._provider_factory(preset, self.settings))
                self._provider_stale = False
            elif isinstance(provider, UCIBot):
                provider.set_preset(preset)
            human = Color.WHITE if mode == "human-vs-bot-white" else Color.BLACK
            self.orientation = "white" if human is Color.WHITE else "black"
            self.board.set_orientation(self.orientation)
        self.mode_var.set(mode)
        self._store_settings(play_mode=mode)
        self._game_headers.clear()
        self._session_blocked = self._session_conflict
        self.controller.new_game(setup)

    def _discard_session(self) -> None:
        if self._session_blocked or self._saved_session is None or self.db is None:
            self.interaction_text.set(self.t("session.none"))
            return
        if not messagebox.askyesno(
            self.t("session.discard"), self.t("session.discard_confirm"), parent=self.root, default=messagebox.NO,
        ):
            return
        self.controller.pause_for_close()
        self._autosave_session(self.controller.view(), force=True, phase=SessionPhase.DISCARDED)
        if self._saved_session.session_phase is not SessionPhase.DISCARDED:
            return
        self._restoring_checkpoint = True
        try:
            self._game_headers.clear()
            self.mode_var.set("human-vs-human")
            self.controller.new_game(GameSetup.two_players())
        finally:
            self._restoring_checkpoint = False
        self._session_game = self.game
        self._saved_session = None
        self.interaction_text.set(self.t("session.discarded"))

    def _confirm_conflict_departure(self) -> bool:
        choice = messagebox.askyesnocancel(
            self.t("session.conflict_title"), self.t("session.conflict_copy"), parent=self.root,
            default=messagebox.CANCEL,
        )
        if choice is None:
            return False
        return not choice or self._save_game() is not None

    def _resume_session(self) -> None:
        if not self._session_blocked:
            self.interaction_text.set(self.t("session.none"))
            return
        if self._session_conflict:
            if not self._confirm_conflict_departure():
                return
        elif (self.game.can_undo or self.game.can_redo or self.controller.clock_reading() is not None) and not messagebox.askyesno(
            self.t("session.resume"), self.t("library.replace"), parent=self.root,
        ):
            return
        self.interaction_text.set(self._restore_session(allow_engine_change=True) or self.t("session.none"))

    def _resume_provider(self, preset: BotPreset, reference: str | None) -> MoveProvider:
        if reference and reference.startswith("uci1:") and self._provider_factory == self._create_provider:
            _, engine_id, *_ = reference.split(":")
            try:
                config = self._launch_engine(engine_id)
                if config.registry_reference == reference:
                    return UCIBot(config, preset)
            except (EngineConfigError, KeyError):
                pass
        if (reference and self._provider_factory == self._create_provider and self._bundled_engine_id
                and matches_bundled_relocation(self.engine_registry, reference, self._bundled_engine_id)):
            return UCIBot(self._launch_engine(self._bundled_engine_id), preset)
        return self._provider_factory(preset, self.settings)

    def _confirm_engine_change(
        self, snapshot: GameSessionSnapshot, game: ChessGame, provider: MoveProvider,
    ) -> GameSessionSnapshot | None:
        if not isinstance(provider, UCIBot) or provider.config.registry_reference is None or provider.is_mock:
            return None
        if not messagebox.askyesno(
            self.t("session.engine_change_title"), self.t("session.engine_change", name=provider.display_name),
            parent=self.root, default=messagebox.NO,
        ):
            return None
        assert snapshot.engine_ref is not None
        reference = provider.config.registry_reference
        now = max(snapshot.updated_utc, datetime.now(timezone.utc).isoformat())
        change = EngineChange(
            snapshot.engine_ref, reference, now, len(game.moves), "user-confirmed-replacement",
            previous_engine=snapshot.engine_provenance,
        )
        return replace(snapshot, engine_ref=reference, updated_utc=now,
                       engine_provenance=provider.config.provenance, engine_changes=(*snapshot.engine_changes, change))

    def _restore_session(self, *, allow_engine_change: bool = False) -> str | None:
        if self.db is None:
            return None
        try:
            self._session_payload = self.db.session_payload()
            saved = self.db.decode_session(self._session_payload) if self._session_payload is not None else None
            if saved is None or saved[0].session_phase in (SessionPhase.FINISHED, SessionPhase.DISCARDED):
                self._session_blocked = False
                return None
            snapshot, game = saved
            engine_changed = False
            bot = snapshot.setup.bot_color
            provider = None
            if bot is not None:
                if self._offline_pending and self._provider_factory == self._create_provider:
                    self._session_waits_for_bundle = self._session_blocked = True
                    return self.t("offline.preparing")
                preset = next((item for item in self.presets if item.id == snapshot.bot_preset), None)
                if preset is None:
                    self._session_blocked = True
                    return self.t("session.engine")
                provider = self._resume_provider(preset, snapshot.engine_ref)
                if not self._matches_engine_reference(provider, snapshot.engine_ref):
                    replacement = self._confirm_engine_change(snapshot, game, provider) if allow_engine_change else None
                    if replacement is None:
                        provider.close()
                        self._session_blocked = True
                        return self.t("session.engine")
                    snapshot = replacement
                    engine_changed = True
                self.preset_var.set(self._preset_label(preset.id))
                self.orientation = "black" if bot is Color.WHITE else "white"
                self.board.set_orientation(self.orientation)
            self.mode_var.set(
                f"human-vs-bot-{bot.opposite.name.lower()}" if bot is not None else "human-vs-human"
            )
            self._game_headers = dict(snapshot.headers)
            self._session_game = game
            self._saved_session = snapshot
            self._session_blocked = self._session_conflict = False
            self._restoring_checkpoint = True
            try:
                self.controller.resume_game(game, snapshot.setup, provider=provider, clock=snapshot.clock)
            finally:
                self._restoring_checkpoint = False
            if engine_changed or allow_engine_change:
                self._autosave_session(self.controller.view(), force=True, phase=SessionPhase.RESTORED)
            return self.t("session.conflict" if self._session_conflict else "session.restored")
        except (StorageError, sqlite3.Error, OSError, ValueError) as error:
            self._session_blocked = True
            return self.t("session.error", error=error)

    @staticmethod
    def _engine_reference(provider: MoveProvider | None) -> str:
        if provider is None:
            raise ValueError("No session engine configured.")
        if isinstance(provider, UCIBot):
            return provider.config.session_reference()
        if provider.is_mock:
            return "mock"
        raise ValueError("The session engine has no persistent reference.")

    def _matches_engine_reference(self, provider: MoveProvider, reference: str | None) -> bool:
        if self._engine_reference(provider) == reference:
            return True
        return (isinstance(provider, UCIBot) and provider.config.registry_reference is not None
                and (reference == provider.config.legacy_reference()
                     or bool(reference and self._bundled_engine_id
                             and provider.config.registry_reference.split(":")[1] == self._bundled_engine_id
                             and matches_bundled_relocation(
                                 self.engine_registry, reference, self._bundled_engine_id))))

    def _session_snapshot(
        self, view: GameView, *, phase: SessionPhase | None = None,
    ) -> GameSessionSnapshot:
        current = self._saved_session if self._session_game is self.game else None
        lifecycle = SessionLifecycle.ACTIVE if view.outcome.status is GameStatus.ACTIVE else SessionLifecycle.FINISHED
        now = datetime.now(timezone.utc).isoformat()
        provider = self.controller.provider
        bot = view.setup.bot_color
        reference = None
        preset = None
        provenance = current.engine_provenance if current is not None else None
        if bot is not None:
            reference = current.engine_ref if current is not None else self._engine_reference(provider)
            preset = provider.preset.id if isinstance(provider, UCIBot) else self._selected_preset().id
            if isinstance(provider, UCIBot) and provider.config.registry_reference == reference:
                if provider.config.provenance is not None:
                    if provenance is None:
                        provenance = provider.config.provenance
                    if provider.last_plan is not None:
                        options = {name.casefold(): value for name, value in provider.config.approved_options}
                        options.update((name.casefold(), value) for name, value in provider.last_plan.apply)
                        provenance = replace(provenance, effective_options=tuple(sorted(options.items())))
        if lifecycle is SessionLifecycle.FINISHED:
            phase = SessionPhase.FINISHED
        elif view.flagged is not None and phase is not SessionPhase.DISCARDED:
            phase = SessionPhase.TIMEOUT_PENDING
        elif phase is None:
            if view.clock is not None and not view.clock_running:
                phase = SessionPhase.PAUSED
            else:
                phase = SessionPhase.ACTIVE if self.game.timeline().moves else SessionPhase.CREATED
        snapshot = GameSessionSnapshot(
            current.session_id if current else str(uuid4()),
            current.created_utc if current else now,
            max(now, current.updated_utc) if current else now,
            replace(view.setup, initial_fen=None), to_fen(self.game.initial_state), self.game.timeline(), lifecycle,
            reference, preset, tuple(sorted(self._game_headers.items())), clock=self.controller.clock_timeline(),
            engine_changes=current.engine_changes if current else (), engine_provenance=provenance, phase=phase,
        )
        return current if current is not None and snapshot == replace(current, updated_utc=snapshot.updated_utc) else snapshot

    def _autosave_session(
        self, view: GameView, *, force: bool = False, phase: SessionPhase | None = None,
    ) -> bool:
        if self.db is None or self._session_blocked or self._restoring_checkpoint:
            return True
        if not force and self.game is self._session_game and self._saved_session is None and not self.game.can_undo:
            return True  # The startup board alone is not a session.
        try:
            snapshot = self._session_snapshot(view, phase=phase)
            if snapshot is self._saved_session and not force:
                return True
            self._session_payload = self.db.compare_and_save_session(snapshot, self._session_payload)
            self._session_game = self.game
            self._saved_session = snapshot
            return True
        except SessionConflict:
            self._session_blocked = self._session_conflict = True
            self.interaction_text.set(self.t("session.conflict"))
        except (StorageError, sqlite3.Error, OSError, ValueError) as error:
            self.interaction_text.set(self.t("session.error", error=error))
        return False

    def _on_move_requested(self, candidates: tuple[Move, ...]) -> None:
        if len(candidates) == 1:
            self._play_move(candidates[0])
            return
        self._choose_promotion(candidates)

    def _play_move(self, move: Move) -> None:
        if self.active_panel == "puzzles":
            self._puzzle_move(move)
            return
        result = self.command_bus.dispatch(CommandId.PLAY_MOVE, self._game_command_context(), {"move": move})
        if result.error is not None:
            self.interaction_text.set(self.t("move.rejected", error=result.error.detail))
            self._refresh()

    def _choose_promotion(self, candidates: Sequence[Move]) -> None:
        promotions = tuple(move for move in candidates if move.promotion is not None)
        if not promotions:
            self.interaction_text.set(self.t("move.ambiguous"))
            return

        def promotion_context() -> tuple[object, ...]:
            if self.active_panel == "puzzles" and self.puzzle is not None:
                return self.active_panel, self.puzzle, self.puzzle.state
            return self.active_panel, self._game_command_context()

        pending_context = promotion_context()
        theme = self.theme
        promo_font = font_spec(
            "body",
            "bold",
            scale_choice=self.settings.font_scale_choice,
            weight_choice=self.settings.font_weight_choice,
        )
        dialog = modal_session.create_dialog(
            self.root,
            self.t("promotion.title"),
            background=theme.acetate,
            transient=bool(self.root.winfo_viewable()),
            resizable=(False, False),
        )
        remembered_focus = modal_session.remember_focus(self.root, dialog, self.board)
        dialog.configure(background=theme.acetate, padx=SPACING[16], pady=SPACING[14])

        tk.Label(
            dialog,
            text=self.t("promotion.prompt"),
            background=theme.acetate,
            foreground=theme.ink,
            font=promo_font,
            anchor="w",
            justify="left",
            pady=SPACING[6],
        ).grid(row=0, column=0, columnspan=len(promotions), sticky="ew", pady=(0, SPACING[10]))

        chosen: list[Move] = []
        buttons: list[RoundedButton] = []
        labels = [
            clip_button_text(self.t(f"piece.{move.promotion.name.lower()}") if move.promotion else "?")
            for move in promotions
        ]
        measure_font = font.Font(root=self.root, font=promo_font)
        btn_width = max(84, max(measure_font.measure(lbl) for lbl in labels) + SPACING[12] * 2 + 12)
        bg, fg = theme.button_colors("neutral")

        def finish(candidate: Move | None = None) -> None:
            if self.promotion_dialog is not dialog:
                return
            if candidate is not None:
                chosen.append(candidate)
            self.promotion_dialog = None
            try:
                dialog.destroy()
            except tk.TclError:
                pass

        for column, (move, label) in enumerate(zip(promotions, labels, strict=True)):
            dialog.grid_columnconfigure(column, weight=1, uniform="promotion_choice")
            # Use RoundedButton (Canvas) instead of native tk.Button so macOS Aqua never overrides
            # the Dark Mode background with bright push-button chrome against light ink.
            button = RoundedButton(
                dialog,
                text=label,
                command=lambda candidate=move: finish(candidate),
                background=bg,
                foreground=fg,
                activebackground=theme.ink,
                activeforeground=theme.acetate,
                disabledforeground=theme.disabled_ink,
                hover_bg=theme.hover,
                border_color=theme.input_border,
                focus_color=theme.focus_ink,
                carrier_bg=theme.acetate,
                padx=SPACING[12],
                pady=SPACING[8],
                width=btn_width,
                font=promo_font,
                radius=self._field_radius(),
                takefocus=True,
                cursor="hand2",
            )
            pad_right = 0 if column == len(promotions) - 1 else SPACING[8]
            button.grid(row=1, column=column, sticky="ew", padx=(0, pad_right))
            _bind_button_enter(button)
            buttons.append(button)

        for idx, btn in enumerate(buttons):
            prev_btn = buttons[(idx - 1) % len(buttons)]
            next_btn = buttons[(idx + 1) % len(buttons)]
            btn.bind("<Left>", lambda _e, target=prev_btn: (target.focus_set(), "break")[1])
            btn.bind("<Right>", lambda _e, target=next_btn: (target.focus_set(), "break")[1])

        dialog.promotion_buttons = dict(zip(labels, buttons, strict=True))  # type: ignore[attr-defined]
        dialog.bind("<Escape>", lambda _e: (finish(None), "break")[1])
        dialog.protocol("WM_DELETE_WINDOW", lambda: finish(None))
        self.promotion_dialog = dialog

        def _cleanup(event: tk.Event) -> None:
            if event.widget is dialog or str(event.widget) == str(dialog):
                self.promotion_dialog = None

        dialog.bind("<Destroy>", _cleanup, add="+")
        first_button = buttons[0] if buttons else None
        modal_session.ensure_min_width(dialog)
        modal_session.bring_to_front(dialog)
        if first_button is not None:
            first_button.focus_set()
        modal_session.wait_modal(self.root, dialog)
        modal_session.return_focus(self.root, dialog, remembered_focus)
        if self._closed:
            return
        if not chosen or promotion_context() != pending_context:
            self.board.redraw()
            return
        self._play_move(chosen[0])

    def _undo(self) -> None:
        result = self.command_bus.dispatch(CommandId.PLAY_UNDO, self._game_command_context())
        if result.status is CommandStatus.ERROR and result.error is not None:
            self.interaction_text.set(result.error.detail)

    def _redo(self) -> None:
        result = self.command_bus.dispatch(CommandId.PLAY_REDO, self._game_command_context())
        if result.status is CommandStatus.ERROR and result.error is not None:
            self.interaction_text.set(result.error.detail)

    def _resign(self) -> None:
        context = replace(self._game_command_context(), request_id=str(uuid4()))
        result = self.command_bus.dispatch(CommandId.PLAY_RESIGN, context)
        if result.status is CommandStatus.NEEDS_CONFIRMATION:
            if not messagebox.askyesno(self.t("button.resign"), self.t("confirm.resign"),
                                       parent=self.root, default=messagebox.NO):
                return
            result = self.command_bus.dispatch(CommandId.PLAY_RESIGN, replace(context, confirmed=True))
        if result.error is not None and result.error.detail:
            self.interaction_text.set(result.error.detail)

    def _choose_item(
        self,
        title: str,
        labels: Sequence[str],
        confirm: str,
        *,
        empty: str = "",
        initial_index: int = 0,
        actions: Sequence[tuple[str, Callable[[int | None], None], bool]] = (),
        searchable: bool = False,
    ) -> int | None:
        dialog = modal_session.create_dialog(
            self.root,
            title,
            background=self.theme.acetate,
            transient=bool(self.root.winfo_viewable()),
        )
        content = ttk.Frame(dialog, padding=12, style="Glide.TFrame")
        content.grid(sticky="nsew")
        columns = 3 if len(actions) >= 3 else len(actions) + 2
        selection = ttk.Combobox(content, values=labels, state="readonly" if labels else "disabled", width=46, style="Glide.TCombobox")
        selection.grid(row=0, column=0, columnspan=columns, sticky="ew", pady=(0, 10))
        if labels:
            selection.current(initial_index)
        else:
            selection.set(empty)
        chosen = None
        action = None
        visible = list(range(len(labels)))

        def close(_event: tk.Event | None = None) -> None:
            dialog.destroy()

        def accept(callback: Callable[[int | None], None] | None = None) -> None:
            nonlocal chosen, action
            index = combobox_selection(selection, len(visible))
            chosen = visible[index] if index is not None else None
            action = callback
            close()

        confirm_button = ttk.Button(content, text=confirm, command=accept, state="normal" if labels else "disabled", style="Glide.New.TButton")
        confirm_button.grid(row=1, column=0, padx=4)
        _bind_button_enter(confirm_button)
        initial_focus: tk.Widget | None = selection if labels else None
        selection_actions = [confirm_button]
        for index, (label, callback, requires_selection) in enumerate(actions, 1):
            state = "disabled" if requires_selection and not labels else "normal"
            button = ttk.Button(content, text=label, command=lambda callback=callback: accept(callback), state=state, style="Glide.TButton")
            button.grid(row=1 + index // columns, column=index % columns, padx=4, pady=2)
            _bind_button_enter(button)
            if requires_selection:
                selection_actions.append(button)
            if initial_focus is None and state == "normal":
                initial_focus = button
        cancel_button = ttk.Button(content, text=self.t("button.cancel"), command=close, style="Glide.TButton")
        index = len(actions) + 1
        cancel_button.grid(row=1 + index // columns, column=index % columns, padx=4, pady=2)
        _bind_button_enter(cancel_button)
        dialog.bind("<Escape>", close)
        dialog.protocol("WM_DELETE_WINDOW", close)
        if labels:
            selection.bind("<Return>", lambda _event: accept())
            selection.bind("<KP_Enter>", lambda _event: accept())
        query = None
        trace = None
        if searchable and labels:
            ttk.Label(content, text=self.t("library.search"), style="Glide.TLabel").grid(row=0, column=0, columnspan=columns,
                                                                   sticky="w")
            query = tk.StringVar(dialog)
            search = ttk.Entry(content, textvariable=query, style="Glide.TEntry")
            search.grid(row=1, column=0, columnspan=columns, sticky="ew", pady=(4, 8))
            selection.grid_configure(row=2)
            for child in content.winfo_children():
                if isinstance(child, ttk.Button):
                    child.grid_configure(row=int(child.grid_info()["row"]) + 2)
            normalized = tuple(label.casefold() for label in labels)

            def filter_games(*_trace: str) -> None:
                terms = query.get().casefold().split()
                current = combobox_selection(selection, len(visible))
                previous = visible[current] if current is not None else None
                visible[:] = [index for index, label in enumerate(normalized)
                              if all(term in label for term in terms)]
                selection.configure(values=[labels[index] for index in visible],
                                    state="readonly" if visible else "disabled")
                if visible:
                    selection.current(visible.index(previous) if previous in visible else 0)
                else:
                    selection.set(self.t("library.no_matches"))
                for button in selection_actions:
                    button.configure(state="normal" if visible else "disabled")

            def focus_matches(_event: tk.Event) -> str:
                if visible:
                    selection.focus_set()
                return "break"

            trace = query.trace_add("write", filter_games)
            search.bind("<Down>", focus_matches)
            search.bind("<Return>", focus_matches)
            search.bind("<KP_Enter>", focus_matches)
            initial_focus = search
        modal_session.ensure_min_width(dialog)
        (initial_focus or cancel_button).focus_set()
        try:
            modal_session.wait_modal(self.root, dialog)
        finally:
            if query is not None:
                query.trace_remove("write", trace)
        if action is not None:
            action(chosen)
            return None
        return chosen

    def _offer_draw(self) -> None:
        try:
            offering = self.controller.offer_draw()
            accepting = offering.opposite
            accepted = messagebox.askyesno(
                self.t("draw.offer"), self.t("draw.respond", offerer=self._side(offering), player=self._side(accepting)),
                parent=self.root, default=messagebox.NO,
            )
            if self._closed:
                return
            self.controller.respond_to_draw(accepting, accept=accepted)
            self.interaction_text.set("" if accepted else self.t("draw.declined"))
        except ChessError:
            self.interaction_text.set(self.t("draw.unavailable"))

    def _claim_draw(self) -> None:
        view = self.controller.view()
        if not view.human_to_move:
            return
        options = self.game.draw_claim_options()
        if not options:
            return
        labels = []
        for reason, move in options:
            label = self.t(f"claim.{reason.name.lower()}")
            if move is not None:
                label = self.t("claim.by_move", rule=label, move=to_san(view.state, move))
            labels.append(label)
        chosen = self._choose_item(self.t("button.claim_draw"), labels, self.t("button.claim_draw"))
        if chosen is None or self.controller.view().state is not view.state:
            return
        try:
            self.controller.claim_draw(*options[chosen])
        except ChessError as error:
            self.interaction_text.set(str(error))

    def _retry_bot(self) -> None:
        self.controller.retry_bot()

    def _flip_board(self) -> None:
        self.orientation = "black" if self.orientation == "white" else "white"
        self.board.set_orientation(self.orientation)
        self._sync_material_bars()
        self.interaction_text.set(self.t("board.black_bottom" if self.orientation == "black" else "board.white_bottom"))

    def _sync_material_bars(self, material: CapturedMaterial | None = None) -> None:
        if not hasattr(self, "top_material_bar") or not hasattr(self, "bottom_material_bar"):
            return
        if material is None:
            if self.active_panel == "puzzles" and self.puzzle is not None:
                material = self.puzzle.game.captured_material()
            elif self.active_panel == "puzzles" and self.puzzle is None:
                # Empty puzzle selection: reset bars to show no material
                theme = self.theme
                for bar in (self.top_material_bar, self.bottom_material_bar):
                    bar.set_material(bar.player_color, None, theme=theme)
                return
            else:
                material = self.game.captured_material()

        if self.orientation == "white":
            top_color = Color.BLACK
            bottom_color = Color.WHITE
        else:
            top_color = Color.WHITE
            bottom_color = Color.BLACK

        theme = self.theme
        self.top_material_bar.set_font_preferences(self.settings.font_scale_choice, self.settings.font_weight_choice)
        self.bottom_material_bar.set_font_preferences(self.settings.font_scale_choice, self.settings.font_weight_choice)
        self.top_material_bar.set_material(top_color, material.for_color(top_color), theme=theme)
        self.bottom_material_bar.set_material(bottom_color, material.for_color(bottom_color), theme=theme)

    def _sync_board_controls(self) -> None:
        if not hasattr(self, "board") or not hasattr(self, "board_title"):
            return
        t = self.t
        design = self.board.board_design
        perspective = self.board.perspective
        self.marble_view.set(self.board.marble)
        title_key = board_title_key(design, perspective, getattr(self.board, "piece_set", self.settings.piece_set))
        self.board_title.configure(text=t(title_key))
        self.marble_button.configure(text=t("board.marble"))
        if hasattr(self, "board_design_button"):
            design_text = t(f"board.design.{design}")
            self.board_design_button.configure(
                text=clip_button_text(f"{t('board.design.label')}: {design_text}"),
            )
        if hasattr(self, "perspective_button"):
            persp_short = "3D" if perspective == "3d" else "2D"
            self.perspective_button.configure(
                text=clip_button_text(f"{t('board.perspective.label')}: {persp_short}"),
                state=tk.NORMAL if self.board.supports_3d() else tk.DISABLED,
            )
        cur_piece_set = getattr(self.board, "piece_set", self.settings.piece_set)
        if hasattr(self, "piece_view_button"):
            if perspective == "3d" and design == "marble":
                piece_label = t("board.marble_pieces")
                piece_state = tk.DISABLED
            else:
                piece_label = t(f"board.piece_set.{cur_piece_set}")
                piece_state = tk.NORMAL
            self.piece_view_button.configure(
                text=clip_button_text(f"{t('board.piece_set.label')}: {piece_label}"),
                state=piece_state,
            )
            self._board_selector_cells = ()
            self._reflow_board_selectors()

    def _reflow_board_selectors(self) -> None:
        """Wrap the three board selectors instead of clipping them (B15, P1.4-C)."""
        row = getattr(self, "_board_selector_row", None)
        # Tk 9 on Windows still delivers <Configure> while the root is torn down;
        # grid on a half-destroyed hierarchy raises "can't determine container window".
        if self._closed or row is None or not row.winfo_exists():
            return
        buttons = (self.marble_button, self.board_design_button, self.perspective_button, self.piece_view_button)
        if not all(widget.winfo_exists() for widget in (*buttons, *self._board_selector_lines)):
            return
        available = row.master.winfo_width()
        if available <= 1:
            return
        widths = [button.winfo_reqwidth() for button in buttons]
        widths[0] += SPACING[8] - SPACING[6]
        cells = flow_cells(widths, available, SPACING[6])
        if not cells:
            return
        if cells == self._board_selector_cells:
            return
        self._board_selector_cells = cells
        # One frame per visual row keeps a true flow: wrapped items start at the
        # left edge with their own widths instead of sharing grid columns.
        lines = self._board_selector_lines
        for index, line in enumerate(lines):
            if index <= cells[-1][0]:
                line.grid(row=index, column=0, sticky="w", pady=(0 if index == 0 else SPACING[4], 0))
            else:
                line.grid_remove()
        for index, (button, (line_index, column)) in enumerate(zip(buttons, cells, strict=True)):
            gap = 0 if column == 0 else (SPACING[8] if index == 1 else SPACING[6])
            button.grid_forget()
            button.pack(in_=lines[line_index], side="left", padx=(gap, 0))

    def set_board_design(self, design: str, *, persist: bool = True) -> None:
        """Switch board design/material without resetting or altering game state."""
        try:
            self.board.set_board_design(design)  # type: ignore[arg-type]
        except (OSError, tk.TclError):
            self.board.set_board_design("standard")
            self.interaction_text.set(self.t("board.marble_unavailable"))
        self._sync_board_controls()
        if persist and self.board.board_design in ("standard", "marble"):
            self._store_settings(
                board_design_choice=self.board.board_design,
                board_perspective=self.board.perspective,
            )
        if hasattr(self, "menubar"):
            self._build_menubar()

    def set_board_perspective(self, perspective: str, *, persist: bool = True) -> None:
        """Switch between 2D bird's-eye and 3D spatial view without altering game state."""
        try:
            self.board.set_perspective(perspective)  # type: ignore[arg-type]
        except (OSError, tk.TclError):
            self.board.set_perspective("2d")
            self.interaction_text.set(self.t("board.marble_unavailable"))
        self._sync_board_controls()
        if persist and self.board.board_design in ("standard", "marble"):
            self._store_settings(
                board_design_choice=self.board.board_design,
                board_perspective=self.board.perspective,
            )
        if hasattr(self, "menubar"):
            self._build_menubar()

    def set_piece_set(self, piece_set: str, *, persist: bool = True) -> None:
        """Switch chess piece set without altering game or board state."""
        info = get_piece_set(piece_set)
        if hasattr(self, "board"):
            self.board.set_piece_set(info.set_id)
        if hasattr(self, "top_material_bar"):
            self.top_material_bar.set_piece_set(info.set_id)
        if hasattr(self, "bottom_material_bar"):
            self.bottom_material_bar.set_piece_set(info.set_id)
        self._sync_board_controls()
        if persist:
            self._store_settings(
                piece_set=info.set_id,
                piece_view="top" if info.perspective == "top" else "front",
            )
        if hasattr(self, "menubar"):
            self._build_menubar()

    def set_piece_view(self, view: str, *, persist: bool = True) -> None:
        """Switch piece depiction between front and top views without altering game state."""
        target = "top" if view == "top" else "original"
        self.set_piece_set(target, persist=persist)

    def _cycle_board_design(self) -> None:
        order: tuple[str, ...] = ("standard", "marble", "custom") if self._custom_board_artwork is not None else ("standard", "marble")
        current = self.board.board_design
        nxt = order[(order.index(current) + 1) % len(order)] if current in order else "standard"
        self.set_board_design(nxt)

    def _cycle_board_perspective(self) -> None:
        if not self.board.supports_3d():
            return
        nxt = "2d" if self.board.perspective == "3d" else "3d"
        self.set_board_perspective(nxt)

    def _cycle_piece_set(self) -> None:
        order = ("original", "top", "classic")
        current = getattr(self.board, "piece_set", self.settings.piece_set)
        try:
            idx = order.index(current)
            nxt = order[(idx + 1) % len(order)]
        except ValueError:
            nxt = "original"
        self.set_piece_set(nxt)

    def _cycle_piece_view(self) -> None:
        self._cycle_piece_set()

    def _toggle_marble_view(self) -> None:
        enabled = self.marble_view.get()
        try:
            self.board.set_marble(enabled)
        except (OSError, tk.TclError):
            self.marble_view.set(False)
            self.board.set_marble(False)
            self.interaction_text.set(self.t("board.marble_unavailable"))
        self._sync_board_controls()
        if self.board.board_design in ("standard", "marble"):
            self._store_settings(
                board_design_choice=self.board.board_design,
                board_perspective=self.board.perspective,
            )
        if hasattr(self, "menubar"):
            self._build_menubar()

    def _pgn_headers(self) -> dict[str, str]:
        view = self.controller.view()
        headers = {"Event": "Chess & Chains local game", **self._game_headers}
        if view.setup.mode is PlayMode.HUMAN_VS_BOT and view.bot_name:
            if view.setup.bot_color is Color.WHITE:
                headers.update(White=view.bot_name, Black="Human")
            else:
                headers.update(White="Human", Black=view.bot_name)
        control = view.setup.time_control
        if control is not None and control.initial_ms % 1000 == control.increment_ms % 1000 == 0:
            headers["TimeControl"] = str(control.initial_ms // 1000)
            if control.increment_ms:
                headers["TimeControl"] += f"+{control.increment_ms // 1000}"
        if view.flagged is not None and view.outcome.status is GameStatus.RECORDED_RESULT:
            headers["Termination"] = "time forfeit"
        return headers

    def _save_game(self) -> int | None:
        if self.db is None:
            self.interaction_text.set(self.t("save.unavailable"))
            return None
        view = self.controller.view()
        mode = view.setup.mode.value
        if view.setup.bot_color is not None:
            mode += f"-{view.setup.bot_color.opposite.name.lower()}"
        try:
            snapshot = self._session_snapshot(view)
            game_id = self.db.save_game(
                self.game,
                mode=mode,
                bot_color=view.setup.bot_color.value if view.setup.bot_color else None,
                bot_name=view.bot_name if view.setup.mode is PlayMode.HUMAN_VS_BOT else None,
                bot_preset=snapshot.bot_preset,
                engine_ref=snapshot.engine_ref,
                session_snapshot=snapshot,
                headers=self._pgn_headers(),
            )
        except (StorageError, sqlite3.Error, ValueError, OSError) as error:
            self.interaction_text.set(self.t("library.error", error=error))
            return None
        self.interaction_text.set(self.t("save.done", id=game_id))
        return game_id

    def _filter_library(self) -> None:
        if self.db is None:
            return
        tags = self.db.archive_tags()
        selected = self._choose_item(
            self.t("library.filters"),
            [self.t("library.all_games"), self.t("library.favorites"), *tags],
            self.t("library.filters"), searchable=True,
        )
        if selected is not None:
            self._library_favorites = selected == 1
            self._library_tag = tags[selected - 2] if selected >= 2 else None

    def _edit_archive_labels(self, game_id: int) -> None:
        if self.db is None:
            return
        labels = self.db.archive_labels(game_id)
        selected = self._choose_item(
            self.t("library.labels"), [
                self.t("library.unfavorite" if labels.favorite else "library.favorite"),
                self.t("library.add_tag"),
                *([self.t("library.remove_tag")] if labels.tags else []),
            ], self.t("button.save"),
        )
        if selected is None:
            return
        favorite, tags = labels.favorite, labels.tags
        if selected == 0:
            favorite = not favorite
        elif selected == 1:
            tag = ask_archive_tag(self.root, self.t, self.theme)
            if tag is None:
                return
            if tag not in tags:
                tags = (*tags, tag)
        else:
            remove = self._choose_item(self.t("library.remove_tag"), tags, self.t("library.remove_tag"))
            if remove is None:
                return
            tags = tuple(tag for index, tag in enumerate(tags) if index != remove)
        self.db.set_archive_labels(game_id, favorite=favorite, tags=tags, expected=labels)
        self.interaction_text.set(self.t("library.labels_saved"))

    def _open_library(self) -> None:
        if self.db is None:
            return
        try:
            rows = self.db.game_summaries(favorite=True if self._library_favorites else None, tag=self._library_tag)
            title = self.t("button.library")
            if self._library_favorites or self._library_tag:
                title += f" · {self._library_tag or self.t('library.favorites')}"
            labels = []
            for game in rows:
                label = self.t("library.entry", id=game.id, date=game.created_utc[:10], result=game.result)
                if game.white and game.black:
                    label += "  ·  " + self.t("library.players", white=game.white, black=game.black)
                if game.event and game.event not in ("*", "?"):
                    label += "  ·  " + game.event
                labels.append(f"★ {label}" if game.favorite else label)
            chosen = self._choose_item(
                title, labels, self.t("library.open"), empty=self.t("library.empty"), searchable=True,
                actions=(
                    (self.t("library.import"), lambda _index: self._import_pgn_file(), False),
                    (self.t("library.export"), lambda index: self._export_pgn_file(rows[index].id)
                     if index is not None else None, True),
                    (self.t("library.continue"), lambda index: self._continue_saved_game(self.db.load_game(rows[index].id))
                     if index is not None else None, True),
                    (self.t("analysis.game"), lambda index: self._analyse_game(
                        self.db.load_game(rows[index].id).to_game(), AnalysisMode.GAME, source_game_id=rows[index].id,
                    ) if index is not None else None, True),
                    (self.t("library.new_from_position"), lambda index: self._play_from_position(
                        to_fen(self.db.load_game(rows[index].id).to_game().state),
                    ) if index is not None else None, True),
                    (self.t("editor.title"), lambda index: self._open_position_editor(
                        self.db.load_game(rows[index].id).to_game(), source=f"archive:{rows[index].id}",
                    ) if index is not None else None, True),
                    (self.t("study.title"), lambda index: self._copy_archive_to_study(rows[index].id)
                     if index is not None else None, True),
                    (self.t("replay.title"), lambda index: self._open_saved_replay(self.db.load_game(rows[index].id))
                     if index is not None else None, True),
                    (self.t("library.labels"), lambda index: self._edit_archive_labels(rows[index].id)
                     if index is not None else None, True),
                    (self.t("library.filters"), lambda _index: self._filter_library(), False),
                ),
            )
            if chosen is None:
                return
            saved = self.db.load_game(rows[chosen].id)
            game = saved.to_game()
            if self._has_game_to_replace() and not messagebox.askyesno(
                self.t("library.open"), self.t("library.replace"), parent=self.root,
            ):
                return
            self._game_headers = dict(saved.pgn_tags)
            self.mode_var.set("human-vs-human")
            self.controller.load_game(game)
            self.interaction_text.set(self.t("library.loaded", id=saved.id))
        except (StorageError, sqlite3.Error, ValueError, OSError) as error:
            self.interaction_text.set(self.t("library.error", error=error))

    def _continue_saved_game(self, saved: SavedGame) -> bool:
        snapshot = saved.session_snapshot
        game = snapshot.restore_game() if snapshot else saved.to_game()
        if game.outcome().status is not GameStatus.ACTIVE:
            self.interaction_text.set(self.t("library.finished"))
            return False
        context = self._game_command_context()
        if self._has_game_to_replace() and not messagebox.askyesno(
            self.t("library.continue"), self.t("library.replace"), parent=self.root,
        ):
            return False
        if (context.generation, context.expected_revision) != (
            self.controller.generation, len(self.game.moves),
        ):
            self.interaction_text.set(self.t("error.game_changed"))
            return False
        mode = saved.mode
        setup = snapshot.setup if snapshot else self._setup_for_mode(mode)
        bot = setup.bot_color
        provider = None
        if bot is not None:
            preset = next((item for item in self.presets if item.id == saved.bot_preset), None)
            if saved.bot_color != bot.value or not saved.engine_ref or preset is None:
                self.interaction_text.set(self.t("library.engine"))
                return False
            provider = self._resume_provider(preset, saved.engine_ref)
            if not self._matches_engine_reference(provider, saved.engine_ref):
                replacement = self._confirm_engine_change(snapshot, game, provider) if snapshot is not None else None
                if replacement is None:
                    provider.close()
                    self.interaction_text.set(self.t("library.engine"))
                    return False
                snapshot = replacement
            self.preset_var.set(self._preset_label(preset.id))
            self.orientation = "black" if bot is Color.WHITE else "white"
            self.board.set_orientation(self.orientation)
        else:
            mode = "human-vs-human"
        self.mode_var.set(mode)
        self._game_headers = dict(snapshot.headers if snapshot else saved.pgn_tags)
        self._session_blocked = False
        self._session_game = game
        self._saved_session = snapshot
        self.controller.resume_game(game, setup, provider=provider, clock=snapshot.clock if snapshot else None)
        if snapshot is not None and self._saved_session is snapshot:
            self._autosave_session(self.controller.view(), force=True)
        self.interaction_text.set(self.t("library.continued", id=saved.id))
        return True

    def _import_pgn_file(self) -> None:
        if self.db is None:
            return
        title = self.t("library.import")
        names = [(self.t("library.pgn_files"), "*.pgn")]
        source = filedialog.askopenfilename(parent=self.root, title=title, filetypes=names)
        if not source:
            return
        try:
            game_id = self.db.import_pgn_file(Path(source))
        except (OSError, ValueError, StorageError, sqlite3.Error) as error:
            messagebox.showerror(title, self.t("library.error", error=error), parent=self.root)
            return
        self.interaction_text.set(self.t("library.imported", id=game_id))

    def _export_pgn_file(self, game_id: int) -> None:
        if self.db is None:
            return
        title = self.t("library.export")
        names = [(self.t("library.pgn_files"), "*.pgn")]
        target = filedialog.asksaveasfilename(
            parent=self.root, title=title, filetypes=names, defaultextension=".pgn",
            initialfile=f"chess-and-chains-{game_id}.pgn",
        )
        if not target:
            return
        try:
            self.db.export_pgn_file(game_id, Path(target))
        except (OSError, ValueError, StorageError, sqlite3.Error) as error:
            messagebox.showerror(title, self.t("library.error", error=error), parent=self.root)
            return
        self.interaction_text.set(self.t("library.exported", id=game_id))

    def _current_pgn(self) -> str:
        clock = self.controller.clock_timeline()
        annotations = clock.move_annotations(len(self.game.moves)) if clock else ()
        return export_pgn(self.game, self._pgn_headers(), clock_annotations=annotations)

    def _copy_pgn(self) -> None:
        desktop_adapter.copy_to_clipboard(self.root, self._current_pgn())
        self.interaction_text.set(self.t("pgn.copied"))

    def _open_position(self) -> None:
        def confirm_replacement(parent: tk.Misc) -> bool:
            if not self._has_game_to_replace():
                return True
            return messagebox.askyesno(
                self.t("position.play"), self.t("position.replace"), parent=parent, default=messagebox.NO,
            )

        dialog = PositionDialog(self.root, self.t, self.controller.view().state, confirm_replacement, theme=self.theme)
        modal_session.wait_modal(self.root, dialog)
        if dialog.result is None or self._closed:
            return
        self._game_headers.clear()
        self.mode_var.set("human-vs-human")
        self.controller.load_game(ChessGame(dialog.result))
        self.interaction_text.set(self.t("position.playing"))

    def _build_command_bus(self) -> ApplicationBus:
        bus = ApplicationBus()

        def need_db(_ctx: CommandContext, _payload) -> CommandAvailability:
            if self.db is None:
                return CommandAvailability(False, "no-profile", "save.unavailable")
            return CommandAvailability(True)

        def blocked(cid: CommandId, reason: str, message_key: str) -> CommandResult:
            return CommandResult(
                CommandStatus.BLOCKED,
                cid,
                error=AppErrorInfo(ErrorCategory.INVALID_STATE, reason, message_key),
                route=self.navigation.current.encode(),
            )

        def check_game_context(ctx: CommandContext) -> None:
            current = self._game_command_context()
            if any(expected is not None and expected != actual for expected, actual in (
                (ctx.generation, current.generation), (ctx.session_id, current.session_id),
                (ctx.expected_revision, current.expected_revision),
            )):
                raise SessionConflict("The active game changed. Review the action and retry.")

        def ok(cid: CommandId, data=None) -> CommandResult:
            return CommandResult(CommandStatus.OK, cid, data=data, route=self.navigation.current.encode())

        def cmd_play_new(ctx: CommandContext, payload) -> CommandResult:
            check_game_context(ctx)
            time_control = payload.get("time_control")
            if time_control is not None and not isinstance(time_control, TimeControl):
                raise CommandInputError("Invalid game time control.")
            if (self._has_game_to_replace() or self._session_conflict) and not ctx.confirmed:
                current = self._game_command_context()
                return CommandResult(
                    CommandStatus.NEEDS_CONFIRMATION,
                    CommandId.PLAY_NEW,
                    confirmation=ConfirmationPrompt(
                        "unsaved-game", "new_game.confirm_title",
                        target_revision=current.expected_revision, target_session_id=current.session_id,
                        target_generation=current.generation,
                    ),
                )
            self.start_game(self.mode_var.get(), time_control=time_control)
            if self.active_panel == "puzzles":
                self.tab_rail.set_active("play")
            return ok(CommandId.PLAY_NEW)

        def cmd_play_resume(ctx: CommandContext, payload) -> CommandResult:
            if ctx.entity_id is not None:
                saved = self.db.load_game(int(ctx.entity_id))
                if self._continue_saved_game(saved):
                    return ok(CommandId.PLAY_RESUME, data=saved.id)
                return blocked(CommandId.PLAY_RESUME, "resume-unavailable", "library.continue")
            msg = self._restore_session(allow_engine_change=bool(payload.get("allow_engine_change", False)))
            if msg is None:
                return blocked(CommandId.PLAY_RESUME, "no-session", "session.none")
            if self._session_blocked:
                return CommandResult(CommandStatus.BLOCKED, CommandId.PLAY_RESUME, error=AppErrorInfo(
                    ErrorCategory.INVALID_STATE, "session-unavailable", "session.none", msg,
                ))
            return ok(CommandId.PLAY_RESUME, data=msg)

        def cmd_play_move(ctx: CommandContext, payload) -> CommandResult:
            check_game_context(ctx)
            if self.active_panel == "puzzles":
                return blocked(CommandId.PLAY_MOVE, "puzzle-active", "move.rejected")
            raw_move = payload.get("move")
            if not isinstance(raw_move, (str, Move)):
                raise CommandInputError("Invalid chess move payload.")
            move = Move.from_uci(raw_move) if isinstance(raw_move, str) else raw_move
            try:
                self.controller.play_human(move)
            except ChessError as error:
                return CommandResult(CommandStatus.BLOCKED, CommandId.PLAY_MOVE, error=map_exception(error))
            return ok(CommandId.PLAY_MOVE, data=move.to_uci())

        def cmd_play_undo(ctx: CommandContext, _payload) -> CommandResult:
            check_game_context(ctx)
            if not self.game.can_undo or self.active_panel == "puzzles":
                return blocked(CommandId.PLAY_UNDO, "cannot-undo", "button.undo")
            self.controller.undo()
            return ok(CommandId.PLAY_UNDO)

        def cmd_play_redo(ctx: CommandContext, _payload) -> CommandResult:
            check_game_context(ctx)
            if not self.game.can_redo or self.active_panel == "puzzles":
                return blocked(CommandId.PLAY_REDO, "cannot-redo", "button.redo")
            self.controller.redo()
            return ok(CommandId.PLAY_REDO)

        def cmd_play_resign(ctx: CommandContext, _payload) -> CommandResult:
            check_game_context(ctx)
            if self.game.outcome().status is not GameStatus.ACTIVE or self.active_panel == "puzzles":
                return blocked(CommandId.PLAY_RESIGN, "not-active", "button.resign")
            if not ctx.confirmed:
                return CommandResult(
                    CommandStatus.NEEDS_CONFIRMATION,
                    CommandId.PLAY_RESIGN,
                    confirmation=ConfirmationPrompt(
                        "resign", "confirm.resign",
                        target_revision=len(self.game.moves), target_session_id=self._game_command_context().session_id,
                        target_generation=self.controller.generation,
                    ),
                )
            self.controller.resign()
            return ok(CommandId.PLAY_RESIGN)

        def cmd_play_claim_draw(_ctx: CommandContext, _payload) -> CommandResult:
            if not self.game.outcome().claimable_draws or self.active_panel == "puzzles":
                return blocked(CommandId.PLAY_CLAIM_DRAW, "no-draw-claim", "button.claim_draw")
            self._claim_draw()
            return ok(CommandId.PLAY_CLAIM_DRAW) if self.game.outcome().status is not GameStatus.ACTIVE else blocked(CommandId.PLAY_CLAIM_DRAW, "cancelled", "button.claim_draw")

        def cmd_play_save(ctx: CommandContext, _payload) -> CommandResult:
            check_game_context(ctx)
            game_id = self._save_game()
            return ok(CommandId.PLAY_SAVE, data=game_id) if game_id is not None else blocked(CommandId.PLAY_SAVE, "save-failed", "save.unavailable")

        def cmd_position_open(ctx: CommandContext, payload) -> CommandResult:
            saved_pos = payload.get("saved_position")
            if ctx.entity_id is not None:
                saved_pos = self.db.load_position(ctx.entity_id) if self.db is not None else None
                if saved_pos is None:
                    return blocked(CommandId.POSITION_OPEN_EDITOR, "missing-position", "editor.no_saved")
            if saved_pos is not None:
                require_library_revision(ctx.expected_revision, saved_pos.revision)
            opened = self._open_position_editor(
                payload.get("game"),
                source=payload.get("source"),
                saved_position=saved_pos,
            )
            return ok(CommandId.POSITION_OPEN_EDITOR) if opened else blocked(CommandId.POSITION_OPEN_EDITOR, "cancelled", "editor.title")

        def cmd_position_launch(_ctx: CommandContext, payload) -> CommandResult:
            req = payload.get("request")
            if not isinstance(req, PositionLaunchRequest):
                raise CommandInputError("Invalid position launch request.")
            if req.source_revision is not None:
                saved = self.db.load_position(req.source_id) if self.db is not None and req.source_id else None
                if saved is None:
                    return blocked(CommandId.POSITION_LAUNCH, "missing-position", "editor.no_saved")
                require_library_revision(req.source_revision, saved.revision)
            if not self._launch_position(req):
                return blocked(CommandId.POSITION_LAUNCH, "position-not-launched", "editor.title")
            return ok(CommandId.POSITION_LAUNCH)

        def cmd_analysis_start(ctx: CommandContext, payload) -> CommandResult:
            check_game_context(ctx)
            try:
                config = self._configured_engine(self.settings)
            except EngineConfigError:
                return blocked(CommandId.ANALYSIS_START, "engine-required", "analysis.engine_required")
            if config.is_mock:
                return blocked(CommandId.ANALYSIS_START, "engine-required", "analysis.engine_required")
            game = payload.get("game", self.game)
            mode = payload.get("mode", AnalysisMode.POSITION)
            if not isinstance(game, ChessGame) or not isinstance(mode, AnalysisMode):
                raise CommandInputError("Invalid analysis target or mode.")
            if not self._analyse_game(game, mode, source_game_id=payload.get("source_game_id")):
                return blocked(CommandId.ANALYSIS_START, "analysis-unavailable", "analysis.failed")
            return ok(CommandId.ANALYSIS_START)

        def cmd_analysis_cancel(_ctx: CommandContext, _payload) -> CommandResult:
            if self._analysis_dialog_job is not None:
                self._analysis_dialog_job.cancel()
            elif self._exercise_job is not None:
                self._cancel_exercise_validation()
            else:
                return blocked(CommandId.ANALYSIS_CANCEL, "no-active-job", "analysis.cancel")
            return ok(CommandId.ANALYSIS_CANCEL)

        def cmd_study_open(ctx: CommandContext, payload) -> CommandResult:
            study_id = ctx.entity_id or payload.get("study_id")
            game_id = payload.get("game_id")
            if study_id is not None:
                study = self.db.studies.get(study_id)
                require_library_revision(ctx.expected_revision, study.revision)
            if game_id is not None and (
                study_id is None or all(game.game_id != game_id for game in self.db.studies.games(study_id))
            ):
                return blocked(CommandId.STUDY_OPEN, "missing-study-game", "study.search_stale")
            opened = self._open_studies(payload.get("game"), origin=payload.get("origin", "position"),
                                        study_id=study_id, game_id=game_id)
            return ok(CommandId.STUDY_OPEN) if opened else blocked(CommandId.STUDY_OPEN, "no-profile", "editor.profile")

        def cmd_study_import(ctx: CommandContext, payload) -> CommandResult:
            from ..chess.study_pgn import parse_study_pgn
            pgn_text = payload.get("pgn_text")
            if not pgn_text:
                return blocked(CommandId.STUDY_IMPORT, "missing-pgn", "study.import_file")
            parsed = parse_study_pgn(pgn_text)
            if not parsed.complete or not parsed.games:
                return blocked(CommandId.STUDY_IMPORT, "invalid-study-import", "study.import_file")
            if ctx.entity_id:
                study = self.db.studies.get(ctx.entity_id)
                require_library_revision(ctx.expected_revision, study.revision)
                study, added = self.db.studies.import_games(study, parsed.games)
            else:
                study, added = self.db.studies.create_from_import(payload.get("title", "Study"), parsed.games)
            return ok(CommandId.STUDY_IMPORT, data={"study_id": study.study_id, "added": added})

        def cmd_study_annotate(ctx: CommandContext, payload) -> CommandResult:
            from ..chess.annotations import update_board_marks
            from ..chess.studies import AnnotationAnchor, StudyAnnotation
            study_id = payload.get("study_id")
            game_id = ctx.entity_id or payload.get("game_id")
            node_id = payload.get("node_id")
            if not (study_id and game_id and node_id):
                return blocked(CommandId.STUDY_ANNOTATE, "missing-target", "study.marks")
            study = self.db.studies.get(study_id)
            game = self.db.studies.load_game(game_id)
            node = next(n for n in game.nodes if n.node_id == node_id)
            anchor = AnnotationAnchor.ROOT if node.parent_id is None else AnnotationAnchor.AFTER
            index = next((i for i, n in enumerate(node.annotations) if n.anchor is anchor and n.text is not None), None)
            existing = node.annotations[index].text if index is not None and node.annotations[index].text else ""
            updated = update_board_marks(existing, tuple(payload.get("arrows", ())), tuple(payload.get("squares", ())))
            notes = list(node.annotations)
            if index is not None:
                notes.pop(index)
            if updated:
                notes.insert(index if index is not None else len(notes), StudyAnnotation(anchor, updated))
            require_library_revision(ctx.expected_revision, study.revision)
            self.db.studies.save_game(study, game.annotate(node_id, tuple(notes)), node_id)
            return ok(CommandId.STUDY_ANNOTATE, data=updated)

        def cmd_opening_explore(ctx: CommandContext, payload) -> CommandResult:
            if "path" in payload:
                from ..chess.openings import explore_opening_position
                obs = self.db.repertoires.explorer_observations(studies_repo=self.db.studies)
                rep = self.db.repertoires.load(ctx.entity_id) if ctx.entity_id else None
                view = explore_opening_position(obs, payload["path"], repertoire=rep)
                return ok(CommandId.OPENING_EXPLORE, data=view)
            opened = self._open_opening_lab(
                focus_repertoire=bool(payload.get("focus_repertoire", False)),
                repertoire_id=ctx.entity_id,
            )
            return ok(CommandId.OPENING_EXPLORE) if opened else blocked(CommandId.OPENING_EXPLORE, "no-profile", "editor.profile")

        def cmd_repertoire_add_move(ctx: CommandContext, payload) -> CommandResult:
            rep_id = ctx.entity_id or payload.get("repertoire_id")
            path = payload.get("path")
            move = payload.get("move")
            if not (rep_id and path and move):
                return blocked(CommandId.REPERTOIRE_ADD_MOVE, "missing-args", "opening.rep_add_main")
            rep = self.db.repertoires.load(rep_id)
            require_library_revision(ctx.expected_revision, rep.metadata.revision)
            role = payload.get("role")
            state = path.replay(historical=True).state if hasattr(path, "replay") else path
            mv = Move.from_uci(move) if isinstance(move, str) else move
            next_rep, _edge = rep.add_move(state, mv, role)
            updated = self.db.repertoires.save(next_rep)
            return ok(CommandId.REPERTOIRE_ADD_MOVE, data=updated.metadata.revision)

        def cmd_repertoire_train(ctx: CommandContext, payload) -> CommandResult:
            from ..chess.openings import repertoire_exercise
            rep_id = ctx.entity_id or payload.get("repertoire_id")
            if not rep_id or "path" not in payload:
                return blocked(CommandId.REPERTOIRE_TRAIN, "missing-repertoire", "opening.rep_train")
            rep = self.db.repertoires.load(rep_id)
            require_library_revision(ctx.expected_revision, rep.metadata.revision)
            ex = repertoire_exercise(rep, payload["path"])
            self.db.save_personal_exercise(ex)
            return ok(CommandId.REPERTOIRE_TRAIN, data=ex.exercise_id)

        def cmd_endgame_open(_ctx: CommandContext, payload) -> CommandResult:
            opened = self._open_endgame_lab(initial_fen=payload.get("initial_fen"))
            return ok(CommandId.ENDGAME_OPEN) if opened else blocked(CommandId.ENDGAME_OPEN, "no-profile", "editor.profile")

        def cmd_endgame_train(_ctx: CommandContext, payload) -> CommandResult:
            fixture, path = payload.get("fixture"), payload.get("path")
            if isinstance(fixture, LocalEndgamePosition):
                ex = endgame_exercise(fixture)
            elif isinstance(path, PositionPath):
                ex = position_mate_exercise(path, ExerciseSource("endgame", path.fingerprint, "authored", 1))
            else:
                raise CommandInputError("Endgame exercise requires a selected fixture or position path.")
            if ex is None:
                return blocked(CommandId.ENDGAME_TRAIN, "no-proof", "learning.no_proof")
            self.db.save_personal_exercise(ex)
            return ok(CommandId.ENDGAME_TRAIN, data=ex.exercise_id)

        def cmd_learning_queue(_ctx: CommandContext, payload) -> CommandResult:
            resolver = TrainingCatalog(self.db, self._pack_library)
            q = adaptive_queue(
                resolver,
                as_of=payload.get("as_of", datetime.now(timezone.utc)),
                limit=int(payload.get("limit", 10)),
            )
            return ok(CommandId.LEARNING_QUEUE, data=q)

        def cmd_learning_open_chain(ctx: CommandContext, payload) -> CommandResult:
            chain_id = ctx.entity_id or payload.get("chain_id")
            if not chain_id:
                return blocked(CommandId.LEARNING_OPEN_CHAIN, "missing-chain", "learning.empty")
            elig = self.db.chain_eligibility(chain_id)
            if elig.status == "blocked":
                return blocked(CommandId.LEARNING_OPEN_CHAIN, "prerequisites-unmet", "learning.locked")
            chain = next((c for c in self.db.training_chains() if c.chain_id == chain_id), None)
            if chain is None:
                return blocked(CommandId.LEARNING_OPEN_CHAIN, "not-found", "learning.empty")
            activated = self._activate_learning_chain(chain)
            return ok(CommandId.LEARNING_OPEN_CHAIN, data=chain_id) if activated else blocked(CommandId.LEARNING_OPEN_CHAIN, "cancelled", "learning.empty")

        def chain_checkpoint_context(ctx: CommandContext, chain_id: str) -> tuple[int, str | None]:
            saved = self.db.load_training_checkpoint(chain_id)
            revision = saved[1] if saved else 0
            session_id = saved[0].session_id if saved else None
            if ((ctx.expected_revision is not None and ctx.expected_revision != revision)
                    or (ctx.session_id is not None and ctx.session_id != session_id)):
                raise SessionConflict("Training session changed. Review the action and retry.")
            return revision, session_id

        def cmd_learning_abort_chain(ctx: CommandContext, _payload) -> CommandResult:
            chain_id = ctx.entity_id or (self._chain.checkpoint().chain_id if self._chain else None)
            if not chain_id:
                return blocked(CommandId.LEARNING_ABORT_CHAIN, "no-chain", "learning.empty")
            revision, session_id = chain_checkpoint_context(ctx, chain_id)
            if session_id is None:
                return blocked(CommandId.LEARNING_ABORT_CHAIN, "no-checkpoint", "learning.empty")
            if not ctx.confirmed:
                return CommandResult(
                    CommandStatus.NEEDS_CONFIRMATION,
                    CommandId.LEARNING_ABORT_CHAIN,
                    confirmation=ConfirmationPrompt(
                        "abort-chain", "learning.abort_confirm", target_id=chain_id,
                        target_revision=revision, target_session_id=session_id,
                    ),
                )
            aborted = self._abort_chain_by_id(chain_id, confirm=False,
                                               expected=(revision, session_id))
            return ok(CommandId.LEARNING_ABORT_CHAIN, data=chain_id) if aborted else blocked(CommandId.LEARNING_ABORT_CHAIN, "no-checkpoint", "learning.empty")

        def cmd_learning_restart_chain(ctx: CommandContext, _payload) -> CommandResult:
            chain_id = ctx.entity_id or (self._chain.checkpoint().chain_id if self._chain else None)
            if not chain_id:
                return blocked(CommandId.LEARNING_RESTART_CHAIN, "no-chain", "learning.empty")
            chain = next((c for c in self.db.training_chains() if c.chain_id == chain_id), None)
            if chain is None:
                return blocked(CommandId.LEARNING_RESTART_CHAIN, "not-found", "learning.empty")
            revision, session_id = chain_checkpoint_context(ctx, chain_id)
            if not ctx.confirmed:
                return CommandResult(
                    CommandStatus.NEEDS_CONFIRMATION,
                    CommandId.LEARNING_RESTART_CHAIN,
                    confirmation=ConfirmationPrompt(
                        "restart-chain", "training.chain.restart", target_id=chain_id,
                        target_revision=revision, target_session_id=session_id,
                    ),
                )
            restarted = self._restart_chain_by_id(chain, confirm=False,
                                                  expected=(revision, session_id))
            return ok(CommandId.LEARNING_RESTART_CHAIN, data=chain_id) if restarted else blocked(CommandId.LEARNING_RESTART_CHAIN, "blocked", "learning.empty")

        def cmd_learning_edit_metadata(ctx: CommandContext, payload) -> CommandResult:
            ex_id = ctx.entity_id or payload.get("exercise_id")
            if not ex_id:
                return blocked(CommandId.LEARNING_EDIT_METADATA, "missing-exercise", "learning.empty")
            updated = self.db.edit_personal_exercise_details(
                ex_id,
                title=payload.get("title", ""),
                note=payload.get("note", ""),
                expected_title=payload.get("expected_title"),
                expected_note=payload.get("expected_note"),
            )
            return ok(CommandId.LEARNING_EDIT_METADATA, data=updated)

        def cmd_library_search(_ctx: CommandContext, payload) -> CommandResult:
            page = query_unified_library(self.db, payload.get("query") or LibraryQuery())
            return ok(CommandId.LIBRARY_SEARCH, data=page)

        def cmd_library_open(ctx: CommandContext, payload) -> CommandResult:
            kind_raw = payload.get("kind")
            eid = ctx.entity_id or payload.get("entity_id")
            if not (kind_raw and eid):
                return blocked(CommandId.LIBRARY_OPEN, "missing-ref", "library.unified_title")
            kind = kind_raw if isinstance(kind_raw, LibraryKind) else LibraryKind(kind_raw)
            if kind is LibraryKind.GAME:
                saved = self.db.load_game(int(eid))
                self._open_saved_replay(saved)
            elif kind is LibraryKind.STUDY:
                study = self.db.studies.get(str(eid))
                require_library_revision(ctx.expected_revision, study.revision)
                self._open_studies(study_id=str(eid), origin="library")
            elif kind is LibraryKind.POSITION:
                pos = self.db.load_position(str(eid))
                if pos is None:
                    raise KeyError("Saved position no longer exists.")
                require_library_revision(ctx.expected_revision, pos.revision)
                self._open_position_editor(saved_position=pos, source=pos.source)
            elif kind is LibraryKind.REPERTOIRE:
                repertoire = self.db.repertoires.load(str(eid))
                require_library_revision(ctx.expected_revision, repertoire.metadata.revision)
                self._open_opening_lab(focus_repertoire=True, repertoire_id=str(eid))
            return ok(CommandId.LIBRARY_OPEN, data=str(eid))

        def cmd_archive_open(_ctx: CommandContext, _payload) -> CommandResult:
            opened = self._open_unified_library()
            return ok(CommandId.ARCHIVE_OPEN) if opened else blocked(CommandId.ARCHIVE_OPEN, "no-profile", "editor.profile")

        def cmd_profile_backup(_ctx: CommandContext, payload) -> CommandResult:
            target = payload.get("path")
            if self.data_layout is None or target is None:
                return blocked(CommandId.PROFILE_BACKUP, "missing-target", "save.unavailable")
            result = write_backup(self.data_layout, Path(target))
            return ok(CommandId.PROFILE_BACKUP, data=result)

        def cmd_profile_restore(ctx: CommandContext, payload) -> CommandResult:
            source = payload.get("path")
            if self.data_layout is None or source is None:
                return blocked(CommandId.PROFILE_RESTORE, "missing-source", "save.unavailable")
            if not ctx.confirmed:
                return CommandResult(
                    CommandStatus.NEEDS_CONFIRMATION,
                    CommandId.PROFILE_RESTORE,
                    confirmation=ConfirmationPrompt("restore-profile", "save.unavailable"),
                )
            result = restore_backup(self.data_layout, Path(source))
            return ok(CommandId.PROFILE_RESTORE, data=result)

        panels = {
            WorkspaceArea.HOME: "home",
            WorkspaceArea.PLAY: "play",
            WorkspaceArea.TRAINING: "training",
            WorkspaceArea.ANALYSIS: "analysis",
            WorkspaceArea.STUDY: "studies",
            WorkspaceArea.OPENING: "openings",
            WorkspaceArea.ENDGAME: "endgames",
            WorkspaceArea.POSITION: "positions",
            WorkspaceArea.ANALYZE: "moves",
            WorkspaceArea.PUZZLE: "puzzles",
        }

        def supports_workspace_route(route: AppRoute) -> bool:
            if route.area not in panels:
                return False
            if route == AppRoute(route.area):
                return True
            if (
                route.area is WorkspaceArea.OPENING
                and route.entity_kind == "repertoire"
                and route.entity_id is not None
            ):
                return route.anchor is None
            if (
                route.area is WorkspaceArea.STUDY
                and (
                    route.entity_kind == "study" and route.entity_id is not None
                    or route.entity_kind == "study-editor" and route.entity_id == "library"
                )
            ):
                return route.anchor is None or (
                    len(route.anchor.split("/", 1)) == 2
                    and all(route.anchor.split("/", 1))
                )
            return False

        def open_workspace_route(route: AppRoute) -> None:
            target = panels[route.area]
            if target == "home":
                self.show_home()
            elif target == "training":
                self.open_training()
            elif target == "analysis":
                self.open_analysis()
            elif target == "studies":
                game_id = node_id = None
                if route.entity_kind == "study" and route.anchor:
                    parts = route.anchor.split("/", 1)
                    if len(parts) == 2:
                        game_id, node_id = parts
                self.open_study_workspace(
                    route.entity_id if route.entity_kind == "study" else None,
                    game_id=game_id,
                    node_id=node_id,
                )
                if route == AppRoute(WorkspaceArea.STUDY):
                    self.navigation.open(route)
            else:
                self.tab_rail.set_active(target)

        def cmd_navigate_open(_ctx: CommandContext, payload) -> CommandResult:
            route = payload.get("route")
            if not isinstance(route, AppRoute):
                raise CommandInputError("Invalid workspace route.")
            if not supports_workspace_route(route):
                return blocked(CommandId.NAVIGATE_OPEN, "workspace-needs-domain-command", "error.workspace_route")
            open_workspace_route(route)
            return ok(CommandId.NAVIGATE_OPEN, data=self.navigation.current)

        def cmd_navigate_back(_ctx: CommandContext, _payload) -> CommandResult:
            history = self.navigation.history
            if len(history) < 2:
                return blocked(CommandId.NAVIGATE_BACK, "no-previous-workspace", "error.workspace_route")
            route = history[-2]
            if (self.navigation.current.area not in panels
                    or not supports_workspace_route(route)):
                return blocked(CommandId.NAVIGATE_BACK, "workspace-needs-domain-command", "error.workspace_route")
            self.navigation.back()
            open_workspace_route(route)
            return ok(CommandId.NAVIGATE_BACK, data=self.navigation.current)

        bus.register(CommandId.PLAY_NEW, cmd_play_new)
        bus.register(CommandId.PLAY_RESUME, cmd_play_resume, availability=need_db)
        bus.register(CommandId.PLAY_MOVE, cmd_play_move)
        bus.register(CommandId.PLAY_UNDO, cmd_play_undo)
        bus.register(CommandId.PLAY_REDO, cmd_play_redo)
        bus.register(CommandId.PLAY_RESIGN, cmd_play_resign)
        bus.register(CommandId.PLAY_CLAIM_DRAW, cmd_play_claim_draw)
        bus.register(CommandId.PLAY_SAVE, cmd_play_save, availability=need_db)
        bus.register(CommandId.ARCHIVE_OPEN, cmd_archive_open, availability=need_db)
        bus.register(CommandId.ANALYSIS_START, cmd_analysis_start)
        bus.register(CommandId.ANALYSIS_CANCEL, cmd_analysis_cancel)
        bus.register(CommandId.POSITION_OPEN_EDITOR, cmd_position_open)
        bus.register(CommandId.POSITION_LAUNCH, cmd_position_launch)
        bus.register(CommandId.STUDY_OPEN, cmd_study_open, availability=need_db)
        bus.register(CommandId.STUDY_IMPORT, cmd_study_import, availability=need_db)
        bus.register(CommandId.STUDY_ANNOTATE, cmd_study_annotate, availability=need_db)
        bus.register(CommandId.OPENING_EXPLORE, cmd_opening_explore, availability=need_db)
        bus.register(CommandId.REPERTOIRE_ADD_MOVE, cmd_repertoire_add_move, availability=need_db)
        bus.register(CommandId.REPERTOIRE_TRAIN, cmd_repertoire_train, availability=need_db)
        bus.register(CommandId.ENDGAME_OPEN, cmd_endgame_open, availability=need_db)
        bus.register(CommandId.ENDGAME_TRAIN, cmd_endgame_train, availability=need_db)
        bus.register(CommandId.LEARNING_QUEUE, cmd_learning_queue, availability=need_db)
        bus.register(CommandId.LEARNING_OPEN_CHAIN, cmd_learning_open_chain, availability=need_db)
        bus.register(CommandId.LEARNING_ABORT_CHAIN, cmd_learning_abort_chain, availability=need_db)
        bus.register(CommandId.LEARNING_RESTART_CHAIN, cmd_learning_restart_chain, availability=need_db)
        bus.register(CommandId.LEARNING_EDIT_METADATA, cmd_learning_edit_metadata, availability=need_db)
        bus.register(CommandId.LIBRARY_SEARCH, cmd_library_search, availability=need_db)
        bus.register(CommandId.LIBRARY_OPEN, cmd_library_open, availability=need_db)
        bus.register(CommandId.PROFILE_BACKUP, cmd_profile_backup)
        bus.register(CommandId.PROFILE_RESTORE, cmd_profile_restore)
        bus.register(CommandId.NAVIGATE_OPEN, cmd_navigate_open)
        bus.register(CommandId.NAVIGATE_BACK, cmd_navigate_back)
        return bus

    def _open_position_editor(
        self,
        game: ChessGame | None = None,
        *,
        source: str | None = None,
        saved_position=None,
    ) -> bool:
        self.navigation.open(AppRoute(
            WorkspaceArea.POSITION,
            OpenIntent.EDIT_COPY,
            entity_kind="position",
            entity_id=saved_position.position_id if saved_position is not None else None,
            revision=saved_position.revision if saved_position is not None else None,
        ))
        try:
            game = self.game if game is None else game
            path = (
                PositionPath(saved_position.draft.export_fen() if saved_position.draft.is_valid() else to_fen(game.initial_state), ())
                if saved_position is not None
                else PositionPath(to_fen(game.initial_state), tuple(game.moves))
            )
            draft = saved_position.draft if saved_position is not None else PositionDraft.from_state(game.state)
            artwork = self.board._artwork
            if artwork is None and self.board.board_design == "marble":
                artwork = self.board._ensure_marble_2d_artwork()
            dialog = PositionEditorDialog(
                self.root, self.t, self.theme, draft, self.db,
                piece_set=self.board.piece_set, orientation=self.orientation, artwork=artwork,
                source_path=path, source=saved_position.source if saved_position is not None else source,
                intents=tuple(PositionIntent),
                saved_position=saved_position,
            )
            modal_session.wait_modal(self.root, dialog.window)
            result = dialog.result
            saved_entry = dialog.entry
        finally:
            self.navigation.back()
        if result is not None and not self._closed:
            dispatched = self.command_bus.dispatch(CommandId.POSITION_LAUNCH, CommandContext(),
                                                   {"request": result})
            if dispatched.error is not None and dispatched.error.detail:
                self.interaction_text.set(self.t("position.invalid", error=dispatched.error.detail))
            return dispatched.status is CommandStatus.OK
        return saved_entry is not None and saved_entry != saved_position

    def _launch_position(self, request: PositionLaunchRequest) -> bool:
        if request.intent is PositionIntent.ANALYZE:
            return self._analyse_game(request.path.replay(historical=True), AnalysisMode.POSITION)
        if request.intent is PositionIntent.FREE_PRACTICE:
            self._practice_position(request.path)
            return True
        if request.intent is PositionIntent.CREATE_EXERCISE:
            source = ExerciseSource("position", request.source_id or request.path.fingerprint,
                                    "draft", request.source_revision)
            return self._create_position_mate(request.path, source)
        if request.intent is PositionIntent.PLAY:
            return self._start_editor_game(to_fen(request.path.replay(historical=True).state))
        if request.intent is PositionIntent.ADD_TO_STUDY:
            return self._open_studies(StudyGame.from_path(request.path))
        if request.intent is PositionIntent.ADD_TO_ENDGAME:
            return self._open_endgame_lab(initial_fen=to_fen(request.path.replay(historical=True).state))
        raise CommandInputError("Unknown position intent.")

    def _open_studies(
        self,
        game: StudyGame | None = None,
        *,
        origin: str = "position",
        study_id: str | None = None,
        game_id: str | None = None,
    ) -> bool:
        if self.db is None:
            self.interaction_text.set(self.t("editor.profile"))
            return False
        view = self.open_study_workspace(
            study_id, game_id=game_id, incoming=game, origin=origin,
        )
        return view is not None

    def _open_opening_lab(
        self,
        *,
        focus_repertoire: bool = False,
        repertoire_id: str | None = None,
    ) -> bool:
        if self.db is None:
            self.interaction_text.set(self.t("editor.profile"))
            return False
        self.navigation.open(AppRoute(
            WorkspaceArea.OPENING,
            OpenIntent.INSPECT,
            entity_kind="repertoire" if repertoire_id else None,
            entity_id=repertoire_id,
        ))
        self._desktop.show("openings")
        view = self._desktop.view("openings")
        if view is not None:
            view.refresh()
        if focus_repertoire and repertoire_id is None:
            if view is not None:
                view.lab._load_repertoires()
                if view.lab._repertoires:
                    view.lab.rep_picker.current(0)
                    view.lab._select_repertoire()
        return True

    def _open_endgame_lab(self, *, initial_fen: str | None = None) -> bool:
        if self.db is None:
            self.interaction_text.set(self.t("editor.profile"))
            return False
        self.navigation.open(AppRoute(WorkspaceArea.ENDGAME, OpenIntent.INSPECT))
        self._desktop.show("endgames")
        if initial_fen is not None:
            view = self._desktop.view("endgames")
            if view is not None:
                view.inspect_position(initial_fen)
        return True

    def _open_knowledge_library(self) -> None:
        def load_fen(fen: str) -> None:
            self._game_headers.clear()
            self.mode_var.set("human-vs-human")
            self.controller.load_game(ChessGame(parse_fen(fen)))
            self.interaction_text.set(self.t("knowledge.loaded_status"))

        def practice_themes(themes: tuple[str, ...]) -> None:
            if hasattr(self, "theme_var") and themes:
                self.theme_var.set(themes[0])
            if hasattr(self, "_start_puzzle"):
                self._start_puzzle(0)

        def explain_topic(topic):
            from ..ai import AIConfig, AIStatus, LMStudioProvider, LMStudioSecurityError, LocalChessCoach, PromptTemplateId, ValidatedExplanation
            from ..resources import ResourceManager
            desc = ResourceManager().resolve_ai_provider()
            if not desc.endpoint:
                return ValidatedExplanation(ok=False, status=AIStatus.UNREACHABLE, error="LM Studio not configured.")
            cfg = AIConfig(base_url=desc.endpoint, model=desc.model or "qwen/qwen3.8-27b")
            try:
                provider = LMStudioProvider(cfg)
            except LMStudioSecurityError as exc:
                return ValidatedExplanation(ok=False, status=AIStatus.ERROR, error=str(exc))
            lang = getattr(self.t, "locale", None) or "en"
            return LocalChessCoach(provider, cfg).explain(
                ChessGame(parse_fen(topic.example_fen)),
                template_id=PromptTemplateId.POSITION_ANALYSIS,
                puzzle_themes=topic.puzzle_themes,
                language=lang,
            )

        dialog = KnowledgeDialog(
            self,
            on_load_fen=load_fen,
            on_practice_themes=practice_themes,
            on_explain_topic=explain_topic,
        )
        modal_session.wait_modal(self.root, dialog.window)

    def _open_resources_dialog(self) -> None:
        dialog = ResourcesDialog(self)
        modal_session.wait_modal(self.root, dialog.window)

    def _open_coach_setup(self) -> None:
        dialog = CoachSetupDialog(self)
        modal_session.wait_modal(self.root, dialog.window)

    def _open_unified_library(self) -> bool:
        if self.db is None:
            self.interaction_text.set(self.t("editor.profile"))
            return False
        self.navigation.open(AppRoute(WorkspaceArea.LIBRARY, OpenIntent.INSPECT))
        try:
            dialog = UnifiedLibraryDialog(self)
            modal_session.wait_modal(self.root, dialog.window)
            return True
        finally:
            self.navigation.back()

    def _copy_archive_to_study(self, game_id: int) -> None:
        saved = self.db.load_game(game_id)
        original = saved.to_game()
        path = PositionPath(to_fen(original.initial_state), tuple(original.moves))
        self._open_studies(StudyGame.from_path(path, saved.pgn_tags, saved.result), origin="archive")

    def _start_editor_game(self, fen: str) -> bool:
        modes = ("human-vs-human", "human-vs-bot-white", "human-vs-bot-black")
        labels = tuple(self.t(f"mode.{key}") for key in ("human", "bot_white", "bot_black"))
        index = self._choose_item(self.t("editor.action.play"), labels, self.t("editor.action.play"))
        if index is None:
            return False
        try:
            if index and self._configured_engine(self.settings).is_mock:
                self.interaction_text.set(self.t("analysis.engine_required"))
                return False
            chosen_clock = self._choose_item(self.t("clock.new"),
                                            (self.t("editor.no_clock"), self.t("editor.play_clock")),
                                            self.t("editor.action.play"))
            if chosen_clock is None:
                return False
            clock = ask_time_control(self.root, self.t, self.theme) if chosen_clock else None
            if chosen_clock and clock is None:
                return False
            if self._session_conflict:
                if not self._confirm_conflict_departure():
                    return False
            elif self._has_game_to_replace():
                save = messagebox.askyesnocancel(self.t("editor.action.play"), self.t("editor.save_before_play"),
                                                 parent=self.root, default=messagebox.CANCEL)
                if save is None or (save and self._save_game() is None):
                    return False
            if self.active_panel == "puzzles":
                self.tab_rail.set_active("play")
            self.show_board()
            self.start_game(modes[index], time_control=clock, initial_fen=fen)
            return True
        except (EngineConfigError, StorageError, ValueError, OSError) as error:
            self.interaction_text.set(self.t("learning.error", error=error))
            return False

    def _practice_position(self, path: PositionPath) -> None:
        game = path.replay(historical=True)
        game_view = modal_session.create_dialog(self.root, self.t("editor.action.practice"),
                                                background=self.theme.acetate)
        game_view.columnconfigure(0, weight=1)
        game_view.rowconfigure(0, weight=1)

        def play(moves: tuple[Move, ...]) -> None:
            if len(moves) == 1:
                move = moves[0]
            else:
                choice = self._choose_item(self.t("promotion.title"),
                                           [self.t(f"piece.{move.promotion.name.lower()}") for move in moves],
                                           self.t("editor.action.play"))
                if choice is None:
                    return
                move = moves[choice]
            game.play(move)
            render()

        def render() -> None:
            outcome = game.outcome()
            legal = game.rules.legal_moves(game.state) if outcome.status is GameStatus.ACTIVE else ()
            board.set_position(game.state, legal, game.moves[-1] if game.moves else None, game.rules.is_in_check(game.state))
            feedback.configure(text=self.t("editor.practice_info") if legal else
                               position_outcome_label(self.t, outcome.status, outcome.winner or game.state.turn))

        board = BoardCanvas(game_view, play, renderer=OwnerSvgPieces(piece_set=self.board.piece_set),
                            translator=self.t, theme=self.theme)
        board.configure(width=400, height=400)
        board.set_orientation(self.orientation)
        board.grid(row=0, column=0, sticky="nsew")
        feedback = ttk.Label(game_view, style="Glide.TLabel")
        feedback.grid(row=1, column=0, pady=6)
        render()
        board.focus_set()
        modal_session.wait_modal(self.root, game_view)

    def _create_position_mate(
        self,
        path: PositionPath,
        source: ExerciseSource,
        *,
        on_saved=None,
    ) -> bool:
        if self.db is None:
            self.interaction_text.set(self.t("editor.profile"))
            return False
        self._cancel_exercise_validation()
        generation = self._exercise_generation
        results: SimpleQueue[PersonalExercise | None | Exception] = SimpleQueue()
        self.interaction_text.set(self.t("learning.validating"))

        def prove() -> None:
            try:
                results.put(position_mate_exercise(path, source))
            except ValueError as error:
                results.put(error)

        def poll() -> None:
            if generation != self._exercise_generation:
                return
            try:
                exercise = results.get_nowait()
            except Empty:
                self.scope.after(50, poll)
                return
            if isinstance(exercise, Exception):
                self.interaction_text.set(self.t("learning.error", error=exercise))
            elif exercise is None:
                self.interaction_text.set(self.t("learning.no_proof"))
            elif messagebox.askyesno(
                self.t("learning.collection"),
                self.t("learning.confirm_save", count=len({line[0] for line in exercise.lines}),
                       proof=self.t("learning.proof.rules")), parent=self.root, default=messagebox.NO,
            ):
                try:
                    self.db.save_personal_exercise(exercise)
                    self.interaction_text.set(self.t("learning.saved"))
                    if on_saved is not None:
                        on_saved()
                except (StorageError, sqlite3.Error, ValueError) as error:
                    self.interaction_text.set(self.t("learning.error", error=error))

        threading.Thread(target=prove, daemon=True, name="position-mate").start()
        self.scope.after(50, poll)
        return True

    # ----- puzzles --------------------------------------------------------
    def _pack_description(self) -> str:
        manifest = self.pack.manifest
        if manifest.pack_id == DEMO_PACK_ID:
            return self.t("puzzle.demo_notice")
        return self.t("puzzle.pack_info", version=manifest.version, source=manifest.source)

    def _set_pack_feedback(self, message: str) -> None:
        self.puzzle_pack_feedback.set(message)
        if message:
            self.puzzle_pack_feedback_label.grid()
        else:
            self.puzzle_pack_feedback_label.grid_remove()

    def _open_puzzle_packs(self) -> None:
        library = self._pack_library
        if library is None or self._pack_loading:
            return
        try:
            pack_ids = (DEMO_PACK_ID, *library.ids())
        except PackError as error:
            self._set_pack_feedback(self.t("puzzle.pack_error", error=error))
            return
        current = self.pack.manifest.pack_id
        chosen = self._choose_item(
            self.t("puzzle.packs"),
            (self.t("puzzle.demo_name"), *pack_ids[1:]),
            self.t("puzzle.pack_open"),
            initial_index=pack_ids.index(current) if current in pack_ids else 0,
            actions=(
                (self.t("puzzle.pack_install"), lambda _index: self._pick_pack_folder(), False),
                (self.t("puzzle.pack_update"),
                 lambda index: self._pick_pack_folder(pack_ids[index]) if index is not None else None, True),
            ),
        )
        if chosen is None or pack_ids[chosen] == current:
            return
        if pack_ids[chosen] == DEMO_PACK_ID:
            self._activate_pack(load_demo_pack())
        else:
            cancel_event = threading.Event()
            self._start_pack_task(partial(library.open_catalog, pack_ids[chosen], cancel_event=cancel_event),
                                  cancel_event=cancel_event)

    def _pick_pack_folder(self, revision_of: str | None = None) -> None:
        library = self._pack_library
        if library is None:
            return
        if revision_of == DEMO_PACK_ID:
            self._set_pack_feedback(self.t("puzzle.pack_update_demo"))
            return
        key = "puzzle.pack_update" if revision_of is not None else "puzzle.pack_install"
        folder = filedialog.askdirectory(parent=self.root, title=self.t(key), mustexist=True)
        if folder:
            cancel_event = threading.Event()
            task = (partial(library.install_revision, revision_of, Path(folder), cancel_event=cancel_event)
                    if revision_of is not None
                    else partial(library.install_catalog, Path(folder), cancel_event=cancel_event))
            self._start_pack_task(task, cancel_event=cancel_event)

    def _start_offline_provisioning(self, lookup: BundleLookup, *, open_pack: bool) -> None:
        """Make the bundled Stockfish and puzzle pack usable without user action (package 3.4)."""
        self._offline_lookup = lookup
        bundle = lookup.bundle
        if bundle is None:
            if lookup.error or is_product_package():
                self._bundled_engine_id = None
                self._offline_engine_failed = True
                self._report_offline_problems((lookup.error or self.t("offline.bundle_missing"),))
                self._refresh_home_status()
            return
        if self.layout is None:
            return
        self._offline_pending = True
        registry = self.engine_registry
        library = self._pack_library
        initial_settings = self.settings
        cancel_event = threading.Event()
        self._provisioning_cancel_event = cancel_event

        def task() -> ProvisioningResult:
            return provision(
                bundle, registry, library,
                selected_profile_id=initial_settings.engine_profile_id,
                last_pack_id=initial_settings.last_pack_id,
                cancel_event=cancel_event,
            )

        def done(result: ProvisioningResult | Exception) -> None:
            if self._closed or cancel_event.is_set():
                return
            self._offline_pending = False
            if isinstance(result, Exception):
                self._offline_engine_failed = True
                self._report_offline_problems((str(result),))
                self._refresh_home_status()
                return
            self._bundled_engine_id = result.engine_profile_id
            self.offline_problems = ()
            self._offline_engine_failed = result.engine_profile_id is None and bool(result.problems)
            changes: dict[str, object] = {}
            engine_choice_unchanged = (
                self.settings.engine_profile_id == initial_settings.engine_profile_id
                and self.settings.engine_path == initial_settings.engine_path
                and self.settings.development_mock == initial_settings.development_mock
            )
            if result.select_engine and result.engine_profile_id is not None and engine_choice_unchanged and (
                self.settings.engine_profile_id != result.engine_profile_id
                or self.settings.engine_path is not None or self.settings.development_mock
            ):
                changes.update(engine_profile_id=result.engine_profile_id, engine_path=None, development_mock=False)
            if changes:
                self._store_settings(**changes)
                self._provider_stale = True
            if self._session_waits_for_bundle:
                self._session_waits_for_bundle = False
                if self._session_blocked:
                    self.interaction_text.set(self._restore_session() or "")
            if result.problems:
                self._report_offline_problems(result.problems)
            # A restored profile can already prefer the bundled pack while its
            # catalogue is still being provisioned. Replace the temporary demo in
            # that case as well, preserving selections made during provisioning.
            if (open_pack and result.pack_id is not None and library is not None
                    and (result.select_pack or result.pack_id == initial_settings.last_pack_id)
                    and self.pack.manifest.pack_id != result.pack_id
                    and self.settings.last_pack_id == initial_settings.last_pack_id):
                open_cancel = threading.Event()
                self._start_pack_task(
                    partial(library.open_catalog, result.pack_id, cancel_event=open_cancel),
                    cancel_event=open_cancel,
                )
            self._refresh_home_status()

        self._provisioning_queue = background.TaskQueue(self.root, workers=1, max_pending=1)
        self._provisioning_queue.submit(task, on_done=done, on_error=done)
        self._refresh_home_status()

    def _report_offline_problems(self, problems: tuple[str, ...]) -> None:
        self.offline_problems = tuple(problems)
        key = "offline.engine_invalid" if self._offline_engine_failed else "offline.problem"
        message = self.t(key, detail=problems[0])
        current = self.interaction_text.get()
        self.interaction_text.set(f"{current}\n{message}" if current else message)

    def _start_pack_task(
        self,
        task: Callable[[], PuzzlePack | IndexedPuzzlePack],
        *,
        cancel_event: threading.Event | None = None,
    ) -> None:
        if self._closed or self._pack_loading:
            return
        if self._pack_queue is None:
            self._pack_queue = background.TaskQueue(self.root, workers=1, max_pending=1)
        queued = self._pack_queue.submit(task, on_done=self._finish_pack_task, on_error=self._finish_pack_task)
        if queued is None:
            self._set_pack_feedback(self.t("puzzle.pack_error", error=self.t("puzzle.pack_loading")))
            return
        self._pack_cancel_event = cancel_event
        self._pack_loading = True
        self.puzzle_pack_button.configure(state=tk.DISABLED)
        self._set_pack_feedback(self.t("puzzle.pack_loading"))

    def _finish_pack_task(self, result: PuzzlePack | IndexedPuzzlePack | Exception) -> None:
        self._pack_loading = False
        self._pack_cancel_event = None
        if self._closed:
            return
        self.puzzle_pack_button.configure(state=tk.NORMAL)
        if isinstance(result, Exception):
            if not isinstance(result, PackCancelled):
                self._set_pack_feedback(self.t("puzzle.pack_error", error=result))
        else:
            self._activate_pack(result)
        self._refresh_home_status()

    def _refresh_home_status(self) -> None:
        """Repaint the resource status and related actions on the visible Start page."""
        if self._closed or getattr(self, "_desktop", None) is None or self._desktop.current != "home":
            return
        home = self._desktop.view("home")
        if home is not None and home.winfo_exists():
            home.refresh_resources()

    def _open_mate_chain(self) -> None:
        if self.db is None:
            self.interaction_text.set(self.t("save.unavailable"))
            return
        if self._pack_loading or self._chain is not None:
            return
        try:
            pack = self.pack if self.pack.manifest.pack_id == DEMO_PACK_ID else load_demo_pack()
            catalog = demo_chain_catalog(pack)
            saved = self.db.load_training_checkpoint(DEMO_MATE_CHAIN.chain_id)
            revision = 0
            hint_stage = 0
            if saved is None:
                chain = DEMO_MATE_CHAIN.open(catalog)
            else:
                checkpoint, revision, hint_stage = saved
                chain = DEMO_MATE_CHAIN.resume(catalog, checkpoint)
                if chain.exhausted:
                    if not messagebox.askyesno(
                        self.t("training.chain.demo_mate.name"), self.t("training.chain.restart"),
                        parent=self.root, default=messagebox.NO,
                    ):
                        return
                    chain = DEMO_MATE_CHAIN.open(catalog)
            puzzle = chain.current
            if puzzle is None:
                puzzle, _ = chain.start_next(datetime.now(timezone.utc))
                hint_stage = 0
            revision = self.db.save_training_checkpoint(
                chain.checkpoint(), expected_revision=revision, hint_stage=hint_stage,
            )
        except (StorageError, sqlite3.Error, ValueError) as error:
            self.interaction_text.set(self.t("training.chain.error", error=error))
            return
        if self.pack is not pack:
            self._activate_pack(pack, persist=False)
        self._chain = chain
        self._chain_revision = revision
        self._puzzle_selection = tuple(task.puzzle for task in chain.tasks)
        self.puzzle = puzzle
        self.puzzle_index = len(chain.attempts)
        self._puzzle_hint_stage = hint_stage
        self._puzzle_recorded = False
        self._set_puzzle_feedback("training.chain.demo_mate.goal")
        self.board.set_orientation("white" if puzzle.player_color is Color.WHITE else "black")
        self.tab_rail.set_active("puzzles")
        self._set_chain_filters()
        self._update_puzzle_history()
        self._refresh()

    def _save_mate_chain(self) -> bool:
        if self._chain is None or self.db is None:
            return False
        try:
            self._chain_revision = self.db.save_training_checkpoint(
                self._chain.checkpoint(), expected_revision=self._chain_revision, hint_stage=self._puzzle_hint_stage,
                catalog={task.key: task for task in self._chain.tasks},
            )
        except (StorageError, sqlite3.Error, ValueError) as error:
            message = self.t("training.chain.error", error=error)
            self.interaction_text.set(message)
            self._puzzle_feedback = None
            self.puzzle_feedback_text.set(message)
            return False
        return True

    def _advance_mate_chain(self) -> None:
        chain = self._chain
        if chain is None or self.puzzle is None or not self.puzzle.finished:
            return
        if not self._puzzle_recorded:
            self._record_puzzle()
            if not self._puzzle_recorded:
                return
        if chain.exhausted:
            message = self.t("training.chain.passed" if chain.passed else "training.chain.incomplete")
            self._leave_mate_chain()
            self._start_puzzle(0)
            self._puzzle_feedback = None
            self.puzzle_feedback_text.set(message)
            return
        self.puzzle_index = len(chain.attempts)
        self.puzzle, _ = chain.start_next(datetime.now(timezone.utc))
        self._puzzle_recorded = False
        self._puzzle_hint_stage = 0
        self._set_puzzle_feedback()
        self.board.set_orientation("white" if self.puzzle.player_color is Color.WHITE else "black")
        self._save_mate_chain()
        self._update_puzzle_history()
        self._refresh()

    def _set_chain_filters(self) -> None:
        state = "disabled" if self._chain is not None else "readonly"
        self.puzzle_theme_filter.configure(state=state)
        self.puzzle_rating_filter.configure(state=state)
        self.puzzle_status_filter.configure(state=state)

    def _leave_mate_chain(self) -> None:
        self._chain = None
        self._puzzle_selection = self.pack.puzzles
        self.puzzle_index = 0
        self.puzzle = None
        self._set_chain_filters()

    def _activate_pack(self, pack: PuzzlePack | IndexedPuzzlePack, *, persist: bool = True) -> None:
        if self._chain is not None:
            if not self._save_mate_chain():
                return
            self._leave_mate_chain()
        self.pack = pack
        self._puzzle_selection = pack.puzzles
        self._puzzle_themes = (
            pack.catalog.themes if isinstance(pack, IndexedPuzzlePack)
            else sorted({theme for puzzle in pack.puzzles for theme in puzzle.themes})
        )
        self.puzzle_theme_filter.configure(values=self._puzzle_theme_labels())
        self.puzzle_theme_filter.current(0)
        self.puzzle_rating_filter.current(0)
        self.puzzle_status_filter.current(0)
        self._solved_puzzle_ids.clear()
        self._review_puzzle_ids.clear()
        self.puzzle = None
        self.puzzle_index = 0
        self.puzzle_pack_text.set(self._pack_description())
        self._set_pack_feedback("")
        self._update_puzzle_history()
        self._update_puzzle_progress()
        if self.active_panel == "puzzles":
            self._start_puzzle(0)
        if persist and self.settings.last_pack_id != pack.manifest.pack_id:
            try:
                self._store_settings(last_pack_id=pack.manifest.pack_id)
            except (OSError, SettingsError):
                self._set_pack_feedback(self.t("puzzle.pack_preference_error"))

    def _matching_puzzles(self) -> tuple[Puzzle, ...] | PuzzleSelection:
        theme_choice = combobox_index(self.puzzle_theme_filter)
        theme = self._puzzle_themes[theme_choice - 1] if theme_choice > 0 else None
        rating_choice = combobox_index(self.puzzle_rating_filter)
        lower, upper = PUZZLE_RATING_RANGES[rating_choice - 1] if rating_choice > 0 else (0, None)
        status_choice = combobox_index(self.puzzle_status_filter)
        due: set[str] = set()
        if status_choice == 3 and self.db is not None:
            try:
                due = self.db.due_puzzle_ids(self.pack.manifest.pack_id, now=datetime.now(timezone.utc))
            except (sqlite3.Error, StorageError):
                self.interaction_text.set(self.t("puzzle.progress_unavailable"))
        if isinstance(self.pack, IndexedPuzzlePack):
            included = self._review_puzzle_ids if status_choice == 2 else due if status_choice == 3 else None
            excluded = self._solved_puzzle_ids if status_choice == 1 else frozenset()
            return self.pack.catalog.select(
                minimum=lower, maximum=upper, theme=theme, included=included, excluded=excluded,
            )
        return tuple(
            puzzle for puzzle in self.pack.puzzles
            if (not theme or theme in puzzle.themes)
            and puzzle.rating >= lower and (upper is None or puzzle.rating <= upper)
            and (status_choice != 1 or puzzle.puzzle_id not in self._solved_puzzle_ids)
            and (status_choice != 2 or puzzle.puzzle_id in self._review_puzzle_ids)
            and (status_choice != 3 or puzzle.puzzle_id in due)
        )

    def _apply_puzzle_filters(self, _event: tk.Event | None = None) -> None:
        if self._chain is not None:
            return
        self._puzzle_selection = self._matching_puzzles()
        self._update_puzzle_progress()
        if self.puzzle is not None:
            try:
                if isinstance(self._puzzle_selection, PuzzleSelection):
                    self.puzzle_index = self._puzzle_selection.ids.index(self.puzzle.puzzle.puzzle_id)
                else:
                    self.puzzle_index = self._puzzle_selection.index(self.puzzle.puzzle)
            except ValueError:
                pass
            else:
                self._refresh()
                return
        self._start_puzzle(0)

    def _start_puzzle(self, index: int) -> None:
        self._invalidate_puzzle_coach()
        self._puzzle_attempt_id = str(uuid4())
        self._puzzle_attempt_finished_at = None
        self._puzzle_recorded = False
        self._puzzle_hint_stage = 0
        self._set_puzzle_feedback()
        self.puzzle_coach_text.set("")
        self.puzzle_coach_label.grid_remove()
        if self._puzzle_selection:
            self.puzzle_index = index % len(self._puzzle_selection)
            self.puzzle = PuzzleSession(self._puzzle_selection[self.puzzle_index])
            self.board.set_orientation("white" if self.puzzle.player_color is Color.WHITE else "black")
        else:
            self.puzzle_index = 0
            self.puzzle = None
        self._update_puzzle_history()
        self._refresh()

    def _next_puzzle(self) -> None:
        if self._chain is not None:
            self._advance_mate_chain()
            return
        following = self.puzzle_index + 1
        if combobox_index(self.puzzle_status_filter) > 0 and self.puzzle_status_filter.instate(("!disabled",)):
            previous = self._puzzle_selection
            self._puzzle_selection = self._matching_puzzles()
            if isinstance(previous, PuzzleSelection) and isinstance(self._puzzle_selection, PuzzleSelection):
                ids = previous.ids
                indexes = {puzzle_id: index for index, puzzle_id in enumerate(self._puzzle_selection.ids)}
                following = next((indexes[puzzle_id] for puzzle_id in ids[following:] + ids[:following]
                                  if puzzle_id in indexes), 0)
            else:
                indexes = {puzzle.puzzle_id: index for index, puzzle in enumerate(self._puzzle_selection)}
                following = next((indexes[puzzle.puzzle_id] for puzzle in previous[following:] + previous[:following]
                                  if puzzle.puzzle_id in indexes), 0)
            self._update_puzzle_progress()
        self._start_puzzle(following)

    def _retry_puzzle(self) -> None:
        if self._chain is not None:
            return
        session = self.puzzle
        if session is None:
            return
        has_work = session.mistakes or session.hints_used or len(session.game.moves) > 1
        if not session.finished and has_work and not messagebox.askyesno(
            self.t("puzzle.retry"), self.t("puzzle.retry_confirm"), parent=self.root, default=messagebox.NO,
        ):
            return
        self._start_puzzle(self.puzzle_index)

    def _update_puzzle_progress(self) -> None:
        if self.db is None:
            return
        try:
            solved, review = self.db.puzzle_training_ids(self.pack.manifest.pack_id)
        except sqlite3.Error:
            self.puzzle_status_filter.configure(state="disabled")
            self.puzzle_progress_text.set(self.t("puzzle.progress_unavailable"))
            return
        self._solved_puzzle_ids = solved
        self._review_puzzle_ids = review
        self.puzzle_status_filter.configure(state="disabled" if self._chain is not None else "readonly")
        count = (
            len(solved.intersection(self._puzzle_selection.ids))
            if isinstance(self._puzzle_selection, PuzzleSelection)
            else sum(puzzle.puzzle_id in solved for puzzle in self._puzzle_selection)
        )
        self.puzzle_progress_text.set(
            self.t("puzzle.progress", solved=count, count=len(self._puzzle_selection)) if self._puzzle_selection else ""
        )

    def _update_puzzle_history(self) -> None:
        if self.db is None:
            return
        self.puzzle_history_text.set("")
        self.puzzle_history_label.grid_remove()
        if self.puzzle is None:
            return
        if self._chain is not None:
            key = self._chain.tasks[self.puzzle_index].key
            pack_id, puzzle_id = key.pack_id, key.puzzle_id
        else:
            pack_id, puzzle_id = self.pack.manifest.pack_id, self.puzzle.puzzle.puzzle_id
        try:
            progress = self.db.puzzle_progress(pack_id, puzzle_id)
            last = self.db.latest_puzzle_attempt(pack_id, puzzle_id)
        except sqlite3.Error:
            return
        if progress is None or last is None:
            return

        def duration(milliseconds: int | None) -> str:
            if milliseconds is None:
                return "–"
            minutes, seconds = divmod(milliseconds // 1000, 60)
            return f"{minutes}:{seconds:02d}"

        outcome = self.t("puzzle.attempt_solved" if last.solved else "puzzle.attempt_unsolved")
        self.puzzle_history_text.set(self.t(
            "puzzle.history", count=progress.attempts, best=duration(progress.best_duration_ms),
            outcome=outcome, mistakes=last.mistakes, hints=last.hints_used, time=duration(last.duration_ms),
        ))
        self.puzzle_history_label.grid()

    def _set_puzzle_feedback(self, key: str | None = None, **details) -> None:
        self._puzzle_feedback = (key, details) if key else None
        if key is None:
            self.puzzle_feedback_text.set("")
        else:
            self._render_puzzle_feedback()

    def _render_puzzle_feedback(self) -> None:
        if self._puzzle_feedback is not None:
            key, details = self._puzzle_feedback
            options = dict(details)
            if key == "puzzle.hint_promotion":
                options["piece"] = self.t(options["piece"])
            self.puzzle_feedback_text.set(self.t(key, **options))

    def _puzzle_move(self, move: Move) -> None:
        session = self.puzzle
        if session is None or session.finished:
            return
        before = session.state
        feedback = session.submit(move)
        if feedback.verdict is Verdict.CORRECT:
            self._puzzle_hint_stage = 0
            after_player = session.game.rules.apply(before, move)
            reply = to_san(after_player, feedback.reply, session.game.rules)
            self._set_puzzle_feedback("puzzle.correct", reply=reply)
        elif feedback.verdict is Verdict.SOLVED:
            self._set_puzzle_feedback("puzzle.solved_alternative" if feedback.alternative else "puzzle.solved")
            self._record_puzzle()
        elif feedback.verdict is Verdict.WRONG:
            self._set_puzzle_feedback("puzzle.wrong")
        elif feedback.verdict is Verdict.UNCHECKED:
            self._set_puzzle_feedback("learning.unchecked")
        else:
            self._set_puzzle_feedback("puzzle.illegal")
        if self._chain is not None and feedback.verdict in {Verdict.CORRECT, Verdict.WRONG}:
            self._save_mate_chain()
        self._refresh()

    def _puzzle_hint(self) -> None:
        if self.puzzle is None or self._puzzle_hint_stage >= 2:
            return
        move = self.puzzle.expected_move
        if move is None:
            return
        destination = self._puzzle_hint_stage == 1
        self.puzzle.hint(destination=destination)
        self._puzzle_hint_stage += 1
        if destination:
            key = "puzzle.hint_promotion" if move.promotion is not None else "puzzle.hint_destination"
            detail = {"source": square_name(move.from_square), "target": square_name(move.to_square)}
            if move.promotion is not None:
                detail["piece"] = f"piece.{move.promotion.name.lower()}"
            self._set_puzzle_feedback(key, **detail)
        else:
            self._set_puzzle_feedback("puzzle.hint", square=square_name(move.from_square))
        if self._chain is not None:
            self._save_mate_chain()
        self._refresh()

    def _puzzle_reveal(self) -> None:
        session = self.puzzle
        if session is None or session.finished:
            return
        state = session.state
        sans = []
        for move in session.remaining_solution:
            sans.append(to_san(state, move, session.game.rules))
            state = session.game.rules.apply(state, move)
        session.reveal()
        self._set_puzzle_feedback("puzzle.revealed", line=" ".join(sans))
        self._record_puzzle()
        self._refresh()

    def _invalidate_puzzle_coach(self) -> None:
        self._puzzle_coach_generation += 1
        if self._puzzle_coach_cancel_event is not None:
            self._puzzle_coach_cancel_event.set()
            self._puzzle_coach_cancel_event = None
        if self._puzzle_coach_queue is not None:
            if self._puzzle_coach_job is not None:
                self._puzzle_coach_queue.cancel(self._puzzle_coach_job)
            self._puzzle_coach_queue.cancel_key("puzzle-solution-explanation")
        self._puzzle_coach_job = None
        if hasattr(self, "explain_solution_button"):
            self.explain_solution_button.configure(state=tk.NORMAL)

    def _explain_puzzle_solution(self) -> None:
        session = self.puzzle
        if session is None or not session.finished or self._chain is not None:
            return
        if self._puzzle_coach_job is not None and self._puzzle_coach_job.state in ("queued", "running"):
            return
        from ..ai import PromptTemplateId

        puzzle = session.puzzle
        try:
            position = ChessGame(
                session.game.initial_state,
                rules=session.game.rules,
                adjudicate_forced_capture_draws=False,
            )
            for move in tuple(session.game.moves):
                position.play(move)
            if isinstance(puzzle, Puzzle):
                solution_start = ChessGame(
                    puzzle.initial_state(),
                    rules=session.game.rules,
                    adjudicate_forced_capture_draws=False,
                )
                solution_start.play(puzzle.setup_move)
            else:
                solution_start = puzzle.new_game()
            solution_start_fen = to_fen(solution_start.state)
            solution_san = []
            for move in puzzle.solution:
                solution_san.append(to_san(solution_start.state, move, solution_start.rules))
                solution_start.play(move)
        except (ChessError, ValueError):
            self._set_puzzle_feedback("puzzle.coach_invalid")
            return

        self._invalidate_puzzle_coach()
        generation = self._puzzle_coach_generation
        cancel_event = self._puzzle_coach_cancel_event = threading.Event()
        if self._puzzle_coach_queue is None:
            self._puzzle_coach_queue = background.TaskQueue(self.root, workers=1, max_pending=1, poll_ms=30)
        queue = self._puzzle_coach_queue
        settings = self.settings
        language = self.t.locale
        themes = tuple(puzzle.themes)
        solution_line = tuple(solution_san)
        context_identity = (
            f"puzzle:{puzzle.puzzle_id}:attempt:{self._puzzle_attempt_id}:"
            f"solved:{session.solved}:revealed:{session.revealed}:"
            f"mistakes:{session.mistakes}:hints:{session.hints_used}"
        )
        self.explain_solution_button.configure(state=tk.DISABLED)
        self._set_puzzle_feedback("puzzle.coach_working")

        def work():
            return self._explain_game_position(
                position,
                None,
                settings=settings,
                language=language,
                context_identity=context_identity,
                cancel_event=cancel_event,
                template_id=PromptTemplateId.PUZZLE_SOLUTION,
                puzzle_themes=themes,
                puzzle_start_fen=solution_start_fen,
                puzzle_solution_san=solution_line,
            )

        def done(explanation) -> None:
            if generation != self._puzzle_coach_generation:
                return
            self._puzzle_coach_job = None
            self._puzzle_coach_cancel_event = None
            self.explain_solution_button.configure(state=tk.NORMAL)
            if not explanation.ok:
                self._set_puzzle_feedback("puzzle.coach_error")
                return
            source_key = (
                "coach.inspector.source_model"
                if explanation.source == "model"
                else "coach.inspector.source_deterministic"
            )
            lines = [
                self.t(source_key),
                "",
                self.t("coach.inspector.summary"),
                explanation.summary,
            ]
            if explanation.key_idea:
                lines.extend(("", self.t("coach.inspector.key_idea"), explanation.key_idea))
            if explanation.verified_solution_san:
                lines.extend((
                    "",
                    self.t("puzzle.coach_verified_line"),
                    " ".join(explanation.verified_solution_san),
                ))
            if explanation.knowledge_facts:
                lines.extend(("", self.t("coach.inspector.knowledge"), *explanation.knowledge_facts))
            if explanation.learning_prompt:
                lines.extend(("", self.t("coach.inspector.learning_prompt"), explanation.learning_prompt))
            if explanation.caveats:
                lines.extend(("", self.t("coach.inspector.caveats"), *explanation.caveats))
            self.puzzle_coach_text.set("\n".join(lines))
            self.puzzle_coach_label.grid()
            self._set_puzzle_feedback(f"coach.status.{explanation.status.value}")

        def failed(_error: BaseException) -> None:
            if generation != self._puzzle_coach_generation:
                return
            self._puzzle_coach_job = None
            self._puzzle_coach_cancel_event = None
            self.explain_solution_button.configure(state=tk.NORMAL)
            self._set_puzzle_feedback("puzzle.coach_error")

        self._puzzle_coach_job = queue.submit(
            work,
            on_done=done,
            on_error=failed,
            priority=10,
            key="puzzle-solution-explanation",
        )
        if self._puzzle_coach_job is None:
            self._puzzle_coach_cancel_event = None
            self.explain_solution_button.configure(state=tk.NORMAL)
            self._set_puzzle_feedback("coach.inspector.busy")

    def _record_puzzle(self) -> None:
        session = self.puzzle
        if session is None or self._puzzle_recorded or self.db is None:
            return
        if self._chain is not None:
            if self._chain.current is not None:
                self._chain.finish_current(datetime.now(timezone.utc))
            if self._save_mate_chain():
                self._puzzle_recorded = True
                self._update_puzzle_progress()
                self._update_puzzle_history()
            return
        try:
            if self._puzzle_attempt_finished_at is None:
                self._puzzle_attempt_finished_at = datetime.now(timezone.utc)
            self.db.record_training_attempt(TrainingAttempt(
                self._puzzle_attempt_id, PuzzleKey(self.pack.manifest.pack_id, session.puzzle.puzzle_id),
                self._puzzle_attempt_finished_at, AttemptStatus.SOLVED if session.solved else AttemptStatus.REVEALED,
                session.mistakes, session.hints_used, session.duration_ms, session.puzzle.themes, session.puzzle.rating,
            ))
        except (StorageError, sqlite3.Error):
            self.puzzle_progress_text.set(self.t("puzzle.progress_unavailable"))
            return
        self._puzzle_recorded = True
        self._update_puzzle_progress()
        self._update_puzzle_history()

    def _open_engine_dialog(self) -> None:
        EngineDialog(self)

    def _analyse_position(self) -> None:
        result = self.command_bus.dispatch(CommandId.ANALYSIS_START, self._game_command_context())
        if result.error is not None and result.error.reason_code == "engine-required":
            self.interaction_text.set(self.t("analysis.engine_required"))

    def _approved_analysis_service(self) -> AnalysisService:
        if self.controller.view().bot_status is BotStatus.THINKING:
            raise ValueError(self.t("analysis.bot_busy"))
        config = self._configured_engine(self.settings)
        if config.is_mock:
            raise ValueError(self.t("analysis.engine_required"))
        reference = config.session_reference()
        if self._analysis is None or self._analysis[0] != reference:
            self._analysis = (reference, AnalysisService(
                config, engine_id=reference, engine_version=config.verified_version,
                cache_path=self.layout.analysis_cache if self.layout else None,
            ))
        return self._analysis[1]

    def _analyse_game(
        self, game: ChessGame, mode: AnalysisMode, *, source_game_id: int | None = None,
    ) -> bool:
        if self._analysis_dialog_job is not None:
            return False
        try:
            job = self._approved_analysis_service().start(AnalysisRequest(
                str(uuid4()), to_fen(game.initial_state), tuple(game.moves), mode, multipv=3,
            ))
        except (OSError, RuntimeError, ValueError) as error:
            self.interaction_text.set(self.t("analysis.failed", error=error))
            return False
        save_position = partial(self._save_training_position, job.progress().job_id) if source_game_id is not None else None
        store_report = partial(self._store_analysis_report, source_game_id) if source_game_id is not None else None
        self._analysis_dialog_job = job
        try:
            dialog = AnalysisDialog(
                self.root, self.t, job, self.theme.acetate, save_position, store_report,
                explain_position=self._explain_analysis_result,
            )
            modal_session.wait_modal(self.root, dialog.window)
        finally:
            progress = job.progress()
            self._last_analysis_progress = progress if progress.status is JobStatus.COMPLETED else None
            if progress.status is JobStatus.RUNNING:
                job.cancel()
            self._analysis_dialog_job = None
        return True

    def _store_analysis_report(self, game_id: int, report: AnalysisProgress) -> str:
        if self.db is None:
            return self.t("save.unavailable")
        try:
            self.db.save_analysis_report(game_id, report)
        except (StorageError, sqlite3.Error, ValueError) as error:
            return self.t("analysis.archive_error", error=error)
        return self.t("analysis.archive_saved")

    def _open_analysis_reports(self) -> None:
        if self.db is None:
            return
        try:
            reports = self.db.analysis_reports()
            if not reports:
                self.interaction_text.set(self.t("analysis.archive_empty"))
                return
            selected = self._choose_item(
                self.t("analysis.archive"),
                [self.t("analysis.archive_entry", id=item.source_game_id, date=item.created_utc[:16].replace("T", " "),
                        engine=item.engine_name, count=item.position_count) for item in reports],
                self.t("analysis.archive_open"), searchable=True,
            )
            if selected is None:
                return
            _, report = self.db.load_analysis_report(reports[selected].run_id)
        except (StorageError, sqlite3.Error) as error:
            self.interaction_text.set(self.t("analysis.archive_error", error=error))
            return
        dialog = AnalysisDialog(self.root, self.t, report, self.theme.acetate,
                                partial(self._save_training_position, report.job_id),
                                explain_position=self._explain_analysis_result)
        modal_session.wait_modal(self.root, dialog.window)

    def _explain_analysis_result(self, result: AnalysisResult):
        from ..ai import AIStatus, ExplanationLevel, ValidatedExplanation
        from ..chess import ChessError, ChessGame, parse_fen, to_fen
        try:
            game = ChessGame(parse_fen(result.initial_fen))
            for move in result.history:
                game.play(move)
        except (ChessError, ValueError):
            return ValidatedExplanation(
                ok=False,
                status=AIStatus.ERROR,
                error="The recorded analysis history could not be validated.",
                factual_warnings=("invalid_analysis_history",),
            )
        if to_fen(game.state) != result.fen:
            return ValidatedExplanation(
                ok=False,
                status=AIStatus.ERROR,
                error="The recorded analysis position does not match its move history.",
                factual_warnings=("analysis_position_mismatch",),
            )
        lang = getattr(self.t, "locale", None) or "en"
        return self._explain_game_position(
            game,
            result,
            settings=self.settings,
            language=lang,
            context_identity=f"analysis:{result.initial_fen}:{result.fen}",
            level=ExplanationLevel(self.settings.coach_explanation_level),
        )

    def _explain_game_position(
        self,
        game: ChessGame,
        result: AnalysisResult | None,
        *,
        settings: Settings,
        language: str,
        context_identity: str,
        level=None,
        cancel_event: threading.Event | None = None,
        template_id=None,
        puzzle_themes: tuple[str, ...] = (),
        puzzle_start_fen: str | None = None,
        puzzle_solution_san: tuple[str, ...] = (),
    ):
        from ..ai import (
            AIConfig,
            AIStatus,
            ExplanationLevel,
            LMStudioProvider,
            LocalChessCoach,
            PromptTemplateId,
            TimeoutProfile,
            build_deterministic_explanation,
            explanation_cache_key,
        )
        from ..i18n import Translator

        selected_level = level or ExplanationLevel(settings.coach_explanation_level)
        selected_template = template_id or PromptTemplateId.POSITION_ANALYSIS
        translate = Translator(language)
        config = AIConfig(
            base_url=settings.coach_endpoint,
            model=settings.coach_model,
            enabled=settings.coach_enabled,
            timeout_profile=TimeoutProfile(settings.coach_timeout_profile),
        )
        key = explanation_cache_key(
            game,
            result,
            config,
            template_id=selected_template,
            language=language,
            level=selected_level,
            puzzle_themes=puzzle_themes,
            puzzle_start_fen=puzzle_start_fen,
            puzzle_solution_san=puzzle_solution_san,
            context_identity=context_identity,
        )
        cached = self._coach_cache.get(key)
        if cached is not None:
            return cached
        if not settings.coach_enabled:
            fallback = build_deterministic_explanation(
                game, result, language=language, puzzle_themes=puzzle_themes,
                puzzle_start_fen=puzzle_start_fen,
                puzzle_solution_san=puzzle_solution_san,
            )
            return replace(
                fallback,
                status=AIStatus.DISABLED,
                caveats=fallback.caveats + (
                    translate("coach.fallback.disabled"),
                ),
            )
        if not settings.coach_model:
            failed_status = AIStatus.MODEL_NOT_LOADED
            explanation = None
        else:
            provider_invalid = False
            try:
                provider = LMStudioProvider(config)
            except ValueError:
                failed_status = AIStatus.ERROR
                explanation = None
                provider_invalid = True
            else:
                explanation = LocalChessCoach(provider, config).explain(
                    game,
                    result,
                    template_id=selected_template,
                    puzzle_themes=puzzle_themes,
                    puzzle_start_fen=puzzle_start_fen,
                    puzzle_solution_san=puzzle_solution_san,
                    language=language,
                    level=selected_level,
                    cancel_event=cancel_event,
                )
                failed_status = explanation.status
        if explanation is not None and explanation.ok:
            self._coach_cache.put(key, explanation)
            return explanation
        fallback = build_deterministic_explanation(
            game, result, language=language, puzzle_themes=puzzle_themes,
            puzzle_start_fen=puzzle_start_fen,
            puzzle_solution_san=puzzle_solution_san,
        )
        caveat = translate("coach.fallback.unavailable", status=failed_status.value)
        if not settings.coach_model:
            caveat = translate("coach.fallback.no_model")
        elif provider_invalid:
            caveat = translate("coach.fallback.invalid_endpoint")
        return replace(
            fallback,
            status=failed_status,
            caveats=fallback.caveats + (caveat,),
            factual_warnings=explanation.factual_warnings if explanation is not None else (),
            latency_ms=explanation.latency_ms if explanation is not None else 0,
            error=explanation.error if explanation is not None else None,
        )

    def _save_training_position(self, report_id: str, result: AnalysisResult) -> str:
        if self.db is None:
            return self.t("save.unavailable")
        try:
            self.db.save_analysis_training_candidate(report_id, len(result.history))
        except (StorageError, sqlite3.Error, ValueError) as error:
            return self.t("analysis.failed", error=error)
        return self.t("analysis.position_saved")

    def _open_connected_learning(self) -> None:
        if self.db is None or self._pack_library is None:
            self.interaction_text.set(self.t("save.unavailable"))
            return
        actions = (
            ("learning.create", self._create_personal_exercise),
            ("learning.collection", self._open_personal_collection),
            ("learning.resume", self._choose_learning_chain),
            ("learning.daily", partial(self._create_learning_chain, ChainKind.MIXED)),
            ("learning.review", partial(self._create_learning_chain, ChainKind.REVIEW)),
            ("learning.curated", partial(self._create_learning_chain, ChainKind.CURATED)),
            ("learning.personal_chain", partial(self._create_learning_chain, ChainKind.PERSONAL)),
            ("learning.weakness", partial(self._create_learning_chain, ChainKind.WEAKNESS)),
            ("learning.thematic", partial(self._create_learning_chain, ChainKind.THEMATIC)),
            ("learning.statistics", self._show_learning_statistics),
            ("learning.pause", self._pause_learning_chain),
            ("learning.abort", self._abort_learning_chain),
            ("learning.restart_chain", self._restart_learning_chain),
            ("learning.skip", self._skip_learning_task),
            ("learning.cancel_validation", self._cancel_exercise_validation),
        )
        selected = self._choose_item(self.t("learning.menu"), [self.t(key) for key, _ in actions],
                                     self.t("learning.open"))
        if selected is not None:
            try:
                actions[selected][1]()
            except (StorageError, sqlite3.Error, ValueError, RuntimeError, OSError) as error:
                self.interaction_text.set(self.t("learning.error", error=error))

    def _cancel_exercise_validation(self) -> None:
        self._exercise_generation += 1
        if self._exercise_job is not None:
            self._exercise_job.cancel()
            self._exercise_job = None
        self.interaction_text.set(self.t("learning.cancelled"))

    def _create_personal_exercise(self) -> None:
        candidates = self.db.analysis_training_candidates()
        index = self._choose_item(
            self.t("learning.create"),
            [self.t("analysis.saved_position", game=item.source_game_id, ply=item.ply) for item in candidates],
            self.t("learning.open"), empty=self.t("analysis.no_positions"), searchable=True,
        )
        if index is None:
            return
        goals = tuple(ExerciseGoal)
        choice = self._choose_item(self.t("learning.create"), [self.t(f"learning.goal.{goal.value}") for goal in goals],
                                   self.t("learning.validate"))
        if choice is not None:
            self._validate_personal_exercise(candidates[index], goals[choice])

    def _validate_personal_exercise(self, candidate: AnalysisTrainingCandidate, goal: ExerciseGoal) -> None:
        self._cancel_exercise_validation()
        generation = self._exercise_generation
        panel = self.active_panel
        self.interaction_text.set(self.t("learning.validating"))
        results: SimpleQueue[PersonalExercise | None | str] = SimpleQueue()
        if goal is ExerciseGoal.MATE:
            def prove() -> None:
                try:
                    results.put(candidate.mate_exercise())
                except ValueError as error:
                    results.put(str(error))
            threading.Thread(target=prove, daemon=True, name="mate-exercise").start()
        else:
            config = self._configured_engine(self.settings)
            service = AnalysisService(config, engine_id=config.session_reference(), engine_version=config.verified_version)
            self._exercise_job = service.start(candidate.validation_request(str(uuid4())))

        def poll() -> None:
            if generation != self._exercise_generation:
                return
            if panel != self.active_panel:
                self._cancel_exercise_validation()
                return
            try:
                if goal is not ExerciseGoal.MATE:
                    progress = self._exercise_job.progress()
                    if progress.status.value == "running":
                        self.scope.after(50, poll)
                        return
                    self._exercise_job = None
                    exercise = candidate.engine_exercise(progress, goal)
                else:
                    try:
                        exercise = results.get_nowait()
                    except Empty:
                        self.scope.after(50, poll)
                        return
                    if isinstance(exercise, str):
                        raise ValueError(exercise)
                    if exercise is None:
                        self.db.record_candidate_validation(candidate.candidate_id, validated=False, note="mate-proof-not-found")
                        self.interaction_text.set(self.t("learning.no_proof"))
                        return
                self.db.record_candidate_validation(candidate.candidate_id, validated=True, note=exercise.method.value)
                prompt = self.t("learning.confirm_save", count=len({line[0] for line in exercise.lines}),
                                proof=self.t(f"learning.proof.{exercise.method.value}"))
                if messagebox.askyesno(self.t("learning.collection"), prompt, parent=self.root, default=messagebox.NO):
                    self.db.save_personal_exercise(exercise)
                    self.interaction_text.set(self.t("learning.saved"))
            except ValueError as error:
                try:
                    self.db.record_candidate_validation(candidate.candidate_id, validated=False, note=str(error)[:1024])
                except (StorageError, sqlite3.Error, ValueError) as storage_error:
                    self.interaction_text.set(self.t("learning.error", error=storage_error))
                    return
                self.interaction_text.set(self.t("learning.error", error=error))
            except (StorageError, sqlite3.Error) as error:
                self.interaction_text.set(self.t("learning.error", error=error))

        self.scope.after(50, poll)

    def _exercise_origin(self, exercise: PersonalExercise) -> str:
        if exercise.source is None:
            return f"#{exercise.source_game_id}"
        return self.t(f"learning.source.{exercise.source.kind}")

    def _start_personal_exercise_training(self, exercise: PersonalExercise | str) -> bool:
        if self.db is None or self._pack_library is None:
            self.interaction_text.set(self.t("save.unavailable"))
            return False
        if isinstance(exercise, str):
            entry = next(
                (
                    item for item in self.db.personal_exercises(include_archived=False)
                    if not item.removed and item.exercise.exercise_id == exercise
                ),
                None,
            )
            if entry is None:
                self.interaction_text.set(self.t("learning.exercise_unavailable"))
                return False
            exercise = entry.exercise
        key = PuzzleKey.personal(exercise.exercise_id, exercise.revision)
        chain = TrainingChain(
            f"personal:{exercise.puzzle_id}",
            self.t("learning.collection"),
            self.t(f"learning.goal.{exercise.goal.value}"),
            (key,),
            kind=ChainKind.PERSONAL,
        )
        try:
            saved = next(
                (item for item in self.db.training_chains() if item.chain_id == chain.chain_id),
                None,
            )
            if saved is not None:
                if saved.tasks != chain.tasks:
                    self.interaction_text.set(self.t("learning.exercise_unavailable"))
                    return False
                chain = saved
            else:
                resolver = TrainingCatalog(self.db, self._pack_library)
                self.db.save_training_chain(chain, resolver.resolve(chain.tasks))
            return self._activate_learning_chain(chain)
        except (StorageError, sqlite3.Error, ValueError, RuntimeError) as error:
            self.interaction_text.set(self.t("learning.error", error=error))
            return False

    def _open_personal_collection(self) -> None:
        entries = tuple(entry for entry in self.db.personal_exercises(include_archived=True) if not entry.removed)
        labels = [f"{'★ ' if entry.favorite else ''}{entry.title or self.t(f'learning.goal.{entry.exercise.goal.value}')} "
                  f"· {self._exercise_origin(entry.exercise)} · r{entry.exercise.revision} "
                  f"· {', '.join(entry.exercise.themes)}"
                  f"{' · ' + self.t('learning.archived') if entry.archived else ''}" for entry in entries]

        def change(which: str, index: int | None) -> None:
            if index is None:
                return
            entry = entries[index]
            if which == "removed" and not messagebox.askyesno(
                self.t("learning.collection"), self.t("learning.remove_confirm"), parent=self.root, default=messagebox.NO,
            ):
                return
            values = dict(title=entry.title, note=entry.note, favorite=entry.favorite, archived=entry.archived)
            values[which] = not values.get(which, False)
            self.db.update_personal_exercise(entry.exercise.exercise_id, **values)
            self.interaction_text.set(self.t("learning.saved"))

        def edit(index: int | None) -> None:
            if index is None:
                return
            entry = entries[index]
            details = ask_exercise_details(self.root, self.t, self.theme, title=entry.title, note=entry.note)
            if details is None:
                return
            title, note = details
            self.db.edit_personal_exercise_details(
                entry.exercise.exercise_id, title=title, note=note,
                expected_title=entry.title, expected_note=entry.note,
            )
            self.interaction_text.set(self.t("learning.saved"))

        def revalidate(index: int | None) -> None:
            if index is not None:
                entry = entries[index]
                if entry.exercise.source is not None:
                    if entry.exercise.goal is ExerciseGoal.MATE:
                        self._create_position_mate(
                            PositionPath(entry.exercise.initial_fen, entry.exercise.history), entry.exercise.source,
                        )
                else:
                    candidate = next(item for item in self.db.analysis_training_candidates()
                                     if item.candidate_id == entry.exercise.candidate_id)
                    self._validate_personal_exercise(candidate, entry.exercise.goal)

        def add_to_chain(index: int | None) -> None:
            if index is None or entries[index].archived:
                return
            exercise = entries[index].exercise
            key = PuzzleKey.personal(exercise.exercise_id, exercise.revision)
            chains = tuple(item for item in self.db.training_chains() if key not in item.tasks and len(item.tasks) < 100)
            target = self._choose_item(self.t("learning.add_to_chain"), [item.name_key for item in chains],
                                       self.t("learning.open"), empty=self.t("learning.empty"))
            if target is None:
                return
            old = chains[target]
            chain = replace(
                old, chain_id=str(uuid4()), tasks=(*old.tasks, key), revision=old.revision + 1,
                name_key=self.t("learning.chain_revision", name=old.name_key, revision=old.revision + 1),
                kind=ChainKind.MIXED if old.kind is ChainKind.CURATED else old.kind,
                reasons=(*old.reasons, "personal") if old.reasons else (),
            )
            catalog = TrainingCatalog(self.db, self._pack_library).resolve(chain.tasks)
            self.db.save_training_chain(chain, catalog)
            self.interaction_text.set(self.t("learning.saved"))

        chosen = self._choose_item(self.t("learning.collection"), labels, self.t("learning.open"),
                                   empty=self.t("learning.empty"), searchable=True, actions=(
                                       (self.t("learning.edit"), edit, True),
                                       (self.t("learning.favorite"), partial(change, "favorite"), True),
                                       (self.t("learning.archive"), partial(change, "archived"), True),
                                       (self.t("learning.remove"), partial(change, "removed"), True),
                                       (self.t("learning.validate"), revalidate, True),
                                       (self.t("learning.add_to_chain"), add_to_chain, True),
                                   ))
        if chosen is None or entries[chosen].archived:
            return
        self._start_personal_exercise_training(entries[chosen].exercise)

    def _choose_learning_chain(self) -> None:
        chains = self.db.training_chains()
        completed = self.db.completed_training_chains()

        def chain_label(chain: TrainingChain) -> str:
            elig = self.db.chain_eligibility(chain.chain_id)
            if elig.status == "blocked":
                badge = self.t("learning.locked", missing=", ".join(elig.missing_prerequisites))
            elif chain.chain_id in completed:
                badge = self.t("learning.completed_badge")
            else:
                badge = self.t("learning.ready")
            return f"{chain.name_key} · {badge}"

        def set_prereq(index: int | None) -> None:
            if index is None:
                return
            target = chains[index]
            others = tuple(c for c in chains if c.chain_id != target.chain_id)
            if not others:
                return
            picked = self._choose_item(
                self.t("learning.set_prerequisite"),
                [c.name_key for c in others],
                self.t("learning.open"),
                empty=self.t("learning.empty"),
            )
            if picked is None:
                return
            prereq_id = others[picked].chain_id
            updated = replace(target, prerequisites=tuple(dict.fromkeys((*target.prerequisites, prereq_id))))
            resolver = TrainingCatalog(self.db, self._pack_library)
            self.db.save_training_chain(updated, resolver.resolve(updated.tasks))
            self.interaction_text.set(self.t("learning.saved"))

        def abort_selected(index: int | None) -> None:
            if index is None:
                return
            target = chains[index]
            self._abort_chain_by_id(target.chain_id)

        def restart_selected(index: int | None) -> None:
            if index is None:
                return
            self._restart_chain_by_id(chains[index])

        selected = self._choose_item(
            self.t("learning.resume"),
            [chain_label(chain) for chain in chains],
            self.t("learning.open"),
            empty=self.t("learning.empty"),
            actions=(
                (self.t("learning.set_prerequisite"), set_prereq, True),
                (self.t("learning.abort"), abort_selected, True),
                (self.t("learning.restart_chain"), restart_selected, True),
            ),
        )
        if selected is not None:
            self._activate_learning_chain(chains[selected])

    def _create_learning_chain(self, kind: ChainKind) -> None:
        resolver = TrainingCatalog(self.db, self._pack_library)
        theme_index = combobox_index(self.puzzle_theme_filter)
        theme = self._puzzle_themes[theme_index - 1] if theme_index > 0 else None
        rating_index = combobox_index(self.puzzle_rating_filter)
        minimum, maximum = PUZZLE_RATING_RANGES[rating_index - 1] if rating_index > 0 else (0, None)
        now = datetime.now(timezone.utc)
        if kind is ChainKind.THEMATIC and theme is None:
            labels = [self.t.puzzle_theme_label(item) for item in self._puzzle_themes]
            selection = self._choose_item(self.t("learning.thematic"), labels, self.t("learning.open"),
                                          empty=self.t("learning.empty"))
            if selection is None:
                return
            theme = self._puzzle_themes[selection]
        pack_ids = () if kind is ChainKind.PERSONAL else (self.pack.manifest.pack_id,)
        queue = adaptive_queue(
            resolver, as_of=now, pack_ids=pack_ids, include_personal=kind is not ChainKind.CURATED,
            theme=theme, minimum_rating=minimum, maximum_rating=maximum,
            review_only=kind is ChainKind.REVIEW, weakness_only=kind is ChainKind.WEAKNESS,
        )
        if not queue.items:
            self.interaction_text.set(self.t("learning.empty"))
            return
        labels = {
            ChainKind.MIXED: "learning.daily", ChainKind.REVIEW: "learning.review",
            ChainKind.PERSONAL: "learning.personal_chain", ChainKind.CURATED: "learning.curated",
            ChainKind.WEAKNESS: "learning.weakness", ChainKind.THEMATIC: "learning.thematic",
        }
        label = self.t(labels[kind])
        chain = TrainingChain(
            str(uuid4()), f"{label} · {now.astimezone():%Y-%m-%d %H:%M}", label,
            tuple(item.key for item in queue.items), (theme,) if theme else (),
            kind=kind,
            selected_at=queue.as_of, seed=queue.seed, reasons=tuple(item.reason for item in queue.items),
        )
        self.db.save_training_chain(chain, resolver.resolve(chain.tasks))
        self._activate_learning_chain(chain)

    def _activate_learning_chain(self, chain: TrainingChain) -> bool:
        if self._pack_loading or (self._chain is not None and not self._save_mate_chain()):
            return False
        elig = self.db.chain_eligibility(chain.chain_id)
        if elig.status == "blocked":
            self.interaction_text.set(self.t("learning.locked", missing=", ".join(elig.missing_prerequisites)))
            return False
        resolver = TrainingCatalog(self.db, self._pack_library)
        tasks = resolver.resolve(chain.tasks)
        saved = self.db.load_training_checkpoint(chain.chain_id)
        completed = self.db.completed_training_chains()
        if saved is None:
            run = chain.open(tasks, completed_chains=completed)
            revision, hint_stage = 0, 0
        else:
            checkpoint, revision, hint_stage = saved
            run = chain.resume(tasks, checkpoint, completed_chains=completed)
            if run.exhausted:
                if not messagebox.askyesno(chain.name_key, self.t("training.chain.restart"),
                                           parent=self.root, default=messagebox.NO):
                    return False
                run = chain.open(tasks, completed_chains=completed)
                hint_stage = 0
        if run.current is None:
            run.start_next(datetime.now(timezone.utc))
            hint_stage = 0
        revision = self.db.save_training_checkpoint(run.checkpoint(), expected_revision=revision,
                                                    hint_stage=hint_stage, catalog=tasks)
        self._display_learning_chain(chain, run, revision, hint_stage)
        return True

    def _display_learning_chain(
        self, chain: TrainingChain, run: TrainingSession, revision: int, hint_stage: int,
    ) -> None:
        if self._desktop.current != "board":
            self.show_board()
        self._chain = run
        self._chain_revision = revision
        self._puzzle_selection = tuple(task.puzzle for task in run.tasks)
        self.puzzle = run.current
        self.puzzle_index = len(run.attempts)
        self._puzzle_hint_stage = hint_stage
        self._puzzle_recorded = False
        self._puzzle_feedback = None
        self.puzzle_feedback_text.set(chain.goal_key)
        self.board.set_orientation("white" if self.puzzle.player_color is Color.WHITE else "black")
        self.tab_rail.set_active("puzzles")
        self._set_chain_filters()
        self._update_puzzle_history()
        self._refresh()

    def _pause_learning_chain(self) -> None:
        if self._chain is not None and self._save_mate_chain():
            self._leave_mate_chain()
            self._start_puzzle(0)
            self.interaction_text.set(self.t("learning.paused"))

    def _abort_chain_by_id(self, chain_id: str, *, confirm: bool = True,
                           expected: tuple[int, str | None] | None = None) -> bool:
        if self.db is None:
            return False
        saved = self.db.load_training_checkpoint(chain_id)
        if saved is None:
            return False
        checkpoint, revision, _ = saved
        if expected is not None and expected != (revision, checkpoint.session_id):
            raise SessionConflict("Training session changed before abort.")
        if confirm and not messagebox.askyesno(
            self.t("learning.abort"), self.t("learning.abort_confirm"), parent=self.root, default=messagebox.NO,
        ):
            return False
        self.db.abort_training_session(
            chain_id,
            expected_revision=revision,
            session_id=checkpoint.session_id,
            aborted_at=datetime.now(timezone.utc),
        )
        if self._chain is not None and self._chain.checkpoint().chain_id == chain_id:
            self._leave_mate_chain()
            self._start_puzzle(0)
        self.interaction_text.set(self.t("learning.aborted"))
        return True

    def _run_chain_action(self, command: CommandId) -> None:
        if self._chain is None:
            return
        identity = self._chain.checkpoint().chain_id
        request_id = str(uuid4())
        result = self.command_bus.dispatch(command, CommandContext(entity_id=identity, request_id=request_id))
        prompt = result.confirmation
        if prompt is not None:
            if not messagebox.askyesno(
                self.t("learning.menu"), self.t(prompt.message_key), parent=self.root, default=messagebox.NO,
            ):
                return
            result = self.command_bus.dispatch(command, CommandContext(
                entity_id=prompt.target_id, expected_revision=prompt.target_revision,
                session_id=prompt.target_session_id, request_id=request_id, confirmed=True,
            ))
        if result.status is not CommandStatus.OK and result.error is not None:
            self.interaction_text.set(self.t("learning.error", error=result.error.detail or self.t(result.error.message_key)))

    def _abort_learning_chain(self) -> None:
        self._run_chain_action(CommandId.LEARNING_ABORT_CHAIN)

    def _restart_chain_by_id(self, chain: TrainingChain, *, confirm: bool = True,
                             expected: tuple[int, str | None] | None = None) -> bool:
        if self.db is None or self.db.chain_eligibility(chain.chain_id).status != "eligible" or self._pack_loading:
            return False
        saved = self.db.load_training_checkpoint(chain.chain_id)
        observed = (saved[1], saved[0].session_id) if saved is not None else (0, None)
        if expected is not None and expected != observed:
            raise SessionConflict("Training session changed before restart.")
        if saved is not None and confirm and not messagebox.askyesno(
            chain.name_key, self.t("training.chain.restart"), parent=self.root, default=messagebox.NO,
        ):
            return False
        if (self._chain is not None and self._chain.checkpoint().chain_id != chain.chain_id
                and not self._save_mate_chain()):
            return False
        tasks = TrainingCatalog(self.db, self._pack_library).resolve(chain.tasks)
        run = chain.open(tasks, completed_chains=self.db.completed_training_chains())
        now = datetime.now(timezone.utc)
        run.start_next(now)
        replacement = run.checkpoint()
        if saved is None:
            revision = self.db.save_training_checkpoint(replacement, expected_revision=0, hint_stage=0, catalog=tasks)
        else:
            revision = self.db.abort_training_session(
                chain.chain_id, expected_revision=saved[1], session_id=saved[0].session_id, aborted_at=now,
                replacement=replacement, catalog=tasks,
            )
        self._display_learning_chain(chain, run, revision, 0)
        return True

    def _restart_learning_chain(self) -> None:
        self._run_chain_action(CommandId.LEARNING_RESTART_CHAIN)

    def _skip_learning_task(self) -> None:
        if self._chain is None or self._chain.current is None or self._chain.current.finished:
            return
        if not messagebox.askyesno(self.t("learning.skip"), self.t("learning.skip_confirm"),
                                   parent=self.root, default=messagebox.NO):
            return
        self._chain.finish_current(datetime.now(timezone.utc), unfinished=AttemptStatus.SKIPPED)
        if not self._save_mate_chain():
            return
        if self._chain.exhausted:
            self._pause_learning_chain()
            return
        self.puzzle_index = len(self._chain.attempts)
        self.puzzle, _ = self._chain.start_next(datetime.now(timezone.utc))
        self._puzzle_recorded = False
        self._puzzle_hint_stage = 0
        self._set_puzzle_feedback()
        self.board.set_orientation("white" if self.puzzle.player_color is Color.WHITE else "black")
        self._save_mate_chain()
        self._update_puzzle_history()
        self._refresh()

    def _show_learning_statistics(self) -> None:
        history = self.db.training_attempts()
        report = learning_statistics(history)
        now = datetime.now().astimezone()
        review = review_summary(history, now=now)
        outcomes = self.db.training_session_outcomes()
        chain_summary = summarize_chain_outcomes(outcomes)
        data = report.overall
        labels = [
            self.t("learning.stats_line", tasks=data.tasks, clean=data.clean, graded=data.graded,
                   due=len(review.now), unknown=report.unknown_theme_history),
            self.t("learning.outcomes_summary", passed=chain_summary.completed_passed,
                   not_passed=chain_summary.completed_not_passed, aborted=chain_summary.aborted),
        ]
        for item in weakness_profile(report):
            labels.append(self.t("learning.theme_line", theme=self.t.puzzle_theme_label(item.theme), tasks=item.tasks,
                                 priority=self.t(f"learning.priority.{item.priority}")))
        for cw in cohort_weakness_profile(history):
            labels.append(self.t(
                "learning.cohort_line",
                source=cw.cohort.source.value,
                band=cw.cohort.rating_band,
                theme=self.t.puzzle_theme_label(cw.theme),
                tasks=cw.tasks,
                priority=self.t(f"learning.priority.{cw.priority}"),
            ))
        rating_index = combobox_index(self.puzzle_rating_filter)
        lower, upper = PUZZLE_RATING_RANGES[rating_index - 1] if rating_index > 0 else (0, None)
        advice = difficulty_advice(history, minimum_rating=lower, maximum_rating=upper)
        if advice.direction != "insufficient-data":
            labels.append(self.t(f"learning.difficulty.{advice.direction}", tasks=advice.first_tasks))
        self._choose_item(
            self.t("learning.statistics"), labels, self.t("learning.open"),
            actions=(
                *(
                    (self.t("learning.compare", days=days),
                     lambda _index, days=days: self._show_learning_periods(history, now, days, outcomes=outcomes), False)
                    for days in (7, 30, 90)
                ),
                (self.t("learning.custom_period"),
                 lambda _index: self._show_custom_learning_period(history, now, outcomes=outcomes), False),
            ),
        )

    def _show_learning_periods(
        self,
        history: tuple[TrainingAttempt, ...],
        now: datetime,
        days: int,
        *,
        outcomes=(),
        learning_filter: LearningFilter | None = None,
    ) -> None:
        now_utc = now.astimezone(timezone.utc)
        end = datetime(now_utc.year, now_utc.month, now_utc.day, tzinfo=timezone.utc)
        start = end - timedelta(days=days)
        prev_start = start - timedelta(days=days)
        ext = compare_custom_periods(
            history,
            previous_start=prev_start,
            current_start=start,
            current_end=end,
            learning_filter=learning_filter,
            outcomes=outcomes,
        )

        def rate(value: float | None) -> str:
            return "–" if value is None else f"{value:.0%}"

        labels = [
            self.t("learning.period_line", start=period.start.isoformat(), end=period.end_exclusive.isoformat(),
                   activity=period.activity, graded=period.performance.graded, tasks=period.performance.tasks,
                   first=rate(period.performance.first_clean_rate), repeat=rate(period.performance.repeat_clean_rate))
            for period in (ext.previous, ext.current)
        ]
        if outcomes:
            labels.append(self.t(
                "learning.outcomes_summary",
                passed=ext.current_chains.completed_passed,
                not_passed=ext.current_chains.completed_not_passed,
                aborted=ext.current_chains.aborted,
            ))
        labels.extend(
            self.t("learning.history_line", date=point.day.isoformat(),
                   clean=point.performance.clean, graded=point.performance.graded)
            for point in ext.daily if point.performance.graded
        )
        self._choose_item(self.t("learning.compare", days=days), labels, self.t("learning.open"), searchable=True)

    def _show_custom_learning_period(
        self,
        history: tuple[TrainingAttempt, ...],
        now: datetime,
        *,
        outcomes=(),
    ) -> None:
        days_raw = simpledialog.askinteger(self.t("learning.custom_period"), self.t("learning.custom_days"), parent=self.root, initialvalue=14, minvalue=1, maxvalue=365)
        if days_raw is None:
            return
        sources = (None, PuzzleSource.PERSONAL, PuzzleSource.CATALOG)
        src_idx = self._choose_item(
            self.t("learning.custom_period"),
            ["all", PuzzleSource.PERSONAL.value, PuzzleSource.CATALOG.value],
            self.t("learning.open"),
        )
        if src_idx is None:
            return
        self._show_learning_periods(
            history, now, days_raw, outcomes=outcomes,
            learning_filter=LearningFilter(source=sources[src_idx]),
        )

    def _open_training_positions(self) -> None:
        if self.db is None:
            return
        try:
            positions = (*self.db.analysis_training_candidates(), *self.db.training_candidates())
        except (StorageError, sqlite3.Error) as error:
            self.interaction_text.set(self.t("library.error", error=error))
            return
        selected = self._choose_item(
            self.t("analysis.training_positions"),
            [self.t("analysis.saved_position", game=item.source_game_id, ply=item.ply) for item in positions],
            self.t("library.new_from_position"), empty=self.t("analysis.no_positions"), searchable=True,
        )
        if selected is not None:
            item = positions[selected]
            if self._play_from_position(item.fen) and isinstance(item, AnalysisTrainingCandidate):
                try:
                    self.db.update_candidate_practice(item.candidate_id)
                except (StorageError, sqlite3.Error, ValueError) as error:
                    self.interaction_text.set(self.t("learning.error", error=error))

    def _play_from_position(self, fen: str) -> bool:
        if self._has_game_to_replace() and not messagebox.askyesno(
            self.t("position.play"), self.t("position.replace"), parent=self.root, default=messagebox.NO,
        ):
            return False
        self._game_headers.clear()
        self._session_blocked = False
        self.mode_var.set("human-vs-human")
        if self.active_panel == "puzzles":
            self.tab_rail.set_active("play")
        self.controller.load_game(ChessGame(parse_fen(fen)))
        return True

    def _open_saved_replay(self, saved: SavedGame) -> None:
        if saved.session_snapshot is not None:
            self._open_replay(saved.to_game(), clock=saved.session_snapshot.clock)
        else:
            self._open_replay(saved.to_game(), clock_annotations=saved.clock_annotations)

    def _open_replay(
        self, game: ChessGame, *, clock: ClockTimeline | None = None, clock_annotations: tuple[int | None, ...] = (),
    ) -> None:
        replay_artwork = self.board._artwork
        if replay_artwork is None and self.board.board_design == "marble":
            replay_artwork = self.board._ensure_marble_2d_artwork()
        dialog = ReplayDialog(
            self.root, game, self.t, replay_artwork, self.board.renderer, self.orientation, theme=self.theme, clock=clock,
            clock_annotations=clock_annotations,
        )
        modal_session.wait_modal(self.root, dialog)

    def _open_text_board(self) -> None:
        dialog = TextBoardDialog(self.root, self.t, self._play_move, theme=self.theme)
        self._text_board = dialog
        try:
            self._refresh()
            modal_session.wait_modal(self.root, dialog)
        finally:
            self._text_board = None

    # ----- rendering ------------------------------------------------------
    def _side(self, color: Color) -> str:
        return self.t("side.white" if color is Color.WHITE else "side.black")

    def _on_view(self, _view: GameView) -> None:
        if not self._closed:
            self._refresh()
            self._autosave_session(_view)

    def _poll(self) -> None:
        if self._closed:
            return
        self.controller.poll()
        self._update_clock_label()
        self._poll_job = self.scope.after(POLL_MS, self._poll)

    def _update_clock_label(self) -> None:
        reading = self.controller.clock_reading()
        if reading is None:
            if self.clock_text.get():
                self.clock_text.set("")
                self.clock_label.grid_remove()
            return

        def format_time(color: Color) -> str:
            seconds = (reading.remaining_ns(color) + 999_999_999) // 1_000_000_000
            minutes, seconds = divmod(seconds, 60)
            return f"{minutes}:{seconds:02d}"

        display = self.t("clock.reading", white=format_time(Color.WHITE), black=format_time(Color.BLACK))
        if self.clock_text.get() != display:
            self.clock_text.set(display)
            self.clock_label.grid()

    def _refresh(self) -> None:
        if self.active_panel == "puzzles":
            self._refresh_puzzle()
        else:
            self._refresh_game(self.controller.view())
        self.refresh_sidebar_rail()

    def _refresh_puzzle(self) -> None:
        session = self.puzzle
        self._set_board_mode(self.t("header.mode.puzzle", pack=self.pack.manifest.pack_id.upper()))
        next_allowed = session is not None and (self._chain is None or session.finished)
        self.next_puzzle_button.configure(state=tk.NORMAL if next_allowed else tk.DISABLED)
        self.retry_puzzle_button.configure(state=tk.NORMAL if session is not None and self._chain is None else tk.DISABLED)
        self.puzzle_atlas.update_route(self._puzzle_selection, self.puzzle_index, session, self._solved_puzzle_ids)
        if session is None:
            self.atlas_section.grid_remove()
            self.panel_text.set(self.t("puzzle.no_matches"))
            self.puzzle_title_text.set("")
            self.puzzle_meta_text.set("")
            self.board.set_position(None, (), None, False)
            if self._text_board is not None:
                self._text_board.show_position(None, (), self.panel_text.get())
            self.hint_button.configure(state=tk.DISABLED)
            self.solution_button.configure(state=tk.DISABLED)
            self.explain_solution_button.configure(state=tk.DISABLED)
            return
        self.atlas_section.grid()
        key = "training.chain.progress" if self._chain is not None else "puzzle.title"
        self.panel_text.set(self.t(key, index=self.puzzle_index + 1, count=len(self._puzzle_selection)))
        self.puzzle_title_text.set(self.t("puzzle.prompt", side=self._side(session.player_color)))
        theme_labels = [self.t.puzzle_theme_label(theme) for theme in session.puzzle.themes[:3]]
        if isinstance(session.puzzle, PersonalExercise):
            proof = self.t(f"learning.proof.{session.puzzle.method.value}")
            goal = self.t(f"learning.goal.{session.puzzle.goal.value}")
            self.puzzle_meta_text.set(self.t("learning.personal_meta", goal=goal, proof=proof))
        else:
            self.puzzle_meta_text.set(self.t("puzzle.meta", id=session.puzzle.puzzle_id, rating=session.puzzle.rating,
                                             themes=", ".join(theme_labels)))
        chain_view = self._chain.view() if self._chain is not None else None
        legal = chain_view.legal_moves if chain_view is not None and chain_view.task else session.legal_moves()
        self.board.set_position(session.state, legal, session.last_move, session.game.rules.is_in_check(session.state))
        self._sync_material_bars(session.game.captured_material())
        move = session.expected_move
        if move is not None and self._puzzle_hint_stage:
            self.board.set_hint(move.to_square if self._puzzle_hint_stage == 2 else move.from_square)
        if self._text_board is not None:
            self._text_board.show_position(session.state, legal, self.puzzle_title_text.get(),
                                           self.puzzle_feedback_text.get())
        state = tk.DISABLED if session.finished else tk.NORMAL
        hint_label = self.t("puzzle.hint_target_button" if self._puzzle_hint_stage else "button.hint")
        self.hint_button.configure(text=hint_label, state=state if self._puzzle_hint_stage < 2 else tk.DISABLED)
        self.solution_button.configure(state=state)
        can_explain_solution = session.finished and self._chain is None
        self.explain_solution_button.configure(state=tk.NORMAL if can_explain_solution else tk.DISABLED)

    def _refresh_game(self, view: GameView) -> None:
        t = self.t
        self.board.set_position(view.state, view.legal_moves, view.last_move, view.outcome.in_check)
        self._sync_material_bars(view.captured_material)
        self.panel_text.set(self._status_label(view))
        bot = view.bot_name or ""
        if view.setup.mode is PlayMode.HUMAN_VS_BOT:
            key = "header.mode.bot_black" if view.setup.bot_color is Color.WHITE else "header.mode.bot_white"
            self._set_board_mode(t(key, bot=bot.upper()))
        else:
            self._set_board_mode(t("header.mode.human"))
        if view.bot_status is BotStatus.NONE:
            self.bot_text.set(t("bot.none"))
        elif view.bot_status is BotStatus.THINKING:
            self.bot_text.set(t("bot.thinking", bot=bot))
        elif view.bot_status is BotStatus.ERROR:
            self.bot_text.set(t("bot.error", error=view.bot_error))
        else:
            notice = f"\n{t('bot.mock_notice')}" if view.bot_is_mock else ""
            self.bot_text.set(t("bot.idle", bot=bot) + notice)
        if self._text_board is not None:
            feedback = ""
            if view.bot_status in (BotStatus.THINKING, BotStatus.ERROR):
                feedback = self.bot_text.get()
            elif view.san_moves:
                feedback = t("text_board.last", move=view.san_moves[-1])
            self._text_board.show_position(view.state, view.legal_moves, self.panel_text.get(), feedback)
        self.retry_bot_button.configure(state=tk.NORMAL if view.bot_status is BotStatus.ERROR else tk.DISABLED)
        if not self.game.moves and view.can_redo:
            action_state = t("action.redo_only")
        elif not view.can_undo:
            action_state = t("action.undo_unavailable")
        elif not view.can_redo:
            action_state = t("action.redo_unavailable")
        else:
            action_state = ""
        self.action_state_text.set(action_state)
        self._update_clock_label()
        self._update_move_list(view.san_moves)
        self.replay_button.configure(state=tk.NORMAL if view.san_moves else tk.DISABLED)
        self.undo_button.configure(state=tk.NORMAL if view.can_undo else tk.DISABLED)
        self.redo_button.configure(state=tk.NORMAL if view.can_redo else tk.DISABLED)
        can_claim = view.human_to_move and bool(self.game.draw_claim_options())
        self.claim_button.configure(state=tk.NORMAL if can_claim else tk.DISABLED)
        active = view.outcome.status is GameStatus.ACTIVE
        self.resign_button.configure(state=tk.NORMAL if active and view.flagged is None and self.game.moves else tk.DISABLED)
        can_save = self.db is not None and (self.game.moves or not active)
        self.save_button.configure(state=tk.NORMAL if can_save else tk.DISABLED)
        self.library_button.configure(state=tk.NORMAL if self.db is not None else tk.DISABLED)

    def _status_label(self, view: GameView) -> str:
        t = self.t
        status, winner = view.outcome.status, view.outcome.winner
        if status is GameStatus.ACTIVE:
            if view.flagged is not None:
                return t("clock.flagged", side=self._side(view.flagged))
            if view.clock is not None and not view.clock_running:
                return t("clock.paused")
            key = "status.check_to_move" if view.outcome.in_check else "status.to_move"
            return t(key, side=self._side(view.state.turn))
        if status is GameStatus.CHECKMATE and winner:
            return t("status.checkmate", side=self._side(winner))
        if status is GameStatus.RESIGNED:
            return t("status.resigned", side=self._side(winner)) if winner else t("status.resigned_draw")
        if status is GameStatus.DRAW_CLAIMED and view.outcome.claimed_draw:
            reason = t(f"claim.{view.outcome.claimed_draw.name.lower()}")
            if view.outcome.declared_move is not None:
                reason = t("claim.by_move", rule=reason, move=to_san(view.state, view.outcome.declared_move))
            return t("status.claimed_reason", reason=reason)
        if status is GameStatus.RECORDED_RESULT:
            if view.flagged is not None or self._game_headers.get("Termination") == "time forfeit":
                return t("clock.timeout_win", side=self._side(winner)) if winner else t("clock.timeout_draw")
            return t("status.recorded_win", side=self._side(winner)) if winner else t("status.recorded_draw")
        return t({
            GameStatus.STALEMATE: "status.stalemate",
            GameStatus.DRAW_INSUFFICIENT_MATERIAL: "status.insufficient",
            GameStatus.DRAW_DEAD_POSITION: "status.dead_position",
            GameStatus.DRAW_FIVEFOLD_REPETITION: "status.fivefold",
            GameStatus.DRAW_SEVENTY_FIVE_MOVE: "status.seventyfive",
            GameStatus.DRAW_CLAIMED: "status.claimed",
            GameStatus.DRAW_AGREED: "draw.agreed",
        }.get(status, "status.finished"))

    def _update_move_list(self, san_moves: Sequence[str]) -> None:
        offset = 1 if self.game.initial_state.turn is Color.BLACK else 0
        padded = [""] * offset + list(san_moves)
        rows = []
        first = self.game.initial_state.fullmove_number
        for index in range(0, len(padded), 2):
            white = padded[index] or "…"
            black = padded[index + 1] if index + 1 < len(padded) else ""
            rows.append(f"{first + index // 2:>3}. {white:<8} {black}")
        self.move_list.delete(0, tk.END)
        for row in rows:
            self.move_list.insert(tk.END, row)
        if rows:
            self.empty_moves_label.grid_remove()
            self.move_list_frame.grid()
            self.move_list.selection_clear(0, tk.END)
            self.move_list.selection_set(len(rows) - 1)
            self.move_list.see(len(rows) - 1)
        else:
            self.move_list_frame.grid_remove()
            self.empty_moves_label.grid()

    def _on_selection_changed(self, message: str) -> None:
        held, self._held_notice = getattr(self, "_held_notice", None), None
        if held is not None and self.interaction_text.get() == held:
            self._board_feedback = message
            return
        if message or self.interaction_text.get() == self._board_feedback:
            self.interaction_text.set(message)
        self._board_feedback = message

    # ----- lifecycle --------------------------------------------------------
    def close(self) -> None:
        if self._closed:
            return
        if self._chain is not None and self.db is not None and not self._save_mate_chain():
            self.show_board()
            return
        self.controller.pause_for_close()
        saved = self._autosave_session(self.controller.view(), phase=SessionPhase.INTERRUPTED)
        if self._session_conflict:
            if not self._confirm_conflict_departure():
                return
        elif not saved:
            self.show_board()
            return
        self._closed = True
        self.request_shutdown()
        if not self._finish_close(timeout=0.015):
            self.root.withdraw()
            self.scope.after(5000, self._report_pending_shutdown)

    def _report_pending_shutdown(self) -> None:
        logging.getLogger(__name__).warning("Waiting for background workers before releasing the profile")

    def _finish_close(self, *, timeout: float = 0.0) -> bool:
        if not self._stop_background_tasks(timeout=timeout):
            self.scope.after(25, self._finish_close)
            return False
        if self._host is not None:
            failures = self._host.shutdown()
            for _step, error in failures:
                self.root.report_callback_exception(type(error), error, error.__traceback__)
        else:
            self._release_resources()
            try:
                self.root.destroy()
            except tk.TclError:
                pass
        return True

    def request_shutdown(self) -> None:
        """Signal cooperative cancellation for background provisioning and close cleanly."""
        self._shutdown_requested.set()
        if self._provisioning_cancel_event is not None:
            self._provisioning_cancel_event.set()
        if self._pack_cancel_event is not None:
            self._pack_cancel_event.set()
        if self._puzzle_coach_cancel_event is not None:
            self._puzzle_coach_cancel_event.set()

    def _start_shutdown_signal_poll(self) -> None:
        def poll() -> None:
            self._shutdown_poll_job = None
            if self._closed or self.scope.closed:
                return
            if self._shutdown_requested.is_set():
                self.close()
                return
            self._shutdown_poll_job = self.scope.after(150, poll)

        if self._shutdown_poll_job is None and not self.scope.closed:
            self._shutdown_poll_job = self.scope.after(150, poll)

    def _study_tasks(self) -> background.TaskQueue:
        if self._study_queue is None:
            self._study_queue = background.TaskQueue(self.root, workers=1, max_pending=8, poll_ms=15)
        return self._study_queue

    def _stop_background_tasks(self, *, timeout: float = 0.0) -> bool:
        # Signal every queue before waiting for any worker. The UI close path
        # retries through AfterScope, while launch can wait after mainloop exits.
        pending = [
            queue for queue in (self._pack_queue, self._provisioning_queue, self._puzzle_coach_queue, self._study_queue)
            if queue is not None and not queue.close()
        ]
        if timeout <= 0:
            return not pending
        deadline = time.monotonic() + timeout
        return all(queue.close(wait=True, timeout=max(0.0, deadline - time.monotonic())) for queue in pending)

    def _release_resources(self) -> None:
        if self._resources_released:
            return
        if not self._stop_background_tasks():
            raise RuntimeError("Cannot release resources while background workers are active")
        self._exercise_generation += 1
        if self._shutdown_poll_job is not None:
            self.scope.cancel(self._shutdown_poll_job)
            self._shutdown_poll_job = None
        if self._exercise_job is not None:
            self._exercise_job.cancel()
        if self._analysis_dialog_job is not None:
            self._analysis_dialog_job.cancel()
        unsubscribe = getattr(self, "_unsubscribe_view", None)
        if unsubscribe is not None:
            unsubscribe()
            del self._unsubscribe_view
        self.transitions.close()
        self.scope.close()
        self._poll_job = None
        self.controller.shutdown()
        if self.db is not None:
            self.db.close()
        if self._profile_lock is not None:
            self._profile_lock.close()
        self._resources_released = True
        try:
            flush_legacy_ttk_events(self.root)
        except tk.TclError:
            pass


def _probe_connection(registry: EngineRegistry, engine_id: str, results: SimpleQueue[tuple[str, int] | str]) -> None:
    try:
        result = registry.probe(engine_id)
        if result.status is EngineAvailability.READY:
            results.put((result.advertised_name or "UCI", len(result.options)))
        else:
            results.put(result.error or result.status.value)
    except (UCIEngineError, ValueError) as error:
        results.put(str(error))


class EngineDialog:
    """Configure a locally installed UCI engine; tests run on a worker thread."""

    def __init__(self, app: ChessApp) -> None:
        self.app = app
        t = app.t
        theme = app.theme
        self.window = modal_session.create_dialog(
            app.root,
            t("engine.title"),
            background=theme.acetate,
            transient=True, withdrawn=True,
        )
        self.window.configure(padx=16, pady=14)
        self.scope = window_lifetime.scope_for(self.window)
        self.path_var = tk.StringVar(self.window, value=app.settings.engine_path or "")
        self.status_var = tk.StringVar(self.window)
        self._results: SimpleQueue[tuple[str, int] | str] = SimpleQueue()
        self._probe_job: str | None = None
        self.window.columnconfigure(0, weight=1)
        if app._offline_lookup is not None and (app._offline_lookup.bundle or is_product_package()):
            summary = tk.Label(self.window, text=t("offline.engine_title"), background=theme.acetate,
                               foreground=theme.ink, anchor="w", justify="left")
            summary.grid(row=0, column=0, columnspan=3, sticky="ew")
            bundled_status = tk.Label(self.window, background=theme.acetate, foreground=theme.muted_ink,
                                      anchor="w", justify="left", wraplength=420)
            bundled_status.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 12))
            bundle_actions = tk.Frame(self.window, background=theme.acetate)
            bundle_actions.grid(row=2, column=0, columnspan=3, sticky="w")
            use = app._button(bundle_actions, t("offline.engine_use"), self._use_bundled, stretch=False)
            use.pack(side="left", padx=(0, 6))
            check = app._button(bundle_actions, t("button.test_engine"), self._check_bundled, stretch=False)
            check.pack(side="left")
            details = app._button(bundle_actions, t("offline.engine_details"), lambda: messagebox.showinfo(
                t("engine.title"), "\n".join(app.offline_problems), parent=self.window), stretch=False)
            details.pack(side="left", padx=(6, 0))

            def refresh_status() -> None:
                key = "offline.preparing" if app._offline_pending else (
                    "offline.engine_active" if app._bundled_engine_id and
                    app.settings.engine_profile_id == app._bundled_engine_id else
                    "offline.engine_ready" if app._bundled_engine_id else "offline.engine_invalid"
                )
                bundled_status.configure(text=t(key))
                use.configure(state=tk.NORMAL if app._bundled_engine_id and not app._offline_pending else tk.DISABLED)
                check.configure(state=tk.DISABLED if app._offline_pending else tk.NORMAL)
                details.configure(state=tk.NORMAL if app.offline_problems else tk.DISABLED)
                self.scope.after(200, refresh_status)

            refresh_status()
        external = tk.Frame(self.window, background=theme.acetate)
        external.columnconfigure(0, weight=1)
        app._button(self.window, t("offline.engine_external"), lambda: external.grid(
            row=4, column=0, columnspan=3, sticky="ew"), stretch=False).grid(
                row=3, column=0, sticky="w", pady=6)
        app._button(self.window, t("button.cancel"), self.window.destroy, stretch=False).grid(
            row=3, column=2, sticky="e", pady=6)
        if not is_product_package():
            external.grid(row=4, column=0, columnspan=3, sticky="ew")
        tk.Label(external, text=t("engine.explain"), background=theme.acetate, foreground=theme.ink, wraplength=420,
                 justify="left", font=font_spec("body", scale_choice=app.settings.font_scale_choice, weight_choice=app.settings.font_weight_choice)).grid(row=0, column=0, columnspan=3, sticky="ew")
        tk.Label(external, text=t("engine.path_label"), background=theme.acetate, foreground=theme.ink,
                 font=font_spec("caption", "bold", scale_choice=app.settings.font_scale_choice, weight_choice=app.settings.font_weight_choice)).grid(row=1, column=0, sticky="w", pady=(12, 2))
        self.entry = tk.Entry(
            external, textvariable=self.path_var, width=48,
            background=theme.paper, foreground=theme.ink, insertbackground=theme.ink,
            selectbackground=theme.selection, selectforeground=theme.selection_text,
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground=theme.input_border, highlightcolor=theme.brand_blue,
        )
        self.entry.grid(row=2, column=0, columnspan=2, sticky="ew", padx=(0, 6))
        registered = tuple(dict.fromkeys(str(profile.executable) for profile in app.engine_registry.profiles()
                                         if not profile.arguments and profile.origin != BUNDLED_ORIGIN))
        if registered:
            saved = ttk.Combobox(
                external, state="readonly", values=registered, width=48,
                style="Glide.TCombobox",
            )
            saved.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(12, 2))
            if app.settings.engine_path in registered:
                saved.set(app.settings.engine_path)
            saved.bind("<<ComboboxSelected>>", lambda _event: self.path_var.set(saved.get()))
        app._button(external, t("button.browse"), self._browse, stretch=False).grid(row=2, column=2, padx=(6, 0))
        tk.Label(external, textvariable=self.status_var, background=theme.acetate, foreground=theme.muted_ink,
                 wraplength=420, justify="left", font=font_spec("caption", scale_choice=app.settings.font_scale_choice, weight_choice=app.settings.font_weight_choice)).grid(
                     row=3, column=0, columnspan=3, sticky="ew", pady=8)
        buttons = tk.Frame(external, background=theme.acetate)
        buttons.grid(row=4, column=0, columnspan=3, sticky="e")
        self.test_button = app._button(buttons, t("button.test_engine"), self.test, stretch=False)
        self.test_button.grid(row=0, column=0, padx=3)
        if not is_product_package():
            # Development aid only; a product package never offers or falls back to the mock engine.
            app._button(buttons, t("button.use_mock"), self.use_mock, stretch=False).grid(row=0, column=1, padx=3)
        app._button(buttons, t("button.save"), self.save, role="new", stretch=False).grid(row=0, column=2, padx=3)
        app._button(buttons, t("button.cancel"), self.window.destroy, stretch=False).grid(row=0, column=3, padx=3)
        self.window.bind("<Escape>", lambda _e: self.window.destroy())
        self.window.bind("<Destroy>", self._cancel_probe_poll)
        place_dialog(self.window, app.root)
        self.window.deiconify()
        if not is_product_package():
            self.entry.focus_set()

    def _use_bundled(self) -> None:
        app = self.app
        if app._bundled_engine_id and not app._offline_pending:
            try:
                app._store_settings(engine_profile_id=app._bundled_engine_id, engine_path=None, development_mock=False)
            except (OSError, SettingsError) as error:
                messagebox.showerror(app.t("engine.title"), str(error), parent=self.window)
                return
            app._provider_stale = True
            app._refresh_home_status()

    def _check_bundled(self) -> None:
        app = self.app
        if app._offline_pending:
            return
        if app._provisioning_queue is not None:
            app._provisioning_queue.close()
        lookup = discover_bundle()
        app._offline_lookup = lookup
        app._start_offline_provisioning(lookup, open_pack=False)

    def _browse(self) -> None:
        path = filedialog.askopenfilename(parent=self.window, title=self.app.t("engine.path_label"))
        if path:
            self.path_var.set(path)

    def test(self) -> None:
        try:
            config = EngineConfig.from_path(self.path_var.get().strip())
            path = Path(config.command[0]).absolute()
            arguments = config.command[1:]
            registry = self.app.engine_registry
            profile = self.app._register_engine_path(path, arguments, config.display_name)
        except (OSError, EngineConfigError) as error:
            self.status_var.set(self.app.t("engine.test_failed", error=error))
            return
        self.status_var.set(self.app.t("engine.testing"))
        self.test_button.configure(state=tk.DISABLED)

        threading.Thread(target=_probe_connection, args=(registry, profile.engine_id, self._results),
                         name="engine-test", daemon=True).start()
        self._probe_job = self.scope.after(50, self._check)

    def _check(self) -> None:
        self._probe_job = None
        try:
            result = self._results.get_nowait()
        except Empty:
            self._probe_job = self.scope.after(50, self._check)
            return
        self.test_button.configure(state=tk.NORMAL)
        if isinstance(result, str):
            self.status_var.set(self.app.t("engine.test_failed", error=result))
        else:
            name, count = result
            self.status_var.set(self.app.t("engine.test_ok", name=name, count=count))

    def _cancel_probe_poll(self, event: tk.Event) -> None:
        if event.widget is self.window:
            self.scope.close()
            self._probe_job = None

    def use_mock(self) -> None:
        self.path_var.set("")
        self.save(development_mock=True)

    def save(self, *, development_mock: bool = False) -> None:
        path = self.path_var.get().strip() or None
        profile_id = None
        if path is not None:
            try:
                config = EngineConfig.from_path(path)
                profile_id = self.app._register_engine_path(Path(config.command[0]), display_name=config.display_name).engine_id
            except (OSError, EngineConfigError) as error:
                self.status_var.set(self.app.t("engine.test_failed", error=error))
                return
        if path is not None:
            path = str(Path(path).expanduser().absolute())
        try:
            self.app._store_settings(engine_path=path, engine_profile_id=profile_id, development_mock=development_mock)
        except (OSError, SettingsError) as error:
            self.status_var.set(self.app.t("engine.test_failed", error=error))
            return
        self.app._provider_stale = True  # the next bot game builds a provider from the new setting
        self.app.interaction_text.set(self.app.t("engine.saved"))
        self.window.destroy()


def check_tk_version(_root: tk.Misc) -> tuple[str, str] | None:
    """Verify minimum Tk 8.6 runtime requirement before constructing ChessApp."""
    if tk.TkVersion >= 8.6:
        return None
    return ("Chess & Chains", f"Tk 8.6 or newer is required (found {tk.TkVersion}).")


def create_app_host(
    *,
    preflight: Sequence[Callable[[tk.Misc], tuple[str, str] | None]] = (),
    show_error: Callable[..., None] | None = None,
    tk_factory: Callable[[], tk.Tk] | None = None,
) -> app_host.AppHost:
    """Build the configured ``glide_shell.app_host.AppHost`` for Chess & Chains."""
    checks = (check_tk_version, *preflight)
    return app_host.AppHost(
        before_tk=(install_shell_providers,),
        preflight=checks,
        show_error=show_error,
        tk_factory=tk_factory,
    )


def launch(
    *,
    board_design: BoardDesign | None = None,
    top_pieces: bool = False,
    piece_set: str | None = None,
    mainloop: bool = True,
    data_layout: DataLayout | None = None,
) -> ChessApp:
    """Launch Chess & Chains through ``glide_shell.app_host.AppHost``."""
    # A previous root may have left unreferenced widget cycles. Collect them
    # here, on the Tk thread, before provisioning starts a new worker.
    gc.collect()
    host = create_app_host()
    active_app: list[ChessApp] = []
    shutdown_pending = threading.Event()
    previous_handlers: dict[int, object] = {}
    install_signals = mainloop and threading.current_thread() is threading.main_thread()

    def _on_signal(_signum: int, _frame: object) -> None:
        shutdown_pending.set()
        for app in active_app:
            app.request_shutdown()

    if install_signals:
        for sig_name in ("SIGTERM", "SIGINT"):
            sig = getattr(signal, sig_name, None)
            if sig is not None:
                try:
                    previous = signal.getsignal(sig)
                    signal.signal(sig, _on_signal)
                except (OSError, RuntimeError, ValueError):
                    continue
                previous_handlers[sig] = previous

    def build_app(root: tk.Tk) -> ChessApp:
        if previous_handlers and root.tk.call("tk", "windowingsystem") == "aqua":
            # Aqua Tk installs its signal handlers during Tk(). Keep the
            # startup latch, then restore Python's cooperative shutdown path.
            for sig in previous_handlers:
                signal.signal(sig, _on_signal)
        artwork = None
        if board_design is not None:
            artwork = BoardArtwork(board_design)
            try:
                artwork.image(root, 8, flipped=False)
            except tk.TclError as error:
                root.destroy()
                raise BoardArtworkError(f"SVG board preview needs an SVG-capable Tk renderer: {error}") from error
        chosen_set = piece_set if piece_set is not None else ("top" if top_pieces else None)
        renderer = OwnerSvgPieces(piece_set=chosen_set) if chosen_set is not None else None
        layout = DataLayout.default() if data_layout is None else data_layout
        try:
            app = ChessApp(root, data_layout=layout, board_artwork=artwork, piece_renderer=renderer,
                           host=host, home_on_start=board_design is None and renderer is None,
                           offline_bundle=discover_bundle())
        except StorageError as error:
            messagebox.showerror("Chess & Chains", str(error), parent=root)
            root.destroy()
            raise
        active_app.append(app)
        if install_signals:
            if shutdown_pending.is_set():
                app.request_shutdown()
            app._start_shutdown_signal_poll()
        return app

    try:
        return host.run(build_app, mainloop=mainloop)
    finally:
        for sig, handler in previous_handlers.items():
            try:
                signal.signal(sig, handler)  # type: ignore[arg-type]
            except (OSError, RuntimeError, ValueError):
                pass
        if mainloop and active_app and not active_app[0]._resources_released:
            app = active_app[0]
            app._closed = True
            app.request_shutdown()
            if not app._stop_background_tasks(timeout=5.0):
                raise RuntimeError("Background workers did not finish after the Tk event loop exited")
            app._release_resources()
