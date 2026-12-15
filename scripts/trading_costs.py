"""Compute the two-rule illustration and summarize the paired simulation scores.

Run python trading_costs.py [trading-regret.csv] with Python 3.11 or newer.
The simulation CSV stores maximum regret in unscaled payoff units.
"""
from collections import defaultdict
from csv import DictReader
from math import erfc, expm1, isfinite, pi, sqrt
from pathlib import Path
from statistics import mean, stdev
import sys

DATA = Path(__file__).resolve().parents[1] / "data/trading-regret.csv"
LABELS = {
    "stable": "Stable signals and costs",
    "correlated_cost": "Cost linked to signal",
    "fast_signal_decays": "Fast signal disappears",
    "independent_cost": "Independent cost variation",
}


def expected_regret(noise, gain=0.1):
    """Fixed and randomized regret at cost span 1 and Gaussian estimation noise."""
    if noise < 0 or not isfinite(noise) or not 0 <= gain <= 1:
        raise ValueError("Use a finite nonnegative standard deviation and gain in [0,1].")
    if noise == 0:
        return min(gain, 1 - gain), gain * (1 - gain)

    def tail(t):
        return erfc(t / (noise * sqrt(2))) / 2

    def capped(cap):
        # Expected size of one side of the noise, capped when p hits zero or one.
        z = cap / noise
        return cap * tail(cap) - noise * expm1(-z * z / 2) / sqrt(2 * pi)

    fixed = gain + (1 - 2 * gain) * tail(0.5 - gain)
    randomized = gain * (1 - gain) + gain * capped(gain) + (1 - gain) * capped(1 - gain)
    return fixed, randomized


def curves():
    return [(i / 1000, *expected_regret(i / 1000)) for i in range(251)]


def paired_summary(path=DATA):
    """Paired differences and pointwise normal intervals, in thousandths."""
    grouped = defaultdict(dict)
    with Path(path).open(encoding="ascii", newline="") as source:
        for row in DictReader(source):
            scenario, seed = row["scenario"], int(row["seed"])
            if scenario not in LABELS or seed in grouped[scenario]:
                raise ValueError("Unknown scenario or duplicate seed")
            pair = tuple(1000 * float(row[k]) for k in ("fixed", "randomized"))
            if any(not isfinite(v) or v < 0 for v in pair):
                raise ValueError("Regrets must be finite and nonnegative")
            grouped[scenario][seed] = pair
    for key, label in LABELS.items():
        values = grouped[key].values()
        if len(values) != 240:
            raise ValueError(f"Expected 240 paired runs in {key}")
        fixed, randomized = zip(*values)
        differences = [r - f for f, r in values]
        diff = mean(differences)
        margin = 1.96 * stdev(differences) / sqrt(len(differences))
        yield label, mean(fixed), mean(randomized), diff, diff - margin, diff + margin


if __name__ == "__main__":
    print("SD, fixed, randomized")
    for s in [0, 0.02, 0.2]:
        print(s, *[f"{v:.6f}" for v in expected_regret(s)], sep=", ")
    print("Scenario, fixed, randomized, difference, low, high (all x 1000)")
    for label, *values in paired_summary(sys.argv[1] if len(sys.argv) > 1 else DATA):
        print(label, *[f"{v:.6f}" for v in values], sep=", ")
