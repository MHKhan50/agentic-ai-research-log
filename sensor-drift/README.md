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

## Status
Code and tests ready; first run on the real data pending.
