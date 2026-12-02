"""Aggregate the pharmacy universe to metro, state and county rows and attach per-100k rates."""
import json, sys
import pandas as pd
UNI, TABLE, COUNTYPOP, OUT_TABLE, OUT_COUNTY = sys.argv[1:6]
u = pd.read_csv(UNI, dtype=str)
def agg(key):
    g = u.dropna(subset=[key]).groupby([key, 'ownership']).size().unstack(fill_value=0)
    for c in ['chain', 'independent', 'clinic_or_health_system']:
        if c not in g: g[c] = 0
    g['pharmacies'] = g[['chain', 'independent', 'clinic_or_health_system']].sum(axis=1)
    g['pct_independent'] = (g.independent / g.pharmacies * 100).round(1)
    g['pct_chain'] = (g.chain / g.pharmacies * 100).round(1)
    return g[['pharmacies', 'chain', 'independent', 'clinic_or_health_system', 'pct_chain', 'pct_independent']]
t = pd.read_csv(TABLE, dtype={'area_code': str})
m, s = agg('cbsa'), agg('state_fips')
cols = ['pharmacies', 'chain', 'independent', 'clinic_or_health_system', 'pct_chain', 'pct_independent']
for c in cols: t[c] = pd.NA
mi = t.geography_type.eq('MSA'); si = t.geography_type.eq('State')
t.loc[mi, cols] = m.reindex(t.loc[mi, 'area_code']).values
t.loc[si, cols] = s.reindex(t.loc[si, 'area_code'].str.zfill(2)).values
t['pharmacies_per_100k'] = (pd.to_numeric(t.pharmacies) / t.population * 1e5).round(2)
t['src_pharmacies'] = 'CMS Part D pharmacy network file (quarterly PUF 2026 Q3) + NPPES Nov 2026; community pharmacies only'
t.to_csv(OUT_TABLE, index=False)
cp = json.load(open(COUNTYPOP)); cp = pd.DataFrame(cp[1:], columns=cp[0]); cp['county_fips'] = cp.state + cp.county
cty = agg('county_fips').reset_index().merge(cp[['county_fips', 'NAME', 'B01003_001E']], on='county_fips', how='right')
cty['population'] = pd.to_numeric(cty.B01003_001E)
cty[cols] = cty[cols].fillna(0) if False else cty[cols]
cty['pharmacies_per_100k'] = (cty.pharmacies / cty.population * 1e5).round(2)
cty.drop(columns='B01003_001E').rename(columns={'NAME': 'county'}).to_csv(OUT_COUNTY, index=False)
print('metro rows with counts', t.loc[mi, 'pharmacies'].notna().sum(), '| state rows', t.loc[si, 'pharmacies'].notna().sum(), '| counties', cty.pharmacies.notna().sum())
