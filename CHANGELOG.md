# Changelog

Notable changes to this project will be documented here.

## Unreleased

### Added

- Double-click Windows launchers to configure and start the companion without PowerShell.
- Optional temperature monitoring, disabled by default so LibreHardwareMonitor is not required.
- Detailed Arduino board-package and library installation instructions for both display sketches.
- Optional debounced D13 (GPIO 13) pushbutton support, with automatic 20-second rotation after 20 seconds of inactivity even without a button.
- Arduino C++ firmware for the LAFVIN kit's 0.96-inch SSD1306 OLED and a future 2.42-inch SSD1309 I2C OLED.
- Windows companion for Spotify, foreground application, CPU/GPU temperatures, weather, date and time, METAR, and TAF.
- Example settings for Woodhaven, NY 11421 and LaGuardia Airport (KLGA).
- Installation, wiring, troubleshooting, license, contribution and security documentation.

### Changed

- Show Spotify artist, album, playback status, elapsed/total time, and a progress bar when the media session supplies them.
- Scroll long text vertically over a ten-second pass and show each carousel page for 20 seconds.
- Recognize Spotify desktop media sessions that Windows identifies as Chromium when the track matches a Spotify window title.

### Known limitations

- The future larger display and all integrations have not yet been fully verified on hardware.
- The button changes display pages only; PC data requires the Windows companion to be running.
