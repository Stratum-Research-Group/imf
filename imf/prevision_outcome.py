"""PreVision-style product-level outcome prediction helper for MegaGym / SWE-agent."""
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class OutcomePrediction:
    predicted_pass: bool
    confidence: float
    rationale: str


def evaluate_outcome_prediction(pred: OutcomePrediction, actual_pass: bool) -> Dict[str, object]:
    """Compare predicted product-level test outcome against actual verifier result."""
    correct = bool(pred.predicted_pass) == bool(actual_pass)
    brier = ( (pred.confidence if pred.predicted_pass else 1.0 - pred.confidence) - (1.0 if actual_pass else 0.0) ) ** 2
    return {
        "correct": correct,
        "brier_score": round(float(brier), 6),
        "predicted_pass": pred.predicted_pass,
        "actual_pass": actual_pass,
    }


def summarize_outcome_calibration(records: List[Dict[str, object]]) -> Dict[str, float]:
    """Aggregate accuracy and mean Brier score over a batch of outcome predictions."""
    if not records:
        return {"accuracy": 0.0, "mean_brier": 0.0, "count": 0}
    n = len(records)
    return {
        "accuracy": sum(1 for r in records if r["correct"]) / n,
        "mean_brier": sum(float(r["brier_score"]) for r in records) / n,
        "count": n,
    }
