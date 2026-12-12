"""Generate and verify PNG size bands from the authorized runtime SVG exports."""
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/chess_and_chains/ui/piece_assets"
GENERATOR_VERSION = 2
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.ui.pieces import (  # noqa: E402
    PIECE_FALLBACK_SIZES,
    PIECE_FILE_NAMES,
    list_piece_sets,
    piece_atlas_box,
    piece_atlas_filename,
    validate_svg_piece_set,
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def generate(*, check: bool, legacy_dir: Path | None) -> None:
    try:
        import cairocffi
        import cairosvg
        from PIL import Image, __version__ as pillow_version
    except (ImportError, OSError) as error:
        raise SystemExit(f"Install the local generator tools described in scripts/README.md: {error}") from error

    class ClassicLargeSurface(cairosvg.surface.PNGSurface):
        def draw(self, node):
            if node.tag == "svg":
                # Preserve the legacy curve tessellation at 256 px. Cairo's
                # default falls on a subdivision boundary for the pawn path.
                self.context.set_tolerance(0.0999)
            super().draw(node)

    manifest_path = ASSETS / "fallback-manifest.json"
    previous = json.loads(manifest_path.read_bytes()) if check else None
    toolchain = {"cairo": cairocffi.cairo_version_string(), "cairosvg": cairosvg.__version__,
                 "pillow": pillow_version}
    sets = {}
    outputs = {}
    for info in list_piece_sets():
        assets = ASSETS / info.subpath
        report = validate_svg_piece_set(assets)
        if not report.ok:
            raise SystemExit(f"{assets.relative_to(ROOT)}:\n" + "\n".join(report.problems))
        sources = {name: (assets / name).read_bytes() for name in PIECE_FILE_NAMES}
        legacy = None
        if legacy_dir is not None:
            with Image.open(legacy_dir / info.subpath / "fallback.png") as old:
                legacy = old.convert("RGBA")
        oversample = 3 if info.set_id == "top" else 1
        bands = {}
        for band, size in enumerate(PIECE_FALLBACK_SIZES):
            atlas = Image.new("RGBA", (6 * size, 2 * size))
            for name, source in sources.items():
                pixels = size * oversample
                render = ClassicLargeSurface.convert if info.set_id == "classic" and size == 256 else cairosvg.svg2png
                png = render(bytestring=source, output_width=pixels, output_height=pixels)
                tile = Image.open(BytesIO(png)).convert("RGBA")
                if oversample > 1:
                    tile = tile.resize((size, size), Image.Resampling.LANCZOS)
                box = piece_atlas_box(name, band)
                if legacy is not None:
                    top = 2 * sum(PIECE_FALLBACK_SIZES[:band])
                    old_box = (box[0], box[1] + top, box[2], box[3] + top)
                    if tile.tobytes() != legacy.crop(old_box).tobytes():
                        raise SystemExit(f"Legacy RGBA mismatch: {info.set_id} / {size} px / {name}")
                atlas.paste(tile, box)
            filename = piece_atlas_filename(size)
            output_path = assets / filename
            if check:
                data = output_path.read_bytes()
                if Image.open(BytesIO(data)).convert("RGBA").tobytes() != atlas.tobytes():
                    raise SystemExit(f"Regenerated RGBA differs: {output_path.relative_to(ROOT)}")
            else:
                with BytesIO() as stream:
                    atlas.save(stream, format="PNG", optimize=True)
                    data = stream.getvalue()
                outputs[output_path] = data
            bands[filename] = {"size": size, "dimensions": list(atlas.size), "bytes": len(data),
                               "sha256": sha256(data), "rgba_sha256": sha256(atlas.tobytes())}
        sets[info.set_id] = {"asset_version": info.asset_version, "provenance": info.provenance_path,
                            "oversample": oversample, "svg_sha256": {k: sha256(v) for k, v in sources.items()},
                            "bands": bands}
        print(f"{info.set_id} {info.asset_version}: {len(bands)} bands, {len(bands) * len(sources)} tiles, "
              f"{sum(item['bytes'] for item in bands.values())} bytes"
              + (", all RGBA tiles match the legacy atlas" if legacy is not None else ""))
    manifest = {"generator_version": GENERATOR_VERSION, "toolchain": toolchain,
                "piece_order": list(PIECE_FILE_NAMES), "sets": sets}
    if check:
        # Compatible tools may regenerate the same pixels. Keep the provenance of
        # the tools that actually encoded the committed assets.
        manifest["toolchain"] = previous["toolchain"]
        if manifest != previous:
            raise SystemExit("Fallback manifest differs from the verified assets")
    else:
        for path, data in outputs.items():
            path.write_bytes(data)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Generator {GENERATOR_VERSION}: {json.dumps(toolchain)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the packaged bytes and regenerated RGBA")
    parser.add_argument("--compare-legacy", type=Path, help="directory with the three prior <set>/fallback.png files")
    options = parser.parse_args()
    generate(check=options.check, legacy_dir=options.compare_legacy)


if __name__ == "__main__":
    main()
