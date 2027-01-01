"""Assign every collected test to its CI runner.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
import faulthandler
import os
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
import sys
from time import perf_counter
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SUITES = {
    "headless": (
        "test_ai_coach",
        "test_analysis_persistence_contract",
        "test_application",
        "test_bot_presets",
        "test_brand_assets",
        "test_captured_material",
        "test_chess_core",
        "test_chess_golden",
        "test_ci_tests",
        "test_daily_puzzle",
        "test_database_recovery",
        "test_dead_positions",
        "test_dev_environment",
        "test_dialog_placement",
        "test_endgames",
        "test_engine_adapter_contract",
        "test_engine_analysis",
        "test_engine_registry",
        "test_foundation",
        "test_game_clock",
        "test_game_controller",
        "test_game_session",
        "test_helpmate",
        "test_home_dashboard",
        "test_i18n",
        "test_knowledge",
        "test_library_contract",
        "test_marble_3d",
        "test_openings",
        "test_offline_bundle",
        "test_native_packaging",
        "test_offline_resource_verifier",
        "test_puzzle_pack_contract",
        "test_puzzles",
        "test_resources",
        "test_session_snapshot_contract",
        "test_settings_contract",
        "test_storage",
        "test_study_pgn",
        "test_study_position",
        "test_tk_compat",
        "test_training",
        "test_uci_engine",
    ),
    # Keep Tk suites serial and preserve the order used by native CI.
    "gui": (
        "test_board_ui",
        "test_app_integration",
        "test_analysis_explain_ui",
        "test_e12_workflows",
        "test_async_studies",
        "test_master_iv_ui_acceptance",
        "test_final_audit",
        "test_glide_shell_integration",
        "test_home_experience",
        "test_navigation_architecture",
        "test_regression_audit",
        "test_scroll_and_controls",
        "test_settings_window",
        "test_spacing_design_compliance",
        "test_tk_compat_ui",
    ),
    "pytest": ("test_piece_sets",),
}

# Serial GUI groups, balanced by measured wall time (Windows, Python 3.14, Tk 9.0.4,
# 2026-12-11): shell ~48s, workflows ~46s, integration ~78s. GitHub runners are
# roughly 1.5-2x slower. A module belongs to exactly one group; inside a group the
# tests always run serially in one process.
GUI_GROUPS = {
    "shell": (
        "test_glide_shell_integration",
        "test_navigation_architecture",
        "test_settings_window",
        "test_spacing_design_compliance",
        "test_scroll_and_controls",
        "test_tk_compat_ui",
    ),
    "workflows": (
        "test_home_experience",
        "test_board_ui",
        "test_regression_audit",
        "test_final_audit",
        "test_e12_workflows",
        "test_async_studies",
        "test_analysis_explain_ui",
        "test_master_iv_ui_acceptance",
    ),
    "integration": ("test_app_integration",),
}
# The group that also carries the Shell/Bento self-tests and the macOS dialog probe.
GUI_SELFTEST_GROUP = "shell"


def verify_inventory() -> int:
    import pytest

    assignments: dict[str, str] = {}
    for runner, modules in SUITES.items():
        for module in modules:
            if module in assignments:
                raise SystemExit(f"{module}: assigned to multiple CI runners")
            assignments[module] = runner
    tests_root = ROOT / "tests"
    test_files = {*tests_root.rglob("test_*.py"), *tests_root.rglob("*_test.py")}
    nested = sorted(path.relative_to(ROOT).as_posix() for path in test_files if path.parent != tests_root)
    if nested:
        raise SystemExit(f"Nested tests need CI assignments: {nested}")
    files = {path.stem for path in test_files}
    if files != assignments.keys():
        raise SystemExit(
            f"Missing CI assignment: {sorted(files - assignments.keys())}; "
            f"stale assignments: {sorted(assignments.keys() - files)}"
        )
    grouped: list[str] = []
    for group_name, modules in GUI_GROUPS.items():
        for module in modules:
            if module in grouped:
                raise SystemExit(f"{module}: assigned to multiple GUI groups")
            grouped.append(module)
    if set(grouped) != set(SUITES["gui"]):
        raise SystemExit("GUI_GROUPS must partition SUITES['gui'] without gaps or extras")

    class Inventory:
        def pytest_collection_finish(self, session):
            collected = set()
            for item in session.items:
                module = item.path.stem
                collected.add(module)
                owner = getattr(item, "cls", None)
                is_unittest = isinstance(owner, type) and issubclass(owner, unittest.TestCase)
                if not is_unittest and assignments[module] != "pytest":
                    raise pytest.UsageError(f"{item.nodeid}: requires the pytest CI runner")
            empty = files - collected
            if empty:
                raise pytest.UsageError(f"No tests collected from {sorted(empty)}")

    return pytest.main(["--collect-only", "-q", "tests"], plugins=[Inventory()])


# Native GUI watchdog contract (see docs/development/CI_GUI_TEST_ARCHITECTURE.md):
#   stall limit  - no test boundary (start/stop incl. cleanup) for this long means a
#                  blocked test, setUp/tearDown or class fixture: dump all thread
#                  stacks, print the progress summary and abort the process.
#   group budget - total wall time of one serial native GUI group (Windows/macOS). Checked at every test
#                  boundary: the run is stopped cleanly and fails with full timings.
# Both stay far below the workflow step timeout so the internal diagnostics
# always win against the external hard kill.
GUI_STALL_SECONDS = 120
GUI_GROUP_BUDGET_SECONDS = 600
SLOW_TEST_SECONDS = 15.0


def _env_seconds(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    return int(raw) if raw.isdigit() and int(raw) > 0 else default


class GuiTimingResult(unittest.TextTestResult):
    """Measure GUI tests, including their cleanup, and report progress while running.

    Progress lines are written and flushed as the run advances, so a watchdog
    abort still leaves finished modules, cumulative time and the blocking test
    in the log. Python, Tcl and Tk versions are printed before the first test.
    """

    group_label = "gui"
    arm_watchdog = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.timings: list[tuple[float, str, str]] = []
        self.stall_seconds = _env_seconds("CHESS_CI_GUI_STALL_SECONDS", GUI_STALL_SECONDS)
        self.budget_seconds = _env_seconds("CHESS_CI_GUI_BUDGET_SECONDS", GUI_GROUP_BUDGET_SECONDS)
        self.budget_exceeded = False
        self.current_test: str | None = None
        self.module_wall: dict[str, float] = {}
        self._run_started = perf_counter()
        self._started = self._run_started
        self._module: str | None = None
        self._module_started = self._run_started
        self._module_tests = 0

    def _say(self, message: str) -> None:
        print(f"[gui:{self.group_label}] {message}", file=sys.stderr, flush=True)

    def elapsed(self) -> float:
        return perf_counter() - self._run_started

    def print_runtime(self) -> None:
        from tests import tk_support

        if tk_support.TK_RUNTIME is not None:
            tk_version, tcl_version, windowing = tk_support.TK_RUNTIME
            self._say(
                f"runtime: {sys.platform}, Python {sys.version.split()[0]}, "
                f"Tk {tk_version}, Tcl {tcl_version}, {windowing}"
            )
        self._say(f"limits: stall {self.stall_seconds}s, group budget {self.budget_seconds}s")

    def _arm(self) -> None:
        if self.arm_watchdog:
            faulthandler.dump_traceback_later(self.stall_seconds, exit=True)

    def _disarm(self) -> None:
        if self.arm_watchdog:
            faulthandler.cancel_dump_traceback_later()

    def _check_budget(self, where: str) -> None:
        """Stop the run once the group budget is spent, whichever boundary notices it."""
        if self.arm_watchdog and not self.budget_exceeded and self.elapsed() > self.budget_seconds:
            self.budget_exceeded = True
            self._say(
                f"GROUP BUDGET EXCEEDED after {self.elapsed():.1f}s (limit {self.budget_seconds}s); "
                f"{where} {self.current_test or '<none>'}"
            )
            self.stop()

    def _close_module(self) -> None:
        if self._module is not None:
            wall = perf_counter() - self._module_started
            self.module_wall[self._module] = wall
            self._say(
                f"module done {self._module}: {self._module_tests} tests, "
                f"{wall:.1f}s, cumulative {self.elapsed():.1f}s"
            )

    def startTest(self, test):
        now = perf_counter()
        module = type(test).__module__
        if module != self._module:
            self._close_module()
            self._module, self._module_started, self._module_tests = module, now, 0
            self._say(f"module start {module}, cumulative {self.elapsed():.1f}s")
        self._started = now
        self.current_test = test.id()
        self._arm()
        super().startTest(test)
        self._check_budget("stopping at")

    def stopTest(self, test):
        seconds = perf_counter() - self._started
        self.timings.append((seconds, type(test).__module__, test.id()))
        self._module_tests += 1
        super().stopTest(test)
        if seconds >= SLOW_TEST_SECONDS:
            self._say(f"slow test {seconds:.1f}s {test.id()}")
        self._check_budget("after finishing")
        self.current_test = None
        self._arm()

    def startTestRun(self):
        super().startTestRun()
        self.print_runtime()
        # Armed before the first setUpModule/setUpClass fixture, so a blocked fixture
        # is diagnosed like a blocked test.
        self._arm()

    def stopTestRun(self):
        try:
            # The last test's class/module cleanup has run by now: a budget overrun
            # that only shows up here still fails the run.
            self._check_budget("run ended after")
        finally:
            self._disarm()
        super().stopTestRun()
        self.print_timings()

    def print_timings(self) -> None:
        self._close_module()
        self._module = None
        self._say(f"finished {len(self.timings)} tests in {self.elapsed():.1f}s")
        modules: dict[str, float] = defaultdict(float)
        for seconds, module, _ in self.timings:
            modules[module] += seconds
        for module, seconds in sorted(modules.items()):
            print(f"GUI suite {module}: {seconds:.3f}s", flush=True)
        for seconds, _, test_id in sorted(self.timings, reverse=True)[:10]:
            print(f"GUI slow test {seconds:.3f}s {test_id}", flush=True)
        if self.budget_exceeded:
            print(f"GUI group budget of {self.budget_seconds}s exceeded", file=sys.stderr, flush=True)


def allowed_skips_for_platform(platform: str | None = None) -> dict[str, str]:
    """Return the explicit allowlist of expected CI skips for ``platform``."""
    target_platform = sys.platform if platform is None else platform
    allowed_skips = {
        "tests.test_regression_audit.Marble2DArtworkFallbackTests.test_svg_path_returns_correct_dimensions":
            "SVG not supported in this Tk build",
    }
    if target_platform == "linux":
        # Only the Tk 9 job (python-build-standalone, no Xft) reaches this skip;
        # the Tk 8.6 Xvfb jobs use Xft and still run the full assertion.
        allowed_skips[
            "tests.test_glide_shell_integration.GlideShellIntegrationTests."
            "test_31_monochrome_header_logo_all_themes_accents_and_font_scales"
        ] = "Tk without Xft: "
    if target_platform == "win32":
        allowed_skips[
            "tests.test_puzzles.PackTests.test_local_library_rejects_redirected_library_and_pack_folders"
        ] = "Directory symlinks unavailable: "
    if target_platform in ("linux", "win32"):
        allowed_skips[
            "tests.test_app_integration.NativeShutdownTests."
            "test_sigterm_uses_host_shutdown_after_aqua_tk_starts"
        ] = "Aqua Tk signal handling is macOS-specific"
    return allowed_skips


def _skip_reason_matches(reason: str, expected: str) -> bool:
    if expected.endswith(": "):
        return reason.startswith(expected)
    return reason == expected


def find_unexpected_skips(
    skipped: Sequence[tuple[unittest.TestCase, str]],
    platform: str | None = None,
) -> list[tuple[str, str]]:
    """Return any skipped tests whose test ID or reason violates the skip allowlist."""
    allowed_skips = allowed_skips_for_platform(platform)
    unexpected: list[tuple[str, str]] = []
    for test, reason in skipped:
        test_id = test.id()
        expected = allowed_skips.get(test_id)
        if expected is None or not _skip_reason_matches(reason, expected):
            unexpected.append((test_id, reason))
    return unexpected


def missing_test_count(result: unittest.TestResult, expected_tests: int | None) -> int:
    """Return how many of the expected tests were never started (0 when complete).

    ``expected_tests`` is ``suite.countTestCases()`` taken before the run. Every
    started test increments ``testsRun``, including tests that skip themselves
    (``skipTest``/``@skip``) and tests that error or fail, so legitimate skips never
    count as missing. Only tests that were never started do: a stopped run, a run
    that ended early, or a fixture that dropped a whole class. Class and module
    fixture skips do not increment ``testsRun`` either; they are reported through
    the skip allowlist as unexpected skips.
    """
    if expected_tests is None:
        return 0
    return max(0, expected_tests - result.testsRun)


def evaluate_test_result(
    result: unittest.TestResult,
    platform: str | None = None,
    expected_tests: int | None = None,
) -> tuple[int, list[tuple[str, str]]]:
    """Evaluate unittest results together with the platform skip allowlist."""
    unexpected = find_unexpected_skips(result.skipped, platform=platform)
    # An incomplete run (group budget exceeded, run stopped early, tests never
    # started) never counts as success, even when no assertion failed.
    incomplete = bool(getattr(result, "budget_exceeded", False) or getattr(result, "shouldStop", False))
    incomplete = incomplete or missing_test_count(result, expected_tests) > 0
    exit_code = 0 if result.wasSuccessful() and not unexpected and not incomplete else 1
    return exit_code, unexpected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("inventory", *SUITES))
    parser.add_argument("--group", choices=tuple(GUI_GROUPS), help="Optional serial GUI shard group")
    args = parser.parse_args()
    suite = args.suite
    if args.group is not None and suite != "gui":
        parser.error("--group is only valid with the 'gui' suite")
    if suite == "inventory":
        return verify_inventory()
    if suite == "pytest":
        import pytest

        return pytest.main(["-rs", *(f"tests/{module}.py" for module in SUITES[suite])])
    modules = GUI_GROUPS[args.group] if (suite == "gui" and args.group) else SUITES[suite]
    tests = unittest.defaultTestLoader.loadTestsFromNames(
        [f"tests.{module}" for module in modules]
    )
    expected_tests = tests.countTestCases()  # target scope, fixed before any test runs
    if suite == "gui":
        result_class = type(
            "ConfiguredGuiTimingResult",
            (GuiTimingResult,),
            {"group_label": args.group or "all", "arm_watchdog": sys.platform != "linux"},
        )
        try:
            result = unittest.TextTestRunner(verbosity=2, resultclass=result_class).run(tests)
        finally:
            faulthandler.cancel_dump_traceback_later()
    else:
        result = unittest.TextTestRunner(verbosity=2).run(tests)
    exit_code, unexpected = evaluate_test_result(result, expected_tests=expected_tests)
    missing = missing_test_count(result, expected_tests)
    if missing:
        print(
            f"Incomplete run: {result.testsRun} of {expected_tests} expected tests ran "
            f"({missing} never started)",
            file=sys.stderr,
        )
    for test_id, reason in unexpected:
        print(f"Unexpected CI skip: {test_id}: {reason}", file=sys.stderr)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
