"""Climate tests: bodies per side, on/off, single vs dual, unit conversion."""

from __future__ import annotations

import importlib

import aiohttp
import pytest
from .ha_compat import AiohttpClientMocker

from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    DOMAIN as CLIMATE_DOMAIN,
    ClimateEntity,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_TEMPERATURE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    HVACMode,
)
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import async_get_platforms
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from custom_components.somnus import climate as somnus_climate
from custom_components.somnus.const import DOMAIN

from .conftest import (
    POWER_URL,
    STATE_URL,
    gets,
    load_fixture,
    mock_pad,
    posts,
    setup_entry,
)


async def _call(hass: HomeAssistant, service: str, entity_id: str, **data) -> None:
    await hass.services.async_call(
        CLIMATE_DOMAIN, service, {ATTR_ENTITY_ID: entity_id, **data}, blocking=True
    )
    await hass.async_block_till_done()


# ---- single zone ---------------------------------------------------------


async def test_single_zone_one_entity(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """One Bed: exactly one climate entity, named after the device."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    assert hass.states.async_entity_ids(CLIMATE_DOMAIN) == ["climate.somnus"]
    state = hass.states.get("climate.somnus")
    assert state.attributes["friendly_name"] == "Somnus"
    assert state.attributes["hvac_modes"] == [HVACMode.OFF, HVACMode.HEAT_COOL]
    # Celsius limits and step unchanged by 0.1.1.
    assert state.attributes["min_temp"] == 12.0
    assert state.attributes["max_temp"] == 42.0
    assert state.attributes["target_temp_step"] == 1.0


async def test_single_set_temperature(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """Set temp posts side0 only, then refreshes."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    before = gets(aioclient_mock)
    await _call(hass, SERVICE_SET_TEMPERATURE, "climate.somnus", **{ATTR_TEMPERATURE: 20})
    assert posts(aioclient_mock) == [("/api/target_t", {"side0": {"target_t": 20.0}})]
    assert gets(aioclient_mock) == before + 1  # immediate refresh after the command


async def test_single_on_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """turn_on / turn_off / set_hvac_mode post /api/power for side0."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    await _call(hass, SERVICE_TURN_ON, "climate.somnus")
    await _call(hass, SERVICE_TURN_OFF, "climate.somnus")
    await _call(hass, SERVICE_SET_HVAC_MODE, "climate.somnus", **{ATTR_HVAC_MODE: HVACMode.HEAT_COOL})
    await _call(hass, SERVICE_SET_HVAC_MODE, "climate.somnus", **{ATTR_HVAC_MODE: HVACMode.OFF})
    assert posts(aioclient_mock) == [
        ("/api/power", {"side0": {"is_on": True}}),
        ("/api/power", {"side0": {"is_on": False}}),
        ("/api/power", {"side0": {"is_on": True}}),
        ("/api/power", {"side0": {"is_on": False}}),
    ]


async def test_single_never_writes_side1(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """In One Bed mode no body ever contains side1."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    await _call(hass, SERVICE_SET_TEMPERATURE, "climate.somnus", **{ATTR_TEMPERATURE: 30})
    await _call(hass, SERVICE_TURN_ON, "climate.somnus")
    assert all("side1" not in body for _, body in posts(aioclient_mock))


async def test_set_temperature_with_hvac_mode(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """set_temperature with hvac_mode sets temp, then power."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    await _call(
        hass,
        SERVICE_SET_TEMPERATURE,
        "climate.somnus",
        **{ATTR_TEMPERATURE: 22, ATTR_HVAC_MODE: HVACMode.HEAT_COOL},
    )
    assert posts(aioclient_mock) == [
        ("/api/target_t", {"side0": {"target_t": 22.0}}),
        ("/api/power", {"side0": {"is_on": True}}),
    ]


@pytest.mark.parametrize("temp", [11, 43])
async def test_out_of_range_rejected(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry, temp: int
) -> None:
    """HA refuses targets outside 12-42 C before anything is sent."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    with pytest.raises(ServiceValidationError):
        await _call(hass, SERVICE_SET_TEMPERATURE, "climate.somnus", **{ATTR_TEMPERATURE: temp})
    assert posts(aioclient_mock) == []


async def test_fahrenheit_converted_to_celsius(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """With HA in Fahrenheit, 68 F goes over the wire as 20.0 C."""
    hass.config.units = US_CUSTOMARY_SYSTEM
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    await _call(hass, SERVICE_SET_TEMPERATURE, "climate.somnus", **{ATTR_TEMPERATURE: 68})
    assert posts(aioclient_mock) == [("/api/target_t", {"side0": {"target_t": 20.0}})]


async def test_fahrenheit_limits_match_app(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """With HA in Fahrenheit the limits are the Somnus app's 54-108 F, not 53.6-107.6."""
    hass.config.units = US_CUSTOMARY_SYSTEM
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    state = hass.states.get("climate.somnus")
    assert state.attributes["min_temp"] == 54.0
    assert state.attributes["max_temp"] == 108.0


@pytest.mark.parametrize(
    ("temp_f", "sent_c"),
    [(54, 12.2), (108, 42.2)],  # (54-32)*5/9 = 12.22, (108-32)*5/9 = 42.22
)
async def test_fahrenheit_range_ends_reach_pad(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    temp_f: int,
    sent_c: float,
) -> None:
    """54 F and 108 F are accepted and reach the pad inside its 12.0-42.3 C range."""
    hass.config.units = US_CUSTOMARY_SYSTEM
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    await _call(hass, SERVICE_SET_TEMPERATURE, "climate.somnus", **{ATTR_TEMPERATURE: temp_f})
    assert posts(aioclient_mock) == [("/api/target_t", {"side0": {"target_t": sent_c}})]
    assert 12.0 <= sent_c <= 42.3


@pytest.mark.parametrize("temp_f", [53, 109])
async def test_fahrenheit_out_of_range_rejected(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry, temp_f: int
) -> None:
    """In Fahrenheit, HA refuses targets outside 54-108 F before anything is sent."""
    hass.config.units = US_CUSTOMARY_SYSTEM
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    with pytest.raises(ServiceValidationError):
        await _call(hass, SERVICE_SET_TEMPERATURE, "climate.somnus", **{ATTR_TEMPERATURE: temp_f})
    assert posts(aioclient_mock) == []


@pytest.mark.parametrize("temp", [12, 42])
async def test_celsius_range_ends_accepted(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry, temp: int
) -> None:
    """In Celsius both ends of 12-42 C are accepted and sent unchanged."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    await _call(hass, SERVICE_SET_TEMPERATURE, "climate.somnus", **{ATTR_TEMPERATURE: temp})
    assert posts(aioclient_mock) == [("/api/target_t", {"side0": {"target_t": float(temp)}})]


# ---- native temperature API (HA 2026.11 deprecation) ---------------------

# Members HA 2026.11 deprecates in favour of native_* (gone in 2027.11).
DEPRECATED_CLIMATE_MEMBERS = {
    "temperature_unit",
    "_attr_temperature_unit",
    "current_temperature",
    "_attr_current_temperature",
    "target_temperature",
    "_attr_target_temperature",
    "target_temperature_high",
    "_attr_target_temperature_high",
    "target_temperature_low",
    "_attr_target_temperature_low",
}


def _own_classes(cls: type) -> list[type]:
    """Classes of this integration in cls's MRO."""
    return [k for k in cls.__mro__ if k.__module__.startswith("custom_components.somnus")]


def test_entity_provides_native_api_only() -> None:
    """The entity itself defines only native_* members, never the deprecated ones."""
    entity_classes = [
        k
        for k in _own_classes(somnus_climate.SomnusClimate)
        if k is not somnus_climate._PreNativeTemperatureBridge
    ]
    assert somnus_climate.SomnusClimate in entity_classes
    for klass in entity_classes:
        assert DEPRECATED_CLIMATE_MEMBERS.isdisjoint(vars(klass)), klass
    # HA 2026.12+ wraps cached _attr_ values in a property, so the value is
    # checked on an instance in the test below.
    assert "_attr_native_temperature_unit" in vars(somnus_climate.SomnusClimate)
    assert "native_current_temperature" in vars(somnus_climate.SomnusClimate)
    assert "native_target_temperature" in vars(somnus_climate.SomnusClimate)


async def test_entity_native_temperature_unit_is_celsius(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """The live climate entity reports Celsius as its native unit."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    # async_get_platforms is a public helper on HA 2025.1 and newer, so no
    # version-specific hass.data key is needed to reach the entity object.
    entities = [
        platform.entities["climate.somnus"]
        for platform in async_get_platforms(hass, DOMAIN)
        if platform.domain == CLIMATE_DOMAIN
    ]
    assert len(entities) == 1
    entity = entities[0]
    assert isinstance(entity, somnus_climate.SomnusClimate)
    assert entity.native_temperature_unit == UnitOfTemperature.CELSIUS


def test_bridge_only_on_pre_native_ha() -> None:
    """The old-name bridge is in the class only when HA lacks native_temperature_unit."""
    native = hasattr(ClimateEntity, "native_temperature_unit")
    assert somnus_climate.HAS_NATIVE_TEMPERATURE_API is native
    assert (somnus_climate._PreNativeTemperatureBridge in somnus_climate.SomnusClimate.__mro__) is (
        not native
    )


def test_bridge_left_out_on_native_ha(monkeypatch: pytest.MonkeyPatch) -> None:
    """Simulate HA 2026.11+: with native_temperature_unit on ClimateEntity, no bridge.

    Then no class of this integration in the MRO carries a deprecated member,
    which is what HA 2026.11 checks before warning.
    """
    if hasattr(ClimateEntity, "native_temperature_unit"):
        pytest.skip("HA already has the native API; covered by the tests above")
    try:
        monkeypatch.setattr(
            ClimateEntity, "native_temperature_unit", property(lambda self: "°C"), raising=False
        )
        module = importlib.reload(somnus_climate)
        assert module.HAS_NATIVE_TEMPERATURE_API is True
        assert module._PreNativeTemperatureBridge not in module.SomnusClimate.__mro__
        for klass in _own_classes(module.SomnusClimate):
            assert DEPRECATED_CLIMATE_MEMBERS.isdisjoint(vars(klass)), klass
    finally:
        monkeypatch.undo()
        importlib.reload(somnus_climate)


async def test_command_failure_raises(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """A failed POST surfaces as HomeAssistantError."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    aioclient_mock.clear_requests()
    aioclient_mock.get(STATE_URL, json=load_fixture("state_real.json"))
    aioclient_mock.post(POWER_URL, exc=aiohttp.ClientConnectionError())
    with pytest.raises(HomeAssistantError):
        await _call(hass, SERVICE_TURN_ON, "climate.somnus")


# ---- dual zone -----------------------------------------------------------


async def test_dual_zone_two_entities(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, dual_entry
) -> None:
    """Dual Sides: Side A (side0) and Side B (side1) with their own state."""
    mock_pad(aioclient_mock, load_fixture("state_dual_alerts.json"))
    await setup_entry(hass, dual_entry)
    s1 = hass.states.get("climate.somnus_side_a")
    s2 = hass.states.get("climate.somnus_side_b")
    assert s1.attributes["friendly_name"] == "Somnus Side A"
    assert s2.attributes["friendly_name"] == "Somnus Side B"
    assert (s1.state, s1.attributes["temperature"], s1.attributes["current_temperature"]) == (
        "heat_cool",
        19.0,
        19.4,
    )
    assert (s2.state, s2.attributes["temperature"], s2.attributes["current_temperature"]) == (
        "off",
        30.0,
        27.2,
    )


@pytest.mark.parametrize(
    ("entity_id", "side_key"),
    [("climate.somnus_side_a", "side0"), ("climate.somnus_side_b", "side1")],
)
async def test_dual_bodies_per_side(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    dual_entry,
    entity_id: str,
    side_key: str,
) -> None:
    """Each entity writes only its own side, one side per POST."""
    mock_pad(aioclient_mock, load_fixture("state_dual_alerts.json"))
    await setup_entry(hass, dual_entry)
    await _call(hass, SERVICE_SET_TEMPERATURE, entity_id, **{ATTR_TEMPERATURE: 25.5})
    await _call(hass, SERVICE_TURN_ON, entity_id)
    await _call(hass, SERVICE_TURN_OFF, entity_id)
    assert posts(aioclient_mock) == [
        ("/api/target_t", {side_key: {"target_t": 25.5}}),
        ("/api/power", {side_key: {"is_on": True}}),
        ("/api/power", {side_key: {"is_on": False}}),
    ]
