# SPDX-License-Identifier: MPL-2.0
"""Evaluate GitHub Actions `needs` JSON for the central `Checks gate` job."""
from __future__ import annotations

import json
import os
import sys
from typing import Any

REQUIRED_JOBS: tuple[str, ...] = (
    "foundation-docs",
    "static-security",
    "headless",
    "gui-linux",
    "gui-linux-tk9",
    "gui-native",
    "coverage",
)


def evaluate_needs(needs: Any) -> tuple[bool, list[str]]:
    """Return `(True, [])` only when every mandatory CI job group succeeded."""
    if not isinstance(needs, dict):
        return False, ["needs payload must be a JSON object"]
    problems: list[str] = []
    for job_id in REQUIRED_JOBS:
        entry = needs.get(job_id)
        if not isinstance(entry, dict):
            problems.append(f"{job_id}: missing from needs payload")
            continue
        result = entry.get("result")
        if result != "success":
            problems.append(f"{job_id}: result={result!r} (expected 'success')")
    return not problems, problems


def main(raw_json: str | None = None) -> int:
    payload = os.environ.get("NEEDS_JSON", "") if raw_json is None else raw_json
    if not payload.strip():
        print("Checks gate FAILED: empty NEEDS_JSON payload", file=sys.stderr)
        return 1
    try:
        needs = json.loads(payload)
    except json.JSONDecodeError as exc:
        print(f"Checks gate FAILED: invalid JSON ({exc})", file=sys.stderr)
        return 1
    ok, problems = evaluate_needs(needs)
    if not ok:
        print("Checks gate FAILED:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print(f"Checks gate PASS: all {len(REQUIRED_JOBS)} required job groups succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
