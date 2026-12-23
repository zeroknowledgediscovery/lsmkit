# LSM Portable

Portable Python interface to the Large Science Model (LSM) for learning and inference on tabular data, conditional distributions, quantum distance, persistence, instability, and qsampling.

## Installation

The initial release candidate uses the unpacked LSM model format, a Python interface, and two static Linux x86_64 executables. It requires Python 3.10+ and NumPy; no LSM C++ source, compiler, Boost development libraries, Docker, or CPython-specific LSM extension is needed on the user's machine.

**Pre-release:** the package is not yet published. If you have an approved release wheel, install it into your chosen Python environment:

```bash
python -m pip install --only-binary=:all: /path/to/lsm_portable-0.1.0-py3-none-linux_x86_64.whl
```

Once publication is complete, installation is intended to be:

```bash
python -m pip install lsm-portable
```

Do not install the package alongside the legacy native binding modules with the same import names. Other architectures and operating systems are not yet supported by the initial artifact.

## Python usage

```python
from lsm import fit, Model

path = fit("train.csv", "model", alpha=0.1, threads=4)
rows = [
    ["married", "high school", "pretty happy", "good", "depends", "middle class", "satisfied"],
    ["never married", "bachelor", "very happy", "excellent", "can trust", "working class", "more or less"],
]
# Rows must match the model's actual column order, width, and raw category labels.
with Model(path) as model:
    profiles = model.predict_distributions_batch(rows, threads=4)
    persistence = model.persistence_batch(rows, threads=4)
    instability = model.instability_batch(rows, threads=4)
    distance_matrix = model.qdistance_matrix(rows, threads=4)
    sampled = model.qsample(rows[0], steps=10, seed=17)
```

The full [GSS 1972 example notebook](examples/example_tabular.ipynb) trains on the included CSV and evaluates held-out records. Change the input CSV path and first-column-index setting to use a different dataset. [Dataset provenance](examples/data/README.md) explains the seven-column selection and attribution.

See [the API reference](docs/API.md) for binary arguments and the four supported legacy binding imports. All scientific computations run in C++. The Python interface launches the inference executable directly once per resident Model and communicates through private pipes; it does not use shell commands, os.system, or a fresh process per prediction. Training launches its executable directly once for each fit.

## Release candidate

The tested core runtime revision is `4695bbb87bb801998dfb174796a07666c00a675e`. This distribution repository contains examples, documentation, tests, and release tooling; it does not duplicate the private C++ source or rebuild the frozen runtime. The benchmark on GSS 2000 agreed with the original native bindings at absolute tolerance 1e-12 for all seven measured operations. The notebook has been tested against the CI-built wheel from that revision. The locally benchmarked lightsabr wheel and the CI wheel have different executable hashes; both carry the same runtime revision.

Release maintainers: see [publishing instructions](docs/PUBLISHING.md). No wheel is published from this repository yet. The current frozen wheel declares GPL-3.0-or-later: the [University of Kentucky non-commercial license](LICENSE) covers this repository's newly supplied code and documentation and does not replace any pre-existing wheel or dependency license. The dataset has its own provenance. Public wheel distribution is held until rights, licensing, source obligations, platform compatibility, and final artifact validation are resolved.
