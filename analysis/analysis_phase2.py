#!/usr/bin/env python3
"""
InteraStack phase 2 - feasibility study.

Reproduces every number and all three figures in REPORT.md.

    python3 analysis_phase2.py [--db interastack.db] [--no-fetch]

--no-fetch skips the PubChem SMILES step and uses only the 18 tier-1 structures
already stored in the database. Descriptors are not used by the headline
experiments, so the three findings reproduce either way.

Requires: numpy, pandas, scikit-learn, matplotlib (+ rdkit and network access
to PubChem for the structure step).
"""

import argparse, itertools, json, sqlite3, time, urllib.request
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
SEED = 20261214
POS = {"inhibits", "induces", "substrate_of", "agonist"}
NEG = {"no_significant_effect"}
FOCAL, MUTED, GREY = "#B5451B", "#6B8CAE", "#6B6B6B"


def style():
    """Plain-matplotlib stand-in for the house figure style."""
    mpl.rcParams.update({
        "figure.dpi": 400, "savefig.dpi": 400, "savefig.bbox": "tight",
        "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9,
        "legend.fontsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlelocation": "left", "legend.frameon": False,
        "xtick.direction": "out", "ytick.direction": "out", "pdf.fonttype": 42,
    })


def panel_letter(ax, letter):
    ax.text(-0.18, 1.02, letter, transform=ax.transAxes,
            fontweight="bold", fontsize=10, va="bottom", ha="left")


# ----------------------------------------------------------------- data

def load(db):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    ix = pd.read_sql(
        """SELECT i.compound_id, c.name compound, c.tier, t.symbol target, i.relationship
           FROM interactions i JOIN compounds c USING(compound_id)
           JOIN targets t USING(target_id)""", con)
    cmp_ = pd.read_sql(
        "SELECT compound_id, name, tier, pubchem_cid, canonical_smiles FROM compounds", con)
    lit = pd.read_sql(
        """SELECT ca.compound_id a, cb.compound_id b FROM literature_interactions li
           JOIN compounds ca ON li.compound_a_id = ca.compound_id
           JOIN compounds cb ON li.compound_b_id = cb.compound_id""", con)
    return ix, cmp_, lit


def fetch_smiles(cmp_):
    """Resolve SMILES from PubChem for compounds that have a CID but no structure."""
    need = cmp_[cmp_.pubchem_cid.notna()
                & (cmp_.canonical_smiles.isna()
                   | (cmp_.canonical_smiles.astype(str).str.strip() == ""))]
    print(f"  fetching SMILES for {len(need)} compounds from PubChem ...")
    out = {}
    for r in need.itertuples():
        url = (f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{int(r.pubchem_cid)}"
               f"/property/SMILES,ConnectivitySMILES/JSON")
        try:
            with urllib.request.urlopen(url, timeout=25) as resp:
                p = json.load(resp)["PropertyTable"]["Properties"][0]
            out[r.compound_id] = p.get("SMILES") or p.get("ConnectivitySMILES")
        except Exception:
            out[r.compound_id] = None
        time.sleep(0.22)
    print(f"  resolved {sum(v is not None for v in out.values())}/{len(need)}")
    return out


def cell_labels(ix):
    cell = ix.groupby(["compound_id", "tier", "target"]).relationship.apply(set).reset_index()
    cell["y"] = cell.relationship.apply(lambda s: 1 if s & POS else (0 if s & NEG else np.nan))
    return cell


# ------------------------------------------------- finding 1: circularity

def finding1(ix):
    print("\n" + "=" * 70)
    print("FINDING 1 - the proposal's pair task is circular")
    print("=" * 70)
    prof = {c: set(g.target) for c, g in ix.groupby("compound")}
    comps = sorted(prof)
    rows = [(len(prof[a] & prof[b]),) for a, b in itertools.combinations(comps, 2)]
    n_shared = np.array([r[0] for r in rows])
    label = (n_shared > 0).astype(int)
    auc = roc_auc_score(label, n_shared)
    print(f"  pairs {len(label)}  positives {label.mean():.1%}")
    print(f"  AUROC(score = shared-target count) = {auc:.4f}   <- the feature IS the label")
    return auc


# -------------------------------- finding 3: negatives (also the base model)

def make_featurizer(cell, cmp_, targets):
    lk = {(r.compound_id, r.target): r.y for r in cell.dropna(subset=["y"]).itertuples()}
    tier = dict(zip(cmp_.compound_id, cmp_.tier))
    ndeg = cell.groupby("compound_id").size().to_dict()

    def feats(cid, tgt):
        v = []
        for t2 in targets:                      # profile on the OTHER targets only
            if t2 == tgt:
                continue
            y = lk.get((cid, t2), np.nan)
            v += [1.0 if y == 1 else 0.0, 1.0 if y == 0 else 0.0]
        v += [1.0 * (tier.get(cid) == k) for k in (1, 2, 3)]
        v += [np.log1p(ndeg.get(cid, 0))]
        v += [1.0 * (tgt == t2) for t2 in targets]
        return v
    return feats


def cv_auc(X, y, groups):
    oof = np.full(len(y), np.nan)
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups=groups):
        if len(np.unique(y[tr])) < 2:
            continue
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
        m.fit(X[tr], y[tr])
        oof[te] = m.predict_proba(X[te])[:, 1]
    ok = ~np.isnan(oof)
    return roc_auc_score(y[ok], oof[ok])


def finding3(cell, cmp_, targets, n_draws=300, rng=None):
    print("\n" + "=" * 70)
    print("FINDING 3 - curated negatives vs randomly sampled negatives")
    print("=" * 70)
    rng = rng or np.random.default_rng(SEED)
    feats = make_featurizer(cell, cmp_, targets)
    pos = cell[cell.y == 1]
    cur = cell[cell.y == 0]
    observed = {(r.compound_id, r.target) for r in cell.itertuples()}

    def ev(neg):
        d = pd.concat([pos[["compound_id", "target"]].assign(y=1),
                       neg[["compound_id", "target"]].assign(y=0)], ignore_index=True)
        X = np.array([feats(r.compound_id, r.target) for r in d.itertuples()])
        return cv_auc(X, d.y.values, d.compound_id.values)

    auc_cur = ev(cur)
    unobs = [(c, t) for c in cmp_.compound_id for t in targets if (c, t) not in observed]
    draws = np.array([
        ev(pd.DataFrame([unobs[i] for i in rng.choice(len(unobs), len(cur), replace=False)],
                        columns=["compound_id", "target"]))
        for _ in range(n_draws)])
    print(f"  positives {len(pos)}  curated negatives {len(cur)}  "
          f"uncertain excluded {int(cell.y.isna().sum())}")
    print(f"  (A) curated negatives : AUROC {auc_cur:.3f}")
    print(f"  (B) sampled negatives : AUROC {draws.mean():.3f} "
          f"[{np.percentile(draws, 2.5):.3f}, {np.percentile(draws, 97.5):.3f}]  ({n_draws} draws)")
    print(f"  >>> optimism gap {draws.mean() - auc_cur:+.3f}; "
          f"{(draws >= auc_cur).mean():.0%} of draws at or above curated")
    return auc_cur, draws


# -------------------------------- finding 2: mechanism vs popularity

def finding2(ix, cmp_, lit, n_cold_repeats=100):
    """Cold-start estimates swing widely with the fold assignment, so the cold regime is
    repeated over many independent compound partitions and reported as an interval.
    A single partition's number is one draw and must not be quoted alone."""
    print("\n" + "=" * 70)
    print("FINDING 2 - mechanism vs popularity, transductive and cold-start")
    print("=" * 70)
    ids = sorted(cmp_.compound_id)
    litset = {frozenset((r.a, r.b)) for r in lit.itertuples()}
    tprof = {c: set(g.target) for c, g in ix.groupby("compound_id")}
    dprof = {}
    for (c, t), g in ix.groupby(["compound_id", "target"]):
        s = set(g.relationship)
        dprof[(c, t)] = 1 if s & POS else (0 if s & NEG else 0.5)
    pairs = [(a, b) for a, b in itertools.combinations(ids, 2)]
    y = np.array([1 if frozenset(p) in litset else 0 for p in pairs])

    def mech(a, b):
        pa, pb = tprof.get(a, set()), tprof.get(b, set())
        sh, un = pa & pb, pa | pb
        conc = sum(1 for t in sh if dprof.get((a, t)) == dprof.get((b, t)))
        return [len(sh), conc, len(sh) - conc, len(sh) / len(un) if un else 0.0,
                len(pa), len(pb), 1.0 * (len(pa) > 0 and len(pb) > 0)]
    M = np.array([mech(a, b) for a, b in pairs])

    def score(splits):
        out = {k: [] for k in ("pop", "mech")}
        for tr, te in splits:
            if te.sum() < 20 or y[te].sum() < 3 or y[te].sum() == te.sum():
                continue
            deg = {}
            for i, (a, b) in enumerate(pairs):            # degree from TRAINING pairs only
                if tr[i] and y[i]:
                    deg[a] = deg.get(a, 0) + 1
                    deg[b] = deg.get(b, 0) + 1
            Pop = np.array([[np.log1p(deg.get(a, 0)), np.log1p(deg.get(b, 0)),
                             np.log1p(deg.get(a, 0) * deg.get(b, 0))] for a, b in pairs])
            for name, X in (("pop", Pop), ("mech", M)):
                if X[te].std(axis=0).max() == 0:          # degenerate: nothing to score
                    out[name].append(0.5)
                    continue
                m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000))
                m.fit(X[tr], y[tr])
                out[name].append(roc_auc_score(y[te], m.predict_proba(X[te])[:, 1]))
        return out

    # --- transductive: 10 independent random pair splits ---
    tsplits = []
    for rep in range(10):
        for tr_i, te_i in KFold(5, shuffle=True, random_state=rep).split(pairs):
            tr = np.zeros(len(pairs), bool); tr[tr_i] = True
            te = np.zeros(len(pairs), bool); te[te_i] = True
            tsplits.append((tr, te))
    t = score(tsplits)
    tp, tm = np.array(t["pop"]), np.array(t["mech"])

    # --- cold-start: n_cold_repeats independent compound partitions ---
    cfolds, cruns = [], []
    for rep in range(n_cold_repeats):
        r = np.random.default_rng(1000 + rep)             # independent, reproducible per repeat
        uq = np.array(ids.copy()); r.shuffle(uq)
        splits = []
        for f in np.array_split(uq, 5):
            h = set(f.tolist())
            splits.append((np.array([(a not in h) and (b not in h) for a, b in pairs]),
                           np.array([(a in h) and (b in h) for a, b in pairs])))
        got = score(splits)["mech"]
        if got:
            cfolds += got
            cruns.append(float(np.mean(got)))
    cf, cr = np.array(cfolds), np.array(cruns)

    print(f"  pairs {len(pairs)}  co-mentioned {y.sum()} ({y.mean():.1%})")
    print(f"  TRANSDUCTIVE  popularity {tp.mean():.3f} "
          f"[{np.percentile(tp, 2.5):.3f}, {np.percentile(tp, 97.5):.3f}]   "
          f"mechanism {tm.mean():.3f} [{np.percentile(tm, 2.5):.3f}, {np.percentile(tm, 97.5):.3f}]")
    print(f"  COLD-START    popularity 0.500*  mechanism {cf.mean():.3f} "
          f"(sd {cf.std():.3f} per fold, {len(cf)} folds / {len(cr)} partitions)")
    print(f"                per-partition mean spans "
          f"[{np.percentile(cr, 2.5):.3f}, {np.percentile(cr, 97.5):.3f}]; "
          f"{(cf <= 0.5).mean():.0%} of folds at or below chance")
    print("   * degenerate by construction: a held-out compound has training degree 0")
    print("   ** quote the interval, never one partition's number")
    return (dict(pop=float(tp.mean()), pop_lo=float(np.percentile(tp, 2.5)),
                 pop_hi=float(np.percentile(tp, 97.5)), mech=float(tm.mean()),
                 mech_lo=float(np.percentile(tm, 2.5)), mech_hi=float(np.percentile(tm, 97.5))),
            dict(pop=0.5, mech=float(cf.mean()), mech_sd=float(cf.std()),
                 run_lo=float(np.percentile(cr, 2.5)), run_hi=float(np.percentile(cr, 97.5)),
                 frac_below_chance=float((cf <= 0.5).mean())))


# -------------------------------- finding 4: learning curve

def finding4(cell, cmp_, targets, rng=None):
    print("\n" + "=" * 70)
    print("FINDING 4 - learning curve")
    print("=" * 70)
    rng = rng or np.random.default_rng(SEED)
    feats = make_featurizer(cell, cmp_, targets)
    hard = cell.dropna(subset=["y"]).copy()
    X = np.array([feats(r.compound_id, r.target) for r in hard.itertuples()])
    Y = hard.y.values.astype(int)
    G = hard.compound_id.values
    ucomp = np.array(sorted(set(G)))
    print(f"  labelled cells {len(Y)}  compounds {len(ucomp)}  "
          f"pos {Y.sum()} neg {(Y == 0).sum()}")
    curve = []
    for frac in (0.3, 0.45, 0.6, 0.75, 0.9, 1.0):
        k = max(6, int(round(frac * len(ucomp))))
        vals = []
        for _ in range(40):
            sel = set(rng.choice(ucomp, size=min(k, len(ucomp)), replace=False).tolist())
            m = np.array([g in sel for g in G])
            if m.sum() < 20 or len(set(Y[m])) < 2 or len(set(G[m])) < 5:
                continue
            try:
                vals.append(cv_auc(X[m], Y[m], G[m]))
            except ValueError:
                pass
        if vals:
            v = np.array(vals)
            curve.append(dict(n_compounds=k, auc=float(v.mean()),
                              lo=float(np.percentile(v, 10)), hi=float(np.percentile(v, 90))))
            print(f"  n={k:3d}  AUROC {v.mean():.3f} "
                  f"[{np.percentile(v, 10):.3f}, {np.percentile(v, 90):.3f}]")
    return curve


# ----------------------------------------------------------------- figures

def figures(auc_leak, auc_cur, draws, trans, cold, curve, outdir):
    style()

    # Methods: fig1_formulation.png
    # 1. Panel a left: all pairs of compounds carrying >=1 curated edge; score = number of
    #    shared targets, label = shares >=1 target (the proposal's own Step 3 rule).
    # 2. Panel a right: the same evidence re-cast as compound-to-target prediction,
    #    5-fold cross-validation grouped by compound, curated negatives only.
    # 3. Panel b: SUPP.AI co-mention prediction, logistic regression, 5 folds.
    # 4. Popularity features are co-mention degree recomputed inside each training split.
    # 5. In cold-start every held-out compound has degree 0, so that bar is hatched: a
    #    construction, not a measurement.
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.1))
    ax = axes[0]
    vals = [auc_leak, auc_cur]
    bars = ax.bar(["Pair task\n(as proposed)", "Compound-target\n(well-posed)"],
                  vals, color=[FOCAL, MUTED], width=.55)
    ax.axhline(0.5, ls=":", lw=1, color=GREY)
    ax.text(1.46, 0.52, "chance", fontsize=7, color=GREY, ha="right")
    for r, v in zip(bars, vals):
        ax.text(r.get_x() + r.get_width() / 2, v + 0.025, f"{v:.2f}", ha="center", fontsize=8)
    ax.set_ylim(0, 1.18); ax.set_ylabel("AUROC")
    ax.set_title("Formulation decides the score"); ax.margins(x=0.12)
    panel_letter(ax, "a")

    ax = axes[1]
    x = np.arange(2); w = 0.35
    perr = [[trans["pop"] - trans["pop_lo"]], [trans["pop_hi"] - trans["pop"]]]
    merr = np.array([[trans["mech"] - trans["mech_lo"], cold["mech"] - cold["run_lo"]],
                     [trans["mech_hi"] - trans["mech"], cold["run_hi"] - cold["mech"]]])
    ax.bar(x[0] - w / 2, trans["pop"], w, color=MUTED, label="popularity only",
           yerr=perr, capsize=2.5, error_kw=dict(lw=1, ecolor=GREY))
    ax.bar(x[1] - w / 2, cold["pop"], w, color="white", edgecolor=MUTED, hatch="///", linewidth=1.0)
    ax.bar(x + w / 2, [trans["mech"], cold["mech"]], w, color=FOCAL, label="mechanism only",
           yerr=merr, capsize=2.5, error_kw=dict(lw=1, ecolor=GREY))
    ax.axhline(0.5, ls=":", lw=1, color=GREY)
    ax.annotate("undefined: an unstudied\ncompound has no degree",
                xy=(x[1] - w / 2, 0.5), xytext=(x[1] - w / 2 - 0.10, 0.76),
                fontsize=7, color=GREY, ha="center",
                arrowprops=dict(arrowstyle="-", color=GREY, lw=.8))
    ax.set_xticks(x); ax.set_xticklabels(["Transductive", "Cold-start"])
    ax.set_ylabel("AUROC"); ax.set_ylim(0, 1.05)
    ax.set_title("Popularity dies on unseen compounds")
    ax.legend(loc="upper right", fontsize=7)
    panel_letter(ax, "b")
    fig.tight_layout(); fig.savefig(outdir / "fig1_formulation.png"); plt.close(fig)

    # Methods: fig2_negative_sampling.png
    # 1. Positives: curated (compound, target) cells with a documented effect.
    # 2. Curated negatives: cells recorded as no_significant_effect.
    # 3. Sampled negatives: equally many cells drawn at random from never-studied cells.
    # 4. Identical model and split each time; only the source of the negatives changes.
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    ax.hist(draws, bins=28, color=MUTED, edgecolor="white", linewidth=.5)
    ax.axvline(auc_cur, color=FOCAL, lw=2.2)
    top = ax.get_ylim()[1]
    ax.annotate(f"curated negatives\n{auc_cur:.3f}", xy=(auc_cur, top * .92),
                xytext=(auc_cur - 0.075, top * .80), fontsize=8, color=FOCAL, ha="center",
                arrowprops=dict(arrowstyle="-", color=FOCAL, lw=1))
    ax.annotate(f"random negatives\nmean {draws.mean():.3f}",
                xy=(draws.mean(), top * .55), xytext=(draws.mean() + 0.055, top * .62),
                fontsize=8, color=GREY, ha="center")
    ax.set_xlabel("AUROC, 5-fold cross-validation grouped by compound")
    ax.set_ylabel("draws")
    ax.set_title(f"Random negative sampling inflates AUROC by {draws.mean() - auc_cur:+.3f}")
    ax.margins(0.04)
    fig.tight_layout(); fig.savefig(outdir / "fig2_negative_sampling.png"); plt.close(fig)

    # Methods: fig3_learning_curve.png
    # 1. Compounds subsampled at six sizes from those carrying a hard label.
    # 2. At each size, 40 random subsets, each scored by 5-fold CV grouped by compound.
    # 3. Filled line is the mean across subsets; band spans the 10th to 90th percentile.
    # 4. The final point uses every labelled compound, so only one subset exists: drawn
    #    open, no band, not comparable to the points left of it.
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    n = np.array([c["n_compounds"] for c in curve], float)
    a = np.array([c["auc"] for c in curve])
    lo = np.array([c["lo"] for c in curve]); hi = np.array([c["hi"] for c in curve])
    ax.fill_between(n[:-1], lo[:-1], hi[:-1], color=MUTED, alpha=.25, linewidth=0)
    ax.plot(n[:-1], a[:-1], "o-", color=FOCAL, lw=1.8, ms=5)
    ax.plot(n[-2:], a[-2:], "--", color=FOCAL, lw=1.2)
    ax.plot(n[-1], a[-1], "o", mfc="white", mec=FOCAL, mew=1.6, ms=6)
    ax.annotate("one subset only\n(no variation to show)", xy=(n[-1], a[-1]),
                xytext=(n[-1] - 1.5, a[-1] - 0.20), fontsize=7, color=GREY, ha="center",
                arrowprops=dict(arrowstyle="-", color=GREY, lw=.8))
    ax.axhline(0.5, ls=":", lw=1, color=GREY)
    ax.text(n[0] + .5, 0.515, "chance", fontsize=7, color=GREY)
    ax.set_xlabel("labelled compounds in training set"); ax.set_ylabel("AUROC")
    ax.set_ylim(0.25, 1.0)
    ax.set_title("Accuracy climbs with n and has not clearly plateaued")
    ax.text(0.98, 0.04, "↑ higher = better", transform=ax.transAxes,
            fontsize=7, color=GREY, ha="right")
    ax.margins(0.04)
    fig.tight_layout(); fig.savefig(outdir / "fig3_learning_curve.png"); plt.close(fig)
    print(f"\n  figures written to {outdir}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(HERE / "interastack.db"))
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--outdir", default=str(HERE))
    args = ap.parse_args()
    outdir = Path(args.outdir); outdir.mkdir(parents=True, exist_ok=True)

    ix, cmp_, lit = load(args.db)
    targets = sorted(ix.target.unique())
    print(f"loaded {len(cmp_)} compounds, {len(ix)} edges, {len(targets)} targets")

    if not args.no_fetch:
        try:
            fetch_smiles(cmp_)   # structures are reported on but not used by the findings
        except Exception as e:
            print(f"  SMILES fetch skipped ({type(e).__name__})")

    cell = cell_labels(ix)
    # each finding gets its own independently seeded generator, so that adding, removing
    # or reordering a finding cannot shift the numbers reported by the others
    auc_leak = finding1(ix)
    trans, cold = finding2(ix, cmp_, lit)
    auc_cur, draws = finding3(cell, cmp_, targets, rng=np.random.default_rng(SEED + 3))
    curve = finding4(cell, cmp_, targets, rng=np.random.default_rng(SEED + 4))
    figures(auc_leak, auc_cur, draws, trans, cold, curve, outdir)

    # single source of truth for every number quoted in REPORT.md
    n_cell = cell_labels(ix)
    results = dict(
        n_compounds=int(len(cmp_)), n_edges=int(len(ix)), n_targets=len(targets),
        n_cells=int(n_cell.shape[0]),
        n_pos=int((n_cell.y == 1).sum()), n_neg=int((n_cell.y == 0).sum()),
        n_uncertain=int(n_cell.y.isna().sum()),
        auc_leak=float(auc_leak), auc_curated=float(auc_cur),
        draws_mean=float(draws.mean()), draws_lo=float(np.percentile(draws, 2.5)),
        draws_hi=float(np.percentile(draws, 97.5)), n_draws=int(len(draws)),
        gap=float(draws.mean() - auc_cur),
        frac_inflated=float((draws >= auc_cur).mean()),
        transductive=trans, coldstart=cold, curve=curve,
        n_labelled_compounds=int(n_cell.dropna(subset=["y"]).compound_id.nunique()),
        n_labelled_cells=int(len(n_cell.dropna(subset=["y"]))),
    )
    (outdir / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(f"  numbers written to {outdir / 'results.json'}")


if __name__ == "__main__":
    main()
