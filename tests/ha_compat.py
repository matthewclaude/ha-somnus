"""The one place the tests import Home Assistant's test helpers from.

Home Assistant 2026.11 and later are tested with Home Assistant's own
pytest-homeassistant package (pytest_homeassistant); the community
pytest-homeassistant-custom-component stopped at Home Assistant 2026.10.4.
The Home Assistant 2025.1 minimum job still uses
pytest-homeassistant-custom-component, so pick whichever is installed.

find_spec is used instead of try/except ImportError so that a real import
error inside pytest_homeassistant is not hidden.
"""

from __future__ import annotations

from importlib.util import find_spec

if find_spec("pytest_homeassistant") is not None:
    from pytest_homeassistant.common import (
        MockConfigEntry,
        async_fire_time_changed,
    )
    from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
else:
    from pytest_homeassistant_custom_component.common import (
        MockConfigEntry,
        async_fire_time_changed,
    )
    from pytest_homeassistant_custom_component.test_util.aiohttp import (
        AiohttpClientMocker,
    )

__all__ = ["AiohttpClientMocker", "MockConfigEntry", "async_fire_time_changed"]
