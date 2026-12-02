# Third-party notices and provenance ledger

**Repository inventory and planned distribution components, 2026-12-02.** The Python package uses the original rules and mock engine, the owner's pieces, and the Connected System runtime assets. Design sources and their individual attribution are recorded in the [asset register](docs/design/ASSET_REGISTER.csv).

| Component / source | Current status | License reported by source | Release obligation |
| --- | --- | --- | --- |
| Stockfish 19 (`sf_19`) | Local UCI subprocess. Required in future installers. Checked binary archives and corresponding source inputs are staged separately | GPLv3 per [upstream README and Copying](https://github.com/official-stockfish/Stockfish/tree/sf_19) | Exact binary/source/NNUE inventory and legal review before redistribution |
| python-chess | Candidate; NOT installed | GPLv3 or later per source | Incompatible with simply assuming own-only MPL terms |
| Chessnut | Candidate; NOT installed | Unlicense | Functional qualification plus provenance |
| Lichess puzzle snapshot and `lichess-core-20k` | Verified build inputs from the 2026-11-28 export, required in future installers | CC0 1.0 per [Lichess Open Database](https://database.lichess.org/#puzzles) | Ship the complete 20,000-puzzle pack with source, release revision, and CC0 notice |
| Glide Shell 0.12.0 and Glide Bento 0.5.1 | Integrated at the [framework pin](GLIDE_INTEGRATION_MANIFEST.json) | MPL-2.0 | Include applicable notices and source |
| User SVG pieces | Owner-created vector master, 24 derived SVGs in front and top views, two PNG atlases | MPL-2.0, approved by Tim von Trostorff on 20 November 2026 | Preserve the [master provenance](assets/chess_pieces/source_svg/masters/PROVENANCE.md) and [runtime attribution](src/chess_and_chains/ui/piece_assets/PROVENANCE.md) |
| Manufacturing Consent Regular | Wordmark source and derived SVG outline and PNG in the app. A separate version 3.000 font file is stored among the historical design sources. | OFL-1.1 per [upstream at 80c3d82](https://github.com/googlefonts/manufacturing-consent-font/blob/80c3d822c2459ac0d76f8cb9d7ca1ca89a068f3b/OFL.txt) | The repository archive includes the supplied license text. The installed application uses the rendered wordmark. Both font hashes are recorded in the [asset register](docs/design/ASSET_REGISTER.csv). |
| CairoSVG 2.9.1 | Research candidate; not a project dependency; temporary evaluation only | LGPL-3.0-or-later per PyPI | Runtime adoption requires dependency/license inventory and native Cairo packaging review |
| cairocffi 1.7.1 | Research candidate; not a project dependency; temporary evaluation only | BSD per PyPI | Native Cairo is separately required; verify exact bundled versions and notices |
| CairoSVG transitive Python dependencies | Temporary research environment only; not project dependencies | Not yet individually inventoried | Verify licenses and versions before any runtime integration |

See the [pinned resource inventory](packaging/offline-resources.json), the [license strategy](docs/legal/LICENSE_STRATEGY.md) and [asset register](docs/design/ASSET_REGISTER.csv). The Stockfish archives retain `Copying.txt`, `AUTHORS` and upstream notices. The NNUE and applicable Stockfish build material are covered by the artifact-specific review.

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

Glide Shell 0.12.0 und Glide Bento 0.5.1 werden aus dem dokumentierten gemeinsamen
Snapshot bezogen. Der Code steht unter MPL-2.0. Vollständiger Lizenztext unter
[src/glide_shell/LICENSE](src/glide_shell/LICENSE). Herkunft und SHA-256-Anker
stehen im [Integrationsmanifest](GLIDE_INTEGRATION_MANIFEST.json) und in den
Teilmanifesten. Die freigegebenen Ökosystem-Markendateien behalten ihre
Produktidentität und werden im gemeinsamen Katalog unverändert geführt.
Der externe Design-Skill-Referenztext führt seine eigene MIT-Lizenz.
