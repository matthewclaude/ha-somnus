"""Coordinator tests: normal poll, null current_t, pad offline."""

from __future__ import annotations

import aiohttp
from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant

from custom_components.somnus.const import DEFAULT_SCAN_INTERVAL

from .conftest import STATE_URL, gets, load_fixture, mock_pad, setup_entry


async def test_normal_poll_real_fixture(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """The recorded real response maps onto the climate entity."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    assert single_entry.state is ConfigEntryState.LOADED

    state = hass.states.get("climate.somnus")
    assert state.state == "off"
    assert state.attributes["temperature"] == 25.6  # pad holds 25.56; HA shows tenths
    assert state.attributes["current_temperature"] == 23.9  # precision 0.1
    assert state.attributes["min_temp"] == 12
    assert state.attributes["max_temp"] == 42
    assert state.attributes["target_temp_step"] == 1
    assert hass.states.get("binary_sensor.somnus_water_low").state == "off"
    assert hass.states.get("binary_sensor.somnus_pad_error").state == "off"


async def test_polls_on_interval(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A new GET happens every DEFAULT_SCAN_INTERVAL."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    before = gets(aioclient_mock)
    freezer.tick(DEFAULT_SCAN_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert gets(aioclient_mock) == before + 1


async def test_null_current_t(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """current_t null (before first sensor reading) is 'unknown', not an error."""
    mock_pad(aioclient_mock, load_fixture("state_null_current.json"))
    await setup_entry(hass, single_entry)
    state = hass.states.get("climate.somnus")
    assert state.state == "heat_cool"
    assert state.attributes["current_temperature"] is None
    assert state.attributes["temperature"] == 20.0


async def test_offline_at_startup_retries(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """Pad offline at startup: entry goes to SETUP_RETRY."""
    aioclient_mock.get(STATE_URL, exc=aiohttp.ClientConnectionError())
    single_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(single_entry.entry_id)
    await hass.async_block_till_done()
    assert single_entry.state is ConfigEntryState.SETUP_RETRY


async def test_goes_offline_and_recovers(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Pad disappears: entities unavailable. Pad returns: available again."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    assert hass.states.get("climate.somnus").state == "off"

    aioclient_mock.clear_requests()
    aioclient_mock.get(STATE_URL, exc=TimeoutError())
    freezer.tick(DEFAULT_SCAN_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("climate.somnus").state == STATE_UNAVAILABLE
    assert hass.states.get("binary_sensor.somnus_water_low").state == STATE_UNAVAILABLE

    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    freezer.tick(DEFAULT_SCAN_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("climate.somnus").state == "off"


async def test_malformed_body_marks_unavailable(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A body missing side1 fails the update cleanly."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    bad = load_fixture("state_real.json")
    del bad["side1"]
    mock_pad(aioclient_mock, bad)
    freezer.tick(DEFAULT_SCAN_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("climate.somnus").state == STATE_UNAVAILABLE
