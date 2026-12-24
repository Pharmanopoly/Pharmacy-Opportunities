"""Build data/careers.json: national pharmacist pay and jobs by work setting.

    BLS_KEY=... python pipeline/build_careers.py --year 2025

Reads the career text (descriptions, training paths, survey figures) from
data/reference/careers_content.json, adds BLS OEWS national industry estimates
for SOC 29-1051, and writes data/careers.json for the app.

BLS publishes setting-level pay for the nation only, not for states or metros.
The pulled numbers are saved to data/history/oews_nat_industry{YY}_291051.csv and
reused on later runs (about 2 API requests per new OEWS year).
Rule: never estimate. A setting BLS suppresses is left out with a printed warning.
"""
import argparse, json, os, sys, time
import pandas as pd
import requests

BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
DT = {"01": "emp", "04": "mean", "12": "p25", "13": "med", "14": "p75"}


def fetch(naics, year, key):
    ids = {f"OEUN0000000{n}291051{d}": (n, col) for n in naics for d, col in DT.items()}
    rows, keys = {}, list(ids)
    for i in range(0, len(keys), 50):
        body = {"seriesid": keys[i:i + 50], "startyear": str(year), "endyear": str(year), "registrationkey": key}
        for _ in range(3):
            r = requests.post(BLS_URL, json=body, timeout=60).json()
            if r.get("status") == "REQUEST_SUCCEEDED":
                break
            time.sleep(5)
        else:
            sys.exit(f"BLS API failed: {r.get('message')}")
        for s in r["Results"]["series"]:
            n, col = ids[s["seriesID"]]
            for d in s["data"]:
                if int(d["year"]) == year and d["value"].replace(".", "").isdigit():
                    rows.setdefault(n, {"naics": n})[col] = int(float(d["value"]))
    if not rows:
        sys.exit(f"BLS returned no May {year} national industry data. Is OEWS_YEAR right?")
    return pd.DataFrame(rows.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=2025)
    ap.add_argument("--content", default="data/reference/careers_content.json")
    ap.add_argument("--out", default="data/careers.json")
    ap.add_argument("--force-bls", action="store_true")
    a = ap.parse_args()
    content = json.load(open(a.content, encoding="utf-8"))
    naics = ["000000"] + sorted({s["naics"] for c in content["careers"] for s in c.get("settings", [])})
    saved = f"data/history/oews_nat_industry{str(a.year)[2:]}_291051.csv"
    if os.path.exists(saved) and not a.force_bls:
        df = pd.read_csv(saved, dtype={"naics": str})
        print(f"  BLS national industry May {a.year} already saved - reused, no API calls")
        missing = set(naics) - set(df.naics)
        if missing:  # a setting was added to careers_content.json since the last pull
            key = os.environ.get("BLS_KEY") or sys.exit("Set BLS_KEY to fetch new settings: " + ", ".join(sorted(missing)))
            df = pd.concat([df, fetch(sorted(missing), a.year, key)], ignore_index=True)
    else:
        key = os.environ.get("BLS_KEY") or sys.exit("Set BLS_KEY (GitHub: repository secret).")
        df = fetch(naics, a.year, key)
    os.makedirs("data/history", exist_ok=True)
    df.to_csv(saved, index=False)
    by = {r.naics: {k: (None if pd.isna(v) else (int(v) if k != "naics" else v)) for k, v in r._asdict().items() if k != "Index"}
          for r in df.itertuples()}
    if "000000" not in by:
        sys.exit("All-pharmacist national row missing from BLS response.")
    out = {"source_bls": f"BLS OEWS national industry-specific estimates, SOC 29-1051 Pharmacists, May {a.year}. "
                         "National only: BLS doesn't publish setting-level pay for cities or states.",
           "year": a.year, "all": {**by["000000"], "label": "All pharmacists"}, "careers": []}
    for c in content["careers"]:
        c = dict(c)
        sets = c.pop("settings", None)
        if sets:
            c["bls"] = []
            for s in sets:
                r = by.get(s["naics"])
                if not r or r.get("med") is None:
                    print(f"  WARNING: no BLS data for {s['naics']} ({s['label']}) - left out")
                    continue
                c["bls"].append({**r, "label": s["label"]})
            if not c["bls"]:
                print(f"  WARNING: {c['id']} has no BLS settings this year - shown without pay")
                c.pop("bls"); c["nobls"] = True
        out["careers"].append(c)
    json.dump(out, open(a.out, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
    print(f"  wrote {a.out}: {len(out['careers'])} careers, all-pharmacist median ${out['all']['med']:,}")


if __name__ == "__main__":
    main()
