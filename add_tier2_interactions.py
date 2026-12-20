"""
v3 update: adds real, cited mechanistic (compound -> target) edges for tier-2 compounds to
the `interactions` table, extending it beyond the original tier-1-only 18 compounds. Run
after build_db.py (which builds the v2 database this script extends in place).
"""
import sqlite3, sys
sys.path.insert(0, "/tmp/interastack_db")
from tier2_interactions import NEW_SOURCES, NEW_EDGES

conn = sqlite3.connect("/tmp/interastack_db/interastack.db")
cur = conn.cursor()

# name -> compound_id
cur.execute("SELECT compound_id, name FROM compounds")
compound_id = {name: cid for cid, name in cur.fetchall()}

# symbol -> target_id
cur.execute("SELECT target_id, symbol FROM targets")
target_id = {sym: tid for tid, sym in cur.fetchall()}

# insert new sources, remember their new source_id in insertion order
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
fk_issues = cur.fetchall()
print("foreign_key_check issues:", len(fk_issues))

cur.execute("SELECT COUNT(*) FROM interactions")
print("total interactions rows now:", cur.fetchone()[0])
cur.execute("SELECT COUNT(DISTINCT compound_id) FROM interactions")
print("distinct compounds with mechanistic edges now:", cur.fetchone()[0])
cur.execute("SELECT COUNT(*) FROM sources")
print("total sources rows now:", cur.fetchone()[0])

conn.close()
