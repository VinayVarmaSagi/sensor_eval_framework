# Sensor & Algorithm Evaluation Framework (`sensor_eval_framework`)

A modular Python + `pytest` SDET framework designed for **Systems & Algorithms Evaluation** on wearable health and fitness platforms.

## Architecture
- `config/qa/devices_qa.yaml` — Hardware profiles, OS versions, and UDIDs.
- `config/qa/thresholds_qa.yaml` — Algorithmic accuracy gates and system power/memory budgets.
- `data/golden_datasets/` — Recorded sensor streams (IMU/PPG) + ground truth reference data.
- `core/device_bridge.py` — Hardware abstraction layer (CLI / simulator / device control).
- `core/sensor_injector.py` — Deterministic sensor replay engine.
- `core/telemetry_profiler.py` — Background CPU, RAM, and battery drain profiler.
- `evaluators/base_evaluator.py` — Abstract evaluator contract.
- `evaluators/calorie_evaluator.py` — Domain accuracy metrics (MAPE, MAE).
- `tests/conftest.py` — Pytest fixtures for device lifecycle, thresholds, and failure artifacts.
- `tests/test_workout_algos.py` — Parametrized functional and system-level regression tests.
- `reports/report_generator.py` — JSON executive summary generator.
- `run_pipeline.py` — CLI entry point for local and CI/CD runs.

## Quick Start
```bash
pip install -r requirements.txt
python run_pipeline.py --device watch_s10
```
