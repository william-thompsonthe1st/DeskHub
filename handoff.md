# DeskHub handoff

## Release and setup

`main` contains the Windows Python companion, the two Arduino sketches and the enclosure CAD. The published [v0.1.0](https://github.com/william-thompsonthe1st/DeskHub/releases/tag/v0.1.0) release is the first tagged source snapshot. GitHub provides ZIP and tar.gz archives. See [the changelog](CHANGELOG.md) for scope.

Use the Windows companion and firmware from the same revision. Start with the [README](README.md) for wiring and setup. Choose the SSD1306 or SSD1309 sketch in [firmware](firmware/) for the display in use. Use [Configure DeskHub.cmd](Configure%20DeskHub.cmd) to select the serial port, weather location and airport. Leave temperature monitoring disabled unless you intend to use LibreHardwareMonitor.

## Checks for the next build

- Run `python -m unittest discover -s tests -v` for the location and settings checks.
- Compile both display sketches with the documented libraries. On hardware, check reconnect behavior, automatic page rotation, and the optional button. Verify Spotify and METAR/TAF pages separately because they depend on Windows or service data.
- Use the [modular CAD folder](cad/Modular/) for the two-link arm. Check hardware fit and joint friction before fabrication.
- Refer to the [security policy](SECURITY.md) for private reporting and [the notice](NOTICE.md) for third-party credits.
