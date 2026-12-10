"""DataUpdateCoordinator for the Somnus integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SomnusClient, SomnusError, SomnusState
from .const import BED_MODE_DUAL, CONF_BED_MODE, DEFAULT_BED_MODE, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

type SomnusConfigEntry = ConfigEntry[SomnusCoordinator]


class SomnusCoordinator(DataUpdateCoordinator[SomnusState]):
    """Polls GET /api/state."""

    config_entry: SomnusConfigEntry

    def __init__(self, hass: HomeAssistant, entry: SomnusConfigEntry, client: SomnusClient) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.client = client

    @property
    def dual(self) -> bool:
        """True when the user set the pad to Dual Sides."""
        return self.config_entry.options.get(CONF_BED_MODE, DEFAULT_BED_MODE) == BED_MODE_DUAL

    async def _async_update_data(self) -> SomnusState:
        try:
            return await self.client.async_get_state()
        except SomnusError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
