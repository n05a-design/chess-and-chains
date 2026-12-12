"""Tests for the CI test runner skip policy (scripts/ci_tests.py).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import importlib.util
import io
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("ci_tests", ROOT / "scripts" / "ci_tests.py")
assert _SPEC is not None and _SPEC.loader is not None
ci_tests = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("ci_tests", ci_tests)
_SPEC.loader.exec_module(ci_tests)

AQUA_TEST_ID = (
    "tests.test_app_integration.NativeShutdownTests."
    "test_sigterm_uses_host_shutdown_after_aqua_tk_starts"
)
AQUA_SKIP_REASON = "Aqua Tk signal handling is macOS-specific"


class CiSkipPolicyTests(unittest.TestCase):
    def _make_stub_test(self, test_id: str) -> unittest.TestCase:
        class _StubTest(unittest.TestCase):
            def __init__(self) -> None:
                super().__init__("runTest")

            def id(self) -> str:
                return test_id

            def runTest(self) -> None:
                return None

        return _StubTest()

    def _make_result(
        self,
        *,
        skips: list[tuple[str, str]] | None = None,
        failures: list[str] | None = None,
    ) -> unittest.TestResult:
        result = unittest.TestResult()
        for test_id, reason in skips or []:
            result.skipped.append((self._make_stub_test(test_id), reason))
        for test_id in failures or []:
            result.failures.append((self._make_stub_test(test_id), "AssertionError: boom"))
        return result

    def test_aqua_tk_skip_is_allowed_on_linux_and_windows_with_exact_reason(self) -> None:
        for platform in ("linux", "win32"):
            with self.subTest(platform=platform):
                result = self._make_result(skips=[(AQUA_TEST_ID, AQUA_SKIP_REASON)])
                exit_code, unexpected = ci_tests.evaluate_test_result(result, platform=platform)
                self.assertEqual(exit_code, 0)
                self.assertEqual(unexpected, [])

    def test_aqua_tk_skip_is_rejected_on_macos(self) -> None:
        result = self._make_result(skips=[(AQUA_TEST_ID, AQUA_SKIP_REASON)])
        exit_code, unexpected = ci_tests.evaluate_test_result(result, platform="darwin")
        self.assertEqual(exit_code, 1)
        self.assertEqual(unexpected, [(AQUA_TEST_ID, AQUA_SKIP_REASON)])

    def test_aqua_tk_skip_rejects_wrong_or_modified_reason(self) -> None:
        for platform in ("linux", "win32"):
            for bad_reason in ("different reason", f"{AQUA_SKIP_REASON} (extra)"):
                with self.subTest(platform=platform, bad_reason=bad_reason):
                    result = self._make_result(skips=[(AQUA_TEST_ID, bad_reason)])
                    exit_code, unexpected = ci_tests.evaluate_test_result(result, platform=platform)
                    self.assertEqual(exit_code, 1)
                    self.assertEqual(unexpected, [(AQUA_TEST_ID, bad_reason)])

    def test_unknown_test_skip_is_rejected_on_all_platforms(self) -> None:
        unknown_id = "tests.test_app_integration.SomeTests.test_something_else"
        for platform in ("linux", "win32", "darwin"):
            with self.subTest(platform=platform):
                result = self._make_result(skips=[(unknown_id, "temporarily skipped")])
                exit_code, unexpected = ci_tests.evaluate_test_result(result, platform=platform)
                self.assertEqual(exit_code, 1)
                self.assertEqual(unexpected, [(unknown_id, "temporarily skipped")])

    def test_actual_test_failure_fails_even_with_or_without_allowed_skip(self) -> None:
        failing_id = "tests.test_app_integration.NativeShutdownTests.test_other"
        for platform in ("linux", "win32", "darwin"):
            for skips in ([], [(AQUA_TEST_ID, AQUA_SKIP_REASON)]):
                if platform == "darwin" and skips:
                    continue
                with self.subTest(platform=platform, skips=skips):
                    result = self._make_result(skips=skips, failures=[failing_id])
                    exit_code, _ = ci_tests.evaluate_test_result(result, platform=platform)
                    self.assertEqual(exit_code, 1)

    def test_existing_prefix_skips_remain_platform_scoped(self) -> None:
        linux_id = (
            "tests.test_glide_shell_integration.GlideShellIntegrationTests."
            "test_31_monochrome_header_logo_all_themes_accents_and_font_scales"
        )
        win_id = "tests.test_puzzles.PackTests.test_local_library_rejects_redirected_library_and_pack_folders"

        exit_linux, unexpected_linux = ci_tests.evaluate_test_result(
            self._make_result(skips=[(linux_id, "Tk without Xft: details")]),
            platform="linux",
        )
        self.assertEqual(exit_linux, 0)
        self.assertEqual(unexpected_linux, [])

        exit_win, unexpected_win = ci_tests.evaluate_test_result(
            self._make_result(skips=[(win_id, "Directory symlinks unavailable: WinError 1314")]),
            platform="win32",
        )
        self.assertEqual(exit_win, 0)
        self.assertEqual(unexpected_win, [])

        exit_cross, unexpected_cross = ci_tests.evaluate_test_result(
            self._make_result(skips=[(win_id, "Directory symlinks unavailable: WinError 1314")]),
            platform="linux",
        )
        self.assertEqual(exit_cross, 1)
        self.assertEqual(unexpected_cross, [(win_id, "Directory symlinks unavailable: WinError 1314")])


SCRIPT = ROOT / "scripts" / "ci_tests.py"
WORKFLOW = (ROOT / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8")


def _job_block(job: str) -> str:
    start = WORKFLOW.index(f"\n  {job}:\n")
    match = re.search(r"\n  [a-z0-9-]+:\n", WORKFLOW[start + 1 :])
    return WORKFLOW[start : start + 1 + (match.start() if match else len(WORKFLOW))]


def _make_cases() -> tuple[type[unittest.TestCase], type[unittest.TestCase], type[unittest.TestCase]]:
    """Build the probe cases lazily so the loader never collects them as real tests."""

    class Pass(unittest.TestCase):
        def test_ok(self) -> None:
            pass

    class Fail(unittest.TestCase):
        def test_boom(self) -> None:
            self.fail("boom")

    class Slow(unittest.TestCase):
        def test_a(self) -> None:
            pass

        def test_b(self) -> None:
            pass

    return Pass, Fail, Slow


def _run_gui(case: type[unittest.TestCase], *, budget: int | None = None, arm: bool = False):
    attrs = {"group_label": "unit", "arm_watchdog": arm}
    if budget is not None:
        attrs["budget_seconds"] = budget
    result_class = type("R", (ci_tests.GuiTimingResult,), attrs)
    if budget is not None:
        original_init = ci_tests.GuiTimingResult.__init__

        def init(self, *a, **k):
            original_init(self, *a, **k)
            self.budget_seconds = budget

        result_class.__init__ = init  # type: ignore[method-assign]
    stream = io.StringIO()
    err = io.StringIO()
    with redirect_stderr(err), redirect_stdout(io.StringIO()):
        runner = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=result_class)
        result = runner.run(unittest.defaultTestLoader.loadTestsFromTestCase(case))
    return result, err.getvalue()


class GuiGroupArchitectureTests(unittest.TestCase):
    def test_gui_groups_partition_the_gui_suite_exactly_once(self) -> None:
        grouped = [module for modules in ci_tests.GUI_GROUPS.values() for module in modules]
        self.assertEqual(len(grouped), len(set(grouped)), "a module runs in two GUI groups")
        self.assertEqual(set(grouped), set(ci_tests.SUITES["gui"]))
        self.assertTrue(all(ci_tests.GUI_GROUPS.values()), "empty GUI group")
        self.assertIn(ci_tests.GUI_SELFTEST_GROUP, ci_tests.GUI_GROUPS)

    def test_unknown_group_and_misplaced_group_are_rejected(self) -> None:
        for args in (["gui", "--group", "core"], ["headless", "--group", "shell"]):
            with self.subTest(args=args):
                proc = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
                self.assertEqual(proc.returncode, 2, proc.stderr)

    def test_every_gui_matrix_lists_exactly_the_runner_groups(self) -> None:
        expected = "group: [" + ", ".join(ci_tests.GUI_GROUPS) + "]"
        for job in ("gui-linux", "gui-linux-tk9", "gui-native"):
            with self.subTest(job=job):
                self.assertIn(expected, _job_block(job))
        self.assertEqual(len(re.findall(r"group: \[", WORKFLOW)), 3)

    def test_selftests_and_macos_probe_follow_the_selftest_group(self) -> None:
        condition = f"matrix.group == '{ci_tests.GUI_SELFTEST_GROUP}'"
        self.assertEqual(WORKFLOW.count("matrix.group == '"), WORKFLOW.count(condition))
        self.assertIn("glide_shell.selftest", _job_block("gui-linux"))
        self.assertIn("probe_macos_file_dialogs.py", _job_block("gui-native"))

    def test_native_step_timeout_exceeds_internal_limits(self) -> None:
        native = _job_block("gui-native")
        outer = int(re.search(r"timeout-minutes: (\d+)\n        run: python scripts/ci_tests.py gui", native).group(1))
        self.assertGreater(outer * 60, ci_tests.GUI_GROUP_BUDGET_SECONDS + 60)
        self.assertGreater(ci_tests.GUI_GROUP_BUDGET_SECONDS, ci_tests.GUI_STALL_SECONDS)

    def test_xvfb_jobs_use_the_shared_setup_script_and_a_pinned_runner(self) -> None:
        self.assertNotIn("apt-get", WORKFLOW)
        for job in ("gui-linux", "gui-linux-tk9", "coverage"):
            with self.subTest(job=job):
                block = _job_block(job)
                self.assertIn("bash scripts/ci_setup_xvfb.sh", block)
                self.assertIn("runs-on: ubuntu-24.04", block)
        script = (ROOT / "scripts" / "ci_setup_xvfb.sh").read_text(encoding="utf-8")
        self.assertIn("set -euo pipefail", script)
        self.assertNotIn("|| true", script)
        self.assertNotIn("--allow-unauthenticated", script)
        self.assertNotIn("AllowInsecure", script)
        self.assertIn("xauth", script)

    def test_tk9_contract_and_coverage_floor_stay_in_place(self) -> None:
        self.assertIn("Verify Tk 9 runtime", WORKFLOW)
        self.assertIn('xvfb-run -a "$TK9_PYTHON" scripts/ci_tests.py gui --group ${{ matrix.group }}', WORKFLOW)
        self.assertIn('COVERAGE_FLOOR: "78"', WORKFLOW)
        self.assertIn("xvfb-run -a python -m coverage run scripts/ci_tests.py gui", WORKFLOW)


class GuiRunnerBehaviourTests(unittest.TestCase):
    def test_failing_test_gives_failure_status_and_progress_lines(self) -> None:
        result, err = _run_gui(_make_cases()[1])
        exit_code, unexpected = ci_tests.evaluate_test_result(result, platform="linux")
        self.assertEqual(exit_code, 1)
        self.assertEqual(unexpected, [])
        self.assertIn("[gui:unit] module start", err)
        self.assertIn("[gui:unit] module done", err)
        self.assertIn("[gui:unit] finished 1 tests", err)

    def test_passing_run_reports_modules_and_cumulative_time(self) -> None:
        result, err = _run_gui(_make_cases()[0])
        self.assertEqual(ci_tests.evaluate_test_result(result, platform="linux")[0], 0)
        self.assertEqual(len(result.timings), 1)
        self.assertRegex(err, r"module done .*: 1 tests, [\d.]+s, cumulative [\d.]+s")

    def test_group_budget_stops_cleanly_and_fails(self) -> None:
        result, err = _run_gui(_make_cases()[2], budget=-1, arm=False)
        self.assertFalse(result.budget_exceeded, "budget applies only to watchdog-armed native runs")
        original = ci_tests.faulthandler.dump_traceback_later
        ci_tests.faulthandler.dump_traceback_later = lambda *a, **k: None  # type: ignore[assignment]
        try:
            result, err = _run_gui(_make_cases()[2], budget=-1, arm=True)
        finally:
            ci_tests.faulthandler.dump_traceback_later = original  # type: ignore[assignment]
            ci_tests.faulthandler.cancel_dump_traceback_later()
        self.assertTrue(result.budget_exceeded)
        self.assertTrue(result.shouldStop)
        self.assertIn("GROUP BUDGET EXCEEDED", err)
        self.assertIn("group budget of", err)
        # CI-F01: even though every executed test passed, the incomplete run must fail.
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(ci_tests.evaluate_test_result(result, platform="linux")[0], 1)

    def _run_with_fake_clock(self, case: type[unittest.TestCase], clock: list[float]):
        class Clocked(ci_tests.GuiTimingResult):
            group_label = "unit"
            arm_watchdog = True
            budget_seconds = 50

            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                self.budget_seconds = 50

            def elapsed(self) -> float:
                return clock[0]

        original = ci_tests.faulthandler.dump_traceback_later
        ci_tests.faulthandler.dump_traceback_later = lambda *a, **k: None  # type: ignore[assignment]
        err = io.StringIO()
        try:
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                runner = unittest.TextTestRunner(stream=io.StringIO(), verbosity=2, resultclass=Clocked)
                result = runner.run(unittest.defaultTestLoader.loadTestsFromTestCase(case))
        finally:
            ci_tests.faulthandler.dump_traceback_later = original  # type: ignore[assignment]
            ci_tests.faulthandler.cancel_dump_traceback_later()
        return result, err.getvalue()

    def test_budget_overrun_in_the_last_test_fails_the_run(self) -> None:
        clock = [0.0]

        class Last(unittest.TestCase):
            def test_only(self) -> None:
                clock[0] = 100.0  # budget is only spent while this last test runs

        result, err = self._run_with_fake_clock(Last, clock)
        self.assertTrue(result.wasSuccessful())
        self.assertTrue(result.budget_exceeded)
        self.assertIn("GROUP BUDGET EXCEEDED", err)
        self.assertEqual(ci_tests.evaluate_test_result(result, platform="linux")[0], 1)

    def test_budget_overrun_in_the_last_cleanup_fails_the_run(self) -> None:
        clock = [0.0]

        class LastCleanup(unittest.TestCase):
            @classmethod
            def tearDownClass(cls) -> None:
                clock[0] = 100.0  # spent only in the final class cleanup

            def test_only(self) -> None:
                pass

        result, err = self._run_with_fake_clock(LastCleanup, clock)
        self.assertTrue(result.budget_exceeded)
        self.assertEqual(ci_tests.evaluate_test_result(result, platform="linux")[0], 1)

    def _run_main(self, body: str, env: dict[str, str], *, after: str = "", timeout: int = 60):
        """Run the real ``main()`` in a child process and return its process result."""
        code = (
            "import importlib.util, sys, time, unittest\n"
            f"spec = importlib.util.spec_from_file_location('ci_tests', r'{SCRIPT}')\n"
            "m = importlib.util.module_from_spec(spec); sys.modules['ci_tests'] = m; spec.loader.exec_module(m)\n"
            f"{body}\n"
            "suite = unittest.defaultTestLoader.loadTestsFromTestCase(T)\n"
            "unittest.defaultTestLoader.loadTestsFromNames = lambda names: suite\n"
            "sys.platform = 'win32'  # watchdog and budget are armed on native platforms\n"
            "sys.argv = ['ci_tests.py', 'gui', '--group', 'shell']\n"
            "code = m.main()\n"
            f"{after}\n"
            "raise SystemExit(code)\n"
        )
        return subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            env={**os.environ, **env},
            timeout=timeout,
        )

    def test_main_exits_with_code_1_when_the_group_budget_is_exceeded(self) -> None:
        body = (
            "class T(unittest.TestCase):\n"
            "    def test_a_slow(self): time.sleep(1.5)\n"
            "    def test_b_never_runs(self): pass\n"
        )
        proc = self._run_main(body, {"CHESS_CI_GUI_BUDGET_SECONDS": "1", "CHESS_CI_GUI_STALL_SECONDS": "30"})
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("GROUP BUDGET EXCEEDED", proc.stderr)
        self.assertIn("group budget of 1s exceeded", proc.stderr)

    def test_main_exits_with_code_0_inside_the_budget_and_cancels_the_watchdog(self) -> None:
        body = "class T(unittest.TestCase):\n    def test_ok(self): pass\n"
        proc = self._run_main(
            body,
            {"CHESS_CI_GUI_BUDGET_SECONDS": "30", "CHESS_CI_GUI_STALL_SECONDS": "2"},
            after="time.sleep(3.5)  # outlives the stall limit: a leftover watchdog would abort here",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("Timeout", proc.stderr)

    def test_watchdog_is_armed_before_the_first_class_fixture(self) -> None:
        body = (
            "class T(unittest.TestCase):\n"
            "    @classmethod\n"
            "    def setUpClass(cls): time.sleep(60)\n"
            "    def test_never_reached(self): pass\n"
        )
        proc = self._run_main(body, {"CHESS_CI_GUI_STALL_SECONDS": "2", "CHESS_CI_GUI_BUDGET_SECONDS": "300"}, timeout=45)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Timeout (0:00:02)", proc.stderr)
        self.assertIn("setUpClass", proc.stderr)

    def test_blocked_test_is_aborted_by_the_stall_watchdog_with_diagnostics(self) -> None:
        code = (
            "import importlib.util, sys, time, unittest\n"
            f"spec = importlib.util.spec_from_file_location('ci_tests', r'{SCRIPT}')\n"
            "m = importlib.util.module_from_spec(spec); sys.modules['ci_tests'] = m; spec.loader.exec_module(m)\n"
            "class T(unittest.TestCase):\n"
            "    def test_done(self): pass\n"
            "    def test_zz_blocked(self): time.sleep(60)\n"
            "R = type('R', (m.GuiTimingResult,), {'group_label': 'probe', 'arm_watchdog': True})\n"
            "unittest.TextTestRunner(verbosity=2, resultclass=R).run(unittest.defaultTestLoader.loadTestsFromTestCase(T))\n"
        )
        env = {**os.environ, "CHESS_CI_GUI_STALL_SECONDS": "2"}
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=45)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Timeout (0:00:02)", proc.stderr)
        self.assertIn("test_zz_blocked", proc.stderr)
        self.assertIn("[gui:probe] module start", proc.stderr)

    def test_skip_allowlist_is_unchanged(self) -> None:
        self.assertEqual(
            set(ci_tests.allowed_skips_for_platform("linux")),
            {
                "tests.test_regression_audit.Marble2DArtworkFallbackTests.test_svg_path_returns_correct_dimensions",
                "tests.test_glide_shell_integration.GlideShellIntegrationTests."
                "test_31_monochrome_header_logo_all_themes_accents_and_font_scales",
                AQUA_TEST_ID,
            },
        )


if __name__ == "__main__":
    unittest.main()
