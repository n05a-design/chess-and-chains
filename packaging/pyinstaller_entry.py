# SPDX-License-Identifier: MPL-2.0
"""PyInstaller entry point for the native Chess & Chains package (Paket 4.1).

Keeps the frozen start identical to ``python -m chess_and_chains``; all
resources resolve program-relatively from the bundled packages.
"""
from __future__ import annotations

import sys

from chess_and_chains.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
