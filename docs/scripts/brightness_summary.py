"""Compare a learned brightness edit with scaling an ordinary reconstruction.

Run python brightness_summary.py with brightness-transfer.csv alongside it,
or run python scripts/brightness_summary.py from the project checkout.
This summarizes saved test errors. It does not train or run the encoders.
"""
import csv
from math import isfinite
from pathlib import Path
from statistics import mean


def summarize(path):
    """Each condition is one seed, starting brightness and multiplier."""
    groups = {"within_training_intensity": [], "outside_training_intensity": []}
    groups.update(below_range=[], above_range=[])
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            if row["encoder"] != "trained" or row["method"] != "affine_group":
                continue
            key = (int(row["seed"]), float(row["source_level"]), float(row["ratio"]))
            if key in seen or int(row["n_bases"]) != 96:
                raise ValueError(f"Duplicate condition or unexpected image count at {key}")
            seen.add(key)
            edit = float(row["image_mse"])
            baseline = float(row["scaled_reconstruction_mse"])
            if not (isfinite(edit) and edit >= 0 and isfinite(baseline) and baseline > 0):
                raise ValueError(f"Invalid mean squared error at {key}")
            target = key[1] * key[2]
            within = 0.4 <= target <= 1.0
            region = "within_training_intensity" if within else "outside_training_intensity"
            if region != row["region"]:
                raise ValueError(f"Unexpected intensity label at {key}")
            groups[region].append((edit, baseline))
            if not within:
                groups["below_range" if target < 0.4 else "above_range"].append((edit, baseline))

    results = {}
    for region, pairs in groups.items():
        expected = 9 if region.endswith("_range") else 18
        if len(pairs) != expected:
            raise ValueError(f"Expected {expected} conditions for {region}, found {len(pairs)}")
        edits, baselines = zip(*pairs)
        results[region] = (
            mean(e / b for e, b in pairs),
            mean(edits) / mean(baselines),
            sum(e > b for e, b in pairs),
            len(pairs),
        )
    return results


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    data = folder / "brightness-transfer.csv"
    if not data.is_file():
        data = folder.parent / "data" / data.name
    print("Saved pixel MSE. Ratios above 1 favor scaling the reconstruction.")
    for region, (average, pooled, worse, n) in summarize(data).items():
        print(region.replace("_", " ").capitalize())
        print(f"  Mean of condition ratios    {average:.6f}")
        print(f"  Ratio of mean errors        {pooled:.6f}")
        print(f"  Higher error for the edit   {worse} of {n} conditions")
