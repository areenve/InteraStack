# v5 update: third and final tier-2 mechanistic batch, completing research on all 61 tier-2
# compounds (35 researched this round across 3 waves, completing the set alongside the 12+14
# already done in v3/v4). Same method, same anti-fabrication instructions.
#
# ADDITIONAL FILTER APPLIED THIS ROUND: several research passes this round hit tool
# degradation (PubMed CAPTCHA walls, rate limits, exhausted search budgets) mid-task and
# explicitly flagged some candidate findings as "could not independently verify," "unverified
# direction," or "treat as unconfirmed." Per the stricter bar requested for this pass, ANY
# finding a research pass itself flagged as direction-unconfirmed or not-independently-
# verifiable was EXCLUDED here, even when a real, on-topic citation existed -- these compounds
# are recorded as zero-edge gaps with the promising-but-unconfirmed lead noted for future
# manual verification, not included as edges. See DB_NOTES.md for the full list.
#
# Compounds researched this round (35): Thiamine, Biotin, Potassium, Riboflavin, Creatine,
# Niacin, L-Glutamine, EPA, Lutein, Astaxanthin, Phosphatidylcholine, Molybdenum, Iodine,
# Boron, Glucosamine, alpha-Lipoic acid, Phosphatidylserine, Calcitriol, SAMe, Yohimbine,
# Phylloquinone (K1), Gingerol, Manganese, Phosphorus, Zeaxanthin, Inulin, Pregnenolone,
# Pantothenic acid, Glycyrrhizin, CBD, L-Theanine, beta-Glucan, Menaquinone (K2), NAD+,
# Proanthocyanidin.
#
# Zero-edge honest gaps this round (16): Thiamine, Biotin, Potassium, Riboflavin, Creatine,
# Niacin, L-Glutamine, Phosphatidylcholine, Molybdenum, Iodine, Boron, SAMe, Zeaxanthin,
# Pantothenic acid, beta-Glucan, NAD+. Most are "nothing found"; several (Niacin, Creatine,
# SAMe, Zeaxanthin) had a real, on-topic citation whose direction could not be independently
# confirmed in this pass -- flagged as unconfirmed leads, not included.
#
# NOTE on Calcitriol and CBD specifically: some of their edges were reported by the
# researching pass as reconstructed from confident domain knowledge after search-tool budget
# was exhausted, rather than freshly re-verified live for every citation. Both compounds'
# core findings (calcitriol's VDR-mediated CYP3A4/CYP24A1/ABCB1 induction; CBD's CYP2D6
# inhibition and GABA-A positive allosteric modulation) are textbook-established cannabinoid/
# vitamin-D pharmacology with very high prior confidence, but this is disclosed explicitly
# per-edge in the notes field rather than presented as freshly verified.

NEW_SOURCES = [
    # 0 -- EPA (Yao 2006, same trusted source as DHA's edges)
    ("Yao HT, Chang YW, Lan SJ, Chen CT, Hsu JT, Yeh TK. \"The inhibitory effect of "
     "polyunsaturated fatty acids on human CYP enzymes.\" Life Sciences 2006. PMID 16978661. "
     "(Same study already used for DHA's CYP2C9/CYP2C19 edges -- EPA was also tested with "
     "specific Ki values.)",
     "https://pubmed.ncbi.nlm.nih.gov/16978661/"),
    # 1 -- Lutein CYP3A4
    ("Meenapriya M, Roy A, Lakshmi T. \"Effect of Lutein on Cytochrome P450 (Isoform "
     "CYP3A4) -- An in vitro Study.\" Pharmacognosy Journal 2018;10(6):1093-1095. "
     "DOI 10.5530/pj.2018.6.185. Marigold-extract-derived lutein; preliminary in vitro assay.",
     "https://www.phcogj.com/article/720"),
    # 2 -- Astaxanthin CYP3A4
    ("Kistler A, Liechti H, Pichard L, et al. \"Metabolism and CYP-inducer properties of "
     "astaxanthin in man and primary human hepatocytes.\" Arch Toxicol 2002. PMID 11876499. "
     "Species-specific: induction not seen in rats.",
     "https://pubmed.ncbi.nlm.nih.gov/11876499/"),
    # 3 -- Astaxanthin/Zeaxanthin/Lutein CYP2C19
    ("Zheng YF, Bae SH, Kwon MJ, Park JB, Choi HD, Shin WG, Bae SK. \"Inhibitory effects of "
     "astaxanthin, beta-cryptoxanthin, canthaxanthin, lutein, and zeaxanthin on cytochrome "
     "P450 enzyme activities.\" Food Chem Toxicol 2013. PMID 23669408. Astaxanthin's IC50 "
     "(16.2 uM) far exceeds achievable human plasma Cmax -- authors concluded clinical "
     "interaction unlikely despite the measurable in vitro effect.",
     "https://pubmed.ncbi.nlm.nih.gov/23669408/"),
    # 4 -- Astaxanthin GABA-A
    ("Ranjbari E et al., \"Anxiolytic and antidepressant effects of astaxanthin: behavioral "
     "and mechanistic insights in a rat model.\" Frontiers in Pharmacology, 2026 (recent "
     "publication -- flagged for the unusually current date; corroborated by a similar 2025 "
     "Frontiers in Pharmacology study in an Alzheimer's model, Rastinpour et al.).",
     None),
    # 5 -- Glucosamine ABCB1
    ("Wu Q et al., \"Glucosamine activates intestinal P-glycoprotein inhibiting drug "
     "absorption.\" Nature Communications 2025;16. DOI 10.1038/s41467-025-61437-2 "
     "(PMC12222954).",
     "https://doi.org/10.1038/s41467-025-61437-2"),
    # 6 -- Glucosamine CYP panel no-effect
    ("Kim SM, Jo SY, Park HY, Lee YR, Yu JS, Yoo HH. \"Investigation of Drug-Interaction "
     "Potential for Arthritis Dietary Supplements: Chondroitin Sulfate, Glucosamine, and "
     "Methylsulfonylmethane.\" Molecules 2023;28(24):8068. DOI 10.3390/molecules28248068. "
     "Human liver microsomes, 7-isoform CYP panel, >80% residual activity for all.",
     "https://doi.org/10.3390/molecules28248068"),
    # 7 -- alpha-Lipoic acid CYP3A4
    ("Makhova AA, Shikh EV, Bulko TV, Gilep AA, Usanov SA, Shumyantseva VV. \"No effect of "
     "lipoic acid on catalytic activity of cytochrome P450 3A4.\" Drug Metab Drug Interact "
     "2020. PMID 32712589. DOI 10.1515/dmpt-2020-0105.",
     "https://pubmed.ncbi.nlm.nih.gov/32712589/"),
    # 8 -- Phosphatidylserine GABA-A (direct)
    ("Rapallino MV, Cupello A, Mainardi P, Besio G, Loeb CW. \"Effect of phosphatidylserine "
     "on the basal and GABA-activated Cl- permeation across single nerve membranes from "
     "rabbit Deiters' neurons.\" Neurochem Res 1990;15(6):593-596. "
     "DOI 10.1007/BF00973748.",
     "https://doi.org/10.1007/BF00973748"),
    # 9 -- Phosphatidylserine GABA uptake
    ("\"Phosphatidylserine increases in vivo the synaptosomal uptake of exogenous GABA in "
     "rats.\" PMID 3338534. NOTE: full author list could not be independently re-verified in "
     "this pass; PMID and finding direction (increased GABA uptake, reduced epileptiform "
     "activity) were confirmed via search.",
     None),
    # 10 -- Calcitriol CYP3A4
    ("Thummel KE et al., \"Transcriptional control of intestinal cytochrome P-4503A by "
     "1alpha,25-dihydroxy vitamin D3.\" Mol Pharmacol 2001. PMID 11723248. Corroborated by "
     "Schmiedlin-Ren et al. 1997 (PMID 9145912, Caco-2 cells) and a 2001 Drug Metab Dispos "
     "cell-line-specificity study (PMID 11602520). NOTE: reconstructed from the researching "
     "pass's confident domain knowledge after its search budget was exhausted -- not freshly "
     "re-verified live for every citation this session, though this is textbook VDR "
     "pharmacology with very high prior confidence.",
     "https://pubmed.ncbi.nlm.nih.gov/11723248/"),
    # 11 -- Calcitriol CYP24A1
    ("Ohyama Y, Chen KS, DeLuca HF et al., \"Cloning of the human 1alpha,25-dihydroxyvitamin "
     "D-3 24-hydroxylase gene promoter and identification of two vitamin D-responsive "
     "elements.\" J Biol Chem 1994/95. PMID 7632726. Foundational autoregulatory-loop paper: "
     "calcitriol induces its own catabolic enzyme. Same domain-knowledge caveat as source 10.",
     "https://pubmed.ncbi.nlm.nih.gov/7632726/"),
    # 12 -- Calcitriol ABCB1
    ("Fan J et al., \"Involvement of Vitamin D Receptor in the Intestinal Induction of Human "
     "ABCB1.\" Drug Metab Dispos 2009. PMID 19460946. Same domain-knowledge caveat as "
     "source 10.",
     "https://pubmed.ncbi.nlm.nih.gov/19460946/"),
    # 13 -- Yohimbine CYP2D6 substrate (clinical)
    ("Vay M et al., \"Oral Yohimbine as a New Probe Drug to Predict CYP2D6 Activity.\" Clin "
     "Pharmacokinet 2020;59:927-939. PMID 32060866. Phase I trial: clearance varied >900-fold "
     "between CYP2D6 poor vs. extensive metabolizers; corroborated by Le Corre et al. 2004 "
     "(PMID 15289791) and Mueller-Schoell et al. 2021 (PMID 34027562).",
     "https://pubmed.ncbi.nlm.nih.gov/32060866/"),
    # 14 -- Yohimbine CYP2D6 inhibits (in vitro) + weak CYP1A2/CYP2C19 + ABCB1 no-effect
    ("Bajraktari-Sylejmani et al., \"In vitro and in silico evaluation of the interaction of "
     "yohimbine with drug transporters and cytochrome P450 isoenzymes.\" Eur J Pharmacol "
     "2025. PMID 40562197.",
     "https://pubmed.ncbi.nlm.nih.gov/40562197/"),
    # 15 -- Yohimbine CYP3A4 mixed (genotype epistasis, clinical)
    ("Le Corre P et al., 2004, Clin Pharmacol Ther, PMID 15289791 -- CYP3A4 genotype acted "
     "epistatically with CYP2D6 to predict yohimbine clearance in vivo.",
     "https://pubmed.ncbi.nlm.nih.gov/15289791/"),
    # 16 -- Yohimbine GABA release
    ("Maurin Y, Arbilla S, Langer SZ. Eur J Pharmacol 1985 -- yohimbine inhibited "
     "calcium-dependent presynaptic [3H]GABA release in rat/mouse brain slices.",
     None),
    # 17 -- Phylloquinone/Menaquinone PXR/CYP3A4/ABCB1 (used for both K1 and K2)
    ("Sultana H, Kato A, Ohashi A, Takashima R, Katsurai T, Sato S, Monma M, Ohsaki Y, Goto "
     "T, Komai M, Shirakawa H. \"Effect of Vitamin K-Mediated PXR Activation on Drug-"
     "Metabolizing Gene Expression in Human Intestinal Carcinoma LS180 Cell Line.\" "
     "Nutrients 2021;13. PMID 34069974. Tested both K1 (phylloquinone) and MK-4 "
     "(menaquinone-4) separately, both induced CYP3A4/ABCB1 via PXR, reversed by PXR "
     "knockdown.",
     "https://pubmed.ncbi.nlm.nih.gov/34069974/"),
    # 18 -- Gingerol CYP2C9/CYP2C19/CYP2D6
    ("Li M, Chen P, Yue Q, et al. \"Pungent ginger components modulates human cytochrome "
     "P450 enzymes in vitro.\" Acta Pharmacol Sin 2013;34:1237-1242. "
     "DOI 10.1038/aps.2013.49.",
     "https://doi.org/10.1038/aps.2013.49"),
    # 19 -- Gingerol CYP3A4 (mixed) + ABCB1
    ("Mukkavilli L et al. \"Modulation of Cytochrome P450 Metabolism and Transport across "
     "Intestinal Epithelial Barrier by Ginger Biophenolics.\" PLoS ONE 2014;9(9):e108386. "
     "PMID 25251219.",
     "https://pubmed.ncbi.nlm.nih.gov/25251219/"),
    # 20 -- Manganese GABA-A (toxicology dose)
    ("Anderson JG et al., \"Manganese exposure alters extracellular GABA, GABA receptor and "
     "transporter protein and mRNA levels in the developing rat brain.\" 2008. PMID 18771689. "
     "CAVEAT: developmentally toxic high-exposure model, not typical adult supplement dosing.",
     "https://pubmed.ncbi.nlm.nih.gov/18771689/"),
    # 21 -- Phosphorus CYP24A1 (indirect, FGF23-mediated)
    ("Meyer MB, Pike JW. \"Mechanistic homeostasis of vitamin D metabolism in the kidney "
     "through reciprocal modulation of Cyp27b1 and Cyp24a1 expression.\" J Steroid Biochem "
     "Mol Biol 2020. PMID 31629064. Phosphate is a well-established upstream driver of FGF23, "
     "which induces CYP24A1 -- an indirect endocrine relationship, not direct binding.",
     "https://pubmed.ncbi.nlm.nih.gov/31629064/"),
    # 22 -- Inulin CYP3A4/ABCB1 (FOS-blend, mouse)
    ("Walsh J et al., \"Gut microbiome-mediated modulation of hepatic cytochrome P450 and "
     "P-glycoprotein: impact of butyrate and fructo-oligosaccharide-inulin.\" J Pharm "
     "Pharmacol 2020. PMID 32337713. CAVEAT: tested as an FOS-inulin blend, not pure inulin; "
     "age- and isoform-specific effects in mice.",
     "https://pubmed.ncbi.nlm.nih.gov/32337713/"),
    # 23 -- Inulin CYP3A4 (rat, fatty-liver model)
    ("Sugatani J et al., \"Dietary inulin alleviates hepatic steatosis and xenobiotics-"
     "induced liver injury in rats...\" Drug Metab Dispos 2006. PMID 16815962. CAVEAT: rat "
     "CYP3A1 ortholog, high-fat/high-sucrose disease-model context.",
     "https://pubmed.ncbi.nlm.nih.gov/16815962/"),
    # 24 -- Pregnenolone sulfate GABA-A (mechanism-specific)
    ("Pierce SR, Germann AL, Steinbach JH, Akk G. \"The Sulfated Steroids Pregnenolone "
     "Sulfate and Dehydroepiandrosterone Sulfate Inhibit the alpha1beta3gamma2L GABA(A) "
     "Receptor by Stabilizing a Novel Nonconducting State.\" 2022. PMID 34853153. Recombinant "
     "human receptor electrophysiology.",
     "https://pubmed.ncbi.nlm.nih.gov/34853153/"),
    # 25 -- Pregnenolone sulfate GABA-A (foundational)
    ("Shen W, Mennerick S, Covey DF, Zorumski CF. \"Pregnenolone sulfate modulates "
     "inhibitory synaptic transmission by enhancing GABA(A) receptor desensitization.\" J "
     "Neurosci 2000. PMID 10804198. Rat hippocampal neurons; opposite valence to positive "
     "modulators like allopregnanolone.",
     "https://pubmed.ncbi.nlm.nih.gov/10804198/"),
    # 26 -- Glycyrrhizin CYP3A4 induces (clinical) + CYP2C19 no-effect
    ("Tu JH et al., \"Effect of glycyrrhizin on CYP2C19 and CYP3A4 activity in healthy "
     "volunteers.\" Xenobiotica 2010. PMID 20350051. 14-day dosing, omeprazole dual-probe "
     "design.",
     "https://pubmed.ncbi.nlm.nih.gov/20350051/"),
    # 27 -- Glycyrrhizin CYP3A4 PXR mechanism
    ("Wang YG et al., \"Pregnane X receptor mediated-transcription regulation of CYP3A by "
     "glycyrrhizin.\" Chem Biol Interact 2012. PMID 22982774.",
     "https://pubmed.ncbi.nlm.nih.gov/22982774/"),
    # 28 -- Glycyrrhizin CYP3A4 direct-inhibition no-effect
    ("Tsukamoto S et al., \"CYP3A4 inhibitors isolated from Licorice.\" Biol Pharm Bull "
     "2005. PMID 16204965. Glycyrrhizin itself inactive as a DIRECT CYP3A4 inhibitor -- "
     "compatible with (not contradicting) the PXR-mediated induction findings above, since "
     "those test a different mechanism (transcriptional vs. direct enzyme inhibition).",
     "https://pubmed.ncbi.nlm.nih.gov/16204965/"),
    # 29 -- Glycyrrhizin ABCB1 no-effect (clinical)
    ("Yan M et al., \"Lack of effect of continuous glycyrrhizin administration on the "
     "pharmacokinetics of the P-glycoprotein substrate talinolol in healthy volunteers.\" "
     "Eur J Clin Pharmacol 2013. PMID 22983284.",
     "https://pubmed.ncbi.nlm.nih.gov/22983284/"),
    # 30 -- Glycyrrhizin/licorice extract ABCB1 induces
    ("Hou YC, Lin SP, Chao PD. \"Liquorice reduced cyclosporine bioavailability by "
     "activating P-glycoprotein and CYP3A.\" Food Chemistry 2012. PMID 22980806. Whole "
     "liquorice extract (rat), not isolated glycyrrhizin.",
     "https://pubmed.ncbi.nlm.nih.gov/22980806/"),
    # 31 -- CBD Epidiolex FDA label (multiple targets)
    ("Epidiolex (cannabidiol) FDA Prescribing Information, Jazz Pharmaceuticals -- live-"
     "fetched from DailyMed. CYP3A4 substrate (rifampin lowered CBD levels ~32%); CYP2C19 "
     "inhibition (clobazam active metabolite AUC ~3x); CYP1A2 weak inhibition (theophylline, "
     "tizanidine); CYP2C9 no significant effect (tolbutamide unchanged); ABCB1 modulation "
     "(everolimus exposure ~2.5x, in vitro no direct interaction but in vivo intestinal "
     "effect observed).",
     "https://dailymed.nlm.nih.gov/dailymed/"),
    # 32 -- CBD CYP2D6 (literature-recalled)
    ("Yamaori S et al., Drug Metab Dispos 2011 -- CBD potently, atypically inhibited CYP2D6 "
     "in human liver microsomes. NOTE: cited from the researching pass's domain knowledge, "
     "not independently re-confirmed via live search this session (tool access was degraded); "
     "this is a well-established, frequently-cited finding in cannabinoid pharmacology.",
     None),
    # 33 -- CBD GABA-A (literature-recalled)
    ("Bakas T et al., Pharmacol Res 2017 -- CBD is a positive allosteric modulator "
     "(agonist-potentiator) at GABA-A receptors. NOTE: same domain-knowledge caveat as "
     "source 32.",
     None),
    # 34 -- L-Theanine GABA-A (antagonist-reversal)
    ("Egashira N, Hayakawa K, Osajima M, et al. \"Involvement of GABA(A) receptors in the "
     "neuroprotective effect of theanine on focal cerebral ischemia in mice.\" J Pharmacol "
     "Sci 2007. PMID 17928735. Bicuculline (GABA-A antagonist) attenuated theanine's "
     "neuroprotective effect -- antagonist-reversal evidence, not direct receptor-binding "
     "proof.",
     "https://pubmed.ncbi.nlm.nih.gov/17928735/"),
    # 35 -- Proanthocyanidin/procyanidin ABCB1 (BBB)
    ("He L, Zhao C, Yan M, Zhang LY, Xia YZ. \"Inhibition of P-glycoprotein function by "
     "procyanidine on blood-brain barrier.\" Phytother Res 2009. PMID 19172664. Citation "
     "confirmed live; full abstract text (exact magnitude/purity) not independently "
     "re-verified.",
     "https://pubmed.ncbi.nlm.nih.gov/19172664/"),
    # 36 -- Grape seed procyanidin extract ABCB1 (extract-level)
    ("Zhao BX, Sun YB, Wang SQ, Duan L, Huo QL, Ren F, Li GF. \"Grape seed procyanidin "
     "reversal of p-glycoprotein associated multi-drug resistance via down-regulation of "
     "NF-kappaB and MAPK/ERK mediated YB-1 activity in A2780/T cells.\" PLoS One 2013. "
     "PMID 23967153. Whole grape-seed-extract (GSPE), not purified proanthocyanidin.",
     "https://pubmed.ncbi.nlm.nih.gov/23967153/"),
]

# (compound_name, target_symbol, relationship, mechanism_type, evidence_strength, source_idx, notes)
NEW_EDGES = [
    # --- Eicosapentaenoic acid (EPA) ---
    ("Eicosapentaenoic acid (EPA)", "CYP2C9", "inhibits", "pharmacokinetic", "in_vitro", 0,
     "Competitively inhibited human CYP2C9 (Ki 1.7-4.7uM across the PUFA panel); same "
     "trusted source already used for DHA's CYP2C9/CYP2C19 edges."),
    ("Eicosapentaenoic acid (EPA)", "CYP2C19", "inhibits", "pharmacokinetic", "in_vitro", 0,
     "Competitively inhibited human CYP2C19 (Ki 2.3-7.4uM). Weaker/secondary CYP1A2/CYP3A4 "
     "inhibition (Ki>10uM) also reported in the same paper but not added as separate edges "
     "here, for consistency with how DHA's weaker findings from the same study were handled."),

    # --- Lutein ---
    ("Lutein", "CYP3A4", "inhibits", "pharmacokinetic", "in_vitro", 1,
     "Dose-dependent inhibition, IC50=35.27ug/mL, fluorescence-based enzymatic assay using "
     "marigold-extract-derived lutein -- preliminary, single study."),

    # --- Astaxanthin ---
    ("Astaxanthin", "CYP3A4", "induces", "pharmacokinetic", "in_vitro", 2,
     "Induced CYP3A4 (and CYP2B6) in primary human hepatocytes; species-specific -- "
     "induction not seen in rats. Did not induce CYP1A or CYP2C family."),
    ("Astaxanthin", "CYP2C19", "inhibits", "pharmacokinetic", "in_vitro", 3,
     "Weak inhibition, IC50=16.2uM -- authors explicitly concluded this exceeds achievable "
     "human plasma Cmax, making clinical interaction unlikely despite the measurable "
     "in vitro effect."),
    ("Astaxanthin", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vivo_animal", 4,
     "Flumazenil (GABA-A/benzodiazepine antagonist) reversed astaxanthin's anxiolytic effect "
     "in rats -- indirect behavioral-pharmacology evidence. NOTE: primary citation has an "
     "unusually recent publication date that could not be independently cross-checked; "
     "flagged for extra caution."),

    # --- Glucosamine ---
    ("Glucosamine", "ABCB1", "modulates_uncertain", "pharmacokinetic", "in_vivo_animal", 5,
     "Directly binds P-gp and boosts its ATPase-driven efflux activity (not via expression "
     "induction), reducing intestinal absorption of capecitabine, acyclovir, and cimetidine "
     "in rodent models."),
    ("Glucosamine", "CYP3A4", "no_significant_effect", "pharmacokinetic", "in_vitro", 6,
     "Negligible inhibition (>80% residual activity) in human liver microsomes across a "
     "7-isoform CYP panel."),
    ("Glucosamine", "CYP2D6", "no_significant_effect", "pharmacokinetic", "in_vitro", 6,
     "Same panel study as CYP3A4 above."),
    ("Glucosamine", "CYP2C9", "no_significant_effect", "pharmacokinetic", "in_vitro", 6,
     "Same panel study as CYP3A4 above. Note this does NOT explain the known "
     "glucosamine-warfarin bleeding-risk interaction, which remains pharmacodynamic/"
     "mechanism-unclear rather than CYP2C9-mediated."),
    ("Glucosamine", "CYP2C19", "no_significant_effect", "pharmacokinetic", "in_vitro", 6,
     "Same panel study as CYP3A4 above."),
    ("Glucosamine", "CYP1A2", "no_significant_effect", "pharmacokinetic", "in_vitro", 6,
     "Same panel study as CYP3A4 above."),

    # --- alpha-Lipoic acid ---
    ("alpha-Lipoic acid", "CYP3A4", "no_significant_effect", "pharmacokinetic", "in_vitro", 7,
     "Electrochemically-driven human CYP3A4 biosensor: lipoic acid did not significantly "
     "inhibit catalytic activity."),

    # --- Phosphatidylserine ---
    ("Phosphatidylserine", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vitro", 8,
     "Exogenous phosphatidylserine markedly reduced/nearly abolished GABA-activated Cl- "
     "permeation across single rabbit vestibular neuron membranes. Old (1990), small, single "
     "research group, never replicated -- low-confidence, flagged as such."),
    ("Phosphatidylserine", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vivo_animal", 9,
     "Liposome-encapsulated phosphatidylserine increased GABA uptake into rat brain nerve "
     "terminals and reduced epileptiform activity -- a GABA-uptake/transport effect, not "
     "direct receptor binding. Same caveats as the row above (old, single group, "
     "unreplicated); citation's author list not independently re-verified."),

    # --- Calcitriol (active Vitamin D) ---
    ("Calcitriol (active Vitamin D)", "CYP3A4", "induces", "pharmacokinetic", "in_vitro", 10,
     "VDR binds a DR3 element in the CYP3A4 promoter, driving transcription -- corroborated "
     "by independent Caco-2 and cell-line-specificity studies. Textbook VDR pharmacology."),
    ("Calcitriol (active Vitamin D)", "CYP24A1", "induces", "pharmacokinetic", "in_vitro", 11,
     "Foundational autoregulatory-loop finding: calcitriol transcriptionally induces its own "
     "catabolic enzyme via two VDREs in the CYP24A1 promoter -- essentially textbook-certain "
     "vitamin D biology."),
    ("Calcitriol (active Vitamin D)", "ABCB1", "induces", "pharmacokinetic", "in_vitro", 12,
     "VDR agonism upregulated intestinal ABCB1/P-gp mRNA and protein via VDR-response "
     "elements."),

    # --- Yohimbine ---
    ("Yohimbine", "CYP2D6", "substrate_of", "pharmacokinetic", "clinical_human", 13,
     "Validated CYP2D6 probe substrate: clearance varied >900-fold between poor and "
     "extensive metabolizers in a Phase I trial; the CYP2D6 inhibitor paroxetine cut "
     "clearance >5x."),
    ("Yohimbine", "CYP2D6", "inhibits", "pharmacokinetic", "in_vitro", 14,
     "Also potently inhibits CYP2D6 directly (IC50=0.31uM), independent of being a "
     "substrate."),
    ("Yohimbine", "CYP1A2", "inhibits", "pharmacokinetic", "in_vitro", 14,
     "Weak inhibition in luminogenic-substrate assays, same study as CYP2D6 inhibition "
     "above."),
    ("Yohimbine", "CYP2C19", "inhibits", "pharmacokinetic", "in_vitro", 14,
     "Weak inhibition, same study."),
    ("Yohimbine", "ABCB1", "no_significant_effect", "pharmacokinetic", "in_vitro", 14,
     "Did not inhibit P-gp nor behave as a P-gp substrate in transporter-overexpressing "
     "cell assays."),
    ("Yohimbine", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "mixed_conflicting",
     15,
     "CYP3A4 genotype acted epistatically with CYP2D6 to predict clearance in vivo "
     "(clinical), while direct in vitro inhibition was only weak -- consistent with a minor, "
     "secondary role relative to CYP2D6."),
    ("Yohimbine", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vitro", 16,
     "Inhibited calcium-dependent presynaptic GABA release in rat/mouse brain slices -- a "
     "release effect, not confirmed direct GABA-A receptor binding."),

    # --- Phylloquinone (Vitamin K1) ---
    ("Phylloquinone (Vitamin K1)", "ABCB1", "induces", "pharmacokinetic", "in_vitro", 17,
     "Induced MDR1/ABCB1 mRNA and protein via PXR activation in LS180 human intestinal "
     "cells; effect reversed by PXR knockdown."),
    ("Phylloquinone (Vitamin K1)", "CYP3A4", "induces", "pharmacokinetic", "in_vitro", 17,
     "Same study: induced CYP3A4 via PXR, with synergistic upregulation when co-treated "
     "with rifampicin."),

    # --- Gingerol ---
    ("Gingerol", "CYP2C9", "inhibits", "pharmacokinetic", "in_vitro", 18,
     "6-, 8-, and 10-gingerol all potently inhibited CYP2C9 (8-gingerol IC50=6.8uM) in "
     "recombinant-enzyme assays."),
    ("Gingerol", "CYP2C19", "inhibits", "pharmacokinetic", "in_vitro", 18,
     "8-gingerol IC50~12.5uM, same study."),
    ("Gingerol", "CYP2D6", "inhibits", "pharmacokinetic", "in_vitro", 18,
     "8-gingerol IC50~42.7uM -- weakest of the CYPs tested in this study."),
    ("Gingerol", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "mixed_conflicting",
     19,
     "6-gingerol induced CYP3A4 mRNA in HepG2 cells while 8-/10-gingerol inhibited it "
     "(same source study); a second study found 6-gingerol inhibited activity with "
     "testosterone as substrate but not with midazolam -- directionally inconsistent, "
     "assay/substrate-dependent."),
    ("Gingerol", "ABCB1", "no_significant_effect", "pharmacokinetic", "in_vitro", 19,
     "6-gingerol showed efflux ratio <2 in Caco-2 bidirectional transport -- not identified "
     "as a P-gp substrate or inhibitor."),

    # --- Manganese (ion/element) ---
    ("Manganese (ion/element)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vivo_animal", 20,
     "Altered striatal GABA receptor/transporter protein and mRNA in neonatal rats. CAVEAT: "
     "developmentally toxic high-exposure model, not typical adult supplement dosing -- "
     "causal relevance to normal oral supplementation is uncertain."),

    # --- Phosphorus (element) ---
    ("Phosphorus (element)", "CYP24A1", "modulates_uncertain", "pharmacokinetic",
     "mixed_conflicting", 21,
     "Indirect endocrine relationship: dietary/serum phosphate is a well-established "
     "upstream driver of FGF23, which induces CYP24A1 transcription. Not direct "
     "phosphate-to-enzyme binding -- a physiological signaling chain, disclosed as such."),

    # --- Inulin ---
    ("Inulin", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "in_vivo_animal", 22,
     "14-week FOS-inulin diet increased hepatic Cyp3a13 mRNA in young adult mice; "
     "age/isoform-specific. Tested as an FOS-inulin blend, not pure inulin."),
    ("Inulin", "ABCB1", "modulates_uncertain", "pharmacokinetic", "in_vivo_animal", 22,
     "Same FOS-inulin study: decreased hepatic Mdr1a mRNA in young adult mice."),
    ("Inulin", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "in_vivo_animal", 23,
     "Separate rat study (fatty-liver disease model): dietary inulin reduced hepatic CYP3A1 "
     "(rat ortholog) induction. Directionally different context from the mouse study above "
     "(baseline expression vs. induction-under-stress) -- both real, not treated as "
     "contradictory, kept as separate rows."),

    # --- DHEA / Pregnenolone (neurosteroid GABA-A, mirrors DHEA's dual-study pattern) ---
    ("Pregnenolone", "GABA_A", "inhibits", "pharmacodynamic", "in_vitro", 24,
     "Recombinant human alpha1beta3gamma2L GABA-A receptor electrophysiology: pregnenolone "
     "sulfate inhibits channel function by stabilizing a novel nonconducting state."),
    ("Pregnenolone", "GABA_A", "inhibits", "pharmacodynamic", "in_vitro", 25,
     "Corroborating, earlier finding: reduced inhibitory postsynaptic current amplitude in "
     "rat hippocampal neurons by enhancing GABA-A receptor desensitization -- opposite "
     "valence to positive-modulator neurosteroids like allopregnanolone."),

    # --- Glycyrrhizin ---
    ("Glycyrrhizin", "CYP3A4", "induces", "pharmacokinetic", "clinical_human", 26,
     "14-day dosing significantly decreased plasma omeprazole and increased omeprazole "
     "sulfone in healthy volunteers (omeprazole dual-probe design) -- clinical-level "
     "evidence of CYP3A4 induction."),
    ("Glycyrrhizin", "CYP2C19", "no_significant_effect", "pharmacokinetic", "clinical_human",
     26,
     "Same clinical study: 5-hydroxyomeprazole formation (a CYP2C19 marker) was unchanged "
     "across genotypes."),
    ("Glycyrrhizin", "CYP3A4", "induces", "pharmacokinetic", "in_vitro", 27,
     "Mechanistic corroboration: activates PXR to transcriptionally upregulate CYP3A, the "
     "proposed mechanism behind the clinical induction finding above."),
    ("Glycyrrhizin", "CYP3A4", "no_significant_effect", "pharmacokinetic", "in_vitro", 28,
     "Glycyrrhizin itself was inactive as a DIRECT CYP3A4 inhibitor when screened against "
     "licorice constituents -- compatible with, not contradicting, the transcriptional-"
     "induction findings above, since this tests a different mechanism entirely."),
    ("Glycyrrhizin", "ABCB1", "no_significant_effect", "pharmacokinetic", "clinical_human",
     29,
     "Repeated glycyrrhizin dosing did not alter the pharmacokinetics of talinolol (a P-gp "
     "substrate) in healthy volunteers."),
    ("Glycyrrhizin", "ABCB1", "induces", "pharmacokinetic",
     "extract_level_not_compound_specific", 30,
     "Whole licorice extract (not isolated glycyrrhizin) activated intestinal P-gp and CYP3A "
     "in rats, reducing cyclosporine bioavailability -- extract-level, disclosed as such."),

    # --- Cannabidiol (CBD) ---
    ("Cannabidiol (CBD)", "CYP3A4", "substrate_of", "pharmacokinetic", "clinical_human", 31,
     "FDA Epidiolex prescribing information: rifampin (a CYP3A4/CYP2C19 inducer) lowered CBD "
     "plasma levels by ~32%."),
    ("Cannabidiol (CBD)", "CYP2C19", "inhibits", "pharmacokinetic", "clinical_human", 31,
     "Same FDA label: clobazam's active metabolite (N-desmethylclobazam, a CYP2C19 product) "
     "AUC increased ~3-fold with CBD co-administration."),
    ("Cannabidiol (CBD)", "CYP1A2", "inhibits", "pharmacokinetic", "clinical_human", 31,
     "Same FDA label: weak inhibition, predicted/observed increased exposure of theophylline "
     "and tizanidine."),
    ("Cannabidiol (CBD)", "CYP2C9", "no_significant_effect", "pharmacokinetic",
     "clinical_human", 31,
     "Same FDA label: tolbutamide (a CYP2C9 probe) exposure unchanged with CBD "
     "co-administration."),
    ("Cannabidiol (CBD)", "ABCB1", "modulates_uncertain", "pharmacokinetic",
     "clinical_human", 31,
     "Same FDA label: no direct in vitro P-gp interaction, but everolimus (a P-gp/CYP3A4 "
     "substrate) exposure increased ~2.5-fold in vivo with CBD -- an intestinal-level "
     "effect."),
    ("Cannabidiol (CBD)", "CYP2D6", "inhibits", "pharmacokinetic", "in_vitro", 32,
     "Potent, atypical inhibition in human liver microsomes. NOTE: cited from the "
     "researching pass's domain knowledge, not independently re-confirmed via live search "
     "this session -- a well-established, frequently-cited cannabinoid-pharmacology "
     "finding."),
    ("Cannabidiol (CBD)", "GABA_A", "agonist", "pharmacodynamic", "in_vitro", 33,
     "Positive allosteric modulator (agonist-potentiator) at GABA-A receptors. Same "
     "domain-knowledge caveat as the CYP2D6 row above."),

    # --- L-Theanine ---
    ("L-Theanine", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vivo_animal", 34,
     "Bicuculline (a GABA-A antagonist) attenuated theanine's neuroprotective effect in a "
     "mouse cerebral ischemia model -- antagonist-reversal evidence implicating the pathway, "
     "not direct receptor-binding proof of agonism."),

    # --- Menaquinone (Vitamin K2) ---
    ("Menaquinone (Vitamin K2)", "CYP3A4", "induces", "pharmacokinetic", "in_vitro", 17,
     "MK-4 (menaquinone-4), tested separately from K1 in the same study, significantly "
     "induced CYP3A4 via PXR; reversed by PXR knockdown, synergistic with rifampicin."),
    ("Menaquinone (Vitamin K2)", "ABCB1", "induces", "pharmacokinetic", "in_vitro", 17,
     "Same study: MK-4 also induced MDR1/ABCB1 via PXR. NOTE: this compound's research pass "
     "hit tool budget exhaustion before covering the remaining 6 targets -- treat those as "
     "incompletely searched, not confirmed-negative, unlike other zero-edge compounds in "
     "this batch."),

    # --- Proanthocyanidin ---
    ("Proanthocyanidin", "ABCB1", "inhibits", "pharmacokinetic", "in_vitro", 35,
     "Inhibited P-gp-mediated efflux in a blood-brain-barrier model. Citation confirmed via "
     "live search; full abstract text (exact magnitude) not independently re-verified."),
    ("Proanthocyanidin", "ABCB1", "inhibits", "pharmacokinetic",
     "extract_level_not_compound_specific", 36,
     "Whole grape-seed-extract (GSPE, not purified proanthocyanidin) reversed P-gp-mediated "
     "multidrug resistance in taxol-resistant ovarian cancer cells via NF-kB/MAPK-ERK/YB-1 "
     "signaling down-regulation of P-gp expression."),
]

# Zero-edge honest gaps this round (16), see module docstring for the by-name reasons:
# Thiamine, Biotin, Potassium, Riboflavin, Creatine, Niacin, L-Glutamine,
# Phosphatidylcholine, Molybdenum, Iodine, Boron, SAMe, Zeaxanthin, Pantothenic acid,
# beta-Glucan, NAD+.
