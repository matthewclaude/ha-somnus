"""Shared fixtures for Somnus tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant

from custom_components.somnus.const import (
    BED_MODE_DUAL,
    BED_MODE_SINGLE,
    CONF_BED_MODE,
    DOMAIN,
)

HOST = "192.0.2.10"  # TEST-NET-1, never a real pad
PORT = 8080
BASE = f"http://{HOST}:{PORT}"
STATE_URL = f"{BASE}/api/state"
POWER_URL = f"{BASE}/api/power"
TARGET_URL = f"{BASE}/api/target_t"

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict[str, Any]:
    """Load a JSON fixture."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let HA load custom_components/somnus."""


def make_entry(bed_mode: str) -> MockConfigEntry:
    """A config entry as the config flow would create it."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"Somnus ({HOST})",
        unique_id=f"{HOST}:{PORT}",
        data={CONF_HOST: HOST, CONF_PORT: PORT},
        options={CONF_BED_MODE: bed_mode},
    )


@pytest.fixture
def single_entry() -> MockConfigEntry:
    """Single-zone (One Bed) entry."""
    return make_entry(BED_MODE_SINGLE)


@pytest.fixture
def dual_entry() -> MockConfigEntry:
    """Dual-zone (Dual Sides) entry."""
    return make_entry(BED_MODE_DUAL)


def mock_pad(aioclient_mock: AiohttpClientMocker, state: dict[str, Any]) -> None:
    """Register GET /api/state and both POST endpoints."""
    aioclient_mock.clear_requests()
    aioclient_mock.get(STATE_URL, json=state)
    aioclient_mock.post(POWER_URL, json=state)
    aioclient_mock.post(TARGET_URL, json=state)


async def setup_entry(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Add and set up an entry."""
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def posts(aioclient_mock: AiohttpClientMocker) -> list[tuple[str, Any]]:
    """(path, body) for every POST the integration made."""
    return [
        (url.path, data)
        for method, url, data, _ in aioclient_mock.mock_calls
        if method.upper() == "POST"
    ]


def gets(aioclient_mock: AiohttpClientMocker) -> int:
    """Number of GET /api/state calls."""
    return sum(1 for method, _, _, _ in aioclient_mock.mock_calls if method.upper() == "GET")
