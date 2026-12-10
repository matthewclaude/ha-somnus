"""DataUpdateCoordinator for the Somnus integration."""

from __future__ import annotations

from datetime import datetime
import inspect
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .api import SomnusClient, SomnusError, SomnusState
from .const import (
    BED_MODE_DUAL,
    CONF_BED_MODE,
    DEFAULT_BED_MODE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ISSUE_UNREACHABLE,
    UNREACHABLE_ISSUE_AFTER,
)

_LOGGER = logging.getLogger(__name__)

type SomnusConfigEntry = ConfigEntry[SomnusCoordinator]

# entry_id -> when polling started failing without a success since. Kept in
# hass.data, not on the coordinator: while the pad is unreachable at startup
# Home Assistant makes a new coordinator on every setup retry, and the outage
# must still be timed from the first failure.
FAILING_SINCE: HassKey[dict[str, datetime]] = HassKey(DOMAIN)

# Newer Home Assistant releases tie an issue to its config entry (hidden while
# the entry is disabled, removed with it); 2025.1 has no such argument.
ISSUES_TAKE_CONFIG_ENTRY_ID = "config_entry_id" in inspect.signature(
    ir.async_create_issue
).parameters


def unreachable_issue_id(entry: ConfigEntry) -> str:
    """Repairs issue id for one pad (config entry)."""
    return f"{ISSUE_UNREACHABLE}_{entry.entry_id}"


@callback
def async_clear_unreachable(
    hass: HomeAssistant, entry: ConfigEntry, *, delete_issue: bool = True
) -> None:
    """Forget the outage and, by default, remove its Repairs issue, if any."""
    if hass.data.get(FAILING_SINCE, {}).pop(entry.entry_id, None) is not None and delete_issue:
        ir.async_delete_issue(hass, DOMAIN, unreachable_issue_id(entry))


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
            state = await self.client.async_get_state()
        except SomnusError as err:
            self._async_track_failure()
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        async_clear_unreachable(self.hass, self.config_entry)
        return state

    @callback
    def _async_track_failure(self) -> None:
        """Raise a Repairs issue once polling has failed for over an hour."""
        entry = self.config_entry
        now = dt_util.utcnow()
        since = self.hass.data.setdefault(FAILING_SINCE, {}).setdefault(entry.entry_id, now)
        if now - since <= UNREACHABLE_ISSUE_AFTER:
            return
        extra: dict[str, str] = (
            {"config_entry_id": entry.entry_id} if ISSUES_TAKE_CONFIG_ENTRY_ID else {}
        )
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            unreachable_issue_id(entry),
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_UNREACHABLE,
            translation_placeholders={
                "host": str(entry.data[CONF_HOST]),
                "port": str(entry.data[CONF_PORT]),
            },
            **extra,
        )
