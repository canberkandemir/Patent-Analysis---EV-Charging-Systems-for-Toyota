"""Step 4 · target, models, Future Score and Magic Quadrant.

Pure functions with explicit inputs (no PATSTAT, no notebook globals), tested in tests/test_future_score.py.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

QUADRANTS = ["Leader", "Challenger", "Visionary", "Niche player"]


# --------------------------------------------------------------------------------------------- target
def forward_target(forward_pairs: pd.DataFrame, citing_years: pd.DataFrame, first_publn_year: pd.Series,
                   horizon: int = 3, last_full_year: int = 2025) -> pd.Series:
    """Distinct families citing each family, published 0..horizon years after its first publication (self excluded).

    The window is a difference of publication years (up to horizon + 1 calendar years), the same for every family.
    Families whose window is not complete by last_full_year get NaN (missing, not zero).
    """
    f = forward_pairs[forward_pairs.citing_family != forward_pairs.cited_family].merge(citing_years, on="citing_family")
    f = f.assign(citing_year=pd.to_numeric(f.citing_year, errors="coerce"))
    f["lag"] = f.citing_year - f.cited_family.map(first_publn_year)
    f = f[f.lag.between(0, horizon) & (f.citing_year <= last_full_year)]
    fwd = f.groupby("cited_family").citing_family.nunique().reindex(first_publn_year.index).fillna(0)
    return fwd.where(first_publn_year.notna() & (first_publn_year + horizon <= last_full_year))


def label_cohorts(df: pd.DataFrame, cohort_keys=("year", "office_group"), top_share: float = 0.20,
                  min_cohort: int = 30) -> pd.DataFrame:
    """Binary target y and cohort-normalised citations, computed ONLY on the rows given (no look-ahead).

    y = 1 if fwd is strictly above the (1 - top_share) quantile of its cohort and >= 1; cohorts smaller than
    min_cohort use the priority year alone.
    """
    keys = list(cohort_keys)
    d = df[df.fwd.notna()].copy()
    q = lambda s: s.quantile(1 - top_share)
    size = d.groupby(keys).fwd.transform("size")
    thr = d.groupby(keys).fwd.transform(q).where(size >= min_cohort, d.groupby("year").fwd.transform(q))
    mean = d.groupby(keys).fwd.transform("mean").where(size >= min_cohort, d.groupby("year").fwd.transform("mean"))
    d["y"] = ((d.fwd > thr) & (d.fwd > 0)).astype(int)
    d["fwd_norm"] = (d.fwd / mean).where(mean > 0, 0.0)
    return d[["y", "fwd_norm"]]


# --------------------------------------------------------------------------------------------- models
def design(df: pd.DataFrame, columns: list, known: list) -> pd.DataFrame:
    """Model matrix: missing values -> 0, plus a 0/1 'known' flag for the ingredients listed in `known`."""
    X = df[columns].astype(float).copy()
    for col in known:
        if col in columns:
            X[f"{col}_known"] = df[col].notna().astype(int)
    return X.fillna(0)


def make_models(seed: int = 35) -> dict:
    """Logistic regression (default, transparent) and gradient boosting (reference). Class weights: rare positives."""
    return {"Logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced")),
            "Gradient boosting": HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=400,
                                                                class_weight="balanced", random_state=seed)}


def fit_predict(tr: pd.DataFrame, te: pd.DataFrame, cols: list, model_name: str, known: list,
                split: bool = False, seed: int = 35) -> pd.Series:
    """Fit on tr, return scores for te; split = one model for CN-first families, one for the others.

    The scores are predicted probabilities, NOT calibrated (class weights inflate them): use them to rank.
    """
    if not split:
        m = make_models(seed)[model_name].fit(design(tr, cols, known), tr.y.astype(int))
        return pd.Series(m.predict_proba(design(te, cols, known))[:, 1], index=te.index)
    out = pd.Series(np.nan, index=te.index)
    for is_cn in (True, False):
        a, b = tr[tr.office_group.eq("CN") == is_cn], te[te.office_group.eq("CN") == is_cn]
        if len(b):
            m = make_models(seed)[model_name].fit(design(a, cols, known), a.y.astype(int))
            out[b.index] = m.predict_proba(design(b, cols, known))[:, 1]
    return out


def select_configuration(fit_df: pd.DataFrame, val_df: pd.DataFrame, configs: dict, extra_cols: list, known: list,
                         gb_margin: float = 0.02, seed: int = 35) -> tuple[pd.DataFrame, str, str]:
    """Validation AP of every (model, configuration); keep logistic regression unless boosting is better by gb_margin.

    configs: name -> (columns, split). Returns (validation table, chosen model, chosen configuration).
    """
    val = pd.DataFrame({m: {c: average_precision_score(val_df.y, fit_predict(fit_df, val_df, cols + extra_cols, m, known, split, seed))
                            for c, (cols, split) in configs.items()} for m in make_models(seed)})
    best_lr, best_gb = val["Logistic regression"].idxmax(), val["Gradient boosting"].idxmax()
    if val.loc[best_gb, "Gradient boosting"] >= val.loc[best_lr, "Logistic regression"] + gb_margin:
        return val, "Gradient boosting", best_gb
    return val, "Logistic regression", best_lr


def paired_bootstrap(y, a, b, reps: int = 1000, seed: int = 35) -> pd.Series:
    """Observed AP difference (a - b) with a 95% paired-bootstrap percentile interval."""
    r = np.random.default_rng(seed)
    y, a, b = np.asarray(y), np.asarray(a), np.asarray(b)
    d = []
    for _ in range(reps):
        i = r.integers(0, len(y), len(y))
        if 0 < y[i].sum() < len(i):
            d.append(average_precision_score(y[i], a[i]) - average_precision_score(y[i], b[i]))
    d = np.array(d)
    return pd.Series({"AP difference": average_precision_score(y, a) - average_precision_score(y, b),
                      "CI low": np.percentile(d, 2.5), "CI high": np.percentile(d, 97.5)})


# --------------------------------------------------------------------------------------------- firms
def aggregate(scores: pd.Series, links: pd.DataFrame, min_families: int, cut: float) -> pd.DataFrame:
    """Family scores -> firm: mean, sum, mean of the best three, share in the top decile (co-owners count fully)."""
    d = scores.rename("p").rename_axis("unit_id").reset_index().merge(links[["unit_id", "applicant"]], on="unit_id")
    d = d[d.groupby("applicant").unit_id.transform("nunique") >= min_families]
    g = d.groupby("applicant").p
    return pd.DataFrame({"families": g.size(), "mean": g.mean(), "sum": g.sum(),
                         "top3": g.apply(lambda s: s.nlargest(3).mean()), "top_decile": g.apply(lambda s: (s >= cut).mean())})


def firm_mean(values: pd.Series, links: pd.DataFrame, firms) -> pd.Series:
    d = values.rename("v").rename_axis("unit_id").reset_index().merge(links[["unit_id", "applicant"]], on="unit_id")
    return d.groupby("applicant").v.mean().reindex(firms)


def rule_scorecard(fams: pd.DataFrame, links: pd.DataFrame, firms) -> tuple[pd.Series, pd.DataFrame]:
    """Theory 6: share of the firm's new filings flagged on each dimension, divided by the average share of the firms."""
    f = pd.DataFrame(index=fams.index)
    f["novel"] = fams.new_pair.fillna(0)
    f["very original"] = (fams.originality >= fams.groupby("first_publn_year").originality.transform(lambda s: s.quantile(0.9))).astype(float)
    f["close to science"] = (fams.backward_npl > 0).astype(float)
    f["early in a hot subfield"] = (fams.early_wave_p >= 0.9).astype(float)
    shares = pd.concat({c: firm_mean(f[c], links, firms) for c in f}, axis=1)
    ratios = shares / shares.mean()
    return ratios.mean(axis=1).rename("scorecard"), ratios


def office_neutral(scores: pd.Series, office: pd.Series, year: pd.Series) -> pd.Series:
    """Percentile of each family score within its first office and publication year (all published by then)."""
    return scores.groupby([office.reindex(scores.index), year.reindex(scores.index)]).rank(pct=True)


def normalise(values: pd.Series, candidates) -> pd.Series:
    """Future Score scale: 100 = average of the candidate firms (missing stays missing)."""
    return 100 * values / values.reindex(list(candidates)).mean()


# --------------------------------------------------------------------------------------------- quadrant
def medians(q: pd.DataFrame, future_col: str = "future_score", present_col: str = "present_score") -> tuple[float, float]:
    """Medians of the CANDIDATES that have both scores (client and its brands excluded)."""
    c = q[q.candidate & q[future_col].notna() & q[present_col].notna()]
    return c[future_col].median(), c[present_col].median()


def assign_quadrants(q: pd.DataFrame, xm: float, ym: float, future_col: str = "future_score",
                     present_col: str = "present_score") -> pd.Series:
    """Leader / Challenger / Visionary / Niche player; ties go to the lower side; missing scores are labelled."""
    f, p = q[future_col], q[present_col]
    lab = np.select([(f > xm) & (p > ym), (f <= xm) & (p > ym), (f > xm) & (p <= ym), (f <= xm) & (p <= ym)],
                    QUADRANTS, np.where(p.isna(), "no present score", "no future score"))
    return pd.Series(lab, index=q.index, name="quadrant")


def quadrant_sensitivity(q: pd.DataFrame, alt_future_col: str) -> pd.DataFrame:
    """For every candidate on the quadrant: main quadrant, quadrant with an alternative Future Score, and how many
    leave-one-firm-out recomputations of the medians move it (fragile positions near a median)."""
    xm, ym = medians(q)
    main = assign_quadrants(q, xm, ym)
    xa, ya = medians(q, alt_future_col)
    alt = assign_quadrants(q, xa, ya, alt_future_col)
    on = q[q.candidate & q.future_score.notna() & q.present_score.notna()]
    moves = pd.Series(0, index=on.index)
    for drop in on.index:
        rest = q.drop(index=drop)
        lx, ly = medians(rest)
        moved = assign_quadrants(rest.loc[on.index.drop(drop)], lx, ly) != main[on.index.drop(drop)]
        moves[moved[moved].index] += 1
    out = pd.DataFrame({"quadrant": main[on.index], f"quadrant ({alt_future_col})": alt[on.index],
                        "leave-one-out moves": moves, "of": len(on) - 1,
                        "distance to vision median": on.future_score - xm, "distance to present median": on.present_score - ym})
    out["changes with the alternative score"] = out.quadrant != out[f"quadrant ({alt_future_col})"]
    return out
