"""State licensing + ownership-climate table (Tier 2), v1 2026-12-02. Every cell carries a source and a confidence level."""
import pandas as pd
NAMES = {'AL':'Alabama','AK':'Alaska','AZ':'Arizona','AR':'Arkansas','CA':'California','CO':'Colorado','CT':'Connecticut','DE':'Delaware','DC':'District of Columbia','FL':'Florida','GA':'Georgia','HI':'Hawaii','ID':'Idaho','IL':'Illinois','IN':'Indiana','IA':'Iowa','KS':'Kansas','KY':'Kentucky','LA':'Louisiana','ME':'Maine','MD':'Maryland','MA':'Massachusetts','MI':'Michigan','MN':'Minnesota','MS':'Mississippi','MO':'Missouri','MT':'Montana','NE':'Nebraska','NV':'Nevada','NH':'New Hampshire','NJ':'New Jersey','NM':'New Mexico','NY':'New York','NC':'North Carolina','ND':'North Dakota','OH':'Ohio','OK':'Oklahoma','OR':'Oregon','PA':'Pennsylvania','PR':'Puerto Rico','RI':'Rhode Island','SC':'South Carolina','SD':'South Dakota','TN':'Tennessee','TX':'Texas','UT':'Utah','VT':'Vermont','VA':'Virginia','WA':'Washington','WV':'West Virginia','WI':'Wisconsin','WY':'Wyoming'}
FIPS = {'AL':'01','AK':'02','AZ':'04','AR':'05','CA':'06','CO':'08','CT':'09','DE':'10','DC':'11','FL':'12','GA':'13','HI':'15','ID':'16','IL':'17','IN':'18','IA':'19','KS':'20','KY':'21','LA':'22','ME':'23','MD':'24','MA':'25','MI':'26','MN':'27','MS':'28','MO':'29','MT':'30','NE':'31','NV':'32','NH':'33','NJ':'34','NM':'35','NY':'36','NC':'37','ND':'38','OH':'39','OK':'40','OR':'41','PA':'42','PR':'72','RI':'44','SC':'45','SD':'46','TN':'47','TX':'48','UT':'49','VT':'50','VA':'51','WA':'53','WV':'54','WI':'55','WY':'56'}

# ---------- Licensing: law exam (NABP pages, metadata 2026-11-17 and 2026-09-11, read 2026-12-02)
UMPJE_ONLY = {'AZ':'since Apr 1 2026','FL':'since Jun 1 2026','IA':'since Apr 1 2026','MT':'since Jun 1 2026','NC':'since Apr 1 2026','OH':'since Apr 1 2026; Ohio MPJE ended Sep 30 2026','RI':'since Apr 1 2026','VA':'since Sep 1 2026; Virginia MPJE ended Sep 30 2026','WV':'since Jun 1 2026; WV MPJE ended Aug 1 2026'}
UMPJE_OR_MPJE = {'CO':'UMPJE starts Dec 16 2026; CO MPJE continues, no end date','KS':'KS MPJE available through Mar 31 2027','MD':'MD MPJE continues, no end date. UMPJE takers ALSO need Maryland\'s 2-hour jurisprudence webinar + no-fail assessment','NE':'NE MPJE available through May 31 2028','WA':'WA MPJE available through Dec 29 2026, then UMPJE only'}
OWN_EXAM = {'AR':'Arkansas\'s own jurisprudence exam','CA':'California\'s own exam (CPJE); not an NABP law exam','NV':'Nevada\'s own jurisprudence exam','PR':'Puerto Rico\'s own jurisprudence exam'}
NO_EXAM = {'AK':'','ID':'','IN':'PL 140-2026 voided the MPJE rule; a pharmacy-law COURSE requirement replaces it, standard still being written (856 IAC Art. 1)','MI':'','NH':'','VT':''}
MPJE_CONFIRMED = {'DC':'DC board referred UMPJE acceptance to a subcommittee (Oct 2026); undecided','KY':'','LA':'','ME':'','OR':'','UT':'','WI':''}
TRANSFER_CONFLICT = {'FL','MT','OH'}

# ---------- Medicaid FFS professional dispensing fee, community retail (CMS table, quarter ending Sep 2026)
# (min, max, structure). Specialty, compounding, 340B, tribal, LTC and out-of-state rates excluded from min/max.
FEE = {
'AL':(10.64,10.64,'Flat'),'AK':(11.80,22.17,'By pharmacy type: on-road $11.80, off-road $22.17 (tribal $26.81 excluded)'),
'AZ':(10.11,10.11,'Flat (compounded Rx $15.34)'),'AR':(9.00,10.50,'Brand/non-preferred $9.00; preferred brand and generics $10.50'),
'CA':(10.05,13.20,'Volume: <90,000 claims/yr $13.20; >=90,000 $10.05'),'CO':(9.31,14.14,'Volume tiers $13.40 to $9.31; rural pharmacies $14.14'),
'CT':(10.75,10.75,'Flat'),'DE':(10.00,10.00,'Flat'),'DC':(11.15,11.15,'Flat'),'FL':(10.24,10.24,'Flat'),
'GA':(10.63,11.50,'Standard $10.63; independents <65,000 claims/yr $11.50'),'HI':(10.76,10.76,'Flat'),
'ID':(11.51,15.11,'Volume: <40k $15.11; 40-69,999 $12.35; >=70k $11.51'),'IL':(8.85,15.55,'Standard $8.85; critical access pharmacies $15.55'),
'IN':(10.48,10.48,'Flat'),'IA':(10.38,10.38,'Flat'),'KS':(10.50,10.50,'Flat'),'KY':(10.64,10.64,'Flat'),'LA':(11.81,11.81,'Flat'),
'ME':(11.89,11.89,'Flat'),'MD':(10.67,10.67,'Retail $10.67 (institutional/LTC $11.67; 340B/FQHC $12.12). Frozen since Feb 1 2021'),
'MA':(10.02,10.02,'Flat'),'MI':(9.00,10.80,'By PDL status $9.00-$10.80 (specialty $20.02 excluded)'),'MN':(10.77,10.77,'Flat'),
'MS':(11.29,11.29,'Flat'),'MO':(12.22,12.22,'In-state $12.22 + reimbursement allowance adjustment'),
'MT':(12.83,17.52,'Volume: <40k $17.52; 40-69,999 $15.17; >=70k $12.83'),'NE':(10.02,10.02,'Flat'),'NV':(10.17,10.17,'Flat'),
'NH':(10.47,10.47,'Flat'),'NJ':(10.92,10.92,'Flat'),'NM':(10.30,10.30,'Flat'),'NY':(10.18,10.18,'Flat'),'NC':(10.24,10.24,'Flat'),
'ND':(12.46,12.46,'Flat (+$0.15/pill for pill splitting)'),'OH':(8.30,15.47,'Volume: <50k $15.47; 50-74,999 $11.40; 75-99,999 $9.51; >=100k $8.30. New in-state enrollees start at top tier'),
'OK':(10.87,10.87,'Flat'),'OR':(9.99,16.87,'Volume: <40k $16.87; 40-79,999 $11.93; >=80k $9.99 (340B $20.86 excluded)'),'PA':(10.00,10.00,'Flat'),
'PR':(8.96,8.96,'Flat'),'RI':(8.96,8.96,'Flat'),'SC':(10.50,10.50,'Flat'),'SD':(10.50,10.50,'Flat'),
'TN':(9.02,13.16,'Ambulatory <65k claims/yr and new pharmacies $13.16; >=65k $9.02'),'TX':(None,None,'Formula-based, no fixed fee'),
'UT':(11.57,11.57,'Flat'),'VT':(11.13,11.13,'Retail $11.13 (specialty $17.03 excluded)'),'VA':(10.65,10.65,'Flat. Frozen since Sep 19 2019'),
'WA':(9.80,14.30,'Volume: <30k $14.30; 30-69,999 $11.91; >=70k $9.80'),'WV':(10.49,10.49,'Flat'),
'WI':(10.51,15.69,'Volume: <35k $15.69; >=35k $10.51'),'WY':(10.65,10.65,'Flat')}

# ---------- PBM law. depth: VERIFIED = project primary-source research; SECONDARY = trade/law-firm summary; blank = not researched
PBM = {
'IN':dict(floor='YES - commercial: not below NADAC + Medicaid FFS fee (or PBM-affiliate rate if higher), IC 27-1-24.2-15(a)(3), eff. Jan 1 2026',awp='No classic AWP statute; anti-discrimination duty toward willing pharmacies + 30-mile network access',own='None (ownership firewall stripped from SEA 140)',other='PBM licensure since 2020',depth='VERIFIED'),
'VA':dict(floor='No. Pass-through mandate + ban on artificially low reimbursement eff. Jul 1 2027',awp='YES - true AWP statute, Va. Code 38.2-3407.7 (amd. 2021)',own='None found',other='Single Medicaid PBM; spread-pricing ban; fiduciary duty (SB 875/HB 2610)',depth='VERIFIED'),
'MD':dict(floor='No. Workgroup chose a ~3-year study; floor bill announced for 2027 session, not filed',awp='No. Anti-steering only (Ins. 15-1611.1)',own='No',other='PBM registration; cost-of-dispensing survey law (Ch. 708, FFS only)',depth='VERIFIED'),
'DC':dict(floor='No',awp='No',own='No',other='No PBM licensure',depth='VERIFIED'),
'OH':dict(floor='No',awp='No',own='No',other='Medicaid single PBM since 2022; PBM licensing bill HB 229 passed Mar 2026',depth='VERIFIED'),
'WA':dict(floor='No',awp='Not verified',own='None found',other='Change-of-ownership rulemaking open (WAC 246-945-230)',depth='VERIFIED'),
'AR':dict(floor='YES - not below acquisition cost (Act 900, upheld in Rutledge v. PCMA 2020); Frier Levitt also lists AR with a NADAC + fee floor',awp='YES - Ark. Code 23-99-801 et seq., strengthened 2025',own='YES - Act 624 bars PBM-owned pharmacy permits; ENJOINED Jul 2025, 8th Cir. appeal pending',other='Anti-steering; MAC appeal private right of action; prompt pay; 340B parity',depth='SECONDARY'),
'TN':dict(floor='Listed by Frier Levitt as NADAC + dispensing fee (scope not verified)',awp='YES - AWP provisions exist but were held ERISA-preempted for self-funded plans (McKee Foods v. BFP, 6th Cir. Apr 2026)',own='YES - FAIR Rx Act (signed May 22 2026) forces PBM+insurer owners to divest TN pharmacies by Jul 1 2028; 3 federal lawsuits pending',other='Prompt pay; contraceptive admin fee',depth='SECONDARY'),
'IA':dict(floor='YES - commercial: NADAC + $10.68 (SF 383, 2025); note an earlier Iowa PBM law was enjoined Jul 2025',awp='YES - SF 383',own='None found',other='Pass-through pricing; accreditation limits',depth='SECONDARY'),
'GA':dict(floor='Partial - state employee/teacher plans only: NADAC + $11.50 independents / $10.50 chains (HB 196, 2025)',awp='Not stated',own='None found',other='Discount-card loophole closed',depth='SECONDARY'),
'KY':dict(floor='Listed by Frier Levitt as NADAC + dispensing fee (scope not verified)',awp='Not stated',own='None found',other='Fair audit law',depth='SECONDARY'),
'WV':dict(floor='YES - not less than NADAC for certain claims (W. Va. Code 33-51); Frier Levitt lists NADAC + fee',awp='Not stated',own='Ownership ban bill HB 5430 pending',other='Audit integrity act; MAC appeals; rebate pass-through',depth='SECONDARY'),
'CA':dict(floor='Listed by Frier Levitt as NADAC + dispensing fee (scope not verified)',awp='Not stated',own='None found',other='PBM licensure under DMHC from Jan 1 2027',depth='SECONDARY'),
'LA':dict(floor='YES - not below acquisition cost incl. dispensing fee for local pharmacies (HB 264)',awp='Not stated',own='Study only (SR 209)',other='Spread-pricing ban; anti-steering; fair audit; 340B parity',depth='SECONDARY'),
'NE':dict(floor='Partial - Medicaid managed care, independents with <=6 locations: NADAC + $10.38',awp='YES - LB 198 (2025)',own='None found',other='Mail-order mandates barred; decline-to-dispense below cost',depth='SECONDARY'),
'AL':dict(floor='YES - independents (commercial): state AAC + $10.64, eff. Oct 1 2025 (SB 252)',awp='Not stated',own='None found',other='Anti-steering; spread-pricing reporting; decline to dispense below cost',depth='SECONDARY'),
'MT':dict(floor='YES - independents (commercial): NADAC + $15, CPI-indexed, eff. Oct 1 2025, sunsets Jun 30 2029 (HB 740)',awp='Not stated',own='None found',other='',depth='SECONDARY'),
'CO':dict(floor='YES - independents (commercial): NADAC + Medicaid fee ($14.14 rural), +1%/yr, eff. Jan 1 2026 (HB 25-1222)',awp='Not stated',own='None found',other='PBM paid by flat service fees only (HB 25-1094); audit protections',depth='SECONDARY'),
'NM':dict(floor='Partial - state employee/school plans: NADAC + Medicaid fee (HB 174)',awp='Not stated',own='None found',other='',depth='SECONDARY'),
'MN':dict(floor='Partial - Medicaid only: single PBM from Jan 1 2027 paying NADAC/acquisition + FFS fee; $4.50/Rx add-on for small/rural independents through Dec 2026',awp='Not stated',own='None found',other='',depth='SECONDARY'),
'NC':dict(floor='Partial - Medicaid managed care: no below-acquisition-cost contracts for independents/desert pharmacies, through Jun 2031 (SB 479)',awp='YES - SB 479 (2025)',own='No (owned pharmacies may not be paid more)',other='Anti-steering; PBM fiduciary duty; audit protections; pharmacy-desert tracking',depth='SECONDARY'),
'IL':dict(floor='Not stated',awp='Not stated',own='None found',other='Spread-pricing and steering ban; 100% rebate pass-through; critical-access pharmacy funding (HB 1697)',depth='SECONDARY'),
'TX':dict(floor='Not stated',awp='YES - Tex. Ins. Code 1369.0541',own='None found',other='No retroactive claim adjustments (HB 1236)',depth='SECONDARY'),
'ME':dict(floor='Not stated',awp='Not stated',own='None found',other='Spread-pricing ban (LD 1580)',depth='SECONDARY'),
'OK':dict(floor='Not stated',awp='Not stated',own='Ownership ban bill HB 3538 pending',other='Prompt pay; audit protections; below-cost appeals',depth='SECONDARY'),
'NV':dict(floor='Not stated',awp='Not stated',own='None found',other='Single Medicaid PBM by 2030 (SB 389)',depth='SECONDARY'),
'FL':dict(floor='Not stated',awp='Not stated',own='None found',other='Prompt pay; anti-steering for delivery',depth='SECONDARY'),
'NY':dict(floor='No - commercial floor bill (Patient Access to Pharmacy Act, A 5882 / S 5939) VETOED by Gov. Hochul, Dec 2026',awp='Not stated',own='Ownership-ban bills A 6546 / S 9222 were pending as of Mar 2026',other='Prompt pay (Ins. Law 3224-a)',depth='SECONDARY'),
'PA':dict(floor='Not stated',awp='Not stated',own='Ownership ban bill HB 2050 pending',other='',depth='SECONDARY'),
}
rows = []
for ab, nm in NAMES.items():
    if ab in UMPJE_ONLY: exam, note, conf = 'UMPJE', UMPJE_ONLY[ab], 'confirmed'
    elif ab in UMPJE_OR_MPJE: exam, note, conf = 'UMPJE or state MPJE', UMPJE_OR_MPJE[ab], 'confirmed'
    elif ab in OWN_EXAM: exam, note, conf = 'Own state exam', OWN_EXAM[ab], 'confirmed'
    elif ab in NO_EXAM: exam, note, conf = 'No law exam', NO_EXAM[ab] or 'No jurisprudence exam for initial licensure', 'confirmed'
    elif ab in MPJE_CONFIRMED: exam, note, conf = 'State MPJE', MPJE_CONFIRMED[ab], 'confirmed'
    else: exam, note, conf = 'State MPJE', 'Not a UMPJE adopter and not on NABP\'s exception lists', 'presumed - confirm with board'
    if ab in TRANSFER_CONFLICT: note += '. NABP pages disagree on whether a law exam is needed for license TRANSFER - confirm with board'
    fmin, fmax, fstruct = FEE[ab]
    p = PBM.get(ab, {})
    rows.append(dict(state=nm, state_abbr=ab, state_fips=FIPS[ab],
        law_exam=exam, law_exam_notes=note, law_exam_confidence=conf,
        license_transfer='NABP eLTP: $300 application + $100 per state; board fees extra' + ('. California requires its own exam (CPJE) - confirm transfer route with the board' if ab=='CA' else ''),
        medicaid_fee_min=fmin, medicaid_fee_max=fmax, medicaid_fee_structure=fstruct,
        pbm_reimbursement_floor=p.get('floor',''), any_willing_pharmacy=p.get('awp',''),
        pbm_ownership_restriction=p.get('own',''), other_pbm_protections=p.get('other',''),
        pbm_research_depth=p.get('depth','NOT YET RESEARCHED'),
        src_licensing='NABP UMPJE participating-states page (mod. 2026-11-17); NABP "Which states require the MPJE or UMPJE?" (mod. 2026-09-11); NABP eligibility page (mod. 2026-11-17); NABP eLTP page (mod. 2026-11-03)',
        src_medicaid='CMS Medicaid Covered Outpatient Prescription Drug Reimbursement Information by State, quarter ending Sep 2026',
        src_pbm='VERIFIED rows: project tracker primary-source research (tracking_config, Dec 2026). SECONDARY rows: Frier Levitt 50-state overview (mod. 2026-10-15) and NADAC-floor list (mod. 2026-10-19); NCPA PBM legislation tracker (Mar 20 2026) and 2025 State Wins; NY veto per NCPA release Dec 21 2026',
        updated='2026-12-22'))
df = pd.DataFrame(rows)
df.to_csv('state_licensing_ownership.csv', index=False)
print(len(df)); print(df.law_exam.value_counts().to_string()); print(df.pbm_research_depth.value_counts().to_string())
