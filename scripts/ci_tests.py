"""Assign every collected test to its CI runner.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
import faulthandler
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
        "test_dev_environment",
        "test_endgames",
        "test_engine_adapter_contract",
        "test_engine_analysis",
        "test_engine_registry",
        "test_foundation",
        "test_game_clock",
        "test_game_controller",
        "test_game_session",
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

GUI_GROUPS = {
    "core": (
        "test_board_ui",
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
    "integration": ("test_app_integration", "test_analysis_explain_ui", "test_e12_workflows", "test_master_iv_ui_acceptance"),
}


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


class GuiTimingResult(unittest.TextTestResult):
    """Measure GUI tests, including their cleanup, on every supported Python."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.timings: list[tuple[float, str, str]] = []

    def startTest(self, test):
        self._started = perf_counter()
        super().startTest(test)

    def stopTest(self, test):
        self.timings.append((perf_counter() - self._started, type(test).__module__, test.id()))
        super().stopTest(test)

    def print_timings(self) -> None:
        from tests import tk_support

        if tk_support.TK_RUNTIME is not None:
            tk_version, tcl_version, windowing = tk_support.TK_RUNTIME
            print(f"GUI runtime: {sys.platform}, Python {sys.version.split()[0]}, Tk {tk_version}, Tcl {tcl_version}, {windowing}")
        modules: dict[str, float] = defaultdict(float)
        for seconds, module, _ in self.timings:
            modules[module] += seconds
        for module, seconds in sorted(modules.items()):
            print(f"GUI suite {module}: {seconds:.3f}s")
        for seconds, _, test_id in sorted(self.timings, reverse=True)[:10]:
            print(f"GUI slow test {seconds:.3f}s {test_id}")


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


def evaluate_test_result(
    result: unittest.TestResult,
    platform: str | None = None,
) -> tuple[int, list[tuple[str, str]]]:
    """Evaluate unittest results together with the platform skip allowlist."""
    unexpected = find_unexpected_skips(result.skipped, platform=platform)
    exit_code = 0 if result.wasSuccessful() and not unexpected else 1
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
    if suite == "gui" and sys.platform != "linux":
        faulthandler.dump_traceback_later(270, exit=True)
    modules = GUI_GROUPS[args.group] if (suite == "gui" and args.group) else SUITES[suite]
    tests = unittest.defaultTestLoader.loadTestsFromNames(
        [f"tests.{module}" for module in modules]
    )
    if suite == "gui":
        result = unittest.TextTestRunner(verbosity=2, resultclass=GuiTimingResult).run(tests)
        result.print_timings()
    else:
        result = unittest.TextTestRunner(verbosity=2).run(tests)
    exit_code, unexpected = evaluate_test_result(result)
    for test_id, reason in unexpected:
        print(f"Unexpected CI skip: {test_id}: {reason}", file=sys.stderr)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
