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

## M3-RLR-CONTEXT-01: explicit acoustic scene adapter

- Milestone: M3 explicit acoustic scene and verified materials.
- Affected API: `esp::audio::RLRAcousticContext` and the matching Python
  `habitat_sim.RLRAcousticContext` surface documented in
  [AVENGINE_ACOUSTIC_CONTEXT.md](docs/AVENGINE_ACOUSTIC_CONTEXT.md).
- Behavior: an AVEngine-owned RAII adapter uses RLR's modern context C API,
  strictly validates explicit object meshes, poses, per-triangle material
  coverage, and exact material labels, then uploads the complete scene
  transactionally from a byte-verified private material-database snapshot. A
  single mutex serializes all native operations and state reads. It copies IR
  storage immediately, rejects non-finite IR or first-hit data, canonicalizes
  and byte-compares expected world geometry with the exact bytes of RLR's
  private, owner-only OBJ snapshot before copying that snapshot to the caller
  path, records exact successful per-material index-upload receipts, exposes
  and byte-compares strictly parsed native coefficient blocks against resolved
  database curves in object/upload order, exposes RLR ray/readback diagnostics,
  and returns the actual per-channel files created by `RLRA_WriteIRMetrics`.
- Compatibility: the adapter is compiled only with `BUILD_WITH_AUDIO`; the
  stock Habitat `AudioSensor` remains unchanged. Non-audio Python builds expose
  the capability flag and `None` placeholders. Existing callers are unaffected.
- M4 boundary: stable named source/listener and all-pairs IR primitives exist
  so M4 can build on them, but modern multi-source/listener qualification,
  timeline integration, and M4 acceptance evidence are not part of this entry.
- Licensing: no new dependency or license change; the already pinned RLR
  submodule and its restrictions remain covered by `THIRD_PARTY_NOTICES.md`.
- Verification: audio-enabled binding build/install `pass`; C++
  `RLRAcousticContextTest` 8 cases `pass`; Python
  `tests/test_avengine_acoustic_scene.py` 16 cases `pass`; Ruff, `py_compile`,
  and `git diff --check` `pass`. Evidence covers exact upload receipts, actual
  transformed OBJ bytes/hashes and material blocks, owned finite IR, finite
  hit/miss ray results, strict coefficient parsing and tamper detection,
  strict configuration/database/error paths, concurrent reset safety, reset,
  and actual metrics output paths.
- Known limitations: RLR ray simulation is stochastic, and the pinned binary
  supports its documented Linux x86-64 target. Acoustic effects must be judged
  statistically rather than by byte-identical IR hashes. Its OBJ readback has
  six-decimal geometry precision and no per-face material-category IDs, so
  material proof combines successful exact upload receipts, resolved database
  bindings, material coefficient blocks, and assignment counts instead of
  treating random OBJ vertex colors as authoritative face labels.
- Rollback: remove the conditional adapter sources/bindings/tests and the
  `habitat_sim.audio` exports; the stock `AudioSensor` path is independent.

## M4-RLR-ENDPOINTS-01: deterministic named endpoints and raw FOA

- Milestone: fork-side M4 multi-source native acoustic boundary.
- Affected API: `esp::audio::RLRAcousticContext`,
  `habitat_sim.RLRAcousticContext`, endpoint receipt types, and
  `RLROwnedIR` metadata.
- Behavior: named sources and listeners are held as logical receipts and
  realized lazily in canonical unsigned-byte ID order. All-pairs IR output is
  routed in canonical listener-major/source-minor order and records both IDs
  and native indices. Explicit source/listener pose and radius setters preserve
  realized indices. Adding an endpoint creates a complete canonical rebuild
  boundary. Four-channel raw Ambisonics is qualified as ACN/N3D,
  world-aligned `W,Y,Z,X`, with the exact `avengine_world` coordinate-frame and
  `rlr_foa_acn_n3d_world_v1` layout identifiers plus runtime channel-count
  validation. Mono and binaural carry their own stable layout/frame IDs.
- Native state policy: repeated simulations advance RLR's stochastic sequence
  regardless of temporal-coherence mode. A full context `reset`, scene reload,
  and identical endpoint registration recreates the same first simulation;
  the pinned RLR API has no exposed seed control.
- Compatibility: existing mono and single-source calls remain valid. The
  stock Habitat `AudioSensor` is unchanged. An earlier `add_*` return value can
  change after adding a lexicographically earlier endpoint, so callers should
  query the final receipt/index mapping after registration.
- Licensing: no dependency or license change.
- Verification: audio-enabled binding and native test build `pass`; C++
  `RLRAcousticContextTest` 13 cases / 211 checks `pass`; Python
  `tests/test_avengine_acoustic_scene.py` 21 cases `pass`. Evidence includes a
  two-source/one-listener FOA canary, exact full-indirect invariance under
  reversed source insertion, stable setter routing, reset parity under both
  temporal modes, and FOA axis/order/N3D checks.
- Known limitations: this entry exposes native IRs only. It does not create dry
  stems, convolved mixtures, HRTF-decoded binaural audio, or muxed video. Raw
  FOA is world-aligned, so listener rotation must be applied downstream.
- Rollback: remove the receipt/state-machine additions and M4 bindings/tests;
  the M3 explicit scene ingestion and stock `AudioSensor` remain independent.

## Planned changes are not modifications

The following approved directions are still not implemented:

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
