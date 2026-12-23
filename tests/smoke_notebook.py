"""Run the API quick reference with the installed wheel, using two CSVs."""
import csv
import json
import os
from pathlib import Path
import tempfile

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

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
            if input_csv is not None and "INPUT_CSV" in state and "data" not in state:
                state["INPUT_CSV"] = input_csv
                state["FIRST_COLUMN_IS_INDEX"] = True

        n = len(state["rows"])
        width = len(state["columns"])
        d = state["distances"]
        assert d.shape == (n, n)
        np.testing.assert_allclose(d, d.T, atol=1e-12, rtol=0)
        np.testing.assert_allclose(np.diag(d), 0, atol=1e-12, rtol=0)
        np.testing.assert_allclose(state["reference_distances"], d[0], atol=1e-12, rtol=0)
        np.testing.assert_allclose(state["pair"]["qdistance_bits"], d[0, 1], atol=1e-12, rtol=0)
        assert "per_tree_bits" in state["pair"]
        assert len(state["batch_profiles"]) == n
        assert len(state["profiles"]) == width
        assert state["prediction"] == state["conditional"]
        for key in ("conditional", "marginal", "probcodes", "soft"):
            np.testing.assert_allclose(sum(state[key].values()), 1, atol=1e-12, rtol=0)
        assert len(state["psi"]) == width
        assert len(state["omega"]) == width
        assert len(state["p"]["per_col"]) == width
        assert len(state["sampled"]) == 2
        assert len(state["p_batch"]["persistence"]) == n
        assert np.isfinite(state["instability"]).all()
        assert np.isfinite(state["potential"]).all()
        assert len(state["chain"]["final_row_labels"]) == width
        np.testing.assert_allclose(state["single_instability"]["instability"],
                                   state["instability"][0], atol=1e-12, rtol=0)

        # Retain native-compatible import checks outside the tutorial.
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

        # The tutorial trains on all input rows without changing original labels.
        if input_csv is None:
            assert state["train_csv"] == state["INPUT_CSV"]
        else:
            assert state["columns"] == ["x", "y", "label"]
            with state["train_csv"].open(newline="") as f:
                records = list(csv.reader(f))
            with input_csv.open(newline="") as f:
                expected = [row[1:] for row in csv.reader(f)]
            assert records == expected
            assert state["data"].values.tolist() == expected[1:]
            assert len(state["rows"]) == min(10, len(expected) - 1)
            assert all(row in expected[1:] for row in state["rows"])
        # Capture the public GSS figures only when explicitly requested by CI.
        if input_csv is None and os.environ.get("LSMKIT_CAPTURE_PLOTS") == "1":
            import io, base64
            for index, number in enumerate(plt.get_fignums()):
                buf = io.BytesIO()
                plt.figure(number).savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
                encoded = base64.b64encode(buf.getvalue()).decode("ascii")
                for offset in range(0, len(encoded), 3000):
                    print(f"LSMKIT_PLOT_DATA {index} {offset} {encoded[offset:offset+3000]}")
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
            writer.writerow([f"record-{i}", ["001", "002"][i % 2] if i % 7 else "",
                             ["NA", "b"][(i // 2) % 2], str((i % 2) ^ ((i // 2) % 2))])
    run_example(work, input_csv)

print("PASS: all example Model methods and compatibility interfaces")
