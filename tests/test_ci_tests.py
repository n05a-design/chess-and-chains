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


class ExpectedScopeTests(unittest.TestCase):
    """Soll/Ist: a run that started fewer tests than were collected never succeeds."""

    @staticmethod
    def _suite(*classes: type[unittest.TestCase]) -> unittest.TestSuite:
        loader = unittest.defaultTestLoader
        return unittest.TestSuite(loader.loadTestsFromTestCase(case) for case in classes)

    @staticmethod
    def _run(suite: unittest.TestSuite, *, stop_after: int | None = None) -> unittest.TestResult:
        class Result(unittest.TextTestResult):
            def stopTest(self, test):
                super().stopTest(test)
                if stop_after is not None and self.testsRun >= stop_after:
                    self.stop()  # an early, silent stop: no assertion fails

        with redirect_stderr(io.StringIO()):
            return unittest.TextTestRunner(stream=io.StringIO(), resultclass=Result).run(suite)

    def test_complete_run_with_expected_count_succeeds(self) -> None:
        _, _, slow = _make_cases()
        suite = self._suite(slow)
        result = self._run(suite)
        self.assertEqual(ci_tests.missing_test_count(result, suite.countTestCases()), 0)
        self.assertEqual(ci_tests.evaluate_test_result(result, expected_tests=suite.countTestCases())[0], 0)

    def test_run_that_stopped_early_fails_without_any_assertion_failure(self) -> None:
        _, _, slow = _make_cases()
        suite = self._suite(slow)
        result = self._run(suite, stop_after=1)
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(ci_tests.missing_test_count(result, suite.countTestCases()), 1)
        self.assertEqual(ci_tests.evaluate_test_result(result, expected_tests=suite.countTestCases())[0], 1)

    def test_fewer_started_tests_than_expected_fail_even_if_flag_is_not_set(self) -> None:
        result = unittest.TestResult()
        result.testsRun = 3
        self.assertEqual(ci_tests.evaluate_test_result(result, expected_tests=5)[0], 1)
        self.assertEqual(ci_tests.evaluate_test_result(result, expected_tests=3)[0], 0)
        self.assertEqual(ci_tests.evaluate_test_result(result)[0], 0)  # no scope given: legacy behaviour

    def test_skips_inside_a_test_count_as_run_not_as_missing(self) -> None:
        class Skipping(unittest.TestCase):
            def test_runtime_skip(self) -> None:
                self.skipTest("Tk display unavailable: no display")

            @unittest.skip("decorated")
            def test_decorated_skip(self) -> None:
                pass

            def test_plain(self) -> None:
                pass

        suite = self._suite(Skipping)
        result = self._run(suite)
        self.assertEqual(result.testsRun, 3)
        self.assertEqual(len(result.skipped), 2)
        self.assertEqual(ci_tests.missing_test_count(result, suite.countTestCases()), 0)
        # Skips stay governed by the allowlist, independent of the scope check.
        exit_code, unexpected = ci_tests.evaluate_test_result(result, expected_tests=3)
        self.assertEqual(len(unexpected), 2)
        self.assertEqual(exit_code, 1)

    def test_allowlisted_skip_does_not_make_a_complete_run_fail(self) -> None:
        result = unittest.TestResult()
        result.testsRun = 2
        stub = CiSkipPolicyTests()._make_stub_test(AQUA_TEST_ID)
        result.skipped.append((stub, AQUA_SKIP_REASON))
        self.assertEqual(ci_tests.evaluate_test_result(result, platform="linux", expected_tests=2)[0], 0)

    def test_main_reports_incomplete_scope_and_exit_code_one(self) -> None:
        # A module whose suite stops itself after the first test: no failure, only a gap.
        import tempfile
        import textwrap

        body = textwrap.dedent(
            """
            import unittest
            class T(unittest.TestCase):
                def test_a(self): pass
                def test_b(self): pass
            """
        )
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "probe_scope.py").write_text(body, encoding="utf-8")
            driver = (
                "import sys, unittest\n"
                "sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])\n"
                "import ci_tests\n"
                "suite = unittest.defaultTestLoader.loadTestsFromName('probe_scope')\n"
                "expected = suite.countTestCases()\n"
                "class R(unittest.TextTestResult):\n"
                "    def stopTest(self, t):\n"
                "        super().stopTest(t); self.stop()\n"
                "result = unittest.TextTestRunner(resultclass=R).run(suite)\n"
                "code, _ = ci_tests.evaluate_test_result(result, expected_tests=expected)\n"
                "raise SystemExit(code)\n"
            )
            proc = subprocess.run(
                [sys.executable, "-c", driver, str(ROOT / "scripts"), folder],
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(proc.returncode, 1, proc.stderr)


class TkSupportIsolationTests(unittest.TestCase):
    """tests/tk_support.py hides machine-local resources, with an explicit opt-out."""

    PROBE = (
        "import json, os, sys\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from chess_and_chains.ui import app as app_module\n"
        "original = app_module.discover_bundle\n"
        "from tests import tk_support\n"
        "from tests import tk_support as again  # second import stays a no-op\n"
        "if not tk_support.USE_LOCAL_RESOURCES:\n"
        "    tk_support.isolate_local_resources()  # idempotent\n"
        "print(json.dumps({\n"
        "  'env': {k: os.environ.get(k) for k in tk_support.LOCAL_RESOURCE_ENV},\n"
        "  'replaced': app_module.discover_bundle is not original,\n"
        "  'isolated': bool(getattr(app_module.discover_bundle, '_isolated_for_tests', False)),\n"
        "  'other': os.environ.get('CHESS_AND_CHAINS_UNRELATED_PROBE'),\n"
        "}))\n"
    )

    def _probe(self, extra_env: dict[str, str]) -> dict:
        import json

        names = (
            "CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR",
            "CHESS_AND_CHAINS_RESOURCES_DIR",
            "CHESS_AND_CHAINS_ENGINE_PATH",
            "CHESS_AND_CHAINS_ENGINE",
            "CHESS_AND_CHAINS_PUZZLE_PACK_DIR",
        )
        env = {k: v for k, v in os.environ.items() if k != "CHESS_AND_CHAINS_TEST_USE_LOCAL_RESOURCES"}
        env.update({name: "machine-local" for name in names})
        env["CHESS_AND_CHAINS_UNRELATED_PROBE"] = "keep"
        env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), env.get("PYTHONPATH", "")])
        env.update(extra_env)
        proc = subprocess.run(
            [sys.executable, "-c", self.PROBE, str(ROOT)],
            capture_output=True, text=True, env=env, timeout=60, cwd=ROOT,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_default_hides_local_resources_and_leaves_unrelated_environment_alone(self) -> None:
        info = self._probe({})
        self.assertTrue(all(value is None for value in info["env"].values()), info)
        self.assertTrue(info["replaced"] and info["isolated"], info)
        self.assertEqual(info["other"], "keep")

    def test_opt_out_keeps_native_resource_checks_possible(self) -> None:
        info = self._probe({"CHESS_AND_CHAINS_TEST_USE_LOCAL_RESOURCES": "1"})
        self.assertTrue(all(value == "machine-local" for value in info["env"].values()), info)
        self.assertFalse(info["replaced"] or info["isolated"], info)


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
            # Import everything the run needs lazily BEFORE faking the platform: on
            # Linux/macOS a later stdlib import (shutil, tkinter) would load Windows-only modules.
            "import argparse, shutil, tkinter, faulthandler\n"
            f"sys.path.insert(0, r'{ROOT}'); sys.path.insert(0, r'{ROOT / 'src'}')\n"
            "import tests.tk_support\n"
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
