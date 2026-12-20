#!/usr/bin/env python3
"""
audit_citations.py -- external verification pass for InteraStack's `interactions` layer.

WHY THIS EXISTS
---------------
DB_NOTES.md ("Known data-hygiene items") records that the mechanistic layer has been
validated for INTERNAL consistency only: schema integrity, referential integrity, count
reconciliation, mechanism typing. What has never been checked is whether each cited PMID
actually exists, names the paper the citation claims, and reports the direction the edge
asserts. v3-v6 disclose that abstract content was not independently re-read for most edges.

Until that check is done, the layer is a well-sourced literature summary rather than
trainable ground truth. This script does the mechanical half of the check: it resolves
every PMID against NCBI E-utilities and compares the returned title/journal/year against
the citation text stored in `sources`. It CANNOT confirm the finding's direction -- that
needs a human reading the abstract. It flags which edges to read.

USAGE
-----
    python3 audit_citations.py                      # audit all PMIDs
    python3 audit_citations.py --no-url-only        # just the 11 URL-less edges first
    python3 audit_citations.py --out audit.csv      # write full results

Needs outbound HTTPS to eutils.ncbi.nlm.nih.gov and api.crossref.org. Set NCBI_API_KEY to
raise the rate limit from 3 to 10 requests/second (free key: ncbi.nlm.nih.gov/account/).
No third-party dependencies.
"""

import argparse, csv, json, os, re, sqlite3, sys, time, urllib.parse, urllib.request

DB = "interastack.db"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
CROSSREF = "https://api.crossref.org/works/"
STOP = {
    "the","a","an","of","and","or","in","on","by","for","to","with","at","from","as","is",
    "are","was","were","be","been","not","no","its","their","via","vs","versus","effect",
    "effects","study","studies","human","humans","rat","rats","mouse","mice",
}


def fetch(pmids, api_key=None, retries=3):
    """Resolve a batch of PMIDs (<=200) to esummary records."""
    params = {"db": "pubmed", "retmode": "json", "id": ",".join(pmids)}
    if api_key:
        params["api_key"] = api_key
    url = EUTILS + "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=45) as r:
                return json.load(r).get("result", {})
        except Exception as exc:
            if attempt == retries - 1:
                print(f"  ! batch failed after {retries} tries: {exc}", file=sys.stderr)
                return {}
            time.sleep(2 ** attempt)
    return {}


def fetch_doi(doi, retries=3):
    """Resolve a single DOI against Crossref. Returns (title, journal, year) or None."""
    url = CROSSREF + urllib.parse.quote(doi, safe="")
    req = urllib.request.Request(
        url, headers={"User-Agent": "InteraStack-audit/1.0 (mailto:unset@example.org)"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                msg = json.load(r).get("message", {})
            title = (msg.get("title") or [""])[0]
            journal = (msg.get("container-title") or [""])[0]
            parts = (msg.get("issued", {}).get("date-parts") or [[""]])[0]
            return title, journal, str(parts[0]) if parts else ""
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            if attempt == retries - 1:
                return None
            time.sleep(2 ** attempt)
        except Exception:
            if attempt == retries - 1:
                return None
            time.sleep(2 ** attempt)
    return None


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower())
            if len(w) > 3 and w not in STOP}


def title_overlap(cited_text, real_title):
    """Fraction of the real title's content words that appear in the stored citation."""
    real = words(real_title)
    if not real:
        return 0.0
    return len(real & words(cited_text)) / len(real)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DB)
    ap.add_argument("--out", default="citation_audit.csv")
    ap.add_argument("--no-url-only", action="store_true",
                    help="audit only edges whose source has no URL")
    ap.add_argument("--threshold", type=float, default=0.50,
                    help="title-overlap below this is flagged MISMATCH (default 0.50)")
    args = ap.parse_args()

    con = sqlite3.connect(args.db)
    where = "WHERE (s.url IS NULL OR TRIM(s.url) = '')" if args.no_url_only else ""
    rows = con.execute(f"""
        SELECT i.interaction_id, c.name, t.symbol, i.relationship,
               i.evidence_strength, s.source_id, s.citation, s.url
        FROM interactions i
        JOIN compounds c USING (compound_id)
        JOIN targets   t USING (target_id)
        JOIN sources   s USING (source_id)
        {where}
        ORDER BY i.interaction_id
    """).fetchall()

    # A source may carry a PMID, a DOI, a publisher URL, or none of these. Route each
    # edge to whichever identifier can actually be resolved mechanically.
    recs, doi_recs, unroutable = [], [], []
    for iid, cmpd, tgt, rel, eviden, sid, cit, url in rows:
        blob = (cit or "") + " " + (url or "")
        m = re.search(r"PMID:?\s*(\d{4,9})", cit or "")
        if not m:
            m = re.search(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d{4,9})", url or "")
        d = re.search(r"(10\.\d{4,9}/[^\s,;\"'\)\]]+)", blob)
        rec = dict(interaction_id=iid, compound=cmpd, target=tgt, relationship=rel,
                   evidence_strength=eviden, source_id=sid, citation=cit, url=url or "",
                   pmid=m.group(1) if m else "",
                   doi=d.group(1).rstrip(".") if d else "")
        if m:
            recs.append(rec)
        elif d:
            doi_recs.append(rec)
        else:
            unroutable.append(rec)

    pmids = sorted({r["pmid"] for r in recs})
    dois = sorted({r["doi"] for r in doi_recs})
    print(f"{len(rows)} edges total")
    print(f"  {len(recs):4d} via PubMed  ({len(pmids)} distinct PMIDs)")
    print(f"  {len(doi_recs):4d} via DOI     ({len(dois)} distinct DOIs)")
    print(f"  {len(unroutable):4d} unroutable (no PMID, no DOI -- manual search required)")

    key = os.environ.get("NCBI_API_KEY")
    delay = 0.11 if key else 0.34
    meta = {}
    for i in range(0, len(pmids), 180):
        batch = pmids[i:i + 180]
        print(f"  fetching {i + 1}-{i + len(batch)} of {len(pmids)} ...")
        meta.update(fetch(batch, key))
        time.sleep(delay)

    out, counts = [], {}
    for r in recs:
        rec = meta.get(r["pmid"])
        if not rec or "error" in (rec or {}) or not isinstance(rec, dict):
            verdict, real_title, overlap = "PMID_NOT_FOUND", "", 0.0
        else:
            real_title = rec.get("title", "") or ""
            overlap = title_overlap(r["citation"], real_title)
            verdict = "OK" if overlap >= args.threshold else (
                "WEAK_MATCH" if overlap >= args.threshold / 2 else "TITLE_MISMATCH")
            r["real_journal"] = rec.get("fulljournalname", "")
            r["real_year"] = (rec.get("pubdate", "") or "")[:4]
        r.update(verdict=verdict, real_title=real_title, title_overlap=round(overlap, 2))
        counts[verdict] = counts.get(verdict, 0) + 1
        out.append(r)

    # --- DOI route ---
    if dois:
        print(f"  resolving {len(dois)} DOIs via Crossref ...")
    doi_meta = {}
    for n, d in enumerate(dois, 1):
        doi_meta[d] = fetch_doi(d)
        if n % 10 == 0:
            print(f"    {n}/{len(dois)}")
        time.sleep(0.12)
    for r in doi_recs:
        got = doi_meta.get(r["doi"])
        if not got:
            verdict, real_title, overlap = "DOI_NOT_FOUND", "", 0.0
        else:
            real_title, journal, year = got
            overlap = title_overlap(r["citation"], real_title)
            verdict = "OK" if overlap >= args.threshold else (
                "WEAK_MATCH" if overlap >= args.threshold / 2 else "TITLE_MISMATCH")
            r["real_journal"], r["real_year"] = journal, year
        r.update(verdict=verdict, real_title=real_title, title_overlap=round(overlap, 2))
        counts[verdict] = counts.get(verdict, 0) + 1
        out.append(r)

    # --- unroutable: cannot be checked mechanically at all ---
    for r in unroutable:
        r.update(verdict="UNROUTABLE_MANUAL", real_title="", title_overlap=0.0)
        counts["UNROUTABLE_MANUAL"] = counts.get("UNROUTABLE_MANUAL", 0) + 1
        out.append(r)

    cols = ["interaction_id", "compound", "target", "relationship", "evidence_strength",
            "source_id", "pmid", "doi", "verdict", "title_overlap", "real_title",
            "real_journal", "real_year", "citation", "url"]
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(out, key=lambda x: (x["verdict"] != "OK", x["interaction_id"])))

    print("\n=== verdicts ===")
    for k in sorted(counts, key=lambda k: -counts[k]):
        print(f"  {k:22s} {counts[k]}")
    bad = [r for r in out if r["verdict"] not in ("OK",)]
    if bad:
        print(f"\n=== {len(bad)} edges needing a human look ===")
        for r in bad[:40]:
            print(f"  [{r['verdict']:20s}] #{r['interaction_id']:<4} "
                  f"{r['compound']} -> {r['target']} ({r['relationship']})")
            if r["real_title"]:
                print(f"       PubMed says: {r['real_title'][:100]}")
        if len(bad) > 40:
            print(f"  ... and {len(bad) - 40} more; see {args.out}")

    print(f"\nWrote {args.out}")
    print("NOTE: a verdict of OK means the PMID resolves and its title matches the stored\n"
          "citation. It does NOT confirm the paper reports the direction this edge claims --\n"
          "that still requires reading the abstract. Direction is the part that matters for\n"
          "label correctness.")


if __name__ == "__main__":
    main()
