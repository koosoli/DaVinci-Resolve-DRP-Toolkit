# DaVinci Resolve DRP Toolkit

A high-fidelity, cross-platform desktop application designed to analyze, compare, downgrade, and rescue DaVinci Resolve Project (`.drp`) files. 

Built with Python, CustomTkinter (elegant dark mode UI), and native drag-and-drop support.

![DRP Toolkit UI](screenshots/1.png)

---

## Features

### 1. 🛠️ Safe-Mode Rescue
When DaVinci Resolve crashes continuously upon opening a project, it is often due to a corrupted or oversized Edit/Color page effect filter payload. Since all effects on a clip are stored in a proprietary binary format (`<EffectFiltersBA>`), resolving these crashes requires selective stripping.
* **Scan & Parse:** Extracts the DRP XML database and identifies timelines, tracks, and clips containing effect payloads.
* **Filter by Size:** Allows filtering of clips containing effects larger than a specified byte threshold (e.g. Cine Focus or complex third-party OpenFX plugins).
* **Selective Stripping:** Gives a checklist of clips to clean. Only the selected clips will have their effect blobs cleared, allowing you to open the project safely in Resolve without losing the rest of your work.

### 2. 🔀 Studio-to-Free Downgrade
If you have a DRP project created in DaVinci Resolve Studio (which contains Dolby Vision metadata, HDR10+, or other premium format descriptors) and need to open it in the Free version of Resolve:
* Automatically strips Dolby Vision and HDR10+ metadata blocks.
* Cleanly downgrades the project descriptors to prevent errors or lockouts when launching the project in the free version.

### 3. 🔍 Project Diff (Timeline Compare)
A model-based comparison tool that highlights the structural differences between two different DRP files (Project A and Project B).
* Compares timeline configurations, track layouts, audio/video channels, clip placement, and underlying media file paths.
* Generates a clear diff report showing what was added, removed, or modified.

---

## Getting Started

### Prerequisites
* **Python 3.10 or higher** installed.

### Standard Launching
The DRP Toolkit includes a bootstrap launcher (`run.py`) that automatically checks for and installs required dependencies (`customtkinter`, `tkinterdnd2`, etc.) in the user environment so you don't have to manage them manually.

#### Windows
Double-click `run.py` or run:
```bash
python run.py
```

#### macOS / Linux
You can launch the toolkit directly using the double-clickable `run.command` script, or run:
```bash
python3 run.py
```

---

## Building Standalone Executables
You can build a single, standalone executable that runs without requiring a Python installation.

### Windows (`.exe` Build)
A convenience build script is included in the root directory:
1. Run `build_exe.bat` by double-clicking it, or execute it in PowerShell/CMD:
   ```cmd
   .\build_exe.bat
   ```
2. The compilation process will run via PyInstaller.
3. Once completed, your standalone executable will be located in the **`dist/`** folder:
   * **`dist/DRP_Toolkit.exe`** (~31 MB)

### macOS / Linux Build
To build a standalone app on macOS or Linux:
1. Install PyInstaller:
   ```bash
   pip install pyinstaller
   ```
2. Build the app using the provided spec file:
   ```bash
   python -m PyInstaller DRP_Toolkit.spec
   ```
3. The resulting binary will be in the `dist/` directory.

---

## Project Architecture

```
DavinciDRP_extractor/
├── run.py                 # Main entry point & bootstrapping (validates dependencies)
├── DRP_Toolkit.spec       # PyInstaller build specification file
├── build_exe.bat          # One-click Windows executable builder
├── run.command            # Double-clickable macOS launcher script
├── requirements.txt       # Python package requirements
├── LICENSE                # GPLv3 License text
└── drp_toolkit/           # Application Package
    ├── __init__.py
    ├── app.py             # Main CustomTkinter GUI wrapper and UI layouts
    ├── requirements.py        # Automatic installer/verifier for dependencies
    ├── core/              # Core DRP Engine and Parsing Logic
    │   ├── __init__.py
    │   ├── engine.py      # Zip extraction, transaction management, and plugin pipelines
    │   ├── parser.py      # XML parser with Resolve double-colon (::) namespace safety
    │   ├── models.py      # Typed representation of DRP structures (Clips, Tracks, Timelines)
    │   ├── plugin.py      # Base classes and contexts for modular plugin structure
    │   └── logger.py      # Centralized logging engine outputting to files and GUI console
    └── plugins/           # Toolkit Plugins
        ├── __init__.py
        ├── rescue.py      # Safe-Mode Rescue logic
        ├── downgrade.py   # Studio-to-Free Downgrade logic
        └── diff.py        # Timeline Compare Engine
```

---

## Support & Sponsorship 💖

If this toolkit saved your project, rescued your work, or made your Resolve workflow smoother, please consider supporting development!

* **GitHub Sponsors:** [Sponsor koosoli on GitHub](https://github.com/sponsors/koosoli)
* **Buy Me a Coffee:** [Buy koosoli a coffee](https://buymeacoffee.com/koosoli)

Every contribution helps keep this project maintained and updated. Thank you!

---

## License

This project is licensed under the GNU General Public License v3.0 - see the [LICENSE](LICENSE) file for details.
