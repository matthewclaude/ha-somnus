"""The Somnus integration: local control of a Somnus sleep pad."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SomnusClient
from .coordinator import SomnusConfigEntry, SomnusCoordinator

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.CLIMATE]


async def async_setup_entry(hass: HomeAssistant, entry: SomnusConfigEntry) -> bool:
    """Set up a Somnus pad from a config entry."""
    client = SomnusClient(
        async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PORT]
    )
    coordinator = SomnusCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    if not coordinator.dual:
        _remove_side1_entities(hass, entry)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SomnusConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_options_updated(hass: HomeAssistant, entry: SomnusConfigEntry) -> None:
    """Reload when the bed mode changes, so the right entities exist."""
    await hass.config_entries.async_reload(entry.entry_id)


def _remove_side1_entities(hass: HomeAssistant, entry: SomnusConfigEntry) -> None:
    """Drop side-1 entities left over from a switch from Dual Sides to One Bed."""
    registry = er.async_get(hass)
    for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg_entry.unique_id.endswith("_side1") or reg_entry.unique_id.endswith(
            "_side1_water_low"
        ):
            registry.async_remove(reg_entry.entity_id)
