"""Run the public example using only an installed wheel and its notebook dependencies."""
import csv
import json
import os
from pathlib import Path
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root = Path(__file__).resolve().parents[1]
nb = json.loads((root / "examples/example_tabular.ipynb").read_text())


def run_example(work, input_csv=None):
    os.chdir(work)
    state = {"__name__": "__main__"}
    try:
        for i, cell in enumerate(nb["cells"]):
            if cell["cell_type"] != "code":
                continue
            exec(compile("".join(cell["source"]), f"notebook-cell-{i}", "exec"), state)
            plt.close("all")
            if input_csv is not None and "INPUT_CSV" in state and "model_path" not in state:
                state["INPUT_CSV"] = input_csv
                state["FIRST_COLUMN_IS_INDEX"] = True

        n = len(state["probes"])
        d = state["distances"]
        assert d.shape == (n, n)
        np.testing.assert_allclose(d, d.T, atol=1e-12, rtol=0)
        np.testing.assert_allclose(np.diag(d), 0, atol=1e-12, rtol=0)
        np.testing.assert_allclose(state["reference_distances"], d[0], atol=1e-12, rtol=0)
        assert len(state["batch_profiles"]) == n
        assert len(state["sampled"]) == min(5, n)
        assert len(state["p_batch"]["persistence"]) == n
        assert np.isfinite(state["instability"]).all()
        assert np.isfinite(state["potential"]).all()
        assert len(state["chain"]["final_row_labels"]) == len(state["columns"])

        # Verify the compatibility interfaces separately from the simple tutorial.
        import predict_distribution as pd
        import qdistance as qd
        import qsample as qs
        from qsample_batch import QSampler
        from lsm import clear_cache

        path, row, target = state["model_path"], state["row"], state["target"]
        assert pd.predict_distribution(path, target, row, raw=True) == state["conditional"]
        np.testing.assert_allclose(qd.instability_batch(path, [row], threads=4),
                                   state["instability"][:1], atol=1e-12, rtol=0)
        assert qs.qsample(path, row, steps=20, seed=17)["final_row_labels"] == state["generated"]
        sampler = QSampler(path)
        try:
            assert sampler.sample_steps(row, seed=101, target_order=state["target_orders"][0]) == state["sampled"][0]
        finally:
            sampler.close()
            clear_cache()

        if input_csv is not None:
            assert state["columns"] == ["x", "y", "label"]
            with state["train_csv"].open(newline="") as f:
                records = list(csv.reader(f))
            assert records[0] == state["columns"]
            assert all(len(row) == 3 for row in records[1:])
        print("PASS:", "generic indexed CSV" if input_csv is not None else "GSS 1972")
    finally:
        if "model" in state:
            state["model"].close()
        plt.close("all")
        os.chdir(root)


with tempfile.TemporaryDirectory(prefix="lsm-notebook-") as work:
    work = Path(work)
    (work / "data").symlink_to(root / "examples" / "data", target_is_directory=True)
    run_example(work)

with tempfile.TemporaryDirectory(prefix="lsm-notebook-generic-") as work:
    work = Path(work)
    input_csv = work / "arbitrary.csv"
    with input_csv.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["index", "x", "y", "label"])
        for i in range(12):
            writer.writerow([f"record-{i}", str(i % 2) if i % 7 else "",
                             ["a", "b"][(i // 2) % 2], str((i % 2) ^ ((i // 2) % 2))])
    run_example(work, input_csv)

print("PASS: training, inference, marginal prediction, potential, instability, qdistance, qsampling and compatibility APIs")
