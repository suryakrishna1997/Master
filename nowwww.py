def generate_commands(self):
    code = self.variant.get().strip().upper()
    self.variant.set(code)
    if not re.fullmatch(r"[A-Z0-9]{5}", code):
        messagebox.showerror("Invalid Variant Code", "Enter a five-character vehicle variant code.")
        self.message.set("Invalid Variant Code")
        return
    row = VARIANTS.get(code)
    if not row:
        messagebox.showerror("Unknown Variant", f"{code} is not in the built-in mapping.")
        return
    aa, bb = HW_HEX.get(row["hw"], ""), PLANT_HEX.get(row["plant"], "")
    if not aa or not bb:
        messagebox.showerror("Missing Hex", f"No hex code for HW={row['hw']} / plant={row['plant']}.")
        return
    self.hw_hex.set(aa); self.plant_hex.set(bb)
    variation = aa + bb + WK_HEX[self.wk.get()]
    adb = self.adb_path.get().strip() or "adb"
    self.commands.delete("1.0", "end")
    self.commands.insert("1.0", f'{adb} shell setprop vendor.apn.sys.set.variant.code "{code}"\n'
                                f'{adb} shell setprop vendor.apn.sys.set.hw.variation {variation}')
    self.message.set(f"Commands generated for {code}: HW={row['hw']} / plant={row['plant']}, variation={variation}")





def build_ui(self):
    self.root.title("ADB Variant Change & Log Collection Tool")
    self.apply_theme()
    self.root.geometry("1000x700")
    self.root.minsize(760, 520)

    main = ttk.Frame(self.root, padding=10)
    main.pack(fill="both", expand=True)
    main.columnconfigure(0, weight=1)
    main.rowconfigure(3, weight=3)   # output grows
    main.rowconfigure(4, weight=2)   # history grows

    # --- ADB connection ---
    header = ttk.LabelFrame(main, text="ADB Connection", padding=8)
    header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
    header.columnconfigure(2, weight=1)
    self.lamp = tk.Canvas(header, width=30, height=30, highlightthickness=0, bg=self.colors["bg"])
    self.lamp.grid(row=0, column=0, rowspan=2, padx=(0, 8))
    self.lamp_dot = self.lamp.create_oval(5, 5, 25, 25, fill="#888888", outline="#555555")
    ttk.Label(header, textvariable=self.status_text, font=("Segoe UI", 11, "bold")).grid(row=0, column=1, columnspan=2, sticky="w")
    ttk.Button(header, text="Refresh Now", command=self.refresh_devices).grid(row=0, column=3, padx=(8, 0))
    ttk.Label(header, text="ADB executable:").grid(row=1, column=1, sticky="w", pady=(6, 0))
    self.path_entry = ttk.Entry(header, textvariable=self.adb_path)
    self.path_entry.grid(row=1, column=2, sticky="ew", padx=6, pady=(6, 0))
    pb = ttk.Frame(header)
    pb.grid(row=1, column=3, pady=(6, 0))
    ttk.Button(pb, text="Browse…", command=self.browse_adb).pack(side="left")
    ttk.Button(pb, text="Save Path", command=self.save_config).pack(side="left", padx=(6, 0))
    self.device_label = ttk.Label(header, text="Devices: none")
    self.device_label.grid(row=2, column=1, columnspan=3, sticky="w", pady=(7, 0))

    # --- Variant management ---
    vf = ttk.LabelFrame(main, text="Vehicle Variant Management", padding=8)
    vf.grid(row=1, column=0, sticky="ew", pady=(0, 8))
    vf.columnconfigure(1, weight=1)
    ttk.Label(vf, text="Vehicle Variant Code:").grid(row=0, column=0, sticky="w")
    ve = ttk.Entry(vf, textvariable=self.variant, width=18)
    ve.grid(row=0, column=1, sticky="w", padx=8)
    ve.bind("<KeyRelease>", self.on_variant_edit)
    ttk.Button(vf, text="Generate Variant Command", command=self.generate_commands).grid(row=0, column=2, padx=(0, 6))
    ttk.Button(vf, text="Run Variant Change", style="Run.TButton", command=self.run_variant).grid(row=0, column=3)
    self.commands = tk.Text(vf, height=3, wrap="none", font=("Consolas", 10), bg=self.colors["field"],
                            fg=self.colors["text"], relief="flat", highlightthickness=1,
                            highlightbackground="#93c5fd", highlightcolor="#3b82f6")
    self.commands.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(8, 4))
    ttk.Label(vf, text="Writes variant + HW variation, then reboots on success.", style="Muted.TLabel").grid(row=2, column=0, columnspan=4, sticky="w")

    # --- ADB actions (equal-width buttons, resize with window) ---
    af = ttk.LabelFrame(main, text="ADB Actions", padding=8)
    af.grid(row=2, column=0, sticky="ew", pady=(0, 8))
    buttons = [
        ("ADB Devices", self.refresh_devices, ""), ("Reboot Device", self.reboot_device, ""),
        ("Collect Logs", self.collect_logs, ""), ("Take Screenshot", self.screenshot, ""),
        ("Pull Tombstones", self.pull_tombstones, ""), ("Bugreport", self.bugreport, ""),
        ("Verify HW", self.verify_hw, ""), ("Clear Logcat", self.clear_logcat, ""),
        ("Start Recording", self.start_video_recording, "Run.TButton"),
        ("Stop Recording", self.stop_video_recording, "Danger.TButton"),
    ]
    cols = 5
    for c in range(cols):
        af.columnconfigure(c, weight=1, uniform="actions")
    for i, (label, cmd, style) in enumerate(buttons):
        ttk.Button(af, text=label, command=cmd, style=style or "TButton").grid(
            row=i // cols, column=i % cols, padx=4, pady=4, sticky="ew")

    # --- Output ---
    of = ttk.LabelFrame(main, text="Command Output / Status", padding=6)
    of.grid(row=3, column=0, sticky="nsew", pady=(0, 8))
    of.rowconfigure(0, weight=1); of.columnconfigure(0, weight=1)
    self.output = tk.Text(of, height=5, wrap="word", font=("Consolas", 10), bg=self.colors["field"],
                          fg=self.colors["text"], relief="flat", highlightthickness=1,
                          highlightbackground="#93c5fd", highlightcolor="#3b82f6")
    osb = ttk.Scrollbar(of, orient="vertical", command=self.output.yview)
    self.output.configure(yscrollcommand=osb.set)
    self.output.grid(row=0, column=0, sticky="nsew"); osb.grid(row=0, column=1, sticky="ns")

    # --- History ---
    hf = ttk.LabelFrame(main, text="Command History", padding=6)
    hf.grid(row=4, column=0, sticky="nsew")
    hf.rowconfigure(0, weight=1); hf.columnconfigure(0, weight=1)
    self.history = ttk.Treeview(hf, columns=("time", "command", "result"), show="headings", height=4)
    for col, text, w, stretch in (("time", "Time", 80, False), ("command", "Command", 560, True), ("result", "Result", 200, True)):
        self.history.heading(col, text=text)
        self.history.column(col, width=w, stretch=stretch)
    hsb = ttk.Scrollbar(hf, orient="vertical", command=self.history.yview)
    self.history.configure(yscrollcommand=hsb.set)
    self.history.grid(row=0, column=0, sticky="nsew"); hsb.grid(row=0, column=1, sticky="ns")

    ttk.Label(main, textvariable=self.message, anchor="w", style="Muted.TLabel").grid(row=5, column=0, sticky="ew", pady=(6, 0))




def apply_theme(self):
    BG, PANEL, ACCENT, ACCENT_H, ACCENT_D = "#dbeafe", "#eff6ff", "#3b82f6", "#2563eb", "#1d4ed8"
    TEXT, MUTED, FIELD = "#0f2a4a", "#4b6585", "#f8fbff"
    self.colors = {"bg": BG, "panel": PANEL, "field": FIELD, "text": TEXT}
    self.root.configure(bg=BG)
    s = ttk.Style(self.root)
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=TEXT, font=("Segoe UI", 10))
    s.configure("TFrame", background=BG)
    s.configure("TLabel", background=BG, foreground=TEXT)
    s.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))
    s.configure("TLabelframe", background=BG, bordercolor="#93c5fd", relief="solid", borderwidth=1)
    s.configure("TLabelframe.Label", background=BG, foreground=ACCENT_D, font=("Segoe UI", 10, "bold"))
    s.configure("TEntry", fieldbackground=FIELD, bordercolor="#93c5fd", padding=5)
    s.configure("TButton", background=ACCENT, foreground="white", borderwidth=0,
                focusthickness=0, padding=(12, 8), font=("Segoe UI", 10, "bold"), anchor="center")
    s.map("TButton",
          background=[("disabled", "#bfdbfe"), ("pressed", ACCENT_D), ("active", ACCENT_H)],
          foreground=[("disabled", "#eff6ff")])
    s.configure("Run.TButton", background="#16a34a", padding=(14, 9))
    s.map("Run.TButton", background=[("pressed", "#166534"), ("active", "#15803d")])
    s.configure("Danger.TButton", background="#ef4444")
    s.map("Danger.TButton", background=[("pressed", "#b91c1c"), ("active", "#dc2626")])
    s.configure("Treeview", background=FIELD, fieldbackground=FIELD, foreground=TEXT, rowheight=24, borderwidth=0)
    s.configure("Treeview.Heading", background=ACCENT, foreground="white", font=("Segoe UI", 10, "bold"), relief="flat")
    s.map("Treeview.Heading", background=[("active", ACCENT_H)])
    s.map("Treeview", background=[("selected", "#bfdbfe")], foreground=[("selected", TEXT)])
    s.configure("Vertical.TScrollbar", background="#93c5fd", troughcolor=PANEL, borderwidth=0)