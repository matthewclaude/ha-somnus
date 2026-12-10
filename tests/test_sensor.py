"""Sensor tests: temperature sensors per side, Side A/B naming, stable unique_ids."""

from __future__ import annotations

import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant.const import STATE_UNKNOWN, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from custom_components.somnus.const import DOMAIN

from .conftest import load_fixture, mock_pad, setup_entry


def _uids(hass: HomeAssistant, entry) -> dict[str, str]:
    """entity_id -> unique_id for every entity of the entry."""
    registry = er.async_get(hass)
    return {
        e.entity_id: e.unique_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)
    }


async def test_single_two_sensors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """One Bed: water and target temperature for side0, no side prefix."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    assert sorted(hass.states.async_entity_ids("sensor")) == [
        "sensor.somnus_target_temperature",
        "sensor.somnus_water_temperature",
    ]
    water = hass.states.get("sensor.somnus_water_temperature")
    target = hass.states.get("sensor.somnus_target_temperature")
    assert float(water.state) == pytest.approx(23.851716)
    assert float(target.state) == pytest.approx(25.56)
    for state, name in ((water, "Somnus Water temperature"), (target, "Somnus Target temperature")):
        assert state.attributes["friendly_name"] == name
        assert state.attributes["device_class"] == "temperature"
        assert state.attributes["state_class"] == "measurement"
        assert state.attributes["unit_of_measurement"] == UnitOfTemperature.CELSIUS
    uids = _uids(hass, single_entry)
    eid = single_entry.entry_id
    assert uids["sensor.somnus_water_temperature"] == f"{eid}_side0_water_temperature"
    assert uids["sensor.somnus_target_temperature"] == f"{eid}_side0_target_temperature"


async def test_dual_four_sensors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, dual_entry
) -> None:
    """Dual Sides: both sensors for Side A (side0) and Side B (side1)."""
    mock_pad(aioclient_mock, load_fixture("state_dual_alerts.json"))
    await setup_entry(hass, dual_entry)
    expected = {
        # entity_id: (friendly_name, value, unique_id suffix)
        "sensor.somnus_side_a_water_temperature": (
            "Somnus Side A water temperature",
            19.4,
            "side0_water_temperature",
        ),
        "sensor.somnus_side_a_target_temperature": (
            "Somnus Side A target temperature",
            19.0,
            "side0_target_temperature",
        ),
        "sensor.somnus_side_b_water_temperature": (
            "Somnus Side B water temperature",
            27.2,
            "side1_water_temperature",
        ),
        "sensor.somnus_side_b_target_temperature": (
            "Somnus Side B target temperature",
            30.0,
            "side1_target_temperature",
        ),
    }
    assert sorted(hass.states.async_entity_ids("sensor")) == sorted(expected)
    uids = _uids(hass, dual_entry)
    for entity_id, (name, value, suffix) in expected.items():
        state = hass.states.get(entity_id)
        assert state.attributes["friendly_name"] == name
        assert float(state.state) == pytest.approx(value)
        assert state.attributes["unit_of_measurement"] == UnitOfTemperature.CELSIUS
        assert uids[entity_id] == f"{dual_entry.entry_id}_{suffix}"


async def test_null_current_t_is_unknown(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, dual_entry
) -> None:
    """current_t null: water temperature is 'unknown' (not unavailable, not an error)."""
    mock_pad(aioclient_mock, load_fixture("state_null_current.json"))
    await setup_entry(hass, dual_entry)
    assert hass.states.get("sensor.somnus_side_a_water_temperature").state == STATE_UNKNOWN
    assert hass.states.get("sensor.somnus_side_b_water_temperature").state == STATE_UNKNOWN
    assert float(hass.states.get("sensor.somnus_side_a_target_temperature").state) == 20.0


async def test_fahrenheit_display_converts(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """With HA in Fahrenheit the sensors show °F, converted from the pad's Celsius."""
    hass.config.units = US_CUSTOMARY_SYSTEM
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    water = hass.states.get("sensor.somnus_water_temperature")
    target = hass.states.get("sensor.somnus_target_temperature")
    assert water.attributes["unit_of_measurement"] == UnitOfTemperature.FAHRENHEIT
    assert target.attributes["unit_of_measurement"] == UnitOfTemperature.FAHRENHEIT
    assert float(water.state) == pytest.approx(23.851716 * 9 / 5 + 32, abs=0.01)  # 74.93
    assert float(target.state) == pytest.approx(25.56 * 9 / 5 + 32, abs=0.01)  # 78.01


async def test_dual_names_side_a_b_unique_ids_unchanged(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, dual_entry
) -> None:
    """Dual Sides names read Side A / Side B; the 0.1.1 unique_ids are all still there."""
    mock_pad(aioclient_mock, load_fixture("state_dual_alerts.json"))
    await setup_entry(hass, dual_entry)
    names = {
        entity_id: hass.states.get(entity_id).attributes["friendly_name"]
        for entity_id in (
            "climate.somnus_side_a",
            "climate.somnus_side_b",
            "binary_sensor.somnus_side_a_water_low",
            "binary_sensor.somnus_side_b_water_low",
        )
    }
    assert names == {
        "climate.somnus_side_a": "Somnus Side A",
        "climate.somnus_side_b": "Somnus Side B",
        "binary_sensor.somnus_side_a_water_low": "Somnus Side A water low",
        "binary_sensor.somnus_side_b_water_low": "Somnus Side B water low",
    }
    eid = dual_entry.entry_id
    # Exactly the unique_ids 0.1.1 created for Dual Sides.
    unique_ids_0_1_1 = {
        f"{eid}_side0",
        f"{eid}_side1",
        f"{eid}_side0_water_low",
        f"{eid}_side1_water_low",
        f"{eid}_error",
    }
    uids = set(_uids(hass, dual_entry).values())
    assert unique_ids_0_1_1 <= uids
    assert uids - unique_ids_0_1_1 == {
        f"{eid}_side{n}_{key}"
        for n in (0, 1)
        for key in ("water_temperature", "target_temperature")
    }


async def test_upgrade_from_0_1_1_keeps_entity_ids(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, dual_entry
) -> None:
    """An existing 0.1.1 install keeps its entity_ids; only the display names change."""
    dual_entry.add_to_hass(hass)
    registry = er.async_get(hass)
    eid = dual_entry.entry_id
    # Registry as 0.1.1 left it: Side 1 / Side 2 entity_ids.
    old = {
        ("climate", f"{eid}_side0"): ("somnus_side_1", "side_1"),
        ("climate", f"{eid}_side1"): ("somnus_side_2", "side_2"),
        ("binary_sensor", f"{eid}_side0_water_low"): ("somnus_side_1_water_low", "side_1_water_low"),
        ("binary_sensor", f"{eid}_side1_water_low"): ("somnus_side_2_water_low", "side_2_water_low"),
    }
    for (platform, unique_id), (object_id, translation_key) in old.items():
        registry.async_get_or_create(
            platform,
            DOMAIN,
            unique_id,
            suggested_object_id=object_id,
            config_entry=dual_entry,
            translation_key=translation_key,
            has_entity_name=True,
        )
    mock_pad(aioclient_mock, load_fixture("state_dual_alerts.json"))
    assert await hass.config_entries.async_setup(eid)
    await hass.async_block_till_done()

    expected = {
        "climate.somnus_side_1": (f"{eid}_side0", "Somnus Side A"),
        "climate.somnus_side_2": (f"{eid}_side1", "Somnus Side B"),
        "binary_sensor.somnus_side_1_water_low": (f"{eid}_side0_water_low", "Somnus Side A water low"),
        "binary_sensor.somnus_side_2_water_low": (f"{eid}_side1_water_low", "Somnus Side B water low"),
    }
    for entity_id, (unique_id, name) in expected.items():
        reg_entry = registry.async_get(entity_id)
        assert reg_entry is not None, entity_id
        assert reg_entry.unique_id == unique_id
        assert hass.states.get(entity_id).attributes["friendly_name"] == name
    # No duplicate Side A / Side B entities were created next to them.
    assert hass.states.get("climate.somnus_side_a") is None
    assert hass.states.get("binary_sensor.somnus_side_a_water_low") is None
