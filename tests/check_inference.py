#!/usr/bin/env python3
"""End-to-end smoke test using a tiny synthetic categorical CSV.

Run: python tests/check_inference.py
No datasets, notebook, pandas, matplotlib, or compiler required.
"""
import csv
import os
import tempfile
from pathlib import Path

import numpy as np
from lsm import fit, Model

THREADS = 2
os.environ["OMP_NUM_THREADS"] = str(THREADS)

# Strong, learnable association between x and y, with occasional exceptions.
rows = []
for i in range(120):
    x = "a" if i % 2 == 0 else "b"
    y = ("b" if x == "a" else "a") if i % 11 == 0 else x
    rows.append([x, y, str((i // 2) % 2)])

with tempfile.TemporaryDirectory(prefix="lsmkit-check-") as directory:
    run = Path(directory)
    data = run / "train.csv"
    with data.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["x", "y", "z"])
        writer.writerows(rows)

    model_path = fit(data, run / "model", alpha=0.1, threads=THREADS)
    probes = [["a", "a", "0"], ["b", "b", "1"], ["a", "", "0"]]

    with Model(model_path) as model:
        assert model.tree_ids == [0, 1, 2]
        print("PASS: native training and model loading")

        conditional = model.predict_distribution(target_col_id=1, row=probes[2], raw=True)
        np.testing.assert_allclose(sum(conditional.values()), 1.0, atol=1e-12)
        assert conditional["a"] > conditional["b"], conditional
        profiles = model.predict_distributions_batch(rows=probes, threads=THREADS)
        assert len(profiles) == len(probes)
        print("PASS: conditional and batch prediction, including missing evidence")

        p = model.persistence_batch(rows=probes, threads=THREADS)
        assert list(p["n_used"]) == [3, 3, 2]
        assert np.isfinite(p["persistence"]).all()
        assert np.all(p["persistence"] <= 0)
        instability = model.instability_batch(rows=probes, threads=THREADS)
        assert np.isfinite(instability).all()
        assert np.all(instability >= 0)
        print("PASS: persistence, potential and instability")

        distances = model.qdistance_matrix(rows=probes, threads=THREADS)
        assert distances.shape == (3, 3)
        assert np.isfinite(distances).all()
        np.testing.assert_allclose(distances, distances.T, atol=1e-12)
        np.testing.assert_allclose(np.diag(distances), 0, atol=1e-12)
        assert distances[0, 1] > 0
        print("PASS: pairwise LSM distance")

        generation = model.qsample(row_tokens=probes[0], steps=8, seed=17)
        assert len(generation["final_row_labels"]) == 3
        assert generation == model.qsample(row_tokens=probes[0], steps=8, seed=17)
        sampled = model.sample_batch(
            initial_rows=probes[:2], seeds=[101, 102], target_orders=[[1], [1]],
            threads=THREADS,
        )
        assert len(sampled) == 2
        assert all(row[0] == original[0] and row[2] == original[2]
                   for row, original in zip(sampled, probes[:2]))
        print("PASS: seeded qsampling and batch sampling")

print("PASS: all LSMkit runtime smoke tests")
