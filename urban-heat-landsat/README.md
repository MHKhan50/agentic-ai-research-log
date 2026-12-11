# Urban heat from Landsat: how far can vegetation and built-up indices take you?

**Research question:** Studies often predict land-surface temperature from NDVI and NDBI and validate on random pixels.
Because neighbouring pixels are alike, that may overstate accuracy. How much better does a model look on random
pixels than on held-out 2 km blocks of the same city, and does a model trained on other cities work in a new one?

## Data
**USGS Landsat 8/9 Collection 2 Level-2** surface temperature (ST_B10) and surface reflectance (red, NIR, SWIR1),
public domain, read through the Microsoft Planetary Computer STAC. One clear summer scene (June-August 2023-24, cloud
cover under 5%) per city, 30 km x 30 km around the centre: Lahore, Faisalabad, Karachi, Delhi, Cairo, Istanbul, Madrid,
Phoenix. Cloud, shadow and water masked with QA_PIXEL. No imagery is stored here.

## Method
- Per pixel: NDVI, NDBI, a mean-reflectance albedo proxy, surface temperature in degrees C; 30,000 pixels per city.
- **Within a city:** random 25% of pixels held out vs 25% of 2 km blocks held out (5 repeats).
- **Between cities:** leave one city out; also with predictions re-centred on the new city's mean temperature.
- **Models:** ridge regression and gradient boosting. **Metrics:** MAE (degrees C) and R².

## Limits
Land-surface temperature is not air temperature or a person's heat exposure; one scene per city is a snapshot; the
thermal band is coarser than 30 m. Not a heat-health or property tool.

## Run
```bash
pip install numpy scikit-learn pystac-client planetary-computer rasterio pytest
python -m pytest -q
python urban_heat_study.py --out results
python make_figure.py results
```
Kaggle (CPU, Internet on): `notebooks/urban_heat_landsat_cpu.ipynb`.

## Results (first run, Kaggle CPU)
One clear scene per city (cloud cover 0-2%), 0.73-1.04 million valid pixels each; scene IDs are in `results/summary.json`.

![Error within a city and in a new city](results/urban_heat.png)

| Setting | Ridge MAE (°C) | Ridge R² | Boosting MAE (°C) | Boosting R² |
|---|---|---|---|---|
| Same city, random pixels | 1.85 | 0.58 | 1.68 | 0.65 |
| Same city, 2 km blocks | 1.85 | 0.57 | 1.70 | 0.63 |
| New city (trained on the other 7) | 4.78 | -1.74 | 5.26 | -2.46 |
| New city, re-centred on its mean | 2.68 | 0.10 | 3.08 | -0.13 |

1. **Random-pixel validation did not overstate accuracy here.** Holding out 2 km blocks instead of random pixels changed
   MAE by less than 0.02 °C. At this scale the indices carry real signal inside a city.
2. **Moving to a new city is the real problem.** Error rose from about 1.8 °C to 4.8-5.3 °C, and R² went negative: the
   model did worse than simply predicting the new city's average. Phoenix (9.6 °C) and Madrid (6.7 °C) were worst.
3. **Most of that error is the city's overall level, not the pattern inside it.** Shifting predictions to the new city's
   mean temperature cut ridge MAE from 4.78 to 2.68 °C. This needs one known value per city, so it is an upper bound on
   what a cheap calibration could give, not a fully unseen-city result.
4. **Gradient boosting won inside a city but lost between cities** (5.26 vs 4.78 °C): the extra flexibility fitted
   features of the training cities that did not carry over.

## Status
Complete for this question. A paper would need many scenes per city across years, air-temperature stations, and more
climates; this stays a research-log study.

