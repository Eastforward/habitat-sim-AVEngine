# Articulated-Animal Runtime Plan

Status: M2 implementation in review. The existing articulated-object API is
sufficient for explicit root/joint state application. One fork correction is
implemented as an explicit opt-in for glTF skin/link frame alignment; formal
canary qualification is pending human visual review of the hash-bound research
candidate.

## Objective

The main AVEngine repository needs deterministic animal rendering from
qualified, template-authoritative assets. This fork should provide only the
Habitat runtime behavior that cannot be expressed through existing public
articulated-object, scene-graph, or Python APIs.

An M2 `canary_qualified` animal episode must not be a rigid mesh sliding through the scene
or a free-running animation sampled independently from audio. At a requested
authoritative timeline tick, the runtime must be able to apply and report:

- root translation and orientation;
- an explicit articulated pose or deterministic animation phase;
- world transforms for named attachment points such as head, ears, or an
  declared canary acoustic emitter;
- camera/listener transforms from the same scene state;
- render and runtime diagnostics tied to exact asset and pose identities.

For the initial dataset scope, visual mouth articulation remains disabled. The
audio source may be attached near the head through an explicit emitter mapping,
but it must not be inferred from a changing mouth animation that leaks the
vocalization label.

## Repository boundary

The main repository owns asset packages, Blender qualification, skeleton and
animation metadata, emitter mappings, species labels, pose/timeline selection,
hashes, QA, and dataset admission. This fork owns only:

- missing bindings required to instantiate and address articulated animals;
- deterministic pose/transform application inside Habitat-Sim;
- world-transform queries for declared nodes/attachments;
- lifecycle, reset, rendering, and coordinate-system canaries.

`canary_qualified` permits bounded pre-M6 milestone verification (M2-M5) only.
Production dataset use requires the main repository's later M6
`approved_for_dataset` decision.

Do not embed species-specific policy, asset paths, dataset splits, or registry
rules in Habitat-Sim.

## Discovery result

The M2 capability probe against the locked upstream APIs established that:

1. a research-candidate skin can be loaded through the existing articulated-
   object manager;
2. link names, spherical joint offsets, root transforms, and exact joint
   positions are addressable through public APIs;
3. sensors can render a fixed state without stepping the simulation clock;
4. semantic anchors can be resolved independently from the package's exact
   forward kinematics; and
5. stock `.glb` frame inference rotated only the skinned drawable hierarchy by
   90 degrees relative to those links.

The first four capabilities remain in the main repository. The fifth is the
demonstrated runtime defect addressed by `M2-SKIN-FRAME-01`; it is deliberately
not a species-specific adapter. The correction is enabled only by an
articulated-object template whose `user_defined` object contains
`avengine_native_gltf_skin_frame: true`. Missing, false, or incorrectly typed
values preserve upstream behavior.

## Minimal target API, if needed

A fork-level adapter should use stable asset and instance IDs and provide
operations equivalent to:

- create/destroy an articulated animal instance from a `canary_qualified` template;
- enumerate and validate named links/joints;
- apply root transform and explicit joint values for a requested tick;
- step or sample animation only under the caller's deterministic clock;
- query world transforms for named nodes and declared emitter attachments;
- return structured errors and exact applied-state diagnostics;
- reset without retaining hidden animation, physics, or attachment state.

The adapter must not silently substitute a rigid object, T-pose slide,
shortest-path animation, inferred root height, or free-running loop.

## Coordinate and timing contract

The main timeline is authoritative. The runtime consumes an exact requested
state and does not choose a different time base. A single evaluated scene state
must feed the camera, visual animal pose, acoustic emitter, and listener
transform.

Coordinate conversion must be explicit at repository boundaries. Known-vector
and known-joint fixtures must detect axis permutation, handedness changes,
quaternion-order mistakes, root/local confusion, and unit-scale mismatch.

Because Habitat's resource manager caches render assets by filepath, the main
repository must instantiate the opt-in animal in a fresh Simulator and must not
reuse a filepath already loaded under a different frame contract. Its package
compiler and capture preflight enforce that separation.

## Acceptance gates

### Gate A: canonical asset

- one `canary_qualified` animal template loads without fallback;
- link/joint inventory matches the package contract;
- root bounds, scale, orientation, and ground contact pass controlled QA;
- mouth articulation is confirmed disabled.

### Gate B: deterministic pose

- a known joint vector produces expected link transforms;
- repeated fixed-tick evaluation yields identical transforms and images;
- reset/reload yields the same initial pose;
- the animal is visibly articulated rather than rigidly translated.

### Gate C: emitter attachment

- the declared emitter resolves to a named node plus documented local offset;
- its world transform matches an independent fixture within tolerance;
- it follows head/root motion without using a hard-coded global height;
- missing or ambiguous attachments fail M2 canary qualification.

### Gate D: audiovisual integration

- camera, listener, animal pose, and emitter share one authoritative tick;
- runtime output records asset, pose, adapter, and commit identities;
- counterfactual tests verify that disabling mouth articulation removes the
  intended visual shortcut without changing event labels;
- controlled episodes pass before the adapter is used for dataset production.

## Non-goals

This plan does not authorize raw mesh topology as the authoritative animal
model, automatic species recognition, procedural animation generation,
audio-event selection, or dataset release. Those concerns stay in the main
AVEngine repository and require their own licenses and QA evidence.
