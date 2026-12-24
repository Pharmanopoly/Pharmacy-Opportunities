"""Usage: python pipeline/build_tier1.py build/raw data/national_tier1.csv 2025

Build the national Tier 1 pharmacist market table (SOC 29-1051).
Sources: BLS OEWS (MSA, state, nonmetro), the NEWEST ACS 5-yr release and the one 5 years earlier (Census API),
the NEWEST BEA RPP year (MARPP/SARPP bulk). Rule: never estimate; unavailable -> blank + flag."""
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

def rpp(pattern, codecol='code'):
    """BEA RPP, all items, from the NEWEST year column that has data."""
    import glob
    f = sorted(glob.glob(pattern))[-1]
    r = pd.read_csv(f, encoding='latin-1', dtype=str); r = r[r.LineCode.fillna('').str.strip()=='1'].copy()
    r[codecol] = r.GeoFIPS.str.replace('"','').str.strip()
    years = [c for c in r.columns if c.isdigit() and pd.to_numeric(r[c], errors='coerce').notna().mean() > 0.5]
    y = max(years); RPP_YEAR[0] = y
    return r[[codecol,'GeoName',y]].rename(columns={y:'rpp_index','GeoName':'bea_name'}).assign(rpp_index=lambda x: pd.to_numeric(x.rpp_index, errors='coerce'))
RPP_YEAR = [None]
META = json.load(open(f'{D}/acs_meta.json'))
AY, BY = META['year'], META['base_year']

def demog(prefix, geocol, codekey):
    now = pd.DataFrame(json.load(open(f'{D}/acs_now_{prefix}.json')))
    base = pd.DataFrame(json.load(open(f'{D}/acs_base_{prefix}.json'))).rename(columns={'NAME': 'NAME_base', 'pop': 'pop_base'})
    g = now.merge(base, on='geo', how='left')
    for c in ['pop','age','p65','hisp','white','black','asian','unins','inc','pop_base']:
        g[c] = pd.to_numeric(g[c], errors='coerce').where(lambda v: v >= 0)   # Census uses negative sentinels for N/A
    same = g.NAME == g.NAME_base
    out = pd.DataFrame({codekey: g.geo, 'acs_name': g.NAME, 'population': g['pop'],
        'population_5yr_earlier': g.pop_base.where(same),
        'median_age': g.age, 'median_household_income': g.inc, 'pct_65_plus': g.p65,
        'pct_uninsured': g.unins, 'pct_hispanic': g.hisp, 'pct_white_nh': g.white,
        'pct_black_nh': g.black, 'pct_asian_nh': g.asian})
    out['pop_growth_5yr_pct'] = ((out.population/out.population_5yr_earlier - 1)*100).round(2)
    out['growth_flag'] = ['' if s_ else f'NOT COMPUTED: area name differs between ACS {BY} and {AY} vintages (likely redefinition)' for s_ in same]
    return out

# --- Metros
m25 = oews(f'{D}/oews_msa{YY}_291051.csv'); import os
prior = f'{D}/oews_msa{PY}_291051.csv'
prior = prior if os.path.exists(prior) else f'data/history/oews_msa{PY}_291051.csv'
m24 = oews(prior)[['area_code','employment']].rename(columns={'employment':'employment_prior_year'})
msa = m25.merge(m24, on='area_code', how='left')
msa = msa.merge(demog('msa', 'metropolitan statistical area/micropolitan statistical area', 'area_code'), on='area_code', how='left')
msa = msa.merge(rpp(f'{DL}/marpp/MARPP_MSA_*.csv', 'area_code'), on='area_code', how='left')
msa.insert(0, 'geography_type', 'MSA')
# --- States
st = oews(f'{D}/oews_st{YY}_291051.csv'); st['area_code'] = st.area_code.str[:2]
st = st.merge(demog('st', 'state', 'area_code'), on='area_code', how='left')
sr = rpp(f'{DL}/sarpp/SARPP_STATE_*.csv'); sr['area_code'] = sr.code.str[:2]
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
t['src_acs'] = f'ACS 5-yr {AY-4}-{AY} (DP05, S1901, S2701); growth vs ACS 5-yr {BY-4}-{BY} B01003'
t['src_rpp'] = f'BEA Regional Price Parities {RPP_YEAR[0]}, all items (MARPP/SARPP)'
t = t.drop(columns=['growth_flag','top_coded','oews_title','bea_name'])
t.to_csv(OUT, index=False); print(t.geography_type.value_counts().to_string()); print('rows', len(t))
