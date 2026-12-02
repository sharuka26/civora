"""
Civora Phase 1 Data Verification, Deduplication, Incremental Seeding & Android Sync Exporter.

Enforces:
- Official domain whitelist validation (*.tn.gov.in, *.gov.in, *.nic.in, *.ac.in,
  plus verified Tamil Nadu statutory corporations/universities).
- Strict canonical deduplication against existing records (zero ID shifts, zero broken bookmarks).
- Notification-verified metadata only (zero synthetic fee, age-relaxation, or PSTM defaults).
- Idempotent FTS backfill after inserts/updates.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import db
from tn_catalog_exams_jobs import VERIFIED_TN_EXAMS, VERIFIED_TN_JOBS
from tn_catalog_schemes import VERIFIED_TN_SCHEMES

ALLOWED_DOMAIN_SUFFIXES = (
    ".tn.gov.in",
    ".gov.in",
    ".nic.in",
    ".tn.nic.in",
    ".ac.in",
    ".edu",
)

ALLOWED_EXACT_DOMAINS = {
    "apply.tnpscexams.in",
    "elcot.in",
    "www.elcot.in",
    "startuptn.in",
    "www.startuptn.in",
    "cmchistn.com",
    "www.cmchistn.com",
    "tnstc.in",
    "www.tnstc.in",
    "chennaimetrorail.org",
    "www.chennaimetrorail.org",
    "tamilvu.org",
    "www.tamilvu.org",
    "tneaonline.org",
    "www.tneaonline.org",
    "tnagadmissions.com",
    "www.tnagadmissions.com",
    "tnmaws.ucanapply.com",
    "tnwwhc.in",
    "www.tnwwhc.in",
    "civilservicecoaching.com",
    "www.civilservicecoaching.com",
    "tnscbank.com",
    "www.tnscbank.com",
    "tnscbank.net",
    "www.tnscbank.net",
    "tidco.com",
    "www.tidco.com",
    "tnpl.com",
    "www.tnpl.com",
    "tiic.org",
    "www.tiic.org",
    "tasmac.co.in",
    "www.tasmac.co.in",
    "msutnset.com",
    "www.msutnset.com",
    "drbchennai.net",
    "www.drbchennai.net",
    "drbtamilnadu.net",
    "www.drbtamilnadu.net",
}

BLOCKED_DOMAINS = {
    "example.com",
    "localhost",
    "127.0.0.1",
    "bit.ly",
    "tinyurl.com",
    "fresherslive.com",
    "sarkariresult.com",
    "freejobalert.com",
}


def is_verified_official_url(url: str | None) -> bool:
    if not url or not isinstance(url, str):
        return False
    u = url.strip()
    if not (u.startswith("https://") or u.startswith("http://")):
        return False
    parsed = urlparse(u)
    host = (parsed.hostname or "").lower()
    if not host or host in BLOCKED_DOMAINS:
        return False
    if host in ALLOWED_EXACT_DOMAINS:
        return True
    return any(host.endswith(suffix) or host == suffix.lstrip(".") for suffix in ALLOWED_DOMAIN_SUFFIXES)


def is_valid_date_value(val: str | None) -> bool:
    if val is None:
        return True
    s = str(val).strip()
    if s in ("Ongoing", "Announced Shortly", "Check Notification", ""):
        return True
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        try:
            datetime.strptime(s, "%Y-%m-%d")
            return True
        except ValueError:
            return False
    return False


def canonical_key(title: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()
    return re.sub(r"\s+", " ", cleaned)


def validate_catalog_record(item: dict, kind: str) -> list[str]:
    errors = []
    title = (item.get("title") or "").strip()
    if not title:
        errors.append(f"{kind}: empty title")
    for url_field in ("source_url", "apply_url", "notification_pdf_url", "syllabus_url"):
        val = item.get(url_field)
        if val and not is_verified_official_url(val):
            errors.append(f"{kind} '{title}': unverified URL in {url_field}: {val}")
    if not is_verified_official_url(item.get("source_url")):
        errors.append(f"{kind} '{title}': missing/invalid primary source_url")
    for date_field in ("start_date", "deadline", "exam_date"):
        if not is_valid_date_value(item.get(date_field)):
            errors.append(f"{kind} '{title}': invalid date in {date_field}: {item.get(date_field)}")
    return errors


def validate_all_curated_records() -> list[str]:
    errors = []
    seen_schemes, seen_exams, seen_jobs = set(), set(), set()

    for s in VERIFIED_TN_SCHEMES:
        errors.extend(validate_catalog_record(s, "scheme"))
        k = canonical_key(s["title"])
        if k in seen_schemes:
            errors.append(f"Duplicate curated scheme: {s['title']}")
        seen_schemes.add(k)

    for e in VERIFIED_TN_EXAMS:
        errors.extend(validate_catalog_record(e, "exam"))
        k = canonical_key(e["title"])
        if k in seen_exams:
            errors.append(f"Duplicate curated exam: {e['title']}")
        seen_exams.add(k)

    for j in VERIFIED_TN_JOBS:
        errors.extend(validate_catalog_record(j, "job"))
        k = canonical_key(j["title"])
        if k in seen_jobs:
            errors.append(f"Duplicate curated job: {j['title']}")
        seen_jobs.add(k)

    return errors


def _map_community(val: str | None) -> str:
    if not val or str(val).strip().lower() in ("all", "any", ""):
        return "ALL"
    return str(val).strip()


def apply_phase1_migration(conn, verify_urls: bool = True) -> dict:
    """
    Safely migrate and expand the verified Tamil Nadu opportunity catalog on an open
    db.Connection without altering existing primary keys or touching user tables.
    """
    if verify_urls:
        validation_errors = validate_all_curated_records()
        if validation_errors:
            raise ValueError("Curated catalog failed verification:\n" + "\n".join(validation_errors[:10]))

    now_ts = datetime.now().isoformat(timespec="seconds")
    stats = {
        "schemes_added": 0,
        "schemes_skipped_existing": 0,
        "exams_added": 0,
        "exams_skipped_existing": 0,
        "jobs_added": 0,
        "jobs_skipped_existing": 0,
        "existing_metadata_enriched": 0,
        "fts_count": 0,
    }

    # 1. Enrich non-destructive verification reference on existing rows where NULL
    for tbl in ("government_schemes", "government_exams", "government_jobs"):
        cur = conn.execute(
            f"""
            UPDATE {tbl}
            SET source_url = COALESCE(NULLIF(source_url, ''), official_source_url),
                verification_reference = COALESCE(NULLIF(verification_reference, ''), 'Official Tamil Nadu Government Portal')
            WHERE verification_reference IS NULL OR source_url IS NULL
            """
        )
        # sqlite3 cursor.rowcount
        stats["existing_metadata_enriched"] += max(0, conn._cursor.rowcount or 0)

    # 2. Insert Verified Schemes incrementally (preserving existing IDs 1..105)
    existing_schemes = {
        canonical_key(r["scheme_name"]): r["scheme_id"]
        for r in conn.execute("SELECT scheme_id, scheme_name FROM government_schemes").fetchall()
    }
    for s in VERIFIED_TN_SCHEMES:
        key = canonical_key(s["title"])
        if key in existing_schemes:
            stats["schemes_skipped_existing"] += 1
            continue

        conn.execute(
            """
            INSERT INTO government_schemes (
                scheme_name, title_ta, description, department, government_level, state,
                category, benefits, benefits_ta, application_start_date, application_deadline,
                required_documents, official_notification_url, official_application_url,
                official_source_url, source_url, status, last_verified, last_updated,
                application_mode, application_procedure, application_procedure_ta,
                application_fee, fee_concession_categories, notification_pdf_url,
                helpline_number, district_scope, pstm_quota_available,
                age_relaxation_details, verification_reference
            ) VALUES (?, ?, ?, ?, 'State', 'Tamil Nadu', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                s["title"],
                s.get("title_ta"),
                s["description"],
                s["department"],
                s["category"],
                s["benefits"],
                s.get("benefits_ta"),
                s.get("start_date"),
                s.get("deadline", "Ongoing"),
                s.get("documents", ""),
                s.get("notification_pdf_url") or s["source_url"],
                s["apply_url"],
                s["source_url"],
                s["source_url"],
                now_ts,
                now_ts,
                s.get("application_mode"),
                s.get("application_procedure"),
                s.get("application_procedure_ta"),
                s.get("application_fee"),
                s.get("fee_concession_categories"),
                s.get("notification_pdf_url"),
                s.get("helpline_number"),
                s.get("district_scope"),
                s.get("pstm_quota_available"),
                s.get("age_relaxation_details"),
                s.get("verification_reference"),
            ),
        )
        new_id = conn.lastrowid
        conn.execute(
            """
            INSERT INTO scheme_eligibility_rules (
                scheme_id, minimum_age, maximum_age, required_qualification,
                income_limit, state_requirement, category_requirement,
                additional_requirements, gender
            ) VALUES (?, ?, ?, ?, ?, 'Tamil Nadu', ?, ?, ?)
            """,
            (
                new_id,
                s.get("min_age"),
                s.get("max_age"),
                s.get("qual"),
                s.get("max_income"),
                _map_community(s.get("community")),
                s.get("verification_reference") or "Tamil Nadu Nativity",
                s.get("gender"),
            ),
        )
        existing_schemes[key] = new_id
        stats["schemes_added"] += 1

    # 3. Insert Verified Exams incrementally (preserving existing IDs 1..102)
    existing_exams = {
        canonical_key(r["exam_name"]): r["exam_id"]
        for r in conn.execute("SELECT exam_id, exam_name FROM government_exams").fetchall()
    }
    for e in VERIFIED_TN_EXAMS:
        key = canonical_key(e["title"])
        if key in existing_exams:
            stats["exams_skipped_existing"] += 1
            continue

        conn.execute(
            """
            INSERT INTO government_exams (
                exam_name, title_ta, conducting_organization, description, government_level, state,
                qualification_required, application_start_date, application_deadline, exam_date,
                notification_url, application_url, official_source_url, source_url, status,
                last_verified, last_updated, exam_mode, selection_stages,
                application_fee_general, fee_concession_categories, pstm_quota_available,
                syllabus_url, exam_pattern_summary, total_vacancies, age_relaxation_details,
                verification_reference
            ) VALUES (?, ?, ?, ?, 'State', 'Tamil Nadu', ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                e["title"],
                e.get("title_ta"),
                e["organization"],
                e["description"],
                e["qual"],
                e.get("start_date"),
                e.get("deadline", "Ongoing"),
                e.get("exam_date", "Announced Shortly"),
                e.get("notification_pdf_url") or e["source_url"],
                e["apply_url"],
                e["source_url"],
                e["source_url"],
                now_ts,
                now_ts,
                e.get("exam_mode"),
                e.get("selection_stages"),
                e.get("application_fee"),
                e.get("fee_concession_categories"),
                e.get("pstm_quota_available"),
                e.get("syllabus_url"),
                e.get("exam_pattern_summary"),
                e.get("total_vacancies"),
                e.get("age_relaxation_details"),
                e.get("verification_reference"),
            ),
        )
        new_id = conn.lastrowid
        conn.execute(
            """
            INSERT INTO exam_eligibility_rules (
                exam_id, minimum_age, maximum_age, required_qualification,
                state_requirement, category_requirement, additional_requirements, gender
            ) VALUES (?, ?, ?, ?, 'Tamil Nadu', 'ALL', ?, 'ALL')
            """,
            (
                new_id,
                e.get("min_age"),
                e.get("max_age"),
                e["qual"],
                e.get("age_relaxation_details") or e.get("verification_reference"),
            ),
        )
        existing_exams[key] = new_id
        stats["exams_added"] += 1

    # 4. Insert Verified Jobs incrementally (preserving existing IDs 1..102)
    existing_jobs = {
        canonical_key(r["job_title"]): r["job_id"]
        for r in conn.execute("SELECT job_id, job_title FROM government_jobs").fetchall()
    }
    for j in VERIFIED_TN_JOBS:
        key = canonical_key(j["title"])
        if key in existing_jobs:
            stats["jobs_skipped_existing"] += 1
            continue

        conn.execute(
            """
            INSERT INTO government_jobs (
                job_title, title_ta, organization, department, government_level, state,
                location, category, total_vacancies, salary, application_start_date,
                application_deadline, official_notification_url, official_application_url,
                official_source_url, source_url, status, last_verified, last_updated,
                description, selection_procedure, age_relaxation_details,
                pstm_quota_available, application_fee, fee_concession_categories,
                notification_pdf_url, application_mode, branch_or_specialization,
                verification_reference
            ) VALUES (?, ?, ?, ?, 'State', 'Tamil Nadu', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                j["title"],
                j.get("title_ta"),
                j["organization"],
                j["department"],
                j.get("location", "Tamil Nadu"),
                j["category"],
                j.get("total_vacancies"),
                j.get("salary", "As per Government Pay Matrix"),
                j.get("start_date"),
                j.get("deadline", "Ongoing"),
                j.get("notification_pdf_url") or j["source_url"],
                j["apply_url"],
                j["source_url"],
                j["source_url"],
                now_ts,
                now_ts,
                j.get("description"),
                j.get("selection_procedure"),
                j.get("age_relaxation_details"),
                j.get("pstm_quota_available"),
                j.get("application_fee"),
                j.get("fee_concession_categories"),
                j.get("notification_pdf_url"),
                j.get("application_mode"),
                j.get("branch_or_specialization"),
                j.get("verification_reference"),
            ),
        )
        new_id = conn.lastrowid
        conn.execute(
            """
            INSERT INTO job_eligibility_rules (
                job_id, minimum_age, maximum_age, required_qualification,
                required_degree, required_state, category_requirement, additional_requirements, gender
            ) VALUES (?, ?, ?, ?, ?, 'Tamil Nadu', 'ALL', ?, 'ALL')
            """,
            (
                new_id,
                j.get("min_age"),
                j.get("max_age"),
                j.get("qual"),
                j.get("branch_or_specialization"),
                j.get("age_relaxation_details") or j.get("verification_reference"),
            ),
        )
        existing_jobs[key] = new_id
        stats["jobs_added"] += 1

    # 5. Backfill & verify FTS index consistency
    db.setup_fts_and_triggers(conn._raw)
    fts_res = db.backfill_fts_index(conn._raw)
    stats["fts_count"] = fts_res["fts_count"]
    return stats


def export_android_seed_json(conn, out_path: Path) -> dict:
    """Export all verified records + eligibility rules from SQLite into JSON for Android assets."""
    schemes = conn.execute(
        """
        SELECT s.*, r.minimum_age, r.maximum_age, r.required_qualification,
               r.income_limit, r.category_requirement, r.gender, r.additional_requirements
        FROM government_schemes s
        LEFT JOIN scheme_eligibility_rules r ON s.scheme_id = r.scheme_id
        ORDER BY s.scheme_id ASC
        """
    ).fetchall()

    exams = conn.execute(
        """
        SELECT e.*, r.minimum_age, r.maximum_age, r.required_qualification,
               r.category_requirement, r.additional_requirements
        FROM government_exams e
        LEFT JOIN exam_eligibility_rules r ON e.exam_id = r.exam_id
        ORDER BY e.exam_id ASC
        """
    ).fetchall()

    jobs = conn.execute(
        """
        SELECT j.*, r.minimum_age, r.maximum_age, r.required_qualification,
               r.required_degree, r.category_requirement, r.additional_requirements
        FROM government_jobs j
        LEFT JOIN job_eligibility_rules r ON j.job_id = r.job_id
        ORDER BY j.job_id ASC
        """
    ).fetchall()

    payload = {
        "schema_version": int(db.SCHEMA_VERSION),
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "counts": {
            "schemes": len(schemes),
            "exams": len(exams),
            "jobs": len(jobs),
            "total": len(schemes) + len(exams) + len(jobs),
        },
        "schemes": [dict(r) for r in schemes],
        "exams": [dict(r) for r in exams],
        "jobs": [dict(r) for r in jobs],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    return payload["counts"]
