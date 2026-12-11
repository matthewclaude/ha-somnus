# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [0.1.3] - 2026-12-11

### Added

- Entity icons: a water drop for Water low (an alert drop when the water is
  low), a check or alert octagon for Pad error, a water thermometer for Water
  temperature and a thermostat for Target temperature. Climate entities keep
  Home Assistant's thermostat icon.
- README sections for new users: automation examples, known limits, and how
  to remove the integration.

### Changed

- Device page shows the manufacturer as Somnus Lab and the model as Sleep Pad.
  Entity IDs are unchanged.
- HACS validation now runs every check, including brands (the icon in the
  integration's brand folder).
- README: install and removal steps now cover the Marketplace (Home Assistant
  2026.11 and later) as well as HACS.

## [0.1.2] - 2026-12-10

### Added

- Temperature sensors per side in use: **Water temperature** (from the pad's
  `current_t`) and **Target temperature** (from `target_t`), in °C with device
  class temperature and state class measurement, so Home Assistant keeps
  history graphs and long-term statistics for them. Water temperature is
  *unknown* until the pad's first reading after power-up. One Bed gets two
  sensors, Dual Sides four.
- Repairs notice "Can't reach the Somnus pad" (warning) when the pad has been
  unreachable for more than 60 minutes in a row, including from Home Assistant
  startup. It points to **Enable Local API** and the **Device Local IP
  Address** on the Somnus app's Local API screen and is removed automatically
  on the first successful poll. Shorter outages never raise it.
- Integration icon (shown on Home Assistant 2026.3 and later).

### Changed

- Dual Sides: the sides are now named **Side A** and **Side B**, as in the
  Somnus app, instead of Side 1 and Side 2. Only display names change: unique
  IDs are unchanged, so existing installs keep their entity IDs (such as
  `climate.somnus_side_1`) and history. New installs get `..._side_a` /
  `..._side_b` entity IDs. Side A is assumed to be the API's `side0`; this is
  not yet confirmed by a dual-zone owner.

## [0.1.1] - not released separately (shipped in 0.1.2)

### Changed

- Setup instructions now point to the Local API screen in the Somnus app,
  which shows the pad's **Device Local IP Address** and **Port**: the README
  and the setup and reconfigure dialogs say to copy both from there, instead
  of looking up the address in the router. The "Can't connect" and "not a
  Somnus pad's Local API" errors now say to check **Enable Local API** and the
  **Device Local IP Address** on that screen. The README notes that a Port
  changed in the app must also be entered in Home Assistant (with
  **Reconfigure** after setup). Text only; no code changes.

### Fixed

- Home Assistant 2026.11 no longer logs "SomnusClimate provides the deprecated
  _attr_temperature_unit". The climate entity now uses the native temperature
  API (`native_temperature_unit`, `native_current_temperature`,
  `native_target_temperature`). Home Assistant releases before 2026.11, which
  only know the old names, still work through a small bridge that is left
  out on 2026.11 and later. Nothing changes in Celsius.
- With Home Assistant set to Fahrenheit, the target range is now the Somnus
  app's 54 to 108 °F instead of 53.6 to 107.6 °F. Celsius stays 12 to 42 °C.
  54 °F reaches the pad as 12.2 °C and 108 °F as 42.2 °C, inside the pad's
  12.0 to 42.3 °C.

## [0.1.0] - not released separately (shipped in 0.1.2)

### Added

- First release.
- UI setup: host, port (default 8080) and bed mode (One Bed / Dual Sides),
  checked against `GET /api/state` before saving.
- Reconfigure (change the pad's address) and options (change bed mode).
- Climate entity per side in use: target temperature 12-42 °C in 1 °C steps,
  current water temperature, on/off.
- Binary sensors: water low (per side) and pad error.
- Polls the pad every 30 seconds, and right after every command.
- Diagnostics download, with the pad's address redacted.
