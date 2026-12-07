"""Search Pathology Diagnosis (arXiv:2612.05687v1) for MCTS / Lean tactic search."""
from typing import Dict, Sequence


def diagnose_search_trace(
    states: Sequence[str],
    dead_ends: Sequence[bool],
    rewards: Sequence[float],
) -> Dict[str, object]:
    """
    Diagnose search pathologies from an automated discovery trace:
      - cycle_rate: fraction of visited states that repeat an earlier state
      - dead_end_rate: fraction of steps ending in a dead end
      - premature_convergence: True if rewards plateau early with zero variance
    """
    n = len(states)
    if n == 0:
        return {"cycle_rate": 0.0, "dead_end_rate": 0.0, "premature_convergence": False, "pathologies": []}
    unique = len(set(states))
    cycle_rate = (n - unique) / n
    dead_end_rate = (sum(1 for d in dead_ends if d) / len(dead_ends)) if dead_ends else 0.0
    premature = len(rewards) >= 4 and len(set(round(r, 6) for r in rewards[-4:])) == 1 and rewards[-1] < 1.0
    pathologies = []
    if cycle_rate > 0.25:
        pathologies.append("state_cycling")
    if dead_end_rate > 0.5:
        pathologies.append("high_dead_end_rate")
    if premature:
        pathologies.append("premature_convergence")
    return {
        "cycle_rate": round(cycle_rate, 4),
        "dead_end_rate": round(dead_end_rate, 4),
        "premature_convergence": premature,
        "pathologies": pathologies,
    }
