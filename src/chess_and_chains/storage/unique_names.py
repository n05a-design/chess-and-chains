"""Collision-free names for quarantined files and stamped safety copies.

SPDX-License-Identifier: MPL-2.0

A UTC timestamp alone is not unique: two recoveries can share a clock tick
(coarse Windows clock, fast retries, a second process), and on POSIX a plain
``rename`` silently replaces an existing target. ``reserve_group`` therefore
claims every name of a group with ``O_CREAT | O_EXCL``, which is atomic on
POSIX and Windows, and only then hands the names out. The caller moves its
files onto these empty reservations with ``os.replace``; nothing else can
occupy them in between, and no earlier file is ever replaced.
"""
from __future__ import annotations

import os
from pathlib import Path

# Upper bound for same-timestamp suffixes; reaching it reserves nothing.
MAX_RESERVATION_ATTEMPTS = 100


def reserve_group(
    stem: Path, suffixes: tuple[str, ...] = ("",), *, attempts: int = MAX_RESERVATION_ATTEMPTS,
) -> dict[str, Path] | None:
    """Reserve ``<stem>[-n]<suffix>`` for every suffix under one shared ``n``.

    ``""`` stands for the stem itself. The first free ``n`` (none, ``-1``,
    ``-2`` …) for which *all* names can be created wins, so the files of one
    group always keep a common base name. Returns ``None`` when no group could
    be reserved; then nothing of this call is left behind.
    """
    for attempt in range(attempts):
        base = stem.name if attempt == 0 else f"{stem.name}-{attempt}"
        reserved: dict[str, Path] = {}
        occupied = False
        for suffix in suffixes:
            candidate = stem.with_name(base + suffix)
            try:
                fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError:
                occupied = True
            except OSError:
                # Windows answers O_EXCL on an existing directory with EACCES, not
                # EEXIST: an occupied name is skipped, any other failure stops.
                if not os.path.lexists(candidate):
                    release(reserved.values())
                    return None
                occupied = True
            else:
                os.close(fd)
                reserved[suffix] = candidate
                continue
            break
        if not occupied:
            return reserved
        release(reserved.values())
    return None


def release(paths) -> None:
    """Remove reservations of this process; they are empty and never hold data."""
    for path in paths:
        try:
            if path.stat().st_size == 0:
                path.unlink()
        except OSError:
            pass  # An empty leftover reservation is harmless.
