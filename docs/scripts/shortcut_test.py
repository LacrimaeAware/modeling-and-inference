"""Generate matched counterfactual tests on synthetic data.

python shortcut_test.py > shortcut-flips.csv
Uses NumPy, scikit-learn and threadpoolctl. No external data needed.
"""
import csv
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits


def experiment(seed, strength):
    rng = np.random.default_rng(seed)

    def unit():
        v = rng.normal(size=30)
        return v / np.linalg.norm(v)

    core = unit() * strength
    others = np.stack([unit() * 2 for _ in range(3)])
    labels = np.repeat([0, 1], 400)
    shortcut = rng.random(800) < np.where(labels == 1, .9, 1 - .9)
    nuisance = [rng.random(800) < .5 for _ in range(2)]
    features = np.column_stack([shortcut, *nuisance]).astype(float)
    x = np.outer(labels, core) + features @ others + rng.normal(0, .6, (800, 30))

    # Both edits start from the same held-out rows within this fit.
    test = np.arange(800) % 2 == 0
    model = LogisticRegression(max_iter=1000).fit(x[~test], labels[~test])
    base = x[test & (labels == 0) & ~shortcut & (model.predict(x) == 0)]
    class_flips = model.predict(base + core).sum()
    shortcut_flips = model.predict(base + others[0]).sum()
    return seed, strength, len(base), class_flips, shortcut_flips


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["seed", "class_strength", "eligible", "class_flips", "shortcut_flips"])
    with threadpool_limits(limits=1):
        for seed in range(50):
            for strength in (3, 2, 1):
                writer.writerow(experiment(seed, strength))
