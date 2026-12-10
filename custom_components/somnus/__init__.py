"""The Somnus integration: local control of a Somnus sleep pad."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SomnusClient
from .coordinator import (
    ISSUES_TAKE_CONFIG_ENTRY_ID,
    SomnusConfigEntry,
    SomnusCoordinator,
    async_clear_unreachable,
)

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.CLIMATE, Platform.SENSOR]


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
    # The outage clock and any Repairs issue are kept: a reload does not make
    # an unreachable pad reachable. Only a good poll clears them.
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: SomnusConfigEntry) -> None:
    """Forget a deleted pad's outage.

    Where Home Assistant ties issues to their config entry it removes the
    issue with the entry itself; older releases need it removed here.
    """
    async_clear_unreachable(hass, entry, delete_issue=not ISSUES_TAKE_CONFIG_ENTRY_ID)


async def _async_options_updated(hass: HomeAssistant, entry: SomnusConfigEntry) -> None:
    """Reload when the bed mode changes, so the right entities exist."""
    await hass.config_entries.async_reload(entry.entry_id)


def _remove_side1_entities(hass: HomeAssistant, entry: SomnusConfigEntry) -> None:
    """Drop side-1 entities left over from a switch from Dual Sides to One Bed.

    Every side-1 unique_id is <entry_id>_side1 or <entry_id>_side1_<key>.
    """
    registry = er.async_get(hass)
    side1 = f"{entry.entry_id}_side1"
    for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg_entry.unique_id == side1 or reg_entry.unique_id.startswith(f"{side1}_"):
            registry.async_remove(reg_entry.entity_id)
