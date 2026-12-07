from imf.search_pathology import diagnose_search_trace


def test_diagnose_search_trace_pathologies():
    res = diagnose_search_trace(
        states=["s0", "s1", "s0", "s1", "s0"],
        dead_ends=[False, True, True, True, True],
        rewards=[0.1, 0.2, 0.2, 0.2, 0.2],
    )
    assert res["cycle_rate"] > 0.25
    assert res["dead_end_rate"] > 0.5
    assert res["premature_convergence"] is True
    assert set(res["pathologies"]) == {"state_cycling", "high_dead_end_rate", "premature_convergence"}


def test_search_pathology_healthy_trace():
    res = diagnose_search_trace(
        states=["s0", "s1", "s2", "s3"],
        dead_ends=[False, False, False, False],
        rewards=[0.1, 0.4, 0.7, 1.0],
    )
    assert res["cycle_rate"] == 0.0
    assert res["dead_end_rate"] == 0.0
    assert res["premature_convergence"] is False
    assert res["pathologies"] == []
