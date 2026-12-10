# Report: ha-somnus 0.1.2

Temperature sensors, Side A/B naming, Repairs notice for an unreachable pad.

## Verdict

**READY TO COMMIT.** All 54 tests pass: 40 existing tests and 14 new ones.
Nothing is committed yet. The owner commits and pushes.

## Gate check

Before any change:

- `git --no-optional-locks status`: "On branch main. Your branch is up to
  date with 'origin/main'. nothing to commit, working tree clean"
- `git rev-parse HEAD`: `a7d01bb2c1145d64befbf912d9e6d56ab996909a`. This is
  `a7d01bb`, as required. `main` points to the same commit.

The gate passed.

## Entities after 0.1.2

`<eid>` is the config entry id. Every unique_id is `<eid>_<key>`, built the
same way as in 0.1.0/0.1.1 (`SomnusEntity`). The entity_ids below are what a
**new** install gets.

### One Bed (5 entities: 3 from 0.1.1 + 2 new sensors)

| Entity name (friendly name) | entity_id | unique_id | Unit |
|---|---|---|---|
| Somnus (climate) | `climate.somnus` | `<eid>_side0` | °C native (HA converts) |
| Somnus Water temperature | `sensor.somnus_water_temperature` | `<eid>_side0_water_temperature` | °C (new) |
| Somnus Target temperature | `sensor.somnus_target_temperature` | `<eid>_side0_target_temperature` | °C (new) |
| Somnus Water low | `binary_sensor.somnus_water_low` | `<eid>_side0_water_low` | none |
| Somnus Pad error | `binary_sensor.somnus_pad_error` | `<eid>_error` | none |

### Dual Sides (9 entities: 5 from 0.1.1 + 4 new sensors)

| Entity name (friendly name) | entity_id (new install) | unique_id | Unit |
|---|---|---|---|
| Somnus Side A (climate) | `climate.somnus_side_a` | `<eid>_side0` | °C native |
| Somnus Side B (climate) | `climate.somnus_side_b` | `<eid>_side1` | °C native |
| Somnus Side A water temperature | `sensor.somnus_side_a_water_temperature` | `<eid>_side0_water_temperature` | °C (new) |
| Somnus Side A target temperature | `sensor.somnus_side_a_target_temperature` | `<eid>_side0_target_temperature` | °C (new) |
| Somnus Side B water temperature | `sensor.somnus_side_b_water_temperature` | `<eid>_side1_water_temperature` | °C (new) |
| Somnus Side B target temperature | `sensor.somnus_side_b_target_temperature` | `<eid>_side1_target_temperature` | °C (new) |
| Somnus Side A water low | `binary_sensor.somnus_side_a_water_low` | `<eid>_side0_water_low` | none |
| Somnus Side B water low | `binary_sensor.somnus_side_b_water_low` | `<eid>_side1_water_low` | none |
| Somnus Pad error | `binary_sensor.somnus_pad_error` | `<eid>_error` | none |

The sensors use device_class `temperature`, state_class `measurement`,
native unit `°C` and suggested_display_precision 1. HA shows them in °F when
its unit system is Fahrenheit.

On an **existing** 0.1.1 Dual Sides install the unique_ids are unchanged. The
entities keep their old entity_ids, such as `climate.somnus_side_1` and
`binary_sensor.somnus_side_2_water_low`, and only their friendly names change
to Side A / Side B. `test_upgrade_from_0_1_1_keeps_entity_ids` covers this.
The new sensors on such an install get the `_side_a_` / `_side_b_` ids.

## Exact Repairs text

Issue id: `pad_unreachable_<entry_id>`. Domain `somnus`, severity `warning`,
`is_fixable=False`, translation_key `pad_unreachable`, placeholders `host` and
`port`. The text is identical in `strings.json` and `translations/en.json`:

- **title:** `Can't reach the Somnus pad`
- **description:**

  > Home Assistant has not been able to reach the Somnus pad at {host}:{port} for more than an hour, so its entities are unavailable.
  >
  > In the Somnus app, tap the menu in the top-right corner, then \*\*Advanced\*\*, then \*\*Local API\*\*. Check that \*\*Enable Local API\*\* is on and that the \*\*Device Local IP Address\*\* matches {host}. If the address has changed, open the Somnus integration in Home Assistant and choose \*\*Reconfigure\*\*. Also check that the pad is powered and on the same network.
  >
  > This notice goes away by itself as soon as Home Assistant reaches the pad again.

## Key decisions and reasons

1. **When the outage clock starts.** The clock starts at the first failed
   poll. The issue is raised on the first failed poll where *now − first
   failure > 60 min*; exactly 60 minutes does not count, because the task
   says "more than 60 minutes". Any successful poll resets the clock, so short
   outages never add up. Constants: `UNREACHABLE_ISSUE_AFTER` and
   `ISSUE_UNREACHABLE` in `const.py`.
2. **The clock lives in `hass.data`, not on the coordinator.** It is keyed by
   entry_id (`FAILING_SINCE`, a `HassKey`). When the pad is unreachable at HA
   startup, HA builds a new coordinator on every setup retry, so a clock on
   the coordinator would restart at zero and the issue would never appear for
   a pad that stays down from boot. `test_issue_when_unreachable_since_startup`
   covers this case.
3. **The issue is deleted only by a good poll (and when the entry is
   removed).** HA's current developer docs (now served at
   contributors.home-assistant.io/core/integrations/repairs/) say: "Only
   delete an issue when the problem is really gone". They also say not to
   delete issues in `async_unload_entry` / `async_remove_entry` and to set
   `config_entry_id` instead. So:
   - A reload during an outage keeps both the issue and the clock
     (`test_reload_keeps_issue`).
   - `config_entry_id` is passed to `async_create_issue` when the running HA
     accepts it. This is detected from the function's signature
     (`ISSUES_TAKE_CONFIG_ENTRY_ID`). The installed HA 2025.1.4 does not have
     the argument.
   - Only on HA releases without `config_entry_id`, `async_remove_entry`
     deletes the issue itself. Otherwise a deleted pad's notice would stay
     until restart. It always drops the clock.
4. **Non-persistent issue (the default).** The docs recommend this for
   problems the integration can check for. After a restart the issue is not
   shown again until the pad has once more been unreachable for over an hour.
5. **Severity `warning`, as the task asks.** The docs describe WARNING as
   "Something will break in the future" and ERROR as "Something is broken
   now". ERROR would arguably fit better, but I kept the specified severity
   (see Deviations).
6. **Placeholders `{host}:{port}`.** The user can compare the address HA
   uses with the app's Device Local IP Address. The text also points to
   **Reconfigure**, the existing way to change it.
7. **Sensors use an `EntityDescription` with `value_fn`,** following the
   current sensor docs. `native_value` returns `None` for a null `current_t`,
   which gives state `unknown`, not an error. When the pad is unreachable,
   availability comes from `CoordinatorEntity` as before.
8. **Translation keys renamed** from `side_1`/`side_2` to `side_a`/`side_b`
   (climate and water-low). Translation keys are not part of unique_ids, so
   this is internal only. HA updates the stored `translation_key` in the
   registry when the entity is added.
9. **One Bed cleanup widened.** `_remove_side1_entities` now removes every
   unique_id equal to `<eid>_side1` or starting with `<eid>_side1_`. That
   includes the new side-1 sensors after switching from Dual Sides to One
   Bed. Before, it matched only two exact suffixes. The existing
   `test_options_switch_to_dual` now exercises this with the sensors.
10. **The pre-2026.11 climate bridge is untouched.** Sensors use
    `native_value` / `native_unit_of_measurement`, which exist on every
    supported release. `test_bridge_only_on_pre_native_ha` and
    `test_bridge_left_out_on_native_ha` still pass.

## Deviations

- **Existing tests edited, though not in their intent.** Four existing tests
  hard-coded the fresh-install ids `climate.somnus_side_1/_2` and
  `binary_sensor.somnus_side_1/_2_water_low`. Fresh installs now get
  `_side_a/_side_b`, so those ids, and the expected "Side 1"/"Side 2" friendly
  names, were updated:
  - `test_climate.py`: `test_dual_zone_two_entities` and
    `test_dual_bodies_per_side`
  - `test_binary_sensor_diagnostics.py`: `test_dual_alerts`
  - `test_config_flow.py`: `test_options_switch_to_dual`

  The old ids for upgraded installs are checked by the new
  `test_upgrade_from_0_1_1_keeps_entity_ids`.
- **Behaviour beyond the task, for correctness:**
  - The issue is also raised when the pad has been down since startup.
  - Reloads keep the issue.
  - Removing the entry removes the issue.
  - `config_entry_id` is passed where supported.

  The reasons are in decisions 2 and 3.
- **README and CHANGELOG wording.** They say that only display names change
  *for existing installs*. They also state that new installs get
  `_side_a`/`_side_b` entity ids. Without that second part, "only display
  names change" would be inaccurate.
- **Severity kept at `warning`** as specified, even though HA's docs suggest
  `error` for "broken now". This is a judgement call for the owner.

Nothing else deviates.

## Scratch files

None. The report was built by appending command output directly, with no
intermediate files. Running pytest refreshed the existing git-ignored
`.pytest_cache/` and `__pycache__/` directories, as earlier runs did.

## What cannot be verified without the real HA install

- How the Repairs card looks in Settings → Repairs, and how the
  `**bold**` markdown and placeholders render there.
- Long-term statistics actually being compiled for the new sensors by the
  recorder (tests check device/state class and unit only).
- Behaviour on HA 2026.11+:
  - The real `config_entry_id` path: the issue hidden while the entry is
    disabled and removed with the entry. This was tested only by simulating
    the argument.
  - Absence of deprecation warnings for the new sensors.

  The test venv is HA 2025.1.4.
- hassfest validation of `strings.json` (not run here).
- That side0 is the side the Somnus app calls "A". This needs a dual-zone
  owner.
- Entity-id behaviour on a real upgraded 0.1.1 install. It was tested only
  against a registry pre-filled the way 0.1.1 leaves it.

## Raw pytest output

`.venv/bin/pytest -v -p no:sugar`, unfiltered:

```
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-8.3.4, pluggy-1.7.0 -- /Users/matthew/Projects/ha-somnus/.venv/bin/python3.12
cachedir: .pytest_cache
rootdir: /Users/matthew/Projects/ha-somnus
configfile: pyproject.toml
testpaths: tests
plugins: asyncio-0.24.0, cov-6.0.0, github-actions-annotate-failures-0.2.0, respx-0.21.1, pytest_freezer-0.4.8, socket-0.7.0, picked-0.5.0, aiohttp-1.0.5, syrupy-4.8.0, anyio-4.16.0, timeout-2.3.1, unordered-0.6.1, xdist-3.6.1, requests-mock-1.12.1, homeassistant-custom-component-0.13.205
asyncio: mode=Mode.AUTO, default_loop_scope=function
collecting ... collected 54 items

tests/test_binary_sensor_diagnostics.py::test_dual_alerts PASSED         [  1%]
tests/test_binary_sensor_diagnostics.py::test_single_has_one_water_sensor PASSED [  3%]
tests/test_binary_sensor_diagnostics.py::test_diagnostics_redacts_address PASSED [  5%]
tests/test_climate.py::test_single_zone_one_entity PASSED                [  7%]
tests/test_climate.py::test_single_set_temperature PASSED                [  9%]
tests/test_climate.py::test_single_on_off PASSED                         [ 11%]
tests/test_climate.py::test_single_never_writes_side1 PASSED             [ 12%]
tests/test_climate.py::test_set_temperature_with_hvac_mode PASSED        [ 14%]
tests/test_climate.py::test_out_of_range_rejected[11] PASSED             [ 16%]
tests/test_climate.py::test_out_of_range_rejected[43] PASSED             [ 18%]
tests/test_climate.py::test_fahrenheit_converted_to_celsius PASSED       [ 20%]
tests/test_climate.py::test_fahrenheit_limits_match_app PASSED           [ 22%]
tests/test_climate.py::test_fahrenheit_range_ends_reach_pad[54-12.2] PASSED [ 24%]
tests/test_climate.py::test_fahrenheit_range_ends_reach_pad[108-42.2] PASSED [ 25%]
tests/test_climate.py::test_fahrenheit_out_of_range_rejected[53] PASSED  [ 27%]
tests/test_climate.py::test_fahrenheit_out_of_range_rejected[109] PASSED [ 29%]
tests/test_climate.py::test_celsius_range_ends_accepted[12] PASSED       [ 31%]
tests/test_climate.py::test_celsius_range_ends_accepted[42] PASSED       [ 33%]
tests/test_climate.py::test_entity_provides_native_api_only PASSED       [ 35%]
tests/test_climate.py::test_bridge_only_on_pre_native_ha PASSED          [ 37%]
tests/test_climate.py::test_bridge_left_out_on_native_ha PASSED          [ 38%]
tests/test_climate.py::test_command_failure_raises PASSED                [ 40%]
tests/test_climate.py::test_dual_zone_two_entities PASSED                [ 42%]
tests/test_climate.py::test_dual_bodies_per_side[climate.somnus_side_a-side0] PASSED [ 44%]
tests/test_climate.py::test_dual_bodies_per_side[climate.somnus_side_b-side1] PASSED [ 46%]
tests/test_config_flow.py::test_user_success PASSED                      [ 48%]
tests/test_config_flow.py::test_user_cannot_connect PASSED               [ 50%]
tests/test_config_flow.py::test_user_timeout PASSED                      [ 51%]
tests/test_config_flow.py::test_user_not_json PASSED                     [ 53%]
tests/test_config_flow.py::test_user_wrong_json PASSED                   [ 55%]
tests/test_config_flow.py::test_user_http_404 PASSED                     [ 57%]
tests/test_config_flow.py::test_user_already_configured PASSED           [ 59%]
tests/test_config_flow.py::test_reconfigure PASSED                       [ 61%]
tests/test_config_flow.py::test_options_switch_to_dual PASSED            [ 62%]
tests/test_coordinator.py::test_normal_poll_real_fixture PASSED          [ 64%]
tests/test_coordinator.py::test_polls_on_interval PASSED                 [ 66%]
tests/test_coordinator.py::test_null_current_t PASSED                    [ 68%]
tests/test_coordinator.py::test_offline_at_startup_retries PASSED        [ 70%]
tests/test_coordinator.py::test_goes_offline_and_recovers PASSED         [ 72%]
tests/test_coordinator.py::test_malformed_body_marks_unavailable PASSED  [ 74%]
tests/test_repairs.py::test_no_issue_after_short_outages PASSED          [ 75%]
tests/test_repairs.py::test_issue_after_an_hour_then_cleared PASSED      [ 77%]
tests/test_repairs.py::test_issue_when_unreachable_since_startup PASSED  [ 79%]
tests/test_repairs.py::test_issue_removed_with_entry PASSED              [ 81%]
tests/test_repairs.py::test_issue_text PASSED                            [ 83%]
tests/test_repairs.py::test_reload_keeps_issue PASSED                    [ 85%]
tests/test_repairs.py::test_issue_tied_to_entry_where_supported PASSED   [ 87%]
tests/test_repairs.py::test_config_entry_id_detection PASSED             [ 88%]
tests/test_sensor.py::test_single_two_sensors PASSED                     [ 90%]
tests/test_sensor.py::test_dual_four_sensors PASSED                      [ 92%]
tests/test_sensor.py::test_null_current_t_is_unknown PASSED              [ 94%]
tests/test_sensor.py::test_fahrenheit_display_converts PASSED            [ 96%]
tests/test_sensor.py::test_dual_names_side_a_b_unique_ids_unchanged PASSED [ 98%]
tests/test_sensor.py::test_upgrade_from_0_1_1_keeps_entity_ids PASSED    [100%]

============================== 54 passed in 1.33s ==============================
```

## git --no-optional-locks diff --stat

No commit has been made. Tracked changes:

```
 CHANGELOG.md                                  | 25 +++++++++
 README.md                                     | 35 +++++++++++--
 custom_components/somnus/__init__.py          | 30 ++++++++---
 custom_components/somnus/binary_sensor.py     |  4 +-
 custom_components/somnus/climate.py           |  3 +-
 custom_components/somnus/const.py             |  5 ++
 custom_components/somnus/coordinator.py       | 74 +++++++++++++++++++++++++--
 custom_components/somnus/manifest.json        |  2 +-
 custom_components/somnus/strings.json         | 42 ++++++++++++---
 custom_components/somnus/translations/en.json | 42 ++++++++++++---
 tests/test_binary_sensor_diagnostics.py       |  4 +-
 tests/test_climate.py                         | 12 ++---
 tests/test_config_flow.py                     |  2 +-
 13 files changed, 238 insertions(+), 42 deletions(-)
```

New, untracked files (not shown by diff --stat):

- `custom_components/somnus/sensor.py`
- `docs/REPORT-0.1.2.md`
- `tests/test_repairs.py`
- `tests/test_sensor.py`
