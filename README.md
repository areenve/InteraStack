# InteraStack

**Can shared biological mechanism predict which dietary-supplement combinations interact?**

Supplement combinations are taken constantly and tested almost never: 60%+ of US adults take
a supplement and ~39% take two or more concurrently, with no pre-market interaction testing
required. Literature-mining systems such as SUPP.AI surface pairs that have already been
co-studied in text, but structurally cannot reach a pair nobody has written about.
InteraStack takes the mechanistic route instead — model compounds, enzymes, transporters and
receptors as a graph, and predict interaction from shared-target structure — so that
generalising to never-co-studied pairs is at least possible.

Independent portfolio project. Not a publication submission, and not a novelty claim over
SUPP.AI, the TCM herb-pair GNN work, Decagon or SSI-DDI (proposal §2).

> **Status.** A hand-curated mechanistic database of 272 individually cited edges, plus a
> feasibility study concluding that the proposed model should not be built yet — and a
> bounded GNN experiment confirming it. The GNN scores **0.476**, at chance, against a
> logistic baseline's 0.666.

| If you have | Read |
|---|---|
| **5 minutes** | this page |
| **20 minutes** | [`analysis/REPORT.md`](analysis/REPORT.md) — the feasibility study: five findings plus five appendices, every number regenerated from code |
| **the full history** | [`DB_NOTES.md`](DB_NOTES.md) — build log v1–v8, data-hygiene audit, decision record |

---

## What the study found

The proposal promised a GNN over a mechanistic graph, evaluated cold-start. Before building
it, I asked whether the database could support it. Five findings, each with a figure and a
reproducible script:

**1. The proposal's own task was circular — AUROC 1.0000.**
Step 6 predicted a pair's interaction from shared targets; Step 3 defined the label *as*
sharing a target. The label was a deterministic function of the feature. Recast as
compound → target prediction, the task becomes well-posed and scores 0.767.

**2. Co-mention is mostly popularity, and popularity dies cold-start.**
Predicting SUPP.AI co-mention from compound degree alone reaches 0.837 when both compounds
appear in training. Hold both out and degree is zero by construction; mechanism reaches
0.556 — and across 100 random partitions the per-run mean ranges over [0.498, 0.614], with
24% of folds at or below chance. Only the interval is reportable, and the report says so.

**3. Sampling negatives instead of curating them inflates AUROC by +0.070** (honest
features: **+0.042**; see Appendix E)**.**
Same model, same split, same 84 positives — only the negatives change. Curated
`no_significant_effect` cells give 0.767; cells sampled from never-studied pairs give 0.837,
with 92% of 300 draws at or above the curated estimate. "Nobody looked" and "somebody looked
and found nothing" are different populations. Most published supplement- and drug-interaction
work has no curated negatives to check this against.

**4. The data runs out before the method does.**
The learning curve is still climbing at the edge of the dataset, and a fitted asymptote lands
on its parameter bound — not identifiable. So no "N more compounds reaches AUROC X" claim is
made. The defensible statement is narrower: labelled compounds, not model architecture, are
the binding constraint. A GNN on 49 labelled compounds would overfit whatever its design.

**5. Doubling the negatives changed little, and the apparent gain was leakage.**
A ChEMBL sweep raised curated negatives from 37 to 67. Grouped by compound, AUROC rose
0.767 → 0.825. Grouped by **source document**, it fell to **0.611**.

One row of `sources` explains it. `CHEMBL5291721` contributes 27 edges over 27 compounds, all
on SERT, 26 of them `no_significant_effect` — and SERT has no other source in the database.
Under compound-grouping, members of that one screening panel train the model and other
members test it. Controls: merging compounds *at random* into the same reduced number of
groups gives 0.821 [0.745, 0.856] over 200 draws, putting the document-grouped value at the
0th percentile — so it is not a group-count artifact; and dropping that single document
collapses the gap from −0.214 to −0.023.

This one was invisible in the data, the model and the cross-validation scheme. It surfaced
only because the previous round had added a `document_id` column for exactly this test.

### What that adds up to

On honest features and an honest split, with bootstrap intervals over source documents
(Appendix D):

| | AUROC | 95% CI |
|---|---|---|
| hand-curated layer | 0.600 | **[0.443, 0.738]** — contains chance |
| + ChEMBL evidence (v9) | 0.666 | **[0.548, 0.759]** — excludes chance |
| did the extra evidence help? *(paired)* | +0.017 | [-0.028, +0.067] — contains zero |

**The hand-curated layer alone cannot be distinguished from a coin flip.** Adding the ChEMBL
evidence barely moved accuracy — and narrowed the interval enough to show the signal exists
at all. For a project asking *can mechanism predict interaction*, that is the more valuable
of the two outcomes: two rounds of curation did not produce a better model, they produced
the first evidence that a model is possible.

Four distinct leakage modes have now been measured here, and the fifth was in the code
written to measure the other four.

### How far is this from a model?

Findings 1–4 are fully re-run on honest features in Appendix E, which also puts the first
number on the project's data requirement. The interval half-width shrinks as
**c/√(independent source documents)**, c = 0.85, fitted across six dataset sizes with a
residual sd of 0.0089. Solving for where the lower bound clears chance:

| if the point estimate settles at | documents needed | vs the 42 now |
|---|---|---|
| 0.60 | 72 | 1.7× |
| 0.62 | 50 | 1.2× |
| 0.65 | 32 | 0.8× |

At the current estimate (0.666) the 42 documents in hand are already enough — the lower
bound clears chance by 0.035. But the curve's own history shows that estimate moving between
0.519 and 0.666 as data accumulated. **Roughly doubling independent sources, 42 → about
80, makes the result robust to it settling anywhere above 0.60.** Months of curation, not
years.

**And the unit is the source document, not the compound.** 52 compounds give 42 documents;
the v8 ChEMBL sweep added 26 compounds and *one* document. A plan targeting "more compounds"
can run for months and move none of these numbers. The target is ~40 further independent
primary sources.

**6. The GNN confirms the diagnosis, and a leaky one scores 0.977.**
Pre-registered before running: the GNN will not beat the baseline, because Finding 4 named
data as the constraint. It does not — it scores 0.476, at chance. But leave the test cells'
edges in the message-passing graph, which is what building the graph once outside the CV
loop gives you, and the same model scores **0.977 with a standard deviation of 0.009 across
ten seeds**. Near-perfect, stable, and meaningless. That +0.50 is the largest leakage effect
in the project.

Writing that experiment's fold-safe graph exposed the same flaw in this study's own
baseline: its features let a held-out compound's labels into its own feature vector.
Every AUROC in Findings 1–5 is optimistic by roughly 0.08–0.18. The directional conclusions
hold; the magnitudes are corrected in Appendix C, and Finding 5's verdict is downgraded
from "no improvement" to "not resolved". The original numbers are left in place with a
correction banner rather than quietly edited.

### And one measurement that could not be made

How accurate is the hand curation? The ChEMBL sweep overlaps it on 14 cells and contradicts
it on **none** — a clean headline that Appendix A declines to use. Coverage is 8% of
hand-curated cells over 7 compounds; the 95% interval on the agreement rate runs
[70%, 100%]; and of 45 **curated negative** cells — the asset Finding 3 identified — ChEMBL
reaches exactly **one**. Positives are easy to corroborate because someone published them;
a negative is a claim that a study looked and found nothing. The audit samples the easy half.

It did surface a real defect, in CBD/CYP2C9: the hand curation has an FDA clinical null,
ChEMBL has an in-vitro Ki ≈ 5.6 µM, and both are correct. A pipeline must rank the clinical
null above in-vitro binding rather than letting the later source win.

### And a decision that was written down and never happened

Appendix B. A dated decision in `DB_NOTES.md` set a potency floor for analysis — and stored
the potency only in a free-text note, so there was nothing to filter on. The floor was never
applied, and 8 positive cells it excludes sat inside every number in the report. v9 makes it
a column; the sensitivity analysis is now run and reported. Finding 5 survives it (the
leakage gap is −0.214 without the floor and −0.193 with it); the honest estimate moves to a
range of 0.69–0.74.

The generalisable point: **a decision that cannot be written as a query will not be
applied.** It was correct, reasoned and dated, and it silently did not happen because the
data model could not express it.

---

## The database

`interastack.db` (SQLite), with CSV exports of every table alongside it.

| | |
|---|---|
| **97 compounds** | 18 tier-1 (hand-curated) · 61 tier-2 (single molecules) · 18 tier-3 (botanical mixtures, no PubChem CID by design) |
| **12 targets** | 10 modelled; PXR and VDR carried as hub nodes but excluded from modelling, because they re-encode evidence already on other targets |
| **272 mechanistic edges** | Directionally typed, individually cited, across 81 compounds. 79 curated negatives, 67 explicitly uncertain, 70 from ChEMBL. Each carries a `document_id`, and ChEMBL edges carry `potency_pchembl` |
| **166 sources** | **All 272** edges carry a document key (v9); 3 sources still lack a URL |
| **604 co-mention edges** | From SUPP.AI's published dataset — a candidate pool, **not** ground truth |
| **`shared_target_pairs`** | SQL view, Step 3's network construction (931 rows); a parallel `_wide` view relaxes the direction filter and brings 66 of 97 compounds into the graph |

**Edges per target, and how many distinct documents they come from** — the asymmetry in the
last column is Finding 5 in one table:

| target | edges | negatives | distinct documents |
|---|---|---|---|
| CYP3A4 | 62 | 15 | 46 |
| GABA_A | 36 | 0 | 32 |
| ABCB1 | 31 | 7 | 25 |
| **SERT** | **27** | **26** | **1** |
| CYP2D6 | 27 | 8 | 22 |
| CYP1A2 | 26 | 9 | 21 |
| CYP2C19 | 19 | 3 | 16 |
| CYP2C9 | 17 | 5 | 15 |
| PXR | 16 | 4 | 6 |
| CYP24A1 | 6 | 2 | 5 |
| VDR | 3 | 0 | 3 |
| ABCG2 | 2 | 0 | 2 |

### Read this before using the data

**The two evidence layers are not interchangeable.** `interactions` is hand-researched,
directionally typed and individually cited — the layer positive labels should come from.
`literature_interactions` is compound↔compound co-mentions inherited from SUPP.AI at its
published 0.82 precision, so roughly 1 in 5 is expected to be wrong. It is a
candidate/negative-sampling pool. Collapsing the two reproduces exactly the error the
proposal's §6 warns about.

**Citations have been audited.** `audit_citations.py` resolves every PMID and DOI against
NCBI E-utilities and Crossref: 168 of 195 matched, 4 flagged (3 matcher false positives,
1 real error, since corrected). The 23 that were unroutable for want of an identifier were
resolved in v9 by searching PubMed for the stored citation and confirming title, first
author and year against the fetched record — including `src25`, the hyperforin induction
edge that had carried an author-profile page as its only URL since the first audit
(PMID 11180019). The 8 remaining edges without a PMID are FDA labels, an NIH fact sheet and
a book chapter, which have none. Residual label noise is smaller than it was, not zero.

**An identifier goes in only if it was read off a source.** A DOI was once derived from a
journal's volume/page pattern rather than read; it was wrong and has been removed. The rule
is now standing, and a NULL URL is preferred to a plausible guess.

---

## Files

| File | What it is |
|---|---|
| `analysis/REPORT.md` | **The feasibility study.** Five findings, five figures. Prose generated from `results.json` / `v8_finding5.json` so it cannot drift from the code |
| `analysis/analysis_phase2.py` | Findings 1–4, deterministic and seeded |
| `analysis/analysis_v8_document_leakage.py` | Finding 5, standalone and offline |
| `analysis/analysis_curation_audit.py` | Appendix A: hand curation vs ChEMBL, standalone and offline |
| `analysis/analysis_gnn.py` | Appendix C: the GNN experiment, pre-registered in its own docstring. Needs `torch` |
| `analysis/analysis_bootstrap.py` | Appendix D: marginal and paired bootstrap intervals, offline |
| `analysis/analysis_phase2_honest.py` | Appendix E: Findings 1–4 re-run honestly, plus the data projection |
| `DB_NOTES.md` | Build log v1–v8, data-hygiene items, decision record, operational notes |
| `InteraStack_Project_Proposal.docx` | Background, related work, methodology, evaluation plan. Steps 3 and 6 carry a correction noting Finding 1 |
| `audit_citations.py` | Resolves PMIDs/DOIs against NCBI + Crossref; writes a verification worklist |
| `backfill_tier1_identifiers.py` | Attaches resolved identifiers to publisher-URL-only edges (dry-run by default) |
| `build_db.py`, `add_tier*_interactions*.py` | v1–v6 database construction |
| `v7_analysis.py` | Regenerates every structural claim in `V7_EXPANSION_PLAN.md` from the database |

## Reproducing

```bash
# the database, v1 -> v6
python3 build_db.py && python3 add_tier2_interactions.py \
  && python3 add_tier2_interactions_batch2.py \
  && python3 add_tier2_interactions_batch3.py \
  && python3 add_tier3_interactions.py

# the feasibility study
python3 analysis/analysis_phase2.py                               # Findings 1-4
python3 analysis/analysis_v8_document_leakage.py interastack.db   # Finding 5
python3 analysis/analysis_curation_audit.py interastack.db        # Appendix A
python3 analysis/analysis_gnn.py interastack.db                   # Appendix C (needs torch)
python3 analysis/analysis_bootstrap.py interastack.db             # Appendix D
python3 analysis/analysis_phase2_honest.py interastack.db         # Appendix E

# verification (needs network)
python3 audit_citations.py                                        # -> citation_audit.csv
```

Needs `numpy`, `pandas`, `scikit-learn`, `matplotlib`; the SMILES step in `analysis_phase2.py`
additionally needs `rdkit` and network access to PubChem.

**Writing to the database from a Claude/Cowork session** needs care: connected folders block
file deletion, which SQLite requires in order to close a transaction. See the operational
note in `DB_NOTES.md`.

## Known limitations

- 31 of 97 compounds still sit outside the directional graph. This, not compound count, is
  the live bottleneck.
- No node exists for the bleeding or serotonergic risk classes the proposal's Step 6 promises
  to predict.
- SERT and ABCG2 each rest on one or two sources. SERT is excluded from the modelled set
  until it has independent ones; the same test should gate every future target.
- Curation accuracy is unmeasured. The one independent check available reaches 8% of cells
  and 1 of 45 curated negatives (Appendix A). Treat the mechanistic layer as carefully
  built and externally unverified.
- Findings 1–4 are reported on the 195-edge database and have not been re-run since.
  Finding 5 and both appendices are on the current one.
- n is small throughout: 67 hard-labelled compounds over 162 cells on the current database
  (49 and 121 for Findings 1–4, which report the earlier version). Every estimate here is
  wide, and the report quotes intervals rather than point estimates where it can.
- Supplement label content ≠ actual chemical content; any product-level prediction inherits
  that. Proposal §6.
- Model output would be a mechanistic hypothesis, never clinical advice.
