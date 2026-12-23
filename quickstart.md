# Quick start

LSMkit currently supports **Linux x86-64, glibc 2.35 or newer, and Python 3.10+**. No C++ compiler, private LSM checkout, or Docker is needed.

## 1. Get the examples and install

```bash
git clone https://github.com/zeroknowledgediscovery/lsmkit.git
cd lsmkit

# Optional but recommended for a fresh, isolated Python environment:
python3 -m venv .venv
source .venv/bin/activate

python -m pip install lsmkit numpy pandas matplotlib jupyterlab
```

If you already have an active Python environment, skip the two virtual-environment commands. The package is installed as `lsmkit` and imported as `lsm`. If you only intend to run the Python scripts, you may omit `jupyterlab`.

Verify the installation:

```bash
python tests/check_install.py
python tests/check_inference.py
```

The first test checks the installation, imports and packaged binaries. The second trains a tiny model and verifies conditional inference, persistence, instability, qdistance and qsampling. Both report `PASS` on success and require only LSMkit and its NumPy dependency.

## 2. Run the example notebooks

From the repository root, with the same Python environment active:

```bash
jupyter lab
```

Open the `examples/` directory in JupyterLab, select a notebook, and choose **Kernel → Restart Kernel and Run All Cells** (or Run All Cells from a fresh kernel).

| Notebook | What it demonstrates |
|---|---|
| [example_tabular.ipynb](examples/example_tabular.ipynb) | Training, conditional inference, missing evidence, persistence, potential, instability, qdistance and qsampling using GSS 1972. |
| [example_veritas.ipynb](examples/example_veritas.ipynb) | Held-out GSS 2018 structural-coherence and Station L4 biological corruption experiments, with inline plots. Runs longer than the tabular example. |

All three prepared datasets are bundled in [examples/data/](examples/data/README.md); no separate download or decompression is necessary. The model and experiment settings are in the first cell of each notebook. Start with the tabular notebook, or run Veritas for the full experiments. Select the installed Python environment as the kernel if JupyterLab offers a choice.

For your own categorical CSV, change `INPUT_CSV` and `FIRST_COLUMN_IS_INDEX` in the tabular notebook; keep the original category labels and column order. Blank fields represent missing evidence.

## 3. Run the same examples from the terminal

No Jupyter or display server is needed for the Python versions:

```bash
python examples/example_tabular.py
python examples/example_veritas.py
```

Edit the settings at the top of each script if needed. These scripts use the same bundled inputs and calculations as the notebooks, and save figures as PNGs and numerical results as CSVs. The output directories (`lsm-example-output/run-*` and `lsm-veritas-output/run-*`) are printed when each run finishes. The full Veritas study trains the larger GSS 2018 and L4 models, so it takes longer than the quick tabular example.

See the [Python API reference](docs/API.md) for all parameters and additional interfaces.
