"""Windows companion: send checksummed JSON frames over USB."""
import argparse
import asyncio
import ctypes
from ctypes import wintypes
import datetime as dt
import io
import json
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
import zlib
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import psutil
import serial
from app_icons import icon_bitmap

USER_AGENT = "DeskHub/1.0 (personal desktop dashboard)"
_cover_key = None
_cover_bitmap = ""
_cover_retry_after = 0.0


def request_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=8) as response:
        if response.status == 204:
            return []
        return json.load(response)


def weather(config):
    location = config.get("location") or {}
    if not isinstance(location, dict):
        return ""
    lat, lon = location.get("latitude"), location.get("longitude")
    if lat is None or lon is None or not location.get("timezone"):
        return ""
    query = urllib.parse.urlencode({"latitude": lat, "longitude": lon,
        "current": "temperature_2m,weather_code", "temperature_unit": config.get("temperature_unit", "fahrenheit")})
    current = request_json("https://api.open-meteo.com/v1/forecast?" + query)["current"]
    code = current["weather_code"]
    conditions = {0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Cloudy", 45: "Fog", 48: "Fog", 51: "Drizzle", 53: "Drizzle", 55: "Drizzle", 56: "Freezing drizzle", 57: "Freezing drizzle", 61: "Rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Freezing rain", 71: "Snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains", 80: "Showers", 81: "Showers", 82: "Heavy showers", 85: "Snow showers", 86: "Snow showers", 95: "Thunderstorm", 96: "Storm with hail", 99: "Storm with hail"}
    unit = "F" if config.get("temperature_unit", "fahrenheit") == "fahrenheit" else "C"
    return f"{current['temperature_2m']:.0f}{unit} {conditions.get(code, 'Code ' + str(code))}"


def aviation(config, kind):
    if config.get("airport_confirmed") is not True:
        return ""
    station = str(config.get("airport_icao", "")).strip().upper()
    if not station:
        return ""
    if not re.fullmatch(r"[A-Z0-9]{4}", station):
        return "Invalid airport ICAO"
    query = urllib.parse.urlencode({"ids": station, "format": "json"})
    records = request_json(f"https://aviationweather.gov/api/site/{kind}?{query}")
    key = "rawOb" if kind == "metar" else "rawTAF"
    return records[0].get(key, "Report unavailable") if records else "No report available"


def location_clock(config):
    location = config.get("location") or {}
    if not isinstance(location, dict):
        return ""
    zone = location.get("timezone")
    if not zone:
        return ""
    try:
        return dt.datetime.now(ZoneInfo(zone)).strftime("%a %b %d %H:%M")
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        return ""


def source_key(key, config):
    if key == "weather":
        return (json.dumps(config.get("location"), sort_keys=True), config.get("temperature_unit"))
    if key in ("metar", "taf"):
        return (config.get("airport_icao"), config.get("airport_confirmed"))
    if key == "temps":
        return (config.get("enable_temperatures"), config.get("hardware_monitor_url"))
    return ()


def temperatures(config):
    if config.get("enable_temperatures") is not True:
        return "Temps disabled"
    url = config.get("hardware_monitor_url", "http://127.0.0.1:8085/data.json")
    if not url or (isinstance(url, str) and not url.strip()):
        return "Temps disabled"
    data = request_json(url)
    candidates = {"cpu": [], "gpu": []}
    def walk(node, hardware="", category=""):
        hardware_id = str(node.get("HardwareId") or node.get("SensorId") or "").lower()
        if hardware_id.startswith(("/cpu/", "/intelcpu/", "/amdcpu/")):
            hardware = "cpu"
        elif hardware_id.startswith(("/gpu-nvidia/", "/gpu-amd/", "/gpu-intel/")):
            hardware = "gpu"
        elif not hardware_id:
            icon = str(node.get("ImageURL", "")).lower()
            if icon.endswith("/cpu.png"):
                hardware = "cpu"
            elif icon.endswith(("/nvidia.png", "/ati.png", "/intel.png")):
                hardware = "gpu"
        category = str(node.get("Text", "")) if node.get("Text") == "Temperatures" else category
        name = str(node.get("Text", ""))
        value = node.get("RawValue")
        # Older LibreHardwareMonitor versions expose only localized Value strings.
        if value is None and category == "Temperatures":
            match = re.search(r"-?\d+(?:[.,]\d+)?", str(node.get("Value", "")))
            value = float(match.group().replace(",", ".")) if match else None
        if hardware and category == "Temperatures" and isinstance(value, (int, float)):
            lower = name.lower()
            if not any(word in lower for word in ("distance", "critical", "limit", "resolution", "tjmax")):
                preferred = any(word in lower for word in ("package", "tctl", "tdie", "gpu core"))
                candidates[hardware].append((not preferred, name, value))
        for child in node.get("Children", []):
            walk(child, hardware, category)
    walk(data)
    def label(kind):
        values = sorted(candidates[kind])
        return f"{values[0][2]:.0f}C" if values else "--"
    return f"CPU {label('cpu')}  GPU {label('gpu')}"


def foreground():
    if sys.platform != "win32":
        return "Windows required", "", None
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    hwnd = user32.GetForegroundWindow()
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    try:
        process = psutil.Process(pid.value)
        name = process.name().removesuffix(".exe")
        try:
            icon = icon_bitmap(process.exe())
        except (psutil.Error, OSError, TypeError, ValueError, AttributeError):
            icon = ""
        return name, icon, process
    except (psutil.Error, ValueError):
        return "No active app", "", None


class RecentApps:
    """Keep a short, in-memory history of sampled foreground processes."""
    def __init__(self, limit=3):
        self.limit = limit
        self.items = []

    def update(self, name, icon, process):
        if name in ("No active app", "App unavailable", "Windows required") or not name:
            return []
        name = clean(name, 80)
        self.items = [item for item in self.items if item["name"].casefold() != name.casefold()]
        self.items.insert(0, {"name": name, "icon": icon, "process": process})
        del self.items[self.limit:]
        result = []
        for item in self.items:
            runtime = "--"
            try:
                if item["process"] is not None:
                    if item["process"].is_running():
                        seconds = max(0, int(time.time() - item["process"].create_time()))
                        minutes = seconds // 60
                        if minutes >= 1440:
                            runtime = f"{minutes // 1440}d {(minutes // 60) % 24}h"
                        elif minutes >= 60:
                            runtime = f"{minutes // 60}h {minutes % 60}m"
                        else:
                            runtime = f"{minutes}m"
                    else:
                        runtime = "closed"
            except (psutil.Error, OSError, OverflowError, ValueError):
                pass
            result.append({"name": item["name"], "icon": item["icon"], "runtime": runtime})
        return result


def spotify_window_titles():
    """Read Spotify window titles to identify sessions with generic app IDs."""
    if sys.platform != "win32":
        return []
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    titles = []

    @callback_type
    def visit(hwnd, _):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        try:
            if psutil.Process(pid.value).name().casefold() == "spotify.exe":
                length = user32.GetWindowTextLengthW(hwnd)
                if length:
                    text = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, text, length + 1)
                    if text.value:
                        titles.append(text.value.casefold())
        except (psutil.Error, ValueError):
            pass
        return True

    user32.EnumWindows(visit, 0)
    return titles


async def spotify():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
    manager = await Manager.request_async()
    sessions = manager.get_sessions()
    session = next((s for s in sessions if "spotify" in s.source_app_user_model_id.lower()), None)
    props = await session.try_get_media_properties_async() if session is not None else None
    if session is None:
        # Some Spotify desktop versions expose a generic Chromium session. Only
        # use one when its track title matches an actual Spotify window title.
        titles = spotify_window_titles()
        if titles:
            for candidate in sessions:
                candidate_props = await candidate.try_get_media_properties_async()
                title = candidate_props.title.strip().casefold()
                if len(title) >= 3 and any(title in window for window in titles):
                    session, props = candidate, candidate_props
                    break
    if session is None or props is None:
        return empty_music("Spotify not playing")

    cover = await album_cover(props)
    status = int(session.get_playback_info().playback_status)
    state = "playing" if status == 4 else "paused" if status == 5 else "stopped"
    position = duration = 0
    try:
        timeline = session.get_timeline_properties()
        start = timeline.start_time.total_seconds()
        duration = max(0, int(timeline.end_time.total_seconds() - start))
        position = max(0, timeline.position.total_seconds() - start)
        if state == "playing":
            updated = timeline.last_updated_time
            if updated.tzinfo is None:
                updated = updated.replace(tzinfo=dt.timezone.utc)
            position += max(0, (dt.datetime.now(dt.timezone.utc) - updated).total_seconds())
        position = min(int(position), duration) if duration else 0
    except (AttributeError, TypeError, ValueError, OverflowError, OSError):
        # Some sessions don't provide timeline data; retain their metadata.
        pass
    return {
        "music_title": clean(props.title or "Unknown title", 160),
        "music_artist": clean(props.artist or "Unknown artist", 160),
        "music_album": clean(props.album_title or "Album unavailable", 160),
        "music_cover": cover,
        "music_state": state,
        "music_position": position,
        "music_duration": duration,
    }


async def album_cover(props):
    """Return cached 16x16 monochrome artwork from the Windows media session."""
    global _cover_key, _cover_bitmap, _cover_retry_after
    key = (props.title, props.artist, props.album_title)
    if key == _cover_key and (_cover_bitmap or time.monotonic() < _cover_retry_after):
        return _cover_bitmap
    _cover_key, _cover_bitmap, _cover_retry_after = key, "", time.monotonic() + 30
    thumbnail = getattr(props, "thumbnail", None)
    if thumbnail is None:
        return ""
    stream = reader = None
    try:
        from PIL import Image, ImageOps
        from winrt.windows.storage.streams import DataReader
        stream = await asyncio.wait_for(thumbnail.open_read_async(), timeout=5)
        size = int(stream.size)
        if size <= 0 or size > 4 * 1024 * 1024:
            return ""
        reader = DataReader(stream)
        loaded = int(await asyncio.wait_for(reader.load_async(size), timeout=5))
        if loaded != size:
            return ""
        raw = bytearray(loaded)
        reader.read_bytes(raw)
        with Image.open(io.BytesIO(raw)) as source:
            if source.width * source.height > 16_000_000:
                return ""
            art = ImageOps.fit(source.convert("RGB"), (16, 16), method=Image.Resampling.LANCZOS)
            _cover_bitmap = art.convert("1", dither=Image.Dither.FLOYDSTEINBERG).tobytes().hex()
        return _cover_bitmap
    except Exception:
        # Artwork is optional: never hide song or playback information.
        return ""
    finally:
        for resource in (reader, stream):
            if resource is not None:
                try:
                    resource.close()
                except Exception:
                    pass


def empty_music(message):
    return {"music_title": message, "music_artist": "", "music_album": "", "music_cover": "",
            "music_state": "unknown", "music_position": 0, "music_duration": 0}


def safe(fn, fallback):
    try:
        return fn()
    except Exception as error:
        print(f"{fallback}: {error}", file=sys.stderr, flush=True)
        return fallback


def clean(value, limit=700):
    return " ".join(str(value).encode("ascii", "replace").decode().split())[:limit]


def encode_frame(payload):
    body = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    checksum = zlib.crc32(body) & 0xFFFFFFFF
    return f"@{checksum:08X} ".encode("ascii") + body + b"\n"


def timing_ms(config, key, default, maximum):
    value = config.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return int(default * 1000)
    if not 1 <= value <= maximum:
        return int(default * 1000)
    return int(value * 1000)


def main(should_stop=lambda: False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--preview", action="store_true", help="print data instead of opening a serial port")
    args = parser.parse_args()
    with open(args.config, encoding="utf-8") as file:
        config = json.load(file)
    shared = {"weather": "", "metar": "", "taf": "", "temps": "Loading...", **empty_music("Loading...")}
    lock = threading.Lock()
    def poll(key, interval, fn, fallback):
        last_key = None
        next_poll = 0.0
        while not should_stop():
            with lock:
                snapshot = dict(config)
            signature = source_key(key, snapshot)
            if signature == last_key and time.monotonic() < next_poll:
                time.sleep(1)
                continue
            value = safe(lambda: fn(snapshot), fallback)
            with lock:
                if signature == source_key(key, config):
                    if key == "music":
                        shared.update(value)
                        shared["_music_sampled_at"] = time.monotonic()
                    else:
                        shared[key] = clean(value)
                    last_key = signature
                    next_poll = time.monotonic() + interval
    jobs = [("weather", 600, weather, "Weather unavailable"),
            ("metar", 600, lambda cfg: aviation(cfg, "metar"), "METAR unavailable"),
            ("taf", 1800, lambda cfg: aviation(cfg, "taf"), "TAF unavailable"),
            ("temps", 3, temperatures, "Temps unavailable"),
            ("music", 3, lambda cfg: asyncio.run(spotify()), empty_music("Spotify unavailable"))]
    for key, interval, fn, fallback in jobs:
        threading.Thread(target=poll, args=(key, interval, fn, fallback), daemon=True).start()
    connection = None
    connected_port = None
    port_notified = False
    recent_apps = RecentApps()
    while not should_stop():
        try:
            with open(args.config, encoding="utf-8") as file:
                updated = json.load(file)
            if isinstance(updated, dict):
                with lock:
                    for key in ("weather", "metar", "taf"):
                        if source_key(key, updated) != source_key(key, config):
                            shared[key] = ""
                    config = updated
        except (OSError, ValueError):
            pass  # Keep the last valid configuration while a file is being edited.
        with lock:
            payload = dict(shared)
        sampled_at = payload.pop("_music_sampled_at", None)
        if sampled_at is not None and payload["music_state"] == "playing" and payload["music_duration"] > 0:
            payload["music_position"] = min(payload["music_duration"], payload["music_position"] + int(time.monotonic() - sampled_at))
        app, app_icon, app_process = safe(foreground, ("App unavailable", "", None))
        payload.update(clock=location_clock(config), app=clean(app, 80), app_icon=app_icon,
                       recent_apps=recent_apps.update(app, app_icon, app_process),
                       carousel_idle_ms=timing_ms(config, "carousel_idle_seconds", 20, 600),
                       carousel_page_ms=timing_ms(config, "carousel_page_seconds", 15, 600),
                       scroll_row_ms=timing_ms(config, "report_scroll_seconds_per_line", 2, 60))
        line = encode_frame(payload)
        if args.preview:
            print(line[10:].decode("ascii"), end="", flush=True)
        else:
            try:
                port = str(config.get("serial_port") or "").strip()
                if connection is not None and port != connected_port:
                    connection.close()
                    connection = None
                    connected_port = None
                if not port:
                    if not port_notified:
                        print("Serial port not set. Open Configure DeskHub.cmd to choose it.", flush=True)
                        port_notified = True
                    time.sleep(1)
                    continue
                port_notified = False
                if connection is None:
                    connection = serial.Serial(port, 115200, timeout=1, write_timeout=2)
                    connected_port = port
                    time.sleep(2)  # Many ESP32 boards reset when the port opens.
                    print(f"Connected to {config['serial_port']}.", flush=True)
                connection.write(line)
            except (serial.SerialException, OSError) as error:
                print(f"Serial connection: {error}; retrying", file=sys.stderr, flush=True)
                if connection is not None:
                    connection.close()
                connection = None
        time.sleep(1)
    if connection is not None:
        connection.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nDeskHub stopped.")
