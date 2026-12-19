#!/usr/bin/env python3
"""ADB Variant Change & Log Collection Tool (standard-library Tkinter UI)."""
from __future__ import annotations

import json
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
CONFIG_FILE = APP_DIR / "adb_variant_tool.json"
LOG_DIR = APP_DIR / "Logs"

# Vehicle variant | plant/model | HW variation. These rows are transcribed from
# the supplied mapping. Hex codes come from the supplied AA/BB tables.
VARIANT_ROWS = r"""
30AAA|30AA|Q
30AAB|30AA|V
30AAC|30AA|V
30ACA|30AA|Q
30ACB|30AA|V
30ADA|30AA|S
30ADB|30AA|V
30ADC|30AA|V
30AKA|30AA|S
30AKC|30AA|S
30AKD|30AA|V
30AMA|30AA|S
30AXA|30AA|S
30AXB|30AA|V
30AYA|30AA|S
30AYB|30AA|R
30AYC|30AA|S
30AYD|30AA|R
30AYE|30AA|S
30AYF|30AA|S
30AYG|30AA|R
30AYH|30AA|R
30AYJ|30AA|S
30AYK|30AA|S
30AYL|30AA|S
30AYM|30AA|S
30AYN|30AA|S
30AYP|30AA|S
30AZ0|30AA|S
30AZ1|30AA|S
30AZ2|30AA|S
30AUD|30AA|S
30AUE|30AA|S
30ASA|30AA|S
30AJA|30AA|T
30AQB|30AA|R
30AD1|30AC|V
30AD2|30AC|S
30AWA|30AW|S
30AWB|30AW|S
30AWC|30AW|S
30AWE|30AW|S
30AWF|30AW|S
30AWG|30AW|S
30AWH|30AW|R
30AWJ|30AW|R
30AWK|30AW|R
30AWL|30AW|R
30AAE|30AW|V
30ACC|30AW|V
30ADE|30AW|V
30AXC|30AW|S
30ADF|30AW|S
30AWM|30AW|S
30AWN|30AW|S
30AAF|30AW|Q
30ACD|30AW|Q
30AWP|30AW|S
30AWQ|30AW|R
30AWR|30AW|R
30AU0|30AW|S
30AU1|30AW|S
30AJ2|30AW|T
30AJ3|30AW|T
30AZ3|30AW|S
30AZ4|30AW|S
30AZ5|30AW|S
30AS0|30AW|S
30AQ0|30AW|R
30AYR|30AX|R
30AYS|30AX|R
30AYT|30AX|R
30AM0|30AY|S
30AJ0|30AY|T
30AJ1|30AY|T
30ATC|30AY|S
30ATD|30AY|S
30ATE|30AY|S
30AUG|30AY|S
30AUH|30AY|S
30ASB|30AY|S
36WJ0|36WA|T1
36WU0|36WA|S1
36WN0|36WA|S1
36WQ0|36WA|R1
36WQ1|36WA|R1
36WA0|36WA|Q1
36WC0|36WA|Q1
36WM0|36WA|S1
36WP0|36WA|S1
36WF0|36WA|S1
36WJ1|36WY|T1
36WU1|36WY|S1
36WN1|36WY|S1
36WQ2|36WY|R1
36WQ3|36WY|R1
36WA1|36WY|Q1
36WC1|36WY|Q1
36WM1|36WY|S1
36WP1|36WY|S1
36WF1|36WY|S1
36WZ1|36WY|S1
36WS1|36WY|S1
3BHA0|3BHA|Q1
3BHC0|3BHA|Q1
3BHX0|3BHA|Q1
3BHA1|3BHX|U2
3BHA2|3BHX|Q1
3BHC1|3BHX|U2
3BHC2|3BHX|Q1
3BHX1|3BHX|Q1
3BMA0|3BMA|W2
3BMA1|3BMA|W2
3BMA2|3BMA|Q
3BMC0|3BMA|W2
3BMC1|3BMA|Q
3BMC2|3BMA|W2
3BWJ0|3BWT|T1
3BWZ1|3BWT|S1
3BWU0|3BWT|S1
3BWZ0|3BWT|S1
3BWZ2|3BWT|S1
3BWQ0|3BWT|R1
3BWQ1|3BWT|R1
3BWE0|3BWT|R1
3BWU1|3BWT|S1
3BMA3|3BWZ|W2
3BMC3|3BWZ|W2
3V0Q0|3V0W|U1
3V0J0|3V0W|T2
3V0J2|3V0W|T1
3V0Q1|3V0W|U1
3V0Q2|3V0W|U1
3V0Q5|3V0W|U1
3V0Q3|3V0W|R1
3V0Q6|3V0W|R1
3V0Y2|3V0W|S1
3V0Y5|3V0W|S1
3V0Y3|3V0W|R1
3V0Y6|3V0W|R1
3V0Y4|3V0W|R1
3V0Y0|3V0W|R1
3V0Y7|3V0W|R1
3V0Y1|3V0W|R1
3V0M0|3V0W|U1
3V0M1|3V0W|S1
3V0F0|3V0W|S1
3V0J3|3V0W|T1
3V0Q7|3V0W|R1
3V0Q8|3V0W|R1
3V0F1|3V0W|S1
T20Y6|T20T|R1
T20Y7|T20T|R1
T20Y8|T20T|R1
T20M6|T20T|S1
T20A0|T20W|Q1
T20A1|T20W|Q1
T20A2|T20W|Q1
T20C0|T20W|Q1
T20C1|T20W|Q1
T20C2|T20W|Q1
T20J0|T20W|T2
T20J2|T20W|T1
T20J3|T20W|T1
T20J4|T20W|T1
T20M0|T20W|U1
T20M1|T20W|U1
T20M2|T20W|U1
T20M3|T20W|U1
T20P3|T20W|U1
T20P4|T20W|S1
T20P5|T20W|S1
T20Z0|T20W|U1
T20Z1|T20W|U1
T20Z2|T20W|U1
T20Z3|T20W|S1
T20Q1|T20W|R1
T20Q2|T20W|R1
T20M5|T20W|S1
T20F0|T20W|S1
T20U0|T20W|S1
T20U1|T20W|S1
T20Y0|T20W|S1
T20Y1|T20W|S1
T20Y2|T20W|S1
T20Y3|T20W|R1
T20Y4|T20W|R1
T20Y5|T20W|R1
T60A1|T60T|Q1
T60A0|T60T|U2
T60C1|T60T|Q1
T60C0|T60T|U2
T60J1|T60T|T1
T60J0|T60T|T2
T60Y1|T60T|R1
T60Y2|T60T|R1
T60F0|T60T|S1
T90A0|T90X|W2
T90A1|T90X|W2
T90A2|T90X|W2
T90A3|T90X|Q
T90C0|T90X|W2
T90C1|T90X|W2
T90C2|T90X|W2
T90C3|T90X|Q
T90X0|T90X|S2
T90K0|T90X|S2
T90D0|T90X|S2
T90D1|T90X|S2
T91A0|T90X|W2
T91K0|T90X|W3
T91K1|T90X|W3
T90Y0|T90X|R2
T90Y1|T90X|R2
T90Y2|T90X|R2
T90Y3|T90X|R2
T90Y4|T90X|R2
T90Y5|T90X|R2
T90Y6|T90X|R2
T90YA|T90X|R2
T90YB|T90X|R2
T90YC|T90X|R2
T90YD|T90X|R2
T90YE|T90X|R2
T90YF|T90X|R2
T90YG|T90X|R2
T90YH|T90X|R2
T90YJ|T90X|R2
T91Y0|T90X|R2
T91Y1|T90X|R2
T91YA|T90X|R2
T91YB|T90X|R2
T91YC|T90X|R2
TYAA5|TYAT|Q
TYAA6|TYAT|Q
TYAC3|TYAT|Q
TYAC4|TYAT|Q
TYAX2|TYAT|Q
TYAA2|TYAW|Q
TYAA3|TYAW|Q
TYAA4|TYAW|Q
TYBA1|TYAW|Q
TYAC0|TYAW|Q
TYAC1|TYAW|Q
TYAC2|TYAW|Q
TYBC1|TYAW|Q
TYAX1|TYAW|Q
TYBX0|TYAW|Q
TYAY0|TYAW|S2
TYAY1|TYAW|S2
TYBY0|TYAW|S2
T20Y6|T20T|R1
T20Y7|T20T|R1
T20Y8|T20T|R1
T20M6|T20T|S1
"""

HW_HEX = {"Q":"01", "R":"02", "S":"03", "T":"04", "X":"08", "Q1":"09", "R1":"0A", "S1":"0B", "T1":"0C", "T2":"0D", "U1":"0E", "W2":"0F", "W3":"10", "S2":"11", "U2":"12", "R2":"13"}
PLANT_HEX = {"30AA":"01", "30AC":"12", "30AW":"13", "30AX":"0D", "30AY":"08", "36WA":"07", "36WY":"14", "3BHA":"05", "3BHX":"15", "3BMA":"06", "3BWT":"0C", "3V0W":"0B", "T20W":"04", "T60T":"0E", "T90X":"0A", "TYAT":"11", "TYAW":"03","T20T":"10"}
WK_HEX = {"0":"01", "1":"02", "2":"03", "3":"04", "4":"05", "5":"06", "PP1":"07", "PP2":"08", "PP3":"09", "PP4":"0A", "PP5":"0B", "AP":"0C", "AP2":"0D", "MP":"0E"}
VARIANTS = {}
for _row in VARIANT_ROWS.strip().splitlines():
    _code, _plant, _hw = _row.strip().split("|")
    VARIANTS[_code] = {"plant": _plant, "hw": _hw}


def find_adb():
    """Find adb.exe from PATH, Android SDK environment variables, or common installs."""
    candidates = [shutil.which("adb"), shutil.which("adb.exe")]
    for env_name in ("ANDROID_SDK_ROOT", "ANDROID_HOME"):
        sdk_root = os.environ.get(env_name, "").strip().strip('"')
        if sdk_root:
            candidates.append(str(Path(sdk_root) / "platform-tools" / "adb.exe"))
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        candidates.append(str(Path(local_app_data) / "Android" / "Sdk" / "platform-tools" / "adb.exe"))
    candidates.extend([
        r"C:\Android\platform-tools\adb.exe",
        r"C:\android-sdk\platform-tools\adb.exe",
    ])
    for candidate in candidates:
        if candidate and Path(candidate).expanduser().is_file():
            return str(Path(candidate).expanduser().resolve())
    return ""


def resolve_adb(path=""):
    """Resolve a saved/manual ADB path; tolerate quotes, adb on PATH, or SDK folder."""
    value = os.path.expandvars(str(path or "").strip().strip('"').strip("'"))
    if value:
        candidate = Path(value).expanduser()
        if candidate.is_dir():
            executables = ("adb.exe", "adb") if os.name == "nt" else ("adb", "adb.exe")
            candidate = next((candidate / name for name in executables if (candidate / name).is_file()), candidate / executables[0])
        if candidate.is_file():
            return str(candidate.resolve())
        located = shutil.which(value)
        if located and Path(located).is_file():
            return str(Path(located).resolve())
    return find_adb()


class VariantTool:
    def __init__(self, root):
        self.root = root
        self.busy = False
        self.monitor_running = False
        self.ui_queue = queue.Queue()
        self.devices = []
        self.recording_process = None
        self.recording_path = None
        self.recording_device = None
        self.config = self.load_config()
        configured_adb = self.config.get("adb_path", "")
        self.adb_path = tk.StringVar(value=resolve_adb(configured_adb))
        self.variant = tk.StringVar()
        self.hw_hex = tk.StringVar()
        self.plant_hex = tk.StringVar()
        self.wk = tk.StringVar(value="PP1")  # Preserves supplied 010107 example.
        self.status_text = tk.StringVar(value="Checking ADB...")
        self.message = tk.StringVar(value="Ready")
        self.build_ui()
        self.root.after(100, self._drain_ui_queue)
        self.root.after(250, self.start_monitor)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _drain_ui_queue(self):
        """Run worker callbacks on Tk's main thread; Tk is not thread-safe."""
        try:
            while True:
                callback = self.ui_queue.get_nowait()
                callback()
        except queue.Empty:
            pass
        except tk.TclError:
            return
        try:
            self.root.after(100, self._drain_ui_queue)
        except tk.TclError:
            pass

    def post_to_ui(self, callback):
        self.ui_queue.put(callback)

    def load_config(self):
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def save_config(self):
        self.config["adb_path"] = self.adb_path.get().strip()
        try:
            CONFIG_FILE.write_text(json.dumps(self.config, indent=2), encoding="utf-8")
            self.message.set(f"ADB path saved in {CONFIG_FILE.name}")
        except OSError as exc:
            messagebox.showerror("Configuration Error", f"Could not save configuration:\n{exc}")

    def build_ui(self):
        self.root.title("ADB Variant Change & Log Collection Tool")
        # Fit the initial window within the usable screen area; the form itself
        # can scroll vertically on smaller laptop displays.
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        window_w = min(960, max(720, screen_w - 80))
        window_h = min(700, max(480, screen_h - 100))
        self.root.geometry(f"{window_w}x{window_h}")
        self.root.minsize(640, 440)

        shell = ttk.Frame(self.root)
        shell.pack(fill="both", expand=True)
        canvas = tk.Canvas(shell, highlightthickness=0)
        scrollbar = ttk.Scrollbar(shell, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        main = ttk.Frame(canvas, padding=8)
        content_window = canvas.create_window((0, 0), window=main, anchor="nw")
        main.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(content_window, width=event.width))

        # Support mouse-wheel scrolling on Windows/macOS and Linux.
        def scroll_content(event):
            if getattr(event, "num", None) == 4:
                canvas.yview_scroll(-3, "units")
            elif getattr(event, "num", None) == 5:
                canvas.yview_scroll(3, "units")
            elif getattr(event, "delta", 0):
                canvas.yview_scroll(-int(event.delta / 120), "units")
            return "break"

        canvas.bind_all("<MouseWheel>", scroll_content)
        canvas.bind_all("<Button-4>", scroll_content)
        canvas.bind_all("<Button-5>", scroll_content)

        header = ttk.LabelFrame(main, text="ADB Connection", padding=8)
        header.pack(fill="x", pady=(0, 6))
        self.lamp = tk.Canvas(header, width=30, height=30, highlightthickness=0)
        self.lamp.grid(row=0, column=0, rowspan=2, padx=(0, 8))
        self.lamp_dot = self.lamp.create_oval(5, 5, 25, 25, fill="#888888", outline="#555555")
        ttk.Label(header, textvariable=self.status_text, font=("Segoe UI", 11, "bold")).grid(row=0, column=1, sticky="w")
        ttk.Button(header, text="Refresh Now", command=self.refresh_devices).grid(row=0, column=2, padx=8)
        ttk.Label(header, text="ADB executable:").grid(row=1, column=1, sticky="w", pady=(6, 0))
        pathrow = ttk.Frame(header)
        pathrow.grid(row=1, column=2, sticky="ew", pady=(6, 0))
        header.columnconfigure(2, weight=1)
        self.path_entry = ttk.Entry(pathrow, textvariable=self.adb_path, width=55)
        self.path_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(pathrow, text="Browse…", command=self.browse_adb).pack(side="left", padx=(6, 0))
        ttk.Button(pathrow, text="Save Path", command=self.save_config).pack(side="left", padx=(6, 0))
        self.device_label = ttk.Label(header, text="Devices: none")
        self.device_label.grid(row=2, column=1, columnspan=2, sticky="w", pady=(7, 0))

        variant_frame = ttk.LabelFrame(main, text="Vehicle Variant Management", padding=8)
        variant_frame.pack(fill="x", pady=(0, 6))
        ttk.Label(variant_frame, text="Vehicle Variant Code:").grid(row=0, column=0, sticky="w")
        variant_entry = ttk.Entry(variant_frame, textvariable=self.variant, width=20)
        variant_entry.grid(row=0, column=1, sticky="w", padx=6)
        variant_entry.bind("<KeyRelease>", self.on_variant_edit)
        ttk.Button(variant_frame, text="Generate Variant Command", command=self.generate_commands).grid(row=0, column=2, padx=6)
        ttk.Label(variant_frame, text="WK:").grid(row=0, column=3, padx=(12, 2))
        ttk.Combobox(variant_frame, textvariable=self.wk, values=list(WK_HEX), width=7, state="readonly").grid(row=0, column=4)
        ttk.Label(variant_frame, text="HW [AA] hex:").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(variant_frame, textvariable=self.hw_hex, width=10).grid(row=1, column=1, sticky="w", padx=6, pady=(8, 0))
        ttk.Label(variant_frame, text="Plant [BB] hex:").grid(row=1, column=2, sticky="e", pady=(8, 0))
        ttk.Entry(variant_frame, textvariable=self.plant_hex, width=10).grid(row=1, column=3, sticky="w", padx=6, pady=(8, 0))
        ttk.Label(variant_frame, text="Overrides are only needed where the supplied tables lack a hex code (e.g. V or 3BWZ).", foreground="#555555").grid(row=2, column=0, columnspan=5, sticky="w", pady=(6, 0))
        self.commands = tk.Text(variant_frame, height=3, wrap="none", font=("Consolas", 9))
        self.commands.grid(row=3, column=0, columnspan=5, sticky="ew", pady=(8, 6))
        variant_frame.columnconfigure(4, weight=1)
        actions = ttk.Frame(variant_frame)
        actions.grid(row=4, column=0, columnspan=5, sticky="w")
        ttk.Button(actions, text="Run Variant Change (then reboot)", command=self.run_variant).pack(side="left")
        ttk.Label(actions, text="Writes variant + HW variation, then sends adb reboot on success.", foreground="#555555").pack(side="left", padx=10)

        actions_frame = ttk.LabelFrame(main, text="ADB Actions", padding=6)
        actions_frame.pack(fill="x", pady=(0, 6))
        buttons = [
            ("ADB Devices", self.refresh_devices), ("Reboot Device", self.reboot_device),
            ("Collect Logs", self.collect_logs), ("Take Screenshot", self.screenshot),
            ("Pull Tombstones", self.pull_tombstones), ("Bugreport", self.bugreport),
            ("Verify HW", self.verify_hw), ("Clear Logcat", self.clear_logcat),
            ("Start Video Recording", self.start_video_recording),
            ("Stop Video Recording", self.stop_video_recording),
        ]
        for i, (label, command) in enumerate(buttons):
            ttk.Button(actions_frame, text=label, command=command).grid(row=i // 4, column=i % 4, padx=4, pady=3, sticky="ew")
            actions_frame.columnconfigure(i % 4, weight=1)

        out_frame = ttk.LabelFrame(main, text="Command Output / Status", padding=6)
        out_frame.pack(fill="both", expand=True, pady=(0, 6))
        self.output = tk.Text(out_frame, height=5, wrap="word", font=("Consolas", 9))
        self.output.pack(fill="both", expand=True)
        history_frame = ttk.LabelFrame(main, text="Command History", padding=6)
        history_frame.pack(fill="both", expand=True)
        cols = ("time", "command", "result")
        self.history = ttk.Treeview(history_frame, columns=cols, show="headings", height=4)
        self.history.heading("time", text="Time")
        self.history.heading("command", text="Command")
        self.history.heading("result", text="Result")
        self.history.column("time", width=80, stretch=False)
        self.history.column("command", width=560)
        self.history.column("result", width=200)
        self.history.pack(fill="both", expand=True)
        ttk.Label(main, textvariable=self.message, anchor="w").pack(fill="x", pady=(6, 0))

    def browse_adb(self):
        path = filedialog.askopenfilename(
            title="Select adb.exe from Android SDK platform-tools",
            filetypes=[("ADB executable (adb.exe)", "adb.exe"), ("Executable files", "*.exe"), ("All files", "*.*")],
        )
        if path:
            self.adb_path.set(path)
            self.save_config()
            self.refresh_devices()

    def get_adb(self):
        entered = self.adb_path.get().strip()
        adb = resolve_adb(entered)
        if adb:
            if adb != entered:
                self.adb_path.set(adb)
                self.config["adb_path"] = adb
                try:
                    CONFIG_FILE.write_text(json.dumps(self.config, indent=2), encoding="utf-8")
                except OSError:
                    pass
            return adb
        if not entered:
            raise FileNotFoundError(
                "ADB Path Not Configured. Click Browse and select adb.exe in the Android SDK\\platform-tools folder."
            )
        raise FileNotFoundError(
            f"ADB executable not found: {entered}\n\n"
            "Select the actual adb.exe file (not the platform-tools folder). Typical location:\n"
            r"C:\Users\<your-name>\AppData\Local\Android\Sdk\platform-tools\adb.exe"
        )

    def on_variant_edit(self, _event=None):
        code = self.variant.get().strip().upper()
        self.variant.set(code)
        row = VARIANTS.get(code)
        if row:
            self.hw_hex.set(HW_HEX.get(row["hw"], ""))
            self.plant_hex.set(PLANT_HEX.get(row["plant"], ""))

    def generate_commands(self):
        code = self.variant.get().strip().upper()
        self.variant.set(code)
        row = VARIANTS.get(code)
        if not re.fullmatch(r"[A-Z0-9]{5}", code):
            messagebox.showerror("Invalid Variant Code", "Enter a five-character vehicle variant code (letters and digits).")
            self.message.set("Invalid Variant Code")
            return
        aa, bb = self.hw_hex.get().strip().upper(), self.plant_hex.get().strip().upper()
        if not re.fullmatch(r"[0-9A-F]{2}", aa) or not re.fullmatch(r"[0-9A-F]{2}", bb):
            mapping = f"Mapped HW={row['hw']} / plant={row['plant']}. " if row else "Code is not in the built-in mapping. "
            messagebox.showerror("Hex Mapping Required", mapping + "Enter valid two-digit hex values for HW [AA] and plant/model [BB].")
            self.message.set("HW and plant hex values are required")
            return
        wk_label = self.wk.get().strip().upper()
        if wk_label not in WK_HEX:
            messagebox.showerror("Invalid WK", "Choose a WK value from the list.")
            return
        variation = aa + bb + WK_HEX[wk_label]
        lines = [
            f'{self.adb_path.get().strip() or "adb"} shell setprop vendor.apn.sys.set.variant.code "{code}"',
            f"{self.adb_path.get().strip() or 'adb'} shell setprop vendor.apn.sys.set.hw.variation {variation}",
        ]
        self.commands.delete("1.0", "end")
        self.commands.insert("1.0", "\n".join(lines))
        mapping_desc = f"HW={row['hw']} / plant={row['plant']}" if row else "manual hex mapping"
        self.message.set(f"Commands generated for {code}: {mapping_desc}; AA={aa}, BB={bb}, WK={wk_label} ({WK_HEX[wk_label]})")

    def _command(self, args, timeout=40):
        return subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def _base_adb(self):
        adb = self.get_adb()
        return adb

    def _set_status(self, connected, text):
        self.lamp.itemconfigure(self.lamp_dot, fill="#19a34a" if connected else "#d62828")
        self.status_text.set(text)

    def start_monitor(self):
        self.refresh_devices(silent=True)

    def refresh_devices(self, silent=False):
        if self.monitor_running:
            return
        self.monitor_running = True
        entered_adb = self.adb_path.get().strip()
        adb_text = resolve_adb(entered_adb)
        if adb_text:
            self.adb_path.set(adb_text)
        def worker():
            found, message = [], ""
            try:
                if not adb_text:
                    if not entered_adb:
                        raise FileNotFoundError(
                            "ADB Path Not Configured. Click Browse and select adb.exe in the Android SDK\\platform-tools folder."
                        )
                    raise FileNotFoundError(f"ADB executable not found: {entered_adb}")
                cp = self._command([adb_text, "devices"], timeout=12)
                message = (cp.stdout or "") + (cp.stderr or "")
                if cp.returncode == 0:
                    for line in cp.stdout.splitlines()[1:]:
                        parts = line.strip().split()
                        if len(parts) >= 2 and parts[1] == "device":
                            found.append(parts[0])
            except Exception as exc:
                message = str(exc)
            self.post_to_ui(lambda: self._devices_result(found, message, silent))
        threading.Thread(target=worker, daemon=True).start()

    def _devices_result(self, found, detail, silent):
        self.monitor_running = False
        self.devices = found
        if found:
            self._set_status(True, f"Connected — {len(found)} ADB device(s)")
            self.device_label.configure(text="Devices: " + ", ".join(found))
        else:
            if "ADB Path Not Configured" in detail:
                status = "ADB Path Not Configured — select adb.exe"
            elif "ADB executable not found" in detail:
                status = "ADB executable not found — check the path"
            else:
                status = "Disconnected — no ADB device detected"
            self._set_status(False, status)
            self.device_label.configure(text="Devices: none")
        if not silent:
            result = "Success" if found else "No device detected" if not detail.strip() else "Failed — " + detail.strip().splitlines()[-1]
            self.add_history("adb devices", result)
            self.write_output(detail.strip() or result)
        self.root.after(5000, self.start_monitor)

    def add_history(self, command, result):
        self.history.insert("", "end", values=(datetime.now().strftime("%H:%M:%S"), command, result))
        kids = self.history.get_children()
        if len(kids) > 300:
            self.history.delete(kids[0])
        self.history.yview_moveto(1)

    def write_output(self, text):
        self.output.insert("end", (text or "(no output)").rstrip() + "\n\n")
        self.output.see("end")

    def ensure_connected(self):
        if not self.devices:
            messagebox.showerror("No ADB Device Detected", "No ADB Device Detected\nPlease Connect Device")
            self.message.set("No ADB Device Detected — Please Connect Device")
            return False
        return True

    def run_variant(self):
        code = self.variant.get().strip().upper()
        row = VARIANTS.get(code)
        if not re.fullmatch(r"[A-Z0-9]{5}", code):
            messagebox.showerror("Invalid Variant Code", "Enter a five-character vehicle variant code (letters and digits).")
            self.message.set("Invalid Variant Code")
            return
        self.generate_commands()
        aa, bb, wk_label = self.hw_hex.get().strip().upper(), self.plant_hex.get().strip().upper(), self.wk.get().strip().upper()
        if not (re.fullmatch(r"[0-9A-F]{2}", aa) and re.fullmatch(r"[0-9A-F]{2}", bb) and wk_label in WK_HEX):
            return
        if not self.ensure_connected() or self.busy:
            return
        try:
            adb = self._base_adb()
        except Exception as exc:
            messagebox.showerror("ADB Path Missing", str(exc))
            self.message.set("ADB Path Not Configured")
            return
        self.busy = True
        self.message.set("Changing Variant...")
        args1 = [adb, "shell", "setprop", "vendor.apn.sys.set.variant.code", code]
        args2 = [adb, "shell", "setprop", "vendor.apn.sys.set.hw.variation", aa + bb + WK_HEX[wk_label]]
        def worker():
            results, ok = [], True
            for args in (args1, args2):
                try:
                    cp = self._command(args, timeout=30)
                    output = (cp.stdout + cp.stderr).strip()
                    results.append((args, cp.returncode, output))
                    if cp.returncode != 0:
                        ok = False
                        break
                except Exception as exc:
                    results.append((args, 1, str(exc)))
                    ok = False
                    break
            reboot_result = None
            if ok:
                self.post_to_ui(lambda: self.message.set("Variant Applied Successfully... Waiting 3 seconds before reboot..."))
                time.sleep(3)
                self.post_to_ui(lambda: self.message.set("Rebooting Device..."))
                args = [adb, "reboot"]
                try:
                    cp = self._command(args, timeout=30)
                    reboot_result = (args, cp.returncode, (cp.stdout + cp.stderr).strip())
                except Exception as exc:
                    reboot_result = (args, 1, str(exc))
            self.post_to_ui(lambda: self._variant_done(code, results, reboot_result))
        threading.Thread(target=worker, daemon=True).start()

    def _variant_done(self, code, results, reboot_result):
        self.busy = False
        succeeded = all(item[1] == 0 for item in results)
        for args, rc, out in results:
            cmd = " ".join(args[1:])
            self.add_history(cmd, "Success" if rc == 0 else "Failure")
            self.write_output(f"$ {' '.join(args)}\n{out or ('Exit code: ' + str(rc))}")
        if reboot_result:
            args, rc, out = reboot_result
            self.add_history("adb reboot", "Success" if rc == 0 else "Failure")
            self.write_output(f"$ {' '.join(args)}\n{out or ('Exit code: ' + str(rc))}")
            succeeded = succeeded and rc == 0
        if succeeded:
            self.message.set("Device Reboot Command Sent... Variant change complete.")
            self.write_output("Variant Applied Successfully... Rebooting Device... Device Reboot Command Sent...")
        else:
            self.message.set("Variant change or reboot failed — see command output.")

    def do_async(self, label, args, on_success=None, timeout=120, output_file=None):
        if self.busy:
            messagebox.showwarning("Busy", "Another ADB operation is in progress.")
            return
        if not self.ensure_connected():
            return
        try:
            adb = self._base_adb()
        except Exception as exc:
            messagebox.showerror("ADB Path Missing", str(exc))
            self.message.set("ADB Path Not Configured")
            return
        full = [adb] + args
        self.busy = True
        self.message.set(label + "...")
        def worker():
            try:
                if output_file:
                    with open(output_file, "wb") as f:
                        cp = subprocess.run(full, stdout=f, stderr=subprocess.PIPE, timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    err = cp.stderr.decode(errors="replace") if cp.stderr else ""
                    result = (cp.returncode, err)
                else:
                    cp = self._command(full, timeout=timeout)
                    result = (cp.returncode, (cp.stdout + cp.stderr).strip())
            except Exception as exc:
                result = (1, str(exc))
            self.post_to_ui(lambda: self._action_done(label, full, result, on_success, output_file))
        threading.Thread(target=worker, daemon=True).start()

    def _action_done(self, label, full, result, on_success, output_file):
        self.busy = False
        rc, out = result
        success = rc == 0
        self.add_history(" ".join(full[1:]), "Success" if success else "Failure")
        self.write_output(f"$ {' '.join(full)}\n{out or ('Exit code: ' + str(rc))}")
        if success and on_success:
            self.message.set(f"{label} complete: {on_success}")
            self.write_output(f"Saved: {on_success}")
        else:
            self.message.set(f"{label}: {'Success' if success else 'Failed'}")

    def verify_hw(self):
        """Run only the HW variation getprop command and display its output."""
        if self.busy:
            messagebox.showwarning("Busy", "Another ADB operation is in progress.")
            return
        if not self.ensure_connected():
            return
        try:
            adb = self._base_adb()
        except Exception as exc:
            messagebox.showerror("ADB Path Missing", str(exc))
            self.message.set("ADB Path Not Configured")
            return

        args = [adb, "shell", "getprop", "vendor.apn.sys.get.hw.variation"]
        self.message.set("Reading HW variation...")

        def worker():
            try:
                cp = self._command(args, timeout=30)
                result = (cp.returncode, (cp.stdout + cp.stderr).strip())
            except Exception as exc:
                result = (1, str(exc))
            self.post_to_ui(lambda: self._verify_hw_done(args, result))

        threading.Thread(target=worker, daemon=True).start()

    def _verify_hw_done(self, args, result):
        rc, output = result
        success = rc == 0
        display = output if output else ("(empty value)" if success else "(no output)")
        self.add_history(" ".join(args[1:]), "Success" if success else "Failure")
        self.write_output(f"$ {' '.join(args)}\n{display}")
        self.message.set(
            f"HW variation: {display}" if success
            else "HW variation check failed"
        )

    def start_video_recording(self):
        """Launch scrcpy recording from the currently connected ADB device."""
        if not self.ensure_connected():
            return
        if self.recording_process is not None and self.recording_process.poll() is None:
            messagebox.showinfo("Recording Active", f"Video recording is already running:\n{self.recording_path}")
            return

        try:
            adb = Path(self._base_adb())
        except Exception as exc:
            messagebox.showerror("ADB Path Missing", str(exc))
            self.message.set("ADB Path Not Configured")
            return

        # Windows searches PATH for dependent DLLs when loading scrcpy.exe. The
        # executable may be beside adb.exe while its FFmpeg DLLs are in a
        # scrcpy subfolder or another directory already on PATH.
        scrcpy = adb.parent / "scrcpy.exe"
        if not scrcpy.is_file():
            messagebox.showerror(
                "scrcpy.exe Not Found",
                f"scrcpy.exe was not found in the ADB folder:\n{scrcpy}",
            )
            self.message.set("scrcpy.exe not found beside adb.exe")
            return

        # Find the reported FFmpeg DLL and add its folder to the child process PATH.
        # Usually this DLL and the other scrcpy runtime files are next to scrcpy.exe.
        dll_name = "avcodec-61.dll"
        dll_search_dirs = [scrcpy.parent, adb.parent]
        dll_search_dirs.extend(
            Path(entry.strip('"')) for entry in os.environ.get("PATH", "").split(os.pathsep)
            if entry.strip('"') and Path(entry.strip('"')).is_dir()
        )
        dll_search_dirs = list(dict.fromkeys(path.resolve() for path in dll_search_dirs if path.is_dir()))
        dll_path = next((folder / dll_name for folder in dll_search_dirs if (folder / dll_name).is_file()), None)
        if dll_path is None:
            # Also allow the common layout where the full scrcpy bundle is in
            # a child folder, while the executable was copied beside adb.exe.
            for folder in (scrcpy.parent, adb.parent):
                try:
                    dll_path = next(folder.glob(f"*/{dll_name}"), None)
                except OSError:
                    dll_path = None
                if dll_path is not None:
                    break
        if dll_path is None:
            message = (
                f"Required scrcpy file was not found: {dll_name}.\n\n"
                f"scrcpy.exe is here:\n{scrcpy}\n\n"
                "The scrcpy package is incomplete or its DLLs are in a different folder. "
                "Extract the complete Windows scrcpy release and keep avcodec-61.dll "
                "and the other scrcpy DLL/server files with scrcpy.exe. Do not download "
                "a single DLL from an unrelated source."
            )
            messagebox.showerror("scrcpy Runtime Files Missing", message)
            self.write_output(message)
            self.message.set(f"Missing {dll_name} — install the complete scrcpy package")
            return
        dll_search_dirs.append(dll_path.parent.resolve())

        suggested = datetime.now().strftime("Video_%Y%m%d_%H%M%S")
        video_name = simpledialog.askstring(
            "Video Recording", "Enter a name for the video:",
            initialvalue=suggested, parent=self.root,
        )
        if video_name is None:
            return
        video_name = video_name.strip()
        if video_name.lower().endswith(".mp4"):
            video_name = video_name[:-4]
        if (not video_name or video_name in {".", ".."}
                or re.search(r'[<>:"/\\\\|?*]', video_name)
                or video_name.endswith((" ", "."))):
            messagebox.showerror(
                "Invalid Video Name",
                "Enter a video name without path separators or Windows-invalid characters.",
            )
            return

        device = self.devices[0]
        try:
            video_dir = LOG_DIR / "Video"
            video_dir.mkdir(parents=True, exist_ok=True)
            video_path = video_dir / f"{video_name}.mp4"
            args = [str(scrcpy), "-s", device, "--record", video_path.name]
            child_env = os.environ.copy()
            search_path = [str(folder) for folder in dll_search_dirs]
            old_path = child_env.get("PATH", "")
            # De-duplicate while preserving order; prepend scrcpy's DLL folders.
            child_env["PATH"] = os.pathsep.join(search_path + ([old_path] if old_path else []))
            process = subprocess.Popen(
                args,
                cwd=str(video_dir),
                env=child_env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
            )
        except (OSError, ValueError) as exc:
            messagebox.showerror("Video Recording Error", str(exc))
            self.message.set("Could not start video recording")
            return

        self.recording_process = process
        self.recording_path = video_path
        self.recording_device = device
        self.add_history(" ".join(args), "Recording started")
        self.write_output(f"Video recording started on {device}.\nSaving to: {video_path}")
        self.message.set(f"Recording video from {device}: {video_path.name}")

    def stop_video_recording(self):
        process = self.recording_process
        if process is None or process.poll() is not None:
            self.recording_process = None
            messagebox.showinfo("No Active Recording", "There is no active video recording to stop.")
            self.message.set("No active video recording")
            return

        path = self.recording_path
        device = self.recording_device
        try:
            stop_signal = getattr(signal, "CTRL_BREAK_EVENT", None) if os.name == "nt" else signal.SIGINT
            process.send_signal(stop_signal if stop_signal is not None else signal.SIGTERM)
        except OSError as exc:
            messagebox.showerror("Stop Recording Error", str(exc))
            self.message.set("Could not stop video recording")
            return

        self.recording_process = None
        self.recording_path = None
        self.recording_device = None
        self.message.set("Stopping video recording...")

        def wait_for_exit():
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            self.post_to_ui(lambda: self._video_recording_stopped(device, path))

        threading.Thread(target=wait_for_exit, daemon=True).start()

    def _video_recording_stopped(self, device, path):
        self.add_history(f"Stop scrcpy recording ({device})", "Stopped")
        self.write_output(f"Video recording stopped.\nFile: {path}")
        self.message.set(f"Video recording stopped: {path.name if path else ''}")

    def reboot_device(self):
        self.do_async("Rebooting Device", ["reboot"])

    def collect_logs(self):
        if self.busy:
            messagebox.showwarning("Busy", "Another ADB operation is in progress.")
            return
        if not self.ensure_connected():
            return
        try:
            adb = self._base_adb()
        except Exception as exc:
            messagebox.showerror("ADB Path Missing", str(exc))
            self.message.set("ADB Path Not Configured")
            return

        suggested = datetime.now().strftime("Log_Collection_%Y%m%d_%H%M%S")
        folder_name = simpledialog.askstring(
            "Collect Logs", "Please provide a folder name to capture logs:",
            initialvalue=suggested, parent=self.root,
        )
        if folder_name is None:
            return
        folder_name = folder_name.strip()
        # Keep the collection safely inside Logs and reject path traversal/Windows-invalid names.
        if (not folder_name or folder_name in {".", ".."}
                or re.search(r'[<>:"/\\\\|?*]', folder_name)
                or folder_name.endswith((" ", "."))):
            messagebox.showerror("Invalid Folder Name", "Enter a folder name without path separators or Windows-invalid characters.")
            return

        collection_dir = LOG_DIR / folder_name
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            collection_dir.mkdir(parents=True, exist_ok=True)
            for name in ("Bugreport", "Logcat", "HS_Logs", "Maker_Logs", "MCU", "Video"):
                (collection_dir / name).mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("Log Folder Error", str(exc))
            return

        device = self.devices[0]
        self.busy = True
        self.message.set("Starting log collection...")
        threading.Thread(
            target=self._collect_logs_worker,
            args=(adb, device, collection_dir), daemon=True,
        ).start()

    def _collect_logs_worker(self, adb, device, collection_dir):
        """Run the user's batch log collection workflow without launching a shell script."""
        results = []
        def run_step(label, args, timeout=120, stdout_file=None):
            display = " ".join([Path(adb).name] + args)
            try:
                if stdout_file is not None:
                    with open(stdout_file, "wb") as stream:
                        cp = subprocess.run(
                            [adb] + args, stdout=stream, stderr=subprocess.PIPE,
                            timeout=timeout,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                        )
                    output = cp.stderr.decode(errors="replace") if cp.stderr else ""
                else:
                    cp = self._command([adb] + args, timeout=timeout)
                    output = (cp.stdout + cp.stderr).strip()
                results.append((display, cp.returncode, output, label))
                return cp.returncode == 0
            except Exception as exc:
                results.append((display, 1, str(exc), label))
                return False

        try:
            self.post_to_ui(lambda: self.message.set("Collecting bugreport..."))
            run_step("Bugreport", ["-s", device, "bugreport", str(collection_dir)], timeout=300)

            self.post_to_ui(lambda: self.message.set("Collecting logcat..."))
            run_step(
                "Logcat", ["-s", device, "logcat", "-d"], timeout=180,
                stdout_file=collection_dir / "Logcat" / "logcat.txt",
            )

            self.post_to_ui(lambda: self.message.set("Requesting broadcast log export..."))
            run_step(
                "Broadcast log export",
                ["-s", device, "shell", "am", "broadcast", "-a",
                 "com.honda.auto.action.EXPORT_LOGS", "--user", "0"],
                timeout=60,
            )

            self.post_to_ui(lambda: self.message.set("Waiting 3 seconds for logs to be stored..."))
            time.sleep(3)

            self.post_to_ui(lambda: self.message.set("Pulling device logs..."))
            run_step(
                "Pull ICB_Log", ["-s", device, "pull", "/sdcard/ICB_Log", str(collection_dir)],
                timeout=180,
            )

            self.post_to_ui(lambda: self.message.set("Organizing collected files..."))
            # Bugreport may be emitted at the collection root; move any archives
            # there into the dedicated Bugreport folder.
            for item in collection_dir.glob("bugreport*.zip"):
                destination = collection_dir / "Bugreport" / item.name
                if destination.exists():
                    destination = destination.with_name(f"{destination.stem}_{int(time.time())}{destination.suffix}")
                shutil.move(str(item), str(destination))

            icb_dir = collection_dir / "ICB_Log"
            if icb_dir.is_dir():
                for pattern, destination_name in (
                    ("hw_err_*", "HS_Logs"),
                    ("sw_err_*", "HS_Logs"),
                    ("makerLog_*", "Maker_Logs"),
                ):
                    candidates = [path for path in icb_dir.glob(pattern) if path.is_dir()]
                    if candidates:
                        newest = max(candidates, key=lambda path: path.stat().st_mtime)
                        destination = collection_dir / destination_name / newest.name
                        if destination.exists():
                            shutil.rmtree(destination) if destination.is_dir() else destination.unlink()
                        shutil.move(str(newest), str(destination))
                shutil.rmtree(icb_dir, ignore_errors=True)
        except Exception as exc:
            results.append(("Organize collected files", 1, str(exc), "Organization"))
        self.post_to_ui(lambda: self._log_collection_done(collection_dir, results))

    def _log_collection_done(self, collection_dir, results):
        self.busy = False
        all_ok = bool(results) and all(rc == 0 for _cmd, rc, _out, _label in results)
        for command, rc, output, label in results:
            self.add_history(command, "Success" if rc == 0 else "Failure")
            self.write_output(f"[{label}] {'Success' if rc == 0 else 'Failed'}: {command}\n{output or ('Exit code: ' + str(rc))}")
        self.write_output(f"Log collection folder: {collection_dir}")
        if all_ok:
            self.message.set(f"Log collection completed: {collection_dir.name}")
            messagebox.showinfo("Log Collection Complete", f"Logs saved in:\n{collection_dir}")
        else:
            self.message.set(f"Log collection completed with errors: {collection_dir.name}")
            messagebox.showwarning(
                "Log Collection Finished with Errors",
                f"Some collection steps failed. See Command Output / Status.\n\nFiles are in:\n{collection_dir}",
            )

    def screenshot(self):
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("Output Folder Error", str(exc)); return
        path = LOG_DIR / f"Screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        self.do_async("Taking Screenshot", ["exec-out", "screencap", "-p"], str(path), timeout=60, output_file=path)

    def pull_tombstones(self):
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            target = LOG_DIR / ("Tombstones_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
            target.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("Output Folder Error", str(exc)); return
        # Pull can fail on production builds if /data/tombstones is not readable.
        self.do_async("Pulling Tombstones", ["pull", "/data/tombstones", str(target)], str(target), timeout=180)

    def bugreport(self):
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("Output Folder Error", str(exc)); return
        path = LOG_DIR / f"Bugreport_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
        self.do_async("Creating Bugreport", ["bugreport", str(path)], str(path), timeout=300)

    def clear_logcat(self):
        self.do_async("Clearing Logcat", ["logcat", "-c"])

    def on_close(self):
        process = self.recording_process
        if process is not None and process.poll() is None:
            try:
                stop_signal = getattr(signal, "CTRL_BREAK_EVENT", None) if os.name == "nt" else signal.SIGINT
                process.send_signal(stop_signal if stop_signal is not None else signal.SIGTERM)
            except OSError:
                pass
        self.save_config()
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista" if "vista" in ttk.Style().theme_names() else "clam")
    except tk.TclError:
        pass
    VariantTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
