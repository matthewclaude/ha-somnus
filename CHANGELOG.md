# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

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
