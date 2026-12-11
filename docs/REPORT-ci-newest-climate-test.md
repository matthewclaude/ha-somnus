# REPORT: CI "HA newest" climate test fix

**Verdict: DONE** — tests/test_climate.py changed only; 59 passed locally on HA 2025.1.4 (was 58). The HA newest (2026.12.2 / Python 3.14) job is not verified locally.

## Gate

1. `git --no-optional-locks status` — PASS
```
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```
2. `git rev-parse HEAD origin/main` — PASS (match)
```
2367335d243df245086dfaf395b27ea7b2a03b68
2367335d243df245086dfaf395b27ea7b2a03b68
```
3. `.venv/bin/python -m pytest` — PASS, baseline 58 passed
```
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

============================== 58 passed in 1.43s ==============================
```

## How the entity object is reached

The new test `test_entity_native_temperature_unit_is_celsius` sets up the integration with `mock_pad` + `setup_entry` (One Bed entry), then gets the live `SomnusClimate` via the public helper `homeassistant.helpers.entity_platform.async_get_platforms(hass, "somnus")`, picks the platform whose `domain == "climate"`, and reads `platform.entities["climate.somnus"]`. No `hass.data` key is read directly in the test. It asserts the object is a `SomnusClimate` and `entity.native_temperature_unit == UnitOfTemperature.CELSIUS`. On HA 2025.1 that property is supplied by `_PreNativeTemperatureBridge`; on HA 2026.11+ by `ClimateEntity` itself.

## Diff of tests/test_climate.py
```diff
diff --git a/tests/test_climate.py b/tests/test_climate.py
index 217a361..69187f9 100644
--- a/tests/test_climate.py
+++ b/tests/test_climate.py
@@ -18,12 +18,14 @@ from homeassistant.components.climate import (
     SERVICE_TURN_ON,
     HVACMode,
 )
-from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE
+from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE, UnitOfTemperature
 from homeassistant.core import HomeAssistant
 from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
+from homeassistant.helpers.entity_platform import async_get_platforms
 from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
 
 from custom_components.somnus import climate as somnus_climate
+from custom_components.somnus.const import DOMAIN
 
 from .conftest import (
     POWER_URL,
@@ -232,11 +234,32 @@ def test_entity_provides_native_api_only() -> None:
     assert somnus_climate.SomnusClimate in entity_classes
     for klass in entity_classes:
         assert DEPRECATED_CLIMATE_MEMBERS.isdisjoint(vars(klass)), klass
-    assert vars(somnus_climate.SomnusClimate)["_attr_native_temperature_unit"] == "°C"
+    # HA 2026.12+ wraps cached _attr_ values in a property, so the value is
+    # checked on an instance in the test below.
+    assert "_attr_native_temperature_unit" in vars(somnus_climate.SomnusClimate)
     assert "native_current_temperature" in vars(somnus_climate.SomnusClimate)
     assert "native_target_temperature" in vars(somnus_climate.SomnusClimate)
 
 
+async def test_entity_native_temperature_unit_is_celsius(
+    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
+) -> None:
+    """The live climate entity reports Celsius as its native unit."""
+    mock_pad(aioclient_mock, load_fixture("state_real.json"))
+    await setup_entry(hass, single_entry)
+    # async_get_platforms is a public helper on HA 2025.1 and newer, so no
+    # version-specific hass.data key is needed to reach the entity object.
+    entities = [
+        platform.entities["climate.somnus"]
+        for platform in async_get_platforms(hass, DOMAIN)
+        if platform.domain == CLIMATE_DOMAIN
+    ]
+    assert len(entities) == 1
+    entity = entities[0]
+    assert isinstance(entity, somnus_climate.SomnusClimate)
+    assert entity.native_temperature_unit == UnitOfTemperature.CELSIUS
+
+
 def test_bridge_only_on_pre_native_ha() -> None:
     """The old-name bridge is in the class only when HA lacks native_temperature_unit."""
     native = hasattr(ClimateEntity, "native_temperature_unit")
```

## Checks

`.venv/bin/python -m pytest --cov --cov-report=term-missing` — PASS, 59 passed (raw, unfiltered):
```
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-8.3.4, pluggy-1.7.0
rootdir: /Users/matthew/Projects/ha-somnus
configfile: pyproject.toml
testpaths: tests
plugins: asyncio-0.24.0, cov-6.0.0, github-actions-annotate-failures-0.2.0, pytest_freezer-0.4.8, sugar-1.0.0, socket-0.7.0, picked-0.5.0, aiohttp-1.0.5, syrupy-4.8.0, anyio-4.16.0, timeout-2.3.1, unordered-0.6.1, xdist-3.6.1, requests-mock-1.12.1, homeassistant-custom-component-0.13.205
asyncio: mode=Mode.AUTO, default_loop_scope=function
collected 59 items

tests/test_binary_sensor_diagnostics.py ...                              [  5%]
tests/test_climate.py .......................                            [ 44%]
tests/test_config_flow.py .........                                      [ 59%]
tests/test_coordinator.py ......                                         [ 69%]
tests/test_icons.py ....                                                 [ 76%]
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


============================== 59 passed in 2.13s ==============================
```

`git diff --stat`:
```
 tests/test_climate.py | 27 +++++++++++++++++++++++++--
 1 file changed, 25 insertions(+), 2 deletions(-)
```

`git --no-optional-locks status --short` (before writing this report):
```
 M tests/test_climate.py
```
HEAD: `2367335d243df245086dfaf395b27ea7b2a03b68`

Note: this report file itself will also appear as untracked (`?? docs/REPORT-ci-newest-climate-test.md`).

## Deviations

- Three imports added to tests/test_climate.py for the new test: `UnitOfTemperature` (on the existing `homeassistant.const` import line), `async_get_platforms` from `homeassistant.helpers.entity_platform`, and `DOMAIN` from `custom_components.somnus.const`.
- The edits were applied as four exact, uniquely-matched string replacements by a short Python script, which then wrote the file back (rather than via the editor tool). The content change is only what the diff above shows.

## Not verifiable locally

- The CI job "HA newest" (HA 2026.12.2, Python 3.14). The local .venv is HA 2025.1.4 on Python 3.12, so the property-wrapping of `_attr_native_temperature_unit` cannot be reproduced here. That `"_attr_native_temperature_unit" in vars(SomnusClimate)` holds on 2026.12 follows from the metaclass replacing the class attribute with a property under the same name (per the CI failure message), and `async_get_platforms` / `EntityPlatform.entities` are expected to be unchanged there — only GitHub can confirm.
