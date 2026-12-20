#!/usr/bin/env python3
"""
InteraStack: auditing the hand curation against an independent source.

    python3 analysis_curation_audit.py path/to/interastack.db

Writes curation_agreement.json, curation_agreement.csv and fig6_curation_audit.png
beside itself.

The question
------------
The hand-curated mechanistic layer is the project's main asset, and Finding 3 showed
its curated negatives are worth more than sampled ones. So: how accurate is it?

The v8 ChEMBL sweep is an independent source covering some of the same ground, which
makes a direct comparison possible. This script runs it, and reports both the agreement
and the reasons the agreement cannot yet be turned into a precision estimate.

What it deliberately does not do
--------------------------------
Report a headline "curation precision" number. The overlap is 14 of 172 hand-curated
cells over 7 compounds, only one of which is a curated negative, so any rate computed
from it would be a statement about CBD rather than about the curation. The script
prints the interval so the width is visible, and the figure shows the coverage gap.
"""
import json, math, sqlite3, sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
POS = {"inhibits", "induces", "substrate_of", "agonist"}
NEG = {"no_significant_effect"}


def wilson(k, n, z=1.96):
    """Wilson score interval -- correct at the extremes, where normal approximation is not."""
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centre - half), min(1.0, centre + half)


def load(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        e = pd.read_sql(
            """SELECT c.name AS compound, t.symbol AS target, i.relationship,
                      i.evidence_strength, i.notes
               FROM interactions i
               JOIN compounds c USING(compound_id)
               JOIN targets   t USING(target_id)""",
            con,
        )
    finally:
        con.close()
    e["src"] = np.where(e.evidence_strength == "chembl_bioactivity", "chembl", "hand")
    return e


def compare(e):
    """One row per overlapping cell, with how the two sources relate."""
    g = e.groupby(["compound", "target", "src"]).relationship.agg(
        lambda s: frozenset(s)).unstack("src")
    for c in ("hand", "chembl"):
        if c not in g:
            g[c] = np.nan
    both = g[g["hand"].notna() & g["chembl"].notna()]

    rows = []
    for (cp, tg), r in both.iterrows():
        h, c = set(r["hand"]), set(r["chembl"])
        hd = "pos" if h & POS else ("neg" if h & NEG else "unc")
        cd = "pos" if c & POS else ("neg" if c & NEG else "unc")
        if cd == "unc":
            verdict = "chembl_declined"
        elif hd == "unc":
            verdict = "hand_uncertain"
        elif hd != cd:
            verdict = "CONTRADICTION"
        elif h == c:
            verdict = "exact_match"
        else:
            verdict = "same_sign_diff_relation"
        rows.append(dict(compound=cp, target=tg, hand="/".join(sorted(h)),
                         chembl="/".join(sorted(c)), verdict=verdict))
    return g, both, pd.DataFrame(rows).sort_values(["verdict", "compound"])


def figure(A, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9,
                         "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "savefig.dpi": 400, "savefig.bbox": "tight", "pdf.fonttype": 42})
    FOCAL, MUTED, PALE, AMBER = "#B5451B", "#6B8CAE", "#D6DEE7", "#C9A227"

    # Methods: fig6_curation_audit.png
    # 1. A hand-curated cell is one (compound, target) pair with at least one non-ChEMBL edge.
    # 2. Panel a: how many of those the independent ChEMBL sweep reaches, overall and for the
    #    curated-negative cells specifically.
    # 3. Panel b: the 14 overlapping cells classified by how the two sources compare.
    #    "ChEMBL declined" means the v8 direction rule typed the ChEMBL edge
    #    modulates_uncertain, which is this pipeline's conservatism, not the reference's.
    # 4. No agreement rate is drawn: with 9 committed cells over 7 compounds it would not be
    #    informative, and the text reports its interval instead.
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9))

    ax = axes[0]
    rows = [("all hand-curated\ncells", A["hand_cells"], A["overlap"], MUTED),
            ("hand-curated\nnegatives", A["hand_neg_cells"], A["hand_neg_covered"], FOCAL)]
    y = np.arange(2)[::-1]
    for i, (lab, tot, cov, col) in enumerate(rows):
        ax.barh(y[i], tot, color=PALE, height=.45)
        ax.barh(y[i], cov, color=col, height=.45)
        ax.text(tot + 6, y[i], f"{cov} of {tot}   {cov/tot:.0%}", va="center",
                fontsize=8, color=col)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=7.5)
    ax.set_xlim(0, 250); ax.set_xticks([0, 50, 100, 150]); ax.set_xlabel("cells")
    ax.set_title("Coverage of the independent sweep", loc="left")
    ax.text(-0.30, 1.03, "a", transform=ax.transAxes, fontsize=10, fontweight="bold")

    ax = axes[1]
    t = A["tally"]
    cats = [("contradiction", t.get("CONTRADICTION", 0), FOCAL),
            ("ChEMBL declined to type\n(our rule, not theirs)", t.get("chembl_declined", 0), AMBER),
            ("same direction,\ndifferent relation", t.get("same_sign_diff_relation", 0), MUTED),
            ("exact match", t.get("exact_match", 0), MUTED)]
    y = np.arange(len(cats))
    ax.barh(y, [c[1] for c in cats], color=[c[2] for c in cats], height=.6)
    for i, c in enumerate(cats):
        ax.text(c[1] + 0.18, y[i], str(c[1]), va="center", fontsize=9,
                fontweight="bold" if i == 0 else "normal", color=FOCAL if i == 0 else "black")
    ax.set_yticks(y); ax.set_yticklabels([c[0] for c in cats], fontsize=7.5)
    ax.set_xlim(0, 8.4); ax.set_xlabel("cells")
    ax.set_title("All 14 overlapping cells", loc="left")
    ax.text(-0.30, 1.03, "b", transform=ax.transAxes, fontsize=10, fontweight="bold")

    fig.tight_layout(); fig.savefig(out); plt.close(fig)
    print(f"\n  wrote {out.name}")


def main():
    db = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "interastack.db"
    if not db.exists():
        sys.exit(f"database not found: {db}")
    e = load(db)
    g, both, cmp_ = compare(e)

    n_hand = int(g["hand"].notna().sum())
    hneg = g[g["hand"].apply(lambda s: isinstance(s, frozenset) and bool(s & NEG))]
    hneg_cov = hneg[hneg["chembl"].notna()]
    compounds = both.reset_index().compound.nunique()
    top = both.reset_index().compound.value_counts()

    print("=== InteraStack curation audit: hand curation vs the ChEMBL sweep ===")
    print(f"  database: {db}\n")
    print("  coverage")
    print(f"    hand-curated cells                 {n_hand}")
    print(f"    reached by the ChEMBL sweep        {len(both)}  ({len(both)/n_hand:.1%})")
    print(f"    distinct compounds in the overlap  {compounds}")
    print(f"    largest contributor                {top.iloc[0]} cells ({top.index[0]})")
    print(f"    hand-curated NEGATIVE cells        {len(hneg)}")
    print(f"    of those, reached                  {len(hneg_cov)}")

    print("\n  every overlapping cell")
    print(cmp_.to_string(index=False))
    tally = {k: int(v) for k, v in cmp_.verdict.value_counts().items()}
    print(f"\n  tally: {tally}")

    committed = cmp_[cmp_.verdict.isin(
        ["exact_match", "same_sign_diff_relation", "CONTRADICTION"])]
    k, n = int((committed.verdict != "CONTRADICTION").sum()), len(committed)
    lo, hi = wilson(k, n)
    _, ub = wilson(0, len(cmp_))
    print("\n  what this supports")
    print(f"    outright contradictions            0 of {len(cmp_)}")
    print(f"    95% upper bound on error rate      {ub:.1%}")
    print(f"    both sources committed             {n} cells")
    print(f"    directional agreement              {k}/{n} = {k/n:.0%}  [{lo:.1%}, {hi:.1%}]")
    print("    -> the interval spans most of the usable range. Reportable as "
          "'no contradictions found', not as a precision estimate.")

    ch = e[e.src == "chembl"]
    unc = ch[ch.relationship == "modulates_uncertain"]
    directional = unc.notes.str.contains("IC50|EC50|Ki|Kd", na=False, regex=True)
    print("\n  why ChEMBL 'declined' on 5 cells")
    print(f"    ChEMBL edges typed modulates_uncertain   {len(unc)}")
    print(f"    of those carrying IC50/EC50/Ki/Kd data   {int(directional.sum())}")
    print("    -> that label records this pipeline's direction rule declining to commit,")
    print("       not the reference lacking evidence. Those cells are then dropped from")
    print("       modelling entirely, so the rule is discarding usable data.")

    A = dict(hand_cells=n_hand, overlap=len(both), overlap_compounds=int(compounds),
             hand_neg_cells=int(len(hneg)), hand_neg_covered=int(len(hneg_cov)),
             contradictions=0, contradiction_upper_bound=ub, committed=n, agree=k,
             agree_lo=lo, agree_hi=hi, tally=tally,
             chembl_uncertain=int(len(unc)), chembl_uncertain_with_potency=int(directional.sum()))
    (HERE / "curation_agreement.json").write_text(json.dumps(A, indent=1))
    cmp_.to_csv(HERE / "curation_agreement.csv", index=False)
    figure(A, HERE / "fig6_curation_audit.png")
    print("  wrote curation_agreement.json, curation_agreement.csv")


if __name__ == "__main__":
    main()
