# Report: brand icon + release workflow

**Verdict: DONE.** Brand icon checked and documented, release workflow, `hacs.json` zip settings and `docs/RELEASING.md` added. All 54 tests pass, every workflow YAML and JSON file parses, and the local zip has `manifest.json` and `brand/` at its root. Nothing committed, tagged or released.

## Rules check

| Rule | Status |
|---|---|
| No git write commands (add/commit/mv/push/tag); status only via `git --no-optional-locks status` | Kept. Read-only git only (`status`, `diff`, `check-ignore`, all with `--no-optional-locks` where it applies). |
| Never delete files | Kept. Nothing deleted. The local zip is at `/tmp/somnus-zip-check/somnus.zip`, outside the repo, and was left in place. |
| The three icon files not overwritten or regenerated | Kept. The sha256 hashes before and after the run are identical (below). They were only read. |
| Integration version stays 0.1.2; no release or tag | Kept. `manifest.json` was not touched (still `"version": "0.1.2"`). No release or tag. |
| Report in this file, not summarised in chat | Kept. |

sha256 **before**:

```
ff97320f6221ad480a5b1c35aa7925f4d56c1541dabefa94ee8a12faf5c34d91  custom_components/somnus/brand/icon.png
a8502750d8cca4e0aa2e946eb162070f702f019144f2d6aee6c325604ae0cfe0  custom_components/somnus/brand/icon@2x.png
9fb47be88eb5367b2e4652bbf718bdce75a03b4b00ba7316ae2103219d22bd34  docs/brand/icon.svg
```

sha256 **after**:

```
ff97320f6221ad480a5b1c35aa7925f4d56c1541dabefa94ee8a12faf5c34d91  custom_components/somnus/brand/icon.png
a8502750d8cca4e0aa2e946eb162070f702f019144f2d6aee6c325604ae0cfe0  custom_components/somnus/brand/icon@2x.png
9fb47be88eb5367b2e4652bbf718bdce75a03b4b00ba7316ae2103219d22bd34  docs/brand/icon.svg
```

`diff` of the two lists: no output, so the hashes are **IDENTICAL**.

## 1. Brand icon

PNG check (Pillow in `.venv`; `sips` gives the same results: pixelWidth/Height 256 and 512, hasAlpha yes, samplesPerPixel 4, format png):

```
custom_components/somnus/brand/icon.png: format=PNG mode=RGBA size=256x256 square=True alpha_min=0 alpha_max=255 fully_transparent_px=43525/65536 corner_alpha=0
custom_components/somnus/brand/icon@2x.png: format=PNG mode=RGBA size=512x512 square=True alpha_min=0 alpha_max=255 fully_transparent_px=176259/262144 corner_alpha=0
```

Both files are square RGBA PNGs at the right sizes, with real transparency (alpha 0 at the corners, and about 66% of pixels fully transparent).

Nothing excludes `brand/`:
- `.gitignore` only ignores Python and editor artefacts. `git check-ignore -v` on all three icon files printed nothing (exit 1 means not ignored).
- `manifest.json` has no file list, and HA finds `brand/` by convention.
- No test, workflow or config mentions `brand` except the `ignore: brands` line in `hacs.yml`, which refers to the HACS brands-repo check and not to the folder.
- `hassfest` validates the integration directory, and none of its checks remove extra folders. This can only be confirmed when CI runs (see the last section).

No code change was needed.

Edits:
- `CHANGELOG.md`: added a `## [Unreleased]` section with `### Added` and "Integration icon (shown on HA 2026.3 and later)." above `## [0.1.2] - unreleased`.
- `.github/workflows/hacs.yml`: `ignore: brands` kept. The comment now says the icons ship in the integration's own `brand/` folder (`custom_components/somnus/brand/`, loaded by HA 2026.3 and later), so the HACS "brands" check is skipped deliberately.

## 2. Release workflow

- `.github/workflows/release.yml` runs `on: release: types: [published]` with `permissions: contents: write`. Its only action is `actions/checkout@v4`. The steps:
  1. Strip a leading `v` from the release tag and compare the result with `"version"` in `custom_components/somnus/manifest.json`, read with `python3`'s json module. On a mismatch the step fails with an `::error::` that names both values and the file.
  2. `cd custom_components/somnus && zip -r "$GITHUB_WORKSPACE/somnus.zip" . -x '*__pycache__*' '*.pyc'`, then `unzip -l` the result for the log.
  3. `gh release upload "$TAG" somnus.zip --clobber` with `GH_TOKEN: ${{ github.token }}`.
  - The tag is passed in through `env` (`TAG: ${{ github.event.release.tag_name }}`) and never pasted directly into the shell scripts, so a crafted tag name cannot inject commands.
- `hacs.json`: added `"zip_release": true` and `"filename": "somnus.zip"`. The existing keys (`name`, `homeassistant`, `render_readme`) are unchanged.
- `docs/RELEASING.md`: the steps are bump the manifest version and CHANGELOG, commit and push, then `gh release create vX.Y.Z --title "vX.Y.Z" --notes-file <file with the CHANGELOG section>`. The workflow then checks the tag and attaches the zip.

## 3. Checks

### Test suite (raw output, unfiltered)

```
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-8.3.4, pluggy-1.7.0
rootdir: /Users/matthew/Projects/ha-somnus
configfile: pyproject.toml
testpaths: tests
plugins: asyncio-0.24.0, cov-6.0.0, github-actions-annotate-failures-0.2.0, respx-0.21.1, pytest_freezer-0.4.8, sugar-1.0.0, socket-0.7.0, picked-0.5.0, aiohttp-1.0.5, syrupy-4.8.0, anyio-4.16.0, timeout-2.3.1, unordered-0.6.1, xdist-3.6.1, requests-mock-1.12.1, homeassistant-custom-component-0.13.205
asyncio: mode=Mode.AUTO, default_loop_scope=function
collected 54 items

tests/test_binary_sensor_diagnostics.py ...                              [  5%]
tests/test_climate.py ......................                             [ 46%]
tests/test_config_flow.py .........                                      [ 62%]
tests/test_coordinator.py ......                                         [ 74%]
tests/test_repairs.py ........                                           [ 88%]
tests/test_sensor.py ......                                              [100%]

============================== 54 passed in 1.39s ==============================
PYTEST_EXIT=0
```

### YAML / JSON parse, tag-check simulation, zip build (raw)

The tag check below runs the workflow's shell logic locally against the real `manifest.json`. The zip was built from the working tree with the same command the workflow uses. The working tree has a local `__pycache__` (CI's fresh checkout would not), so the exclusion was actually exercised.

```
== parse ==
YAML OK .github/workflows/hacs.yml | on: {'push': None, 'pull_request': None, 'schedule': [{'cron': '0 0 * * 1'}], 'workflow_dispatch': None}
YAML OK .github/workflows/release.yml | on: {'release': {'types': ['published']}}
YAML OK .github/workflows/hassfest.yml | on: {'push': None, 'pull_request': None, 'schedule': [{'cron': '0 0 * * 1'}], 'workflow_dispatch': None}
JSON OK hacs.json
JSON OK custom_components/somnus/manifest.json
JSON OK custom_components/somnus/strings.json
JSON OK custom_components/somnus/translations/en.json
permissions: {'contents': 'write'}
uses: ['actions/checkout@v4']

== tag check simulation (same shell logic as workflow) ==
Tag v0.1.2 matches manifest version 0.1.2.
TAG=v0.1.2 exit=0
Tag 0.1.2 matches manifest version 0.1.2.
TAG=0.1.2 exit=0
::error::Release tag 'v0.1.3' (version '0.1.3') does not match "version": "0.1.2" in custom_components/somnus/manifest.json. Bump the manifest or retag the release.
TAG=v0.1.3 exit=1

== zip build ==
zip exit 0
Archive:  /tmp/somnus-zip-check/somnus.zip
  Length      Date    Time    Name
---------  ---------- -----   ----
     4118  12-10-2026 15:04   coordinator.py
     3478  12-10-2026 15:02   sensor.py
     1298  12-10-2026 13:54   diagnostics.py
        0  12-10-2026 15:51   brand/
    18518  12-10-2026 15:51   brand/icon.png
    32953  12-10-2026 15:51   brand/icon@2x.png
     2721  12-10-2026 15:04   __init__.py
     4703  12-10-2026 13:54   api.py
      349  12-10-2026 15:02   manifest.json
     4236  12-10-2026 15:02   strings.json
     1080  12-10-2026 13:54   entity.py
     2224  12-10-2026 15:02   binary_sensor.py
     6939  12-10-2026 15:02   climate.py
        0  12-10-2026 13:55   translations/
     4236  12-10-2026 15:02   translations/en.json
     1352  12-10-2026 15:02   const.py
     5610  12-10-2026 13:55   config_flow.py
---------                     -------
    93815                     17 files
pycache/pyc entries: 0
root manifest.json: 1  brand at root: 3
local __pycache__ present in source dir (so exclusion was exercised): custom_components/somnus/__pycache__
somnus.zip in repo: ls: somnus.zip: No such file or directory
```

### `git --no-optional-locks status`

Taken before this report was written. The report itself, `docs/REPORT-brand-release.md`, is also untracked now.

```
On branch main
Your branch is up to date with 'origin/main'.

Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   .github/workflows/hacs.yml
	modified:   CHANGELOG.md
	modified:   hacs.json

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	.github/workflows/release.yml
	custom_components/somnus/brand/
	docs/RELEASING.md
	docs/brand/

no changes added to commit (use "git add" and/or "git commit -a")
```

### `git --no-optional-locks diff --stat`

Covers tracked files only. The untracked new files are `.github/workflows/release.yml`, `docs/RELEASING.md` and this report.

```
 .github/workflows/hacs.yml | 6 ++++--
 CHANGELOG.md               | 6 ++++++
 hacs.json                  | 4 +++-
 3 files changed, 13 insertions(+), 3 deletions(-)
```

## Deviations from the spec

- **CHANGELOG "Unreleased":** the file had no Unreleased section. `0.1.2` itself is marked "unreleased" and the version stays 0.1.2, so I added a new `## [Unreleased]` section, as Keep a Changelog does, instead of putting the line under `[0.1.2]`. If the icon is meant to ship in 0.1.2, move the line into that section and drop the empty heading.
- Otherwise none.

## Notes for the maintainer

- **`brand/` is untracked.** `custom_components/somnus/brand/` and `docs/brand/` are not committed yet. The release workflow zips the checked-out tag, so the icons appear in `somnus.zip` only if they are committed before the release is created.
- The icon files have mode `600` (`-rw-------`), and zip keeps those permissions. HA extracts and reads them as its own user, so this should not matter, but `chmod 644` before committing would match the other files. I left the files alone, per the rules.
- Once `zip_release` is set, HACS installs from the release asset, so **releases created before this workflow existed have no `somnus.zip`**. HACS will fail to install those versions unless a zip is attached by hand or the release is re-published. Only releases published from now on get the asset.

## Not verifiable until a real release is published

- That the `release` / `published` trigger fires and `contents: write` lets `gh release upload` attach the asset with `github.token` (for example, no org or repo policy limits the token to read-only).
- That `zip` and `gh` are on the `ubuntu-latest` runner as expected (both are preinstalled today).
- That HACS accepts `zip_release` / `filename`, downloads `somnus.zip` and installs it into `custom_components/somnus/`, and that the `hacs/action` validation still passes with the new keys.
- That HA 2026.3+ actually shows the icon from `brand/` in Settings → Devices & services. The test suite runs HA 2025.1, which predates brand-folder loading, so no local test covers it.
- That hassfest on CI accepts the `brand/` folder.
- The mismatch failure path in CI. It was only simulated locally (see above).
