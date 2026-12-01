# SPDX-License-Identifier: MPL-2.0
"""Render local, unpublished SHAYE release notes from actual delivery files."""
from __future__ import annotations

import argparse
import ast
import hashlib
from pathlib import Path
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "https://github.com/n05a-design/chess-and-chains"
LOGO_PATH = "assets/branding/icons/chess-and-chains-512.png"
SUPPORTED_SUFFIXES = {".whl", ".zip", ".exe", ".dmg", ".tar.gz"}


def project_version():
    source = ast.parse((ROOT / "src/chess_and_chains/__init__.py").read_text(encoding="utf-8"))
    assignment = next(node for node in source.body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == "__version__"
                              for target in node.targets))
    return ast.literal_eval(assignment.value)


def render(version, commit, artifacts, news, changes, screenshots=()):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("the application version must be numeric SemVer")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("a full source commit is required")
    base = f"{PROJECT}/blob/{commit}"
    download = f"{PROJECT}/releases/download/v{version}"
    table = []
    hashes = []
    names = set()
    for label, file, signing in artifacts:
        file = Path(file)
        if file.name in names or not file.is_file():
            raise ValueError(f"duplicate or missing artifact: {file}")
        if (not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", file.name)
                or not file.name.lower().startswith(("chess-and-chains-", "chess_and_chains-"))
                or not re.search(rf"[-_]{re.escape(version)}(?:[-_.]|$)", file.name)
                or not any(file.name.endswith(suffix) for suffix in SUPPORTED_SUFFIXES)):
            raise ValueError(f"unexpected artifact for Chess & Chains {version}: {file.name}")
        names.add(file.name)
        with file.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        table.append(f"| {label.replace('|', ' ')} | [{file.name}]({download}/{quote(file.name)}) | {signing} |")
        hashes.append(f"- {file.name} · SHA-256 {digest}")
    if not table:
        table.append("| — | Für diesen Entwurf sind keine Downloads angegeben. | — |")
    images = []
    for image in screenshots:
        resolved = (ROOT / image).resolve()
        if not resolved.is_relative_to(ROOT) or not resolved.is_file() or resolved.suffix.lower() not in {".png", ".jpg"}:
            raise ValueError(f"invalid screenshot path: {image}")
        relative = resolved.relative_to(ROOT).as_posix()
        images.append(f"![Chess & Chains]({PROJECT}/raw/{commit}/{quote(relative)})")
    figures = "\n\n".join(images)
    if figures:
        figures = "\n## Screenshots\n\n" + figures + "\n"
    newline = "\n"
    return f"""<!-- Entwurf zur lokalen Prüfung. Quelle des Aufbaus: Glide v1.2.1, veröffentlicht und abgerufen am 30.11.2026. -->

<a href="https://shaye.de"><img align="left" hspace="12" width="72" height="72" alt="Chess & Chains" src="{PROJECT}/raw/{commit}/{LOGO_PATH}"></a>
<strong>Chess &amp; Chains</strong><br>
Schach, Analyse und Strategie.<br>
Eine lokale Desktop-Anwendung zum Spielen, Analysieren und Trainieren. Partien, Studien und Rätsel lassen sich am eigenen Brett bearbeiten.

<br clear="all">

[Website](https://shaye.de) · [Dokumentation]({base}/START_HERE.md) · [Roadmap]({base}/docs/roadmap/ROADMAP.md) · [Feedback]({PROJECT}/issues)

## Download

| System oder Paket | Download | Signierung |
| --- | --- | --- |
{newline.join(table)}

<sub>Local-first · Offline · Open Source · MPL-2.0 für den Projektcode</sub>

<details>
<summary><strong>Installation &amp; Sicherheitshinweise</strong></summary>

Verwende die [Installations- und Pakethinweise]({base}/packaging/README.md) für das jeweilige Paket.
Vergleiche die SHA-256-Prüfsumme mit der heruntergeladenen Datei. Der Status in der Tabelle stammt
aus der für diesen Entwurf angegebenen Paketliste.

</details>

## Neu in {version}

{news.strip() or "Für diesen Entwurf sind keine nutzerorientierten Neuerungen eingetragen."}
{figures}
<details>
<summary><strong>Technisches Changelog</strong></summary>

{changes.strip() or "Siehe Versionshistorie im Repository."}

[Vollständiges Changelog]({base}/CHANGELOG.md)

</details>

## Entwicklung & Roadmap

[Entwicklungsplan]({base}/docs/roadmap/ROADMAP.md) · [Versionshistorie]({PROJECT}/releases) · [Ideen & Feedback]({PROJECT}/issues)

<details>
<summary><strong>Qualitätssicherung, Prüfsummen &amp; Lizenz</strong></summary>

**Prüfstand:** Lokaler Entwurf. Die [QA-Nachweise]({base}/docs/reports/README.md) beschreiben die ausgeführten Prüfungen.

**Quellcommit:** {commit}

{newline.join(hashes) or "Prüfsummen werden aus tatsächlich ausgewählten Paketdateien berechnet."}

[Projektlizenz]({base}/LICENSE) · [Drittkomponenten]({base}/THIRD_PARTY_NOTICES.md) · [Lizenz- und Liefergrenzen]({base}/docs/legal/LICENSE_STRATEGY.md)

</details>

---

### More from SHAYE

<table>
<tr>
<td width="50%"><a href="https://github.com/n05a-design/glide-to-do"><img align="left" hspace="8" width="48" height="48" alt="Glide" src="{PROJECT}/raw/{commit}/src/glide_shell/brand_assets/glide.png"></a><strong><a href="https://github.com/n05a-design/glide-to-do">Glide</a></strong><br><sub>Plan tasks. Connect ideas.</sub></td>
<td width="50%"><a href="https://github.com/n05a-design/steps"><img align="left" hspace="8" width="48" height="48" alt="STEPS" src="{PROJECT}/raw/{commit}/src/glide_shell/brand_assets/steps.png"></a><strong><a href="https://github.com/n05a-design/steps">STEPS</a></strong><br><sub>Music theory &amp; composition.</sub></td>
</tr>
</table>

<p align="center"><sub>Designed &amp; developed by <a href="https://shaye.de"><strong>SHAYE</strong></a></sub><br><sub><a href="https://shaye.de">Website</a> · <a href="https://github.com/n05a-design">GitHub</a></sub></p>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="full package source commit")
    parser.add_argument("--artifact", action="append", default=[], nargs=3,
                        metavar=("SYSTEM", "FILE", "SIGNING"), help="include an existing file")
    parser.add_argument("--news", type=Path, help="Markdown with user-facing changes")
    parser.add_argument("--changes", type=Path, help="Markdown with technical changes")
    parser.add_argument("--screenshot", action="append", default=[], help="repository-relative PNG or JPG")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for _label, _path, signing in args.artifact:
        if signing not in {"unsigniert", "signiert", "notarisiert", "nicht anwendbar", "ungeprüft"}:
            parser.error(f"unsupported signing status: {signing}")
    try:
        notes = render(project_version(), args.commit, args.artifact,
                       args.news.read_text(encoding="utf-8") if args.news else "",
                       args.changes.read_text(encoding="utf-8") if args.changes else "",
                       args.screenshot)
        args.out.write_text(notes, encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
