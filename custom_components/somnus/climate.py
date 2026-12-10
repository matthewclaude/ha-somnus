"""Climate entities for the Somnus pad: one per side in use."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, PRECISION_TENTHS, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SomnusError, SomnusSide
from .const import DOMAIN, MAX_TEMP_C, MIN_TEMP_C, SIDE_0, SIDE_1, TEMP_STEP_C
from .coordinator import SomnusConfigEntry, SomnusCoordinator
from .entity import SomnusEntity

PARALLEL_UPDATES = 1

ATTR_HVAC_MODE = "hvac_mode"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SomnusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up climate entities."""
    coordinator = entry.runtime_data
    if coordinator.dual:
        async_add_entities(
            [SomnusClimate(coordinator, SIDE_0, "side_1"), SomnusClimate(coordinator, SIDE_1, "side_2")]
        )
    else:
        # One Bed: a single entity driving side0 only; never write side1.
        async_add_entities([SomnusClimate(coordinator, SIDE_0, None)])


class SomnusClimate(SomnusEntity, ClimateEntity):
    """One side of the pad (or the whole pad in One Bed mode)."""

    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_precision = PRECISION_TENTHS
    _attr_target_temperature_step = TEMP_STEP_C
    _attr_min_temp = MIN_TEMP_C
    _attr_max_temp = MAX_TEMP_C
    # The pad heats or cools water toward one set point, so HEAT_COOL + OFF.
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT_COOL]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    def __init__(
        self, coordinator: SomnusCoordinator, side: int, translation_key: str | None
    ) -> None:
        """Initialise for one side."""
        super().__init__(coordinator, f"side{side}")
        self._side = side
        if translation_key is None:
            self._attr_name = None  # the device's main feature: just "Somnus"
        else:
            self._attr_translation_key = translation_key

    @property
    def _state(self) -> SomnusSide:
        return self.coordinator.data.side(self._side)

    @property
    def hvac_mode(self) -> HVACMode:
        """On -> HEAT_COOL, off -> OFF."""
        return HVACMode.HEAT_COOL if self._state.is_on else HVACMode.OFF

    @property
    def current_temperature(self) -> float | None:
        """Water temperature; None until the pad has a first reading."""
        return self._state.current_t

    @property
    def target_temperature(self) -> float:
        """Target temperature in Celsius."""
        return self._state.target_t

    async def _run(self, coro: Any) -> None:
        try:
            await coro
        except SomnusError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        finally:
            await self.coordinator.async_request_refresh()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Turn the side on (HEAT_COOL) or off."""
        await self._run(
            self.coordinator.client.async_set_power(self._side, hvac_mode != HVACMode.OFF)
        )

    async def async_turn_on(self) -> None:
        """Turn the side on."""
        await self.async_set_hvac_mode(HVACMode.HEAT_COOL)

    async def async_turn_off(self) -> None:
        """Turn the side off."""
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set the target temperature (Celsius; HA converts from F)."""
        if (temp := kwargs.get(ATTR_TEMPERATURE)) is not None:
            await self._run(self.coordinator.client.async_set_target(self._side, temp))
        if (mode := kwargs.get(ATTR_HVAC_MODE)) is not None:
            await self.async_set_hvac_mode(mode)
