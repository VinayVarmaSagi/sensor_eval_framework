from pathlib import Path
from typing import Dict, Any
import json


class SensorInjector:
    """Replays deterministic recorded sensor streams into the target algorithm."""

    def __init__(self, bridge):
        self.bridge = bridge

    def load_dataset(self, dataset_path: Path) -> Dict[str, Any]:
        with open(dataset_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def replay_and_execute(self, dataset: Dict[str, Any]) -> Dict[str, float]:
        if not self.bridge.connected:
            raise RuntimeError("Cannot inject sensor frames: device not connected.")

        frames = dataset["sensor_frames"]
        profile = dataset["user_profile"]
        duration_hr = dataset["duration_minutes"] / 60.0
        #/ is float division always in python 3, remember // is integer division. 60.0 for showing best practice.

        avg_hr = sum(frame["hr_bpm"] for frame in frames) / len(frames)
        avg_accel = sum(frame["accel_mag_g"] for frame in frames) / len(frames)
        #Python does NOT build an intermediate list in memory! It uses a "generator expression" that feeds each number into sum() one by one on the fly. - Streams one hr_bpm value at a time into a single running total—O(1) extra memory.
        #sum([f["hr_bpm"] for f in frames]) (List Comprehension)

        # Simulated on-device sensor-fusion algorithm output
        estimated_calories = (
            (avg_hr * 0.63 + profile["weight_kg"] * 0.19 + avg_accel * 18.5 - 55.0)
            * duration_hr
            * 7.5
        )
        estimated_vo2 = round(35.0 + (avg_accel * 6.2) - (profile["resting_hr"] * 0.02), 2)
        #Python's built-in round(number, ndigits) function to round the calculated floating-point result to 2 decimal places (e.g., 48.6378 becomes 48.64).

        return {
            "active_calories_kcal": round(estimated_calories, 2),
            "vo2_max_ml_kg_min": estimated_vo2,
        }
