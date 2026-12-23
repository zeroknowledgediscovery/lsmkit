# LSMkit Python API

Use `from lsm import fit, Model`. These are the existing, validated Python interfaces of the wheel; the public distribution repository does not create a second implementation. All column IDs are zero-based. Supply the original CSV labels as strings, retain empty fields, and preserve training-column order. Use `raw=False` only when supplying the model's translated integer codes.

## Training executable arguments

```python
from lsm import fit
path = fit(input_csv="data.csv", output_dir="model", alpha=0.1,
           threads=12, start=None, end=None,
           feature_start=None, feature_end=None, skip_parse=False,
           subset_mode=None, max_exact_levels=None, fast_levels=None,
           pair_screening=None, pair_max_features=None,
           pair_max_levels=None, pair_min_rows=None)
```

All trainer CLI parameters are exposed as Python arguments. `None` means omit the corresponding CLI option, retaining the native binary's defaults. The [quick-reference notebook](../examples/example_tabular.ipynb) shows every parameter explicitly; most users can retain the defaults.

| Python keyword | Binary option / default | Meaning |
|---|---|---|
| input_csv | positional or --csv (required) | Header present; no index column. |
| output_dir | positional or --output (required) | New model directory. |
| alpha | positional or --alpha (required; Python default 0.1) | Significance threshold for dependency and categorical partition selection. |
| threads | --threads (20) | Tree-training worker pool. |
| start | --start (0) | First target column, inclusive. |
| end | --end (-1) | Last target column, exclusive; -1 means remaining. |
| feature_start | --feature-start (0) | First predictor column, inclusive. |
| feature_end | --feature-end (-1) | Last predictor column, exclusive. |
| skip_parse | --skip-parse (false) | Explicitly reuse existing parsed model data. |
| subset_mode | --subset-mode (exact) | exact, fast, or auto. |
| max_exact_levels | --max-exact-levels (20) | Auto-mode threshold, 2–63. |
| fast_levels | --fast-levels (16) | Multiclass fast-search superlevels, 2–20. |
| pair_screening | --pair-screening (off) | off, fallback, always. |
| pair_max_features | --pair-max-features (64) | Max screened predictors. |
| pair_max_levels | --pair-max-levels (4) | Max levels per paired predictor. |
| pair_min_rows | --pair-min-rows (32) | Min complete observations for screen. |

The wrapper raises if an existing training model would be overwritten without explicit skip-parse. The binary is launched directly once with an argument vector using Python subprocess without a shell.

## Resident model

`Model(model_dir, run_dir="", cols_per_shard=50000)` exposes the inference executable startup parameters: path to the unpacked model directory or trees/binary, optional source-map root, and columns per shard. Use a context manager or call `close()` when finished with inference, or before modifying model files. This stops the resident inference process and releases its resources without deleting the model on disk. Reopen it with `Model(model_dir)` to resume inference without retraining. Model handles are local to the owning process and must not be inherited across a fork. `tree_ids`, `openmp_enabled`, and `pid` report runtime state.

Set `os.environ["OMP_NUM_THREADS"] = "12"` **before constructing the model** to choose the default OpenMP budget. A batch method's `threads=0` uses the OpenMP default; a positive value requests that worker budget. Qsampling batch defaults to one thread. Single-row profiles use the resident process's configured OpenMP default, not a per-call Python thread parameter. `tree_ids=None` means all available trained target trees. Profile lists use target IDs as indices and can contain None entries for untrained columns. Return values preserve strings for raw labels and integer keys for untranslated code distributions where applicable.

| Method signature (omitting self) | Result |
|---|---|
| predict_distribution(target_col_id, row, raw=False) | One conditional label distribution; pass raw=True for CSV labels. |
| predict_distributions(row, raw=True, tree_ids=None) | All requested target conditional distributions. |
| predict_distributions_batch(rows, tree_ids=None, threads=0) | Row-wise conditional profiles, with parallel batch evaluation. |
| predict(row, target_col_id=None, raw=True) | Convenient single-row inference. |
| row_to_psi(row, raw=True, tree_ids=None) | Soft row state. |
| predict_distribution_soft(target_col_id, psi, raw=True) | Soft-evidence conditional distribution. |
| omega(row, raw=True, tree_ids=None) | Native omega reconstruction. |
| persistence(row, raw=True, tree_ids=None, return_per_col=False) | Persistence, n_used and optional per-column scores. |
| persistence_batch(rows, tree_ids=None, threads=0, prob_floor=1e-12) | Arrays of persistence and n_used, using the batch probability-floor policy. |
| instability(row, tree_ids=None) | Instability and omega. |
| instability_batch(rows, tree_ids=None, threads=0) | Instability array. |
| qdistance(rowA_tokens, rowB_tokens, tree_ids=None, return_per_tree=False) | LSM distance (qdistance; returned under the existing key `qdistance_bits`, with optional per-tree values). |
| qdistance_to_reference_batch(reference_row, rows, tree_ids=None, threads=0) | Distances to a fixed row. |
| qdistance_matrix(rows, tree_ids=None, threads=0) | Dense NumPy float64 distance matrix. |
| predict_tree_probcodes(row_tokens, tree_id) | Conditional probability distribution in translated codes. |
| qsample(row_tokens, steps=1, seed=0, target_cols=None) | Seeded chain record and final_row_labels. |
| sample_batch(initial_rows, seeds, target_orders, threads=1) | Final raw rows, one independent chain per initial row. |

Negative persistence is the potential convention used in the example. Persistence coverage and zero-probability policies differ between the single-row and batch entry points; compare like with like and inspect n_used. Batch qsampling takes one uint64 seed and an explicit target order per row; repeated target IDs are permitted. In single-chain qsampling a nonempty `target_cols` sequence specifies the exact order and overrides `steps`; `None` selects targets randomly. The single-row qsample seed fits signed int32; a zero seed is not used for reproducibility. Supply a positive fixed seed.

Dense pairwise qdistance has quadratic output/time scaling. Prefer reference batches when the full matrix is unnecessary.

## Existing bindings

```python
import predict_distribution
import qdistance
import qsample
from qsample_batch import QSampler
```

These imports are pure-Python compatibility modules packaged inside the wheel, not CPython extension modules. Their functions share a small resident worker cache. Use `lsm.clear_cache()` after external model replacement or to release resources; explicit evaluators and QSampler have `close()` methods. The example notebook uses the modern `Model` API; compatibility calls are exercised separately in the smoke tests.

| Import | Available operations |
|---|---|
| predict_distribution | predict_distribution, predict_distributions, row_to_psi, predict_distribution_soft, omega, persistence, persistence_batch, PersistenceEvaluator |
| qdistance | qdistance, predict_tree_probcodes, qdistance_matrix, qdistance_to_reference_batch, instability, instability_batch, QDistanceEvaluator.distance/distance_batch |
| qsample | qsample |
| qsample_batch | QSampler.sample_step/sample_steps/sample_batch |

Not all historical APIs are ported (for example QDistanceEvaluator.compare_sets, soft-state dynamics, potential_dynamics, lsm_attribution, kdrift, lsm_ci, lsm_algebra_js and lsm_algebra_generate). This first release does not claim complete legacy binding parity.

### IPC architecture

The Python interface directly launches the bundled lsm_infer executable using subprocess.Popen with an argument vector and private stdin/stdout pipes (no shell). It keeps the process alive, caches trees and source maps in C++, sends structured JSON requests, and receives typed results. Dense distance matrices use binary float64 output. Compact qsampling responses contain only updated coordinates. No os.system, notebook shell command, temporary CSV per inference, CPython extension, or network service is used. Process creation is still needed to run the standalone executable; a zero-process-call in-process ABI would be a different architecture.
