# Pharmacy Opportunity

A research tool for pharmacy students: where pharmacist pay, demand and ownership opportunity are strongest across the US.

## What's here now

Column definitions: `data/DATA_DICTIONARY.md`. County-level pharmacy access: `data/county_pharmacies.csv`. State licensing and ownership climate: `data/state_licensing_ownership.csv`.

`data/national_tier1.csv` has one row per area: 391 metros, 54 states and territories, and 135 rural (nonmetro) regions.

| Column group | Source | Reference period |
|---|---|---|
| Pharmacist employment, location quotient, wages (mean, median, 10th–90th percentile) | BLS OEWS, SOC 29-1051 | May 2025, published 2026. About a year behind, like all OEWS data. |
| Cost of living (RPP) and cost-adjusted wages | BEA Regional Price Parities | Newest year (2025) |
| Population, growth, age, income, 65+, uninsured, race/ethnicity | Census ACS 5-year | Newest release (2020–2024), growth vs 5 years earlier |
| Pharmacies, chain vs. independent, pharmacies per 100k | CMS Part D pharmacy network file + NPPES | 2026 Q3 |
| Pay and jobs by work setting (`data/careers.json`) | BLS OEWS national industry estimates, SOC 29-1051 | May 2025, national only |

## Website

The app lives in `docs/` and is published with GitHub Pages after every refresh. `pipeline/build_app_data.py` turns the data files into `docs/data.json` and copies `data/careers.json` to `docs/careers.json`. Map positions for metros are in `data/reference/metro_points.json`.

## Rules the data follows

- **Never estimate.** If an agency doesn't publish a number, the cell is blank and the `flags` column says why.
- **Cost-adjusted wage** = wage ÷ (RPP ÷ 100).
- **State rows are not ranked against metro rows.** State cost-of-living figures average in cheap rural counties.
- **Rural rows have wages only.** Census and BEA don't publish data for BLS's nonmetro regions.

## How it updates

`.github/workflows/refresh-data.yml` runs on the 1st of each month, and you can also start it by hand from the **Actions** tab. It:

1. `pipeline/fetch_sources.py` downloads fresh data from BLS, Census and BEA.
2. `pipeline/build_tier1.py` joins it into `data/national_tier1.csv`.
3. `pipeline/build_careers.py` builds `data/careers.json` (pay by work setting) from BLS plus the text in `data/reference/careers_content.json`.
4. `pipeline/build_app_data.py` rebuilds the website's data in `docs/`.
5. Saves the result back to this repository, then publishes `docs/` as the website.

To change a career's description or training steps, edit `data/reference/careers_content.json`. The BLS numbers fill in on the next run.

It needs two repository secrets (**Settings → Secrets and variables → Actions → New repository secret**):

- `BLS_KEY`: free key from data.bls.gov/registrationEngine/
- `CENSUS_KEY`: free key from api.census.gov/data/key_signup.html

**Each spring when BLS releases new OEWS data**, change `OEWS_YEAR` in the workflow file (for example 2025 → 2026). The BLS API serves only the latest year, so each run saves a copy to `data/history/`. That saved copy is how year-over-year change is computed.

## Run it yourself

```
pip install -r requirements.txt
BLS_KEY=... CENSUS_KEY=... python pipeline/fetch_sources.py --year 2025 --out build/raw
python pipeline/build_tier1.py build/raw data/national_tier1.csv 2025
BLS_KEY=... python pipeline/build_careers.py --year 2025
```

## Coming next

- Automate the quarterly pharmacy-count refresh (today it is run by hand: `pipeline/pharmacy_counts.py` then `pipeline/aggregate_pharmacies.py`)
- Finish PBM-law research for the 23 states marked NOT YET RESEARCHED, and verify the SECONDARY ones
