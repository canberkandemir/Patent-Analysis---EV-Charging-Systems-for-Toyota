"""Generate every narrative result from the current Step 3 output, not archived scores."""
from pathlib import Path
import pandas as pd
import numpy as np


def md_table(headers, rows):
    def clean(x):
        return str(x).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| ' + ' | '.join(map(clean, headers)) + ' |',
                      '| ' + ' | '.join(['---']*len(headers)) + ' |'] +
                     ['| ' + ' | '.join(map(clean, r)) + ' |' for r in rows])


def fnum(x, decimals=2):
    return '—' if pd.isna(x) else f'{float(x):,.{decimals}f}'


def frank(x):
    return 'unscored' if pd.isna(x) else str(int(x))


def pct(x, decimals=1):
    return '—' if pd.isna(x) else f'{100*float(x):.{decimals}f}%'


def write_reports(output_dir, env, config, primary, rank_range, boot_summary, self_audit,
                  scenario_summary, rank_long, overlap, identity_audit, timing, work,
                  event_summary, mb, interpreted, source_mode):
    output_dir = Path(output_dir)
    registry = pd.read_csv(output_dir/f'step5_present_score_{env}.csv').set_index('applicant')
    labels = registry.label.to_dict()
    name = lambda a: labels.get(a, a)
    start,end = config['window']
    period=f'{start}–{end}'
    client='TOYOTA MOTOR'
    q=primary.loc[primary.eligible].sort_values(['present_rank','families'],ascending=[True,False])
    toyota=q.loc[client]
    nr=len(q)
    total=len(primary)
    rank=int(toyota.present_rank)
    score=float(toyota.present_score)
    above=q.loc[q.present_rank.lt(rank)].tail(1)
    gap_sentence=(f'The next higher-ranked firm is {name(above.index[0])}, {above.present_score.iloc[0]-score:.2f} score points above Toyota.'
                  if len(above) else 'Toyota has no higher-ranked firm in this specification.')
    leader=q.iloc[0]; leader_name=name(q.index[0]);
    tied=q.loc[q.present_rank.eq(1)]
    leaders=', '.join(name(a) for a in tied.index)
    result_header=f'{leaders} lead the historical patent-position ranking; Toyota ranks {rank} of {nr} ({score:.2f}).' if len(tied)>1 else f'{leader_name} leads the historical patent-position ranking; Toyota ranks {rank} of {nr} ({score:.2f}).'
    top5=md_table(['Rank','Firm','Present score','Families'],[[frank(r.present_rank),name(a),fnum(r.present_score),int(r.families)] for a,r in q.head(5).iterrows()])
    all_scores=md_table(['Rank','Firm','Families','Volume','Influence','Adjusted success','Globalization','RRF score'],[[frank(r.present_rank),name(a),int(r.families),pct(r.volume,2),fnum(r.influence,3),fnum(r.success,3),fnum(r.globalization,2),fnum(r.present_score)] for a,r in q.iterrows()])
    dims=['volume','influence','success','globalization']
    profile=md_table(['Indicator','Toyota value','Rank'],[[d.title(),pct(toyota[d],2) if d=='volume' else fnum(toyota[d],3),frank(toyota[f'rank_{d}'])] for d in dims])
    best_rank=min(toyota[f'rank_{d}'] for d in dims); worst_rank=max(toyota[f'rank_{d}'] for d in dims)
    strongest=' and '.join(d for d in dims if toyota[f'rank_{d}']==best_rank); weakest=' and '.join(d for d in dims if toyota[f'rank_{d}']==worst_rank)
    meth_rho=q.rank_rrf.corr(q.rank_mean,method='spearman')
    state_multiple=(q.loc['STATE GRID','volume']/q.volume.mean()) if 'STATE GRID' in q.index else np.nan
    ranks=rank_range.loc[rank_range.applicant.eq(client)].copy()
    rank_ranges=md_table(['Sensitivity scope','Minimum rank','Maximum rank','Specifications'],[[r.cohort_type,frank(r['min']),frank(r['max']),int(r['count'])] for _,r in ranks.iterrows()])
    bt=boot_summary.loc[client]
    bootline=f"The conditional family bootstrap has {int(bt.replicates)}/{int(config['bootstrap_reps'])} valid draws for Toyota, mean rank {bt.mean_rank:.2f}, 95% percentile rank interval {bt.rank_low:.2f}–{bt.rank_high:.2f}, observed rank range {int(bt.rank_min)}–{int(bt.rank_max)}, and top-three frequency {pct(bt.top3_probability)}."
    aud_rows=[]
    for a in ['FORD GLOBAL TECH',client]:
        if a in self_audit.index:
            r=self_audit.loc[a]
            aud_rows.append([name(a),pct(r.self_share_lower,2),pct(r.unresolved_share,2),frank(r.primary_rank),frank(r.influence_nonself_upper_rank),frank(r.influence_external_lower_rank)])
    self_table=md_table(['Firm','Confirmed self / all pairs (lower bound)','Unresolved share','Main rank','Non-self upper-bound rank','Confirmed external lower-bound rank'],aud_rows)
    unscored=primary.loc[~primary.eligible]
    unscored_table=md_table(['Firm','Historical families','Reason'],[[name(a),int(r.families),r.eligibility_reason] for a,r in unscored.iterrows()])
    codes=['R230','R012','R119','R002']
    legal=[]
    for code in codes:
        d=interpreted.loc[interpreted.event_auth.eq('DE') & interpreted.event_code.eq(code)]
        defs=d.event_descr.dropna().unique().tolist()
        legal.append([code,'; '.join(map(str,defs)) or 'No matching record',d.appln_id.nunique()])
    legal_table=md_table(['DE event code','Official description returned by TLS803','Distinct applications'],legal)
    mb_apps=mb.appln_id.nunique(); mb_grants=mb.loc[mb.granted.eq('Y'),'appln_id'].nunique()
    mer=primary.loc['MERCEDES BENZ']
    mercedes=(f"Mercedes-Benz has raw family success {pct(mer.success_raw,2)} and adjusted success {fnum(mer.success_adjusted,3)} in the main window. The separate German legal-event audit covers {mb_apps} mature applications from the extraction window, with {mb_grants} grant flag Y and {int(interpreted.event_descr.notna().sum())}/{len(interpreted)} events matched to an official definition. Early-publication and lapse records are consistent with a possible publication-and-lapse strategy, but do not establish intent or a refusal rate. Events can overlap on one application; no manual score correction is made.")
    hist=work.loc[work.year.between(start,end)]
    mature=int(hist.fwd5.notna().sum()); nh=len(hist)
    coverage_years=timing.loc[start:end,'citation_coverage']; next_year=timing.loc[end+1,'citation_coverage'] if end+1 in timing.index else np.nan
    cohorts=hist.fwd5_cohort.value_counts().to_dict()
    rrf_equal_rank=rank
    weight_rows=[]
    for scenario,w in config.get('weight_scenarios',{'equal':config['weights']}).items():
        if scenario.startswith('without_'): continue
        sc=rank_long.loc[(rank_long.applicant.eq(client)) & rank_long.scenario.eq(f'rrf_{scenario}'),'rank']
        weight_rows.append([scenario.replace('_',' '),*[pct(w.get(d,0),0) for d in dims],frank(sc.iloc[0]) if len(sc) else '—'])
    weight_table=md_table(['Weight scenario','Volume','Influence','Success','Globalization','Toyota rank (RRF)'],weight_rows)
    path_names=['separate_original_20_raw','group_original_20_raw','group_original_10_raw','group_expanded_10_raw','group_expanded_10_adjusted']
    path=scenario_summary.set_index('scenario').loc[path_names]
    path_labels=['Original shortlist; separate; 20 families; raw success','Merge Kia under Hyundai','Lower gate to 10','Add five benchmark firms','Office-year-adjusted success (main)']
    decomp=md_table(['Sequential specification (all exclude client brands)','Eligible firms','Toyota rank'],[[label,int(r.eligible),frank(r.toyota_rank)] for label,(_,r) in zip(path_labels,path.iterrows())])
    ov=overlap.loc[overlap.window.eq('historical')].iloc[0]; ova=overlap.loc[overlap.window.eq('all_years')].iloc[0]
    identities=md_table(['Case','Sum of individual portfolios','Union','Co-filed families','Decision'],[[r['case'],int(r.sum_of_member_families),int(r['union']),int(r.shared_families),r.decision] for _,r in identity_audit.iterrows()])
    b=rank_long.loc[rank_long.applicant.eq(client)&rank_long.scenario.eq('plus_blocking'),'rank']
    block_rank=frank(b.iloc[0]) if len(b) else 'unavailable'
    basis=f'**Run basis:** {source_mode}. EPO PATSTAT Global, {config["patstat_edition"]}; {env} publication anchor {config["max_publication_date"]}.'
    paired = pd.read_csv(output_dir/f'success_definition_comparison_{env}.csv').set_index('applicant')
    raw_rank = int(paired.loc[client,'raw_rank_same_cohort'])
    adjusted_rank = int(paired.loc[client,'adjusted_rank_same_cohort'])
    success_story = f"On the same {len(paired)} eligible firms, changing only Success moves Toyota from rank {raw_rank} with the raw grant share to rank {adjusted_rank} with the office-and-year adjusted ratio."
    coverage_cols = ['influence_coverage','success_coverage','globalization_coverage']
    coverage_losses = int((primary.families.ge(config['min_families']) & ~primary[coverage_cols].ge(config['min_coverage']).all(axis=1)).sum())
    coverage_story = f"The coverage gate excludes {coverage_losses} entities with at least {config['min_families']} historical families in this run."
    audit = pd.read_csv(output_dir/f'input_snapshot_audit_{env}.csv')
    supporting_differences = audit.loc[audit.role.eq('supporting') & ~audit.status.eq('match'), ['filename','status']]
    supporting_story = ('Supporting input differences: ' + '; '.join(f'{r.filename} ({r.status})' for r in supporting_differences.itertuples()) + '. These files are not scoring inputs.') if len(supporting_differences) else 'All supporting Step 2 exports match the locked snapshot.' 
    interpret=f'''{basis}

### Main result
{result_header} {gap_sentence} The cohort contains {nr} scored firms out of {total} analytical entities; the RRF denominator parameter is c = {nr}.

{top5}

Toyota's best relative indicator rank is {int(best_rank)} (**{strongest}**); its lowest relative position is rank {int(worst_rank)} (**{weakest}**). The portfolio profile is:

{profile}

### Robustness and specification changes
The two aggregation methods have Spearman rank correlation {meth_rho:.3f}. Toyota ranks {rank} with RRF and {frank(toyota.rank_mean)} with ratio to mean. State Grid's volume is {fnum(state_multiple)} times the mean volume among scored firms, illustrating why rank fusion is appropriate for a shortlist. Ratios preserve magnitude and remain an alternative.

{rank_ranges}

{bootline} The interval is conditional on fixed eligibility, the selected identity policy and normalization reference; it is not the uncertainty of the entire method. A low-family portfolio can still have a volatile rank.

{self_table}

Confirmed self-citations are a lower bound on same-firm citations; unresolved owners are neither assumed self nor external. The main Influence includes same-firm citations, excluding family self-loops only. The alternative bounds hold the original field/year normalization fixed. Toyota's rank with blocking patents as a fifth indicator is {block_rank}.

{success_story}

The following sequential comparison separates key specification choices. All rows apply the current client-brand exclusion; they are not exact reproductions of archived scores. Effects depend on the order of the changes.

{decomp}

### Unscored entities
The missing scores below are kept as missing, not zero. Client brands are retained for context and not ranked as Toyota's competitors. Entrants without a mature comparable historical score have no comparable Magic Quadrant y-coordinate and are assessed separately in Step 4.

{unscored_table}

### Mercedes-Benz
{mercedes}

This is a patent-position ranking, not a financial valuation, acquisition recommendation or enforceability assessment. Step 4 supplies the prospective score; Step 5 combines comparable present and future scores using the common analytical family mapping.
'''
    appendix=f'''# Step 3 — Technical appendix

{basis}

## A. Data and observation window
Step 0 supplies {config['sector_families']:,} DOCDB families. The historical priority window is {period}, with {nh:,} sector families, of which {mature:,} ({mature/nh:.2%}) have complete five-year forward-citation windows. The last publication date ({config['max_publication_date']}) dates the shared snapshot used for the Autumn 2026 display label, consistent with Step 2; it is not an authoritative edition identifier by itself. {supporting_story} The cutoff is {config['last_full_year']}; mature national/regional applications have at least {config['grant_lag']} filing years of elapsed time. The minimum annual five-year coverage within the historical window is {pct(coverage_years.min(),2)}; the following priority year has {pct(next_year,2)} coverage. The extraction window also supports alternative historical windows. Queries use the same invention-patent, family and artificial-record filters as Step 2. Source snapshot checks cover the Step 0 SHA-256 and all required Step 2 exports; supporting exports are audited separately. No missing window is set to zero.

## B. Firm identities and gate
The Step 2 shortlist plus Honda, BYD, ABB, Siemens and Bosch is the candidate universe. Kia is mapped to the existing Step 2 id `HYUNDAI MOTOR`, displayed as Hyundai Motor Group. The {int(ov.hyundai)} and {int(ov.kia)} portfolios overlap on {int(ov.intersection)} historical families and have a union of {int(ov['union'])}; the all-year union is {int(ova['union'])}. This is a targeted analytical deduplication, not an inference of full ultimate ownership. The Step 2 ids and other ownership boundaries stay intact. Volkswagen AG remains separate from Audi and Porsche, which are outside the shortlist. Five Step 2 client brands remain in the registry, unscored and outside the acquisition candidate set. Toyota Motor is the client benchmark. NIO (114), LSIS (148) and Panasonic (113) have substantial historical portfolios but fall outside the fixed shortlist-plus-five benchmark design; they are not excluded by the volume gate. The ranking is not exhaustive.

{identities}

The gate is at least {config['min_families']} historical families (Tutorial 4's scaled example) and {config['min_coverage']:.0%} family coverage for Influence, Success and Globalization; missing indicators and client brands are excluded. {nr}/{total} are scored. {coverage_story} A five-family threshold is diagnostic only; bootstrap results quantify small-portfolio sampling sensitivity.

## C. Four indicators
| Dimension | Definition | Literature (Kickoff p. 26) |
| --- | --- | --- |
| Volume | Distinct firm-owned families / all sector families in {period}; full counting between independent firms. | Ernst (1998) |
| Influence | Five-year family-to-family forward citations (year lag 0–5, citing family counted once, family self-loops removed), divided by mean for the same selected CPC subclass and priority year. Fallback to year-only for missing CPC or cohorts below {config['min_cohort']} observed families. | Hall, Jaffe & Trajtenberg (2001, 2005) |
| Success | Mean over firm families of observed/expected grants of mature national/regional applications, comparing each application with the sector office × filing-year grant rate; office mean fallback below {config['min_office_year_apps']} applications. Zero expected grants are undefined. WO, kind T and late applications are excluded. Raw family grant share and application-weighted share are alternatives. | Guellec & van Pottelsberghe (2000) |
| Globalization | Mean distinct national/regional filing offices per family; exclude WO and kind T, EP counts as one office. Quadrilateral share (CN/EP/JP/US) is a refinement. | Harhoff, Scherer & Vopel (2003) |

Five-year normalization in the scoring window: {cohorts.get('CPC-year',0):,} CPC-year, {cohorts.get('year fallback',0):,} year-only fallback, {cohorts.get('incomplete',0):,} incomplete. Forward citations measure a bibliographic influence proxy, not direct proof of knowledge transfer. Grant flags describe observed status, not completed decisions or refusals. Filing offices indicate protection strategy, not current enforceability.

{success_story}

### German legal-event evidence
{mercedes}

{legal_table}

## D. Weighting and aggregation
EV charging spans vehicle makers, charging equipment, power electronics, grid infrastructure and software/interoperability. Scale matters for complex systems and standards; normalized citation influence measures technological contribution; success controls for office mix; globalization captures the importance of multi-market protection. No defensible single sector weight dominates these dimensions, so equal weights are the transparent baseline. Squicciarini, Dernis & Criscuolo (2013) motivate the multidimensional use of patent-quality indicators; equal weighting itself is our explicit design choice, guided by OECD/JRC (2008), not a weighting rule claimed to come from that paper. Sector-motivated alternatives test scale/standards, impact and international protection (Tutorial 4 §8.4; OECD/JRC 2008). We do not select weights to improve Toyota's rank.

{weight_table}

The selected scaled RRF score is `100 * sum_k w_k * (c+1)/(c+r_fk)`, with c = {nr}, higher indicators ranked first and shared best ranks for ties. RRF limits dominance by a skewed volume indicator (State Grid is {fnum(state_multiple)} times the mean scored firm's volume). Ratio-to-mean weighted aggregation retains magnitude information and is a sensitivity specification, not a second official ranking. Spearman = {meth_rho:.3f}. Scores are relative to the eligible cohort and cannot be compared directly across changing cohorts.

## E. Current results
{all_scores}

{profile}

{gap_sentence}

## F. Robustness and interpretation
{decomp}

{rank_ranges}

{bootline}

{self_table}

The primary score includes same-firm citations. The upper non-self bound subtracts confirmed self-citations; the lower external bound uses confirmed external pairs only. Unknown ownership remains unresolved. The 32 factorial specifications use published ranks on common canonical ids, not re-ranked indicators on the restricted subset; the Hyundai id changes portfolio when separated. Weight scenarios, leave-one-out, mean vs RRF, alternative CPC and citation windows, fractional volume, raw/application-weighted grants, quadrilateral and blocking as a fifth indicator are diagnostics. Toyota's blocking-fifth rank is {block_rank}. Blocking X/I categories describe search-report relevance, not legal exclusion or current blocking rights.

## G. Unscored entities and limitations
{unscored_table}

Historical family coverage does not guarantee precise estimation for small portfolios. The confirmed self-citation share is a lower bound, applicant ownership is not exhaustive, publication years are annual rather than exact dates, and the five-year cohort is right-censored by the {config['last_full_year']} cutoff. Office-year normalization addresses filing mix, not pending-versus-refused status or strategic filing motives. The separate 2016–2019 three-year scenario is not a comparable Magic Quadrant score.

## H. Reproducibility and handover
`src/present_score.py` implements the reusable score, eligibility and deterministic conditional bootstrap. `tests/test_present_score.py` contains hand-computed and invariance tests. `validation/verify_step3.py` independently recalculates exported indicators and checks the family mapping, scenarios, bootstrap and handover. The notebook runs with `USE_CACHE=False` by default, outputs to `outputs/step3/`, and generates this appendix, slides, the registry and one final handover ZIP from the current run. See `README_STEP3.md`. The raw first-publication year permits Step 4 to include 2026; its default recent cohort is full years {config['recent_publication_years'][0]}–{config['recent_publication_years'][1]}, with CPC extraction extended through the partial publication year {config['recent_cpc_query_years'][1]}. For a historical backtest use information available at the corresponding date.

## References
- Course Kickoff, Step 3 and bibliography (p. 26); Tutorial 40 §§4–10; Theory 4 and 5.
- Hall, B. H., Jaffe, A. B., & Trajtenberg, M. (2001). The NBER patent citation data file: Lessons, insights and methodological tools. NBER Working Paper 8498. https://doi.org/10.3386/w8498
- Hall, B. H., Jaffe, A., & Trajtenberg, M. (2005). Market value and patent citations. *The RAND Journal of Economics*, 36(1), 16–38. https://www.jstor.org/stable/1593752
- Ernst, H. (1998). Patent portfolios for strategic R&D planning. *Journal of Engineering and Technology Management*, 15(4), 279–308. https://doi.org/10.1016/S0923-4748(98)00018-6
- Guellec, D., & van Pottelsberghe de la Potterie, B. (2000). Applications, grants and the value of patent. *Economics Letters*, 69(1), 109–114. https://doi.org/10.1016/S0165-1765(00)00265-2
- Harhoff, D., Scherer, F. M., & Vopel, K. (2003). Citations, family size, opposition and the value of patent rights. *Research Policy*, 32(8), 1343–1363. https://doi.org/10.1016/S0048-7333(02)00124-5
- Squicciarini, M., Dernis, H., & Criscuolo, C. (2013). Measuring patent quality: Indicators of technological and economic value. OECD STI Working Papers 2013/03. https://doi.org/10.1787/5k4522wkw1r8-en
- OECD/European Union/EC-JRC (2008), *Handbook on Constructing Composite Indicators: Methodology and User Guide*. https://doi.org/10.1787/9789264043466-en
- DPMA, Examination and Grant (seven-year examination-request deadline): https://www.dpma.de/en/protect/patents/examination-and-grant
- EPO, PATSTAT release information: https://www.epo.org/en/about-us/observatory-patents-and-technology/observatory-tools/patstat/latest
'''
    slides=f'''# Step 3 — Presentation content

{basis}

## Slide 1 — Present score: method and portfolio scope
- {period} priority cohorts, {nh:,} sector families; five-year citation windows; {config['min_families']}-family and {config['min_coverage']:.0%} coverage gates.
- Volume, normalized Influence, office-year-adjusted Success and Globalization; 25% each, scaled RRF (c = {nr}).
- Equal weights suit the heterogeneous EV charging sector; RRF limits dominance by skewed volume. Alternative weight/method rankings are tested.
- Hyundai Motor Group consolidates Kia's overlapping families under the existing Hyundai id. Volkswagen remains separate; Toyota client brands are not ranked as rivals.

## Slide 2 — Current ranking
**Headline: {result_header}**

{top5}

**Figure:** `present_score_{env}.png`. Toyota dark blue, other firms grey. {gap_sentence}

{success_story}

## Slide 3 — Robustness and limitations
- RRF vs ratio-to-mean Spearman {meth_rho:.3f}; Toyota mean-method rank {frank(toyota.rank_mean)}.
- {bootline}
- The confirmed self-citation and external-only bounds, alternative weights and office-adjusted grants are reported in the appendix. Small portfolios have more sampling uncertainty.
- {len(unscored)} entities retain missing Present Scores; five are client brands. Their unobserved historical scores remain missing.

**Figure:** `bootstrap_rank_intervals_{env}.png`.

### Appendix figures
`indicator_rank_heatmap_{env}.png`, `rank_sensitivity_{env}.png`, `window_audit_{env}.png`, `success_rank_comparison_{env}.png`.

**Footer:** EPO PATSTAT Global, {config['patstat_edition']}.

The Magic Quadrant joins on the supplied canonical analytical ids and deduplicated family links. The score measures relative historical patent position, not monetary value.
'''
    for filename,text in [('step3_interpretation.md',interpret),('step3_technical_appendix.md',appendix),('step3_presentation_content.md',slides)]:
        (output_dir/filename).write_text(text.strip()+'\n',encoding='utf-8')
    return interpret
