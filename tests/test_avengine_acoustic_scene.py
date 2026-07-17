# Copyright (c) Meta Platforms, Inc. and its affiliates.
# Modifications Copyright (c) AVEngine contributors.
# This source code is licensed under the MIT license found in the
# LICENSE file in the root directory of this source tree.

import json
import math
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest

# The pinned audio-enabled Habitat baseline has a known import-order hazard.
# Keep numpy-quaternion first until that separate upstream issue is resolved.
import quaternion  # noqa: F401

import habitat_sim


pytestmark = pytest.mark.skipif(
    not habitat_sim.audio_enabled, reason="Habitat was built without RLR audio"
)

MATERIAL_DATABASE = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "test_assets"
    / "audio"
    / "avengine_m3_materials.json"
)
CATEGORIES = [
    "avengine_m3_hard_surface_7f12",
    "avengine_m3_absorptive_surface_b946",
]


def _configuration():
    config = habitat_sim.RLRContextConfiguration()
    config.thread_count = 1
    config.direct_ray_count = 32
    config.indirect_ray_count = 256
    config.indirect_ray_depth = 8
    config.source_ray_count = 32
    config.source_ray_depth = 4
    config.max_diffraction_order = 0
    config.diffraction = False
    config.transmission = False
    config.max_ir_length = 0.25
    return config


def _direct_only_configuration():
    config = _configuration()
    config.indirect = False
    config.temporal_coherence = False
    return config


def _simulate_two_source_foa(reverse_add_order):
    context = habitat_sim.RLRAcousticContext(_configuration())
    context.load_acoustic_scene(str(MATERIAL_DATABASE), CATEGORIES, [_room_object()])
    sources = [
        ("source_a", [0.75, -0.1, -0.15]),
        ("source_b", [-0.65, 0.15, 0.2]),
    ]
    if reverse_add_order:
        sources.reverse()
    for source_id, position in sources:
        context.add_source(source_id, position)
    context.add_listener(
        "listener",
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        habitat_sim.RLRChannelLayoutType.Ambisonics,
        4,
    )
    return context.simulate_owned()


def _room_object(vertices_dtype=np.float32):
    return {
        "object_id": "controlled_room",
        "vertices": np.asarray(
            [
                [-2, -2, -2],
                [2, -2, -2],
                [2, 2, -2],
                [-2, 2, -2],
                [-2, -2, 2],
                [2, -2, 2],
                [2, 2, 2],
                [-2, 2, 2],
            ],
            dtype=vertices_dtype,
        ),
        "triangles": np.asarray(
            [
                [0, 1, 5],
                [0, 5, 4],
                [4, 5, 6],
                [4, 6, 7],
                [0, 4, 7],
                [0, 7, 3],
                [1, 2, 6],
                [1, 6, 5],
                [3, 7, 6],
                [3, 6, 2],
                [0, 3, 2],
                [0, 2, 1],
            ],
            dtype=np.uint32,
        ),
        "triangle_material_ids": np.asarray(
            [1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], dtype=np.uint32
        ),
        "position": [0.0, 0.0, 0.0],
        "orientation_wxyz": [1.0, 0.0, 0.0, 0.0],
    }


def test_explicit_scene_probe_owned_ir_and_rlr_readback(tmp_path):
    context = habitat_sim.RLRAcousticContext(_configuration())
    assert context.configuration.thread_count == 1
    assert context.configuration.max_ir_length == pytest.approx(0.25)
    configuration_copy = context.configuration
    configuration_copy.thread_count = 99
    assert context.configuration.thread_count == 1

    report = context.load_acoustic_scene(
        str(MATERIAL_DATABASE), CATEGORIES, [_room_object()]
    )
    assert report.object_count == 1
    assert report.vertex_count == 8
    assert report.triangle_count == 12
    assert report.material_category_count == 2
    assert report.object_ids == ["controlled_room"]
    assert report.triangle_count_by_material == {
        CATEGORIES[0]: 10,
        CATEGORIES[1]: 2,
    }
    assert report.material_upload_call_count == {
        CATEGORIES[0]: 1,
        CATEGORIES[1]: 1,
    }
    assert report.resolved_material_name_by_category == {
        CATEGORIES[0]: "AVEngine M3 hard surface",
        CATEGORIES[1]: "AVEngine M3 absorptive surface",
    }
    assert report.resolved_material_index_by_category == {
        CATEGORIES[0]: 0,
        CATEGORIES[1]: 1,
    }
    assert report.expected_material_block_count == 2
    assert report.material_database_sha1 == "03c55cf960fbf2fa9e9290875509f735f2b1f41a"
    assert (
        report.expected_world_geometry_sha1
        == "a6c2819456592f12e191040556a12dab6952b3f6"
    )
    assert report.expected_canonical_byte_count == 1325
    assert (
        report.expected_material_coefficient_sha1
        == "757d7b079ecb4ce3dc8dc3ae158ae85eaf57488b"
    )
    assert report.expected_material_coefficient_byte_count == 350
    assert [
        receipt.material_category for receipt in report.material_upload_receipts
    ] == CATEGORIES
    assert [receipt.triangle_count for receipt in report.material_upload_receipts] == [
        10,
        2,
    ]
    assert [receipt.index_count for receipt in report.material_upload_receipts] == [
        30,
        6,
    ]
    assert [
        receipt.canonical_payload_sha1 for receipt in report.material_upload_receipts
    ] == [
        "9c604766f2638fe60db331cfa4bed0ac5e00cc40",
        "0c3013febbaeacef9068bca433ca9b2978080812",
    ]
    assert len(context.material_upload_receipts) == 2

    debug_path = tmp_path / "rlr_scene_readback.obj"
    readback = context.write_scene_mesh_obj(str(debug_path))
    assert readback.verification_passed
    assert readback.world_geometry_matches
    assert readback.material_evidence_matches
    assert not readback.per_face_material_ids_available
    assert (
        readback.material_evidence_mode
        == "exact_upload_receipt_plus_resolved_coefficient_blocks"
    )
    assert readback.world_geometry_sha1 == report.expected_world_geometry_sha1
    assert readback.expected_world_geometry_sha1 == report.expected_world_geometry_sha1
    assert (readback.vertex_count, readback.expected_vertex_count) == (8, 8)
    assert (readback.triangle_count, readback.expected_triangle_count) == (12, 12)
    assert (readback.material_block_count, readback.expected_material_block_count) == (
        2,
        2,
    )
    assert readback.material_assignment_count == 12
    assert readback.canonical_byte_count == readback.expected_canonical_byte_count
    assert readback.material_coefficients_match
    assert (
        readback.material_coefficient_sha1 == report.expected_material_coefficient_sha1
    )
    assert (
        readback.expected_material_coefficient_sha1
        == report.expected_material_coefficient_sha1
    )
    assert (
        readback.material_coefficient_byte_count
        == readback.expected_material_coefficient_byte_count
    )
    debug_text = debug_path.read_text()
    assert "# Vertex Count: 8" in debug_text
    assert "# Triangle Count: 12" in debug_text
    # The pinned RLR OBJ format emits one coefficient block per material.
    # Its "Material Count" field is the face-assignment count, not the block
    # count, so blocks are counted from their contiguous indices.
    assert debug_text.count("# Material Index :") == 2

    assert context.add_source("source0", [0.0, 0.0, 0.0]) == 0
    assert (
        context.add_listener(
            "listener0",
            [1.0, 0.0, 0.0],
            [1.0, 0.0, 0.0, 0.0],
            habitat_sim.RLRChannelLayoutType.Mono,
            1,
        )
        == 0
    )
    responses = context.simulate_owned()
    assert len(responses) == 1
    response = responses[0]
    assert (response.listener_id, response.source_id) == ("listener0", "source0")
    assert response.sample_rate == pytest.approx(44100.0)
    assert response.channel_count == 1
    assert response.normalization == "not_applicable"
    assert response.coordinate_frame == "not_directional"
    assert response.layout_id == "rlr_mono_v1"
    assert response.channel_labels == ["mono"]
    samples = response.samples
    assert samples.shape == (1, response.sample_count)
    assert samples.dtype == np.float32
    assert np.isfinite(samples).all()
    assert np.any(samples != 0.0)

    # RLR invalidates its native channel pointers on the next simulate call;
    # this first returned array must remain unchanged because the adapter owns it.
    owned_snapshot = samples.copy()
    context.simulate_owned()
    np.testing.assert_array_equal(samples, owned_snapshot)

    any_hit = context.trace_ray_any_hit([0.0, 0.0, 0.0], [1.0, 0.0, 0.0], 0.01, 10.0)
    assert any_hit.hit and not any_hit.has_hit_details
    first_hit = context.trace_ray_first_hit(
        [0.0, 0.0, 0.0], [1.0, 0.0, 0.0], 0.01, 10.0
    )
    assert first_hit.hit and first_hit.has_hit_details
    assert first_hit.distance == pytest.approx(2.0, abs=1.0e-3)
    assert np.isfinite(first_hit.normal).all()
    assert np.any(np.asarray(first_hit.normal) != 0.0)
    miss = context.trace_ray_first_hit([0.0, 0.0, 0.0], [1.0, 0.0, 0.0], 0.01, 0.5)
    assert not miss.hit and not miss.has_hit_details
    assert miss.distance == 0.0 and np.isfinite(miss.distance)
    assert np.isfinite(miss.normal).all()
    assert 0.0 <= context.indirect_ray_efficiency() <= 1.0

    metrics_prefix = tmp_path / "rlr_metrics"
    metric_files = context.write_ir_metrics("listener0", "source0", str(metrics_prefix))
    assert len(metric_files) == 1
    assert Path(metric_files[0]).stat().st_size > 0

    context.reset()
    assert not context.scene_loaded
    assert (context.object_count, context.source_count, context.listener_count) == (
        0,
        0,
        0,
    )


def test_ingestion_rejects_silent_default_material_fallback():
    context = habitat_sim.RLRAcousticContext(_configuration())
    with pytest.raises(ValueError, match="silent default fallback"):
        context.load_acoustic_scene(
            str(MATERIAL_DATABASE),
            ["avengine_material_does_not_exist"],
            [_room_object()],
        )
    assert context.object_count == 0


def test_transformed_world_geometry_readback_is_byte_exact(tmp_path):
    context = habitat_sim.RLRAcousticContext(_configuration())
    room = _room_object()
    room["position"] = [1.0, 2.0, 3.0]
    room["orientation_wxyz"] = [math.sqrt(0.5), 0.0, math.sqrt(0.5), 0.0]
    upload = context.load_acoustic_scene(str(MATERIAL_DATABASE), CATEGORIES, [room])
    assert (
        upload.expected_world_geometry_sha1
        == "ec9e9e3b99cf4d7c870ba848c9f3786af362e682"
    )
    assert upload.expected_canonical_byte_count == 1281

    readback = context.write_scene_mesh_obj(str(tmp_path / "transformed.obj"))
    assert readback.verification_passed
    assert readback.world_geometry_sha1 == "ec9e9e3b99cf4d7c870ba848c9f3786af362e682"
    assert readback.canonical_byte_count == 1281


def test_multi_object_readback_restarts_material_blocks(tmp_path):
    context = habitat_sim.RLRAcousticContext(_configuration())
    hard_object = _room_object()
    hard_object["object_id"] = "hard_room_object"
    hard_object["position"] = [-5.0, 0.0, 0.0]
    hard_object["triangle_material_ids"].fill(0)
    absorptive_object = _room_object()
    absorptive_object["object_id"] = "absorptive_room_object"
    absorptive_object["position"] = [5.0, 0.0, 0.0]
    absorptive_object["triangle_material_ids"].fill(1)

    upload = context.load_acoustic_scene(
        str(MATERIAL_DATABASE), CATEGORIES, [hard_object, absorptive_object]
    )
    assert upload.expected_material_block_count == 2
    assert len(upload.material_upload_receipts) == 2

    output_path = tmp_path / "multi_object.obj"
    readback = context.write_scene_mesh_obj(str(output_path))
    assert readback.verification_passed
    assert (readback.vertex_count, readback.triangle_count) == (16, 24)
    assert readback.material_block_count == 2
    assert readback.material_assignment_count == 24
    output_text = output_path.read_text()
    assert output_text.count("# Material Index : 0") == 2
    assert output_text.count("# Vertex Count: 8") == 2


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("frequency_bands", 6, "frequencyBands must be exactly 4 or 8"),
        ("direct_sh_order", 6, "must be in \\[0, 5\\]"),
        ("indirect_ray_depth", 0, "counts and depths must be positive"),
    ],
)
def test_configuration_domains_are_rejected(field, value, message):
    configuration = _configuration()
    setattr(configuration, field, value)
    with pytest.raises(ValueError, match=message):
        habitat_sim.RLRAcousticContext(configuration)


@pytest.mark.parametrize("missing_field", ["speed", "damping"])
def test_material_database_requires_speed_and_damping(tmp_path, missing_field):
    database = json.loads(MATERIAL_DATABASE.read_text())
    del database["materials"][0][missing_field]
    path = tmp_path / f"missing_{missing_field}.json"
    path.write_text(json.dumps(database))
    context = habitat_sim.RLRAcousticContext(_configuration())
    with pytest.raises(ValueError, match=f"{missing_field}"):
        context.load_acoustic_scene(str(path), CATEGORIES, [_room_object()])


def test_material_categories_must_resolve_one_to_one(tmp_path):
    database = json.loads(MATERIAL_DATABASE.read_text())
    database["materials"] = [database["materials"][0]]
    database["materials"][0]["labels"] = CATEGORIES
    path = tmp_path / "aliased_material.json"
    path.write_text(json.dumps(database))
    context = habitat_sim.RLRAcousticContext(_configuration())
    with pytest.raises(ValueError, match="one-to-one"):
        context.load_acoustic_scene(str(path), CATEGORIES, [_room_object()])
    assert context.object_count == 0


@pytest.mark.parametrize(
    ("first_labels", "second_labels", "message"),
    [
        (["wall", "all"], ["wall"], "globally unique case-insensitively"),
        (["wall"], ["WALL"], "globally unique case-insensitively"),
        (["WALL"], None, "lowercase"),
    ],
)
def test_material_labels_are_lowercase_and_globally_unique(
    tmp_path, first_labels, second_labels, message
):
    database = json.loads(MATERIAL_DATABASE.read_text())
    database["materials"][0]["labels"] = first_labels
    if second_labels is None:
        database["materials"] = database["materials"][:1]
    else:
        database["materials"][1]["labels"] = second_labels
    path = tmp_path / "invalid_labels.json"
    path.write_text(json.dumps(database))
    room = _room_object()
    room["triangle_material_ids"].fill(0)
    context = habitat_sim.RLRAcousticContext(_configuration())
    with pytest.raises(ValueError, match=message):
        context.load_acoustic_scene(str(path), ["wall"], [room])
    assert context.object_count == 0


def test_listener_layout_contracts_are_strict():
    context = habitat_sim.RLRAcousticContext(_configuration())
    context.load_acoustic_scene(str(MATERIAL_DATABASE), CATEGORIES, [_room_object()])
    with pytest.raises(ValueError, match="exactly two channels"):
        context.add_listener(
            "bad_binaural",
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0, 0.0],
            habitat_sim.RLRChannelLayoutType.Binaural,
            1,
        )
    with pytest.raises(ValueError, match="order in \\[0, 5\\]"):
        context.add_listener(
            "bad_ambisonics",
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0, 0.0],
            habitat_sim.RLRChannelLayoutType.Ambisonics,
            2,
        )
    context.add_source("binaural_source", [0.5, 0.0, 0.0])
    context.add_listener(
        "binaural_listener",
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        habitat_sim.RLRChannelLayoutType.Binaural,
        2,
    )
    binaural = context.simulate_owned()[0]
    assert binaural.normalization == "not_applicable"
    assert binaural.coordinate_frame == "listener_local"
    assert binaural.layout_id == "rlr_binaural_lr_v1"
    assert binaural.channel_labels == ["left", "right"]


def test_multisource_foa_has_canonical_receipts_and_explicit_metadata():
    context = habitat_sim.RLRAcousticContext(_configuration())
    context.load_acoustic_scene(str(MATERIAL_DATABASE), CATEGORIES, [_room_object()])
    context.add_source("source_b", [-0.65, 0.15, 0.2], 0.02)
    context.add_source("source_a", [0.75, -0.1, -0.15])
    context.add_listener(
        "listener",
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        habitat_sim.RLRChannelLayoutType.Ambisonics,
        4,
    )

    source_receipts = context.source_registration_receipts()
    assert [receipt.source_id for receipt in source_receipts] == [
        "source_a",
        "source_b",
    ]
    assert [receipt.native_index for receipt in source_receipts] == [0, 1]
    assert not any(receipt.native_realized for receipt in source_receipts)
    assert context.source_index("source_a") == 0
    assert context.source_index("source_b") == 1
    listener_receipts = context.listener_registration_receipts()
    assert len(listener_receipts) == 1
    assert listener_receipts[0].listener_id == "listener"
    assert (
        listener_receipts[0].layout_type == habitat_sim.RLRChannelLayoutType.Ambisonics
    )
    assert listener_receipts[0].channel_count == 4
    assert not listener_receipts[0].native_realized

    responses = context.simulate_owned()
    assert [response.source_id for response in responses] == [
        "source_a",
        "source_b",
    ]
    for source_index, response in enumerate(responses):
        assert response.listener_id == "listener"
        assert response.listener_native_index == 0
        assert response.source_native_index == source_index
        assert response.layout_type == habitat_sim.RLRChannelLayoutType.Ambisonics
        assert response.channel_count == 4
        assert response.ambisonic_order == 1
        assert response.channel_ordering == "ACN"
        assert response.normalization == "N3D"
        assert response.coordinate_frame == "avengine_world"
        assert response.layout_id == "rlr_foa_acn_n3d_world_v1"
        assert response.channel_labels == ["W", "Y", "Z", "X"]
        assert response.samples.shape == (4, response.sample_count)
        assert np.isfinite(response.samples).all()
        assert np.any(response.samples != 0.0)
    assert all(
        receipt.native_realized for receipt in context.source_registration_receipts()
    )
    assert context.listener_registration_receipts()[0].native_realized


def test_full_indirect_source_order_is_byte_exact_by_source_id():
    reverse = {
        response.source_id: response for response in _simulate_two_source_foa(True)
    }
    canonical = {
        response.source_id: response for response in _simulate_two_source_foa(False)
    }
    assert reverse.keys() == canonical.keys()
    for source_id in reverse:
        assert reverse[source_id].sample_count == canonical[source_id].sample_count
        np.testing.assert_array_equal(
            reverse[source_id].samples, canonical[source_id].samples
        )


def test_endpoint_setters_keep_canonical_identity():
    context = habitat_sim.RLRAcousticContext(_direct_only_configuration())
    context.load_acoustic_scene(str(MATERIAL_DATABASE), CATEGORIES, [_room_object()])
    context.add_source("source_b", [-1.0, 0.0, 0.0])
    context.add_source("source_a", [1.0, 0.0, 0.0])
    context.add_listener(
        "listener",
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        habitat_sim.RLRChannelLayoutType.Ambisonics,
        4,
    )
    baseline = {
        response.source_id: response.samples.copy()
        for response in context.simulate_owned()
    }

    context.set_source_position("source_a", [0.0, 1.0, 0.0])
    context.set_source_radius("source_a", 0.025)
    receipts = context.source_registration_receipts()
    assert [receipt.native_index for receipt in receipts] == [0, 1]
    assert receipts[0].position == pytest.approx([0.0, 1.0, 0.0])
    assert receipts[0].radius == pytest.approx(0.025)
    assert all(receipt.native_realized for receipt in receipts)
    moved = {
        response.source_id: response.samples.copy()
        for response in context.simulate_owned()
    }
    assert not np.array_equal(baseline["source_a"], moved["source_a"])
    np.testing.assert_array_equal(baseline["source_b"], moved["source_b"])

    context.set_listener_pose("listener", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0])
    context.set_listener_radius("listener", 0.075)
    listener = context.listener_registration_receipts()[0]
    assert listener.native_index == 0
    assert listener.native_realized
    assert listener.orientation_wxyz == pytest.approx([0.0, 0.0, 1.0, 0.0])
    assert listener.radius == pytest.approx(0.075)
    assert len(context.simulate_owned()) == 2


@pytest.mark.parametrize("temporal_coherence", [False, True])
def test_reset_restarts_the_native_simulation_sequence(temporal_coherence):
    configuration = _configuration()
    configuration.temporal_coherence = temporal_coherence
    context = habitat_sim.RLRAcousticContext(configuration)

    def initialize():
        context.load_acoustic_scene(
            str(MATERIAL_DATABASE), CATEGORIES, [_room_object()]
        )
        context.add_source("source", [0.6, 0.1, -0.2])
        context.add_listener("listener", [-0.4, 0.0, 0.25], [1.0, 0.0, 0.0, 0.0])

    initialize()
    first = context.simulate_owned()[0].samples.copy()
    second = context.simulate_owned()[0].samples.copy()
    assert not np.array_equal(first, second)
    context.reset()
    initialize()
    reset_first = context.simulate_owned()[0].samples.copy()
    np.testing.assert_array_equal(first, reset_first)


def test_concurrent_simulate_and_reset_are_serialized():
    context = habitat_sim.RLRAcousticContext(_configuration())
    context.load_acoustic_scene(str(MATERIAL_DATABASE), CATEGORIES, [_room_object()])
    context.add_source("source0", [0.0, 0.0, 0.0])
    context.add_listener("listener0", [1.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0])
    barrier = threading.Barrier(3)

    def simulate():
        barrier.wait()
        try:
            return ("success", context.simulate_owned())
        except RuntimeError as error:
            assert "acoustic scene must be loaded" in str(error)
            return ("reset_first", None)

    def reset():
        barrier.wait()
        context.reset()
        return "reset"

    with ThreadPoolExecutor(max_workers=2) as executor:
        simulation_future = executor.submit(simulate)
        reset_future = executor.submit(reset)
        barrier.wait()
        assert reset_future.result(timeout=10.0) == "reset"
        outcome, responses = simulation_future.result(timeout=10.0)

    assert outcome in {"success", "reset_first"}
    if outcome == "success":
        assert len(responses) == 1 and np.isfinite(responses[0].samples).all()
    assert not context.scene_loaded
    assert (context.object_count, context.source_count, context.listener_count) == (
        0,
        0,
        0,
    )


def test_ingestion_rejects_wrong_dtype_and_incomplete_triangle_coverage():
    invalid_configuration = _configuration()
    invalid_configuration.thread_count = 0
    with pytest.raises(ValueError, match="threadCount must be positive"):
        habitat_sim.RLRAcousticContext(invalid_configuration)

    context = habitat_sim.RLRAcousticContext(_configuration())
    with pytest.raises(RuntimeError, match="acoustic scene must be loaded"):
        context.add_source("too_early", [0.0, 0.0, 0.0])
    with pytest.raises(TypeError, match="vertices has the wrong dtype"):
        context.load_acoustic_scene(
            str(MATERIAL_DATABASE), CATEGORIES, [_room_object(np.float64)]
        )

    room = _room_object()
    room["triangle_material_ids"] = room["triangle_material_ids"][:-1].copy()
    with pytest.raises(ValueError, match="exactly one material ID"):
        context.load_acoustic_scene(str(MATERIAL_DATABASE), CATEGORIES, [room])
    assert context.object_count == 0
