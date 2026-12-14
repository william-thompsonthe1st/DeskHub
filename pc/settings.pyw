"""DeskHub's local settings window."""
import json
import os
from pathlib import Path
import queue
import re
import tempfile
import threading
import tkinter as tk
from tkinter import messagebox, ttk
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.json"
EXAMPLE = ROOT / "config.example.json"


def read_config():
    path = CONFIG if CONFIG.exists() else EXAMPLE
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("Settings must be a JSON object.")
    return data


def save_config(data):
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=ROOT,
                                         prefix=".deskhub-settings-", suffix=".tmp", delete=False) as file:
            temp_name = file.name
            json.dump(data, file, indent=2, ensure_ascii=False)
            file.write("\n")
        os.replace(temp_name, CONFIG)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def search_locations(query):
    params = urllib.parse.urlencode({"name": query, "count": 20, "language": "en", "format": "json"})
    request = urllib.request.Request("https://geocoding-api.open-meteo.com/v1/search?" + params,
                                     headers={"User-Agent": "DeskHub/1.0 (personal desktop dashboard)"})
    with urllib.request.urlopen(request, timeout=8) as response:
        data = json.load(response)
    results = []
    for item in data.get("results", []):
        if not all(key in item for key in ("name", "latitude", "longitude", "timezone")):
            continue
        labels = []
        for value in (item.get("name"), item.get("admin2"), item.get("admin1"), item.get("country")):
            if value and value not in labels:
                labels.append(value)
        results.append({"name": ", ".join(labels), "latitude": item["latitude"],
                        "longitude": item["longitude"], "timezone": item["timezone"]})
    return results


class SettingsWindow:
    def __init__(self, root, config):
        self.root = root
        root.title("DeskHub Settings")
        root.minsize(560, 430)
        self.selected = config.get("location") if isinstance(config.get("location"), dict) else None
        self.results = []
        self.queue = queue.Queue()
        self.search = tk.StringVar()
        self.status = tk.StringVar(value="Search for a city, neighborhood, or postal code.")
        self.location_label = tk.StringVar()
        self.port = tk.StringVar(value=str(config.get("serial_port") or ""))
        self.airport = tk.StringVar(value=str(config.get("airport_icao") or ""))
        self.unit = tk.StringVar(value=config.get("temperature_unit", "fahrenheit"))
        frame = ttk.Frame(root, padding=14)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(3, weight=1)
        ttk.Label(frame, text="Weather and local date/time", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, sticky="w")
        search_row = ttk.Frame(frame)
        search_row.grid(row=1, column=0, sticky="ew", pady=(4, 2))
        search_row.columnconfigure(0, weight=1)
        entry = ttk.Entry(search_row, textvariable=self.search)
        entry.grid(row=0, column=0, sticky="ew")
        entry.bind("<Return>", lambda event: self.start_search())
        self.search_button = ttk.Button(search_row, text="Search", command=self.start_search)
        self.search_button.grid(row=0, column=1, padx=(6, 0))
        ttk.Label(frame, textvariable=self.status, wraplength=580).grid(row=2, column=0, sticky="w")
        self.listbox = tk.Listbox(frame, height=5, exportselection=False)
        self.listbox.grid(row=3, column=0, sticky="nsew", pady=4)
        self.listbox.bind("<<ListboxSelect>>", self.choose_result)
        self.listbox.bind("<Double-Button-1>", self.choose_result)
        chosen = ttk.Frame(frame)
        chosen.grid(row=4, column=0, sticky="ew")
        chosen.columnconfigure(0, weight=1)
        ttk.Label(chosen, textvariable=self.location_label, wraplength=460).grid(row=0, column=0, sticky="w")
        ttk.Button(chosen, text="Clear location", command=self.clear_location).grid(row=0, column=1)
        fields = ttk.Frame(frame)
        fields.grid(row=5, column=0, sticky="ew", pady=(12, 0))
        fields.columnconfigure(1, weight=1)
        ttk.Label(fields, text="Airport ICAO (optional)").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(fields, textvariable=self.airport, width=20).grid(row=0, column=1, sticky="w", padx=8)
        ttk.Label(fields, text="ESP32 serial port").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(fields, textvariable=self.port, width=20).grid(row=1, column=1, sticky="w", padx=8)
        ttk.Label(fields, text="Weather units").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Combobox(fields, textvariable=self.unit, values=("fahrenheit", "celsius"), state="readonly", width=18).grid(row=2, column=1, sticky="w", padx=8)
        ttk.Button(frame, text="Save settings", command=self.save).grid(row=6, column=0, sticky="e", pady=(12, 0))
        self.update_selected_label()
        root.after(100, self.check_search)

    def update_selected_label(self):
        label = self.selected.get("name", "Selected location") if self.selected else "None selected"
        self.location_label.set("Selected: " + label)

    def clear_location(self):
        self.selected = None
        self.listbox.selection_clear(0, tk.END)
        self.update_selected_label()

    def choose_result(self, event=None):
        indices = self.listbox.curselection()
        if indices:
            self.selected = self.results[indices[0]]
            self.update_selected_label()

    def start_search(self):
        query = self.search.get().strip()
        if len(query) < 2:
            self.status.set("Enter at least two characters.")
            return
        self.search_button.config(state="disabled")
        self.status.set("Searching... Select the correct result below.")
        def worker():
            try:
                self.queue.put((search_locations(query), None))
            except Exception as error:
                self.queue.put(([], str(error)))
        threading.Thread(target=worker, daemon=True).start()

    def check_search(self):
        try:
            results, error = self.queue.get_nowait()
        except queue.Empty:
            pass
        else:
            self.results = results
            self.listbox.delete(0, tk.END)
            for item in results:
                self.listbox.insert(tk.END, item["name"] + "  [" + item["timezone"] + "]")
            self.status.set("Search failed: " + error if error else
                            "Select a result; check the region and time zone." if results else
                            "No results. Try a nearby city or a different search.")
            self.search_button.config(state="normal")
        self.root.after(100, self.check_search)

    def save(self):
        airport = self.airport.get().strip().upper()
        if airport and not re.fullmatch(r"[A-Z0-9]{4}", airport):
            messagebox.showerror("DeskHub", "Enter a four-character ICAO code, or leave it empty.")
            return
        try:
            config = read_config()  # Preserve unrelated settings, including changes made since opening.
            config.update(location=self.selected, airport_icao=airport, airport_confirmed=bool(airport),
                          serial_port=self.port.get().strip(), temperature_unit=self.unit.get())
            save_config(config)
        except (OSError, ValueError) as error:
            messagebox.showerror("DeskHub", "Could not save settings: " + str(error))
            return
        messagebox.showinfo("DeskHub", "Settings saved. A running companion will pick up changes automatically.")


def main():
    root = tk.Tk()
    try:
        config = read_config()
    except (OSError, ValueError) as error:
        root.withdraw()
        messagebox.showerror("DeskHub", "Could not open settings: " + str(error))
        root.destroy()
        return
    SettingsWindow(root, config)
    root.mainloop()


if __name__ == "__main__":
    main()
