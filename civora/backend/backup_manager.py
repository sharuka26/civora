"""
Civora Database Backup, Integrity Verification & Deterministic Restore Utility.

Creates SHA-256 verified SQLite snapshots (using sqlite3.Connection.backup so WAL
journals are cleanly consolidated) and records baseline table counts and user
fingerprints prior to schema migrations.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BACKEND_DIR / "civora.db"
BACKUP_DIR = BACKEND_DIR / "backups"

PROTECTED_TABLES = [
    "users",
    "user_profiles",
    "user_education",
    "user_eligibility",
    "user_documents",
    "user_saved_opportunities",
    "calendar_events",
    "notifications",
    "sessions",
    "chat_conversations",
    "chat_messages",
]

CATALOG_TABLES = [
    "government_schemes",
    "government_exams",
    "government_jobs",
    "scheme_eligibility_rules",
    "exam_eligibility_rules",
    "job_eligibility_rules",
]


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_integrity(db_path: Path) -> str:
    conn = sqlite3.connect(str(db_path))
    try:
        res = conn.execute("PRAGMA integrity_check").fetchone()
        return str(res[0]) if res else "unknown"
    finally:
        conn.close()


def collect_snapshot_metadata(db_path: Path) -> dict:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        existing_tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
            ).fetchall()
        }
        counts = {}
        for tbl in PROTECTED_TABLES + CATALOG_TABLES:
            if tbl in existing_tables:
                counts[tbl] = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
            else:
                counts[tbl] = None

        user_fingerprint = []
        if "users" in existing_tables:
            user_fingerprint = [
                dict(r)
                for r in conn.execute(
                    "SELECT user_id, full_name, email, mobile, account_status FROM users ORDER BY user_id"
                ).fetchall()
            ]

        saved_fingerprint = []
        if "user_saved_opportunities" in existing_tables:
            saved_fingerprint = [
                dict(r)
                for r in conn.execute(
                    "SELECT user_id, opportunity_id FROM user_saved_opportunities ORDER BY id"
                ).fetchall()
            ]

        return {
            "db_path": str(db_path),
            "size_bytes": db_path.stat().st_size,
            "sha256": compute_sha256(db_path),
            "integrity_check": check_integrity(db_path),
            "table_counts": counts,
            "user_fingerprint": user_fingerprint,
            "saved_fingerprint": saved_fingerprint,
        }
    finally:
        conn.close()


def create_backup(db_path: Path = DEFAULT_DB_PATH, tag: str = "pre_phase1") -> dict:
    if not db_path.is_file():
        raise FileNotFoundError(f"Database not found: {db_path}")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"civora_{tag}_{ts}.db"
    meta_file = BACKUP_DIR / f"civora_{tag}_{ts}.meta.json"

    # Use SQLite online backup API to ensure clean, consistent snapshot
    src_conn = sqlite3.connect(str(db_path))
    dst_conn = sqlite3.connect(str(backup_file))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    src_meta = collect_snapshot_metadata(db_path)
    dst_meta = collect_snapshot_metadata(backup_file)

    if src_meta["integrity_check"] != "ok":
        raise RuntimeError(f"Source DB integrity check failed: {src_meta['integrity_check']}")
    if dst_meta["integrity_check"] != "ok":
        raise RuntimeError(f"Backup DB integrity check failed: {dst_meta['integrity_check']}")
    if src_meta["table_counts"] != dst_meta["table_counts"]:
        raise RuntimeError("Backup table counts mismatch source DB!")
    if src_meta["user_fingerprint"] != dst_meta["user_fingerprint"]:
        raise RuntimeError("Backup user fingerprint mismatch source DB!")

    manifest = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "tag": tag,
        "backup_file": str(backup_file),
        "source": src_meta,
        "backup": dst_meta,
        "verified": True,
    }
    with open(meta_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    return manifest


def restore_backup(backup_file: Path, target_db: Path = DEFAULT_DB_PATH) -> dict:
    if not backup_file.is_file():
        raise FileNotFoundError(f"Backup file not found: {backup_file}")

    integrity = check_integrity(backup_file)
    if integrity != "ok":
        raise RuntimeError(f"Cannot restore corrupted backup ({integrity}): {backup_file}")

    # Remove stale WAL/SHM sidecars if present before replacing target
    for suffix in ("-wal", "-shm"):
        sidecar = Path(str(target_db) + suffix)
        if sidecar.exists():
            sidecar.unlink()

    shutil.copy2(backup_file, target_db)
    restored_meta = collect_snapshot_metadata(target_db)
    backup_sha = compute_sha256(backup_file)

    if restored_meta["sha256"] != backup_sha:
        raise RuntimeError("Restore SHA-256 verification failed!")
    if restored_meta["integrity_check"] != "ok":
        raise RuntimeError(f"Restored DB failed integrity check: {restored_meta['integrity_check']}")

    return {
        "restored_at": datetime.now().isoformat(timespec="seconds"),
        "backup_file": str(backup_file),
        "target_db": str(target_db),
        "sha256_match": True,
        "integrity_check": restored_meta["integrity_check"],
        "table_counts": restored_meta["table_counts"],
    }


def main():
    parser = argparse.ArgumentParser(description="Civora SQLite Backup & Restore Manager")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Target SQLite DB path")
    parser.add_argument("--tag", type=str, default="pre_phase1", help="Backup tag")
    parser.add_argument("--restore", type=Path, help="Restore from specified backup DB file")
    args = parser.parse_args()

    if args.restore:
        res = restore_backup(args.restore, args.db)
        print(json.dumps(res, indent=2))
    else:
        res = create_backup(args.db, args.tag)
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
