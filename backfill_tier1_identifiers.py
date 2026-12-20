#!/usr/bin/env python3
"""
backfill_tier1_identifiers.py -- attach resolvable identifiers to the tier-1 edges that
carried only a publisher URL (DB_NOTES "Known data-hygiene items", item 4).

Each entry below was resolved by fetching the publisher/PMC page the source row already
pointed at, and confirming the returned title matches the stored citation. Nothing here was
recalled from memory: an identifier appears only if it was read off the live page, which is
why 10 of the 14 edges are still listed as UNRESOLVED rather than filled in.

    python3 backfill_tier1_identifiers.py            # dry run, prints the diff
    python3 backfill_tier1_identifiers.py --apply     # write to the database
"""

import argparse, sqlite3, sys

# source_id -> what was read off the live page. 'verified_via' records where it came from.
RESOLVED = {
    2: dict(
        pmid="41199315",
        doi="10.1186/s40360-025-01026-7",
        url="https://pubmed.ncbi.nlm.nih.gov/41199315/",
        real_title="Berberine and berberrubine promote the expression of CYP3A4 via "
                   "enhancing the binding of nuclear receptor PXR",
        journal="BMC Pharmacol Toxicol 2025;26:187",
        verified_via="PMC12593850 page",
        title_matches=True,
    ),
    7: dict(
        pmid="34575495",
        doi="10.3390/pharmaceutics13091419",
        url="https://pubmed.ncbi.nlm.nih.gov/34575495/",
        real_title="Comprehensive Investigation of Stereoselective Food Drug Interaction "
                   "Potential of Resveratrol on Nine P450 and Six UGT Isoforms in Human "
                   "Liver Microsomes",
        journal="Pharmaceutics 2021;13(9):1419",
        verified_via="PMC8470274 page",
        title_matches=True,
    ),
    4: dict(
        pmid=None,  # not displayed on the publisher page; DOI is the stable identifier
        doi="10.1038/srep06587",
        url="https://doi.org/10.1038/srep06587",
        real_title="Oral intake of curcumin markedly activated CYP 3A4: in vivo and "
                   "ex-vivo studies",
        journal="Sci Rep 2014;4:6587",
        verified_via="nature.com/articles/srep06587",
        title_matches=True,
        # --- CITATION ERROR FOUND ---
        # Stored citation credits "Volak L.P. et al." The Sci Rep 2014 paper is by
        # Hsieh Y-W, Huang C-Y, Yang S-Y, Yu C-P, Peng Y-H, Chao P-DL, Hou Y-C.
        # Volak LP is the author of the OTHER curcumin edge (interaction #3, the in vitro
        # inhibition finding, PMID 18480186) -- the two got cross-attributed.
        # NOTE: the same wrong attribution appears in the proposal doc, reference [10].
        author_fix=("Volak L.P. et al.", "Hsieh Y-W, Huang C-Y, Yang S-Y, et al."),
    ),
    10: dict(
        pmid=None,  # not displayed on the MDPI page
        doi="10.3390/molecules24203693",
        url="https://doi.org/10.3390/molecules24203693",
        real_title="Metabolism, Transport and Drug-Drug Interactions of Silymarin",
        journal="Molecules 2019;24(20):3693",
        verified_via="mdpi.com/1420-3049/24/20/3693",
        title_matches=True,
    ),
}

# Still publisher-URL-only. Their hosts (ScienceDirect, ResearchGate, academia.edu) refuse
# automated fetching, so these need a manual PubMed title search. Search strings given.
UNRESOLVED = [
    (25, [5, 7], "Hyperforin -> CYP3A4 / ABCB1 (induces)",
     "St John's Wort induces intestinal P-glycoprotein MDR1 hepatic CYP3A4 hyperforin PXR",
     "PRIORITY. academia.edu -- the stored URL is an author profile page, not an article, so "
     "the underlying study is not currently identifiable at all. Backs the most clinically "
     "significant induction edge in the database. Re-identify from scratch, don't just add a PMID."),
    (27, [8], "Hyperforin -> CYP3A4 (inhibits)",
     "Hyperforin analogues inhibit CYP3A4 enzyme activity Phytochemistry",
     "ScienceDirect S0031942206005802 -- Phytochemistry, ~2006."),
    (8, [13], "Resveratrol -> CYP3A4 (inhibits)",
     "Chan Delucchi Resveratrol red wine constituent mechanism-based inactivator cytochrome P450 3A4 Life Sci 2000",
     "Paper identified: Chan WK & Delucchi AB, Life Sci 2000;67(25):3103-3112. No PMID or DOI was "
     "found in any source consulted and none has been inferred -- url is deliberately NULL. "
     "Also carries counter-evidence (Can J Physiol Pharmacol 79:220-226) disputing the "
     "mechanism-based-inactivation claim; see DB_NOTES item 5."),
    (15, [27], "Ginkgolide B -> CYP3A4 (modulates_uncertain)",
     "Induction Cytochrome P450 3A Ginkgo biloba Extract Bilobalides Human Rat Primary Hepatocytes",
     "ResearchGate 24266292."),
    (21, [32], "Allicin -> CYP3A4 (no_significant_effect)",
     "garlic extract saquinavir kinetics hepatic CYP3A4 erythromycin breath test",
     "ResearchGate 232787618. CHECK FIRST whether this is the same study as src20 (Hajda et al. "
     "2010), which also evaluated saquinavir PK and hepatic CYP3A4 function -- see DB_NOTES item 5."),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="interastack.db")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    con = sqlite3.connect(args.db)
    changes = []

    for sid, info in sorted(RESOLVED.items()):
        row = con.execute("SELECT citation, url FROM sources WHERE source_id=?",
                          (sid,)).fetchone()
        if row is None:
            print(f"  !! source_id {sid} not found -- skipping", file=sys.stderr)
            continue
        cit, url = row
        new_cit = cit

        if info.get("author_fix"):
            wrong, right = info["author_fix"]
            if wrong in new_cit:
                new_cit = new_cit.replace(wrong, right)

        tag = []
        if info.get("pmid") and f"PMID: {info['pmid']}" not in new_cit:
            tag.append(f"PMID: {info['pmid']}")
        if info.get("doi") and info["doi"] not in new_cit:
            tag.append(f"DOI: {info['doi']}")
        if tag:
            new_cit = new_cit.rstrip() + " " + " ".join(tag) + "."
        if "[identifier verified" not in new_cit:
            new_cit += (f" [identifier verified {info['verified_via']}; title match confirmed"
                        f" against stored citation]")

        if new_cit != cit or info["url"] != url:
            changes.append((sid, cit, new_cit, url, info["url"]))

    if not changes:
        print("Nothing to change -- already back-filled.")
    for sid, old_c, new_c, old_u, new_u in changes:
        print(f"\n--- source_id {sid}")
        print(f"  url : {old_u}\n     -> {new_u}")
        print(f"  cit : {old_c[:110]}")
        print(f"     -> {new_c[:160]}")

    if args.apply and changes:
        for sid, _, new_c, _, new_u in changes:
            con.execute("UPDATE sources SET citation=?, url=? WHERE source_id=?",
                        (new_c, new_u, sid))
        con.commit()
        print(f"\nAPPLIED {len(changes)} source row(s).")
    elif changes:
        print(f"\nDry run -- {len(changes)} row(s) would change. Re-run with --apply.")

    print("\n" + "=" * 70)
    print("STILL UNRESOLVED -- manual PubMed title search required")
    print("=" * 70)
    n = 0
    for sid, iids, label, query, note in UNRESOLVED:
        n += len(iids)
        print(f"\n  src{sid}  interactions {iids}  {label}")
        print(f"    search: {query}")
        print(f"    note  : {note}")
    print(f"\n  {n} of 14 edges still publisher-URL-only (8 resolved, see DB_NOTES item 5).")
    print("  src25 (Hyperforin) is the priority: its stored URL is an author profile page,")
    print("  so the underlying study is not currently identifiable at all -- and it backs two")
    print("  edges, including the clinically most significant induction edge in the database.")
    print()
    print("  RULE: put an identifier in the database only if you read it off a source. Never")
    print("  derive one from a journal/volume/page pattern -- a well-formed wrong DOI looks")
    print("  verified and is more dangerous than a missing one. See DB_NOTES item 5.")


if __name__ == "__main__":
    main()
