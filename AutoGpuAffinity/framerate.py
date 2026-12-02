from __future__ import annotations

import csv
import math
from dataclasses import dataclass


@dataclass
class FrameStats:
    frame_count: int
    duration_ms: float
    max_fps: float
    avg_fps: float
    min_fps: float
    fps_stdev: float
    mean_frametime_ms: float
    frametime_stdev_ms: float
    p1_fps: float
    p01_fps: float
    p001_fps: float
    p0005_fps: float
    low1_fps: float
    low01_fps: float
    low001_fps: float
    low0005_fps: float


@dataclass
class AggregatedStats:
    cpu: int
    trials: int
    total_frames: int
    max_fps: float
    avg_fps: float
    min_fps: float
    fps_stdev: float
    mean_frametime_ms: float
    frametime_stdev_ms: float
    p1_fps: float
    p01_fps: float
    p001_fps: float
    p0005_fps: float
    low1_fps: float
    low01_fps: float
    low001_fps: float
    low0005_fps: float
    avg_fps_cv_pct: float


class Fps:
    """Frametime and FPS statistical calculator."""

    def __init__(self, frametimes: list[float]) -> None:
        valid = [ft for ft in frametimes if ft > 0.0 and math.isfinite(ft)]
        if not valid:
            raise ValueError("No valid positive frametime samples found")

        self.frametimes = valid
        self.sorted_frametimes = sorted(valid, reverse=True)  # descending: worst (longest) first
        self.total = sum(valid)
        self.length = len(valid)
        self.mean_ft = self.total / self.length
        self.mean = 1000.0 / self.mean_ft

    def lows(self, value: float) -> float:
        """Time-weighted X% low FPS (average FPS of the slowest X% of total frame time)."""
        threshold = (value / 100.0) * self.total
        current_total = 0.0
        for frametime in self.sorted_frametimes:
            current_total += frametime
            if current_total >= threshold:
                return 1000.0 / frametime
        return 1000.0 / self.sorted_frametimes[-1]

    def percentile(self, value: float) -> float:
        idx = max(0, min(self.length - 1, math.ceil((value / 100.0) * self.length) - 1))
        return 1000.0 / self.sorted_frametimes[idx]

    def stdev(self) -> float:
        """Sample standard deviation of instantaneous FPS."""
        if self.length < 2:
            return 0.0
        inst_fps = [1000.0 / ft for ft in self.frametimes]
        arith_mean = sum(inst_fps) / self.length
        squared_deviations = sum((fps - arith_mean) ** 2 for fps in inst_fps)
        return math.sqrt(squared_deviations / (self.length - 1))

    def frametime_stdev(self) -> float:
        """Sample standard deviation of frametimes in milliseconds."""
        if self.length < 2:
            return 0.0
        squared_deviations = sum((ft - self.mean_ft) ** 2 for ft in self.frametimes)
        return math.sqrt(squared_deviations / (self.length - 1))

    def maximum(self) -> float:
        return 1000.0 / self.sorted_frametimes[-1]

    def minimum(self) -> float:
        return 1000.0 / self.sorted_frametimes[0]

    def average(self) -> float:
        return self.mean

    def to_stats(self) -> FrameStats:
        return FrameStats(
            frame_count=self.length,
            duration_ms=self.total,
            max_fps=self.maximum(),
            avg_fps=self.average(),
            min_fps=self.minimum(),
            fps_stdev=self.stdev(),
            mean_frametime_ms=self.mean_ft,
            frametime_stdev_ms=self.frametime_stdev(),
            p1_fps=self.percentile(1.0),
            p01_fps=self.percentile(0.1),
            p001_fps=self.percentile(0.01),
            p0005_fps=self.percentile(0.005),
            low1_fps=self.lows(1.0),
            low01_fps=self.lows(0.1),
            low001_fps=self.lows(0.01),
            low0005_fps=self.lows(0.005),
        )


def parse_presentmon_csv(csv_path: str) -> list[float]:
    """Parse MsBetweenPresents from a PresentMon v1 or v2 CSV file."""
    frametimes: list[float] = []
    with open(csv_path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames:
            raise ValueError(f"CSV file has no header: {csv_path}")

        col_name = None
        for field in reader.fieldnames:
            if field and field.strip().lower() == "msbetweenpresents":
                col_name = field
                break
        if col_name is None:
            raise ValueError(f"Missing 'MsBetweenPresents' column in {csv_path}")

        for row in reader:
            raw_val = row.get(col_name)
            if not raw_val or raw_val == "NA":
                continue
            try:
                val = float(raw_val)
            except ValueError:
                continue
            if val > 0.0 and math.isfinite(val):
                frametimes.append(val)

    if not frametimes:
        raise ValueError(f"CSV contains 0 valid frame samples: {csv_path}")
    return frametimes


def aggregate_trials(cpu: int, trial_stats: list[FrameStats]) -> AggregatedStats:
    """Aggregate multiple trial FrameStats for a single CPU."""
    if not trial_stats:
        raise ValueError(f"No trial stats to aggregate for CPU {cpu}")

    n = len(trial_stats)
    avg_fps_list = [t.avg_fps for t in trial_stats]
    mean_avg_fps = sum(avg_fps_list) / n
    if n > 1 and mean_avg_fps > 0:
        var = sum((x - mean_avg_fps) ** 2 for x in avg_fps_list) / (n - 1)
        cv_pct = (math.sqrt(var) / mean_avg_fps) * 100.0
    else:
        cv_pct = 0.0

    def _mean(attr: str) -> float:
        return sum(getattr(t, attr) for t in trial_stats) / n

    return AggregatedStats(
        cpu=cpu,
        trials=n,
        total_frames=sum(t.frame_count for t in trial_stats),
        max_fps=_mean("max_fps"),
        avg_fps=mean_avg_fps,
        min_fps=_mean("min_fps"),
        fps_stdev=_mean("fps_stdev"),
        mean_frametime_ms=_mean("mean_frametime_ms"),
        frametime_stdev_ms=_mean("frametime_stdev_ms"),
        p1_fps=_mean("p1_fps"),
        p01_fps=_mean("p01_fps"),
        p001_fps=_mean("p001_fps"),
        p0005_fps=_mean("p0005_fps"),
        low1_fps=_mean("low1_fps"),
        low01_fps=_mean("low01_fps"),
        low001_fps=_mean("low001_fps"),
        low0005_fps=_mean("low0005_fps"),
        avg_fps_cv_pct=cv_pct,
    )
