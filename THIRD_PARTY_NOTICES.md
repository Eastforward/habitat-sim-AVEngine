# Third-Party Notices

This file summarizes the most important provenance, license, and citation
boundaries for the AVEngine Habitat-Sim runtime fork. It is not legal advice
and it does not replace the license text distributed with each component.

## Habitat-Sim

The main Habitat-Sim source tree is copyright Meta Platforms, Inc. and its
affiliates and is distributed under the MIT License in [LICENSE](LICENSE). An
exact M0 snapshot is retained at
[`LICENSES/Habitat-Sim-MIT.txt`](LICENSES/Habitat-Sim-MIT.txt), SHA-256
`2d4c3d00d67067461412a2d9a2f3f8b7b9cda62b3db501e4b6844ccf35c949aa`.
AVEngine fork documentation and future modifications to MIT-licensed files do
not remove the original copyright notice or license conditions.

Source baseline:
`57ee4941dc4765240f0f91f70b2c97a919bf9038`.

## RLR Audio Propagation

`src/deps/rlr-audio-propagation` is a separate Git submodule, pinned at
`4fd446b4abb5c71fb7a232a083bbddd65f25fc6f`. It distributes headers and a
precompiled Linux x86-64 audio-propagation library under Creative Commons
Attribution-NonCommercial 4.0 International (CC BY-NC 4.0). Its complete terms
are in
[`src/deps/rlr-audio-propagation/LICENSE`](src/deps/rlr-audio-propagation/LICENSE).
The exact M0 snapshot at
[`LICENSES/RLR-CC-BY-NC-4.0.txt`](LICENSES/RLR-CC-BY-NC-4.0.txt) has SHA-256
`a7950c0fed88e9a177617e3836e9dc0ae4f4a96e59b15c3706de38ace171aca4`.

The repository-level MIT License does **not** relicense RLR. In particular,
RLR's noncommercial restriction must be evaluated before distributing or using
an audio-enabled AVEngine runtime in a commercial context. Builds without RLR
audio remain subject to the licenses of the components they include.

RLR and Habitat audio work should cite SoundSpaces 2.0; see
[CITATIONS.bib](CITATIONS.bib) and the submodule README.

## Other Git submodules and dependencies

The following is the M0 source-tree inventory. Exact full revisions are in
[runtime.lock.yaml](runtime.lock.yaml); nested directories and bundled test
assets can carry additional terms, so this table is not a license override.

| Component | Revision prefix | Principal terms / caution |
| --- | --- | --- |
| RapidJSON | `73063f5` | principally MIT; bundled areas also contain BSD and JSON License material |
| Magnum | `70b0d76` | MIT |
| Corrade | `451284c` | MIT; examples include Unlicense/public-domain material |
| Magnum Plugins | `393b7cb` | MIT; individual plugins retain extra third-party notices |
| Magnum bindings/integration | `45811bb` / `6fca807` | retain their repository notices |
| pybind11 | `a2e59f0` | BSD-3-Clause |
| Assimp | `c8dafe0` | BSD-3-Clause; do not redistribute `test/models-nonbsd` indiscriminately |
| GLFW | `7b6aead` | zlib/libpng |
| Recast Navigation | `6dc1667` | zlib |
| Bullet3 | `2c204c4` | core zlib; Extras, ThirdPartyLibs, and model data need separate review |
| OpenEXR | `68d9e1e` | BSD-3-Clause |
| Zstandard | `f8745da` | dual BSD/GPLv2; AVEngine distribution should use and document the BSD option |
| TinyObjLoader | `e52dfdb` | MIT; audit nested/example material before bundling |
| m.css | `0e5161f` | MIT |

Before publishing a binary or dataset-generation container, inventory only the
components actually included, retain their notices, and verify every applicable
term. Python requirements are not yet represented by a complete resolved lock
and SBOM, so no claim is made that every transitive Python package uses one
license.

## Repository demonstration assets

Code terms do not automatically apply to media. The source tree includes or
references demonstration resources with separate notices, including a MIT BRDF
lookup table, a MIT ProggyClean font, a CC0 Poly Haven HDR, and CC BY 4.0 King's
Hall and Van Gogh Room assets. Verify and retain the adjacent asset notices if
any of these are included in a build, test bundle, paper artifact, or container.

## Research attribution

The code license and scholarly attribution are separate obligations. Research
using this fork should cite the relevant Habitat papers and, when the audio path
is used, SoundSpaces 2.0. Citation records are supplied in
[CITATION.cff](CITATION.cff) and [CITATIONS.bib](CITATIONS.bib).

## Assets and datasets

This runtime repository does not grant rights to scenes, meshes, animal assets,
audio recordings, HRTFs, or datasets loaded by AVEngine. Those inputs require
their own provenance and license records in the AVEngine dataset repository.

The M0 test run locally installed the official Habitat test-scenes v1.0 ZIP
from `dl.fbaipublicfiles.com`; it is ignored and is not redistributed by this
fork. The current official Hugging Face dataset card labels the collection CC
BY-NC 4.0 and identifies additional asset sources, including Sketchfab and
Replica. The archive URL, SHA-256, file hashes, and local-only policy are
recorded in `runtime.lock.yaml`. The run also installed the MP3D example,
Habitat example-object, and Locobot demonstration packages from the Meta URLs
declared in the pinned downloader. They are likewise ignored local test inputs;
this repository makes no redistribution or relicensing claim for them.
