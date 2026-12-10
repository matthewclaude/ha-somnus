"""Climate tests: bodies per side, on/off, single vs dual, unit conversion."""

from __future__ import annotations

import aiohttp
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    DOMAIN as CLIMATE_DOMAIN,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_TEMPERATURE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    HVACMode,
)
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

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
    state = hass.states.get("climate.somnus")
    assert state.attributes["min_temp"] == 53.6  # 12 C
    assert state.attributes["max_temp"] == 107.6  # 42 C
    await _call(hass, SERVICE_SET_TEMPERATURE, "climate.somnus", **{ATTR_TEMPERATURE: 68})
    assert posts(aioclient_mock) == [("/api/target_t", {"side0": {"target_t": 20.0}})]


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
    """Dual Sides: Side 1 (side0) and Side 2 (side1) with their own state."""
    mock_pad(aioclient_mock, load_fixture("state_dual_alerts.json"))
    await setup_entry(hass, dual_entry)
    s1 = hass.states.get("climate.somnus_side_1")
    s2 = hass.states.get("climate.somnus_side_2")
    assert s1.attributes["friendly_name"] == "Somnus Side 1"
    assert s2.attributes["friendly_name"] == "Somnus Side 2"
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
    [("climate.somnus_side_1", "side0"), ("climate.somnus_side_2", "side1")],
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
