#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Build an internal native Chess & Chains package with PyInstaller (Paket 4.1).

One code path for every target:

* ``macos``   – ``Chess & Chains.app`` (onedir, ad-hoc signed) plus a DMG.
* ``windows`` – ``ChessAndChains\\ChessAndChains.exe`` (onedir) plus an
  Inno Setup installer when ``ISCC.exe`` is available, otherwise a ZIP.
  ``--require-installer`` turns a missing Inno Setup into an error instead
  of the ZIP fallback (CI and release-candidate builds).
* ``linux``   – onedir folder plus ``.tar.gz`` (development only, P4).

The platform offline bundle from ``scripts/stage_offline_bundle.py``
(Paket 3.4) is copied *after* PyInstaller to the location the application
discovers program-relatively: ``Contents/Resources/offline`` in the macOS
bundle, ``offline`` next to the executable elsewhere. ``--require-offline``
turns a missing bundle into an error; product candidates always use it.

Every build runs the frozen application with a fresh, isolated profile
(``--headless-check`` and, with a bundle, ``--offline-check``) and writes a
source-bound receipt. Signing, notarization and publication are separate
owner gates: this script only produces internal, unsigned or ad-hoc-signed
artifacts and never uploads anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "packaging"))

from license_notices import copy_notices_with_provenance  # noqa: E402

SRC = REPO / "src"
ENTRY = REPO / "packaging" / "pyinstaller_entry.py"
ISS = REPO / "packaging" / "windows" / "chess-and-chains.iss"
REQUIREMENTS = REPO / "packaging" / "native-build-requirements.txt"
ICON_ICNS = REPO / "assets" / "branding" / "icons" / "chess-and-chains.icns"
ICON_ICO = REPO / "assets" / "branding" / "icons" / "chess-and-chains.ico"
BUNDLE_MANIFEST = "OFFLINE_RESOURCES_MANIFEST.json"
BUNDLE_KIND = "chess-and-chains-offline-bundle"
BUNDLE_ID = "de.n05a.chessandchains"
PACKAGES = ("chess_and_chains", "glide_shell", "glide_bento")
PROJECT_LICENSES = ("LICENSE", "THIRD_PARTY_NOTICES.md")
SMOKE_TIMEOUT = 120


@dataclass(frozen=True)
class Target:
    key: str
    name: str            # PyInstaller --name
    bundle_platform: str | None  # expected OFFLINE_RESOURCES_MANIFEST platform
    icon: Path | None

    def app_root(self, dist: Path) -> Path:
        """Folder that the archive or installer ships."""
        return dist / (f"{self.name}.app" if self.key == "macos" else self.name)

    def executable(self, dist: Path) -> Path:
        root = self.app_root(dist)
        if self.key == "macos":
            return root / "Contents" / "MacOS" / self.name
        return root / (f"{self.name}.exe" if self.key == "windows" else self.name)

    def offline_dir(self, dist: Path) -> Path:
        """Program-relative bundle location (see resources.bundled.bundle_candidates)."""
        root = self.app_root(dist)
        if self.key == "macos":
            return root / "Contents" / "Resources" / "offline"
        return root / "offline"

    def contents_dir(self, dist: Path) -> Path:
        """PyInstaller onedir contents (``sys._MEIPASS``)."""
        root = self.app_root(dist)
        if self.key == "macos":
            return root / "Contents" / "Frameworks"
        return root / "_internal"

    def licenses_dir(self, dist: Path) -> Path:
        root = self.app_root(dist)
        if self.key == "macos":
            return root / "Contents" / "Resources" / "licenses"
        return root / "licenses"


TARGETS = {
    "macos": Target("macos", "Chess & Chains", "macos-universal", ICON_ICNS),
    "windows": Target("windows", "ChessAndChains", "windows-x86-64", ICON_ICO),
    "linux": Target("linux", "chess-and-chains", "linux-x86-64", None),
}


@dataclass
class BuildResult:
    target: str
    app_root: Path
    artifact: Path
    receipt: Path
    smoke: dict[str, object] = field(default_factory=dict)


def host_target() -> str:
    if sys.platform == "darwin":
        return "macos"
    if os.name == "nt":
        return "windows"
    return "linux"


def read_version() -> str:
    for line in (SRC / "chess_and_chains" / "__init__.py").read_text(encoding="utf-8").splitlines():
        if line.startswith("__version__ = "):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("Cannot read __version__ from src/chess_and_chains/__init__.py")


def pinned_requirements() -> dict[str, str]:
    pins: dict[str, str] = {}
    for raw in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ";" in line and not _marker_applies(line.split(";", 1)[1]):
            continue
        name, _, version = line.split(";", 1)[0].partition("==")
        pins[name.strip().lower()] = version.strip()
    return pins


def _marker_applies(marker: str) -> bool:
    marker = marker.strip()
    platforms = {"win32": os.name == "nt", "darwin": sys.platform == "darwin", "linux": sys.platform.startswith("linux")}
    for key, active in platforms.items():
        if f"sys_platform == '{key}'" in marker or f'sys_platform == "{key}"' in marker:
            return active
    return True


def check_toolchain() -> str:
    from importlib.metadata import PackageNotFoundError, version

    expected = pinned_requirements().get("pyinstaller")
    try:
        installed = version("pyinstaller")
    except PackageNotFoundError as error:
        raise SystemExit(f"PyInstaller missing: pip install -r {REQUIREMENTS.relative_to(REPO)}") from error
    if expected and installed != expected:
        raise SystemExit(f"PyInstaller {installed} found, pinned {expected}: use the pinned build environment")
    return installed


def validate_output(output: Path) -> Path:
    output = output.resolve()
    if output == REPO or output.is_relative_to(REPO):
        raise SystemExit("Build outside the source checkout (PyInstaller work files must not enter the repository).")
    return output


def pyinstaller_command(target: Target, stage: Path) -> list[str]:
    """PyInstaller arguments. Data is collected per package, never from private paths."""
    command = [
        sys.executable, "-B", "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed",
        "--name", target.name, "--distpath", str(stage / "dist"), "--workpath", str(stage / "work"),
        "--specpath", str(stage), "--paths", str(SRC), "--log-level", "WARN",
    ]
    for package in PACKAGES:
        command += ["--collect-submodules", package, "--collect-data", package]
    if target.icon is not None:
        command += ["--icon", str(target.icon)]
    if target.key == "macos":
        command += ["--osx-bundle-identifier", BUNDLE_ID]
    command.append(str(ENTRY))
    return command


def load_offline_manifest(bundle: Path, target: Target) -> dict:
    manifest_path = bundle / BUNDLE_MANIFEST
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"Offline bundle is unreadable: {error}") from error
    if data.get("kind") != BUNDLE_KIND or data.get("schema") != 1:
        raise SystemExit("Not a Chess & Chains offline bundle (kind/schema).")
    if target.bundle_platform is None:
        raise SystemExit(f"No offline bundle is defined for {target.key} yet (later package).")
    if data.get("platform") != target.bundle_platform:
        raise SystemExit(f"Bundle platform {data.get('platform')!r} does not match {target.bundle_platform!r}.")
    return data


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_data_files() -> list[Path]:
    """Every non-Python file of the shipped packages, relative to ``src``."""
    files = []
    for package in PACKAGES:
        for path in sorted((SRC / package).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix not in {".py", ".pyc"}:
                files.append(path.relative_to(SRC))
    return files


def verify_package_data(contents: Path) -> dict[str, int]:
    """Fail when PyInstaller dropped or altered package data (pieces, brand, catalogues)."""
    missing, changed = [], []
    for relative in package_data_files():
        bundled = contents / relative
        if not bundled.is_file():
            missing.append(relative.as_posix())
        elif sha256(bundled) != sha256(SRC / relative):
            changed.append(relative.as_posix())
    if missing or changed:
        raise SystemExit(f"Package data incomplete. Missing: {missing[:10]} Changed: {changed[:10]}")
    return {"package_data_files": len(package_data_files())}


def copy_offline_bundle(bundle: Path, destination: Path) -> None:
    if destination.exists():
        raise SystemExit(f"Unexpected existing offline folder in the build: {destination}")
    shutil.copytree(bundle, destination, symlinks=False)


def patch_macos_plist(app: Path, version: str) -> None:
    plist = app / "Contents" / "Info.plist"
    data = plistlib.loads(plist.read_bytes())
    data.update({
        "CFBundleName": "Chess & Chains",
        "CFBundleDisplayName": "Chess & Chains",
        "CFBundleShortVersionString": version,
        "CFBundleVersion": version,
        "NSHighResolutionCapable": True,
        "LSApplicationCategoryType": "public.app-category.board-games",
    })
    plist.write_bytes(plistlib.dumps(data))


def smoke_environment(profile: Path) -> dict[str, str]:
    env = {key: value for key, value in os.environ.items()
           if key not in {"PYTHONPATH", "PYTHONHOME", "CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR"}}
    env["CHESS_AND_CHAINS_DATA_DIR"] = str(profile)
    return env


def run_smoke(executable: Path, profile: Path, *, offline: bool, redact: Path | None = None) -> dict[str, object]:
    """Start the frozen app headless with a fresh profile; never the developer profile.

    ``redact`` replaces the build folder in captured output so receipts carry
    no private absolute paths.
    """
    env = smoke_environment(profile)
    results: dict[str, object] = {}
    checks = [("headless_check", ["--headless-check"])]
    if offline:
        checks.append(("offline_check", ["--offline-check"]))
    for label, args in checks:
        completed = subprocess.run(
            [str(executable), *args], env=env, cwd=profile.parent,
            capture_output=True, text=True, timeout=SMOKE_TIMEOUT,
        )
        stdout = completed.stdout.strip()
        if redact is not None:
            stdout = stdout.replace(json.dumps(str(redact))[1:-1], "<build>").replace(str(redact), "<build>")
        entry: dict[str, object] = {"exit_code": completed.returncode}
        if label == "offline_check" and stdout:
            try:
                entry["report"] = json.loads(stdout)
            except json.JSONDecodeError:
                entry["stdout"] = stdout[-4000:]
        else:
            entry["stdout"] = stdout[-4000:]
        results[label] = entry
        if completed.returncode != 0:
            raise SystemExit(f"Frozen {label} failed ({completed.returncode}):\n{completed.stdout}\n{completed.stderr}")
    return results


def adhoc_sign(app: Path) -> None:
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(app)], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)


def make_dmg(app: Path, artifact: Path, stage: Path) -> None:
    root = stage / "dmg-root"
    root.mkdir()
    shutil.copytree(app, root / app.name, symlinks=True)
    (root / "Applications").symlink_to("/Applications")
    subprocess.run(
        ["hdiutil", "create", "-volname", "Chess & Chains", "-srcfolder", str(root),
         "-fs", "HFS+", "-format", "UDZO", "-ov", str(artifact)],
        check=True,
    )
    subprocess.run(["hdiutil", "verify", str(artifact)], check=True)


def find_iscc() -> Path | None:
    found = shutil.which("ISCC") or shutil.which("iscc")
    if found:
        return Path(found)
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"),
                 os.environ.get("LOCALAPPDATA") and str(Path(os.environ["LOCALAPPDATA"]) / "Programs")):
        if base:
            candidate = Path(base) / "Inno Setup 6" / "ISCC.exe"
            if candidate.is_file():
                return candidate
    return None


def make_installer(iscc: Path, app_root: Path, version: str, output: Path, base_name: str) -> Path:
    subprocess.run(
        [str(iscc), "/Qp", f"/DAppVersion={version}", f"/DSourceDir={app_root}",
         f"/DOutputDir={output}", f"/DOutputBaseFilename={base_name}",
         f"/DRepoRoot={REPO}", str(ISS)],
        check=True,
    )
    installer = output / f"{base_name}.exe"
    if not installer.is_file():
        raise SystemExit("Inno Setup finished without the expected installer.")
    return installer


def make_zip(app_root: Path, artifact: Path) -> None:
    with zipfile.ZipFile(artifact, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(app_root.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(app_root.parent))
    with zipfile.ZipFile(artifact) as archive:
        if archive.testzip() is not None:
            raise SystemExit("ZIP failed CRC verification.")


def make_tar(app_root: Path, artifact: Path) -> None:
    with tarfile.open(artifact, "x:gz") as archive:
        archive.add(app_root, arcname=app_root.name)


def git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", "-C", str(REPO), *args], text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def tcl_tk_version() -> str:
    try:
        import tkinter

        return tkinter.Tcl().eval("info patchlevel")
    except Exception as error:  # noqa: BLE001 - receipts record the failure text
        return f"unavailable: {error}"


def build_receipt(result: BuildResult, *, version: str, pyinstaller: str, offline: dict | None,
                  notices: dict[str, str], signing: str,
                  notice_provenance: dict[str, dict[str, str]] | None = None) -> dict:
    glide = json.loads((REPO / "GLIDE_INTEGRATION_MANIFEST.json").read_text(encoding="utf-8"))
    return {
        "schema": 1,
        "stage": "internal-development",
        "distribution": "not-approved-for-publication",
        "source": {"commit": git("rev-parse", "HEAD"), "tree": git("rev-parse", "HEAD^{tree}"),
                   "dirty": bool(git("status", "--porcelain"))},
        "application_version": version,
        "target": result.target,
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "tcl_tk": tcl_tk_version(),
        "packaging_tool": {"name": "PyInstaller", "version": pyinstaller},
        "frameworks": {name: glide["packages"][name]["version"] for name in ("glide_shell", "glide_bento")},
        "offline_bundle": None if offline is None else {
            "platform": offline.get("platform"),
            "resource_revision": offline.get("resource_revision"),
            "engine": {k: offline["engine"].get(k) for k in ("name", "version", "license", "sha256", "nnue_sha256")},
            "puzzle_pack": {k: offline["puzzle_pack"].get(k) for k in ("id", "version", "count", "puzzles_sha256")},
        },
        "license_notices_sha256": notices,
        "license_notices_provenance": notice_provenance or {},
        "artifact": {"name": result.artifact.name, "bytes": result.artifact.stat().st_size,
                     "sha256": sha256(result.artifact)},
        "signing": signing,
        "smoke": result.smoke,
        "open_gates": ["native GUI acceptance by the owner", "Stockfish/NNUE legal review (human)",
                       "code signing and notarization", "publication"],
    }


def resolve_installer(target_key: str, *, installer: bool, require_installer: bool) -> Path | None:
    """Inno Setup compiler to use, ``None`` for a ZIP; fails early when one is required."""
    if require_installer and (target_key != "windows" or not installer):
        raise SystemExit("--require-installer applies only to Windows builds with the Inno Setup installer.")
    if target_key != "windows" or not installer:
        return None
    iscc = find_iscc()
    if iscc is None and require_installer:
        raise SystemExit("--require-installer: Inno Setup 6 (ISCC.exe) was not found; "
                         "install it instead of shipping a ZIP.")
    return iscc


def build(target_key: str, output: Path, *, offline_bundle: Path | None, require_offline: bool,
          installer: bool = True, require_installer: bool = False) -> BuildResult:
    if target_key != host_target():
        raise SystemExit(f"PyInstaller cannot cross-build: {target_key} must be built on {target_key}.")
    iscc = resolve_installer(target_key, installer=installer, require_installer=require_installer)
    target = TARGETS[target_key]
    output = validate_output(output)
    pyinstaller = check_toolchain()
    version = read_version()
    offline = None
    if offline_bundle is not None:
        offline_bundle = offline_bundle.resolve(strict=True)
        offline = load_offline_manifest(offline_bundle, target)
    elif require_offline:
        raise SystemExit("--require-offline: no --offline-bundle given (stage it with scripts/stage_offline_bundle.py).")
    suffix = {"macos": "macos-arm64" if platform.machine() == "arm64" else "macos-x86_64",
              "windows": "windows-x64", "linux": f"linux-{platform.machine()}"}[target_key]
    kind = "offline" if offline else "dev"
    base_name = f"ChessAndChains-{version}-{suffix}-{kind}"
    output.mkdir(parents=True, exist_ok=True)
    if any(output.glob(f"{base_name}.*")):
        raise SystemExit(f"{output} already holds {base_name}.*: choose a fresh output directory.")

    stage = Path(tempfile.mkdtemp(prefix="cc-build-", dir=output))
    build_env = {**os.environ, "PYTHONPATH": str(SRC)}  # collect_* hooks import the packages
    subprocess.run(pyinstaller_command(target, stage), cwd=stage, env=build_env, check=True)
    dist = stage / "dist"
    app_root = target.app_root(dist)
    data_check = verify_package_data(target.contents_dir(dist))
    if offline_bundle is not None:
        copy_offline_bundle(offline_bundle, target.offline_dir(dist))
    notices, notice_provenance = copy_notices_with_provenance(
        target.licenses_dir(dist), project_files=[REPO / name for name in PROJECT_LICENSES],
    )
    signing = "unsigned-internal-build"
    if target_key == "macos":
        patch_macos_plist(app_root, version)
        adhoc_sign(app_root)
        signing = "ad-hoc-internal-build"

    profile = stage / "smoke-profile"
    smoke = {**data_check, **run_smoke(target.executable(dist), profile, offline=offline is not None, redact=stage)}
    if any(profile.rglob("*")) and offline is not None:
        # --offline-check must not write a profile; headless-check never does either.
        raise SystemExit("Frozen smoke wrote into the isolated profile; the check must stay read-only.")

    if target_key == "macos":
        artifact = output / f"{base_name}.dmg"
        make_dmg(app_root, artifact, stage)
    elif iscc is not None:
        artifact = make_installer(iscc, app_root, version, output, base_name)
    elif target_key == "windows":
        artifact = output / f"{base_name}.zip"
        make_zip(app_root, artifact)
    else:
        artifact = output / f"{base_name}.tar.gz"
        make_tar(app_root, artifact)

    final_root = output / app_root.name
    if final_root.exists():
        shutil.rmtree(final_root)
    shutil.move(str(app_root), final_root)
    result = BuildResult(target_key, final_root, artifact, output / f"{base_name}.receipt.json", smoke)
    receipt = build_receipt(result, version=version, pyinstaller=pyinstaller, offline=offline,
                            notices=notices, signing=signing, notice_provenance=notice_provenance)
    result.receipt.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.rmtree(stage, ignore_errors=True)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("output", type=Path, help="fresh folder outside the repository")
    parser.add_argument("--target", choices=sorted(TARGETS), default=host_target())
    parser.add_argument("--offline-bundle", type=Path, help="staged build/offline-bundle/<platform> folder")
    parser.add_argument("--require-offline", action="store_true", help="fail without an offline bundle")
    installer_mode = parser.add_mutually_exclusive_group()
    installer_mode.add_argument("--no-installer", action="store_true", help="Windows: ZIP instead of Inno Setup")
    installer_mode.add_argument("--require-installer", action="store_true",
                                help="Windows: fail when Inno Setup is missing instead of falling back to a ZIP")
    args = parser.parse_args(argv)
    result = build(args.target, args.output, offline_bundle=args.offline_bundle,
                   require_offline=args.require_offline, installer=not args.no_installer,
                   require_installer=args.require_installer)
    print(json.dumps({"artifact": str(result.artifact), "receipt": str(result.receipt),
                      "app": str(result.app_root)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
