import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Optional, Dict, Any
import customtkinter as ctk
from tkinterdnd2 import TkinterDnD, DND_FILES

from drp_toolkit.core.logger import get_logger, gui_handler
from drp_toolkit.core.engine import DRPEngine
from drp_toolkit.core.models import DRPProject, DRPClip
from drp_toolkit.core.plugin import PluginContext
from drp_toolkit.plugins.rescue import RescuePlugin
from drp_toolkit.plugins.downgrade import DowngradePlugin
from drp_toolkit.plugins.diff import DiffPlugin

logger = get_logger()

# Set up global appearance
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")  # Elegant dark-blue theme

class DRPToolkitApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)
        
        self.engine = DRPEngine()
        self.loaded_project: Optional[DRPProject] = None
        self.loaded_project_path: Optional[str] = None
        
        # Configure Window
        self.title("DaVinci Resolve DRP Toolkit")
        self.geometry("1100x750")
        self.minsize(950, 650)
        
        self._init_ui()
        
        # Register logger callback
        gui_handler.register_callback(self._on_log_received)
        logger.info("[+] DRP Toolkit UI initialized successfully.")

    def _init_ui(self):
        # Configure Grid Layout
        self.grid_rowconfigure(0, weight=1)     # Workspace area
        self.grid_rowconfigure(1, minsize=140)   # Console/Log area at the bottom (fixed size)
        self.grid_columnconfigure(0, weight=1)
        
        # --- Upper Workspace Area ---
        self.workspace_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.workspace_frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=(20, 10))
        self.workspace_frame.grid_rowconfigure(0, weight=0)  # Title/Header
        self.workspace_frame.grid_rowconfigure(1, weight=1)  # Tabview
        self.workspace_frame.grid_columnconfigure(0, weight=1)
        self.workspace_frame.grid_columnconfigure(1, weight=0)
 
        # Header Title
        self.header_label = ctk.CTkLabel(
            self.workspace_frame, 
            text="DAVINCI RESOLVE DRP TOOLKIT", 
            font=ctk.CTkFont(family="Outfit", size=24, weight="bold"),
            text_color="#3b8ed0"
        )
        self.header_label.grid(row=0, column=0, sticky="w", padx=5, pady=(0, 10))

        # Buy Me a Coffee Button
        self.btn_coffee = ctk.CTkButton(
            self.workspace_frame,
            text="☕ Buy Me a Coffee",
            width=140,
            height=30,
            fg_color="#ffdd00",
            hover_color="#ffbe00",
            text_color="#000000",
            font=ctk.CTkFont(family="Outfit", size=12, weight="bold"),
            command=self._open_coffee_link
        )
        self.btn_coffee.grid(row=0, column=1, sticky="e", padx=5, pady=(0, 10))
 
        # Tabs Setup
        self.tabview = ctk.CTkTabview(self.workspace_frame)
        self.tabview.grid(row=1, column=0, columnspan=2, sticky="nsew")
        
        self.tab_rescue = self.tabview.add("Safe-Mode Rescue")
        self.tab_diff = self.tabview.add("Project Diff")
        self.tab_downgrade = self.tabview.add("Studio-to-Free Downgrade")
        
        self._build_rescue_tab()
        self._build_diff_tab()
        self._build_downgrade_tab()

        # --- Bottom Console/Log Area ---
        self.console_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="#18181a")
        self.console_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(10, 20))
        self.console_frame.grid_rowconfigure(0, weight=0) # Title
        self.console_frame.grid_rowconfigure(1, weight=1) # Log area
        self.console_frame.grid_columnconfigure(0, weight=1)

        self.console_title = ctk.CTkLabel(
            self.console_frame, 
            text="SYSTEM CONSOLE LOGS", 
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#71717a"
        )
        self.console_title.grid(row=0, column=0, sticky="w", padx=15, pady=(8, 3))

        self.console_text = ctk.CTkTextbox(
            self.console_frame, 
            font=ctk.CTkFont(family="Consolas", size=12),
            text_color="#e4e4e7",
            fg_color="#09090b",
            state="disabled",
            border_width=1,
            border_color="#27272a"
        )
        self.console_text.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0, 15))

    # ==========================================
    # Tab 1: Safe-Mode Rescue UI
    # ==========================================
    def _build_rescue_tab(self):
        self.tab_rescue.grid_columnconfigure(0, weight=3) # File and control
        self.tab_rescue.grid_columnconfigure(1, weight=4) # Scanned Clips list
        self.tab_rescue.grid_rowconfigure(0, weight=1)
        
        # Left Panel - File picker & options
        left_panel = ctk.CTkFrame(self.tab_rescue, fg_color="transparent")
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(10, 20), pady=10)
        left_panel.grid_columnconfigure(0, weight=1)
        left_panel.grid_rowconfigure(0, weight=0) # File Frame
        left_panel.grid_rowconfigure(1, weight=0) # Options Frame
        left_panel.grid_rowconfigure(2, weight=0) # Actions Frame
        left_panel.grid_rowconfigure(3, weight=1) # Filler at the bottom
        
        # File selector block
        file_frame = ctk.CTkFrame(left_panel)
        file_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        file_frame.grid_columnconfigure(0, weight=1)
        
        self.lbl_rescue_file = ctk.CTkLabel(file_frame, text="Select Corrupted DRP File (or Drag & Drop):", font=ctk.CTkFont(weight="bold"))
        self.lbl_rescue_file.grid(row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 2))
        
        self.entry_rescue_path = ctk.CTkEntry(file_frame, placeholder_text="Path to .drp file...")
        self.entry_rescue_path.grid(row=1, column=0, sticky="ew", padx=(10, 5), pady=(0, 10))
        
        self.btn_browse_rescue = ctk.CTkButton(file_frame, text="Browse", width=80, command=self._browse_rescue_drp)
        self.btn_browse_rescue.grid(row=1, column=1, sticky="e", padx=(5, 10), pady=(0, 10))

        # Register drag-and-drop targets
        file_frame.drop_target_register(DND_FILES)
        file_frame.dnd_bind('<<Drop>>', lambda e: self._on_file_dropped(e, self.entry_rescue_path, "Selected rescue DRP (via drop)"))
        self.entry_rescue_path.drop_target_register(DND_FILES)
        self.entry_rescue_path.dnd_bind('<<Drop>>', lambda e: self._on_file_dropped(e, self.entry_rescue_path, "Selected rescue DRP (via drop)"))
        
        # Options block
        options_frame = ctk.CTkFrame(left_panel)
        options_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=10)
        options_frame.grid_columnconfigure(0, weight=1)
        
        self.lbl_options = ctk.CTkLabel(options_frame, text="Scan & Rescue Settings:", font=ctk.CTkFont(weight="bold"))
        self.lbl_options.grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))
        
        self.var_rescue_mode = tk.StringVar(value="large")
        self.rad_large = ctk.CTkRadioButton(
            options_frame, 
            text="Large Effect Blobs Mode (Recommended)", 
            value="large", 
            variable=self.var_rescue_mode,
            command=self._on_rescue_mode_changed
        )
        self.rad_large.grid(row=1, column=0, sticky="w", padx=15, pady=5)
        
        self.rad_all = ctk.CTkRadioButton(
            options_frame, 
            text="Strip All Clip Effects Mode (Clean Slate)", 
            value="all", 
            variable=self.var_rescue_mode,
            command=self._on_rescue_mode_changed
        )
        self.rad_all.grid(row=2, column=0, sticky="w", padx=15, pady=5)
        
        # Slider for Threshold
        self.threshold_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        self.threshold_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=(5, 10))
        self.threshold_frame.grid_columnconfigure(0, weight=1)
        
        self.lbl_threshold = ctk.CTkLabel(self.threshold_frame, text="Size Threshold: 100 bytes")
        self.lbl_threshold.grid(row=0, column=0, sticky="w", padx=5)
        
        self.slider_threshold = ctk.CTkSlider(
            self.threshold_frame, 
            from_=20, 
            to=1000, 
            number_of_steps=98, 
            command=self._on_threshold_slider_moved
        )
        self.slider_threshold.set(100)
        self.slider_threshold.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        
        # Action Buttons
        actions_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        actions_frame.grid(row=2, column=0, sticky="ew", padx=5, pady=10)
        actions_frame.grid_columnconfigure(0, weight=1)
        actions_frame.grid_columnconfigure(1, weight=1)
        
        self.btn_scan_rescue = ctk.CTkButton(
            actions_frame, 
            text="Scan & Analyze", 
            height=40, 
            font=ctk.CTkFont(weight="bold"),
            command=self._scan_rescue_project
        )
        self.btn_scan_rescue.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        
        self.btn_execute_rescue = ctk.CTkButton(
            actions_frame, 
            text="Apply & Save", 
            height=40, 
            fg_color="#10b981", 
            hover_color="#059669",
            text_color="#ffffff",
            font=ctk.CTkFont(weight="bold"),
            state="disabled",
            command=self._execute_rescue
        )
        self.btn_execute_rescue.grid(row=0, column=1, sticky="ew", padx=(5, 0))

        # Right Panel - Scanned clips list
        self.right_panel = ctk.CTkFrame(self.tab_rescue)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.right_panel.grid_rowconfigure(0, weight=0) # Title
        self.right_panel.grid_rowconfigure(1, weight=0) # Control bar
        self.right_panel.grid_rowconfigure(2, weight=1) # Scroll frame
        self.right_panel.grid_columnconfigure(0, weight=1)
        
        self.lbl_clips_list = ctk.CTkLabel(
            self.right_panel, 
            text="Select Clips to STRIP of Effects:", 
            font=ctk.CTkFont(weight="bold")
        )
        self.lbl_clips_list.grid(row=0, column=0, sticky="w", padx=15, pady=(15, 5))
        
        # Select All / Deselect All control bar
        self.control_bar = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        self.control_bar.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 5))
        self.control_bar.grid_columnconfigure(0, weight=0)
        self.control_bar.grid_columnconfigure(1, weight=0)
        
        self.btn_select_all = ctk.CTkButton(
            self.control_bar, 
            text="Select All", 
            width=90, 
            height=26, 
            font=ctk.CTkFont(size=11),
            state="disabled",
            command=self._select_all_clips
        )
        self.btn_select_all.grid(row=0, column=0, padx=(0, 10))
        
        self.btn_deselect_all = ctk.CTkButton(
            self.control_bar, 
            text="Deselect All", 
            width=100, 
            height=26, 
            font=ctk.CTkFont(size=11),
            state="disabled",
            command=self._deselect_all_clips
        )
        self.btn_deselect_all.grid(row=0, column=1)
        
        # Scrollable container for clips list
        self.clips_container = ctk.CTkScrollableFrame(self.right_panel, fg_color="#121214")
        self.clips_container.grid(row=2, column=0, sticky="nsew", padx=15, pady=(0, 15))
        
        # Placeholder label inside container
        self.clips_placeholder = ctk.CTkLabel(
            self.clips_container, 
            text="Select a DRP file and click 'Scan' to populate.",
            text_color="#52525b"
        )
        self.clips_placeholder.pack(expand=True, pady=100)
        
        self.clip_checkboxes: Dict[str, ctk.CTkCheckBox] = {}

    # ==========================================
    # Tab 2: Project Diff UI
    # ==========================================
    def _build_diff_tab(self):
        self.tab_diff.grid_columnconfigure(0, weight=1)
        self.tab_diff.grid_rowconfigure(0, weight=0) # inputs
        self.tab_diff.grid_rowconfigure(1, weight=1) # results
        
        # Inputs panel
        inputs_frame = ctk.CTkFrame(self.tab_diff, fg_color="transparent")
        inputs_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        inputs_frame.grid_columnconfigure(0, weight=1)
        inputs_frame.grid_columnconfigure(1, weight=1)
        inputs_frame.grid_columnconfigure(2, weight=0)
        
        # Base DRP (A)
        base_frame = ctk.CTkFrame(inputs_frame)
        base_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        base_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(base_frame, text="Base DRP File (Project A) (or Drop):", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 2))
        self.entry_diff_a = ctk.CTkEntry(base_frame, placeholder_text="Path to base DRP...")
        self.entry_diff_a.grid(row=1, column=0, sticky="ew", padx=(10, 5), pady=(0, 10))
        ctk.CTkButton(base_frame, text="Browse", width=80, command=lambda: self._browse_diff_file("A")).grid(row=1, column=1, sticky="e", padx=(5, 10), pady=(0, 10))
        
        # Register DND for A
        base_frame.drop_target_register(DND_FILES)
        base_frame.dnd_bind('<<Drop>>', lambda e: self._on_file_dropped(e, self.entry_diff_a, "Selected Base DRP (A) (via drop)"))
        self.entry_diff_a.drop_target_register(DND_FILES)
        self.entry_diff_a.dnd_bind('<<Drop>>', lambda e: self._on_file_dropped(e, self.entry_diff_a, "Selected Base DRP (A) (via drop)"))

        # Comparison DRP (B)
        comp_frame = ctk.CTkFrame(inputs_frame)
        comp_frame.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        comp_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(comp_frame, text="Comparison DRP File (Project B) (or Drop):", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 2))
        self.entry_diff_b = ctk.CTkEntry(comp_frame, placeholder_text="Path to comp DRP...")
        self.entry_diff_b.grid(row=1, column=0, sticky="ew", padx=(10, 5), pady=(0, 10))
        ctk.CTkButton(comp_frame, text="Browse", width=80, command=lambda: self._browse_diff_file("B")).grid(row=1, column=1, sticky="e", padx=(5, 10), pady=(0, 10))
        
        # Register DND for B
        comp_frame.drop_target_register(DND_FILES)
        comp_frame.dnd_bind('<<Drop>>', lambda e: self._on_file_dropped(e, self.entry_diff_b, "Selected Comp DRP (B) (via drop)"))
        self.entry_diff_b.drop_target_register(DND_FILES)
        self.entry_diff_b.dnd_bind('<<Drop>>', lambda e: self._on_file_dropped(e, self.entry_diff_b, "Selected Comp DRP (B) (via drop)"))
        
        # Compare action
        self.btn_compare = ctk.CTkButton(
            inputs_frame, 
            text="Compare Projects", 
            height=40, 
            width=150, 
            font=ctk.CTkFont(weight="bold"),
            command=self._compare_projects
        )
        self.btn_compare.grid(row=0, column=2, padx=10, pady=5, sticky="s")
        
        # Results panel
        results_frame = ctk.CTkFrame(self.tab_diff)
        results_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        results_frame.grid_columnconfigure(0, weight=1)
        results_frame.grid_rowconfigure(0, weight=0) # Title
        results_frame.grid_rowconfigure(1, weight=1) # Text area
        
        ctk.CTkLabel(results_frame, text="Comparison Results:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, sticky="w", padx=15, pady=(10, 5))
        
        self.txt_diff_results = ctk.CTkTextbox(
            results_frame, 
            font=ctk.CTkFont(family="Consolas", size=12),
            state="disabled",
            fg_color="#121214"
        )
        self.txt_diff_results.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0, 15))

    # ==========================================
    # Tab 3: Downgrade UI
    # ==========================================
    def _build_downgrade_tab(self):
        self.tab_downgrade.grid_columnconfigure(0, weight=1)
        self.tab_downgrade.grid_rowconfigure(0, weight=1)
        
        frame = ctk.CTkFrame(self.tab_downgrade, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew", padx=50, pady=50)
        frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            frame, 
            text="Studio-to-Free Project Downgrader", 
            font=ctk.CTkFont(family="Outfit", size=20, weight="bold")
        ).grid(row=0, column=0, pady=10)
        
        # File box
        f_box = ctk.CTkFrame(frame)
        f_box.grid(row=1, column=0, sticky="ew", padx=100, pady=10)
        f_box.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(f_box, text="Studio DRP File to Downgrade (or Drop):", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, sticky="w", padx=15, pady=(10, 2))
        self.entry_down_path = ctk.CTkEntry(f_box, placeholder_text="Path to DRP...")
        self.entry_down_path.grid(row=1, column=0, sticky="ew", padx=(10, 5), pady=(0, 15))
        ctk.CTkButton(f_box, text="Browse", width=80, command=self._browse_down_drp).grid(row=1, column=1, sticky="e", padx=(5, 15), pady=(0, 15))

        # Register DND for Downgrade
        f_box.drop_target_register(DND_FILES)
        f_box.dnd_bind('<<Drop>>', lambda e: self._on_file_dropped(e, self.entry_down_path, "Selected downgrade DRP (via drop)"))
        self.entry_down_path.drop_target_register(DND_FILES)
        self.entry_down_path.dnd_bind('<<Drop>>', lambda e: self._on_file_dropped(e, self.entry_down_path, "Selected downgrade DRP (via drop)"))
        
        # Settings
        self.chk_strip_dv = ctk.CTkCheckBox(frame, text="Strip Dolby Vision / HDR10+ Metadata records", height=24)
        self.chk_strip_dv.select()
        self.chk_strip_dv.grid(row=2, column=0, pady=10)
        
        # Action
        self.btn_execute_down = ctk.CTkButton(
            frame, 
            text="Perform Downgrade", 
            height=45, 
            width=220, 
            fg_color="#10b981", 
            hover_color="#059669",
            font=ctk.CTkFont(weight="bold"),
            command=self._execute_downgrade
        )
        self.btn_execute_down.grid(row=3, column=0, pady=25)

    # ==========================================
    # Browse Callbacks
    # ==========================================
    def _browse_rescue_drp(self):
        path = filedialog.askopenfilename(filetypes=[("Resolve Project", "*.drp")])
        if path:
            self.entry_rescue_path.delete(0, "end")
            self.entry_rescue_path.insert(0, path)
            logger.info(f"Selected rescue DRP: {path}")

    def _browse_down_drp(self):
        path = filedialog.askopenfilename(filetypes=[("Resolve Project", "*.drp")])
        if path:
            self.entry_down_path.delete(0, "end")
            self.entry_down_path.insert(0, path)
            logger.info(f"Selected downgrade DRP: {path}")

    def _browse_diff_file(self, target: str):
        path = filedialog.askopenfilename(filetypes=[("Resolve Project", "*.drp")])
        if path:
            if target == "A":
                self.entry_diff_a.delete(0, "end")
                self.entry_diff_a.insert(0, path)
                logger.info(f"Selected Base DRP (A): {path}")
            else:
                self.entry_diff_b.delete(0, "end")
                self.entry_diff_b.insert(0, path)
                logger.info(f"Selected Comp DRP (B): {path}")

    # ==========================================
    # Logic Triggers
    # ==========================================
    def _on_rescue_mode_changed(self):
        mode = self.var_rescue_mode.get()
        if mode == "all":
            self.threshold_frame.grid_remove()
        else:
            self.threshold_frame.grid()
            
    def _on_threshold_slider_moved(self, value):
        self.lbl_threshold.configure(text=f"Size Threshold: {int(value)} bytes")

    def _scan_rescue_project(self):
        drp_path = self.entry_rescue_path.get().strip()
        if not drp_path or not os.path.exists(drp_path):
            messagebox.showerror("Error", "Please select a valid DRP file first.")
            return

        self.btn_scan_rescue.configure(state="disabled", text="Scanning...")
        self.btn_execute_rescue.configure(state="disabled")
        
        # Clear existing clip checkboxes list
        for widget in self.clips_container.winfo_children():
            widget.destroy()
        self.clip_checkboxes.clear()

        # Run loading asynchronously
        def bg_load():
            try:
                # Cleanup previous run
                self.engine.cleanup()
                
                self.loaded_project = self.engine.load_project(drp_path)
                self.loaded_project_path = drp_path
                
                # Update UI elements in main thread
                self.after(0, self._populate_clips_list)
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Load Error", f"Failed to open DRP file:\n{e}"))
                self.after(0, lambda: self.btn_scan_rescue.configure(state="normal", text="Scan & Analyze"))

        threading.Thread(target=bg_load, daemon=True).start()

    def _populate_clips_list(self):
        self.btn_scan_rescue.configure(state="normal", text="Scan & Analyze")
        
        if not self.loaded_project or not self.loaded_project.timelines:
            lbl = ctk.CTkLabel(self.clips_container, text="No timelines discovered.", text_color="#ef4444")
            lbl.pack(pady=20)
            return

        has_effects = False
        threshold = int(self.slider_threshold.get())
        mode = self.var_rescue_mode.get()

        for timeline in self.loaded_project.timelines:
            # Group clips by timeline in the UI list
            tl_header_added = False
            
            for track in timeline.tracks:
                for clip in track.clips:
                    for effect in clip.effects:
                        if not effect.is_empty:
                            # Filter based on threshold
                            if mode == "large" and effect.size_bytes <= threshold:
                                continue
                            
                            has_effects = True
                            if not tl_header_added:
                                # Header for timeline name
                                ctk.CTkLabel(
                                    self.clips_container, 
                                    text=f"Timeline: {timeline.name}", 
                                    font=ctk.CTkFont(weight="bold", size=13),
                                    text_color="#e2e8f0"
                                ).pack(anchor="w", pady=(10, 2), padx=5)
                                tl_header_added = True
                            
                            # Clip checkbox
                            clip_key = f"{timeline.uuid}:{clip.clip_id}"
                            chk_text = f"[{track.track_type} T{track.track_index+1}] {clip.name} ({effect.size_bytes} bytes)"
                            
                            chk = ctk.CTkCheckBox(self.clips_container, text=chk_text, height=22)
                            chk.select() # Default selected for repair
                            chk.pack(anchor="w", padx=20, pady=3)
                            
                            self.clip_checkboxes[clip_key] = chk

        if not has_effects:
            self.clips_placeholder = ctk.CTkLabel(
                self.clips_container, 
                text="No clips containing target effects discovered.",
                text_color="#71717a"
            )
            self.clips_placeholder.pack(expand=True, pady=100)
            self.btn_execute_rescue.configure(state="disabled")
            self.btn_select_all.configure(state="disabled")
            self.btn_deselect_all.configure(state="disabled")
        else:
            self.btn_execute_rescue.configure(state="normal")
            self.btn_select_all.configure(state="normal")
            self.btn_deselect_all.configure(state="normal")

    def _select_all_clips(self):
        for chk in self.clip_checkboxes.values():
            if chk.winfo_exists():
                chk.select()

    def _deselect_all_clips(self):
        for chk in self.clip_checkboxes.values():
            if chk.winfo_exists():
                chk.deselect()

    def _execute_rescue(self):
        if not self.loaded_project:
            return
            
        output_path = filedialog.asksaveasfilename(
            defaultextension=".drp",
            filetypes=[("Resolve Project", "*.drp")],
            initialfile=f"{self.loaded_project.name}_repaired.drp"
        )
        if not output_path:
            return

        self.btn_execute_rescue.configure(state="disabled", text="Processing...")
        
        def bg_rescue():
            try:
                # 1. Modify the data model based on check-boxes
                # Only strip clips that the user left CHECKED
                mode = self.var_rescue_mode.get()
                threshold = int(self.slider_threshold.get())
                
                # To enforce selection in the Rescue plugin, we can customize options
                # Let's map check state:
                # We can store target clip IDs to strip in options
                checked_clips = set()
                for key, chk in self.clip_checkboxes.items():
                    if chk.get() == 1:
                        # key format: timeline_uuid:clip_id
                        checked_clips.add(key)
                
                # Custom Plugin wrapping check-boxes logic:
                class SelectedRescuePlugin(RescuePlugin):
                    def run(self, context: PluginContext) -> bool:
                        logger.info("Executing selective Safe-Mode Rescue...")
                        modified_clips = 0
                        modified_files = 0
                        
                        from drp_toolkit.core.parser import strip_clip_effects_text
                        
                        for timeline in context.project.timelines:
                            timeline_modified = False
                            for track in timeline.tracks:
                                for clip in track.clips:
                                    key = f"{timeline.uuid}:{clip.clip_id}"
                                    # If mode is all, or clip is checked
                                    should_strip = False
                                    if mode == "all":
                                        should_strip = True
                                    elif key in checked_clips:
                                        should_strip = True
                                        
                                    if should_strip:
                                        has_non_empty_effect = any(not e.is_empty for e in clip.effects)
                                        if has_non_empty_effect:
                                            success = strip_clip_effects_text(
                                                timeline.file_path, 
                                                clip.clip_id, 
                                                track.track_type
                                            )
                                            if success:
                                                logger.info(f"Stripped effect from '{clip.name}' (ID: {clip.clip_id})")
                                                for effect in clip.effects:
                                                    effect.is_empty = True
                                                    effect.raw_hex = ""
                                                    effect.size_bytes = 0
                                                    effect.content_hash = ""
                                                timeline_modified = True
                                                modified_clips += 1
                            if timeline_modified:
                                modified_files += 1
                        
                        logger.info(f"Fix applied. Stripped {modified_clips} clips across {modified_files} timelines.")
                        context.results["stripped_clips_count"] = modified_clips
                        return True

                rescue_plugin = SelectedRescuePlugin()
                context = PluginContext(project=self.loaded_project)
                success = rescue_plugin.run(context)
                
                if success:
                    # Save fixed file
                    self.engine.save_project(self.loaded_project, output_path)
                    self.after(0, lambda: messagebox.showinfo("Success", f"Repaired DRP saved successfully to:\n{output_path}"))
                else:
                    self.after(0, lambda: messagebox.showerror("Error", "Repair execution failed. Check console logs."))
            except Exception as e:
                logger.error("Exception during rescue save:", exc_info=True)
                self.after(0, lambda: messagebox.showerror("Save Error", f"Failed to save repaired DRP:\n{e}"))
            finally:
                self.after(0, lambda: self.btn_execute_rescue.configure(state="normal", text="Apply & Save"))
                self.after(0, self.engine.cleanup)
                self.after(0, self._clear_rescue_state)

        threading.Thread(target=bg_rescue, daemon=True).start()

    def _clear_rescue_state(self):
        self.loaded_project = None
        self.loaded_project_path = None
        self.entry_rescue_path.delete(0, "end")
        for widget in self.clips_container.winfo_children():
            widget.destroy()
        self.clips_placeholder = ctk.CTkLabel(
            self.clips_container, 
            text="Select a DRP file and click 'Scan' to populate.",
            text_color="#52525b"
        )
        self.clips_placeholder.pack(expand=True, pady=100)
        self.btn_execute_rescue.configure(state="disabled")
        self.btn_select_all.configure(state="disabled")
        self.btn_deselect_all.configure(state="disabled")

    # ==========================================
    # Project Diff Logic
    # ==========================================
    def _compare_projects(self):
        path_a = self.entry_diff_a.get().strip()
        path_b = self.entry_diff_b.get().strip()
        
        if not path_a or not path_b or not os.path.exists(path_a) or not os.path.exists(path_b):
            messagebox.showerror("Error", "Please select two valid DRP files to compare.")
            return

        self.btn_compare.configure(state="disabled", text="Comparing...")
        self.txt_diff_results.configure(state="normal")
        self.txt_diff_results.delete("1.0", "end")
        self.txt_diff_results.insert("1.0", "Analyzing and parsing DRP projects, please wait...\n")
        self.txt_diff_results.configure(state="disabled")

        def bg_diff():
            engine_a = DRPEngine()
            engine_b = DRPEngine()
            try:
                proj_a = engine_a.load_project(path_a)
                proj_b = engine_b.load_project(path_b)
                
                diff_plugin = DiffPlugin()
                context = PluginContext(project=proj_a, options={"other_project": proj_b})
                success = diff_plugin.run(context)
                
                if success:
                    report = context.results.get("diff_report", [])
                    report_str = "\n".join(report)
                    self.after(0, lambda: self._display_diff_report(report_str))
                else:
                    self.after(0, lambda: self._display_diff_report("Error: Comparison failed. Check logs."))
            except Exception as e:
                logger.error("Exception during diff compare:", exc_info=True)
                self.after(0, lambda: self._display_diff_report(f"Failed to complete comparison:\n{e}"))
            finally:
                engine_a.cleanup()
                engine_b.cleanup()
                self.after(0, lambda: self.btn_compare.configure(state="normal", text="Compare Projects"))

        threading.Thread(target=bg_diff, daemon=True).start()

    def _display_diff_report(self, text: str):
        self.txt_diff_results.configure(state="normal")
        self.txt_diff_results.delete("1.0", "end")
        self.txt_diff_results.insert("1.0", text)
        self.txt_diff_results.configure(state="disabled")

    # ==========================================
    # Downgrade Logic
    # ==========================================
    def _execute_downgrade(self):
        drp_path = self.entry_down_path.get().strip()
        if not drp_path or not os.path.exists(drp_path):
            messagebox.showerror("Error", "Please select a valid DRP file to downgrade.")
            return

        self.btn_execute_down.configure(state="disabled", text="Processing...")
        
        def bg_downgrade():
            engine = DRPEngine()
            try:
                project = engine.load_project(drp_path)
                
                output_path = filedialog.asksaveasfilename(
                    defaultextension=".drp",
                    filetypes=[("Resolve Project", "*.drp")],
                    initialfile=f"{project.name}_downgraded.drp"
                )
                if not output_path:
                    return

                # Configure options
                strip_dv = bool(self.chk_strip_dv.get())
                
                downgrade_plugin = DowngradePlugin()
                context = PluginContext(project=project, options={"strip_dolby_vision": strip_dv})
                success = downgrade_plugin.run(context)
                
                if success:
                    engine.save_project(project, output_path)
                    self.after(0, lambda: messagebox.showinfo("Success", f"Downgraded DRP saved successfully to:\n{output_path}"))
                else:
                    self.after(0, lambda: messagebox.showerror("Error", "Downgrade plugin execution failed."))
            except Exception as e:
                logger.error("Exception during downgrade:", exc_info=True)
                self.after(0, lambda: messagebox.showerror("Downgrade Error", f"Downgrade failed:\n{e}"))
            finally:
                engine.cleanup()
                self.after(0, lambda: self.btn_execute_down.configure(state="normal", text="Perform Downgrade"))
                self.after(0, lambda: self.entry_down_path.delete(0, "end"))

        threading.Thread(target=bg_downgrade, daemon=True).start()

    def _open_coffee_link(self):
        import webbrowser
        webbrowser.open("https://buymeacoffee.com/koosoli")

    # ==========================================
    # Logger & Drop Callbacks
    # ==========================================
    def _on_file_dropped(self, event, entry_widget, log_message_prefix):
        path = event.data
        if not path:
            return
        # If the path has spaces, it might be wrapped in braces like "{C:\My File.drp}"
        if path.startswith('{') and path.endswith('}'):
            path = path[1:-1]
        
        entry_widget.delete(0, "end")
        entry_widget.insert(0, path)
        logger.info(f"{log_message_prefix}: {path}")

    def _on_log_received(self, log_entry: str, levelname: str):
        if not hasattr(self, "console_text") or not self.console_text.winfo_exists():
            return
            
        self.console_text.configure(state="normal")
        self.console_text.insert("end", log_entry + "\n")
        self.console_text.see("end")
        self.console_text.configure(state="disabled")

def main():
    app = DRPToolkitApp()
    app.mainloop()

if __name__ == "__main__":
    main()
