"""Compares a changed prompt with the full one on the same cases."""
import random
from statistics import mean


def effect(full, changed, n=5000, seed=3):
    """full and changed: {case_id: [0 or 1 for each repeat]}. Positive means the change made the agent better."""
    cases = sorted(set(full) & set(changed))
    diffs = [mean(changed[c]) - mean(full[c]) for c in cases]
    rng = random.Random(seed)
    # Whole cases are resampled, because repeats of one case are not independent.
    boot = sorted(mean(rng.choices(diffs, k=len(diffs))) for _ in range(n))
    d, lo, hi = mean(diffs), boot[int(n * 0.025)], boot[int(n * 0.975) - 1]
    verdict = "works" if hi < 0 and d <= -0.1 else "hurts" if lo > 0 and d >= 0.1 else "no_clear_effect"
    return {"cases": len(cases), "change": round(d, 3), "ci95": [round(lo, 3), round(hi, 3)], "removed_line": verdict}
