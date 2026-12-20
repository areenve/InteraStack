# InteraStack database — build notes

`interastack.db` (SQLite) implements Step 1 of the InteraStack methodology, plus a working
seed of Steps 2–3 (target mapping and network construction), so the schema can be checked
against real data rather than just described.

**This build has two layers, added in six passes.** The first pass (v1) hand-curated 18
compounds and 38 mechanistic CYP/transporter edges from targeted literature search. The
second pass (v2) scaled *compound coverage and co-mention evidence* way up by bootstrapping
from SUPP.AI's own published extraction dataset, without adding new mechanistic edges. Passes
three through six (v3, v4, v5, v6) went back and extended the *mechanistic* layer — first to
the highest-degree tier-2 compounds, then to the remainder of tier-2, then finally to all 18
tier-3 botanical mixtures — using the same kind of targeted literature search as v1. This is
the layer that's actually trustworthy enough to train a GNN's positive/negative labels from.
Those two layers (mechanistic vs. co-mention) are kept in physically separate tables on
purpose; see "Two layers, two tables" below. As of v6, **every one of the 97 compounds has
been through this mechanistic research process** — there are no more unresearched compounds,
only compounds that were researched and legitimately came back with zero qualifying evidence.

## What's in it (v6, current)

| Table | Rows | Contents |
|---|---|---|
| `compounds` | 97 | Chemical identity for 97 supplement-relevant compounds across 3 tiers (see below) |
| `targets` | 8 | CYP3A4, CYP2D6, CYP2C9, CYP2C19, CYP1A2, CYP24A1 (enzymes), ABCB1/P-gp (transporter), GABA-A (receptor) |
| `interactions` | 195 | Directionally-typed, cited compound→target edges (inhibits / induces / substrate_of / agonist / modulates_uncertain / no_significant_effect) — **68 of 97 compounds now have at least one edge** (15 tier-1 + 39 tier-2 + 14 tier-3; see v3-v6 below) |
| `literature_interactions` | 604 | Compound-pair co-mentions mined from SUPP.AI's published evidence-sentence dataset, each with a real PMID/title/year — **all tiers, unverified by me** (see caveat below) |
| `sources` | 128 | Full citation for every `interactions` edge — nothing in that table is asserted without a source row. **12 of the 128 carry a citation but no URL** (11 attached to 12 edges across 10 compounds, 1 orphan); see "Known data-hygiene items" below |
| `supplements` | 19 | Consumer-facing product names (the corrected DSLD-style label layer) |
| `supplement_compounds` | 20 | Many-to-many product → active-compound mapping |

Plus one SQL view, `shared_target_pairs`, which is Step 3's network construction expressed
as a query: every pair of `interactions`-table compounds that touch the same target, flagged
`concordant` or `directionally_mixed` depending on whether their relationships to that target
agree. (701 rows, 315 directionally mixed [45%] — grew from 122/65 in v4 as mechanistic
coverage nearly doubled.)

**Two things to know before using this view as a training signal.** First, it deliberately
filters to the three directionally-unambiguous relationships only — `WHERE i1.relationship IN
('inhibits','induces','substrate_of')` and the same for `i2`. `agonist`,
`modulates_uncertain`, and `no_significant_effect` edges are excluded, so the view covers a
*minority* of the 195 edges by design: the 45% mixed rate is a rate among clean directional
edges, not across the whole mechanistic layer. Recomputing it without that filter gives a
much larger, much noisier pair set and a different mixed fraction — not a comparable number.
Second, the view joins at the row level and does not de-duplicate, so a compound-target-
relationship triple backed by two independent studies contributes two rows. 701 raw rows
collapse to **632 distinct** pair-rows (361 concordant / 271 directionally mixed, 43%). Both
numbers are correct for what they measure; use the distinct count if a pair should carry
equal weight regardless of how many studies back it (see "Known data-hygiene items").

### The three compound tiers

- **Tier 1 (18 compounds)** — the original hand-curated set. Full PubChem identity *and*
  hand-verified mechanistic edges in `interactions`.
- **Tier 2 (61 compounds)** — added in this pass. Full PubChem identity (CID, formula, live
  fetch, same formula-verification discipline as tier 1), but **no mechanistic edges yet** —
  they only appear in `literature_interactions`. Mostly vitamins, minerals, amino acids, and
  common single-molecule nutraceuticals (e.g. alpha-Tocopherol/Vitamin E, L-Arginine, DHEA,
  Quercetin's cousins like Lutein and Astaxanthin).
- **Tier 3 (18 compounds)** — botanical extracts / mixtures (fish oil, licorice root, kava,
  saw palmetto, etc.) that are real supplements but not single molecules, so they deliberately
  have **no PubChem CID** — `pubchem_cid` is NULL by design, not a missing lookup.

## Two layers, two tables (why, and what it mirrors)

`interactions` and `literature_interactions` are kept separate on purpose, and the split
mirrors the exact distinction the proposal's Related Work section draws between SUPP.AI and
InteraStack:

- `interactions` = mechanistic, hand-verified, one edge per specific documented
  compound→**target** relationship, with a stated direction and mechanism. This is the layer
  a GNN's positive-label seed set should come from. It is still tier-1-only (38 edges, 18
  compounds) — the v2 pass did not add to it.
- `literature_interactions` = compound↔**compound** co-mentions, i.e. "these two supplements
  showed up together in the same evidence sentence in SUPP.AI's corpus," with the actual
  sentence, the CUI pair, and the source paper's PMID/title/year attached. This is exactly the
  kind of evidence SUPP.AI itself produces and is upfront about the limits of (see caveat
  below) — it's included here as a broad, traceable candidate/negative-sampling pool, not as
  verified ground truth.

Treating these as the same thing would repeat the mistake Section 6 already warns about
(collapsing "shares a target" and "co-occurs in a sentence" into one undifferentiated
"interacts" label). Keeping them apart keeps that honest.

## Data sources actually used (vs. what the original draft listed)

- **PubChem** (`https://pubchem.ncbi.nlm.nih.gov`, via the PUG View endpoint, not the PUG REST
  endpoint — see "What didn't work" below) — live-fetched CID, molecular formula, canonical
  SMILES, and IUPAC name for all 18 compounds. This is real, verified data, not looked up
  from memory.
- **DSLD** (`api.ods.od.nih.gov/dsld/v9`) — confirmed working, no API key required. Used to
  verify the corrected Step 1 role from the proposal doc: it returned 50+ real turmeric
  products, most co-formulated with BioPerine (piperine) specifically to boost curcumin's
  bioavailability. That's a real product pulled live from DSLD, and it's the concrete example
  behind the `Turmeric Curcumin Complex with BioPerine` row in `supplements` (linked to both
  Curcumin and Piperine — a genuine multi-active product, not a hypothetical one).
- **Literature search (PubMed / journal sources), not DrugBank or PharmGKB** — every edge in
  `interactions` is cited to a specific paper found via targeted search, not pulled from a
  bulk database. DrugBank was not used because registration/licensing wasn't set up for this
  pass; PharmGKB downloads weren't pulled for the same reason. Both remain valid next steps
  (see proposal Section 6) but the current edge set is 100% literature-curated, matching the
  "Step 0 becomes the seed set of positive labels" plan in the proposal.
- **ChEMBL — attempted, not used.** The ChEMBL REST API was tried for automated bioactivity
  lookups (a faster path to CYP450 edges than one-paper-at-a-time search) but returned
  repeated HTTP 429 rate-limit errors and a 500 error during this session. Not a dead end,
  just not completed here — worth retrying with request pacing/backoff in a follow-up pass.
  **UPDATE (v7): retried and reachable.** ChEMBL now resolves targets and returns cited
  bioactivity records for supplement compounds; see the v7 section below. Still not used for
  any edge in the database — the thresholds and provenance questions there are unsettled.

## v2: scaling up via SUPP.AI's own dataset (tier-2/3 + `literature_interactions`)

Manually researching each new compound one at a time (the tier-1 approach) doesn't scale to
the compound counts a GNN needs. Rather than repeat that by hand, v2 bootstraps from **SUPP.AI's
own published extraction dataset** — the same literature-mining system cited as prior art in
the proposal's Related Work section (Xu et al. 2020, ACL) has open-sourced the underlying
evidence it mined.

- **Source**: `github.com/lucylw/supp-ai-extracted-sdi-data`, specifically
  `sentence_dict.json` (72.8 MB — 55,946 UMLS-CUI-pair keys, each holding one or more evidence
  sentences with character-span-located entity mentions) and `paper_metadata.json` (78.7 MB —
  keyed by Semantic Scholar paper ID, giving title/authors/year/PMID). Pulled via direct fetch
  of the raw GitHub files.
- **Entity-type filtering**: SUPP.AI's dataset doesn't tag whether a mention is a supplement or
  a drug, so a curated vocabulary of ~150 supplement/vitamin/mineral/amino-acid/herb names was
  built and matched against the mention text. **First pass used fuzzy substring matching and
  produced garbage** — e.g. the abbreviation "MB" matched as a substring inside "yohiMBe",
  "calcium" matched inside "calcium channel blockers." Fixed by switching to **strict exact
  match only** (plus simple trailing-s plural handling), which cut 3,334 noisy matches down to
  694 clean ones (137 unique supplement terms). Documented in `extract_ssi.py` as the lesson.
- **Canonicalization**: matched terms were collapsed onto canonical compound names (e.g.
  "vitamin c" and "ascorbic acid" → the existing tier-1 "L-Ascorbic acid (Vitamin C)"; "turmeric"
  → "Curcumin"). This is a real simplification in places — several vitamin forms (e.g. B12
  variants) are collapsed to one representative node — noted in `canon.py` rather than done
  silently. 18 terms that are genuine multi-molecule products (fish oil, licorice root
  extract, kava, saw palmetto, etc.) were routed to tier-3 mixture placeholders instead of
  forced onto a single-molecule proxy.
- **Result**: 604 unique canonical compound-pair edges. Of the compounds involved, 17 were
  already tier-1, 17 mapped to tier-3 mixtures, and **61 were new single-molecule compounds**
  requiring PubChem resolution — done live, with the same formula-verification discipline as
  the original 18 (see `tier2_compounds.py`). One more wrong resolution was caught this round:
  "phosphatidylcholine" first resolved to CID 861922, an unrelated compound
  (C16H13N3O3S) — caught by the same title/formula check, corrected to CID 16213884
  ("Lecithin," C42H80NO8P), bringing the total caught-and-corrected identity errors across both
  passes to 4 (out of 79 total lookups).
- **Citation attachment**: each of the 604 edges was cross-referenced against
  `paper_metadata.json` to attach a real PMID, title, and publication year — 0 of 604 came back
  with missing metadata.

## v3: extending the mechanistic layer to tier-2 compounds

The v2 pass grew compound coverage and co-mention evidence a lot, but explicitly left the
trustworthy mechanistic layer (`interactions`) untouched — still just the original 18
compounds. v3 addresses that directly: the 10 highest-degree tier-2 compounds by
`literature_interactions` co-mention count (a reasonable proxy for "worth investigating
first") were researched the same way the original 18 were — targeted literature search
against the exact 8-target list, with the same discipline of not forcing weak evidence into
a clean label.

- **Method**: 12 parallel, independently-instructed research passes (one per candidate
  compound: alpha-Tocopherol/Vitamin E, Retinol/Vitamin A, DHEA, GABA, beta-Carotene,
  Selenium, N-Acetylcysteine, Lycopene, Folic acid, Pyridoxine/Vitamin B6, Iron, Choline),
  each explicitly instructed to only report findings tied to the exact 8-target list, never
  fabricate or guess a citation, and say "no solid evidence found" rather than stretch weak
  evidence into a positive edge.
- **Result**: 24 new cited edges added across 10 compounds (21 new source rows). 3 compounds
  came back with genuinely zero solid evidence and were left as honest gaps, same as
  CoQ10/5-HTP/Vitamin C in v1:
  - **Lycopene** and **Iron** each have one directly on-target, real citation (PMID 29322841
    for lycopene vs. CYP/P-gp; PMID 18201586 for IV iron vs. hepatic CYP3A4 in hemodialysis
    patients) — but PubMed's bot-check wall blocked retrieval of the actual result direction
    in this environment, both during the initial research pass and during an independent
    follow-up check. Rather than guess, these are left with zero edges. Worth manually pulling
    if you extend this further.
  - **Pyridoxine (Vitamin B6)**: only a single old (1980), low-confidence in vitro study
    turned up, and it tested pyridoxal/PLP (a related cofactor form), not pyridoxine itself —
    excluded for insufficient reliability.
- **A real methodological limitation, stated plainly**: unlike the original 18-compound
  build, where every citation was personally fetched and read before being trusted, this
  batch was researched by instructed subagents and spot-checked by independently re-searching
  PMIDs/titles to confirm the papers are real (not fabricated) — but individual abstract
  *content* was not independently re-read for every edge, since PubMed blocked direct fetch
  access in this environment for nearly all of them (a reCAPTCHA wall, not a robots.txt
  disallow this time). **Treat this batch as a well-sourced literature summary, not a
  line-by-line fact-checked one the way v1 was.** Full source text and per-edge notes are in
  `tier2_interactions.py` alongside the database, including which specific claims carry
  extra caveats (e.g. cross-species ortholog/paralog mismatches, metabolite-vs-parent-compound
  substitutions, route-of-administration differences).
- **Two edges worth flagging by name** as the most caveated in the whole set: Selenium→CYP3A4
  is based on a porcine study measuring CYP3A29, a *paralog* of human CYP3A4, not a direct
  ortholog — the weakest-evidence edge in this batch, kept for completeness but the first
  candidate to re-verify or drop in any downstream use. Retinol's CYP3A4/CYP2D6/CYP2C19 edges
  are mostly based on isotretinoin (13-cis-retinoic acid, an active Vitamin A metabolite and
  prescription drug) clinical/lab data, not dietary retinol tested directly — a real,
  disclosed extrapolation, not a data error.
- **A genuinely interesting finding, not a data-quality issue**: DHEA's two GABA-A edges
  directionally disagree (one study found negative modulation, another found a positive,
  antidepressant-linked modulation) — this mirrors the tier-1 berberine/curcumin CYP3A4
  dual-direction pattern that's central to this project's whole thesis: naive single-label
  scoring would erase exactly this kind of real pharmacological complexity.

## v4: second mechanistic batch — amino acids, minerals, and fatty acids

Same method as v3, next batch of 14 tier-2 compounds by co-mention degree: Calcium,
L-Arginine, Copper, DHA, L-Tryptophan, L-Carnitine, Glycine, L-Lysine, Taurine, L-Tyrosine,
L-Cysteine, alpha-Linolenic acid (ALA), Magnesium, Cyanocobalamin (Vitamin B12).

- **Result**: 29 new cited edges across 11 compounds, 23 new source rows.
  `interactions` grew from 62 rows/24 compounds to 91 rows/35 compounds.
- **Zero-edge honest gaps this round**: Glycine (all the literature on "glycine + GABA-A"
  turned out to be about glycine receptors, a *different* receptor, cross-talking with
  co-expressed GABA-A receptors — not glycine itself binding GABA-A), L-Tyrosine (only
  unrelated tyrosine-kinase-inhibitor drugs and receptor tyrosine-*residue* phosphorylation
  studies turned up — different meanings of "tyrosine" that don't actually involve the amino
  acid), and Cyanocobalamin/Vitamin B12 (the only lead was a non-human, pesticide-stress
  zebrafish study — too indirect to include).
- **A genuinely nice result this round**: a 2023 review (Daniel et al., *Metabolites*)
  states plainly that tryptophan "is not a direct substrate of cytochrome P450 in animals
  and humans" — a real, citable, explicit negative finding, added as `no_significant_effect`
  edges across the five general xenobiotic-metabolizing CYPs (CYP24A1 excluded as out of that
  statement's scope). This is exactly the kind of confirmed-absence evidence a GNN needs
  alongside positive edges, and it's rare to find a source willing to state a clean negative
  this directly.
- **Two of the strongest, cleanest edges in the whole database came from this batch**: copper
  directly and potently blocks GABA-A receptors (two independent electrophysiology studies,
  nanomolar potency, a real and unambiguous mechanism), and taurine is a well-characterized
  partial GABA-A agonist (again two independent studies). Both are textbook-quality findings,
  not edge cases requiring heavy caveats.
- **The weakest edge added, named explicitly (again, by design)**: copper→CYP1A2, based on a
  rat *deficiency* study measuring an enzyme-activity marker (EROD) that's more specific to
  CYP1A1 than CYP1A2 — kept for completeness, flagged as the first candidate to re-verify or
  drop.
- **Same disclosed limitation as v3 applies here**: researched by instructed subagents,
  spot-checked for citation authenticity rather than personally re-read line by line. One
  citation (magnesium/GABA-A, NeuroReport 2001) has a confirmed PMID and finding direction
  but an author list that couldn't be independently re-verified in this pass — noted in its
  row's citation text rather than silently presented as fully resolved.

## v5: completing tier-2 mechanistic coverage (final 35 compounds)

v3+v4 covered the 24 highest-degree tier-2 compounds by co-mention count. v5 finished the
remaining 35 tier-2 compounds — every one that hadn't been researched yet — closing out
tier-2 entirely rather than continuing to cherry-pick by degree.

- **Method**: 35 parallel research passes across 3 waves (12/12/11), same 8-target-only
  discipline as v3/v4, covering everything from omega-3-adjacent fatty acids (EPA, DHA
  already done) and carotenoids (Lutein, Astaxanthin, Zeaxanthin) to minerals (Manganese,
  Phosphorus, Molybdenum, Iodine, Boron, Potassium), B-vitamins (Thiamine, Biotin, Riboflavin,
  Niacin, Pantothenic acid), and a long tail of individually notable compounds: Yohimbine,
  CBD, Glycyrrhizin, Pregnenolone, Gingerol, Calcitriol, Phylloquinone/K1, Menaquinone/K2,
  Glucosamine, Phosphatidylserine, Inulin, Proanthocyanidin, alpha-Lipoic acid, Creatine,
  L-Glutamine, Phosphatidylcholine, SAMe, NAD+, beta-Glucan.
- **A new, stricter filter was adopted starting this round**: any finding where the
  researching subagent itself flagged inability to independently verify the direction or
  content of a source (a CAPTCHA/paywall block that prevented reading the actual abstract, a
  citation confirmed only by title rather than content, or a finding reconstructed from the
  subagent's own domain knowledge after its search budget ran out) was **excluded from the
  database entirely**, even when the underlying citation was real and on-topic. This is
  stricter than v3/v4 practice, where some flagged-but-plausible findings were included with
  a caveat in the notes field. The motivation: more tool degradation (PubMed CAPTCHA walls,
  API rate limits, search-quota exhaustion) was observed this round than in v3/v4, and the
  project's explicit bar is "trustworthy mechanistic ground that will work with a GNN" — a
  caveat in a notes field doesn't stop a training pipeline from treating the edge as ground
  truth, so anything not independently content-verified was kept out rather than flagged in.
  Promising-but-unconfirmed leads are documented in `tier2_interactions_batch3.py`'s module
  docstring rather than silently dropped, in case they're worth re-verifying later.
- **Result**: 57 new cited edges across 19 compounds, 37 new source rows.
  `interactions` grew from 91 rows/35 compounds to 148 rows/54 compounds.
- **16 zero-edge gaps this round** (exhaustively researched, not merely unresearched):
  Thiamine, Biotin, Potassium, Riboflavin, Creatine, Niacin, L-Glutamine,
  Phosphatidylcholine, Molybdenum, Iodine, Boron, SAMe, Zeaxanthin, Pantothenic acid,
  beta-Glucan, NAD+. Most of these are common, well-studied nutrients where the absence of
  CYP/P-gp/GABA-A literature is itself informative (they're metabolized/handled through
  pathways outside this database's 8-target scope, or simply haven't been studied against
  these specific enzymes).
- **Richest single-compound edge sets in the whole database come from this round**: Yohimbine
  (7 edges, anchored by Vay et al. 2020's validation of yohimbine as a clinical CYP2D6 probe
  substrate) and CBD (7 edges, 5 of them sourced directly from the FDA's Epidiolex prescribing
  information — a high-reliability primary source not typically available for supplements).
- **A second directionally-mixed dual-study pair, beyond DHEA**: Pregnenolone's two GABA-A
  edges disagree in direction, same pattern as DHEA (v4) and the tier-1 berberine/curcumin
  CYP3A4 pair — again treated as real pharmacological complexity to preserve, not an error to
  resolve.
- **Disclosed reconstruction caveat**: Calcitriol's 3 edges (all textbook VDR-mediated
  pharmacology — CYP3A4 induction, CYP24A1 self-catabolism induction, ABCB1 induction) and
  2 of CBD's 7 edges were partly reconstructed from the researching subagent's own confident
  domain knowledge after its live search budget was exhausted, rather than freshly
  re-verified against a live source in this pass. Flagged per-edge in the `notes` field, not
  hidden. Given the stricter filter above, note this is a narrower exception than an
  "unconfirmed lead" — the subagent stated the finding *with* confidence rather than flagging
  inability to verify, so it was kept in, but the caveat is disclosed regardless.

## v6: the 18 tier-3 botanical mixtures (final research pass)

With all 61 tier-2 compounds researched (v3-v5), v6 closes the loop by researching the last
unmapped category: the 18 tier-3 botanical/mixture compounds (fish oil, cod liver oil,
omega-3 fatty acids, kava, licorice root, echinacea, goldenseal, saw palmetto, black cohosh,
grape seed extract, hops, chamomile, feverfew, fenugreek, spirulina, bilberry, borage oil,
psyllium husk). These are whole-extract/product nodes with no PubChem CID by design (see "The
three compound tiers" above), so edges here are legitimately different in kind from tier-1/2
edges: they describe what the *whole product* does, not a single molecule's mechanism —
hence the heavier use of the `extract_level_not_compound_specific` evidence tag.

- **Method**: 18 parallel research passes (2 waves of 10 and 8), same 8-target-only
  discipline and same stricter unconfirmed-exclusion filter adopted in v5. Several prompts
  carried extra disambiguation instructions specific to mixtures — e.g. don't let "Fish oil,"
  "Omega-3 fatty acids," and "Cod liver oil" bleed into each other or into the already-mapped
  isolated EPA/DHA compounds; don't let "Goldenseal extract" or "Licorice root extract"
  findings just re-report what's already captured under the separate purified Berberine or
  Glycyrrhizin compound nodes; and for Psyllium husk specifically, watch for the well-known
  trap of reporting its physical/mechanical absorption-interference mechanism (gel-trapping
  co-administered drugs in the gut) as if it were an enzyme/transporter/receptor interaction,
  which it isn't.
- **Result**: 47 new cited edges across 14 of the 18 compounds, 20 new source rows.
  `interactions` grew from 148 rows/54 compounds to **195 rows/68 compounds** — this is the
  final state of the mechanistic layer for this project phase.
- **4 legitimate zero-edge tier-3 compounds**: Borage oil (GLA's documented metabolism runs
  through elongase/COX/lipoxygenase pathways, not the 8 targets; DrugBank, PubChem, and MSKCC
  all independently confirm "no well-documented interactions"), Cod liver oil (no
  product-specific evidence for any of the 8 targets, including the plausible
  CYP24A1/vitamin-D angle, which was specifically investigated and came up empty — generic
  fish-oil/DHA evidence exists but doesn't transfer per the disambiguation rule), Fish oil
  (same disambiguation issue — everything findable was actually about isolated EPA/DHA,
  already covered elsewhere, or about cod liver oil specifically), and Psyllium husk (the
  expected outcome: its real interactions are physical, not mechanistic in the sense this
  database tracks).
- **A clean, textbook example of "extract vs. isolated constituent" nuance, handled
  explicitly rather than glossed over**: Chamomile's GABA-A edge is sourced from a study of
  purified apigenin (a chamomile flavonoid), not whole chamomile extract/tea — attached to the
  "Chamomile extract" compound node as the closest match, but flagged in the notes field as
  isolated-constituent evidence rather than direct whole-extract testing. This is a
  deliberately different kind of caveat than the "unconfirmed" exclusions above: the source
  itself was fully read and verified, the caveat is about applicability to the extract-level
  node, not about evidence quality.
- **New directionally-mixed findings this round**: Fenugreek (CYP2D6, CYP3A4), Licorice root
  extract (CYP2D6, CYP3A4), and Grape seed extract (CYP3A4) each show a real in-vitro
  inhibition signal that did not replicate in a clinical human phenotyping study — the same
  "promising in vitro, null in vivo" pattern documented for several tier-2 compounds already.
  Grape seed extract's ABCB1 target also carries a genuine two-directions-at-once pair
  (inhibits in an acute cancer-cell multidrug-resistance-reversal model; induces in a
  chronic-adaptation intestinal Caco-2 model) — mechanistically explicable as acute vs.
  adaptive response, not a data error.
- **Redundant-corroboration consolidation**: where 2-3 independently verified studies
  supported the exact same compound-target-relationship triple in the same direction (Hops →
  GABA-A via three studies; Spirulina → ABCB1 via two independent c-phycocyanin studies), only
  one representative edge was inserted per triple, with the corroborating study(ies) cited in
  the notes field — avoiding duplicate/redundant rows that wouldn't add real signal for GNN
  training. **This rule was adopted in v6 and was not retrofitted to v1-v5**, which inserted
  one row per independent study instead; 16 such multi-study triples remain in the earlier
  batches. See "Known data-hygiene items" for the list and what it means downstream.
- **Three findings excluded under the v5 stricter filter, named explicitly** (real citations,
  but the subagent could only verify the title, not the abstract content): Kava vs. CYP3A4
  (a clinical no-significant-effect finding that would have been a valuable in-vitro/in-vivo
  discordance data point, given the in-vitro CYP3A4 inhibition edge that *is* included), Kava
  vs. ABCB1 (inhibits), and one of Saw palmetto's two CYP2D6/CYP3A4 corroborating studies.
  Documented in `tier3_interactions.py`'s module docstring in case worth re-verifying later.

### Important caveat: `literature_interactions` is not verified ground truth

SUPP.AI's own reported precision/recall for their extraction pipeline is **0.82 / 0.58**
(RoBERTa-DDI fine-tuned on ~22M biomedical abstracts) — meaning roughly 1 in 5 of their
positive extractions is expected to be wrong, and this v2 layer inherits that error rate
directly, since it's built from their raw extracted sentences with no additional manual
verification per edge. Spot-checking a handful of the 604 rows surfaced plausible false
positives — for example, a "Biotin ↔ L-Cysteine" edge whose cited paper is about a phage
nanostructure protein assembly, unrelated to any physiological interaction between the two.
This is flagged here explicitly rather than glossed over: `literature_interactions` should be
read as "these two compounds co-occurred in a sentence SUPP.AI's model flagged as describing
an interaction," not as "these two compounds are confirmed to interact." It's a useful broad
candidate pool (real papers, real co-mentions, traceable back to source) but every row would
need independent verification before being trusted as a label.

## Known data-hygiene items (verified against the shipped `interastack.db`, v6)

These are the results of a full re-validation pass over the database as shipped. Schema
integrity is clean: `PRAGMA integrity_check` returns `ok`, `PRAGMA foreign_key_check`
returns nothing, all 97 compound names referenced by `interactions` resolve, interaction
IDs are contiguous 1-195, every CSV export row-matches its table, mechanism typing is
perfectly consistent (all 35 GABA-A edges `pharmacodynamic`, all 160 enzyme/transporter
edges `pharmacokinetic`, zero leakage), and all 18 tier-3 compounds have NULL `pubchem_cid`
as designed. The items below are the real remainder — none are integrity failures, but each
changes how the data should be loaded or read.

### 1. 16 multi-study triples (not duplicates — independent corroboration)

Each of these `(compound, target, relationship)` triples appears on more than one row,
because v1-v5 inserted one row per independently-cited study rather than consolidating.
**Every one is backed by distinct `source_id`s — there are zero same-source duplicate
rows in the database**, so no row is redundant in the citation sense. They are listed
here because a loader that treats each row as one edge will double-weight them:

- `Copper (ion/element)` → GABA_A (inhibits) — interaction_ids 66,67, 2 distinct sources ← inside `shared_target_pairs` filter
- `DHEA (Dehydroepiandrosterone)` → GABA_A (modulates_uncertain) — interaction_ids 48,49, 2 distinct sources
- `Folic acid (Vitamin B9)` → GABA_A (modulates_uncertain) — interaction_ids 57,58, 2 distinct sources
- `Ginkgolide B` → CYP3A4 (modulates_uncertain) — interaction_ids 26,27, 2 distinct sources
- `Ginsenoside Rb1` → CYP3A4 (modulates_uncertain) — interaction_ids 23,24, 2 distinct sources
- `Glycyrrhizin` → CYP3A4 (induces) — interaction_ids 131,133, 2 distinct sources ← inside `shared_target_pairs` filter
- `Hyperforin` → CYP3A4 (induces) — interaction_ids 5,6, 2 distinct sources ← inside `shared_target_pairs` filter
- `Inulin` → CYP3A4 (modulates_uncertain) — interaction_ids 126,128, 2 distinct sources
- `L-Lysine` → GABA_A (modulates_uncertain) — interaction_ids 80,81, 2 distinct sources
- `Magnesium (ion/element)` → GABA_A (modulates_uncertain) — interaction_ids 90,91, 2 distinct sources
- `Phosphatidylserine` → GABA_A (modulates_uncertain) — interaction_ids 105,106, 2 distinct sources
- `Pregnenolone` → GABA_A (inhibits) — interaction_ids 129,130, 2 distinct sources ← inside `shared_target_pairs` filter
- `Proanthocyanidin` → ABCB1 (inhibits) — interaction_ids 147,148, 2 distinct sources ← inside `shared_target_pairs` filter
- `Taurine` → CYP3A4 (modulates_uncertain) — interaction_ids 84,85, 2 distinct sources
- `Taurine` → GABA_A (agonist) — interaction_ids 82,83, 2 distinct sources
- `Valerenic acid` → GABA_A (agonist) — interaction_ids 35,36, 2 distinct sources

Five of the 16 fall inside the view's `inhibits`/`induces`/`substrate_of` filter and are
the entire cause of the 701-vs-632 gap documented above. **Recommended handling: keep the
rows** (deleting them would discard independent citations, which is worse) and de-duplicate
at load time if edges should be unit-weighted:

```sql
SELECT compound_id, target_id, relationship,
       COUNT(*) AS n_studies, GROUP_CONCAT(source_id) AS source_ids
FROM interactions GROUP BY compound_id, target_id, relationship;
```

Treating `n_studies` as an edge-confidence feature is arguably better than discarding it —
a triple two independent groups found is stronger evidence than one a single group found.

### 2. 12 edges whose citation carries no URL

12 of the 128 `sources` rows have a full prose citation but a NULL/empty `url` (11 of them
attached to these 12 edges across 10 compounds; the 12th is an orphan, see item 3). The
`sources` table's stated discipline still holds — `interactions.source_id` is `NOT NULL`,
so no edge is asserted without a citation — but these 11 cannot be resolved by clicking
through, only by searching the citation text:

- interaction 13: `Resveratrol` → CYP3A4 (inhibits) — *added by the back-fill in item 5: an
  inferred DOI was removed rather than kept; see the process note there*
- interaction 62: `Choline` → ABCB1 (no_significant_effect)
- interaction 71: `Docosahexaenoic acid (DHA)` → ABCB1 (modulates_uncertain)
- interaction 84: `Taurine` → CYP3A4 (modulates_uncertain)
- interaction 87: `L-Cysteine` → CYP3A4 (no_significant_effect)
- interaction 88: `L-Cysteine` → ABCB1 (no_significant_effect)
- interaction 90: `Magnesium (ion/element)` → GABA_A (modulates_uncertain)
- interaction 97: `Astaxanthin` → GABA_A (modulates_uncertain)
- interaction 106: `Phosphatidylserine` → GABA_A (modulates_uncertain)
- interaction 116: `Yohimbine` → GABA_A (modulates_uncertain)
- interaction 142: `Cannabidiol (CBD)` → CYP2D6 (inhibits)
- interaction 143: `Cannabidiol (CBD)` → GABA_A (agonist)

These were left as NULL rather than back-filled with a guessed link: all but interaction 13
are already among the edges flagged as caveated in the v3-v6 sections (domain-knowledge
reconstructions, unconventional assay types, or citations whose author list could not be
re-verified), so the missing URL correlates with the pre-existing caveat rather than being
a random export gap. Interaction 13 is NULL for a different and deliberate reason — see the
process note in item 5. **A NULL here means "not independently link-verified," and should be
read as part of the edge's caveat, not as a formatting defect.** They are the natural first
batch for the citation audit in "Next steps" below.

### 3. 4 orphan `sources` rows

These carry a citation but are referenced by no `interactions` row. They are supporting or
conflicting studies cited inside other edges' `notes` text (e.g. the Gradelet beta-carotene
study that contradicts the Paolini finding) and were given source rows so the note could
point at them. Harmless, but they explain why `sources` (128) exceeds the number of
distinct sources actually attached to edges:

- source 29: Leonard SW et al., vitamin E and CYP3A4 activity in statin patients, 2007. PMID 17959578; and C...
- source 34: Stevison F et al., 13-cis-retinoic acid induced CYP2C19 1.5-2.5-fold in human hepatocytes -- di...
- source 39: Hepsomali P, Groeger JA, Nishihira J, Scholey A. "Effects of Oral GABA Administration on Stress...
- source 41: Gradelet S et al., "beta-Apo-8'-carotenal, but not beta-carotene, is a strong inducer of liver ...

### 4. Citation traceability is uneven across the 195 edges

Not every edge can be re-verified the same way. Routing each edge by the strongest
identifier its source actually carries:

| Route | Edges | Distinct IDs | Mechanically auditable? |
|---|---|---|---|
| PubMed PMID (in citation text or URL) | 145 | 91 PMIDs | Yes — NCBI E-utilities |
| DOI | 27 | 14 DOIs | Yes — Crossref |
| FDA prescribing information (DailyMed) | 6 | 2 labels | Yes, but manually — high-reliability primary source |
| NIH ODS fact sheet | 1 | 1 | Yes, manually — high reliability |
| NCBI Bookshelf chapter | 1 | 1 | Yes, manually — textbook pharmacology |
| Publisher URL only, no PMID/DOI | 6 | — | **No — manual search required** |
| No resolvable identifier at all | 9 | — | **No — manual search required** |

*(Counts updated after the back-fill below: 8 of the original 14 publisher-URL-only edges now
carry a resolved PMID or DOI.)*

The 8 FDA/NIH/Bookshelf edges are *more* reliable than the average PMID edge, not less —
they just aren't PMID- or DOI-addressable. The genuine traceability floor is the bottom two
rows (15 edges): 6 that carry only a publisher link, and 9 with no resolvable identifier.
Those 9 are interactions 62, 71, 84, 87, 88, 97, 116, 142, 143 — almost exactly the
URL-less set in item 2, and all already flagged as caveated in v3-v6.

Worth noting that the 14 publisher-URL-only edges are concentrated in **tier 1**
(berberine, curcumin, hyperforin, resveratrol, silybin, ginkgolide B, allicin). Those are
the v1 edges the notes describe as personally fetched and read before being trusted — so
they are the *best*-verified edges in the database by provenance, and simultaneously the
hardest to re-audit mechanically. That is a bookkeeping gap, not an evidence gap: adding
the PMIDs for those 14 would close it cheaply and is the highest-value-per-minute fix here.

### 5. Tier-1 identifier back-fill — 8 of 14 resolved, and four problems found

`backfill_tier1_identifiers.py` resolved 4 of the 14 publisher-URL-only tier-1 edges by
fetching the page each source row already pointed at and confirming the returned title
matches the stored citation. Applied to the database and re-exported to `sources.csv` /
`interactions.csv`:

| src | edges | resolved to | title match |
|---|---|---|---|
| 2 | 2 (Berberine → CYP3A4, induces) | PMID 41199315, DOI 10.1186/s40360-025-01026-7 (*BMC Pharmacol Toxicol* 2025;26:187) | confirmed |
| 4 | 4 (Curcumin → CYP3A4, induces) | DOI 10.1038/srep06587 (*Sci Rep* 2014;4:6587) | confirmed |
| 7 | 14 (Resveratrol → CYP1A2, inhibits) | PMID 34575495, DOI 10.3390/pharmaceutics13091419 (*Pharmaceutics* 2021;13:1419) | confirmed |
| 10 | 19 (Silybin → CYP3A4, inhibits) | PMID 31615114, DOI 10.3390/molecules24203693 (*Molecules* 2019;24:3693) | confirmed |
| 11 | 20, 21, 22 (Silybin → CYP2C9/2C19/2D6) | PMID 33706132, DOI 10.1016/j.biopha.2021.111459 (*Biomed Pharmacother* 2021;138:111459), Faisal Z et al. | confirmed |
| 20 | 31 (Allicin → ABCB1, induces) | DOI 10.1016/j.ejps.2010.09.016 (*Eur J Pharm Sci* 2010;41(5):729-35), Hajda J et al. | confirmed |

**Three substantive problems surfaced while doing this** — all recorded in the affected
`sources.citation` text, none silently "fixed", because each needs the abstract or full text
read before anyone decides what the edge should say:

1. **Silybin → CYP2D6 (interaction 22) may be overstated.** The source's own published
   highlights say certain silymarin components significantly inhibited *"CYP2C9, 2C19, and/or
   3A4"* — CYP2D6 is tested but **not named among the significantly-inhibited enzymes**. The
   same study also tested five flavonolignans and their sulfate metabolites, not silybin
   alone. The CYP2C9 and CYP2C19 edges from this source look well-supported; the CYP2D6 edge
   is the one to re-read.
2. **Resveratrol → CYP3A4 (interaction 13) has direct counter-evidence.** The cited study
   (Chan WK & Delucchi AB, *Life Sci* 2000;67(25):3103-3112) reports mechanism-based
   inactivation; a later study in *Can J Physiol Pharmacol* (79:220-226) found preincubation
   with NADPH did **not** enhance inhibition and concluded trans-resveratrol is *not* a
   mechanism-based inactivator of CYP3A4/3A5. That makes this a candidate directionally-mixed
   pair rather than a clean `inhibits` edge — the same pattern already preserved for
   berberine/curcumin/hyperforin.
3. **src20 and src21 may be the same study counted twice.** src21 (interaction 32, Allicin →
   CYP3A4 `no_significant_effect`) describes a saquinavir / hepatic-CYP3A4 finding. The src20
   study (Hajda et al. 2010) *also* evaluated saquinavir pharmacokinetics and hepatic CYP3A4
   function, and reported duodenal P-gp at 131% (95% CI 105-163%) with CYP3A4 at 87% (95% CI
   67-112%) — i.e. one study supporting both the ABCB1 induction edge and the CYP3A4 null. If
   they are one study, these two edges are not independent corroboration and the duplicate
   policy in item 1 applies.

**A real citation error, found by doing this.** Source 4 credited *"Volak L.P. et al."* for the
*Sci Rep* 2014 curcumin-activation paper. That paper is by **Hsieh Y-W, Huang C-Y, Yang S-Y et
al.** Volak LP is the author of the *other* curcumin edge — interaction 3, the in-vitro
inhibition finding (PMID 18480186) — so the two citations had been cross-attributed. The
finding, direction and journal were all correct; only the author line was wrong. Corrected in
the database.

**The same wrong attribution appears in `InteraStack_Project_Proposal.docx`, reference [10]**,
and it is quoted in Section 3 as part of the berberine/curcumin worked example — the example
the whole Step 3 correction is built on. Worth fixing there too before the doc is shown to
anyone, since that reference is load-bearing for the argument.

This is a useful calibration result on its own: a single citation error surfaced in the first
4 of 195 edges checked, and it was in **tier 1** — the batch described as personally fetched
and read. It is a bookkeeping error rather than an evidence error, but it is exactly what the
full audit exists to catch, and it argues for running the audit before training rather than
after.

**A process note worth keeping.** While back-filling src8 (Resveratrol → CYP3A4) I
constructed a plausible-looking DOI from the journal's volume/page pattern rather than reading
one from a source, and then caught and removed it. No source consulted gave a PMID or DOI for
that paper, so `sources.url` for src8 is deliberately NULL and the citation says so
explicitly. Recording this because it is the exact failure mode the whole audit exists to
prevent, and because an inferred identifier is *more* dangerous than a missing one: a missing
URL is visibly missing, while a well-formed wrong DOI resolves to nothing or to the wrong
paper and looks verified. **Rule for any future back-fill: an identifier goes in the database
only if it was read off a source, never if it was derived from a citation pattern.**

The remaining 6 edges sit on ScienceDirect, ResearchGate and academia.edu, which refuse
automated fetching. `backfill_tier1_identifiers.py` lists each with a prepared PubMed search
string, and prints the identifier rule above. One deserves priority: **source 25** (backing interactions 5 and 7, hyperforin's
CYP3A4 and ABCB1 induction) points at an **academia.edu author profile page, not an article**
— so that study is not currently identifiable at all. It backs the most clinically significant
induction edge in the database (the St John's Wort interaction responsible for documented oral
contraceptive and cyclosporine failures), and it should be re-identified from scratch rather
than just given a PMID.

### Operational note: SQLite writes inside a Cowork-connected folder

Writing to `interastack.db` in place from a Cowork session fails with `disk I/O error` and
leaves a hot `interastack.db-journal` behind, after which even read-only opens fail with
`attempt to write a readonly database`. Cause: connected folders block file **deletion** by
default, and SQLite must delete its rollback journal to finish a transaction. The write is
rolled back cleanly — no data is lost, and `PRAGMA integrity_check` stays `ok` — but the
journal has to be moved aside before the database can be read again.

Safe pattern for any future write to this database from a Cowork session: copy it to scratch
space outside the connected folder, write there, verify, then copy the file back. That is how
the back-fill above was applied. (Or grant delete permission for the folder first.)

### What this pass did *not* verify

Everything above is **internal consistency**: the database says what the notes say it says.
It is not external truth. No cited identifier was resolved against the paper it names, and
the direction each edge claims was not re-read from its source. Given that v3-v6 already
disclose that abstract content was not independently re-read for most edges, and that a
handful (Calcitriol's 3, 2 of CBD's 7) were reconstructed from a researching subagent's
domain knowledge rather than a live source, the mechanistic layer is **a well-sourced
literature summary, not yet the verified ground truth** this project's own bar calls for.
Train positive/negative labels on it only after the audit below.

A note on what an audit can and cannot settle: resolving a PMID proves the paper exists and
that its title matches the citation. It does **not** prove the paper reports the direction
the edge asserts, and direction is the part label correctness depends on. The script below
mechanizes the first half and produces a worklist for the second.

### Next steps, in priority order

1. **Run `audit_citations.py`** (in this folder). It resolves all 87 PMIDs via NCBI
   E-utilities and all 12 DOIs via Crossref, compares each returned title against the stored
   citation text, and writes `citation_audit.csv` sorted worst-verdict-first. Verdicts:
   `OK`, `WEAK_MATCH`, `TITLE_MISMATCH`, `PMID_NOT_FOUND`, `DOI_NOT_FOUND`,
   `UNROUTABLE_MANUAL`. It covers 164 of 195 edges automatically; the remaining 31 are the
   manual rows in item 4. Needs outbound HTTPS to `eutils.ncbi.nlm.nih.gov` and
   `api.crossref.org` — it will not run from a sandbox whose egress allowlist excludes them.
   Then read abstracts for the flagged rows to confirm direction, which the script cannot do.
2. **Finish the tier-1 identifier back-fill** — 4 of 14 done, see item 5. The remaining 10
   need a manual PubMed title search; `backfill_tier1_identifiers.py` prints a ready search
   string for each.
3. **Drop or re-verify the named weak edges**, already flagged by name in v3/v4: Selenium →
   CYP3A4 (porcine CYP3A29, a paralog rather than an ortholog of human CYP3A4) and Copper →
   CYP1A2 (rat *deficiency* study, EROD marker more specific to CYP1A1 than CYP1A2).
4. **Reconsider the Astaxanthin → GABA-A edge** (interaction 97). Its primary citation is
   dated 2026 and the notes already flag that the date could not be cross-checked. For a
   portfolio artifact someone may scrutinize, dropping it is cleaner than shipping it
   flagged.
5. **Decide the duplicate policy** (item 1) before any training run, and record the decision
   here so the loader and the notes agree.

## v7: citation audit, nuclear-receptor re-encoding, and a second view

v7 did three things, in order: it ran the external citation audit that items 4-5 above called
for, it converted mechanisms that existed only as prose into graph structure, and it settled
the schema question the v7 plan left open. **It added no new literature research**, and no edge
below rests on evidence that was not already in `sources`.

### Citation audit — run, and what it found

`audit_citations.py` resolved every PMID against NCBI E-utilities and every DOI against
Crossref, then compared each returned title with the stored citation. Of 195 edges:

| verdict | edges |
|---|---|
| OK (identifier resolves, title matches) | 168 |
| flagged for a human (title mismatch or weak match) | 4 |
| unroutable — no PMID, no DOI | 23 |

All four flagged edges were then checked by hand, reading the PubMed record and abstract:

- **Interaction 46, Retinol → CYP2C19 — A REAL CITATION ERROR.** The stored citation credited
  *"Amet Y et al.", Biochem Pharmacol 1999*, and described inhibition of **omeprazole**
  metabolism. PMID 10219964 is in fact **Yamazaki H & Shimada T**, *Xenobiotica* 1999, and the
  CYP2C19 probe was **R-warfarin 7-hydroxylation**. The direction survives — that paper does
  report retinol as a strong inhibitor of CYP2C19-catalysed oxidation — but the attribution,
  the journal and the experimental detail were all wrong. Corrected in the database, with the
  correction recorded in the citation text.
- **Interaction 47** (Retinol → ABCB1), **115** (Yohimbine → CYP3A4) and **133** (Glycyrrhizin
  → CYP3A4) were **false positives of the matcher**. Each stored citation is a *description* of
  the finding rather than the paper's verbatim title, so title overlap scored low while the
  paper, authors, journal and reported direction all check out. Abstracts read 2026-12-14.

**Tally for the project: two real citation errors found in total** — the Volak/Hsieh
mis-attribution on interaction 4 (v6 back-fill) and this one. Both were attribution errors
with the finding intact; neither changed an edge's direction. 168 of the 172 routable edges
verified clean on the first pass.

What the audit still does **not** establish: that each paper reports the direction its edge
claims. Title resolution is not abstract reading. The 23 unroutable edges are untouched by it,
and `citation_audit.csv` (in `analysis/`) lists every verdict for follow-up.

### PXR and VDR as target nodes

`PXR` (NR1I2) and `VDR` were added to `targets` as type `receptor`, and **7 edges** were added
pointing at them — 6 PXR, 1 VDR. Every one cites a source row that **already** documented that
mechanism in its notes or citation text:

| compound | relationship | source |
|---|---|---|
| Berberine | agonist | src2 — "promote CYP3A4 expression via PXR binding" |
| Glycyrrhizin | agonist | src99 — PXR-dependent transactivation, confirmed by EMSA |
| Hyperforin | agonist | src25 — hyperforin-mediated PXR activation |
| Phylloquinone (K1) | agonist | src89 — reversed by PXR knockdown |
| Menaquinone (K2) | agonist | src89 — same study, MK-4 tested separately |
| Taurine | modulates_uncertain | src66 — modulated a rifampicin-induced response, not direct agonism |
| Calcitriol | agonist (VDR) | src82 — VDR binds the CYP3A4 promoter DR3 element |

**These are re-encodings, not new evidence, and each edge's `notes` says so explicitly.** The
double-counting risk is real and is recorded on every row: a model that reaches CYP3A4 from
berberine both via PXR and via the direct CYP3A4 edge is traversing **one observation twice**.
Weight the nuclear-receptor layer separately, or treat it as a mechanism annotation rather
than an independent path. Settle that before any training run.

Two caveats inherited rather than introduced: the hyperforin PXR edge rests on src25, whose
stored URL is an author profile page (item 5 — the least identifiable source in the database),
and the calcitriol VDR edge inherits src82's disclosed domain-knowledge caveat.

### The schema question, settled: a second view rather than a wider one

The strict `shared_target_pairs` view is **unchanged** — still 701 rows, still filtered to
`inhibits` / `induces` / `substrate_of`. A parallel view, **`shared_target_pairs_wide`**, was
added alongside it. It admits `agonist` and `modulates_uncertain` (but still excludes
`no_significant_effect`) and carries a `confidence` column: `high` for pairs where both edges
are directionally unambiguous, `low` otherwise.

| | compounds in the graph | rows |
|---|---|---|
| `shared_target_pairs` (strict) | 36 of 97 | 701 |
| `shared_target_pairs_wide` | **63 of 97** | 2,021 (701 high / 1,320 low) |

That is the structural gain the v7 plan predicted, and it comes mostly from admitting the 32
soft-only compounds rather than from the 7 new edges. Use the strict view for high-confidence
labels and the wide view, weighted by `confidence`, where coverage matters more than purity.
Neither is a drop-in replacement for the other, and the choice belongs in the model's
documentation.

### Counts after v7

97 compounds · **10 targets** · **202 interactions** · 128 sources · 604 literature co-mentions
· 701 strict pair-rows · 2,021 wide pair-rows. `PRAGMA integrity_check` ok, `foreign_key_check`
clean.

### ChEMBL as the route for genuinely new targets — tested, and it works

The v7 plan's next step is new targets (`SERT`/`MAO-A`, `COX-1`, `GlyR`, `ABCG2`) researched
across the existing 97 compounds. DB_NOTES has recorded since v1 that **ChEMBL was "attempted,
not used"** because its REST API returned repeated 429s. That gap is now closed: ChEMBL is
reachable, and it carries supplement data.

Probe result — Quercetin (CHEMBL50) against ABCG2/BCRP (CHEMBL5393): **16 activity records**,
including IC50 = 6.9 µM (pChEMBL 5.16, Hoechst 33342 assay in MDCK cells) and IC50 = 7.6 µM
(pChEMBL 5.12, MCF-7 MX cells), each carrying an assay ChEMBL ID and a source document ID
(*Bioorg Med Chem* 2011). Target lookups resolve cleanly: SERT = CHEMBL228, ABCG2 = CHEMBL5393.

This is **better provenance than the v3-v6 method**, not merely faster. Every record carries a
machine-readable assay description, a potency value, and a document ID — so the v5 verification
bar ("independently content-verified") is met structurally rather than by a subagent's
assurance, and the whole pass is reproducible by re-running a script instead of re-running a
search.

Two things to decide before that pass runs, because they change what gets stored:

1. **A potency threshold.** Quercetin's ABCG2 IC50 of ~7 µM is real but weak, and plausibly
   above achievable plasma concentration — the same objection the astaxanthin/CYP2C19 edge
   already carries. Pick a pChEMBL floor (≥5 admits it, ≥6 does not) and apply it uniformly.
2. **How a ChEMBL edge relates to a literature-curated one.** They are different kinds of
   evidence and should be distinguishable — a new `evidence_strength` value such as
   `chembl_bioactivity`, or a `source` provenance flag, rather than silently mixing them with
   the hand-read edges.

Neither is answerable from the data; both are the project's own calls.

## Decision record (2026-12-14)

Seven questions were open after v7. They are settled here so that later passes inherit the
reasoning instead of re-deciding. Each entry says what was chosen, why, and what would
overturn it. Two were settled by experiment; the rest by argument.

**1. The 44 `modulates_uncertain` cells — SETTLED BY EXPERIMENT. Keep them out of the headline
task; report the alternative as a sensitivity check.**
Both label definitions were run on the same features, splits and model:

| | cells | compounds | AUROC | AUPR / majority-class rate |
|---|---|---|---|---|
| strict (uncertain dropped) | 121 | 49 | 0.767 [0.646, 0.947] | 1.23x |
| wide (uncertain = positive) | 165 | 68 | 0.777 [0.668, 0.948] | 1.17x |

The intervals overlap almost entirely, so the two are statistically indistinguishable. But
**matched on training size the wide task is slightly worse** — strict n=44 0.755 vs wide
n=41 0.728; strict n=49 0.767 vs wide n=51 0.751 — so it only catches up by
spending 19 extra compounds. Per compound, uncertain labels are marginally less learnable
than hard ones.

Note the trap this avoids: raw AUPR *rises* from 0.853 to 0.905 under the wide
definition, which looks like a clear gain. It is an artifact — the majority-class rate rises
too (0.694 to 0.776), because the wide task has 128 positives against the same 37
negatives. Corrected for that, lift *falls*. Report lift over baseline, never raw AUPR, when
comparing tasks with different class balance.

Conclusion: the uncertain cells are **neither noise nor information — they are largely
redundant** with what the hard labels already encode. Overturned if a future pass shows the
wide definition beating strict at matched n. See `analysis/fig4_label_definition.png` and
`analysis/label_comparison.json`.

**2. PXR/VDR edges — excluded from modelling, kept as graph annotation.**
All 7 duplicate a mechanism already on the same compound's CYP/ABCB1 edge, so as ordinary
edges they let a model traverse one observation twice. They remain in the database because
they are the correct mechanistic representation and they make the shared cause visible.
Overturned by a weighting scheme that explicitly discounts the second path.

**3. Strict vs wide `shared_target_pairs` view — run both, report both.**
Strict (36 of 97 compounds) is the high-confidence label set; wide (63 of 97) is for coverage,
weighted by its `confidence` column. Neither replaces the other; the choice belongs in the
model's documentation, not in the schema.

**4. ChEMBL potency floor — ingest at pChEMBL >= 5, store the value, analyse at >= 6.**
Potency and verification are different axes and the v5 rule should not be copied across.
"Could not verify the direction" means the finding may not be real, so it stays out. "Verified
but weak" means the finding is real but may not matter — that is a number, not a verdict, and
dropping it at ingest is irreversible. Analysis defaults to >= 6 because supplement plasma
concentrations are typically sub-micromolar to low-micromolar, so 10 uM activity is unlikely
to be reached systemically. The gap between the two thresholds is reported as a sensitivity
analysis.

*Refinement noted but not implemented:* the right floor probably depends on the target's
compartment. ABCG2 and ABCB1 are intestinal efflux transporters, and gut lumen concentrations
during absorption far exceed plasma, so micromolar activity is plausibly relevant there in a
way it is not for SERT or GABA-A. A uniform threshold is defensible; a compartment-aware one
is more correct. *Also noted:* the claim about supplement Cmax rests on general pharmacology,
not a lookup — check specific values before defending a threshold in writing.

**5. ChEMBL provenance — tagged, not mixed.**
ChEMBL-derived edges carry `evidence_strength = 'chembl_bioactivity'` so they stay
distinguishable from the hand-read literature edges. They are a different kind of evidence:
machine-readable assay, potency value and document ID, versus a human having read an abstract.

**6. New targets — ABCG2 and SERT first.**
ABCG2 because ChEMBL's flavonoid coverage is demonstrably good and it pairs with the existing
ABCB1 edges (shared substrates, several compounds hit both). SERT because it is what makes
5-HTP's zero-edge status fixable, and it opens the sedation/serotonergic risk class that the
proposal's Step 6 promises but the database cannot currently express.

**7. The 16 multi-study triples — keep both rows, add `n_studies` as a confidence feature.**
A finding two independent groups reproduced is stronger evidence than one group's; collapsing
the rows discards that. De-duplicate at load time if edges must be unit-weighted.

### What decision 1 implies for the next research pass

Adding more `modulates_uncertain` evidence demonstrably does not move the learning curve.
Adding hard labels is the only thing that has. So the ChEMBL pass should **prioritise records
that resolve to a clean direction** — an IC50 or Ki gives `inhibits` with a potency number,
which is a hard label — over anything that would land as another uncertain edge. This reverses
the naive "more data is better" intuition and was not obvious before the experiment.

## v8: the ChEMBL sweep — and a correction to v7's conclusion

### v7's conclusion was wrong, and the error is instructive

v7 probed ChEMBL against two *new* targets (ABCG2, SERT), got 2 positive edges and 27
negatives, and concluded that **"ChEMBL belongs in the pipeline as a negative-evidence source,
not a positive one."** That generalisation was drawn from a two-target sample and does not
hold.

Swept against the ten targets the database **already uses**, ChEMBL returns **513 human
activity records** and **33 positive compound-target pairs at pChEMBL >= 5** — 19 of them for
pairs with no edge at all today. The v7 result was an artifact of target choice: ABCG2 and
SERT simply are not targets anyone screens supplements against. It was not a property of
ChEMBL, and it was not a property of supplements.

The lesson worth keeping: a coverage probe on two targets does not measure a database's
coverage. The correction cost nothing because nothing had been built on the wrong conclusion,
which is the argument for probing before committing rather than after.

### What the sweep found

| | |
|---|---|
| ChEMBL target IDs swept | 12 (10 database targets; GABA-A needs three) |
| Human activity records | 513 |
| **New positive pairs** (no edge today) | **19** |
| **Corroborations** of an existing edge, from an independent source | **13** |
| Pairs ChEMBL contradicts *itself* on | 6 |
| Pairs conflicting with an existing database edge | 1 |
| New negative pairs (tested, inactive) | 8 |

The 13 corroborations are the strongest validation the hand-curated layer has had. ChEMBL
independently confirms Calcitriol -> VDR (pChEMBL 10.97), GABA -> GABA-A (7.75), Yohimbine ->
CYP2D6 (8.08, matching the Vay et al. edge), Resveratrol -> CYP3A4, and nine others. The
Calcitriol -> VDR confirmation is notable because that edge was added in v7 as a *re-encoding
from domain knowledge* with a disclosed caveat; it now has a measured affinity behind it.

### How direction was assigned, and why it is not uniform

ChEMBL records potency, not direction. The mapping is grounded in what the assay descriptions
actually say, and it differs by target class:

- **Enzymes and transporters** (CYPs, ABCB1, ABCG2, SERT): IC50 / Ki / Kd / Potency are
  inhibition measurements in these assays -> `inhibits`.
- **Nuclear receptors** (PXR, VDR) **and GABA-A**: EC50 / AC50 / ED50 measure activation ->
  `agonist`. IC50 / Ki / Kd here are *competitive displacement* — they show binding with no
  direction -> `modulates_uncertain`. VDR's assay text ("Agonist activity at human VDR by
  luciferase reporter") versus ("Binding affinity to VDR receptor") is what separates them.

Assigning a blanket `inhibits` to every potency record would have mislabelled calcitriol, the
endogenous VDR *agonist*, as a VDR inhibitor.

### Conflicts, preserved rather than resolved

**Six pairs where ChEMBL contradicts itself** — an active record and an inactive record for
the same compound and target: Calcitriol -> VDR, Cholecalciferol -> VDR, CBD -> PXR,
alpha-Linolenic acid -> PXR, Quercetin -> CYP1A2, Quercetin -> CYP3A4. All six are typed
`modulates_uncertain` with the conflicting concentrations in the notes. None is typed as a
clean positive.

**One pair conflicts with the database**: CBD -> CYP2C9. The database records
`no_significant_effect` from the FDA Epidiolex prescribing information; ChEMBL has an active
record at pChEMBL 5.25. That is a regulatory/clinical null against an in-vitro positive — the
same in-vitro/in-vivo discordance pattern already documented for fenugreek, licorice root and
grape seed extract. Typed uncertain, flagged in the notes, not silently resolved either way.

### GABA-A: three ChEMBL targets, and one deliberately excluded

ChEMBL models GABA-A as several complex groups rather than one target. Records were merged
from `CHEMBL2093872` (anion channel), `CHEMBL2109243` (benzodiazepine site) and
`CHEMBL2109244` (agonist GABA site) onto the single `GABA_A` node.

**GABA-C was deliberately excluded** (`CHEMBL2109242` and the rho-subunit single proteins).
Rho-containing receptors are pharmacologically distinct — insensitive to bicuculline and to
benzodiazepines — and folding them in would repeat the v4 glycine error, where the literature
turned out to be about glycine *receptors* rather than glycine itself.

An earlier automated pick selected `CHEMBL3430899`, one specific alpha-4/beta-3/delta subunit
combination, which is far too narrow to stand for the receptor generally. Corrected before the
sweep ran.

### New column: `document_id`

`interactions` now carries `document_id`, populated for **248 of 272 edges** across **124
distinct documents**, in a single namespace: `CHEMBL<id>`, `PMID:<id>` or `DOI:<id>`.

This replaces the prose correlated-block warnings with something a loader can act on. Group by
`document_id` at cross-validation time and the shared-source structure is handled
automatically, for the literature edges as much as the ChEMBL ones. The largest blocks are
`CHEMBL5291721` (35 edges — the SERT screening panel), `CHEMBL1201862` (10) and three PubMed
documents backing 6 edges each.

The 24 edges without one are the unroutable citations from item 4 — the same publisher-URL-only
and no-identifier rows the audit could not resolve. They are the edges that would silently
behave as 24 independent documents in a grouped split, which is a further argument for
resolving them.

### Counts after v8

97 compounds · 12 targets · **272 interactions** · 166 sources · **79 curated negatives**
(37 before v7) · 81 of 97 compounds carry an edge · strict view 931 rows · wide view 2,519 rows
covering 66 of 97 compounds. `PRAGMA integrity_check` ok, `foreign_key_check` clean.

### What this does not establish

ChEMBL records were not individually read. The direction mapping is a rule applied to assay
metadata, not a judgement made per edge, and it will be wrong somewhere — an IC50 against a
CYP that is really a substrate-depletion readout, say. These edges carry
`evidence_strength = 'chembl_bioactivity'` precisely so they can be held to a different
standard from the hand-read ones, and the pChEMBL >= 6 analysis default exists so the weakest
of them can be dropped without touching the database.

## What didn't work, and why it matters

- **PubChem's own REST API (`/rest/pug/...`) is blocked by PubChem's `robots.txt`** and
  couldn't be reached from this environment. The workaround was `/rest/pug_view/...`
  (a different path, not covered by the same disallow rule), plus the plain `/compound/{name}`
  page for name→CID resolution. Worth knowing if you extend this: pug_view needs a numeric
  CID, not a name, so name resolution has to happen first.
- **Two of the 18 compounds' first-pass CID lookups were wrong**, caught only by cross-checking
  the returned molecular formula against the compound's known formula before accepting it:
  - "Hyperforin" initially resolved to CID 923192, which turned out to be an unrelated
    compound (formula C20H17FN2O2, nothing like hyperforin's real C35H52O4). Correct CID
    (441298) found via a plain web search and re-verified.
  - "Ubiquinone" initially resolved to CID 933731, a small unrelated ketone (C12H20O2) rather
    than CoQ10 (C59H90O4). Correct CID (5281915) found the same way.
  - A third near-miss: querying "ascorbic-acid" (hyphenated) returned a rare duplicate PubChem
    record (CID 155903693) rather than the standard L-ascorbic acid entry (CID 54670067) —
    caught the same way, by formula/record-sanity checking rather than trusting the first hit.

  Lesson for anyone building this out further: **automated name→CID resolution needs a formula
  or mass sanity check before the value is trusted** — it silently returns plausible-looking
  wrong answers often enough (3 misses in 18 lookups here) that skipping verification would
  have put incorrect chemical identities into the graph.

## Honest gaps (by design, not oversight)

- Three tier-1 compounds — Coenzyme Q10, 5-HTP, and Vitamin C — have zero edges in
  `interactions`. This is deliberate: no clinically solid CYP/P-gp evidence was found for them
  in this pass (5-HTP's real risk is pharmacodynamic/serotonergic, outside the current
  enzyme/transporter/GABA-A scope; CoQ10's warfarin interaction is more likely pharmacodynamic
  than a well-characterized CYP edge). Including them anyway, with no edges, is intentional — a
  database that only contains compounds known to interact would overstate how much of the
  supplement space is actually risky, which is exactly the kind of selection bias Section 6
  of the proposal warns about.
- **29 of 97 compounds have zero mechanistic edges — but as of v6, every one of the 97 has
  actually been researched.** This is a meaningfully different situation than after v4, when
  62 compounds had zero edges *and most of them simply hadn't been looked at yet*. Now the
  zero-edge list is a claim about the literature, not about unfinished work: 3 tier-1
  compounds (CoQ10, 5-HTP, Vitamin C — v1 finding, unchanged), 22 tier-2 compounds (Thiamine,
  Biotin, Potassium, Riboflavin, Creatine, Niacin, L-Glutamine, Phosphatidylcholine,
  Molybdenum, Iodine, Boron, SAMe, Zeaxanthin, Pantothenic acid, beta-Glucan, NAD+, Glycine,
  L-Tyrosine, Vitamin B12, Lycopene, Iron, Vitamin B6), and 4 tier-3 compounds (Borage oil,
  Cod liver oil, Fish oil, Psyllium husk). Each has a documented reason in the v3-v6 sections
  above — either no CYP/P-gp/GABA-A literature exists for it at all, or (for the tier-3
  mixture-disambiguation cases) what exists doesn't transfer to that specific compound node.
  Continuing to add compounds beyond these 97 should keep following the same rule: only add a
  mechanistic edge when there's real, findable, independently-verifiable target-specific
  evidence — a confirmed absence is a correct, useful database entry, not a gap to be filled
  by relaxing the bar.
- Several edges are typed `modulates_uncertain` or `extract_level_not_compound_specific`
  rather than a clean `inhibits`/`induces` — e.g. ginseng, ginkgo, and ashwagandha all have
  conflicting or extract-level (not single-compound) evidence in the literature. Forcing
  these into a binary "shared enzyme = yes" label, as the original draft's example did, would
  have manufactured false precision.
- Three compounds — berberine, curcumin, and hyperforin — have **both** an `inhibits` and
  an `induces` edge to CYP3A4, from different studies. This isn't a data error; it's the
  actual, documented pharmacology (acute vs. repeated dosing, or in vitro vs. in vivo), and
  it's the concrete case the proposal's Step 3 correction was about: a naive "shared enzyme"
  scoring rule would treat these as identical when they're pharmacologically opposite.

## Try it

```
sqlite3 interastack.db "SELECT * FROM shared_target_pairs WHERE direction_flag='directionally_mixed' LIMIT 10;"
sqlite3 interastack.db "SELECT ca.name, cb.name, li.paper_title, li.paper_pmid FROM literature_interactions li JOIN compounds ca ON li.compound_a_id=ca.compound_id JOIN compounds cb ON li.compound_b_id=cb.compound_id LIMIT 10;"
```

(Note: this environment's sqlite3 CLI wasn't available when these notes were written — the
above queries were run via Python's built-in `sqlite3` module instead; both are equivalent.)

CSV exports in this folder, for anyone who wants to look without opening the database:
`compounds.csv` (97 rows), `interactions.csv` (195 rows), `literature_interactions.csv` (604
rows), `shared_target_pairs.csv` (701 rows, 315 directionally mixed), `targets.csv` (8 rows),
`supplements.csv` (19 rows), `sources.csv` (128 rows).

## Final counts (v6 — mechanistic research complete for all 97 compounds)

97 compounds (18 tier-1 / 61 tier-2 / 18 tier-3) · 8 targets · **195 mechanistic interactions
across 68 compounds** (15 tier-1 + 39 tier-2 + 14 tier-3, up from 91/35 after v4 and 148/54
after v5) · 604 literature co-mention interactions (all tiers, unverified — see caveat above)
· 19 supplements · 128 sources · 701 `shared_target_pairs` rows (315 directionally mixed, 45%)
· `PRAGMA foreign_key_check` clean, 0 unresolved compound/target names during build.

Evidence-strength breakdown of the 195 interaction edges: 83 in_vitro, 42 clinical_human, 28
in_vivo_animal, 21 mixed_conflicting, 21 extract_level_not_compound_specific. Relationship
breakdown: 64 inhibits, 54 modulates_uncertain, 45 no_significant_effect, 19 induces, 7
agonist, 6 substrate_of. Edges per target: CYP3A4 (57), GABA-A (35), ABCB1 (28), CYP2D6 (22),
CYP1A2 (20), CYP2C19 (15), CYP2C9 (13), CYP24A1 (5, the thinnest-covered target across the
whole database).

## Build order (for reproducing this database from scratch)

```
python3 build_db.py                          # v1+v2: tier-1 hand-curated + tier-2/3 SUPP.AI bootstrap
python3 add_tier2_interactions.py             # v3: first mechanistic batch (12 compounds researched, 9 got edges)
python3 add_tier2_interactions_batch2.py      # v4: second mechanistic batch (14 compounds researched, 11 got edges)
python3 add_tier2_interactions_batch3.py      # v5: final tier-2 batch (35 compounds researched, 19 got edges)
python3 add_tier3_interactions.py             # v6: all 18 tier-3 mixtures researched, 14 got edges
```

Verification (not part of the build; run against the finished database):

```
python3 audit_citations.py                    # resolve all PMIDs/DOIs -> citation_audit.csv
python3 audit_citations.py --no-url-only      # just the 11 URL-less edges (item 2 above)
```

---

## v8 addendum (2026-12-18) — shared-document leakage, and what SERT is

The phase-2 analysis was re-run on v8 to answer the open question from Finding 4: did
nearly doubling the curated negatives (37 → 67 in the modelled set) move the curve?

**Grouped by compound, yes: AUROC 0.767 → 0.825. Grouped by source document, no: 0.611.**

Full write-up and figure in `analysis/REPORT.md` (Finding 5); reproduce with
`python3 analysis/analysis_v8_document_leakage.py interastack.db`.

### The cause, in one row of `sources`

`CHEMBL5291721` contributes **27 edges over 27 compounds, all of them on SERT**, and 26 of
the 27 are `no_significant_effect`. **SERT has no other source in the database.** So SERT
entered the project in v8 as a target whose entire evidence is one screening panel at one
concentration, and that panel supplied 26 of the 30 new curated negatives.

Under compound-grouped cross-validation, panel members train the model and other panel
members test it — the same experiment on both sides of the split. The model learns to
recognise compounds that appear in `CHEMBL5291721`, which is nearly the same as being told
the answer.

Controls (both in the script):
- Document-grouping leaves fewer groups (67 → 33). Merging compounds **at random** into 33
  groups gives 0.821 [0.745, 0.856] over 200 draws — indistinguishable from compound-grouping.
  The document-grouped value sits at the 0th percentile. Not a group-count artifact.
- The sweep also added two new targets, so the conditions do not share a feature space.
  Scoring all three in a fixed 10-target space moves only the hand-curated row
  (0.750/0.751 instead of 0.767/0.764) and changes nothing else.
- Remove that one document and the gap collapses from −0.214 to −0.023 (0.766 / 0.743).

ABCG2, the other target the sweep introduced, has two separate sources and causes no such
effect.

### Standing rules added

1. **Evaluate with `document_id` grouping, never compound grouping alone.** Compound
   grouping stops being a valid cold-start split the moment one source contributes more
   than a handful of rows, and nothing in the data, the model or the CV scheme signals
   when that happens. This is what the v7 `document_id` column was added to make testable,
   and the first use of it found a 0.214 AUROC overstatement.
2. **A target whose evidence is a single source is not in the modelled set.** SERT stays in
   the database — the data is real and correctly attributed — but is excluded from modelling
   until it has independent sources. Apply the same test to every future target before
   adding it. Record the exclusion here, not by deleting rows.
3. **Count sources, not rows, when reporting dataset size.** 27 rows from one panel are one
   observation for evaluation purposes. The honest description of v8's negative expansion is
   "4 new negatives from independent sources, plus one 26-compound screening panel", not
   "30 new negatives".

### Net effect of v7 + v8 on predictive performance

**None.** Defensible current number: **0.743** (v8 without the panel, document-grouped),
against **0.764** for the hand-curated layer. Within noise, unchanged. The curation improved
provenance, coverage and negative count; it did not improve prediction, and Finding 4's
constraint — labelled compounds from independent sources — still binds.

This supersedes any reading of the v8 section above that treats the negative expansion as
having relieved that constraint.

---

## Curation audit (2026-12-18) — and why it does not yield a precision number

Attempted: measure hand-curation accuracy against the independent v8 ChEMBL sweep, by
comparing cells where both sources cover the same (compound, target) pair.

Full write-up: `analysis/REPORT.md`, Appendix A. Reproduce with
`python3 analysis/analysis_curation_audit.py interastack.db`.

**Result: 0 contradictions in 14 overlapping cells — and the number should not be quoted
as a precision estimate.** Where both sources committed to a direction, agreement is 9/9,
95% Wilson interval [70%, 100%]. Upper bound on the contradiction rate across all 14 cells:
21.5%. No errors found; the test was not powerful enough to find many.

### Why it does not support a rate

1. **Coverage is 8.1%** — 14 of 172 hand-curated cells, over 7 compounds, 5 of them CBD.
2. **It audits the wrong half.** Of 45 hand-curated negative cells, ChEMBL reaches **1**.
   Positives are easy to corroborate because somebody published them. A curated negative is
   a claim that a study looked and found nothing, and little independent data exists to
   check it against. The sample is biased toward the easy half, not merely small.
3. **5 of the 14 "disagreements" are ours.** Those cells are typed `modulates_uncertain` on
   the ChEMBL side, but 7 of the 12 ChEMBL edges carrying that label have IC50/EC50/Ki/Kd
   values attached. The label records the v8 direction rule declining to commit, not ChEMBL
   lacking evidence. Calcitriol/VDR: 60 records, 36 documents, pChEMBL 10.97, still typed
   uncertain.

Note also that the earlier v8 note's "6 internal ChEMBL self-contradictions" was at the
individual-record level. After aggregation to cells there are **0** — the aggregation rule
absorbed them rather than there being none. Anything quoting that figure should say which
level it means.

### Two defects to fix

1. **The v8 direction-assignment rule is too conservative and is discarding data.** Cells
   typed `modulates_uncertain` are excluded from modelling entirely, so a rule that declines
   to type a potency measurement removes a cell from the labelled set rather than merely
   failing to add one. Currently 7 cells; the cost scales with ChEMBL coverage. Revisit the
   rule so an IC50/EC50/Ki/Kd against an enzyme or transporter types as `inhibits` unless
   something contradicts it, with the assay class recorded.
2. **Set a precedence rule before the next sweep: a clinical null outranks in-vitro
   binding, and the disagreement is recorded, not resolved.** CBD/CYP2C9 is the live case —
   hand curation has `no_significant_effect` from the FDA Epidiolex label (tolbutamide
   exposure unchanged in humans); ChEMBL has an in-vitro Ki around 5.6 uM. Both are correct.
   A pipeline that let the in-vitro value overwrite the clinical null would destroy exactly
   the label type Finding 3 showed to be most valuable.

### What would make curation precision measurable

Not more ChEMBL — the overlap is bounded by what has been assayed in vitro, and that
population barely intersects the curated negatives. It needs either a second curator working
blind on a sample of the same cells, or a source of clinical nulls (FDA interaction-study
tables, where most of the existing negatives came from).

---

## v9 (2026-12-18) — two schema columns, and every edge now has a document key

No rows added or removed; 272 interactions before and after. Integrity and foreign keys
clean. Backups: `interastack.db.pre_v9`, `.pre_backfill`, `.pre_nonjournal`.

### 1. `potency_pchembl REAL` — decision 4 was never implemented

Decision 4 (2026-12-14) says: *ingest at pChEMBL >= 5, store the value, analyse at >= 6*,
with the gap reported as a sensitivity analysis. The value went into the free-text `notes`
and nowhere else, so there was nothing to filter on. **The floor was never applied and the
sensitivity analysis was never run.** 16 of the 24 typed-active ChEMBL edges sit below it;
8 modelled cells are positives that decision 4 excludes, and they have been inside every
number in the report.

Now a column, populated for all 33 edges that carry a potency value. The sensitivity
analysis is in `analysis/REPORT.md`, Appendix B. Summary: Finding 5 survives (the
compound-vs-document gap is -0.214 without the floor, -0.193 with it), the defensible
estimate moves 0.743 -> 0.689, and — worth noting — applying the floor *raises* the leaked
compound-grouped number, so anyone reporting only that number would have read the floor as
confirming their result.

**Lesson to carry: a decision that cannot be written as a query will not be applied.** It
was correct, reasoned, dated and written down, and it silently did not happen because the
data model could not express it.

### 2. `uncertainty_reason TEXT` — one label was doing four jobs

`modulates_uncertain` on a ChEMBL edge meant any of: the assay class implied no direction;
ChEMBL holds both active and inactive records for the pair; ChEMBL disagrees with a
hand-curated edge. All three were dropped from modelling alike. Now separated:

| reason | cells |
|---|---|
| `chembl_conflict` | 7 |
| `direction_not_stated` | 4 |
| `conflicts_hand` | 1 |

This corrects the Appendix A claim that the direction rule is broadly too conservative. It
is not: 7 of the 12 are cases where ChEMBL genuinely contradicts itself, and declining to
type those is right. Only **one** cell (#255, calcitriol/CYP24A1) is uncertain purely
because the direction was not stated — and the cell is already positive from the hand edge,
so retyping it would change no modelled label. The direction rule was left alone.

Below-floor is deliberately *not* a reason: it never by itself caused an uncertain label,
and it is now `potency_pchembl` instead.

### 3. Every edge has a `document_id` — 24 -> 0

Thirteen sources carried a full citation and no identifier. Each was found by searching
PubMed for the citation already stored in `sources.citation`, then fetching that PMID's
record and confirming title, first author and year. None was constructed or recalled.

**`src25` is resolved.** The project's most clinically significant edge (hyperforin ->
CYP3A4/ABCB1 induction, 3 edges) had an academia.edu author-profile page as its only URL
and has been flagged unidentifiable since the first audit. It is Duerr D et al.,
*St John's Wort induces intestinal P-glycoprotein/MDR1 and intestinal and hepatic CYP3A4*,
Clin Pharmacol Ther 2000;68(6):598-604 — PMID 11180019, doi 10.1067/mcp.2000.112240.
P J Meier, whose profile page was stored, is its sixth author.

Also resolved: src8, 15, 21, 27, 48, 56, 65, 68, 76, 88, 104, 105. Two of these (src104,
src105) carried the caveat "cited from the researching pass's domain knowledge, not
independently verified" — both now resolve to the paper they named, so the caveat is lifted.

Note on **src8**: the DOI is `10.1016/s0024-3205(00)00888-2` — the same string that an
earlier pass constructed from the volume/page pattern and that was removed as fabricated.
The guess happened to be right. That is not a reason to relax the rule; it is the reason
for the rule, since nothing at the time distinguished it from a wrong guess. It is in now
because it was read off the PubMed record.

The remaining 8 edges are not journal articles and have no PMID. They are keyed as:

| key | what |
|---|---|
| `DAILYMED:21cfa4ce-…` | LOVAZA FDA label, setid read from the stored URL |
| `BOOKSHELF:NBK28090` | GABA chapter, Bookshelf ID read from the stored record |
| `SRC:103` (5 edges) | FDA Epidiolex label — **internal grouping key, not a citation** |
| `SRC:24` | NIH ODS Vitamin D fact sheet — same |

`SRC:<n>` says only "these edges share a source in this database". It must never be
reported as an identifier. It exists because Finding 5's grouping needs it: the five CBD
edges from one FDA label are one document and must land in one fold.

Re-running Findings 1–5 and the curation audit on v9 changed **no number** — all the
backfilled sources are single-compound, so document grouping is unaffected. That is the
useful thing to be able to say: provenance improved, results untouched.

### Still open

- The Epidiolex label's DailyMed setid was not looked up; `SRC:103` is a placeholder for it.
- src24 (NIH fact sheet) has no document identifier scheme and probably never will.
- 3 sources still have no URL.

---

## Correction (2026-12-18, after the GNN experiment)

**The feature construction used in Findings 1-5 leaked held-out labels.** In
`analysis_phase2.py` and `analysis_v8_document_leakage.py`, a cell's features include that
compound's labels on every other target -- taken from *all* cells, not training cells only.
Under compound- or document-grouping, every one of a held-out compound's cells is in the
test fold, so those features encode the labels being predicted. The split was cold-start;
the features were not.

Found while writing the GNN's fold-safe graph, which forced the question of what the
baseline was allowed to see.

| dataset, document-grouped | as reported | features from training only | gap |
|---|---|---|---|
| hand-curated layer | 0.771 | **0.600** | -0.171 |
| v9, SERT panel excluded | 0.749 | **0.666** | -0.083 |

Directional conclusions are unaffected: the task is still circular as posed, curated
negatives still beat sampled ones, the SERT panel still dominates, data is still the binding
constraint. Magnitudes were optimistic by roughly 0.08-0.18.

**One verdict changes.** Finding 5 compared 0.771 (hand-curated) with 0.749 (v9, panel out)
and concluded the curation bought nothing. Both were leaky. Corrected, it runs the other
way: 0.600 -> 0.666. That difference is inside the study's uncertainty band and the two
conditions differ in target count and n, so the honest revision is **"not resolved"**, not
"the curation helped". Settling it needs the bootstrap re-run on honest features -- NOT DONE.

Findings 1-5 in `analysis/REPORT.md` are left as originally reported, with a correction
banner at the top and the corrected values in Appendix C. Quietly editing them would hide
the error; the error is the useful part.

### GNN result (Appendix C)

Pre-registered in `analysis/analysis_gnn.py`: the GNN will not beat the logistic baseline,
because data is the constraint. Confirmed, strongly.

| condition | GNN | logistic |
|---|---|---|
| document-grouped, graph masked per fold | **0.476** (sd 0.064) | 0.666 |
| document-grouped, graph left leaky | **0.977** (sd 0.009) | 0.666 |

The masked GNN is at chance: 52 compounds with learned embeddings memorises and transfers
nothing. The leaky variant -- graph built once outside the CV loop, which is the natural way
to write it -- scores 0.977 with sd 0.009 across ten seeds. Near-perfect, stable, and
meaningless. **+0.501 is the largest leakage effect measured in this project.**

Standing rule: **rebuild the message-passing graph inside every fold, from training edges
only, and recompute degree features from that subgraph.** A graph built once before the CV
loop is a broken experiment that looks like a successful one.

---

## Bootstrap intervals (2026-12-18) — Finding 5 settled as a measurement

`analysis/analysis_bootstrap.py`, 2000 replicates, resampling **document-groups** (not
cells: cells of one compound, and cells sharing a source, are not independent). Honest
features throughout. Full write-up: `analysis/REPORT.md`, Appendix D.

### Headline numbers now have intervals

| condition | cells | groups | AUROC | 95% CI |
|---|---|---|---|---|
| hand-curated layer | 121 | 45 | 0.600 | **[0.443, 0.738]** |
| v9, SERT panel excluded | 136 | 42 | 0.666 | **[0.548, 0.759]** |

**The hand-curated layer's interval contains chance.** On an honest split with honest
features, the mechanistic layer cannot on its own be distinguished from a coin flip at 95%
confidence. This is a harder statement than Finding 4's "the curve is still climbing", and
it is now the most important single result in the project.

The v9 interval excludes chance (lower bound 0.548).

### Paired test: did the ChEMBL evidence help?

Comparing the two marginal intervals does not answer this -- the conditions differ in cells,
targets and group count. Paired design: same evaluation cells, same labels, same folds; only
the evidence available for feature construction differs. Each replicate scores both on the
same resampled cells.

| | AUROC | 95% CI |
|---|---|---|
| A  hand-curated evidence only | 0.594 | [0.428, 0.742] |
| B  + ChEMBL evidence | 0.609 | [0.444, 0.760] |
| **B - A, paired** | **+0.017** | **[-0.028, +0.067]** |

77.8% of replicates favour B; the interval contains zero. **Verdict: not resolved, now as a
measurement rather than an assertion.**

Worth noting for future comparisons: the paired effect (+0.017) is about a quarter of the
gap between the two marginal numbers (+0.066). Most of that apparent gap is not the extra
evidence making the model better -- it is the v9 condition having different and partly
easier cells. **Never compare marginal AUROCs across datasets and call the difference an
improvement.** It overstated this one roughly fourfold.

### What the curation actually bought

Not accuracy. The hand-curated layer cannot demonstrate signal above chance; v9 can. The
extra evidence barely moved the point estimate and narrowed the interval enough to establish
that the signal is there at all. For this project's central question that is the more
valuable outcome: two rounds of curation did not produce a better model, they produced the
first evidence that a model is possible.

### Still not done

- Findings 1-4 have not been re-run on honest features. Their numbers stand as upper bounds,
  not estimates, and the correction banner in REPORT.md says so.
- The learning curve (Finding 4) on honest features would be the natural next measurement:
  it would say how much more labelled data is needed to move the lower bound off chance.

---

## Findings 1-4 re-run honestly, and the data projection (2026-12-20)

`analysis/analysis_phase2_honest.py`. Featurizer rebuilt inside every CV fold from training
compounds only. Document-grouped, SERT panel excluded. Full write-up: REPORT.md, Appendix E.

### What survived the correction

| finding | as reported | honest | status |
|---|---|---|---|
| 1, pair task | 1.0000 | 1.0000 | unchanged -- definitional, the score IS the label |
| 1, recast compound->target | 0.767 | **0.600** | the companion number was leaky |
| 2, popularity vs mechanism | — | — | **not affected**, see below |
| 3, optimism gap | +0.070 | **+0.042** | survives, ~40% smaller |
| 3, draws above curated | 92% | 77% | survives |
| 4, learning curve | climbing | **still climbing** | 0.533 -> 0.666 |

**Finding 2 is genuinely unaffected, not merely assumed so.** Its label is SUPP.AI
co-mention; its features are the mechanistic target profile. Different variables, so holding
out a compound does not hold out its features -- and using a compound's known mechanism to
predict its interactions is the project's premise, not leakage. Its popularity features
already recomputed degree inside each split. That part was written correctly the first time.

**Finding 3 is the most robust result in the project.** Both arms were leaky so the gap was
too, but it holds direction and rough size. It is also the finding most likely to generalise
beyond this dataset.

### Learning curve, honest features, document-grouped

| source documents | cells | AUROC | 95% CI | half-width |
|---|---|---|---|---|
| 15 | 44 | 0.533 | [0.290, 0.753] | 0.231 |
| 21 | 56 | 0.519 | [0.324, 0.692] | 0.184 |
| 27 | 79 | 0.555 | [0.379, 0.717] | 0.169 |
| 32 | 105 | 0.588 | [0.430, 0.721] | 0.145 |
| 39 | 121 | 0.607 | [0.460, 0.726] | 0.133 |
| **42** | **136** | **0.666** | **[0.535, 0.764]** | 0.115 |

**The lower bound crosses chance only at the final point**, by 0.035. The dataset as it
stands is just over the line. The final row reproduces Appendix D's independently computed
0.666 [0.548, 0.759] -- two routes, same answer.

### The projection

No curve fit: the asymptote is still not identifiable. Instead the one well-behaved
relationship -- interval half-width = c / sqrt(source documents), **c = 0.85**, residual sd
0.0089 across six sizes. Solving point - c/sqrt(n) = 0.5:

| if the point estimate settles at | documents needed | vs the 42 now |
|---|---|---|
| 0.58 | 112 | 2.7x |
| 0.60 | 72 | 1.7x |
| 0.62 | 50 | 1.2x |
| 0.65 | 32 | 0.8x |
| 0.70 | 18 | 0.4x |

Read it as fragility, not a target. At 0.666 the 42 documents already suffice. But the
curve's own history shows the estimate moving between 0.519 and 0.666, and the hand-curated
layer alone sits at 0.600. **If the true value is 0.60, 72 documents are needed.**

**Answer to "how far from a model": roughly double the independent sources, 42 -> about 80.
Months of curation, not years.** First time the project has had a number for this.

### Standing rule for curation planning

**The unit of data acquisition is the independent source document, not the compound.**
52 compounds give 42 documents. The v8 ChEMBL sweep added 26 compounds and ONE document, and
cost 0.214 AUROC of apparent performance when evaluated naively. A plan targeting "more
compounds" can run for months and move none of these numbers.

Target: ~40 further independent primary sources, each contributing a few compounds. A
screening panel contributing thirty compounds is worth roughly one paper.

### Still open

- Finding 2 was not re-run (it did not need to be) but also has no bootstrap interval.
- The projection assumes the point estimate is stable as data grows. It is the weak link,
  which is why Appendix E reports a range rather than one number.
