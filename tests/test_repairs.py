"""Repairs tests: an issue only after the pad has been unreachable for over an hour."""

from __future__ import annotations

from datetime import timedelta
import inspect
import json
from pathlib import Path

import aiohttp
import pytest
from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from custom_components.somnus import coordinator as somnus_coordinator
from custom_components.somnus.const import DEFAULT_SCAN_INTERVAL, DOMAIN

from .conftest import HOST, PORT, STATE_URL, load_fixture, mock_pad, setup_entry

COMPONENT = Path(__file__).parent.parent / "custom_components" / DOMAIN


def _issue(issue_registry: ir.IssueRegistry, entry) -> ir.IssueEntry | None:
    return issue_registry.async_get_issue(DOMAIN, f"pad_unreachable_{entry.entry_id}")


def _pad_down(aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(STATE_URL, exc=aiohttp.ClientConnectionError())


async def _advance(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta) -> None:
    """Move the clock and let the next scheduled poll (or setup retry) run."""
    freezer.tick(delta)
    async_fire_time_changed(hass)
    # Setup retries run as background tasks.
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_no_issue_after_short_outages(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    """Short outages raise nothing, and they don't add up across a good poll."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)

    _pad_down(aioclient_mock)
    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)  # first failure
    assert hass.states.get("climate.somnus").state == STATE_UNAVAILABLE
    await _advance(hass, freezer, timedelta(minutes=30))
    assert _issue(issue_registry, single_entry) is None

    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)  # back: outage clock resets
    assert hass.states.get("climate.somnus").state == "off"

    _pad_down(aioclient_mock)
    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)
    await _advance(hass, freezer, timedelta(minutes=59))
    # 90+ minutes of failures in total, but never 60 in a row.
    assert _issue(issue_registry, single_entry) is None
    assert not [i for i in issue_registry.issues.values() if i.domain == DOMAIN]


async def test_issue_after_an_hour_then_cleared(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    """Over 60 minutes of failures raise the issue; the next good poll removes it."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)

    _pad_down(aioclient_mock)
    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)  # first failure at T
    await _advance(hass, freezer, timedelta(minutes=30))
    await _advance(hass, freezer, timedelta(minutes=30))  # T + 60 min exactly
    assert _issue(issue_registry, single_entry) is None

    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)  # T + 60.5 min
    issue = _issue(issue_registry, single_entry)
    assert issue is not None
    assert issue.severity is ir.IssueSeverity.WARNING
    assert issue.is_fixable is False
    assert issue.translation_key == "pad_unreachable"
    assert issue.translation_placeholders == {"host": HOST, "port": str(PORT)}

    # Still down: still exactly one issue for this pad.
    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)
    assert len([i for i in issue_registry.issues.values() if i.domain == DOMAIN]) == 1

    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)
    assert hass.states.get("climate.somnus").state == "off"
    assert _issue(issue_registry, single_entry) is None


async def test_issue_when_unreachable_since_startup(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    """Unreachable from startup (setup retries): timed from the first attempt."""
    _pad_down(aioclient_mock)
    single_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(single_entry.entry_id)
    await hass.async_block_till_done()
    assert single_entry.state is ConfigEntryState.SETUP_RETRY

    await _advance(hass, freezer, timedelta(minutes=30))  # a retry, still failing
    assert single_entry.state is ConfigEntryState.SETUP_RETRY
    assert _issue(issue_registry, single_entry) is None

    await _advance(hass, freezer, timedelta(minutes=31))
    assert single_entry.state is ConfigEntryState.SETUP_RETRY
    assert _issue(issue_registry, single_entry) is not None

    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await _advance(hass, freezer, timedelta(minutes=2))  # past the longest retry wait
    assert single_entry.state is ConfigEntryState.LOADED
    assert _issue(issue_registry, single_entry) is None


async def test_issue_removed_with_entry(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    """Deleting the pad's config entry also deletes its issue."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    _pad_down(aioclient_mock)
    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)
    await _advance(hass, freezer, timedelta(minutes=61))
    assert _issue(issue_registry, single_entry) is not None

    assert await hass.config_entries.async_remove(single_entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(issue_registry, single_entry) is None


def test_issue_text() -> None:
    """strings.json and translations/en.json carry the same issue text and placeholders."""
    strings = json.loads((COMPONENT / "strings.json").read_text())
    english = json.loads((COMPONENT / "translations" / "en.json").read_text())
    assert strings == english
    issue = strings["issues"]["pad_unreachable"]
    assert set(issue) == {"title", "description"}  # not fixable: no fix_flow
    for phrase in ("Advanced", "Local API", "Enable Local API", "Device Local IP Address", "{host}"):
        assert phrase in issue["description"]


async def test_reload_keeps_issue(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    """A reload while the pad is still down neither removes the issue nor restarts the clock."""
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    _pad_down(aioclient_mock)
    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)
    await _advance(hass, freezer, timedelta(minutes=61))
    assert _issue(issue_registry, single_entry) is not None

    await hass.config_entries.async_reload(single_entry.entry_id)
    await hass.async_block_till_done()
    assert single_entry.state is ConfigEntryState.SETUP_RETRY
    assert _issue(issue_registry, single_entry) is not None


async def test_issue_tied_to_entry_where_supported(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    single_entry,
    freezer: FrozenDateTimeFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """On HA releases whose async_create_issue takes config_entry_id, it is passed."""
    calls: list[dict] = []
    real = ir.async_create_issue

    def fake_create_issue(*args, config_entry_id=None, **kwargs):
        calls.append({"config_entry_id": config_entry_id, **kwargs})
        real(*args, **kwargs)

    monkeypatch.setattr(somnus_coordinator, "ISSUES_TAKE_CONFIG_ENTRY_ID", True)
    monkeypatch.setattr(somnus_coordinator.ir, "async_create_issue", fake_create_issue)
    mock_pad(aioclient_mock, load_fixture("state_real.json"))
    await setup_entry(hass, single_entry)
    _pad_down(aioclient_mock)
    await _advance(hass, freezer, DEFAULT_SCAN_INTERVAL)
    await _advance(hass, freezer, timedelta(minutes=61))
    assert calls
    assert calls[0]["config_entry_id"] == single_entry.entry_id


def test_config_entry_id_detection() -> None:
    """The flag matches what the installed Home Assistant's issue registry accepts."""
    params = inspect.signature(ir.async_create_issue).parameters
    assert somnus_coordinator.ISSUES_TAKE_CONFIG_ENTRY_ID is ("config_entry_id" in params)
