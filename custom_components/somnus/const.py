"""Constants for the Somnus integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "somnus"

DEFAULT_PORT: Final = 8080
DEFAULT_SCAN_INTERVAL: Final = timedelta(seconds=30)
REQUEST_TIMEOUT: Final = 10  # seconds, per HTTP request

# Bed mode mirrors the Somnus app's "One Bed" / "Dual Sides" setting.
# The Local API has no field that reports it, so the user tells us.
CONF_BED_MODE: Final = "bed_mode"
BED_MODE_SINGLE: Final = "single"
BED_MODE_DUAL: Final = "dual"
DEFAULT_BED_MODE: Final = BED_MODE_SINGLE

# Sides as the Local API names them.
SIDE_0: Final = 0
SIDE_1: Final = 1

# Target temperature limits in Celsius. The pad accepts 12.0-42.3 and clamps
# itself; 42.3 is deliberately never offered (see README / report).
MIN_TEMP_C: Final = 12.0
MAX_TEMP_C: Final = 42.0
TEMP_STEP_C: Final = 1.0
# With Home Assistant in Fahrenheit, the Somnus app's range: 54-108 F,
# i.e. 12.2-42.2 C, still inside what the pad accepts.
MIN_TEMP_F: Final = 54.0
MAX_TEMP_F: Final = 108.0

# Repairs: tell the user once the pad has been unreachable this long, so
# short outages (Wi-Fi blips, pad restarts) never raise an issue.
ISSUE_UNREACHABLE: Final = "pad_unreachable"
UNREACHABLE_ISSUE_AFTER: Final = timedelta(minutes=60)

MANUFACTURER: Final = "Somnus Lab"
MODEL: Final = "Sleep Pad"
