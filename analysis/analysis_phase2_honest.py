#!/usr/bin/env python3
"""
InteraStack: Findings 1-4 re-run with honest features, and the data projection.

    python3 analysis_phase2_honest.py path/to/interastack.db

Writes honest_results.json and fig9_honest.png beside itself.

Why
---
Appendix C found that `make_featurizer` in `analysis_phase2.py` builds its lookup of
"this compound's labels on other targets" from ALL cells, once, outside the CV loop.
Under compound- or document-grouping every one of a held-out compound's cells is in the
test fold, so those features carry the labels being predicted. Findings 1-4 were left in
place with a correction banner. This re-runs them properly.

Which findings are actually affected, and why
---------------------------------------------
Finding 1 (circularity)  PARTLY. The pair-task result is definitional -- the score IS the
    label -- and no feature masking changes it. The *recast* compound->target number
    quoted alongside it came from the leaky featurizer and is recomputed here.
Finding 2 (popularity)   NOT AFFECTED, and this is worth stating rather than assuming.
    Its label is SUPP.AI co-mention, which is a different variable from the mechanistic
    target profile used as features. Holding out a compound does not hold out its target
    profile, and using that profile at prediction time is the project's whole premise.
    Its popularity features already recompute degree inside each split. Left as reported.
Finding 3 (negatives)    AFFECTED in both arms. Recomputed; the gap is what matters.
Finding 4 (learning curve) AFFECTED. Recomputed, and switched to document-grouping,
    which Finding 5 established as the honest split.

The projection
--------------
Appendix D found the hand-curated layer's 95% interval contains chance. The question a
reviewer asks next is how much more labelled data would move its lower bound off 0.5.
A curve fit cannot answer that: Finding 4 already showed the asymptote is not identifiable.

So this makes the weaker, stateable claim instead. The interval half-width shrinks roughly
as 1/sqrt(number of independent source documents). Measuring the half-width at several
dataset sizes gives the constant; holding the point estimate fixed then says how many
documents are needed for lower = point - halfwidth(n) to clear 0.5. That projection is
only as good as its assumption, so it is reported across a range of point estimates
rather than at one.
"""
import itertools, json, sqlite3, sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
SEED = 20261220
EXCLUDED_TARGETS = {"PXR", "VDR"}
PANEL = "CHEMBL5291721"
POS = {"inhibits", "induces", "substrate_of", "agonist"}
NEG = {"no_significant_effect"}
N_BOOT = 1000


# ------------------------------------------------------------------ data

def load(db, drop_panel=True):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        ix = pd.read_sql(
            """SELECT i.compound_id, c.name AS compound, c.tier, t.symbol AS target,
                      i.relationship, i.evidence_strength, i.document_id
               FROM interactions i JOIN compounds c USING(compound_id)
               JOIN targets t USING(target_id)""", con)
    finally:
        con.close()
    ix = ix[~ix.target.isin(EXCLUDED_TARGETS)]
    return ix[~ix.document_id.eq(PANEL)].copy() if drop_panel else ix.copy()


def to_cells(ix):
    c = (ix.groupby(["compound_id", "tier", "target"])
           .agg(rel=("relationship", lambda s: set(s)),
                docs=("document_id", lambda s: tuple(sorted({x for x in s if isinstance(x, str)}))))
           .reset_index())
    c["y"] = c.rel.apply(lambda s: 1 if s & POS else (0 if s & NEG else np.nan))
    return c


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


# ------------------------------------------------- honest feature machinery

def build_X(rows, source_rows, targets, allowed):
    """Features for `rows`, from `source_rows` whose compound is in `allowed`."""
    known = {(r.compound_id, r.target): int(r.y)
             for r in source_rows.itertuples() if r.compound_id in allowed}
    deg = {}
    for (cid, _) in known:
        deg[cid] = deg.get(cid, 0) + 1
    tier = dict(zip(rows.compound_id, rows.tier))
    X = []
    for r in rows.itertuples():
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


def oof_honest(rows, targets, groups):
    """Out-of-fold predictions; features rebuilt per fold from training compounds only."""
    y = rows.y.values.astype(int)
    pred = np.full(len(y), np.nan)
    k = min(5, len(np.unique(groups)))
    if k < 2:
        return pred
    for tr, te in GroupKFold(k).split(np.zeros(len(y)), y, groups=groups):
        if len(np.unique(y[tr])) < 2:
            continue
        allowed = set(rows.compound_id.values[tr])
        X = build_X(rows, rows, targets, allowed)
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000))
        m.fit(X[tr], y[tr])
        pred[te] = m.predict_proba(X[te])[:, 1]
    return pred


def auc_of(y, pred):
    ok = ~np.isnan(pred)
    return roc_auc_score(y[ok], pred[ok]) if len(np.unique(y[ok])) > 1 else np.nan


def boot_ci(y, pred, groups, rng, n=N_BOOT):
    uniq = np.unique(groups)
    idx_of = {g: np.where(groups == g)[0] for g in uniq}
    vals = []
    for _ in range(n):
        pick = rng.choice(uniq, size=len(uniq), replace=True)
        idx = np.concatenate([idx_of[g] for g in pick])
        yy, pp = y[idx], pred[idx]
        ok = ~np.isnan(pp)
        if len(np.unique(yy[ok])) > 1:
            vals.append(roc_auc_score(yy[ok], pp[ok]))
    v = np.array(vals)
    return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)), v


# ------------------------------------------------------------- findings

def finding1(ix):
    prof = {c: set(g.target) for c, g in ix.groupby("compound")}
    comps = sorted(prof)
    n_shared = np.array([len(prof[a] & prof[b]) for a, b in itertools.combinations(comps, 2)])
    label = (n_shared > 0).astype(int)
    auc = roc_auc_score(label, n_shared)
    print(f"  pair task, score = shared-target count : AUROC {auc:.4f}  "
          f"({len(label)} pairs)  <- definitional, unchanged by feature masking")
    return float(auc)


def finding3(cells, targets, rng):
    """Curated vs sampled negatives, both arms on honest features."""
    hard = cells.dropna(subset=["y"])
    pos = hard[hard.y == 1]
    cur = hard[hard.y == 0]
    observed = {(r.compound_id, r.target) for r in cells.itertuples()}
    all_comp = sorted(cells.compound_id.unique())

    def ev(neg_rows):
        d = pd.concat([pos, neg_rows], ignore_index=True)
        return auc_of(d.y.values.astype(int), oof_honest(d, targets, d.compound_id.values))

    a_cur = ev(cur)
    unobs = [(c, t) for c in all_comp for t in targets if (c, t) not in observed]
    tier = dict(zip(cells.compound_id, cells.tier))
    draws = []
    for _ in range(150):
        pick = rng.choice(len(unobs), size=len(cur), replace=False)
        neg = pd.DataFrame([{"compound_id": unobs[i][0], "tier": tier[unobs[i][0]],
                             "target": unobs[i][1], "rel": set(), "docs": (), "y": 0.0}
                            for i in pick])
        draws.append(ev(neg))
    draws = np.array([d for d in draws if not np.isnan(d)])
    print(f"  curated negatives  AUROC {a_cur:.3f}   ({len(pos)} pos / {len(cur)} neg)")
    print(f"  sampled negatives  AUROC {draws.mean():.3f} "
          f"[{np.percentile(draws,2.5):.3f}, {np.percentile(draws,97.5):.3f}]  ({len(draws)} draws)")
    print(f"  optimism gap       {draws.mean()-a_cur:+.3f}; "
          f"{(draws>=a_cur).mean():.0%} of draws at or above curated")
    return dict(curated=float(a_cur), sampled_mean=float(draws.mean()),
                sampled_lo=float(np.percentile(draws, 2.5)),
                sampled_hi=float(np.percentile(draws, 97.5)),
                gap=float(draws.mean() - a_cur),
                frac_above=float((draws >= a_cur).mean()), n_draws=int(len(draws)))


def finding4(cells, targets, rng, n_sub=25):
    """Learning curve on honest features, document-grouped, with bootstrap lower bounds."""
    hard = cells.dropna(subset=["y"]).reset_index(drop=True)
    ucomp = np.array(sorted(hard.compound_id.unique()))
    rows = []
    print(f"  {'compounds':>10} {'groups':>7} {'cells':>6} | {'AUROC':>7} {'95% CI':>18} "
          f"{'half-width':>11}")
    for frac in (0.3, 0.45, 0.6, 0.75, 0.9, 1.0):
        k = max(8, int(round(frac * len(ucomp))))
        pts, los, his, ngs = [], [], [], []
        reps = 1 if k >= len(ucomp) else n_sub
        for _ in range(reps):
            sel = set(ucomp if k >= len(ucomp) else
                      rng.choice(ucomp, size=k, replace=False).tolist())
            sub = hard[hard.compound_id.isin(sel)].reset_index(drop=True)
            if len(sub) < 25 or sub.y.nunique() < 2:
                continue
            g = doc_groups(sub)
            if len(np.unique(g)) < 5:
                continue
            p = oof_honest(sub, targets, g)
            a = auc_of(sub.y.values.astype(int), p)
            if np.isnan(a):
                continue
            lo, hi, _ = boot_ci(sub.y.values.astype(int), p, g,
                                np.random.default_rng(SEED + k), n=400)
            pts.append(a); los.append(lo); his.append(hi); ngs.append(len(np.unique(g)))
        if not pts:
            continue
        row = dict(n_compounds=int(k), n_groups=float(np.mean(ngs)),
                   n_cells=int(len(sub)), auc=float(np.mean(pts)),
                   lo=float(np.mean(los)), hi=float(np.mean(his)),
                   half=float((np.mean(his) - np.mean(los)) / 2))
        rows.append(row)
        print(f"  {k:10d} {row['n_groups']:7.1f} {row['n_cells']:6d} | {row['auc']:7.3f} "
              f"[{row['lo']:.3f}, {row['hi']:.3f}] {row['half']:11.3f}")
    return rows


def projection(curve):
    """How many source documents for the lower bound to clear 0.5?

    Fit halfwidth = c / sqrt(n_groups) -- one parameter, from the measured curve -- then
    solve point - c/sqrt(n) = 0.5 for n, at several assumed point estimates. The
    assumption that the point estimate holds as data grows is the weak link, and is
    why a range is given rather than a number.
    """
    g = np.array([r["n_groups"] for r in curve])
    h = np.array([r["half"] for r in curve])
    c = float(np.sum(h * (1 / np.sqrt(g))) / np.sum(1 / g))      # least squares through origin
    resid = h - c / np.sqrt(g)
    print(f"\n  half-width ~ c / sqrt(groups),  c = {c:.3f}   "
          f"(residual sd {resid.std():.4f} over {len(g)} points)")
    now = curve[-1]
    out = dict(c=c, resid_sd=float(resid.std()), current_groups=float(now["n_groups"]),
               current_auc=float(now["auc"]), current_lo=float(now["lo"]), needed={})
    print(f"\n  {'if the point estimate settles at':>34} | {'groups needed':>14} "
          f"{'vs now':>8}")
    for p in (0.58, 0.60, 0.62, 0.65, 0.70):
        if p <= 0.5:
            continue
        n_need = (c / (p - 0.5)) ** 2
        out["needed"][str(p)] = float(n_need)
        print(f"  {p:34.2f} | {n_need:14.0f} {n_need/now['n_groups']:7.1f}x")
    return out


# ------------------------------------------------------------------ figure

def figure(F3, curve, proj, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FixedFormatter

    plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9,
                         "legend.fontsize": 7.5, "xtick.labelsize": 8.5,
                         "ytick.labelsize": 8.5, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 400,
                         "savefig.bbox": "tight", "pdf.fonttype": 42})
    FOCAL, MUTED, GREY = "#B5451B", "#6B8CAE", "#6B6B6B"

    # Methods: fig9_honest.png
    # 1. All panels use honest features: the featurizer is rebuilt inside every CV fold
    #    from training compounds only, so a held-out compound's labels never reach its own
    #    feature vector. Document-grouped CV; SERT screening panel excluded.
    # 2. Panel a: the learning curve. Points are the mean over 25 compound subsamples at
    #    each size; the band is the mean bootstrap 95% interval, resampling source
    #    documents. The dotted line is chance.
    # 3. Panel b: the measured interval half-width against the number of independent
    #    source documents, with the one-parameter fit c/sqrt(n) used for the projection.
    # 4. Panel c: documents needed for the lower bound to clear chance, from that fit,
    #    against the point estimate it is assumed to settle at. That assumption is the
    #    weak link, which is why a range is drawn rather than one number.
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.8))

    ax = axes[0]
    g = [r["n_groups"] for r in curve]
    a = [r["auc"] for r in curve]
    lo = [r["lo"] for r in curve]
    hi = [r["hi"] for r in curve]
    ax.fill_between(g, lo, hi, color=MUTED, alpha=.22, linewidth=0)
    ax.plot(g, a, "o-", color=MUTED, ms=5, lw=1.7, label="AUROC")
    ax.plot(g, lo, "-", color=FOCAL, lw=1.8, label="lower bound")
    ax.axhline(0.5, ls=":", lw=1.2, color=GREY)
    ax.plot([g[-1]], [lo[-1]], "o", color=FOCAL, ms=6, zorder=4)
    ax.annotate(f"first clears chance\nhere: {lo[-1]:.3f}", xy=(g[-1], lo[-1]),
                xytext=(g[-1] - 16, 0.30), fontsize=7.5, color=FOCAL,
                arrowprops=dict(arrowstyle="->", color=FOCAL, lw=1))
    ax.text(16, 0.452, "chance", fontsize=8, color=GREY)
    ax.set_xlabel("independent source documents"); ax.set_ylabel("AUROC")
    ax.set_ylim(0.24, 0.88)
    ax.legend(loc="upper left", fontsize=7.5)
    ax.set_title("The curve is still climbing", loc="left")
    ax.text(-0.26, 1.03, "a", transform=ax.transAxes, fontsize=10, fontweight="bold")

    ax = axes[1]
    h = [r["half"] for r in curve]
    xs = np.linspace(min(g) * 0.88, max(g) * 1.12, 100)
    ax.plot(xs, proj["c"] / np.sqrt(xs), "-", color=GREY, lw=1.5,
            label=f"c/\u221an,  c = {proj['c']:.2f}")
    ax.plot(g, h, "o", color=FOCAL, ms=6)
    ax.set_xlabel("independent source documents"); ax.set_ylabel("interval half-width")
    ax.set_ylim(0, max(h) * 1.28)
    ax.legend(loc="upper right", fontsize=7.5)
    ax.set_title("Width shrinks as 1/\u221an", loc="left")
    ax.text(-0.30, 1.03, "b", transform=ax.transAxes, fontsize=10, fontweight="bold")

    ax = axes[2]
    pts = sorted(float(k) for k in proj["needed"])
    need = [proj["needed"][str(p)] for p in pts]
    ax.plot(pts, need, "o-", color=FOCAL, ms=5, lw=1.7)
    ax.axhline(proj["current_groups"], ls="--", lw=1.3, color=GREY)
    ax.text(pts[-1] - 0.001, proj["current_groups"] * 1.12,
            f"have {proj['current_groups']:.0f}", fontsize=8, color=GREY, ha="right")
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator([20, 30, 50, 70, 100]))
    ax.yaxis.set_major_formatter(FixedFormatter(["20", "30", "50", "70", "100"]))
    ax.yaxis.set_minor_locator(FixedLocator([]))
    ax.set_ylim(15, 140)
    ax.set_xlabel("AUROC it settles at"); ax.set_ylabel("documents needed")
    ax.set_title("To clear chance", loc="left")
    ax.text(-0.32, 1.03, "c", transform=ax.transAxes, fontsize=10, fontweight="bold")

    fig.tight_layout(); fig.savefig(out); plt.close(fig)
    print(f"\n  wrote {out.name}")


def main():
    db = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "interastack.db"
    rng = np.random.default_rng(SEED)
    ix = load(db)
    cells = to_cells(ix)
    targets = sorted(ix.target.unique())
    hand_ix = ix[ix.evidence_strength != "chembl_bioactivity"]
    hand_cells = to_cells(hand_ix)
    hand_targets = sorted(hand_ix.target.unique())

    print("=== Findings 1-4 on honest features ===")
    print(f"  {db}\n  SERT panel excluded; features rebuilt per fold from training "
          f"compounds only\n")

    print("FINDING 1 - the pair task is circular")
    f1 = finding1(ix)
    print("\n  the recast compound -> target task, honest features:")
    out_recast = {}
    for name, cl, tg in (("hand-curated layer", hand_cells, hand_targets),
                         ("v9, panel excluded", cells, targets)):
        hard = cl.dropna(subset=["y"]).reset_index(drop=True)
        for gname, grp in (("compound", hard.compound_id.values),
                           ("document", doc_groups(hard))):
            p = oof_honest(hard, tg, grp)
            a = auc_of(hard.y.values.astype(int), p)
            out_recast[f"{name}/{gname}"] = float(a)
            print(f"    {name:22s} grouped by {gname:9s} {a:.3f}")

    print("\nFINDING 2 - not affected; see this script's docstring. Left as reported.")

    print("\nFINDING 3 - curated vs sampled negatives, honest features")
    f3 = finding3(cells, targets, rng)

    print("\nFINDING 4 - learning curve, honest features, document-grouped")
    curve = finding4(cells, targets, rng)

    print("\n=== projection ===")
    proj = projection(curve)

    res = dict(finding1_pair=f1, recast=out_recast, finding3=f3, curve=curve,
               projection=proj, seed=SEED)
    (HERE / "honest_results.json").write_text(json.dumps(res, indent=1))
    figure(f3, curve, proj, HERE / "fig9_honest.png")
    print("  wrote honest_results.json")
    return res


if __name__ == "__main__":
    main()
