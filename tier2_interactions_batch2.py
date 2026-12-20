# v4 update: second batch of tier-2 mechanistic edges, researched the same way as the v3
# batch (tier2_interactions.py) -- 14 parallel targeted-literature-search passes, one per
# compound, same anti-fabrication / no-forced-evidence instructions. See DB_NOTES.md for the
# full v4 writeup and the same "well-sourced summary, not line-by-line fact-checked" caveat
# that applies to v3.
#
# Compounds researched this round: Calcium, L-Arginine, Copper, DHA, L-Tryptophan,
# L-Carnitine, Glycine, L-Lysine, Taurine, L-Tyrosine, L-Cysteine, alpha-Linolenic acid (ALA),
# Magnesium, Cyanocobalamin (Vitamin B12).
#
# Zero-edge honest gaps this round: Glycine (all crosstalk/GlyR literature, nothing GABA-A-
# specific), L-Tyrosine (only unrelated tyrosine-kinase-inhibitor drugs and receptor-residue
# phosphorylation studies turned up), Cyanocobalamin/Vitamin B12 (only a non-human,
# pesticide-stress zebrafish finding turned up -- too indirect/non-human to include, matching
# the "don't force weak evidence" rule applied throughout this project).

NEW_SOURCES = [
    # 0
    ("Kanemoto Y et al., \"Transcriptional Regulation of 25-Hydroxyvitamin D-24-Hydroxylase "
     "(CYP24A1) by Calcemic Factors in Keratinocytes.\" J Nutr Sci Vitaminol 2021. "
     "PMID 34980721. High-calcium/high-phosphate treatment did NOT induce CYP24A1 in human "
     "keratinocytes (unlike 1,25(OH)2D3, which strongly did).",
     "https://pubmed.ncbi.nlm.nih.gov/34980721/"),
    # 1
    ("Inoue M, Oomura Y, Yakushiji T, Akaike N. \"Intracellular calcium ions decrease the "
     "affinity of the GABA receptor.\" Nature 1986. PMID 2431316.",
     "https://pubmed.ncbi.nlm.nih.gov/2431316/"),
    # 2
    ("Shen KZ, Cox BA, Johnson SW. \"L-arginine potentiates GABA-mediated synaptic "
     "transmission by a nitric oxide-independent mechanism in rat dopamine neurons.\" "
     "Neuroscience 1997;79(3):499-511. PMID 9219930.",
     "https://pubmed.ncbi.nlm.nih.gov/9219930/"),
    # 3
    ("McGee TP, Houston CM, Brickley SG. \"Copper Block of Extrasynaptic GABAA Receptors in "
     "the Mature Cerebellum and Striatum.\" J Neurosci 2013;33(33):13431-13435. "
     "PMID 23946400.",
     "https://pubmed.ncbi.nlm.nih.gov/23946400/"),
    # 4
    ("Sharonova IN et al., \"Interaction between copper and zinc at GABAA receptors in "
     "acutely isolated cerebellar Purkinje cells of the rat.\" Br J Pharmacol 2000. "
     "PMID 10864892.",
     "https://pubmed.ncbi.nlm.nih.gov/10864892/"),
    # 5
    ("Johnson WT, Smith TB. \"Copper deficiency increases cytochrome P450-dependent "
     "7-ethoxyresorufin-O-deethylase activity in rat small intestine.\" Proc Soc Exp Biol Med "
     "1994;207(3):302-308. PMID 7800686. CAVEAT: EROD activity is more specific to CYP1A1 "
     "than CYP1A2; tested deficiency, not supplementation; rat intestine, not human.",
     "https://pubmed.ncbi.nlm.nih.gov/7800686/"),
    # 6
    ("Yao HT, Chang YW, Lan SJ, Chen CT, Hsu JT, Yeh TK. \"The inhibitory effect of "
     "polyunsaturated fatty acids on human CYP enzymes.\" Life Sciences 2006. PMID 16978661.",
     "https://pubmed.ncbi.nlm.nih.gov/16978661/"),
    # 7
    ("Crovella S, Ouhtit A, Rahman SM, Rahman MM. \"Docosahexaenoic Acid, a Key Compound for "
     "Enhancing Sensitization to Drug in Doxorubicin-Resistant MCF-7 Cell Line.\" Nutrients "
     "2023;15(7):1658. Cancer cell line context, not baseline/oral-supplement pharmacology.",
     None),
    # 8
    ("Hamano H, Nabekura J, Nishikawa M, Ogawa T. \"Docosahexaenoic acid reduces GABA "
     "response in substantia nigra neuron of rat.\" J Neurophysiol 1996. PMID 8867135.",
     "https://pubmed.ncbi.nlm.nih.gov/8867135/"),
    # 9
    ("Daniel WA, Haduch A, Bromek E, Kuban W. \"The Engagement of Cytochrome P450 Enzymes in "
     "Tryptophan Metabolism.\" Metabolites 2023;13(5):629. States tryptophan \"is not a "
     "direct substrate of cytochrome P450 in animals and humans\" (review-level synthesis, "
     "not a single per-isoform experiment).",
     "https://doi.org/10.3390/metabo13050629"),
    # 10
    ("Wu C, Gopal KV, Moore EJ, Gross GW. \"Antioxidants l-carnitine and d-methionine "
     "modulate neuronal activity through GABAergic inhibition.\" J Neural Transm "
     "2014;121:683-693. DOI 10.1007/s00702-014-1170-x.",
     "https://doi.org/10.1007/s00702-014-1170-x"),
    # 11
    ("Nakamura M, Nagamine T. \"Pituitary gamma-aminobutyric acid receptor stimulation by "
     "carnitine may be a new strategy for antipsychotic-induced hyperprolactinemia.\" "
     "Psychiatry Clin Neurosci 2017. PMID 28569425. Small (n=17), open-label/uncontrolled; "
     "GABA-A vs. B/C subtype not specified.",
     "https://pubmed.ncbi.nlm.nih.gov/28569425/"),
    # 12
    ("Chang YF, Gao XM. \"L-lysine is a barbiturate-like anticonvulsant and modulator of the "
     "benzodiazepine receptor.\" Neurochem Res 1995;20(8):931-937. PMID 8587651.",
     "https://pubmed.ncbi.nlm.nih.gov/8587651/"),
    # 13
    ("\"Enhancement of benzodiazepine receptor binding by L-lysine is chloride-dependent and "
     "due to increase in binding affinity.\" Eur J Pharmacol 1989. PMID 2560434. Likely "
     "same research group as source 12, in vitro follow-up/precursor study.",
     "https://pubmed.ncbi.nlm.nih.gov/2560434/"),
    # 14
    ("Kletke O, Gisselmann G, May A, Hatt H, Sergeeva OA. \"Partial Agonism of Taurine at "
     "Gamma-Containing Native and Recombinant GABAA Receptors.\" PLOS ONE 2013. "
     "DOI 10.1371/journal.pone.0061733.",
     "https://doi.org/10.1371/journal.pone.0061733"),
    # 15
    ("Jia F, Yue M, Chandra D, Keramidas A, Goldstein PA, Homanics GE, Harrison NL. \"Taurine "
     "Is a Potent Activator of Extrasynaptic GABAA Receptors in the Thalamus.\" J Neurosci "
     "2008. PMID 18171928.",
     "https://pubmed.ncbi.nlm.nih.gov/18171928/"),
    # 16
    ("Shumyantseva VV et al., \"Taurine modulates catalytic activity of cytochrome P450 "
     "3A4.\" Biochemistry (Moscow) 2015;80(3):366-373. Immobilized-enzyme electrochemical "
     "biosensor assay -- a different assay type from conventional microsomal inhibition "
     "assays; treat as lower-confidence for translating to whole-organism effects.",
     None),
    # 17
    ("\"Taurine modulates induction of cytochrome P450 3A4 mRNA by rifampicin in the HepG2 "
     "cell line.\" Adv Exp Med Biol 2002. PMID 12431788.",
     "https://pubmed.ncbi.nlm.nih.gov/12431788/"),
    # 18
    ("Beltran Gonzalez AN, Vicentini F, Calvo DJ. \"Negative modulation of the GABAA rho1 "
     "receptor function by l-cysteine.\" J Neurochem 2018. PMID 29023772. NOTE: tests the "
     "rho1/GABA-C-like subtype specifically, not the more common synaptic GABA-A subtypes.",
     "https://pubmed.ncbi.nlm.nih.gov/29023772/"),
    # 19
    ("Lee YK, Han SY, Chin YW, Choi YH. \"Effects of cysteine on the pharmacokinetics of "
     "paclitaxel in rats.\" Arch Pharm Res 2012;35:509-516. Single-dose oral cysteine did "
     "NOT inhibit hepatic/intestinal CYP3A or P-gp-mediated efflux (7-day dosing raised "
     "paclitaxel AUC, but via enhanced GI absorption, not CYP3A4/P-gp).",
     None),
    # 20
    ("Pidoplichko VI, Figueiredo TH, Braga MFM, Pan H, Marini AM. \"Alpha-linolenic acid "
     "enhances the facilitation of GABAergic neurotransmission in the BLA and CA1.\" Exp "
     "Biol Med 2023. PMID 37208920. Effect abolished by a TrkB inhibitor -- indirect, via "
     "ASIC1a/BDNF-TrkB signaling, not direct ALA-to-GABA-A-receptor binding.",
     "https://pubmed.ncbi.nlm.nih.gov/37208920/"),
    # 21
    ("\"Magnesium potentiation of the function of native and recombinant GABA(A) "
     "receptors.\" NeuroReport 2001. PMID 11447329. NOTE: author list could not be "
     "independently re-verified in this pass; PMID and finding direction confirmed via "
     "search.",
     None),
    # 22
    ("Poleszak E. \"Benzodiazepine/GABA(A) receptors are involved in magnesium-induced "
     "anxiolytic-like behavior in mice.\" Pharmacol Rep 2008;60(4):483-489. PMID 18799816. "
     "Indirect (behavioral pharmacology): flumazenil blocked magnesium's anxiolytic-like "
     "effect; magnesium synergized with benzodiazepines.",
     "https://pubmed.ncbi.nlm.nih.gov/18799816/"),
]

# (compound_name, target_symbol, relationship, mechanism_type, evidence_strength, source_idx, notes)
NEW_EDGES = [
    # --- Calcium (ion/element) ---
    ("Calcium (ion/element)", "CYP24A1", "no_significant_effect", "pharmacokinetic",
     "in_vitro", 0,
     "Human keratinocytes: high-calcium treatment did not induce CYP24A1, unlike active "
     "vitamin D which strongly did in the same assay -- a real, useful negative result."),
    ("Calcium (ion/element)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vitro", 1,
     "Elevated INTRACELLULAR free Ca2+ (a second messenger, not directly equivalent to "
     "dietary/blood calcium level) suppressed GABA-A chloride conductance in bullfrog "
     "sensory neurons -- real electrophysiology, but the link to oral calcium supplementation "
     "specifically is indirect; hence uncertain rather than a clean label."),

    # --- L-Arginine ---
    ("L-Arginine", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vitro", 2,
     "Enhanced GABA-A- and GABA-B-mediated currents in rat dopamine neurons; effect persisted "
     "without nitric oxide involvement and mimicked GABA-reuptake inhibitors, suggesting "
     "L-arginine acts indirectly (via GABA transport) rather than by binding the receptor "
     "directly. Single 1997 rodent study, no known human follow-up."),

    # --- Copper (ion/element) ---
    ("Copper (ion/element)", "GABA_A", "inhibits", "pharmacodynamic", "in_vitro", 3,
     "Cu2+ selectively blocks extrasynaptic delta-subunit GABA-A receptors at nanomolar "
     "concentrations (IC50 ~65nM) in mouse cerebellum/striatum, reducing tonic inhibition -- "
     "a clean, well-characterized direct channel-block mechanism."),
    ("Copper (ion/element)", "GABA_A", "inhibits", "pharmacodynamic", "in_vitro", 4,
     "Corroborating study: Cu2+ produces high-affinity, voltage-independent block of GABA-A "
     "currents in rat cerebellar Purkinje cells, at a site overlapping but distinct from "
     "zinc's."),
    ("Copper (ion/element)", "CYP1A2", "modulates_uncertain", "pharmacokinetic",
     "in_vivo_animal", 5,
     "WEAKEST edge in this batch, kept for completeness: copper-deficient rats showed 9x "
     "higher intestinal EROD activity (a marker more specific to CYP1A1 than CYP1A2) via "
     "increased reductase activity, not increased CYP450 protein. Tested deficiency, not "
     "supplementation, and the isoform match to human CYP1A2 is uncertain -- first candidate "
     "to re-verify or drop in any downstream use."),

    # --- Docosahexaenoic acid (DHA) ---
    ("Docosahexaenoic acid (DHA)", "CYP2C9", "inhibits", "pharmacokinetic", "in_vitro", 6,
     "Competitively inhibited human CYP2C9 in vitro, among the strongest of the "
     "polyunsaturated fatty acids tested (with arachidonic acid and EPA). Same study also "
     "reported weaker/secondary inhibition of CYP1A2, CYP2D6, and CYP3A4, not added as "
     "separate edges here since magnitude wasn't detailed by the researching pass -- see "
     "DB_NOTES.md."),
    ("Docosahexaenoic acid (DHA)", "CYP2C19", "inhibits", "pharmacokinetic", "in_vitro", 6,
     "Same study as CYP2C9 above -- DHA also competitively inhibited human CYP2C19 in vitro."),
    ("Docosahexaenoic acid (DHA)", "ABCB1", "modulates_uncertain", "pharmacokinetic",
     "in_vitro", 7,
     "Down-regulated P-glycoprotein gene expression in doxorubicin-resistant MCF-7 cancer "
     "cells, increasing intracellular drug accumulation -- real and compound-specific, but a "
     "cancer-cell-line context rather than baseline/oral-supplement pharmacology."),
    ("Docosahexaenoic acid (DHA)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vivo_animal", 8,
     "5 uM DHA reduced bicuculline-sensitive GABA-A currents by ~50% in rat substantia nigra "
     "neurons (ex vivo patch-clamp) -- direct modulation of the chloride channel."),

    # --- L-Tryptophan ---
    ("L-Tryptophan", "CYP3A4", "no_significant_effect", "pharmacokinetic",
     "mixed_conflicting", 9,
     "Review-level statement (not a single per-isoform kinetic experiment): tryptophan is "
     "not a direct substrate of cytochrome P450 in animals and humans."),
    ("L-Tryptophan", "CYP2D6", "no_significant_effect", "pharmacokinetic",
     "mixed_conflicting", 9,
     "Same review-level source as CYP3A4 above."),
    ("L-Tryptophan", "CYP2C9", "no_significant_effect", "pharmacokinetic",
     "mixed_conflicting", 9,
     "Same review-level source as CYP3A4 above."),
    ("L-Tryptophan", "CYP2C19", "no_significant_effect", "pharmacokinetic",
     "mixed_conflicting", 9,
     "Same review-level source as CYP3A4 above."),
    ("L-Tryptophan", "CYP1A2", "no_significant_effect", "pharmacokinetic",
     "mixed_conflicting", 9,
     "Same review-level source as CYP3A4 above. CYP24A1 intentionally excluded -- the review's "
     "scope is general xenobiotic-metabolizing CYPs, not the specialized vitamin-D pathway."),

    # --- L-Carnitine ---
    ("L-Carnitine", "GABA_A", "agonist", "pharmacodynamic", "in_vitro", 10,
     "Suppressed spike activity in rat cortical neuron cultures (EC50=0.22mM); "
     "co-application of the GABA-A antagonist bicuculline shifted the EC50 >10-fold, "
     "indicating the effect is GABA-A-receptor-mediated."),
    ("L-Carnitine", "GABA_A", "modulates_uncertain", "pharmacodynamic", "clinical_human", 11,
     "Small (n=17), open-label/uncontrolled human study: L-carnitine reduced "
     "antipsychotic-induced hyperprolactinemia, attributed to pituitary GABA-receptor "
     "stimulation -- but GABA-A vs. B/C subtype not specified, so weaker evidence for this "
     "specific target than the in vitro finding above."),

    # --- L-Lysine ---
    ("L-Lysine", "GABA_A", "modulates_uncertain", "pharmacodynamic", "mixed_conflicting", 12,
     "Enhanced [3H]flunitrazepam binding to the GABA-A/benzodiazepine complex in rat brain "
     "membranes via a barbiturate-like site distinct from the GABA-binding site; produced "
     "anticonvulsant activity in vivo not blocked by a benzodiazepine antagonist -- an "
     "allosteric, non-orthosteric mechanism."),
    ("L-Lysine", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vitro", 13,
     "In vitro follow-up/precursor study (likely same research group): confirms L-lysine "
     "increases benzodiazepine receptor binding affinity in a chloride-dependent fashion."),

    # --- Taurine ---
    ("Taurine", "GABA_A", "agonist", "pharmacodynamic", "in_vitro", 14,
     "Partial agonist (60-90% of GABA's efficacy) at gamma-subunit-containing GABA-A "
     "receptors; efficacy determined by a specific residue in the gamma2 subunit -- a "
     "well-characterized, taurine-specific mechanism, not a stretch."),
    ("Taurine", "GABA_A", "agonist", "pharmacodynamic", "in_vivo_animal", 15,
     "At physiological concentrations (10-100 uM), directly and potently activates "
     "extrasynaptic alpha4beta2delta GABA-A receptors mediating tonic inhibition in rat "
     "thalamic relay neurons."),
    ("Taurine", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "in_vitro", 16,
     "Enhanced CYP3A4 electrochemical reduction and partially protected the enzyme from "
     "itraconazole/erythromycin inhibition, in an immobilized-enzyme biosensor assay -- a "
     "different, less conventional assay type than standard microsomal inhibition assays."),
    ("Taurine", "CYP3A4", "modulates_uncertain", "pharmacokinetic",
     "extract_level_not_compound_specific", 17,
     "Altered rifampicin-induced CYP3A4 mRNA upregulation in HepG2 hepatoma cells (PXR "
     "pathway), cell-line model only, not confirmed in vivo or clinically."),

    # --- L-Cysteine ---
    ("L-Cysteine", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vitro", 18,
     "Dose-dependently, reversibly inhibited GABA-evoked chloride currents specifically at "
     "the GABA-A rho1 (GABA-C-like) subtype in Xenopus oocytes -- competitive antagonism, "
     "redox/sulfhydryl mechanism explicitly ruled out by the authors. Tests a specific "
     "receptor subtype, not the more common synaptic GABA-A subtypes."),
    ("L-Cysteine", "CYP3A4", "no_significant_effect", "pharmacokinetic", "in_vivo_animal", 19,
     "Single-dose oral cysteine did not inhibit hepatic/intestinal CYP3A-mediated paclitaxel "
     "clearance in rats. (7-day dosing did raise paclitaxel exposure, but the authors "
     "attributed that to enhanced GI absorption, not CYP3A4 inhibition.)"),
    ("L-Cysteine", "ABCB1", "no_significant_effect", "pharmacokinetic", "in_vivo_animal", 19,
     "Same study as CYP3A4 above -- single-dose oral cysteine did not inhibit P-gp-mediated "
     "efflux."),

    # --- alpha-Linolenic acid (ALA) ---
    ("alpha-Linolenic acid (ALA)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vivo_animal", 20,
     "Increased GABAergic inhibitory currents in rat basolateral amygdala (52%) and CA1 "
     "(92%) brain slices, but the effect was abolished by a TrkB inhibitor -- indicating an "
     "INDIRECT mechanism (via ASIC1a channels and BDNF-TrkB signaling), not direct binding "
     "to the GABA-A receptor itself."),

    # --- Magnesium (ion/element) ---
    ("Magnesium (ion/element)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vitro", 21,
     "Mg2+ potentiates GABA-gated currents in native and recombinant GABA-A receptors. "
     "NOTE: author list for this citation could not be independently re-verified in this "
     "pass; the PMID and finding direction were confirmed."),
    ("Magnesium (ion/element)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vivo_animal", 22,
     "Indirect behavioral-pharmacology evidence: flumazenil (a GABA-A/benzodiazepine-site "
     "antagonist) blocked magnesium's anxiolytic-like effect in mice, and magnesium "
     "synergized with benzodiazepines -- consistent with GABA-A involvement but not direct "
     "receptor-binding evidence."),
]

# Compounds researched but left with ZERO new edges -- see the module docstring above for why.
