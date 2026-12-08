"""Independent validation of the Step 4 outputs (no PATSTAT, no model): re-read the exported files and check
that they are complete, consistent with each other and with the Step 3 handover, and that every headline number
can be recomputed from them.

Run from the project folder:   python validation/verify_step4.py
Writes outputs/step4/independent_validation.txt and exits with code 1 if any check fails.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ENV = "PROD"
ROOT = Path(__file__).resolve().parents[1]
OUT, S3 = ROOT / "outputs" / "step4", ROOT / "outputs" / "step3"
CLIENT_ROLES = ("client", "client brand")
AGGS = ["mean", "top3", "top_decile", "sum", "mean_office_neutral"]
results, notes = [], []


def note(text):
    notes.append(f"INFO  {text}")


def check(name, ok, detail=""):
    results.append((bool(ok), name, detail))


def read(name, **kw):
    return pd.read_csv(OUT / f"{name}_{ENV}.csv", **kw)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


status = json.loads((OUT / "run_status.json").read_text())
check("run_status is complete", status.get("status") == "complete", str(status))
m = json.loads((OUT / f"methodology_{ENV}.json").read_text())

# Step 3 handover: unchanged since Step 3 wrote it
h3 = json.loads((S3 / "handover_manifest.json").read_text())
check("Step 3 handover files match their manifest", all(sha(S3 / f) == h for f, h in h3.items()))
check("Step 4 recorded the same Step 3 manifest", m.get("step3_handover_manifest") == h3)

# firms, present scores and Future Score scale
reg = pd.read_csv(S3 / f"step4_company_registry_{ENV}.csv").astype({"applicant": str}).set_index("applicant")
pres = pd.read_csv(S3 / f"step5_present_score_{ENV}.csv").astype({"applicant": str}).set_index("applicant").present_score
q = read("step5_quadrant_input", index_col=0)
q.index = q.index.astype(str)
cand = [a for a in reg.index if reg.role[a] not in CLIENT_ROLES]
check("all Step 3 firms present, no others", set(q.index) == set(reg.index), f"{len(q)} firms")
check("candidate flag = not client or client brand", set(q.index[q.candidate]) == set(cand))
check("Present Scores identical to Step 3", np.allclose(q.present_score.fillna(-1), pres.reindex(q.index).fillna(-1)))
check("Future Score averages 100 over the candidates", abs(q.loc[cand, "future_score"].mean() - 100) < 1e-6,
      f"{q.loc[cand, 'future_score'].mean():.6f}")
check("office-neutral Future Score averages 100", abs(q.loc[cand, "future_score_office_neutral"].mean() - 100) < 1e-6)
check("fewer than 5 newest families -> no Future Score",
      q[q.newest_families < 5].future_score.isna().all() and q[q.newest_families >= 5].future_score.notna().all())

# quadrant: labels follow from the medians of the candidates with both scores
pos = read("quadrant_positions", index_col=0)
pos.index = pos.index.astype(str)
c = q.loc[cand]
c = c[c.future_score.notna() & c.present_score.notna()]
xm, ym = c.future_score.median(), c.present_score.median()
f, p = q.future_score, q.present_score
expect = np.select([(f > xm) & (p > ym), (f <= xm) & (p > ym), (f > xm) & (p <= ym), (f <= xm) & (p <= ym)],
                   ["Leader", "Challenger", "Visionary", "Niche player"],
                   np.where(p.isna(), "no present score", "no future score"))
check("quadrant labels follow the candidate medians", (pd.Series(expect, index=q.index) == pos.quadrant.reindex(q.index)).all(),
      f"medians future {xm:.2f}, present {ym:.3f}")
sens = read("quadrant_sensitivity", index_col=0)
check("sensitivity table covers every candidate on the quadrant", set(sens.index.astype(str)) == set(c.index))

# patent level: headline numbers recomputable from the tables
tests = read("beyond_literature_test_all_configs", index_col=0)
leak = read("text_leak_check", index_col=0).AP
rob = read("text_gain_robustness", index_col=0)
model, config = m["final_model"], m["final_configuration"]
check("test AP of the final configuration = methodology", abs(tests.loc[config, model] - m["test_AP_final_configuration"]) < 1e-9)
check("test AP of the literature = methodology", abs(tests.loc["literature", model] - m["test_AP_literature"]) < 1e-9)
gain = m["test_AP_final_configuration"] - m["test_AP_literature"]
check("headline gain = final - literature", abs(m["test_gain_final_vs_literature"]["AP difference"] - round(gain, 4)) < 1e-4,
      f"{gain:+.4f}")
g = m["test_gain_final_vs_literature"]
note(f"gain over the literature {g['AP difference']:+.4f}, 95% interval [{g['CI low']:+.4f}, {g['CI high']:+.4f}]: "
     + ("above zero" if g["CI low"] > 0 else "NOT above zero: do not claim an improvement"))
check("robustness rows contain the headline gain", abs(rob.loc["standard target", "AP difference"] - gain) < 1e-6)
check("leak check uses the same literature and final AP", abs(leak["AP literature"] - m["test_AP_literature"]) < 1e-9 and
      abs(leak["AP ours, day-0 text"] - m["test_AP_final_configuration"]) < 1e-9)
val = read("beyond_literature_validation", index_col=0)
lr_best, gb_best = val["Logistic regression"].idxmax(), val["Gradient boosting"].idxmax()
chosen = ("Gradient boosting", gb_best) if val.loc[gb_best, "Gradient boosting"] >= val.loc[lr_best, "Logistic regression"] + 0.02 \
    else ("Logistic regression", lr_best)
check("final configuration = the validation rule", chosen == (model, config), f"{chosen}")

# firm level: backtest summary, aggregation and nested check recomputable
by = read("backtest_by_year")
bt = read("backtest_summary", index_col=0)
avg = by.pivot_table(index="score", columns="outcome", values="spearman", aggfunc="mean").mean(axis=1)
check("backtest averages recomputable", np.allclose(avg.reindex(bt.index), bt.average))
check("firm aggregation = best average of our aggregations", bt.loc[AGGS, "average"].idxmax() == m["firm_aggregation"])
yrs = sorted(by["T"].unique())
early, late = yrs[:len(yrs) // 2], yrs[len(yrs) // 2:]
byT = by.groupby(["score", "T"]).spearman.mean().unstack()
check("nested choice recomputable", byT.loc[AGGS, early].mean(axis=1).idxmax() == m["nested_aggregation_choice"])
nested = read("backtest_nested", index_col=0)
check("nested late-years scores recomputable", np.allclose(byT[late].mean(axis=1).reindex(nested.index), nested.iloc[:, 0]))
choices = read("backtest_configuration_choices")
check("a configuration was chosen at every frozen year", sorted(choices["T"]) == yrs)

# Step 5 handover fingerprints
h5 = json.loads((OUT / "step5_handover_manifest.json").read_text())
check("Step 5 handover files match their manifest", all(sha(OUT / f) == h for f, h in h5.items()), f"{len(h5)} files")

lines = [f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else "") for ok, name, detail in results] + notes
summary = f"{sum(ok for ok, *_ in results)}/{len(results)} checks passed"
(OUT / "independent_validation.txt").write_text("\n".join(lines + ["", summary]) + "\n", encoding="utf-8")
print("\n".join(lines), "\n" + summary)
sys.exit(0 if all(ok for ok, *_ in results) else 1)
