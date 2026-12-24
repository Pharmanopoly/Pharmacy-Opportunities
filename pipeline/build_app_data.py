"""Build docs/data.json for the web app (GitHub Pages) from the repo's data files.

    python pipeline/build_app_data.py

Reads data/national_tier1.csv (metro rows), data/state_licensing_ownership.csv,
data/county_pharmacies.csv and data/reference/metro_points.json (map positions,
Albers USA 975x610, from the Census 2023 CBSA Gazetteer). Copies data/careers.json
to docs/careers.json. Never estimates: a blank cell stays null.
"""
import datetime, json, math, shutil
import pandas as pd

def num(v, nd=None):
    if v is None or (isinstance(v, float) and math.isnan(v)) or v == "":
        return None
    v = float(v)
    if nd is not None:
        v = round(v, nd)
    return int(v) if nd == 0 else v

METRO = {  # app field: (csv column, rounding)
    "emp": ("employment", None), "lq": ("location_quotient", None), "mean": ("mean_annual_wage", 0),
    "med": ("median_annual_wage", 0), "p10": ("pct10_wage", 0), "p25": ("pct25_wage", 0),
    "p75": ("pct75_wage", 0), "p90": ("pct90_wage", 0), "hmed": ("median_hourly_wage", None),
    "empchg": ("employment_change_pct_yoy", None), "rpp": ("rpp_index", None),
    "colmed": ("col_adjusted_median", None), "colp25": ("col_adjusted_pct25", None),
    "pop": ("population", None), "growth": ("pop_growth_5yr_pct", None), "age": ("median_age", None),
    "inc": ("median_household_income", None), "p65": ("pct_65_plus", None), "unins": ("pct_uninsured", None),
    "hisp": ("pct_hispanic", None), "white": ("pct_white_nh", None), "black": ("pct_black_nh", None),
    "asian": ("pct_asian_nh", None), "rph100k": ("pharmacists_per_100k", None),
    "w2i": ("wage_to_local_income", None), "rx": ("pharmacies", None), "rxind": ("independent", None),
    "rxchain": ("chain", None), "pind": ("pct_independent", None), "rx100k": ("pharmacies_per_100k", None),
}
RULES = ["state", "law_exam", "law_exam_notes", "law_exam_confidence", "license_transfer",
         "medicaid_fee_structure", "pbm_reimbursement_floor", "any_willing_pharmacy",
         "pbm_ownership_restriction", "other_pbm_protections", "pbm_research_depth"]


def main():
    t = pd.read_csv("data/national_tier1.csv", dtype={"area_code": str})
    pts = json.load(open("data/reference/metro_points.json"))
    msa = t[t.geography_type == "MSA"]
    metros = []
    for r in msa.itertuples(index=False):
        r = r._asdict()
        m = {"code": r["area_code"], "name": r["geography"], "st": r["prim_state"], "type": "MSA"}
        for k, (col, nd) in METRO.items():
            m[k] = num(r[col], nd)
        if m["code"] in pts:
            m["xy"] = pts[m["code"]]
        metros.append(m)
    s = pd.read_csv("data/state_licensing_ownership.csv", dtype=str, keep_default_na=False)
    rules = {}
    for r in s.itertuples(index=False):
        r = r._asdict()
        rules[r["state_abbr"]] = {**{k: (r[k] or None) for k in RULES},
                                   "medicaid_fee_min": num(r["medicaid_fee_min"]), "medicaid_fee_max": num(r["medicaid_fee_max"])}
    c = pd.read_csv("data/county_pharmacies.csv", dtype={"county_fips": str})
    counties = [{"fips": r.county_fips, "name": r.county, "pop": num(r.population, 0), "rx": num(r.pharmacies),
                 "rxind": num(r.independent), "pind": num(r.pct_independent), "rx100k": num(r.pharmacies_per_100k)}
                for r in c.itertuples(index=False)]
    first = msa.iloc[0]
    meta = {"oews": first.src_oews, "acs": first.src_acs, "rpp": first.src_rpp, "rx": first.src_pharmacies,
            "built": datetime.date.today().isoformat()}
    json.dump({"meta": meta, "metros": metros, "rules": rules, "counties": counties},
              open("docs/data.json", "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
    shutil.copy("data/careers.json", "docs/careers.json")
    print(f"  wrote docs/data.json: {len(metros)} metros, {len(rules)} states, {len(counties)} counties")


if __name__ == "__main__":
    main()
