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
```
Kaggle (CPU, Internet on): `notebooks/urban_heat_landsat_cpu.ipynb`.

## Status
Code and tests ready; first run on real scenes pending.
