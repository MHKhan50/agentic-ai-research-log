# Filling a failed air-quality sensor

**Research question:** When a monitoring station's PM2.5 sensor stops reporting, how much better than "carry the last reading forward" do neighbouring stations and a learned model estimate the current value, and how does that change as the outage grows from 1 to 48 hours?

## Why it matters
Air-quality alerts, health studies and city dashboards are built on station readings, and sensors fail: power cuts, maintenance, communication faults. A gap is usually filled silently, most often by repeating the last value. If that is badly wrong during a long outage, a smog episode can be missed. Pakistan's monitoring networks are sparse (see [`pakistan-cities-air/`](../pakistan-cities-air/)), so knowing what a neighbouring station is worth matters there too.

## Data
- **UCI Beijing Multi-Site Air Quality** ([doi:10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G)): hourly PM2.5 and weather at 12 stations, March 2013 to February 2017. Licence CC BY 4.0. Downloaded at run time and not redistributed; the run prints the archive's SHA-256.

## Method
1. **Real outages:** every run of consecutive missing PM2.5 hours at each station is counted, to show which gap lengths actually happen.
2. **Simulated outage:** for a station whose last reading was *k* hours ago (*k* = 1, 3, 6, 12, 24, 48), the current value is estimated by
   - the last reading carried forward;
   - the training-period average for that station, month and hour of day;
   - the median of the other stations at the same hour (at least six reporting);
   - a learned model (gradient-boosted trees on log PM2.5) using the values above, the neighbours' median *k* hours earlier, the station's own weather sensors and the hour of day;
   - the same learned model without neighbours, as if the whole network were out.
3. **No leakage:** everything is fitted on March 2013 to February 2016 and evaluated on March 2016 to February 2017, only at hours where both the true value and the last reading exist.
4. **Uncertainty:** 95% intervals from 200 bootstrap resamples of test days.

The weather sensors are assumed to keep working when the PM2.5 sensor fails; in a full station outage only the climatology and neighbour estimates would be available.

## Run
```bash
pip install -r requirements.txt
python -m pytest -q
python outage_study.py            # downloads the data, writes results/
```
On Kaggle: [`notebooks/air_quality_sensor_outages_cpu.ipynb`](notebooks/air_quality_sensor_outages_cpu.ipynb) (CPU, Internet on).

## Results
To be added from the Kaggle run: `results/mae_by_gap.csv`, `results/real_gaps.csv`, `results/summary.json` and the figures `results/mae_by_gap.png` and `results/real_gaps.png`.

## Limitations
- One city and one network of 12 stations, 2013 to 2017; stations closer together or further apart will gain more or less from neighbours.
- Outages are simulated by hiding readings; real outages may cluster in bad weather or high pollution.
- The learned model is one gradient-boosting set-up without tuning.
