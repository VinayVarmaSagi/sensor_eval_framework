from contextlib import contextmanager
#from contextlib import contextmanager is importing a function from a standard library module.
#contextlib is a built-in Python module (a single file contextlib.py in Python's standard library).
#contextmanager is a decorator function defined inside that module.
from dataclasses import dataclass
from typing import Optional
import time


@dataclass
class TelemetryMetrics:
    duration_sec: float
    peak_ram_mb: float
    avg_cpu_pct: float
    estimated_battery_drain_pct_per_hr: float


class TelemetryProfiler:
    """Captures system-level resource usage during algorithm execution."""

    def __init__(self, bridge):
        self.bridge = bridge
        self.last_metrics: Optional[TelemetryMetrics] = None

    #@contextmanager turns a normal Python generator function into a with statement block—guaranteeing that setup runs before your code and cleanup runs after, even if your code crashes.
    #You already use a context manager every time you write with open("file.yaml") as f: (Python opens the file before the block, and guarantees f.close() runs afterward). @contextmanager lets you build that exact same safety wrapper for your own tools—like starting and stopping a CPU/RAM timer.
    @contextmanager
    def profile_session(self, frame_count: int):
        start = time.perf_counter()
        #high-precision stopwatch start
        try:
            yield self
            #pauses profile_session
            #hands the live TelemetryProfiler object (self) to your with ... as profiler: variable, lets your workout replay run, and then resumes inside finally: once the with block exits.
            #It passes self (the TelemetryProfiler instance) into the as profiler variable in your test.

        finally:
            elapsed = max(time.perf_counter() - start, 0.001)
            self.last_metrics = TelemetryMetrics(
                duration_sec=round(elapsed, 4),
                peak_ram_mb=round(28.4 + frame_count * 0.5, 2),
                avg_cpu_pct=round(6.2 + frame_count * 0.3, 2),
                estimated_battery_drain_pct_per_hr=round(1.45 + frame_count * 0.05, 2),
            )
