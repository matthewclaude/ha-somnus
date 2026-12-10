# Initial build report: ha-somnus 0.1.0

Date: 2026-12-10.

**Verdict: READY FOR REVIEW**

## Gate check

| # | Gate | Result |
|---|---|---|
| 1 | `~/Projects/ha-somnus` does not exist or is empty | **Pass.** The folder existed and was empty (`ls -la` showed only `.` and `..`). |
| 2 | `GET http://192.168.1.169:8080/api/state` returns JSON; save as fixture | **Pass.** HTTP 200, `application/json`. Saved unedited as `tests/fixtures/state_real.json`. Only GET `/api/state` was sent to the pad (twice: once for the gate, once to save the fixture). No POST was ever sent to the pad. |
| 3 | Local API facts on disk | **Pass.** Read `firmware/dial-idf/components/dial_somnus/dial_somnus.{h,c}` and `docs/REPORT-local-api-audit.md` in `~/Projects/somnus-waveshare-rotary-dial` (its README titles it "Bedknob for Somnus", so this is the Bedknob repo). Also read, for side naming only: `docs/ARCHITECTURE.md:65-85`, `firmware/dial-idf/components/dial_ui/scr_dial.c:580-600,1484-1492`, `firmware/dial-idf/main/main.c:700-725`. Nothing in that repo was changed. |

Facts taken from those files:

- Endpoints: `GET /api/state`, `POST /api/power` body `{"sideN":{"is_on":bool}}`, `POST /api/target_t` body `{"sideN":{"target_t":float}}`. One side per POST, as the firmware does. JSON, no auth, plain HTTP, default port 8080 (configurable).
- Units: °C on the wire. Pad range 12.0-42.3 °C, pad clamps itself. Bedknob never sends 42.3 (hardware finding 2026-09-05) and rails at 12.0-42.0.
- `current_t` is `number | null` ("null before first sensor reading").
- `is_wl_low` per side (bool); `error` top-level bool ("fatal error active").
- Single vs dual: the API has **no field** reporting One Bed / Dual Sides. In One Bed, writes to `side1` are undefined per spec; the pad mirrors side0 to side1. Bench evidence: a side1 power-on on a single-zone pad turned both sides on.
- POST 200 responses carry the full updated state (spec; unverified on hardware per the audit).
- 400 (missing/wrong field) and 500 (internal); error body format unspecified.

## The real /api/state response recorded

From `http://192.168.1.169:8080/api/state`, 2026-12-10 (single-zone pad, both sides off):

```json
{"side0": {"is_wl_low": false, "is_on": false, "current_t": 23.851716, "target_t": 25.56}, "side1": {"is_wl_low": false, "is_on": false, "current_t": 23.685394, "target_t": 25.56}, "error": false}
```

(The gate request a minute earlier returned the same shape with `current_t` 23.854462 / 23.6935732.)

## Raw pytest output

Command: `.venv/bin/python -m pytest -v -p no:sugar` (Python 3.12.13, in `.venv`). `-p no:sugar` only turns off the pytest-sugar progress display so the output is plain text; nothing is filtered.

```
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-8.3.4, pluggy-1.7.0 -- ~/Projects/ha-somnus/.venv/bin/python
cachedir: .pytest_cache
rootdir: ~/Projects/ha-somnus
configfile: pyproject.toml
testpaths: tests
plugins: asyncio-0.24.0, cov-6.0.0, github-actions-annotate-failures-0.2.0, respx-0.21.1, pytest_freezer-0.4.8, socket-0.7.0, picked-0.5.0, aiohttp-1.0.5, syrupy-4.8.0, anyio-4.16.0, timeout-2.3.1, unordered-0.6.1, xdist-3.6.1, requests-mock-1.12.1, homeassistant-custom-component-0.13.205
asyncio: mode=Mode.AUTO, default_loop_scope=function
collecting ... collected 30 items

tests/test_binary_sensor_diagnostics.py::test_dual_alerts PASSED         [  3%]
tests/test_binary_sensor_diagnostics.py::test_single_has_one_water_sensor PASSED [  6%]
tests/test_binary_sensor_diagnostics.py::test_diagnostics_redacts_address PASSED [ 10%]
tests/test_climate.py::test_single_zone_one_entity PASSED                [ 13%]
tests/test_climate.py::test_single_set_temperature PASSED                [ 16%]
tests/test_climate.py::test_single_on_off PASSED                         [ 20%]
tests/test_climate.py::test_single_never_writes_side1 PASSED             [ 23%]
tests/test_climate.py::test_set_temperature_with_hvac_mode PASSED        [ 26%]
tests/test_climate.py::test_out_of_range_rejected[11] PASSED             [ 30%]
tests/test_climate.py::test_out_of_range_rejected[43] PASSED             [ 33%]
tests/test_climate.py::test_fahrenheit_converted_to_celsius PASSED       [ 36%]
tests/test_climate.py::test_command_failure_raises PASSED                [ 40%]
tests/test_climate.py::test_dual_zone_two_entities PASSED                [ 43%]
tests/test_climate.py::test_dual_bodies_per_side[climate.somnus_side_1-side0] PASSED [ 46%]
tests/test_climate.py::test_dual_bodies_per_side[climate.somnus_side_2-side1] PASSED [ 50%]
tests/test_config_flow.py::test_user_success PASSED                      [ 53%]
tests/test_config_flow.py::test_user_cannot_connect PASSED               [ 56%]
tests/test_config_flow.py::test_user_timeout PASSED                      [ 60%]
tests/test_config_flow.py::test_user_not_json PASSED                     [ 63%]
tests/test_config_flow.py::test_user_wrong_json PASSED                   [ 66%]
tests/test_config_flow.py::test_user_http_404 PASSED                     [ 70%]
tests/test_config_flow.py::test_user_already_configured PASSED           [ 73%]
tests/test_config_flow.py::test_reconfigure PASSED                       [ 76%]
tests/test_config_flow.py::test_options_switch_to_dual PASSED            [ 80%]
tests/test_coordinator.py::test_normal_poll_real_fixture PASSED          [ 83%]
tests/test_coordinator.py::test_polls_on_interval PASSED                 [ 86%]
tests/test_coordinator.py::test_null_current_t PASSED                    [ 90%]
tests/test_coordinator.py::test_offline_at_startup_retries PASSED        [ 93%]
tests/test_coordinator.py::test_goes_offline_and_recovers PASSED         [ 96%]
tests/test_coordinator.py::test_malformed_body_marks_unavailable PASSED  [100%]

============================== 30 passed in 0.78s ==============================
exit 0
```

## Files

There is no git diff or commit: no git command was run, by instruction. The owner creates the repository. Files created (excluding `.venv/`, `__pycache__/` and `.pytest_cache/`, which `.gitignore` covers), with line counts:

```
      19 ./.github/workflows/hacs.yml
      15 ./.github/workflows/hassfest.yml
      14 ./.gitignore
      19 ./CHANGELOG.md
      50 ./custom_components/somnus/__init__.py
     134 ./custom_components/somnus/api.py
      67 ./custom_components/somnus/binary_sensor.py
     120 ./custom_components/somnus/climate.py
     157 ./custom_components/somnus/config_flow.py
      32 ./custom_components/somnus/const.py
      48 ./custom_components/somnus/coordinator.py
      39 ./custom_components/somnus/diagnostics.py
      29 ./custom_components/somnus/entity.py
      12 ./custom_components/somnus/manifest.json
      93 ./custom_components/somnus/strings.json
      93 ./custom_components/somnus/translations/en.json
       5 ./hacs.json
      21 ./LICENSE
       4 ./pyproject.toml
      90 ./README.md
       6 ./requirements_test.txt
       0 ./tests/__init__.py
      92 ./tests/conftest.py
      10 ./tests/fixtures/README.md
       1 ./tests/fixtures/state_dual_alerts.json
       1 ./tests/fixtures/state_null_current.json
       0 ./tests/fixtures/state_real.json
      51 ./tests/test_binary_sensor_diagnostics.py
     200 ./tests/test_climate.py
     171 ./tests/test_config_flow.py
     118 ./tests/test_coordinator.py
    1711 total
```

`docs/REPORT-initial-build.md` (this file) is also new.

## Key decisions

**HVAC mode: `HEAT_COOL` and `OFF`.** The pad heats or cools water toward a single set point. HA's climate docs define HEAT as heat-only, COOL as cool-only and AUTO as "schedule, learned behaviour, AI", none of which fits. HEAT_COOL is the mode HA offers for a device that can do both. The docs describe HEAT_COOL in terms of a range, but the entity does not advertise `TARGET_TEMPERATURE_RANGE`, so the UI shows one set point. `turn_on`/`turn_off` are supported and map to `POST /api/power`. `hvac_action` is not reported: the API does not say whether the pad is heating, cooling or idle, and guessing from current vs target would be invented data.

**Side naming: "Side 1" / "Side 2".** The audit report gives the Somnus app's mode names ("One Bed" / "Dual Sides") but no app wording for individual sides. The Bedknob dial labels side0 "RIGHT SIDE" and side1 "LEFT SIDE" (`scr_dial.c:595`, `:1486`), but that mapping was never checked on a dual-zone pad (the audit's "Not verifiable" section: "the bench pad is single-zone"). A wrong left/right label would send commands to the partner's side, so neutral names were chosen; the README tells users to rename once they know. In One Bed mode the single climate entity has no name of its own and shows as the device name, "Somnus".

**Bed mode is a user setting.** Because the API cannot report it, the config flow asks (default One Bed, the safe direction) and the options flow can change it. In One Bed no side1 entity exists, so nothing can write side1. Switching Dual → One Bed removes the side-1 entities from the registry.

**unique_id: `host:port`.** The `/api/state` response has no serial, MAC or id (see the recorded response above). The config entry's unique_id is therefore `host:port`, which prevents adding the same pad twice. Reconfigure updates it (and refuses an address already used by another entry). Entity and device unique_ids are built from the config entry id instead, so changing the address does not orphan entities or history.

**Poll interval: 30 s** (`const.py`), as specified. Not user-configurable, per HA's guidance against polling options. After any command the entity calls `coordinator.async_request_refresh()`, which polls straight away (tested). For comparison, Bedknob polls every 10 s and the Mac app every 45 s. The POST response's state is not used; the refresh GET covers it.

**Temperature limits: 12-42 °C, step 1 °C.** 12 is the pad's minimum. 42 instead of the pad's 42.3 follows Bedknob's rails after its hardware finding, and keeps whole-degree steps. Step 1 matches the Somnus app's scale (per the Bedknob docs). The pad can hold off-grid values (the real fixture has 25.56); the entity shows those (HA rounds the display to tenths, 25.6) and does not snap them. Targets are sent rounded to 0.1 °C, so a Fahrenheit target converted by HA (68 °F → 20.0) goes over the wire cleanly. HA rejects out-of-range values before anything is sent (tested). `current_t: null` shows as an empty current temperature, not as an error (tested).

**Errors.** Network errors and timeouts (10 s per request) are "can't connect". Non-JSON, HTTP ≥ 400, or JSON missing `side0`/`side1` with a bool `is_on` and numeric `target_t` are "not a Somnus pad / Local API off". The coordinator turns either into `UpdateFailed`, so entities go unavailable and come back on the next good poll; at startup the entry goes to setup-retry.

**Binary sensors.** `is_wl_low` and `error` are in the API, so both exist, with device class `problem`. Water low is per side in use; pad error is one per pad.

**Diagnostics** contain entry data and options, the last raw `/api/state` body, and coordinator status. The host and the entry unique_id (which contains the host) are redacted, although neither is a secret.

## Deviations from the task

- **Tests run against Home Assistant 2025.1.4, not current HA.** The newest Python on this Mac is 3.12.13 (Homebrew); 3.9.6 is the system one. The newest pytest-homeassistant-custom-component that installs on 3.12 is 0.13.205, which pins HA 2025.1.4. No system Python was installed, as instructed. Current HA needs a newer Python, so the tests should be re-run there before release. `hacs.json` sets `"homeassistant": "2025.1.0"` because that is the oldest version the code has been tested on; the APIs used (`runtime_data`, reconfigure with `data_updates`, coordinator `config_entry=`) all exist there.
- **`pycares` pinned to 4.4.0 in `.venv`** (recorded in `requirements_test.txt`). pycares 5.x, pulled in by default, starts a background thread that the HA 2025.1 test harness reports as a lingering thread, making one test error at teardown. HA 2025.1 shipped with pycares 4.x. Test environment only; the integration itself has no requirements.
- **The config flow also asks for bed mode** (One Bed / Dual Sides), and there is an **options flow** to change it. The task asked for host and port, but the API cannot report single vs dual, and the integration must know which, so it never writes side1 on a One Bed pad.
- **Two test expectations were adjusted after the first run**, both about HA's display rounding (precision 0.1): the real target 25.56 shows as 25.6, and min/max in Fahrenheit show as 53.6/107.6 rather than whole degrees. The code did not change.
- **Synthetic fixtures.** `state_null_current.json` and `state_dual_alerts.json` are hand-written in the real response's shape (no real null, alert or dual-zone response was available). `tests/fixtures/README.md` says which file is real.
- **HACS workflow ignores the `brands` check**, because the domain is not in home-assistant/brands yet. Remove `ignore: brands` once a brands PR is merged. The HACS action will also check the repository's description and topics on GitHub, which the owner has to set.
- **LICENSE is MIT, "Copyright (c) 2026 the ha-somnus contributors". It needs the owner's confirmation.**
- **The raw pytest output above has one edit:** the home folder path was replaced with `~`, because it contains a personal name and the task forbids that in any file. Nothing else in the output was changed.
- Extra files not listed in the task: `pyproject.toml` (pytest settings only), `requirements_test.txt`, `tests/fixtures/README.md`.

## Cannot be verified without a real HA install and a dual-zone pad

- hassfest and HACS validation: the workflows are written but have only run locally in the sense that HA loaded the manifest and translations during tests. They run once pushed.
- Whether HA's current release (newer than 2025.1.4) raises any new deprecation warnings for this code.
- The config flow and options forms as rendered in the HA frontend, including the bed-mode selector wording.
- Any real command: no POST was sent to the pad. Request bodies are checked against the documented shape in tests only. The bodies match what Bedknob sends and the bench logs show the pad accepting (`{"side0":{"target_t":19}}`; here `19.0`).
- Dual-zone behaviour: whether side0/side1 are left or right, whether each side is independent, and whether a combined state ever differs from the synthetic fixture.
- How soon `GET /api/state` reflects a POST. If the pad is slow, the first refresh after a command may show the old value until the next 30 s poll.
- What `error: true` and `is_wl_low: true` look like on a real pad, and whether the pad still accepts commands while `error` is true.
- Whether `current_t` is ever really `null` on this pad's firmware.
- Behaviour when the pad changes IP (the user must use Reconfigure; there is no discovery, because the pad advertises no mDNS/SSDP per the Bedknob docs).
- Unit conversion and limits in the HA UI with a Fahrenheit system.
