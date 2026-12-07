"""Pure Step 3 calculations, independent of PATSTAT access."""
import numpy as np
import pandas as pd

def combine(table, weights, method):
    w = pd.Series(weights, dtype=float)
    assert (w >= 0).all() and w.sum() > 0
    w = w[w > 0] / w[w > 0].sum()
    t = table[w.index].astype(float)
    if t.isna().any().any():
        raise ValueError("Missing indicator in ranking cohort")
    if method == "mean":
        # An all-zero indicator carries no cross-firm information; ratio 1 for everyone.
        means = t.mean()
        ratios = t.div(means.replace(0, np.nan)).fillna(1)
        return 100 * ratios.mul(w).sum(axis=1)
    if method == "rrf":
        c = len(t)
        pos = t.rank(ascending=False, method="min")
        return 100 * ((c+1)/(c+pos)).mul(w).sum(axis=1)
    raise ValueError(f"Unknown method: {method}")

def ranking(table, weights, method):
    return combine(table, weights, method).rank(ascending=False, method="min").astype(int)

def compute_firm_indicators(work, reg, ll, window, horizon, min_families, min_coverage, success_mode, unscored_roles, indicators):
    """Indicators of the firms of reg from their distinct families in the window, with eligibility and its reason."""
    frame = work.loc[work.year.between(*window)].copy()
    base = ll.merge(frame, on=["unit_id", "year"], how="inner", validate="many_to_one")
    assert not base.duplicated(["applicant", "unit_id"]).any()
    g = base.groupby("applicant")
    result = reg[["name", "role", "country", "type"]].copy()
    result["families"] = g.unit_id.nunique().reindex(result.index, fill_value=0)
    result["volume"] = result.families / len(frame)
    for key, col in [("influence", f"fwd{horizon}_norm"), ("success_raw", "family_success"), ("success_adjusted", "success_adjusted"), ("globalization", "offices")]:
        result[key] = g[col].mean()
        result[key + "_coverage"] = g[col].count().reindex(result.index, fill_value=0).div(result.families.replace(0, np.nan))
    result["success"] = result["success_" + success_mode]
    result["success_coverage"] = result["success_" + success_mode + "_coverage"]
    result["mature_applications"] = g.mature_known_apps.sum().reindex(result.index, fill_value=0).fillna(0).astype(int)
    result["quadrilateral_share"] = g.quadrilateral.mean()
    for col in ["fwd5_multi", "fwd5_year_only", "fwd5_cpc_only", "fwd3_norm", "fwd7_norm"]:
        result[col] = g[col].mean()
        result[col + "_coverage"] = g[col].count().reindex(result.index, fill_value=0).div(result.families.replace(0, np.nan))
    result["success_app_weighted"] = g.granted_apps.sum(min_count=1).div(g.mature_known_apps.sum(min_count=1).replace(0, np.nan))
    cover = ["influence_coverage", "success_coverage", "globalization_coverage"]
    result["eligible"] = (result.families.ge(min_families) & result[cover].ge(min_coverage).all(axis=1)
                          & result[indicators].notna().all(axis=1) & ~result.role.isin(unscored_roles))

    def reason(row):
        failures = [f"fewer than {min_families} families"] if row.families < min_families else []
        failures += [c for c in cover if pd.isna(row[c]) or row[c] < min_coverage]
        if row[indicators].isna().any():
            failures.append("missing indicator")
        if row.role in unscored_roles:
            failures.append(f"{row.role}: not ranked as a competitor")
        return "; ".join(failures) or "eligible"

    result["eligibility_reason"] = result.apply(reason, axis=1)
    return result

def score_eligible(table, weights, method):
    result = table.copy()
    q = result.loc[result.eligible].copy()
    result["present_score"] = np.nan
    result["present_rank"] = np.nan
    if len(q) >= 2:
        result.loc[q.index, "present_score"] = combine(q, weights, method)
        result.loc[q.index, "present_rank"] = ranking(q, weights, method)
    return result

def conditional_bootstrap(work, group_links, eligible_index, window, weights, method, reps, seed):
    """Resample the same family multiplicity for all co-owners; canonical ordering before RNG draws."""
    boot_frame=work.loc[work.year.between(*window)].sort_values("unit_id", kind="stable").reset_index(drop=True)
    bb=group_links.loc[group_links.applicant.isin(eligible_index)].merge(boot_frame[['unit_id','fwd5_norm','success_adjusted','offices']],on='unit_id',validate='many_to_one')
    bb=bb.sort_values(['applicant','unit_id'],kind='stable').reset_index(drop=True)
    positions=pd.Series(np.arange(len(boot_frame)),index=boot_frame.unit_id);bb['position']=bb.unit_id.map(positions)
    rng=np.random.default_rng(seed);draws=[]
    for rep in range(reps):
        m=rng.multinomial(len(boot_frame),np.full(len(boot_frame),1/len(boot_frame)))
        tmp=bb.copy();tmp['m']=m[tmp.position.to_numpy()]
        result=pd.DataFrame(index=eligible_index);result['volume']=tmp.groupby('applicant').m.sum()/len(boot_frame)
        for key,col in [('influence','fwd5_norm'),('success','success_adjusted'),('globalization','offices')]:
            v=tmp.loc[tmp[col].notna()].copy();v['weighted']=v[col]*v.m;g=v.groupby('applicant');result[key]=g.weighted.sum()/g.m.sum().replace(0,np.nan)
        if result[list(weights)].isna().any().any(): continue
        draws.append(pd.DataFrame({'replicate':rep,'score':combine(result,weights,method),'rank':ranking(result,weights,method)}))
    assert draws, "No valid bootstrap replicate"
    result = pd.concat(draws)
    result.index.name = "applicant"
    return result


def summarize_bootstrap(boot, reps):
    summary = boot.groupby(level=0).agg(mean_rank=('rank','mean'), rank_low=('rank',lambda x:x.quantile(.025)), rank_high=('rank',lambda x:x.quantile(.975)), rank_min=('rank','min'), rank_max=('rank','max'), top3_probability=('rank',lambda x:x.le(3).mean()), replicates=('rank','size'))
    summary['attempted_replicates'] = reps
    summary['valid_fraction'] = summary.replicates / reps
    return summary


def canonical_links(links, merged_applicants):
    mapped = links.assign(applicant=links.applicant.replace(merged_applicants))
    mapped = mapped.drop_duplicates(['applicant','unit_id']).sort_values(['applicant','unit_id'],kind='stable').reset_index(drop=True)
    assert set(mapped.unit_id) == set(links.unit_id)
    return mapped


def published_rank_correlation(primary, alternative):
    common = primary.index[primary.eligible].intersection(alternative.index[alternative.eligible])
    return (len(common), primary.loc[common,'present_rank'].corr(alternative.loc[common,'present_rank'],method='spearman') if len(common)>=2 else np.nan)
