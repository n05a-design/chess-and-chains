# Third-party notices and provenance ledger

**Repository inventory and planned distribution components, 2026-12-04.** The notice set covers planned inputs. The exact installer inventory, native Python/Tcl/Tk runtime, bundled native libraries and selected board assets are not yet fixed. The draft component inventory is [SPDX 2.3](packaging/offline-sbom.spdx.json); planned large build inputs and their hashes are in the [resource manifest](packaging/offline-resources.json). See the [local resource verification](docs/reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md) for the latest evidence and remaining limits.

| Component / source | Current status | License reported by source | Release obligation |
| --- | --- | --- | --- |
| Stockfish 19 (`sf_19`) | Required in each future installer. Local macOS and Windows archive sizes and hashes match the manifest. A native macOS arm64 UCI smoke loaded the separate NNUE. Native Windows execution remains open | GPLv3-or-later per the pinned [upstream README](https://github.com/official-stockfish/Stockfish/blob/edb0d9db6731067ec50ce619ff372b463bc4dd5d/README.md) and [Copying.txt](https://github.com/official-stockfish/Stockfish/blob/edb0d9db6731067ec50ce619ff372b463bc4dd5d/Copying.txt) | Match each shipped binary and network to the complete corresponding source, preserve `AUTHORS`/license notices, provide source access and obtain legal review |
| python-chess | Candidate; NOT installed | GPLv3 or later per source | Incompatible with simply assuming own-only MPL terms |
| Chessnut | Candidate; NOT installed | Unlicense | Functional qualification plus provenance |
| Lichess puzzle snapshot and `lichess-core-20k` | Local snapshot and pack sizes and hashes match the manifest. All 20,000 puzzles were revalidated at minimum rating 1000. Installers are planned to include the curated pack | CC0 1.0 per [Lichess Open Database](https://database.lichess.org/#puzzles) | Keep the pinned source snapshot for reproduction; ship the complete 20,000-puzzle pack with its manifest, revision and CC0 notice |
| Glide Shell 0.13.0 and Glide Bento 0.5.2 | Integrated at the [framework pin](GLIDE_INTEGRATION_MANIFEST.json) | MPL-2.0 | Include applicable notices and source |
| User SVG pieces | Owner-created vector master, 24 derived SVGs in front and top views, two PNG atlases | MPL-2.0, approved by Tim von Trostorff on 20 November 2026 | Preserve the [master provenance](assets/chess_pieces/source_svg/masters/PROVENANCE.md) and [runtime attribution](src/chess_and_chains/ui/piece_assets/PROVENANCE.md) |
| Manufacturing Consent Regular and derived wordmark | Font binary is recorded as a source/reference, not an app runtime file. The derived wordmark remains marked `PENDING_ADR_005` in the asset register | OFL-1.1 for the upstream font per [pinned OFL.txt](https://github.com/googlefonts/manufacturing-consent-font/blob/80c3d822c2459ac0d76f8cb9d7ca1ca89a068f3b/OFL.txt); derived wordmark rights are unresolved | Resolve the derived-outline status and include the exact applicable notice if the wordmark is shipped |
| Owner logo masters | Three owner-designed SVG masters and derived runtime icons. Owner approval covers project/product use; no general third-party trademark license is asserted | Owner permission as recorded in [ADR-005](docs/decisions/ADR-005_BRAND_ASSETS.md); not an open-source license | Preserve provenance and scope; trademark clearance and final installer asset audit remain open |
| Board designs | Existing Marmor work is a documented candidate; the asset register still marks the requested original board design `NOT_PROVIDED` / `NOT_DECIDED` | Not established for the final board choice | Do not describe the final board pack as complete until the owner source and provenance are supplied and cleared |
| CairoSVG 2.9.1 | Research candidate; not a project dependency; temporary evaluation only | LGPL-3.0-or-later per PyPI | Runtime adoption requires dependency/license inventory and native Cairo packaging review |
| cairocffi 1.7.1 | Research candidate; not a project dependency; temporary evaluation only | BSD per PyPI | Native Cairo is separately required; verify exact bundled versions and notices |
| CairoSVG transitive Python dependencies | Temporary research environment only; not project dependencies | Not yet individually inventoried | Verify licenses and versions before any runtime integration |

See the [pinned resource inventory](packaging/offline-resources.json), the [license strategy](docs/legal/LICENSE_STRATEGY.md) and [asset register](docs/design/ASSET_REGISTER.csv). The 02.12.2026 local archive report records `Copying.txt`, `AUTHORS` and upstream notices in both Stockfish archives; this was not rechecked against local archive files on 03.12. The NNUE and applicable Stockfish build material remain subject to artifact-specific review.

The Python project declares no third-party runtime dependency in
`pyproject.toml`. This does **not** establish the installer BOM: the selected
Python distribution, Tcl/Tk build, bundler, bundled standard-library/native
files and their notices still require exact per-platform inventory. See the
SPDX draft and compliance report. Never treat a candidate or prior report as
an installer or legal clearance.

## W02 source check (2026-11-20)

These are versioned research references only; none is a dependency or bundled
component in this repository:

| Candidate | Verified upstream commit | License-file/source result |
| --- | --- | --- |
| Stockfish | `5d03b6e578a5eedc822e4563bdbb89e762fc2a59` | `Copying.txt`: GPLv3; upstream README lists NNUE files in distributions and describes source/license obligations |
| python-chess | `0c6bdaccfcb3b09cdbe94b0f81e948cb2a356015` | `LICENSE.txt`: GPLv3 |
| Chessnut | `8af90b93f8a10437495c65733c25cde94b615bb7` | `UNLICENSE.txt`: Unlicense; still only a rules-library candidate pending technical qualification |

Do not treat this dated check as permission to redistribute, bundle or link
these components. Re-check the exact versions and artifacts for any proposed
release.

Before release, generate a complete third-party component list with versions, hashes, license texts, downloadable source links, origin commit, and actual inventory of the exact distributable archive. **Do not guess SPDX IDs for unknown assets.**


## Gemeinsames Glide-Framework (E07-B)

Glide Shell 0.13.0 und Glide Bento 0.5.2 werden aus dem dokumentierten gemeinsamen
Snapshot bezogen. Der Code steht unter MPL-2.0. Vollständiger Lizenztext unter
[src/glide_shell/LICENSE](src/glide_shell/LICENSE). Herkunft und SHA-256-Anker
stehen im [Integrationsmanifest](GLIDE_INTEGRATION_MANIFEST.json) und in den
Teilmanifesten. Die freigegebenen Ökosystem-Markendateien behalten ihre
Produktidentität und werden im gemeinsamen Katalog unverändert geführt.
Der externe Design-Skill-Referenztext führt seine eigene MIT-Lizenz.

## UI01 dashboard artwork (2026-12-14, local candidate)

Rubik Bold (700), version 2.300, is used as static DE/EN SVG text outlines
from the owner-supplied prototype's embedded WOFF2 subset. The font itself
is not shipped as a runtime binary. The original source reports OFL-1.1;
see [OFL text](design/source/rubik-OFL.txt) and the [asset register](docs/design/ASSET_REGISTER.csv).
The owner-supplied Springer SVG and derived raster artwork are local brand
assets, not a third-party trademark license. Final distribution, exact
installer inventory and trademark clearance remain open.
