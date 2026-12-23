#!/usr/bin/env python3
# Standalone counterpart of example_tabular.ipynb.
# Edit the settings below. Figures are saved as PNG files; no GUI is required.

# %% [markdown]
# # LSMkit: Python API quick reference
#
# Install in your notebook's Python environment with `pip install lsmkit pandas matplotlib`.
#
# Change the input CSV and index flag below. The included [GSS 1972 dataset](data/README.md) is just an example; any compatible categorical tabular CSV with a header can be used. No imputation, discretization, random permutation, or category recoding is performed.
#
# This is an API demonstration, not a predictive evaluation: it trains on the complete CSV and samples up to 1,000 rows for persistence, potential and instability, and uses ten of those rows for the other inference examples. For evaluation, use separate test rows in the same column order.

# %%
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save figures from a terminal or a headless machine
import matplotlib.pyplot as plt
import os
import tempfile
from lsm import fit, Model

# Input settings (change these for your own dataset)
INPUT_CSV = Path(__file__).resolve().parent / "data" / "gss_1972.csv"
FIRST_COLUMN_IS_INDEX = False
THREADS = 4
SCORE_ROWS = 1000  # observations for persistence, potential and instability

# %% [markdown]
# ## 1. Read example queries
#
# Read labels as strings and disable pandas' default NA conversion so that blank fields and labels such as `001` or `NA` are preserved. The sampled rows are only for demonstrating the inference API; the complete CSV is used for training (use a CSV with at least two rows). All inference rows must have the same columns and order as the training data.

# %%
data = pd.read_csv(
    INPUT_CSV,
    dtype=str,
    keep_default_na=False,
    index_col=0 if FIRST_COLUMN_IS_INDEX else None,
)

columns = data.columns.tolist()
score_rows = data.sample(n=min(SCORE_ROWS, len(data)), random_state=17).values.tolist()
rows = score_rows[:10]  # small batch for profiles, distances and sampling

# %% [markdown]
# ## 2. Train and open a model
#
# All parameters of `fit` are shown. `None` leaves the corresponding native default in effect; start/end refer to zero-based, half-open column ranges. A new output directory prevents accidental overwriting. The original CSV goes directly to LSM unless the index column must be removed.
#
# `alpha` is the significance threshold for learning dependencies and categorical partitions. High-cardinality predictors may require `subset_mode="auto"` or `"fast"` rather than exhaustive search. Pair screening is off by default; `"fallback"` screens pairs when no ordinary split is found, while `"always"` tries pair seeds first.

# %%
# Keep each trained model in a separate directory.
output = Path("lsm-example-output")
output.mkdir(exist_ok=True)
run = Path(tempfile.mkdtemp(dir=output, prefix="run-"))

train_csv = INPUT_CSV
if FIRST_COLUMN_IS_INDEX:
    train_csv = run / "train.csv"
    data.to_csv(train_csv, index=False)

model_path = fit(
    input_csv=train_csv,       # training CSV: header, no index
    output_dir=run / "model",  # new model directory
    alpha=0.1,                # significance threshold
    threads=THREADS,           # training worker count (native default: 20)
    start=None,                # first target column (default: 0)
    end=None,                  # exclusive last target (-1: all remaining)
    feature_start=None,        # first predictor column (default: 0)
    feature_end=None,          # exclusive last predictor (-1: all remaining)
    skip_parse=False,          # reuse parsed data only if True
    subset_mode=None,          # "exact" (default), "auto", or "fast"
    max_exact_levels=None,     # auto switches above this alphabet size (20; range 2–63)
    fast_levels=None,          # max. fast-search superlevels (16; range 2–20)
    pair_screening=None,       # "off" (default), "fallback", or "always"
    pair_max_features=None,    # max. predictors considered by pair screen (64)
    pair_max_levels=None,      # max. levels per paired predictor (4)
    pair_min_rows=None,        # min. complete observations for pair screen (32)
)

# %%
# Set the default inference thread count before opening the model.
os.environ["OMP_NUM_THREADS"] = str(THREADS)
model = Model(model_path)  # open the trained model

row = rows[0]              # one observation, original CSV labels
target = model.tree_ids[0]   # zero-based modeled target column
print("First modeled target:", columns[target])
print("Number of modeled targets:", len(model.tree_ids))

# %% [markdown]
# ## 3. Conditional inference
#
# - `raw=True`: use original category labels. `raw=False`: use translated integer codes where the method exposes this option.
# - `target_col_id`: zero-based column whose distribution is requested; the target's own observed value is not used as a predictor.
# - `tree_ids=None`: use all trained target models. Supply a list of trained IDs to restrict inference.
# - `threads=0`: use the resident OpenMP default; positive values request that thread count. Only methods accepting `threads` expose per-call control.
#
# An empty string represents missing/unknown evidence. Inference marginalizes missing predictors internally.

# %%
conditional = model.predict_distribution(
    target_col_id=target, row=row, raw=True,
)
marginal = model.predict_distribution(
    target_col_id=target, row=[""] * len(columns), raw=True,
)

print("Conditional:", conditional)
print("Marginal:   ", marginal)

# %%
# Conditional and marginal probability distributions (up to 12 categories).
probabilities = pd.DataFrame({"Marginal": marginal, "Conditional": conditional}).fillna(0)
probabilities.nlargest(12, "Conditional").plot.bar(edgecolor="gray", figsize=(7, 4))
plt.ylabel("Probability")
plt.title(columns[target])
plt.tight_layout()
plt.savefig(run / "conditional_probabilities.png", dpi=150, bbox_inches="tight")
plt.close()

# %% [markdown]
# ### All target distributions and batch inference
#
# Request all distributions for one observation, or use a batch. `predict` is a convenience method; `predict_tree_probcodes` returns probabilities keyed by translated integer codes.

# %%
profiles = model.predict_distributions(
    row=row, raw=True, tree_ids=None,
)
batch_profiles = model.predict_distributions_batch(
    rows=rows, tree_ids=None, threads=THREADS,
)

# Convenience API: target_col_id=None returns all distributions.
prediction = model.predict(row=row, target_col_id=target, raw=True)

# Original label row in; translated integer-code probabilities out.
probcodes = model.predict_tree_probcodes(row_tokens=row, tree_id=target)

print("Profile count:", len(profiles), "| Batch size:", len(batch_profiles))

# %% [markdown]
# ### Soft evidence
#
# `psi` is a row of probability distributions, one dictionary per column, rather than a row of hard labels. `row_to_psi` constructs this state: observed entries become point masses; missing entries use predictions from their trained models. Every missing coordinate must have a trained target model. You may also supply your own normalized probability dictionaries.

# %%
psi = model.row_to_psi(row=row, raw=True, tree_ids=None)
soft = model.predict_distribution_soft(
    target_col_id=target, psi=psi, raw=True,
)
print("Soft-evidence distribution:", soft)

# %% [markdown]
# ## 4. Persistence, potential and instability
#
# Persistence is the sum of conditional log probabilities over scorable coordinates; potential is its negative. Inspect `n_used` when comparing scores. `return_per_col=True` also returns individual contributions. In batch persistence, `prob_floor` bounds observed-value probabilities from below; the single-row method skips non-finite contributions instead. The batch floor must be greater than 0 and at most 1.
#
# `omega` is simultaneous conditional-mode reconstruction. Instability is the LSM distance between an observation and its reconstruction. Restrict the target models with `tree_ids` if needed. The batch calculations below use up to `SCORE_ROWS` observations, independent of the smaller pairwise-distance batch.

# %%
p = model.persistence(
    row=row, raw=True, tree_ids=None, return_per_col=True,
)
p_batch = model.persistence_batch(
    rows=score_rows, tree_ids=None, threads=THREADS, prob_floor=1e-12,
)
potential = -p_batch["persistence"]

omega = model.omega(row=row, raw=True, tree_ids=None)

single_instability = model.instability(row=row, tree_ids=None)
instability = model.instability_batch(
    rows=score_rows, tree_ids=None, threads=THREADS,
)

scores = pd.DataFrame({
    "Persistence": p_batch["persistence"],
    "Potential": potential,
    "Instability": instability,
    "n_used": p_batch["n_used"],
})
print("Single-row persistence:", p["persistence"], "| Scored coordinates:", p["n_used"])
print("Observations scored:", len(scores))
print(scores.describe().round(3))
scores.to_csv(run / "scores.csv", index=False)

# %%
# Each point is one observation; transparency helps reveal overlap.
plt.figure(figsize=(7, 4.5))
plt.scatter(potential, instability, s=24, alpha=0.45, edgecolors="gray", linewidths=0.4)
plt.xlabel("Potential (bits)")
plt.ylabel("Instability")
plt.title(f"Potential and instability (n={len(scores):,})")
plt.tight_layout()
plt.savefig(run / "potential_instability.png", dpi=150, bbox_inches="tight")
plt.close()

# %% [markdown]
# ## 5. LSM distance (qdistance)
#
# Compare the conditional probability landscapes of two observations. `return_per_tree=True` includes the individual tree distances as well as the mean (the existing result keys are `qdistance_bits` and `per_tree_bits`). `tree_ids` selects which modeled coordinates contribute.
#
# Use a reference batch for distances to one row, or the full pairwise matrix for a small collection. The latter grows quadratically in the number of observations.

# %%
pair = model.qdistance(
    rowA_tokens=row, rowB_tokens=rows[1],
    tree_ids=None, return_per_tree=True,
)
reference_distances = model.qdistance_to_reference_batch(
    reference_row=row, rows=rows, tree_ids=None, threads=THREADS,
)
distances = model.qdistance_matrix(
    rows=rows, tree_ids=None, threads=THREADS,
)

print("Pairwise qdistance:", pair["qdistance_bits"])
print("Distances from first row:", reference_distances)
print("Distance matrix shape:", distances.shape)
pd.DataFrame(distances).to_csv(run / "qdistance_matrix.csv", index=False, header=False)

# %%
# Pairwise LSM distance matrix.
plt.figure(figsize=(5, 4))
plt.imshow(distances, cmap="viridis", vmin=0, vmax=1)
plt.colorbar(label="qdistance")
plt.xlabel("Observation")
plt.ylabel("Observation")
plt.title("LSM distance")
plt.tight_layout()
plt.savefig(run / "qdistance.png", dpi=150, bbox_inches="tight")
plt.close()

# %% [markdown]
# ## 6. Qsampling
#
# A single chain updates one coordinate at a time using the conditional probabilities given the current state. Use a positive fixed seed for reproducibility (signed 32-bit for `qsample`; seed 0 is random).
#
# `target_cols=None` samples target coordinates randomly for `steps` updates. A nonempty list selects the exact update sequence instead (its length overrides `steps`). Repeated IDs are allowed.
#
# Batch sampling needs one seed and one explicit target order per initial row. Seeds may be unsigned 64-bit integers. Only the listed coordinates can change.

# %%
chain = model.qsample(
    row_tokens=row,
    steps=20,         # number of updates when target_cols is None
    seed=17,          # fixed random seed
    target_cols=None, # or [target, target] for two prescribed updates
)
generated = chain["final_row_labels"]

initial = rows[:2]
target_orders = [[target, target], [target]]
sampled = model.sample_batch(
    initial_rows=initial,
    seeds=[101, 102],           # one independent seed per row
    target_orders=target_orders,  # ordered target IDs, one list per row
    threads=THREADS,            # batch default: 1
)

print("Original: ", row)
print("Generated:", generated)
print("Batch samples:", sampled)

# %% [markdown]
# ## 7. Release inference resources
#
# Call `model.close()` only when finished. It stops the resident inference process and releases memory, without deleting the trained model. Reopen with `Model(model_path)` without retraining.
#
# See the [full Python API documentation](../docs/API.md) for the compatibility interfaces and more details.

# %%
model.close()

# %%
print("Results and plots:", run.resolve())
