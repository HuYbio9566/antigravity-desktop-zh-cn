# Changelog

All notable changes to this project are documented here.

## [0.1.1] - 2026-06-18

### Changed

- Hide the dynamic application page until its first Chinese translation pass completes, eliminating the English startup flash.
- Add a 3.5-second fail-safe that always reveals the page if translation initialization fails.
- Support safe in-place upgrades by restoring the official backup before rebuilding a newer patch.

## [0.1.0] - 2026-06-18

### Added

- Initial Simplified Chinese localization for standalone Antigravity Desktop.
- DOM-based translation layer for dynamic interface content.
- macOS native menu, loading screen, tray, and quit-dialog translations.
- Full application backup and one-click restoration.
- ASAR integrity updates and local ad-hoc code signing with preserved entitlements.
- Compatibility checks, privacy documentation, screenshots, and issue templates.
