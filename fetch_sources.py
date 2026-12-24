"""Download every source the Tier 1 table needs, straight from the agencies.

    BLS_KEY=... CENSUS_KEY=... python pipeline/fetch_sources.py --year 2025 --out build/raw

Writes the files build_tier1.py reads:
  oews_{msa,st,bos}{YY}_291051.csv   BLS OEWS via API v2 (SOC 29-1051); also saved to data/history/
  (the API serves only the current OEWS vintage, so year-over-year change needs that history)
  acs_now_{msa,st}.json, acs_base_{msa,st}.json, acs_meta.json  Census ACS 5-year via API, NEWEST release found
  bea/marpp/*.csv, bea/sarpp/*.csv                               BEA Regional Price Parities bulk zips (build uses newest year)
Rule: never estimate. A value BLS suppresses stays blank.
"""
import argparse, io, json, os, sys, time, zipfile
import pandas as pd
import requests

BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
OCC = "291051"
# OEWS datatype code -> column name used in the BLS flat files
DATATYPES = {"01": "TOT_EMP", "02": "EMP_PRSE", "16": "JOBS_1000", "17": "LOC_QUOTIENT", "04": "A_MEAN",
             "11": "A_PCT10", "12": "A_PCT25", "13": "A_MEDIAN", "14": "A_PCT75", "15": "A_PCT90", "08": "H_MEDIAN"}
AREA_TYPE = {"MSA": "4", "State": "2", "Nonmetro area": "6"}


def series_id(gtype, code, dt):
    if gtype == "State":
        area = code.zfill(2) + "00000"; prefix = "S"
    else:  # metro and nonmetro areas share the M prefix and a 7-digit area code
        area = code.zfill(7); prefix = "M"
    return f"OEU{prefix}{area}000000{OCC}{dt}"


def fetch_oews(areas, year, key, out):
    ids = {}
    for _, a in areas.iterrows():
        for dt, col in DATATYPES.items():
            ids[series_id(a.geography_type, a.area_code, dt)] = (a.geography_type, a.area_code, col)
    values = {}  # (year, gtype, code, col) -> value
    keys = list(ids)
    for i in range(0, len(keys), 50):
        body = {"seriesid": keys[i:i + 50], "startyear": str(year - 1), "endyear": str(year), "registrationkey": key}
        for attempt in range(3):
            r = requests.post(BLS_URL, json=body, timeout=60).json()
            if r.get("status") == "REQUEST_SUCCEEDED":
                break
            time.sleep(5)
        else:
            sys.exit(f"BLS API failed: {r.get('message')}")
        for s in r["Results"]["series"]:
            g, c, col = ids[s["seriesID"]]
            for d in s["data"]:
                values[(int(d["year"]), g, c, col)] = d["value"]
        print(f"  BLS {min(i + 50, len(keys))}/{len(keys)} series", flush=True)
    prefix = {"MSA": "msa", "State": "st", "Nonmetro area": "bos"}
    # The BLS API serves only the CURRENT OEWS vintage, so prior years come from data/history/ (saved each run).
    for y in (year,):
        for g, p in prefix.items():
            sub = areas[areas.geography_type == g]
            rows = []
            for _, a in sub.iterrows():
                row = {"AREA": a.area_code, "AREA_TITLE": a.area_title, "AREA_TYPE": AREA_TYPE[g], "PRIM_STATE": a.prim_state,
                       "OCC_CODE": "29-1051"}
                for col in DATATYPES.values():
                    v = values.get((y, g, a.area_code, col))
                    row[col] = v if v not in (None, "-") else "**"
                rows.append(row)
            df = pd.DataFrame(rows)
            df.to_csv(f"{out}/oews_{p}{str(y)[2:]}_291051.csv", index=False)
            os.makedirs("data/history", exist_ok=True)
            df.to_csv(f"data/history/oews_{p}{str(y)[2:]}_291051.csv", index=False)


ACS_LABELS = {  # what each column means, matched against Census's own variable labels so codes can shift between years
    "pop":   ("profile", r"^Estimate!!SEX AND AGE!!Total population$"),
    "age":   ("profile", r"^Estimate!!SEX AND AGE!!Total population!!Median age \(years\)$"),
    "p65":   ("profile", r"^Percent!!SEX AND AGE!!Total population!!65 years and over$"),
    "hisp":  ("profile", r"^Percent!!HISPANIC OR LATINO AND RACE!!Total population!!Hispanic or Latino \(of any race\)$"),
    "white": ("profile", r"^Percent!!HISPANIC OR LATINO AND RACE!!Total population!!Not Hispanic or Latino!!White alone$"),
    "black": ("profile", r"^Percent!!HISPANIC OR LATINO AND RACE!!Total population!!Not Hispanic or Latino!!Black or African American alone$"),
    "asian": ("profile", r"^Percent!!HISPANIC OR LATINO AND RACE!!Total population!!Not Hispanic or Latino!!Asian alone$"),
    "unins": ("subject", r"^Estimate!!Percent Uninsured!!Civilian noninstitutionalized population$"),
    "inc":   ("subject", r"^Estimate!!Households!!Median income \(dollars\)$"),
}


def latest_acs_year(key):
    """Newest ACS 5-year release on the Census API (checks this year back to 2024)."""
    import datetime
    for y in range(datetime.date.today().year, 2023, -1):
        r = requests.get(f"https://api.census.gov/data/{y}/acs/acs5", params={"get": "NAME", "for": "state:24", "key": key}, timeout=60)
        if r.status_code == 200 and r.text.strip().startswith("["):
            return y
    sys.exit("No ACS 5-year release found on the Census API")


def fetch_acs(key, out):
    import re
    base = "https://api.census.gov/data"
    year = latest_acs_year(key)
    codes = {}
    for table in ("profile", "subject"):
        vars_ = requests.get(f"{base}/{year}/acs/acs5/{table}/variables.json", timeout=180).json()["variables"]
        for col, (t, pat) in ACS_LABELS.items():
            if t != table:
                continue
            hits = sorted(k for k, v in vars_.items() if re.match(pat, v.get("label", "")) and k.endswith(("E", "PE")) and not k.endswith("PEA"))
            if not hits:
                sys.exit(f"ACS {year}: no variable matches '{col}' - Census changed its labels; update ACS_LABELS")
            codes[col] = hits[0]  # lowest number = the table's main line for that label
    geos = {"msa": "metropolitan statistical area/micropolitan statistical area:*", "st": "state:*"}
    for tag, geo in geos.items():
        rows = {}
        for table in ("profile", "subject"):
            cols = [c for c, (t, _) in ACS_LABELS.items() if t == table]
            r = requests.get(f"{base}/{year}/acs/acs5/{table}", params={"get": "NAME," + ",".join(codes[c] for c in cols), "for": geo, "key": key}, timeout=180)
            r.raise_for_status()
            d = r.json(); h = d[0]
            for rec in d[1:]:
                g = rec[-1]
                row = rows.setdefault(g, {"geo": g, "NAME": rec[0]})
                for c in cols:
                    row[c] = rec[h.index(codes[c])]
        json.dump(list(rows.values()), open(f"{out}/acs_now_{tag}.json", "w"))
        r = requests.get(f"{base}/{year - 5}/acs/acs5", params={"get": "NAME,B01003_001E", "for": geo, "key": key}, timeout=180)
        r.raise_for_status()
        json.dump([{"geo": x[-1], "NAME": x[0], "pop": x[1]} for x in r.json()[1:]], open(f"{out}/acs_base_{tag}.json", "w"))
        print(f"  Census ACS {year - 4}-{year} {tag}: {len(rows)} areas (growth vs {year - 9}-{year - 5})")
    json.dump({"year": year, "base_year": year - 5, "codes": codes}, open(f"{out}/acs_meta.json", "w"))


def fetch_bea(out):
    for name in ("MARPP", "SARPP"):
        r = requests.get(f"https://apps.bea.gov/regional/zip/{name}.zip", timeout=120)
        r.raise_for_status()
        zipfile.ZipFile(io.BytesIO(r.content)).extractall(f"{out}/bea/{name.lower()}")
        print(f"  BEA {name} ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=2025, help="OEWS reference year (May of this year)")
    ap.add_argument("--areas", default="data/reference/oews_areas.csv")
    ap.add_argument("--out", default="build/raw")
    ap.add_argument("--force-bls", action="store_true", help="re-download OEWS even if this year is already saved")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    bls, census = os.environ.get("BLS_KEY"), os.environ.get("CENSUS_KEY")
    if not bls or not census:
        sys.exit("Set BLS_KEY and CENSUS_KEY environment variables (GitHub: repository secrets).")
    fetch_bea(a.out)
    fetch_acs(census, a.out)
    # OEWS is published once a year, so after the first successful pull we reuse the saved copy in
    # data/history/. That keeps monthly runs from spending ~130 of the key's 500 daily BLS requests.
    yy = str(a.year)[2:]
    saved = [f"data/history/oews_{p}{yy}_291051.csv" for p in ("msa", "st", "bos")]
    if all(os.path.exists(f) for f in saved) and not a.force_bls:
        import shutil
        for f in saved:
            shutil.copy(f, a.out)
        print(f"  BLS OEWS May {a.year} already saved in data/history/ - reused, no API calls")
    else:
        fetch_oews(pd.read_csv(a.areas, dtype=str), a.year, bls, a.out)
    print("done")
