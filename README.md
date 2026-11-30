# sensor_eval_framework

A modular, data-driven `pytest` automation framework for validating wearable sensor algorithms (e.g., active calories, VO2 Max, heart-rate zones) alongside system-level telemetry budgets (RAM, CPU, and hourly battery drain).

## High-Level End-to-End Execution Flow

```text
1. CLI & Config Resolution (--env qa --device watch_s10)
        │
        ▼
2. Session Hardware Setup (conftest.py -> DeviceBridge)
   • Loads device profile (UDID, OS, architecture) & environment thresholds
   • Connects to target device & verifies pre-flight battery/thermal readiness
        │
        ▼
3. Data-Driven Replay & Profiling (test_workout_algos.py)
   • Parametrizes across golden sensor datasets (running_vo2_01.json, hiit_workout_02.json)
   • SensorInjector replays IMU/PPG frames while TelemetryProfiler tracks RAM, CPU & battery
        │
        ▼
4. Dual-Gate Evaluation (evaluators/ & thresholds.yaml)
   • Gate 1 (Accuracy): Asserts MAE / MAPE against ground-truth labels
   • Gate 2 (System): Asserts peak RAM, avg CPU %, and battery drain stay within budget
        │
        ▼
5. Failure Capture & Parallel Reporting (pytest hooks & report_generator.py)
   • On failure: pytest_runtest_makereport auto-collects sysdiagnose logs before teardown
   • On finish: Worker-isolated JSON reports merge into reports/eval_summary.json
```

## Project Structure

```text
sensor_eval_framework/
├── config/
│   ├── dev/
│   │   ├── devices_dev.yaml        # Hardware profiles for rapid dev testing
│   │   └── thresholds_dev.yaml     # Relaxed accuracy & resource budgets
│   └── qa/
│       ├── devices_qa.yaml         # Target QA hardware matrix (watch_s10, watch_ultra2)
│       └── thresholds_qa.yaml      # Strict release sign-off gates
├── core/
│   ├── device_bridge.py            # Hardware/simulator connection & readiness abstraction
│   ├── sensor_injector.py          # Deterministic sensor waveform replay engine
│   └── telemetry_profiler.py       # Context-managed CPU, RAM & battery drain profiler
├── data/
│   └── golden_datasets/            # Recorded sensor streams & ground-truth baselines
├── evaluators/
│   ├── base_evaluator.py           # Abstract evaluator interface & EvaluationResult model
│   └── calorie_evaluator.py        # MAE / MAPE accuracy computation
├── reports/
│   └── report_generator.py         # Atomic worker-safe JSON reporting & session merge
├── tests/
│   ├── conftest.py                 # CLI flags (--env, --device), session/function fixtures & hooks
│   └── test_workout_algos.py       # Parametrized end-to-end algorithm & telemetry tests
├── pytest.ini                      # Python path, strict markers & live CLI logging config
└── requirements.txt                # Framework dependencies (pytest, pytest-xdist, pyyaml)
```

## Key Architectural Highlights

* **M × N Hardware-to-Dataset Decoupling:** Device specs (`devices_*.yaml`) and recorded sensor streams (`golden_datasets/*.json`) are completely independent and mapped dynamically at runtime via `pytest` fixtures.
* **Environment-Specific Quality Gates:** Switch seamlessly between `dev`, `qa`, and `release` thresholds via `--env` without modifying test code.
* **Automated Failure Triage:** A `tryfirst=True, hookwrapper=True` `pytest_runtest_makereport` hook intercepts test failures during the `call` phase and captures device `sysdiagnose` archives before teardown resets state.
* **Parallel-Safe Execution (`pytest-xdist`):** Workers write atomically to isolated `eval_summary_<worker_id>.json` files and merge cleanly in `pytest_sessionfinish` without file-lock contention.

## Quick Start

### 1. Set Up Virtual Environment & Install Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run the Test Suite
```bash
# Run default dev configuration
pytest

# Run strict QA gates on Apple Watch Ultra 2
pytest --env qa --device watch_ultra2

# Run only fast smoke tests across parallel workers
pytest -m smoke -n 2 --env qa
```

### 3. Inspect Output Artifacts
* **Unified JSON Summary:** `reports/eval_summary.json`
* **Failure Diagnostics (on test failure):** `reports/artifacts/`
