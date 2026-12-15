# Demand-response herding: do price-chasing flexible loads create a new peak?

**Research question:** Heat pumps, electric cars and smart appliances can shift their consumption to cheap hours. If
each one independently chases the cheapest hours, do they pile into the same hours and create a new evening or night
peak? At what share of flexible demand does this start, and how much of it does a simple shared scheduler avoid, at
what cost?

## Data
**Open Power System Data, Time series** (version 2020-10-06; [doi:10.25832/time_series/2020-10-06](https://doi.org/10.25832/time_series/2020-10-06)):
hourly German load, wind and solar generation (ENTSO-E Transparency) and day-ahead prices, 2015-2019. Net load is load
minus wind and solar. Downloaded at run time, not redistributed; the run records the file's SHA-256. Provider
attribution as in the OPSD documentation.

## Method
- **Fleet (synthetic):** 100 flexible loads per day: heat pumps (2-4 h within a daytime window), EVs (3-6 h, plugged in
  16:00-21:00, must finish by midnight) and appliances (1-2 h). Their total daily energy is set to 0.5%, 2%, 5%, 10% or
  20% of the day's net load. Three fleet seeds.
- **Policies:** *fixed* (start as early as allowed, no price response); *greedy* (each load independently takes its
  cheapest block); *coordinated* (loads placed one at a time, each minimising price plus a penalty for every 1% it would
  add to the day's peak).
- **Metrics per day:** rise of the daily peak of net load plus fleet over net load alone; average price paid by the
  fleet; whether the peak moves to a new hour. Means over days, 95% bootstrap intervals over days for paired
  differences between policies.

## Run
```bash
pip install numpy pandas matplotlib pytest
python -m pytest -q
python herding_study.py --download --out results
```
Kaggle (CPU, Internet on): `notebooks/demand_response_herding_cpu.ipynb`.

## Results
Pending the first full run on Kaggle; the code and tests are in place (4 tests pass on synthetic days).

## Limitations
The fleet is synthetic and its windows are simple; there is no thermal comfort model, no network constraint, no
rebound after a shifted load, and prices do not respond to the fleet (a price-taker assumption that breaks down at large
shares). German national net load is not a local feeder. This is a scheduling study, not a controller for real
infrastructure.
