# Can mechanism predict supplement interaction? A feasibility study

**InteraStack, phase 2.** Phase 1 built a hand-curated database of supplement–protein
interactions ([`DB_NOTES.md`](DB_NOTES.md)). This phase asks whether that database can
support the predictive model the project proposal promises.

> **Correction, 2026-12-18.** Appendix C found that the feature construction used in
> Findings 1–5 let a held-out compound's own labels into its feature vector. Every AUROC
> below is therefore optimistic by roughly 0.08–0.18. The directional conclusions are
> unchanged; the magnitudes are not, and Finding 5's verdict is downgraded there from
> "no improvement" to "not resolved". The numbers in Findings 1–5 are left as originally
> reported rather than quietly edited; corrected values are in Appendix C, their confidence
> intervals in Appendix D, and **Findings 1–4 are fully re-run in Appendix E**, which also
> projects how much more data the project needs.

**It cannot, yet — and establishing that precisely is the result.** Five findings below
change what the project should be. No model here is offered as useful; every number is a
measurement of what the data can and cannot carry. Findings 1–4 were run on the 195-edge
database; Finding 5 was added after a later round of curation grew it to 272 edges, and
reports that the extra data bought no predictive performance once the evaluation accounts
for shared source documents.

---

## The data

97 compounds · 8 protein targets · 195 individually cited mechanistic edges, collapsing to
**165 unique (compound, target) cells** out of 776 possible (21.3% observed).

At cell level: **84 positives**, **37 confirmed negatives** (`no_significant_effect`), and 44
typed `modulates_uncertain`, which are excluded from every model below rather than forced
into a class.

Those 37 confirmed negatives matter more than their count suggests. Drug-interaction
prediction almost never has curated negatives — unobserved pairs are unlabelled, not safe —
and the literature names this as a standing source of inflated performance. Finding 3 uses
them to measure that inflation directly.

Structures were resolved from PubChem for all 61 tier-2 compounds (61/61). **68 of 97**
compounds now carry usable molecular descriptors; 11 are ions or single elements, for which a
structural descriptor is meaningless, and 18 are tier-3 botanical mixtures, which have no
structure by design and never will.

---

## Finding 1 — the proposal's modelling task is circular

The proposal's Step 6 predicts a supplement pair's interaction "as a function of shared
enzymes, transporters, targets". Step 3 defines the label as *sharing a target*. The label is
therefore a deterministic function of the feature.

![Formulation and regime](fig1_formulation.png)

*Drawn before the Appendix C correction. The pair-task result (1.0000) is definitional and stands; the recast compound → target figure shown here is superseded by 0.600 in Appendix E.*

Measured on all 2,278 pairs among the 68 edge-bearing compounds: **AUROC = 1.0000**, both
from the raw shared-target count and from a fitted logistic regression. That is not a model
result; it is an identity restated.

Re-cast as **compound → target** prediction — given a compound, which of the 8 targets does
it act on? — the task becomes well-posed. Under 5-fold cross-validation grouped by compound
(so no compound appears in both train and test), the same evidence gives **AUROC 0.767**.

The pair-level question the project actually cares about is then a *derived* product: if a
model predicts A inhibits CYP3A4 and B is a CYP3A4 substrate, the pair is flagged. No
circularity.

---

## Finding 2 — popularity explains co-mention, and dies on unseen compounds

The alternative is to label pairs from SUPP.AI literature co-mentions, an independent source.
But co-mention is heavily confounded by how well-studied a compound is.

Predicting co-mention from compound degree alone, in a **transductive** split where both
compounds appear in training: **AUROC 0.837** [0.805, 0.871] over 10 random splits.
Mechanistic graph features reach only 0.585 [0.542, 0.638] there — popularity dominates.

In a **cold-start** split, where both compounds of a test pair are held out entirely, a
held-out compound has training degree zero by construction. The popularity model has nothing
to score at all. Mechanism reaches **0.556** (sd 0.078 per fold, 500 folds over
100 random partitions).

**That cold-start number is not stable, and saying so is part of the result.** Across the 100
partitions the per-run mean ranges over [0.498, 0.614] — the lower bound sits on chance —
and **24% of individual folds score at or below chance**. A single run of the analysis
script reports a number anywhere in that range; the first run of this study happened to print
0.544 and a later one 0.487. Neither is wrong, and neither should be quoted alone. Only the
interval is reportable.

So the defensible claim is narrow: mechanism carries *some* signal where popularity carries
none, and at this dataset size that signal is too weak and too variable to build on. The
direction supports the project's thesis; the magnitude does not yet support a product.

## Finding 3 — random negative sampling inflates AUROC by +0.070

The headline result, and the one the curated negatives make possible.

![Negative sampling](fig2_negative_sampling.png)

*Drawn before the Appendix C correction. Both arms were computed on leaky features; the gap is +0.042 on honest ones (Appendix E), down from the +0.070 shown here.*

Identical model, identical split, identical 84 positives. Only the source of the negatives
changes:

| negatives | AUROC |
|---|---|
| 37 curated `no_significant_effect` cells | **0.767** |
| 37 cells sampled from the 611 never-studied cells (300 draws) | **0.837**  [0.723, 0.923] |

**Optimism gap: +0.070 AUROC.** 92% of random draws scored at or above the curated
estimate.

Unstudied cells are easier to separate than genuinely-tested-and-negative ones, because
"nobody looked" and "somebody looked and found nothing" are different populations. A model
evaluated against sampled negatives is partly being rewarded for detecting *what has been
studied*, not *what interacts*.

A gap of 0.07 is not spectacular on its own. It matters because improvements of 0.02–0.03 are
routinely reported as advances in this literature, and most published work in supplement and
drug interaction prediction has no curated negatives to check against.

---

## Finding 4 — the data runs out before the method does

![Learning curve](fig3_learning_curve.png)

*Drawn before the Appendix C correction, and compound-grouped. Superseded by `fig9_honest.png` in Appendix E, which is document-grouped, uses honest features and carries bootstrap intervals.*

Subsampling the 49 compounds that carry a hard label, AUROC rises from 0.575 at
n=15 to 0.796 at n=44, and has not clearly
plateaued. The final point uses every labelled compound, so only one subset exists: it is
drawn open and carries no interval.

A saturating curve fitted to these six points put its asymptote at the parameter bound, which
means the asymptote is **not identifiable** from this much data. Any specific claim of the
form "N more compounds would reach AUROC X" would be unsupported, so none is made here. The
defensible statement is narrower: the curve is still climbing at the edge of the dataset, so
more labelled compounds are the binding constraint — not model architecture.

That reverses the project's planned next step. A graph neural network on 49 labelled
compounds and 8 targets would overfit regardless of architecture; expanding the labelled set
is the only move that changes the ceiling.

---

---

## Finding 5 — the database grew, the model did not. One screening panel explains why

Added after the v7/v8 curation work: nuclear-receptor re-encoding, a ChEMBL sweep of all ten
modelled targets, and curated negatives up from 37 to 67 in the modelled set. Finding 4 named
labelled data as the binding constraint, so nearly doubling the scarce class should have moved
the curve.

Scored the usual way — cross-validation grouped by compound — it did: **0.767 → 0.825**.

That improvement is an artifact, and the mechanism is a single row of the `sources` table.

![Document leakage](fig5_document_leakage.png)

### What the audit found

`interactions` now carries a `document_id`, so the same evaluation can be run grouping by
*source document*: compounds that share a paper are forced into the same fold. Under that
split v8 scores **0.611**, a drop of **-0.214**, and below where the hand-curated data started.

| dataset | targets | cells | by compound | by document | gap | largest document |
|---|---|---|---|---|---|---|
| hand-curated only (≈v6) | 8 | 121 | 0.767 | 0.764 | -0.003 | 2 compounds |
| all v8 (+ ChEMBL) | 10 | 162 | 0.825 | 0.611 | **-0.214** | **26 compounds** |
| v8 minus that document | 9 | 136 | 0.766 | 0.743 | -0.023 | 6 compounds |

The hand-curated layer is indifferent to which grouping is used (-0.003). Its sources are
roughly one paper per edge, so grouping by compound already separates experiments. Removing
one ChEMBL document from v8 returns it to that state (-0.023).

### The document is the target

`CHEMBL5291721` contributes **27 edges over 27 compounds**, every one of them on SERT, and
**26 of the 27 are `no_significant_effect`**. SERT has **no other source in the database**. So:

- SERT entered the project in v8 as a target whose entire evidence is one screening panel.
- That panel supplied **26/30 of the new curated negatives**.
- Under compound-grouping, panel members train the model and other panel members test it —
  the same experiment, the same protocol, the same single concentration, on both sides of
  the split.

The model is not learning that these compounds fail to hit SERT. It is learning to recognise
compounds that appear in `CHEMBL5291721`, which under this split is almost the same thing as
being told the answer. ABCG2, the other target the sweep introduced, has two separate sources
and two edges, and causes no such effect.

### Ruling out the group-count objection

Document-grouping leaves fewer groups (67 → 33), and fewer groups can depress a
cross-validated score on their own. Merging compounds *at random* into the same 33 groups
gives **0.821** [0.745, 0.856] over 200 draws, indistinguishable from compound-grouping.
The document-grouped value sits at the **0th percentile** of that distribution. The drop is the
shared source, not the group count.

A second control: the ChEMBL sweep also added two new targets, so the three rows above do not
share a feature space. Scoring all three in the fixed 10-target space moves only the
hand-curated row (0.750/0.751 instead of 0.767/0.764, where the two extra columns are entirely
unknown) and leaves the v8 rows and the conclusion unchanged.

### What this costs the project

**The honest answer to "did the extra data help?" is no.** The defensible current number is
**0.743** — v8 without the panel, document-grouped — against 0.764 for the hand-curated layer.
Within noise, unchanged. The v7/v8 work improved the database's provenance, coverage and
negative count; it did not improve prediction, and Finding 4's constraint still binds.

Two consequences for how the project is run from here:

1. **Group by `document_id`, not by compound.** Compound-grouping stops being a sufficient
   cold-start split the moment any source contributes more than a handful of rows, and
   nothing in the data, the model or the cross-validation scheme reveals when that happens.
2. **A target whose evidence is one assay is not a target yet.** SERT should be carried in
   the database — the data is real and correctly cited — but excluded from the modelled set
   until it has independent sources. The same test should gate every future target.

This is the third leakage finding in the study and the subtlest. Finding 1's was visible in
the task definition. Finding 3's needed an experiment. This one is invisible until the
evaluation is told which rows came from the same experiment — which is precisely what the
v7 `document_id` column was added to make possible.

**Reproduce:** `python3 analysis_v8_document_leakage.py ../interastack.db`

## What this means for the project

1. **Fix the proposal.** Steps 3 and 6 specify a circular task. Rewrite them around
   compound → target prediction, with pair-level interaction as a derived output.
2. **Evaluate cold-start, always.** It is the only split that tests the claim that
   distinguishes this project from SUPP.AI, and it is where every easy signal disappears.
3. **Never sample negatives when curated ones exist.** Finding 3 puts a number on the cost.
4. **Expand the labelled set before expanding the model.** Targets are the sharper constraint
   than compounds: only CYP3A4 carries ≥20 positives, and 32 of the 68 edge-bearing compounds
   have only `modulates_uncertain` or `no_significant_effect` edges, so they never enter the
   directional graph at all.
5. **Group by `document_id`, not by compound, and count sources before counting rows.**
   Finding 5: compound-grouping overstated performance by 0.214 once one screening panel
   supplied 27 rows. Rows from one experiment are one observation for evaluation purposes,
   however many cells they fill. A target with a single source does not belong in the
   modelled set.

## Limitations

- n is small: 49 labelled compounds, 121 hard-labelled cells. Every estimate here is wide.
- 44 uncertain cells are excluded. Including them, under any encoding, would change results.
- Citations have since been audited programmatically against PubMed and Crossref: 168 of 195
  resolved and matched, 4 flagged (3 matcher false positives, 1 real error, since corrected),
  23 unroutable for want of a PMID or DOI. The unroutable set, and one tier-1 edge whose only
  identifier is a dead profile page (`src25`), remain unverified. Residual label noise is
  smaller than it was but not zero.
- Co-mention is a weak proxy for interaction. Finding 2 measures a confound in it, not the
  truth of the interactions.
- Cold-start estimates vary widely across fold assignments (Finding 2). Any single-run
  number from this analysis is one draw from a wide distribution.
- Findings 1–4 report the 195-edge database and have not been re-run on v8; Finding 5 spans
  both versions and reports each. Where they disagree, Finding 5 is the current state.
- Logistic regression throughout. At this n a more flexible model would fit noise; that is a
  constraint of the data, not a claim that nothing else would work at larger n.

---

## Appendix A — how accurate is the curation? Not measurable yet, and here is why

The hand-curated layer is the project's main asset, and Finding 3 showed its curated
negatives are worth more than sampled ones. The obvious next question is how accurate it is.

The v8 ChEMBL sweep makes a direct test possible: an independent source covering some of the
same (compound, target) cells. Running it produces a clean-looking headline — **no
contradictions in 14 overlapping cells** — and that headline should not be used.

![Curation audit](fig6_curation_audit.png)

### What the comparison found

| verdict | cells | |
|---|---|---|
| exact match | 7 | same relationship from both sources |
| same direction, different relation | 2 | CBD/CYP3A4 (substrate vs inhibitor) and yohimbine/CYP2D6 — both true at once, not disagreements |
| ChEMBL declined to type | 5 | see below |
| **contradiction** | **0** | |

Where both sources committed to a direction, agreement is 9/9 — and the 95% Wilson
interval on that is **[70%, 100%]**. The upper bound on the contradiction rate across
all 14 cells is **22%**. Those intervals span most of the usable range, which is the
honest summary: no errors were found, and the test was not powerful enough to find many.

### Three reasons it cannot support a precision estimate

**1. Coverage is 8%.** 14 of 172 hand-curated cells, spread over just 7 compounds, of
which CBD alone contributes 5. A rate computed from this is a statement about CBD.

**2. It audits the wrong half.** Of 45 hand-curated negative cells, ChEMBL reaches **1**.
The curated negatives are exactly what Finding 3 identified as the project's distinctive
asset, and they are the part this audit cannot see. Positives are easy to corroborate —
someone published a positive result, which is why it is in both sources. A curated negative
is a claim that a study looked and found nothing, and there is far less independent data
against which to check it. The sampling is not merely sparse, it is biased toward the easy
half.

**3. Five of the fourteen "disagreements" are ours, not ChEMBL's.** Those cells are typed
`modulates_uncertain` on the ChEMBL side — but 7 of the 12 ChEMBL edges carrying that
label have IC50, EC50, Ki or Kd values attached. The label records the v8 direction-assignment
rule declining to commit, not the reference lacking evidence. Calcitriol/VDR is the clearest
case: ChEMBL has 60 records across 36 documents, pChEMBL 10.97, and the rule still typed it
uncertain.

### Two defects this surfaced

**The direction rule is too conservative, and it is silently discarding data.** Cells typed
`modulates_uncertain` are excluded from modelling entirely (Findings 1–5). A rule that
declines to type a potency measurement therefore does not merely fail to add information, it
removes a cell from the labelled set. At current volumes this costs 7 cells; the cost scales
with ChEMBL coverage.

**CBD/CYP2C9 is the case worth watching.** The hand curation records
`no_significant_effect` from the FDA Epidiolex label — tolbutamide exposure unchanged in
humans. ChEMBL has an in-vitro Ki around 5.6 µM. Both are correct: weak binding in a
microsomal assay that does not produce a clinical effect at achievable concentrations. A
pipeline that resolved this by letting the in-vitro measurement overwrite the clinical null
would destroy precisely the label type Finding 3 showed to be most valuable. The rule
should be the reverse: **clinical null outranks in-vitro binding, and the disagreement is
recorded rather than resolved.**

### What would make this measurable

Not more ChEMBL. The overlap is limited by what has been assayed in vitro, and that
population barely intersects the curated negatives. Measuring negative-label precision needs
either a second independent curator working blind on a sample of the same cells, or a source
of clinical nulls — FDA interaction-study tables, for instance, which is where most of the
existing negatives came from in the first place.

**Reproduce:** `python3 analysis_curation_audit.py ../interastack.db`

---

## Appendix B — a recorded decision that was never implemented

Decision 4 (`DB_NOTES.md`, 2026-12-14) reads: *ingest at pChEMBL >= 5, store the value,
analyse at >= 6*, with the gap between the two thresholds **reported as a sensitivity
analysis**. The reasoning is sound — supplement plasma concentrations are typically
sub-micromolar to low-micromolar, so 10 µM activity is unlikely to be reached systemically.

The value was written into the free-text `notes` field and nowhere else. There was no column
to filter on, so the analysis floor was never applied, the sensitivity analysis was never
run, and **8 positive cells that decision 4 excludes have been inside every number in this
report**. 16 of the 24 typed-active ChEMBL edges sit below the floor, the weakest at pChEMBL 5.00.

Fixed in v9: `interactions.potency_pchembl` is now a real column, and the floor is a query.

### The sensitivity analysis, finally

| floor | SERT panel | cells | pos | neg | by compound | by document |
|---|---|---|---|---|---|---|
| none | in | 162 | 95 | 67 | 0.825 | 0.611 |
| none | out | 136 | 95 | 41 | 0.766 | 0.743 |
| ≥ 6 | in | 154 | 87 | 67 | 0.849 | 0.656 |
| ≥ 6 | out | 128 | 87 | 41 | 0.765 | 0.689 |

The floor applies only to typed-**active** ChEMBL edges. A tested-inactive edge keeps its
negative label at any threshold, because inactivity at a high concentration is the finding
rather than a weak measurement of activity. Hand-curated edges are never filtered: the floor
is a statement about assay potency, and a clinical observation has no pChEMBL.

**Three readings.**

*Finding 5 survives.* The compound-vs-document gap is -0.214 without the floor and
-0.193 with it. Whichever threshold is used, the screening panel dominates the apparent
performance, and document-grouping is the honest split.

*The headline number is threshold-sensitive, mildly.* The defensible estimate — panel out,
document-grouped — is 0.743 without the floor and 0.689 with it, a drop of -0.054. That sits
inside the uncertainty already reported for every estimate in this study, so it changes no
conclusion. It should still be quoted as a range rather than a point: **0.69–0.74**, against
0.764 for the hand-curated layer. Unchanged, either way.

*The floor makes the leaked number look better, not worse.* With the panel in, applying the
floor raises both splits (0.825 → 0.849 and 0.611 → 0.656). Dropping weak positives
sharpens the class separation. Anyone reporting only the compound-grouped number would have
found that the floor *improved* their result, and taken it as confirmation.

### The point that generalises

This is a different failure from Finding 5, and in a portfolio it is the more common one. The
decision was correct, written down, reasoned, and dated — and it silently did not happen,
because it was recorded in prose while the data model could not express it. A decision that
cannot be written as a query is a decision that will not be applied.

**Reproduce:** `python3 analysis_v8_document_leakage.py ../interastack.db`

---

## Appendix C — the GNN, and the leak it found in this report's own baseline

### What was pre-registered

Before the first run, in the docstring of `analysis_gnn.py`: *the GNN will not beat the
logistic baseline under document-grouped cross-validation*, because Finding 4 identified
labelled data, not architecture, as the binding constraint. Fixed in advance: the task, the
split, the baseline, the metric, 10 seeds, and hyper-parameters set once from the size of
the data. No architecture search, no tuning against the test folds, no reporting of the best
seed.

A 2-layer relational graph convolution over the bipartite compound–target graph, with
separate channels for "acts on" and "tested, no effect" — collapsing those two would discard
exactly what Finding 3 showed to be valuable. 136 cells, 52 compounds, 9 targets, SERT panel
excluded.

![GNN](fig7_gnn.png)

### The result

| | GNN | logistic | difference |
|---|---|---|---|
| document-grouped, graph masked | **0.476** (sd 0.064) | 0.666 | -0.190 |
| compound-grouped, graph masked | 0.473 (sd 0.059) | 0.603 | -0.129 |

The hypothesis holds, and more strongly than predicted: the GNN does not merely fail to beat
the baseline, it fails to learn. 0.476 is **at chance**. With 52 compounds and learned node
embeddings, the model memorises training compounds and transfers nothing to held-out ones.
That is the expected behaviour of an over-parameterised model on this much data, and it is
the direct empirical answer to the proposal's Step 6.

### What happens if the graph is built once, outside the CV loop

| | GNN | difference vs masked |
|---|---|---|
| document-grouped, **graph left leaky** | **0.977** (sd 0.009, range 0.965–0.991) | +0.501 |
| compound-grouped, graph left leaky | 0.976 (sd 0.012) | +0.503 |

**0.977, with a standard deviation of 0.009 across seeds.** Near-perfect, and highly stable —
which is what makes it dangerous. There is nothing in that number to suggest anything is
wrong. It is the message-passing analogue of Finding 1: the model reads the answer off its
own input, because the test cells' edges are still in the graph it propagates over.

Building the graph once before the CV loop is the natural way to write this code. The
**+0.501** gap is the largest leakage effect measured anywhere in this study.

### And the same flaw was in the baseline

Writing the GNN's fold-safe graph forced the question of what the *baseline* was allowed to
see — and the answer was: too much. In `analysis_phase2.py` and
`analysis_v8_document_leakage.py`, a cell's features include that compound's labels on every
other target, and those were taken from **all** cells rather than training cells only. Under
compound- or document-grouping every one of a held-out compound's cells is in the test fold,
so the features encode the held-out labels. The split was cold-start; the features were not.

| dataset, document-grouped | features from all cells *(as reported)* | features from training only | gap |
|---|---|---|---|
| hand-curated layer | 0.771 | **0.600** | -0.171 |
| v9, SERT panel excluded | 0.749 | **0.666** | -0.083 |

**This affects every AUROC in Findings 1–5 and in Appendix B.** The directional conclusions
stand — the task is still circular as posed, curated negatives still beat sampled ones, the
SERT panel still dominates, data is still the constraint — but the magnitudes were optimistic
by roughly 0.08–0.18.

### What the corrected numbers do to Finding 5

Finding 5 concluded that the v7/v8 curation bought no predictive improvement, comparing
0.771 (hand-curated) with 0.749 (v9, panel excluded). Both were leaky. Corrected, the
comparison runs the other way: **0.600 → 0.666**, an improvement of +0.067.

That is not enough to overturn the finding. The difference sits inside the uncertainty band
established for every estimate in this study, the two conditions differ in target count and
in n, and a single pair of point estimates cannot separate them. The honest revision is:
**Finding 5's mechanism is confirmed and its verdict is downgraded from "no improvement" to
"not resolved".** Appendix D runs that bootstrap and settles it.

### Why this is the most useful appendix in the report

Four leakage modes have now been measured in one project: a circular task definition
(Finding 1, AUROC 1.000), sampled negatives (Finding 3, +0.070), a shared source document
(Finding 5, +0.214), and an unmasked message-passing graph (here, +0.501). The fifth was in
the code written to measure the other four.

The lesson is not that the analyst was careless. Each of these produces a *plausible* number
— and the leaky GNN produces a number better than plausible, stable across ten seeds, that
would survive most review. The only reliable defence is the one used throughout: build the
thing that should not work, and check that it does not.

**Reproduce:** `python3 analysis_gnn.py ../interastack.db` (~1.5 min, CPU, needs `torch`)

---

## Appendix D — intervals for the corrected numbers, and Finding 5 settled

Appendix C corrected every AUROC downward and left two point estimates standing bare:
0.600 for the hand-curated layer, 0.666 with the v9 ChEMBL evidence added. On that pair
Finding 5's verdict was downgraded to "not resolved" — which, without an interval, is an
assertion rather than a measurement. Here is the measurement.

2000 bootstrap replicates, resampling **document-groups** rather than cells, because cells
of one compound and cells sharing a source are not independent (Finding 5).

![Bootstrap](fig8_bootstrap.png)

### The headline numbers, with intervals

| condition | cells | groups | AUROC | 95% CI |
|---|---|---|---|---|
| hand-curated layer | 121 | 45 | 0.600 | **[0.443, 0.738]** |
| v9, SERT panel excluded | 136 | 42 | 0.666 | **[0.548, 0.759]** |

**The hand-curated layer's interval contains chance.** On an honest split with honest
features, the mechanistic layer that is this project's main asset cannot, on its own, be
distinguished from a coin flip at 95% confidence. That is a harder statement than Finding 4's
"the curve is still climbing", and it is the most important sentence in this report.

The v9 interval excludes chance, with a lower bound of 0.548.

### Did the ChEMBL evidence help? The paired test

Comparing those two intervals does not answer it: the conditions differ in which cells
exist, which targets are covered and how many groups there are. So the paired design holds
the evaluation fixed — same cells, same labels, same folds — and varies only what the model
may build features from. Each replicate scores both conditions on the same resampled cells.

| | AUROC | 95% CI |
|---|---|---|
| A — hand-curated evidence only | 0.594 | [0.428, 0.742] |
| B — ChEMBL evidence added | 0.609 | [0.444, 0.760] |
| **B − A, paired** | **+0.017** | **[-0.028, +0.067]** |

78% of replicates favour B. The interval contains zero.

**Verdict: not resolved — now as a measurement.** There is a consistent small positive
lean, and this much data cannot separate it from nothing. Note also that the paired effect
(+0.017) is far smaller than the gap between the two marginal numbers
(+0.067): most of that
apparent gap is not the extra evidence making the model better, it is the v9 condition
having different and partly easier cells. Comparing marginal numbers across datasets would
have overstated the benefit by roughly fourfold.

### What the curation actually bought

Something, but not what was being measured. The hand-curated layer cannot demonstrate
signal above chance; v9 can, with a lower bound of 0.548. The extra evidence barely moved
accuracy — and it narrowed the interval enough to establish that the signal is there at all.

For a project whose central question is *can mechanism predict interaction*, that is the
more valuable of the two outcomes. Two rounds of curation did not produce a better model.
They produced the first evidence that a model is possible.

### What this fixes in the earlier findings

- Finding 5's verdict stands as **not resolved**, with `[-0.028, +0.067]` behind it.
- Finding 4's conclusion strengthens: the constraint is not just that the learning curve
  has not plateaued, but that at this n the effect cannot be shown to exist for the
  hand-curated layer alone.
- Every number in Findings 1–4 remains uncorrected for the Appendix C feature leak and
  should be read as an upper bound, not an estimate.

**Reproduce:** `python3 analysis_bootstrap.py ../interastack.db` (~11 s, offline)

---

## Appendix E — Findings 1–4 re-run honestly, and how much more data it needs

Appendix C left Findings 1–4 standing with a correction banner. This re-runs them with the
featurizer rebuilt inside every CV fold from training compounds only, and then answers the
question a reviewer asks next: how much more labelled data before the result is safe?

![Honest re-run](fig9_honest.png)

### What changed, and what did not

**Finding 1 — unchanged where it matters.** The pair task still scores **1.0000**. That
result is definitional: the score *is* the label, and no amount of feature masking touches
it. What does change is the recast compound → target number quoted beside it, which came
from the leaky featurizer: **0.767 → 0.600** on the hand-curated layer, document-grouped.

**Finding 2 — not affected, and worth saying why rather than assuming it.** Its label is
SUPP.AI co-mention; its features are the mechanistic target profile. Those are different
variables, so holding out a compound does not hold out its features, and using a compound's
known mechanism to predict its interactions is the project's entire premise. Its popularity
features already recomputed degree inside each split — that part was written correctly the
first time. Left as reported.

**Finding 3 — survives, smaller.** Both arms were leaky, so the gap was too:

| | as reported | honest |
|---|---|---|
| curated negatives | 0.767 | 0.602 |
| sampled negatives | 0.837 | 0.644 [0.528, 0.733] |
| **optimism gap** | **+0.070** | **+0.042** |
| draws at or above curated | 92% | 77% |

The gap shrinks by about 40% and holds its direction and rough size. Of the four findings
this is the one that comes through the correction most intact, and it is also the one most
likely to generalise beyond this dataset.

**Finding 4 — recomputed, and switched to document-grouping.**

| source documents | cells | AUROC | 95% CI | half-width |
|---|---|---|---|---|
| 15 | 44 | 0.533 | [0.290, 0.753] | 0.231 |
| 21 | 56 | 0.519 | [0.324, 0.692] | 0.184 |
| 27 | 79 | 0.555 | [0.379, 0.717] | 0.169 |
| 32 | 105 | 0.588 | [0.430, 0.721] | 0.145 |
| 39 | 121 | 0.607 | [0.460, 0.726] | 0.133 |
| **42** | **136** | **0.666** | **[0.535, 0.764]** | 0.115 |

The curve is still climbing — 0.533 to 0.666 — so Finding 4's conclusion holds on honest
features. The new information is in the lower bound: **it crosses chance only at the last
point**, at 0.535. The dataset as it stands is just over the line, by 0.035.

(Cross-check: that final row, 0.666 [0.535, 0.764], was reached here by subsampling and
reproduces Appendix D's independently computed 0.666 [0.548, 0.759]. Two routes, same
answer.)

### How much more data

A curve fit cannot answer this — Finding 4 established that the asymptote is not
identifiable, and that has not changed. So the projection rests on the one thing that *is*
well behaved: the interval half-width shrinks as **c/√(source documents)**, with
**c = 0.85** and a residual sd of 0.0089 across six sizes. That is a one-parameter fit to a
clean relationship, not an extrapolated asymptote.

Solving *point − c/√n = 0.5* then gives the documents needed, for each value the point
estimate might settle at:

| if the point estimate settles at | documents needed | vs the 42 now |
|---|---|---|
| 0.58 | 112 | 2.7× |
| 0.60 | 72 | 1.7× |
| 0.62 | 50 | 1.2× |
| 0.65 | 32 | 0.8× |
| 0.70 | 18 | 0.4× |

**Read it as a fragility estimate, not a target.** At the current point estimate (0.666) the
42 documents already in hand are enough, which is why the lower bound clears chance. But
the curve's own history shows that point estimate moving between 0.519 and 0.666 as data
accumulated, and the hand-curated layer on its own sits at 0.600. If the true value is
0.60 rather than 0.67, **72 documents are needed — 1.7× what exists.**

So the defensible answer to "how far from a model": **roughly double the independent
sources, 42 → about 80, and the result becomes robust to the point estimate settling
anywhere above 0.60.** That is a curation effort measured in months, not years — and it is
the first time this project has been able to put a number on it at all.

### The planning consequence

**The unit of data acquisition is the independent source document, not the compound.**
52 compounds yield 42 documents. The v8 ChEMBL sweep added 26 compounds and **one**
document, and cost 0.214 AUROC of apparent performance when evaluated naively (Finding 5).
A curation plan targeting "more compounds" can therefore run for months and move none of
the numbers in this appendix.

What moves them is papers: each independent study contributing a few compounds is worth
more than a screening panel contributing thirty. The right acquisition target is
**~40 further independent primary sources**, and the x-axis of every panel in this figure
is counted that way for exactly that reason.

**Reproduce:** `python3 analysis_phase2_honest.py ../interastack.db` (~1 min, offline)

## Reproducing

```
python3 analysis_phase2.py                              # Findings 1-4: figures 1-3 + results.json
python3 analysis_v8_document_leakage.py ../interastack.db   # Finding 5: figure 5 + v8_finding5.json
python3 analysis_curation_audit.py ../interastack.db        # Appendix A: figure 6 + curation_agreement.json
python3 analysis_gnn.py ../interastack.db                   # Appendix C: figure 7 + gnn_results.json
python3 analysis_bootstrap.py ../interastack.db             # Appendix D: figure 8 + bootstrap_results.json
python3 analysis_phase2_honest.py ../interastack.db         # Appendix E: figure 9 + honest_results.json
```

Both are deterministic and seeded. `analysis_phase2.py` writes `results.json`, from which the
prose for Findings 1–4 is generated, so the report cannot drift from the code; Finding 5's
numbers come the same way from `v8_finding5.json`.

Needs `interastack.db`, plus `numpy`, `pandas`, `scikit-learn` and `matplotlib`. The SMILES
step in `analysis_phase2.py` additionally needs `rdkit` and network access to PubChem;
`analysis_v8_document_leakage.py` needs neither and runs offline.
