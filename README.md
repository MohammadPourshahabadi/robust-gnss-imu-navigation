# Robust GNSS/IMU Navigation in Urban Canyons via XGBoost-Guided Factor Graph Optimization

**Rojan Roshankar · Mohammad Pourshahabadi · Amin Akbari Tochaei · Helena Hirvaskoski**
Course project, *Applied Machine Learning*, University of Vaasa, November 2026 · [📄 Full report (PDF)](report/UrbanNav_Report.pdf)

GPS-type positioning (GNSS) gets much worse in city streets, where tall buildings block and reflect satellite signals. It gets worse again under **jamming**, which drowns out the signal, and **spoofing**, which fakes a strong signal that slowly drags the position away. This project trains an **XGBoost** classifier to spot suspect satellite measurements from their physical properties alone. It then feeds that anomaly probability into a **tightly-coupled GNSS/IMU factor graph (GTSAM)**, so bad measurements are down-weighted before they can pull the solution off course.

On a real 786-second Hong Kong street-canyon recording with simulated jamming and spoofing, **3D position error drops from 53.99 m to 6.52 m** (8.86 m under a stricter, leakage-free split). Against spoofing it drops from **59.5 m to 4.7 m**.

![Trajectory and position error: Standard factor graph vs. XGBoost-guided factor graph](figures/trajectory_and_error.png)

## Results

Nine versions of the pipeline were run on the same 786-second trajectory, with the same ingredients in different orders:

| Configuration | 3D position RMSE | 3D velocity RMSE | Classifier ROC-AUC |
| --- | ---: | ---: | ---: |
| Standard factor graph (unweighted baseline) | 53.99 m | 2.21 m/s | – |
| Huber-robust factor graph | 46.08 m | ~1.42 m/s | – |
| Hard gating only, no inflation | 46.41 m | ~1.45 m/s | 0.914 |
| Factor graph → XGBoost → factor graph (hard gate) | 320.62 m | 6.06 m/s | 0.915 |
| Factor graph → XGBoost → factor graph (soft, warm start) | 35.05 m | 1.20 m/s | 0.915 |
| XGBoost → factor graph (1 pass) | 13.50 m | ~0.52 m/s | 0.914 |
| Refined 2-pass closed loop | 11.54 m | 0.44 m/s | 0.924 |
| GroupKFold XGBoost → factor graph (leakage-safe) | **8.86 m** | 0.47 m/s | 0.950 |
| **Stratified XGBoost → factor graph (proposed)** | **6.52 m** | **0.37 m/s** | **0.991** |

- **Order matters more than any hyperparameter.** Running the factor graph first and then hard-gating on its output makes things *worse* (320 m): the drifted first pass makes clean satellites look faulty. The classifier has to run first, on features that don't depend on the graph.
- **Spoofing is where it helps most** (59.5 m → 4.7 m, −92%). Spoofing is built to keep signal strength looking normal, but it can't easily fake consistent dual-frequency delays and code-Doppler agreement across every satellite at once.
- **Classifier** (5-fold stratified CV): ROC-AUC 0.991, F1 0.931, accuracy 95.7%, recall 84.0% on jamming and 100% on spoofing.
- **Robustness audit:** changing the weighting hyperparameters moves the error by only ±1.4 m. Tripling the IMU noise and adding a fixed bias changes it by +0.00 m.
- **Limitation:** trained on the first half of the route and tested on the second, ROC-AUC falls to 0.76. The method works *within* a street, but isn't yet shown to work *across* different ones.

![ROC curve and top features](figures/xgboost_roc_and_features.png)

## How it works

```
RINEX observations + broadcast ephemeris        Xsens IMU (400 Hz)
        │ satellite position/velocity,                 │ rotate FLU → RFU
        │ Klobuchar / Saastamoinen / Sagnac            │
        ▼                                              ▼
 11 leak-free physical features per observation    IMU preintegration (GTSAM)
        │                                              │
        ▼                                              │
 XGBoost → anomaly probability pᵢ ∈ [0, 1]             │
        │                                              │
        ▼                                              ▼
 Factor graph: pose · velocity · IMU bias · clock  (3,144 states, 786 epochs)
   ├─ hard gate:  drop if pᵢ ≥ threshold (≈ 0.60; keep ≥ 4 satellites per epoch)
   ├─ inflate:    σᵢ = σ₀ / sin(elᵢ) · exp(4.5 · pᵢ²)
   └─ Cauchy kernel (c = 2.0) on the inflated residual
        │  two Levenberg–Marquardt passes (warm start, then fully weighted)
        ▼
 Trajectory, scored against NovAtel SPAN-CPT ground truth
```

**Features** (chosen to be physical and free of label leakage):
- **Signal strength and geometry:** `cn0`, `cn0_drop_db`, `el_deg`
- **Multi-frequency consistency:** `dual_freq_diff_m`, `ep_dual_freq_max`
- **Code–Doppler consistency:** `code_dop_div_rel`
- **Short-term inertial innovation:** `imu_pr_innov_m`, `imu_pr_innov_abs`, `imu_dop_innov_abs`
- **Epoch-level aggregates:** `ep_cn0_mean`, `ep_innov_mad`

**XGBoost settings (proposed model):** 220 trees, depth 5, learning rate 0.05, row and column subsampling 0.85, and a balanced `scale_pos_weight` for each fold.

**Validation:** three train/test splits of increasing strictness: 5-fold stratified, 5-fold GroupKFold on contiguous time blocks, and an out-of-time first-half/second-half split. Plus a six-part robustness audit.

## Repository layout

| Path | What it is |
| --- | --- |
| [`urbannav_pipeline.ipynb`](urbannav_pipeline.ipynb) | The full pipeline in 19 blocks: data loading → RINEX processing → attack injection & XGBoost → factor graphs → validation → figures |
| [`scripts/download_data.py`](scripts/download_data.py) | Downloads the UrbanNav recording, ground truth, IMU and ephemeris into `data/` |
| [`data/README.md`](data/README.md) | What each data file is and how it's used |
| [`report/UrbanNav_Report.pdf`](report/UrbanNav_Report.pdf) | 15-page project report: method, results, discussion |
| [`figures/`](figures/) | Figures from the report |

## Run it

```bash
pip install -r requirements.txt
python scripts/download_data.py     # dataset → data/UrbanNavDataset/
jupyter notebook urbannav_pipeline.ipynb
```

Run the notebook from the repository folder, top to bottom. Results and figures go to `outputs/`. To use data stored elsewhere, set `URBANNAV_ROOT` (dataset folder) and `URBANNAV_OUTPUT` (results folder).

## Team

- Rojan Roshankar
- Mohammad Pourshahabadi
- Amin Akbari Tochaei
- Helena Hirvaskoski

University of Vaasa, *Applied Machine Learning*, 2026. To cite this work, use [`CITATION.cff`](CITATION.cff), or click **"Cite this repository"** on GitHub.

## Acknowledgements

Data: [UrbanNav](https://github.com/IPNL-POLYU/UrbanNavDataset) by the Intelligent Positioning and Navigation Laboratory, The Hong Kong Polytechnic University, released under the MIT License. See [`data/README.md`](data/README.md) for the papers to cite. Factor graphs are built with [GTSAM](https://github.com/borglab/gtsam).
