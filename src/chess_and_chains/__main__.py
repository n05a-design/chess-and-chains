"""CLI entry point for the local desktop prototype."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    _SRC_DIR = str(Path(__file__).resolve().parents[1])
    if _SRC_DIR not in sys.path:
        sys.path.insert(0, _SRC_DIR)

from chess_and_chains import DISPLAY_VERSION


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chess & Chains local chess prototype")
    parser.add_argument("--version", action="version", version=f"Chess & Chains {DISPLAY_VERSION}")
    parser.add_argument(
        "--headless-check",
        action="store_true",
        help="report the installed version without opening the desktop window",
    )
    parser.add_argument(
        "--offline-check",
        action="store_true",
        help="verify the bundled offline engine and puzzle catalogue without opening a window",
    )
    parser.add_argument(
        "--board-design",
        type=Path,
        metavar="SVG_OR_DIRECTORY",
        help="preview a local SVG board or a directory of square SVGs for this session",
    )
    parser.add_argument(
        "--piece-set",
        choices=("original", "top", "classic"),
        default=None,
        help="choose the chess piece set (original, top, or classic) for this session",
    )
    parser.add_argument(
        "--piece-view",
        choices=("front", "top"),
        default="front",
        help="choose the front or top view of the pieces for this session (legacy option)",
    )
    backup = parser.add_mutually_exclusive_group()
    backup.add_argument(
        "--create-backup", type=Path, metavar="ZIP",
        help="back up the local profile (close the desktop window first)",
    )
    backup.add_argument(
        "--restore-backup", type=Path, metavar="ZIP_OR_SQLITE",
        help="restore the local profile and keep a recovery copy (close the desktop window first)",
    )
    args = parser.parse_args(argv)
    if args.create_backup or args.restore_backup:
        from chess_and_chains.storage import DataLayout, StorageError, UnsafeDataPathError
        from chess_and_chains.storage.backup_bundle import restore_backup, write_backup

        try:
            layout = DataLayout.default()
            if args.create_backup:
                print(write_backup(layout, args.create_backup))
            else:
                result = restore_backup(layout, args.restore_backup)
                print(f"Recovery backup: {result.recovery_bundle}")
                if result.missing_packs:
                    print(f"Missing puzzle packs: {', '.join(result.missing_packs)}")
                if result.missing_engine_profiles:
                    print(f"Missing local engine profiles: {', '.join(result.missing_engine_profiles)}")
        except (OSError, StorageError, UnsafeDataPathError) as error:
            parser.error(str(error))
        return 0
    if args.offline_check:
        import json

        from chess_and_chains.resources import discover_bundle
        from chess_and_chains.resources.provisioning import self_check

        report = self_check(discover_bundle())
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ok"] else 2
    design = None
    if args.board_design is not None:
        from chess_and_chains.ui.board_artwork import BoardArtworkError, load_board_design

        try:
            design = load_board_design(args.board_design)
        except (OSError, BoardArtworkError) as error:
            parser.error(str(error))
    if args.headless_check:
        from chess_and_chains.resources import discover_bundle

        lookup = discover_bundle()
        if lookup.bundle is not None:
            bundle_state = f"offline bundle found ({lookup.bundle.source}); verify with --offline-check"
        elif lookup.error:
            bundle_state = f"offline bundle unusable: {lookup.error}"
        else:
            bundle_state = "no offline bundle found"
        print(f"Chess & Chains {DISPLAY_VERSION} — local GUI prototype available; {bundle_state}.")
        return 0

    from chess_and_chains.ui import launch
    from chess_and_chains.ui.board_artwork import BoardArtworkError

    launch_kwargs: dict[str, object] = {
        "board_design": design,
        "top_pieces": (args.piece_view == "top" if args.piece_set is None else args.piece_set == "top"),
    }
    if args.piece_set is not None:
        launch_kwargs["piece_set"] = args.piece_set

    try:
        launch(**launch_kwargs)
    except BoardArtworkError as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
