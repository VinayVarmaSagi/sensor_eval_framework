from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class EvaluationResult:
    passed: bool
    metrics: Dict[str, float]
    details: str


class BaseEvaluator(ABC):
    """Standard contract for all health and fitness algorithm evaluators."""

    @abstractmethod
    def evaluate(
        self,
        actual: Dict[str, Any],
        expected: Dict[str, Any],
        thresholds: Dict[str, Any],
    ) -> EvaluationResult:
        raise NotImplementedError
