from typing import Dict, Any
from evaluators.base_evaluator import BaseEvaluator, EvaluationResult


class CalorieAndVO2Evaluator(BaseEvaluator):
    """Evaluates active calorie MAPE and VO2 max MAE against release thresholds."""

    def evaluate(
        self,
        actual: Dict[str, Any],
        expected: Dict[str, Any],
        thresholds: Dict[str, Any],
    ) -> EvaluationResult:
        exp_cal = expected["active_calories_kcal"]
        act_cal = actual["active_calories_kcal"]
        cal_mape = abs(act_cal - exp_cal) / exp_cal * 100.0

        exp_vo2 = expected["vo2_max_ml_kg_min"]
        act_vo2 = actual["vo2_max_ml_kg_min"]
        vo2_mae = abs(act_vo2 - exp_vo2)

        max_cal_mape = thresholds["algorithms"]["active_calories"]["max_mape_pct"]
        max_vo2_mae = thresholds["algorithms"]["vo2_max"]["max_mae_ml_kg_min"]

        cal_ok = cal_mape <= max_cal_mape
        vo2_ok = vo2_mae <= max_vo2_mae
        passed = cal_ok and vo2_ok

        details = (
            f"Calories: actual={act_cal}, expected={exp_cal}, MAPE={cal_mape:.2f}% (limit {max_cal_mape}%); "
            f"VO2Max: actual={act_vo2}, expected={exp_vo2}, MAE={vo2_mae:.2f} (limit {max_vo2_mae})"
        )
        return EvaluationResult(
            passed=passed,
            metrics={"calorie_mape_pct": round(cal_mape, 2), "vo2_mae": round(vo2_mae, 2)},
            details=details,
        )
