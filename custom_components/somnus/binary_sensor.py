"""Binary sensors for the Somnus pad: water low (per side) and pad error."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import SIDE_0, SIDE_1
from .coordinator import SomnusConfigEntry, SomnusCoordinator
from .entity import SomnusEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SomnusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator = entry.runtime_data
    entities: list[BinarySensorEntity] = [SomnusErrorSensor(coordinator)]
    if coordinator.dual:
        entities += [
            SomnusWaterLowSensor(coordinator, SIDE_0, "side_a_water_low"),
            SomnusWaterLowSensor(coordinator, SIDE_1, "side_b_water_low"),
        ]
    else:
        entities.append(SomnusWaterLowSensor(coordinator, SIDE_0, "water_low"))
    async_add_entities(entities)


class SomnusWaterLowSensor(SomnusEntity, BinarySensorEntity):
    """On when the side's water level is low (API field is_wl_low)."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: SomnusCoordinator, side: int, translation_key: str) -> None:
        """Initialise for one side."""
        super().__init__(coordinator, f"side{side}_water_low")
        self._side = side
        self._attr_translation_key = translation_key

    @property
    def is_on(self) -> bool:
        """True when water is low."""
        return self.coordinator.data.side(self._side).water_low


class SomnusErrorSensor(SomnusEntity, BinarySensorEntity):
    """On when the pad reports a fatal error (API field error)."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_translation_key = "pad_error"

    def __init__(self, coordinator: SomnusCoordinator) -> None:
        """Initialise."""
        super().__init__(coordinator, "error")

    @property
    def is_on(self) -> bool:
        """True when the pad reports an error."""
        return self.coordinator.data.error
