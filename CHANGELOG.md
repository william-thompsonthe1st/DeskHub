# Changelog

Notable changes to this project will be documented here.

## Unreleased

### Added

- Double-click Windows launchers to configure and start the companion without PowerShell.
- Optional temperature monitoring, disabled by default so LibreHardwareMonitor is not required.
- Detailed Arduino board-package and library installation instructions for both display sketches.
- A debounced D13 (GPIO 13) pushbutton to cycle display pages, with automatic 10-second rotation after three minutes of inactivity.
- Arduino C++ firmware for the LAFVIN kit's 0.96-inch SSD1306 OLED and a future 2.42-inch SSD1309 I2C OLED.
- Windows companion for Spotify, foreground application, CPU/GPU temperatures, weather, date and time, METAR, and TAF.
- Example settings for Woodhaven, NY 11421 and LaGuardia Airport (KLGA).
- Installation, wiring, troubleshooting, license, contribution and security documentation.

### Known limitations

- Firmware and integrations have not yet been verified on the physical hardware or with live services in the development environment.
- The button changes display pages only; PC data requires the Windows companion to be running.
