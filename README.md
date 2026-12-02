# AutoGpuAffinity (Modernized v2.0.0)

A modernized, production-ready fork of [valleyofdoom/AutoGpuAffinity](https://github.com/valleyofdoom/AutoGpuAffinity) for benchmarking GPU driver CPU-affinity on Windows 10/11, modern NVIDIA/AMD drivers, and modern multi-core/hybrid CPUs.

> [!IMPORTANT]
> Changing GPU driver interrupt affinity restarts the display driver between CPU tests. Ensure the Windows `BasicDisplay` driver is enabled (`Start != 4`) and avoid running critical GPU workloads while benchmarking.

## Credits

- **Original Project & Author**: [valleyofdoom/AutoGpuAffinity](https://github.com/valleyofdoom/AutoGpuAffinity) (GPLv3)
- **PresentMon**: [GameTechDev/PresentMon](https://github.com/GameTechDev/PresentMon) (MIT — `AutoGpuAffinity/bin/PresentMon/LICENSE.txt`)
- **liblava**: [liblava/liblava](https://github.com/liblava/liblava) (MIT — `AutoGpuAffinity/bin/liblava/LICENSE.txt`)

## What Changed (v2.0.0)

- **Win32, GPU & Driver Management** (`win32_utils.py`):
  - Replaced `WMI` and `setupapi.py` with pure `ctypes` `SetupAPI` + `CfgMgr32` (`SetupDiOpenDeviceInfoW`, `SetupDiDestroyDeviceInfoList`, `SetupDiSetClassInstallParamsW`).
  - Filtered GPU detection to physical `PCI\` display adapters, avoiding virtual/software display adapters.
  - Fixed `ControlSet001` → `CurrentControlSet` registry path, added >64-CPU affinity mask support, and verified driver restarts via `CM_Get_DevNode_Status` (`DN_STARTED`).
- **CPU Topology Awareness**:
  - Added `GetLogicalProcessorInformationEx` detection for physical cores, SMT/Hyper-Threading siblings, and Intel hybrid P/E cores.
- **Benchmark Subjects** (`AutoGpuAffinity/subjects/`):
  - Rebuilt `D3D9-benchmark.exe` using `Direct3D9Ex` (fixes `0xC0000005` crash on Windows 11).
  - Added `D3D11-benchmark.exe` using `DXGI_SWAP_EFFECT_FLIP_DISCARD` + `ALLOW_TEARING`.
  - Added `Vulkan-benchmark.exe` with `VK_LOADER_LAYERS_DISABLE` mitigation for RTSS/Steam implicit layers.
  - Replaced `cmd.exe /c start` with direct `subprocess.Popen` + `psutil.Process.cpu_affinity` and early-crash detection.
- **PresentMon 2.6.0 & Statistics** (`presentmon.py`, `framerate.py`):
  - Bundled `PresentMon-2.6.0-x64.exe` with `--process_id` targeting and `--set_circular_buffer_size 32768` to prevent high-FPS event overflows (with PresentMon 1.x fallback).
  - Fixed `file.strip("CPU-.csv")` filename parsing bug, `stdev()` calculation, and empty/zero-frame CSV handling.
  - Added multi-trial support (`trials`), `CV%` repeatability metrics, and `summary.csv` / `summary.json` export.
- **Automatic Affinity Recovery**:
  - Snapshots original `Interrupt Management\Affinity Policy` settings to `affinity_backup.json` and automatically restores them on exit, `Ctrl+C`, or after an interrupted/crashed session.

## Installation

### Option 1: Prebuilt Release (Recommended)
1. Download `AutoGpuAffinity.zip` from the [Releases](../../releases) page and extract it.
2. Edit `config.ini` if needed (default: `api=3` for DirectX 11).
3. Run `AutoGpuAffinity.exe` from an **Administrator** terminal.

### Option 2: Run from Source
```powershell
python -m pip install -r requirements.txt
python .\AutoGpuAffinity\main.py --list-hardware
python .\AutoGpuAffinity\main.py
```

### Option 3: Build Standalone Executable
```powershell
python -m pip install pyinstaller
.\build.ps1
# Or to also recompile the native C++ benchmark subjects (requires g++):
.\build.ps1 -RebuildSubjects
```

## Usage

```
usage: AutoGpuAffinity [-h] [--version] [--config <config>] [--analyze <csv directory>]
                       [--apply-affinity <cpu>] [--restore-affinity] [--list-hardware]

options:
  -h, --help                show this help message and exit
  --version                 show program's version number and exit
  --config <config>         path to config file
  --analyze <csv directory> analyze csv files from a previous benchmark
  --apply-affinity <cpu>    assign a single core affinity to graphics drivers
  --restore-affinity        restore graphics driver affinity from backup or reset to Windows default
  --list-hardware           display detected GPUs and CPU topology and exit
```

### Analyze Old Sessions
```bat
AutoGpuAffinity.exe --analyze ".\captures\AutoGpuAffinity-021226130520\CSVs\"
```

## Optional Integrations

- **xperf (DPC/ISR logging)**: Install Windows Performance Toolkit from the Windows ADK and set `enabled=true` under `[xperf]` in `config.ini`.
- **MSI Afterburner**: Set `profile=1` (or your desired profile) under `[MSI Afterburner]` in `config.ini` to reapply GPU overclocks after each driver restart.
