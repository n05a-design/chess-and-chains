# SPDX-License-Identifier: MPL-2.0
"""Collect Python, Tcl/Tk and PyInstaller license texts for native bundles.

Ported from the STEPS development builds (Glide ecosystem) so both products
locate runtime notices the same way; Chess & Chains adds its own project
licenses. Offline-bundle notices (Stockfish, NNUE, puzzles) travel inside
``offline/licenses`` from ``scripts/stage_offline_bundle.py``.
"""

from __future__ import annotations

from hashlib import file_digest
from importlib.metadata import distribution
from pathlib import Path
from typing import Iterable
import shutil
import sys
import tkinter


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _first_file(candidates: list[Path], label: str) -> Path:
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"Could not locate the {label} license text")


def _framework_license(framework: str) -> list[Path]:
    base = Path(sys.base_prefix)
    candidates = [
        *sorted(base.rglob("license.terms")),
        *sorted((base / "Frameworks" / f"{framework}.framework/Versions").glob(
            "*/Resources/license.terms"
        )),
        *sorted((base / "tcl").glob(f"{framework.lower()}*/license.terms")),
        *sorted((base / "Lib").glob(f"{framework.lower()}*/license.terms")),
        *sorted((base / "lib").glob(f"{framework.lower()}*/license.terms")),
        *sorted(Path("/usr/share/tcltk").glob(
            f"{framework.lower()}*/license.terms"
        )),
        *sorted(Path("/usr/lib").glob(f"{framework.lower()}*/license.terms")),
        *sorted(Path("/usr/share/doc").glob(
            f"{framework.lower()}*/copyright"
        )),
        *sorted(Path("/usr/share/doc").glob(
            f"lib{framework.lower()}*/copyright"
        )),
    ]
    library = Path(tkinter.Tcl().eval("info library"))
    candidates.extend([
        library / "license.terms",
        library.parent / "license.terms",
        library.parent.parent / "license.terms",
        *sorted(library.parent.glob(f"{framework.lower()}*/license.terms")),
    ])
    return candidates


def copy_notices(destination: Path, project_files: Iterable[Path] = ()) -> dict[str, str]:
    """Copy required runtime and build-tool notices; return copied-file hashes."""
    destination.mkdir(parents=True, exist_ok=True)
    base = Path(sys.base_prefix)
    python_license = _first_file(
        [
            base / "LICENSE.txt",
            base / "Resources/English.lproj/Documentation/license.html",
            Path(
                f"/usr/share/doc/python{sys.version_info.major}."
                f"{sys.version_info.minor}/copyright"
            ),
        ],
        "Python",
    )
    notices = {
        "Python-" + python_license.name: python_license,
        "Tcl-license.terms": _first_file(_framework_license("Tcl"), "Tcl"),
        "Tk-license.terms": _first_file(_framework_license("Tk"), "Tk"),
    }

    pyinstaller = distribution("pyinstaller")
    licenses = [
        item for item in (pyinstaller.files or ())
        if item.name.upper().startswith(("COPYING", "LICENSE"))
        and "dist-info" in str(item)
    ]
    if not licenses:
        raise FileNotFoundError("Could not locate PyInstaller's license text")
    for item in licenses:
        notices[f"PyInstaller-{item.name}"] = Path(pyinstaller.locate_file(item))

    for project_file in project_files:
        notices[f"ChessAndChains-{project_file.name}"] = project_file

    hashes = {}
    for name, source in notices.items():
        target = destination / name
        shutil.copyfile(source, target)
        hashes[name] = _digest(target)
    return hashes
