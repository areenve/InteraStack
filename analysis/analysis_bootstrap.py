#!/usr/bin/env python3
"""
InteraStack: confidence intervals for the corrected (honest-feature) estimates.

    python3 analysis_bootstrap.py path/to/interastack.db

Writes bootstrap_results.json and fig8_bootstrap.png beside itself.

Why this exists
---------------
Appendix C corrected every AUROC in this report downward, and left two point estimates
standing without intervals: 0.600 for the hand-curated layer and 0.666 with the v9 ChEMBL
evidence added, both document-grouped on honest features. On that pair Finding 5's verdict
was downgraded to "not resolved" -- which, without an interval, is an assertion rather than
a measurement. This script measures it.

Two designs, because they answer different questions.

MARGINAL. Bootstrap over document-groups within one condition, recomputing AUROC on the
resampled groups' out-of-fold predictions. Gives an interval for each headline number.
Groups, not cells, are the resampling unit: cells of one compound are not independent, and
cells sharing a source document are not either (Finding 5).

PAIRED. "Did the ChEMBL evidence improve prediction?" cannot be answered by comparing two
marginal intervals, because the two conditions differ in which cells exist, which targets
are covered and how many. So the paired design holds the evaluation fixed and varies only
what the model is allowed to learn from:

    evaluation cells   the hand-curated hard-labelled cells, in both conditions
    labels             from hand-curated evidence, in both conditions
    folds              identical, document-grouped on that cell set
    condition A        features built from hand-curated training cells only
    condition B        features built from hand-curated + ChEMBL training cells

Every bootstrap replicate resamples groups once and scores both conditions on the same
resampled cells, so the difference is paired and its interval is the quantity of interest.
A difference interval containing zero means "not resolved" is the correct verdict; one
excluding zero would settle it.
"""
import json, sqlite3, sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
EXCLUDED_TARGETS = {"PXR", "VDR"}
PANEL = "CHEMBL5291721"
POS = {"inhibits", "induces", "substrate_of", "agonist"}
NEG = {"no_significant_effect"}
N_BOOT, SEED, N_FOLDS = 2000, 20261218, 5


def load(db):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        df = pd.read_sql(
            """SELECT i.compound_id, c.tier, t.symbol AS target, i.relationship,
                      i.evidence_strength, i.document_id
               FROM interactions i JOIN compounds c USING(compound_id)
               JOIN targets t USING(target_id)""", con)
    finally:
        con.close()
    df = df[~df.target.isin(EXCLUDED_TARGETS)]
    return df[~df.document_id.eq(PANEL)].copy()          # Finding 5


def to_cells(df):
    c = (df.groupby(["compound_id", "tier", "target"])
           .agg(rel=("relationship", lambda s: set(s)),
                docs=("document_id", lambda s: tuple(sorted({x for x in s if isinstance(x, str)}))))
           .reset_index())
    c["cls"] = c.rel.apply(lambda s: "pos" if s & POS else ("neg" if s & NEG else "unc"))
    return (c[c.cls.isin(["pos", "neg"])]
            .assign(y=lambda x: (x.cls != "neg").astype(int)).reset_index(drop=True))


def doc_groups(d):
    parent = {}
    def find(a):
        while parent.get(a, a) != a:
            a = parent[a]
        return a
    doc2c = {}
    for r in d.itertuples():
        for doc in r.docs:
            doc2c.setdefault(doc, []).append(r.compound_id)
    for cs in doc2c.values():
        for c in cs[1:]:
            ra, rb = find(cs[0]), find(c)
            if ra != rb:
                parent[ra] = rb
    return np.array([f"B{find(c)}" for c in d.compound_id.values])


def features(eval_d, know_d, targets, allowed_compounds):
    """Features for every row of eval_d, from know_d rows whose compound is allowed.

    `allowed_compounds` is the fold's training compounds. Nothing about a held-out
    compound enters its own feature vector -- the flaw Appendix C found.
    """
    known = {(r.compound_id, r.target): r.y
             for r in know_d.itertuples() if r.compound_id in allowed_compounds}
    deg = {}
    for (cid, _) in known:
        deg[cid] = deg.get(cid, 0) + 1
    tier = dict(zip(eval_d.compound_id, eval_d.tier))
    X = []
    for r in eval_d.itertuples():
        v = []
        for t2 in targets:
            if t2 == r.target:
                continue
            yy = known.get((r.compound_id, t2))
            v += [1.0 if yy == 1 else 0.0, 1.0 if yy == 0 else 0.0]
        v += [1.0 * (tier.get(r.compound_id) == k) for k in (1, 2, 3)]
        v += [np.log1p(deg.get(r.compound_id, 0))]
        v += [1.0 * (r.target == t2) for t2 in targets]
        X.append(v)
    return np.asarray(X, float)


def oof(eval_d, know_d, targets, groups):
    """Out-of-fold predictions for eval_d, learning from know_d."""
    y = eval_d.y.values
    pred = np.full(len(y), np.nan)
    k = min(N_FOLDS, len(np.unique(groups)))
    for tr, te in GroupKFold(k).split(np.zeros(len(y)), y, groups=groups):
        if len(np.unique(y[tr])) < 2:
            continue
        allowed = set(eval_d.compound_id.values[tr])
        X = features(eval_d, know_d, targets, allowed)
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000))
        m.fit(X[tr], y[tr])
        pred[te] = m.predict_proba(X[te])[:, 1]
    return pred


def boot(y, preds, groups, rng, n=N_BOOT):
    """Resample groups; return the AUROC distribution for each prediction vector."""
    uniq = np.unique(groups)
    idx_of = {g: np.where(groups == g)[0] for g in uniq}
    outs = [[] for _ in preds]
    for _ in range(n):
        pick = rng.choice(uniq, size=len(uniq), replace=True)
        idx = np.concatenate([idx_of[g] for g in pick])
        yy = y[idx]
        if len(np.unique(yy)) < 2:
            continue
        for j, p in enumerate(preds):
            pj = p[idx]
            ok = ~np.isnan(pj)
            outs[j].append(roc_auc_score(yy[ok], pj[ok]) if len(np.unique(yy[ok])) > 1 else np.nan)
    return [np.array([v for v in o if not np.isnan(v)]) for o in outs]


def ci(a):
    return float(np.mean(a)), float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))


def main():
    db = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "interastack.db"
    full = load(db)
    hand = full[full.evidence_strength != "chembl_bioactivity"]
    rng = np.random.default_rng(SEED)
    out = {}

    print("=== bootstrap intervals on honest features ===")
    print(f"  {N_BOOT} replicates, resampling document-groups, document-grouped CV\n")

    print("  MARGINAL -- each condition on its own cells and targets")
    for name, df in (("hand-curated layer", hand), ("v9, SERT panel excluded", full)):
        d = to_cells(df)
        tg = sorted(df.target.unique())
        g = doc_groups(d)
        p = oof(d, d, tg, g)
        (dist,) = boot(d.y.values, [p], g, np.random.default_rng(SEED))
        m, lo, hi = ci(dist)
        ok = ~np.isnan(p)
        point = roc_auc_score(d.y.values[ok], p[ok])
        out[name] = dict(point=float(point), mean=m, lo=lo, hi=hi,
                         cells=int(len(d)), groups=int(len(np.unique(g))),
                         targets=len(tg), pos=int(d.y.sum()), neg=int((d.y == 0).sum()))
        print(f"    {name:26s} {point:.3f}  95% CI [{lo:.3f}, {hi:.3f}]   "
              f"({len(d)} cells, {len(np.unique(g))} groups)")

    print("\n  PAIRED -- same evaluation cells, same folds; only the evidence differs")
    d = to_cells(hand)                       # evaluation set: hand-curated cells
    tg = sorted(full.target.unique())        # one feature space for both conditions
    g = doc_groups(d)
    know_hand = d
    know_both = to_cells(full)
    p_a = oof(d, know_hand, tg, g)
    p_b = oof(d, know_both, tg, g)
    da, db_ = boot(d.y.values, [p_a, p_b], g, np.random.default_rng(SEED + 1))
    n = min(len(da), len(db_))
    diff = db_[:n] - da[:n]
    for lbl, dist, p in (("A  hand-curated evidence only", da, p_a),
                         ("B  + ChEMBL evidence", db_, p_b)):
        ok = ~np.isnan(p)
        m, lo, hi = ci(dist)
        print(f"    {lbl:32s} {roc_auc_score(d.y.values[ok], p[ok]):.3f}  "
              f"95% CI [{lo:.3f}, {hi:.3f}]")
    dm, dlo, dhi = ci(diff)
    frac = float((diff > 0).mean())
    print(f"\n    difference (B - A)              {dm:+.3f}  95% CI [{dlo:+.3f}, {dhi:+.3f}]")
    print(f"    replicates where B > A          {frac:.1%}")
    verdict = ("NOT RESOLVED -- the interval contains zero"
               if dlo <= 0 <= dhi else
               "RESOLVED -- the interval excludes zero")
    print(f"    verdict: {verdict}")
    out["paired"] = dict(
        eval_cells=int(len(d)), groups=int(len(np.unique(g))),
        a_point=float(roc_auc_score(d.y.values[~np.isnan(p_a)], p_a[~np.isnan(p_a)])),
        b_point=float(roc_auc_score(d.y.values[~np.isnan(p_b)], p_b[~np.isnan(p_b)])),
        a=dict(zip(("mean", "lo", "hi"), ci(da))), b=dict(zip(("mean", "lo", "hi"), ci(db_))),
        diff_mean=dm, diff_lo=dlo, diff_hi=dhi, frac_positive=frac,
        contains_zero=bool(dlo <= 0 <= dhi))
    out["meta"] = dict(n_boot=N_BOOT, seed=SEED, folds=N_FOLDS)
    (HERE / "bootstrap_results.json").write_text(json.dumps(out, indent=1))
    print("\n  wrote bootstrap_results.json")
    return out


if __name__ == "__main__":
    main()
