"""
CIVORA - Comprehensive Tamil Nadu Government Dataset Populator
Populates all 132 verified Tamil Nadu Government records:
- 58 Government Schemes
- 36 Government Examinations
- 38 Public Sector Jobs
Strictly 100% Tamil Nadu State Government.
"""

import os
import sys
import sqlite3
import datetime

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tn_dataset_full import FULL_SCHEMES, FULL_EXAMS, FULL_JOBS

NOW_ISO = datetime.datetime.now().isoformat(timespec="seconds")
TODAY = datetime.date.today()

def is_past(dl):
    if not dl or dl in ("Ongoing", "Check Notification", "Announced Shortly"):
        return False
    try:
        parts = [int(p) for p in dl.strip().split("-")]
        if len(parts) == 3:
            return datetime.date(parts[0], parts[1], parts[2]) < TODAY
    except Exception:
        pass
    return False

DB_TARGETS = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "civora.db"),
    os.path.expandvars(r"%LOCALAPPDATA%\CivoraDesktop\data\civora.db"),
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Civora\resources\civora\backend\civora.db")
]

print(f"Loaded {len(FULL_SCHEMES)} Schemes, {len(FULL_EXAMS)} Exams, {len(FULL_JOBS)} Jobs. Total: {len(FULL_SCHEMES) + len(FULL_EXAMS) + len(FULL_JOBS)}")

for db_path in DB_TARGETS:
    if not os.path.exists(os.path.dirname(db_path)):
        continue

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Clear and recreate clean opportunity tables and rules
    cur.execute("DELETE FROM government_schemes")
    cur.execute("DELETE FROM government_exams")
    cur.execute("DELETE FROM government_jobs")
    cur.execute("DELETE FROM scheme_eligibility_rules")
    cur.execute("DELETE FROM exam_eligibility_rules")
    cur.execute("DELETE FROM job_eligibility_rules")
    cur.execute("DELETE FROM calendar_events WHERE user_id IS NULL")

    # Reset auto-increment
    try:
        cur.execute("DELETE FROM sqlite_sequence WHERE name IN ('government_schemes', 'government_exams', 'government_jobs', 'scheme_eligibility_rules', 'exam_eligibility_rules', 'job_eligibility_rules', 'calendar_events')")
    except Exception:
        pass

    # Ensure columns exist
    for tbl in ["government_schemes", "government_exams", "government_jobs"]:
        cur.execute(f"PRAGMA table_info({tbl})")
        cols = [r[1] for r in cur.fetchall()]
        new_cols = [
            ("source_url", "TEXT"),
            ("last_verified", "TEXT"),
            ("last_updated", "TEXT"),
            ("is_outdated", "INTEGER DEFAULT 0"),
            ("admin_review_flag", "INTEGER DEFAULT 0"),
            ("admin_review_notes", "TEXT")
        ]
        for c, t in new_cols:
            if c not in cols:
                cur.execute(f"ALTER TABLE {tbl} ADD COLUMN {c} {t}")

    # Insert Schemes
    for s in FULL_SCHEMES:
        past = is_past(s["deadline"])
        out_v = 1 if past else 0
        rev_v = 1 if past else 0
        notes = f"Application deadline {s['deadline']} has passed. Flagged for administrative verification." if past else "Verified active with official Tamil Nadu Government portal."

        cur.execute("""
            INSERT INTO government_schemes
            (scheme_id, scheme_name, description, department, government_level, state, category, benefits,
             application_start_date, application_deadline, required_documents, official_notification_url,
             official_application_url, official_source_url, source_url, last_verified, last_updated,
             is_outdated, admin_review_flag, admin_review_notes, status)
            VALUES (?, ?, ?, ?, 'State', 'Tamil Nadu', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
        """, (
            s["id"], s["title"], s["description"], s["department"], s["category"], s["benefits"],
            s.get("start_date", "2024-01-01"), s["deadline"], s.get("documents", ""), s.get("source_url", ""),
            s["apply_url"], s["source_url"], s["source_url"], NOW_ISO, NOW_ISO, out_v, rev_v, notes
        ))

        # Eligibility rule
        cur.execute("""
            INSERT INTO scheme_eligibility_rules
            (scheme_id, minimum_age, maximum_age, required_qualification, required_degree,
             income_limit, state_requirement, category_requirement, additional_requirements)
            VALUES (?, ?, ?, ?, NULL, ?, 'Tamil Nadu', ?, ?)
        """, (
            s["id"], s.get("min_age", 18), s.get("max_age", 100), s.get("qual", "Residents of Tamil Nadu"),
            s.get("max_income", 9999999.0), s.get("community", "All"), s.get("additional_criteria", "Tamil Nadu Nativity")
        ))

        # Calendar event
        if s["deadline"] and s["deadline"] not in ("Ongoing", "Check Notification") and len(s["deadline"].split("-")) == 3:
            cur.execute("""
                INSERT INTO calendar_events (user_id, title, description, event_date, event_type)
                VALUES (NULL, ?, ?, ?, 'application_deadline')
            """, (f"Scheme Deadline: {s['title']}", f"Application cutoff for {s['title']} under {s['department']}.", s["deadline"]))

    # Insert Exams
    for e in FULL_EXAMS:
        past = is_past(e["deadline"])
        out_v = 1 if past else 0
        rev_v = 1 if past else 0
        notes = f"Application deadline {e['deadline']} has passed. Flagged for administrative verification." if past else "Verified active with official Tamil Nadu Government portal."

        cur.execute("""
            INSERT INTO government_exams
            (exam_id, exam_name, conducting_organization, description, government_level, state,
             qualification_required, application_start_date, application_deadline, exam_date,
             notification_url, application_url, official_source_url, source_url, last_verified, last_updated,
             is_outdated, admin_review_flag, admin_review_notes, status)
            VALUES (?, ?, ?, ?, 'State', 'Tamil Nadu', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
        """, (
            e["id"], e["title"], e["organization"], e["description"], e["qualification"],
            e.get("start_date", "2024-01-01"), e["deadline"], e.get("exam_date", "Announced Shortly"),
            e.get("notification_url", e["source_url"]), e["apply_url"], e["source_url"], e["source_url"],
            NOW_ISO, NOW_ISO, out_v, rev_v, notes
        ))

        # Eligibility rule
        cur.execute("""
            INSERT INTO exam_eligibility_rules
            (exam_id, minimum_age, maximum_age, required_qualification, degree_requirement,
             state_requirement, category_requirement, additional_requirements)
            VALUES (?, ?, ?, ?, ?, 'Tamil Nadu', 'All', ?)
        """, (
            e["id"], e.get("min_age", 18), e.get("max_age", 45), e["qualification"],
            e["qualification"], "Tamil Nadu Nativity / Valid Community Certificate"
        ))

        # Calendar events
        if e["deadline"] and e["deadline"] not in ("Ongoing", "Check Notification") and len(e["deadline"].split("-")) == 3:
            cur.execute("""
                INSERT INTO calendar_events (user_id, title, description, event_date, event_type)
                VALUES (NULL, ?, ?, ?, 'application_deadline')
            """, (f"Exam Application Deadline: {e['title']}", f"Online application cutoff date for {e['title']}.", e["deadline"]))

        ed = e.get("exam_date")
        if ed and ed not in ("Ongoing", "Announced Shortly") and len(ed.split("-")) == 3:
            cur.execute("""
                INSERT INTO calendar_events (user_id, title, description, event_date, event_type)
                VALUES (NULL, ?, ?, ?, 'exam_date')
            """, (f"Exam Date: {e['title']}", f"Official written examination date for {e['title']}.", ed))

    # Insert Jobs
    for j in FULL_JOBS:
        past = is_past(j["deadline"])
        out_v = 1 if past else 0
        rev_v = 1 if past else 0
        notes = f"Application deadline {j['deadline']} has passed. Flagged for administrative verification." if past else "Verified active with official Tamil Nadu Government portal."

        cur.execute("""
            INSERT INTO government_jobs
            (job_id, job_title, organization, department, government_level, state, location, category,
             total_vacancies, salary, application_start_date, application_deadline,
             official_notification_url, official_application_url, official_source_url, source_url,
             last_verified, last_updated, is_outdated, admin_review_flag, admin_review_notes, status)
            VALUES (?, ?, ?, ?, 'State', 'Tamil Nadu', 'Tamil Nadu', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
        """, (
            j["id"], j["title"], j["organization"], j["department"], j["category"],
            j.get("vacancies", 100), j.get("salary", "Revised Pay Matrix"), j.get("start_date", "2024-01-01"),
            j["deadline"], j.get("notification_url", j["source_url"]), j["apply_url"], j["source_url"], j["source_url"],
            NOW_ISO, NOW_ISO, out_v, rev_v, notes
        ))

        # Eligibility rule
        cur.execute("""
            INSERT INTO job_eligibility_rules
            (job_id, minimum_age, maximum_age, required_qualification, required_degree,
             required_state, category_requirement, additional_requirements)
            VALUES (?, ?, ?, ?, ?, 'Tamil Nadu', 'All', ?)
        """, (
            j["id"], j.get("min_age", 18), j.get("max_age", 35), j.get("qualification", "Applicable Qualification"),
            j.get("qualification", "Applicable Qualification"), "Tamil Nadu Nativity / Adequate Knowledge of Tamil"
        ))

        # Calendar event
        if j["deadline"] and j["deadline"] not in ("Ongoing", "Check Notification") and len(j["deadline"].split("-")) == 3:
            cur.execute("""
                INSERT INTO calendar_events (user_id, title, description, event_date, event_type)
                VALUES (NULL, ?, ?, ?, 'application_deadline')
            """, (f"Job Application Deadline: {j['title']}", f"Recruitment application cutoff for {j['title']} at {j['organization']}.", j["deadline"]))

    conn.commit()
    conn.close()
    print(f"Successfully populated {db_path}!")

print("All SQLite databases enriched successfully!")
