# AutoGpuAffinity

[![Downloads](https://img.shields.io/github/downloads/valleyofdoom/AutoGpuAffinity/total.svg)](https://github.com/valleyofdoom/AutoGpuAffinity/releases)

<img src="/assets/img/example-output.png" width="1000">

> [!IMPORTANT]
> Changing GPU driver interrupt affinity restarts the display driver between CPU tests. Ensure the Windows `BasicDisplay` driver is enabled (`Start != 4`) and avoid running critical GPU workloads while benchmarking.

## What's Modernized (v2.0.0)

- **Windows 10/11 & Modern Driver Compatibility**: Pure `ctypes` SetupAPI/CfgMgr32 GPU enumeration (filters to physical PCI display adapters, no WMI overhead) and verified driver restarts via `CM_Get_DevNode_Status`.
- **CPU Topology Awareness**: Detects physical cores, SMT/Hyper-Threading siblings, and Intel hybrid P/E cores via `GetLogicalProcessorInformationEx`.
- **Reliable Benchmark Subjects**: Rebuilt native `D3D9-benchmark.exe` (`Direct3D9Ex`), `D3D11-benchmark.exe` (`DXGI_SWAP_EFFECT_FLIP_DISCARD`), and `Vulkan-benchmark.exe` (with automatic RTSS/Steam implicit layer mitigation).
- **PresentMon 2.6.0 Integration**: Targets exact process IDs (`--process_id`) with enlarged circular buffers (`--set_circular_buffer_size 32768`) to prevent high-FPS event overflows, plus backwards compatibility with PresentMon 1.x.
- **Multi-Trial & Statistical Analysis**: Supports `trials` per CPU, computes Max/Avg/Min FPS, Mean Frametime (ms), FPS STDEV, 1%/0.1% percentiles, 1%/0.1%/0.01% time-weighted lows, and trial-to-trial `CV%`. Exports `summary.csv` and `summary.json`.
- **Automatic Affinity Recovery**: Snapshots original `Interrupt Management\Affinity Policy` settings to `affinity_backup.json` and automatically restores them on exit, Ctrl+C, or after an interrupted/crashed session.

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

## Running from Source

```powershell
python -m pip install -r requirements.txt
python .\AutoGpuAffinity\main.py --list-hardware
python .\AutoGpuAffinity\main.py
```

## Building Standalone Executable

```powershell
.\build.ps1
# Or to also recompile the native C++ benchmark subjects (requires g++):
.\build.ps1 -RebuildSubjects
```

## Analyze Old Sessions

```bat
AutoGpuAffinity --analyze ".\captures\AutoGpuAffinity-170523162424\CSVs\"
```

## Optional Integrations

- **xperf (DPC/ISR logging)**: Install Windows Performance Toolkit from the Windows ADK and set `enabled=true` under `[xperf]` in `config.ini`.
- **MSI Afterburner**: Set `profile=1` (or your desired profile) under `[MSI Afterburner]` in `config.ini` to reapply GPU overclocks after each driver restart.
