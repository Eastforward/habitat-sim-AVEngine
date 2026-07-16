# Audio Extension Plan

Status: M0 design and risk register. No AVEngine audio code is implemented.

## Why the stock adapter is insufficient

At Habitat-Sim commit
`57ee4941dc4765240f0f91f70b2c97a919bf9038`, `AudioSensor` stores a
`std::unique_ptr<RLRAudioPropagation::Simulator>`. The pinned RLR header marks
that C++ class deprecated and states that it is limited to one source and one
listener and may have ABI-compatibility problems. Calling `AddSource` or
`AddListener` again repositions the first entry rather than creating another.

That behavior cannot represent a simultaneous, explicitly indexed AVEngine
episode with multiple animals, event sources, or listeners. Sequentially
moving the single source is not equivalent to a multi-source scene and must not
be labeled as such.

## M0 high-risk findings

These findings are anchored to the locked source and require canaries before
the audio path can be admitted:

1. `src/esp/sensor/AudioSensor.cpp` constructs the RLR source from
   `lastSourcePos_[1]`, `[2]`, and `[3]`. `lastSourcePos_` is a
   `Magnum::Vector3`, so index `3` is outside the valid three components and
   component `0` is omitted. Depending on build mode, this may assert or cause
   invalid/undefined coordinate data.
2. `AudioSensor::reset()` nulls `audioSimulator_` and clears the cached impulse
   response, but does not restore `newInitialization_`, `newSource_`, or
   `audioMaterialsJsonSet_`. A recreated simulator can therefore retain flags
   that say geometry, source, or materials are already initialized when the new
   context is empty.
3. Stock material behavior depends on Habitat's semantic-mesh path; otherwise
   it loads the render mesh with a default material. That is not sufficient
   evidence that an explicit AVEngine per-face acoustic material partition was
   uploaded.

These are documented risks, not claims about observed dataset output. The
coordinate and reset cases need small executable regression tests before any
larger acoustic benchmark is meaningful.

## Target RLR interface

The pinned RLR header exposes a modern C API that can express the required
model:

- `RLRA_CreateContext` and `RLRA_DestroyContext` for explicit lifecycle;
- `RLRA_AddSource` / `RLRA_SetSourcePosition` for indexed sources;
- `RLRA_AddListener`, position, orientation, radius, and HRTF setters for
  indexed listeners;
- `RLRA_AddObject`, object transforms, `RLRA_AddMeshVertices`, repeated
  `RLRA_AddMeshIndices` calls with material-category names, and
  `RLRA_FinalizeObjectMesh` for explicit acoustic geometry;
- `RLRA_Simulate` for all source/listener pairs;
- `RLRA_GetIRChannelCount`, `RLRA_GetIRSampleCount`, and `RLRA_GetIRChannel`
  for per-pair retrieval.

The returned IR-channel pointer remains valid only until the next simulation,
so the Habitat adapter must copy or consume it within that lifetime.

## Proposed adapter boundary

Implement a small RAII-owned C++ adapter rather than exposing raw handles
directly to dataset code. It should:

1. validate RLR errors at every call and attach AVEngine object/source/listener
   identifiers to diagnostics;
2. create/reset/destroy the entire context without stale flags;
3. preserve an explicit coordinate-conversion function covered by known-vector
   tests;
4. upload each acoustic object and its material face groups from the declared
   room package;
5. manage stable indexed sources and listeners;
6. run one simulation for the declared scene state;
7. return owned IR buffers keyed by `(listener_id, source_id, channel)` plus
   sample rate and simulation metadata.

The main AVEngine repository remains responsible for dry-event scheduling,
convolution/mixing policy, waveform provenance, and final timeline alignment.

## Delivery gates

### Gate A: lifecycle and correctness canaries

- exact XYZ round-trip at the RLR boundary;
- reset/reinitialize parity with fresh construction;
- invalid handle/index/material inputs return visible failures;
- repeated simulation has defined buffer ownership.

### Gate B: explicit geometry and materials

- controlled room dimensions agree with visual geometry within declared
  tolerance;
- at least two material face groups arrive as distinct RLR categories;
- default-material fallback is opt-in and recorded, never silent;
- bounding-box shells are rejected as production acoustic geometry.

### Gate C: multi-pair behavior

- two sources and two listeners yield four addressable IR pairs;
- pair order is deterministic and tied to IDs;
- moving one source changes its pairs without identity swapping;
- one-source output remains compatible with an explicitly documented legacy
  comparison, not with the deprecated wrapper API.

### Gate D: AVEngine integration

- source and listener transforms come from the authoritative episode tick;
- animal emitters use approved world-space attachment points;
- the runtime emits exact source/config/material hashes and RLR revision;
- controlled acoustic QA passes before M4 is declared complete.

## Non-goals for this fork

This plan does not add audio-event synthesis, source-asset licensing, room
package authoring, dataset registry logic, or publication policy to
Habitat-Sim. It also does not assert that RLR's CC BY-NC 4.0 terms permit a
particular commercial use.
