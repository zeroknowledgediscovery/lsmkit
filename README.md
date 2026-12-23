# LSMkit — Large Science Model Toolkit

**Learning the statistical geometry of complex systems from data.**

LSMkit is a computational framework for probabilistic learning, information-theoretic inference, generative modeling and the characterization of high-dimensional complex systems.

Conventional supervised machine learning typically learns a mapping from predictors to a predetermined outcome. The **Large Science Model (LSM)** instead learns statistical interdependencies among the variables themselves, producing a reusable statistical representation of the system.

This representation allows us to investigate not only what an observation predicts, but also how it relates to other observations, how consistent it is with the learned system, how it responds to statistical perturbations, and which alternative configurations are plausible.

## Mathematical framework

Let a dataset consist of N observations of d variables. Each observation belongs to a potentially heterogeneous configuration space:

```text
D = {x⁽¹⁾, …, x⁽ᴺ⁾}

x = (x₁, …, x_d) ∈ 𝒳 = A₁ × ⋯ × A_d
```

Here Aᵢ is the alphabet of possible values of variable i. Rather than learning a single predictive function, LSM constructs a collection of conditional probability models:

```text
ℳ = {φᵢ : i = 1, …, d}

φᵢ(a | x₋ᵢ) ≈ Pr(Xᵢ = a | X₋ᵢ = x₋ᵢ),   a ∈ Aᵢ
```

The notation x₋ᵢ denotes all coordinates other than i. The conditional models are learned using statistically guided decision trees, categorical partitioning and significance-based selection of dependencies. This permits heterogeneous categorical variables to retain their original alphabets without imposing an arbitrary numerical ordering on their values.

An observation is consequently represented by its entire **conditional probability landscape**:

```text
Φ(x) = (φ₁(· | x₋₁), …, φ_d(· | x₋d))
```

This representation provides the foundation for statistical inference, a learned geometry of observations, simulation and model-relative potential landscapes. Once trained, a single model can be queried for different modeled outcomes without fitting a new model for each downstream question.

## Statistical inference and missing information

The learned conditional distributions permit inference about any modeled variable given the available information about the other variables.

Missing or unknown information is accommodated by marginalization within the learned trees. At a split whose predictor is unobserved or unknown, the predictive distribution is a mixture of the predictions of the two child subtrees:

```text
p(a) = [n_L / (n_L + n_R)] p_L(a)
     + [n_R / (n_L + n_R)] p_R(a)
```

Here n_L and n_R denote the learned subtree masses. This allows inference from incomplete observations without requiring a separate imputation model or assigning a single imputed value before inference.

## LSM distance (qdistance): a learned geometry of observations

Ordinary distance measures compare observations directly in feature space. Such comparisons may ignore statistical dependencies, differences in variable alphabets and context-dependent relationships.

LSM defines **LSM distance (qdistance)** by comparing the conditional probability landscapes of two observations. For distributions p and q, let m = (p + q)/2. The Jensen–Shannon divergence is

```text
D_KL(p || q) = Σₐ p(a) log₂[p(a) / q(a)]

JS(p, q) = ½ D_KL(p || m) + ½ D_KL(q || m)
```

The LSM distance for a complete collection of d evaluable target models is

```text
d_Q(x, y) = (1/d) Σᵢ √JS[φᵢ(· | x₋ᵢ), φᵢ(· | y₋ᵢ)]
```

The mean is taken over the common evaluable target models when only a subset is used. In contrast to comparisons of individual feature values, d_Q compares what each observation implies about the statistical behavior of the system.

Two observations that differ substantially in their recorded values may nevertheless be close in the learned geometry if their conditional distributions are similar. Conversely, a minor change in a recorded feature may induce a large statistical displacement.

| Feature-space comparison | LSM geometry |
| --- | --- |
| Compares recorded values | Compares learned conditional probability distributions |
| Depends on the chosen feature encoding or metric | Uses the statistical dependencies learned from data |
| May treat differences in isolation | Captures context-dependent changes in predictive distributions |

This data-driven geometry supports similarity analysis, clustering, population stratification and the exploration of high-dimensional configuration spaces. Distinct observations with identical conditional landscapes can have zero qdistance; the induced distance on raw observations is therefore a pseudometric for a fixed common set of targets.

## Persistence and statistical potential

LSM quantifies the degree to which the observed configuration is supported by the learned conditional relationships.

Persistence is defined as the sum of the conditional log probabilities of the observed values:

```text
P(x) = Σᵢ∈I(x) log₂ φᵢ(xᵢ | x₋ᵢ)
```

Here I(x) denotes the evaluable observed variables. An associated statistical potential is

```text
U(x) = −P(x)
```

Configurations with greater conditional support have lower potential; poorly supported configurations have higher potential. The potential is a model-relative measure of statistical atypicality.

When comparing observations with different numbers of scorable coordinates, a normalized potential may be useful:

```text
Ū(x) = −P(x) / |I(x)|
```

These quantities support investigations of statistical potential landscapes, atypical configurations, population heterogeneity and changes in the organization of a system.

Persistence is a conditional pseudolikelihood score, not necessarily the logarithm of a normalized joint distribution. The batch implementation applies a small probability floor to zero-probability observed values; coverage is returned alongside the score and should be considered when comparing records.

## Statistical instability

Given an observation x, define its simultaneous conditional-mode reconstruction ω(x):

```text
ωᵢ(x) = arg max[a ∈ Aᵢ] φᵢ(a | x₋ᵢ)
```

Each mode is evaluated with respect to the *original* observation, rather than sequentially updating the conditioning state. The instability is the displacement in learned geometry between the observation and this reconstruction:

```text
I_Q(x) = d_Q(x, ω(x))
```

Instability quantifies how substantially the predictive representation of an observation changes under conditional-mode reconstruction. It is not a direct measurement of temporal instability or physical dynamics.

| Measure | Scientific interpretation |
| --- | --- |
| Persistence | How well supported is the current configuration? |
| Potential | How statistically atypical is the configuration? |
| Instability | How far does conditional-mode reconstruction displace it in the learned geometry? |

Together, these quantities provide complementary ways to characterize the statistical organization of a system.

## Generative modeling through qsampling

LSM supports generation of statistically informed configurations through sequential conditional sampling.

Starting from an initial state x⁽⁰⁾, choose a variable iₜ at step t and update its value from the conditional distribution evaluated at the *current* state:

```text
xᵢ⁽ᵗ⁺¹⁾ ~ φᵢ(· | x₋ᵢ⁽ᵗ⁾),   i = iₜ

xⱼ⁽ᵗ⁺¹⁾ = xⱼ⁽ᵗ⁾,                j ≠ iₜ
```

Repeated application yields a stochastic trajectory:

```text
x⁽⁰⁾ → x⁽¹⁾ → x⁽²⁾ → ⋯ → x⁽ᵀ⁾
```

The selected variable may be chosen randomly or prescribed. Variables that are not selected remain fixed, permitting controlled exploration of alternative configurations subject to retained evidence.

This Gibbs-like sampling procedure enables:

- Generation of synthetic observations.
- Reconstruction of incomplete configurations.
- Exploration of statistically plausible alternatives.
- Controlled perturbation of selected variables.
- Investigation of local neighborhoods in the learned statistical landscape.

Qsampling defines stochastic dynamics induced by the learned conditional models without explicitly specifying a parametric joint distribution. Exact compatibility of independently learned conditionals, convergence and fidelity of generated samples must be assessed for the application at hand.

## Scientific applications

LSMkit is designed for research involving complex, heterogeneous and high-dimensional datasets.

| Domain | Potential applications |
| --- | --- |
| Clinical medicine | Patient-state characterization, risk modeling and statistical phenotyping |
| Genomics | Sequence geometry, mutational landscapes and characterization of biological configurations |
| Virology | Viral evolution, sequence similarity and data-driven exploration of plausible variants |
| Social science | Population heterogeneity, survey reconstruction and changing societal structure |
| Complex systems | Statistical potential landscapes, configuration stability and perturbation analysis |
| Generative modeling | Synthetic observations, conditional reconstruction and statistical digital twins |

The framework is particularly valuable when the scientific objective is to understand the organization of an entire system rather than predict one predefined outcome. Learned statistical associations do not, by themselves, establish causality.

## Installation

```bash
pip install lsmkit
```

Currently supported: Linux x86-64 (glibc 2.35 or newer), Python 3.10 or later. No C++ compiler is required for installation. The package includes a multithreaded inference runtime and Python interface.

## Quick start

For a fresh installation and instructions for running the bundled notebooks, see the [quick-start guide](quickstart.md).

Train an LSM on a CSV with a header and no index column. Provide held-out observations with the same columns and original category labels.

```python
import csv
from itertools import islice
from lsm import fit, Model

path = fit("train.csv", "model", threads=12)

with open("test.csv", newline="") as f:
    reader = csv.reader(f)
    next(reader)  # header
    rows = list(islice(reader, 100))

with Model(path) as model:
    # Conditional probability landscapes
    profiles = model.predict_distributions_batch(rows, threads=12)

    # Statistical persistence and potential
    persistence = model.persistence_batch(rows, threads=12)
    potential = -persistence["persistence"]

    # Instability
    instability = model.instability_batch(rows, threads=12)

    # Pairwise LSM distance matrix
    distances = model.qdistance_matrix(rows, threads=12)

    # Generate an alternative configuration
    sample = model.qsample(rows[0], steps=100, seed=17)
    generated_row = sample["final_row_labels"]
```

## Documentation and examples

- [Public GitHub repository](https://github.com/zeroknowledgediscovery/lsmkit)
- [Python API reference](https://github.com/zeroknowledgediscovery/lsmkit/blob/main/docs/API.md)
- Installation tests: [`check_install.py`](https://github.com/zeroknowledgediscovery/lsmkit/blob/main/tests/check_install.py) and [`check_inference.py`](https://github.com/zeroknowledgediscovery/lsmkit/blob/main/tests/check_inference.py).
- [Worked Jupyter notebook using General Social Survey data](https://github.com/zeroknowledgediscovery/lsmkit/blob/main/examples/example_tabular.ipynb) ([Python script](https://github.com/zeroknowledgediscovery/lsmkit/blob/main/examples/example_tabular.py))
- [LSM Veritas: GSS holdout and L4 ecological coherence experiments](https://github.com/zeroknowledgediscovery/lsmkit/blob/main/examples/example_veritas.ipynb) (executed results and reproducible Python workflow; [Python script](https://github.com/zeroknowledgediscovery/lsmkit/blob/main/examples/example_veritas.py)); [both prepared datasets included](https://github.com/zeroknowledgediscovery/lsmkit/tree/main/examples/data).
- [Included GSS 1972 example dataset](https://github.com/zeroknowledgediscovery/lsmkit/blob/main/examples/data/gss_1972.csv)

## Development and license

Developed by the **Zero Knowledge Discovery Laboratory, University of Kentucky**.

Distributed under the [University of Kentucky non-commercial license](https://github.com/zeroknowledgediscovery/lsmkit/blob/main/LICENSE).
