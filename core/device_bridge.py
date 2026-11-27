from dataclasses import dataclass
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

@dataclass
class DeviceConfig:
    key: str
    name: str
    udid: str
    os_version: str
    architecture: str
    simulated: bool = True
#this converts dictionary to DeviceConfig object so the rest of your framework can access fields via clean dot-notation (cfg.udid) instead of fragile dictionary string lookups (cfg["udid"]).
# If a required key like udid is missing from your YAML file—or if an unknown typo key like os_versoin is present—Python immediately raises a clear TypeError right at startup instead of failing halfway through a test.
#In Python, @dataclass is a decorator specifically built for classes whose main job is holding structured data. Compared to a raw dict, it gives you four major advantages
#1.no need to remember keys, we can just access using object. and it shows ssuggestions
#2.type error Caught immediately by your IDE and at instantiation, fails profile["uddi"] fails silently or crashes late if python dictionary is used
#3.Explicitly documents str vs. bool
#4.f you also add @dataclass(frozen=True), the object becomes immutable (read-only), guaranteeing that no test or helper function can accidentally overwrite cfg.udid mid-run.
#simulated: bool = True is default if the value is not specified.
#why not use pydantic instead of data class.

#in single-process pytest, device_bridge acts as a lazy-initialized session singleton. When using pytest-xdist (pytest -n 4), it becomes a "per-worker singleton" (1 instance per worker process, so 4 separate instances total across 4 workers).
class DeviceBridge:
    """Hardware abstraction layer wrapping xcrun / devicectl / internal daemons."""
    #I simulated the hardware layer locally so the framework runs deterministically in CI without physical watches, while keeping DeviceBridge cleanly abstracted so real devicectl / Instruments calls drop right in for hardware-in-the-loop runs"

    def __init__(self, device: DeviceConfig):
        self.device = device
        self.connected = False

    def connect(self) -> None:
        logger.info("Connecting to %s (%s)", self.device.name, self.device.udid)
        self.connected = True

    def check_thermal_and_battery_readiness(self, min_battery_pct: int = 50) -> Dict[str, Any]:
        if not self.connected:
            raise RuntimeError("Device must be connected before health check.")
        return {"battery_pct": 92, "thermal_state": "nominal", "ready": True}

    def collect_sysdiagnose(self, output_dir: str) -> str:
        path = f"{output_dir}/sysdiagnose_{self.device.key}.log"
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"Mock sysdiagnose captured for {self.device.udid}\n")
        return path

    def disconnect(self) -> None:
        logger.info("\nDisconnecting from %s", self.device.name)
        self.connected = False