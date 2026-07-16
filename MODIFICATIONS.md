# AVEngine Fork Modifications

This is the authoritative high-level change log for differences introduced by
the AVEngine runtime fork. It complements Git history; it does not replace it.

## Current state at M0

The source baseline is Habitat-Sim
`57ee4941dc4765240f0f91f70b2c97a919bf9038`. At that baseline:

- AVEngine has made **no C++, Python, binding, shader, or build-system runtime
  changes**.
- The source tree is one commit after upstream `v0.3.4`
  (`24dfda7a746037f7b6b63730a02e3d05a688fff0`); that upstream commit changes
  only the README support-sunset notice.
- RLR Audio Propagation is the unchanged submodule at
  `4fd446b4abb5c71fb7a232a083bbddd65f25fc6f`.
- AVEngine's M0 delta consists only of fork notices, version/provenance locks,
  licensing/citation metadata, and design documents under `docs/avengine/`.

Therefore the stock Habitat-Sim behavior remains the current behavior. In
particular, the existing Habitat `AudioSensor` still uses RLR's deprecated
single-source/single-listener C++ wrapper. No multi-source AVEngine audio API or
AVEngine articulated-animal runtime adapter exists yet.

## Planned changes are not modifications

The following are approved directions but are **not implemented at M0**:

- replace the deprecated RLR C++ wrapper with the modern context-based C API;
- support multiple indexed sources and listeners with per-pair impulse
  responses;
- upload explicit object meshes with material categories;
- fix and canary-test source-coordinate and reset-state hazards;
- expose deterministic articulated-animal pose and emitter transforms needed
  by the AVEngine episode timeline.

Plans and acceptance gates are in
[AUDIO_EXTENSION_PLAN.md](docs/avengine/AUDIO_EXTENSION_PLAN.md) and
[ARTICULATED_ANIMAL_RUNTIME_PLAN.md](docs/avengine/ARTICULATED_ANIMAL_RUNTIME_PLAN.md).

## Required entry format for future runtime changes

Every runtime-code change must add an entry containing:

- AVEngine issue or milestone;
- affected files and public API;
- upstream base and resulting commit;
- compatibility and licensing impact;
- tests run, with explicit `pass`, `fail`, `blocked`, or `not_run` status;
- known limitations and rollback path.

Do not mark a planned feature as implemented until its code, tests, and
reproducible verification evidence are committed.
