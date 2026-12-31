# Changelog

Notable changes to this project will be documented here.

## Unreleased

## [v0.1.0](https://github.com/william-thompsonthe1st/DeskHub/releases/tag/v0.1.0) (2026-12-31)

The first source release covers the ESP32 dashboard, Windows companion and enclosure CAD.

### Added

- Modular two-link display arm with STEP parts, an adjustable FreeCAD preview, and a dimensioned assembly DWG.
- Repository topics and [third-party acknowledgments](NOTICE.md) for weather data, aviation reports and media.

- A settings window for choosing a location, its time zone, an airport ICAO code, weather units, and the serial port; changes apply while the companion runs.
- Show Windows process runtimes for recent apps when available.
- Add the supplied DeskHub case CAD parts and case hardware list.
- Show the current app and up to two recently used apps with icons on the Active Apps page.
- Add the DeskHub logo to the project README.
- Show Spotify album artwork as a 16 × 16 monochrome bitmap when Windows provides it.
- Background Windows start/stop launchers that do not need an open command window.
- Configurable carousel idle time, page duration and report scrolling speed.
- Monochrome active-application icons when the Windows Shell can provide them.
- Double-click Windows launchers to configure and start the companion without PowerShell.
- Optional temperature monitoring, disabled by default so LibreHardwareMonitor is not required.
- Detailed Arduino board-package and library installation instructions for both display sketches.
- Optional debounced D13 (GPIO 13) pushbutton support, with automatic 15-second rotation after 20 seconds of inactivity even without a button.
- Arduino C++ firmware for the LAFVIN kit's 0.96-inch SSD1306 OLED and a future 2.42-inch SSD1309 I2C OLED.
- Windows companion for Spotify, foreground application, CPU/GPU temperatures, weather, date and time, METAR, and TAF.
- Installation, wiring, troubleshooting, license, contribution and security documentation.

### Changed

- Use the maintainer's GitHub username in the MIT copyright notice.

- Leave date, time, weather, METAR, and TAF blank until the corresponding location or airport has been confirmed.
- Show Spotify artist, album, playback status, elapsed/total time, and a progress bar when the media session supplies them.
- Show each carousel page for 15 seconds and scroll long reports at a fixed, slower rate, resuming across visits.
- Checksum serial frames, buffer incoming data and retain the last complete packet to reduce flickering or mixed content; update firmware and PC companion together.
- Recognize Spotify desktop media sessions that Windows identifies as Chromium when the track matches a Spotify window title.

### Known limitations

- The future larger display and all integrations have not yet been fully verified on hardware.
- The button changes display pages only; PC data requires the Windows companion to be running.
