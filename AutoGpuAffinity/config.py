from __future__ import annotations

import logging
import os
from configparser import ConfigParser
from dataclasses import dataclass
from enum import Enum

LOG_CONFIG = logging.getLogger("CONFIG")


class Api(Enum):
    VULKAN = 1
    D3D9 = 2
    D3D11 = 3


@dataclass
class Settings:
    cache_duration: int
    benchmark_duration: int
    trials: int
    custom_cpus: list[int]
    api: Api
    sync_driver_affinity: bool
    skip_confirmation: bool
    gpu_index: int
    disable_implicit_vulkan_layers: bool
    vulkan_backend: str


@dataclass
class MSIAfterburner:
    profile: int
    location: str


@dataclass
class Xperf:
    enabled: bool
    location: str
    save_etls: bool


@dataclass
class BenchmarkDisplay:
    fullscreen: bool
    x_resolution: int
    y_resolution: int
    fps_cap: int
    triple_buffering: bool


class Config:
    def __init__(self, config_path: str) -> None:
        if not os.path.exists(config_path):
            error_msg = f"Config file not found at path: {config_path}"
            LOG_CONFIG.error(error_msg)
            raise FileNotFoundError(error_msg)

        parser = ConfigParser(delimiters="=")
        parser.read(config_path, encoding="utf-8")

        raw_api = parser.get("settings", "api", fallback="3").strip().lower()
        api_map: dict[str, Api] = {
            "1": Api.VULKAN,
            "vulkan": Api.VULKAN,
            "liblava": Api.VULKAN,
            "2": Api.D3D9,
            "d3d9": Api.D3D9,
            "dx9": Api.D3D9,
            "3": Api.D3D11,
            "d3d11": Api.D3D11,
            "dx11": Api.D3D11,
        }
        if raw_api not in api_map:
            raise ValueError(f"Unsupported api '{raw_api}' in config (expected 1/vulkan, 2/d3d9, or 3/d3d11)")

        self.settings = Settings(
            cache_duration=parser.getint("settings", "cache_duration", fallback=5),
            benchmark_duration=parser.getint("settings", "benchmark_duration", fallback=15),
            trials=parser.getint("settings", "trials", fallback=1),
            custom_cpus=Config.str_to_int_array(parser.get("settings", "custom_cpus", fallback="[]")),
            api=api_map[raw_api],
            sync_driver_affinity=parser.getboolean("settings", "sync_driver_affinity", fallback=True),
            skip_confirmation=parser.getboolean("settings", "skip_confirmation", fallback=False),
            gpu_index=parser.getint("settings", "gpu_index", fallback=-1),
            disable_implicit_vulkan_layers=parser.getboolean(
                "settings", "disable_implicit_vulkan_layers", fallback=True
            ),
            vulkan_backend=parser.get("settings", "vulkan_backend", fallback="native").strip().lower(),
        )

        self.msi_afterburner = MSIAfterburner(
            profile=parser.getint("MSI Afterburner", "profile", fallback=0),
            location=parser.get("MSI Afterburner", "location", fallback="").strip().strip('"'),
        )

        self.xperf = Xperf(
            enabled=parser.getboolean("xperf", "enabled", fallback=False),
            location=parser.get("xperf", "location", fallback="").strip().strip('"'),
            save_etls=parser.getboolean("xperf", "save_etls", fallback=False),
        )

        # Support both [benchmark] and legacy [liblava] section names
        disp_section = "benchmark" if parser.has_section("benchmark") else "liblava"
        self.liblava = BenchmarkDisplay(
            fullscreen=parser.getboolean(disp_section, "fullscreen", fallback=False),
            x_resolution=parser.getint(disp_section, "x_resolution", fallback=640),
            y_resolution=parser.getint(disp_section, "y_resolution", fallback=480),
            fps_cap=parser.getint(disp_section, "fps_cap", fallback=0),
            triple_buffering=parser.getboolean(disp_section, "triple_buffering", fallback=False),
        )

    def validate_config(self, max_cpu_index: int | None = None) -> int:
        errors = 0

        if self.settings.cache_duration < 0 or self.settings.benchmark_duration <= 0:
            LOG_CONFIG.error(
                "Invalid durations: cache_duration=%d (must be >= 0), benchmark_duration=%d (must be > 0)",
                self.settings.cache_duration,
                self.settings.benchmark_duration,
            )
            errors += 1

        if self.settings.trials < 1:
            LOG_CONFIG.error("Invalid trials=%d (must be >= 1)", self.settings.trials)
            errors += 1

        if self.settings.vulkan_backend not in ("native", "liblava"):
            LOG_CONFIG.error(
                "Invalid vulkan_backend='%s' (expected 'native' or 'liblava')",
                self.settings.vulkan_backend,
            )
            errors += 1

        if self.liblava.x_resolution <= 0 or self.liblava.y_resolution <= 0:
            LOG_CONFIG.error(
                "Invalid resolution %dx%d", self.liblava.x_resolution, self.liblava.y_resolution
            )
            errors += 1

        if self.liblava.fps_cap < 0:
            LOG_CONFIG.error("Invalid fps_cap=%d (must be >= 0)", self.liblava.fps_cap)
            errors += 1

        if self.xperf.enabled and (not self.xperf.location or not os.path.exists(self.xperf.location)):
            LOG_CONFIG.error("xperf is enabled but executable was not found: %s", self.xperf.location)
            errors += 1

        if self.msi_afterburner.profile > 0 and (
            not self.msi_afterburner.location or not os.path.exists(self.msi_afterburner.location)
        ):
            LOG_CONFIG.error(
                "MSI Afterburner profile %d configured but executable not found: %s",
                self.msi_afterburner.profile,
                self.msi_afterburner.location,
            )
            errors += 1

        if max_cpu_index is not None and self.settings.custom_cpus:
            invalid = [c for c in self.settings.custom_cpus if not (0 <= c <= max_cpu_index)]
            if invalid:
                LOG_CONFIG.error(
                    "Invalid CPUs in custom_cpus %s (valid range: 0..%d)", invalid, max_cpu_index
                )
                errors += 1

        return 1 if errors else 0

    @staticmethod
    def str_to_int_array(str_array: str) -> list[int]:
        cleaned = str_array.strip()
        if not cleaned or cleaned == "[]":
            return []

        if cleaned.startswith("[") and cleaned.endswith("]"):
            cleaned = cleaned[1:-1].strip()
        if not cleaned:
            return []

        parsed_list: list[int] = []
        for raw_item in cleaned.split(","):
            item = raw_item.strip()
            if not item:
                continue
            if ".." in item:
                parts = item.split("..", 1)
                lower, upper = int(parts[0].strip()), int(parts[1].strip())
                if lower > upper:
                    raise ValueError(f"Invalid CPU range '{item}': lower > upper")
                parsed_list.extend(range(lower, upper + 1))
            else:
                parsed_list.append(int(item))

        return parsed_list
