# AVEngine Fork Modifications

This is the authoritative high-level change log for differences introduced by
the AVEngine runtime fork. It complements Git history; it does not replace it.

## Baseline inherited from M0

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

The existing Habitat `AudioSensor` still uses RLR's deprecated
single-source/single-listener C++ wrapper. No multi-source AVEngine audio API
exists yet.

## M2-SKIN-FRAME-01: glTF skin/link frame alignment

- Milestone: M2 deterministic articulated Dog runtime.
- Affected file: `src/esp/physics/bullet/BulletPhysicsManager.cpp`.
- Public API: unchanged.
- Behavior: `instantiateSkinnedModel()` checks the articulated-object
  template's `user_defined.avengine_native_gltf_skin_frame` boolean. Only when
  it is exactly `true` does it override the MP3D-oriented frame returned by
  `AssetInfo::fromPath(.glb)` with the standard identity glTF frame before
  loading the skinned render asset.
- Reason: `AssetInfo::fromPath()` assumes every `.glb` is an MP3D scene with
  `-Z` gravity. Resource loading applied that reframe to the drawable
  hierarchy but not to articulated-object links generated from the same glTF
  bind pose. The result was a deterministic 90-degree mesh/link mismatch.
- Compatibility: the correction is opt-in; by default stages, scenes, and
  existing skinned articulated objects retain upstream behavior. The upstream
  `skinned_prism` golden-image test remains pixel-exact in both poses. An
  AVEngine package may opt in only when its URDF links and glTF skin were
  authored in the same native `+Y`-up bind frame.
- Licensing: no dependency or license change.
- Verification: editable headless Bullet build `pass`; upstream C++
  `testArticulatedObjectSkinned` cases 37/38 `pass` with 0 errors and independent
  initial/posed golden-image comparisons are pixel-exact; controlled opt-in
  link-to-skin projection `pass` (identity-link inside-silhouette fraction
  improved from `0.4101` to `0.99954`, with mean distance reduced from
  `29.55 px` to `0.00046 px`); corrected Idle/Walk fixed-state renders `pass`
  for visibility and no clock advancement. Formal 75-frame M2 qualification
  remains `not_run` until the main repository's human review gate is resolved.
- Known limitation: the current research dog retains the legacy hind-leg gait
  weakness; this runtime correction fixes coordinates, not animation quality.
- Rollback: remove the opt-in branch in `instantiateSkinnedModel()`; callers
  can also omit or set the flag to `false` to recover upstream behavior.

## Planned changes are not modifications

The following approved directions are still not implemented:

- replace the deprecated RLR C++ wrapper with the modern context-based C API;
- support multiple indexed sources and listeners with per-pair impulse
  responses;
- upload explicit object meshes with material categories;
- fix and canary-test source-coordinate and reset-state hazards;
- add a fork-level articulated-animal API only if the existing public AO API is
  later proven insufficient. M2 currently keeps deterministic state mapping in
  the main AVEngine repository.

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
