DONE: all four parts done, all checks pass. Nothing committed; version stays 0.1.2.

# Report: ha-somnus before 0.1.3 (CI & coverage, HACS check, entity icons, README)

Run on 2026-12-11, on the local Mac (.venv: Python 3.12.13, Home Assistant 2025.1.4,
pytest-homeassistant-custom-component 0.13.205).

## 1. Verdict

**DONE.** Gate passed, Parts 1 to 4 done, every local check passes (58 tests, 98% coverage).

## 2. Gate check

All 7 checks passed. Raw output:

### 1. git --no-optional-locks status

```
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```

No staged or modified tracked files. Untracked files: none (`tests/__pycache__` is ignored by git).

### 2. git rev-parse HEAD origin/main

```
19059c57061846e318d787fb856e14fef96f95d0
19059c57061846e318d787fb856e14fef96f95d0
```

The two SHAs match.

### 3. manifest.json version

```
$ grep -n '"version"' custom_components/somnus/manifest.json
11:  "version": "0.1.2"
```

### 4. CHANGELOG.md [Unreleased] is not empty

```
## [Unreleased]

### Changed

- Device page shows the manufacturer as Somnus Lab and the model as Sleep Pad.
  Entity IDs are unchanged.

```

### 5. icons.json does not exist yet

```
$ ls -la custom_components/somnus/icons.json
ls: custom_components/somnus/icons.json: No such file or directory
```

### 6. README headings

```
$ grep -nx '## Repairs notice' README.md
113:## Repairs notice
$ grep -nx '## License' README.md
129:## License
$ grep -n '^## Automation examples\|^## Known limits\|^## Remove the integration' README.md
(no output; exit 1)
```

Exactly one of each. None of the three new headings were there yet.

### 7. .venv/bin/python -m pytest (baseline)

**Baseline: 54 passed, 0 failed.**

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

============================== 54 passed in 1.34s ==============================
exit 0
```

## 3. Parts

### Part 1: weekly CI on newest HA & coverage

Changes:

- **New `tests/ha_compat.py`.** It uses `importlib.util.find_spec("pytest_homeassistant")` to choose between
  `pytest_homeassistant.common` / `pytest_homeassistant.test_util.aiohttp` and
  `pytest_homeassistant_custom_component.common` / `.test_util.aiohttp`. It imports
  `MockConfigEntry`, `async_fire_time_changed` and `AiohttpClientMocker`, has no try/except ImportError,
  defines `__all__`, and its docstring says why.
- **Test imports.** In the 7 existing test files, the `pytest_homeassistant_custom_component` imports
  became `from .ha_compat import ...`. Nothing else in the tests changed.
- **`pyproject.toml`.** Added `addopts = "-p no:respx"` and `pythonpath = ["."]` to the existing
  `[tool.pytest.ini_options]`, plus `[tool.coverage.run] source` and `[tool.coverage.report] show_missing = true`.
  There is no `fail_under`.
- **`.github/workflows/tests.yml`:**
  - Added `schedule: cron "0 0 * * 1"`. push, pull_request and workflow_dispatch stay.
  - The "HA 2025.1 (minimum)" entry is unchanged.
  - "HA latest" became "HA newest": Python 3.14, `install: pytest-homeassistant pytest-cov`, unpinned, with a rewritten comment.
  - New step "Show Home Assistant version".
  - Tests now run with `python -m pytest --cov --cov-report=term-missing`.
  - New last step "Coverage summary": `if: always()`, and it runs only when `.coverage` exists.
  - `permissions: contents: read` and `fail-fast: false` are unchanged. No new actions.

The minimum job still gets pytest-cov: pytest-homeassistant-custom-component 0.13.205 requires
`pytest-cov==6.0.0`, `coverage==7.6.8` and `respx==0.21.1` (checked with importlib.metadata in .venv). So
`--cov` and `-p no:respx` both work there.

Diff (workflows, pyproject, tests):

```diff
diff --git a/.github/workflows/hacs.yml b/.github/workflows/hacs.yml
index ba0a009..66a1f52 100644
--- a/.github/workflows/hacs.yml
+++ b/.github/workflows/hacs.yml
@@ -14,8 +14,3 @@ jobs:
       - uses: hacs/action@main
         with:
           category: integration
-          # Icons now ship in the integration's own brand/ folder
-          # (custom_components/somnus/brand/, loaded by HA 2026.3 and later),
-          # so the HACS "brands" check (home-assistant/brands) is skipped
-          # deliberately.
-          ignore: brands
diff --git a/.github/workflows/tests.yml b/.github/workflows/tests.yml
index 48a8e34..5f76a09 100644
--- a/.github/workflows/tests.yml
+++ b/.github/workflows/tests.yml
@@ -3,6 +3,8 @@ name: Tests
 on:
   push:
   pull_request:
+  schedule:
+    - cron: "0 0 * * 1"
   workflow_dispatch:
 
 permissions:
@@ -24,13 +26,18 @@ jobs:
             install: >-
               -r requirements_test.txt
               pytest-homeassistant-custom-component==0.13.205
-          # Newest pytest-homeassistant-custom-component on PyPI when this was
-          # written (Home Assistant 2026.10.4, Requires-Python >=3.14).
+          # Newest Home Assistant, through Home Assistant's own
+          # pytest-homeassistant package (its version is the HA version).
+          # pytest-homeassistant-custom-component is frozen at Home Assistant
+          # 2026.10.4, so it can't test newer releases. Unpinned on purpose:
+          # the weekly scheduled run catches a Home Assistant release that
+          # breaks the integration. pytest-homeassistant does not bring
+          # pytest-cov, so it is installed here.
           # requirements_test.txt is not used here: its pycares==4.4.0 pin is
           # only for HA 2025.1 and conflicts with aiodns 4.x (pycares>=5).
-          - name: HA latest
+          - name: HA newest
             python: "3.14"
-            install: pytest-homeassistant-custom-component==0.13.375
+            install: pytest-homeassistant pytest-cov
     steps:
       - uses: actions/checkout@v4
 
@@ -43,5 +50,20 @@ jobs:
           python -m pip install --upgrade pip
           python -m pip install ${{ matrix.install }}
 
+      - name: Show Home Assistant version
+        run: |
+          python --version
+          python -c "import homeassistant.const as c; print(c.__version__)"
+          py_version="$(python -c 'import platform; print(platform.python_version())')"
+          ha_version="$(python -c 'import homeassistant.const as c; print(c.__version__)')"
+          echo "Home Assistant ${ha_version} on Python ${py_version}" >> "$GITHUB_STEP_SUMMARY"
+
       - name: Run tests
-        run: python -m pytest
+        run: python -m pytest --cov --cov-report=term-missing
+
+      - name: Coverage summary
+        if: always()
+        run: |
+          if [ -f .coverage ]; then
+            python -m coverage report --format=markdown >> "$GITHUB_STEP_SUMMARY"
+          fi
diff --git a/pyproject.toml b/pyproject.toml
index 105bcac..75457d3 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -2,3 +2,11 @@
 asyncio_mode = "auto"
 asyncio_default_fixture_loop_scope = "function"
 testpaths = ["tests"]
+addopts = "-p no:respx"
+pythonpath = ["."]
+
+[tool.coverage.run]
+source = ["custom_components/somnus"]
+
+[tool.coverage.report]
+show_missing = true
diff --git a/tests/conftest.py b/tests/conftest.py
index a4e2d2b..4e316c5 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -7,8 +7,7 @@ from pathlib import Path
 from typing import Any
 
 import pytest
-from pytest_homeassistant_custom_component.common import MockConfigEntry
-from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
+from .ha_compat import AiohttpClientMocker, MockConfigEntry
 
 from homeassistant.const import CONF_HOST, CONF_PORT
 from homeassistant.core import HomeAssistant
diff --git a/tests/test_binary_sensor_diagnostics.py b/tests/test_binary_sensor_diagnostics.py
index 77c05a1..84a3b64 100644
--- a/tests/test_binary_sensor_diagnostics.py
+++ b/tests/test_binary_sensor_diagnostics.py
@@ -2,7 +2,7 @@
 
 from __future__ import annotations
 
-from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
+from .ha_compat import AiohttpClientMocker
 
 from homeassistant.core import HomeAssistant
 
diff --git a/tests/test_climate.py b/tests/test_climate.py
index f8e4678..217a361 100644
--- a/tests/test_climate.py
+++ b/tests/test_climate.py
@@ -6,7 +6,7 @@ import importlib
 
 import aiohttp
 import pytest
-from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
+from .ha_compat import AiohttpClientMocker
 
 from homeassistant.components.climate import (
     ATTR_HVAC_MODE,
diff --git a/tests/test_config_flow.py b/tests/test_config_flow.py
index 3db3a58..4671602 100644
--- a/tests/test_config_flow.py
+++ b/tests/test_config_flow.py
@@ -3,7 +3,7 @@
 from __future__ import annotations
 
 import aiohttp
-from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
+from .ha_compat import AiohttpClientMocker
 
 from homeassistant import config_entries
 from homeassistant.const import CONF_HOST, CONF_PORT
diff --git a/tests/test_coordinator.py b/tests/test_coordinator.py
index be551ed..a9b9602 100644
--- a/tests/test_coordinator.py
+++ b/tests/test_coordinator.py
@@ -4,8 +4,7 @@ from __future__ import annotations
 
 import aiohttp
 from freezegun.api import FrozenDateTimeFactory
-from pytest_homeassistant_custom_component.common import async_fire_time_changed
-from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
+from .ha_compat import AiohttpClientMocker, async_fire_time_changed
 
 from homeassistant.config_entries import ConfigEntryState
 from homeassistant.const import STATE_UNAVAILABLE
diff --git a/tests/test_repairs.py b/tests/test_repairs.py
index cb91078..61ed8c8 100644
--- a/tests/test_repairs.py
+++ b/tests/test_repairs.py
@@ -10,8 +10,7 @@ from pathlib import Path
 import aiohttp
 import pytest
 from freezegun.api import FrozenDateTimeFactory
-from pytest_homeassistant_custom_component.common import async_fire_time_changed
-from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
+from .ha_compat import AiohttpClientMocker, async_fire_time_changed
 
 from homeassistant.config_entries import ConfigEntryState
 from homeassistant.const import STATE_UNAVAILABLE
diff --git a/tests/test_sensor.py b/tests/test_sensor.py
index a8017cd..52ae41f 100644
--- a/tests/test_sensor.py
+++ b/tests/test_sensor.py
@@ -3,7 +3,7 @@
 from __future__ import annotations
 
 import pytest
-from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
+from .ha_compat import AiohttpClientMocker
 
 from homeassistant.const import STATE_UNKNOWN, UnitOfTemperature
 from homeassistant.core import HomeAssistant
```

Part 1 checks (raw):

```
$ grep -rn pytest_homeassistant_custom_component tests
tests/ha_compat.py:24:    from pytest_homeassistant_custom_component.common import (
tests/ha_compat.py:28:    from pytest_homeassistant_custom_component.test_util.aiohttp import (
exit 0
$ .venv/bin/python -m pytest --cov --cov-report=term-missing
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-8.3.4, pluggy-1.7.0
rootdir: /Users/matthew/Projects/ha-somnus
configfile: pyproject.toml
testpaths: tests
plugins: asyncio-0.24.0, cov-6.0.0, github-actions-annotate-failures-0.2.0, pytest_freezer-0.4.8, sugar-1.0.0, socket-0.7.0, picked-0.5.0, aiohttp-1.0.5, syrupy-4.8.0, anyio-4.16.0, timeout-2.3.1, unordered-0.6.1, xdist-3.6.1, requests-mock-1.12.1, homeassistant-custom-component-0.13.205
asyncio: mode=Mode.AUTO, default_loop_scope=function
collected 54 items

tests/test_binary_sensor_diagnostics.py ...                              [  5%]
tests/test_climate.py ......................                             [ 46%]
tests/test_config_flow.py .........                                      [ 62%]
tests/test_coordinator.py ......                                         [ 74%]
tests/test_repairs.py ........                                           [ 88%]
tests/test_sensor.py ......                                              [100%]

--------- coverage: platform darwin, python 3.12.13-final-0 ----------
Name                                        Stmts   Miss  Cover   Missing
-------------------------------------------------------------------------
custom_components/somnus/__init__.py           30      0   100%
custom_components/somnus/api.py                68      4    94%   69, 71, 84, 94
custom_components/somnus/binary_sensor.py      32      0   100%
custom_components/somnus/climate.py            90      0   100%
custom_components/somnus/config_flow.py        76      3    96%   61-63
custom_components/somnus/const.py              22      0   100%
custom_components/somnus/coordinator.py        48      0   100%
custom_components/somnus/diagnostics.py        10      0   100%
custom_components/somnus/entity.py             12      0   100%
custom_components/somnus/sensor.py             31      0   100%
-------------------------------------------------------------------------
TOTAL                                         419      7    98%


============================== 54 passed in 2.15s ==============================
exit 0
```

`grep` matches only `tests/ha_compat.py`. Tests pass: 54 passed with coverage.

### Part 2: HACS check runs every check

- **`.github/workflows/hacs.yml`.** Removed `ignore: brands` and the 4 comment lines above it. Nothing else
  changed: the diff above shows 5 lines removed, and the file parses with no `ignore` key (see final checks).
- **CHANGELOG.md.** Read again before editing. Added the HACS line under `### Changed` in `## [Unreleased]`,
  wrapped at about 79 columns with a two-space continuation, like the file's other entries.

### Part 3: entity icons

- **New `custom_components/somnus/icons.json`.** The exact content from the spec: 2-space indent, newline at the end.
- **New `tests/test_icons.py`.** 4 async tests. They read icons.json and strings.json from disk and set nothing up:
  - every icon matches `^mdi:[a-z0-9-]+$`;
  - every icons.json platform/key exists in strings.json;
  - every binary_sensor and sensor key in strings.json has an icon (climate exempt);
  - no state icon equals its default.
- **CHANGELOG.md.** Read again before editing. Added `### Added` above `### Changed` under `## [Unreleased]`,
  with the icons line, wrapped like the file's other entries.

MDI name check (3b):

- **Source:** the official `@mdi/svg` package. The version is from `https://registry.npmjs.org/@mdi/svg/latest`,
  and `meta.json` came from `https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/meta.json`.
- **MDI version:** 7.4.47.

```
meta.json entries: 7447
water-check: FOUND (deprecated=False, version=5.4.55)
water-alert: FOUND (deprecated=False, version=5.4.55)
check-circle-outline: FOUND (deprecated=False, version=1.5.54)
alert-octagon: FOUND (deprecated=False, version=1.5.54)
thermometer-water: FOUND (deprecated=False, version=6.7.96)
thermostat: FOUND (deprecated=False, version=1.5.54)
```

Part 3 checks (raw). Output order: json.tool, then the icon tests. I added `-v -p no:sugar` to that pytest run only
so each test name is readable.

```
$ .venv/bin/python -m json.tool custom_components/somnus/icons.json
{
    "entity": {
        "binary_sensor": {
            "water_low": {
                "default": "mdi:water-check",
                "state": {
                    "on": "mdi:water-alert"
                }
            },
            "side_a_water_low": {
                "default": "mdi:water-check",
                "state": {
                    "on": "mdi:water-alert"
                }
            },
            "side_b_water_low": {
                "default": "mdi:water-check",
                "state": {
                    "on": "mdi:water-alert"
                }
            },
            "pad_error": {
                "default": "mdi:check-circle-outline",
                "state": {
                    "on": "mdi:alert-octagon"
                }
            }
        },
        "sensor": {
            "water_temperature": {
                "default": "mdi:thermometer-water"
            },
            "target_temperature": {
                "default": "mdi:thermostat"
            },
            "side_a_water_temperature": {
                "default": "mdi:thermometer-water"
            },
            "side_a_target_temperature": {
                "default": "mdi:thermostat"
            },
            "side_b_water_temperature": {
                "default": "mdi:thermometer-water"
            },
            "side_b_target_temperature": {
                "default": "mdi:thermostat"
            }
        }
    }
}
exit 0
$ .venv/bin/python -m pytest tests/test_icons.py -v
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-8.3.4, pluggy-1.7.0 -- /Users/matthew/Projects/ha-somnus/.venv/bin/python
cachedir: .pytest_cache
rootdir: /Users/matthew/Projects/ha-somnus
configfile: pyproject.toml
plugins: asyncio-0.24.0, cov-6.0.0, github-actions-annotate-failures-0.2.0, pytest_freezer-0.4.8, socket-0.7.0, picked-0.5.0, aiohttp-1.0.5, syrupy-4.8.0, anyio-4.16.0, timeout-2.3.1, unordered-0.6.1, xdist-3.6.1, requests-mock-1.12.1, homeassistant-custom-component-0.13.205
asyncio: mode=Mode.AUTO, default_loop_scope=function
collecting ... collected 4 items

tests/test_icons.py::test_icons_json_valid PASSED                        [ 25%]
tests/test_icons.py::test_icon_keys_exist_in_strings PASSED              [ 50%]
tests/test_icons.py::test_every_sensor_key_has_icon PASSED               [ 75%]
tests/test_icons.py::test_state_icons_differ_from_default PASSED         [100%]

============================== 4 passed in 0.09s ===============================
exit 0
```

### Part 4: README sections for new users

- **README.md, SECTION 1** (Automation examples): inserted right before `## Repairs notice`, with one blank line between.
- **README.md, SECTIONS 2 and 3** (Known limits, Remove the integration): inserted right before `## License`,
  with one blank line after each.
- **How the text was copied:** each section went into a scratch file with a quoted heredoc, so nothing was
  reflowed, and was then inserted with a string replace that checked each heading occurs once. The check below
  diffs each section in README.md against its scratch copy, and all three are identical.
- **CHANGELOG.md.** Read again before editing. Added the README line under `### Added`, below the icons line.

Part 4 checks (raw):

```
$ grep -n '^## \|^### ' README.md
14:## Before you start
29:## Install with HACS
37:## Add the integration
59:## What you get
91:### One Bed vs Dual Sides
113:## Automation examples
126:### Get the bed ready at bedtime
147:### Turn the pad off in the morning
160:### Tell me when the water is low
181:### Tell me when the pad reports an error
196:## Repairs notice
206:## Diagnostics
212:## Known limits
244:## Remove the integration
257:## License
$ yaml.safe_load on every ```yaml block
yaml blocks: 4
OK: Somnus — get the bed ready at bedtime
OK: Somnus — turn off in the morning
OK: Somnus — water low
OK: Somnus — pad error
exit 0
$ strings.json key check
binary_sensor.water_low: present
binary_sensor.side_a_water_low: present
binary_sensor.side_b_water_low: present
binary_sensor.pad_error: present
climate.side_a: present
climate.side_b: present
$ section text matches spec (diff of inserted lines vs sections)
sec1 identical
sec2 identical
sec3 identical
```

- The heading order matches the spec. "One Bed vs Dual Sides" is a `###` heading, as it already was.
- The 4 yaml blocks parse with PyYAML 6.0.2 from .venv.
- All 6 strings.json keys are present.

## 4. Final checks (raw, unfiltered)

```
$ .venv/bin/python -m pytest --cov --cov-report=term-missing
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-8.3.4, pluggy-1.7.0
rootdir: /Users/matthew/Projects/ha-somnus
configfile: pyproject.toml
testpaths: tests
plugins: asyncio-0.24.0, cov-6.0.0, github-actions-annotate-failures-0.2.0, pytest_freezer-0.4.8, sugar-1.0.0, socket-0.7.0, picked-0.5.0, aiohttp-1.0.5, syrupy-4.8.0, anyio-4.16.0, timeout-2.3.1, unordered-0.6.1, xdist-3.6.1, requests-mock-1.12.1, homeassistant-custom-component-0.13.205
asyncio: mode=Mode.AUTO, default_loop_scope=function
collected 58 items

tests/test_binary_sensor_diagnostics.py ...                              [  5%]
tests/test_climate.py ......................                             [ 43%]
tests/test_config_flow.py .........                                      [ 58%]
tests/test_coordinator.py ......                                         [ 68%]
tests/test_icons.py ....                                                 [ 75%]
tests/test_repairs.py ........                                           [ 89%]
tests/test_sensor.py ......                                              [100%]

--------- coverage: platform darwin, python 3.12.13-final-0 ----------
Name                                        Stmts   Miss  Cover   Missing
-------------------------------------------------------------------------
custom_components/somnus/__init__.py           30      0   100%
custom_components/somnus/api.py                68      4    94%   69, 71, 84, 94
custom_components/somnus/binary_sensor.py      32      0   100%
custom_components/somnus/climate.py            90      0   100%
custom_components/somnus/config_flow.py        76      3    96%   61-63
custom_components/somnus/const.py              22      0   100%
custom_components/somnus/coordinator.py        48      0   100%
custom_components/somnus/diagnostics.py        10      0   100%
custom_components/somnus/entity.py             12      0   100%
custom_components/somnus/sensor.py             31      0   100%
-------------------------------------------------------------------------
TOTAL                                         419      7    98%


============================== 58 passed in 2.05s ==============================
exit code: 0

$ .venv/bin/python -m coverage report --format=markdown
| Name                                        |    Stmts |     Miss |   Cover |   Missing |
|-------------------------------------------- | -------: | -------: | ------: | --------: |
| custom\_components/somnus/\_\_init\_\_.py   |       30 |        0 |    100% |           |
| custom\_components/somnus/api.py            |       68 |        4 |     94% |69, 71, 84, 94 |
| custom\_components/somnus/binary\_sensor.py |       32 |        0 |    100% |           |
| custom\_components/somnus/climate.py        |       90 |        0 |    100% |           |
| custom\_components/somnus/config\_flow.py   |       76 |        3 |     96% |     61-63 |
| custom\_components/somnus/const.py          |       22 |        0 |    100% |           |
| custom\_components/somnus/coordinator.py    |       48 |        0 |    100% |           |
| custom\_components/somnus/diagnostics.py    |       10 |        0 |    100% |           |
| custom\_components/somnus/entity.py         |       12 |        0 |    100% |           |
| custom\_components/somnus/sensor.py         |       31 |        0 |    100% |           |
|                                   **TOTAL** |  **419** |    **7** | **98%** |           |
exit code: 0

$ parse workflows (yaml) and pyproject.toml (tomllib)
.github/workflows/hacs.yml: OK
.github/workflows/hassfest.yml: OK
.github/workflows/release.yml: OK
.github/workflows/tests.yml: OK
pyproject.toml: OK
hacs.yml with: {'category': 'integration'} | has ignore key: False
tests.yml triggers: ['push', 'pull_request', 'schedule', 'workflow_dispatch'] | schedule: [{'cron': '0 0 * * 1'}]
$ grep -n ignore .github/workflows/hacs.yml
grep exit: 1

$ git diff --stat -- custom_components/somnus/manifest.json custom_components/somnus/*.py custom_components/somnus/strings.json custom_components/somnus/translations
(end of output; exit 0)

$ CHANGELOG [Unreleased] section
## [Unreleased]

### Added

- Entity icons: a water drop for Water low (an alert drop when the water is
  low), a check or alert octagon for Pad error, a water thermometer for Water
  temperature and a thermostat for Target temperature. Climate entities keep
  Home Assistant's thermostat icon.
- README sections for new users: automation examples, known limits, and how
  to remove the integration.

### Changed

- Device page shows the manufacturer as Somnus Lab and the model as Sleep Pad.
  Entity IDs are unchanged.
- HACS validation now runs every check, including brands (the icon in the
  integration's brand folder).

```

## 5. Git state

```
$ git diff --stat
 .github/workflows/hacs.yml              |   5 --
 .github/workflows/tests.yml             |  32 ++++++--
 CHANGELOG.md                            |  11 +++
 README.md                               | 128 ++++++++++++++++++++++++++++++++
 pyproject.toml                          |   8 ++
 tests/conftest.py                       |   3 +-
 tests/test_binary_sensor_diagnostics.py |   2 +-
 tests/test_climate.py                   |   2 +-
 tests/test_config_flow.py               |   2 +-
 tests/test_coordinator.py               |   3 +-
 tests/test_repairs.py                   |   3 +-
 tests/test_sensor.py                    |   2 +-
 12 files changed, 181 insertions(+), 20 deletions(-)

$ git --no-optional-locks status --short
 M .github/workflows/hacs.yml
 M .github/workflows/tests.yml
 M CHANGELOG.md
 M README.md
 M pyproject.toml
 M tests/conftest.py
 M tests/test_binary_sensor_diagnostics.py
 M tests/test_climate.py
 M tests/test_config_flow.py
 M tests/test_coordinator.py
 M tests/test_repairs.py
 M tests/test_sensor.py
?? custom_components/somnus/icons.json
?? tests/ha_compat.py
?? tests/test_icons.py

$ git --no-optional-locks status --short --untracked-files=all
 M .github/workflows/hacs.yml
 M .github/workflows/tests.yml
 M CHANGELOG.md
 M README.md
 M pyproject.toml
 M tests/conftest.py
 M tests/test_binary_sensor_diagnostics.py
 M tests/test_climate.py
 M tests/test_config_flow.py
 M tests/test_coordinator.py
 M tests/test_repairs.py
 M tests/test_sensor.py
?? custom_components/somnus/icons.json
?? tests/ha_compat.py
?? tests/test_icons.py

$ git rev-parse HEAD
19059c57061846e318d787fb856e14fef96f95d0

$ git check-ignore -v .coverage
.gitignore:7:.coverage	.coverage
exit 0
```

- **Nothing was committed.** HEAD is still `19059c57061846e318d787fb856e14fef96f95d0`, the same as origin/main.
- **This report is not in the status above.** `docs/REPORT-ha-somnus-pre-0.1.3.md` was written after it was
  captured, so it is also untracked now.
- **`.coverage` is new and git ignores it.** pytest-cov wrote it to the repo root, and `.gitignore:7` covers it.

## 6. Key values

- **Coverage on HA 2025.1.4:** 419 statements, 7 missed, so 412/419 covered. 412 / 419 = 98.33%, which rounds to
  the 98% pytest-cov shows. It **clears 95%**.
- **Lowest-covered module:** `custom_components/somnus/api.py`, 64/68 = 94% (68 − 4 missed = 64).
  Missing lines: **69, 71, 84, 94**. Next lowest is `config_flow.py`, 73/76 = 96%, missing 61-63. Every other module is 100%.
- **Icon entries per platform** (icons.json vs strings.json):

  | Platform | icons.json | strings.json | Notes |
  |---|---|---|---|
  | binary_sensor | 4 | 4 | match |
  | sensor | 6 | 6 | match |
  | climate | 0 | 2 (side_a, side_b) | exempt on purpose |
  | **Total** | **10** | **12** | 12 − 2 climate = 10 |

- **MDI names:** all 6 exist and none is deprecated: water-check, water-alert, check-circle-outline,
  alert-octagon, thermometer-water and thermostat. Source: `@mdi/svg` 7.4.47 `meta.json` (7447 icons), from
  jsdelivr, with the version from the npm registry.
- **README insertions:** `git diff --numstat README.md` gives `128 0`, and 128 were expected. The sections are
  82 + 31 + 12 = 125 lines, plus 3 blank separators (1 after Section 1, 1 after Section 2, 1 after Section 3).
  README.md grew from 133 to 261 lines (261 − 133 = 128).
- **Tests:** 54 at baseline, 58 now (+4 from test_icons.py). All pass.

## 7. Deviations

None from the spec's required content. These are the judgement calls I made:

1. **CHANGELOG wrapping.** The spec gives the HACS and icons lines as single lines. I wrapped them at about 79
   columns with a two-space continuation, like every other entry in CHANGELOG.md, as "in the existing style" asks.
   The wording is unchanged.
2. **Where the new imports sit.** Each `from .ha_compat import ...` is in the place of the old
   third-party import line; I did not move it down to the relative-import block. In conftest.py,
   test_coordinator.py and test_repairs.py, the two old lines became one line.
3. **Extra comment text in tests.yml.** The HA newest comment also says that pytest-homeassistant does not
   bring pytest-cov, and it keeps the existing note on why requirements_test.txt is not used there.
4. **"Show Home Assistant version" step.** It prints `python --version` and `homeassistant.const.__version__`
   to the log. For the step summary it reads the Python version with `platform.python_version()`, so the line
   is `Home Assistant X on Python Y` without the word "Python" twice.
5. **Network access.** One network fetch, for the MDI check: npm registry and jsdelivr, with nothing about
   the project sent. The download is in the scratchpad (see below).

Files left behind (nothing was deleted):

- `.coverage` in the repo root. git ignores it.
- Scratch files in `/private/tmp/claude-501/s/777023553878/scratchpad/`:
  - `gate7.txt`, `part1.txt`, `part3.txt`, `part3_mdi.txt`, `part4.txt`, `final.txt`, `git.txt`, `diff_part12.txt`
  - `sec1.md`, `sec2.md`, `sec3.md`
  - `mdi-dl/latest.json`, `mdi-dl/meta.json`

## 8. Not verifiable without GitHub or hardware

- **The HA newest job on Python 3.14.** Python 3.14 isn't on this Mac and wasn't installed. Still unconfirmed:
  - that `pytest-homeassistant` installs;
  - that `tests/ha_compat.py` takes the `pytest_homeassistant` branch;
  - that the 58 tests pass on the newest Home Assistant;
  - the coverage number that job reports.
- **The weekly schedule.** The Monday 00:00 UTC run of tests.yml only fires after the push lands on the default branch.
- **The HACS and hassfest runs after the push.** This covers whether the brands check now passes, and any
  `[WARNING] [BRAND_IMAGES]` line in the hassfest log. hassfest was not run locally, as the spec says.
- **The step summaries on GitHub.** How "Show Home Assistant version" and "Coverage summary" render there.
- **Icons on a real dashboard.** How they look in One Bed and in Dual Sides, including the on-state icons.
- **The README examples on a real pad.** For example, `climate.set_temperature` with `hvac_mode: heat_cool`
  and `temperature: 27`.
- **Side A and side0.** That Side A really is the API's `side0`.
- **README on HACS.** How HACS renders the new README sections.
