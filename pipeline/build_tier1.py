"""Usage: python pipeline/build_tier1.py build/raw data/national_tier1.csv 2025

Build the national Tier 1 pharmacist market table (SOC 29-1051).
Sources: BLS OEWS May 2025 + May 2024 (MSA, state, nonmetro files), ACS 5-yr 2020-2024 and 2015-2019 (Census API),
BEA RPP 2024 (MARPP/SARPP bulk). Rule: never estimate; unavailable -> blank + flag."""
import pandas as pd, json, sys, os
D = sys.argv[1]; OUT = sys.argv[2]; YEAR = int(sys.argv[3]) if len(sys.argv) > 3 else 2025
DL = D + '/bea'; YY = str(YEAR)[2:]; PY = str(YEAR - 1)[2:]

def num(s):
    return pd.to_numeric(s.replace({'**': None, '*': None, '#': None}), errors='coerce')

def oews(f):
    df = pd.read_csv(f, dtype=str)
    o = pd.DataFrame({'area_code': df.AREA.str.zfill(5) if df.AREA_TYPE.iloc[0]=='4' else df.AREA, 'oews_title': df.AREA_TITLE,
        'prim_state': df.PRIM_STATE, 'employment': num(df.TOT_EMP), 'emp_prse': num(df.EMP_PRSE),
        'location_quotient': num(df.LOC_QUOTIENT), 'jobs_per_1000': num(df.JOBS_1000),
        'mean_annual_wage': num(df.A_MEAN), 'median_annual_wage': num(df.A_MEDIAN),
        'pct10_wage': num(df.A_PCT10), 'pct25_wage': num(df.A_PCT25), 'pct75_wage': num(df.A_PCT75), 'pct90_wage': num(df.A_PCT90),
        'median_hourly_wage': num(df.H_MEDIAN)})
    o['top_coded'] = df[['A_PCT90','A_PCT75','A_MEDIAN']].eq('#').any(axis=1).values
    return o

def acs(f):
    d = json.load(open(f)); return pd.DataFrame(d[1:], columns=d[0])

def rpp(f, codecol='code'):
    r = pd.read_csv(f, encoding='latin-1', dtype=str); r = r[r.LineCode.fillna('').str.strip()=='1'].copy()
    r[codecol] = r.GeoFIPS.str.replace('"','').str.strip()
    return r[[codecol,'GeoName','2024']].rename(columns={'2024':'rpp_index','GeoName':'bea_name'}).assign(rpp_index=lambda x: pd.to_numeric(x.rpp_index, errors='coerce'))

def demog(prefix, geocol, codekey):
    p = acs(f'{D}/acs24_dp05_{prefix}.json'); s = acs(f'{D}/acs24_sub_{prefix}.json'); p19 = acs(f'{D}/acs19_pop_{prefix}.json')
    g = p.merge(s.drop(columns='NAME'), on=geocol)
    g = g.merge(p19.rename(columns={'NAME':'NAME_2019','B01003_001E':'pop_2019'}), on=geocol, how='left')
    for c in ['DP05_0001E','DP05_0018E','DP05_0024PE','DP05_0029PE','DP05_0090PE','DP05_0096PE','DP05_0097PE','DP05_0099PE','S2701_C05_001E','S1901_C01_012E','pop_2019']:
        g[c] = pd.to_numeric(g[c], errors='coerce').where(lambda v: v >= 0)   # Census uses negative sentinels for N/A
    same = g.NAME == g.NAME_2019
    out = pd.DataFrame({codekey: g[geocol], 'acs_name': g.NAME, 'population': g.DP05_0001E,
        'population_2015_2019': g.pop_2019.where(same),
        'median_age': g.DP05_0018E, 'median_household_income': g.S1901_C01_012E, 'pct_65_plus': g.DP05_0024PE,
        'pct_uninsured': g.S2701_C05_001E, 'pct_hispanic': g.DP05_0090PE, 'pct_white_nh': g.DP05_0096PE,
        'pct_black_nh': g.DP05_0097PE, 'pct_asian_nh': g.DP05_0099PE})
    out['pop_growth_5yr_pct'] = ((out.population/out.population_2015_2019 - 1)*100).round(2)
    out['growth_flag'] = ['' if s_ else 'NOT COMPUTED: area name differs between ACS 2019 and 2024 vintages (likely redefinition)' for s_ in same]
    out['_age_check'] = (g.DP05_0024PE - g.DP05_0029PE).abs()
    return out

# --- Metros
m25 = oews(f'{D}/oews_msa{YY}_291051.csv'); import os
prior = f'{D}/oews_msa{PY}_291051.csv'
prior = prior if os.path.exists(prior) else f'data/history/oews_msa{PY}_291051.csv'
m24 = oews(prior)[['area_code','employment']].rename(columns={'employment':'employment_prior_year'})
msa = m25.merge(m24, on='area_code', how='left')
msa = msa.merge(demog('msa', 'metropolitan statistical area/micropolitan statistical area', 'area_code'), on='area_code', how='left')
msa = msa.merge(rpp(f'{DL}/marpp/MARPP_MSA_2008_2024.csv', 'area_code'), on='area_code', how='left')
msa.insert(0, 'geography_type', 'MSA')
# --- States
st = oews(f'{D}/oews_st{YY}_291051.csv'); st['area_code'] = st.area_code.str[:2]
st = st.merge(demog('st', 'state', 'area_code'), on='area_code', how='left')
sr = rpp(f'{DL}/sarpp/SARPP_STATE_2008_2024.csv'); sr['area_code'] = sr.code.str[:2]
st = st.merge(sr.drop(columns='code'), on='area_code', how='left'); st.insert(0, 'geography_type', 'State')
# --- Nonmetro (OEWS only: no ACS or BEA geography matches these OEWS-defined regions)
bos = oews(f'{D}/oews_bos{YY}_291051.csv'); bos.insert(0, 'geography_type', 'Nonmetro area')

t = pd.concat([msa, st, bos], ignore_index=True)
t.insert(1, 'geography', t.oews_title)
t['employment_change_pct_yoy'] = ((t.employment/t.employment_prior_year - 1)*100).round(2)
t['col_adjusted_median'] = (t.median_annual_wage/(t.rpp_index/100)).round(0)
t['col_adjusted_pct25'] = (t.pct25_wage/(t.rpp_index/100)).round(0)
t['pharmacists_per_100k'] = (t.employment/t.population*1e5).round(2)
t['wage_to_local_income'] = (t.median_annual_wage/t.median_household_income).round(3)
# Pharmacy counts (refreshed quarterly by pipeline/pharmacy_counts.py + aggregate_pharmacies.py)
PH = 'data/reference/pharmacies_by_area.csv'
if os.path.exists(PH):
    ph = pd.read_csv(PH, dtype={'area_code': str})
    t = t.merge(ph, on=['geography_type', 'area_code'], how='left')
    t['pharmacies_per_100k'] = (t.pharmacies / t.population * 1e5).round(2)
flags = []
for _, r in t.iterrows():
    f = []
    if r.geography_type=='Nonmetro area': f.append('OEWS-defined nonmetro region: no matching ACS or BEA geography, demographic/RPP cells intentionally blank')
    elif pd.isna(r.rpp_index): f.append('No BEA RPP for this area (BEA does not publish RPP for Puerto Rico/territories)')
    if pd.isna(r.employment): f.append('OEWS suppressed employment (**)')
    if r.top_coded: f.append('Wage percentile top-coded by BLS (#)')
    if isinstance(r.get('growth_flag'), str) and r.growth_flag: f.append(r.growth_flag)
    if r.geography_type=='State': f.append('STATE ROW: do not rank against MSA rows (state RPP averages in rural counties)')
    flags.append('; '.join(f))
t['flags'] = flags
t['src_oews'] = f'BLS OEWS SOC 29-1051, May {YEAR} (employment change vs May {YEAR-1})'
t['src_acs'] = 'ACS 5-yr 2020-2024 (DP05, S1901, S2701); growth vs ACS 5-yr 2015-2019 B01003'
t['src_rpp'] = 'BEA Regional Price Parities 2024, all items (MARPP/SARPP, released 2026)'
t = t.drop(columns=['_age_check','growth_flag','top_coded','oews_title','bea_name'])
t.to_csv(OUT, index=False); print(t.geography_type.value_counts().to_string()); print('rows', len(t))
