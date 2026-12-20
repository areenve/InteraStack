#!/usr/bin/env python3
"""
InteraStack: does a GNN beat logistic regression on this database?

    python3 analysis_gnn.py path/to/interastack.db

Writes gnn_results.json and fig7_gnn.png beside itself.

PRE-REGISTRATION (written before the first run, and not edited afterwards)
--------------------------------------------------------------------------
Hypothesis: the GNN will NOT beat the logistic baseline under document-grouped
cross-validation. Finding 4 found the learning curve still climbing at the edge of the
dataset and the asymptote not identifiable, i.e. labelled data is the binding constraint.
Architecture is not the constraint, so changing the architecture should not help.

Comparison, fixed in advance:
  - task      compound -> target, identical to Findings 1-5
  - split     document-grouped 5-fold CV (Finding 5's honest split); compound-grouped
              reported alongside only for continuity with the earlier numbers
  - baseline  the same logistic regression, on the same folds, same labels
  - metric    AUROC over out-of-fold predictions, 10 seeds
  - decision  report the result whichever way it falls. No architecture search, no
              hyper-parameter tuning against the test folds, no reporting of the best
              seed. Hyper-parameters are set once below from the size of the data and
              are not revisited.

The experiment is deliberately bounded. With 67 labelled compounds, 10 targets and ~162
hard-labelled cells, any GNN with learned node embeddings is already over-parameterised.
The point is not to find out whether a bigger model wins; it is to measure whether the
graph structure carries signal that the tabular features miss, on an honest split.

THE DESIGN POINT THAT MATTERS
-----------------------------
A GNN trained on a graph that still contains the test cells' edges reads the answer off
its own input. This is the message-passing analogue of Finding 1's circularity, and it is
easy to do by accident, because the graph is usually built once outside the CV loop.

So every fold here rebuilds the graph from the training cells alone, and the node degree
feature is recomputed from that subgraph. Both variants are run and both are reported:

    masked   test cells' edges removed from the message-passing graph  (correct)
    leaky    test cells' edges left in                                 (the usual mistake)

The gap between them is a fourth leakage measurement, in a place the earlier four could
not reach.
"""
import json, sqlite3, sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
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

# set once, from the size of the data; not tuned
EMB_DIM, HID_DIM, EPOCHS, LR, WD, N_SEEDS, N_FOLDS = 16, 16, 300, 0.01, 1e-3, 10, 5
torch.set_num_threads(2)


# ---------------------------------------------------------------- data

def load(db_path, drop_panel=True):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        df = pd.read_sql(
            """SELECT i.compound_id, c.name, c.tier, t.symbol AS target,
                      i.relationship, i.document_id
               FROM interactions i
               JOIN compounds c USING(compound_id)
               JOIN targets   t USING(target_id)""", con)
    finally:
        con.close()
    df = df[~df.target.isin(EXCLUDED_TARGETS)]
    if drop_panel:                      # Finding 5: the SERT panel is one experiment
        df = df[~df.document_id.eq(PANEL)]
    return df.copy()


def cells(df):
    c = (df.groupby(["compound_id", "tier", "target"])
           .agg(rel=("relationship", lambda s: set(s)),
                docs=("document_id", lambda s: tuple(sorted({x for x in s if isinstance(x, str)}))))
           .reset_index())
    c["cls"] = c.rel.apply(lambda s: "pos" if s & POS else ("neg" if s & NEG else "unc"))
    return c[c.cls.isin(["pos", "neg"])].assign(y=lambda x: (x.cls != "neg").astype(int)).reset_index(drop=True)


def groupings(d):
    comp = d.compound_id.values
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
    return {"compound": comp, "document": np.array([f"B{find(c)}" for c in comp])}


# ------------------------------------------------------- tabular baseline

def tabular_features(d, compounds, targets, train_mask):
    """Same feature set as Findings 1-5, but every value computed from TRAINING cells only."""
    known = {(r.compound_id, r.target): r.y
             for r, m in zip(d.itertuples(), train_mask) if m}
    deg = {}
    for (cid, _), _ in known.items():
        deg[cid] = deg.get(cid, 0) + 1
    tier = dict(zip(d.compound_id, d.tier))
    X = []
    for r in d.itertuples():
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
    return np.asarray(X, dtype=float)


# ------------------------------------------------------------------ GNN

class RGCN(nn.Module):
    """Two relational graph-convolution layers over a bipartite compound-target graph.

    Two relations: 'acts on' and 'tested, no effect'. Keeping them apart matters -- a
    curated negative is evidence, and collapsing it into the same channel as a positive
    would throw away the thing Finding 3 showed to be valuable.
    """
    def __init__(self, n_nodes, n_side, emb=EMB_DIM, hid=HID_DIM):
        super().__init__()
        self.emb = nn.Embedding(n_nodes, emb)
        nn.init.normal_(self.emb.weight, std=0.1)
        d0 = emb + n_side
        self.l1 = nn.ModuleDict({k: nn.Linear(d0, hid, bias=(k == "self")) for k in ("self", "pos", "neg")})
        self.l2 = nn.ModuleDict({k: nn.Linear(hid, hid, bias=(k == "self")) for k in ("self", "pos", "neg")})
        self.dec = nn.Sequential(nn.Linear(3 * hid, hid), nn.ReLU(), nn.Linear(hid, 1))

    def forward(self, side, a_pos, a_neg, ci, ti):
        h = torch.cat([self.emb.weight, side], dim=1)
        h = torch.relu(self.l1["self"](h) + a_pos @ self.l1["pos"](h) + a_neg @ self.l1["neg"](h))
        h = torch.relu(self.l2["self"](h) + a_pos @ self.l2["pos"](h) + a_neg @ self.l2["neg"](h))
        hc, ht = h[ci], h[ti]
        return self.dec(torch.cat([hc, ht, hc * ht], dim=1)).squeeze(-1)


def norm_adj(pairs, n):
    """Symmetric bipartite adjacency, degree-normalised. Empty -> all-zero."""
    A = torch.zeros(n, n)
    for a, b in pairs:
        A[a, b] = 1.0
        A[b, a] = 1.0
    deg = A.sum(1, keepdim=True).clamp(min=1.0)
    return A / deg


def gnn_fold(d, node_of, n_nodes, side, train_mask, test_mask, seed, leaky):
    torch.manual_seed(seed)
    build = np.ones(len(d), bool) if leaky else train_mask     # <- the whole experiment
    pos = [(node_of[("c", r.compound_id)], node_of[("t", r.target)])
           for r, m in zip(d.itertuples(), build) if m and r.y == 1]
    neg = [(node_of[("c", r.compound_id)], node_of[("t", r.target)])
           for r, m in zip(d.itertuples(), build) if m and r.y == 0]
    a_pos, a_neg = norm_adj(pos, n_nodes), norm_adj(neg, n_nodes)

    sd = side.clone()
    degcol = torch.zeros(n_nodes)
    for a, b in pos + neg:
        degcol[a] += 1; degcol[b] += 1
    sd[:, -1] = torch.log1p(degcol)          # degree from the fold's graph, not the full one

    ci = torch.tensor([node_of[("c", r.compound_id)] for r in d.itertuples()])
    ti = torch.tensor([node_of[("t", r.target)] for r in d.itertuples()])
    y = torch.tensor(d.y.values, dtype=torch.float32)
    tr = torch.tensor(train_mask)

    m = RGCN(n_nodes, sd.shape[1])
    opt = torch.optim.Adam(m.parameters(), lr=LR, weight_decay=WD)
    lossf = nn.BCEWithLogitsLoss()
    m.train()
    for _ in range(EPOCHS):
        opt.zero_grad()
        out = m(sd, a_pos, a_neg, ci, ti)
        lossf(out[tr], y[tr]).backward()
        opt.step()
    m.eval()
    with torch.no_grad():
        return m(sd, a_pos, a_neg, ci, ti).numpy()[test_mask]


# ------------------------------------------------------------------ run

def experiment(d, targets, grouping, seed, leaky):
    comps = sorted(d.compound_id.unique())
    node_of = {("c", c): i for i, c in enumerate(comps)}
    node_of.update({("t", t): len(comps) + i for i, t in enumerate(targets)})
    n_nodes = len(comps) + len(targets)
    tier = dict(zip(d.compound_id, d.tier))
    side = torch.zeros(n_nodes, 5)
    for c in comps:
        side[node_of[("c", c)], min(int(tier.get(c, 3)), 3) - 1] = 1.0
    for t in targets:
        side[node_of[("t", t)], 3] = 1.0

    g = grouping
    oof_g, oof_l = np.full(len(d), np.nan), np.full(len(d), np.nan)
    k = min(N_FOLDS, len(np.unique(g)))
    for tr_i, te_i in GroupKFold(k).split(np.zeros(len(d)), d.y.values, groups=g):
        trm = np.zeros(len(d), bool); trm[tr_i] = True
        tem = np.zeros(len(d), bool); tem[te_i] = True
        if len(np.unique(d.y.values[tr_i])) < 2:
            continue
        oof_g[te_i] = gnn_fold(d, node_of, n_nodes, side, trm, tem, seed, leaky)
        Xb = tabular_features(d, comps, targets, trm)
        lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000))
        lr.fit(Xb[tr_i], d.y.values[tr_i])
        oof_l[te_i] = lr.predict_proba(Xb[te_i])[:, 1]
    y = d.y.values
    def auc(o):
        ok = ~np.isnan(o)
        return roc_auc_score(y[ok], o[ok]) if len(np.unique(y[ok])) > 1 else np.nan
    return auc(oof_g), auc(oof_l)


def main():
    db = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "interastack.db"
    df = load(db)
    d = cells(df)
    targets = sorted(df.target.unique())
    groups = groupings(d)
    print("=== InteraStack: bounded GNN experiment ===")
    print(f"  database {db}")
    print(f"  {len(d)} hard-labelled cells ({int(d.y.sum())} pos / {int((d.y==0).sum())} neg), "
          f"{d.compound_id.nunique()} compounds, {len(targets)} targets")
    print(f"  SERT screening panel excluded (Finding 5)")
    print(f"  model: 2-layer R-GCN, emb {EMB_DIM}, hidden {HID_DIM}, {EPOCHS} epochs, "
          f"{N_SEEDS} seeds; set once, not tuned\n")

    out = {}
    for gname in ("compound", "document"):
        for leaky in (False, True):
            gs, ls = [], []
            for s in range(N_SEEDS):
                a, b = experiment(d, targets, groups[gname], 1000 + s, leaky)
                gs.append(a); ls.append(b)
            gs, ls = np.array(gs), np.array(ls)
            key = f"{gname}/{'leaky' if leaky else 'masked'}"
            out[key] = dict(gnn_mean=float(gs.mean()), gnn_sd=float(gs.std()),
                            gnn_lo=float(np.percentile(gs, 2.5)), gnn_hi=float(np.percentile(gs, 97.5)),
                            logreg=float(ls.mean()), n_seeds=N_SEEDS)
            print(f"  {key:22s} GNN {gs.mean():.3f} (sd {gs.std():.3f}, "
                  f"[{gs.min():.3f}, {gs.max():.3f}])   logreg {ls.mean():.3f}   "
                  f"diff {gs.mean()-ls.mean():+.3f}")
    out["meta"] = dict(cells=int(len(d)), pos=int(d.y.sum()), neg=int((d.y == 0).sum()),
                       compounds=int(d.compound_id.nunique()), targets=len(targets),
                       emb=EMB_DIM, hid=HID_DIM, epochs=EPOCHS, seeds=N_SEEDS)
    (HERE / "gnn_results.json").write_text(json.dumps(out, indent=1))
    print("\n  wrote gnn_results.json")
    return out


if __name__ == "__main__":
    main()
