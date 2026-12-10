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
from homeassistant.util.unit_conversion import TemperatureConverter

from .api import SomnusError, SomnusSide
from .const import (
    DOMAIN,
    MAX_TEMP_C,
    MAX_TEMP_F,
    MIN_TEMP_C,
    MIN_TEMP_F,
    SIDE_0,
    SIDE_1,
    TEMP_STEP_C,
)
from .coordinator import SomnusConfigEntry, SomnusCoordinator
from .entity import SomnusEntity

PARALLEL_UPDATES = 1

ATTR_HVAC_MODE = "hvac_mode"

# Home Assistant 2026.11 renamed the climate temperature API to native_*
# (the old names stop working in 2027.11). Older releases only read the old
# names, so there a bridge serves them from the native ones. On 2026.11+ the
# bridge is left out of the class entirely, so HA sees no deprecated member.
HAS_NATIVE_TEMPERATURE_API = hasattr(ClimateEntity, "native_temperature_unit")


class _PreNativeTemperatureBridge:
    """For Home Assistant before 2026.11 only: old names -> native ones."""

    _attr_native_temperature_unit: str
    native_current_temperature: float | None
    native_target_temperature: float | None

    @property
    def native_temperature_unit(self) -> str:
        """Unit the entity reports temperatures in."""
        return self._attr_native_temperature_unit

    @property
    def temperature_unit(self) -> str:
        """Pre-2026.11 name of native_temperature_unit."""
        return self.native_temperature_unit

    @property
    def current_temperature(self) -> float | None:
        """Pre-2026.11 name of native_current_temperature."""
        return self.native_current_temperature

    @property
    def target_temperature(self) -> float | None:
        """Pre-2026.11 name of native_target_temperature."""
        return self.native_target_temperature


_BRIDGE: tuple[type, ...] = () if HAS_NATIVE_TEMPERATURE_API else (_PreNativeTemperatureBridge,)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SomnusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up climate entities."""
    coordinator = entry.runtime_data
    if coordinator.dual:
        async_add_entities(
            # Side A / Side B, as the Somnus app labels them (side0 = A is assumed).
            [SomnusClimate(coordinator, SIDE_0, "side_a"), SomnusClimate(coordinator, SIDE_1, "side_b")]
        )
    else:
        # One Bed: a single entity driving side0 only; never write side1.
        async_add_entities([SomnusClimate(coordinator, SIDE_0, None)])


class SomnusClimate(SomnusEntity, *_BRIDGE, ClimateEntity):
    """One side of the pad (or the whole pad in One Bed mode)."""

    # The pad works in Celsius; HA converts for display and service calls.
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_precision = PRECISION_TENTHS
    _attr_target_temperature_step = TEMP_STEP_C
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
    def native_current_temperature(self) -> float | None:
        """Water temperature in Celsius; None until the pad has a first reading."""
        return self._state.current_t

    @property
    def native_target_temperature(self) -> float:
        """Target temperature in Celsius."""
        return self._state.target_t

    def _fahrenheit_ui(self) -> bool:
        return self.hass.config.units.temperature_unit == UnitOfTemperature.FAHRENHEIT

    # min_temp / max_temp are in the native unit (Celsius). In Celsius the
    # limits are 12-42 C. In Fahrenheit they are the Somnus app's 54-108 F,
    # stated here as their exact Celsius equivalents so HA shows 54 and 108
    # and accepts both ends; the pad gets 12.2 and 42.2 C, inside 12.0-42.3.
    @property
    def min_temp(self) -> float:
        """Lowest target, in Celsius."""
        if self._fahrenheit_ui():
            return TemperatureConverter.convert(
                MIN_TEMP_F, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.CELSIUS
            )
        return MIN_TEMP_C

    @property
    def max_temp(self) -> float:
        """Highest target, in Celsius."""
        if self._fahrenheit_ui():
            return TemperatureConverter.convert(
                MAX_TEMP_F, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.CELSIUS
            )
        return MAX_TEMP_C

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
