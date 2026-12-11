# Sensor drift: does a gas classifier trained early still work three years later?

**Research question:** Metal-oxide gas sensors drift as they age. A classifier trained in the first months is often left
in service. How fast does it lose accuracy, and which cheap fix keeps it working: retraining on recent labelled data,
retraining on everything so far, or re-centring each new batch without any labels?

## Data
**UCI Gas Sensor Array Drift** (Vergara et al., 2012; [doi:10.24432/C5RP6W](https://doi.org/10.24432/C5RP6W); CC BY 4.0):
13,910 measurements from 16 sensors (128 features), six gases, 10 batches over 36 months. Downloaded at run time,
not redistributed; the run records the archive's SHA-256.

## Method
- **Schemes**, each tested on batches 2-10 in time order: *frozen* (trained on batch 1 only), *frozen + re-centring*
  (each new batch's feature means moved onto the training means; no labels used), *previous* (retrained on the batch
  just before), *expanding* (retrained on all earlier batches).
- **Models:** nearest centroid, logistic regression, gradient boosting; sign-preserving log and scaling fitted on the
  training data only.
- **Metrics:** accuracy and macro-F1 per test batch with 95% bootstrap intervals; paired differences between schemes
  over all test rows.

## Run
```bash
pip install numpy scikit-learn matplotlib pytest
python -m pytest -q
python drift_study.py --out results
```
Kaggle (CPU, Internet on): `notebooks/sensor_drift_cpu.ipynb`.

## Results (first run, Kaggle CPU)
Batch sizes range from 161 to 3,613 measurements. Accuracy below is pooled over all test rows in batches 2-10.

![Accuracy per batch, three models and four schemes](results/drift.png)

| Model | Frozen | Frozen + re-centring | Retrained on previous batch | Retrained on all earlier |
|---|---|---|---|---|
| Nearest centroid | 0.544 | 0.518 | 0.434 | 0.530 |
| Logistic regression | 0.504 | 0.649 | 0.644 | **0.769** |
| Gradient boosting | 0.471 | 0.442 | 0.578 | 0.719 |

1. **A frozen classifier lost much of its accuracy.** Logistic regression fell from 0.86 on batch 2 to 0.45 on
   batch 10; gradient boosting from 0.79 to 0.34.
2. **Retraining on all earlier batches was the most reliable fix**: +0.265 accuracy for logistic regression
   (95% CI +0.257 to +0.274) and +0.249 for boosting (+0.240 to +0.258) over the frozen model.
3. **Retraining on the previous batch alone was risky.** It did well on some batches (0.96 on batch 5) but collapsed on
   batch 10 (0.32 logistic, 0.22 boosting), likely because batch 9 is small (470 rows) next to batch 10 (3,600). Using all earlier batches
   beat it by +0.125 (logistic) and +0.142 (boosting).
4. **Re-centring without labels helped only the linear model.** It gave logistic regression +0.145 (CI +0.137 to
   +0.152) but made nearest centroid (-0.026) and boosting (-0.029) slightly worse. A label-free fix is not safe to
   apply blindly.
5. **Nearest centroid barely benefited from retraining**: its best scheme was close to the frozen model, so a simple
   model is no substitute for refreshed labels.

## Status
Complete for this question. Follow-ups that could make it a paper: domain-adaptation baselines and a cost model for how
many new labels each batch needs.

