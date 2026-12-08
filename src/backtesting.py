"""Step 4 · frozen-time backtest at firm level (kickoff: "freeze time at T").

For each T the analyst sees only what was known at T: labels whose window had closed, texts published by T,
and a model configuration chosen by an inner validation on those data alone.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.decomposition import PCA

from src.future_score import (aggregate, fit_predict, firm_mean, label_cohorts, office_neutral, rule_scorecard,
                              select_configuration)

OUTCOMES = ["(a) realised impact", "(b) next filings' impact", "(c) patenting growth"]


def text_components(E: np.ndarray, text_index: pd.Index, fit_ids, rows, n_components: int, columns: list, seed: int):
    """Principal components of the text embeddings, fitted on fit_ids only, for the families in rows."""
    emb = pd.DataFrame(E, index=text_index)
    pca = PCA(n_components=n_components, random_state=seed).fit(emb.loc[pd.Index(fit_ids).intersection(emb.index)])
    return pd.DataFrame(pca.transform(emb.loc[rows]), index=rows, columns=columns), pca


def frozen_state(feat: pd.DataFrame, T: int, horizon: int, first_train_year: int, cohort_args: dict):
    """Families labelled by T (labels recomputed on them only) and families first published in T-1..T."""
    known = feat[feat.year.ge(first_train_year) & feat.fwd.notna() & (feat.first_publn_year + horizon <= T)]
    known = known.drop(columns=["y", "fwd_norm"]).join(label_cohorts(known, **cohort_args))
    new_T = feat[feat.first_publn_year.between(T - 1, T) & feat.year.ge(T - 3)]
    return known, new_T


def run_backtest(feat: pd.DataFrame, links: pd.DataFrame, E: np.ndarray, text_index: pd.Index, *, years, configs: dict,
                 lit_cols: list, extra_cols: list, known_cols: list, text_cols: list, horizon: int, first_train_year: int,
                 min_families: int, gb_margin: float, seed: int, cohort_args: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Spearman correlation between firm scores at T and outcomes after T, for our aggregations and the baselines.

    Returns (rows: T x score x outcome, choices: configuration chosen at each T).
    """
    rows, choices = [], []
    for T in years:
        known, new_T = frozen_state(feat, T, horizon, first_train_year, cohort_args)
        published_by_T = feat.index[feat.first_publn_year.le(T)]
        comps, _ = text_components(E, text_index, published_by_T, known.index.append(new_T.index).unique(),
                                   len(text_cols), text_cols, seed)
        known, new_T = known.assign(**comps.loc[known.index]), new_T.assign(**comps.loc[new_T.index])
        # inner validation, on data known at T only: fit on the older labelled families, validate on the last two years
        cut = known.first_publn_year.max() - 1
        fit_in, val_in = known[known.first_publn_year < cut], known[known.first_publn_year >= cut]
        _, model_T, config_T = select_configuration(fit_in, val_in, configs, extra_cols, known_cols, gb_margin, seed)
        cols_T, split_T = configs[config_T][0] + extra_cols, configs[config_T][1]
        choices.append({"T": T, "model": model_T, "configuration": config_T, "inner fit": len(fit_in), "inner validation": len(val_in)})
        p_T = fit_predict(known, new_T, cols_T, model_T, known_cols, split_T, seed)
        firms_T = aggregate(p_T, links, min_families, p_T.quantile(0.9))
        firms = firms_T.index
        scores = firms_T[["mean", "top3", "top_decile", "sum"]].copy()
        pn_T = office_neutral(p_T, new_T.office_group, new_T.first_publn_year)
        scores["mean_office_neutral"] = aggregate(pn_T, links, min_families, pn_T.quantile(0.9))["mean"].reindex(firms)
        scores["rule-based scorecard"] = rule_scorecard(new_T, links, firms)[0]
        p_lit = fit_predict(known, new_T, lit_cols + extra_cols, "Logistic regression", known_cols, False, seed)
        scores["Baseline: literature model (mean)"] = firm_mean(p_lit, links, firms)
        scores["Baseline: patent count"] = firms_T.families
        scores["Baseline: family size"] = firm_mean(new_T.family_size_pub, links, firms)
        scores["Baseline: originality"] = firm_mean(new_T.originality, links, firms)
        scores["Baseline: past impact"] = firm_mean(known.fwd_norm, links, firms)
        nxt = feat[feat.first_publn_year.between(T + 1, T + 3)]
        cnt = lambda ids: links[links.unit_id.isin(ids)].groupby("applicant").unit_id.nunique().reindex(firms).fillna(0)
        outcomes = pd.DataFrame({OUTCOMES[0]: firm_mean(new_T.fwd_norm, links, firms),
                                 OUTCOMES[1]: firm_mean(nxt.fwd_norm, links, firms),
                                 OUTCOMES[2]: np.log((cnt(nxt.index) + 1) / (cnt(feat.index[feat.first_publn_year.between(T - 2, T)]) + 1))})
        for s in scores:
            for o in outcomes:
                ok = scores[s].notna() & outcomes[o].notna()
                rows.append({"T": T, "score": s, "outcome": o, "firms": int(ok.sum()),
                             "spearman": spearmanr(scores[s][ok], outcomes[o][ok]).statistic})
        print(f"T={T}: chosen {model_T} · {config_T}; trained on {len(known):,} families, scored {len(new_T):,}, {len(firms)} firms")
    return pd.DataFrame(rows), pd.DataFrame(choices)


def summarise(backtest: pd.DataFrame, aggs: list) -> tuple[pd.DataFrame, str]:
    """Mean Spearman by score and outcome, their average, and the aggregation with the best average."""
    bt = backtest.pivot_table(index="score", columns="outcome", values="spearman", aggfunc="mean")
    bt["average"] = bt.mean(axis=1)
    bt["firms (mean)"] = backtest.groupby("score").firms.mean()
    bt = bt.sort_values("average", ascending=False)
    return bt, bt.loc[aggs, "average"].idxmax()


def nested_check(backtest: pd.DataFrame, aggs: list, years) -> tuple[str, pd.DataFrame]:
    """Choose the aggregation on the first half of the frozen years, evaluate every score on the second half."""
    by_T = backtest.groupby(["score", "T"]).spearman.mean().unstack()
    years = list(years)
    early, late = years[:len(years) // 2], years[len(years) // 2:]
    chosen = by_T.loc[aggs, early].mean(axis=1).idxmax()
    late_scores = by_T[late].mean(axis=1).sort_values(ascending=False).rename(f"mean Spearman {late[0]}-{late[-1]}").to_frame()
    return chosen, late_scores
