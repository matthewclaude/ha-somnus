"""Config flow tests."""

from __future__ import annotations

import aiohttp
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

from custom_components.somnus.const import (
    BED_MODE_DUAL,
    BED_MODE_SINGLE,
    CONF_BED_MODE,
    DOMAIN,
)

from .conftest import HOST, PORT, STATE_URL, load_fixture, mock_pad, setup_entry

USER_INPUT = {CONF_HOST: HOST, CONF_PORT: PORT, CONF_BED_MODE: BED_MODE_SINGLE}


async def _start(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return result


async def test_user_success(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """A reachable pad creates an entry keyed on host:port."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER_INPUT, CONF_HOST: f"http://{HOST}/"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"Somnus ({HOST})"
    assert result["data"] == {CONF_HOST: HOST, CONF_PORT: PORT}
    assert result["options"] == {CONF_BED_MODE: BED_MODE_SINGLE}
    assert result["result"].unique_id == f"{HOST}:{PORT}"
    # The flow never POSTs.
    assert all(m.upper() == "GET" for m, *_ in aioclient_mock.mock_calls)


async def test_user_cannot_connect(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Network failure shows cannot_connect, and the user can retry."""
    aioclient_mock.get(STATE_URL, exc=aiohttp.ClientConnectionError())
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_timeout(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """A timeout counts as cannot_connect."""
    aioclient_mock.get(STATE_URL, exc=TimeoutError())
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_not_json(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """A web page instead of the API shows invalid_response."""
    aioclient_mock.get(STATE_URL, text="<html>router login</html>")
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["errors"] == {"base": "invalid_response"}


async def test_user_wrong_json(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """JSON that isn't a Somnus state shows invalid_response."""
    aioclient_mock.get(STATE_URL, json={"status": "ok"})
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["errors"] == {"base": "invalid_response"}


async def test_user_http_404(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """Something else on the port (404) shows invalid_response."""
    aioclient_mock.get(STATE_URL, status=404, text="Not Found")
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["errors"] == {"base": "invalid_response"}


async def test_user_already_configured(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """The same host:port can't be added twice."""
    single_entry.add_to_hass(hass)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """Reconfigure moves the entry to a new address and keeps entity ids."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    registry = er.async_get(hass)
    before = {e.entity_id for e in er.async_entries_for_config_entry(registry, single_entry.entry_id)}

    new_host = "192.0.2.20"
    aioclient_mock.get(f"http://{new_host}:8081/api/state", json=load_fixture("state_real.json"))
    result = await single_entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"

    # Bad address first: error, form stays.
    aioclient_mock.get("http://192.0.2.99:8080/api/state", exc=aiohttp.ClientConnectionError())
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.0.2.99", CONF_PORT: 8080}
    )
    assert result["errors"] == {"base": "cannot_connect"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: new_host, CONF_PORT: 8081}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert single_entry.data == {CONF_HOST: new_host, CONF_PORT: 8081}
    assert single_entry.unique_id == f"{new_host}:8081"
    after = {e.entity_id for e in er.async_entries_for_config_entry(registry, single_entry.entry_id)}
    assert before == after


async def test_options_switch_to_dual(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, single_entry
) -> None:
    """Switching to Dual Sides adds a second climate entity; back removes it."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    assert len(hass.states.async_entity_ids("climate")) == 1

    result = await hass.config_entries.options.async_init(single_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_BED_MODE: BED_MODE_DUAL}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    # side0 keeps its unique_id (and so its entity_id and history); side1 is new.
    assert sorted(hass.states.async_entity_ids("climate")) == [
        "climate.somnus",
        "climate.somnus_side_b",
    ]

    result = await hass.config_entries.options.async_init(single_entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_BED_MODE: BED_MODE_SINGLE}
    )
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    uids = {e.unique_id for e in er.async_entries_for_config_entry(registry, single_entry.entry_id)}
    assert not any("side1" in uid for uid in uids)
