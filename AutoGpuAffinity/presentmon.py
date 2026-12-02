from __future__ import annotations

import logging
import os
import subprocess
import sys
from dataclasses import dataclass

import consts

LOG_PM = logging.getLogger("PRESENTMON")


@dataclass
class PresentMonBinary:
    path: str
    is_v2: bool
    version: str


def detect_presentmon(bin_dir: str = "bin\\PresentMon") -> PresentMonBinary:
    """Select the best available PresentMon binary for this Windows version."""
    winver = sys.getwindowsversion()
    is_win10_plus_client = winver.major >= 10 and winver.product_type != 3

    candidates: list[tuple[str, bool, str]] = (
        [
            ("PresentMon-2.6.0-x64.exe", True, "2.6.0"),
            ("PresentMon-1.10.0-x64.exe", False, "1.10.0"),
            ("PresentMon-1.6.0-x64.exe", False, "1.6.0"),
        ]
        if is_win10_plus_client
        else [
            ("PresentMon-1.6.0-x64.exe", False, "1.6.0"),
            ("PresentMon-1.10.0-x64.exe", False, "1.10.0"),
        ]
    )

    for filename, is_v2, version in candidates:
        full_path = os.path.join(bin_dir, filename)
        if os.path.exists(full_path):
            return PresentMonBinary(path=full_path, is_v2=is_v2, version=version)

    raise FileNotFoundError(
        f"No PresentMon executable found in '{bin_dir}'. Expected PresentMon-2.6.0-x64.exe or 1.10.0."
    )


def terminate_existing_sessions(pm: PresentMonBinary) -> None:
    flag = "--terminate_existing_session" if pm.is_v2 else "-terminate_existing"
    try:
        subprocess.run(
            [pm.path, flag],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def capture_frames(
    pm: PresentMonBinary,
    duration_sec: int,
    output_csv: str,
    process_id: int | None = None,
    process_name: str | None = None,
    circular_buffer_size: int = consts.DEFAULT_CIRCULAR_BUFFER_SIZE,
) -> tuple[bool, str]:
    """Run a timed PresentMon capture targeting process_id (preferred) or process_name."""
    if os.path.exists(output_csv):
        os.remove(output_csv)

    if pm.is_v2:
        cmd = [
            pm.path,
            "--stop_existing_session",
            "--no_console_stats",
            "--set_circular_buffer_size",
            str(circular_buffer_size),
            "--timed",
            str(duration_sec),
            "--output_file",
            output_csv,
            "--terminate_after_timed",
        ]
        if process_id is not None:
            cmd.extend(["--process_id", str(process_id)])
        elif process_name:
            cmd.extend(["--process_name", process_name])
    else:
        cmd = [
            pm.path,
            "-stop_existing_session",
            "-no_top",
            "-timed",
            str(duration_sec),
            "-output_file",
            output_csv,
            "-terminate_after_timed",
        ]
        if process_id is not None:
            cmd.extend(["-process_id", str(process_id)])
        elif process_name:
            cmd.extend(["-process_name", process_name])

    timeout_sec = max(30, duration_sec + 25)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired:
        terminate_existing_sessions(pm)
        return False, f"PresentMon timed out after {timeout_sec}s"
    except OSError as exc:
        return False, f"Failed to launch PresentMon: {exc}"

    stderr_txt = (proc.stderr or "").strip()
    stdout_txt = (proc.stdout or "").strip()
    if "overflowed present events" in stderr_txt.lower() or "overflowed present events" in stdout_txt.lower():
        LOG_PM.warning("PresentMon reported buffer overflow; consider increasing circular_buffer_size")

    if proc.returncode != 0:
        detail = stderr_txt or stdout_txt or f"exit code {proc.returncode}"
        return False, f"PresentMon failed ({detail})"

    if not os.path.exists(output_csv):
        return False, "PresentMon completed but no CSV was created (0 frames captured for target process)"

    if os.path.getsize(output_csv) == 0:
        return False, "PresentMon created an empty CSV file (0 bytes)"

    return True, ""
