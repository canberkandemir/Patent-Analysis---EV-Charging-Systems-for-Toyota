"""Recalculate the edited notebook's scoring, scenario ranks, bootstrap, figures and reports
from the recorded *live* Round 2 family indicators and Step 2 mapping. No SQL or TIP
access. Query-derived evidence is reused as recorded; this is not a new live run.
Use a new empty scratch folder. No raw extracts are included in the delivery.
"""
from pathlib import Path
import argparse, ast, gzip, hashlib, json, os, shutil, zipfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference-run-zip',type=Path,required=True)
    p.add_argument('--step2-zip',type=Path,required=True)
    p.add_argument('--sector-file',type=Path,required=True)
    p.add_argument('--scratch',type=Path,required=True)
    a=p.parse_args(); package=Path(__file__).resolve().parents[1]; root=a.scratch.resolve()
    runzip=a.reference_run_zip.resolve(); step2zip=a.step2_zip.resolve(); sector_input=a.sector_file.resolve()
    root.mkdir(parents=True,exist_ok=True)
    if any(root.iterdir()): raise FileExistsError('Use a new empty scratch folder')
    step2=root/'outputs/step2';step2.mkdir(parents=True)
    with zipfile.ZipFile(step2zip) as z:
        for member in z.namelist():
            if member.endswith('.csv') and not member.startswith('__MACOSX'):
                (step2/Path(member).name).write_bytes(z.read(member))
    for folder in ('src','validation'):
        shutil.copytree(package/folder,root/folder,ignore=shutil.ignore_patterns('__pycache__'))
    # Use the exact Step 2 relative path, compressing bytes only when required.
    sector_file=root/'excels/EV_CS_Final_Patents_toyota_v3_PROD_1990_2025.csv.gz'
    sector_file.parent.mkdir()
    with sector_input.open('rb') as f: compressed=f.read(2)==b'\x1f\x8b'
    if compressed: sector_file.symlink_to(sector_input)
    else:
        with sector_input.open('rb') as src, gzip.open(sector_file,'wb') as dst: shutil.copyfileobj(src,dst)
    notebook=json.loads((package/'step3_final_round3.ipynb').read_text())
    cells={i:''.join(c['source']) for i,c in enumerate(notebook['cells']) if c['cell_type']=='code'}
    for i,s in cells.items(): ast.parse(s,filename=str(i))
    os.chdir(root)
    g={}
    def run(i,text=None):
        print('REPLAY CELL',i,flush=True)
        exec(compile(text if text is not None else cells[i],str(i),'exec'),g)
    cfg=ast.parse(cells[2]); cfg.body=[n for n in cfg.body if not (isinstance(n,ast.ImportFrom) and (n.module or '').startswith(('epo.','sqlalchemy')))]
    exec(compile(cfg,'config','exec'),g);g['display']=lambda *args,**kwargs:None
    run(3);run(5);run(7);run(9)
    out=root/'outputs/step3'
    with zipfile.ZipFile(runzip) as z:
        prefix='outputs/step3/'
        r=lambda stem,**kw:pd.read_csv(z.open(prefix+stem+'_PROD.csv'),float_precision='round_trip',**kw)
        live_config=json.loads(z.read(prefix+'methodology_PROD.json'))
        assert live_config['run_origin']=='tip_prod'
        # Preserve query-derived evidence only. No old figures, narratives, status or handover copied.
        evidence=['citation_cohort_audit','citation_fallback_3y','citation_fallback_5y','citation_fallback_7y',
                  'blocking_families','blocking_by_firm','mercedes_de_mature_apps','mercedes_events_with_official_definitions',
                  'mercedes_official_event_summary','mercedes_raw_grant_flags','mercedes_grant_audit',
                  'grant_rates_by_office','firm_grant_office_kind_audit']
        for stem in evidence:
            fname=stem+'_PROD.csv';(out/fname).write_bytes(z.read(prefix+fname))
        work=r('family_indicators').drop(columns=['ep_granted','ep_apps'],errors='ignore')
        meta=r('step4_family_metadata'); families=meta[['unit_id','year','first_publn_year','first_publn_year_raw']].copy()
        g.update(work=work,meta=meta,families=families,SNAPSHOT_DATE=live_config['max_publication_date'],
                 timing=r('window_audit',index_col='year'),recent_pub_years=tuple(live_config['recent_publication_years']),
                 recent_cpc_years=tuple(live_config['recent_cpc_query_years']),
                 mb=r('mercedes_de_mature_apps'),interpreted=r('mercedes_events_with_official_definitions'),
                 summary=r('mercedes_official_event_summary'))
        g['save_table'](work,'family_indicators');g['save_table'](g['timing'],'window_audit',index=True)
        run(15,cells[15][cells[15].index('fig, ax = plt.subplots()'):]);run(17)
        g['blocking']=g['group_links'].merge(r('blocking_families')[['unit_id','blocking']],on='unit_id').groupby('applicant').blocking.agg(['mean','sum'])
        run(31);run(34)
        g['self_audit']=r('self_citation_sensitivity').set_index('applicant')
        s=cells[36]; run(36,s[s.index('q=primary.loc[primary.eligible].join(self_audit'):s.index('assert cbase.loc[observed, "influence_nonself_upper"]')])
        run(38);run(42);run(43)
        g['config']['run_origin']='offline_replay'
        g['config']['offline_limitations']='The recorded Round 2 live extraction and self-citation evidence were reused. No new TIP SQL was executed.'
        (out/'methodology_PROD.json').write_text(json.dumps(g['config'],indent=2))
        run(45,cells[45].replace('source_mode="live PROD" if not USE_CACHE else "TIP PROD with cache enabled"','source_mode="OFFLINE replay of recorded live PROD outputs; no new TIP queries"'))
        from validation.verify_step3 import validate_outputs
        ref=root/'validation/round2_reference_scores.csv'
        oldfamily=root/'recorded_family_indicators.csv';oldfamily.write_bytes(z.read(prefix+'family_indicators_PROD.csv'))
        checks=validate_outputs(root,out,sector_file,require_live=False,reference_family_csv=oldfamily,reference_scores=ref)
        # Recomputed rankings, bootstrap draws, coverage and exported scores must agree with the live reference.
        for stem,keys in [('present_score',['applicant']),('scenario_summary',['scenario']),('scenario_scores',['scenario','applicant']),('self_citation_sensitivity',['applicant']),('rank_scenarios',['cohort_type','scenario','applicant']),('rank_range',['applicant','cohort_type']),('bootstrap_replicates',['applicant','replicate']),('bootstrap_rank_stability',['applicant']),('step5_present_score',['applicant'])]:
            old=r(stem).sort_values(keys).reset_index(drop=True)
            new=pd.read_csv(out/f'{stem}_PROD.csv',float_precision='round_trip').sort_values(keys).reset_index(drop=True)
            pd.testing.assert_frame_equal(old,new,check_dtype=False,check_exact=False,atol=1e-10,rtol=1e-10)
            checks.append(f'{stem}: numerical and categorical regression against recorded live Round 2')
        status={'status':'offline_replay_complete','environment':'PROD','publication_anchor':live_config['max_publication_date'],'scored_firms':int(g['primary'].eligible.sum()),'independent_checks':len(checks),'source':'recorded live Round 2 outputs; no new TIP queries'}
        (out/'run_status.json').write_text(json.dumps(status,indent=2))
        report='OFFLINE REPLAY ONLY — recorded live Round 2 data; no new TIP queries.\n'+'\n'.join('PASS | '+k for k in checks)+f'\n{len(checks)}/{len(checks)} checks passed.\n'
        (out/'offline_validation.txt').write_text(report)
        print(report)
        print('Offline preview:',out)


if __name__=='__main__': main()
