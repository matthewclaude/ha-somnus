# Report: ha-somnus 0.1.1

Date: 2026-12-10.

**Verdict: READY TO COMMIT.** Both fixes are in and all 40 tests pass. They pass on Home Assistant 2025.1.4, the only version the test venv can run. Read "What cannot be verified" before you release.

## Gate check

| Gate | Result |
|---|---|
| `git --no-optional-locks status` shows a clean tree on `main` | **Pass.** "On branch main ... nothing to commit, working tree clean". |
| HEAD is 561fc05 | **Pass.** `git rev-parse --short HEAD` → `561fc05`. |

No git write commands were run. The real pad was not contacted.

## What changed

**Fix 1: native temperature API.** Home Assistant's climate source at tag 2026.11.3 (`homeassistant/components/climate/entity.py`, read from GitHub) adds `native_temperature_unit`, `native_current_temperature` and `native_target_temperature`. It marks `temperature_unit`, `current_temperature` and `target_temperature`, and their `_attr_` forms, as deprecated until 2027.11. `SomnusClimate` now provides only the native names:

- `_attr_native_temperature_unit = CELSIUS`
- `native_current_temperature` and `native_target_temperature` as properties

Home Assistant 2026.10.0 does not have these names yet, and the test venv runs 2025.1.4. Neither release can read `native_*`. A small mixin, `_PreNativeTemperatureBridge`, serves the old names from the native ones. It is added to the class's bases only when `ClimateEntity` has no `native_temperature_unit`. On 2026.11 and later the mixin is not in the MRO at all. I checked HA's `migrate_deprecated_entity_members` in `helpers/deprecation.py` at 2026.11.3: it warns only when a class in the MRO provides a deprecated member without its native replacement. Leaving the mixin out therefore means no warning. This also keeps `hacs.json`'s minimum of 2025.1.0 valid.

**Fix 2: Fahrenheit range.** `min_temp` and `max_temp` are in the native unit, which is Celsius. HA converts them for display and rounds them to the entity's precision (tenths), so 12 °C showed as 53.6 °F and 42 °C as 107.6 °F. The entity now overrides `min_temp` and `max_temp` as properties:

- **HA in Celsius:** they return 12.0 and 42.0, as before.
- **HA in Fahrenheit:** they return the exact Celsius equivalents of 54 °F and 108 °F. New constants `MIN_TEMP_F` and `MAX_TEMP_F` hold 54.0 and 108.0, and the conversion uses HA's own `TemperatureConverter`.

Why this approach:

- **It is what HA's API offers.** HA does not support a per-unit-system range. Limits are always given in the native unit, and the properties are read each time the state is written. A runtime switch between °C and °F therefore takes effect on the next poll, within 30 s.
- **Both ends are accepted.** HA's `set_temperature` service converts the requested °F to °C with the same converter, without rounding, and rejects anything above `max_temp`. Because the limits are exact equivalents, 108 °F gives exactly the same float as `max_temp` and is accepted. With the old 42.0 limit, 108 °F (42.22 °C) would have been rejected.
- **Celsius is untouched.** The native unit stays °C, so HA, not the integration, does every conversion. Precision (tenths) and step (1) are unchanged, and nothing changes in Celsius.

Rejected alternatives:

- **Switching the native unit to °F when HA uses Fahrenheit:** this is more code, and the integration would do its own conversions.
- **Raising `max_temp` to the pad's 42.3:** Celsius users would see 42.3.
- **Whole-degree precision in °F:** this only rounds the display. 108 °F would still be rejected.

**Version:** `manifest.json` is now 0.1.1. CHANGELOG has a 0.1.1 entry. README's target-temperature line now states the °F range.

## Raw pytest output

Command: `.venv/bin/python -m pytest -v -p no:sugar` (Python 3.12.13, Home Assistant 2025.1.4, the same `.venv` as the initial build). The exit code is appended on the last line.

```
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-8.3.4, pluggy-1.7.0 -- ~/Projects/ha-somnus/.venv/bin/python
cachedir: .pytest_cache
rootdir: ~/Projects/ha-somnus
configfile: pyproject.toml
testpaths: tests
plugins: asyncio-0.24.0, cov-6.0.0, github-actions-annotate-failures-0.2.0, respx-0.21.1, pytest_freezer-0.4.8, socket-0.7.0, picked-0.5.0, aiohttp-1.0.5, syrupy-4.8.0, anyio-4.16.0, timeout-2.3.1, unordered-0.6.1, xdist-3.6.1, requests-mock-1.12.1, homeassistant-custom-component-0.13.205
asyncio: mode=Mode.AUTO, default_loop_scope=function
collecting ... collected 40 items

tests/test_binary_sensor_diagnostics.py::test_dual_alerts PASSED         [  2%]
tests/test_binary_sensor_diagnostics.py::test_single_has_one_water_sensor PASSED [  5%]
tests/test_binary_sensor_diagnostics.py::test_diagnostics_redacts_address PASSED [  7%]
tests/test_climate.py::test_single_zone_one_entity PASSED                [ 10%]
tests/test_climate.py::test_single_set_temperature PASSED                [ 12%]
tests/test_climate.py::test_single_on_off PASSED                         [ 15%]
tests/test_climate.py::test_single_never_writes_side1 PASSED             [ 17%]
tests/test_climate.py::test_set_temperature_with_hvac_mode PASSED        [ 20%]
tests/test_climate.py::test_out_of_range_rejected[11] PASSED             [ 22%]
tests/test_climate.py::test_out_of_range_rejected[43] PASSED             [ 25%]
tests/test_climate.py::test_fahrenheit_converted_to_celsius PASSED       [ 27%]
tests/test_climate.py::test_fahrenheit_limits_match_app PASSED           [ 30%]
tests/test_climate.py::test_fahrenheit_range_ends_reach_pad[54-12.2] PASSED [ 32%]
tests/test_climate.py::test_fahrenheit_range_ends_reach_pad[108-42.2] PASSED [ 35%]
tests/test_climate.py::test_fahrenheit_out_of_range_rejected[53] PASSED  [ 37%]
tests/test_climate.py::test_fahrenheit_out_of_range_rejected[109] PASSED [ 40%]
tests/test_climate.py::test_celsius_range_ends_accepted[12] PASSED       [ 42%]
tests/test_climate.py::test_celsius_range_ends_accepted[42] PASSED       [ 45%]
tests/test_climate.py::test_entity_provides_native_api_only PASSED       [ 47%]
tests/test_climate.py::test_bridge_only_on_pre_native_ha PASSED          [ 50%]
tests/test_climate.py::test_bridge_left_out_on_native_ha PASSED          [ 52%]
tests/test_climate.py::test_command_failure_raises PASSED                [ 55%]
tests/test_climate.py::test_dual_zone_two_entities PASSED                [ 57%]
tests/test_climate.py::test_dual_bodies_per_side[climate.somnus_side_1-side0] PASSED [ 60%]
tests/test_climate.py::test_dual_bodies_per_side[climate.somnus_side_2-side1] PASSED [ 62%]
tests/test_config_flow.py::test_user_success PASSED                      [ 65%]
tests/test_config_flow.py::test_user_cannot_connect PASSED               [ 67%]
tests/test_config_flow.py::test_user_timeout PASSED                      [ 70%]
tests/test_config_flow.py::test_user_not_json PASSED                     [ 72%]
tests/test_config_flow.py::test_user_wrong_json PASSED                   [ 75%]
tests/test_config_flow.py::test_user_http_404 PASSED                     [ 77%]
tests/test_config_flow.py::test_user_already_configured PASSED           [ 80%]
tests/test_config_flow.py::test_reconfigure PASSED                       [ 82%]
tests/test_config_flow.py::test_options_switch_to_dual PASSED            [ 85%]
tests/test_coordinator.py::test_normal_poll_real_fixture PASSED          [ 87%]
tests/test_coordinator.py::test_polls_on_interval PASSED                 [ 90%]
tests/test_coordinator.py::test_null_current_t PASSED                    [ 92%]
tests/test_coordinator.py::test_offline_at_startup_retries PASSED        [ 95%]
tests/test_coordinator.py::test_goes_offline_and_recovers PASSED         [ 97%]
tests/test_coordinator.py::test_malformed_body_marks_unavailable PASSED  [100%]

============================== 40 passed in 0.92s ==============================
exit 0
```

## Deprecated climate attribute check

Command: `grep -rnE "_attr_temperature_unit|_attr_current_temperature|_attr_target_temperature\b|_attr_target_temperature_(high|low)|def (temperature_unit|current_temperature|target_temperature)\b" custom_components/`

```
custom_components/somnus/climate.py:56:    def temperature_unit(self) -> str:
custom_components/somnus/climate.py:61:    def current_temperature(self) -> float | None:
custom_components/somnus/climate.py:66:    def target_temperature(self) -> float | None:
grep exit 0
```

- **No `_attr_` deprecated attribute remains.** In particular, `_attr_temperature_unit` has no hits.
- **The three hits are the bridge's own properties.** They are in `_PreNativeTemperatureBridge`, which is added to the class only on HA before 2026.11.

Three tests check this in code rather than by grep:

- `test_entity_provides_native_api_only`: no integration class other than the bridge defines a deprecated member.
- `test_bridge_only_on_pre_native_ha`: the bridge is in the MRO exactly when HA lacks the native API.
- `test_bridge_left_out_on_native_ha`: simulates 2026.11 by adding `native_temperature_unit` to `ClimateEntity` and reloading the module. It checks that the bridge is gone and that no integration class in the MRO carries a deprecated member.

## git diff --stat

There is no commit SHA yet: nothing has been committed, and the owner commits.

```
 CHANGELOG.md                           |  15 ++++
 README.md                              |   4 +-
 custom_components/somnus/climate.py    |  87 +++++++++++++++++++--
 custom_components/somnus/const.py      |   4 +
 custom_components/somnus/manifest.json |   2 +-
 tests/test_climate.py                  | 136 ++++++++++++++++++++++++++++++++-
 6 files changed, 235 insertions(+), 13 deletions(-)
```

## Key values with working

The conversion is °C = (°F − 32) × 5/9, using HA's `TemperatureConverter`. The pad receives the value rounded to 0.1 °C (`api.async_set_target`).

| Value | Working | °C exact | Sent to pad | Pad range 12.0-42.3 °C | Shown in HA (°F) |
|---|---|---|---|---|---|
| min, 54 °F | (54 − 32) × 5/9 = 22 × 5/9 | 12.222222222222221 | **12.2** | inside | min_temp 54.0 |
| max, 108 °F | (108 − 32) × 5/9 = 76 × 5/9 | 42.22222222222222 | **42.2** | inside | max_temp 108.0 |
| below, 53 °F | 21 × 5/9 | 11.67 | nothing (rejected) | | |
| above, 109 °F | 77 × 5/9 | 42.78 | nothing (rejected) | | |
| old min, 12 °C | 12 × 9/5 + 32 | | | | was 53.6 |
| old max, 42 °C | 42 × 9/5 + 32 | | | | was 107.6 |

- **Readback after a °F set:** the pad stores 12.2 / 42.2 °C, which HA shows as 53.96 / 107.96 → **54.0 / 108.0 °F** at tenths precision.
- **Celsius is unchanged:** min_temp 12.0, max_temp 42.0, step 1.0. 12 and 42 are sent as 12.0 and 42.0; 11 and 43 are rejected. All of this is tested.

## Deviations from the task

1. **No `native_min_temp` / `native_max_temp`.** The task asked for "native min/max". HA 2026.11.3 has no such attributes: `min_temp` and `max_temp` are already in the native unit, and they were not renamed or deprecated. The entity keeps those names, now as properties (Fix 2).
2. **Old names kept in a version-gated bridge.** The task asked for no deprecated climate attributes to remain. No `_attr_` deprecated attribute remains. However, the three old property names are still in the code, inside a bridge that only HA before 2026.11 uses. Without it, the entity cannot run on any HA before 2026.11, and that includes the test venv (2025.1.4). Removing it would mean raising the minimum HA to 2026.11 and having no runnable tests: there is no `pytest-homeassistant-custom-component` for 2026.11 yet (latest 0.13.375 pins 2026.10.4), and 2026.11 needs Python ≥ 3.14.2, which this Mac does not have. If you prefer to drop support for HA before 2026.11, delete the bridge, `_BRIDGE` and `HAS_NATIVE_TEMPERATURE_API` once a 2026.11 test package exists.
3. **108 °F sends 42.2 °C.** That is above Bedknob's 42.0 rail, which 0.1.0 followed, though still below the pad's 42.3 as the task requires. Celsius users still top out at 42.0.
4. **pytest output: home folder path replaced with `~`.** This follows the initial build report's rule against personal names in repo files, and the task asked for unfiltered output. It affects the 2 lines that contain the venv path. Nothing else was changed.
5. **Not asked for:** README's target-temperature line was updated to state the °F range and what the pad receives. The existing test `test_fahrenheit_converted_to_celsius` no longer asserts 53.6 / 107.6; those assertions moved to the new `test_fahrenheit_limits_match_app` as 54.0 / 108.0.

## What cannot be verified without the real HA install

- **Whether 2026.11 is still warned.** The tests run on HA 2025.1.4. The native path was checked against the 2026.11.3 source, and the deprecation check was simulated in a test, but it has not been run on 2026.11. After installing, restart HA and confirm the log no longer shows "SomnusClimate provides the deprecated _attr_temperature_unit" or any other "provides the deprecated" line for `somnus`.
- **The frontend in °F.** Check that the thermostat card shows 54-108 °F, and that it can step to both ends with 1 °F steps.
- **The pad at 42.2 °C.** It has not been tested on hardware. 42.3 is the value Bedknob avoids; 42.2 is inside the documented range, but untested on the real pad.
- **The Fahrenheit display of existing targets.** A target set in °C, such as 25.56 °C, shows in °F with tenths (78.0 °F); behaviour there is unchanged from 0.1.0. A pad target of exactly 12.0 °C set elsewhere shows as 53.6 °F, slightly below the new 54 °F minimum.
