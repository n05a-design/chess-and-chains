# SPDX-License-Identifier: MPL-2.0
"""Check the pinned Glide packages and the application import boundaries."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = "9d4ee02be0caa9b8d5992fe94e9402d0b15c643579326715a95990a41353f8e8"
SOURCE = "7bd5e4d293de2263fec2a7e930f8246df7e96077"
EXCLUDED = {"__pycache__", "build", "dist", "venv", ".venv", ".git"}
PACKAGES = {
    "glide_shell": ("SHELL_MANIFEST.json", "shell_version", "0.27.3"),
    "glide_bento": ("BENTO_MANIFEST.json", "bento_version", "0.16.2"),
}
DOMAIN = {"chess", "game", "engines", "puzzles", "application"}


def reject_links(path):
    metadata = path.lstat()
    if path.is_symlink() or getattr(metadata, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"{path}: symlink or junction")


def project_files(base):
    reject_links(base)
    for folder, directories, files in os.walk(base, followlinks=False):
        for name in (*directories, *files):
            reject_links(Path(folder) / name)
        directories[:] = sorted(set(directories) - EXCLUDED)
        for name in sorted(files):
            if name not in {".DS_Store"}:
                yield Path(folder) / name


def verify(root):
    reject_links(root)
    source_dir = root / "src"
    reject_links(source_dir)
    contract = json.loads((root / "GLIDE_INTEGRATION_MANIFEST.json").read_bytes())
    if contract["snapshot"] != SNAPSHOT or contract["source_commit"] != SOURCE or contract["exceptions"]:
        raise ValueError("unexpected framework provenance or unapproved exception")
    checkpoint_path = root / "integrations/glide_shell/CHECKPOINT.json"
    for path in (checkpoint_path.parent.parent, checkpoint_path.parent, checkpoint_path):
        reject_links(path)
    checkpoint_bytes = checkpoint_path.read_bytes()
    declared_checkpoint = contract["checkpoint_manifest"]
    if (declared_checkpoint["path"] != checkpoint_path.relative_to(root).as_posix()
            or hashlib.sha256(checkpoint_bytes).hexdigest() != declared_checkpoint["sha256"]):
        raise ValueError("framework checkpoint manifest hash differs")
    checkpoint = json.loads(checkpoint_bytes)
    main_workflow = contract["source_workflow"]
    if (checkpoint["format"] != "glide-framework-checkpoint" or checkpoint["version"] != 2
            or checkpoint["snapshot_id"] != SNAPSHOT or checkpoint["source_commit"] != SOURCE
            or checkpoint["source_byte_contract"] != "git-blobs" or checkpoint["source_has_local_changes"]
            or checkpoint["shell_version"] != PACKAGES["glide_shell"][2]
            or checkpoint["bento_version"] != PACKAGES["glide_bento"][2]
            or checkpoint["glide_system_version"] != contract["system_register_version"]
            or checkpoint["manifest_order"] != "posix-path-codepoint"
            or main_workflow != {
                "run_id": 52965927333,
                "headSha": "9b7a7588c0770d91ae09761fd81c7facd4b667d8",
                "conclusion": "success",
            }):
        raise ValueError("framework checkpoint provenance differs")
    checkpoint_hashes = {item["path"]: item["sha256"] for item in checkpoint["files"]}
    identity = hashlib.sha256(f"{SOURCE}\n{hashlib.sha256(b'').hexdigest()}\n".encode())
    if list(checkpoint_hashes) != sorted(checkpoint_hashes) or len(checkpoint_hashes) != len(checkpoint["files"]):
        raise ValueError("unexpected checkpoint manifest order or duplicate paths")
    for path, digest in checkpoint_hashes.items():
        identity.update(f"{path}\t{digest}\n".encode())
    if identity.hexdigest() != SNAPSHOT:
        raise ValueError("checkpoint content does not reproduce the approved identity")
    layout_qa = contract["layout_qa"]
    qa_path = root / "integrations/glide_shell/glide_layout_qa.py"
    reject_links(qa_path)
    if (layout_qa["path"] != qa_path.relative_to(root).as_posix()
            or layout_qa["contract_version"] != checkpoint["qa_interface"]["version"]
            or not layout_qa["sha256"] == checkpoint_hashes["tools/glide_layout_qa.py"]
            == hashlib.sha256(qa_path.read_bytes()).hexdigest()):
        raise ValueError("layout QA module differs from checkpoint")
    for package, (filename, version_key, version) in PACKAGES.items():
        directory = source_dir / package
        files = {path.relative_to(directory).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                 for path in project_files(directory)}
        declared = contract["packages"][package]
        if declared["version"] != version or files.pop(filename, None) != declared["manifest_sha256"]:
            raise ValueError(f"{package}: version or package manifest differs")
        prefix = f"src/{package}/"
        expected = {name.removeprefix(prefix): digest for name, digest in checkpoint_hashes.items()
                    if name.startswith(prefix)}
        if expected.pop(filename, None) != declared["source_manifest_sha256"] or files != expected:
            raise ValueError(f"{package}: installed files differ from checkpoint")
        manifest = json.loads((directory / filename).read_bytes())
        if manifest[version_key] != version or manifest["quell_commit"] != SOURCE:
            raise ValueError(f"{package}: package manifest provenance differs")
        if files != manifest["dateien"]:
            changes = sorted(name for name in files.keys() | manifest["dateien"].keys()
                             if files.get(name) != manifest["dateien"].get(name))
            raise ValueError(f"{package}: altered, missing or additional files: {', '.join(changes)}")

    shell_manifest = json.loads((source_dir / "glide_shell/SHELL_MANIFEST.json").read_bytes())
    if shell_manifest["framework_snapshot"] != SNAPSHOT:
        raise ValueError("Shell manifest snapshot differs")
    for path in contract["required_skills"]:
        skill = root / path
        if not skill.is_file() or not skill.read_text(encoding='utf-8').startswith('---\n'):
            raise ValueError(f"missing skill: {path}")

    for path in contract["required_skills"]:
        if path.startswith(".agents/skills/"):
            counterpart = path.replace(".agents/", ".claude/", 1)
            if (root / path).read_bytes() != (root / counterpart).read_bytes():
                raise ValueError(f"agent skills diverge: {path}")
    if contract["release_template"] != "https://github.com/n05a-design/glide-to-do/releases/tag/v1.2.1":
        raise ValueError("unexpected SHAYE release reference")

    sys.path.insert(0, str(source_dir))
    try:
        from glide_shell.conformance import check_project, imports
        from glide_shell.software_catalog import load_ecosystem

        catalog = load_ecosystem()
        if catalog.catalog_version != contract["catalog_version"]:
            raise ValueError("unexpected catalog version")
        if [product.id for product in catalog.products()] != ["glide", "steps", "chess-and-chains"]:
            raise ValueError("wrong catalog product order")
        host = source_dir / "chess_and_chains"
        modules = [path for path in project_files(host) if path.suffix in {".py", ".pyw"}]
        findings = check_project(source_dir, modules)
        if findings:
            raise ValueError("\n".join(f"{f.path}:{f.line}: {f.message}" for f in findings))
        for path in modules:
            for line, name in imports(path):
                first = name.split(".")[0]
                if first == "glide" or (path.relative_to(host).parts[0] in DOMAIN
                                         and first in {"tkinter", "glide_shell", "glide_bento"}):
                    raise ValueError(f"{path}:{line}: forbidden import {name}")
                if name.startswith(("glide_shell._", "glide_bento._")):
                    raise ValueError(f"{path}:{line}: private framework import {name}")
        app = ast.parse((host / "ui/app.py").read_text(encoding="utf-8"))
        if not any(isinstance(node, ast.keyword) and node.arg == "home_on_start" for node in ast.walk(app)):
            raise ValueError("production Bento home launch binding missing")
        views = host / "ui/glide_views.py"
        tree = ast.parse(views.read_text(encoding="utf-8-sig"))
        if not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                   and node.func.id == "BentoGrid" for node in ast.walk(tree)):
            raise ValueError("Bento grid missing from application views")
    finally:
        sys.path.pop(0)
    return len(modules)


if __name__ == "__main__":
    try:
        count = verify(ROOT)
    except (OSError, ValueError, KeyError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from error
    print(f"E07-B conform: both package manifests, catalog, skills and {count} host modules")
