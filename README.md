# SDRS for shear resistance predictions

Data and code for *In-Context Learning for Source-Aware Screening of Shear Resistance Overprediction in FRP-Strengthened RC Beams*.

## Screening example

[Download the repository](https://github.com/13y37ith/SDRS-Shear/archive/refs/heads/main.zip), extract the files and run the following commands in the extracted directory.

~~~sh
python -m pip install numpy pandas scipy
python sdrs.py
~~~

[`sdrs.py`](sdrs.py) fits the source-aware directional risk screening (SDRS) model using saved point predictions and TabICLv2 conditional quantiles. A prediction exceeds the measured resistance by more than 20% when the resistance falls below `pred / 1.2`. The script interpolates the conditional probability below this threshold, fits a sign-constrained logistic model to cross-fitted training predictions and adjusts the score for the number of supporting experimental programmes.

The script writes `screening.csv` with each prediction in kN, its score, rank and review flag. Each model and repetition has a separate ranking. The highest-scoring 20% enter review, with ties resolved by ascending `row_id`. Held-out measurements enter the evaluation after ranking.

| Assessment | Rankings | Reviews per ranking | Severe overpredictions captured |
|---|---:|---:|---:|
| Grouped cross-validation | 15 | 96 of 480 | 1,137 of 2,574 (44.17%) |
| External assessment | 3 | 7 of 35 | 6 of 9 (66.67%) |

Counts refer to prediction events across rankings. The grouped assessment uses five repetitions of ten-fold GroupKFold, with all specimens from each programme assigned to the same fold.

## Forecasts

`forecasts.npz` stores one block per repetition and fold. Keys start with `seed_fold`, using seeds 51215–51219 and folds 0–9 for grouped validation and `0_-1` for external assessment. Training rows precede query rows in each block.

| Suffix | Contents |
|---|---|
| `_id` | Specimen keys matching `row_id` |
| `_inner` | Grouped cross-fitting fold (0–4) or query indicator (−1) |
| `_pred` | Resistance predictions in kN for XGBoost, RF and CatBoost, in that order |
| `_logq` | TabICLv2 quantiles of log resistance at probabilities 0.01–0.99 |

## Experimental data

`beams.csv` contains 480 specimens from 81 experimental programmes. `external.csv` contains 35 specimens from six additional programmes. Both files share the following fields.

| Field | Definition |
|---|---|
| `row_id`, `specimen_name` | Unique record key and reported specimen designation |
| `study_id`, `cluster` | Source label and experimental programme for grouped validation |
| `bw`, `d`, `a_d` | Web width and effective depth in mm, and shear span divided by effective depth |
| `fc`, `fyw`, `E_f` | Concrete compressive strength and stirrup yield strength in MPa, and FRP modulus in GPa |
| `rho_w`, `rho_l`, `rho_f`, `epsilon_fu` | Transverse steel, longitudinal steel and FRP reinforcement ratios, and FRP rupture strain, all as fractions |
| `fibre_type`, `layout` | Fibre system and layout, coded SB for side bonding, U for U-wrap and F for full wrap |
| `V_kN` | Measured shear resistance in kN |

Blank cells indicate missing values. The twelve predictors run from `bw` through `layout`. The source index in `sources.csv` gives programme membership and specimen counts. Sources FRP_054 and FRP_060 share a programme. The identifier FRP_031_032 links two publications.

## Data sources

The development data were adapted from Supplementary file 1 of [Freire, Lima and de Oliveira](https://doi.org/10.1007/s41024-026-00864-0) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Duplicate and unresolved records were excluded, selected properties and loads were corrected, and programme identifiers were assigned. Eight unverified zero longitudinal reinforcement ratios are recorded as missing. The numeric suffix of each `FRP_r` key gives the original worksheet row.

External measurements were compiled from [Texas](https://library.ctr.utexas.edu/ctr-publications/0-6306-1.pdf), [Teo](https://doi.org/10.2174/1874149501711010143), [Chalioris](https://doi.org/10.3390/fib8020013), [Hu](https://doi.org/10.3389/fmats.2020.00292), [Sayed](https://doi.org/10.28991/cej-2020-03091507) and [Yılmaz](https://doi.org/10.3390/buildings13112744).
