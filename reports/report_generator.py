import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List



def generate_summary_report(exit_code: int, device: str, report_path: Path) -> Path:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "target_device": device,
        "status": "PASS" if exit_code == 0 else "FAIL",
        "pytest_exit_code": exit_code,
    }
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    #"Take summary (the what) and write it into f (the where).with 2 spaces of indent per nested level"
    return report_path

    #in real time during parallel run - mutiple tests may run at same time and corrupt the report file. so ideally each worker should write its file and then the controller will merge entire file in pytest fixture
    #"To eliminate file-lock contention and race conditions across pytest-xdist workers, each worker writes atomically to a worker_id-suffixed file (eval_summary_gw0.json), and the controller merges them into a single unified JSON report inside pytest_sessionfinish."

def write_worker_report(
    results: List[Dict[str, Any]],
    worker_id: str = "master",
    output_dir: str = "reports",
) -> Path:
    """Atomically writes one worker's test results to reports/eval_summary_<worker_id>.json."""
    report_dir = Path(output_dir)
    report_dir.mkdir(parents=True, exist_ok=True)

    target_path = report_dir / f"eval_summary_{worker_id}.json"
    temp_path = target_path.with_suffix(".tmp")

    payload = {
        "worker_id": worker_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "results": results,
    }

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    temp_path.replace(target_path)  # Atomic rename prevents half-written files
    return target_path

def merge_worker_reports(output_dir: str = "reports") -> Path:
    """Merges all eval_summary_*.json worker files into one unified eval_summary.json."""
    report_dir = Path(output_dir)
    merged_results: List[Dict[str, Any]] = []

    for worker_file in sorted(report_dir.glob("eval_summary_*.json")):
        if worker_file.name == "eval_summary.json":
            continue
        with open(worker_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            merged_results.extend(data.get("results", []))
        worker_file.unlink()  # Delete temporary worker file after merging

    final_path = report_dir / "eval_summary.json"
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_tests": len(merged_results),
        "passed": sum(1 for r in merged_results if r.get("status") == "PASSED"),
        "failed": sum(1 for r in merged_results if r.get("status") != "PASSED"),
        "results": merged_results,
    }

    with open(final_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return final_path