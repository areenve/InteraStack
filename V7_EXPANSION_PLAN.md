# v7 expansion plan — what to add next, and why

**Status: plan only. Nothing in this document is a database edge.** Every candidate below is a
*hypothesis to research* under the same discipline v3–v6 used: targeted literature search, the
v5 stricter filter (exclude anything whose direction/content could not be independently
verified), no fabricated citations, and "no solid evidence found" recorded as a real result
rather than stretched into a weak edge. Several candidates name a mechanism that is already
*described in prose* inside an existing verified source — that makes them cheap to research,
not pre-confirmed.

---

## The finding that should drive v7

Compound count is not the bottleneck. **Only 36 of 97 compounds participate in the Step 3
network at all.**

`shared_target_pairs` filters to `inhibits` / `induces` / `substrate_of`. Of the 68 compounds
that carry at least one mechanistic edge, **32 carry *only* soft relationships**
(`modulates_uncertain`, `agonist`, `no_significant_effect`) and therefore never appear in the
view. Add the 29 zero-edge compounds and 61 of 97 compounds contribute nothing to the
directional graph the GNN is supposed to learn from.

| | compounds |
|---|---|
| In the directional graph (`shared_target_pairs`) | **36** |
| Have edges, but soft-only — invisible to the view | 32 |
| Zero mechanistic edges | 29 |

The 32 soft-only compounds include heavily-researched ones: alpha-Tocopherol, beta-Carotene,
Selenium, DHEA, Taurine, L-Tryptophan, Magnesium, L-Carnitine, Ginsenoside Rb1, Ginkgolide B,
Withaferin A, NAC, GABA. v3–v5 did real work on these and the view discards all of it.

**So v7's highest-value moves are the ones that convert existing research into graph
structure, not the ones that add more rows.** Three levers, in order of value per hour:

---

## Lever 1 — Model the nuclear receptors that existing notes already describe (cheapest, biggest)

`PXR` is named **18 times** across existing `interactions.notes` and `sources.citation` text,
and `VDR` 6 times — always as the *mechanism* behind an edge that is currently recorded only
against a downstream enzyme. Six compounds have PXR-mediated findings already attached to
verified sources — **Berberine, Hyperforin, Glycyrrhizin, Phylloquinone (K1), Menaquinone (K2),
Taurine** — and Calcitriol's three edges are all VDR-mediated, which is the same argument for
a `VDR` node. (Run `v7_analysis.py` to regenerate this list; it reads the notes, so it stays
correct as edges change.)

Adding `PXR (NR1I2)` and `VDR` as `targets` rows of a new type (`nuclear_receptor`) would let
those mechanisms become structured `agonist` / `activates` edges instead of prose. Why this
matters more than it sounds:

- It creates a **hub node**. Six compounds converging on PXR is exactly the shared-node
  structure a GNN propagates over; right now they look unrelated because each points at a
  different downstream CYP.
- It is the mechanistically correct representation. "Berberine induces CYP3A4" and "hyperforin
  induces CYP3A4" are currently two unrelated edges; in reality they are the *same* mechanism
  (PXR agonism) and that shared cause is the thing worth predicting.
- **It needs no new literature.** The sources are already in `sources`, already verified at
  whatever tier their v-pass recorded. This is re-encoding, not research — the only honest
  requirement is that each new edge cites the same source row and inherits that source's
  existing caveat.

Candidates for the same treatment, lower volume: `AhR` (beta-carotene/carotenoid CYP1A
induction), `CAR (NR1I3)`, `Nrf2` (mentioned once, NAC).

A caution to decide before building: PXR edges partly *explain* the CYP edges rather than
adding independent evidence. If both are in the graph, a model can reach CYP3A4 from berberine
by two paths that are really one observation. Either weight the nuclear-receptor layer
separately or treat it as an explicit mechanism annotation — worth settling before Step 5, not
after.

## Lever 2 — Add targets that would un-strand the zero-edge compounds

18 of the 29 zero-edge compounds have ≥10 SUPP.AI co-mentions, so the literature clearly
discusses them; they came back empty specifically because **the 8-target list has no node they
could attach to**. The notes already say this twice, and in two cases say it precisely enough
to name the fix:

- Glycine's zero-edge reason (v4) is that the literature was about **glycine receptors, a
  different receptor**. Adding `GlyR` makes that same literature on-target.
- 5-HTP's zero-edge reason (v1) is that its risk is **serotonergic, outside the current
  enzyme/transporter/GABA-A scope**. Adding `SERT (SLC6A4)` / `MAO-A` does the same.

Highest-value target candidates, with what each unlocks:

| Candidate target | Type | Would plausibly un-strand | Also relevant to |
|---|---|---|---|
| `SERT (SLC6A4)`, `MAO-A` | transporter / enzyme | 5-HTP, L-Tryptophan, SAMe | Hyperforin, the proposal's **sedation/serotonin** risk class |
| `COX-1 (PTGS1)` + platelet aggregation | enzyme | CoQ10, Phylloquinone, Menaquinone | EPA, DHA, Fish oil, Ginkgolide B, Allicin, alpha-Tocopherol — the proposal's **bleeding** risk class |
| `GlyR` | receptor | Glycine | Taurine, L-Cysteine |
| `LAT1 (SLC7A5)` | transporter | L-Tyrosine | L-Tryptophan — a genuine *supplement–supplement* competition at the BBB, exactly InteraStack's object |
| `DMT1 (SLC11A2)` / ferroportin | transporter | Iron, Zinc (new) | Calcium, Copper, Manganese — classic mineral absorption competition |
| `SVCT1/2 (SLC23A1/2)` | transporter | **Vitamin C** (39 co-mentions, 0 edges — the single largest unexplained gap) | — |
| `ABCG2 / BCRP` | transporter | — | Quercetin, EGCG, Curcumin, Resveratrol, Proanthocyanidin (flavonoid efflux; ABCG2 already named once in notes) |
| `UGT1A1 / UGT1A9`, `SULT1A1` | enzyme | — | Resveratrol's **existing** source already tested "9 P450 and 6 UGT isoforms"; Quercetin, EGCG, Curcumin, Silybin |
| `OATP1B1 (SLCO1B1)` | transporter | — | Flavonoid uptake; the classic statin-interaction locus |
| `THTR1/2 (SLC19A2/3)` | transporter | Thiamine | — |

Two of these are worth singling out. `COX-1`/platelet and `SERT`/`MAO-A` are the only way the
database can ever express the **bleeding** and **sedation** risk categories the proposal's
Step 6 explicitly promises to predict. Right now those categories are unrepresentable: every
target in the DB is a metabolism/transport node plus GABA-A. That is a gap between the
proposal and the data, not just a coverage gap.

## Lever 3 — Add compounds whose evidence is already sitting in `sources`

Nine existing, already-verified source rows tested compounds that are **not nodes**. These are
the cheapest new compounds in the project, because the research step is largely done:

| New compound | Existing source | What it tested |
|---|---|---|
| **Zinc** | src53 (Sharonova) | Literally titled for copper **and zinc** at GABA-A receptors |
| **Chondroitin sulfate**, **MSM** | src78 (Kim 2023) | 7-isoform CYP panel alongside Glucosamine |
| **Citrus aurantium / bitter orange** | src114 (Gurley 2004) | Named arm of the same clinical phenotyping trial |
| **Milk thistle extract** (tier 3) | src14, src117 | Named arm of both in-vitro panels |
| **Apigenin** | src113 (Viola) | Currently attached to Chamomile with an explicit "isolated constituent, not whole extract" caveat |
| **Kavain** | src110 (Chua) | Currently under Kava extract |
| **Xanthohumol**, **Humulone** | src122 (Min 2021) | Named constituents of the hops mixture |
| **C-phycocyanin** | src127 (Nishanth) | Currently under Spirulina |

Zinc is the standout: it is one of the most-used supplements in existence, it is absent from a
97-compound supplement database, and the citation that would support its strongest edge is
*already in the table* supporting copper's. Adding it also makes the copper edge more
meaningful, since the source's actual finding is about the two ions' overlapping sites.

The last four rows resolve a caveat rather than just adding coverage. The DB already uses the
**parent-extract vs isolated-constituent** split (Goldenseal/Berberine, Licorice/Glycyrrhizin,
Grape seed/Proanthocyanidin). Apigenin, Kavain, Xanthohumol and C-phycocyanin are currently
forced onto their parent-extract node *with a disclosed caveat*; promoting them to their own
nodes applies the established pattern consistently and lets the extract-level edge and the
constituent-level edge be distinguished — which is the whole point of the tier system.

### Commercially major supplements simply absent

Not source-backed yet, so these need full v7 research: **Zinc**, **Caffeine** (a major CYP1A2
substrate, and it appears 5× in the DB only as a *probe drug* — never as a subject, despite
being in countless supplements), **Red yeast rice** (contains monacolin K, pharmacologically
lovastatin — a CYP3A4 substrate with real clinical stakes), Chromium, Collagen/glycine
peptides, Beta-alanine, Citrulline, Rhodiola, Maca, Tribulus, Bacopa, Policosanol,
Ergocalciferol (D2). Plus the remaining parent-extract nodes the tier-3 pattern implies:
St John's Wort extract (vs Hyperforin), Green tea extract (vs EGCG), Valerian extract (vs
Valerenic acid), Turmeric extract (vs Curcumin), Ginger extract (vs Gingerol).

---

## A schema question v7 should settle first

47% of edge-bearing compounds are invisible to Step 3 because `modulates_uncertain` and
`agonist` are not in the view's filter. Three options, each with a real cost:

1. **Widen the view.** Cheapest, but collapses the inhibit/induce distinction the entire Step 3
   correction exists to preserve. Not recommended as-is.
2. **Add a `direction_hint` column** (`up` / `down` / `unknown`) orthogonal to `relationship`,
   so a `modulates_uncertain` edge can still say which way the one study pointed. Most of the
   soft edges' `notes` already state a direction in prose ("negative modulation", "potentiates",
   "reduced GABA response") — this is extractable from what is already written, and it would let
   a second, explicitly lower-confidence view carry them.
3. **Keep the view strict and add a parallel weighted view**, so the GNN gets a
   high-confidence graph and a low-confidence graph rather than one lossy compromise.

Option 2 or 3. Whichever is chosen, record it here and in DB_NOTES.md before any edges are
added, because it changes what a v7 research pass should be instructed to report.

## Suggested v7 sequencing

1. Settle the schema question above and the duplicate policy from DB_NOTES item 1.
2. **Re-encode PXR/VDR from existing sources** (Lever 1). No new research; biggest structural gain.
3. **Add the 9 source-backed compounds** (Lever 3), citing the existing source rows and
   inheriting their caveats.
4. **Pick 3–4 new targets** from Lever 2 — recommend `SERT`+`MAO-A`, `COX-1`/platelet, `GlyR`,
   `ABCG2` — and research them across the *existing* 97 compounds before adding any new ones.
   This is what converts soft-only and zero-edge compounds into graph participants.
5. Only then add the commercially-major absent compounds, against the widened target list.

Steps 2–4 raise the count of compounds in the directional graph without a single new
literature claim beyond what Lever 2 requires. Step 5 is the one that grows the node count,
and it is deliberately last: a new compound added against an 8-target list mostly becomes
another stranded node, which is how 29 of the current 97 got that way.

## Honest note on what this plan is worth

This is a prioritization derived from the database's own structure plus domain knowledge of
which proteins matter for supplement pharmacology. The *structural* claims (36 of 97 in the
view, 32 soft-only, the PXR/VDR mention counts, which sources name which untracked compound)
are computed from `interastack.db` and reproducible with `v7_analysis.py`. The *pharmacological*
claims about what each candidate target would unlock are informed guesses about where evidence
is likely to exist — they are search directions, and some will come back empty. A candidate
coming back empty is a correct v7 result, same rule as v3–v6.
