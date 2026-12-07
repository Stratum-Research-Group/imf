from imf.prevision_outcome import (
    OutcomePrediction,
    evaluate_outcome_prediction,
    summarize_outcome_calibration,
)


def test_prevision_outcome_calibration():
    r1 = evaluate_outcome_prediction(OutcomePrediction(True, 0.9, "all tests pass"), True)
    r2 = evaluate_outcome_prediction(OutcomePrediction(False, 0.8, "syntax error"), False)
    r3 = evaluate_outcome_prediction(OutcomePrediction(True, 0.7, "risky"), False)
    assert r1["correct"] is True
    assert r2["correct"] is True
    assert r3["correct"] is False
    summary = summarize_outcome_calibration([r1, r2, r3])
    assert summary["count"] == 3
    assert 0.6 < summary["accuracy"] < 0.7
    assert summary["mean_brier"] > 0.0


def test_megagym_prevision_flag_help():
    import subprocess, sys
    res = subprocess.run([sys.executable, "scripts/run_megagym_pipeline.py", "--help"], capture_output=True, text=True, timeout=15)
    assert res.returncode == 0
    assert "--prevision" in res.stdout


def test_prevision_outcome_empty():
    s = summarize_outcome_calibration([])
    assert s == {"accuracy": 0.0, "mean_brier": 0.0, "count": 0}
