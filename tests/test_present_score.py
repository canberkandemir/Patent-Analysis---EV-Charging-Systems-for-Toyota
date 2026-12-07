"""Hand-computed and deterministic-order tests of the exact shared scoring module."""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.present_score import (combine, ranking, canonical_links, compute_firm_indicators,
    score_eligible, conditional_bootstrap, published_rank_correlation, summarize_bootstrap)

TABLE = pd.DataFrame({'volume':[3,2,1],'influence':[1,3,2],'success':[2,1,3],'globalization':[3,2,1]},index=list('ABC'))
EQUAL=dict.fromkeys(TABLE.columns,.25)

def test_rrf_matches_hand_values():
    assert combine(TABLE,EQUAL,'rrf').round(2).tolist()==[86.67,81.67,78.33]

def test_mean_equal_firms():
    assert combine(TABLE.assign(volume=1,influence=1,success=1,globalization=1),EQUAL,'mean').tolist()==[100,100,100]

def test_tied_firms_share_best_rank():
    t=TABLE.assign(volume=[2,2,1]); assert combine(t,{'volume':1},'rrf')[['A','B']].tolist()==[100,100]
    assert ranking(t,{'volume':1},'rrf').tolist()==[1,1,3]

def test_missing_indicator_rejected():
    with pytest.raises(ValueError): combine(TABLE.assign(success=[1,None,2]),EQUAL,'rrf')

def test_zero_indicator_mean_is_neutral():
    assert combine(TABLE.assign(volume=0),{'volume':1},'mean').tolist()==[100,100,100]

def test_zero_weight_dimension_is_not_used():
    t=TABLE.assign(volume=np.nan); assert combine(t,{'volume':0,'success':1},'rrf').notna().all()

def test_merged_family_union():
    x=pd.DataFrame({'unit_id':[1,2,2,3,2],'year':[2010]*5,'applicant':['HYUNDAI MOTOR','HYUNDAI MOTOR','KIA','KIA','OTHER']})
    y=canonical_links(x,{'KIA':'HYUNDAI MOTOR'})
    assert len(y)==4 and set(y.unit_id)=={1,2,3}
    assert set(y[y.applicant.eq('HYUNDAI MOTOR')].unit_id)=={1,2,3}
    assert not y.duplicated(['applicant','unit_id']).any()

def family_fixture():
    n=12; w=pd.DataFrame({'unit_id':range(n),'year':[2010]*n,'fwd5_norm':np.arange(n)+1.,'family_success':[.5]*n,'success_adjusted':[1.2]*n,'offices':[2.]*n,'quadrilateral':[0.]*n,'mature_known_apps':[2]*n,'granted_apps':[1]*n})
    for k in ['fwd5_multi','fwd5_year_only','fwd5_cpc_only','fwd3_norm','fwd7_norm']: w[k]=w.fwd5_norm
    links=pd.DataFrame([(i,2010,a) for a,ids in [('A',range(8)),('B',range(4,12)),('CLIENT BRAND',range(8)),('SMALL',[0])] for i in ids],columns=['unit_id','year','applicant'])
    reg=pd.DataFrame({'name':['A','B','Brand','Small'],'role':['rival','rival','client brand','rival'],'country':['JP']*4,'type':['firm']*4},index=pd.Index(['A','B','CLIENT BRAND','SMALL'],name='applicant'))
    return w,links,reg

def test_client_brands_unscored_and_low_family_gate():
    w,l,r=family_fixture(); t=compute_firm_indicators(w,r,l,(2010,2018),5,5,.8,'adjusted',('client brand',),list(EQUAL)); q=score_eligible(t,EQUAL,'rrf')
    assert q.eligible.to_dict()=={'A':True,'B':True,'CLIENT BRAND':False,'SMALL':False}
    assert q.loc[['CLIENT BRAND','SMALL'],['present_score','present_rank']].isna().all().all()
    assert 'client brand' in q.loc['CLIENT BRAND','eligibility_reason']
    assert 'fewer than 5' in q.loc['SMALL','eligibility_reason']
    assert q.loc['A','volume']==8/12 and q.loc['A','success']==pytest.approx(1.2)

def test_missing_window_not_zero_and_coverage_gate():
    w,l,r=family_fixture(); w.loc[w.unit_id.isin([0,1,2]),'fwd5_norm']=np.nan
    t=compute_firm_indicators(w,r,l,(2010,2018),5,5,.8,'adjusted',('client brand',),list(EQUAL))
    assert t.loc['A','influence_coverage']==5/8 and t.loc['A','influence']==6 and not t.loc['A','eligible']

def test_bootstrap_independent_of_family_and_link_row_order():
    w,l,r=family_fixture(); idx=pd.Index(['A','B'])
    a=conditional_bootstrap(w,l,idx,(2010,2018),EQUAL,'rrf',30,35)
    b=conditional_bootstrap(w.sample(frac=1,random_state=8),l.sample(frac=1,random_state=9),idx,(2010,2018),EQUAL,'rrf',30,35)
    pd.testing.assert_frame_equal(a,b,check_exact=True)
    pd.testing.assert_frame_equal(summarize_bootstrap(a,30),summarize_bootstrap(b,30),check_exact=True)

def test_spearman_uses_published_ranks_not_recomputed_indicators():
    a=pd.DataFrame({'eligible':[True]*3,'present_rank':[1,3,2]},index=list('ABC'))
    b=pd.DataFrame({'eligible':[True]*3,'present_rank':[3,1,2]},index=list('ABC'))
    assert published_rank_correlation(a,b)==(3,-1.0)


def test_single_official_writer_and_no_archived_baseline_reads():
    import ast, json
    root=Path(__file__).resolve().parents[1]
    candidate=root/'step3_final_round3.ipynb'
    nb=json.loads((candidate if candidate.is_file() else root/'step3_final.ipynb').read_text())
    writers=[]
    for cell in nb['cells']:
        if cell['cell_type']!='code': continue
        src=''.join(cell['source']); assert 'baseline_final' not in src and 'step3_run_v5/' not in src
        for node in ast.walk(ast.parse(src)):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='save_table' and len(node.args)>=2 and isinstance(node.args[1],ast.Constant):
                writers.append(node.args[1].value)
    for name in ('present_score','firm_indicators','step4_company_registry','step4_family_metadata','step5_present_score'):
        assert writers.count(name)==1
