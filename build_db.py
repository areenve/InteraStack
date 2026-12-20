#!/usr/bin/env python3
"""
InteraStack database builder — Step 1 (+ seed of Step 2/3) of the methodology.

Populates a SQLite database with:
  - compounds: live-verified identity data pulled from PubChem (PUG View), Aug 2026
  - targets: enzymes / transporters / receptors relevant to supplement interactions
  - interactions: literature-curated, directionally-typed compound-target edges
  - supplements / supplement_compounds: consumer-facing product-name -> compound mapping
    (the corrected role for label-database-type sources, per the proposal's Step 1 fix)
  - sources: full citation provenance for every edge, so nothing is asserted without a reference

All compound identity fields (pubchem_cid, molecular_formula, canonical_smiles, iupac_name)
were fetched live from PubChem on 2026-08-12 and cross-checked against the compound's
known formula before being accepted -- two initial CID resolutions (Hyperforin, Coenzyme Q10)
were caught as wrong during that check and corrected. See DB_NOTES.md for the full account.
"""
import sqlite3, os, datetime

DB_PATH = "/tmp/interastack_db/interastack.db"
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")
cur = conn.cursor()

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
cur.executescript("""
CREATE TABLE compounds (
    compound_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name              TEXT NOT NULL,
    tier              INTEGER NOT NULL CHECK (tier IN (1,2,3)),
    pubchem_cid        INTEGER UNIQUE,
    molecular_formula  TEXT,
    molecular_weight   REAL,
    canonical_smiles   TEXT,
    iupac_name          TEXT,
    data_source         TEXT NOT NULL DEFAULT 'PubChem PUG View (live fetch)',
    verified_against_known_formula INTEGER NOT NULL DEFAULT 1,
    fetched_at          TEXT,
    notes                TEXT
);

CREATE TABLE targets (
    target_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol      TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    type        TEXT NOT NULL CHECK (type IN ('enzyme','transporter','receptor'))
);

CREATE TABLE sources (
    source_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    citation    TEXT NOT NULL,
    url         TEXT
);

CREATE TABLE interactions (
    interaction_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    compound_id      INTEGER NOT NULL REFERENCES compounds(compound_id),
    target_id        INTEGER NOT NULL REFERENCES targets(target_id),
    relationship     TEXT NOT NULL CHECK (relationship IN
                        ('inhibits','induces','substrate_of','agonist',
                         'modulates_uncertain','no_significant_effect')),
    mechanism_type   TEXT NOT NULL CHECK (mechanism_type IN
                        ('pharmacokinetic','pharmacodynamic')),
    evidence_strength TEXT NOT NULL CHECK (evidence_strength IN
                        ('clinical_human','in_vivo_animal','in_vitro',
                         'mixed_conflicting','extract_level_not_compound_specific')),
    source_id        INTEGER NOT NULL REFERENCES sources(source_id),
    notes            TEXT
);

CREATE TABLE supplements (
    supplement_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    common_name         TEXT NOT NULL,
    botanical_or_source TEXT
);

CREATE TABLE supplement_compounds (
    supplement_id   INTEGER NOT NULL REFERENCES supplements(supplement_id),
    compound_id     INTEGER NOT NULL REFERENCES compounds(compound_id),
    role            TEXT DEFAULT 'primary_active_compound',
    PRIMARY KEY (supplement_id, compound_id)
);

-- Literature-evidence compound<->compound edges, bootstrapped from SUPP.AI's published
-- extraction dataset (Xu et al. 2020; github.com/lucylw/supp-ai-extracted-sdi-data).
-- These are DISTINCT from `interactions`: they are unverified textual co-mentions of two
-- entities in a biomedical abstract, not hand-checked mechanistic claims. Every row traces
-- to a real PMID. This is deliberately kept as a separate, lower-confidence table rather
-- than merged into `interactions` -- exactly the SUPP.AI-vs-InteraStack distinction the
-- proposal's Related Work section describes, now implemented as two tables in one schema.
CREATE TABLE literature_interactions (
    lit_interaction_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    compound_a_id        INTEGER NOT NULL REFERENCES compounds(compound_id),
    compound_b_id        INTEGER NOT NULL REFERENCES compounds(compound_id),
    evidence_sentence     TEXT NOT NULL,
    cui_pair               TEXT,
    paper_pmid              INTEGER,
    paper_title              TEXT,
    paper_year                INTEGER,
    n_evidence_sentences       INTEGER NOT NULL DEFAULT 1,
    source                       TEXT NOT NULL DEFAULT 'SUPP.AI extraction dataset (unverified literature co-mention)'
);

-- Step 3 preview: derived view of the interaction NETWORK -- pairs of compounds
-- that touch the same target, which is exactly the graph-construction logic
-- described in the proposal's Step 3.
CREATE VIEW shared_target_pairs AS
SELECT
    c1.name            AS compound_a,
    i1.relationship    AS relationship_a,
    c2.name            AS compound_b,
    i2.relationship    AS relationship_b,
    t.symbol           AS shared_target,
    t.type             AS target_type,
    CASE WHEN i1.relationship = i2.relationship THEN 'concordant' ELSE 'directionally_mixed' END AS direction_flag
FROM interactions i1
JOIN interactions i2
    ON i1.target_id = i2.target_id AND i1.compound_id < i2.compound_id
JOIN compounds c1 ON c1.compound_id = i1.compound_id
JOIN compounds c2 ON c2.compound_id = i2.compound_id
JOIN targets t ON t.target_id = i1.target_id
WHERE i1.relationship IN ('inhibits','induces','substrate_of')
  AND i2.relationship IN ('inhibits','induces','substrate_of');
""")

fetched_at = "2026-08-12"

# ---------------------------------------------------------------------------
# Targets (enzymes / transporters / receptors)
# ---------------------------------------------------------------------------
targets = [
    ("CYP3A4", "Cytochrome P450 3A4", "enzyme"),
    ("CYP2D6", "Cytochrome P450 2D6", "enzyme"),
    ("CYP2C9", "Cytochrome P450 2C9", "enzyme"),
    ("CYP2C19", "Cytochrome P450 2C19", "enzyme"),
    ("CYP1A2", "Cytochrome P450 1A2", "enzyme"),
    ("CYP24A1", "Cytochrome P450 24A1 (vitamin D 24-hydroxylase)", "enzyme"),
    ("ABCB1", "ATP-binding cassette subfamily B member 1 (P-glycoprotein / P-gp)", "transporter"),
    ("GABA_A", "GABA-A receptor", "receptor"),
]
cur.executemany("INSERT INTO targets (symbol, name, type) VALUES (?,?,?)", targets)
target_id = {row[0]: i + 1 for i, row in enumerate(targets)}

# ---------------------------------------------------------------------------
# Compounds -- live PubChem data, verified 2026-08-12
# (name, pubchem_cid, formula, mw, smiles, iupac_name)
# ---------------------------------------------------------------------------
compounds = [
    ("Curcumin", 969516, "C21H20O6", 368.38,
     "COC1=C(C=CC(=C1)/C=C/C(=O)CC(=O)/C=C/C2=CC(=C(C=C2)O)OC)O",
     "(1E,6E)-1,7-bis(4-hydroxy-3-methoxyphenyl)hepta-1,6-diene-3,5-dione"),
    ("Berberine", 2353, "C20H18NO4+", 336.4,
     "COC1=C(C2=C[N+]3=C(C=C2C=C1)C4=CC5=C(C=C4CC3)OCO5)OC",
     "16,17-dimethoxy-5,7-dioxa-13-azoniapentacyclo[11.8.0.0^2,10.0^4,8.0^15,20]henicosa-1(13),2,4(8),9,14,16,18,20-octaene"),
    ("Piperine", 638024, "C17H19NO3", 285.34,
     "C1CCN(CC1)C(=O)/C=C/C=C/C2=CC3=C(C=C2)OCO3",
     "(2E,4E)-5-(1,3-benzodioxol-5-yl)-1-piperidin-1-ylpenta-2,4-dien-1-one"),
    ("Quercetin", 5280343, "C15H10O7", 302.24,
     "C1=CC(=C(C=C1C2=C(C(=O)C3=C(C=C(C=C3O2)O)O)O)O)O",
     "2-(3,4-dihydroxyphenyl)-3,5,7-trihydroxychromen-4-one"),
    ("Resveratrol", 445154, "C14H12O3", 228.24,
     "C1=CC(=CC=C1/C=C/C2=CC(=CC(=C2)O)O)O",
     "5-[(E)-2-(4-hydroxyphenyl)ethenyl]benzene-1,3-diol"),
    ("Epigallocatechin gallate (EGCG)", 65064, "C22H18O11", 458.4,
     "C1[C@H]([C@H](OC2=CC(=CC(=C21)O)O)C3=CC(=C(C(=C3)O)O)O)OC(=O)C4=CC(=C(C(=C4)O)O)O",
     "[(2R,3R)-5,7-dihydroxy-2-(3,4,5-trihydroxyphenyl)-3,4-dihydro-2H-chromen-3-yl] 3,4,5-trihydroxybenzoate"),
    ("Silybin", 1549163, "C25H22O10", 482.4,
     "COC1=C(C=CC(=C1)[C@H]2[C@@H](OC3=C(O2)C=C(C=C3)[C@H]4[C@@H](C(=O)C5=C(C=C(C=C5O4)O)O)O)CO)O",
     "(2S,3S)-3,5,7-trihydroxy-2-[(2S,3S)-3-(4-hydroxy-3-methoxyphenyl)-2-(hydroxymethyl)-2,3-dihydro-1,4-benzodioxin-6-yl]-2,3-dihydrochromen-4-one"),
    ("Hyperforin", 441298, "C35H52O4", 536.8,
     "CC(C)C(=O)[C@]12C(=O)C(=C([C@](C1=O)(C[C@@H]([C@@]2(C)CCC=C(C)C)CC=C(C)C)CC=C(C)C)O)CC=C(C)C",
     "(1R,5R,7S,8R)-4-hydroxy-8-methyl-3,5,7-tris(3-methylbut-2-enyl)-8-(4-methylpent-3-enyl)-1-(2-methylpropanoyl)bicyclo[3.3.1]non-3-ene-2,9-dione"),
    ("Ginsenoside Rb1", 9898279, "C54H92O23", 1109.3,
     "CC(=CCC[C@@](C)([C@H]1CC[C@@]2([C@@H]1[C@@H](C[C@H]3[C@]2(CC[C@@H]4[C@@]3(CC[C@@H](C4(C)C)O[C@H]5[C@@H]([C@H]([C@@H]([C@H](O5)CO)O)O)O[C@H]6[C@@H]([C@H]([C@@H]([C@H](O6)CO)O)O)O)C)C)O)C)O[C@H]7[C@@H]([C@H]([C@@H]([C@H](O7)CO[C@H]8[C@@H]([C@H]([C@@H]([C@H](O8)CO)O)O)O)O)O)O)C",
     "ginsenoside Rb1 (dammarane-type triterpene saponin)"),
    ("Ginkgolide B", 11973122, "C20H24O10", 424.4,
     "C[C@@H]1C(=O)O[C@@H]2[C@]1([C@@]34C(=O)O[C@H]5[C@]3([C@@H]2O)[C@@]6([C@@H](C5)C(C)(C)C)[C@H](C(=O)O[C@H]6O4)O)O",
     "(1R,3R,6R,7S,8S,10R,11R,12S,13S,16S,17R)-8-tert-butyl-6,12,17-trihydroxy-16-methyl-2,4,14,19-tetraoxahexacyclo[8.7.2.0^1,11.0^3,7.0^7,11.0^13,17]nonadecane-5,15,18-trione"),
    ("Withaferin A", 265237, "C28H38O6", 470.6,
     "CC1=C(C(=O)O[C@H](C1)[C@@H](C)[C@H]2CC[C@@H]3[C@@]2(CC[C@H]4[C@H]3C[C@@H]5[C@]6([C@@]4(C(=O)C=C[C@@H]6O)C)O5)C)CO",
     "withaferin A (withanolide steroidal lactone)"),
    ("Valerenic acid", 6440940, "C15H22O2", 234.33,
     "C[C@@H]1CC[C@H](C2=C(CC[C@H]12)C)/C=C(\\C)/C(=O)O",
     "(E)-3-[(4S,7R,7aR)-3,7-dimethyl-2,4,5,6,7,7a-hexahydro-1H-inden-4-yl]-2-methylprop-2-enoic acid"),
    ("Allicin", 65036, "C6H10OS2", 162.3,
     "C=CCSS(=O)CC=C",
     "3-prop-2-enylsulfinylsulfanylprop-1-ene"),
    ("Melatonin", 896, "C13H16N2O2", 232.28,
     "CC(=O)NCCC1=CNC2=C1C=C(C=C2)OC",
     "N-[2-(5-methoxy-1H-indol-3-yl)ethyl]acetamide"),
    ("Coenzyme Q10 (Ubiquinone)", 5281915, "C59H90O4", 863.3,
     "CC1=C(C(=O)C(=C(C1=O)OC)OC)C/C=C(\\C)/CC/C=C(\\C)/CC/C=C(\\C)/CC/C=C(\\C)/CC/C=C(\\C)/CC/C=C(\\C)/CC/C=C(\\C)/CC/C=C(\\C)/CC/C=C(\\C)/CCC=C(C)C",
     "2-[(2E,6E,10E,14E,18E,22E,26E,30E,34E)-3,7,11,15,19,23,27,31,35,39-decamethyltetraconta-2,6,10,14,18,22,26,30,34,38-decaenyl]-5,6-dimethoxy-3-methylcyclohexa-2,5-diene-1,4-dione"),
    ("5-Hydroxytryptophan (5-HTP)", 144, "C11H12N2O3", 220.22,
     "C1=CC2=C(C=C1O)C(=CN2)CC(C(=O)O)N",
     "2-amino-3-(5-hydroxy-1H-indol-3-yl)propanoic acid"),
    ("Cholecalciferol (Vitamin D3)", 5280795, "C27H44O", 384.64,
     "C[C@H](CCCC(C)C)[C@H]1CC[C@@H]\\2[C@@]1(CCC/C2=C\\C=C/3\\C[C@H](CCC3=C)O)C",
     "(1S,3Z)-3-[(2E)-2-[(1R,3aS,7aR)-7a-methyl-1-[(2R)-6-methylheptan-2-yl]-octahydro-1H-inden-4-ylidene]ethylidene]-4-methylenecyclohexan-1-ol"),
    ("L-Ascorbic acid (Vitamin C)", 54670067, "C6H8O6", 176.12,
     "C([C@@H]([C@@H]1C(=C(C(=O)O1)O)O)O)O",
     "(2R)-2-[(1S)-1,2-dihydroxyethyl]-3,4-dihydroxy-2H-furan-5-one"),
]
cur.executemany("""
    INSERT INTO compounds (name, tier, pubchem_cid, molecular_formula, molecular_weight,
                            canonical_smiles, iupac_name, fetched_at)
    VALUES (?,1,?,?,?,?,?,?)
""", [(row[0], *row[1:], fetched_at) for row in compounds])
compound_id = {row[0]: i + 1 for i, row in enumerate(compounds)}
_next_id = len(compounds) + 1

# ---------------------------------------------------------------------------
# Tier-2 compounds: bootstrapped from SUPP.AI's compound vocabulary, resolved live via
# PubChem the same way as tier-1, same formula-verification discipline (see tier2_compounds.py
# for the one CID correction caught in this batch: phosphatidylcholine).
# ---------------------------------------------------------------------------
import sys
sys.path.insert(0, "/tmp/suppai")
from tier2_compounds import TIER2, TIER3_MIXTURES

for name, cid, formula, note in TIER2:
    cur.execute("""
        INSERT INTO compounds (name, tier, pubchem_cid, molecular_formula, canonical_smiles,
                                iupac_name, data_source, fetched_at, notes)
        VALUES (?,2,?,?,NULL,NULL,'PubChem name/CID page (live fetch)',?,?)
    """, (name, cid, formula, fetched_at, note))
    compound_id[name] = _next_id
    _next_id += 1

# ---------------------------------------------------------------------------
# Tier-3 compounds: botanical extracts / mixtures with no single PubChem CID (real
# supplements, just not single molecules) -- see DB_NOTES.md.
# ---------------------------------------------------------------------------
for name, note in TIER3_MIXTURES:
    cur.execute("""
        INSERT INTO compounds (name, tier, pubchem_cid, molecular_formula, canonical_smiles,
                                iupac_name, data_source, fetched_at, notes)
        VALUES (?,3,NULL,NULL,NULL,NULL,'Not a single molecule -- no PubChem CID',NULL,?)
    """, (name, note))
    compound_id[name] = _next_id
    _next_id += 1

# ---------------------------------------------------------------------------
# Sources (citations)
# ---------------------------------------------------------------------------
sources = [
    ("Guo Y. et al. Repeated administration of berberine inhibits cytochromes P450 in humans. Drug Metab Dispos. 2011.", "https://pubmed.ncbi.nlm.nih.gov/21870106/"),
    ("Berberine and berberrubine promote CYP3A4 expression via PXR binding (induction with repeated dosing).", "https://pmc.ncbi.nlm.nih.gov/articles/PMC12593850/"),
    ("Volak L.P. et al. Curcuminoids inhibit multiple human cytochromes P450... whereas piperine is a relatively selective CYP3A4 inhibitor. 2008.", "https://pubmed.ncbi.nlm.nih.gov/18480186/"),
    ("Volak L.P. et al. Oral intake of curcumin markedly activated CYP3A4: in vivo and ex-vivo studies. Sci Rep. 2014.", "https://www.nature.com/articles/srep06587"),
    ("Bhardwaj R.K. et al. Piperine, a major constituent of black pepper, inhibits human P-glycoprotein and CYP3A4. J Pharmacol Exp Ther. 2002.", "https://pubmed.ncbi.nlm.nih.gov/12130727/"),
    ("Kim J.Y. et al. Effects of quercetin on the bioavailability of doxorubicin in rats: role of CYP3A4 and P-gp inhibition. Arch Pharm Res. 2011.", "https://pubmed.ncbi.nlm.nih.gov/21544726/"),
    ("Comprehensive investigation of stereoselective food-drug interaction potential of resveratrol on 9 P450 and 6 UGT isoforms. PMC. 2021.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8470274/"),
    ("Resveratrol, a red wine constituent, is a mechanism-based inactivator of cytochrome P450 3A4.", "https://www.researchgate.net/publication/12202746"),
    ("Inhibitory effects of eight green tea catechins on cytochrome P450 1A2, 2C9, 2D6, and 3A4 activities. 2016.", "https://pubmed.ncbi.nlm.nih.gov/27518169/"),
    ("Metabolism, Transport and Drug-Drug Interactions of Silymarin. Molecules (MDPI). 2019.", "https://www.mdpi.com/1420-3049/24/20/3693"),
    ("Interaction of silymarin components and sulfate metabolites with CYP 2C9, 2C19, 2D6, 3A4. 2021.", "https://www.sciencedirect.com/science/article/pii/S0753332221002444"),
    ("Malati C.Y. et al. Influence of Panax ginseng on CYP3A and P-glycoprotein activity in healthy participants. 2012.", "https://pubmed.ncbi.nlm.nih.gov/21646440/"),
    ("Ginsenoside metabolites, rather than naturally occurring ginsenosides, lead to inhibition of human CYP450 enzymes. 2006.", "https://pubmed.ncbi.nlm.nih.gov/16547074/"),
    ("An in vitro evaluation of CYP450 inhibition and P-gp interaction with goldenseal, Ginkgo biloba, grape seed, milk thistle, and ginseng. 2007.", "https://pubmed.ncbi.nlm.nih.gov/17611934/"),
    ("Induction of Cytochrome P450 3A by the Ginkgo biloba Extract and Bilobalides in Human and Rat Primary Hepatocytes.", "https://www.researchgate.net/publication/24266292"),
    ("Pharmacokinetic drug interactions involving Ginkgo biloba (CYP2C19). Drug Metab Rev. 2013.", "https://www.tandfonline.com/doi/full/10.3109/03602532.2013.815200"),
    ("Investigation of CYP3A4 and CYP2D6 interactions of Withania somnifera in human liver microsomes. 2015.", "https://onlinelibrary.wiley.com/doi/10.1002/ptr.5308"),
    ("Modulation of GABA-A receptors by valerian extracts is related to the content of valerenic acid. 2008.", "https://pubmed.ncbi.nlm.nih.gov/18095218/"),
    ("GABA-A receptors as in vivo substrate for the anxiolytic action of valerenic acid. 2008.", "https://pubmed.ncbi.nlm.nih.gov/18602406/"),
    ("Garlic extract induces intestinal P-glycoprotein, but exhibits no effect on intestinal and hepatic CYP3A4 in humans.", "https://www.sciencedirect.com/science/article/abs/pii/S0928098710003428"),
    ("No effect of garlic extract on saquinavir kinetics and hepatic CYP3A4 function (erythromycin breath test).", "https://www.researchgate.net/publication/232787618"),
    ("Fluvoxamine but not citalopram increases serum melatonin -- CYP1A2 and CYP2C19 hydroxylate melatonin. 2000.", "https://pubmed.ncbi.nlm.nih.gov/10877005/"),
    ("Interplay between vitamin D and the drug metabolizing enzyme CYP3A4. 2012.", "https://pubmed.ncbi.nlm.nih.gov/22985909/"),
    ("NIH Office of Dietary Supplements -- Vitamin D fact sheet (CYP24A1 as primary catabolic enzyme).", "https://ods.od.nih.gov/factsheets/VitaminD-HealthProfessional/"),
    ("St John's Wort induces intestinal P-glycoprotein/MDR1 and intestinal and hepatic CYP3A4 (hyperforin, via PXR).", "https://etet.academia.edu/PeterMeier"),
    ("Chrubasik-Hausmann S. et al. Understanding drug interactions with St John's wort: impact of hyperforin content. J Pharm Pharmacol. 2019.", "https://onlinelibrary.wiley.com/doi/full/10.1111/jphp.12858"),
    ("Hyperforin and its analogues inhibit CYP3A4 enzyme activity (direct in vitro inhibition, distinct from PXR-mediated transcriptional induction).", "https://www.sciencedirect.com/science/article/abs/pii/S0031942206005802"),
]
cur.executemany("INSERT INTO sources (citation, url) VALUES (?,?)", sources)
src = {i + 1: i + 1 for i in range(len(sources))}  # 1-indexed convenience

def S(n):  # human-friendly accessor: S(1) = first source row inserted
    return n

# ---------------------------------------------------------------------------
# Interactions (compound -> target edges), directionally typed
# ---------------------------------------------------------------------------
I = interactions = []
def edge(compound, target, rel, mech, strength, source_no, note=""):
    I.append((compound_id[compound], target_id[target], rel, mech, strength, source_no, note))

# Berberine <-> CYP3A4: direction depends on dosing regimen
edge("Berberine", "CYP3A4", "inhibits", "pharmacokinetic", "clinical_human", 1,
     "Acute / single-dose exposure")
edge("Berberine", "CYP3A4", "induces", "pharmacokinetic", "in_vitro", 2,
     "Repeated dosing, via PXR activation -- opposite direction from acute exposure")

# Curcumin <-> CYP3A4: also direction-dependent
edge("Curcumin", "CYP3A4", "inhibits", "pharmacokinetic", "in_vitro", 3,
     "Multiple in vitro studies")
edge("Curcumin", "CYP3A4", "induces", "pharmacokinetic", "clinical_human", 4,
     "Reported activation in at least one human in vivo/ex vivo study -- conflicts with in vitro inhibition data")

# Hyperforin (St John's Wort) -- the textbook CYP3A4/PXR induction example; also has a
# separate, weaker direct-inhibition finding, mirroring the berberine/curcumin duality above
edge("Hyperforin", "CYP3A4", "induces", "pharmacokinetic", "clinical_human", 25,
     "Classic, clinically significant PXR-mediated induction -- causes well-documented failures of oral contraceptives, cyclosporine, and other CYP3A4-substrate drugs")
edge("Hyperforin", "CYP3A4", "induces", "pharmacokinetic", "in_vivo_animal", 26,
     "Induction confirmed but magnitude varies by hyperforin content across commercial St John's Wort preparations")
edge("Hyperforin", "ABCB1", "induces", "pharmacokinetic", "clinical_human", 25, "")
edge("Hyperforin", "CYP3A4", "inhibits", "pharmacokinetic", "in_vitro", 27,
     "Separate direct in vitro enzymatic inhibition reported, distinct from the PXR-mediated transcriptional induction above -- a third example (with berberine and curcumin) of a compound whose CYP3A4 relationship flips depending on assay type/exposure duration")

# Piperine
edge("Piperine", "CYP3A4", "inhibits", "pharmacokinetic", "in_vivo_animal", 5, "")
edge("Piperine", "ABCB1", "inhibits", "pharmacokinetic", "in_vivo_animal", 5, "")

# Quercetin
edge("Quercetin", "CYP3A4", "inhibits", "pharmacokinetic", "in_vivo_animal", 6, "")
edge("Quercetin", "ABCB1", "inhibits", "pharmacokinetic", "in_vivo_animal", 6, "")

# Resveratrol
edge("Resveratrol", "CYP3A4", "inhibits", "pharmacokinetic", "in_vitro", 8,
     "Mechanism-based (irreversible) inactivator")
edge("Resveratrol", "CYP1A2", "inhibits", "pharmacokinetic", "in_vitro", 7, "")

# EGCG (green tea)
edge("Epigallocatechin gallate (EGCG)", "CYP1A2", "inhibits", "pharmacokinetic", "in_vitro", 9, "")
edge("Epigallocatechin gallate (EGCG)", "CYP2C9", "inhibits", "pharmacokinetic", "in_vitro", 9, "")
edge("Epigallocatechin gallate (EGCG)", "CYP2D6", "inhibits", "pharmacokinetic", "in_vitro", 9, "")
edge("Epigallocatechin gallate (EGCG)", "CYP3A4", "inhibits", "pharmacokinetic", "in_vitro", 9, "")

# Silybin (milk thistle)
edge("Silybin", "CYP3A4", "inhibits", "pharmacokinetic", "mixed_conflicting", 10,
     "In vitro inhibition well documented; clinical PK studies show weaker/inconsistent effect")
edge("Silybin", "CYP2C9", "inhibits", "pharmacokinetic", "in_vitro", 11, "")
edge("Silybin", "CYP2C19", "inhibits", "pharmacokinetic", "in_vitro", 11, "")
edge("Silybin", "CYP2D6", "inhibits", "pharmacokinetic", "in_vitro", 11, "")

# Ginsenoside Rb1 (ginseng) -- weak/uncertain, note metabolite caveat
edge("Ginsenoside Rb1", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "mixed_conflicting", 12,
     "Clinical study found no significant effect on CYP3A/P-gp activity")
edge("Ginsenoside Rb1", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "in_vitro", 13,
     "In vitro CYP450 inhibition attributed to gut-metabolites of ginsenosides, not the parent compound itself -- illustrates why compound-level (not just extract-level) edges matter")
edge("Ginsenoside Rb1", "ABCB1", "modulates_uncertain", "pharmacokinetic", "mixed_conflicting", 12, "")

# Ginkgolide B (Ginkgo) -- extract-level evidence, conflicting direction
edge("Ginkgolide B", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "extract_level_not_compound_specific", 14,
     "In vitro inhibition by Ginkgo biflavones reported")
edge("Ginkgolide B", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "extract_level_not_compound_specific", 15,
     "Induction by Ginkgo extract/bilobalides reported in hepatocyte models -- conflicts with the inhibition finding above")
edge("Ginkgolide B", "CYP2C19", "modulates_uncertain", "pharmacokinetic", "extract_level_not_compound_specific", 16,
     "Documented clinical PK interaction at the whole-extract level; not isolated to ginkgolide B specifically")

# Withaferin A (ashwagandha) -- extract-dependent, inconclusive direction
edge("Withaferin A", "CYP3A4", "modulates_uncertain", "pharmacokinetic", "extract_level_not_compound_specific", 17, "")
edge("Withaferin A", "CYP2D6", "modulates_uncertain", "pharmacokinetic", "extract_level_not_compound_specific", 17, "")

# Allicin (garlic)
edge("Allicin", "ABCB1", "induces", "pharmacokinetic", "clinical_human", 20,
     "Intestinal P-gp induction by garlic extract")
edge("Allicin", "CYP3A4", "no_significant_effect", "pharmacokinetic", "clinical_human", 21,
     "Documented NEGATIVE finding: no significant effect on hepatic CYP3A4 (erythromycin breath test) -- included deliberately; negative evidence is as valuable as positive")

# Melatonin -- substrate, not inhibitor/inducer
edge("Melatonin", "CYP1A2", "substrate_of", "pharmacokinetic", "clinical_human", 22,
     "Own metabolism; co-administration with CYP1A2 inhibitors (e.g., fluvoxamine) raises melatonin levels")
edge("Melatonin", "CYP2C19", "substrate_of", "pharmacokinetic", "clinical_human", 22, "")

# Valerenic acid (valerian) -- pharmacodynamic, not enzyme-mediated
edge("Valerenic acid", "GABA_A", "agonist", "pharmacodynamic", "in_vitro", 18, "")
edge("Valerenic acid", "GABA_A", "agonist", "pharmacodynamic", "clinical_human", 19,
     "In vivo evidence for anxiolytic action via GABA-A -- risk with other CNS depressants is pharmacodynamic (additive sedation), not enzyme-mediated")

# Vitamin D3 -- substrate relationship
edge("Cholecalciferol (Vitamin D3)", "CYP3A4", "substrate_of", "pharmacokinetic", "in_vitro", 23,
     "CYP3A4 contributes to vitamin D catabolism alongside CYP24A1; CYP3A4 inducers can lower vitamin D levels")
edge("Cholecalciferol (Vitamin D3)", "CYP24A1", "substrate_of", "pharmacokinetic", "clinical_human", 24,
     "Primary catabolic (24-hydroxylation) enzyme for vitamin D")

# 5-HTP, Coenzyme Q10, and Vitamin C: deliberately NO enzyme/transporter edges inserted.
# 5-HTP's major real-world risk (serotonin syndrome with SSRIs/MAOIs) is pharmacodynamic
# and receptor/neurotransmitter-mediated, outside this graph's current enzyme/transporter/
# GABA-A target scope -- noted here rather than silently omitted.
# Coenzyme Q10's documented warfarin interaction is described in the literature as most
# likely a pharmacodynamic effect (structural resemblance to vitamin K, potentially blunting
# anticoagulant effect) rather than a well-characterized CYP-mediated metabolic interaction;
# a rat-microsome study on "CoQ10 and warfarin hydroxylation" exists but does not cleanly
# name a specific human CYP isoform, so no edge was fabricated here rather than guessing.
# Vitamin C: no clinically significant CYP/P-gp interaction found in this pass; included
# as a deliberate low-mechanistic-risk comparison compound (avoids selection bias toward
# only including compounds known to interact).

cur.executemany("""
    INSERT INTO interactions (compound_id, target_id, relationship, mechanism_type,
                               evidence_strength, source_id, notes)
    VALUES (?,?,?,?,?,?,?)
""", I)

# ---------------------------------------------------------------------------
# Supplements -> compounds (consumer-facing product layer; DSLD's corrected role)
# ---------------------------------------------------------------------------
supplements = [
    ("Turmeric / Curcumin capsules", "Curcuma longa", "Curcumin"),
    ("Berberine supplement", "Berberis spp.", "Berberine"),
    ("Black pepper extract (Bioperine)", "Piper nigrum", "Piperine"),
    ("Quercetin supplement", "synthetic/plant-derived flavonoid", "Quercetin"),
    ("Resveratrol supplement", "Polygonum cuspidatum / red grape", "Resveratrol"),
    ("Green tea extract", "Camellia sinensis", "Epigallocatechin gallate (EGCG)"),
    ("Milk thistle extract", "Silybum marianum", "Silybin"),
    ("St. John's Wort", "Hypericum perforatum", "Hyperforin"),
    ("Panax ginseng / Korean red ginseng", "Panax ginseng", "Ginsenoside Rb1"),
    ("Ginkgo biloba extract", "Ginkgo biloba", "Ginkgolide B"),
    ("Ashwagandha", "Withania somnifera", "Withaferin A"),
    ("Valerian root", "Valeriana officinalis", "Valerenic acid"),
    ("Garlic supplement", "Allium sativum", "Allicin"),
    ("Melatonin supplement", "synthetic", "Melatonin"),
    ("CoQ10 supplement", "synthetic/fermentation-derived", "Coenzyme Q10 (Ubiquinone)"),
    ("5-HTP supplement", "Griffonia simplicifolia seed extract", "5-Hydroxytryptophan (5-HTP)"),
    ("Vitamin D3 supplement", "lanolin-derived / synthetic", "Cholecalciferol (Vitamin D3)"),
    ("Vitamin C supplement", "synthetic/citrus-derived", "L-Ascorbic acid (Vitamin C)"),
]
for common_name, botanical, compound_name in supplements:
    cur.execute("INSERT INTO supplements (common_name, botanical_or_source) VALUES (?,?)",
                (common_name, botanical))
    sid = cur.lastrowid
    cur.execute("INSERT INTO supplement_compounds (supplement_id, compound_id) VALUES (?,?)",
                (sid, compound_id[compound_name]))

# One real multi-compound product, confirmed live via the DSLD API (api.ods.od.nih.gov/dsld/v9/
# search-filter?q=turmeric): commercial turmeric products are routinely co-formulated with
# BioPerine (piperine) specifically to boost curcumin's bioavailability -- piperine inhibits
# CYP3A4/P-gp, which slows curcumin's first-pass metabolism. This is a real, already-marketed
# example of exactly the multi-active-ingredient product this project needs to represent:
# supplement_compounds is many-to-many precisely because label data looks like this in practice.
cur.execute("INSERT INTO supplements (common_name, botanical_or_source) VALUES (?,?)",
            ("Turmeric Curcumin Complex with BioPerine", "Curcuma longa + Piper nigrum (co-formulated)"))
combo_sid = cur.lastrowid
cur.execute("INSERT INTO supplement_compounds (supplement_id, compound_id, role) VALUES (?,?,?)",
            (combo_sid, compound_id["Curcumin"], "primary_active_compound"))
cur.execute("INSERT INTO supplement_compounds (supplement_id, compound_id, role) VALUES (?,?,?)",
            (combo_sid, compound_id["Piperine"], "bioavailability_enhancer"))

# ---------------------------------------------------------------------------
# literature_interactions: bootstrapped from SUPP.AI's published extraction dataset.
# ---------------------------------------------------------------------------
import json as _json
with open("/tmp/suppai/literature_interactions.json") as f:
    lit = _json.load(f)

lit_rows = []
unresolved_names = set()
for r in lit:
    a_id = compound_id.get(r["compound_a"])
    b_id = compound_id.get(r["compound_b"])
    if a_id is None:
        unresolved_names.add(r["compound_a"])
        continue
    if b_id is None:
        unresolved_names.add(r["compound_b"])
        continue
    lit_rows.append((a_id, b_id, r["sentence"], r["cui_pair"], r["pmid"],
                      r["paper_title"], r["year"], r["n_evidence_sentences"]))

cur.executemany("""
    INSERT INTO literature_interactions (compound_a_id, compound_b_id, evidence_sentence,
                                          cui_pair, paper_pmid, paper_title, paper_year,
                                          n_evidence_sentences)
    VALUES (?,?,?,?,?,?,?,?)
""", lit_rows)
print(f"literature_interactions inserted: {len(lit_rows)} (skipped {len(lit) - len(lit_rows)} with unresolved compound names: {sorted(unresolved_names)})")

conn.commit()

# ---------------------------------------------------------------------------
# Summary printout
# ---------------------------------------------------------------------------
def count(table):
    return cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

print("InteraStack DB built at", DB_PATH)
print("compounds:", count("compounds"),
      "(tier1:", cur.execute("SELECT COUNT(*) FROM compounds WHERE tier=1").fetchone()[0],
      " tier2:", cur.execute("SELECT COUNT(*) FROM compounds WHERE tier=2").fetchone()[0],
      " tier3:", cur.execute("SELECT COUNT(*) FROM compounds WHERE tier=3").fetchone()[0], ")")
print("targets:", count("targets"))
print("interactions (mechanistic, tier-1 only):", count("interactions"))
print("literature_interactions (SUPP.AI-bootstrapped, all tiers):", count("literature_interactions"))
print("supplements:", count("supplements"))
print("sources:", count("sources"))

print("\n--- sample: shared_target_pairs (Step 3 network preview, tier-1 mechanistic only) ---")
for row in cur.execute("SELECT * FROM shared_target_pairs ORDER BY shared_target LIMIT 15"):
    print(row)

print("\n--- sample: literature_interactions (SUPP.AI-bootstrapped) ---")
for row in cur.execute("""
    SELECT ca.name, cb.name, li.paper_pmid, li.paper_title
    FROM literature_interactions li
    JOIN compounds ca ON ca.compound_id = li.compound_a_id
    JOIN compounds cb ON cb.compound_id = li.compound_b_id
    LIMIT 15
"""):
    print(row)

conn.close()
