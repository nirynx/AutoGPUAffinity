from __future__ import annotations

import argparse
import csv
import ctypes
import datetime
import json
import logging
import os
import re
import subprocess
import sys
import textwrap
import time
import traceback
from dataclasses import asdict
from typing import NoReturn

import consts
import framerate
import presentmon
import psutil
import win32_utils
from config import Api, Config

LOG_CLI = logging.getLogger("CLI")

_CSV_PATTERN = re.compile(r"^CPU-(\d+)(?:_trial(\d+))?\.csv$", re.IGNORECASE)


def start_afterburner(path: str, profile: int) -> None:
    try:
        proc = subprocess.Popen([path, f"/Profile{profile}", "/Q"])
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=3)
    except OSError as exc:
        LOG_CLI.warning("Failed to launch MSI Afterburner (%s): %s", path, exc)


def print_table(formatted_results: dict[str, dict[str, str]], show_cv: bool) -> None:
    headers = [
        ("CPU", 5),
        ("Core", 9),
        ("Max", 11),
        ("Avg", 11),
        ("Min", 11),
        ("FT(ms)", 9),
        ("STDEV", 10),
        ("1 %ile", 11),
        ("0.1 %ile", 11),
        ("1% Low", 11),
        ("0.1% Low", 11),
        ("0.01% Low", 11),
    ]
    if show_cv:
        headers.append(("CV%", 8))

    for title, width in headers:
        print(f"{title:<{width}}", end="")
    print()
    print("-" * sum(w for _, w in headers))

    for cpu_key, row in formatted_results.items():
        print(f"{cpu_key:<5}", end="")
        print(f"{row['core']:<9}", end="")
        metric_keys = [
            ("maximum", 11),
            ("average", 11),
            ("minimum", 11),
            ("mean_ft", 9),
            ("stdev", 10),
            ("percentile1", 11),
            ("percentile0.1", 11),
            ("lows1", 11),
            ("lows0.1", 11),
            ("lows0.01", 11),
        ]
        if show_cv:
            metric_keys.append(("cv_pct", 8))

        for key, width in metric_keys:
            val = row[key]
            # ANSI color codes add 9 invisible characters (\x1b[92m ... \x1b[0m)
            pad = width + (9 if "\x1b[" in val else 0)
            print(f"{val:<{pad}}", end="")
        print()
    print()


def analyze_csv_directory(
    csv_directory: str,
    topology: win32_utils.CpuTopology | None = None,
) -> list[framerate.AggregatedStats]:
    if not os.path.isdir(csv_directory):
        raise FileNotFoundError(f"CSV directory not found: {csv_directory}")

    grouped_files: dict[int, list[str]] = {}
    for filename in os.listdir(csv_directory):
        match = _CSV_PATTERN.match(filename)
        if not match:
            continue
        cpu = int(match.group(1))
        grouped_files.setdefault(cpu, []).append(os.path.join(csv_directory, filename))

    if not grouped_files:
        raise FileNotFoundError(f"No CPU-*.csv files found in {csv_directory}")

    aggregated: list[framerate.AggregatedStats] = []
    for cpu in sorted(grouped_files):
        trial_stats: list[framerate.FrameStats] = []
        for csv_path in sorted(grouped_files[cpu]):
            try:
                frametimes = framerate.parse_presentmon_csv(csv_path)
                trial_stats.append(framerate.Fps(frametimes).to_stats())
            except ValueError as exc:
                LOG_CLI.warning("Skipping %s: %s", csv_path, exc)
        if trial_stats:
            aggregated.append(framerate.aggregate_trials(cpu, trial_stats))

    if not aggregated:
        raise ValueError(f"No valid frame data found in {csv_directory}")

    return aggregated


def display_results(
    csv_directory: str,
    enable_color: bool,
    topology: win32_utils.CpuTopology | None = None,
    export_dir: str | None = None,
) -> None:
    stats_list = analyze_csv_directory(csv_directory, topology)
    show_cv = any(s.trials > 1 for s in stats_list)

    if enable_color:
        win32_utils.enable_vt100()
        colors = ["\x1b[92m", "\x1b[93m"]
        reset = "\x1b[0m"
    else:
        colors = []
        reset = ""

    num_cpus = len(stats_list)
    top_n = (num_cpus - 1) if num_cpus < 3 else len(colors)

    # Higher is better for FPS metrics; lower is better for frametime/stdev/cv
    higher_is_better = {
        "maximum": lambda s: round(s.max_fps, 2),
        "average": lambda s: round(s.avg_fps, 2),
        "minimum": lambda s: round(s.min_fps, 2),
        "mean_ft": lambda s: -round(s.mean_frametime_ms, 3),
        "stdev": lambda s: -round(s.fps_stdev, 2),
        "percentile1": lambda s: round(s.p1_fps, 2),
        "percentile0.1": lambda s: round(s.p01_fps, 2),
        "lows1": lambda s: round(s.low1_fps, 2),
        "lows0.1": lambda s: round(s.low01_fps, 2),
        "lows0.01": lambda s: round(s.low001_fps, 2),
        "cv_pct": lambda s: -round(s.avg_fps_cv_pct, 2),
    }

    formatted: dict[str, dict[str, str]] = {}
    for s in stats_list:
        core_lbl = topology.core_label(s.cpu) if topology else f"CPU{s.cpu}"
        formatted[str(s.cpu)] = {"core": core_lbl}

    for metric, extractor in higher_is_better.items():
        scores = {str(s.cpu): extractor(s) for s in stats_list}
        ranked = list(dict.fromkeys(sorted(scores.values(), reverse=True)))[:top_n] if top_n > 0 else []

        for s in stats_list:
            cpu_key = str(s.cpu)
            raw_val = abs(scores[cpu_key])
            text_val = f"{raw_val:.3f}" if metric == "mean_ft" else f"{raw_val:.2f}"
            if enable_color and ranked:
                try:
                    rank_idx = ranked.index(scores[cpu_key])
                    text_val = f"{colors[rank_idx]}{text_val}{reset}"
                except ValueError:
                    pass
            formatted[cpu_key][metric] = text_val

    print_table(formatted, show_cv=show_cv)

    if export_dir:
        _export_summary(export_dir, stats_list)


def _export_summary(export_dir: str, stats_list: list[framerate.AggregatedStats]) -> None:
    os.makedirs(export_dir, exist_ok=True)
    summary_json = os.path.join(export_dir, "summary.json")
    summary_csv = os.path.join(export_dir, "summary.csv")

    with open(summary_json, "w", encoding="utf-8") as f:
        json.dump([asdict(s) for s in stats_list], f, indent=2)

    fieldnames = list(asdict(stats_list[0]).keys())
    with open(summary_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for s in stats_list:
            writer.writerow(asdict(s))

    LOG_CLI.info("Saved summary reports: %s and %s", summary_csv, summary_json)


def kill_processes(*targets: str) -> None:
    targets_lower = {t.lower() for t in targets if t}
    for proc in psutil.process_iter(["name"]):
        try:
            name = (proc.info.get("name") or "").lower()
            if name in targets_lower:
                proc.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass


def _select_gpus(all_gpus: list[win32_utils.GpuDevice], gpu_index: int) -> list[win32_utils.GpuDevice]:
    if not all_gpus:
        return []
    if gpu_index < 0:
        return all_gpus
    matched = [g for g in all_gpus if g.index == gpu_index]
    return matched


def _resolve_subject_binary(cfg: Config) -> tuple[str, list[str], dict[str, str]]:
    env = os.environ.copy()
    subject_args = [
        f"--fullscreen={int(cfg.liblava.fullscreen)}",
        f"--width={cfg.liblava.x_resolution}",
        f"--height={cfg.liblava.y_resolution}",
        f"--fps_cap={cfg.liblava.fps_cap}",
        f"--triple_buffering={int(cfg.liblava.triple_buffering)}",
    ]

    if cfg.settings.api == Api.VULKAN:
        if cfg.settings.disable_implicit_vulkan_layers:
            # Prevent outdated RTSS / Steam / EOS overlay layers from stalling Vulkan
            env["VK_LOADER_LAYERS_DISABLE"] = (
                "VK_LAYER_RTSS,VK_LAYER_VALVE_steam_overlay,VK_LAYER_VALVE_steam_fossilize"
            )
        if cfg.settings.vulkan_backend == "liblava" and os.path.exists("bin\\liblava\\lava-triangle.exe"):
            return "bin\\liblava\\lava-triangle.exe", subject_args, env
        return "bin\\Vulkan-benchmark.exe", subject_args, env

    if cfg.settings.api == Api.D3D9:
        return "bin\\D3D9-benchmark.exe", subject_args, env

    return "bin\\D3D11-benchmark.exe", subject_args, env


def _launch_subject(
    bin_path: str,
    subject_args: list[str],
    env: dict[str, str],
    cpu: int,
    sync_affinity: bool,
) -> subprocess.Popen[bytes]:
    abs_bin = os.path.abspath(bin_path)
    cwd = os.path.dirname(abs_bin)
    proc = subprocess.Popen(
        [abs_bin, *subject_args],
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if sync_affinity:
        try:
            psutil.Process(proc.pid).cpu_affinity([cpu])
        except (psutil.NoSuchProcess, psutil.AccessDenied, OSError) as exc:
            LOG_CLI.warning("Could not set subject process affinity to CPU %d: %s", cpu, exc)
    return proc


def _terminate_subject(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            pass


def _run_xperf_stop(xperf_path: str) -> None:
    try:
        subprocess.run(
            [xperf_path, "-stop"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        # 2147946601 (0x80071069) = ERROR_WMI_INSTANCE_NOT_FOUND (no active kernel logger)
        if exc.returncode != 2147946601:
            raise


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="AutoGpuAffinity",
        description="GPU driver CPU-affinity benchmarking utility for Windows 10/11",
    )
    parser.add_argument("--version", action="version", version=f"AutoGpuAffinity v{consts.VERSION}")
    parser.add_argument("--config", metavar="<config>", type=str, help="path to config file")
    parser.add_argument("--analyze", metavar="<csv directory>", type=str, help="analyze csv files from a previous benchmark")
    parser.add_argument("--apply-affinity", metavar="<cpu>", type=int, help="assign a single core affinity to graphics drivers")
    parser.add_argument("--restore-affinity", action="store_true", help="restore graphics driver affinity from backup or reset to Windows default")
    parser.add_argument("--list-hardware", action="store_true", help="display detected GPUs and CPU topology and exit")
    return parser.parse_args()


def main() -> int:
    logging.basicConfig(
        format="[%(name)s] %(levelname)s: %(message)s",
        level=logging.INFO,
    )

    print(f"AutoGpuAffinity Version {consts.VERSION} - GPLv3\nGitHub - https://github.com/valleyofdoom\n")

    full_program_dir = (
        os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    )
    os.chdir(full_program_dir)

    args = parse_args()
    winver = sys.getwindowsversion()
    enable_color = winver.major >= 10
    topology = win32_utils.detect_cpu_topology()

    if args.analyze:
        display_results(args.analyze, enable_color, topology=topology)
        return 0

    if args.list_hardware:
        gpus = win32_utils.detect_gpus()
        print(f"CPU: {topology.name} ({topology.physical_cores}C / {topology.logical_cores}T, hybrid={topology.has_hybrid_cores})")
        for gpu in gpus:
            print(f"GPU [{gpu.index}]: {gpu.name} ({gpu.vendor}) | Driver {gpu.driver_version} | {gpu.pnp_device_id}")
        return 0

    if not win32_utils.is_admin():
        LOG_CLI.error("Administrator privileges required")
        return 1

    all_gpus = win32_utils.detect_gpus()
    if not all_gpus:
        LOG_CLI.error("No physical PCI graphics cards found")
        return 1

    backup_path = os.path.join(full_program_dir, consts.BACKUP_FILENAME)

    # Automatic recovery if a previous run crashed before restoring affinity
    if (stale_backup := win32_utils.load_affinity_backup(backup_path)) is not None:
        LOG_CLI.warning("Found affinity backup from an interrupted session; restoring original GPU affinity...")
        if win32_utils.restore_affinity(list(stale_backup.keys()), stale_backup):
            win32_utils.clear_affinity_backup(backup_path)
            LOG_CLI.info("Original GPU affinity restored successfully")
        else:
            LOG_CLI.error("Failed to restore affinity from %s", backup_path)
            return 1

        if args.restore_affinity:
            return 0

    if args.restore_affinity:
        hwids = [g.pnp_device_id for g in all_gpus]
        if not win32_utils.restore_affinity(hwids, None):
            LOG_CLI.error("Failed to reset GPU affinity to Windows default")
            return 1
        LOG_CLI.info("Reset GPU driver affinity to Windows default")
        return 0

    max_cpu_index = topology.logical_cores - 1

    bd_start = win32_utils.get_basic_display_start_type()
    if bd_start is None:
        LOG_CLI.error("Unable to query BasicDisplay driver start type")
        return 1
    if bd_start == 4:
        LOG_CLI.error("BasicDisplay driver is disabled (Start=4). Enable it to prevent GPU driver restart failures.")
        return 1

    if args.apply_affinity is not None:
        if not (0 <= args.apply_affinity <= max_cpu_index):
            LOG_CLI.error("Invalid CPU index %d (valid range: 0..%d)", args.apply_affinity, max_cpu_index)
            return 1
        hwids = [g.pnp_device_id for g in all_gpus]
        if not win32_utils.apply_affinity(hwids, args.apply_affinity):
            LOG_CLI.error("Failed to apply affinity to CPU %d", args.apply_affinity)
            return 1
        LOG_CLI.info("Set GPU driver affinity to CPU %d (%s)", args.apply_affinity, topology.core_label(args.apply_affinity))
        return 0

    config_path = args.config if args.config is not None else "config.ini"
    try:
        cfg = Config(config_path)
    except (FileNotFoundError, ValueError) as exc:
        LOG_CLI.error("%s", exc)
        return 1

    if cfg.validate_config(max_cpu_index=max_cpu_index) != 0:
        LOG_CLI.error("Configuration validation failed")
        return 1

    target_gpus = _select_gpus(all_gpus, cfg.settings.gpu_index)
    if not target_gpus:
        LOG_CLI.error("Configured gpu_index=%d matched no detected GPU", cfg.settings.gpu_index)
        return 1
    hwids_gpu = [g.pnp_device_id for g in target_gpus]

    try:
        pm = presentmon.detect_presentmon()
    except FileNotFoundError as exc:
        LOG_CLI.error("%s", exc)
        return 1

    api_binpath, subject_args, subject_env = _resolve_subject_binary(cfg)
    if not os.path.exists(api_binpath):
        LOG_CLI.error("Benchmark binary not found: %s", api_binpath)
        return 1
    api_binname = os.path.basename(api_binpath)

    benchmark_cpus = (
        sorted(set(cfg.settings.custom_cpus))
        if cfg.settings.custom_cpus
        else list(range(topology.logical_cores))
    )

    session_directory = os.path.join("captures", f"AutoGpuAffinity-{time.strftime('%d%m%y%H%M%S')}")
    os.makedirs(os.path.join(session_directory, "CSVs"), exist_ok=True)
    if cfg.xperf.enabled:
        os.makedirs(os.path.join(session_directory, "xperf"), exist_ok=True)

    file_handler = logging.FileHandler(os.path.join(session_directory, consts.LOG_FILENAME), encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s"))
    logging.getLogger().addHandler(file_handler)

    per_trial_sec = 4 + cfg.settings.cache_duration + cfg.settings.benchmark_duration
    per_cpu_sec = 5 + (5 if cfg.msi_afterburner.profile > 0 else 0) + (per_trial_sec * cfg.settings.trials)
    estimated_time = datetime.timedelta(seconds=per_cpu_sec * len(benchmark_cpus))
    finish_time = datetime.datetime.now() + estimated_time

    gpu_summary = ", ".join(f"{g.name} ({g.driver_version})" for g in target_gpus)
    print(
        textwrap.dedent(
            f"""        CPU                      {topology.name} ({topology.physical_cores}C / {topology.logical_cores}T)
        Target GPU(s)            {gpu_summary}
        PresentMon               v{pm.version} ({os.path.basename(pm.path)})
        Session Directory        {session_directory}
        Warm-up / Trial Time     {cfg.settings.cache_duration}s / {cfg.settings.benchmark_duration}s x {cfg.settings.trials} trial(s)
        Benchmark CPUs           {"All" if not cfg.settings.custom_cpus else ",".join(str(c) for c in benchmark_cpus)}
        Subject                  {os.path.splitext(api_binname)[0]} ({cfg.settings.api.name})
        Estimated Time           {estimated_time}
        Estimated End Time       {finish_time.strftime("%H:%M:%S")}
        Load Afterburner         {cfg.msi_afterburner.profile > 0}
        DPC/ISR Logging          {cfg.xperf.enabled}
        Sync Affinity            {cfg.settings.sync_driver_affinity}
        """
        )
    )

    if not cfg.settings.skip_confirmation:
        input("Press Enter to start benchmarking...")

    if cfg.xperf.enabled:
        _run_xperf_stop(cfg.xperf.location)

    presentmon.terminate_existing_sessions(pm)
    kill_processes("xperf.exe", api_binname)

    # Snapshot original affinity and guarantee restoration on exit/interrupt
    original_backup = win32_utils.snapshot_affinity(hwids_gpu)
    win32_utils.save_affinity_backup(original_backup, backup_path)
    restored = False

    def _safe_restore() -> None:
        nonlocal restored
        if restored:
            return
        restored = True
        LOG_CLI.info("Restoring original GPU driver affinity...")
        if win32_utils.restore_affinity(hwids_gpu, original_backup):
            win32_utils.clear_affinity_backup(backup_path)
            LOG_CLI.info("Original GPU driver affinity restored")
        else:
            LOG_CLI.error("Failed to restore GPU driver affinity; backup retained at %s", backup_path)

    def _ctrl_handler(_ctrl_type: int) -> bool:
        kill_processes("xperf.exe", api_binname)
        _safe_restore()
        return False

    win32_utils.install_console_ctrl_handler(_ctrl_handler)

    try:
        for cpu in benchmark_cpus:
            LOG_CLI.info("Benchmarking CPU %d (%s)", cpu, topology.core_label(cpu))

            if not win32_utils.apply_affinity(hwids_gpu, cpu):
                LOG_CLI.error("Failed to apply GPU driver affinity to CPU %d", cpu)
                return 1

            if (profile := cfg.msi_afterburner.profile) > 0:
                start_afterburner(cfg.msi_afterburner.location, profile)

            for trial in range(1, cfg.settings.trials + 1):
                if cfg.settings.trials > 1:
                    LOG_CLI.info("  Trial %d/%d", trial, cfg.settings.trials)

                csv_name = f"CPU-{cpu}.csv" if cfg.settings.trials == 1 else f"CPU-{cpu}_trial{trial}.csv"
                csv_path = os.path.join(session_directory, "CSVs", csv_name)

                proc = _launch_subject(
                    api_binpath,
                    subject_args,
                    subject_env,
                    cpu=cpu,
                    sync_affinity=cfg.settings.sync_driver_affinity,
                )

                try:
                    # Wait for startup + warm-up while monitoring for early crashes
                    warmup_total = 1.5 + cfg.settings.cache_duration
                    deadline = time.monotonic() + warmup_total
                    while time.monotonic() < deadline:
                        if (rc := proc.poll()) is not None:
                            stderr_out = (proc.stderr.read() if proc.stderr else b"").decode(errors="ignore").strip()
                            LOG_CLI.error(
                                "Benchmark subject '%s' exited early (code %d) during warm-up: %s",
                                api_binname,
                                rc,
                                stderr_out or "no stderr",
                            )
                            return 1
                        time.sleep(0.25)

                    if cfg.xperf.enabled:
                        subprocess.run(
                            [cfg.xperf.location, "-on", "base+interrupt+dpc"],
                            check=True,
                        )

                    ok, err_msg = presentmon.capture_frames(
                        pm=pm,
                        duration_sec=cfg.settings.benchmark_duration,
                        output_csv=csv_path,
                        process_id=proc.pid,
                        process_name=api_binname,
                    )
                    if not ok:
                        LOG_CLI.error("CPU %d trial %d failed: %s", cpu, trial, err_msg)
                        return 1

                    if cfg.xperf.enabled:
                        suffix = f"CPU-{cpu}" if cfg.settings.trials == 1 else f"CPU-{cpu}_trial{trial}"
                        etl_path = os.path.join(session_directory, "xperf", f"{suffix}.etl")
                        txt_path = os.path.join(session_directory, "xperf", f"{suffix}.txt")
                        subprocess.run(
                            [cfg.xperf.location, "-d", etl_path],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            check=True,
                        )
                        try:
                            subprocess.run(
                                [cfg.xperf.location, "-quiet", "-i", etl_path, "-o", txt_path, "-a", "dpcisr"],
                                check=True,
                            )
                        except subprocess.CalledProcessError:
                            LOG_CLI.warning("Unable to generate dpcisr report for %s (preserving CSV results)", suffix)
                        if not cfg.xperf.save_etls and os.path.exists(etl_path):
                            os.remove(etl_path)
                finally:
                    _terminate_subject(proc)
                    if cfg.xperf.enabled:
                        _run_xperf_stop(cfg.xperf.location)
    finally:
        kill_processes("xperf.exe", api_binname)
        presentmon.terminate_existing_sessions(pm)
        _safe_restore()
        if os.path.exists("C:\\kernel.etl"):
            try:
                os.remove("C:\\kernel.etl")
            except OSError:
                pass
        logging.getLogger().removeHandler(file_handler)
        file_handler.close()

    print()
    display_results(
        os.path.join(session_directory, "CSVs"),
        enable_color=enable_color,
        topology=topology,
        export_dir=session_directory,
    )
    return 0


def _main() -> NoReturn:
    exit_code = 0
    is_system_exit = False
    try:
        exit_code = main()
    except SystemExit as exc:
        is_system_exit = True
        exit_code = int(exc.code) if isinstance(exc.code, int) else 0
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        exit_code = 130
    except Exception:
        print(traceback.format_exc())
        exit_code = 1
    finally:
        if not is_system_exit:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            process_array = (ctypes.c_uint * 1)()
            num_processes = kernel32.GetConsoleProcessList(process_array, 1)
            if num_processes < 3:
                input("Press Enter to exit...")
        sys.exit(exit_code)


if __name__ == "__main__":
    _main()
