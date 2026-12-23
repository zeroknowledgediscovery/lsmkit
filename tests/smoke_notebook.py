"""Execute the public example against an installed wheel, not a source checkout."""
import json
import os
from pathlib import Path
import tempfile

root = Path(__file__).resolve().parents[1]
nb = json.loads((root / "examples/example_tabular.ipynb").read_text())
with tempfile.TemporaryDirectory(prefix="lsm-notebook-") as work:
    # The example runs from either the repository root or examples directory.
    os.chdir(work)
    (Path(work) / "data").symlink_to(root / "examples" / "data", target_is_directory=True)
    state = {"__name__": "__main__"}
    try:
        for i,cell in enumerate(nb["cells"]):
            if cell["cell_type"] == "code":
                exec(compile("".join(cell["source"]), f"notebook-cell-{i}", "exec"), state)
        np = state["np"]
        d = state["distances"]
        assert d.shape == (10,10)
        np.testing.assert_allclose(d,d.T,atol=1e-12,rtol=0)
        np.testing.assert_allclose(np.diag(d),0,atol=1e-12,rtol=0)
        assert len(state["sampled"]) == 5
        assert len(state["p_batch"]["persistence"]) == 10
        assert np.isfinite(state["instability"]).all()
        print("PASS: GSS notebook training, inference, persistence, instability, qdistance, qsampling and compatibility API")
    finally:
        if "model" in state:
            state["model"].close()
        if "clear_cache" in state:
            state["clear_cache"]()
