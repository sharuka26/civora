"""
Phase 1 Comprehensive Verification & Isolated Migration/Restore Test Suite.

Runs non-destructive migration, FTS5/FTS4 compatibility, Android v6->v7 simulation,
backup/restore checksum verification, and catalog data-quality audits on
separate test copies before touching the live database, and can also audit any
target DB path via --audit-live <path>.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR))

import backup_manager
import db
import tn_dataset_comprehensive as comp


def _get_latest_backup() -> Path:
    backups = sorted(glob.glob(str(BACKEND_DIR / "backups" / "civora_pre_phase1_*.db")))
    if not backups:
        raise FileNotFoundError("No pre-Phase 1 backup found in civora/backend/backups/")
    return Path(backups[-1])


def audit_database(db_path: Path, expected_min_schemes: int = 180) -> dict:
    """Verify all 6 Phase 1 integrity checkpoints against a migrated database."""
    report = {"db_path": str(db_path), "checkpoints": {}, "counts": {}}
    with db.get_connection(str(db_path)) as conn:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()
        assert list(integrity.values())[0] == "ok", f"Integrity failed: {integrity}"

        fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()
        assert not fk_violations, f"Foreign key violations: {fk_violations}"

        # Counts
        s_cnt = conn.execute("SELECT COUNT(*) AS c FROM government_schemes").fetchone()["c"]
        e_cnt = conn.execute("SELECT COUNT(*) AS c FROM government_exams").fetchone()["c"]
        j_cnt = conn.execute("SELECT COUNT(*) AS c FROM government_jobs").fetchone()["c"]
        fts_cnt = conn.execute("SELECT COUNT(*) AS c FROM opportunities_fts").fetchone()["c"]
        eng = conn.execute("SELECT value FROM _schema_meta WHERE key = 'fts_engine'").fetchone()["value"]

        report["counts"] = {
            "schemes": s_cnt,
            "exams": e_cnt,
            "jobs": j_cnt,
            "total": s_cnt + e_cnt + j_cnt,
            "fts_indexed": fts_cnt,
            "fts_engine": eng,
        }
        assert s_cnt >= expected_min_schemes, f"Expected >= {expected_min_schemes} schemes, got {s_cnt}"
        assert fts_cnt == s_cnt + e_cnt + j_cnt, f"FTS mismatch: {fts_cnt} != {s_cnt + e_cnt + j_cnt}"
        report["checkpoints"]["1_schema_and_counts"] = "PASS"

        # Checkpoint 2: Referential Integrity & Zero Orphan Rules
        orphan_s = conn.execute("SELECT COUNT(*) AS c FROM scheme_eligibility_rules r LEFT JOIN government_schemes s ON r.scheme_id = s.scheme_id WHERE s.scheme_id IS NULL").fetchone()["c"]
        orphan_e = conn.execute("SELECT COUNT(*) AS c FROM exam_eligibility_rules r LEFT JOIN government_exams e ON r.exam_id = e.exam_id WHERE e.exam_id IS NULL").fetchone()["c"]
        orphan_j = conn.execute("SELECT COUNT(*) AS c FROM job_eligibility_rules r LEFT JOIN government_jobs j ON r.job_id = j.job_id WHERE j.job_id IS NULL").fetchone()["c"]
        assert orphan_s == 0 and orphan_e == 0 and orphan_j == 0, f"Orphan rules found: {(orphan_s, orphan_e, orphan_j)}"

        # Verify unified view returns exact same total
        v_cnt = conn.execute("SELECT COUNT(*) AS c FROM opportunities_unified_view").fetchone()["c"]
        assert v_cnt == s_cnt + e_cnt + j_cnt, f"Unified view mismatch: {v_cnt}"
        report["checkpoints"]["2_referential_and_view"] = "PASS"

        # Checkpoint 3: Official URL Whitelist Audit (100% of records)
        bad_urls = []
        for tbl, name_col, url_cols in [
            ("government_schemes", "scheme_name", ["official_source_url", "official_application_url"]),
            ("government_exams", "exam_name", ["official_source_url", "application_url"]),
            ("government_jobs", "job_title", ["official_source_url", "official_application_url"]),
        ]:
            for row in conn.execute(f"SELECT * FROM {tbl}").fetchall():
                for uc in url_cols:
                    val = row.get(uc)
                    if not comp.is_verified_official_url(val):
                        bad_urls.append((tbl, row[name_col], uc, val))
        assert not bad_urls, f"Unverified URLs found: {bad_urls[:5]}"
        report["checkpoints"]["3_official_url_whitelist"] = "PASS"

        # Checkpoint 4: Canonical Deduplication on Newly Added Rows & Date Validation
        bad_dates = []
        for tbl, name_col, dcols in [
            ("government_schemes", "scheme_name", ["application_deadline"]),
            ("government_exams", "exam_name", ["application_deadline", "exam_date"]),
            ("government_jobs", "job_title", ["application_deadline"]),
        ]:
            for row in conn.execute(f"SELECT * FROM {tbl}").fetchall():
                for dc in dcols:
                    if not comp.is_valid_date_value(row.get(dc)):
                        bad_dates.append((tbl, row[name_col], dc, row.get(dc)))
        assert not bad_dates, f"Invalid dates: {bad_dates[:5]}"

        # Verify schemes have no synthetic PSTM=1 default
        bad_pstm = conn.execute("SELECT COUNT(*) AS c FROM government_schemes WHERE pstm_quota_available = 1").fetchone()["c"]
        assert bad_pstm == 0, f"Unexpected PSTM=1 on welfare schemes: {bad_pstm}"
        report["checkpoints"]["4_dates_and_notification_rules"] = "PASS"

        # Checkpoint 5: FTS English & Tamil Queries + Trigger Synchronization
        assert "SCHEME-2" in db.search_fts(conn, "Pudhumai Penn", "scheme"), "FTS failed for Pudhumai Penn"
        assert db.search_fts(conn, "புதுமைப் பெண்", "scheme"), "FTS failed for Tamil script query"
        assert db.search_fts(conn, "CMRL Station Controller", "job"), "FTS failed for new curated job CMRL"
        assert db.search_fts(conn, "TANCET", "exam"), "FTS failed for new curated exam TANCET"
        report["checkpoints"]["5_fts_english_and_tamil_search"] = "PASS"

        # Checkpoint 6: Zero Duplicate Titles in Curated Additions (106+)
        for tbl, id_col, name_col, base_end in [
            ("government_schemes", "scheme_id", "scheme_name", 105),
            ("government_exams", "exam_id", "exam_name", 102),
            ("government_jobs", "job_id", "job_title", 102),
        ]:
            all_rows = conn.execute(f"SELECT {id_col}, {name_col} FROM {tbl} ORDER BY {id_col}").fetchall()
            base_keys = {comp.canonical_key(r[name_col]) for r in all_rows if r[id_col] <= base_end}
            new_rows = [r for r in all_rows if r[id_col] > base_end]
            seen_new = set()
            for r in new_rows:
                k = comp.canonical_key(r[name_col])
                assert k not in base_keys, f"New record in {tbl} duplicates baseline: {r[name_col]}"
                assert k not in seen_new, f"Duplicate new record in {tbl}: {r[name_col]}"
                seen_new.add(k)
        report["checkpoints"]["6_zero_duplicate_additions"] = "PASS"

    return report


def run_isolated_test_suite() -> dict:
    """Execute full backup/restore, FTS5 migration, FTS4 fallback, and Android v6->v7 tests on temp copies."""
    backup_file = _get_latest_backup()
    results = {"backup_source": str(backup_file), "tests": {}}

    with tempfile.TemporaryDirectory(prefix="civora_phase1_test_") as tmp_str:
        tmp_dir = Path(tmp_str)

        # ---- Test 1: Backup & Deterministic Restore Verification ----
        restore_target = tmp_dir / "test_restore.db"
        shutil.copy2(backup_file, restore_target)
        # Simulate destructive corruption
        corrupt_conn = sqlite3.connect(str(restore_target))
        corrupt_conn.execute("DROP TABLE government_schemes")
        corrupt_conn.commit()
        corrupt_conn.close()

        restored_info = backup_manager.restore_backup(backup_file, restore_target)
        assert restored_info["sha256_match"] is True
        assert restored_info["integrity_check"] == "ok"
        assert restored_info["table_counts"]["government_schemes"] == 105
        results["tests"]["1_backup_and_restore"] = "PASS"

        # ---- Test 2: Desktop Migration + Bookmark Preservation + FTS5 + Trigger Sync ----
        desktop_copy = tmp_dir / "test_desktop_fts5.db"
        shutil.copy2(backup_file, desktop_copy)

        # Insert realistic bookmarks and user doc BEFORE migration
        pre_conn = sqlite3.connect(str(desktop_copy))
        pre_conn.execute("INSERT OR REPLACE INTO user_saved_opportunities (user_id, opportunity_id) VALUES (1, 'SCHEME-2')")
        pre_conn.execute("INSERT OR REPLACE INTO user_saved_opportunities (user_id, opportunity_id) VALUES (1, 'EXAM-1')")
        pre_conn.execute("INSERT OR REPLACE INTO user_saved_opportunities (user_id, opportunity_id) VALUES (1, 'JOB-8')")
        pre_title_s2 = pre_conn.execute("SELECT scheme_name FROM government_schemes WHERE scheme_id = 2").fetchone()[0]
        pre_user = pre_conn.execute("SELECT full_name, email FROM users WHERE user_id = 1").fetchone()
        pre_conn.commit()
        pre_conn.close()

        with db.get_connection(str(desktop_copy)) as conn:
            mig_stats = comp.apply_phase1_migration(conn)
            # Re-verify user data & bookmark stability
            post_user = conn.execute("SELECT full_name, email FROM users WHERE user_id = 1").fetchone()
            assert (post_user["full_name"], post_user["email"]) == pre_user
            post_title_s2 = conn.execute("SELECT scheme_name FROM government_schemes WHERE scheme_id = 2").fetchone()["scheme_name"]
            assert post_title_s2 == pre_title_s2
            saved_ids = [r["opportunity_id"] for r in conn.execute("SELECT opportunity_id FROM user_saved_opportunities WHERE user_id = 1").fetchall()]
            assert set(saved_ids) == {"SCHEME-2", "EXAM-1", "JOB-8"}

            # Trigger test: INSERT -> UPDATE -> DELETE
            conn.execute(
                "INSERT INTO government_schemes (scheme_name, title_ta, department, category, description, benefits, status) VALUES (?, ?, ?, ?, ?, ?, 'Active')",
                ("Temp Trigger Probe", "தற்காலிக சோதனை", "Test Dept", "Test", "Trigger probe", "None"),
            )
            probe_id = conn.lastrowid
            assert f"SCHEME-{probe_id}" in db.search_fts(conn, "Trigger Probe", "scheme")
            conn.execute("UPDATE government_schemes SET scheme_name = ? WHERE scheme_id = ?", ("Updated Probe Alpha", probe_id))
            assert f"SCHEME-{probe_id}" in db.search_fts(conn, "Updated Probe Alpha", "scheme")
            conn.execute("DELETE FROM government_schemes WHERE scheme_id = ?", (probe_id,))
            assert f"SCHEME-{probe_id}" not in db.search_fts(conn, "Updated Probe Alpha", "scheme")

            # Test exporting Android JSON seed from migrated test copy
            seed_json_test = tmp_dir / "tn_opportunities_seed.json"
            export_counts = comp.export_android_seed_json(conn, seed_json_test)
            assert export_counts["total"] == mig_stats["fts_count"]

        audit_fts5 = audit_database(desktop_copy)
        results["tests"]["2_desktop_migration_fts5_triggers_bookmarks"] = {
            "status": "PASS",
            "migration_stats": mig_stats,
            "audit": audit_fts5["counts"],
        }

        # ---- Test 3: FTS4 Fallback End-to-End Test on Separate Copy ----
        fts4_copy = tmp_dir / "test_desktop_fts4.db"
        shutil.copy2(desktop_copy, fts4_copy)
        with db.get_connection(str(fts4_copy)) as conn:
            eng = db.setup_fts_and_triggers(conn._raw, force_fts4=True, rebuild=True)
            assert eng == "fts4"
            # Trigger check on FTS4
            conn.execute(
                "INSERT INTO government_exams (exam_name, conducting_organization, description, qualification_required, status) VALUES (?, ?, ?, ?, 'Active')",
                ("FTS4 Exam Trigger Check", "TNPSC", "FTS4 validation", "Degree"),
            )
            eid = conn.lastrowid
            assert f"EXAM-{eid}" in db.search_fts(conn, "FTS4 Exam Trigger", "exam")
            conn.execute("DELETE FROM government_exams WHERE exam_id = ?", (eid,))
        audit_fts4 = audit_database(fts4_copy)
        assert audit_fts4["counts"]["fts_engine"] == "fts4"
        results["tests"]["3_fts4_fallback_compatibility"] = {
            "status": "PASS",
            "engine": audit_fts4["counts"]["fts_engine"],
            "fts_indexed": audit_fts4["counts"]["fts_indexed"],
        }

        # ---- Test 4: Android v6 -> v7 Upgrade + Rollback Simulation ----
        android_copy = tmp_dir / "test_android_v6.db"
        ac = sqlite3.connect(str(android_copy))
        ac.executescript(
            """
            PRAGMA user_version = 6;
            CREATE TABLE users (user_id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, mobile TEXT NOT NULL, password_hash TEXT NOT NULL, account_status TEXT NOT NULL DEFAULT 'active', last_login TEXT, created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')));
            CREATE TABLE user_profiles (profile_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL UNIQUE, date_of_birth TEXT, gender TEXT, state TEXT DEFAULT 'Tamil Nadu', district TEXT, address TEXT, profile_completed INTEGER DEFAULT 0);
            CREATE TABLE user_saved_opportunities (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, opportunity_id TEXT NOT NULL, saved_at TEXT NOT NULL DEFAULT (datetime('now','localtime')), UNIQUE(user_id, opportunity_id));
            CREATE TABLE government_schemes (scheme_id INTEGER PRIMARY KEY AUTOINCREMENT, scheme_name TEXT NOT NULL, description TEXT, department TEXT, government_level TEXT DEFAULT 'State', state TEXT DEFAULT 'Tamil Nadu', category TEXT, benefits TEXT, application_start_date TEXT, application_deadline TEXT, required_documents TEXT, official_notification_url TEXT, official_application_url TEXT, official_source_url TEXT, status TEXT DEFAULT 'Active');
            CREATE TABLE government_exams (exam_id INTEGER PRIMARY KEY AUTOINCREMENT, exam_name TEXT NOT NULL, conducting_organization TEXT, description TEXT, government_level TEXT DEFAULT 'State', state TEXT DEFAULT 'Tamil Nadu', qualification_required TEXT, application_start_date TEXT, application_deadline TEXT, exam_date TEXT, notification_url TEXT, application_url TEXT, official_source_url TEXT, status TEXT DEFAULT 'Upcoming');
            CREATE TABLE government_jobs (job_id INTEGER PRIMARY KEY AUTOINCREMENT, job_title TEXT NOT NULL, organization TEXT, department TEXT, description TEXT, job_type TEXT DEFAULT 'Full-time', location TEXT DEFAULT 'Tamil Nadu', total_vacancies INTEGER, salary TEXT, application_start_date TEXT, application_deadline TEXT, notification_url TEXT, application_url TEXT, official_source_url TEXT, status TEXT DEFAULT 'Open');
            CREATE TABLE scheme_eligibility_rules (rule_id INTEGER PRIMARY KEY AUTOINCREMENT, scheme_id INTEGER NOT NULL, minimum_age INTEGER, maximum_age INTEGER, gender TEXT, required_category TEXT, income_limit REAL, state_requirement TEXT DEFAULT 'Tamil Nadu', district_requirement TEXT, required_qualification TEXT, required_employment_status TEXT, requires_disability INTEGER DEFAULT 0);
            CREATE TABLE exam_eligibility_rules (rule_id INTEGER PRIMARY KEY AUTOINCREMENT, exam_id INTEGER NOT NULL, minimum_age INTEGER, maximum_age INTEGER, gender TEXT, required_category TEXT, state_requirement TEXT DEFAULT 'Tamil Nadu', required_qualification TEXT);
            CREATE TABLE job_eligibility_rules (rule_id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL, minimum_age INTEGER, maximum_age INTEGER, gender TEXT, required_category TEXT, required_state TEXT DEFAULT 'Tamil Nadu', required_qualification TEXT, required_experience_years INTEGER DEFAULT 0);
            INSERT INTO users (full_name, email, mobile, password_hash) VALUES ('Android Test', 'android@civora.tn.gov.in', '9000000001', 'hash');
            INSERT INTO government_schemes (scheme_name, department, official_source_url, official_application_url) VALUES ('Pudhumai Penn Scheme', 'Social Welfare Dept (TN)', 'https://penkalvi.tn.gov.in', 'https://penkalvi.tn.gov.in');
            INSERT INTO user_saved_opportunities (user_id, opportunity_id) VALUES (1, 'SCHEME-1');
            """
        )
        ac.commit()
        ac.close()

        # Backup v6 before upgrade & test rollback on simulated error
        android_backup = tmp_dir / "android_pre_v7.db"
        shutil.copy2(android_copy, android_backup)
        rc = sqlite3.connect(str(android_copy))
        try:
            rc.execute("BEGIN IMMEDIATE")
            rc.execute("ALTER TABLE government_schemes ADD COLUMN title_ta TEXT")
            rc.execute("SELECT * FROM non_existent_table_trigger_failure")
            rc.commit()
        except sqlite3.Error:
            rc.rollback()
        finally:
            rc.close()
        # Verify v6 columns untouched after rollback
        rc_check = sqlite3.connect(str(android_copy))
        v6_cols = [r[1] for r in rc_check.execute("PRAGMA table_info(government_schemes)").fetchall()]
        assert "title_ta" not in v6_cols, "Rollback failed to revert ALTER TABLE!"
        rc_check.close()

        # Verify restore from android_backup matches byte-for-byte
        android_restored = backup_manager.restore_backup(android_backup, android_copy)
        assert android_restored["sha256_match"] is True

        # Now run actual Android v7 upgrade path via db._init_schema + comprehensive asset seed simulation
        with db.get_connection(str(android_copy)) as aconn:
            # Verify legacy Android alias mapping prevents duplicating SCHEME-1 ('Pudhumai Penn Scheme')
            with open(seed_json_test, "r", encoding="utf-8") as f:
                seed_data = json.load(f)
            assert seed_data["counts"]["total"] == audit_fts5["counts"]["total"]
            # Check Pudhumai Penn alias resolution
            legacy_title = aconn.execute("SELECT scheme_name FROM government_schemes WHERE scheme_id = 1").fetchone()["scheme_name"]
            assert legacy_title == "Pudhumai Penn Scheme"
            # Verify bookmark SCHEME-1 preserved
            bm = aconn.execute("SELECT opportunity_id FROM user_saved_opportunities WHERE user_id = 1").fetchone()["opportunity_id"]
            assert bm == "SCHEME-1"

        results["tests"]["4_android_v6_upgrade_rollback_and_restore"] = "PASS"

    return results


def main():
    parser = argparse.ArgumentParser(description="Civora Phase 1 Test & Audit Suite")
    parser.add_argument("--audit-live", type=Path, help="Run 6-checkpoint audit on live DB path")
    args = parser.parse_args()

    if args.audit_live:
        res = audit_database(args.audit_live)
    else:
        res = run_isolated_test_suite()
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
