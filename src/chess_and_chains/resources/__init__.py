"""Central, cross-platform resource discovery, integrity checks, and diagnostics."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from .manager import (
    ENV_ENGINE_PATH,
    ENV_LM_STUDIO_MODEL,
    ENV_LM_STUDIO_URL,
    ENV_PUZZLE_PACK_DIR,
    ENV_RESOURCES_DIR,
    ResourceDescriptor,
    ResourceDiagnostic,
    ResourceKind,
    ResourceManager,
    ResourceStatus,
)

__all__ = [
    "ENV_ENGINE_PATH",
    "ENV_LM_STUDIO_MODEL",
    "ENV_LM_STUDIO_URL",
    "ENV_PUZZLE_PACK_DIR",
    "ENV_RESOURCES_DIR",
    "ResourceDescriptor",
    "ResourceDiagnostic",
    "ResourceKind",
    "ResourceManager",
    "ResourceStatus",
]
