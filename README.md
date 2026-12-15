# SDRS for shear resistance predictions

Data and code for *In-Context Learning for Source-Aware Screening of Shear Resistance Overprediction in FRP-Strengthened RC Beams*.

## Reproduce the results

Download the [repository archive](https://github.com/13y37ith/SDRS-Shear/archive/refs/heads/main.zip), extract it and run the following command in the extracted folder with Python 3.9 or later.

~~~sh
python sdrs.py
~~~

The script uses only the Python standard library. It verifies the input files and reconstructs source-aware directional risk screening (SDRS) priorities from saved predictions and TabICLv2 conditional quantiles. The measurements enter the evaluation after ranking. The output covers point estimates for resistance prediction and screening. Model fitting and statistical resampling are outside the scope of the script.

## Evaluation

Five repetitions of 15-fold GroupKFold kept each experimental programme in a single fold. Out-of-fold results for each regressor are means over the five repetitions. The retrospective external assessment used 35 tests from six additional programmes and models fitted to all 487 development records.

| Regressor | Out-of-fold R² | External R² | Out-of-fold SDRS capture | External SDRS capture |
|---|---:|---:|---:|---:|
| RF | 0.877 | 0.870 | 43.42% | 4/8 |
| XGBoost | 0.871 | 0.861 | 42.65% | 5/9 |
| CatBoost | 0.886 | 0.891 | 42.33% | 5/6 |

Resistance is evaluated in kN. Ratio and COV denote the mean and sample coefficient of variation of predicted-to-measured resistance. For each ranking, the review budget is 20% of the available predictions, rounded down. A severe overprediction satisfies `h / y − 1 > 0.20`. Capture is the fraction of severe events reviewed, and yield is the fraction of reviews identifying a severe event. Retained error is the mean positive part of the relative error among unreviewed predictions. AURC averages retained error over review fractions from 0 to 0.30.

| Assessment | Reviews per ranking | SDRS capture | Native capture | SDRS retained error | Native retained error |
|---|---:|---:|---:|---:|---:|
| Grouped | 97 of 487 | 42.80% | 35.17% | 11.43% | 13.13% |
| External | 7 of 35 | 62.96% | 43.98% | 5.01% | 8.11% |

Native ranks by the lower-tail probability from the full TabICLv2 context. Both methods resolve ties by ascending `row_id`. The grouped screening results above average 15 regressor–partition estimates. External results average three regressor-specific estimates. Capture gains are expressed in percentage points.

## Files

* [`beams.csv`](beams.csv) and [`external.csv`](external.csv) contain 487 tests from 83 programmes and 35 tests from six additional programmes. The identifiers are `row_id`, `study_id` and `specimen_name`. Blank cells denote unavailable measurements.
* [`predictions.csv`](predictions.csv) contains 7305 grouped predictions and 105 external predictions. Partitions 51215–51219 identify the five grouped splits, with folds 1–15. Partition and fold zero identify external predictions. The six conventional comparator scores are supplied for the grouped analysis. Join predictions to measurements by `row_id` and to quantiles by `partition` and `row_id`.
* [`quantiles.csv.gz`](quantiles.csv.gz) contains conditional quantiles at probabilities 0.01–0.99, shared across regressors within each partition and beam. The full training context uses nominal stress Y. The capped context uses ln(Y/s), with at most eight records per programme. Three additional capped views supply Y/s, Y and ln(Y) for the pooled comparator. The scale s is in MPa.

| Fields | Definition |
|---|---|
| `bw`, `d`, `a_d` | Web width and effective depth in mm, and shear span divided by effective depth |
| `fc`, `fyw`, `E_f` | Concrete and stirrup strengths in MPa, and FRP elastic modulus in GPa |
| `rho_w`, `rho_l`, `rho_f`, `epsilon_fu` | Transverse steel, longitudinal steel and FRP reinforcement ratios, and FRP rupture strain, all as fractions |
| `fibre_type`, `layout` | Fibre system and layout, coded SB for side bonding, U for U-wrap and F for full wrap |
| `V_kN`, `y`, `h` | Measured shear resistance, measured nominal shear stress and predicted nominal shear stress. Stress in MPa equals 1000 times resistance in kN divided by bw × d. |
| `pi`, `w`, `eta` | Cross-fitted training event rate, programme support weight and reinforcement range factor |
| `delta_E`, `gamma`, `B` | Excess free-end exposure, common exposure slope and within-programme log-stress contrast |
| `R` | Reference SDRS priority used only to verify the reconstructed score |

## Sources

The main data were adapted from Supplementary file 1 of [Freire, Lima and de Oliveira](https://doi.org/10.1007/s41024-026-00864-0) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Duplicate and unresolved records were excluded, selected properties and loads were corrected, and programme identifiers were assigned. Eight unverified zero longitudinal reinforcement ratios are recorded as missing. The numeric suffix of each `FRP_r` identifier gives the original worksheet row.

External measurements were compiled from [Texas](https://library.ctr.utexas.edu/ctr-publications/0-6306-1.pdf), [Teo](https://doi.org/10.2174/1874149501711010143), [Chalioris](https://doi.org/10.3390/fib8020013), [Hu](https://doi.org/10.3389/fmats.2020.00292), [Sayed](https://doi.org/10.28991/cej-2020-03091507) and [Yılmaz](https://doi.org/10.3390/buildings13112744).
