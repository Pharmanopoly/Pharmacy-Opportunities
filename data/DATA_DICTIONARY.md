# Data Dictionary: `data/national_tier1.csv`

One row per area: US metro areas (MSAs), states, and rural (nonmetro) regions. The example values are **Indianapolis-Carmel-Greenwood, IN**.

**Blank cells are intentional.** A blank means the agency didn't publish that number for that area, and the `flags` column says why. Nothing in this table is estimated.

---

## 1. Where it is

| Column | Plain meaning | Example |
|---|---|---|
| `geography_type` | **MSA** (metro area), **State**, or **Nonmetro area** (rural region defined by BLS) | MSA |
| `geography` | Area name | Indianapolis-Carmel-Greenwood, IN |
| `area_code` | Government ID code for the area (CBSA code for metros, FIPS code for states) | 26900 |
| `prim_state` | Main state the area is in | IN |

## 2. Pharmacist jobs and pay

**Source:** BLS Occupational Employment and Wage Statistics (OEWS), occupation code 29-1051 (Pharmacists), May 2025. BLS data runs about a year behind.

| Column | Plain meaning | Example | How to read it |
|---|---|---|---|
| `employment` | Number of pharmacists employed in the area | 2,220 | Size of the job market |
| `emp_prse` | Precision of that count, as a % margin of error | 2.6 | Under 5 is solid. Above about 10, treat the count as rough |
| `location_quotient` | Pharmacist concentration vs. the US average (US = 1.0) | 0.97 | **Below 1:** fewer pharmacists than typical, so less competition. **Above 1:** more saturated |
| `jobs_per_1000` | Pharmacist jobs per 1,000 jobs of any kind | 2.01 | Another view of concentration |
| `mean_annual_wage` | Average yearly pay | $143,650 | A few very high or low earners can skew it |
| `median_annual_wage` | Middle yearly pay: half earn more, half earn less | $151,050 | **The best single pay number** |
| `pct10_wage` | 10% of pharmacists earn less than this | $111,950 | Bottom of the market; often part-time roles |
| `pct25_wage` | 25% earn less than this | $135,120 | Roughly new-graduate starting pay |
| `pct75_wage` | 75% earn less; the top quarter earns more | $161,440 | Experienced pharmacists and managers |
| `pct90_wage` | Only the top 10% earn more than this | $170,110 | Top of the market |
| `median_hourly_wage` | Median pay per hour | $72.62 | **Use this to compare job offers** (see the note below) |
| `employment_prior_year` | Pharmacist count one year earlier (May 2024) | 2,320 | |
| `employment_change_pct_yoy` | % change in pharmacist jobs over the year | −4.31 | Negative means fewer pharmacist jobs than last year |

> **Comparing a job offer:** BLS calculates yearly pay as if everyone works 40 hours a week (hourly × 2,080). Convert any offer to an hourly rate first, then compare it with `median_hourly_wage`, or multiply it by 2,080 and compare with the yearly columns. Comparing a 36-hour-a-week salary directly with these yearly figures makes the offer look worse than it is.

## 3. Cost of living

**Source:** Bureau of Economic Analysis (BEA), Regional Price Parities: the newest year BEA has published (2025 as of December 2026). The monthly refresh picks up each new year on its own; the `src_rpp` column names the year in use.

| Column | Plain meaning | Example | How to read it |
|---|---|---|---|
| `rpp_index` | Local prices vs. the US average (US = 100) | 94.6 | 94.6 means about 5% cheaper than average; 110 means 10% pricier |
| `col_adjusted_median` | Median pay adjusted for local prices | $159,667 | **Use this to compare pay across areas fairly** |
| `col_adjusted_pct25` | 25th-percentile pay adjusted for local prices | $142,828 | Cost-adjusted starting pay |

Formula: adjusted pay = pay ÷ (rpp_index ÷ 100). The price index leaves out taxes and leans heavily on rent.

## 4. Who lives there

**Source:** US Census Bureau, American Community Survey (ACS) 5-year estimates: the newest release on the Census API (2020–2024 as of December 2026). Growth is measured against the release five years earlier. The monthly refresh picks up each new release on its own; the `src_acs` column names the years in use.

| Column | Plain meaning | Example | Why it matters |
|---|---|---|---|
| `acs_name` | The area's name in Census records | Indianapolis-Carmel-Greenwood, IN Metro Area | |
| `population` | Residents | 2,130,055 | Size of the patient base |
| `population_5yr_earlier` | Residents five years earlier (the ACS release five years before the current one) | *(blank)* | Blank when the area's boundaries or name changed |
| `pop_growth_5yr_pct` | Population growth % over five years | *(blank)* | Growing areas need more pharmacy capacity |
| `median_age` | Typical resident's age | 36.9 | |
| `median_household_income` | Typical household's yearly income | $79,852 | Local spending power |
| `pct_65_plus` | % of residents aged 65 or older | 14.7 | Older adults fill the most prescriptions (Medicare Part D) |
| `pct_uninsured` | % with no health insurance | 6.8 | Higher means more cash-paying customers but less insurance-covered volume |
| `pct_hispanic` | % Hispanic or Latino (any race) | 8.9 | |
| `pct_white_nh` | % White, non-Hispanic | 67.4 | |
| `pct_black_nh` | % Black or African American, non-Hispanic | 15.0 | |
| `pct_asian_nh` | % Asian, non-Hispanic | 4.0 | |

## 5. Calculated comparisons

| Column | Plain meaning | Example | How to read it |
|---|---|---|---|
| `pharmacists_per_100k` | Pharmacists per 100,000 residents | 104.2 | **Lower means less competition** for each pharmacist |
| `wage_to_local_income` | Median pharmacist pay ÷ typical household income | 1.89 | 1.89 means a pharmacist earns about 1.9 times a typical local household. Higher means pay goes further locally |

## 6. Pharmacies

**Source:** CMS Medicare Part D pharmacy network file (quarterly public file, 2026 Q3), matched to the NPPES provider registry (Nov 2026).

**What counts as a pharmacy:** a community pharmacy contracted to fill Medicare prescriptions at retail. Long-term-care, hospital inpatient, home-infusion, nuclear and mail-order-only pharmacies are excluded. Medicare networks include nearly every open retail pharmacy, so this tracks pharmacies actually operating, not just licensed ones.

| Column | Plain meaning | Example | How to read it |
|---|---|---|---|
| `pharmacies` | Community pharmacies in the area | 317 | |
| `chain` | Pharmacies owned by a chain, supermarket or mass merchant | 275 | |
| `independent` | Independently owned pharmacies | 35 | |
| `clinic_or_health_system` | Pharmacies run by a hospital, clinic, health center, university, county, tribe or the VA | 7 | |
| `pct_chain` / `pct_independent` | Share of the area's pharmacies that are chain / independent | 86.8 / 11.0 | **A higher independent share** suggests independents can compete there |
| `pharmacies_per_100k` | Pharmacies per 100,000 residents | 14.9 | **Lower** means fewer stores per resident: less competition for patients, or an underserved area. US average is about 17 |
| `src_pharmacies` | Source and date | | |

**How "chain" is decided:** the pharmacy's name matches a known chain or grocery brand (CVS, Walgreens, Walmart, Kroger, Albertsons/Safeway, Publix, Costco and others), OR four or more pharmacies share the same legal owner name. Four or more stores is the industry's usual chain cutoff. Owners who register each store under a different company name will be counted as independent.

**Checked against state counts:** Virginia 1,347 vs. 1,402 community pharmacies reported by the state (−4%). Ohio 1,922 vs. 1,799 retail (+7%). Indiana 1,037 vs. 1,328 licensed pharmacies of all types, which is expected to be higher.

**County-level file:** `data/county_pharmacies.csv` has the same pharmacy columns for every US county, plus `county`, `county_fips` and `population`. It's the only source in this project for county-level pharmacy access, for example **Prince George's County, MD: 127 pharmacies, 32% independent, 13.2 per 100,000 residents**.

## 7. State licensing and ownership: `data/state_licensing_ownership.csv`

One row per state, plus DC and Puerto Rico. Join it to the main table with `prim_state` → `state_abbr`.

**Licensing: can you get licensed there, and what does it take?**

| Column | Plain meaning |
|---|---|
| `law_exam` | The pharmacy-law exam you need: **UMPJE** (NABP's new uniform exam), **UMPJE or state MPJE**, **State MPJE**, **Own state exam** (AR, CA, NV, PR) or **No law exam** (AK, ID, IN, MI, NH, VT) |
| `law_exam_notes` | Dates, deadlines and extra steps. For example, Maryland also requires a jurisprudence webinar for UMPJE takers, and Indiana is replacing its exam with a law course |
| `law_exam_confidence` | **confirmed** = named on NABP's pages. **presumed** = not listed anywhere as an exception, so it uses the state MPJE; confirm with that state's board |
| `license_transfer` | How to move an existing license there: NABP's transfer program costs $300 plus $100 per state, and each state board charges its own fee on top |

**Ownership climate: can a pharmacy get paid fairly there?**

| Column | Plain meaning | Why it matters |
|---|---|---|
| `medicaid_fee_min` / `medicaid_fee_max` | What Medicaid pays a community pharmacy per prescription for its work, on top of the drug cost | Higher is better for a pharmacy with many Medicaid patients |
| `medicaid_fee_structure` | Flat, or tiered by volume. Tiered states pay **small pharmacies more** (Ohio: $15.47 under 50,000 Rx/yr vs. $8.30 for big stores) | Tiers act like a startup subsidy for a new independent |
| `pbm_reimbursement_floor` | Whether state law sets a **minimum** a PBM must pay a pharmacy (e.g. Indiana: drug cost + the Medicaid fee) | The single strongest protection for an independent's margins |
| `any_willing_pharmacy` | Whether a PBM must let any pharmacy that accepts its terms into its network | Keeps independents from being shut out of insurance networks |
| `pbm_ownership_restriction` | Laws that stop PBMs from owning pharmacies (Arkansas, Tennessee; both tied up in court) | Limits PBMs steering patients to their own stores |
| `other_pbm_protections` | Spread-pricing bans, audit protections, prompt pay, etc. | |
| `pbm_research_depth` | **VERIFIED** = researched from the laws themselves. **SECONDARY** = from law-firm and NCPA summaries, so check before relying on it. **NOT YET RESEARCHED** = blank isn't "no", it means nobody has checked yet | |

**Legal caveat:** in 2026 three federal appeals courts held that *network-access* rules (any-willing-pharmacy, steering limits) can't be enforced against **self-funded employer plans**. **Payment-floor** laws like Indiana's were left intact. An "any willing pharmacy: YES" protects you less than it sounds for patients on large employers' plans.

**Sources:** NABP (Nov 2026), CMS Medicaid reimbursement table (quarter ending Sep 2026), Frier Levitt and NCPA summaries (2026), and this project's own research.

## 8. Notes and sources

| Column | Plain meaning |
|---|---|
| `flags` | Warnings: why a cell is blank, or when not to compare a row. Indianapolis's says growth wasn't computed because the metro's name and boundaries changed between Census releases |
| `src_oews`, `src_acs`, `src_rpp` | Which dataset each group of columns came from, and its date |

---

## 9. Careers: `data/careers.json`

National pharmacist pay and jobs by work setting, for the app's Careers tab. Built by `pipeline/build_careers.py`.

- **`all`**: every pharmacist in the US (BLS, all employers). The app's dashed reference line.
- **`careers[]`**: one entry per career path. `name`, `blurb` and `path` (training steps) come from `data/reference/careers_content.json`.
- **`bls[]`**: the BLS employer types behind a path, by NAICS code. Each one has `emp` (pharmacists employed), `mean`, `p25`, `med` and `p75` (annual pay). The first one is the headline number.
- **`nobls`**: true when BLS doesn't count the role separately (medical science liaison, nuclear pharmacy).
- **`survey`**: non-government pay figures, labeled as a survey in the app. Today that's only MSL, from the MSL Society 2025 USA survey.

Limits:

- BLS publishes setting-level pay for the **nation only**, so these numbers aren't adjusted for cost of living.
- BLS sorts jobs by **employer**, not job duties. A clinic pharmacist employed by a hospital counts under Hospitals.
- Most MSL, regulatory and faculty jobs held by pharmacists aren't classified as "pharmacist" by BLS.

## Ground rules for comparing rows

1. **Compare metros with metros.** Don't rank a State row against an MSA row. State cost-of-living figures average in cheap rural counties, which makes state pay look better than it is.
2. **Compare pay across areas with the cost-adjusted columns.** A high salary in an expensive city can be worth less than a lower one elsewhere.
3. **Rural (nonmetro) rows have pay data only.** Census and BEA don't publish figures for these BLS-defined regions.
4. **Job counts are not job openings.** `employment` is how many pharmacists work there, not how many positions are open.
5. **Check the date.** BLS pay data runs about a year behind. The `src_` columns show each dataset's reference period.
