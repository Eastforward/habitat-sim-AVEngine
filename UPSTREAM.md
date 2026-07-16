# Upstream and Source Provenance

This repository is a narrowly scoped AVEngine fork of Habitat-Sim. It is not a
replacement project and it must preserve an auditable relationship to the
upstream source.

## Repositories and locked commits

| Role | Repository | Locked revision |
| --- | --- | --- |
| AVEngine fork (`origin`) | `git@github.com:Eastforward/habitat-sim-AVEngine.git` | `57ee4941dc4765240f0f91f70b2c97a919bf9038` at the M0 code baseline |
| Habitat-Sim (`upstream`) | `https://github.com/facebookresearch/habitat-sim.git` | `57ee4941dc4765240f0f91f70b2c97a919bf9038` |
| Upstream `v0.3.4` tag | Habitat-Sim | `24dfda7a746037f7b6b63730a02e3d05a688fff0` |
| RLR Audio Propagation submodule | `https://github.com/facebookresearch/rlr-audio-propagation` | `4fd446b4abb5c71fb7a232a083bbddd65f25fc6f` |

The locked Habitat-Sim revision is the immediate child of the `v0.3.4` tag
revision. The only upstream repository change between those two commits is the
three-line support-sunset notice added to `README.md`; there is no runtime-code
change in that interval.

The AVEngine M0 governance files are layered on top of that exact source
baseline. The lock deliberately names it `source_baseline_commit`; a Git commit
cannot contain its own resulting hash. Consumers must pin the published M0
fork commit (recorded by the main AVEngine repository) and then verify its
source-base and recursive submodule fields against this lock. See
[MODIFICATIONS.md](MODIFICATIONS.md) for the fork delta.

## Upstream synchronization policy

1. Keep `upstream` pointed at the official Habitat-Sim repository and `origin`
   pointed at the AVEngine fork.
2. Fetch upstream without rewriting published AVEngine branches.
3. Review upstream changes as an explicit merge or cherry-pick with tests and
   an entry in `MODIFICATIONS.md`.
4. Never describe a moving branch name as a reproducible runtime version; use
   the full commit and recursive submodule revisions.
5. Regenerate or review `runtime.lock.yaml` whenever the superproject or any
   submodule revision changes.

Read-only provenance checks:

```bash
git remote -v
git rev-parse HEAD
git merge-base HEAD upstream/main
git submodule status --recursive
git diff --name-status \
  24dfda7a746037f7b6b63730a02e3d05a688fff0..57ee4941dc4765240f0f91f70b2c97a919bf9038
```

## Support boundary

Meta's upstream README states that official active development and maintenance
ended beyond `v0.3.4`. AVEngine owns its fork-specific maintenance and does not
represent its changes as supported or endorsed by Meta.
