"""Config flow for the Somnus integration (UI only)."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import SomnusClient, SomnusConnectionError, SomnusInvalidResponse
from .const import (
    BED_MODE_DUAL,
    BED_MODE_SINGLE,
    CONF_BED_MODE,
    DEFAULT_BED_MODE,
    DEFAULT_PORT,
    DOMAIN,
)
from .coordinator import SomnusConfigEntry

_LOGGER = logging.getLogger(__name__)

BED_MODE_SELECTOR = SelectSelector(
    SelectSelectorConfig(
        options=[BED_MODE_SINGLE, BED_MODE_DUAL],
        mode=SelectSelectorMode.LIST,
        translation_key=CONF_BED_MODE,
    )
)


def _clean_host(host: str) -> str:
    """Accept '192.168.1.50', 'http://192.168.1.50/' or 'pad.local'."""
    host = host.strip()
    for prefix in ("http://", "https://"):
        if host.lower().startswith(prefix):
            host = host[len(prefix) :]
    return host.split("/", 1)[0].strip()


async def _validate(hass: HomeAssistant, host: str, port: int) -> str | None:
    """Try GET /api/state. Return an error key, or None on success."""
    client = SomnusClient(async_get_clientsession(hass), host, port)
    try:
        await client.async_get_state()
    except SomnusConnectionError:
        return "cannot_connect"
    except SomnusInvalidResponse:
        return "invalid_response"
    except Exception:
        _LOGGER.exception("Unexpected error talking to the pad")
        return "unknown"
    return None


def _address_schema(host: str = "", port: int = DEFAULT_PORT) -> dict[Any, Any]:
    return {
        vol.Required(CONF_HOST, default=host): str,
        vol.Required(CONF_PORT, default=port): cv.port,
    }


class SomnusConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a Somnus pad by address."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: SomnusConfigEntry) -> OptionsFlow:
        """Bed mode can be changed later."""
        return SomnusOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for host, port and bed mode."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = _clean_host(user_input[CONF_HOST])
            port = user_input[CONF_PORT]
            # The API exposes no serial/MAC/id, so host:port is the identity.
            await self.async_set_unique_id(f"{host}:{port}")
            self._abort_if_unique_id_configured()
            if (error := await _validate(self.hass, host, port)) is None:
                return self.async_create_entry(
                    title=f"Somnus ({host})",
                    data={CONF_HOST: host, CONF_PORT: port},
                    options={CONF_BED_MODE: user_input[CONF_BED_MODE]},
                )
            errors["base"] = error

        defaults = user_input or {}
        schema = vol.Schema(
            {
                **_address_schema(defaults.get(CONF_HOST, ""), defaults.get(CONF_PORT, DEFAULT_PORT)),
                vol.Required(
                    CONF_BED_MODE, default=defaults.get(CONF_BED_MODE, DEFAULT_BED_MODE)
                ): BED_MODE_SELECTOR,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the pad's address."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = _clean_host(user_input[CONF_HOST])
            port = user_input[CONF_PORT]
            new_id = f"{host}:{port}"
            if new_id != entry.unique_id:
                await self.async_set_unique_id(new_id)
                self._abort_if_unique_id_configured()
            if (error := await _validate(self.hass, host, port)) is None:
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=new_id,
                    title=f"Somnus ({host})",
                    data_updates={CONF_HOST: host, CONF_PORT: port},
                )
            errors["base"] = error

        host = user_input[CONF_HOST] if user_input else entry.data[CONF_HOST]
        port = user_input[CONF_PORT] if user_input else entry.data[CONF_PORT]
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(_address_schema(host, port)),
            errors=errors,
        )


class SomnusOptionsFlow(OptionsFlow):
    """Change bed mode (One Bed / Dual Sides)."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the bed-mode choice."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_BED_MODE, DEFAULT_BED_MODE)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {vol.Required(CONF_BED_MODE, default=current): BED_MODE_SELECTOR}
            ),
        )
