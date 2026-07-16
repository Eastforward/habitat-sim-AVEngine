# AVEngine Runtime-Fork Architecture

Status: M0 architecture contract. This document defines repository ownership
and extension seams; it does not claim that the planned extensions are already
implemented.

## Purpose

AVEngine is a Habitat-native audiovisual dataset engine. This repository is
its low-level Habitat-Sim runtime fork. The separate
`Eastforward/AVEngine` repository is the product-facing engine and owns
dataset semantics.

The two-repository boundary prevents dataset policy from becoming an
unreviewable simulator fork:

| Runtime fork owns | Main AVEngine repository owns |
| --- | --- |
| Habitat-Sim C++ and Python binding changes | CLI and orchestration |
| renderer and sensor lifecycle changes | timeline and episode schemas |
| RLR adapter and acoustic mesh upload | asset, room, audio, and episode packages |
| articulated-object APIs required by AVEngine | deterministic sampling and content addressing |
| runtime canaries and ABI/build verification | dataset QA, admission, registry, and release |

SPEAR/Unreal and gpuRIR may remain comparison or migration backends, but they
are not the primary AVEngine runtime and do not belong in this fork.

## Locked M0 state

- Habitat-Sim source:
  `57ee4941dc4765240f0f91f70b2c97a919bf9038`.
- Upstream `v0.3.4` tag source:
  `24dfda7a746037f7b6b63730a02e3d05a688fff0`.
- RLR Audio Propagation:
  `4fd446b4abb5c71fb7a232a083bbddd65f25fc6f`.
- AVEngine runtime-code delta: none.

The current and target states must not be confused:

| Capability | M0 current state | Target milestone |
| --- | --- | --- |
| Habitat visual rendering and physics | Stock upstream behavior | M1 integration and canaries |
| Animal assets | Stock articulated/rigid-object facilities only | M2 deterministic animal adapter |
| Acoustic scene | Stock `AudioSensor` mesh-loading paths | M3 explicit packaged scene upload |
| RLR sources/listeners | Deprecated one-source/one-listener C++ wrapper | M4 modern multi-pair C API |
| Shared audiovisual timeline | No AVEngine runtime bridge | M5 authoritative-tick execution |

## Intended runtime data flow

The main repository validates a content-addressed asset, room/acoustic scene,
and episode/timeline package before invoking this runtime. The runtime then:

1. loads the declared visual scene and animal asset;
2. applies an explicit pose and transform for each requested timeline tick;
3. reports camera and emitter/listener transforms from the same scene state;
4. renders visual observations;
5. uploads validated canary acoustic geometry and material partitions;
6. computes RLR impulse responses for declared source/listener pairs;
7. returns observations and diagnostics to the main repository.

Mixing dry events, muxing video, content hashing, split construction, registry
admission, and dataset publication stay outside the runtime fork.

## Runtime invariants

Future code changes must preserve these invariants:

- Inputs are explicit; the runtime must not infer a production acoustic scene
  from renderer actor bounding boxes.
- Source, listener, camera, and animal transforms use a documented coordinate
  conversion and are derived from the same authoritative scene state.
- Runtime calls accept deterministic timeline values; no independent animation
  or audio clock is allowed to free-run.
- Acoustic material assignment remains attached to the uploaded face groups.
- Multi-source output is indexed by explicit source/listener identity, not by a
  sequential sweep masquerading as simultaneous simulation.
- A reset returns the adapter to a complete, testable initialization state.
- Visual mouth articulation is disabled for the initial dataset scope so that
  the visual stream does not leak the target vocalization label.
- Every generated record carries the exact runtime, submodule, input, and
  configuration identities required for reproduction.

## Extension seams

The audio extension belongs behind a small Habitat-facing adapter that owns an
`RLRA_Context`, maps scene objects/material groups, manages indexed sources and
listeners, and copies per-pair IRs before the next simulation invalidates their
pointers. The adapter must expose errors rather than silently falling back to a
default material or single-source mode.

The animal extension should use Habitat's articulated-object and scene-graph
facilities where they satisfy deterministic pose evaluation. Only missing
bindings or lifecycle behavior belong in this fork. Asset qualification,
species metadata, animation selection, and admission policy remain in the main
repository.

## Change control

Before merging runtime code:

1. update [MODIFICATIONS.md](../../MODIFICATIONS.md);
2. update [runtime.lock.yaml](../../runtime.lock.yaml) when source pins change;
3. run the relevant clean-build and canary matrix from
   [BUILD_AND_REPRODUCIBILITY.md](BUILD_AND_REPRODUCIBILITY.md);
4. report every test as `pass`, `fail`, `blocked`, or `not_run`;
5. confirm license and citation effects in
   [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).
