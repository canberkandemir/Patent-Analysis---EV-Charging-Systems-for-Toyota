"""Unit tests of Step 4 on small synthetic data (no PATSTAT): temporal leakage, labels, scores, quadrant.

Run from the project folder:  python -m pytest tests/test_future_score.py -q
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import feature_extraction as fx  # noqa: E402
from src import future_score as fs  # noqa: E402
from src import backtesting as bk  # noqa: E402

D = pd.Timestamp


# ----------------------------------------------------------------------------------------- day 0 (leakage)
def test_day0_keeps_only_applications_published_by_the_first_publication():
    appln = pd.DataFrame({"appln_id": [1, 2, 3, 4], "unit_id": [10, 10, 10, 20],
                          "earliest_publn_date": [D("2020-01-01"), D("2020-01-01"), D("2021-06-01"), pd.NaT]})
    first_pub = pd.Series({10: D("2020-01-01"), 20: D("2019-01-01")})
    assert fx.day0_applications(appln, first_pub) == {1, 2}          # 3: published later; 4: never published


def test_family_size_counts_published_not_filed_applications():
    members = pd.DataFrame({"appln_id": [1, 2, 3], "unit_id": [10, 10, 10], "appln_auth": ["CN", "US", "WO"]})
    published = fx.family_size(members, members.appln_id.isin({1}))
    filed = fx.family_size(members, members.appln_id.isin({1, 2, 3}))
    assert published.loc[10, "family_size"] == 1 and published.loc[10, "pct"] == 0
    assert filed.loc[10, "family_size"] == 2 and filed.loc[10, "pct"] == 1   # WO is not an office


def test_backward_citations_only_from_day0_publications_and_no_oppositions():
    pubs = pd.DataFrame({"pat_publn_id": [100, 101], "unit_id": [10, 10], "publn_date": [D("2020-01-01"), D("2022-01-01")]})
    bw = pd.DataFrame({"pat_publn_id": [100, 100, 101], "citn_origin": ["SEA", "OPP", "SEA"],
                       "cited_pat_publn_id": [7, 8, 9], "cited_npl_publn_id": ["0", "0", "0"]})
    out = fx.backward_features(pubs, bw, pd.DataFrame(columns=["cited_pat_publn_id", "cpc"]),
                               pd.Series({10: D("2020-01-01")}), pd.Index([10]))
    assert out.loc[10, "backward_pat"] == 1                            # 8 is an opposition, 9 printed later


def test_prior_year_percentile_uses_only_the_previous_year():
    values = pd.Series([1.0, 2.0, 3.0, 2.5, 100.0])
    years = pd.Series([2019, 2019, 2019, 2020, 2020])
    p = fx.prior_year_percentile(values, years)
    assert np.isnan(p[0]) and np.isnan(p[2])                           # first year: no reference
    assert p[3] == pytest.approx(2 / 3) and p[4] == 1.0                # vs {1, 2, 3}; not vs its own year
    p2 = fx.prior_year_percentile(pd.Series([1.0, 2.0, 3.0, 2.5, -100.0]), years)
    assert p2[3] == p[3]                                                # a same-year family does not change it


def test_text_novelty_compares_only_with_earlier_publications():
    rng = np.random.default_rng(0)
    E = rng.normal(size=(120, 8))
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    years = np.repeat([2018.0, 2019.0, 2020.0], 40)
    base = fx.text_novelty(E, years, np.ones(120, bool), prior_years=5, topk=2)
    E2 = E.copy()
    E2[80:] = rng.normal(size=(40, 8))                                  # change the 2020 texts only
    E2[80:] /= np.linalg.norm(E2[80:], axis=1, keepdims=True)
    again = fx.text_novelty(E2, years, np.ones(120, bool), prior_years=5, topk=2)
    assert np.allclose(base[:80], again[:80], equal_nan=True)          # earlier families do not see later ones
    assert np.isnan(base[:40]).all()                                    # no history before the first year


def test_embedding_cache_is_keyed_by_text_model_and_revision(tmp_path):
    calls = []
    enc = lambda batch: (calls.append(list(batch)), np.ones((len(batch), 3), np.float32))[1]
    texts = pd.Series(["a", "b", "a"])
    fx.embed(texts, "m", "r1", tmp_path / "c.npz", enc)
    fx.embed(texts, "m", "r1", tmp_path / "c.npz", enc)
    assert calls == [["a", "b"]]                                         # second call served from the cache
    fx.embed(texts, "m", "r2", tmp_path / "c.npz", enc)
    assert calls[-1] == ["a", "b"]                                       # a new revision is recomputed


def test_cpc_novelty_only_sees_earlier_years():
    cpc = fx.clean_cpc(pd.DataFrame({"unit_id": [1, 1, 2, 2], "cpc": ["B60L53/10", "H02J3/32", "B60L53/10", "H02J3/32"]}))
    pub = pd.Series({1: 2015.0, 2: 2016.0})
    out = fx.cpc_features(cpc, pub, pd.Index([1, 2]), history_from=2000)
    assert out.loc[1, "new_pair"] == 1 and out.loc[2, "new_pair"] == 0


# ----------------------------------------------------------------------------------------- target
def test_forward_target_window_and_missing_when_incomplete():
    pairs = pd.DataFrame({"citing_family": [5, 6, 7, 8], "cited_family": [1, 1, 1, 1]})
    cy = pd.DataFrame({"citing_family": [5, 6, 7, 8], "citing_year": [2018, 2021, 2022, 2019]})
    pub = pd.Series({1: 2018.0, 2: 2024.0})
    fwd = fs.forward_target(pairs, cy, pub, horizon=3, last_full_year=2025)
    assert fwd[1] == 3                                                  # 2022 is outside 2018..2021
    assert np.isnan(fwd[2])                                             # window ends after 2025: missing, not zero


def test_labels_are_computed_only_on_the_rows_given():
    df = pd.DataFrame({"fwd": [0, 1, 2, 3, 4, 50], "year": [2010] * 6, "office_group": ["CN"] * 6})
    y_all = fs.label_cohorts(df, min_cohort=1).y
    y_sub = fs.label_cohorts(df.iloc[:5], min_cohort=1).y
    assert y_all.sum() == 1 and y_sub.loc[4] == 1                       # without the outlier, 4 becomes the top


# ----------------------------------------------------------------------------------------- models and scores
def test_paired_bootstrap_reports_the_observed_difference():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 2, 300)
    a, b = y + rng.normal(0, 0.5, 300), rng.normal(0, 1, 300)
    from sklearn.metrics import average_precision_score
    r = fs.paired_bootstrap(y, a, b, reps=200)
    assert r["AP difference"] == pytest.approx(average_precision_score(y, a) - average_precision_score(y, b))
    assert r["CI low"] <= r["AP difference"] <= r["CI high"]


def test_design_adds_known_flags_and_fills_missing():
    X = fs.design(pd.DataFrame({"a": [1.0, np.nan], "b": [np.nan, 2.0]}), ["a", "b"], known=["a"])
    assert list(X.columns) == ["a", "b", "a_known"] and X.isna().sum().sum() == 0 and X.a_known.tolist() == [1, 0]


def test_future_score_is_100_on_average_over_candidates_and_missing_stays_missing():
    v = pd.Series({"A": 0.2, "B": 0.4, "C": np.nan, "CLIENT": 0.9})
    s = fs.normalise(v, ["A", "B", "C"])
    assert s[["A", "B"]].mean() == pytest.approx(100) and np.isnan(s["C"])


def test_aggregate_mean_and_minimum_families():
    links = pd.DataFrame({"unit_id": [1, 2, 3, 4], "applicant": ["A", "A", "A", "B"]})
    out = fs.aggregate(pd.Series({1: 0.1, 2: 0.2, 3: 0.6, 4: 0.9}), links, min_families=2, cut=0.5)
    assert list(out.index) == ["A"] and out.loc["A", "mean"] == pytest.approx(0.3) and out.loc["A", "top_decile"] == pytest.approx(1 / 3)


# ----------------------------------------------------------------------------------------- quadrant
def _q():
    return pd.DataFrame({"future_score": [150, 120, 80, 60, 100, np.nan], "present_score": [90, 50, 95, 40, 99, 70],
                         "future_score_office_neutral": [140, 70, 130, 60, 100, 80],
                         "candidate": [True, True, True, True, False, True]}, index=list("ABCDTE"))


def test_medians_use_candidates_with_both_scores_only():
    assert fs.medians(_q()) == (100.0, 70.0)                           # T (client) and E (no future score) excluded


def test_quadrant_assignment():
    q = _q()
    lab = fs.assign_quadrants(q, *fs.medians(q))
    assert lab[list("ABCD")].tolist() == ["Leader", "Visionary", "Challenger", "Niche player"]
    assert lab["E"] == "no future score"


def test_quadrant_sensitivity_flags_changes_with_the_alternative_score():
    out = fs.quadrant_sensitivity(_q(), "future_score_office_neutral")
    assert set(out.index) == set("ABCD")
    assert out.loc["B", "changes with the alternative score"] and out.loc["C", "changes with the alternative score"]


# ----------------------------------------------------------------------------------------- backtest
def test_frozen_state_uses_only_labels_closed_by_T():
    feat = pd.DataFrame({"year": [2010, 2012, 2014, 2015], "first_publn_year": [2011.0, 2013.0, 2015.0, 2016.0],
                         "fwd": [1.0, 2.0, 3.0, 4.0], "office_group": ["CN"] * 4, "y": 0, "fwd_norm": 0.0}, index=[1, 2, 3, 4])
    known, new_T = bk.frozen_state(feat, T=2016, horizon=3, first_train_year=2010,
                                   cohort_args={"cohort_keys": ["year", "office_group"], "top_share": 0.2, "min_cohort": 1})
    assert list(known.index) == [1, 2]                                   # 2015 + 3 > 2016: not yet known
    assert list(new_T.index) == [3, 4]


def test_nested_check_chooses_on_early_years_only():
    rows = [{"T": T, "score": s, "outcome": "o", "spearman": v} for T, s, v in
            [(2016, "mean", 0.5), (2017, "mean", 0.5), (2018, "mean", 0.1), (2019, "mean", 0.1),
             (2016, "sum", 0.1), (2017, "sum", 0.1), (2018, "sum", 0.9), (2019, "sum", 0.9)]]
    chosen, late = bk.nested_check(pd.DataFrame(rows), ["mean", "sum"], [2016, 2017, 2018, 2019])
    assert chosen == "mean" and late.loc["sum"].iat[0] == pytest.approx(0.9)
