"""Base entity for the Somnus integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import SomnusCoordinator


class SomnusEntity(CoordinatorEntity[SomnusCoordinator]):
    """Common device info; one device per config entry (one pad)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SomnusCoordinator, key: str) -> None:
        """Initialise; key makes the unique_id unique within the entry."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        # entry_id, not host:port: the address can change via reconfigure,
        # and entity ids/history must survive that.
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Somnus",
            manufacturer=MANUFACTURER,
            model=MODEL,
        )
