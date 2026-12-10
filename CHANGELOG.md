# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [0.1.1] - unreleased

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

## [0.1.0] - unreleased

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
