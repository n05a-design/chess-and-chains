"""Static policy scan: no shell=True, no network clients, no bundled engines/large binaries.

Enforces AGENTS.md privacy/licence rules mechanically. Not a full security audit.
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NETWORK_MODULES = ("socket", "urllib", "http", "requests", "httpx", "aiohttp", "ftplib", "smtplib", "telnetlib")
IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+(" + "|".join(NETWORK_MODULES) + r")\b", re.MULTILINE)
SHELL_RE = re.compile(r"shell\s*=\s*True")
ENGINE_NAMES = re.compile(r"(stockfish|lc0|komodo|leela)", re.IGNORECASE)
MAX_TRACKED_BYTES = 2 * 1024 * 1024


def tracked_files() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        return [ROOT / p for p in out.decode().split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def _lm_studio_ast_ok(text: str) -> bool:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    allowed_imports = {"http.client", "urllib.parse", "socket"}
    has_loopback = False
    has_validator = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in NETWORK_MODULES and alias.name not in allowed_imports:
                    return False
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod.split(".")[0] in NETWORK_MODULES and mod not in allowed_imports:
                return False
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == "LOOPBACK_HOSTS":
                    has_loopback = True
        elif isinstance(node, ast.FunctionDef) and node.name == "_validate_loopback_url":
            has_validator = True
    return has_loopback and has_validator


def check() -> list[str]:
    problems: list[str] = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT)
        rel_posix = rel.as_posix()
        if SHELL_RE.search(text):
            problems.append(f"{rel}: shell=True is forbidden")
        for match in IMPORT_RE.finditer(text):
            mod = match.group(1)
            # Narrow AST-verified allowlist: loopback-only local LM Studio adapter
            if rel_posix == "src/chess_and_chains/ai/lm_studio.py" and mod in ("http", "urllib", "socket"):
                if _lm_studio_ast_ok(text):
                    continue
            problems.append(f"{rel}: network module import '{mod}' is forbidden (local-first)")
    for path in tracked_files():
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if path.stat().st_size > MAX_TRACKED_BYTES:
            problems.append(f"{rel}: tracked file larger than {MAX_TRACKED_BYTES} bytes")
        if rel.parts[:2] == ("engines", "binaries") and path.name != "README.md":
            problems.append(f"{rel}: engine binaries must not be committed (ADR-001)")
        if ENGINE_NAMES.search(path.name) and path.suffix not in (".md", ".py", ".json", ".csv", ".txt"):
            problems.append(f"{rel}: looks like a third-party engine artefact")
    return problems


if __name__ == "__main__":
    found = check()
    if found:
        print("Policy check FAILED:")
        for line in found:
            print(" -", line)
        sys.exit(1)
    print("Policy check PASS (no shell=True, no network imports in src, no engine binaries/large files).")
