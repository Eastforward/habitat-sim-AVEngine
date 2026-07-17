# AVEngine Explicit Acoustic Context

## Status and milestone boundary

The audio-enabled AVEngine Habitat-Sim fork has a tested adapter over the
modern, context-based `RLRA_*` C API. M3 uses it to upload explicit acoustic
geometry with verified per-triangle materials and to obtain native RLR
readback and diagnostics. The fork-side M4 extension adds deterministic named
multi-source/listener registration, explicit endpoint update APIs, all-pairs
owned IR routing, and a qualified raw FOA contract.

This is the native acoustic boundary, not the complete AVEngine media
pipeline. Actor/event timeline ownership, dry-audio stems, convolution,
mixture WAV files, binaural decoding, and video muxing remain caller-side
milestone work. The M4 acceptance path uses two or more named sources and
exactly one FOA listener even though this generic adapter supports multiple
listeners.

## Python surface

Audio capability is explicit:

```python
import quaternion  # Import first for the pinned baseline's known import order.
import habitat_sim

if not habitat_sim.audio_enabled:
    raise RuntimeError("Habitat-Sim was built without RLR audio")

configuration = habitat_sim.RLRContextConfiguration()
configuration.thread_count = 1
context = habitat_sim.RLRAcousticContext(configuration)
```

The constructor copies and freezes the effective configuration. Reading
`context.configuration` returns another copy, never a mutable reference into
the live context. AVEngine accepts 4 or 8 frequency bands, SH orders 0 through
5, strictly positive ray counts and depths, diffraction order 0 through 10,
and finite positive rate/length/scale values. Listener layouts are also
closed: mono is one channel, binaural is two, and ambisonics is a perfect
square encoding order 0 through 5.

`load_acoustic_scene(material_database_json, material_categories, objects)`
requires every object dictionary to contain exactly these keys:

- `object_id`: a unique non-empty string;
- `vertices`: C-contiguous `numpy.float32[N, 3]`;
- `triangles`: C-contiguous `numpy.uint32[M, 3]`;
- `triangle_material_ids`: C-contiguous `numpy.uint32[M]`;
- `position`: three finite world-space values;
- `orientation_wxyz`: a finite normalized quaternion in `[w, x, y, z]` order.

Every triangle must have one valid material ID. Every declared category must
be used and must uniquely resolve to an exact label in the supplied RLR JSON
database. Category-to-database resolution is one-to-one, so two categories
cannot silently alias the same RLR material entry. Unknown categories are
rejected before native upload, preventing RLR's silent default-material
fallback. Labels must be non-empty lowercase strings and are globally unique
case-insensitively, closing substring-score bias from duplicate exact labels.
A failed upload is transactional and does not replace the previously admitted
context.

Each material must have a non-empty name and labels plus valid absorption,
scattering, transmission, damping, and finite positive speed fields. The JSON
file is read once, validated from those exact bytes, copied to an exclusive
owner-only snapshot, verified byte-for-byte, and that snapshot is supplied to
RLR. The upload receipt records the SHA-1 of the exact source bytes; changing
the caller's path after the read cannot change the native upload.

The returned receipt independently reports object, vertex, triangle, and
material-category counts, object IDs, and triangle counts by material. For
native readback, `write_scene_mesh_obj(path)` exports RLR's world-space OBJ;
the pinned format writes one `# Material Index :` coefficient section per
successful non-empty material upload within each object and a
material-assignment count, but no per-face category IDs. Material indices
restart at zero for each object; each object then has one local count header
and geometry payload whose face indices remain in the file-global vertex
space.

`write_scene_mesh_obj(path)` returns `RLRSceneReadbackReport`. RLR first writes
to an exclusive owner-only temporary directory. The adapter reads that file
once, verifies those exact bytes, then copies the same bytes to the requested
path. Consequently replacing or modifying the caller path cannot change the
evidence being evaluated. The adapter parses RLR's exported vertices and
triangular faces, ignores its intentionally random vertex colors,
canonicalizes world-space geometry at the OBJ format's six-decimal precision,
and compares the canonical bytes directly with bytes independently built from
the uploaded local vertices and object poses. Both SHA-1 values and byte counts
are returned as durable evidence. Material evidence combines exact successful
`RLRA_AddMeshIndices` receipts (including category, face count, and canonical
index-payload hash), exact category-to-JSON material bindings, exported
material blocks, and the exported assignment count. `verification_passed`
requires both geometry and material evidence. Every exported absorption,
scattering, and transmission coefficient is parsed with contiguous indices and
finite `[0, 1]` values. Its canonical fingerprint is compared byte-for-byte,
at the OBJ's six-decimal precision, with the resolved database curves in exact
object/upload order. Because RLR does not export per-face material IDs, this
limitation is explicit as
`per_face_material_ids_available == False`; the adapter does not infer them
from random vertex colors.

## Simulation and diagnostics

The available operations are:

- `add_source(source_id, position, radius=0.0)`;
- `add_listener(listener_id, position, orientation_wxyz, ...)`;
- `set_source_position(source_id, position)` and
  `set_source_radius(source_id, radius)`;
- `set_listener_pose(listener_id, position, orientation_wxyz)` and
  `set_listener_radius(listener_id, radius)`;
- `source_registration_receipts()` and
  `listener_registration_receipts()`;
- `simulate_owned()`, returning copied float32 channel-major IR arrays that
  remain valid after later RLR calls;
- `trace_ray_any_hit(...)` and `trace_ray_first_hit(...)` after simulation;
- `indirect_ray_efficiency()`;
- `write_ir_metrics(listener_id, source_id, output_path_prefix)`;
- `reset()`.

### Named endpoint and pair-routing contract

Source and listener IDs are non-empty and unique within their respective
namespaces. Registration is first stored as logical state. Before the next
simulation, native endpoints are rebuilt in canonical lexicographic order over
the IDs' unsigned UTF-8 bytes. This removes the pinned RLR binary's observable
dependence on source insertion order. `simulate_owned()` returns listener-major,
source-minor pairs in that same canonical order, with both stable IDs and
native indices attached to every `RLROwnedIR`.

Adding an endpoint marks all receipts `native_realized == False` until the
next simulation performs the complete canonical rebuild. Because adding a
lexicographically earlier ID can change prior indices, callers should use
`source_index()`, `listener_index()`, or the registration receipts after their
endpoint set is declared instead of retaining an earlier `add_*()` return
value. Updating an already realized endpoint through a `set_*` API does not
change its native index or rebuild the endpoint set; this preserves the native
temporal sequence. A failed native update makes the endpoint set dirty so the
next simulation restores a complete known logical state.

### Raw FOA contract

For an Ambisonics listener with four channels, `RLROwnedIR` reports:

- `layout_type == RLRChannelLayoutType.Ambisonics`;
- `ambisonic_order == 1`;
- `channel_ordering == "ACN"`;
- `normalization == "N3D"`;
- `coordinate_frame == "avengine_world"`;
- `layout_id == "rlr_foa_acn_n3d_world_v1"`;
- `channel_labels == ["W", "Y", "Z", "X"]`.

The channel labels correspond to ACN indices 0 through 3. The first-order
directional peak has magnitude `sqrt(3)` relative to W under N3D. RLR's raw
Ambisonics remain world-aligned: `+X` is right, `+Y` is up, and `+Z` is back
(`-Z` forward). Rotating the listener does not rotate these FOA channels.
Downstream binaural decoding must therefore apply the intended listener/head
orientation explicitly and must record the HRTF used.

Mono responses report `["mono"]`, `normalization == "not_applicable"`,
`coordinate_frame == "not_directional"`, and
`layout_id == "rlr_mono_v1"`. Binaural responses report native
`["left", "right"]` labels, `normalization == "not_applicable"`,
`coordinate_frame == "listener_local"`, and
`layout_id == "rlr_binaural_lr_v1"`. The adapter validates that RLR's returned
channel count exactly matches the declared listener layout before copying
samples.

IR samples are checked for finiteness before they cross the adapter boundary.
A first-hit result contains a finite metric distance and finite, non-zero
normal. RLR explicitly returns this surface normal un-normalized, so its
magnitude depends on the hit triangle geometry and must not be tested against
unit length. A miss uses finite zero sentinels with `hit == False` and
`has_hit_details == False`. Any-hit intentionally supplies only its boolean;
its distance and normal are also finite zero sentinels.

`write_ir_metrics` treats its last argument as a prefix because that is how the
pinned RLR binary behaves. It verifies and returns the actual files named
`<prefix> chN metrics.txt` rather than returning the requested prefix.

Habitat and RLR share `+X` right, `+Y` up, and `-Z` forward for this adapter.
Scale and shear are not pose parameters in the RLR API and must be baked into
the uploaded vertices. The pinned RLR API exposes no random-seed control.
Every repeated `simulate_owned()` advances its native stochastic sequence,
including when temporal coherence is disabled. `reset()`, followed by the
same scene load and canonical endpoint registration, recreates the same first
simulation byte-for-byte for both temporal-coherence modes under the locked
runtime/configuration. Therefore a canonical rerender must use this full reset
boundary; ordinary timeline updates must use the endpoint setters. Material-
effect canaries still compare an effect against within-condition variance
instead of requiring repeated simulations in one live context to match.

Every operation and every state read on one `RLRAcousticContext` uses the same
mutex. This includes simulation, readback, rays, reset, counts, configuration,
and destruction, so Python calls that release the GIL cannot race a reset into
an RLR use-after-free. Different context instances remain independent.

## Verification

From an audio-enabled build tree:

```bash
cmake --build build/cp312-cp312-linux_x86_64 \
  --target habitat_sim_bindings RLRAcousticContextTest
ctest --test-dir build/cp312-cp312-linux_x86_64 \
  -R '^RLRAcousticContextTest$' --output-on-failure
python -m pytest -q tests/test_avengine_acoustic_scene.py
```

The tests cover strict configuration/material admission and rejected fallback,
exact upload receipts, non-identity transformed canonical OBJ bytes and hashes,
native material blocks and coefficient fingerprints, adversarial coefficient
and index tampering, copied finite IR, finite hit and miss ray results, actual
RLR metrics paths, concurrent simulation/reset and reset/getter stress, 2x1
FOA all-pairs routing, canonical source-order invariance, stable endpoint
updates, reset/temporal sequence policy, and FOA axis/order/normalization
canaries.
