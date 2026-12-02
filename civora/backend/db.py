"""
SQLite connection helper and schema/migration manager for Civora.

Supports backward-compatible non-destructive migrations, notification-verified
opportunity metadata columns, a unified read-only opportunity view, and
hybrid-ready Full-Text Search (FTS5 with automatic FTS4 fallback and trigger-based
synchronization).
"""

from __future__ import annotations

import logging
import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional at import time
    load_dotenv = None

logger = logging.getLogger("civora.db")


class ConfigError(RuntimeError):
    """Raised when database configuration is missing or unusable."""


def _load_env_files():
    if load_dotenv is None:
        return
    backend_dir = Path(__file__).resolve().parent
    data_dir = Path(os.environ.get("CIVORA_DATA_DIR") or "")
    candidates = [
        backend_dir / ".env",
        backend_dir.parent / ".env",
        Path.cwd() / ".env",
    ]
    if data_dir:
        candidates.append(data_dir / ".env")
    for path in candidates:
        if path.is_file():
            load_dotenv(path, override=False)


_load_env_files()

# Determine the database file location
_DATA_DIR = os.environ.get("CIVORA_DATA_DIR") or str(Path(__file__).resolve().parent)
DB_PATH = os.path.join(_DATA_DIR, "civora.db")
MYSQL_DATABASE = "civora_db"  # kept for compatibility with server.py log messages
SCHEMA_VERSION = "7"

try:
    os.makedirs(_DATA_DIR, exist_ok=True)
except OSError:
    pass


# ---------------------------------------------------------------------------
# Base Schema — all tables created automatically (additive columns handled below)
# ---------------------------------------------------------------------------

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS _schema_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    mobile TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    account_status TEXT NOT NULL DEFAULT 'active',
    last_login TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS user_profiles (
    profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    date_of_birth TEXT,
    gender TEXT,
    state TEXT DEFAULT 'Tamil Nadu',
    district TEXT,
    address TEXT,
    profile_completed INTEGER DEFAULT 0,
    aadhaar_number TEXT,
    apar_id TEXT,
    interested_field TEXT,
    ex_serviceman TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS user_education (
    education_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    qualification_level TEXT,
    course TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS user_eligibility (
    eligibility_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    age INTEGER,
    employment_status TEXT,
    annual_income REAL,
    category TEXT,
    disability_status INTEGER DEFAULT 0,
    state TEXT DEFAULT 'Tamil Nadu',
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS user_documents (
    document_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    document_name TEXT NOT NULL,
    document_type TEXT DEFAULT 'other',
    file_path_or_storage_reference TEXT,
    uploaded_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS government_schemes (
    scheme_id INTEGER PRIMARY KEY AUTOINCREMENT,
    scheme_name TEXT NOT NULL,
    description TEXT,
    department TEXT,
    government_level TEXT DEFAULT 'State',
    state TEXT DEFAULT 'Tamil Nadu',
    category TEXT,
    benefits TEXT,
    application_start_date TEXT,
    application_deadline TEXT,
    required_documents TEXT,
    official_notification_url TEXT,
    official_application_url TEXT,
    official_source_url TEXT,
    status TEXT DEFAULT 'Active'
);

CREATE TABLE IF NOT EXISTS government_exams (
    exam_id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_name TEXT NOT NULL,
    conducting_organization TEXT,
    description TEXT,
    government_level TEXT DEFAULT 'State',
    state TEXT DEFAULT 'Tamil Nadu',
    qualification_required TEXT,
    application_start_date TEXT,
    application_deadline TEXT,
    exam_date TEXT,
    notification_url TEXT,
    application_url TEXT,
    official_source_url TEXT,
    status TEXT DEFAULT 'Active'
);

CREATE TABLE IF NOT EXISTS government_jobs (
    job_id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_title TEXT NOT NULL,
    organization TEXT,
    department TEXT,
    government_level TEXT DEFAULT 'State',
    state TEXT DEFAULT 'Tamil Nadu',
    location TEXT,
    category TEXT,
    total_vacancies INTEGER,
    salary TEXT,
    application_start_date TEXT,
    application_deadline TEXT,
    official_notification_url TEXT,
    official_application_url TEXT,
    official_source_url TEXT,
    status TEXT DEFAULT 'Active'
);

CREATE TABLE IF NOT EXISTS scheme_eligibility_rules (
    rule_id INTEGER PRIMARY KEY AUTOINCREMENT,
    scheme_id INTEGER NOT NULL UNIQUE,
    minimum_age INTEGER,
    maximum_age INTEGER,
    required_qualification TEXT,
    required_degree TEXT,
    income_limit REAL,
    state_requirement TEXT,
    category_requirement TEXT,
    additional_requirements TEXT,
    FOREIGN KEY (scheme_id) REFERENCES government_schemes(scheme_id)
);

CREATE TABLE IF NOT EXISTS exam_eligibility_rules (
    rule_id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL UNIQUE,
    minimum_age INTEGER,
    maximum_age INTEGER,
    required_qualification TEXT,
    degree_requirement TEXT,
    state_requirement TEXT,
    category_requirement TEXT,
    additional_requirements TEXT,
    FOREIGN KEY (exam_id) REFERENCES government_exams(exam_id)
);

CREATE TABLE IF NOT EXISTS job_eligibility_rules (
    rule_id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL UNIQUE,
    minimum_age INTEGER,
    maximum_age INTEGER,
    required_qualification TEXT,
    required_degree TEXT,
    required_state TEXT,
    category_requirement TEXT,
    additional_requirements TEXT,
    FOREIGN KEY (job_id) REFERENCES government_jobs(job_id)
);

CREATE TABLE IF NOT EXISTS calendar_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    title TEXT NOT NULL,
    description TEXT,
    event_date TEXT,
    event_type TEXT DEFAULT 'reminder',
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS notifications (
    notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    message TEXT,
    notification_type TEXT DEFAULT 'info',
    is_read INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    token TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS chat_conversations (
    conversation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT DEFAULT 'Conversation',
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS chat_messages (
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    sender TEXT NOT NULL,
    message_content TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (conversation_id) REFERENCES chat_conversations(conversation_id)
);

CREATE TABLE IF NOT EXISTS user_saved_opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    opportunity_id TEXT NOT NULL,
    saved_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    UNIQUE(user_id, opportunity_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
"""

# Additive columns — intentionally NO synthetic defaults for fee, PSTM, or age relaxations
_COLUMN_MIGRATIONS = {
    "user_profiles": [
        ("aadhaar_number", "TEXT"),
        ("apar_id", "TEXT"),
        ("interested_field", "TEXT"),
        ("ex_serviceman", "TEXT"),
    ],
    "calendar_events": [
        ("user_id", "INTEGER"),
    ],
    "government_schemes": [
        ("source_url", "TEXT"),
        ("last_verified", "TEXT"),
        ("last_updated", "TEXT"),
        ("is_outdated", "INTEGER DEFAULT 0"),
        ("admin_review_flag", "INTEGER DEFAULT 0"),
        ("admin_review_notes", "TEXT"),
        ("title_ta", "TEXT"),
        ("benefits_ta", "TEXT"),
        ("application_mode", "TEXT"),
        ("application_procedure", "TEXT"),
        ("application_procedure_ta", "TEXT"),
        ("application_fee", "REAL"),
        ("fee_concession_categories", "TEXT"),
        ("notification_pdf_url", "TEXT"),
        ("helpline_number", "TEXT"),
        ("district_scope", "TEXT"),
        ("pstm_quota_available", "INTEGER"),
        ("age_relaxation_details", "TEXT"),
        ("verification_reference", "TEXT"),
    ],
    "government_exams": [
        ("source_url", "TEXT"),
        ("last_verified", "TEXT"),
        ("last_updated", "TEXT"),
        ("is_outdated", "INTEGER DEFAULT 0"),
        ("admin_review_flag", "INTEGER DEFAULT 0"),
        ("admin_review_notes", "TEXT"),
        ("title_ta", "TEXT"),
        ("exam_mode", "TEXT"),
        ("selection_stages", "TEXT"),
        ("application_fee_general", "REAL"),
        ("fee_concession_categories", "TEXT"),
        ("pstm_quota_available", "INTEGER"),
        ("syllabus_url", "TEXT"),
        ("exam_pattern_summary", "TEXT"),
        ("total_vacancies", "INTEGER"),
        ("age_relaxation_details", "TEXT"),
        ("verification_reference", "TEXT"),
    ],
    "government_jobs": [
        ("state", "TEXT DEFAULT 'Tamil Nadu'"),
        ("category", "TEXT"),
        ("official_notification_url", "TEXT"),
        ("official_application_url", "TEXT"),
        ("source_url", "TEXT"),
        ("last_verified", "TEXT"),
        ("last_updated", "TEXT"),
        ("is_outdated", "INTEGER DEFAULT 0"),
        ("admin_review_flag", "INTEGER DEFAULT 0"),
        ("admin_review_notes", "TEXT"),
        ("title_ta", "TEXT"),
        ("description", "TEXT"),
        ("selection_procedure", "TEXT"),
        ("age_relaxation_details", "TEXT"),
        ("pstm_quota_available", "INTEGER"),
        ("application_fee", "REAL"),
        ("fee_concession_categories", "TEXT"),
        ("notification_pdf_url", "TEXT"),
        ("application_mode", "TEXT"),
        ("branch_or_specialization", "TEXT"),
        ("verification_reference", "TEXT"),
    ],
    "scheme_eligibility_rules": [
        ("gender", "TEXT"),
        ("required_employment_status", "TEXT"),
        ("requires_disability", "INTEGER DEFAULT 0"),
    ],
    "exam_eligibility_rules": [
        ("gender", "TEXT"),
    ],
    "job_eligibility_rules": [
        ("gender", "TEXT"),
    ],
}


def _existing_columns(conn_raw: sqlite3.Connection, table_name: str) -> set[str]:
    rows = conn_raw.execute(f"PRAGMA table_info({table_name})").fetchall()
    cols = set()
    for r in rows:
        cols.add(r["name"] if isinstance(r, dict) else r[1])
    return cols


def _ensure_columns(conn_raw: sqlite3.Connection):
    for table_name, columns in _COLUMN_MIGRATIONS.items():
        existing = _existing_columns(conn_raw, table_name)
        for col_name, col_type in columns:
            if col_name not in existing:
                conn_raw.execute(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}")
                existing.add(col_name)


def _create_unified_view(conn_raw: sqlite3.Connection):
    conn_raw.execute("DROP VIEW IF EXISTS opportunities_unified_view")
    conn_raw.execute(
        """
        CREATE VIEW opportunities_unified_view AS
        SELECT
            'SCHEME-' || scheme_id AS universal_id,
            'scheme' AS opportunity_type,
            scheme_name AS title_en,
            title_ta,
            department AS organization,
            category,
            description,
            benefits AS benefits_en,
            benefits_ta,
            application_deadline AS deadline,
            official_application_url AS apply_url,
            COALESCE(source_url, official_source_url) AS source_url,
            COALESCE(notification_pdf_url, official_notification_url) AS notification_pdf_url,
            application_fee,
            fee_concession_categories,
            pstm_quota_available,
            age_relaxation_details,
            verification_reference,
            status
        FROM government_schemes
        UNION ALL
        SELECT
            'EXAM-' || exam_id AS universal_id,
            'exam' AS opportunity_type,
            exam_name AS title_en,
            title_ta,
            conducting_organization AS organization,
            'Competitive Exam' AS category,
            description,
            selection_stages AS benefits_en,
            NULL AS benefits_ta,
            application_deadline AS deadline,
            application_url AS apply_url,
            COALESCE(source_url, official_source_url) AS source_url,
            notification_url AS notification_pdf_url,
            application_fee_general AS application_fee,
            fee_concession_categories,
            pstm_quota_available,
            age_relaxation_details,
            verification_reference,
            status
        FROM government_exams
        UNION ALL
        SELECT
            'JOB-' || job_id AS universal_id,
            'job' AS opportunity_type,
            job_title AS title_en,
            title_ta,
            organization,
            category,
            description,
            'Salary: ' || COALESCE(salary, 'As per Government Pay Matrix') ||
                CASE WHEN total_vacancies IS NOT NULL THEN ' | Vacancies: ' || total_vacancies ELSE '' END AS benefits_en,
            NULL AS benefits_ta,
            application_deadline AS deadline,
            official_application_url AS apply_url,
            COALESCE(source_url, official_source_url) AS source_url,
            COALESCE(notification_pdf_url, official_notification_url) AS notification_pdf_url,
            application_fee,
            fee_concession_categories,
            pstm_quota_available,
            age_relaxation_details,
            verification_reference,
            status
        FROM government_jobs
        """
    )


def _fts_triggers_sql() -> list[str]:
    return [
        # Schemes
        """
        CREATE TRIGGER IF NOT EXISTS trg_schemes_fts_insert AFTER INSERT ON government_schemes
        BEGIN
            INSERT INTO opportunities_fts
                (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
            VALUES (
                'SCHEME-' || NEW.scheme_id, 'scheme', NEW.scheme_name, COALESCE(NEW.title_ta, ''),
                COALESCE(NEW.department, ''), COALESCE(NEW.category, ''), COALESCE(NEW.description, ''), COALESCE(NEW.benefits, '')
            );
        END;
        """,
        """
        CREATE TRIGGER IF NOT EXISTS trg_schemes_fts_update AFTER UPDATE ON government_schemes
        BEGIN
            DELETE FROM opportunities_fts WHERE universal_id = 'SCHEME-' || OLD.scheme_id;
            INSERT INTO opportunities_fts
                (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
            VALUES (
                'SCHEME-' || NEW.scheme_id, 'scheme', NEW.scheme_name, COALESCE(NEW.title_ta, ''),
                COALESCE(NEW.department, ''), COALESCE(NEW.category, ''), COALESCE(NEW.description, ''), COALESCE(NEW.benefits, '')
            );
        END;
        """,
        """
        CREATE TRIGGER IF NOT EXISTS trg_schemes_fts_delete AFTER DELETE ON government_schemes
        BEGIN
            DELETE FROM opportunities_fts WHERE universal_id = 'SCHEME-' || OLD.scheme_id;
        END;
        """,
        # Exams
        """
        CREATE TRIGGER IF NOT EXISTS trg_exams_fts_insert AFTER INSERT ON government_exams
        BEGIN
            INSERT INTO opportunities_fts
                (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
            VALUES (
                'EXAM-' || NEW.exam_id, 'exam', NEW.exam_name, COALESCE(NEW.title_ta, ''),
                COALESCE(NEW.conducting_organization, ''), 'Competitive Exam',
                COALESCE(NEW.description, ''), COALESCE(NEW.qualification_required, '') || ' ' || COALESCE(NEW.selection_stages, '')
            );
        END;
        """,
        """
        CREATE TRIGGER IF NOT EXISTS trg_exams_fts_update AFTER UPDATE ON government_exams
        BEGIN
            DELETE FROM opportunities_fts WHERE universal_id = 'EXAM-' || OLD.exam_id;
            INSERT INTO opportunities_fts
                (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
            VALUES (
                'EXAM-' || NEW.exam_id, 'exam', NEW.exam_name, COALESCE(NEW.title_ta, ''),
                COALESCE(NEW.conducting_organization, ''), 'Competitive Exam',
                COALESCE(NEW.description, ''), COALESCE(NEW.qualification_required, '') || ' ' || COALESCE(NEW.selection_stages, '')
            );
        END;
        """,
        """
        CREATE TRIGGER IF NOT EXISTS trg_exams_fts_delete AFTER DELETE ON government_exams
        BEGIN
            DELETE FROM opportunities_fts WHERE universal_id = 'EXAM-' || OLD.exam_id;
        END;
        """,
        # Jobs
        """
        CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_insert AFTER INSERT ON government_jobs
        BEGIN
            INSERT INTO opportunities_fts
                (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
            VALUES (
                'JOB-' || NEW.job_id, 'job', NEW.job_title, COALESCE(NEW.title_ta, ''),
                COALESCE(NEW.organization, '') || ' ' || COALESCE(NEW.department, ''),
                COALESCE(NEW.category, 'Job'),
                COALESCE(NEW.description, ''),
                COALESCE(NEW.location, '') || ' ' || COALESCE(NEW.salary, '') || ' ' || COALESCE(NEW.branch_or_specialization, '')
            );
        END;
        """,
        """
        CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_update AFTER UPDATE ON government_jobs
        BEGIN
            DELETE FROM opportunities_fts WHERE universal_id = 'JOB-' || OLD.job_id;
            INSERT INTO opportunities_fts
                (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
            VALUES (
                'JOB-' || NEW.job_id, 'job', NEW.job_title, COALESCE(NEW.title_ta, ''),
                COALESCE(NEW.organization, '') || ' ' || COALESCE(NEW.department, ''),
                COALESCE(NEW.category, 'Job'),
                COALESCE(NEW.description, ''),
                COALESCE(NEW.location, '') || ' ' || COALESCE(NEW.salary, '') || ' ' || COALESCE(NEW.branch_or_specialization, '')
            );
        END;
        """,
        """
        CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_delete AFTER DELETE ON government_jobs
        BEGIN
            DELETE FROM opportunities_fts WHERE universal_id = 'JOB-' || OLD.job_id;
        END;
        """,
    ]


def _get_meta(conn_raw: sqlite3.Connection, key: str) -> str | None:
    row = conn_raw.execute("SELECT value FROM _schema_meta WHERE key = ?", (key,)).fetchone()
    if row is None:
        return None
    return row["value"] if isinstance(row, dict) else row[0]


def _set_meta(conn_raw: sqlite3.Connection, key: str, value: str):
    conn_raw.execute(
        "INSERT INTO _schema_meta (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def backfill_fts_index(conn_raw: sqlite3.Connection) -> dict:
    """Idempotently wipe and backfill opportunities_fts from all 3 catalog tables."""
    conn_raw.execute("DELETE FROM opportunities_fts")
    conn_raw.execute(
        """
        INSERT INTO opportunities_fts
            (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
        SELECT
            'SCHEME-' || scheme_id, 'scheme', scheme_name, COALESCE(title_ta, ''),
            COALESCE(department, ''), COALESCE(category, ''), COALESCE(description, ''), COALESCE(benefits, '')
        FROM government_schemes
        """
    )
    conn_raw.execute(
        """
        INSERT INTO opportunities_fts
            (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
        SELECT
            'EXAM-' || exam_id, 'exam', exam_name, COALESCE(title_ta, ''),
            COALESCE(conducting_organization, ''), 'Competitive Exam',
            COALESCE(description, ''), COALESCE(qualification_required, '') || ' ' || COALESCE(selection_stages, '')
        FROM government_exams
        """
    )
    conn_raw.execute(
        """
        INSERT INTO opportunities_fts
            (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
        SELECT
            'JOB-' || job_id, 'job', job_title, COALESCE(title_ta, ''),
            COALESCE(organization, '') || ' ' || COALESCE(department, ''),
            COALESCE(category, 'Job'),
            COALESCE(description, ''),
            COALESCE(location, '') || ' ' || COALESCE(salary, '') || ' ' || COALESCE(branch_or_specialization, '')
        FROM government_jobs
        """
    )
    fts_row = conn_raw.execute("SELECT COUNT(*) AS c FROM opportunities_fts").fetchone()
    fts_count = fts_row["c"] if isinstance(fts_row, dict) else fts_row[0]
    return {"fts_count": fts_count}


def setup_fts_and_triggers(conn_raw: sqlite3.Connection, force_fts4: bool = False, rebuild: bool = False) -> str:
    """Create opportunities_fts (FTS5 with FTS4 fallback), register triggers, and backfill if needed."""
    existing_fts = conn_raw.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'opportunities_fts'"
    ).fetchone()
    current_engine = _get_meta(conn_raw, "fts_engine")
    desired_engine = "fts4" if force_fts4 else None

    need_recreate = rebuild or existing_fts is None or (desired_engine and current_engine != desired_engine)
    engine_used = current_engine or "fts5"

    if need_recreate:
        conn_raw.execute("DROP TABLE IF EXISTS opportunities_fts")
        if not force_fts4:
            try:
                conn_raw.execute(
                    """
                    CREATE VIRTUAL TABLE opportunities_fts USING fts5(
                        universal_id UNINDEXED,
                        opportunity_type UNINDEXED,
                        title_en,
                        title_ta,
                        organization,
                        category,
                        description,
                        benefits_en,
                        tokenize = 'porter unicode61'
                    )
                    """
                )
                engine_used = "fts5"
            except sqlite3.OperationalError as exc:
                logger.warning("FTS5 unavailable (%s); falling back to FTS4.", exc)
                force_fts4 = True

        if force_fts4:
            try:
                conn_raw.execute(
                    """
                    CREATE VIRTUAL TABLE opportunities_fts USING fts4(
                        universal_id,
                        opportunity_type,
                        title_en,
                        title_ta,
                        organization,
                        category,
                        description,
                        benefits_en,
                        notindexed=universal_id,
                        notindexed=opportunity_type,
                        tokenize=unicode61
                    )
                    """
                )
            except sqlite3.OperationalError:
                conn_raw.execute(
                    """
                    CREATE VIRTUAL TABLE opportunities_fts USING fts4(
                        universal_id,
                        opportunity_type,
                        title_en,
                        title_ta,
                        organization,
                        category,
                        description,
                        benefits_en
                    )
                    """
                )
            engine_used = "fts4"

        _set_meta(conn_raw, "fts_engine", engine_used)

    for trig_sql in _fts_triggers_sql():
        conn_raw.execute(trig_sql)

    # Verify index sync with catalog tables; backfill if missing or mismatched
    cat_row = conn_raw.execute(
        "SELECT (SELECT COUNT(*) FROM government_schemes) + "
        "(SELECT COUNT(*) FROM government_exams) + "
        "(SELECT COUNT(*) FROM government_jobs) AS total"
    ).fetchone()
    cat_total = cat_row["total"] if isinstance(cat_row, dict) else cat_row[0]
    fts_row = conn_raw.execute("SELECT COUNT(*) AS c FROM opportunities_fts").fetchone()
    fts_total = fts_row["c"] if isinstance(fts_row, dict) else fts_row[0]

    if need_recreate or fts_total != cat_total:
        backfill_fts_index(conn_raw)

    return engine_used


def build_fts_query(query_text: str) -> str:
    """Convert raw user query into a safe prefix query compatible with BOTH FTS5 and FTS4."""
    if not query_text:
        return ""
    raw_tokens = re.findall(r"[A-Za-z0-9\u0B80-\u0BFF]+", query_text.strip())
    reserved = {"and", "or", "not", "near"}
    tokens = [t.lower() for t in raw_tokens if t and t.lower() not in reserved]
    if not tokens:
        tokens = [t.lower() for t in raw_tokens if t]
    if not tokens:
        return ""
    # Bare prefix token* works identically in both FTS4 and FTS5
    return " ".join(f"{t}*" for t in tokens)


def search_fts(conn, query_text: str, category: str = "") -> list[str]:
    """Search opportunities_fts cleanly under either FTS5 or FTS4 and return ordered universal_ids."""
    fts_query = build_fts_query(query_text)
    if not fts_query:
        return []
    raw_conn = conn._raw if hasattr(conn, "_raw") else conn
    engine = _get_meta(raw_conn, "fts_engine") or "fts5"
    cat = (category or "").strip().lower()
    cat_map = {"schemes": "scheme", "scheme": "scheme", "exams": "exam", "exam": "exam", "jobs": "job", "job": "job"}
    otype = cat_map.get(cat, "")

    params = [fts_query]
    where_extra = ""
    if otype:
        where_extra = " AND opportunity_type = ?"
        params.append(otype)

    order_clause = " ORDER BY bm25(opportunities_fts)" if engine == "fts5" else ""
    sql = f"SELECT universal_id FROM opportunities_fts WHERE opportunities_fts MATCH ?{where_extra}{order_clause}"
    rows = conn.execute(sql, tuple(params)).fetchall()
    return [r["universal_id"] if isinstance(r, dict) else r[0] for r in rows]


def _dict_factory(cursor, row):
    """Row factory that returns dict-like rows (column-name keyed)."""
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


def _init_schema(conn_raw):
    """Execute full idempotent schema DDL, non-destructive column migrations, views, and FTS setup."""
    # Clean up obsolete prototype tables only if they exist
    for obsolete in ("documents", "government_opportunities"):
        conn_raw.execute(f"DROP TABLE IF EXISTS {obsolete}")

    # Ensure users / sessions / calendar_events / notifications match expected PKs
    pk_checks = [
        ("users", "user_id"),
        ("sessions", "user_id"),
        ("calendar_events", "event_id"),
        ("notifications", "notification_id"),
    ]
    for tbl, required_col in pk_checks:
        cols = _existing_columns(conn_raw, tbl)
        if cols and required_col not in cols:
            conn_raw.execute(f"DROP TABLE IF EXISTS {tbl}")

    conn_raw.executescript(_SCHEMA_SQL)
    _ensure_columns(conn_raw)
    _create_unified_view(conn_raw)
    setup_fts_and_triggers(conn_raw)
    _set_meta(conn_raw, "schema_version", SCHEMA_VERSION)
    conn_raw.commit()


class Connection:
    """Thin wrapper so server.py's call-sites keep working unchanged."""

    def __init__(self, raw: sqlite3.Connection):
        self._raw = raw
        self._cursor = raw.cursor()

    def execute(self, sql, params=None):
        self._cursor.execute(sql, params or ())
        return self

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return list(self._cursor.fetchall() or [])

    def commit(self):
        self._raw.commit()

    def rollback(self):
        self._raw.rollback()

    def close(self):
        try:
            self._cursor.close()
        except Exception:
            pass
        finally:
            self._raw.close()

    @property
    def lastrowid(self):
        return self._cursor.lastrowid


def connect_raw(db_path: str | None = None) -> sqlite3.Connection:
    """Open a new SQLite connection with dict rows enabled."""
    target = db_path or DB_PATH
    raw = None
    try:
        raw = sqlite3.connect(target, timeout=10)
        raw.row_factory = _dict_factory
        raw.execute("PRAGMA journal_mode=WAL")
        raw.execute("PRAGMA foreign_keys=ON")
        _init_schema(raw)
        return raw
    except sqlite3.Error as exc:
        if raw is not None:
            try:
                raw.close()
            except Exception:
                pass
        raise ConfigError(f"Could not open SQLite database '{target}': {exc}") from exc


@contextmanager
def get_connection(db_path: str | None = None):
    raw = connect_raw(db_path)
    conn = Connection(raw)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def check_connection(db_path: str | None = None):
    try:
        with get_connection(db_path) as conn:
            conn.execute("SELECT 1 AS ok")
            row = conn.fetchone()
            if not row or row.get("ok") != 1:
                return False, "Unexpected health-check result"
        return True, None
    except Exception as exc:
        return False, str(exc)
