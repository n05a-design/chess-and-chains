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
from threading import Event

from ..engines.registry import EngineAvailability, EngineProfile, EngineRegistry, inspect_engine
from ..engines.bot import EngineConfigError
from ..puzzles import DEMO_PACK_ID, PackCancelled, PackError, PackLibrary, read_pack
from .bundled import BundleCancelled, BundleLookup, OfflineBundle, file_sha256, verify_bundle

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
    cancel_event: Event | None = None,
) -> tuple[str | None, bool, tuple[str, ...]]:
    if cancel_event is not None and cancel_event.is_set():
        return None, False, ()
    engine = bundle.engine
    if engine is None:
        return None, False, ("The offline bundle has no engine.",)
    problems = [p for p in verify_bundle(bundle) if "puzzle" not in p.casefold()]
    if problems:
        return None, False, tuple(problems)
    # A previous readiness probe does not cover files changed since that probe.
    executable = engine.executable.absolute()
    try:
        if file_sha256(executable, cancel_event=cancel_event) != engine.sha256:
            return None, False, ("Bundled engine SHA-256 does not match the bundle manifest.",)
        if engine.nnue is not None and file_sha256(engine.nnue, cancel_event=cancel_event) != engine.nnue_sha256:
            return None, False, ("Bundled NNUE SHA-256 does not match the bundle manifest.",)
    except BundleCancelled:
        return None, False, ()
    except OSError as error:
        return None, False, (f"Bundled engine could not be read: {error}",)

    if cancel_event is not None and cancel_event.is_set():
        return None, False, ()
    profiles = {profile.engine_id: profile for profile in registry.profiles()}
    selected = profiles.get(selected_profile_id) if selected_profile_id else None
    keep_user_choice = (
        selected is not None and selected.origin != BUNDLED_ORIGIN and selected.executable.exists()
    )
    options = _bundled_options(engine.nnue)
    resources = (engine.nnue,) if engine.nnue is not None else ()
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
        and (engine.nnue is None or engine.nnue_sha256 in {digest for _, digest in last.resource_hashes})
    )
    if cancel_event is not None and cancel_event.is_set():
        return None, False, ()
    if not approved:
        probe = registry.probe(profile.engine_id, timeout=timeout)
        if probe.status is not EngineAvailability.READY:
            return None, False, (f"Bundled engine readiness check failed: {probe.error or probe.status.value}",)
        if probe.binary_sha256 != engine.sha256:
            return None, False, ("Bundled engine SHA-256 does not match the bundle manifest.",)
        if engine.nnue is not None and engine.nnue_sha256 not in {digest for _, digest in probe.resource_hashes}:
            return None, False, ("Bundled NNUE SHA-256 does not match the bundle manifest.",)
    if cancel_event is not None and cancel_event.is_set():
        return None, False, ()
    # Prior approvals are needed to prove the identity of relocated saved games.
    return profile.engine_id, not keep_user_choice, ()


def matches_bundled_relocation(registry: EngineRegistry, reference: str, current_id: str) -> bool:
    """Compare two approvals with only the bundle installation paths ignored."""
    if not reference.startswith("uci1:"):
        return False
    old_id = reference.split(":")[1]
    profiles = {profile.engine_id: profile for profile in registry.profiles()}
    old, current = profiles.get(old_id), profiles.get(current_id)
    if old is None or current is None or old.origin != BUNDLED_ORIGIN or current.origin != BUNDLED_ORIGIN:
        return False
    old_probe, current_probe = registry.last_success(old_id), registry.last_success(current_id)
    if (not old_probe or not current_probe or not old_probe.configuration_fingerprint
            or not old_probe.binary_sha256 or old_probe.reference() != reference):
        return False

    def identity(profile, probe):
        options = dict(profile.configured_options)
        # Only the provisioner's own EvalFile option may ignore its path.
        if len(profile.resources) == 1 and options.get("EvalFile") == str(profile.resources[0]):
            options["EvalFile"] = None
        return profile.arguments, probe.binary_sha256, options, sorted(digest for _, digest in probe.resource_hashes)

    return identity(old, old_probe) == identity(current, current_probe)


def provision_puzzle_pack(
    bundle: OfflineBundle,
    library: PackLibrary,
    last_pack_id: str | None,
    *,
    cancel_event: Event | None = None,
) -> tuple[str | None, bool, tuple[str, ...]]:
    if cancel_event is not None and cancel_event.is_set():
        return None, False, ()
    pack = bundle.puzzle_pack
    if pack is None:
        return None, False, ("The offline bundle has no puzzle pack.",)
    puzzles = pack.directory / "puzzles.jsonl"
    try:
        installed = pack.pack_id in library.ids()
        current = library.open_catalog(pack.pack_id, cancel_event=cancel_event) if installed else None
        if current is None or current.manifest.version != pack.version:
            if cancel_event is not None and cancel_event.is_set():
                return None, False, ()
            if file_sha256(puzzles, cancel_event=cancel_event) != pack.puzzles_sha256:
                return None, False, ("Bundled puzzle pack SHA-256 does not match the bundle manifest.",)
            current = (library.install_revision(pack.pack_id, pack.directory, cancel_event=cancel_event) if installed
                       else library.install_catalog(pack.directory, cancel_event=cancel_event))
    except (PackCancelled, BundleCancelled):
        return None, False, ()
    except (PackError, OSError) as error:
        return None, False, (f"Bundled puzzle pack could not be installed: {error}",)
    count = len(current.puzzles)
    if count != pack.count:
        return None, False, (f"Bundled puzzle pack has {count} puzzles, expected {pack.count}.",)
    return pack.pack_id, last_pack_id in (None, DEMO_PACK_ID), ()


def provision(
    bundle: OfflineBundle, registry: EngineRegistry, library: PackLibrary | None, *,
    selected_profile_id: str | None, last_pack_id: str | None, timeout: float = 10.0,
    cancel_event: Event | None = None,
) -> ProvisioningResult:
    """Provision engine and puzzles; both parts run even if the other fails."""
    if cancel_event is not None and cancel_event.is_set():
        return ProvisioningResult()
    problems = [p for p in bundle.problems]
    if problems:
        return ProvisioningResult(problems=tuple(problems))
    engine_id, select_engine, engine_problems = provision_engine(
        bundle, registry, selected_profile_id, timeout=timeout, cancel_event=cancel_event,
    )
    if cancel_event is not None and cancel_event.is_set():
        return ProvisioningResult(engine_id, select_engine, problems=engine_problems)
    if library is None:
        pack_id, select_pack, pack_problems = None, False, ("No profile is available for the puzzle pack.",)
    else:
        pack_id, select_pack, pack_problems = provision_puzzle_pack(
            bundle, library, last_pack_id, cancel_event=cancel_event,
        )
    return ProvisioningResult(engine_id, select_engine, pack_id, select_pack, (*engine_problems, *pack_problems))


def self_check(lookup: BundleLookup, *, timeout: float = 15.0) -> dict[str, object]:
    """Verify a discovered bundle without touching any profile.

    Hashes every bundled file, runs a UCI readiness check against a transient
    engine profile and revalidates the puzzle pack. Packaging smoke tests call
    this through ``--offline-check`` on the frozen application.
    """
    report: dict[str, object] = {
        "searched": [{"origin": origin, "path": str(path)} for origin, path in lookup.searched],
        "found": lookup.bundle is not None,
        "problems": [],
    }
    problems: list[str] = []
    if lookup.error:
        problems.append(lookup.error)
    bundle = lookup.bundle
    if bundle is None:
        if not lookup.error:
            problems.append("No offline bundle found.")
        report["problems"] = problems
        report["ok"] = False
        return report
    report.update(source=bundle.source, root=str(bundle.root), platform=bundle.platform,
                  resource_revision=bundle.resource_revision)
    problems.extend(verify_bundle(bundle, deep=True))
    engine, pack = bundle.engine, bundle.puzzle_pack
    if engine is not None and not problems:
        try:
            profile = EngineProfile(
                "offline-self-check", engine.name, engine.executable, origin=BUNDLED_ORIGIN,
                declared_version=engine.version, license_id=engine.license_id,
                configured_options=_bundled_options(engine.nnue),
                resources=(engine.nnue,) if engine.nnue is not None else (),
            )
            probe = inspect_engine(profile, timeout=timeout)
        except EngineConfigError as error:
            problems.append(f"Bundled engine profile is invalid: {error}")
        else:
            report["engine"] = {"status": probe.status.value, "name": probe.advertised_name,
                                "sha256": probe.binary_sha256}
            if probe.status is not EngineAvailability.READY:
                problems.append(f"Bundled engine is not ready: {probe.error or probe.status.value}")
    if pack is not None:
        try:
            loaded = read_pack(pack.directory)
        except (OSError, PackError) as error:
            problems.append(f"Bundled puzzle pack is invalid: {error}")
        else:
            count = len(loaded.puzzles)
            report["puzzle_pack"] = {"id": loaded.manifest.pack_id, "version": loaded.manifest.version,
                                     "count": count}
            if (loaded.manifest.pack_id, loaded.manifest.version, count) != (pack.pack_id, pack.version, pack.count):
                problems.append("Bundled puzzle pack does not match the bundle manifest.")
    report["problems"] = problems
    report["ok"] = not problems
    return report
