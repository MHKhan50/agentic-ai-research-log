# Filling a failed air-quality sensor

**Research question:** When a monitoring station's PM2.5 sensor stops reporting, how much better than "carry the last reading forward" do neighbouring stations and a learned model estimate the current value, and how does that change as the outage grows from 1 to 48 hours?

## Why it matters
Air-quality alerts, health studies and city dashboards are built on station readings, and sensors fail: power cuts, maintenance, communication faults. A gap is usually filled silently, most often by repeating the last value. If that is badly wrong during a long outage, a smog episode can be missed. Pakistan's monitoring networks are sparse (see [`pakistan-cities-air/`](../pakistan-cities-air/)), so knowing what a neighbouring station is worth matters there too.

## Article
[When an air-quality sensor goes silent, its neighbours know more than its last reading](https://masmatixinnovations.co.uk/insights/air-quality-sensor-outage-filling.html)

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
Test period March 2016 to February 2017, about 100,000 station-hours per outage length; mean PM2.5 78 µg/m³. Mean absolute error in µg/m³ with 95% day-bootstrap intervals in `results/mae_by_gap.csv`.

| Hours since last reading | Last reading | Station-month-hour average | Neighbours' median | Learned model | Learned, no neighbours |
|---|---|---|---|---|---|
| 1 | 10.2 | 57.6 | 16.1 | **8.8** | 10.1 |
| 3 | 21.1 | 57.6 | 16.1 | **13.1** | 19.2 |
| 6 | 31.8 | 57.7 | 16.1 | **14.6** | 26.0 |
| 12 | 44.2 | 57.7 | 16.1 | **15.0** | 31.8 |
| 24 | 58.1 | 57.7 | 16.2 | **15.2** | 37.1 |
| 48 | 73.5 | 57.6 | 16.2 | **15.5** | 39.9 |

![Error by outage length](results/mae_by_gap.png)

1. **Carrying the last reading forward is fine for an hour and poor after that.** Its error grows from 10 µg/m³ after 1 hour to 44 after 12 hours and 73 after 48 hours. From 24 hours on it is no better than, and at 48 hours worse than, simply using the station's usual value for that month and hour.
2. **Neighbouring stations make outage length almost irrelevant.** Their median at the same hour is off by about 16 µg/m³ whatever the outage length. They beat the last reading from 3 hours on (by 5.0 µg/m³ at 3 hours, 95% interval 4.2 to 5.7, and by 57 at 48 hours).
3. **The learned model adds most in the first hours.** It combines the last reading with the neighbours and is best at every length (8.8 after 1 hour against 10.2 for the last reading; interval of the difference 1.2 to 1.5). After 12 hours it is within about 1 µg/m³ of the neighbours' median, and their intervals overlap: the neighbours carry nearly all the information.
4. **Without neighbours the network has much less to go on.** If every station is out, the learned model's error rises to 32 after 12 hours and 40 after 48 hours, still better than the last reading but more than twice the error with neighbours.
5. **Long outages are rare but hold much of the missing data.** 2.1% of station-hours were missing, in 2,837 outages. 58% of outages lasted a single hour and only 7.5% six hours or more, yet the 42 outages of 24 hours or more contained 29% of all missing hours; the longest lasted 343 hours (14 days).

![Real outage lengths](results/real_gaps.png)

### Sparse networks
To see how much a thin network loses, each station kept only its 1, 2, 3 or 5 nearest other stations (`python outage_study.py --n-neighbours 1 2 3 5`, Kaggle notebook [`notebooks/air_quality_sparse_network_cpu.ipynb`](notebooks/air_quality_sparse_network_cpu.ipynb)). Mean absolute error in µg/m³ with 95% day-bootstrap intervals; full table in `results/sparse/sparse_network.csv`.

| Nearest stations used | Neighbours' median | Learned model, 1 h | Learned model, 48 h | Last reading, 48 h |
|---|---|---|---|---|
| 1 | 21.2 (19.3–23.0) | 9.6 | 20.2 (18.3–21.9) | 73.5 |
| 2 | 19.5 (17.9–21.3) | 9.3 | 18.4 (16.7–19.9) | 73.9 |
| 3 | 18.7 (16.9–20.4) | 9.3 | 17.7 (16.0–19.3) | 74.3 |
| 5 | 18.9 (17.2–20.6) | 9.4 | 17.9 (16.1–19.4) | 74.5 |
| all 11 (main run) | 16.2 | 8.8 | 15.5 | 73.5 |

6. **Even one neighbour does most of the work.** With a single nearby station, the 48-hour error is 20 µg/m³ against 74 for the last reading and 40 with no neighbours. Going from one neighbour to all eleven lowers it by about 5 µg/m³ more; beyond three neighbours there is no clear gain, and the intervals overlap.

**In practice:** fill gaps of an hour with the last reading or a model; for anything longer, use neighbouring stations. Even one or two nearby monitors keep the error low, so in a sparse network, like those in most Pakistani cities, a second monitor near each existing one is worth more than a better gap-filling model.

## Limitations
- One city and one network of 12 stations, 2013 to 2017; stations closer together or further apart will gain more or less from neighbours.
- Outages are simulated by hiding readings; real outages may cluster in bad weather or high pollution.
- The learned model is one gradient-boosting set-up without tuning.
