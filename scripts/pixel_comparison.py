"""Build the interactive pixel maps from the unrounded RGB measurements."""
from pathlib import Path
import csv
import json
import numpy as np


def comparison(source: Path, archive: Path) -> dict:
    gallery = json.loads(archive.read_text(encoding="utf-8"))["brightness"]
    samples = []
    for run in gallery:
        with np.load(source / f'brightness-seed-{run["seed"]}.npz') as raw:
            for i, sample in enumerate(run["samples"]):
                target = raw["ratio_target"][i]
                code = np.mean((raw["ratio_prediction"][i] - target) ** 2, axis=2)
                pixel = np.mean((1.5 * raw["ratio_unchanged"][i] - target) ** 2, axis=2)
                assert code.shape == pixel.shape == (32, 32)
                assert np.isclose(code.mean(), sample["exampleMse"], atol=1e-9)
                assert np.isclose(pixel.mean(), sample["scaledMse"], atol=1e-9)
                assert code.mean() < pixel.mean() and np.any(pixel < code)
                samples.append(dict(code=code.ravel().tolist(), pixel=pixel.ravel().tolist(),
                                    c=sample["exampleMse"], p=sample["scaledMse"]))
    points = []
    with (source / "brightness-transfer.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if (row["encoder"], row["method"]) != ("trained", "affine_group"):
                continue
            start, ratio, code, pixel = (float(row[name]) for name in
                ("source_level", "ratio", "image_mse", "scaled_reconstruction_mse"))
            group = 0 if start * ratio < .4 else (1 if start * ratio <= 1 else 2)
            assert (group == 1) == (row["region"] == "within_training_intensity")
            assert int(row["n_bases"]) == 96
            points.append(dict(group=group, start=start, ratio=ratio, seed=int(row["seed"]),
                               c=code, p=pixel, delta=100 * (code / pixel - 1)))
    assert len(samples) == 9 and len(points) == 36
    return dict(samples=samples, points=points)
