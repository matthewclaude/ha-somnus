"""Binary sensor and diagnostics tests."""

from __future__ import annotations

from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant.core import HomeAssistant

from custom_components.somnus.diagnostics import async_get_config_entry_diagnostics

from .conftest import HOST, load_fixture, mock_pad, setup_entry


async def test_dual_alerts(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, dual_entry
) -> None:
    """Water low per side and the pad error flag."""
    mock_pad(aioclient_mock, load_fixture("state_dual_alerts.json"))
    await setup_entry(hass, dual_entry)
    assert hass.states.get("binary_sensor.somnus_side_1_water_low").state == "off"
    assert hass.states.get("binary_sensor.somnus_side_2_water_low").state == "on"
    error = hass.states.get("binary_sensor.somnus_pad_error")
    assert error.state == "on"
    assert error.attributes["device_class"] == "problem"


async def test_single_has_one_water_sensor(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """One Bed: one water-low sensor, plus the error sensor."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    assert sorted(hass.states.async_entity_ids("binary_sensor")) == [
        "binary_sensor.somnus_pad_error",
        "binary_sensor.somnus_water_low",
    ]


async def test_diagnostics_redacts_address(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """Diagnostics carry the raw state but not the pad's address."""
    real = load_fixture("state_real.json")
    mock_pad(aioclient_mock, real)
    await setup_entry(hass, single_entry)
    diag = await async_get_config_entry_diagnostics(hass, single_entry)
    assert diag["state"] == real
    assert diag["dual_sides"] is False
    assert diag["entry"]["data"]["host"] == "**REDACTED**"
    assert diag["entry"]["unique_id"] == "**REDACTED**"
    assert HOST not in repr(diag)
