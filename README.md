# DeskHub: ESP32 monochrome PC dashboard

An initial, USB-connected dashboard for a Windows PC and an ESP32. It rotates between a clock/weather/PC temperature page, Spotify, the foreground application, the latest METAR, and the latest TAF. The PC collects the information; the ESP32 draws it in monochrome pixels. Reports are shown in successive blocks; long reports are limited to 700 characters.

This is display-only; no buttons or PC controls are wired in yet. An OLED is a self-lit display rather than an LCD.

## How it works

The two `.ino` sketches are **Arduino C++** and can be opened, compiled, and uploaded using the Arduino IDE. One sketch is for the LAFVIN starter-kit display and one is for a compatible larger display; upload only the one for the screen connected to your ESP32.

The Windows companion is a separate **Python** program. It reads the Windows Spotify media session and foreground process, obtains temperatures from LibreHardwareMonitor, downloads weather and aviation reports, and sends compact JSON over the USB serial connection once a second. The ESP32 does not connect to Wi-Fi and does not run the Python program. The companion must run while the display is in use.

| Display page | Information | Refresh |
| --- | --- | --- |
| DeskHub | PC date and time, current weather, CPU and GPU temperatures | Clock every second; weather every 10 minutes; temperatures every 3 seconds |
| Spotify | Song and artist exposed by the Spotify desktop media session | Every 3 seconds |
| Active app | Process associated with the foreground Windows window | Every second |
| METAR | Latest report available for the configured airport | Every 10 minutes |
| TAF | Latest forecast available for the configured airport | Every 30 minutes |

The weather defaults to Woodhaven, Queens, NY 11421, and the airport defaults to `KLGA` (LaGuardia). PC temperatures are in Celsius; weather defaults to Fahrenheit. Change these settings in your local configuration file.

## Choose a display sketch

| Display | Arduino sketch | Controller and interface |
| --- | --- | --- |
| Current LAFVIN kit, 0.96-inch | `firmware/DeskHub/DeskHub.ino` | 128 × 64 SSD1306, I2C |
| Future 2.42-inch option | `firmware/DeskHub_Large/DeskHub_Large.ino` | 128 × 64 SSD1309, I2C |

The [LAFVIN kit manual](https://manuals.plus/lafvin/esp32-basic-starter-kit-manual.pdf) identifies the included OLED as a 128 × 64 SSD1306. For the larger version, an example is a [2.42-inch 128 × 64 SSD1309 I2C module](https://innovicetech.com/product/2-42-inch-oled-display-ssd1309-i2c/). Check the controller, interface, voltage and pin labels on the actual module before buying or wiring it; some 2.42-inch screens use SPI by default or need hardware reconfiguration for I2C. My earlier suggestion called the larger screen SSD1306; SSD1309 is a common controller for this size, so the second sketch targets SSD1309 instead.

Both example displays have the same 128 × 64 resolution: the larger one makes pixels and text physically bigger, but does not show more content at once. Both sketches use the same PC companion and configuration. If you later choose a screen with a different resolution or controller, its firmware and layout will need adaptation.

## Parts and wiring

- A Windows 10 (1809 or later) or Windows 11 PC, USB data cable, and a conventional ESP32 DevKit board.
- The kit's SSD1306 I2C OLED, or the compatible SSD1309 I2C example above, that accepts 3.3 V logic. Confirm the pin labels and voltage of your specific module before wiring it.
- On a common ESP32 DevKit: OLED **GND → GND**, **VCC → 3V3**, **SDA → GPIO 21**, **SCL → GPIO 22**. The sketch defaults to address `0x3C`; change `OLED_ADDRESS`, `SDA_PIN`, or `SCL_PIN` if your board differs. Pin numbers are not universal across ESP32 models. Avoid 5 V I2C pull-ups on the ESP32.

## 1. Flash the ESP32

1. Install [Arduino IDE](https://www.arduino.cc/en/software/) and the [ESP32 board support package](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html).
2. In Arduino Library Manager install **ArduinoJson 6.x**. For the current display also install **Adafruit SSD1306** and **Adafruit GFX Library**. For the future SSD1309 display install **U8g2** instead.
3. Open the sketch for your display from the table above, select the correct ESP32 board and COM port, and upload. Close Arduino Serial Monitor afterward so the PC companion can use the port. The larger-screen sketch assumes an I2C module with its own reset circuit; use the actual module's wiring and setup instructions if it has additional pins.

## 2. Configure the PC companion

Install [Python 3.11 or later](https://www.python.org/downloads/) for Windows, then in PowerShell from this project folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item config.example.json config.json
notepad config.json
```

The example config is set to Woodhaven, Queens, ZIP 11421 (approximate coordinates 40.69134, -73.85851), and airport `KLGA`. Set `serial_port` to the COM port shown in Arduino IDE or Device Manager; `COM3` is only an example. `temperature_unit` is `fahrenheit` or `celsius` for local weather; PC sensor temperatures are always Celsius. The local `config.json` is ignored by Git so it can contain your own settings.

For CPU/GPU temperatures, install and run [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor), then enable **Options → Remote Web Server → Run**. Its default address is `http://127.0.0.1:8085/data.json`; update the config if yours differs. Some sensors require running LibreHardwareMonitor as administrator. Actual sensors vary by hardware; unavailable temperatures show `--`. Keep the monitor's server local or otherwise restricted to trusted clients.

Start the companion:

```powershell
.\.venv\Scripts\python pc\deskhub.py
```

It keeps running in that window. To inspect the data without a board attached, run `.\.venv\Scripts\python pc\deskhub.py --preview`. Press Ctrl+C to stop. Spotify desktop must expose its media session to Windows; this uses Windows media metadata and does not require Spotify API credentials. The app name represents the foreground window's process, which may be a launcher or browser rather than a specific game or website. No listening history is uploaded by this project.

## Data and troubleshooting

- Weather comes from [Open-Meteo's current weather API](https://open-meteo.com/en/docs), refreshed every 10 minutes. METAR and TAF come from the [Aviation Weather Center Data API](https://aviationweather.gov/data/api/), refreshed every 10 and 30 minutes respectively. These are the latest reports returned by the service, not necessarily reports issued today; some stations have no TAF. This dashboard is not a flight briefing source.
- Spotify, the app, and temperatures update every few seconds. If a data source cannot be reached, its page shows unavailable; check the console for details.
- If the display is blank, check power, I2C pins, address, controller and resolution. If it says `Waiting for PC...`, check the COM port, USB data cable, PC companion, and that no other program has the serial port open.
- The PC must stay on and the companion must be running. The ESP32 reconnects when data resumes; no Wi-Fi credentials are stored on it.

## Project files and community

- [`firmware/DeskHub/`](firmware/DeskHub/) and [`firmware/DeskHub_Large/`](firmware/DeskHub_Large/): Arduino C++ sketches.
- [`pc/deskhub.py`](pc/deskhub.py): Windows companion; [`config.example.json`](config.example.json): example settings.
- [Changelog](CHANGELOG.md), [contributing guide](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md), and [security policy](SECURITY.md).
- Licensed under the [MIT License](LICENSE). Third-party libraries and services have their own licenses and terms.

This is an early prototype: the sketches have not yet been compiled or verified on the actual displays, and live data connections have not yet been tested in the development environment.
