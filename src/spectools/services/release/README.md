# Release

`spectools release` builds and publishes the specs that `spectools.yaml` marks for release. Run it from the repository whose specs it releases.

- `build [--snapshot]`: render each release spec into `build/dist/<name>.yaml`, with its Stainless config as `build/dist/<name>.stainless.yml`. Without `--snapshot`, the git checkout must be clean and a spec is built only when the latest `<audience>/` tag points at `HEAD`. With it, a spec whose tag is behind `HEAD` gets a `-next` version suffix.
- `publish --tag <tag> --spec <path>`: publish one built spec to GitHub Releases.

## Configuration

`spectools.yaml` at the repository root names the GitHub repository, sets each audience's versioning, and gives each released spec a `release` entry:

```yaml
repository: mirurobotics/openapi
audiences:
  platform: date-train
specs:
  - path: apis/apps/backend-server/platform/openapi.gen.yaml
    stainless: tools/stainless/platform.yml
    release:
      name: platform
  - path: apis/apps/webhooks/openapi.gen.yaml
    release:
      name: webhooks
      audience: platform
```

- `name` names the output files: `<name>.yaml`, `<name>.stainless.yml` and `<name>.changelog.*`.
- `audience` is the tag prefix, `name` by default: a release is tagged `<audience>/<version>`. Two specs may share an audience.
- `audiences` maps each audience to `date-train` or `semver` (below).
- `repository` (`owner/name`) is where releases are published and what `x-git-commit` links to.

Each released source spec needs an `info` block, and `build` replaces `$API_VERSION$`, `$RELEASE_VERSION$` and `$API_GIT_COMMIT$` in it. Each audience needs a `<audience>/<version>` tag before `build` can run.

## Version format

An audience mapped to `date-train` in `audiences` uses **date+train versioning**. The format is:

```text
YYYY-MM-DD.<train>[.N][-channel.N]
```

| Component | Required | Description | Example |
|-----------|----------|-------------|---------|
| `YYYY-MM-DD` | Yes | Release date | `2026-02-24` |
| `<train>` | Yes | Lowercase release train name | `yukon` |
| `.N` | No | Same-day collision counter (starts at 1) | `.2` |
| `-channel.N` | No | Prerelease channel and iteration | `-beta.1`, `-alpha.3`, `-rc.1` |

**Examples:**

- `2026-02-24.yukon` — stable release
- `2026-02-24.yukon.2` — second release on the same date and train
- `2026-02-24.yukon-beta.1` — first beta prerelease
- `2026-02-24.yukon.2-rc.1` — release candidate with collision suffix

Semver tags (e.g., `v1.2.3`) are rejected for date+train releases.

### API semver

An audience mapped to `semver` in `audiences` uses **API semver** instead of date+train. The format has two shapes based on stability tier:

**Beta (major 0):** three components — `v0.<MINOR>.<PATCH>[-channel[.N]]`

| Component | Required | Description | Example |
|-----------|----------|-------------|---------|
| `v0` | Yes | Beta stability tier | `v0` |
| `.<MINOR>` | Yes | Minor version | `.1`, `.3` |
| `.<PATCH>` | Yes | Patch version | `.0`, `.2` |
| `-channel[.N]` | No | Prerelease channel and iteration | `-alpha.1`, `-beta.1`, `-rc.2` |

**Stable (major 1+):** two components — `v<MAJOR>.<MINOR>[-channel[.N]]`

| Component | Required | Description | Example |
|-----------|----------|-------------|---------|
| `v<MAJOR>` | Yes | Stable major version (1+) | `v1`, `v2` |
| `.<MINOR>` | Yes | Contract revision within the major | `.0`, `.3` |
| `-channel[.N]` | No | Prerelease channel and iteration | `-alpha.1`, `-beta.1`, `-rc.2` |

**Examples:**

- `v0.1.0` — first public release of the beta API
- `v0.1.2` — patch fix to the beta API
- `v0.2.0` — second minor revision of the beta API
- `v1.0` — first stable release
- `v1.3` — fourth revision of the stable API
- `v2.0` — first release of the next stable major
- `v0.1.0-alpha.1` — first alpha for v0.1.0
- `v0.1.0-beta.1` — first beta for v0.1.0
- `v1.0-rc.1` — first release candidate for v1.0

All tagged versions without a channel suffix are public releases (including `v0.x.y`). Prereleases use `-alpha[.N]`, `-beta[.N]`, or `-rc[.N]`.

## Release body

`publish` creates a GitHub Release that includes the spec YAML as a downloadable asset and, when the audience has a prior release, a body with three parts:

- **Changes**: the commits since the prior release that changed the published spec's source file, grouped into Breaking changes (`type!:`), Features (`feat`), Fixes (`fix`) and Other, one line per commit subject. When none did, one line says so.
- **API Changes**: the matching changelog asset (see below) without its title. When the body would exceed 120,000 characters, a link to the asset replaces it, which leaves room for the summary under GitHub's 125,000-character limit.
- A **Full Changelog** compare link from the prior release's tag to this one.

The prior release is the most recent stable release for a stable tag (the `changelog.stable` baseline), and the most recent release of any kind for a prerelease or a first stable release (the `changelog.latest` baseline). A first release for an audience has an empty body.

## Changelog assets

The publish step generates a per-audience API surface diff against **two** baselines and uploads four files alongside `spec.yaml`:

- `changelog.stable.md` / `changelog.stable.html` — diff against the most recent **stable** (non-prerelease) prior release for the audience.
- `changelog.latest.md` / `changelog.latest.html` — diff against the most recent prior release of any kind (stable or pre-release) for the audience, excluding the current release itself.

- Generation requires (a) a previous GitHub Release for the same audience tag prefix in the matching baseline category and (b) `oasdiff` on `PATH`.
- Mechanism: `oasdiff changelog <prev-spec.yaml> <new-spec.yaml> -f markdown` (and `-f html`), post-processed in pure Python to insert a `## API Changes` section heading after the title, demote per-endpoint `## ` headings to `### `, and rewrite the H1 / `<title>` / `<div class="title">` to `API Changelog: <old-tag> (<old-short>) -> <new-tag> (<new-short>)`.
- Output is written to `build/dist/<name>.changelog.stable.{md,html}` and `build/dist/<name>.changelog.latest.{md,html}` and uploaded under those names, labelled without the `<name>.` prefix. `spec.yaml` and `stainless.yml` are labels too: the spec and Stainless assets keep their `<name>.yaml` and `<name>.stainless.yml` file names.
- Every release diffs against two baselines: (a) the most recent stable (non-prerelease) prior release for the audience, producing the `changelog.stable` pair, and (b) the most recent prior release of any kind, producing the `changelog.latest` pair. For a stable release whose immediate predecessor is also stable, the two pairs are byte-identical (both files are still emitted so consumers can rely on a stable filename).
- A first-stable release for an audience that has prior pre-releases but no prior stable release emits **only** the `changelog.latest` pair; the `changelog.stable` pair is omitted.
- First-time releases for an audience (no prior release of any kind) skip both pairs and print `No prior release for audience '<a>'; skipping changelog generation.`; the publish itself still succeeds.
- Failures during generation (binary missing, oasdiff non-zero exit, prior-asset download failure) abort the publish before any GitHub Release is created. If the first pair succeeds and the second fails, the first pair's files remain on disk but are never uploaded; the next attempt overwrites them.

## Prerequisites for publish

- An [`oasdiff`](https://github.com/oasdiff/oasdiff) binary on `PATH` for changelog asset generation.
- A `GITHUB_TOKEN` environment variable with write access to the repository.
