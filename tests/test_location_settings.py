import contextlib
import importlib.machinery
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pc"))
import deskhub

loader = importlib.machinery.SourceFileLoader("deskhub_settings", str(ROOT / "pc" / "settings.pyw"))
spec = importlib.util.spec_from_loader(loader.name, loader)
settings = importlib.util.module_from_spec(spec)
loader.exec_module(settings)


class LocationSettingsTests(unittest.TestCase):
    def test_unconfirmed_legacy_defaults_are_blank_and_do_not_call_services(self):
        config = {"latitude": 1, "longitude": 2, "airport_icao": "ABCD"}
        with patch.object(deskhub, "request_json", side_effect=AssertionError("unexpected request")):
            self.assertEqual(deskhub.weather(config), "")
            self.assertEqual(deskhub.aviation(config, "metar"), "")
            self.assertEqual(deskhub.aviation(config, "taf"), "")
            self.assertEqual(deskhub.location_clock(config), "")

    def test_saved_location_and_airport_are_used(self):
        config = {"location": {"name": "Example", "latitude": 1, "longitude": 2, "timezone": "Etc/UTC"},
                  "airport_icao": "ABCD", "airport_confirmed": True, "temperature_unit": "celsius"}
        def fake_request(url):
            if "forecast?" in url:
                self.assertIn("latitude=1", url)
                self.assertIn("longitude=2", url)
                return {"current": {"temperature_2m": 17, "weather_code": 0}}
            self.assertIn("ids=ABCD", url)
            return [{"rawOb": "METAR report", "rawTAF": "TAF report"}]
        with patch.object(deskhub, "request_json", side_effect=fake_request):
            self.assertEqual(deskhub.weather(config), "17C Clear")
            self.assertEqual(deskhub.aviation(config, "metar"), "METAR report")
            self.assertEqual(deskhub.aviation(config, "taf"), "TAF report")
        self.assertTrue(deskhub.location_clock(config))
        self.assertEqual(deskhub.location_clock({"location": {"timezone": "Invalid/Zone"}}), "")

    def test_settings_persist_without_losing_other_values(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch.multiple(settings, ROOT=root, CONFIG=root / "config.json", EXAMPLE=root / "example.json"):
                data = {"serial_port": "", "custom_setting": 7, "location": None}
                settings.save_config(data)
                self.assertEqual(settings.read_config(), data)
                self.assertEqual(list(root.glob("*.tmp")), [])

    def test_live_changes_update_and_clear_readings(self):
        with tempfile.TemporaryDirectory() as folder:
            config_path = Path(folder) / "config.json"
            empty = {"serial_port": "", "location": None, "airport_icao": "", "airport_confirmed": False}
            config_path.write_text(json.dumps(empty), encoding="utf-8")
            selected = {**empty, "location": {"name": "Example", "latitude": 1, "longitude": 2, "timezone": "Etc/UTC"},
                        "airport_icao": "ABCD", "airport_confirmed": True}
            stop = threading.Event()
            output = io.StringIO()
            def request(url):
                if "forecast?" in url:
                    return {"current": {"temperature_2m": 60, "weather_code": 0}}
                return [{"rawOb": "METAR report", "rawTAF": "TAF report"}]
            async def spotify():
                return deskhub.empty_music("")
            def packets():
                return [json.loads(line) for line in output.getvalue().splitlines() if line.startswith("{")]
            def wait_for(predicate):
                end = time.monotonic() + 8
                while time.monotonic() < end:
                    if predicate(packets()):
                        return
                    time.sleep(0.1)
                self.fail("Timed out waiting for the updated preview frame")
            with patch.object(sys, "argv", ["deskhub", "--preview", "--config", str(config_path)]), \
                 patch.object(deskhub, "request_json", side_effect=request), \
                 patch.object(deskhub, "spotify", spotify), \
                 patch.object(deskhub, "foreground", return_value=("Test", "", None)), \
                 contextlib.redirect_stdout(output):
                worker = threading.Thread(target=deskhub.main, kwargs={"should_stop": stop.is_set})
                worker.start()
                try:
                    wait_for(lambda rows: bool(rows) and rows[-1]["clock"] == "" and rows[-1]["weather"] == "" and rows[-1]["metar"] == "")
                    config_path.write_text(json.dumps(selected), encoding="utf-8")
                    wait_for(lambda rows: bool(rows) and bool(rows[-1]["clock"]) and rows[-1]["weather"] == "60F Clear" and rows[-1]["metar"] == "METAR report" and rows[-1]["taf"] == "TAF report")
                    config_path.write_text(json.dumps(empty), encoding="utf-8")
                    wait_for(lambda rows: bool(rows) and rows[-1]["clock"] == "" and rows[-1]["weather"] == "" and rows[-1]["metar"] == "" and rows[-1]["taf"] == "")
                finally:
                    stop.set()
                    worker.join(timeout=5)
                    self.assertFalse(worker.is_alive())


if __name__ == "__main__":
    unittest.main()
