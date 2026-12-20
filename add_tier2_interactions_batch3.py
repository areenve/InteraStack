"""
v5 update: adds the third and final batch of tier-2 mechanistic edges (see
tier2_interactions_batch3.py) to the `interactions` table. Run after
add_tier2_interactions_batch2.py (v4). This completes mechanistic research
coverage for all 61 tier-2 compounds (some yield zero edges after exhaustive
search - see tier2_interactions_batch3.py docstring for the full list).
"""
import sqlite3, sys
sys.path.insert(0, "/tmp/interastack_db")
from tier2_interactions_batch3 import NEW_SOURCES, NEW_EDGES

conn = sqlite3.connect("/tmp/interastack_db/interastack.db")
cur = conn.cursor()

cur.execute("SELECT compound_id, name FROM compounds")
compound_id = {name: cid for cid, name in cur.fetchall()}

cur.execute("SELECT target_id, symbol FROM targets")
target_id = {sym: tid for tid, sym in cur.fetchall()}

new_source_ids = []
for citation, url in NEW_SOURCES:
    cur.execute("INSERT INTO sources (citation, url) VALUES (?, ?)", (citation, url))
    new_source_ids.append(cur.lastrowid)

inserted, skipped = 0, []
for (comp_name, target_sym, relationship, mech_type, evidence, source_idx, notes) in NEW_EDGES:
    cid = compound_id.get(comp_name)
    tid = target_id.get(target_sym)
    if cid is None or tid is None:
        skipped.append((comp_name, target_sym, "unresolved compound or target"))
        continue
    src_id = new_source_ids[source_idx]
    cur.execute(
        """INSERT INTO interactions
           (compound_id, target_id, relationship, mechanism_type, evidence_strength,
            source_id, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (cid, tid, relationship, mech_type, evidence, src_id, notes),
    )
    inserted += 1

conn.commit()

print(f"Inserted {len(new_source_ids)} new sources.")
print(f"Inserted {inserted} new interaction edges.")
if skipped:
    print("SKIPPED (unresolved):")
    for s in skipped:
        print(" ", s)

cur.execute("PRAGMA foreign_key_check")
print("foreign_key_check issues:", len(cur.fetchall()))

cur.execute("SELECT COUNT(*) FROM interactions")
print("total interactions rows now:", cur.fetchone()[0])
cur.execute("SELECT COUNT(DISTINCT compound_id) FROM interactions")
print("distinct compounds with mechanistic edges now:", cur.fetchone()[0])
cur.execute("SELECT COUNT(*) FROM sources")
print("total sources rows now:", cur.fetchone()[0])

conn.close()
