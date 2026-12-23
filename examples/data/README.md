# Example datasets

All datasets are provided for reproducible examples. The software license does not supersede the source-data terms.

## GSS 1972 example data

`gss_1972.csv` is a seven-column teaching subset of the lab's categorical 1972 General Social Survey CSV, which contains 1,612 records and 197 columns. The example preserves the row order and original response strings and empty values. Only the following columns were selected: marital, degree, happy, health, trust, class, satfin. It has no row index, names or location variables. No imputation, discretization, sampling, or re-encoding was performed to create this subset. The underlying archival cumulative-file release and prior lab-specific transformations are not identified; this subset is an API teaching example, not a canonical GSS microdata release.

The General Social Survey is a project of NORC at the University of Chicago, principally funded by the National Science Foundation. For the original 1972 study, see [General Social Survey, 1972 (ICPSR 7309)](https://doi.org/10.3886/ICPSR07309.v1), and [NORC's GSS data access page](https://gss.norc.org/get-the-data.html). Historical NORC documentation explicitly describes the 1972–1980 GSS data as public domain ([Project Report 03](https://gss.norc.org/content/dam/gss/get-documentation/pdf/reports/project-reports/PR03.pdf)). See the [GSS data-use terms and attribution guidance](https://gss.norc.org/terms-and-conditions.html). The repository's software license does not claim ownership of the GSS data.

Do not use this tiny selected file to make population-representative claims. Consult the original codebook, survey design and appropriate weights for scientific survey analysis.

## Veritas experiment data

Both inputs are included in this directory as gzip-compressed CSVs. Compression is lossless; the original prepared tables, including row/column order, labels and blank missing values, are unchanged. Pandas reads either file directly using `pd.read_csv(path, dtype=str, keep_default_na=False)`.

| File | Observations | Variables | SHA-256 of uncompressed CSV |
|---|---:|---:|---|
| [gss_2018.csv.gz](gss_2018.csv.gz) | 1,784 | 1,034 | `1c3deb1020ac5d228aa24e2f0461f6bd08e08df5c6683f67a6ce0346f5d65c8b` |
| [l4_joint_weekly_lsm.csv.gz](l4_joint_weekly_lsm.csv.gz) | 1,156 | 198 | `ca925be9b5d95c314e1d7b5a3f02d8b170113ebd79b964d64edaa69d6488b3f8` |

### GSS 2018

This is the lab-prepared categorical input used in the Veritas holdout study, not NORC's canonical full microdata release. The original archival release and previous processing steps beyond the prepared table are not identified. GSS is a project of NORC at the University of Chicago, principally supported by the National Science Foundation. See the [2018 data release announcement](https://www.norc.org/research/library/results-of-the-2018-general-social-survey-now-available-to-the-p.html), the [GSS data access page](https://gss.norc.org/get-the-data.html), and [data-use terms and citation guidance](https://gss.norc.org/terms-and-conditions.html). Use the appropriate original codebook, survey design and weights for population-level inference, and cite the original source. This file is supplied for reproducing the structural-coherence experiment.

### Western Channel Observatory Station L4

The prepared joint phytoplankton/zooplankton table contains 97 phytoplankton and 101 zooplankton variables. Weekly measurements were aligned to Monday-start weeks, repeated measurements were averaged within weeks, taxa were filtered for coverage, and nonzero abundances were quantized to three categorical levels. Recorded zero is `absent`; blank represents missing measurements, not absence. The supplied table is the exact processed input from the original Veritas L4 study, not a raw abundance archive. Binning was performed before the LSM holdout.

Source acknowledgements:

- Claire Widdicombe / Marine Biological Association, [L4PHYTO phytoplankton taxonomic abundance time series, Western Channel Observatory L4, 1992–2020](https://www.dassh.ac.uk/ipt/resource?r=l4_phyto_time_series), archive version 1.5. Source data licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- McEvoy, Andrea; Atkinson, Angus; Beesley, Amanda, Plymouth Marine Laboratory, [Western Channel Observatory L4 zooplankton abundance time series (1988–2023)](https://doi.org/10.5285/285d5ae7-934f-f7c4-e063-7086abc031fc), via BODC. Source data under the [UK Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

The processed L4 table is an adaptation of these sources; preserve these acknowledgements and source licence terms when reusing it.
