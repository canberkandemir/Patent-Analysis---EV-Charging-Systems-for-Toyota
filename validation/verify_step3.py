"""Independent checks of exported Step 3 calculations. No PATSTAT client or scoring-module imports.
The checks validate recorded family indicators, identities, arithmetic and handover;
they do not independently re-execute PATSTAT SQL or establish the edition name.
"""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import struct
import re
from PIL import Image
import numpy as np
import pandas as pd


def digest_csv(p):
    p=Path(p)
    with p.open('rb') as f: compressed=f.read(2)==b'\x1f\x8b'
    h=hashlib.sha256()
    with (gzip.open(p,'rb') if compressed else p.open('rb')) as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def manual_rank(x):
    v=np.asarray(x,float)
    assert np.isfinite(v).all()
    return 1+(v[None,:]>v[:,None]).sum(axis=1)


def close(a,b):
    return np.allclose(np.asarray(a,dtype=float),np.asarray(b,dtype=float),rtol=1e-10,atol=1e-10,equal_nan=True)


def rank_score(table, weights):
    # Independent formula: count strictly larger indicator values for shared minimum ranks.
    positive={k:float(w) for k,w in weights.items() if w>0}
    n=len(table); weights=np.array(list(positive.values())); weights/=weights.sum()
    ranks=np.column_stack([manual_rank(table[k]) for k in positive])
    return ((n+1)/(n+ranks)*weights[None,:]).sum(axis=1)*100


def rank_compatible(scores, ranks):
    # CSV roundtrip may collapse a floating-point last-bit difference in an algebraic tie.
    # Require correct rank order for every distinguishable score and exact ranks away from ties.
    s=np.asarray(scores,float); r=np.asarray(ranks,float)
    dif=s[:,None]-s[None,:]; rd=r[:,None]-r[None,:]
    if np.any((dif>1e-10)&(rd>=0)): return False
    exact=manual_rank(s)
    near=(np.abs(dif)<=1e-10).sum(axis=1)>1
    return np.array_equal(exact[~near],r[~near]) and np.all((r>=1)&(r<=len(s)))


def validate_outputs(root, output, sector_file=None, require_live=True, reference_family_csv=None, reference_scores=None):
    root,output=Path(root),Path(output)
    config=json.loads((output/'methodology_PROD.json').read_text()); env=config['environment']
    read=lambda stem:pd.read_csv(output/f'{stem}_{env}.csv')
    checks=[]
    def ck(name,ok):
        if not bool(ok): raise AssertionError('FAILED | '+name)
        checks.append(name)
    if require_live:
        ck('Run provenance records TIP PROD',config.get('run_origin')=='tip_prod' and env=='PROD')
    else:
        ck('Replay is explicitly identified as offline, not live',config.get('run_origin')=='offline_replay')
    sector_file=Path(sector_file or config['sector_file'])
    step2=root/'outputs/step2'
    ck('Locked Step 0 SHA-256',digest_csv(sector_file)==config['input_manifest']['sector']['sha256'])
    required=['applicant_families','applicant_crosswalk','applicants','step3_shortlist','person_families','identity_review']
    ck('Six required Step 2 SHA-256 checksums',all(digest_csv(step2/f'{s}_{env}.csv')==config['input_manifest']['step2'][f'{s}_{env}.csv'] for s in required))
    audit=read('input_snapshot_audit')
    ck('Supporting audit accounts for all 26 exports',len(audit)==26 and audit.filename.is_unique and audit.loc[audit.role.eq('required'),'status'].eq('match').all())
    ck('Publication anchor matches Step 2 and the common display label is Autumn 2026',config['max_publication_date']==config['input_manifest']['expected_publication_anchor']=='2026-09-09' and config['patstat_edition']=='Autumn 2026')
    # compressed or plain file, even if its extension is unconventional
    with sector_file.open('rb') as f: compression='gzip' if f.read(2)==b'\x1f\x8b' else None
    sector=pd.read_csv(sector_file,usecols=['docdb_family_id','year'],compression=compression).rename(columns={'docdb_family_id':'unit_id'})
    sector=sector.set_index('unit_id').sort_index()
    ck('Sector has 59,336 unique valid family ids',len(sector)==59336 and sector.index.is_unique and sector.year.between(1990,2025).all())
    links=pd.read_csv(step2/f'applicant_families_{env}.csv',usecols=['unit_id','year','applicant']).drop_duplicates()
    ck('Step 2 family links use the same ids and priority years',links.year.eq(links.unit_id.map(sector.year)).all() and not links.duplicated(['unit_id','applicant']).any())
    short=pd.read_csv(step2/f'step3_shortlist_{env}.csv').rename(columns={'applicant id':'applicant'}).set_index('applicant')
    master=pd.read_csv(step2/f'applicants_{env}.csv').rename(columns={'applicant id':'applicant'}).set_index('applicant')
    merge=config['merged_applicants']; ck('Only approved canonical Kia-to-Hyundai mapping',merge=={'KIA':'HYUNDAI MOTOR'})
    expected_ids=(set(short.index)|set(config['added_firms']))-set(merge)
    primary=read('present_score').set_index('applicant'); registry=read('step4_company_registry').set_index('applicant'); magic=read('step5_present_score').set_index('applicant')
    ck('All 24 registry ids are unique canonical Step 2 ids',len(primary)==24 and primary.index.is_unique and registry.index.is_unique and magic.index.is_unique and set(primary.index)==set(registry.index)==set(magic.index)==expected_ids and expected_ids<=set(master.index))
    ck('Expected five client brands are retained but unscored',set(primary.index[primary.role.eq('client brand')])==set(short.index[short.role.eq('client brand')]) and int(primary.role.eq('client brand').sum())==5 and not primary.loc[primary.role.eq('client brand'),'eligible'].any())
    canonical=links.copy(); canonical.applicant=canonical.applicant.replace(merge)
    canonical=canonical.drop_duplicates(['applicant','unit_id']); expected_links=canonical.loc[canonical.applicant.isin(expected_ids),['unit_id','year','applicant']].sort_values(['applicant','unit_id']).reset_index(drop=True)
    actual_links=read('step4_analysis_applicant_families')[['unit_id','year','applicant']].sort_values(['applicant','unit_id']).reset_index(drop=True)
    ck('Deduplicated Step 4 group-family mapping exactly matches independent join',expected_links.equals(actual_links))
    start,end=config['window']; cutoff=config['last_full_year']; hist_links=actual_links.loc[actual_links.year.between(start,end)]
    ck('Hyundai union is 303 historical / 700 all-year families',hist_links.loc[hist_links.applicant.eq('HYUNDAI MOTOR'),'unit_id'].nunique()==303 and actual_links.loc[actual_links.applicant.eq('HYUNDAI MOTOR'),'unit_id'].nunique()==700)
    meta=read('step4_family_metadata').set_index('unit_id').sort_index()
    ck('Complete Step 4 family metadata matches Step 0',meta.index.is_unique and meta.index.equals(sector.index) and meta.year.equals(sector.year))
    ck('Uncapped publication field exists and historical cutoff is consistent',close(meta.first_publn_year,meta.first_publn_year_raw.where(meta.first_publn_year_raw.between(1800,cutoff))))
    ck('Recent publication and extended CPC cohort flags match configured years',meta.recent_cohort.eq(meta.first_publn_year_raw.between(*config['recent_publication_years'])).all() and meta.recent_cpc_cohort.eq(meta.first_publn_year_raw.between(*config['recent_cpc_query_years'])).all())
    work=read('family_indicators').set_index('unit_id').sort_index()
    lo=min([start]+[w[0] for w in config['alternative_windows']]); hi=max([end]+[w[1] for w in config['alternative_windows']])
    ck('Extracted family ids and priority years match extraction window',work.index.is_unique and work.index.equals(sector.loc[sector.year.between(lo,hi)].index) and work.year.equals(sector.loc[work.index,'year']))
    ck('Family-level publication years agree with handover',close(work.first_publn_year_raw,meta.loc[work.index,'first_publn_year_raw']))
    ck('Incomplete 3/5/7-year citation windows stay missing',all(work[f'fwd{w}'].notna().eq(work.first_publn_year.notna()&(work.first_publn_year+w<=cutoff)).all() and work[f'fwd{w}_norm'].notna().eq(work[f'fwd{w}'].notna()).all() for w in (3,5,7)))
    ck('Extended recent-CPC missing flag is explicit',meta.recent_cpc_missing.eq(meta.recent_cpc_cohort & meta.recent_cpc.isna()).all())
    incomplete=read('incomplete_citation_windows').set_index('unit_id').sort_index()
    expected_incomplete=work.loc[work.year.between(start,end) & ~work.complete_fwd5].copy()
    reasons=np.select([expected_incomplete.first_publn_year_raw.isna(),expected_incomplete.first_publn_year_raw.gt(cutoff)],['no valid publication','after cutoff'],default='immature five-year window')
    ck('Incomplete historical-window reasons match the uncapped publication year',incomplete.index.equals(expected_incomplete.index) and np.array_equal(incomplete.reason.to_numpy(),reasons))
    if reference_family_csv:
        old=pd.read_csv(reference_family_csv).set_index('unit_id').sort_index()
        ck('Family extraction matches recorded reference on retained columns',old.index.equals(work.index) and set(old.columns).difference(work.columns)<= {'ep_granted','ep_apps'} and all(close(old[c],work[c]) if pd.api.types.is_numeric_dtype(old[c]) else old[c].equals(work[c]) for c in old.columns if c in work.columns))
    hist=work.loc[work.year.between(start,end)]
    dims=list(config['weights']); cols={'influence':'fwd5_norm','success_raw':'family_success','success_adjusted':'success_adjusted','globalization':'offices'}
    rows=[]
    for a in primary.index:
        owned=hist_links.loc[hist_links.applicant.eq(a),'unit_id'].unique(); h=hist.loc[owned]; n=len(h)
        row={'applicant':a,'families':n,'volume':n/len(hist)}
        for key,col in cols.items():
            row[key]=h[col].mean(); row[key+'_coverage']=h[col].count()/n if n else np.nan
        row['success']=row['success_adjusted']; row['success_coverage']=row['success_adjusted_coverage']
        row['mature_applications']=h.mature_known_apps.sum()
        row['eligible']=(n>=config['min_families'] and all(row[x+'_coverage']>=config['min_coverage'] for x in ('influence','success','globalization')) and all(pd.notna(row[d]) for d in dims) and primary.loc[a,'role'] not in config['unscored_roles'])
        rows.append(row)
    independent=pd.DataFrame(rows).set_index('applicant').loc[primary.index]
    ck('Family counts and whole-sector volume independently recompute',close(primary[['families','volume']],independent[['families','volume']]))
    ck('Normalized Influence and coverage independently recompute',close(primary[['influence','influence_coverage']],independent[['influence','influence_coverage']]))
    ck('Raw/adjusted Success, mature applications and coverage independently recompute',close(primary[['success','success_raw','success_adjusted','success_coverage','success_raw_coverage','success_adjusted_coverage','mature_applications']],independent[['success','success_raw','success_adjusted','success_coverage','success_raw_coverage','success_adjusted_coverage','mature_applications']]))
    ck('Globalization and coverage independently recompute',close(primary[['globalization','globalization_coverage']],independent[['globalization','globalization_coverage']]))
    ck('Eligibility including role and missing data independently recomputes',primary.eligible.equals(independent.eligible))
    q=primary.loc[primary.eligible]; iq=independent.loc[q.index]
    ck('Expected main cohort has 17 scored entities and includes client',len(q)==17 and 'TOYOTA MOTOR' in q.index and config['scored_firms']==len(q))
    ck('Unscored entities have missing scores/ranks, not zero',primary.loc[~primary.eligible,['present_score','present_rank']].isna().all().all())
    score=rank_score(iq,config['weights']); ck('Scaled RRF scores independently recompute',close(score,q.present_score))
    ck('Published RRF ranks match scores and tie convention',rank_compatible(score,q.present_rank))
    means=iq[dims].mean(); ratios=iq[dims].div(means.replace(0,np.nan)).fillna(1)
    mean_score=100*ratios.mul(pd.Series(config['weights'])).sum(axis=1)
    ck('Ratio-to-mean alternative independently recomputes',close(mean_score,q.score_mean) and rank_compatible(mean_score,q.rank_mean))
    for d in dims:
        ck(f'Published {d} indicator ranks match independent counts',np.array_equal(manual_rank(iq[d]),q[f'rank_{d}']))
    ck('Registry and Magic Quadrant carry the single primary score',all(close(t.loc[primary.index,['present_score','present_rank','families']],primary[['present_score','present_rank','families']]) and t.loc[primary.index,'present_eligible'].equals(primary.eligible) for t in (registry,magic)))
    ck('Handover excludes client and client brands from candidate set',not registry.loc[registry.role.eq('client brand')|registry.index.to_series().eq('TOYOTA MOTOR'),'acquisition_candidate'].any())
    ck('Canonical labels and blue/grey default colors consistent',registry.loc['HYUNDAI MOTOR','label']=='Hyundai Motor Group' and registry.loc['TOYOTA MOTOR','color']=='#104281' and registry.loc[registry.index!='TOYOTA MOTOR','color'].eq('#898781').all() and registry[['label','color','series_color']].equals(magic.loc[registry.index,['label','color','series_color']]))
    counts=actual_links.loc[actual_links.unit_id.isin(meta.index[meta.recent_cohort])].groupby('applicant').unit_id.nunique().reindex(registry.index,fill_value=0)
    ck('Recent family counts use complete default cohort and canonical links',close(counts,registry.recent_families))
    fac=read('scenario_summary'); detail=read('scenario_scores')
    ck('All 32 factorial specifications exist',len(fac)==32 and fac.scenario.is_unique and set(fac.scenario)==set(detail.scenario))
    correlations=[]; main_label='group_expanded_10_adjusted'
    for _,r in fac.iterrows():
        t=detail.loc[detail.scenario.eq(r.scenario)].set_index('applicant'); common=q.index.intersection(t.index[t.eligible]); rho=q.loc[common,'present_rank'].corr(t.loc[common,'present_rank'],method='spearman') if len(common)>=2 else np.nan
        correlations.append(close([r.spearman_common,r.toyota_rank,r.eligible,r.common_firms],[rho,t.loc['TOYOTA MOTOR','present_rank'],int(t.eligible.sum()),len(common)]) and not t.loc[t.role.eq('client brand'),'eligible'].any())
    ck('Factorial Spearman uses published full-cohort ranks',all(correlations))
    t=detail.loc[detail.scenario.eq(main_label)].set_index('applicant')
    ck('Selected factorial row matches published main ranking',close(t.loc[primary.index,['present_score','present_rank']],primary[['present_score','present_rank']]))
    sa=read('self_citation_sensitivity').set_index('applicant'); ct=sa[['confirmed_self','confirmed_external','unresolved']]
    ck('Citation ownership counts and lower-bound shares reconcile',close(ct.sum(axis=1),sa.total_pairs) and close(ct.confirmed_self/sa.total_pairs.replace(0,np.nan),sa.self_share_lower) and close(ct.unresolved/sa.total_pairs.replace(0,np.nan),sa.unresolved_share))
    eligible_audit=sa.loc[q.index]
    ck('Confirmed external <= non-self upper <= total normalized Influence',eligible_audit.influence_external_lower.le(eligible_audit.influence_nonself_upper+1e-10).all() and eligible_audit.influence_nonself_upper.le(q.influence+1e-10).all())
    ranks=read('rank_scenarios'); fixed=ranks.loc[ranks.cohort_type.eq('fixed primary')]
    ck('Weight, leave-one-out, mean, external and blocking scenarios exported',set(['rrf_equal','mean_equal','rrf_without_volume','rrf_without_influence','rrf_without_success','rrf_without_globalization','plus_blocking','influence_nonself_upper','influence_external_lower']).issubset(set(fixed.scenario)))
    ck('Rank sensitivity ranges recompute',close(ranks.groupby(['applicant','cohort_type'])['rank'].agg(['min','max','count']).sort_index(),read('rank_range').set_index(['applicant','cohort_type']).sort_index()[['min','max','count']]))
    b=read('bootstrap_replicates'); bs=read('bootstrap_rank_stability').set_index('applicant').sort_index()
    ck('Bootstrap has no duplicate firm/replicate and fixed cohort',not b.duplicated(['applicant','replicate']).any() and set(b.applicant)==set(q.index) and all(set(t.applicant)==set(q.index) and rank_compatible(t.score,t['rank']) for _,t in b.groupby('replicate')))
    recompute=b.groupby('applicant')['rank'].agg(mean_rank='mean',rank_low=lambda s:s.quantile(.025),rank_high=lambda s:s.quantile(.975),rank_min='min',rank_max='max',top3_probability=lambda s:s.le(3).mean(),replicates='size').sort_index()
    ck('Bootstrap intervals, ranks and top-three rates independently recompute',close(recompute,bs[recompute.columns]) and close(bs.valid_fraction,bs.replicates/config['bootstrap_reps']) and (bs.replicates==config['bootstrap_reps']).all())
    event=read('mercedes_events_with_official_definitions'); ck('Official Mercedes event descriptions are matched',len(event)>0 and event.event_descr.notna().all())
    charts=['window_audit','volume_trends','volume','influence','success','globalization','present_score','indicator_rank_heatmap','success_rank_comparison','rank_sensitivity','bootstrap_rank_intervals']
    def dims_of(p):
        with p.open('rb') as f: head=f.read(24)
        assert head[:8]==b'\x89PNG\r\n\x1a\n'; return struct.unpack('>II',head[16:24])
    ck('Exactly eleven required PNG charts, all 3600 × 2025',set(p.name for p in output.glob('*.png'))=={f'{s}_{env}.png' for s in charts} and all(dims_of(output/f'{s}_{env}.png')==(3600,2025) for s in charts))
    def source_label(p):
        with Image.open(p) as im: return im.info.get('Description')
    ck('All eleven chart source labels match Step 2',all(source_label(output/f'{s}_{env}.png')==f"Source: EPO PATSTAT Global, {config['patstat_edition']}" for s in charts))
    ck('No obsolete dual-score output directories or versioned files',not any(re.search(r'v3_|v4_|v5|baseline',p.name,re.I) for p in output.rglob('*') if 'cache' not in p.relative_to(output).parts))
    if reference_scores is not None:
        ref=pd.read_csv(reference_scores).set_index('applicant').sort_index()
        actual=primary.sort_index()
        ck('All 24 entities retain the round-2 eligibility, family counts and primary indicator values',ref.index.equals(actual.index) and ref.eligible.equals(actual.eligible) and close(ref[['families',*dims,'success_raw']],actual[['families',*dims,'success_raw']]))
        ck('All round-2 primary scores and ranks are preserved',close(ref[['present_score','present_rank']],actual[['present_score','present_rank']]))
        ck('Client remains 4th of 17, score 81.43',len(q)==17 and q.loc['TOYOTA MOTOR','present_rank']==4 and round(q.loc['TOYOTA MOTOR','present_score'],2)==81.43)
    toy=q.loc['TOYOTA MOTOR']; score_string=f'{toy.present_score:.2f}';
    for fname in ['step3_technical_appendix.md','step3_presentation_content.md','step3_interpretation.md']:
        s=(output/fname).read_text()
        ck(f'{fname} reflects current results and provenance',score_string in s and 'Hyundai Motor Group' in s and config['max_publication_date'] in s and ('OFFLINE' in s.upper() if not require_live else 'live prod' in s.lower() or 'tip prod' in s.lower()))
    paired=read('success_definition_comparison').set_index('applicant')
    story=f"On the same {len(paired)} eligible firms, changing only Success moves Toyota from rank {int(paired.loc['TOYOTA MOTOR','raw_rank_same_cohort'])} with the raw grant share to rank {int(paired.loc['TOYOTA MOTOR','adjusted_rank_same_cohort'])} with the office-and-year adjusted ratio."
    ck('Paired success explanation matches the CSV in the appendix and ranking slide',all(story in (output/p).read_text() for p in ['step3_technical_appendix.md','step3_presentation_content.md']))
    appendix=(output/'step3_technical_appendix.md').read_text()
    ck('Kickoff indicator references and weighting references are present',all(x in appendix for x in ['10.3386/w8498','1593752','10.1016/S0923-4748(98)00018-6','10.1016/S0165-1765(00)00265-2','10.1016/S0048-7333(02)00124-5','10.1787/5k4522wkw1r8-en','10.1787/9789264043466-en']))
    return checks


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path.cwd())
    parser.add_argument('--output',type=Path)
    parser.add_argument('--sector-file',type=Path)
    parser.add_argument('--reference-family-csv',type=Path)
    parser.add_argument('--reference-scores',type=Path)
    parser.add_argument('--offline-replay',action='store_true')
    a=parser.parse_args(); out=a.output or a.root/'outputs/step3'
    result=validate_outputs(a.root,out,a.sector_file,not a.offline_replay,a.reference_family_csv,a.reference_scores)
    print('\n'.join('PASS | '+x for x in result));print(f'{len(result)}/{len(result)} checks passed.')
