# SPDX-License-Identifier: MPL-2.0
"""Make bundled offline resources usable in a profile without user action.

Provisioning is idempotent and runs on a worker thread. It

* registers the bundled Stockfish with its NNUE as ``EvalFile``, runs the
  UCI readiness check and accepts it only when the executable and network
  hashes match the bundle manifest;
* selects the bundled engine only when the profile has no engine selected or
  the previous selection was itself a bundled engine (upgrades, moved apps).
  An explicitly configured alternative UCI engine is never replaced;
* installs the bundled puzzle pack into the profile (or publishes a newer
  compatible revision) and selects it only when the profile still uses the
  demo pack;
* never falls back to the mock engine and never downloads anything.

This module is Tk-free.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..engines.registry import EngineAvailability, EngineRegistry
from ..engines.bot import EngineConfigError
from ..puzzles import DEMO_PACK_ID, PackError, PackLibrary
from .bundled import OfflineBundle, file_sha256, verify_bundle

BUNDLED_ORIGIN = "bundled-offline"


@dataclass(frozen=True, slots=True)
class ProvisioningResult:
    engine_profile_id: str | None = None
    select_engine: bool = False
    pack_id: str | None = None
    select_pack: bool = False
    problems: tuple[str, ...] = field(default=())

    @property
    def ok(self) -> bool:
        return not self.problems and self.engine_profile_id is not None and self.pack_id is not None


def _bundled_options(nnue: Path | None) -> tuple[tuple[str, str], ...]:
    return (("EvalFile", str(nnue)),) if nnue is not None else ()


def provision_engine(
    bundle: OfflineBundle, registry: EngineRegistry, selected_profile_id: str | None, *, timeout: float = 10.0,
) -> tuple[str | None, bool, tuple[str, ...]]:
    engine = bundle.engine
    if engine is None:
        return None, False, ("The offline bundle has no engine.",)
    problems = [p for p in verify_bundle(bundle) if "puzzle" not in p.casefold()]
    if problems:
        return None, False, tuple(problems)
    profiles = {profile.engine_id: profile for profile in registry.profiles()}
    selected = profiles.get(selected_profile_id) if selected_profile_id else None
    keep_user_choice = (
        selected is not None and selected.origin != BUNDLED_ORIGIN and selected.executable.exists()
    )
    options = _bundled_options(engine.nnue)
    resources = (engine.nnue,) if engine.nnue is not None else ()
    executable = engine.executable.absolute()
    profile = next(
        (item for item in profiles.values()
         if item.origin == BUNDLED_ORIGIN and item.executable == executable
         and item.configured_options == options and item.resources == tuple(sorted(resources))),
        None,
    )
    if profile is None:
        profile = registry.register(
            executable, display_name=engine.name, origin=BUNDLED_ORIGIN, declared_version=engine.version,
            license_id=engine.license_id, options=options, resources=resources,
        )
    last = registry.last_success(profile.engine_id)
    approved = (
        registry.availability(profile.engine_id) is EngineAvailability.READY
        and last is not None and last.binary_sha256 == engine.sha256
    )
    if not approved:
        # Never launch a binary whose bytes differ from the bundle manifest.
        try:
            if file_sha256(executable) != engine.sha256:
                return None, False, ("Bundled engine SHA-256 does not match the bundle manifest.",)
            if engine.nnue is not None and file_sha256(engine.nnue) != engine.nnue_sha256:
                return None, False, ("Bundled NNUE SHA-256 does not match the bundle manifest.",)
        except OSError as error:
            return None, False, (f"Bundled engine could not be read: {error}",)
        probe = registry.probe(profile.engine_id, timeout=timeout)
        if probe.status is not EngineAvailability.READY:
            return None, False, (f"Bundled engine readiness check failed: {probe.error or probe.status.value}",)
        if probe.binary_sha256 != engine.sha256:
            return None, False, ("Bundled engine SHA-256 does not match the bundle manifest.",)
        if engine.nnue is not None and engine.nnue_sha256 not in {digest for _, digest in probe.resource_hashes}:
            return None, False, ("Bundled NNUE SHA-256 does not match the bundle manifest.",)
    # Remove bundled registrations whose program no longer exists (moved or upgraded app).
    for stale in profiles.values():
        if stale.origin == BUNDLED_ORIGIN and stale.engine_id != profile.engine_id and not stale.executable.exists():
            try:
                registry.remove(stale.engine_id)
            except (EngineConfigError, KeyError):
                pass
    return profile.engine_id, not keep_user_choice, ()


def provision_puzzle_pack(
    bundle: OfflineBundle, library: PackLibrary, last_pack_id: str | None,
) -> tuple[str | None, bool, tuple[str, ...]]:
    pack = bundle.puzzle_pack
    if pack is None:
        return None, False, ("The offline bundle has no puzzle pack.",)
    puzzles = pack.directory / "puzzles.jsonl"
    try:
        installed = pack.pack_id in library.ids()
        current = library.open_catalog(pack.pack_id) if installed else None
        if current is None or current.manifest.version != pack.version:
            if file_sha256(puzzles) != pack.puzzles_sha256:
                return None, False, ("Bundled puzzle pack SHA-256 does not match the bundle manifest.",)
            current = (library.install_revision(pack.pack_id, pack.directory) if installed
                       else library.install_catalog(pack.directory))
    except (PackError, OSError) as error:
        return None, False, (f"Bundled puzzle pack could not be installed: {error}",)
    count = len(current.puzzles)
    if count != pack.count:
        return None, False, (f"Bundled puzzle pack has {count} puzzles, expected {pack.count}.",)
    return pack.pack_id, last_pack_id in (None, DEMO_PACK_ID), ()


def provision(
    bundle: OfflineBundle, registry: EngineRegistry, library: PackLibrary | None, *,
    selected_profile_id: str | None, last_pack_id: str | None, timeout: float = 10.0,
) -> ProvisioningResult:
    """Provision engine and puzzles; both parts run even if the other fails."""
    problems = [p for p in bundle.problems]
    if problems:
        return ProvisioningResult(problems=tuple(problems))
    engine_id, select_engine, engine_problems = provision_engine(
        bundle, registry, selected_profile_id, timeout=timeout,
    )
    if library is None:
        pack_id, select_pack, pack_problems = None, False, ("No profile is available for the puzzle pack.",)
    else:
        pack_id, select_pack, pack_problems = provision_puzzle_pack(bundle, library, last_pack_id)
    return ProvisioningResult(engine_id, select_engine, pack_id, select_pack, (*engine_problems, *pack_problems))
