# DeskHub: ESP32 monochrome PC dashboard

<img src="docs/deskhub-logo.png" alt="DeskHub logo" width="720">

"Hop on the HUB"
An initial, USB-connected dashboard for a Windows PC and an ESP32. It rotates between a clock/weather/PC temperature page, Spotify, the foreground application, the latest METAR, and the latest TAF. The PC collects the information; the ESP32 draws it in monochrome pixels. Long reports are limited to 700 characters.

The pages rotate automatically; a pushbutton is optional and is not needed to use DeskHub. If connected, it changes display pages but does not control PC applications. An OLED is a self-lit display rather than an LCD.

## Prerequisites

Gather the parts and install the software below before starting. The [wiring instructions](#recommended-hardware-assembly-and-wiring), [Arduino setup](#1-flash-the-esp32), and [PC setup](#2-configure-the-pc-companion) follow later in this README.

### Materials

- Windows 10 version 1809 or later, or Windows 11 PC, with a USB port and internet access for weather and aviation data.
- A compatible ESP32 development board and a 128 × 64 SSD1306 I2C OLED, such as a common 0.96-inch module. LAFVIN hardware is one example; it is not required.
- Four suitable jumper wires for the OLED. A breadboard and a normally open momentary pushbutton are optional; the button requires two additional wires.
- A USB **data** cable compatible with the ESP32 board, for power, uploads, and PC communication.
- Optional case: the three [CAD parts](cad/) plus 4 M2 screws, 4 M2.5 screws, 4 M2 washers, 4 M2.5 washers, and 2 hinge pins of 0.4-inch diameter. Confirm screw and pin lengths against the parts before purchasing.
- Optional display alternative: a compatible 128 × 64 SSD1309 I2C OLED, such as a 2.42-inch module, with 3.3 V-compatible power and logic. Use its separate sketch and check its reset and interface requirements before wiring.

Parts do not need to come from a particular brand or kit. Choose a board supported by the Arduino ESP32 package with a USB serial connection, suitable 3.3 V power, and usable I2C pins. Other displays and parts can work if they meet the interface, voltage, and software requirements below; different controllers, resolutions, or pin assignments can require code or wiring changes. The case files are optional and may need adjustment to fit different components.

### Software to install

- [Arduino IDE](https://www.arduino.cc/en/software/) and the [ESP32 board package by Espressif Systems](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html), for compiling and uploading the firmware.
- [Python 3.11 or later for Windows](https://www.python.org/downloads/), for the PC companion. The double-click launcher installs the Python packages on first use.
- **Optional, disabled by default:** [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) provides CPU/GPU temperatures if you choose to enable them. DeskHub works without it.
- Spotify desktop, for Spotify song information. The app must expose its media session to Windows.

### Arduino libraries

Install these through Arduino IDE's **Library Manager**, as detailed in [Arduino setup](#arduino-board-package-and-libraries):

| Library | 128 × 64 SSD1306 screen | 128 × 64 SSD1309 screen |
| --- | --- | --- |
| ArduinoJson **6.21.6** | Required | Required |
| Adafruit SSD1306 | Required | — |
| Adafruit GFX Library | Required | — |
| Adafruit BusIO | Required dependency | — |
| U8g2 | — | Required |

The ESP32 board package provides `Wire.h`. Keep the included `PageController.h` and `SerialFrame.h` in the same folder as the sketch; they are part of DeskHub, not libraries to install. The PC companion uses the separate Python packages `pyserial`, `psutil`, `Pillow`, `tzdata`, and `winrt-Windows.Media.Control`, listed in [requirements.txt](requirements.txt).

## How it works

The two `.ino` sketches are **Arduino C++** and can be opened, compiled, and uploaded using the Arduino IDE. One sketch supports a 128 × 64 SSD1306 I2C display and the other supports a compatible 128 × 64 SSD1309 I2C display; upload only the one for the screen connected to your ESP32.

The Windows companion is a separate **Python** program. It reads the Windows Spotify media session and foreground process, optionally obtains temperatures from LibreHardwareMonitor, downloads weather and aviation reports, and sends compact checksummed JSON frames over USB once a second. The ESP32 rejects damaged frames and retains the last complete update. The ESP32 does not connect to Wi-Fi and does not run the Python program. The companion must run while the display is in use.

| Display page | Information | Refresh |
| --- | --- | --- |
| DeskHub | Selected location's date, time and weather; optional CPU and GPU temperatures | Clock every second; weather every 10 minutes; temperatures every 3 seconds when enabled |
| Spotify | Song, artist, album, monochrome cover, playback state and progress when exposed by the Spotify desktop media session | Metadata every 3 seconds; progress advances between updates while playing |
| Active apps | Current foreground app and up to two recently used apps, with icons and process runtimes when available | Every second |
| METAR | Latest report available for the configured airport | Every 10 minutes |
| TAF | Latest forecast available for the configured airport | Every 30 minutes |

Date, time, weather, METAR, and TAF stay blank until you choose a location and airport in the settings window. The two choices are independent. PC temperatures are in Celsius; weather defaults to Fahrenheit.

By default, after **20 seconds of inactivity**, the display begins advancing automatically, with each page shown for **15 seconds**. Both timings can be changed in `config.json`. No button or breadboard is required. If you choose to connect a button, each press advances one page and pauses automatic rotation until the configured inactivity period passes; holding it does not repeatedly advance.

Long date, weather, METAR, and TAF text scrolls vertically when needed, advancing one line every **two seconds by default** with a pause at each end. METAR and TAF scrolling resumes where it left off when the carousel returns to that report, so a long TAF can take multiple visits to finish before it returns to the top. Reports are limited to 700 characters. Long app names and Spotify titles, artists and albums scroll horizontally.

The Active Apps page marks the current foreground app with `>` and shows up to two previously active apps underneath. Each runtime is the elapsed time since that app's associated Windows process started, not the time spent using it; `closed` means that process has exited and `--` means its runtime is unavailable. Some apps use multiple processes, so the displayed time can differ from when you opened the app. The companion samples the foreground window once a second, so brief switches can be missed. The list builds while the companion is running, combines windows from the same process name, and resets when the companion restarts; it does not list every running application.

The Spotify page shows a 16 × 16 black-and-white album cover when Windows exposes artwork, plus a progress bar and elapsed/total time when timeline data is available. Unavailable times appear as `--:--`. A `>` symbol indicates playing and `||` indicates paused. These are status indicators, not playback controls. Album art, album and timing details depend on what the media session exposes; text remains visible if the artwork is unavailable.

## Choose a display sketch

| Display | Arduino sketch | Controller and interface |
| --- | --- | --- |
| SSD1306 display, e.g. 0.96-inch | `firmware/DeskHub/DeskHub.ino` | 128 × 64 SSD1306, I2C |
| SSD1309 display, e.g. 2.42-inch | `firmware/DeskHub_Large/DeskHub_Large.ino` | 128 × 64 SSD1309, I2C |

The [LAFVIN kit manual](https://manuals.plus/lafvin/esp32-basic-starter-kit-manual.pdf) identifies the included OLED as a 128 × 64 SSD1306. For the larger version, an example is a [2.42-inch 128 × 64 SSD1309 I2C module](https://innovicetech.com/product/2-42-inch-oled-display-ssd1309-i2c/). Check the controller, interface, voltage and pin labels on the actual module before buying or wiring it; some 2.42-inch screens use SPI by default or need hardware reconfiguration for I2C.

Both example displays have the same 128 × 64 resolution: the larger one makes pixels and text physically bigger, but does not show more content at once. Physical size and brand alone do not determine compatibility; check the controller, resolution, interface, power, and reset requirements. Both sketches use the same PC companion and configuration. A screen with a different resolution or controller may need firmware and layout changes.

## Hardware requirements

| Part | Requirement |
| --- | --- |
| Computer | Windows 10 version 1809 or later, or Windows 11, with a USB port and internet access for weather and aviation data |
| ESP32 | Compatible ESP32 development board supported by the Arduino ESP32 package; LAFVIN is not required |
| SSD1306 display | 128 × 64 SSD1306 I2C OLED, with 3.3 V-compatible power and logic |
| USB cable | A USB **data** cable that fits the ESP32 board; it supplies power and carries data to and from the PC |
| Pushbutton | Optional normally open momentary pushbutton switch |
| Jumper wires | Four wires for the OLED; two more only if using a button |
| Breadboard | Optional; not needed for the direct OLED connections |
| SSD1309 alternative | Compatible 128 × 64 SSD1309 I2C OLED module, with 3.3 V-compatible power and logic, and its own reset circuit |

The screen is monochrome: the software turns individual pixels on or off. The actual lit-pixel color depends on the OLED module. A compatible low-power display can be powered from the ESP32 board's 3.3 V output if the board can supply the module's required current. Extra sensors are not required; optional PC temperatures come from the PC's own available sensors.

### Optional DeskHub case

The [case CAD folder](cad/) contains the supplied Autodesk Inventor part files for the [arm](cad/DeskHub%20Arm.ipt), [base](cad/DeskHub%20Base.ipt), and [top](cad/DeskHub%20Top.ipt). Case hardware:

| Material | Quantity |
| --- | --- |
| M2 screws | 4 |
| M2 washers | 4 |
| M2.5 screws | 4 |
| M2.5 washers | 4 |
| Hinge pins, 0.4-inch (10.16 mm) diameter | 2 |

The supplied files are editable `.ipt` parts, not print-ready STL files. Open them in compatible CAD software and export or prepare them for your chosen fabrication method. You are welcome to design and make your own DeskHub case or adapt these parts to suit your setup. Screw lengths, hinge-pin lengths, tolerances, and hardware fit have not been verified; check the design and your components before fabrication or purchase.

## Recommended hardware assembly and wiring

The following wiring is an example for a classic ESP32 development board and a four-pin, 3.3 V-compatible I2C OLED; the LAFVIN kit is one compatible example. **Disconnect the USB cable while making or changing connections.** Read the labels on the actual module: pin order can vary, so do not wire by position alone. Other ESP32 boards can have different pin availability or labels: choose suitable GPIOs and update `SDA_PIN`, `SCL_PIN`, and, if using a button, `BUTTON_PIN` in the selected sketch. If the ESP32 gets hot quickly or its power LED goes out, unplug USB immediately and let it cool; do not keep powering it until the wiring or hardware has been checked.

![User-provided reference image showing an ESP32, OLED, button and breadboard](docs/deskhub-wiring-reference.png)

The recommended setup uses the OLED connections in the table below; the image above illustrates the component layout. The pushbutton is optional: when connected between D13 and GND, it cycles through the display pages. Breadboard rows and button pins can be internally connected, so incorrect placement or wiring can cause a short. The image's blue lines appear to join several ESP32 pins, and its button wires appear to share a connected row; follow the connection table and optional-button instructions below rather than copying those apparent connections.

Connect the OLED's four exposed header pins **directly** to the ESP32 with separate jumper sockets. Do not insert all four OLED pins into the same connected breadboard strip: that would short them together. Match the printed pin labels on your actual hardware.

| OLED pin | ESP32 connection | Purpose |
| --- | --- | --- |
| `GND` | `GND` | Common ground |
| `VCC` or `VIN` | `3V3` | 3.3 V power |
| `SDA` | `GPIO 21` (often labeled `21`) | I2C data |
| `SCL` | `GPIO 22` (often labeled `22`) | I2C clock |

```text
Example ESP32 board             Compatible I2C OLED
-------------------             -------------------
3V3  -------------------------- VCC / VIN
GND  -------------------------- GND
GPIO 21 ----------------------- SDA
GPIO 22 ----------------------- SCL

Windows PC -- USB data cable -- ESP32 USB port
```

1. With USB disconnected, keep the ESP32 and OLED off the breadboard and identify the OLED's printed pin labels.
2. Connect a female jumper directly from the OLED `GND` header to ESP32 `GND`. Connect the OLED `VCC`/`VIN` header to ESP32 `3V3`.
3. Connect the OLED `SDA` header to ESP32 `D21` (GPIO 21), and its `SCL` header to ESP32 `D22` (GPIO 22).
4. Recheck each connection against the printed labels, including the power and ground wires, and ensure no exposed contacts touch. Connect the USB data cable between the ESP32 and the Windows PC.
5. Continue with the Arduino installation and upload below. Once the sketch is running, the display should say `Waiting for PC...` until the Windows companion starts and sends data.

### Optional button

The current firmware supports a normally open momentary button between D13 (GPIO 13) and GND using the ESP32's internal pull-up. It is entirely optional. Before adding one, disconnect USB, identify the two contacts that connect **only while pressed**, and make sure the breadboard does not short unrelated pins. Four-leg tactile switches commonly have two permanently connected legs on each side; check the switch datasheet or use a multimeter if unsure. If the board gets hot or the LED goes out when connected to a breadboard, leave it disconnected until the short has been identified.

The sketches default to I2C address `0x3C`, SDA GPIO 21, SCL GPIO 22 and button D13 (GPIO 13). If your board or display differs, adjust `OLED_ADDRESS`, `SDA_PIN`, `SCL_PIN` or `BUTTON_PIN` near the top of the selected sketch. GPIO numbers and display pin order are not universal. Use 3.3 V-compatible I2C logic and avoid pull-ups to 5 V on ESP32 pins.

### Future 2.42-inch display

For a four-pin SSD1309 **I2C** module that accepts 3.3 V power and logic and has its own reset circuit, use the same labeled connections in the table and upload `DeskHub_Large.ino`. Disconnect power before swapping displays. If your module has extra pins or ships in SPI mode, follow its manufacturer instructions for configuring I2C, power and reset; the four-wire table alone may not be sufficient. A module with a different controller, address, pinout or resolution may need changes to the sketch.

## 1. Flash the ESP32

### Arduino board package and libraries

Install [Arduino IDE](https://www.arduino.cc/en/software/), then install the **esp32 by Espressif Systems** board package in Boards Manager using [Espressif's instructions](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html). The ESP32 package supplies `Wire.h`; you do not need to install Wire separately.

In Arduino IDE, open **Sketch → Include Library → Manage Libraries...** and install these libraries for the screen you are using:

| Library Manager name | Current 0.96-inch SSD1306 | Future 2.42-inch SSD1309 | Purpose |
| --- | --- | --- | --- |
| **ArduinoJson**, by Benoit Blanchon | Required | Required | Reads data from the Windows companion. Select **version 6.21.6** (a 6.x release) in the version dropdown. |
| **Adafruit SSD1306**, by Adafruit | Required | Not needed | Drives the current OLED. |
| **Adafruit GFX Library**, by Adafruit | Required | Not needed | Graphics support for Adafruit SSD1306. |
| **Adafruit BusIO**, by Adafruit | Required dependency | Not needed | Dependency of Adafruit GFX. |
| **U8g2**, by oliver | Not needed | Required | Drives the future SSD1309 OLED. |

When prompted to install dependencies, choose **Install all**. You can also search for Adafruit GFX Library and Adafruit BusIO separately if the IDE does not install them automatically. DeskHub uses the ArduinoJson 6 API; select a 6.x version rather than relying on the latest major version. The Arduino libraries are installed separately through Library Manager, not bundled in this repository.

`PageController.h` and `SerialFrame.h` are part of DeskHub, not external libraries. Keep them in the same sketch folder as their `.ino` file when copying or downloading the project. The `requirements.txt` file contains separate **Python** packages for the Windows companion; it does not install Arduino libraries. Update the firmware and PC companion together because their serial protocol must match.

### Compile and upload

1. Open the sketch for your display from the table above. Select the actual ESP32 board under **Tools → Board**, and its COM port under **Tools → Port**. For the LAFVIN ESP32 tested with this project, set **Tools → Flash Size → 4MB (32Mb)**; choose the actual flash size if using a different board.
2. Select **Sketch → Verify/Compile**. If a header is missing, check the library name and installation in Library Manager; if `PageController.h` or `SerialFrame.h` is missing, restore it to the sketch folder.
3. Select **Sketch → Upload**. Close Arduino Serial Monitor afterward so the PC companion can use the port. The larger-screen sketch assumes an I2C module with its own reset circuit; use the actual module's wiring and setup instructions if it has additional pins.

If upload stops at `Connecting...` or reports `No serial data received`, close the PC companion and Arduino Serial Monitor, confirm the ESP32 board and COM port in **Tools**, then try again while holding the ESP32 board's **BOOT** button. Release BOOT when Arduino starts writing. If that does not work, hold BOOT, briefly press and release **EN** (reset), then continue holding BOOT until writing starts. The LAFVIN manual identifies **DOIT ESP32 DEVKIT V1** for the kit board; confirm that it matches your actual board. Try a USB data cable, a different USB port and an upload speed of 115200 if needed. Disconnect external wiring with USB unplugged and retry the bare board if the failure persists. See [Espressif's troubleshooting guide](https://docs.espressif.com/projects/esptool/en/latest/esp32/troubleshooting.html).

## 2. Configure the PC companion

### Double-click setup (no PowerShell required)

1. Install [Python 3.11 or later](https://www.python.org/downloads/) for Windows. Make sure the installer makes `python` or the Python launcher `py` available from the command line.
2. In File Explorer, open the DeskHub project folder and double-click **Configure DeskHub.cmd** (or **Configure DeskHub** if extensions are hidden). On first use it creates a local `.venv` and installs the packages in `requirements.txt`; this requires internet access.
3. In DeskHub Settings, enter the ESP32's COM port from Arduino IDE or Device Manager. Search for a city, neighborhood, or postal code, select the correct result and time zone, and enter a four-character airport ICAO code. Both location and airport are optional. Choose Fahrenheit or Celsius and click **Save settings**.
4. Close Arduino Serial Monitor, then double-click **Start DeskHub.cmd** (or **Start DeskHub**). Later starts reuse the Python environment.
5. Leave the command window open while using DeskHub. Press Ctrl+C there to stop it. The launcher uses a Windows command window; PowerShell is not required.

To change your location or airport at any time, open **Configure DeskHub.cmd** again, choose the new values, and save. A running companion picks up changes automatically. Use **Clear location** to blank date, time, and weather, or clear the airport field to blank METAR and TAF. Search results depend on [Open-Meteo geocoding](https://open-meteo.com/en/docs/geocoding-api); if a neighborhood is missing, try a nearby city. An internet connection is needed for the search and for weather and aviation data. The selected location controls the date/time time zone as well as weather.

Existing `config.json` files are preserved when updating. Older coordinate and airport values are not automatically treated as confirmed presets: select a location and save the airport in the settings window to use them with this version. Other settings are preserved. The settings file remains local and is ignored by Git.

If the launcher reports that Python is missing, install it from python.org and try again. If the COM port is busy, close Arduino Serial Monitor and other DeskHub instances. For upload, stop the companion first; start it again after upload finishes.

### Run in the background without a command window

After completing the one-time setup above, stop the command-window version and double-click **Start DeskHub (Background).vbs**. DeskHub continues running without a Command Prompt or PowerShell window. To stop that background instance, double-click **Stop DeskHub (Background).vbs** and allow a few seconds. Do not run the background and command-window versions at the same time; both would try to use the same COM port.

Background messages and errors are written to `deskhub.log` in the project folder; it is ignored by Git. If background startup reports missing packages, run **Start DeskHub.cmd** once to complete setup. This starts a program on the PC; closing an Arduino window does not stop the background instance.

After updating from an older version, run **Configure DeskHub.cmd** or **Start DeskHub.cmd** once so it can install any newly required packages, including time-zone data. Then use the background launcher if desired. If Pillow or artwork is unavailable, the other Spotify information continues to work.

### Manual PowerShell setup (optional)

Open PowerShell and change to the DeskHub project folder (the folder containing `requirements.txt`). For example, replace the path below with the location where you saved the project:

```powershell
Set-Location 'C:\path\to\DeskHub'
```

Then run these commands one at a time:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
if (-not (Test-Path config.json)) { Copy-Item config.example.json config.json }
notepad config.json
```

The version should be Python 3.11 or later. If `python` is not recognized, enable the Python launcher or add Python to PATH when installing it; alternatively, if `py -3 --version` works, use `py -3 -m venv .venv` to create the environment. The remaining commands stay the same. These commands invoke the virtual environment's Python directly, so you do not need to activate it or change PowerShell's execution policy. The conditional copy preserves an existing `config.json`.

### Settings and optional temperatures

The example config contains no location, airport, or serial port. Use the settings window to select them; the local `config.json` stores your selections. Weather units are `fahrenheit` or `celsius`; PC sensor temperatures are always Celsius. If the serial port is blank, the companion waits until you choose one.

For advanced settings such as the carousel, open `config.json` in a text editor and add or edit these entries inside the existing object, keeping the other settings and separating entries with commas:

```json
"carousel_idle_seconds": 20,
"carousel_page_seconds": 15,
"report_scroll_seconds_per_line": 2
```

The first setting controls the inactivity delay, the second controls how long each page stays visible, and the third controls the vertical report-scroll speed. Idle and page values can be 1–600 seconds; scroll speed can be 1–60 seconds per line. Decimal seconds are supported. Missing or invalid values use the defaults shown above. Save the file; the companion detects changes and sends timing settings to the firmware over USB.

Temperature monitoring is **optional and disabled by default**. Unless `enable_temperatures` is explicitly set to `true` in `config.json`, the display shows `Temps disabled` and DeskHub does not try to contact LibreHardwareMonitor. You do not need that application for the other pages.

To enable CPU/GPU temperatures later, install and run [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor), enable **Options → Remote Web Server → Run**, and add `"enable_temperatures": true` to `config.json`. The `hardware_monitor_url` should be `http://127.0.0.1:8085/data.json`, or your actual server address. Restart the PC companion after changing the config. Some sensors require running LibreHardwareMonitor as administrator. Actual sensors vary by hardware; unavailable temperatures show `--`. Keep the monitor's server local or otherwise restricted to trusted clients.

To start the companion manually in PowerShell instead of using the double-click launcher:

```powershell
.\.venv\Scripts\python pc\deskhub.py
```

It keeps running in that window. To inspect the data without a board attached, run `.\.venv\Scripts\python pc\deskhub.py --preview`. Press Ctrl+C to stop. Spotify desktop must expose its media session to Windows; this uses Windows media metadata and does not require Spotify API credentials. When Windows labels Spotify's session as Chromium, DeskHub matches the track title to a Spotify window to identify it; a missing window title may prevent a match. The app name and icon come from the foreground window's process, which may be a launcher or browser rather than a specific game or website. Icons are converted to 16 × 16 monochrome pixels; if Windows does not provide one, the name still appears. No listening history is uploaded by this project.

## Data sources

- Location searches use [Open-Meteo's geocoding API](https://open-meteo.com/en/docs/geocoding-api), and weather comes from its [current weather API](https://open-meteo.com/en/docs), refreshed every 10 minutes. METAR and TAF come from the [Aviation Weather Center Data API](https://aviationweather.gov/data/api/), refreshed every 10 and 30 minutes respectively. These are the latest reports returned by the service, not necessarily reports issued today; some stations have no TAF. This dashboard is not a flight briefing source.
- Spotify, the active app, and optional temperatures update every few seconds. The PC must stay on and the companion must be running. No Wi-Fi credentials are stored on the ESP32.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| PowerShell cannot find `requirements.txt` or `.venv\Scripts\python` | Change to the DeskHub folder containing this README and run the [PC setup commands](#2-configure-the-pc-companion) there. If `py -3` finds no Python but `python --version` works, use `python -m venv .venv`. |
| `Serial connection: ... Access is denied` | Close Arduino Serial Monitor and other serial programs, including duplicate companion instances. Use **Stop DeskHub (Background).vbs** if a background instance is running. Confirm the COM port in Arduino IDE or Device Manager matches `serial_port` in `config.json`. Stop the companion before uploading and restart it after upload completes. |
| Upload fails with `No serial data received` | See the [BOOT and EN upload steps](#compile-and-upload). Check the selected board and port and use a USB data cable. |
| Upload connects but fails with `Invalid head of packet` | With USB unplugged, remove the ESP32 from the breadboard and disconnect external wires. Reconnect directly to the PC with a different short USB data cable if available; retry at 115200 baud. See [Espressif's troubleshooting guide](https://docs.espressif.com/projects/esptool/en/latest/esp32/troubleshooting.html). |
| ESP32 heats rapidly or the power LED goes out | Unplug USB immediately and let the board cool. Disconnect the breadboard and external wiring, inspect for shorts, and do not keep powering it if the bare board heats up or smells damaged. |
| ESP32 repeatedly resets with `Detected size(4096k) smaller than ... (16384k)` | The selected flash size is larger than the physical chip. For a board reporting 4096k, select **Tools → Flash Size → 4MB (32Mb)** and re-upload the sketch. A core-dump error following this message can be a consequence of the failed startup. |
| Display is blank or says `Waiting for PC...` | Check display power, I2C pins, address, controller and resolution. For `Waiting for PC...`, check the companion, COM port and USB data cable. |
| Spotify page says `Restart PC companion` or shows no details after an update | Stop and restart the PC companion using the updated project files, then re-upload the matching ESP32 sketch. The newer Spotify display needs both the current PC companion and firmware. |
| Display blinks or combines unrelated data | Restart the companion and confirm the current firmware is uploaded. The firmware buffers serial packets and keeps the last complete update; check the USB data cable if errors continue. |
| Button does nothing or repeatedly triggers | Check that D13 connects to GND **only when pressed**. Check the four-leg switch orientation and breadboard rows. |
| Display says `Temps disabled` | This is expected by default. Temperature monitoring is optional; no LibreHardwareMonitor installation is needed for the other features. See [PC setup](#2-configure-the-pc-companion) to enable it later. |
| `Temps unavailable` or connection refused | If you want temperatures, run [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor), enable **Options → Remote Web Server → Run**, and confirm the configured address and port match. To stop using it, set `enable_temperatures` to `false` or remove the setting, then restart the PC companion. No ESP32 re-upload is needed. |
| Date/time, weather, METAR or TAF is blank | Open **Configure DeskHub.cmd**, select a location and/or enter an ICAO airport code, then save. Existing settings from older versions need to be confirmed. |
| Spotify, weather, METAR or TAF is unavailable | Check the console for details. Spotify must expose a Windows media session; weather and aviation reports require internet access. Some airports do not issue TAFs. |

### Check whether the ESP32 detects the OLED

If the display stays blank, stop the PC companion and open [`diagnostics/I2CScanner/I2CScanner.ino`](diagnostics/I2CScanner/I2CScanner.ino) in Arduino IDE. Upload it using the board's correct flash-size setting, then open Serial Monitor at **115200 baud**. It scans D21/SDA and D22/SCL every five seconds. An address of `0x3C` matches DeskHub's default; for `0x3D`, change `OLED_ADDRESS` to `0x3D` in the display sketch. If no devices appear, disconnect USB before checking the labeled power, ground, SDA and SCL wires.

The scanner temporarily replaces DeskHub **on the ESP32**, but the DeskHub source files remain on your PC. Close Serial Monitor and re-upload the appropriate DeskHub sketch afterward; then start the PC companion again.

## Ideas for the future

These are ideas for discussion, not implemented features or a promised roadmap:

- Voice activation to navigate pages or trigger controls.
- A motion sensor to wake the display when someone approaches.
- More autonomy, such as operating selected dashboard features without the PC companion.
- Additional sensors, display types, and customization options.
- New case designs, mounting options, and other physical improvements.

Ideas and contributions for both the software and the case are welcome. See the [contributing guide](CONTRIBUTING.md) for ways to participate.

## Project files and community

- [`firmware/DeskHub/`](firmware/DeskHub/) and [`firmware/DeskHub_Large/`](firmware/DeskHub_Large/): Arduino C++ sketches.
- [`diagnostics/I2CScanner/`](diagnostics/I2CScanner/): temporary I2C scanner to check whether the ESP32 detects a display. Uploading it temporarily replaces the firmware on the board; re-upload the DeskHub sketch afterward.
- [`Start DeskHub.cmd`](Start%20DeskHub.cmd) and [`Configure DeskHub.cmd`](Configure%20DeskHub.cmd): double-click Windows launchers.
- [`Start DeskHub (Background).vbs`](Start%20DeskHub%20%28Background%29.vbs) and [`Stop DeskHub (Background).vbs`](Stop%20DeskHub%20%28Background%29.vbs): start and stop the background companion without a command window.
- [`pc/deskhub.py`](pc/deskhub.py): Windows companion; [`config.example.json`](config.example.json): example settings.
- [`cad/`](cad/): supplied case part designs; custom cases are welcome.
- [Changelog](CHANGELOG.md), [contributing guide](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md), and [security policy](SECURITY.md).
- Licensed under the [MIT License](LICENSE). See [third-party acknowledgments](NOTICE.md) for dependencies, data sources, and media attribution.

This is an early prototype. Both sketches have compiled, but the latest features and the larger display have not yet been fully verified on physical hardware.
