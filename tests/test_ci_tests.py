"""Tests for the CI test runner skip policy (scripts/ci_tests.py).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
