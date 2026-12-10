# Changelog

All notable changes to this project are documented in this file. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-12-10

### Added

- ZP3 preamplifier: power, mute, volume and next input, learned from its remote
  (extended NEC, address `0x44FA`).
- ZD3: "Next input" button, which steps through the inputs like the mode button of
  the remote that comes with the ZP3.

## [0.1.0] - 2026-11-28

### Added

- ZD3 DAC: buttons for every remote code, a media player for volume and input, and
  with an infrared receiver the "Received command" and "Received IR code" events.

[0.2.0]: https://github.com/cwildfoerster/ha-fosi-infrared/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/cwildfoerster/ha-fosi-infrared/releases/tag/v0.1.0
