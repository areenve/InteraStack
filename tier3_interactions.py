"""
v6 update: mechanistic/extract-level edges for the 18 tier-3 botanical/mixture
compounds (Kava, Black cohosh, Borage oil, Chamomile, Cod liver oil, Echinacea,
Fenugreek, Feverfew, Fish oil, Goldenseal, Grape seed extract, Hops, Licorice
root extract, Omega-3 fatty acids, Psyllium husk, Saw palmetto, Spirulina,
Bilberry extract). Researched via 18 parallel subagents (2 waves) against the
same 8-target schema and the same "trustworthy for GNN training" bar used for
tier-2. Run after add_tier2_interactions_batch3.py (v5).

STRICT FILTER POLICY (same as batch3/v5): any finding where the researching
subagent itself flagged inability to independently verify the direction or
content of a source (CAPTCHA block preventing abstract access, title-only
confirmation, secondary-source-only characterization) was EXCLUDED from this
file, even when a real, on-topic, non-fabricated citation existed. Two notable
exclusions on this basis, kept here only as documentation:
  - Kava vs. CYP3A4 (no_significant_effect, clinical): Gurley BJ, Swain A,
    Hubbard MA, et al. "Supplementation with goldenseal ... but not kava kava
    ... inhibits human CYP3A activity in vivo." Clin Pharmacol Ther. 2008.
    PMID 17495878 — would have been a valuable in-vitro/in-vivo discordance
    data point (contrasts with the in-vitro CYP3A4 inhibition edge that IS
    included below), but the subagent only confirmed the title, not the
    abstract, so it does not meet this round's verification bar.
  - Kava vs. ABCB1 (inhibits): Weiss J, Sauer A, Frank A, Unger M. "Extracts
    and kavalactones of Piper methysticum ... inhibit P-glycoprotein in
    vitro." Drug Metab Dispos. 2005. PMID 16051732 — same issue, title-only
    confirmation, excluded.
  - Saw palmetto vs. CYP2D6/CYP3A4: Markowitz JS et al. "Multiple doses of
    saw palmetto ... did not alter cytochrome P450 2D6 and 3A4 activity in
    normal volunteers." Clin Pharmacol Ther. 2003. PMID 14663456 — a real,
    independent corroborating clinical study, but only the title (not the
    abstract) was confirmed; excluded as a separate DB row, mentioned only in
    notes on the Gurley-2004-sourced Saw palmetto edges below.

REDUNDANT-CORROBORATION CONSOLIDATION: where 2-3 independently verified
studies supported the exact same compound-target-relationship triple in the
same direction (Hops -> GABA_A via three studies; Spirulina -> ABCB1 via two
c-phycocyanin studies), only one representative edge was inserted (the most
extract-level / highest evidence-tier source), with the corroborating
study(ies) cited in the notes field rather than as duplicate rows. This
mirrors how Menaquinone reused a shared source in batch3 rather than
duplicating near-identical edges.

DIRECTIONALLY-MIXED PATTERN (same "berberine/curcumin" precedent as v3/v4,
DHEA in v4, Pregnenolone in v5): this round adds new in-vitro/in-vivo
discordance instances for Fenugreek (CYP2D6, CYP3A4), Licorice root extract
(CYP2D6, CYP3A4), and Grape seed extract (CYP3A4) — each shows a clear in
vitro inhibition signal from human liver microsomes/cell assays that did NOT
translate into a significant effect in a clinical human phenotyping study.
Grape seed extract's ABCB1 target also shows a genuine directionally-mixed
pair (Lin 2020: inhibits, in cancer cell line reversing MDR; Redan 2017:
induces, in a chronic-adaptation intestinal Caco-2 model) - both edges are
kept since the discordance is real and mechanistically explicable (acute
reversal vs. chronic adaptive response), not a verification failure.

ZERO-EDGE COMPOUNDS (exhaustively searched, no qualifying evidence found -
legitimate absence, not merely unresearched):
  - Borage oil (mixture): no CYP/ABCB1/GABA_A evidence found for GLA;
    DrugBank/PubChem/MSKCC all confirm "no well-documented interactions."
    A single old case report of borage-oil-associated seizure exists but has
    no defined GABA_A mechanism.
  - Cod liver oil (mixture): no cod-liver-oil-SPECIFIC evidence found for any
    of the 8 targets (including the plausible CYP24A1/vitamin-D angle, which
    was specifically investigated and came up empty); generic DHA/fish-oil
    evidence exists but does not transfer to this distinct compound_id per
    the disambiguation rule.
  - Fish oil (EPA/DHA mixture): no evidence specific to "fish oil" as a
    product (as opposed to isolated EPA/DHA, which already have their own
    edges, or cod liver oil / omega-3 products, which are separate nodes).
  - Psyllium husk (fiber, mixture): confirmed that psyllium's real drug
    interactions are physical/mechanical (viscous gel trapping/binding
    co-administered drugs in the GI lumen), not enzyme/transporter/receptor-
    mediated - this is expected and correctly excluded, not a research gap.
"""

NEW_SOURCES = [
    # 0
    ("Mathews JM, Etheridge AS, Black SR. \"Inhibition of human cytochrome P450 activities by kava extract and kavalactones.\" Drug Metab Dispos. 2002;30(11):1153-7. PMID: 12386118.",
     "https://pubmed.ncbi.nlm.nih.gov/12386118/"),
    # 1
    ("Chua HC, Christensen ET, Hoestgaard-Jensen K, Hartiadi LY, Ramzan I, Jensen AA, Absalom NL, Chebib M. \"Kavain, the Major Constituent of the Anxiolytic Kava Extract, Potentiates GABAA Receptors: Functional Characteristics and Molecular Mechanism.\" PLoS One. 2016;11(6):e0157700. PMID: 27332705.",
     "https://pubmed.ncbi.nlm.nih.gov/27332705/"),
    # 2
    ("Gurley BJ, Gardner SF, Hubbard MA, Williams DK, Gentry WB, Khan IA, Shah A. \"In vivo effects of goldenseal, kava kava, black cohosh, and valerian on human cytochrome P450 1A2, 2D6, 2E1, and 3A4/5 phenotypes.\" Clin Pharmacol Ther. 2005;77(5):415-26. PMID: 15900287.",
     "https://pubmed.ncbi.nlm.nih.gov/15900287/"),
    # 3
    ("Budzinski JW, Foster BC, Vandenhoek S, Arnason JT. \"An in vitro evaluation of human cytochrome P450 3A4 inhibition by selected commercial herbal extracts and tinctures.\" Phytomedicine. 2000;7(4):273-282. PMID: 10969720.",
     "https://pubmed.ncbi.nlm.nih.gov/10969720/"),
    # 4
    ("Viola H, Wasowski C, Levi de Stein M, Wolfman C, Silveira R, Dajas F, Medina JH, Paladini AC. \"Apigenin, a component of Matricaria recutita flowers, is a central benzodiazepine receptors-ligand with anxiolytic effects.\" Planta Med. 1995;61(3):213-216. PMID: 7617761.",
     "https://pubmed.ncbi.nlm.nih.gov/7617761/"),
    # 5
    ("Gurley BJ, Gardner SF, Hubbard MA, Williams DK, Gentry WB, Carrier J, Khan IA, Edwards DJ, Shah A. \"In vivo assessment of botanical supplementation on human cytochrome P450 phenotypes: Citrus aurantium, Echinacea purpurea, milk thistle, and saw palmetto.\" Clin Pharmacol Ther. 2004;76(5):428-440. PMID: 15536458.",
     "https://pubmed.ncbi.nlm.nih.gov/15536458/"),
    # 6
    ("Al-Jenoobi FI, Al-Thukair AA, Alam MA, Abbas FA, Al-Mohizea AM, Alkharfy KM, Al-Suwayeh SA. \"Effect of Trigonella foenum-graecum L. on Metabolic Activity of CYP2D6 and CYP3A4.\" Forsch Komplementmed. 2015;22(6). PMID: 26335391.",
     "https://pubmed.ncbi.nlm.nih.gov/26335391/"),
    # 7
    ("Unger M, Frank A. \"Simultaneous determination of the inhibitory potency of herbal extracts on the activity of six major cytochrome P450 enzymes using liquid chromatography/mass spectrometry.\" Rapid Commun Mass Spectrom. 2004;18(19):2273-81. PMID: 15384148.",
     "https://pubmed.ncbi.nlm.nih.gov/15384148/"),
    # 8
    ("Etheridge AS, Black SR, Patel PR, So J, Mathews JM. \"An in vitro evaluation of cytochrome P450 inhibition and P-glycoprotein interaction with goldenseal, Ginkgo biloba, grape seed, milk thistle, and ginseng extracts and their constituents.\" Planta Med. 2007. PMID: 17611934.",
     "https://pubmed.ncbi.nlm.nih.gov/17611934/"),
    # 9
    ("Goey AK, Meijerman I, Beijnen JH, Schellens JH. \"The effect of grape seed extract on the pharmacokinetics of dextromethorphan in healthy volunteers.\" Eur J Clin Pharmacol. 2013. PMID: 23881421.",
     "https://pubmed.ncbi.nlm.nih.gov/23881421/"),
    # 10
    ("Xue B, Qualls C, Lanthiez A, Lu QY, Yang J, Lee RP, Neis P, Mao JT. \"The Effects of a Grape Seed Procyanidin Extract on Cytochrome P450 3A4 Activity and Inflammatory Mediators in the Lungs of Heavy Active and Former Smokers.\" Int J Mol Sci. 2024. PMID: 39684816.",
     "https://pubmed.ncbi.nlm.nih.gov/39684816/"),
    # 11
    ("Lin KN, Jiang YL, Zhang SG, Huang SY, Li H. \"Grape seed proanthocyanidin extract reverses multidrug resistance in HL-60/ADR cells via inhibition of the PI3K/Akt signaling pathway.\" Biomed Pharmacother. 2020. PMID: 32007917.",
     "https://pubmed.ncbi.nlm.nih.gov/32007917/"),
    # 12
    ("Redan BW, Chegeni M, Ferruzzi MG. \"Differentiated Caco-2 cell monolayers exhibit adaptation in the transport and metabolism of flavan-3-ols with chronic exposure to both isolated flavan-3-ols and enriched extracts.\" Food Funct. 2017. PMID: 27808339.",
     "https://pubmed.ncbi.nlm.nih.gov/27808339/"),
    # 13
    ("Min B, Ahn Y, Cho HJ, Kwak WK, Suh HJ, Jo K. \"GABA(A) Receptor-Mediated Sleep-Promoting Effect of Saaz-Saphir Hops Mixture Containing Xanthohumol and Humulone.\" 2021. PMID: 34885687.",
     "https://pubmed.ncbi.nlm.nih.gov/34885687/"),
    # 14
    ("Liu J, Banuvar S, Viana M, Barengolts E, Chen SN, Pauli GF, van Breemen RB. \"Pharmacokinetic Interactions of a Licorice Dietary Supplement with Cytochrome P450 Enzymes in Female Participants.\" Drug Metab Dispos. 2023;51(2):199-204. PMID: 36328482.",
     "https://dmd.aspetjournals.org/content/51/2/199"),
    # 15
    ("Pandit S, Ponnusankar S, Bandyopadhyay A, Ota S, Mukherjee PK. \"Exploring the possible metabolism mediated interaction of Glycyrrhiza glabra extract with CYP3A4 and CYP2D6.\" Phytother Res. 2011;25(10):1429-34. PMID: 21351298.",
     "https://pubmed.ncbi.nlm.nih.gov/21351298/"),
    # 16
    ("LOVAZA (omega-3-acid ethyl esters) FDA Prescribing Information, Section 12.3 Clinical Pharmacology - Drug Interaction Studies (14-day trials with simvastatin 80mg and atorvastatin 80mg showing no significant effect on CYP3A4-substrate statin AUC/Cmax).",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=21cfa4ce-0b05-47ed-b268-339eb1b83b75"),
    # 17
    ("Savranoglu S, Tumer TB. \"Inhibitory effects of spirulina platensis on carcinogen-activating cytochrome P450 isozymes and potential for drug interactions.\" Int J Toxicol. 2013;32(5):376-84. PMID: 24082030.",
     "https://pubmed.ncbi.nlm.nih.gov/24082030/"),
    # 18
    ("Nishanth RP, Ramakrishna BS, Jyotsna RG, Roy KR, Reddy GV, Reddy PK, Reddanna P. \"C-Phycocyanin inhibits MDR1 through reactive oxygen species and cyclooxygenase-2 mediated pathways in human hepatocellular carcinoma cell line.\" Eur J Pharmacol. 2010. PMID: 20858479.",
     "https://pubmed.ncbi.nlm.nih.gov/20858479/"),
    # 19
    ("Kara M, Hasbal-Celikok G, Wilson JM, et al. \"In vitro mechanistic studies and potential health benefits of a standardized bilberry extract in low mood and cognitive enhancement.\" Frontiers in Nutrition. 2025. PMID: 40823035.",
     "https://pubmed.ncbi.nlm.nih.gov/40823035/"),
]

# (compound_name, target_symbol, relationship, mechanism_type, evidence_strength, source_idx, notes)
NEW_EDGES = [
    # --- Kava extract (kavalactone mixture) ---
    ("Kava extract (kavalactone mixture)", "CYP1A2", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 0,
     "Whole kava extract (100 uM total kavalactones) caused 56% inhibition of CYP1A2 activity in human liver microsomes after 15-min NADPH preincubation."),
    ("Kava extract (kavalactone mixture)", "CYP2C9", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 0,
     "Whole extract produced 92% inhibition (strongest of all CYPs tested in this panel); isolated kavalactones desmethoxyyangonin, methysticin, and dihydromethysticin also inhibited individually, while kawain had no effect."),
    ("Kava extract (kavalactone mixture)", "CYP2C19", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 0,
     "Whole extract gave 86% inhibition; dihydromethysticin alone reproduced strong inhibition (76%) in isolated-kavalactone testing, while kawain did not inhibit."),
    ("Kava extract (kavalactone mixture)", "CYP2D6", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 0,
     "Whole extract gave 73% inhibition; methysticin alone gave 44% inhibition in isolated testing."),
    ("Kava extract (kavalactone mixture)", "CYP3A4", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 0,
     "Whole extract gave 78% inhibition in human liver microsomes; methylenedioxyphenyl-bearing kavalactones (methysticin, dihydromethysticin) formed 455 nm metabolic-intermediate complexes, a mechanistic-inactivation signature. NOTE: a separate clinical human study (Gurley et al. 2008, PMID 17495878) reportedly found kava did NOT inhibit CYP3A4 in vivo, an in-vitro/in-vivo discordance pattern seen elsewhere in this database — but that clinical finding was excluded from this database because the researching subagent could only confirm its title, not its abstract, under this round's stricter verification bar."),
    ("Kava extract (kavalactone mixture)", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vitro", 1,
     "Kavain (a principal kavalactone of the extract) directly potentiates GABA_A receptor currents via a distinct allosteric site (electrophysiology); functionally a positive allosteric modulator rather than a classical orthosteric agonist."),

    # --- Black cohosh extract (mixture) ---
    ("Black cohosh extract (mixture)", "CYP2D6", "inhibits", "pharmacokinetic", "clinical_human", 2,
     "Human phenotyping trial (probe-drug cocktail) after 14-28 days of black cohosh supplementation found statistically significant CYP2D6 inhibition (difference -0.046; 95% CI -0.085 to -0.007), but the magnitude (~7%) was judged not clinically relevant."),
    ("Black cohosh extract (mixture)", "CYP3A4", "no_significant_effect", "pharmacokinetic", "clinical_human", 2,
     "Same in vivo phenotyping study; black cohosh produced no significant change in the CYP3A4/5 phenotypic ratio, unlike goldenseal (tested in the same study) which strongly inhibited this pathway."),
    ("Black cohosh extract (mixture)", "CYP1A2", "no_significant_effect", "pharmacokinetic", "clinical_human", 2,
     "Same study; no significant change in CYP1A2 phenotypic activity was observed with black cohosh supplementation."),

    # --- Chamomile extract (mixture) ---
    ("Chamomile extract (mixture)", "CYP3A4", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 3,
     "Commercial ethanolic Matricaria chamomilla extract inhibited CYP3A4-mediated metabolite formation in a fluorometric microtiter-plate assay (IC50 in the 1-2% of full-strength range), placing chamomile in a moderate-potency tier among herbal extracts screened."),
    ("Chamomile extract (mixture)", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vitro", 4,
     "Apigenin, a chamomile flavonoid, competitively inhibited [3H]flunitrazepam binding at the central benzodiazepine site (Ki = 4 uM) and produced anxiolytic-like effects in mice without anticonvulsant/myorelaxant activity. IMPORTANT CAVEAT: tested as purified apigenin, not whole chamomile extract/tea - attached here as the closest matching compound node, but should be understood as isolated-constituent evidence, not direct whole-extract testing."),

    # --- Echinacea extract (mixture) ---
    ("Echinacea extract (mixture)", "CYP1A2", "no_significant_effect", "pharmacokinetic", "clinical_human", 5,
     "Healthy volunteers took Echinacea purpurea root extract for 14 days; a validated CYP probe-drug cocktail (caffeine for CYP1A2) showed no significant change in phenotypic metabolic ratio versus baseline."),
    ("Echinacea extract (mixture)", "CYP2D6", "no_significant_effect", "pharmacokinetic", "clinical_human", 5,
     "Debrisoquine-based CYP2D6 phenotyping showed no significant change with 14-day Echinacea purpurea supplementation in this cocktail-probe clinical study."),
    ("Echinacea extract (mixture)", "CYP3A4", "no_significant_effect", "pharmacokinetic", "clinical_human", 5,
     "Midazolam/alprazolam-based CYP3A4 phenotyping in this trial found the effect of E. purpurea on CYP3A4 activity to be minor and not statistically significant."),

    # --- Fenugreek extract (mixture) ---
    ("Fenugreek extract (mixture)", "CYP2D6", "inhibits", "pharmacokinetic", "in_vitro", 6,
     "Human liver microsome assay using dextromethorphan as CYP2D6/CYP3A4 probe substrate; fenugreek alcoholic extract at 50 and 100 ug/mL inhibited CYP2D6 activity in vitro."),
    ("Fenugreek extract (mixture)", "CYP3A4", "inhibits", "pharmacokinetic", "in_vitro", 6,
     "Same study; fenugreek extract at 50-100 ug/mL inhibited CYP3A4 activity in human liver microsomes."),
    ("Fenugreek extract (mixture)", "CYP2D6", "no_significant_effect", "pharmacokinetic", "clinical_human", 6,
     "In a 6-subject human study (dextromethorphan probe, 1 week fenugreek seed powder/extract administration), fenugreek did not significantly alter CYP2D6 metabolic activity - the in vitro inhibition signal did not translate in vivo."),
    ("Fenugreek extract (mixture)", "CYP3A4", "no_significant_effect", "pharmacokinetic", "clinical_human", 6,
     "Same 6-subject human study; no significant in vivo inhibition of CYP3A4 metabolic activity despite the in vitro signal."),

    # --- Feverfew extract (mixture) ---
    ("Feverfew extract (mixture)", "CYP3A4", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 7,
     "Feverfew herb extract was among herbal extracts screened in vitro against six major human CYP isoforms using human liver microsomes/LC-MS (IC50 range 20-1000 ug/mL across all herbs tested). Corroborated by MSKCC 'About Herbs' monograph citing the same source."),
    ("Feverfew extract (mixture)", "CYP2D6", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 7,
     "Same six-CYP in vitro screening panel; feverfew extract showed inhibitory activity against CYP2D6."),
    ("Feverfew extract (mixture)", "CYP2C9", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 7,
     "Same study/panel; feverfew extract inhibited CYP2C9 activity in vitro."),
    ("Feverfew extract (mixture)", "CYP2C19", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 7,
     "Same study/panel; feverfew extract inhibited CYP2C19 activity in vitro."),
    ("Feverfew extract (mixture)", "CYP1A2", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 7,
     "Same study/panel; feverfew extract inhibited CYP1A2 activity in vitro. Isoform-specific IC50 values for feverfew individually were not reported (only a collective range across all herbs tested)."),

    # --- Goldenseal extract (mixture) ---
    ("Goldenseal extract (mixture)", "CYP2D6", "inhibits", "pharmacokinetic", "clinical_human", 2,
     "Randomized in vivo phenotyping study; goldenseal supplementation (whole root extract, not isolated berberine) produced ~40% reduction in debrisoquine-based CYP2D6 metabolic ratio (difference -0.228, 95% CI -0.268 to -0.188), statistically and clinically significant."),
    ("Goldenseal extract (mixture)", "CYP3A4", "inhibits", "pharmacokinetic", "clinical_human", 2,
     "Using midazolam as CYP3A4/5 probe, goldenseal extract caused ~40% inhibition (difference -1.501, 95% CI -1.840 to -1.163), statistically significant; authors explicitly warn of DDI risk with CYP3A4/5-substrate drugs."),
    ("Goldenseal extract (mixture)", "CYP1A2", "no_significant_effect", "pharmacokinetic", "clinical_human", 2,
     "Caffeine-based CYP1A2 phenotypic ratio showed no significant change after goldenseal supplementation in the same trial arm."),

    # --- Grape seed extract (proanthocyanidin mixture) ---
    ("Grape seed extract (proanthocyanidin mixture)", "CYP3A4", "inhibits", "pharmacokinetic", "in_vitro", 8,
     "Grape seed extract produced >=50% inhibition of CYP3A4 activity at 10 uM in a human liver microsome/recombinant enzyme screening panel alongside other popular botanicals."),
    ("Grape seed extract (proanthocyanidin mixture)", "CYP2C9", "inhibits", "pharmacokinetic", "in_vitro", 8,
     "Same panel; grape seed extract gave >=50% inhibition of CYP2C9 at 10 uM."),
    ("Grape seed extract (proanthocyanidin mixture)", "ABCB1", "no_significant_effect", "pharmacokinetic", "in_vitro", 8,
     "In the same screen, grape seed extract's effect on P-glycoprotein was described as modest relative to goldenseal/ginsenoside Rh1; authors state drug clearance changes are 'less so by Pgp-mediated effects' for these herbs."),
    ("Grape seed extract (proanthocyanidin mixture)", "CYP2D6", "no_significant_effect", "pharmacokinetic", "clinical_human", 9,
     "Healthy-volunteer dextromethorphan phenotyping study (grape seed extract 100 mg TID for 3 days). Metabolic ratio change not statistically or clinically significant (GMR 1.10, 90% CI 0.93-1.30) despite prior in-vitro inhibition signal at CYP3A4/CYP2C9."),
    ("Grape seed extract (proanthocyanidin mixture)", "CYP3A4", "no_significant_effect", "pharmacokinetic", "clinical_human", 10,
     "3-month grape seed procyanidin extract trial in smokers/former smokers; CYP3A4 activity assessed via urinary cortisol-to-6beta-hydroxycortisol ratio showed no significant alteration, contrasting with the in-vitro inhibition signal (directionally mixed pattern - in vitro inhibition did not translate clinically)."),
    ("Grape seed extract (proanthocyanidin mixture)", "ABCB1", "inhibits", "pharmacokinetic", "in_vitro", 11,
     "In adriamycin-resistant HL-60/ADR leukemia cells, grape seed proanthocyanidin extract downregulated MDR1(ABCB1)/MRP1/LRP protein expression via PI3K/Akt inhibition, increasing intracellular drug accumulation and reversing multidrug resistance."),
    ("Grape seed extract (proanthocyanidin mixture)", "ABCB1", "induces", "pharmacokinetic", "in_vitro", 12,
     "Chronic (adaptive) pretreatment of differentiated Caco-2 intestinal monolayers with grape seed extract significantly increased ABCB1 expression - opposite direction from the acute cancer-cell reversal effect above, likely reflecting an adaptive intestinal-barrier response to chronic flavan-3-ol exposure vs. an acute effect in a drug-resistant cancer cell line. Genuine directionally-mixed finding, not a verification failure."),

    # --- Hops extract (mixture) ---
    ("Hops extract (mixture)", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vivo_animal", 13,
     "Direct whole-extract evidence: 3-week oral dosing with a Saaz-Saphir hops mixture (containing xanthohumol and humulone) increased brain GABA content and GABA_A receptor expression in mice and increased NREM/delta-wave sleep in a caffeine-induced insomnia model; GABA_A antagonists picrotoxin and bicuculline abolished the sleep-promoting effect of both the whole mixture and its isolated constituents, confirming GABA_A dependence. Corroborated by two independent in vitro electrophysiology/binding studies on isolated humulone and 6-prenylnaringenin (Benkherouf et al. 2020, PMID 33177986 and PMID 32001220), both showing positive allosteric modulation at GABA_A receptors via a flumazenil-insensitive (non-benzodiazepine) site."),

    # --- Licorice root extract (mixture) ---
    ("Licorice root extract (mixture)", "CYP1A2", "no_significant_effect", "pharmacokinetic", "clinical_human", 14,
     "Phase-1 trial, 14 healthy peri/postmenopausal women took a standardized, glycyrrhizic-acid-depleted licorice root extract BID for 2 weeks; caffeine (CYP1A2 probe) AUC showed no significant change per FDA interaction criteria."),
    ("Licorice root extract (mixture)", "CYP2C9", "no_significant_effect", "pharmacokinetic", "clinical_human", 14,
     "Same trial; tolbutamide (CYP2C9 probe) AUC unchanged after 2-week licorice extract dosing."),
    ("Licorice root extract (mixture)", "CYP2D6", "no_significant_effect", "pharmacokinetic", "clinical_human", 14,
     "Same trial; dextromethorphan (CYP2D6 probe) metabolic ratio/AUC showed no significant PK interaction after licorice extract co-administration."),
    ("Licorice root extract (mixture)", "CYP3A4", "no_significant_effect", "pharmacokinetic", "clinical_human", 14,
     "Same trial; alprazolam (CYP3A4/5 probe) AUC unchanged. Extract deliberately depleted of glycyrrhizic acid, contrasting with the in-vitro inhibition signal seen for crude (non-depleted) extract below."),
    ("Licorice root extract (mixture)", "CYP3A4", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 15,
     "Standardized G. glabra rhizome extract (whole extract, not purified glycyrrhizin) tested against pooled human liver microsomes via fluorimetric CYP450 inhibition assay; weak inhibition (~23.2% +/- 1.84%) with a higher (weaker) IC50 than the ketoconazole positive control. Directionally mixed with the clinical no-effect finding above - weak in vitro signal that did not appear significant in the (glycyrrhizic-acid-depleted) clinical trial."),
    ("Licorice root extract (mixture)", "CYP2D6", "inhibits", "pharmacokinetic", "extract_level_not_compound_specific", 15,
     "Same standardized extract showed weak CYP2D6 inhibition in the fluorimetric assay (IC50 higher/weaker than the quinidine positive control); authors concluded overall 'weak interaction potential.' Directionally mixed with the clinical no-effect finding above."),

    # --- Omega-3 fatty acids (mixture) ---
    ("Omega-3 fatty acids (mixture)", "CYP3A4", "no_significant_effect", "pharmacokinetic", "clinical_human", 16,
     "In separate 14-day trials in healthy adults, coadministration of LOVAZA (omega-3-acid ethyl esters) 4 g/day with simvastatin 80mg and with atorvastatin 80mg - both sensitive CYP3A4 substrates - did not affect AUC/Cmax of the statins or their active metabolites, indicating no clinically significant CYP3A4 modulation by the combined EPA/DHA ethyl ester product specifically (as distinct from isolated EPA or DHA, which have their own separate edges in this database)."),

    # --- Saw palmetto extract (mixture) ---
    ("Saw palmetto extract (mixture)", "CYP1A2", "no_significant_effect", "pharmacokinetic", "clinical_human", 5,
     "Same panel study as Echinacea/milk thistle/C. aurantium; saw palmetto arm produced no significant alteration in the caffeine-based CYP1A2 phenotypic metabolic ratio versus baseline."),
    ("Saw palmetto extract (mixture)", "CYP2D6", "no_significant_effect", "pharmacokinetic", "clinical_human", 5,
     "Debrisoquine-based CYP2D6 phenotyping showed no significant change with saw palmetto supplementation; corroborated by an independent clinical PK study (Markowitz et al. 2003, PMID 14663456, title-confirmed: 'Multiple doses of saw palmetto did not alter cytochrome P450 2D6 and 3A4 activity in normal volunteers') which was not added as a separate DB row since only its title, not abstract, was verified."),
    ("Saw palmetto extract (mixture)", "CYP3A4", "no_significant_effect", "pharmacokinetic", "clinical_human", 5,
     "Alprazolam/midazolam-based CYP3A4 phenotyping showed no significant alteration by saw palmetto; abstract explicitly concludes saw palmetto poses 'minimal risk for CYP-mediated herb-drug interactions.' See CYP2D6 note above for independent corroborating study."),

    # --- Spirulina (whole-food extract) ---
    ("Spirulina (whole-food extract)", "CYP1A2", "inhibits", "pharmacokinetic", "in_vivo_animal", 17,
     "Oral Spirulina platensis supplementation in rats for 5 weeks caused significant downregulation of hepatic CYP1A2 mRNA/protein expression and inhibition of CYP1A2 enzymatic activity; authors flag potential for drug interactions."),
    ("Spirulina (whole-food extract)", "ABCB1", "inhibits", "pharmacokinetic", "in_vitro", 18,
     "C-phycocyanin (the major biliprotein pigment of Spirulina platensis) downregulated MDR1(P-glycoprotein/ABCB1) expression in a human hepatocellular carcinoma cell line via ROS- and COX-2-mediated signaling. Corroborated by an independent study (Roy et al. 2007, PMID 17303067) showing C-phycocyanin suppressed carcinogen-induced MDR1 expression in mouse macrophage cells via a ROS-mediated mechanism."),

    # --- Bilberry extract (anthocyanin mixture) ---
    ("Bilberry extract (anthocyanin mixture)", "GABA_A", "modulates_uncertain", "pharmacodynamic", "in_vitro", 19,
     "Radioligand GABA_A receptor binding assay on standardized bilberry extract showed a concentration-dependent reduction in specific binding (IC50 = 746.3 +/- 486 ug/mL), interpreted by the authors as moderate affinity for GABA_A receptor sites. Binding/displacement assay only - functional agonist vs. antagonist direction not established."),
]
