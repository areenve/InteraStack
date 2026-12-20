#!/usr/bin/env python3
"""
v7_analysis.py -- reproduces every structural claim in V7_EXPANSION_PLAN.md.

Offline: reads interastack.db only, no network. Run it before acting on the plan, and
re-run it after any v7 batch to see whether the numbers actually moved.

    python3 v7_analysis.py
    python3 v7_analysis.py --db interastack.db
"""

import argparse, collections, re, sqlite3

DIRECTIONAL = ("inhibits", "induces", "substrate_of")

# Mechanisms/proteins named in prose but not modeled as target nodes (Lever 1 & 2).
MECHANISM_TERMS = [
    "PXR", "VDR", "AhR", "Nrf2", "UGT", "SULT", "COMT", "ABCG2", "BCRP", "OATP", "SLCO",
    "MRP", "ABCC", "OCT1", "PEPT", "COX-1", "COX-2", "glycine receptor", "benzodiazepine",
    "FGF23", "TrkB", "BDNF", "ASIC1a", "5-HT", "serotonin", "MAO",
]

# Compounds named inside existing sources/notes that are not compound nodes (Lever 3).
UNTRACKED_COMPOUNDS = [
    "zinc", "chondroitin", "methylsulfonylmethane", "citrus aurantium", "bitter orange",
    "milk thistle", "caffeine", "red yeast", "monacolin", "st john", "hypericum",
    "green tea", "valerian", "apigenin", "xanthohumol", "humulone", "c-phycocyanin",
    "kavain", "berberrubine", "isotretinoin", "retinoic acid", "arachidonic acid",
]


def hr(title):
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="interastack.db")
    args = ap.parse_args()
    con = sqlite3.connect(args.db)
    q = lambda s, *a: con.execute(s, a).fetchall()

    # ---- Headline: who actually participates in the Step 3 graph ----
    hr("LEVER 0 -- participation in the directional graph (the v7 driver)")
    total = q("SELECT COUNT(*) FROM compounds")[0][0]
    with_edges = q("SELECT COUNT(DISTINCT compound_id) FROM interactions")[0][0]
    rels = q("""SELECT c.name, GROUP_CONCAT(DISTINCT i.relationship)
                FROM interactions i JOIN compounds c USING (compound_id) GROUP BY 1""")
    soft_only = [n for n, r in rels if not set(DIRECTIONAL) & set(r.split(","))]
    in_view = {n for row in q("SELECT compound_a, compound_b FROM shared_target_pairs")
               for n in row}
    print(f"  compounds total ................................. {total}")
    print(f"  in directional graph (shared_target_pairs) ...... {len(in_view)}")
    print(f"  have edges but SOFT-ONLY (invisible to view) .... {len(soft_only)}")
    print(f"  zero mechanistic edges .......................... {total - with_edges}")
    print(f"  -> contributing nothing to Step 3 ............... "
          f"{len(soft_only) + total - with_edges} of {total}")
    print("\n  soft-only compounds (research done, graph discards it):")
    for n in sorted(soft_only):
        print(f"    {n}")

    # ---- View arithmetic: raw vs distinct ----
    hr("view arithmetic (DB_NOTES item 1)")
    raw = q("SELECT COUNT(*) FROM shared_target_pairs")[0][0]
    dist = q("""SELECT COUNT(*) FROM (SELECT DISTINCT compound_a, relationship_a,
                compound_b, relationship_b, shared_target FROM shared_target_pairs)""")[0][0]
    print(f"  raw rows {raw} | distinct pair-rows {dist} | inflation {raw - dist}")
    for flag, n in q("SELECT direction_flag, COUNT(*) FROM shared_target_pairs GROUP BY 1"):
        print(f"    {flag:22s} {n}")

    # ---- Lever 1: mechanisms in prose, not modeled ----
    hr("LEVER 1 -- mechanisms named in prose but not target nodes")
    blob = " ".join(x[0] or "" for x in q("SELECT notes FROM interactions")) + " " + \
           " ".join(x[0] or "" for x in q("SELECT citation FROM sources"))
    modeled = {s.upper() for (s,) in q("SELECT symbol FROM targets")}
    for term in MECHANISM_TERMS:
        n = len(re.findall(re.escape(term), blob, re.I))
        if n and term.upper() not in modeled:
            print(f"  {term:18s} {n:3d} mention(s)")
    print("\n  compounds whose notes/sources invoke PXR (candidate PXR agonist edges):")
    for name, in q("""SELECT DISTINCT c.name FROM interactions i
                      JOIN compounds c USING (compound_id)
                      LEFT JOIN sources s USING (source_id)
                      WHERE i.notes LIKE '%PXR%' OR s.citation LIKE '%PXR%' ORDER BY 1"""):
        print(f"    {name}")

    # ---- Lever 2: zero-edge compounds ranked by co-mention evidence ----
    hr("LEVER 2 -- zero-edge compounds ranked by SUPP.AI co-mention degree")
    lit = collections.Counter()
    for a, b in q("SELECT compound_a_id, compound_b_id FROM literature_interactions"):
        lit[a] += 1
        lit[b] += 1
    zero = q("""SELECT compound_id, name, tier FROM compounds
                WHERE compound_id NOT IN (SELECT compound_id FROM interactions)""")
    ranked = sorted(((lit.get(cid, 0), tier, name) for cid, name, tier in zero), reverse=True)
    print("  (high co-mention + zero edges = literature exists, but no node it can attach to)")
    for n, tier, name in ranked:
        print(f"    co-mentions {n:3d}  tier{tier}  {name}")
    print(f"\n  {sum(1 for n, _, _ in ranked if n >= 10)} of {len(ranked)} have >=10 co-mentions")

    # ---- Lever 2b: target thinness ----
    hr("LEVER 2b -- current target coverage")
    for sym, ty, n in q("""SELECT t.symbol, t.type, COUNT(DISTINCT i.compound_id)
                           FROM targets t LEFT JOIN interactions i USING (target_id)
                           GROUP BY 1, 2 ORDER BY 3 DESC"""):
        print(f"  {sym:10s} {ty:12s} {n:3d} compounds")
    print(f"\n  {len(q('SELECT 1 FROM targets'))} targets total -- no node exists for the")
    print("  proposal's 'bleeding' or 'sedation/serotonergic' risk classes.")

    # ---- Lever 3: untracked compounds with existing sources ----
    hr("LEVER 3 -- compounds named in existing sources but absent as nodes")
    have = {n.lower() for (n,) in q("SELECT name FROM compounds")}
    for key in UNTRACKED_COMPOUNDS:
        if any(key in h for h in have):
            continue
        hits = q("SELECT source_id, citation FROM sources WHERE LOWER(citation) LIKE ?",
                 f"%{key}%")
        if hits:
            print(f"\n  {key.upper()} -- {len(hits)} existing source(s):")
            for sid, cit in hits:
                print(f"    src{sid:<4} {cit[:96]}")

    hr("done")
    print("  Nothing above is an edge. See V7_EXPANSION_PLAN.md for what each lever means")
    print("  and the research discipline any new edge must still pass.")


if __name__ == "__main__":
    main()
