"""Icon tests: icons.json is valid and matches the translation keys in strings.json."""

from __future__ import annotations

import json
from pathlib import Path
import re

COMPONENT = Path(__file__).parent.parent / "custom_components" / "somnus"
ICON_RE = re.compile(r"^mdi:[a-z0-9-]+$")
# Platforms whose every strings.json entity key needs an icon. Climate is left
# out: in One Bed mode it has no translation key, so an icon would only reach
# Dual Sides.
ICON_PLATFORMS = ("binary_sensor", "sensor")


def _load(name: str) -> dict:
    return json.loads((COMPONENT / name).read_text(encoding="utf-8"))


def _icons(entry: dict) -> list[str]:
    """Every icon of one icons.json entity entry: default and state icons."""
    return [entry["default"], *entry.get("state", {}).values()]


async def test_icons_json_valid() -> None:
    """icons.json parses and every icon is an mdi: name."""
    icons = _load("icons.json")
    entries = [entry for keys in icons["entity"].values() for entry in keys.values()]
    assert entries
    for entry in entries:
        for icon in _icons(entry):
            assert ICON_RE.match(icon), icon


async def test_icon_keys_exist_in_strings() -> None:
    """Every platform/key in icons.json is an entity key in strings.json."""
    icons = _load("icons.json")["entity"]
    strings = _load("strings.json")["entity"]
    for platform, keys in icons.items():
        assert platform in strings, platform
        for key in keys:
            assert key in strings[platform], f"{platform}.{key}"


async def test_every_sensor_key_has_icon() -> None:
    """Every binary_sensor and sensor key in strings.json has an icon (climate exempt)."""
    icons = _load("icons.json")["entity"]
    strings = _load("strings.json")["entity"]
    for platform in ICON_PLATFORMS:
        for key in strings[platform]:
            assert key in icons.get(platform, {}), f"{platform}.{key}"


async def test_state_icons_differ_from_default() -> None:
    """A state icon that equals the default would change nothing."""
    icons = _load("icons.json")["entity"]
    for platform, keys in icons.items():
        for key, entry in keys.items():
            for state, icon in entry.get("state", {}).items():
                assert icon != entry["default"], f"{platform}.{key} state {state}"
