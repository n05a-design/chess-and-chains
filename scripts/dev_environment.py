"""Prüft und richtet die lokale Entwicklungsumgebung reproduzierbar ein.

SPDX-License-Identifier: MPL-2.0

Zwei Befehle, nur Standardbibliothek, für macOS, Windows und Linux:

    python3 scripts/dev_environment.py check   # Diagnose, ändert nichts
    python3 scripts/dev_environment.py setup   # legt .venv an und installiert .[dev]

``setup`` verweigert die Arbeit in cloud-synchronisierten Ordnern (OneDrive,
iCloud Drive, Dropbox, Google Drive), weil Sync-Clients Git-Metadaten,
Dateirechte und Zeilenenden verändern. Die Anleitung steht in
``docs/development/DEVELOPMENT_SETUP.md``.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import venv
from dataclasses import dataclass
from pathlib import Path, PurePath, PurePosixPath, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
MIN_PYTHON = (3, 11)
# Höchste in CI geprüfte Version (Matrix in .github/workflows/checks.yml).
MAX_TESTED_PYTHON = (3, 14)
DEFAULT_VENV = ".venv"

# Namensbestandteile, an denen Sync-Clients ihre Ablage erkennen lassen.
# Vergleich ohne Groß-/Kleinschreibung auf ganzen Pfadsegmenten bzw. Präfixen.
CLOUD_SEGMENT_PREFIXES = ("onedrive", "dropbox", "google drive", "googledrive", "my drive")
CLOUD_SEGMENTS_EXACT = ("mobile documents", "cloudstorage", "icloud drive", "icloud~com~apple~clouddocs")
WINDOWS_ONEDRIVE_VARIABLES = ("OneDrive", "OneDriveConsumer", "OneDriveCommercial")


@dataclass(frozen=True)
class Finding:
    level: str  # "OK", "WARNUNG" oder "FEHLER"
    topic: str
    message: str


def cloud_sync_marker(path: PurePath, environ: dict[str, str] | None = None) -> str | None:
    """Return the path segment or variable that marks *path* as cloud-synced."""
    environ = os.environ if environ is None else environ
    for segment in path.parts:
        lowered = segment.casefold()
        if lowered in CLOUD_SEGMENTS_EXACT or lowered.startswith(CLOUD_SEGMENT_PREFIXES):
            return segment
    flavour = PureWindowsPath if isinstance(path, PureWindowsPath) else PurePosixPath
    for variable in WINDOWS_ONEDRIVE_VARIABLES:
        value = environ.get(variable)
        if not value:
            continue
        root = flavour(value)
        if _is_relative_to(path, root):
            return f"%{variable}%"
    return None


def _is_relative_to(path: PurePath, root: PurePath) -> bool:
    if isinstance(path, PureWindowsPath):
        parts = [p.casefold() for p in path.parts]
        root_parts = [p.casefold() for p in PureWindowsPath(root).parts]
    else:
        parts, root_parts = list(path.parts), list(root.parts)
    return len(root_parts) > 0 and parts[: len(root_parts)] == root_parts


def python_version_finding(version: tuple[int, int]) -> Finding:
    label = f"{version[0]}.{version[1]}"
    if version < MIN_PYTHON:
        return Finding("FEHLER", "Python", f"{label} ist zu alt; benötigt wird 3.11 oder neuer.")
    if version > MAX_TESTED_PYTHON:
        return Finding(
            "WARNUNG", "Python",
            f"{label} ist neuer als die CI-Matrix (3.11 und 3.14). Ergebnisse als ungeprüfte Version kennzeichnen.",
        )
    return Finding("OK", "Python", f"{label} liegt im geprüften Bereich 3.11–3.14.")


def venv_python(venv_dir: Path, platform: str = sys.platform) -> Path:
    if platform == "win32":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def tk_finding() -> Finding:
    try:
        import tkinter
    except ImportError:
        return Finding(
            "FEHLER", "Tk",
            "tkinter fehlt. macOS: Python von python.org oder 'brew install python-tk@3.x'; "
            "Windows: im Python-Installer 'tcl/tk and IDLE' aktivieren.",
        )
    version = str(tkinter.TkVersion)
    note = "SVG-Figuren direkt" if tkinter.TkVersion >= 9 else "PNG-Fallback für Figuren"
    return Finding("OK", "Tk", f"Tk {version} verfügbar ({note}).")


def git_finding(root: Path) -> Finding:
    marker = root / ".git"
    if not marker.exists():
        return Finding("WARNUNG", "Git", "Kein .git gefunden; Arbeitsstand ist kein Git-Checkout.")
    if marker.is_file():
        return Finding("OK", "Git", "Git-Worktree (.git ist Verweisdatei).")
    return Finding("OK", "Git", "Eigenständiger Git-Checkout.")


def collect_findings(root: Path, venv_dir: Path) -> list[Finding]:
    findings = [python_version_finding(sys.version_info[:2]), tk_finding(), git_finding(root)]
    marker = cloud_sync_marker(root)
    if marker is None:
        findings.append(Finding("OK", "Ablage", f"{root} liegt außerhalb bekannter Sync-Ordner."))
    else:
        findings.append(Finding(
            "FEHLER", "Ablage",
            f"{root} liegt in einem synchronisierten Ordner ({marker}). Neu klonen nach "
            "~/Developer/chess-and-chains (macOS) bzw. C:\\dev\\chess-and-chains (Windows).",
        ))
    python = venv_python(venv_dir)
    if python.exists():
        findings.append(Finding("OK", "venv", f"{venv_dir} vorhanden."))
        findings.append(_pytest_in_venv(python))
    else:
        findings.append(Finding("WARNUNG", "venv", f"{venv_dir} fehlt; 'setup' legt sie an."))
    return findings


def _pytest_in_venv(python: Path) -> Finding:
    result = subprocess.run(
        [str(python), "-c", "import pytest, chess_and_chains; print(pytest.__version__)"],
        capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        return Finding("WARNUNG", "venv", "pytest oder das Editable-Paket fehlt; 'setup' erneut ausführen.")
    return Finding("OK", "venv", f"pytest {result.stdout.strip()} und chess_and_chains importierbar.")


def print_findings(findings: list[Finding]) -> int:
    width = max(len(f.topic) for f in findings)
    for finding in findings:
        print(f"[{finding.level:<7}] {finding.topic:<{width}}  {finding.message}")
    errors = sum(f.level == "FEHLER" for f in findings)
    warnings = sum(f.level == "WARNUNG" for f in findings)
    print(f"Ergebnis: {errors} Fehler, {warnings} Warnungen.")
    return 1 if errors else 0


def setup(root: Path, venv_dir: Path, *, allow_cloud_path: bool) -> int:
    if sys.version_info[:2] < MIN_PYTHON:
        print("Abbruch: Python 3.11 oder neuer erforderlich.", file=sys.stderr)
        return 1
    marker = cloud_sync_marker(root)
    if marker is not None and not allow_cloud_path:
        print(
            f"Abbruch: {root} liegt in einem synchronisierten Ordner ({marker}).\n"
            "Repository außerhalb von OneDrive/iCloud/Dropbox neu klonen "
            "(siehe docs/development/DEVELOPMENT_SETUP.md).",
            file=sys.stderr,
        )
        return 2
    python = venv_python(venv_dir)
    if not python.exists():
        print(f"Lege {venv_dir} an …")
        venv.EnvBuilder(with_pip=True, upgrade_deps=False).create(venv_dir)
    command = [str(python), "-m", "pip", "install", "--editable", f"{root}[dev]"]
    print("Installiere Projekt und Entwicklungswerkzeuge:", " ".join(command))
    result = subprocess.run(command, cwd=root, check=False)
    if result.returncode != 0:
        print("pip-Installation fehlgeschlagen (Netzwerk oder Build-Backend prüfen).", file=sys.stderr)
        return result.returncode
    print()
    return print_findings(collect_findings(root, venv_dir))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "setup"))
    parser.add_argument("--venv", type=Path, default=ROOT / DEFAULT_VENV, help="Pfad der virtuellen Umgebung")
    parser.add_argument(
        "--allow-cloud-path", action="store_true",
        help="Nur für Notfälle: setup trotz Sync-Ordner ausführen.",
    )
    args = parser.parse_args(argv)
    venv_dir = args.venv if args.venv.is_absolute() else (ROOT / args.venv)
    if args.command == "check":
        return print_findings(collect_findings(ROOT, venv_dir))
    return setup(ROOT, venv_dir, allow_cloud_path=args.allow_cloud_path)


if __name__ == "__main__":
    raise SystemExit(main())
