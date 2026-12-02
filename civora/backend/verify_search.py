import sys
import os
sys.path.insert(0, os.path.abspath("civora/backend"))
import sqlite3

conn = sqlite3.connect("civora/backend/civora.db")
conn.row_factory = sqlite3.Row

queries = ["", "women", "engineering", "tnpsc", "police", "tangedco", "scholarship", "medical", "agriculture"]
for q in queries:
    tokens = [t for t in q.lower().split() if t]
    
    # Schemes
    s_rows = conn.execute("SELECT * FROM government_schemes WHERE status = 'Active'").fetchall()
    s_res = []
    for r in s_rows:
        haystack = " ".join([r["scheme_name"] or "", r["description"] or "", r["department"] or "", r["category"] or "", r["benefits"] or ""]).lower()
        if not tokens or all(t in haystack for t in tokens):
            s_res.append(r["scheme_name"])
            
    # Exams
    e_rows = conn.execute("SELECT * FROM government_exams WHERE status = 'Active'").fetchall()
    e_res = []
    for r in e_rows:
        haystack = " ".join([r["exam_name"] or "", r["conducting_organization"] or "", r["description"] or "", r["qualification_required"] or ""]).lower()
        if not tokens or all(t in haystack for t in tokens):
            e_res.append(r["exam_name"])
            
    # Jobs
    j_rows = conn.execute("SELECT * FROM government_jobs WHERE status = 'Active'").fetchall()
    j_res = []
    for r in j_rows:
        haystack = " ".join([r["job_title"] or "", r["organization"] or "", r["department"] or "", r["category"] or "", r["location"] or ""]).lower()
        if not tokens or all(t in haystack for t in tokens):
            j_res.append(r["job_title"])
            
    total = len(s_res) + len(e_res) + len(j_res)
    label = f'"{q}"' if q else "(ALL OPPORTUNITIES)"
    print(f"Search {label:20} -> Schemes: {len(s_res):2d}, Exams: {len(e_res):2d}, Jobs: {len(j_res):2d} | TOTAL: {total:3d}")

conn.close()
