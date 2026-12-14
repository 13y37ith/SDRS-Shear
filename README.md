# SDRS for shear resistance predictions

Data and screening code for *In-Context Learning for Source-Aware Screening of Shear Resistance Overprediction in FRP-Strengthened RC Beams*.

## Run

```sh
python sdrs.py
```

Python 3.9 or later, standard library only. The script applies source-aware directional risk screening (SDRS) to saved out-of-fold predictions. It ranks 487 predictions per regressor and partition, selects 97 for review and then uses the measurements to evaluate the ranking. Model fitting is outside the scope of this example.

A severe overprediction satisfies `h / y - 1 > 0.20`. Capture is the fraction of severe overpredictions selected for review. Retained error is the mean of `max(h / y - 1, 0)` over the other 390 predictions. Each result averages 15 rates from three regressors and five partitions.

| Distribution estimator | Direct capture | SDRS capture | SDRS retained error |
| --- | ---: | ---: | ---: |
| TabICLv2 | 30.27% | 43.57% | 9.43% |
| QRF | 29.03% | 43.07% | 9.57% |
| NGBoost | 23.11% | 37.17% | 10.37% |

## Data

- [beams.csv](beams.csv) contains 487 test observations from 83 experimental programmes.
- [external.csv](external.csv) contains the 35 observations from six additional programmes used for the external assessment. These are separate from the grouped analysis above.
- [predictions.csv](predictions.csv) contains the 7,305 held-out predictions for RF, XGBoost and CatBoost. Each `seed` identifies a repetition of 15-fold GroupKFold. Each programme belongs to one test fold per repetition. Join to the main data by `row_id`.

| Field | Definition |
| --- | --- |
| `row_id`, `study_id`, `specimen_name` | Observation, programme and specimen identifiers |
| `bw`, `d`, `bt`, `ht` | Web width, effective depth, flange width and flange thickness (mm) |
| `a_d` | Shear span divided by effective depth |
| `fc`, `fyw` | Concrete compressive strength and stirrup yield strength (MPa) |
| `rho_w`, `rho_l`, `rho_f` | Transverse steel, longitudinal steel and FRP reinforcement ratios (fractions) |
| `E_f`, `epsilon_fu` | FRP elastic modulus (GPa) and rupture strain (fraction) |
| `fibre_type`, `layout` | Fibre system and layout (`SB` side bonding, `U` U-wrap, `F` full wrap) |
| `V_kN`, `y` | Measured shear force (kN) and nominal shear stress `1000 V_kN / (bw d)` (MPa) |
| `h`, `pi`, `w`, `B` | Predicted nominal shear stress (MPa), training event rate, programme support weight and within-programme engineering contrast |
| `*_L`, `*_I` | Lower-tail probabilities for the capped log-normalised and full original-scale branches at the 20% tolerance |

Blank cells denote missing measurements. Direct ranking uses `*_I`. SDRS pools both probabilities within each programme and accounts for training support, the engineering contrast and the local probability offset.

## Sources

The main data were adapted from Supplementary file 1 of [Freire, Lima and de Oliveira (2026)](https://doi.org/10.1007/s41024-026-00864-0), published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Duplicate and unresolved records were excluded, selected material properties and loads were corrected, and programme identifiers were assigned. The numeric suffix of each `FRP_r` identifier gives the original worksheet row.

External programmes follow [Texas](https://library.ctr.utexas.edu/ctr-publications/0-6306-1.pdf), [Teo](https://doi.org/10.2174/1874149501711010143), [Chalioris](https://doi.org/10.3390/fib8020013), [Hu](https://doi.org/10.3389/fmats.2020.00292), [Sayed](https://doi.org/10.28991/cej-2020-03091507) and [Yilmaz](https://doi.org/10.3390/buildings13112744).
