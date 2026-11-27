#!/usr/bin/env python3
import argparse
from pathlib import Path
import sys
import pytest

from reports.report_generator import generate_summary_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Sensing & Algorithms Evaluation Pipeline")
    parser.add_argument("--device", default="watch_s10", help="Target device key in config/devices_dev.yaml")
    args = parser.parse_args()

    pytest_args = ["tests", f"--device={args.device}", "-v"]
    exit_code = pytest.main(pytest_args)

    report_file = generate_summary_report(
        exit_code=exit_code,
        device=args.device,
        report_path=Path("reports/latest_summary.json"),
    )
    print(f"Summary report written to: {report_file}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
