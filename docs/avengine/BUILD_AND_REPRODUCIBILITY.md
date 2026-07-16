# Build and Reproducibility

This is the M0 reference procedure for reconstructing the AVEngine runtime
source and attempting a headless, audio-enabled build. A documented command is
not evidence that it passed; verification status is recorded separately in
`runtime.lock.yaml` and the main AVEngine baseline report.

## Supported reference envelope

The repository metadata requires Python 3.9 or newer, CMake 3.15 or newer,
`scikit-build-core>=0.10`, and `pybind11>=2.10`. The M0 reference environment is
Linux x86-64, Python 3.12, CMake 3.27, and Ninja. RLR supplies a precompiled
Linux x86-64 shared library; an audio-enabled build on another platform is not
established by this lock.

The root source is MIT-licensed. The audio submodule is CC BY-NC 4.0; review
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) before enabling or
redistributing audio support.

## Reconstruct the exact source

```bash
git clone --recursive \
  git@github.com:Eastforward/habitat-sim-AVEngine.git
cd habitat-sim-AVEngine
git checkout 57ee4941dc4765240f0f91f70b2c97a919bf9038
git submodule sync --recursive
git submodule update --init --recursive
git rev-parse HEAD
git submodule status --recursive
```

At the M0 governance commit, check out that commit instead of the raw upstream
baseline, then verify that the recorded upstream source and submodule pins still
match [runtime.lock.yaml](../../runtime.lock.yaml).

The source check must show the Habitat-Sim baseline
`57ee4941dc4765240f0f91f70b2c97a919bf9038` and RLR revision
`4fd446b4abb5c71fb7a232a083bbddd65f25fc6f`. A leading `+` or `-` in submodule
status is a mismatch that must be resolved, not ignored.

## Create the reference environment

```bash
conda create -y -n avengine-habitat-runtime -c conda-forge \
  python=3.12 cmake=3.27 ninja pip
conda activate avengine-habitat-runtime
python -m pip install "scikit-build-core>=0.10" "pybind11>=2.10"
python --version
cmake --version
ninja --version
```

Record resolved versions and the compiler, operating system, GPU driver, and
CUDA version when applicable. Do not substitute a different environment under
the same lock identifier without recording the deviation.

## Reference headless audio build

From a source tree without stale build products:

```bash
CMAKE_BUILD_PARALLEL_LEVEL=4 \
HABITAT_BUILD_GUI_VIEWERS=OFF \
HABITAT_WITH_BULLET=ON \
HABITAT_WITH_AUDIO=ON \
python -m pip install -e . --no-build-isolation
```

The explicit flags matter: audio defaults to off, while GUI viewers and Bullet
default to on in `pyproject.toml`. This profile disables viewers, keeps Bullet,
and enables RLR. CUDA remains off unless a separate tested profile records it.

## Observed M0 environment

The 2026-07-16 baseline attempt used Ubuntu 22.04 with Linux
`6.8.0-83-generic`, g++ 11.4.0, Conda 26.1.1, Python 3.12.13, CMake 3.27.9,
Ninja 1.13.2, scikit-build-core 1.0.3, pybind11 3.0.4, NumPy 2.3.5, and
numpy-quaternion 2024.0.13. The host exposed four NVIDIA GeForce RTX 4090 D
GPUs with driver 560.28.03, but the reference build explicitly disabled CUDA.
The machine-readable copy is in `runtime.lock.yaml`.

The Git source is the immediate child of upstream tag `v0.3.4`, while the
unchanged upstream Python metadata reports distribution version `0.3.3` in
`pyproject.toml` and `habitat_sim.__version__`. These identify different
things; neither value should be silently rewritten or presented as an
AVEngine runtime release version.

The exact build invocation used `HABITAT_WITH_BULLET`'s default `ON` value:

```bash
env HABITAT_BUILD_GUI_VIEWERS=OFF \
  HABITAT_WITH_AUDIO=ON \
  HABITAT_WITH_CUDA=OFF \
  CMAKE_BUILD_PARALLEL_LEVEL=4 \
  conda run -n avengine-habitat-runtime \
  python -m pip install -e . --no-build-isolation
```

The command's result and subsequent smoke-test statuses are recorded in the
lock and main-repository baseline report. Package resolution before the build
used the root `requirements.txt`; a future release still needs a complete
hash-pinned Python lock or SBOM.

## M0 executed results

The reference build command exited `0`. The installed binding reported
`audio_enabled=True`, `built_with_bullet=True`, and `cuda_enabled=False` when
`quaternion` was imported before `habitat_sim`. `ldd` resolved
`libRLRAudioPropagation.so` from the editable installation's `$ORIGIN` and
reported no missing shared libraries.

The import order is a real baseline defect: a fresh subprocess running only
`import habitat_sim` aborted with `free(): invalid pointer` and exit `134`.
The upstream tests explicitly import `quaternion` first as a workaround. M0
records this as `fail`; the successful workaround import does not erase it.

The following original, scene-independent test selection passed:

```bash
conda run -n avengine-habitat-runtime python -m pytest -q \
  tests/test_common_utils.py tests/test_configs.py tests/test_controls.py \
  tests/test_noise_models.py tests/test_quaternion_utils.py \
  tests/test_registry_unit.py tests/test_utils.py \
  tests/test_validators_unit.py tests/test_viz_utils.py
```

Result: `163 passed, 2 skipped` (the skips require CUDA), with one Hypothesis
collection warning.

The initial scene-dependent attempt is preserved as failure evidence: adding
`tests/test_random_seed.py` failed because `skokloster-castle.glb` was absent,
and full collection exited `139` when `test_snap_point.py` evaluated the absent
navmesh during collection. Git LFS 3.7.1 was then installed and the persistent
`HF_ENDPOINT=https://hf-mirror.com` shell setting was removed, but the official
Hugging Face Git URL still returned HTTP 504 on this machine's network route;
official API and connection probes also timed out or ended during TLS. This
separates the remaining network-route problem from the removed mirror setting.

The route was transient rather than a permanent Hugging Face or Git LFS
failure. After Git LFS 3.7.1 was also exposed on the default shell `PATH`, a
later retry with `HF_ENDPOINT` still unset succeeded for both `git ls-remote`
and a real shallow clone with LFS smudging enabled:

```bash
git lfs version
git ls-remote \
  https://huggingface.co/datasets/ai-habitat/habitat_test_scenes.git HEAD
git clone --depth 1 \
  https://huggingface.co/datasets/ai-habitat/habitat_test_scenes.git \
  /tmp/habitat_test_scenes
git -C /tmp/habitat_test_scenes lfs status
```

The clone checked out revision
`910c783fb954da8497ea5f811b843a76590ddddc`, four LFS objects, real binary
GLBs, and no pending LFS objects. Its six shared GLB/navmesh hashes exactly
match the earlier Meta archive; the additional Van Gogh PLY hash is recorded
in `runtime.lock.yaml`. The earlier 504/timeout is retained as diagnostic
history, but the final Hugging Face route status is `pass`.

The test-data blocker was resolved without a third-party mirror by using the
official Meta v1.0 archive retained in Habitat's Git history:

```bash
curl --fail --location --retry 3 --retry-all-errors \
  https://dl.fbaipublicfiles.com/habitat/habitat-test-scenes_v1.0.zip \
  -o /tmp/habitat-test-scenes_v1.0.zip
sha256sum /tmp/habitat-test-scenes_v1.0.zip
# expected: 072c053c00d8e49132e48837eea38f8b6cd19e3079c40fd705ffef12347d7302
mkdir -p data/versioned_data/habitat_test_scenes_v1.0 data/scene_datasets
unzip /tmp/habitat-test-scenes_v1.0.zip \
  -d data/versioned_data/habitat_test_scenes_v1.0
ln -s ../versioned_data/habitat_test_scenes_v1.0 \
  data/scene_datasets/habitat-test-scenes
```

The ZIP integrity check passed, all three GLBs had the binary `glTF` magic,
`tests/test_random_seed.py` passed, and full collection completed with 776
tests. Archive and per-file hashes are recorded in `runtime.lock.yaml`. These
assets remain ignored, local test inputs and are not committed or licensed by
the runtime repository.

The first complete suite could then run to completion rather than abort during
collection:

```bash
conda run -n avengine-habitat-runtime python -m pytest -q
```

Result: `27 failed, 421 passed, 329 skipped, 26410 warnings in 796.57s`.
Six failures were tutorial subprocesses whose additional MP3D example,
example-object, or Locobot inputs were not installed. The other 21 all reached
`GreedyGeodesicFollower.find_path()` and failed while iterating the Python/C++
binding result with `PyCapsule.__next__ returned NULL without setting an
exception`. The available evidence establishes a binding runtime failure, but
does not yet establish Python 3.12 or pybind11 as its root cause.

The three auxiliary packages were then downloaded from the Meta URLs declared
by this source revision. Because invoking the downloader module directly also
hits the known import-order abort, the working command imports `quaternion`
first:

```bash
conda run -n avengine-habitat-runtime python -c \
  "import quaternion; from habitat_sim.utils.datasets_download import main; \
main(['--uids','habitat_example_objects','mp3d_example_scene', \
'locobot_merged','--data-path','data','--no-replace'])"
```

All archive integrity checks passed. The exact source URLs, versions, byte
sizes, and SHA-256 values are in `runtime.lock.yaml`. Targeted reruns confirmed
that all six former asset-dependent failures now pass. A final
`python -m pytest --last-failed -q --tb=no` retained only the 21 follower
failures (`21 failed, 1 warning in 76.63s`). Thus data acquisition is no longer
the full-suite blocker, while the complete suite correctly remains `fail` until
the binding defect is diagnosed and fixed.

## Verification matrix

Run checks in increasing order and retain the complete command, environment,
exit code, and logs:

| Check | Minimum evidence |
| --- | --- |
| Source identity | Full superproject and recursive submodule revisions match the lock |
| Import smoke | `python -c "import habitat_sim; print(habitat_sim.__file__)"` exits 0 |
| Unit suite | Relevant upstream tests complete with an explicit status and failure list |
| Audio link smoke | Import and sensor construction prove the RLR shared library resolves |
| Audio canary | A controlled mesh/source/listener case produces finite, nonempty IR data |
| Coordinate canary | Known XYZ input reaches RLR without permutation or out-of-bounds access |
| Reset canary | Reset followed by use reloads simulator, geometry, material, source, and listener state |
| Material canary | Two face groups with distinct categories remain distinct at the RLR boundary |
| Multi-pair canary | Every declared source/listener pair has an independently indexed IR |
| Articulation canary | A known joint pose yields the expected world-space animal/emitter transform |

The last four checks are expected to remain unavailable until their planned
runtime changes exist. At M0, mark them `not_run` or `blocked`; never infer a
pass from compilation alone.

## Evidence and failure policy

Use only `pass`, `fail`, `blocked`, and `not_run` statuses. A missing dataset,
unsupported platform, unavailable dependency, or license restriction is
`blocked` with the reason recorded. A command that ran and failed is `fail`.
Do not delete failing logs or downgrade failures to `not_run`.

Generated build trees, wheels, shared libraries, caches, and test outputs are
not source-of-truth artifacts. Reproduction depends on committed source pins,
the resolved environment record, exact commands, and retained verification
logs.
