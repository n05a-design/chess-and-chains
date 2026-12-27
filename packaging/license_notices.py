# SPDX-License-Identifier: MPL-2.0
"""Collect Python, Tcl/Tk and PyInstaller license texts for native bundles.

Ported from the STEPS development builds (Glide ecosystem) so both products
locate runtime notices the same way; Chess & Chains adds its own project
licenses, validates candidate files fail-closed, keeps Tcl and Tk distinct
from each other, and records safe logical provenance for build receipts.
Offline-bundle notices (Stockfish, NNUE, puzzles) travel inside
``offline/licenses`` from ``scripts/stage_offline_bundle.py``.
"""

from __future__ import annotations

from collections.abc import Iterable
from hashlib import file_digest
from importlib.metadata import distribution
from pathlib import Path
import shutil
import sys
import sysconfig
import tkinter

_PYTHON_REQUIRED_ANY = ("python",)
_PYTHON_KEYWORDS_ANY = (
    "license",
    "copyright",
    "permission",
    "redistribution",
    "psf",
    "software foundation",
)
_TCLTK_REQUIRED_ANY = (
    "tcl",
    "tk",
    "regents",
    "sun microsystems",
    "scriptics",
    "activestate",
    "california",
    "apple",
)
_TCLTK_KEYWORDS_ANY = ("license", "copyright", "permission", "redistribution")
_PYTHON_SYSTEM_DOC_ROOTS: tuple[Path, ...] = (Path("/usr/share/doc"),)
_TCLTK_SYSTEM_DOC_ROOTS: tuple[tuple[Path, str], ...] = (
    (Path("/usr/share/tcltk"), "license.terms"),
    (Path("/usr/lib"), "license.terms"),
    (Path("/usr/share/doc"), "copyright"),
)


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _dedupe(candidates: Iterable[tuple[Path, str]]) -> list[tuple[Path, str]]:
    seen: set[Path] = set()
    unique: list[tuple[Path, str]] = []
    for path, origin in candidates:
        key = path.resolve(strict=False)
        if key not in seen:
            seen.add(key)
            unique.append((path, origin))
    return unique


def _is_valid_license_file(
    path: Path,
    *,
    required_any: tuple[str, ...],
    keywords_any: tuple[str, ...],
    min_bytes: int = 100,
) -> bool:
    if not path.is_file():
        return False
    try:
        raw = path.read_bytes()
    except OSError:
        return False
    if len(raw) < min_bytes:
        return False
    text = raw.decode("utf-8", errors="replace").strip()
    if len(text) < min_bytes:
        return False
    lowered = text.lower()
    return (
        any(token in lowered for token in required_any)
        and any(token in lowered for token in keywords_any)
    )


def _select_license(
    candidates: list[tuple[Path, str]],
    label: str,
    *,
    required_any: tuple[str, ...],
    keywords_any: tuple[str, ...],
) -> tuple[Path, str]:
    deduped = _dedupe(candidates)
    rejected: list[str] = []
    for candidate, origin in deduped:
        if candidate.is_file():
            if _is_valid_license_file(
                candidate,
                required_any=required_any,
                keywords_any=keywords_any,
            ):
                return candidate, origin
            rejected.append(f"{origin} ({candidate.name}: empty or unrecognized content)")
    checked = ", ".join(dict.fromkeys(origin for _, origin in deduped)) or "none"
    detail = f"; rejected invalid candidates: {'; '.join(rejected)}" if rejected else ""
    raise FileNotFoundError(
        f"Could not locate a valid {label} license text (checked origins: {checked}{detail})"
    )


def _python_license_candidates() -> list[tuple[Path, str]]:
    """Return prioritized, runtime-anchored candidates for the Python license."""
    base = Path(sys.base_prefix)
    base_resolved = base.resolve(strict=False)
    major, minor = sys.version_info.major, sys.version_info.minor
    stdlib_raw = sysconfig.get_path("stdlib")
    stdlib = Path(stdlib_raw) if stdlib_raw else None

    candidates: list[tuple[Path, str]] = [
        (base / "LICENSE.txt", "python:base_prefix"),
        (base / "LICENSE", "python:base_prefix"),
    ]
    if stdlib is not None:
        candidates.extend([
            (stdlib / "LICENSE.txt", "python:sysconfig-stdlib"),
            (stdlib / "LICENSE", "python:sysconfig-stdlib"),
        ])
    candidates.extend([
        (base / f"lib/python{major}.{minor}/LICENSE.txt", "python:base-stdlib"),
        (base / f"lib/python{major}.{minor}/LICENSE", "python:base-stdlib"),
        (base / "Lib/LICENSE.txt", "python:base-stdlib"),
        (base / "Resources/English.lproj/Documentation/license.html", "python:framework-docs"),
    ])
    # Homebrew macOS Cellar layout: <formula>/<ver>/Frameworks/Python.framework/Versions/<X.Y>
    if (
        len(base_resolved.parents) > 3
        and base_resolved.parent.name == "Versions"
        and base_resolved.parent.parent.name == "Python.framework"
    ):
        formula_root = base_resolved.parents[3]
        candidates.extend([
            (formula_root / "LICENSE", "python:homebrew-formula"),
            (formula_root / "LICENSE.txt", "python:homebrew-formula"),
        ])
    for doc_root in _PYTHON_SYSTEM_DOC_ROOTS:
        candidates.extend([
            (doc_root / f"python{major}.{minor}/copyright", "python:system-doc"),
            (doc_root / f"libpython{major}.{minor}/copyright", "python:system-doc"),
        ])
    candidates.extend([
        (base / f"share/doc/python{major}.{minor}/copyright", "python:prefix-doc"),
        (base / "share/licenses/python/LICENSE", "python:prefix-license"),
    ])
    return candidates


def _tcl_runtime_info() -> tuple[Path, str]:
    interp = tkinter.Tcl()
    library = Path(interp.eval("info library"))
    version = str(interp.eval("info tclversion"))
    return library, version


def _infer_framework_library(framework: str, tcl_library: Path, tcl_version: str) -> Path | None:
    fw_lower = framework.lower()
    if fw_lower == "tcl":
        return tcl_library
    parts = list(tcl_library.parts)
    for index, part in enumerate(parts):
        if part == "Tcl.framework":
            replaced = parts.copy()
            replaced[index] = f"{framework}.framework"
            return Path(*replaced)
    sibling = tcl_library.parent / f"{fw_lower}{tcl_version}"
    if sibling.is_dir():
        return sibling
    return None


def _scoped_tcltk_rglob(root: Path, fw_lower: str) -> list[Path]:
    """Return ``license.terms`` files under ``root``, preferring component-matching paths."""
    if not root.is_dir():
        return []
    found: list[Path] = []
    for path in sorted(root.rglob("license.terms")):
        if any(part in ("site-packages", "dist-packages") for part in path.parts):
            continue
        found.append(path)
    preferred: list[Path] = []
    fallback: list[Path] = []
    for path in found:
        rel_parts = tuple(part.lower() for part in path.relative_to(root).parts)
        if any(fw_lower in part for part in rel_parts):
            preferred.append(path)
        else:
            fallback.append(path)
    return preferred + fallback


def _framework_license_candidates(framework: str) -> list[tuple[Path, str]]:
    """Return component-specific candidates before any shared Tcl/Tk fallback.

    Avoids a blind ``rglob('license.terms')`` because ``Tcl.framework`` sorts
    alphabetically before ``Tk.framework`` on macOS, which previously caused
    ``Tk-license.terms`` to receive Tcl's license file instead of Tk's.
    """
    base = Path(sys.base_prefix)
    base_resolved = base.resolve(strict=False)
    fw_lower = framework.lower()
    origin_fw = f"{fw_lower}:framework"
    origin_lib = f"{fw_lower}:runtime-library"
    origin_sub = f"{fw_lower}:base-subpath"
    origin_shared = f"{fw_lower}:shared-tcltk-root"
    origin_runtime_tree = f"{fw_lower}:base-runtime-tree"
    origin_sys = f"{fw_lower}:system-doc"

    candidates: list[tuple[Path, str]] = []
    # 1. Explicit macOS framework bundles (Tcl.framework / Tk.framework)
    candidates.extend(
        (path, origin_fw)
        for path in sorted(
            (base / "Frameworks" / f"{framework}.framework" / "Versions").glob(
                "*/Resources/license.terms"
            )
        )
    )
    candidates.append(
        (base / "Frameworks" / f"{framework}.framework" / "Resources/license.terms", origin_fw)
    )

    # 2. Active Tcl/Tk runtime library directory (component-specific)
    tcl_library, tcl_version = _tcl_runtime_info()
    target_library = _infer_framework_library(framework, tcl_library, tcl_version)
    if target_library is not None:
        candidates.append((target_library / "license.terms", origin_lib))
        if (
            target_library.parent.name.lower().startswith(fw_lower)
            and target_library.parent != base / "tcl"
        ):
            candidates.append((target_library.parent / "license.terms", origin_lib))
        candidates.extend(
            (path, origin_lib)
            for path in sorted(target_library.parent.glob(f"{fw_lower}*/license.terms"))
        )
        # macOS framework Scripts dir -> Resources/license.terms
        if target_library.name == "Scripts" and target_library.parent.name == "Resources":
            candidates.append((target_library.parent / "license.terms", origin_lib))

    # 3. Component-specific subdirectories under base_prefix
    for root_name in ("tcl", "Lib", "lib"):
        candidates.extend(
            (path, origin_sub)
            for path in sorted((base / root_name).glob(f"{fw_lower}*/license.terms"))
        )

    # 4. Combined Tcl/Tk distribution tied to the active runtime (Windows tcl/ or Homebrew tcl-tk)
    candidates.extend([
        (base / "tcl" / "license.terms", origin_shared),
        (tcl_library.parent.parent / "license.terms", origin_shared),
        (tcl_library.parent / "license.terms", origin_shared),
    ])
    for search_root in (tcl_library.parent, base / "tcl"):
        if not search_root.is_dir():
            continue
        root_resolved = search_root.resolve(strict=False)
        if root_resolved.is_relative_to(base_resolved) or search_root.name.lower().startswith("tcl"):
            candidates.extend(
                (path, origin_shared)
                for path in _scoped_tcltk_rglob(search_root, fw_lower)
            )

    # 5. Scoped runtime subdirectories under base_prefix (e.g. Windows DLLs/Doc/include/share)
    for sub_name in ("DLLs", "Doc", "include", "share"):
        candidates.extend(
            (path, origin_runtime_tree)
            for path in _scoped_tcltk_rglob(base / sub_name, fw_lower)
        )

    # 6. Linux system documentation paths (last, so host packages never shadow active runtime)
    for doc_root, filename in _TCLTK_SYSTEM_DOC_ROOTS:
        candidates.extend(
            (path, origin_sys)
            for path in sorted(doc_root.glob(f"{fw_lower}*/{filename}"))
        )
        if filename == "copyright":
            candidates.extend(
                (path, origin_sys)
                for path in sorted(doc_root.glob(f"lib{fw_lower}*/copyright"))
            )
    return candidates


def _framework_license(framework: str) -> list[Path]:
    """Compatibility helper returning candidate paths in priority order."""
    return [path for path, _ in _dedupe(_framework_license_candidates(framework))]


def copy_notices_with_provenance(
    destination: Path,
    project_files: Iterable[Path] = (),
) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """Copy validated runtime, build-tool and project notices with provenance."""
    destination.mkdir(parents=True, exist_ok=True)
    python_license, python_origin = _select_license(
        _python_license_candidates(),
        "Python",
        required_any=_PYTHON_REQUIRED_ANY,
        keywords_any=_PYTHON_KEYWORDS_ANY,
    )
    tcl_license, tcl_origin = _select_license(
        _framework_license_candidates("Tcl"),
        "Tcl",
        required_any=_TCLTK_REQUIRED_ANY,
        keywords_any=_TCLTK_KEYWORDS_ANY,
    )
    tk_license, tk_origin = _select_license(
        _framework_license_candidates("Tk"),
        "Tk",
        required_any=_TCLTK_REQUIRED_ANY,
        keywords_any=_TCLTK_KEYWORDS_ANY,
    )

    selected: dict[str, tuple[Path, str]] = {
        "Python-" + python_license.name: (python_license, python_origin),
        "Tcl-license.terms": (tcl_license, tcl_origin),
        "Tk-license.terms": (tk_license, tk_origin),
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
        selected[f"PyInstaller-{item.name}"] = (
            Path(pyinstaller.locate_file(item)),
            "pyinstaller:dist-info",
        )

    for project_file in project_files:
        if not project_file.is_file() or project_file.stat().st_size == 0:
            raise FileNotFoundError(
                f"Could not locate a non-empty project license file: {project_file.name}"
            )
        selected[f"ChessAndChains-{project_file.name}"] = (project_file, "project:root")

    hashes: dict[str, str] = {}
    provenance: dict[str, dict[str, str]] = {}
    for name, (source, origin) in selected.items():
        target = destination / name
        shutil.copyfile(source, target)
        digest = _digest(target)
        hashes[name] = digest
        provenance[name] = {
            "origin": origin,
            "source_filename": source.name,
            "sha256": digest,
        }
    return hashes, provenance


def copy_notices(destination: Path, project_files: Iterable[Path] = ()) -> dict[str, str]:
    """Copy required runtime and build-tool notices; return copied-file hashes."""
    hashes, _ = copy_notices_with_provenance(destination, project_files=project_files)
    return hashes
