# New mechanistic interaction edges for tier-2 compounds, added in v3 of the build.
#
# Researched via 12 parallel targeted-literature-search passes (one per compound), each
# instructed to: only report findings tied to the database's exact 8-target list, never
# fabricate or guess a citation, and explicitly say "no solid evidence found" rather than
# stretch weak/tangential evidence into a positive edge. Three findings the researching pass
# itself flagged as unverifiable (direction/content not confirmed, source blocked) were
# independently re-checked here via WebSearch/WebFetch; two could not be confirmed and were
# dropped (Lycopene x CYP/P-gp, Iron x CYP3A4 -- both real, on-target citations, but the actual
# result direction could not be retrieved past PubMed's bot-check wall, so they are NOT
# included as edges -- see DB_NOTES.md "honest gaps").
#
# IMPORTANT METHODOLOGY NOTE (see DB_NOTES.md for the full version): unlike the original
# 18-compound tier-1 build, where every citation was personally fetched and read, this batch
# was researched by instructed subagents and spot-checked by re-searching PMIDs/titles to
# confirm they are real papers (not fabricated) -- but individual abstract *content* was not
# independently re-read for every edge, since PubMed blocked direct fetch access in this
# environment for essentially all of them. Treat this batch as a well-sourced literature
# summary, not a line-by-line fact-checked one the way tier-1 was.

NEW_SOURCES = [
    # 0
    ("Kluth D et al., \"Modulation of Cyp3a11 mRNA expression by alpha-tocopherol but not "
     "gamma-tocotrienol in mice,\" 2005. PMID 15649653.",
     "https://pubmed.ncbi.nlm.nih.gov/15649653/"),
    # 1
    ("Leonard SW et al., vitamin E and CYP3A4 activity in statin patients, 2007. PMID 17959578; "
     "and Clarke MW et al. (midazolam probe, healthy volunteers), 2009 -- both found no change "
     "in human CYP3A4 activity with high-dose alpha-tocopherol, contradicting the mouse finding above.",
     "https://pubmed.ncbi.nlm.nih.gov/17959578/"),
    # 2
    ("Traber MG et al., \"alpha-Tocopherol injections in rats up-regulate hepatic ABC "
     "transporters, but not cytochrome P450 enzymes,\" 2011. PMID 21945367.",
     "https://pubmed.ncbi.nlm.nih.gov/21945367/"),
    # 3
    ("Hundhausen C et al., \"Induction of drug metabolizing enzymes by vitamin E,\" J Nutr "
     "Biochem, 2006. PMID 16008107.",
     "https://pubmed.ncbi.nlm.nih.gov/16008107/"),
    # 4
    ("Zhao et al., clinical trial in acne patients: isotretinoin (13-cis-retinoic acid, an "
     "active Vitamin A metabolite/drug) modestly increased CYP3A activity (dextromethorphan/"
     "6beta-hydroxycortisol ratio); in vitro CYP2D6 downregulation predicted but not confirmed "
     "clinically. Br J Clin Pharmacol 2024;90(3):759-768. PMID 37864393.",
     "https://pubmed.ncbi.nlm.nih.gov/37864393/"),
    # 5
    ("Amet Y et al., retinol competitively inhibited CYP2C19-dependent omeprazole metabolism "
     "in human liver microsomes/recombinant enzyme (in vitro). Biochem Pharmacol 1999. "
     "PMID 10219964.",
     "https://pubmed.ncbi.nlm.nih.gov/10219964/"),
    # 6
    ("Stevison F et al., 13-cis-retinoic acid induced CYP2C19 1.5-2.5-fold in human "
     "hepatocytes -- directionally conflicts with Amet et al. above. Clin Transl Sci "
     "2019;12(4):350-360. DOI 10.1111/cts.12616.",
     "https://doi.org/10.1111/cts.12616"),
    # 7
    ("Tarapcsak S, Goda K et al., retinol (and 13-cis-RA, retinyl-acetate) inhibited P-gp- and "
     "ABCG2-mediated substrate transport (mixed-type inhibition) in cell/membrane assays. "
     "Sci Rep 2017;7:41376. PMID 28145501.",
     "https://pubmed.ncbi.nlm.nih.gov/28145501/"),
    # 8
    ("Gartside SE, Griffith NC, Kaura V, Ingram CD. \"The neurosteroid dehydroepiandrosterone "
     "(DHEA) and its metabolites alter 5-HT neuronal activity via modulation of GABAA "
     "receptors.\" J Psychopharmacol 2010;24(11):1717-24. PMID 19493957.",
     "https://pubmed.ncbi.nlm.nih.gov/19493957/"),
    # 9
    ("Genud R et al., \"DHEA lessens depressive-like behavior via GABA-ergic modulation of "
     "the mesolimbic system.\" Neuropsychopharmacology 2009;34(3):577-584. PMID 18496525.",
     "https://pubmed.ncbi.nlm.nih.gov/18496525/"),
    # 10
    ("Olsen RW, DeLorey TM. \"GABA Receptor Physiology and Pharmacology,\" in Basic "
     "Neurochemistry, 6th ed., 1999 (NCBI Bookshelf NBK28090) -- GABA is the endogenous "
     "GABA-A receptor ligand, textbook-level pharmacology.",
     "https://www.ncbi.nlm.nih.gov/books/NBK28090/"),
    # 11
    ("Hepsomali P, Groeger JA, Nishihira J, Scholey A. \"Effects of Oral GABA Administration "
     "on Stress and Sleep in Humans: A Systematic Review.\" Front Neurosci 2020;14:923 -- notes "
     "GABA was 'long thought to be unable to cross the BBB'; human CNS-penetration evidence for "
     "oral GABA supplements is limited/inconsistent. DOI 10.3389/fnins.2020.00923.",
     "https://doi.org/10.3389/fnins.2020.00923"),
    # 12
    ("Paolini M et al., \"Induction of cytochrome P450 enzymes and over-generation of oxygen "
     "radicals in beta-carotene supplemented rats.\" Carcinogenesis 2001;22(9):1483-95. "
     "PMID 11532871.",
     "https://pubmed.ncbi.nlm.nih.gov/11532871/"),
    # 13
    ("Gradelet S et al., \"beta-Apo-8'-carotenal, but not beta-carotene, is a strong inducer "
     "of liver cytochromes P450 1A1 and 1A2 in rat.\" Xenobiotica 1996;26(9) -- found "
     "beta-carotene itself did NOT induce CYP1A1/1A2, contradicting Paolini et al. above.",
     None),
    # 14
    ("Eid SY, El-Readi MZ, Wink M. \"Carotenoids reverse multidrug resistance in cancer cells "
     "by interfering with ABC-transporters.\" Phytomedicine 2012;19(11):977-87. PMID 22770743.",
     "https://pubmed.ncbi.nlm.nih.gov/22770743/"),
    # 15
    ("Jiang Z, Gu L, Liang X, Cao B, Zhang J, Guo X. \"The Effect of Selenium on CYP450 "
     "Isoform Activity and Expression in Pigs.\" Biol Trace Elem Res 2020;196(2):454-462. "
     "PMID 31721080. Uses porcine CYP1A2 / CYP3A29 (paralog of human CYP3A4), not human data.",
     "https://pubmed.ncbi.nlm.nih.gov/31721080/"),
    # 16
    ("Wu J et al., \"Glutathione depletion upregulates P-glycoprotein expression at the "
     "blood-brain barrier in rats,\" and companion in vitro work (Hong H et al., J Neurochem "
     "2006) -- NAC reversed oxidative-stress-induced P-gp upregulation; indirect antioxidant "
     "mechanism, not a baseline PK inhibitor effect. J Pharm Pharmacol 2009;61:819-824. "
     "PMID 19505374.",
     "https://pubmed.ncbi.nlm.nih.gov/19505374/"),
    # 17
    ("Van Rijn CM et al., \"The influence of folic acid on the picrotoxin-sensitive site of "
     "the GABAa-receptor complex.\" Epilepsy Res 1988. PMID 2848698.",
     "https://pubmed.ncbi.nlm.nih.gov/2848698/"),
    # 18
    ("Vasquez K, Kuizon S, Junaid M, El Idrissi A. \"The Effect of Folic Acid on GABAA-B1 "
     "Receptor Subunit.\" Adv Exp Med Biol (Taurine 8) vol. 775, 2013, pp.101-109. "
     "PMID 23392927.",
     "https://pubmed.ncbi.nlm.nih.gov/23392927/"),
    # 19
    ("Mateev E, Balkanska-Mitkova A, Peikova L, Dimitrova M, Kondeva-Burdina M. \"In vitro "
     "and in silico inhibition performance of choline against CYP1A2, CYP2D6 and CYP3A4.\" "
     "Biotechnol Biotechnol Equip 2022;36(1):925-932. DOI 10.1080/13102818.2022.2144452. "
     "NOTE: paper's existence/title confirmed independently; specific percentages as reported "
     "by the researching pass, not independently re-read from the full text in this pass.",
     "https://doi.org/10.1080/13102818.2022.2144452"),
    # 20
    ("Li Y, Inglese M, Dubash S, et al. \"Consideration of Metabolite Efflux in Radiolabelled "
     "Choline Kinetics.\" Pharmaceutics 2021;13(8):1246 -- ABCB1 inhibition (zosuquidar) did "
     "not block [18F]-fluorocholine metabolite efflux (ABCB4 did); tracer analog, not native "
     "choline.",
     None),
]

# (compound_name, target_symbol, relationship, mechanism_type, evidence_strength, source_idx, notes)
NEW_EDGES = [
    # --- alpha-Tocopherol (Vitamin E) ---
    ("alpha-Tocopherol (Vitamin E)", "CYP3A4", "modulates_uncertain", "pharmacokinetic",
     "mixed_conflicting", 0,
     "Mouse in vivo: raised hepatic Cyp3a11 mRNA (source 0). Two independent human trials "
     "found no change in CYP3A4 activity at high oral doses (source 1) -- species mismatch, "
     "treat the positive mouse finding with caution for a human-relevant edge."),
    ("alpha-Tocopherol (Vitamin E)", "ABCB1", "modulates_uncertain", "pharmacokinetic",
     "in_vivo_animal", 2,
     "High-dose PARENTERAL (injection) alpha-tocopherol increased hepatic Mdr1/ABCB1 in rats; "
     "unusual route, not confirmed at oral/nutritional doses in humans."),
    ("alpha-Tocopherol (Vitamin E)", "CYP1A2", "no_significant_effect", "pharmacokinetic",
     "mixed_conflicting", 3,
     "No change in CYP1A2 mRNA in human HepG2 cells or rat liver despite broad CYP panel screen."),
    ("alpha-Tocopherol (Vitamin E)", "CYP2C9", "no_significant_effect", "pharmacokinetic",
     "mixed_conflicting", 3,
     "Same study as CYP1A2 above -- no change in CYP2C9."),
    ("alpha-Tocopherol (Vitamin E)", "CYP24A1", "no_significant_effect", "pharmacokinetic",
     "mixed_conflicting", 3,
     "Same study as CYP1A2 above -- no change in CYP24A1."),

    # --- Retinol (Vitamin A) ---
    ("Retinol (Vitamin A)", "CYP3A4", "induces", "pharmacokinetic", "clinical_human", 4,
     "CAVEAT: clinical trial used isotretinoin (13-cis-retinoic acid), an active Vitamin A "
     "metabolite/prescription drug, NOT dietary retinol directly. Included because retinol is "
     "enzymatically converted toward retinoic acid in vivo, but this is an extrapolation, not a "
     "retinol-specific human trial -- treat with corresponding caution."),
    ("Retinol (Vitamin A)", "CYP2D6", "modulates_uncertain", "pharmacokinetic",
     "mixed_conflicting", 4,
     "Same isotretinoin caveat as CYP3A4 above. In vitro predicted CYP2D6 downregulation did "
     "not translate to a significant change in the human trial."),
    ("Retinol (Vitamin A)", "CYP2C19", "modulates_uncertain", "pharmacokinetic",
     "mixed_conflicting", 5,
     "Retinol itself inhibited CYP2C19 in vitro (source 5, human liver microsomes) but "
     "13-cis-retinoic acid induced it in human hepatocytes (source 6) -- directionally "
     "conflicting across the parent compound and its active metabolite."),
    ("Retinol (Vitamin A)", "ABCB1", "inhibits", "pharmacokinetic", "in_vitro", 7,
     "Retinol itself (not just metabolites) tested directly -- mixed-type inhibition of "
     "P-gp-mediated transport in cell/membrane assays; compound-specific, higher confidence "
     "than the CYP edges above."),

    # --- DHEA ---
    ("DHEA (Dehydroepiandrosterone)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "mixed_conflicting", 8,
     "Rat brain-slice electrophysiology: unconjugated DHEA rapidly attenuated GABA/THIP-evoked "
     "responses -- consistent with NEGATIVE modulation of GABA-A."),
    ("DHEA (Dehydroepiandrosterone)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vivo_animal", 9,
     "Companion finding, opposite valence: in Flinders-sensitive-line rats, DHEA's "
     "antidepressant-like effect was mediated via delta-subunit GABA-A receptors in the "
     "mesolimbic system -- a POSITIVE functional modulation. The two studies (this row and the "
     "row above) directionally disagree, mirroring the tier-1 berberine/curcumin CYP3A4 "
     "dual-direction pattern -- pharmacologically real, not a data error."),

    # --- GABA ---
    ("Gamma-Aminobutyric acid (GABA)", "GABA_A", "agonist", "pharmacodynamic",
     "mixed_conflicting", 10,
     "GABA is the textbook endogenous GABA-A receptor agonist (source: NCBI Bookshelf "
     "NBK28090) -- receptor pharmacology itself is not in doubt. What IS genuinely contested "
     "for a SUPPLEMENT specifically is whether orally ingested GABA crosses the blood-brain "
     "barrier in meaningful concentration; a 2020 systematic review (source 11) notes GABA was "
     "'long thought to be unable to cross the BBB' and human CNS-penetration evidence is "
     "limited/inconsistent. Evidence_strength downgraded to mixed_conflicting specifically to "
     "reflect this route-of-administration caveat, not doubt about the receptor mechanism "
     "itself."),

    # --- beta-Carotene ---
    ("beta-Carotene", "CYP1A2", "modulates_uncertain", "pharmacokinetic",
     "mixed_conflicting", 12,
     "Paolini et al. 2001 (source 12): high-dose oral beta-carotene induced hepatic CYP1A1/2 "
     "in rats. Gradelet et al. 1996 (source 13) found beta-carotene itself did NOT induce "
     "CYP1A1/1A2 in rat liver -- only its cleavage metabolite (beta-apo-8'-carotenal) did. "
     "Directly conflicting rat studies."),
    ("beta-Carotene", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "in_vivo_animal", 12,
     "Rat-only, high/supraphysiologic dose (250-500 mg/kg); no confirmed human CYP3A4 data."),
    ("beta-Carotene", "ABCB1", "modulates_uncertain", "pharmacokinetic", "in_vitro", 14,
     "Acted as both a P-gp substrate and a competitive inhibitor of P-gp-mediated efflux in "
     "resistant Caco-2 and CEM/ADR5000 cell lines, comparable in potency to verapamil."),

    # --- Selenium ---
    ("Selenium (element)", "CYP1A2", "modulates_uncertain", "pharmacokinetic",
     "in_vivo_animal", 15,
     "CAVEAT: porcine study using pig CYP1A2; selenium-adequate diet increased activity/"
     "expression vs. deficient diet. Cross-species extrapolation to human CYP1A2 uncertain."),
    ("Selenium (element)", "CYP3A4", "modulates_uncertain", "pharmacokinetic",
     "in_vivo_animal", 15,
     "CAVEAT: same porcine study; measured CYP3A29, a pig PARALOG of human CYP3A4 (not a "
     "direct ortholog) -- decreased with selenium-adequate diet. Weakest-evidence edge in this "
     "batch by design of the source data, kept for completeness but should be the first "
     "candidate to drop or re-verify in any downstream use."),

    # --- N-Acetylcysteine (NAC) ---
    ("N-Acetylcysteine (NAC)", "ABCB1", "modulates_uncertain", "pharmacokinetic",
     "in_vivo_animal", 16,
     "Indirect mechanism: NAC's antioxidant/glutathione-repletion activity reversed "
     "oxidative-stress-driven P-gp overexpression at the rat blood-brain barrier (confirmed in "
     "vitro and in vivo, and in a phenytoin-resistance seizure model via the Nrf2 pathway). NOT "
     "a classic baseline PK inhibitor/substrate/inducer effect -- NAC normalizes an abnormally "
     "elevated state rather than modulating P-gp under normal conditions."),

    # --- Folic acid (Vitamin B9) ---
    ("Folic acid (Vitamin B9)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vitro", 17,
     "1988 rat brain membrane radioligand binding assay: folic acid enhanced binding of the "
     "convulsant ligand [3H]TBOB to the picrotoxin-sensitive site of the GABA-A complex -- "
     "consistent with folate's known proconvulsant/seizure-threshold-lowering effect."),
    ("Folic acid (Vitamin B9)", "GABA_A", "modulates_uncertain", "pharmacodynamic",
     "in_vitro", 18,
     "Separate, more recent study: folic acid increased GABRB1 (GABA-A beta-1 subunit) protein "
     "and mRNA expression in neuronal culture, concentration-dependently -- a different "
     "mechanism (gene expression) from the receptor-binding finding above, same target."),

    # --- Choline ---
    ("Choline", "CYP2D6", "inhibits", "pharmacokinetic", "in_vitro", 19,
     "Weak effect: ~22% inhibition at the highest tested concentration (1 umol/L), combined "
     "in vitro assay + docking study. See source note on independent-verification limits."),
    ("Choline", "CYP3A4", "inhibits", "pharmacokinetic", "in_vitro", 19,
     "Weak effect: ~27% inhibition at 1 umol/L, same study as CYP2D6 above."),
    ("Choline", "CYP1A2", "no_significant_effect", "pharmacokinetic", "in_vitro", 19,
     "No meaningful inhibitory activity found in the same study."),
    ("Choline", "ABCB1", "no_significant_effect", "pharmacokinetic", "in_vitro", 20,
     "Using a radiolabeled choline PET tracer analog ([18F]-fluorocholine): ABCB1 inhibition "
     "did not block metabolite efflux (a different transporter, ABCB4, did) -- tracer-analog "
     "study, not native choline, but directionally the cleanest evidence available."),
]

# Compounds researched but left with ZERO new edges -- an honest gap, not an oversight:
#
# - Lycopene: one directly on-target study exists (Sak et al. 2018, PMID 29322841, "The effect
#   of lycopene on cytochrome P450 isoenzymes and P-glycoprotein by using human liver microsomes
#   and Caco-2 cell monolayer model") but PubMed's bot-check wall blocked retrieval of the
#   actual result direction in this environment, both by the researching pass and by an
#   independent follow-up check. Rather than guess, this is left as a documented gap -- the
#   citation is real and worth manually pulling.
# - Iron: same situation. One directly on-target clinical study exists (IV iron and hepatic
#   CYP3A4 activity in hemodialysis patients via erythromycin breath test, PMID 18201586) but
#   the actual direction of the effect could not be retrieved past PubMed's bot-check wall.
# - Pyridoxine (Vitamin B6): only a single old (1980), low-confidence in vitro study was found,
#   and it tested pyridoxal/PLP (a related metabolite/cofactor form), not pyridoxine itself --
#   excluded for insufficient reliability, matching the CoQ10/5-HTP/Vitamin C tier-1 precedent
#   of not forcing weak evidence into an edge.
