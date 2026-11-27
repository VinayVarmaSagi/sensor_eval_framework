from pathlib import Path
import pytest

from evaluators.calorie_evaluator import CalorieAndVO2Evaluator

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "golden_datasets"
DATASETS = sorted(DATA_DIR.glob("*.json"))
#DATA_DIR.glob("*.json") scans that folder and finds every file ending in .json.
# sorted(...) orders them alphabetically (so pytest always runs tests in a predictable, deterministic order—especially critical when using pytest-xdist parallel workers, which require identical test collection order across processes).
# DATASETS becomes a Python list containing two Path objects:
#[
#    Path("/Users/vinayvarmasagi/Downloads/sensor_eval_framework/data/golden_datasets/hiit_workout_02.json"),
#    Path("/Users/vinayvarmasagi/Downloads/sensor_eval_framework/data/golden_datasets/running_vo2_01.json"),
#]
#DATASETS does NOT hold the JSON contents yet (no heart-rate frames or ground-truth numbers are loaded in memory at this line)—it only holds the file paths to those JSON files. The actual JSON contents are opened and parsed later when @pytest.mark.parametrize("dataset_path", DATASETS) passes each Path object into your test function one by one.

#@pytest.mark.parametrize("dataset_path", DATASETS, ids=lambda p: p.stem) tells pytest to run the test function once for every Path object in DATASETS, passing each path into the dataset_path parameter and giving each test run a clean, readable name in the terminal.
#ids control the label pytest prints for each test case iteration
#lambda p: p.stem is a one-line anonymous Python function: - p receives each Path object from DATASETS (e.g., Path("/Users/.../running_vo2_01.json")). p.stem is a built-in pathlib.Path property that strips off both the folder path and the .json extension—returning just "running_vo2_01".
#Use lambda when the logic fits cleanly in one short expression (like u["name"] or p.stem). If you need if/else branches or multiple lines, write a regular def helper function instead.
#Use pytest.param(...) inside @pytest.mark.parametrize when a single item in your test list needs its own custom marker (like xfail or skip) or custom test ID without affecting the rest of the list.
#Normally, @pytest.mark.smoke placed above a test function applies to all parametrized cases. pytest.param lets you target individual rows inside the list.
@pytest.mark.parametrize("dataset_path", DATASETS, ids=lambda p: p.stem)
def test_workout_algorithm_accuracy_and_system_budgets(
    dataset_path,
    sensor_injector,
    telemetry_profiler,
    thresholds,
):
    dataset = sensor_injector.load_dataset(dataset_path)
    frame_count = len(dataset["sensor_frames"])

    with telemetry_profiler.profile_session(frame_count=frame_count) as profiler:
        actual_outputs = sensor_injector.replay_and_execute(dataset)

    # 1. Algorithmic Accuracy Gate
    evaluator = CalorieAndVO2Evaluator()
    eval_result = evaluator.evaluate(
        actual=actual_outputs,
        expected=dataset["ground_truth"],
        thresholds=thresholds,
    )
    assert eval_result.passed, f"[{dataset['dataset_id']}] Accuracy regression: {eval_result.details}"

    # 2. System-Level Performance & Power Gate
    sys_limits = thresholds["system_budgets"]
    metrics = profiler.last_metrics
    assert metrics is not None

    assert (
        metrics.peak_ram_mb <= sys_limits["max_peak_ram_mb"]
    ), f"RAM budget exceeded: {metrics.peak_ram_mb}MB > {sys_limits['max_peak_ram_mb']}MB"

    assert (
        metrics.avg_cpu_pct <= sys_limits["max_avg_cpu_pct"]
    ), f"CPU budget exceeded: {metrics.avg_cpu_pct}% > {sys_limits['max_avg_cpu_pct']}%"

    assert (
        metrics.estimated_battery_drain_pct_per_hr <= sys_limits["max_battery_drain_pct_per_hr"]
    ), (
        f"Power budget exceeded: {metrics.estimated_battery_drain_pct_per_hr}%/hr > "
        f"{sys_limits['max_battery_drain_pct_per_hr']}%"
    )
