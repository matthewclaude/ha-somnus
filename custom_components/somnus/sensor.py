"""Temperature sensors for the Somnus pad: water and target, per side in use.

The climate entity already shows both temperatures as attributes. These
sensors exist so they get proper history graphs and long-term statistics.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SomnusSide
from .const import SIDE_0, SIDE_1
from .coordinator import SomnusConfigEntry, SomnusCoordinator
from .entity import SomnusEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class SomnusSensorEntityDescription(SensorEntityDescription):
    """A per-side temperature sensor."""

    value_fn: Callable[[SomnusSide], float | None]


SENSORS: tuple[SomnusSensorEntityDescription, ...] = (
    SomnusSensorEntityDescription(
        key="water_temperature",
        translation_key="water_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        # None (state unknown) until the pad's first reading after power-up.
        value_fn=lambda side: side.current_t,
    ),
    SomnusSensorEntityDescription(
        key="target_temperature",
        translation_key="target_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda side: side.target_t,
    ),
)

# Translation-key prefix per side in Dual Sides mode; One Bed has none.
_DUAL_PREFIX = {SIDE_0: "side_a_", SIDE_1: "side_b_"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SomnusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up temperature sensors for each side in use."""
    coordinator = entry.runtime_data
    sides = (SIDE_0, SIDE_1) if coordinator.dual else (SIDE_0,)
    async_add_entities(
        SomnusTemperatureSensor(
            coordinator,
            side,
            description,
            _DUAL_PREFIX[side] if coordinator.dual else "",
        )
        for side in sides
        for description in SENSORS
    )


class SomnusTemperatureSensor(SomnusEntity, SensorEntity):
    """A temperature of one side of the pad, in Celsius."""

    entity_description: SomnusSensorEntityDescription

    def __init__(
        self,
        coordinator: SomnusCoordinator,
        side: int,
        description: SomnusSensorEntityDescription,
        translation_prefix: str,
    ) -> None:
        """Initialise; unique_id is <entry_id>_side<N>_<key>."""
        super().__init__(coordinator, f"side{side}_{description.key}")
        self.entity_description = description
        self._attr_translation_key = f"{translation_prefix}{description.translation_key}"
        self._side = side

    @property
    def native_value(self) -> float | None:
        """Temperature in Celsius, or None (unknown) if the pad has none yet."""
        return self.entity_description.value_fn(self.coordinator.data.side(self._side))
