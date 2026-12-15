# Demand-response herding: do price-chasing flexible loads create a new peak?

**Research question:** Heat pumps, electric cars and smart appliances can shift their consumption to cheap hours. If
each one independently chases the cheapest hours, do they pile into the same hours and create a new evening or night
peak? At what share of flexible demand does this start, and how much of it does a simple shared scheduler avoid, at
what cost?

## Data
**Open Power System Data, Time series** (version 2020-10-06; [doi:10.25832/time_series/2020-10-06](https://doi.org/10.25832/time_series/2020-10-06)):
hourly German load, wind and solar generation (ENTSO-E Transparency) and day-ahead prices. Net load is load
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

## Results (first run, Kaggle CPU)
455 complete days, 2 October 2018 to 31 December 2019: the German-Luxembourg bidding zone from its start in October
2018. Earlier days had no day-ahead price in the columns read and were dropped. 100 loads x 3 fleet seeds per day.
Peak rise is the increase of the day's peak over net load alone; intervals are 95% bootstrap over days.

![Rise of the daily peak and the fleet's energy cost by policy and fleet size](results/herding.png)

| Flexible share | Peak rise: fixed / greedy / coordinated | Day's peak moves to another hour (greedy) | Coordinated minus greedy, peak rise [95% CI] | Extra cost of coordinating (EUR/MWh) |
|---|---|---|---|---|
| 0.5% | 0.6% / 0.3% / 0.3% | 4% | -0.00 pts | +0.00 |
| 2% | 2.7% / 1.2% / 1.2% | 21% | -0.03 pts [-0.04, -0.02] | +0.00 |
| 5% | 7.4% / 3.8% / 3.5% | 48% | -0.23 pts [-0.29, -0.18] | +0.01 |
| 10% | 16.1% / 11.1% / 10.1% | 77% | -0.99 pts [-1.15, -0.85] | +0.03 |
| 20% | 35.5% / 32.1% / 28.5% | 93% | **-3.62 pts [-3.95, -3.32]** | +0.12 |

1. **Responding to price is cheaper and, at small shares, also gentler on the peak.** Greedy and coordinated loads
   paid 39.3 EUR/MWh against 43.3 for loads that start as early as allowed (-4.0, 95% CI -4.2 to -3.8, on every
   day), and up to a 5% share they roughly halved the rise of the peak.
2. **Herding grows with the flexible share.** The greedy fleet piles into the same cheap hours, and the day's peak
   moves to another hour in 48% of days at a 5% share, 77% at 10% and 93% at 20% (71% for the unresponsive fleet at
   20%). Its advantage over not responding at
   all shrinks from about half the peak rise to a tenth (32.1% against 35.5% at 20%), and on 29% of fleet-days at a 20% share
   it made the peak higher than the unresponsive fleet.
3. **A shared scheduler matters only once the fleet is large.** Below 5% it changes nothing measurable. At 20% it
   cuts the peak rise by 3.6 points (from 32.1% to 28.5%) and is worse than greedy on fewer than 2% of fleet-days,
   for 0.12 EUR/MWh (0.3%) more.

The practical reading: price signals alone work while flexible demand is small; as heat pumps and electric cars grow
towards a tenth of daily energy, the cheapest hours become the new peak, and some coordination (or a price that
responds to the fleet) is needed.

## Limitations
The fleet is synthetic and its windows are simple; there is no thermal comfort model, no network constraint, no
rebound after a shifted load, and prices do not respond to the fleet (so greedy and coordinated costs are almost
equal by construction) (a price-taker assumption that breaks down at large
shares). German national net load is not a local feeder. This is a scheduling study, not a controller for real
infrastructure.
