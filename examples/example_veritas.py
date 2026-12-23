#!/usr/bin/env python3
# Standalone counterpart of example_veritas.ipynb.
# Edit the settings below. Figures are saved as PNG files; no GUI is required.

# %% [markdown]
# # LSM Veritas: testing structural coherence
#
# A Large Science Model (LSM) learns conditional distributions for every modeled coordinate. Veritas uses their native **persistence** to ask whether the parts of an observation are mutually compatible:
#
# $$P(x)=\sum_{i\in O(x)}\log_2\phi_i(x_i\mid x_{-i}),\qquad U(x)=-(\ln 2)P(x).$$
#
# Higher potential $U$ (nats) means weaker compatibility with the learned reference population, not proof that an observation is false. This is a conditional pseudolikelihood score, not a joint probability. We do not train an anomaly classifier.
#
# **Two experiments:** (1) GSS-2018: corruption that preserves every marginal versus changes drawn from the LSM itself; (2) Western Channel Observatory Station L4: sparse ecological inconsistencies and biology-informed conditional scoring. Every model is fitted on separate training data using the public LSMkit API, with no private source checkout, separate executable invocation, or CPython native bindings.
#
# Install `pip install lsmkit pandas numpy matplotlib` in the notebook's Python environment. The saved figures are from real GSS-2018 and L4 runs (LSMkit 0.1.1).
#
# **Data:** Both prepared categorical CSVs are included, losslessly gzip-compressed, in [examples/data](data/README.md): `gss_2018.csv.gz` (1,784 × 1,034) and `l4_joint_weekly_lsm.csv.gz` (1,156 × 198). Pandas reads them directly without decompression; no private files or downloads are required. The first cell points to these files by default. The SHA-256 values below identify the original uncompressed CSVs. See the data README for source attribution and transformations.
#
# Provenance: the original Veritas branch (`dev-veritas-l4`), `applications/lsm_veritas/README.md`, `L4_QUANTIZED_BIOLOGY.md` and `L4_CALANUS_TRIPLE.md`. The marginal permutation uses the original split, selection seeds and multiset-preserving shuffle; conditional sampling uses the same independent-masked distribution but Python random draws, so its Monte Carlo results need not be bit-identical.

# %%
from collections import Counter
from pathlib import Path
import random
import math
import os
import tempfile
import hashlib
import gzip
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save figures from a terminal or a headless machine
import matplotlib.pyplot as plt
from lsm import fit, Model


DATA_DIR = Path(__file__).resolve().parent / "data"
INPUT_CSV = DATA_DIR / "gss_2018.csv.gz"
L4_CSV = DATA_DIR / "l4_joint_weekly_lsm.csv.gz"
FIRST_COLUMN_IS_INDEX = False
THREADS = 4
REPEATS = 5
LEVELS = [0.005, 0.01, 0.02, 0.05, 0.10, 0.20]

def csv_sha256(path):
    payload = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
    return hashlib.sha256(payload).hexdigest()

os.environ["OMP_NUM_THREADS"] = str(THREADS)
output = Path("lsm-veritas-output")
output.mkdir(exist_ok=True)
output = Path(tempfile.mkdtemp(dir=output, prefix="run-"))

# %% [markdown]
# ## 1. GSS: train on 80%, test on 20%
#
# The split matches the branch's seed 20261002. Only training respondents contribute to the LSM and the marginal control. Read categorical labels unchanged; a held-out label absent from training is masked **only in the test copy**, so all corruptions use the same legal support and missingness. For the original GSS-2018 split, 263 out-of-support cells are masked.

# %%
data = pd.read_csv(INPUT_CSV, dtype=str, keep_default_na=False,
                   index_col=0 if FIRST_COLUMN_IS_INDEX else None)
indices = list(range(len(data)))
random.Random(20261002).shuffle(indices)
n_train = round(0.8 * len(data))
assert 0 < n_train < len(data)
train = data.iloc[sorted(indices[:n_train])]
heldout = data.iloc[sorted(indices[n_train:])].copy()

oov = 0
for col in train:
    unknown = (heldout[col] != "") & ~heldout[col].isin(train[col])
    oov += unknown.sum()
    heldout.loc[unknown, col] = ""
clean = heldout.to_numpy(dtype=object)
marginals = [train[col][train[col]!=""].value_counts(normalize=True).to_dict()
             for col in train]

print("Dataset:", INPUT_CSV.name.removesuffix(".gz"), data.shape)
print("SHA-256:", csv_sha256(INPUT_CSV))
print("Training:", len(train), "| Held out:", len(heldout), "| OOV cells masked:", oov)

# %%
train_csv = output / "gss_train.csv"
train.to_csv(train_csv, index=False)
model_path = fit(input_csv=train_csv, output_dir=output/"gss_model",
                 alpha=0.1, threads=THREADS, subset_mode="auto")
model = Model(model_path)
assert model.tree_ids == list(range(train.shape[1]))  # refuse partial models
print("Trained conditional models:", len(model.tree_ids))

# %% [markdown]
# ## 2. Define the two corruption controls
#
# **Marginal permutation:** select a fraction of the observed entries in each column and shuffle within that column. A multiset-preserving search increases real token changes. All row missingness masks and column histograms are invariant.
#
# **Independent-masked LSM conditional replacement:** select observed coordinates within a row, jointly mask them, and draw a new label for each selected target from its LSM conditional given the **same** untouched context. Generated labels do not condition subsequent draws.
#
# For both mechanisms report the actual changed-cell fraction, not just the requested fraction. Repeated values can be selected without being changed.

# %%
def best_permutation(values, rng, tries=32):
    # Improve the number of changed tokens without changing the multiset.
    best, n_best = values[:], 0
    for _ in range(tries):
        candidate = values[:]
        rng.shuffle(candidate)
        n_changed = sum(a != b for a, b in zip(values, candidate))
        if n_changed > n_best:
            best, n_best = candidate, n_changed
            if n_best == len(values):
                return best
    for shift in range(1, min(len(values), 32)):
        candidate = values[shift:] + values[:shift]
        n_changed = sum(a != b for a, b in zip(values, candidate))
        if n_changed > n_best:
            best, n_best = candidate, n_changed
            if n_best == len(values):
                break
    return best

def marginal_permutation(rows, tree_ids, fraction, rng):
    out = rows.copy()
    for j in tree_ids:
        observed = np.flatnonzero(rows[:, j] != "").tolist()
        n = round(fraction * len(observed))
        if n < 2:
            continue
        selected = rng.sample(observed, n)
        values = rows[selected, j].tolist()
        out[selected, j] = best_permutation(values, rng)
        assert Counter(out[:, j]) == Counter(rows[:, j])
    return out

# %%
def conditional_replacement(rows, tree_ids, fraction, rng, model):
    out = rows.copy()
    for i, row in enumerate(rows):
        eligible = [j for j in tree_ids if row[j] != ""]
        if not eligible:
            continue
        n = max(1, round(fraction * len(eligible)))
        selected = sorted(rng.sample(eligible, n))
        masked = row.tolist()
        for j in selected:
            masked[j] = ""
        # Every selected target sees the same jointly masked row.
        profiles = model.predict_distributions(row=masked, raw=True, tree_ids=selected)
        for j in selected:
            dist = profiles[j]
            labels, probabilities = zip(*dist.items())
            out[i, j] = rng.choices(labels, weights=probabilities, k=1)[0]
    return out

# %% [markdown]
# ## 3. Score corrupted and genuine held-out rows
#
# Use `model.persistence_batch` with the native probability floor. The corresponding training-only marginal potential is $U_\mathrm{marg}(x)=-\sum_{i\in O(x)}\ln\widehat m_i(x_i)$.
# The latter does not learn any multivariate structure, so exact marginal permutation should give AUC near 0.5.
#
# ROC AUC compares corrupted vs genuine scores (higher = more anomalous); ties count half. Paired potential changes use each row's own original as reference. Cross-check that missingness and `n_used` never change. The five repetitions share a single training split; they are Monte Carlo runs, not independent model replications.

# %%
def auc(clean, altered):
    # Mann–Whitney AUC with half credit for ties; larger potential is anomalous.
    ranks = pd.Series(np.r_[clean, altered]).rank(method="average").to_numpy()
    n, m = len(clean), len(altered)
    return (ranks[n:].sum() - m * (m + 1) / 2) / (n * m)

def marginal_potential(rows, marginals, tree_ids, prob_floor=1e-12):
    out = np.zeros(len(rows))
    for j in tree_ids:
        out -= np.array([math.log(max(marginals[j].get(v, 0), prob_floor)) if v else 0
                         for v in rows[:, j]])
    return out

def veritas_potential(model, rows, threads, prob_floor=1e-12):
    results = model.persistence_batch(rows=rows.tolist(), tree_ids=None,
                                      threads=threads, prob_floor=prob_floor)
    return -np.log(2)*results["persistence"], results["n_used"]

# %%
def evaluate(model, clean, marginals, levels, repeats, threads):
    ids = model.tree_ids
    u_clean, used_clean = veritas_potential(model, clean, threads)
    m_clean = marginal_potential(clean, marginals, ids)
    scores, distributions = [], {}
    eligible = np.count_nonzero(clean[:, ids] != "")
    for k, rho in enumerate(levels):
        for rep in range(repeats):
            perm = marginal_permutation(clean, ids, rho, random.Random(314159+10000019*k+1000003*rep))
            cond = conditional_replacement(clean, ids, rho, random.Random(271828+10000019*k+1000003*rep), model)
            for name, changed in [("Marginal permutation", perm), ("LSM conditional", cond)]:
                assert np.array_equal(clean == "", changed == "")
                u_changed, used_changed = veritas_potential(model, changed, threads)
                assert np.array_equal(used_clean, used_changed)
                m_changed = marginal_potential(changed, marginals, ids)
                delta = u_changed - u_clean
                scores.append(dict(mechanism=name, requested=rho, repeat=rep,
                                   realized=np.count_nonzero(clean[:, ids] != changed[:, ids])/eligible,
                                   auc_lsm=auc(u_clean,u_changed), auc_marginal=auc(m_clean,m_changed),
                                   mean_delta_nats=delta.mean(), fraction_positive=np.mean(delta>0)))
                if rep == 0:
                    distributions[rho, name] = u_changed
            print(f"{100*rho:5.1f}% | repeat {rep+1}/{repeats} | "
                  f"permuted AUC {scores[-2]['auc_lsm']:.4f} | conditional AUC {scores[-1]['auc_lsm']:.4f}", flush=True)
    return pd.DataFrame(scores), u_clean, distributions

# %%
scores, u_clean, distributions = evaluate(model, clean, marginals, LEVELS, REPEATS, THREADS)
model.close()

summary = scores.groupby(["mechanism","requested"], as_index=False).agg(
    realized=("realized","mean"),
    auc_lsm=("auc_lsm","mean"),
    auc_sd=("auc_lsm","std"),
    auc_marginal=("auc_marginal","mean"),
    mean_delta_nats=("mean_delta_nats","mean"),
    fraction_positive=("fraction_positive","mean"),
)
table = summary.copy()
table[["requested","realized"]] *= 100
print(table.rename(columns={"requested":"requested %","realized":"changed %"}).round(4).to_string(index=False))
scores.to_csv(output / "gss_veritas_repeats.csv", index=False)
summary.to_csv(output / "gss_veritas_summary.csv", index=False)

# %% [markdown]
# ### Dose response and actual change fraction
#
# At the same realized corruption magnitude, marginal permutation should disrupt the multivariate structure more than independent draws from the learned conditionals. The latter can become detectable for large masks because independently drawn values need not be jointly coherent.

# %%
colors = {"Marginal permutation":"#326ca8", "LSM conditional":"#d17b37"}
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
for name, group in summary.groupby("mechanism"):
    x = 100 * group["realized"]
    c = colors[name]
    ax[0].plot(x, group["auc_lsm"], "-o", color=c, label=name)
    ax[0].plot(x, group["auc_marginal"], ":", color=c, alpha=0.7)
    ax[1].plot(x, group["mean_delta_nats"], "-o", color=c, label=name)
ax[0].axhline(0.5, color="gray", ls="--", lw=1)
ax[0].set(ylabel="ROC AUC", ylim=(0.45, 1.02), title="LSM vs marginal-only control (dotted)")
ax[1].axhline(0, color="gray", ls="--", lw=1)
ax[1].set(ylabel="Mean paired potential increase (nats)", title="Structural penalty")
for a in ax:
    a.set_xlabel("Realized changed cells (%)")
    a.legend(frameon=False, fontsize=9)
fig.suptitle(f"Veritas holdout — {INPUT_CSV.name.removesuffix('.gz').removesuffix('.csv')}, {len(clean)} test rows")
plt.savefig(output / "gss_veritas_dose_response.png", dpi=150, bbox_inches="tight")
plt.close()

# %%
rho = min(LEVELS, key=lambda x: abs(x - 0.05))
series = {"Genuine": u_clean, **{name: distributions[rho, name] for name in colors}}
bins = np.histogram_bin_edges(np.concatenate(list(series.values())), bins=30)
plt.figure(figsize=(7, 4))
for name, values in series.items():
    plt.hist(values, bins=bins, density=True, histtype="step", linewidth=2,
             label=name, color=colors.get(name, "#555555"))
plt.xlabel("Veritas potential (nats)")
plt.ylabel("Density")
plt.title(f"Potential distributions — {100*rho:g}% requested corruption (first repeat)")
plt.legend(frameon=False)
plt.tight_layout()
plt.savefig(output / "gss_veritas_potential.png", dpi=150, bbox_inches="tight")
plt.close()

# %% [markdown]
# **Original GSS-2018 holdout:** marginal-permutation AUC was 0.83683 at 3.17% realized changes and 0.95440 at 6.25%; the same marginal-only control was 0.50177 and 0.50287. The independent-masked conditional control was near chance at 5% requested perturbation (AUC 0.50384). The LSMkit re-run above should reproduce the permutation curve; conditional AUC may differ slightly because of the sampling stream. The two mechanisms have different realized fractions, so the x-axis above is the measured fraction, not requested percentage. This is evidence for structural inconsistency relative to a reference model, not a lie detector.

# %% [markdown]
# ## 4. L4: quantized ecological structure
#
# The original L4 experiment used 925 training weeks, 173 disjoint genuine test weeks and 32 disjoint held-out donors from a 1,156 × 198 same-week categorical table. Blank means unrecorded, not absent.
#
# **Broad corruption:** independently permute all observed cells of half the taxon columns within the donor set. Compare normalized Veritas potential $U/n_{\rm used}$ against genuine test weeks.
#
# **One-cell supported Calanus exchange:** preselect total abundance $T$, juvenile abundance $J$ and female abundance $F$ of the same species. In held-out rows with $(J,F,T)=(\mathrm{medium},\mathrm{high},\mathrm{medium})$ or $(\mathrm{high},\mathrm{medium},\mathrm{high})$, exchange only $T$ between the two groups. Exactly one cell changes per row, with unchanged histograms and missingness; both exchanged states have nonzero training support. Compare normalized global potential, native target surprise, and simple smoothed training-only categorical controls. The exact branch used eight pairs per repetition (16 rows).
#
# The first cell points to the bundled prepared quantized table. No raw abundance values, quantization cutpoints, or private model are required.

# %%
from collections import defaultdict

def l4_veritas(l4_csv, out, threads):
    data = pd.read_csv(l4_csv, dtype=str, keep_default_na=False)
    indices = list(range(len(data)))
    random.Random(20261008).shuffle(indices)
    nt, ng = round(.8*len(data)), round(.15*len(data))
    train = data.iloc[indices[:nt]]
    genuine = data.iloc[indices[nt:nt+ng]].copy()
    donors = data.iloc[indices[nt+ng:nt+ng+32]].copy()
    for col in train:
        genuine.loc[~genuine[col].isin(train[col]), col] = ""
        donors.loc[~donors[col].isin(train[col]), col] = ""
    print("L4 SHA-256:", csv_sha256(Path(l4_csv)))
    print(f"L4: {len(train)} train, {len(genuine)} genuine, {len(donors)} held-out donors; {train.shape[1]} taxa")
    out.mkdir(exist_ok=True,parents=True)
    train.to_csv(out/"train.csv",index=False)
    path = fit(out/"train.csv",out/"model",alpha=.1,threads=threads,subset_mode="auto")
    clean = genuine.to_numpy(dtype=object)
    donor = donors.to_numpy(dtype=object)
    T = "zoo__Total_Calanus_helgolandicus"
    J = "zoo__Calanus_copepodites_1-5"
    F = "zoo__Calanus_helgolandicus_female"
    t,j,f = [data.columns.get_loc(c) for c in (T,J,F)]
    states = ["low","medium","high"]
    complete = train[train[[J,F,T]].isin(states).all(axis=1)]
    print("Complete training triples:",len(complete))
    # Fit empirical conditional controls to the training triples only.
    def empirical(rows, context):
        counts = defaultdict(Counter)
        for a,b,c in complete[[J,F,T]].itertuples(index=False,name=None):
            labels = (a,b) if context == "juvenile + female" else ((a,) if context=="juvenile" else ((b,) if context=="female" else ()))
            counts[labels][c] += 1
        pos = [j,f] if context=="juvenile + female" else ([j] if context=="juvenile" else ([f] if context=="female" else []))
        return np.array([-math.log((counts[tuple(r[pos])][r[t]]+.5)/(sum(counts[tuple(r[pos])].values())+1.5)) for r in rows])

    with Model(path) as model:
        assert model.tree_ids==list(range(data.shape[1]))
        def global_score(rows):
            u,n = veritas_potential(model,rows,threads)
            assert np.all(n>0)
            return u/n
        def target_score(rows):
            r = model.persistence_batch(rows=rows.tolist(),tree_ids=[t],threads=threads,prob_floor=1e-12)
            assert np.all(r["n_used"]==1)
            return -np.log(2)*r["persistence"]
        clean_global = global_score(clean)
        # Original L4 broad permutation: half of the columns, separate donors.
        broad=[]
        for rep in range(5):
            rng = random.Random(20261008+100003*rep+41)
            selected_cols = sorted(rng.sample(model.tree_ids,round(len(model.tree_ids)*.5)))
            changed = donor.copy()
            for col in selected_cols:
                ix = np.flatnonzero(donor[:,col]!="").tolist()
                changed[ix,col] = best_permutation(donor[ix,col].tolist(),rng)
            assert np.array_equal(donor=="",changed=="")
            assert all(Counter(donor[:,c]) == Counter(changed[:,c]) for c in model.tree_ids)
            broad.append(auc(clean_global,global_score(changed)))
        print(f"Broad half-column permutation AUC: {np.mean(broad):.4f}")
        # Predeclared supported Calanus contexts: reciprocal total-state exchange.
        left = np.flatnonzero((clean[:,j]=="medium") & (clean[:,f]=="high") & (clean[:,t]=="medium")).tolist()
        right = np.flatnonzero((clean[:,j]=="high") & (clean[:,f]=="medium") & (clean[:,t]=="high")).tolist()
        k = min(8,len(left),len(right))
        print("Eligible left/right:",len(left),len(right),"; paired rows:",2*k)
        if k < 3:
            raise ValueError("Insufficient supported Calanus pairs")
        results=[]
        for rep in range(5):
            rng=random.Random(20261008+100129*rep+731)
            originals=clean[rng.sample(left,k)+rng.sample(right,k)].copy()
            swapped=originals.copy()
            swapped[:k,t],swapped[k:,t]=originals[k:,t],originals[:k,t]
            assert np.all(np.sum(originals!=swapped,axis=1)==1)
            assert np.array_equal(originals=="",swapped=="")
            assert all(Counter(originals[:,c])==Counter(swapped[:,c]) for c in model.tree_ids)
            acc={"LSM target":auc(target_score(originals),target_score(swapped)),
                 "Global Veritas":auc(global_score(originals),global_score(swapped))}
            for context in ["juvenile + female","juvenile","female","marginal"]:
                acc[context]=auc(empirical(originals,context),empirical(swapped,context))
            results.append(acc)
        result=pd.DataFrame(results).mean().rename("Paired AUC")
        print(result.round(4))
    return np.mean(broad), result, path, clean, data.columns

# %%
if L4_CSV.is_file():
    broad_auc, calanus_auc, l4_path, l4_genuine, l4_columns = l4_veritas(
        L4_CSV, output/"l4", THREADS)
    fig, ax = plt.subplots(figsize=(7, 4))
    calanus_auc.sort_values().plot.barh(ax=ax, color="#326ca8", edgecolor="gray")
    ax.axvline(.5, color="gray", ls="--")
    ax.set(xlim=(0,1.05), xlabel="Paired ROC AUC", title="Calanus: one-cell total-state exchange")
    plt.tight_layout()
    plt.savefig(output / "l4_calanus_auc.png", dpi=150, bbox_inches="tight")
    plt.close()
    calanus_auc.to_csv(output / "l4_calanus_auc.csv")
    pd.Series({"broad_auc": broad_auc}).to_csv(output / "l4_broad_auc.csv", header=["AUC"])
else:
    print("L4 CSV not supplied; skip ecological experiments.")

# %% [markdown]
# ### Sparse, blind life-stage scan
#
# The branch also tested one-cell changes of the **same** life-stage variable and original token (low/medium → high), with a low-total context as the discordant case and a high-total context as a matched feasible control. No edited taxon is revealed to the blind scorer.
#
# Per-coordinate conditional surprise is $S_i=-\ln\phi_i(x_i\mid x_{-i})$. Compare global mean surprise, maximum among all taxa, maximum mean surprise across three predeclared biological groups (at least two observed members), and maximum across their nine life-stage targets. Each of five repetitions uses 16 matched case/control pairs. This demonstrates how focused scores reduce dilution of one-cell effects.
#
# An independently quantized high part with a low total is **not** a deductively impossible numerical measurement (different variables have different bin boundaries). This test concerns conditional discordance, not causality.

# %%
def matched_stage_scan(model, genuine, columns):
    # Groups fixed by taxonomy, before looking at LSM scores.
    species = [
        ("Calanus_helgolandicus", "Calanus_copepodites_1-5"),
        ("Temora_longicornis", "Temora_longicornis_1-5"),
        ("Acartia_Acartiura_clausi", "Acartia_Acartiura_clausi_1-5"),
    ]
    groups = [[columns.get_loc("zoo__"+x) for x in
               ("Total_"+sp, juvenile, sp+"_female", sp+"_male")]
              for sp,juvenile in species]
    stages = [i for group in groups for i in group[1:]]
    wrong, controls = [], []
    for i,row in enumerate(genuine):
        for g,group in enumerate(groups):
            for j in group[1:]:
                if row[j] not in ("low","medium"):
                    continue
                proposal = (i,g,j,row[j],np.count_nonzero(row!=""))
                if row[group[0]]=="low":
                    wrong.append(proposal)
                elif row[group[0]]=="high":
                    controls.append(proposal)
    def scan(rows):
        # Per-coordinate native persistence is in bits; missing entries are not scored.
        logp = np.array([model.persistence(row=r.tolist(),raw=True,tree_ids=None,return_per_col=True)["per_col"]
                         for r in rows])
        s = np.where(rows=="", np.nan, np.minimum(-np.log(2)*logp, -np.log(1e-12)))
        means = []
        for group in groups:
            a = s[:,group]
            count = np.sum(np.isfinite(a), axis=1)
            means.append(np.where(count>=2,np.nansum(a,axis=1)/np.maximum(count,1),-np.inf))
        return {
            "Global Veritas": np.nanmean(s,axis=1),
            "All taxa max": np.max(np.where(np.isfinite(s),s,-np.inf),axis=1),
            "Life-stage group max": np.max(means,axis=0),
            "Life-stage target max": np.max(np.where(np.isfinite(s[:,stages]),s[:,stages],-np.inf),axis=1),
        }
    results=[]
    for rep in range(5):
        rng=random.Random(20261008+12341*rep+79)
        possible=wrong[:]
        rng.shuffle(possible)
        pairs,used=[],set()
        for i,g,j,old,coverage in possible:
            if i in used:
                continue
            options=[c for c in controls if c[0] not in used and c[0]!=i and c[2]==j and c[3]==old]
            if not options:
                continue
            c=min(options,key=lambda c: abs(c[4]-coverage))
            pairs.append((i,c[0],j))
            used.update((i,c[0]))
            if len(pairs)==16:
                break
        assert len(pairs)==16
        discordant=genuine[[i for i,_,_ in pairs]].copy()
        feasible=genuine[[c for _,c,_ in pairs]].copy()
        for k,(_,_,j) in enumerate(pairs):
            discordant[k,j]=feasible[k,j]="high"
        sd,sf=scan(discordant),scan(feasible)
        results.append({key:auc(sf[key],sd[key]) for key in sd})
    result=pd.DataFrame(results).mean().rename("Matched AUC")
    print(result.round(4))
    return result

# %%
if L4_CSV.is_file():
    with Model(l4_path) as l4_model:
        stage_auc = matched_stage_scan(l4_model, l4_genuine, l4_columns)
    fig, ax = plt.subplots(figsize=(7, 3.5))
    stage_auc.plot.barh(ax=ax, color="#326ca8", edgecolor="gray")
    ax.axvline(.5, color="gray", ls="--")
    ax.set(xlim=(0,1.05), xlabel="Matched ROC AUC", title="One-cell life-stage corruption vs matched feasible edit")
    plt.tight_layout()
    plt.savefig(output / "l4_stage_scan_auc.png", dpi=150, bbox_inches="tight")
    plt.close()
    stage_auc.to_csv(output / "l4_stage_auc.csv")

# %% [markdown]
# ### Interpretation and limitations
#
# - The original L4 broad permutation reached AUC 0.9979. In the supported one-cell Calanus test, target-specific LSM surprise reached 0.9336 versus 0.6586 for global Veritas; a training-only juvenile conditional alone reached 1.0. This is not evidence that a triple interaction or an LSM is uniquely necessary.
# - For the life-stage scan, the original global AUC was 0.7867, blind biological group max 0.9164, and blind life-stage max 0.9328. The separate **same-total** adversarial test was not successful in its intended direction (global 0.1222, blind group 0.2083): some multi-high stage profiles were more surprising than isolated-high profiles. This is a warning against interpreting categorical ranks as hard physical constraints.
# - Both studies use fixed, single training splits. Corruption repetitions measure Monte Carlo variability, not independent population-level uncertainty. For arbitrary masks and unusual populations, calibrate reference potentials and assess false positives. L4 binning predates the holdout, so these are train-only LSM fits on an already quantized table rather than a prospective raw-data quantization pipeline.
# - This tutorial reproduces the central GSS holdout and L4 broad/targeted/biological-scan tests. It does not rerun the branch's raw-bin-cutpoint accounting or trophic re-pairing analyses, which address separate questions.

# %%
print("Results and plots:", output.resolve())
