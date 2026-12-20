#!/usr/bin/env python3
"""
InteraStack phase 2, Finding 5: shared-document leakage.

Standalone and deterministic. Reproduces every number in the Finding 5 section
of REPORT.md and redraws fig5_document_leakage.png.

    python3 analysis_v8_document_leakage.py path/to/interastack.db

Writes v8_finding5.json and fig5_document_leakage.png beside itself.

Why this exists
---------------
Findings 1-4 evaluated the compound -> target task with cross-validation
grouped by compound, so no compound appears in both train and test. That is
the standard cold-start split, and for the hand-curated layer it is enough.

It stops being enough once a single source document supplies labels for many
compounds. Compounds from one screening panel can then sit on both sides of
the split: same experiment, same protocol, same concentration. The model can
learn to recognise the panel instead of the pharmacology.

`interactions.document_id` lets us group by source document instead, and the
random-grouping control rules out the obvious confound (document grouping
leaves fewer groups, and fewer groups can depress a CV score on its own).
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

SEED = 20261218
HERE = Path(__file__).resolve().parent

# Decision 2 (DB_NOTES, 2026-12-14): PXR and VDR are hub nodes that re-encode
# evidence already present on other targets, so they are excluded from the
# modelled set to avoid counting the same finding twice.
EXCLUDED_TARGETS = {"PXR", "VDR"}
POS = {"inhibits", "induces", "substrate_of", "agonist"}
NEG = {"no_significant_effect"}


def load(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        df = pd.read_sql(
            """SELECT i.compound_id, c.name, c.tier, t.symbol AS target,
                      i.relationship, i.evidence_strength, i.document_id,
                      i.potency_pchembl
               FROM interactions i
               JOIN compounds c USING(compound_id)
               JOIN targets   t USING(target_id)""",
            con,
        )
    finally:
        con.close()
    return df[~df.target.isin(EXCLUDED_TARGETS)].copy()


def build_cells(df):
    """Collapse edges to (compound, target) cells and classify each."""
    cell = (
        df.groupby(["compound_id", "name", "tier", "target"])
        .agg(
            rel=("relationship", lambda s: set(s)),
            docs=("document_id", lambda s: tuple(sorted({x for x in s if isinstance(x, str)}))),
        )
        .reset_index()
    )
    cell["cls"] = cell.rel.apply(
        lambda s: "pos" if s & POS else ("neg" if s & NEG else "unc")
    )
    return cell


def featurise(cell, targets):
    """One row per hard-labelled cell.

    Features: the compound's label on every *other* target (one-hot over
    known-positive / known-negative / unknown), its tier, its log degree,
    and the identity of the target being predicted.
    """
    d = cell[cell.cls.isin(["pos", "neg"])].assign(y=lambda x: (x.cls != "neg").astype(int))
    tier = dict(zip(cell.compound_id, cell.tier))
    degree = cell.groupby("compound_id").size().to_dict()
    known = {(r.compound_id, r.target): r.y for r in d.itertuples()}

    def row(cid, tgt):
        v = []
        for t2 in targets:
            if t2 == tgt:
                continue  # never show the model the answer
            yy = known.get((cid, t2), np.nan)
            v += [1.0 if yy == 1 else 0.0, 1.0 if yy == 0 else 0.0]
        v += [1.0 * (tier.get(cid) == k) for k in (1, 2, 3)]
        v += [np.log1p(degree.get(cid, 0))]
        v += [1.0 * (tgt == t2) for t2 in targets]
        return v

    X = np.array([row(r.compound_id, r.target) for r in d.itertuples()])
    return d, X, d.y.values.astype(int)


def document_groups(d):
    """Union-find: compounds sharing any source document land in one group."""
    parent = {}

    def find(a):
        while parent.get(a, a) != a:
            a = parent[a]
        return a

    doc2comp = {}
    for r in d.itertuples():
        for doc in r.docs:
            doc2comp.setdefault(doc, []).append(r.compound_id)
    for comps in doc2comp.values():
        for c in comps[1:]:
            ra, rb = find(comps[0]), find(c)
            if ra != rb:
                parent[ra] = rb
    groups = np.array([f"B{find(c)}" for c in d.compound_id.values])
    spans = pd.Series({k: len(set(v)) for k, v in doc2comp.items()})
    return groups, spans


def cv_auroc(X, y, groups):
    k = min(5, len(np.unique(groups)))
    oof = np.full(len(y), np.nan)
    for tr, te in GroupKFold(k).split(X, y, groups=groups):
        if len(np.unique(y[tr])) < 2:
            continue
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000))
        m.fit(X[tr], y[tr])
        oof[te] = m.predict_proba(X[te])[:, 1]
    ok = ~np.isnan(oof)
    return roc_auc_score(y[ok], oof[ok]) if len(np.unique(y[ok])) > 1 else np.nan


def score(df, label, targets=None, quiet=False):
    """targets=None uses the condition's own targets -- what you would actually
    model, and what ties the hand-curated row to Finding 1's 0.767. Passing a
    fixed list scores every condition in one feature space instead."""
    targets = targets or sorted(df.target.unique())
    cell = build_cells(df)
    d, X, y = featurise(cell, targets)
    if len(y) < 30 or len(np.unique(y)) < 2:
        return None
    comp = d.compound_id.values
    docg, spans = document_groups(d)
    ac, ad = cv_auroc(X, y, comp), cv_auroc(X, y, docg)
    if quiet:
        return dict(label=label, n_targets=len(targets), cells=int(len(y)), pos=int(y.sum()),
                    neg=int((y == 0).sum()), comp=float(ac), doc=float(ad), gap=float(ad - ac),
                    max_span=int(spans.max()), multi_compound_docs=int((spans > 1).sum()))
    print(
        f"  {label:30s} targets {len(targets):2d} cells {len(y):4d} "
        f"pos {int(y.sum()):3d} neg {int((y==0).sum()):3d} | "
        f"comp-grp {ac:.3f}  doc-grp {ad:.3f}  gap {ad-ac:+.3f} | "
        f"docs spanning >1 compound: {(spans>1).sum()}, max span {spans.max()}"
    )
    return dict(label=label, n_targets=len(targets), cells=int(len(y)), pos=int(y.sum()),
                neg=int((y == 0).sum()), comp=float(ac), doc=float(ad), gap=float(ad - ac),
                max_span=int(spans.max()), multi_compound_docs=int((spans > 1).sum()))


def control(df, targets, draws=200):
    """Is the drop just the lower group count?

    Document grouping collapses 67 compound groups into 33. Merging compounds
    at random into the same 33 groups isolates that effect from the shared-
    source effect.
    """
    cell = build_cells(df)
    d, X, y = featurise(cell, targets)
    comp = d.compound_id.values
    docg, _ = document_groups(d)
    n_comp, n_doc = len(np.unique(comp)), len(np.unique(docg))
    ac, ad = cv_auroc(X, y, comp), cv_auroc(X, y, docg)

    rng = np.random.default_rng(SEED)
    uniq = np.unique(comp)
    rand = []
    for _ in range(draws):
        assign = dict(zip(uniq, rng.integers(0, n_doc, size=len(uniq))))
        rand.append(cv_auroc(X, y, np.array([f"R{assign[c]}" for c in comp])))
    rand = np.array([r for r in rand if not np.isnan(r)])
    pct = float((rand <= ad).mean() * 100)
    print(f"\n  groups: compound {n_comp}  document {n_doc}")
    print(f"    compound-grouped AUROC : {ac:.3f}")
    print(f"    document-grouped AUROC : {ad:.3f}")
    print(f"    random {n_doc}-group control : {rand.mean():.3f} "
          f"[{np.percentile(rand,2.5):.3f}, {np.percentile(rand,97.5):.3f}] over {len(rand)} draws")
    print(f"    document-grouped sits at percentile {pct:.0f} of the control distribution")
    return dict(compound=float(ac), document=float(ad), random_mean=float(rand.mean()),
                random_lo=float(np.percentile(rand, 2.5)), random_hi=float(np.percentile(rand, 97.5)),
                n_comp_groups=int(n_comp), n_doc_groups=int(n_doc), pct=pct, draws=int(len(rand)))


def figure(iso, ctl, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9,
                         "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "savefig.dpi": 400, "savefig.bbox": "tight", "pdf.fonttype": 42})
    FOCAL, MUTED, GREY = "#B5451B", "#6B8CAE", "#6B6B6B"

    # Methods: fig5_document_leakage.png
    # 1. Same compound-to-target task and model throughout; PXR/VDR re-encodings excluded.
    # 2. Panel a: three datasets, each scored twice. Compound-grouped = no compound in both
    #    train and test. Document-grouped = compounds sharing a source document forced into one fold.
    # 3. Panel b: control for the fact that document-grouping leaves fewer groups (67 -> 33).
    #    Compounds were merged at random into the same number of groups, 200 draws.
    # 4. All values are 5-fold cross-validated AUROC on curated negatives; uncertain cells excluded.
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
    ax = axes[0]
    labs = ["hand-curated\nonly (~v6)", "all v8\n(+ ChEMBL)", "v8 minus the\nSERT panel"]
    comp = [d["comp"] for d in iso]
    doc = [d["doc"] for d in iso]
    x, w = np.arange(3), 0.36
    ax.bar(x - w / 2, comp, w, color=MUTED, label="grouped by compound")
    ax.bar(x + w / 2, doc, w, color=FOCAL, label="grouped by document")
    for i, (c, dd) in enumerate(zip(comp, doc)):
        ax.text(x[i] - w / 2, c + 0.015, f"{c:.3f}", ha="center", fontsize=7)
        ax.text(x[i] + w / 2, dd + 0.015, f"{dd:.3f}", ha="center", fontsize=7)
    ax.annotate("", xy=(x[1] + w / 2, doc[1] + 0.06), xytext=(x[1] - w / 2, comp[1] + 0.06),
                arrowprops=dict(arrowstyle="<->", color=GREY, lw=1))
    ax.text(x[1], comp[1] + 0.11, f"{doc[1]-comp[1]:+.3f}", ha="center", fontsize=8, color=GREY)
    ax.axhline(0.5, ls=":", lw=1, color=GREY)
    ax.text(-0.48, 0.455, "chance", fontsize=7, color=GREY, ha="left")
    ax.set_xticks(x); ax.set_xticklabels(labs)
    ax.set_ylabel("AUROC"); ax.set_ylim(0, 1.30)
    ax.legend(loc="upper center", ncol=2, fontsize=7, columnspacing=1.0,
              handlelength=1.4, frameon=False)
    ax.set_title("One screening panel costs 0.21 AUROC", loc="left")
    ax.text(-0.18, 1.02, "a", transform=ax.transAxes, fontsize=10, fontweight="bold")

    ax = axes[1]
    ax.axvspan(ctl["random_lo"], ctl["random_hi"], color=MUTED, alpha=.25, linewidth=0,
               label=f"random {ctl['n_doc_groups']}-group control ({ctl['draws']} draws)")
    ax.axvline(ctl["random_mean"], color=MUTED, lw=2)
    ax.axvline(ctl["compound"], color=GREY, lw=1.4, ls="--")
    ax.axvline(ctl["document"], color=FOCAL, lw=2.4)
    ax.text(ctl["document"] + 0.006, 0.70, f"grouped by\ndocument\n{ctl['document']:.3f}",
            fontsize=7.5, color=FOCAL)
    ax.text(ctl["compound"] - 0.006, 0.70, f"grouped by\ncompound\n{ctl['compound']:.3f}",
            fontsize=7.5, color=GREY, ha="right")
    ax.set_xlim(0.56, 0.90); ax.set_ylim(0, 1.05); ax.set_yticks([])
    ax.set_xlabel("AUROC")
    ax.set_title("Not a group-count artifact", loc="left")
    ax.legend(loc="upper left", fontsize=7, frameon=False)
    ax.text(-0.06, 1.02, "b", transform=ax.transAxes, fontsize=10, fontweight="bold")

    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    print(f"\n  wrote {out.name}")


PANEL = "CHEMBL5291721"
FLOOR = 6.0  # decision 4: ingest at pChEMBL >= 5, analyse at >= 6


def apply_floor(df, floor):
    """Decision 4's analysis floor, applied for the first time.

    The floor applies only to typed-ACTIVE ChEMBL edges. A tested-inactive edge keeps its
    negative label at any floor: inactivity at a high concentration is the finding, not a
    weak measurement of activity. Hand-curated edges are never filtered -- the floor is a
    statement about assay potency, and a clinical observation has no pChEMBL.
    """
    if floor is None:
        return df
    weak = (df.evidence_strength.eq("chembl_bioactivity")
            & df.relationship.isin(["inhibits", "agonist"])
            & df.potency_pchembl.notna() & (df.potency_pchembl < floor))
    return df[~weak]


def floor_sensitivity(base, targets):
    """Report both sides of the threshold, as decision 4 said to and never did."""
    print("\n  potency-floor sensitivity (decision 4)")
    print(f"    {'floor':>7} {'panel':>6} | {'cells':>5} {'pos':>4} {'neg':>4} | "
          f"{'by compound':>12} {'by document':>12}")
    rows = []
    for floor in (None, FLOOR):
        for panel in ("in", "out"):
            df = apply_floor(base, floor)
            if panel == "out":
                df = df[~df.document_id.eq(PANEL)]
            r = score(df, "", quiet=True)
            if r is None:
                continue
            r.update(floor=floor, panel=panel)
            rows.append(r)
            print(f"    {str(floor or 'none'):>7} {panel:>6} | {r['cells']:5d} {r['pos']:4d} "
                  f"{r['neg']:4d} | {r['comp']:12.3f} {r['doc']:12.3f}")
    return rows


def describe_panel(df):
    """Say what the largest multi-compound document actually is."""
    p = df[df.document_id.eq(PANEL)]
    tg = sorted(p.target.unique())
    print(f"  the big document, {PANEL}:")
    print(f"    {len(p)} edges over {p.compound_id.nunique()} compounds, "
          f"target(s): {', '.join(tg)}")
    print(f"    relationships: {dict(p.relationship.value_counts())}")
    for t in tg:
        srcs = df[df.target.eq(t)].document_id.nunique()
        print(f"    {t}: {srcs} distinct source document(s) in the whole database")
    print()


def main():
    db = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "interastack.db"
    if not db.exists():
        sys.exit(f"database not found: {db}")
    base = load(db)
    targets = sorted(base.target.unique())
    print(f"=== InteraStack Finding 5 — shared-document leakage ===")
    print(f"  database: {db}")
    print(f"  targets modelled ({len(targets)}): {', '.join(targets)}\n")

    describe_panel(base)

    hand = base[base.evidence_strength != "chembl_bioactivity"]
    nopanel = base[~base.document_id.eq(PANEL)]

    print("  each condition on its own targets (what you would actually model):")
    iso = [
        score(hand, "hand-curated only (~v6)"),
        score(base, "all v8 (hand + ChEMBL)"),
        score(nopanel, "v8 minus the big panel"),
    ]
    print("\n  the same three in one fixed 10-target feature space (control for")
    print("  the fact that the ChEMBL sweep also added two entirely new targets):")
    fixed = [
        score(hand, "hand-curated only", targets),
        score(base, "all v8", targets),
        score(nopanel, "v8 minus the big panel", targets),
    ]
    ctl = control(base, targets)
    floors = floor_sensitivity(base, targets)

    out = {"isolation": iso, "fixed_feature_space": fixed, "control": ctl,
           "floor_sensitivity": floors, "seed": SEED}
    (HERE / "v8_finding5.json").write_text(json.dumps(out, indent=1))
    figure(iso, ctl, HERE / "fig5_document_leakage.png")
    print("  wrote v8_finding5.json")


if __name__ == "__main__":
    main()
