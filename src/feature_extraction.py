"""Step 4 · ingredients of a patent family as known on the day of its first publication (day 0).

Every function takes its inputs explicitly and has no PATSTAT access: the notebook queries PATSTAT,
these functions turn the query results into ingredients. Unit of analysis: the DOCDB family (`unit_id`).
"""
from __future__ import annotations

import gzip
import hashlib
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

CORE_CPC = ("B60L53/", "B60L55/", "H02J3/322", "Y02T90/12", "Y02T90/167", "Y04S10/126", "Y04S30/")


# --------------------------------------------------------------------------------------------- inputs
def sha256_file(path: Path, uncompressed: bool = False) -> str:
    """SHA-256 of a file; with uncompressed=True a gzip file is hashed on its uncompressed bytes (Step 3 convention)."""
    path = Path(path)
    with path.open("rb") as f:
        is_gz = f.read(2) == b"\x1f\x8b"
    opener = gzip.open if (uncompressed and is_gz) else open
    h = hashlib.sha256()
    with opener(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------------------------- day 0
def day0_applications(appln_pub: pd.DataFrame, first_pub: pd.Series) -> set:
    """appln_id of the applications already published on the family's first publication date.

    appln_pub: appln_id, unit_id, earliest_publn_date (datetime); first_pub: unit_id -> first publication date.
    An application not yet published on day 0 is invisible to an outsider, even if it was already filed.
    """
    d = appln_pub.dropna(subset=["earliest_publn_date"])
    ok = d.earliest_publn_date <= d.unit_id.map(first_pub)
    return set(d.loc[ok, "appln_id"].astype("int64"))


def keep_day0(df: pd.DataFrame, day0: set) -> pd.DataFrame:
    """Rows of applications published on day 0, without the appln_id column (one row per family-level fact)."""
    return df[df.appln_id.astype("int64").isin(day0)].drop(columns="appln_id").drop_duplicates()


# --------------------------------------------------------------------------------------------- codes
def clean_cpc(c: pd.DataFrame) -> pd.DataFrame:
    """Valid CPC/IPC symbols with main group, subclass and section; indexing codes (groups >= 2000) dropped."""
    c = c.dropna(subset=["cpc"]).copy()
    c["cpc"] = c.cpc.astype(str).str.replace(" ", "", regex=False).str.strip()
    c = c[c.cpc.str.match(r"^[A-H]\d{2}[A-Z]\d+/\d+")]
    c["group"] = c.cpc.str.split("/").str[0]
    c = c[pd.to_numeric(c.group.str[4:], errors="coerce") < 2000]
    c["subclass"] = c.cpc.str[:4]
    c["section"] = c.cpc.str[0]
    return c.drop_duplicates()


def map_legacy_ipc(ipc: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """The legacy IPC group B60L11 (EV charging before IPC 2019) becomes B60L53/00, so one technology has one name."""
    ipc = ipc.copy()
    legacy = ipc.group.eq("B60L11")
    ipc.loc[legacy, ["cpc", "group"]] = ["B60L53/00", "B60L53"]
    return ipc.drop_duplicates(["unit_id", "cpc"]), legacy


def core_families(cpc_raw: pd.DataFrame, ipc: pd.DataFrame) -> set:
    """Families with at least one core EV-charging code (CPC, or the mapped IPC fallback)."""
    raw = cpc_raw.dropna(subset=["cpc"]).assign(cpc=lambda d: d.cpc.astype(str).str.replace(" ", "", regex=False))
    return set(raw.loc[raw.cpc.str.startswith(CORE_CPC), "unit_id"]) | set(ipc.loc[ipc.group.eq("B60L53"), "unit_id"])


# --------------------------------------------------------------------------------------------- literature set
def team_features(people: pd.DataFrame, index: pd.Index) -> pd.DataFrame:
    """Inventors, applicants and academic applicant, from the day-0 applications only."""
    out = pd.DataFrame(index=index)
    out["n_inventors"] = people[pd.to_numeric(people.invt_seq_nr, errors="coerce") > 0].groupby("unit_id").person_id.nunique()
    app = people[pd.to_numeric(people.applt_seq_nr, errors="coerce") > 0]
    out["n_applicants"] = app.groupby("unit_id").person_id.nunique()
    out["academic"] = (app.psn_sector.fillna("").str.upper().str.contains("UNIVERSITY|GOV NON-PROFIT")
                       .groupby(app.unit_id).any().astype(int))
    return out.fillna(0)


def family_size(members: pd.DataFrame, keep: pd.Series) -> pd.DataFrame:
    """Offices (WO excluded) and PCT among the applications selected by `keep` (boolean, aligned with members)."""
    m = members[keep].assign(appln_auth=lambda d: d.appln_auth.fillna("").astype(str).str.strip().str.upper())
    return pd.DataFrame({"family_size": m[~m.appln_auth.isin(["WO", ""])].groupby("unit_id").appln_auth.nunique(),
                         "pct": m.appln_auth.eq("WO").groupby(m.unit_id).any().astype(int)})


def backward_features(publications: pd.DataFrame, backward: pd.DataFrame, cited_cpc: pd.DataFrame,
                      first_pub: pd.Series, index: pd.Index) -> pd.DataFrame:
    """Backward patent / non-patent citations and originality, printed on the publications of day 0 (oppositions excluded)."""
    pubs0 = publications[publications.publn_date <= publications.unit_id.map(first_pub)]
    b = backward.merge(pubs0[["pat_publn_id", "unit_id"]], on="pat_publn_id")
    b = b[b.citn_origin.fillna("").astype(str).str.upper().ne("OPP")]
    cited = pd.to_numeric(b.cited_pat_publn_id, errors="coerce").fillna(0)
    pat = b[cited > 0].assign(cited_pat_publn_id=cited[cited > 0].astype("int64"))
    npl_id = b.cited_npl_publn_id.astype(str).str.strip()
    npl = b[b.cited_npl_publn_id.notna() & ~npl_id.isin(["0", "", "nan", "None"])]
    out = pd.DataFrame(index=index)
    out["backward_pat"] = pat.groupby("unit_id").cited_pat_publn_id.nunique()
    out["backward_npl"] = npl.groupby("unit_id").cited_npl_publn_id.nunique()
    cp = clean_cpc(cited_cpc.rename(columns={"cited_pat_publn_id": "pid"}))[["pid", "subclass"]].drop_duplicates()
    cp["weight"] = 1 / cp.groupby("pid").subclass.transform("size")
    lk = pat[["unit_id", "cited_pat_publn_id"]].drop_duplicates().merge(cp.rename(columns={"pid": "cited_pat_publn_id"}),
                                                                       on="cited_pat_publn_id")
    n_cited = lk.groupby("unit_id").cited_pat_publn_id.nunique()
    shares = lk.groupby(["unit_id", "subclass"]).weight.sum().div(n_cited, level="unit_id")
    orig = 1 - (shares ** 2).groupby(level="unit_id").sum()
    out["originality"] = orig.where(n_cited.reindex(orig.index) >= 2)          # Trajtenberg et al. (1997)
    out[["backward_pat", "backward_npl"]] = out[["backward_pat", "backward_npl"]].fillna(0)
    return out


def cpc_features(cpc: pd.DataFrame, first_publn_year: pd.Series, index: pd.Index,
                 hot_window: int = 3, hot_min_recent: int = 3, history_from: int = 2005) -> pd.DataFrame:
    """Breadth, recombination novelty, and momentum / maturity of the family's CPC subgroups.

    History is ordered by first publication: a family only sees families published in earlier years.
    """
    pub = first_publn_year.dropna().astype(int)
    c = cpc.merge(pub.rename("first_publn_year"), left_on="unit_id", right_index=True)
    out = pd.DataFrame(index=index)
    out["n_groups"] = c.groupby("unit_id").group.nunique()
    out["n_subclasses"] = c.groupby("unit_id").subclass.nunique()
    out[["n_groups", "n_subclasses"]] = out[["n_groups", "n_subclasses"]].fillna(0)
    # recombination: a pair of main groups never published together before this family's publication year
    g = c.drop_duplicates(["unit_id", "group"]).sort_values("group")
    rows = []
    for uid, grp in g.groupby("unit_id"):
        items = list(zip(grp.group, grp.section))
        rows += [(uid, a[0], b[0], a[1] != b[1]) for a, b in combinations(items, 2)]
    pairs = pd.DataFrame(rows, columns=["unit_id", "a", "b", "far"])
    pairs["year"] = pairs.unit_id.map(pub)
    pairs["first_year"] = pairs.groupby(["a", "b"]).year.transform("min")
    new = pairs[pairs.year == pairs.first_year]
    out["new_pair"] = index.isin(new.unit_id).astype(float)
    out["new_pair_far"] = index.isin(new[new.far].unit_id).astype(float)
    # momentum and maturity of CPC subgroups, from families published in the years before
    s = c.drop_duplicates(["unit_id", "cpc"])
    years = range(int(s.first_publn_year.min()) - 2 * hot_window, int(s.first_publn_year.max()) + 1)
    counts = s.groupby(["first_publn_year", "cpc"]).unit_id.nunique().unstack(fill_value=0).reindex(years, fill_value=0)
    sector_n = pub.value_counts().reindex(years, fill_value=0)
    recent = counts.rolling(hot_window, min_periods=1).sum().shift(1)
    past = counts.rolling(hot_window, min_periods=1).sum().shift(hot_window + 1)
    cum = counts.cumsum().shift(1)
    s_recent = sector_n.rolling(hot_window, min_periods=1).sum().shift(1)
    s_past = sector_n.rolling(hot_window, min_periods=1).sum().shift(hot_window + 1)
    rel = np.log((recent + 1) / (past + 1)).sub(np.log((s_recent + 1) / (s_past + 1)), axis=0).where(recent >= hot_min_recent)
    long = lambda t, name: (t.rename_axis("first_publn_year").reset_index()
                            .melt(id_vars="first_publn_year", var_name="cpc", value_name=name))
    fs = s.merge(long(rel, "rel").merge(long(cum, "cum"), on=["first_publn_year", "cpc"]),
                 on=["first_publn_year", "cpc"], how="left")
    out["hot_momentum"] = fs.groupby("unit_id").rel.max().fillna(0)
    out["group_maturity"] = np.log1p(fs.groupby("unit_id").cum.min())
    early = first_publn_year.reindex(index)
    out.loc[early.lt(history_from) | early.isna(), ["new_pair", "new_pair_far", "hot_momentum", "group_maturity"]] = np.nan
    out["early_wave"] = out.hot_momentum.clip(lower=0) / (1 + out.group_maturity)
    return out


# --------------------------------------------------------------------------------------------- drift control
def prior_year_percentile(values: pd.Series, years: pd.Series) -> pd.Series:
    """Percentile of each value within the distribution of the PREVIOUS publication year.

    A family published in year p is compared with the families published in p-1, which are all known on its day 0
    (a percentile within its own year would use families published later in the same year). The first year has no
    reference and stays missing.
    """
    v, y = values.astype(float), years.reindex(values.index)
    out = pd.Series(np.nan, index=values.index)
    for p in sorted(y.dropna().unique()):
        ref = np.sort(v[(y == p - 1) & v.notna()].to_numpy())
        rows = (y == p) & v.notna()
        if len(ref) and rows.any():
            out[rows] = np.searchsorted(ref, v[rows].to_numpy(), side="right") / len(ref)
    return out


# --------------------------------------------------------------------------------------------- text
def day0_text(df: pd.DataFrame, col: str, lg: str, appln_unit: pd.DataFrame) -> pd.Series:
    """One text per family from its day-0 applications: English if one exists on day 0, else the longest original."""
    d = df.merge(appln_unit[["appln_id", "unit_id"]], on="appln_id").dropna(subset=[col])
    d = d[d[col].astype(str).str.strip().str.len() > 0]
    d = d.assign(en=d[lg].astype(str).str.lower().eq("en"), n=d[col].astype(str).str.len())
    return d.sort_values(["en", "n"]).drop_duplicates("unit_id", keep="last").set_index("unit_id")[col].astype(str)


def text_key(text: str, model: str, revision: str) -> str:
    """Cache key of one embedding: text content, model name and pinned model revision."""
    return hashlib.sha1(f"{model}\x00{revision}\x00{text}".encode("utf-8")).hexdigest()


def embed(texts: pd.Series, model: str, revision: str, cache_file: Path, encoder=None) -> np.ndarray:
    """Normalised sentence embeddings, cached by (text, model, revision): a stale vector can never be served.

    encoder: a callable list[str] -> np.ndarray, created lazily (default: SentenceTransformer at the pinned revision).
    """
    store = {}
    if Path(cache_file).is_file():
        z = np.load(cache_file, allow_pickle=False)
        store = dict(zip(z["keys"].tolist(), z["vecs"]))
    keys = texts.map(lambda t: text_key(t, model, revision))
    todo = texts[~keys.isin(list(store))].drop_duplicates()
    if len(todo):
        if encoder is None:
            from sentence_transformers import SentenceTransformer
            st = SentenceTransformer(model, revision=revision, device="cpu")
            encoder = lambda batch: st.encode(batch, batch_size=64, normalize_embeddings=True, convert_to_numpy=True,
                                              show_progress_bar=False).astype(np.float32)
        for i in range(0, len(todo), 5000):
            part = todo.iloc[i:i + 5000]
            store.update(zip(part.map(lambda t: text_key(t, model, revision)), encoder(part.tolist())))
            print(f"embeddings {min(i + 5000, len(todo)):,}/{len(todo):,} new texts", flush=True)
        np.savez(cache_file, keys=np.array(list(store)), vecs=np.vstack(list(store.values())))
    return np.vstack([store[k] for k in keys])


def text_novelty(E: np.ndarray, pub_year: np.ndarray, usable: np.ndarray, prior_years: int = 5, topk: int = 5) -> np.ndarray:
    """1 - mean cosine similarity to the topk closest families published in the prior_years BEFORE (Kelly et al., 2021)."""
    novelty = np.full(len(E), np.nan)
    ok = np.isfinite(pub_year) & usable
    for p in np.unique(pub_year[ok]):
        rows = np.where(ok & (pub_year == p))[0]
        prior = np.where(ok & (pub_year >= p - prior_years) & (pub_year < p))[0]
        if len(prior) < topk * 10:
            continue
        Ep = E[prior].T
        for j in range(0, len(rows), 1000):
            r = rows[j:j + 1000]
            novelty[r] = 1 - np.partition(E[r] @ Ep, -topk, axis=1)[:, -topk:].mean(axis=1)
    return novelty


def language(text: pd.Series) -> pd.Series:
    """English / German / non-Latin, from function words and script (diagnostic only)."""
    low = text.str.lower()
    en = low.str.count(r"\b(?:the|and|of|a|is|to|for|with)\b")
    de = low.str.count(r"\b(?:der|die|das|und|mit|eine?|für|zur|zum|von)\b")
    nonlatin = text.apply(lambda x: sum(ord(c) > 0x2FF for c in x) / max(len(x), 1))
    return pd.Series(np.select([nonlatin > 0.3, de > en], ["non-Latin", "German"], "English"), index=text.index)


def applicant_features(links: pd.DataFrame, first_publn_year: pd.Series, fwd_norm: pd.Series,
                       index: pd.Index, horizon: int = 3) -> pd.DataFrame:
    """Applicant experience, momentum and past impact, as known in the year of the family's first publication."""
    lk = links[["unit_id", "applicant"]].drop_duplicates().copy()
    lk["p"] = lk.unit_id.map(first_publn_year)
    lk = lk.dropna(subset=["p"]).astype({"p": "int64"})
    years = range(int(lk.p.min()) - 8, int(lk.p.max()) + 1)
    cnt = lk.groupby(["p", "applicant"]).unit_id.nunique().unstack(fill_value=0).reindex(years, fill_value=0)
    prior = cnt.cumsum().shift(1).fillna(0)
    growth = np.log((cnt.rolling(3, min_periods=1).sum().shift(1).fillna(0) + 1) /
                    (cnt.rolling(3, min_periods=1).sum().shift(4).fillna(0) + 1))
    c = lk.assign(norm=lk.unit_id.map(fwd_norm)).dropna(subset=["norm"]).assign(t=lambda d: d.p + horizon)
    s = c.groupby(["t", "applicant"]).norm.sum().unstack(fill_value=0).reindex(index=years, columns=cnt.columns, fill_value=0)
    n = c.groupby(["t", "applicant"]).norm.size().unstack(fill_value=0).reindex(index=years, columns=cnt.columns, fill_value=0)
    cs, cn = s.cumsum().shift(1).fillna(0).to_numpy(), n.cumsum().shift(1).fillna(0).to_numpy()   # windows closed before p
    ri, ci = (lk.p - years.start).to_numpy(), cnt.columns.get_indexer(lk.applicant)
    lk["prior"], lk["growth"] = prior.to_numpy()[ri, ci], growth.to_numpy()[ri, ci]
    lk["impact"] = np.where(cn[ri, ci] >= 3, cs[ri, ci] / np.maximum(cn[ri, ci], 1), np.nan)
    g = lk.groupby("unit_id")
    return pd.DataFrame({"app_experience": np.log1p(g.prior.max()), "app_growth": g.growth.max(),
                         "app_past_impact": g.impact.max()}).reindex(index)
