"""Count community pharmacies per county / metro / state from the CMS Part D pharmacy network file.

Universe: NPIs flagged PHARMACY_RETAIL=Y in any Part D plan network (CMS quarterly PUF),
matched to an NPPES organization with a pharmacy taxonomy, excluding long-term-care, institutional,
home-infusion, nuclear and mail-order primary taxonomies. Location = ZIP in the network file.
Chain = name matches a known chain/supermarket/mass brand, OR the legal business name is shared by
4+ pharmacies in the universe (NCPDP's 4-or-more-stores convention). Clinic/health-system = not a chain AND (primary
taxonomy Clinic Pharmacy 3336C0002X, or the legal name is a hospital, health center, health system, university,
county, tribal or VA entity). Everything else = independent.
"""
import re, sys
import pandas as pd

NET, NPPES, ZC, ZCS, CTX, DELIN, OUT, ZTR, TPOP = sys.argv[1:10]
EXCL = {'3336L0003X', '3336I0012X', '3336H0001X', '3336N0007X', '3336M0002X', '3336M0003X'}
CHAIN = re.compile(r"\b(?:CVS|WALGREEN|DUANE READE|WAL-?MART|WALMART|SAM'?S (?:CLUB|WEST|EAST)|RITE AID|KROGER|FRED MEYER|KING SOOPERS|"
    r"RALPHS|SMITH'?S FOOD|FRY'?S FOOD|DILLON|HARRIS TEETER|MARIANO|PICK ?'?N ?SAVE|METRO MARKET|BAKER'?S|CITY MARKET|QFC|JAYC|"
    r"SAFEWAY|ALBERTSON|JEWEL|ACME MARKETS|VONS|PAVILIONS|SHAW'?S|STAR MARKET|TOM THUMB|RANDALLS|UNITED SUPERMARKETS|"
    r"PUBLIX|H-?E-?B\b|H\.E\.B|COSTCO|TARGET|MEIJER|HY-?VEE|GIANT EAGLE|GIANT FOOD|STOP ?& ?SHOP|HANNAFORD|FOOD LION|"
    r"WEGMANS|WEIS MARKETS|SHOPRITE|WINN-?DIXIE|SOUTHEASTERN GROCERS|INGLES|RALEY|KINNEY DRUG|DISCOUNT DRUG MART|THRIFTY WHITE|"
    r"BARTELL|SMART ?& ?FINAL|SAVE MART|LUCKY|FOOD CITY|K-?VA-?T|SCHNUCK|DIERBERG|BI-?LO|HARPS|BROOKSHIRE|MARKET STREET|"
    r"FAREWAY|COBORN|CUB FOODS|LOWES FOODS|PRICE CHOPPER|MARKET 32|TOPS MARKETS|BIG Y|AMAZON|KAISER|MEDICINE MAN|FAMILY FARE|SPARTANNASH|"
    r"WINCO|STATER BROS|BASHAS|SMITHS|FOOD 4 LESS|UNITED DRUGS|OPTUM|CAREMARK|EXPRESS SCRIPTS|ACCREDO|CENTERWELL|ALLIANCERX)\b", re.I)
INSTITUTION = r"\b(?:HOSPITAL|HEALTH ?SYSTEM|MEDICAL CENTER|HEALTH CENTER|HEALTH CARE CENTER|UNIVERSITY|CLINIC|COUNTY OF|COUNTY HEALTH|INDIAN|TRIBE|TRIBAL|NATION|VETERANS|COMMUNITY HEALTH|REGIONAL HEALTH|HEALTH NETWORK|HEALTH SERVICES|FQHC)\b"

net = pd.read_csv(NET, dtype=str)
net = net[net.retail == 'True']
pp = pd.read_csv(NPPES, dtype=str)
lbn, dba = 'Provider Organization Name (Legal Business Name)', 'Provider Other Organization Name'
st = 'Provider Business Practice Location Address State Name'
d = net.merge(pp[['NPI', lbn, dba, st, 'primary_taxonomy']], left_on='npi', right_on='NPI', how='inner')
d = d[~d.primary_taxonomy.isin(EXCL)].copy()
d['name'] = (d[lbn].fillna('') + ' | ' + d[dba].fillna('')).str.upper()
d['lbn_norm'] = d[lbn].fillna('').str.upper().str.replace(r'[^A-Z0-9 ]', '', regex=True).str.replace(r'\b(INC|LLC|L L C|CO|CORP|CORPORATION|LTD|LP|PC|PLLC|PA)\b', '', regex=True).str.split().str.join(' ')
size = d.groupby('lbn_norm').npi.transform('count')
d['is_chain'] = d.name.str.contains(CHAIN.pattern, flags=re.I, regex=True) | (size >= 4)
d['ownership'] = 'independent'
inst = d.primary_taxonomy.eq('3336C0002X') | d[lbn].fillna('').str.upper().str.contains(INSTITUTION, regex=True)
d.loc[inst & ~d.is_chain, 'ownership'] = 'clinic_or_health_system'
d.loc[d.is_chain, 'ownership'] = 'chain'

# ZIP -> county: the county holding the largest share of the ZCTA's POPULATION, estimated from 2020 tract
# overlaps (tract population x share of tract land in the ZCTA). Land area alone misplaces towns in large rural
# counties (e.g. Fairbanks AK). Fallback: largest land share. Connecticut: town -> planning region (2022 counties).
zc = pd.read_csv(ZC, sep='|', dtype=str, encoding='utf-8-sig').dropna(subset=['GEOID_ZCTA5_20'])
zc['land'] = pd.to_numeric(zc.AREALAND_PART)
zc = zc.sort_values('land').drop_duplicates('GEOID_ZCTA5_20', keep='last')[['GEOID_ZCTA5_20', 'GEOID_COUNTY_20']]
zs = pd.read_csv(ZCS, sep='|', dtype=str, encoding='utf-8-sig').dropna(subset=['GEOID_ZCTA5_20'])
zs = zs[zs.GEOID_COUSUB_20.str[:2] == '09'].copy(); zs['land'] = pd.to_numeric(zs.AREALAND_PART)
zs = zs.sort_values('land').drop_duplicates('GEOID_ZCTA5_20', keep='last')
ct = pd.read_csv(CTX, sep='|', dtype=str, encoding='utf-8-sig'); ct.columns = [c.split()[0] for c in ct.columns]
ct['new_county'] = '09' + ct.NEW_COUNTYFP
zs = zs.merge(ct[['OLD_COUSUB_GEOID', 'new_county']], left_on='GEOID_COUSUB_20', right_on='OLD_COUSUB_GEOID', how='left')
zt = pd.read_csv(ZTR, sep='|', dtype=str, encoding='utf-8-sig').dropna(subset=['GEOID_ZCTA5_20', 'GEOID_TRACT_20'])
tp = pd.read_csv(TPOP, dtype={'tract': str})
zt = zt.merge(tp, left_on='GEOID_TRACT_20', right_on='tract', how='left')
zt['w'] = zt['pop'].fillna(0) * pd.to_numeric(zt.AREALAND_PART) / pd.to_numeric(zt.AREALAND_TRACT_20).replace(0, pd.NA)
zt['county'] = zt.GEOID_TRACT_20.str[:5]
zw = zt.groupby(['GEOID_ZCTA5_20', 'county']).w.sum().reset_index()
zw = zw[zw.w > 0].sort_values('w').drop_duplicates('GEOID_ZCTA5_20', keep='last')
zmap = zc.set_index('GEOID_ZCTA5_20').GEOID_COUNTY_20
zmap.update(zw.set_index('GEOID_ZCTA5_20').county)
zmap.update(zs.set_index('GEOID_ZCTA5_20').new_county.dropna())
d['county_fips'] = d.zip.map(zmap)
de = pd.read_excel(DELIN, header=2, dtype=str).dropna(subset=['FIPS County Code'])
de['county_fips'] = de['FIPS State Code'] + de['FIPS County Code']
de = de[de['Metropolitan/Micropolitan Statistical Area'] == 'Metropolitan Statistical Area']
d = d.merge(de[['county_fips', 'CBSA Code']], on='county_fips', how='left').rename(columns={'CBSA Code': 'cbsa'})
d['state_fips'] = d.county_fips.str[:2]
d[['npi', 'zip', 'county_fips', 'cbsa', 'state_fips', st, 'ownership', lbn, dba, 'primary_taxonomy']].to_csv(OUT, index=False)
print('community pharmacies:', len(d), '| ZIP not matched to county:', d.county_fips.isna().sum(), '| in a metro:', d.cbsa.notna().sum())
print(d.ownership.value_counts().to_string())
