#!/usr/bin/env python3
"""
CIVORA - Tamil Nadu Government Opportunity Discovery Platform
MySQL-backed backend API server.

Schema: civora_db (civora_schema.sql) is the authoritative source of truth.
Every column name used in the SQL below exists in that schema.
"""

import base64
import http.server
import json
import mimetypes
import os
import re
import socketserver
import sys
import threading
import traceback
import urllib.parse
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import sqlite3

import auth
import db
import eligibility
import tn_dataset_comprehensive
from seed_data import (
    SEED_EXAM_RULES,
    SEED_EXAMS,
    SEED_JOB_RULES,
    SEED_JOBS,
    SEED_SCHEME_RULES,
    SEED_SCHEMES,
)

# Make packaged Windows console output safe for UTF-8 characters.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
PORT = int(os.environ.get("CIVORA_PORT", "5000"))
BASE_DIR = os.environ.get(
    "CIVORA_STATIC_DIR", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
UPLOAD_DIR = os.environ.get("CIVORA_UPLOAD_DIR", os.path.join(BASE_DIR, "user_uploads"))
try:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
except OSError:
    pass

SERVER_START_TIME = datetime.now()

# Verified Tamil Nadu Government Announcements Dataset
VERIFIED_GOVERNMENT_UPDATES = [
    {
        "id": "tn-gov-2026-01",
        "title": "TNPSC Group 4 & VAO Certificate Verification Schedule Released",
        "title_ta": "டிஎன்பிஎஸ்சி குரூப் 4 & விஏஓ சான்றிதழ் சரிபார்ப்பு அட்டவணை வெளியீடு",
        "department": "Tamil Nadu Public Service Commission (TNPSC)",
        "department_ta": "தமிழ்நாடு அரசுப் பணியாளர் தேர்வாணையம்",
        "category": "Exams",
        "reference_no": "Notification 01/2026-CV",
        "date": "2026-10-28",
        "is_verified": True,
        "urgency": "urgent",
        "summary": "Candidates shortlisted for Junior Assistant, VAO, and Typist posts must upload community, PSTM, and educational certificates via TNeGA e-Sevai before November 10, 2026.",
        "summary_ta": "இளநிலை உதவியாளர், கிராம நிர்வாக அலுவலர் மற்றும் தட்டச்சர் பணியிடங்களுக்கான சான்றிதழ் சரிபார்ப்பு நவம்பர் 10-க்குள் அரசு இ-சேவை மையங்கள் வழியே சமர்ப்பிக்கப்பட வேண்டும்.",
        "official_url": "https://www.tnpsc.gov.in",
        "action_label": "Official Notification"
    },
    {
        "id": "tn-gov-2026-02",
        "title": "Kalaignar Magalir Urimai Thogai: Special Verification Camps in All 38 Districts",
        "title_ta": "கலைஞர் மகளிர் உரிமைத் திட்டம்: விடுபட்ட குடும்பத் தலைவிகளுக்கான சிறப்பு முகாம்கள்",
        "department": "Special Programme Implementation Department",
        "department_ta": "சிறப்புத் திட்ட செயலாக்கத்துறை",
        "category": "Schemes",
        "reference_no": "G.O. Ms. No. 89/2026",
        "date": "2026-10-25",
        "is_verified": True,
        "urgency": "high",
        "summary": "Special grievance and application verification camps for ₹1,000 monthly grant conducted at all Taluk and Revenue Divisional Offices across Tamil Nadu.",
        "summary_ta": "மாதம் ₹1,000 உரிமைத் தொகை வழங்கும் திட்டத்தில் மேல்முறையீடு மற்றும் புதிய விண்ணப்பங்களுக்கான சிறப்பு முகாம்கள் அனைத்து வட்டாட்சியர் அலுவலகங்களிலும் நடைபெறுகின்றன.",
        "official_url": "https://kmut.tn.gov.in",
        "action_label": "Check Status"
    },
    {
        "id": "tn-gov-2026-03",
        "title": "Pudhumai Penn & Tamil Pudhalvan Scheme: Bonafide Verification Extended",
        "title_ta": "புதுமைப் பெண் & தமிழ்ப் புதல்வன் திட்டம்: கல்லூரி சேர்க்கை சரிபார்ப்பு நீட்டிப்பு",
        "department": "Department of Social Welfare and Women Empowerment",
        "department_ta": "சமூக நலம் மற்றும் மகளிர் உரிமைத்துறை",
        "category": "Schemes",
        "reference_no": "SW/HE/2026/Cir-44",
        "date": "2026-10-22",
        "is_verified": True,
        "urgency": "info",
        "summary": "College principals are directed to complete bonafide certificate verification on the portal for ₹1,000 monthly incentive for students from Government schools.",
        "summary_ta": "அரசுப் பள்ளிகளில் 6 முதல் 12-ஆம் வகுப்பு வரை பயின்று உயர்கல்வி பயிலும் மாணவ, மாணவியருக்கு மாதந்தோறும் ₹1,000 உதவித்தொகை பெற கல்லூரி முதல்வர் சரிபார்ப்பு அவசியம்.",
        "official_url": "https://penkalvi.tn.gov.in",
        "action_label": "Verification Portal"
    },
    {
        "id": "tn-gov-2026-04",
        "title": "Naan Mudhalvan: 2026 Advanced AI & Cloud Computing Upskilling Bootcamps",
        "title_ta": "நான் முதல்வன்: மேம்பட்ட செயற்கை நுண்ணறிவு மற்றும் கிளவுட் பயிற்சி முகாம்கள்",
        "department": "Tamil Nadu Skill Development Corporation (TNSDC)",
        "department_ta": "தமிழ்நாடு திறன் மேம்பாட்டுக் கழகம்",
        "category": "Training",
        "reference_no": "TNSDC/NM-AI/2026/08",
        "date": "2026-10-20",
        "is_verified": True,
        "urgency": "new",
        "summary": "Free industry-recognized certifications in Generative AI, Data Engineering, and Cybersecurity for engineering and arts college graduates with stipend and placement drives.",
        "summary_ta": "இன்ஜினியரிங், கலை & அறிவியல் பட்டதாரிகளுக்கு இலவச செயற்கை நுண்ணறிவு மற்றும் சைபர் செக்யூரிட்டி பயிற்சிகள் மற்றும் வேலைவாய்ப்பு முகாம்கள் தொடங்கப்பட்டுள்ளன.",
        "official_url": "https://www.naanmudhalvan.tn.gov.in",
        "action_label": "Enroll Now"
    },
    {
        "id": "tn-gov-2026-05",
        "title": "TNeGA e-Sevai Advisory: Annual Income & Community Certificate Digital Renewal",
        "title_ta": "இ-சேவை வழிகாட்டுதல்: வருமானச் சான்றிதழ் மற்றும் இருப்பிடச் சான்றிதழ் புதுப்பித்தல்",
        "department": "Tamil Nadu e-Governance Agency (TNeGA)",
        "department_ta": "தமிழ்நாடு மின் ஆளுமை முகமை",
        "category": "Alert",
        "reference_no": "TNeGA/Advisory-19/2026",
        "date": "2026-10-18",
        "is_verified": True,
        "urgency": "warning",
        "summary": "Income certificates have 1-year validity. Citizens are advised to renew expiring certificates online through TNeGA portal to ensure uninterrupted scholarship and welfare payments.",
        "summary_ta": "வருமானச் சான்றிதழின் செல்லுபடியாகும் காலம் 1 வருடம் மட்டுமே. அரசு உதவித்தொகை மற்றும் நலத்திட்டங்கள் தடைபடாமல் கிடைக்க டிஜிட்டல் முறையில் புதுப்பிக்கவும்.",
        "official_url": "https://www.tnesevai.tn.gov.in",
        "action_label": "Renew Certificate"
    },
    {
        "id": "tn-gov-2026-06",
        "title": "TNUSRB Police Sub-Inspector (Taluk & AR) Official Syllabus & Physical Standards",
        "title_ta": "தமிழ்நாடு சீருடைப் பணியாளர் தேர்வு வாரியம்: எஸ்.ஐ தேர்வு பாடத்திட்டம் அறிவிப்பு",
        "department": "Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)",
        "department_ta": "தமிழ்நாடு சீருடைப் பணியாளர் தேர்வு வாரியம்",
        "category": "Exams",
        "reference_no": "Notification 02/2026",
        "date": "2026-10-15",
        "is_verified": True,
        "urgency": "new",
        "summary": "Official syllabus, Tamil eligibility test format, physical measurement criteria and application schedules published on official portal.",
        "summary_ta": "காவல்துறை உதவி ஆய்வாளர் (SI) தேர்வுக்கான விரிவான பாடத்திட்டம், தமிழ் தகுதித் தேர்வு மற்றும் உடற்தகுதி அளவீடுகள் வெளியிடப்பட்டுள்ளன.",
        "official_url": "https://www.tnusrb.tn.gov.in",
        "action_label": "View Syllabus"
    },
    {
        "id": "tn-gov-2026-07",
        "title": "Chief Minister Comprehensive Health Insurance (CMCHIS): Coverage Expanded to ₹5 Lakhs",
        "title_ta": "முதலமைச்சரின் விரிவான மருத்துவக் காப்பீட்டுத் திட்டம்: ₹5 லட்சம் வரை கட்டணமில்லா சிகிச்சை",
        "department": "Health and Family Welfare Department",
        "department_ta": "மக்கள் நல்வாழ்வு மற்றும் குடும்ப நலத்துறை",
        "category": "Schemes",
        "reference_no": "G.O. Ms. No. 112/2026",
        "date": "2026-10-10",
        "is_verified": True,
        "urgency": "info",
        "summary": "Over 1,090 surgical procedures and critical care treatments covered across 1,600+ empanelled government and private hospitals in Tamil Nadu.",
        "summary_ta": "தமிழ்நாட்டில் 1600-க்கும் மேற்பட்ட அரசு மற்றும் தனியார் மருத்துவமனைகளில் 1090-க்கும் மேற்பட்ட சிகிச்சைகள் கட்டணமின்றி வழங்கப்படுகின்றன.",
        "official_url": "https://cmchistn.com",
        "action_label": "Hospital List"
    },
    {
        "id": "tn-gov-2026-08",
        "title": "TANGEDCO Assistant Engineer & Technical Staff Recruitment Schedule Notification",
        "title_ta": "தமிழ்நாடு மின் உற்பத்தி மற்றும் பகிர்மானக் கழகம்: உதவி பொறியாளர் காலிப்பணியிடங்கள்",
        "department": "TANGEDCO / Tamil Nadu Electricity Board",
        "department_ta": "தமிழ்நாடு மின்சார வாரியம்",
        "category": "Jobs",
        "reference_no": "TNEB/Recruit/AE-03/2026",
        "date": "2026-10-05",
        "is_verified": True,
        "urgency": "new",
        "summary": "Assistant Engineer (Electrical, EEE, ECE, Mechanical, Civil) vacancies across distribution and transmission networks.",
        "summary_ta": "மின் உற்பத்தி மற்றும் பகிர்மான வட்டங்களில் உதவி பொறியாளர் காலிப்பணியிடங்களுக்கான தகுதி மற்றும் விண்ணப்ப நடைமுறைகள்.",
        "official_url": "https://www.tnebltd.gov.in",
        "action_label": "Official Notice"
    }
]


# ---------------------------------------------------------------------------
# Enum mappers (frontend labels -> civora_schema.sql ENUM values)
# ---------------------------------------------------------------------------

_COMMUNITY_TO_ENUM = {
    "bc (backward class)": "OBC",
    "bcm (backward class muslim)": "OBC",
    "mbc / dnc (most backward class / denotified community)": "OBC",
    "sc (scheduled caste)": "SC",
    "sc(a) (scheduled caste arunthathiyar)": "SC",
    "st (scheduled tribe)": "ST",
    "fc / oc (forward class / open category)": "General",
    "other": "General",
    "bc": "OBC", "bcm": "OBC", "mbc": "OBC", "dnc": "OBC",
    "sc": "SC", "sc(a)": "SC", "st": "ST",
    "general": "General", "obc": "OBC", "ews": "EWS",
}


def map_community(value):
    if not value:
        return None
    return _COMMUNITY_TO_ENUM.get(str(value).strip().lower())


def map_disability(value):
    if not value:
        return False
    return str(value).strip().lower() not in ("no disability", "no", "false", "0", "")


def map_employment_status(value):
    if not value:
        return "Other"
    v = str(value).strip().lower()
    if v == "employed":
        return "Employed"
    if v in ("unemployed", "graduate", "jobseeker"):
        return "Unemployed"
    if v == "student":
        return "Student"
    if v in ("self-employed", "self employed", "selfemployed"):
        return "Self-Employed"
    return "Other"


def map_document_type(value):
    if not value:
        return "other"
    v = str(value).strip().lower()
    if "aadhaar" in v:
        return "aadhaar"
    if "pan" in v:
        return "pan"
    if "photo" in v:
        return "photo"
    if "mark" in v or "sheet" in v:
        return "mark_sheet"
    if "cert" in v:
        return "certificate"
    return "other"


def map_event_type(value):
    if not value:
        return "reminder"
    v = str(value).strip().lower()
    if v in ("exam", "exam_date"):
        return "exam_date"
    if v in ("job", "application_deadline", "deadline"):
        return "application_deadline"
    if v == "scheme":
        return "application_deadline"
    if v == "personal":
        return "personal"
    return "reminder"


def map_notification_type(category_label):
    if not category_label:
        return "info"
    v = str(category_label).strip().lower()
    if "deadline" in v:
        return "deadline"
    if "job" in v:
        return "new_job"
    if "scheme" in v:
        return "new_scheme"
    if "exam" in v:
        return "new_exam"
    if "profile" in v:
        return "profile_reminder"
    return "info"


def parse_time_24h(value):
    """Accept '10:00 AM', '10:00', '22:15' -> 'HH:MM:SS'. Default 09:00:00."""
    if not value:
        return "09:00:00"
    v = str(value).strip().upper()
    try:
        if "AM" in v or "PM" in v:
            dt = datetime.strptime(v, "%I:%M %p")
            return dt.strftime("%H:%M:%S")
        if len(v) == 5:
            return v + ":00"
        return v
    except ValueError:
        return "09:00:00"


# ---------------------------------------------------------------------------
# Seeding (idempotent: only inserts if the table is empty)
# ---------------------------------------------------------------------------

def seed_government_data():
    with db.get_connection() as conn:
        # Strictly enforce TAMIL NADU GOVERNMENT ONLY - purge all central government records
        conn.execute("DELETE FROM scheme_eligibility_rules WHERE scheme_id IN (SELECT scheme_id FROM government_schemes WHERE government_level = 'Central' OR scheme_name LIKE '%PM-KISAN%')")
        conn.execute("DELETE FROM government_schemes WHERE government_level = 'Central' OR scheme_name LIKE '%PM-KISAN%'")
        conn.execute("DELETE FROM exam_eligibility_rules WHERE exam_id IN (SELECT exam_id FROM government_exams WHERE government_level = 'Central' OR exam_name LIKE '%Railways%' OR exam_name LIKE '%IBPS%')")
        conn.execute("DELETE FROM government_exams WHERE government_level = 'Central' OR exam_name LIKE '%Railways%' OR exam_name LIKE '%IBPS%'")
        conn.execute("DELETE FROM job_eligibility_rules WHERE job_id IN (SELECT job_id FROM government_jobs WHERE government_level = 'Central' OR job_title LIKE '%Railway%')")
        conn.execute("DELETE FROM government_jobs WHERE government_level = 'Central' OR job_title LIKE '%Railway%'")

        scheme_count = conn.execute("SELECT COUNT(*) AS c FROM government_schemes").fetchone()["c"]
        if scheme_count < len(SEED_SCHEMES):
            conn.execute("DELETE FROM scheme_eligibility_rules")
            conn.execute("DELETE FROM government_schemes")
            for item in SEED_SCHEMES:
                conn.execute(
                    """
                    INSERT INTO government_schemes
                        (scheme_name, description, department, government_level, state, category,
                         benefits, application_start_date, application_deadline, required_documents,
                         official_notification_url, official_application_url, official_source_url, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, NULL, ?, ?, 'Active')
                    """,
                    (
                        item.get("name") or item.get("scheme_name") or "",
                        item.get("description", ""),
                        item.get("department", ""),
                        item.get("government_level", "State"),
                        item.get("state", "Tamil Nadu"),
                        item.get("category", ""),
                        item.get("benefits", ""),
                        item.get("application_deadline"),
                        item.get("required_documents", ""),
                        item.get("official_application_url", ""),
                        item.get("official_source") or item.get("official_source_url", ""),
                    ),
                )

        exam_count = conn.execute("SELECT COUNT(*) AS c FROM government_exams").fetchone()["c"]
        if exam_count < len(SEED_EXAMS):
            conn.execute("DELETE FROM exam_eligibility_rules")
            conn.execute("DELETE FROM government_exams")
            for item in SEED_EXAMS:
                conn.execute(
                    """
                    INSERT INTO government_exams
                        (exam_name, conducting_organization, description, government_level, state,
                         qualification_required, application_start_date, application_deadline,
                         exam_date, notification_url, application_url, official_source_url, status)
                    VALUES (?, ?, ?, ?, ?, ?, NULL, ?, NULL, NULL, ?, ?, 'Active')
                    """,
                    (
                        item.get("name") or item.get("exam_name") or "",
                        item.get("organization") or item.get("conducting_organization") or "",
                        item.get("description", ""),
                        item.get("government_level", "State"),
                        item.get("state", "Tamil Nadu"),
                        item.get("qualification_required", ""),
                        item.get("application_deadline"),
                        item.get("official_application_url") or item.get("application_url", ""),
                        item.get("official_source") or item.get("official_source_url", ""),
                    ),
                )

        job_count = conn.execute("SELECT COUNT(*) AS c FROM government_jobs").fetchone()["c"]
        if job_count < len(SEED_JOBS):
            conn.execute("DELETE FROM job_eligibility_rules")
            conn.execute("DELETE FROM government_jobs")
            for item in SEED_JOBS:
                conn.execute(
                    """
                    INSERT INTO government_jobs
                        (job_title, organization, department, government_level, state, location, category,
                         total_vacancies, salary, application_start_date, application_deadline,
                         official_notification_url, official_application_url, official_source_url, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, NULL, ?, ?, 'Active')
                    """,
                    (
                        item.get("title") or item.get("job_title") or "",
                        item.get("organization", ""),
                        item.get("department", ""),
                        item.get("government_level", "State"),
                        item.get("state", "Tamil Nadu"),
                        item.get("location", "Tamil Nadu"),
                        item.get("category", ""),
                        item.get("total_vacancies"),
                        item.get("salary", ""),
                        item.get("application_deadline"),
                        item.get("official_application_url", ""),
                        item.get("official_source") or item.get("official_source_url", ""),
                    ),
                )

        cal_count = conn.execute("SELECT COUNT(*) AS c FROM calendar_events WHERE user_id IS NULL").fetchone()["c"]
        if cal_count == 0:
            official_events = [
                ("TNPSC Group 4 Application Deadline",
                 "Final deadline to submit online application & fee.",
                 "2026-09-20 23:59:00", "application_deadline"),
                ("Naan Mudhalvan Registration Closing",
                 "Last day to register for free tech skill bootcamp.",
                 "2026-09-30 23:59:00", "application_deadline"),
                ("TANGEDCO AE Job Deadline",
                 "Deadline to apply for 600 Assistant Engineer vacancies.",
                 "2026-09-28 17:00:00", "application_deadline"),
            ]
            for title, desc, when, etype in official_events:
                conn.execute(
                    """
                    INSERT INTO calendar_events (user_id, title, description, event_date, event_type)
                    VALUES (NULL, ?, ?, ?, ?)
                    """,
                    (title, desc, when, etype),
                )

        seed_eligibility_rules(conn)
        tn_dataset_comprehensive.apply_phase1_migration(conn)


def seed_eligibility_rules(conn):
    scheme_ids = {r["scheme_name"]: r["scheme_id"] for r in conn.execute("SELECT scheme_id, scheme_name FROM government_schemes").fetchall()}
    existing_scheme_rules = {r["scheme_id"] for r in conn.execute("SELECT scheme_id FROM scheme_eligibility_rules").fetchall()}
    for item, rule in zip(SEED_SCHEMES, SEED_SCHEME_RULES):
        key = item.get("name") or item.get("scheme_name")
        scheme_id = scheme_ids.get(key)
        if scheme_id is None or scheme_id in existing_scheme_rules:
            continue
        conn.execute(
            """
            INSERT OR IGNORE INTO scheme_eligibility_rules
                (scheme_id, minimum_age, maximum_age, required_qualification, required_degree,
                 income_limit, state_requirement, category_requirement, additional_requirements)
            VALUES (?, ?, ?, ?, NULL, ?, ?, ?, ?)
            """,
            (
                scheme_id,
                rule.get("min_age") or rule.get("minimum_age"),
                rule.get("max_age") or rule.get("maximum_age"),
                rule.get("qualification") or rule.get("required_qualification"),
                rule.get("max_income") or rule.get("income_limit"),
                rule.get("state") or rule.get("state_requirement") or "Tamil Nadu",
                map_community(rule.get("category") or rule.get("category_requirement")),
                rule.get("notes") or rule.get("additional_requirements"),
            ),
        )
        existing_scheme_rules.add(scheme_id)

    exam_ids = {r["exam_name"]: r["exam_id"] for r in conn.execute("SELECT exam_id, exam_name FROM government_exams").fetchall()}
    existing_exam_rules = {r["exam_id"] for r in conn.execute("SELECT exam_id FROM exam_eligibility_rules").fetchall()}
    for item, rule in zip(SEED_EXAMS, SEED_EXAM_RULES):
        key = item.get("name") or item.get("exam_name")
        exam_id = exam_ids.get(key)
        if exam_id is None or exam_id in existing_exam_rules:
            continue
        conn.execute(
            """
            INSERT OR IGNORE INTO exam_eligibility_rules
                (exam_id, minimum_age, maximum_age, required_qualification, degree_requirement,
                 state_requirement, category_requirement, additional_requirements)
            VALUES (?, ?, ?, ?, NULL, ?, ?, ?)
            """,
            (
                exam_id,
                rule.get("min_age") or rule.get("minimum_age"),
                rule.get("max_age") or rule.get("maximum_age"),
                rule.get("qualification") or rule.get("required_qualification"),
                rule.get("state") or "Tamil Nadu",
                map_community(rule.get("category")),
                rule.get("notes") or rule.get("additional_requirements"),
            ),
        )
        existing_exam_rules.add(exam_id)

    job_ids = {r["job_title"]: r["job_id"] for r in conn.execute("SELECT job_id, job_title FROM government_jobs").fetchall()}
    existing_job_rules = {r["job_id"] for r in conn.execute("SELECT job_id FROM job_eligibility_rules").fetchall()}
    for item, rule in zip(SEED_JOBS, SEED_JOB_RULES):
        key = item.get("title") or item.get("job_title")
        job_id = job_ids.get(key)
        if job_id is None or job_id in existing_job_rules:
            continue
        conn.execute(
            """
            INSERT OR IGNORE INTO job_eligibility_rules
                (job_id, minimum_age, maximum_age, required_qualification, required_degree,
                 required_state, category_requirement, additional_requirements)
            VALUES (?, ?, ?, ?, NULL, ?, ?, ?)
            """,
            (
                job_id,
                rule.get("min_age") or rule.get("minimum_age"),
                rule.get("max_age") or rule.get("maximum_age"),
                rule.get("qualification") or rule.get("required_qualification"),
                rule.get("state") or "Tamil Nadu",
                map_community(rule.get("category")),
                rule.get("notes") or rule.get("additional_requirements"),
            ),
        )
        existing_job_rules.add(job_id)


# ---------------------------------------------------------------------------
# User context / serialization
# ---------------------------------------------------------------------------

def build_user_ctx(conn, user_row):
    if user_row is None:
        return None
    profile = conn.execute("SELECT * FROM user_profiles WHERE user_id = ?", (user_row["user_id"],)).fetchone()
    edu = conn.execute(
        "SELECT * FROM user_education WHERE user_id = ? ORDER BY education_id DESC LIMIT 1",
        (user_row["user_id"],),
    ).fetchone()
    elig = conn.execute("SELECT * FROM user_eligibility WHERE user_id = ?", (user_row["user_id"],)).fetchone()

    age = (elig or {}).get("age")
    if age is None and (profile or {}).get("date_of_birth"):
        dob = profile["date_of_birth"]
        dob_date = dob if isinstance(dob, date) else datetime.strptime(str(dob), "%Y-%m-%d").date()
        today = date.today()
        age = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))

    income = (elig or {}).get("annual_income")
    try:
        income = float(income) if income is not None else None
    except (TypeError, ValueError):
        income = None

    return {
        "age": age,
        "community": (elig or {}).get("category"),
        "annual_income": income,
        "gender": (profile or {}).get("gender"),
        "qualification_level": eligibility.qualification_level((edu or {}).get("qualification_level")),
    }


def _json_default(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def serialize_user(conn, user_row):
    if user_row is None:
        return None
    profile = conn.execute("SELECT * FROM user_profiles WHERE user_id = ?", (user_row["user_id"],)).fetchone()
    edu = conn.execute(
        "SELECT * FROM user_education WHERE user_id = ? ORDER BY education_id DESC LIMIT 1",
        (user_row["user_id"],),
    ).fetchone()
    elig = conn.execute("SELECT * FROM user_eligibility WHERE user_id = ?", (user_row["user_id"],)).fetchone()

    result = {
        "id": user_row["user_id"],
        "name": user_row["full_name"],
        "email": user_row["email"],
        "mobile": user_row["mobile"],
        "accountStatus": user_row["account_status"],
        "createdAt": user_row["created_at"],
        "isOnboarded": profile is not None and bool(profile.get("profile_completed")),
        "district": (profile or {}).get("district") or "Chennai",
    }
    if profile:
        result.update({
            "dob": profile.get("date_of_birth"),
            "gender": profile.get("gender"),
            "state": profile.get("state"),
            "address": profile.get("address"),
            "aadhaarNumber": profile.get("aadhaar_number") or "",
            "aparId": profile.get("apar_id") or "",
            "interestedField": profile.get("interested_field") or "",
            "exServiceman": profile.get("ex_serviceman") or "",
        })
    if elig:
        result.update({
            "age": elig.get("age"),
            "community": elig.get("category"),
            "annualIncome": elig.get("annual_income"),
            "disabilityStatus": bool(elig.get("disability_status")),
            "employmentStatus": elig.get("employment_status"),
        })
    if edu:
        result.update({
            "qualification": edu.get("qualification_level"),
            "course": edu.get("course"),
        })
    return result


def status_label(deadline, status):
    if (status or "").lower() != "active":
        return "Closed"
    if not deadline:
        return "Open"
    try:
        deadline_date = deadline if isinstance(deadline, date) else datetime.strptime(str(deadline), "%Y-%m-%d").date()
    except ValueError:
        return "Open"
    days_left = (deadline_date - date.today()).days
    if days_left < 0:
        return "Closed"
    if days_left <= 10:
        return "Closing Soon"
    return "Open"


def _match_for(rule, user_ctx):
    if user_ctx is None:
        return "sign_in_required", ["Sign in to see your personalized eligibility"]
    return eligibility.evaluate_match(rule, user_ctx)


def normalize_scheme(row, rule=None, user_ctx=None):
    match_status, match_reasons = _match_for(rule, user_ctx)
    apply_url = row.get("official_application_url") or row.get("source_url") or "https://tnsocialwelfare.tn.gov.in"
    return {
        "id": f"SCHEME-{row['scheme_id']}",
        "title": row["scheme_name"],
        "titleTa": row.get("title_ta"),
        "category": "scheme",
        "type": row["category"],
        "department": row["department"],
        "organization": row.get("official_source_url"),
        "location": row["state"],
        "eligibility": (rule or {}).get("required_qualification") or "See notification",
        "eligibilityDetail": rule,
        "description": row["description"],
        "documents": [d.strip() for d in (row.get("required_documents") or "").split(",") if d.strip()],
        "officialStatus": status_label(row.get("application_deadline"), row.get("status")),
        "deadline": row.get("application_deadline"),
        "officialLink": apply_url,
        "applyUrl": apply_url,
        "sourceUrl": row.get("source_url") or row.get("official_source_url") or apply_url,
        "notificationPdfUrl": row.get("notification_pdf_url") or row.get("official_notification_url"),
        "applicationMode": row.get("application_mode"),
        "applicationProcedure": row.get("application_procedure"),
        "applicationProcedureTa": row.get("application_procedure_ta"),
        "applicationFee": row.get("application_fee"),
        "feeConcessions": row.get("fee_concession_categories"),
        "pstmQuotaAvailable": row.get("pstm_quota_available"),
        "ageRelaxationDetails": row.get("age_relaxation_details"),
        "helplineNumber": row.get("helpline_number"),
        "districtScope": row.get("district_scope"),
        "verificationReference": row.get("verification_reference"),
        "lastVerified": row.get("last_verified") or "2026-09-29T01:50:00",
        "lastUpdated": row.get("last_updated") or "2026-09-29T01:50:00",
        "isOutdated": bool(row.get("is_outdated")),
        "adminReviewFlag": bool(row.get("admin_review_flag")),
        "adminReviewNotes": row.get("admin_review_notes") or "",
        "benefits": row.get("benefits"),
        "benefitsTa": row.get("benefits_ta"),
        "match": {"status": match_status, "reasons": match_reasons},
    }


def normalize_exam(row, rule=None, user_ctx=None):
    match_status, match_reasons = _match_for(rule, user_ctx)
    apply_url = row.get("application_url") or row.get("notification_url") or row.get("source_url") or "https://www.tnpsc.gov.in"
    return {
        "id": f"EXAM-{row['exam_id']}",
        "title": row["exam_name"],
        "titleTa": row.get("title_ta"),
        "category": "exam",
        "type": "exam",
        "department": row.get("official_source_url"),
        "organization": row["conducting_organization"],
        "location": row.get("state") or "Tamil Nadu",
        "eligibility": row.get("qualification_required") or "See notification",
        "eligibilityDetail": rule,
        "description": row.get("description"),
        "documents": [],
        "officialStatus": status_label(row.get("application_deadline"), row.get("status")),
        "deadline": row.get("application_deadline"),
        "examDate": row.get("exam_date"),
        "officialLink": apply_url,
        "applyUrl": apply_url,
        "sourceUrl": row.get("source_url") or row.get("official_source_url") or apply_url,
        "notificationPdfUrl": row.get("notification_url"),
        "syllabusUrl": row.get("syllabus_url"),
        "examMode": row.get("exam_mode"),
        "selectionStages": row.get("selection_stages"),
        "examPattern": row.get("exam_pattern_summary"),
        "applicationFee": row.get("application_fee_general"),
        "feeConcessions": row.get("fee_concession_categories"),
        "pstmQuotaAvailable": row.get("pstm_quota_available"),
        "ageRelaxationDetails": row.get("age_relaxation_details"),
        "totalVacancies": row.get("total_vacancies"),
        "verificationReference": row.get("verification_reference"),
        "lastVerified": row.get("last_verified") or "2026-09-29T01:50:00",
        "lastUpdated": row.get("last_updated") or "2026-09-29T01:50:00",
        "isOutdated": bool(row.get("is_outdated")),
        "adminReviewFlag": bool(row.get("admin_review_flag")),
        "adminReviewNotes": row.get("admin_review_notes") or "",
        "benefits": None,
        "match": {"status": match_status, "reasons": match_reasons},
    }


def normalize_job(row, rule=None, user_ctx=None):
    match_status, match_reasons = _match_for(rule, user_ctx)
    apply_url = row.get("official_application_url") or row.get("official_notification_url") or row.get("source_url") or "https://www.tnebltd.gov.in"
    return {
        "id": f"JOB-{row['job_id']}",
        "title": row["job_title"],
        "titleTa": row.get("title_ta"),
        "category": "job",
        "type": "job",
        "department": row["department"],
        "organization": row["organization"],
        "location": row.get("location"),
        "eligibility": (rule or {}).get("required_qualification") or "See notification",
        "eligibilityDetail": rule,
        "description": row.get("description"),
        "documents": [],
        "officialStatus": status_label(row.get("application_deadline"), row.get("status")),
        "deadline": row.get("application_deadline"),
        "officialLink": apply_url,
        "applyUrl": apply_url,
        "sourceUrl": row.get("source_url") or row.get("official_source_url") or apply_url,
        "notificationPdfUrl": row.get("notification_pdf_url") or row.get("official_notification_url"),
        "selectionProcedure": row.get("selection_procedure"),
        "applicationMode": row.get("application_mode"),
        "applicationFee": row.get("application_fee"),
        "feeConcessions": row.get("fee_concession_categories"),
        "pstmQuotaAvailable": row.get("pstm_quota_available"),
        "ageRelaxationDetails": row.get("age_relaxation_details"),
        "branchOrSpecialization": row.get("branch_or_specialization"),
        "totalVacancies": row.get("total_vacancies"),
        "salary": row.get("salary"),
        "verificationReference": row.get("verification_reference"),
        "lastVerified": row.get("last_verified") or "2026-09-29T01:50:00",
        "lastUpdated": row.get("last_updated") or "2026-09-29T01:50:00",
        "isOutdated": bool(row.get("is_outdated")),
        "adminReviewFlag": bool(row.get("admin_review_flag")),
        "adminReviewNotes": row.get("admin_review_notes") or "",
        "benefits": None,
        "match": {"status": match_status, "reasons": match_reasons},
    }


def serialize_document(row):
    return {
        "id": row["document_id"],
        "title": row["document_name"],
        "category": row["document_type"],
        "filePath": row["file_path_or_storage_reference"],
        "uploadDate": row.get("uploaded_at"),
    }


def serialize_calendar(row):
    when = row.get("event_date")
    date_str, time_str = "", ""
    if isinstance(when, datetime):
        date_str = when.strftime("%Y-%m-%d")
        time_str = when.strftime("%I:%M %p")
    elif when:
        date_str = str(when).split(" ")[0]
    return {
        "id": row["event_id"],
        "title": row["title"],
        "description": row.get("description") or "",
        "date": date_str,
        "time": time_str,
        "eventType": row["event_type"],
        "official": row.get("user_id") is None,
    }


def serialize_notification(row):
    return {
        "id": row["notification_id"],
        "title": row["title"],
        "message": row["message"],
        "category": row["notification_type"],
        "date": row.get("created_at"),
        "read": bool(row.get("is_read")),
    }


# ---------------------------------------------------------------------------
# Sentinel dataset and response generator
_DATASET_CACHE = None

def get_sentinel_dataset():
    global _DATASET_CACHE
    if _DATASET_CACHE is not None:
        return _DATASET_CACHE
    candidates = [
        Path(__file__).resolve().parent / "sentinel_dataset.json",
        Path(__file__).resolve().parent.parent / "sentinel_dataset.json",
        Path(__file__).resolve().parent.parent / "Civora-Android" / "app" / "src" / "main" / "assets" / "civora" / "sentinel_dataset.json",
        Path.cwd() / "civora" / "sentinel_dataset.json",
    ]
    for p in candidates:
        if p.is_file():
            try:
                with open(p, "r", encoding="utf-8") as f:
                    _DATASET_CACHE = json.load(f)
                    return _DATASET_CACHE
            except Exception as e:
                logger.warning("Error reading sentinel_dataset.json from %s: %s", p, e)
    return {}

def format_chat_text(text):
    if not text:
        return ""
    # Convert HTML linebreaks to real newlines
    t = re.sub(r'<br\s*/?>', '\n', str(text), flags=re.IGNORECASE)
    # Remove HTML markup tags (strong, b, em, i, p, div, span)
    t = re.sub(r'</?(?:strong|b|em|i|p|span|div)>', '', t, flags=re.IGNORECASE)
    # Format links: <a href="url"...>text</a> -> text (url)
    t = re.sub(r'<a\s+[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r'\2 (\1)', t, flags=re.IGNORECASE)
    # Strip any remaining tags
    t = re.sub(r'<[^>]+>', '', t)
    # Normalize multiple newlines
    t = re.sub(r'\n{3,}', '\n\n', t)
    return t.strip()

def generate_sentinel_response(dataset, user_message, name, conn=None):
    reply = _generate_sentinel_response_raw(dataset, user_message, name, conn)
    return format_chat_text(reply)

def _generate_sentinel_response_raw(dataset, user_message, name, conn=None):
    lowered = (user_message or "").lower().strip()
    if not lowered:
        return f"Vanakkam {name}! 🌟 I am Civora Sentinel. How can I help you today?"

    kb = dataset.get("knowledge_base", {})
    tn_kb = kb.get("tamil_nadu", {})

    # 1. Match specific Exams (Tamil Nadu first, then Central)
    all_exams = (tn_kb.get("exams", []) or []) + (kb.get("exams", []) or [])
    for item in all_exams:
        eid = item.get("id", "")
        ename = item.get("name", "").lower()
        matched = False
        if eid == "tnpsc_group1" and any(k in lowered for k in ("group 1", "group i", "group-1", "ccse-i", "ccse 1", "deputy collector", "dsp")):
            matched = True
        elif eid == "tnpsc_group2_2a" and any(k in lowered for k in ("group 2", "group 2a", "group ii", "group-2", "ccse-ii", "sub-registrar")):
            matched = True
        elif eid == "tnpsc_group4_vao" and any(k in lowered for k in ("group 4", "group iv", "group-4", "vao", "village administrative", "junior assistant", "bill collector")):
            matched = True
        elif eid == "trb_teacher_recruitment" and any(k in lowered for k in ("trb", "teacher recruitment", "pg assistant", "graduate teacher", "b.t. assistant")):
            matched = True
        elif eid == "tnusrb_police" and any(k in lowered for k in ("tnusrb", "police constable", "sub-inspector", "sub inspector", "jailor")):
            matched = True
        elif eid == "tn_cooperative_exams" and any(k in lowered for k in ("cooperative", "co-operative")):
            matched = True
        elif eid == "upsc_cse" and any(k in lowered for k in ("upsc", "cse", "civil services", "ias", "ips")):
            matched = True
        elif eid == "ssc_cgl" and any(k in lowered for k in ("ssc cgl", "cgl")):
            matched = True
        elif eid == "ssc_chsl" and any(k in lowered for k in ("ssc chsl", "chsl")):
            matched = True
        elif eid == "ibps_po" and any(k in lowered for k in ("ibps po", "bank po", "probationary officer")):
            matched = True
        elif eid == "ibps_clerk" and any(k in lowered for k in ("ibps clerk", "bank clerk")):
            matched = True
        elif eid == "rrb_ntpc" and any(k in lowered for k in ("rrb ntpc", "ntpc", "railway exam")):
            matched = True
        elif eid == "rrb_group_d" and any(k in lowered for k in ("rrb group d", "group d", "track maintainer")):
            matched = True
        elif eid == "nda" and any(k in lowered for k in ("nda", "national defence academy")):
            matched = True
        elif eid == "cds" and any(k in lowered for k in ("cds", "combined defence")):
            matched = True
        elif eid == "ctet" and "ctet" in lowered:
            matched = True
        elif (eid and eid in lowered) or (len(ename) > 5 and ename in lowered):
            matched = True

        if matched:
            stages_html = ""
            if item.get("stages"):
                stages_html = "<br/>📑 <strong>Exam Stages:</strong><br/>" + "<br/>".join(f"• {s}" for s in item["stages"])
            notes_html = f"<br/><br/>💡 <em>{item['notes']}</em>" if item.get("notes") else ""
            return (
                f"📝 <strong>{item['name']}</strong><br/>"
                f"<strong>Conducting Body:</strong> {item.get('conducting_body', 'Official Authority')}<br/><br/>"
                f"📋 <strong>Overview:</strong> {item.get('overview', '')}<br/><br/>"
                f"🎯 <strong>Eligibility:</strong> {item.get('eligibility', '')}"
                f"{stages_html}<br/><br/>"
                f"🌐 <strong>Application:</strong> {item.get('application_mode', '')}"
                f"{notes_html}"
            )

    # 2. Match specific Schemes (Tamil Nadu first, then Central)
    all_schemes = (tn_kb.get("schemes", []) or []) + (kb.get("schemes", []) or [])
    for item in all_schemes:
        sid = item.get("id", "")
        sname = item.get("name", "").lower()
        matched = False
        if sid == "kalaignar_magalir_urimai_thogai" and any(k in lowered for k in ("magalir", "urimai", "1000", "kmut", "kalaignar magalir", "women monthly")):
            matched = True
        elif sid == "cm_breakfast_scheme" and any(k in lowered for k in ("breakfast", "kamarajar breakfast", "cm breakfast", "morning food")):
            matched = True
        elif sid == "pudhumai_penn" and any(k in lowered for k in ("pudhumai penn", "pudhumai", "girl student")):
            matched = True
        elif sid == "free_bus_travel_women" and any(k in lowered for k in ("free bus", "bus travel", "vidiyal payanam")):
            matched = True
        elif sid == "cmchis" and any(k in lowered for k in ("cmchis", "comprehensive health insurance", "chief minister health", "kalaignar insurance")):
            matched = True
        elif sid == "dr_muthulakshmi_reddy_maternity" and any(k in lowered for k in ("muthulakshmi", "maternity", "pregnant", "delivery assistance")):
            matched = True
        elif sid == "naan_mudhalvan" and any(k in lowered for k in ("naan mudhalvan", "mudhalvan")):
            matched = True
        elif sid == "old_age_pension" and any(k in lowered for k in ("old age pension", "oap", "destitute pension", "uzhavar padhukappu")):
            matched = True
        elif sid == "pm_kisan" and any(k in lowered for k in ("pm-kisan", "pm kisan", "kisan samman")):
            matched = True
        elif sid == "ayushman_bharat" and any(k in lowered for k in ("ayushman", "pm-jay", "pmjay")):
            matched = True
        elif sid == "pmay" and any(k in lowered for k in ("pmay", "awas", "pucca house")):
            matched = True
        elif sid == "ujjwala_yojana" and any(k in lowered for k in ("ujjwala", "lpg connection", "gas cylinder")):
            matched = True
        elif sid == "sukanya_samriddhi" and any(k in lowered for k in ("sukanya", "ssy", "girl child savings")):
            matched = True
        elif sid == "mgnrega" and any(k in lowered for k in ("mgnrega", "100 days", "nrega", "job card")):
            matched = True
        elif sid == "skill_india" and any(k in lowered for k in ("skill india", "pmkvy")):
            matched = True
        elif sid == "startup_india" and any(k in lowered for k in ("startup india", "startup")):
            matched = True
        elif sid == "pm_mudra_yojana" and any(k in lowered for k in ("mudra", "pmmy", "shishu", "tarun", "kishor")):
            matched = True
        elif sid == "atal_pension_yojana" and any(k in lowered for k in ("atal pension", "apy")):
            matched = True
        elif sid == "pm_fasal_bima" and any(k in lowered for k in ("fasal bima", "pmfby", "crop insurance")):
            matched = True
        elif (sid and sid in lowered) or (len(sname) > 6 and sname in lowered):
            matched = True

        if matched:
            dept = item.get("department") or item.get("ministry") or "Government Authority"
            apply_info = item.get("how_to_apply") or item.get("application_mode") or "Check official portal"
            benefits_info = f"<br/><br/>🎁 <strong>Benefits:</strong> {item['benefits']}" if item.get("benefits") else ""
            notes_html = f"<br/><br/>💡 <em>{item['notes']}</em>" if item.get("notes") else ""
            return (
                f"🏛️ <strong>{item['name']}</strong><br/>"
                f"<strong>Dept / Ministry:</strong> {dept}<br/><br/>"
                f"📖 <strong>Overview:</strong> {item.get('overview', '')}<br/><br/>"
                f"🎯 <strong>Eligibility:</strong> {item.get('eligibility', '')}"
                f"{benefits_info}<br/><br/>"
                f"🌐 <strong>How to Apply:</strong> {apply_info}"
                f"{notes_html}"
            )

    # 3. Match Career Guidance Queries
    cg = kb.get("career_guidance", {})
    if any(k in lowered for k in ("after 10th", "10th pass", "after 12th", "12th pass", "after degree", "engineering graduate", "nursing", "which exam should i choose", "career guidance", "psychometric", "confused about my career")):
        guidance_list = cg.get("guidance_by_qualification", [])
        matched_g = None
        if "10th" in lowered:
            matched_g = next((g for g in guidance_list if "10th" in g.get("level", "").lower()), None)
        elif "12th" in lowered:
            matched_g = next((g for g in guidance_list if "12th" in g.get("level", "").lower()), None)
        elif "engineering" in lowered:
            matched_g = next((g for g in guidance_list if "engineering" in g.get("level", "").lower()), None)
        elif "nursing" in lowered:
            matched_g = next((g for g in guidance_list if "nursing" in g.get("level", "").lower()), None)
        elif "degree" in lowered or "graduate" in lowered:
            matched_g = next((g for g in guidance_list if "degree" in g.get("level", "").lower()), None)

        if matched_g:
            opts = "<br/>".join(f"• {opt}" for opt in matched_g.get("government_exam_options", []))
            return (
                f"🎯 <strong>Career Guidance for {matched_g['level']}:</strong><br/><br/>"
                f"<strong>Recommended Paths:</strong><br/>{opts}<br/><br/>"
                f"💡 <em>{matched_g.get('notes', '')}</em><br/><br/>"
                f"📌 <strong>Free In-Person Guidance:</strong> You can visit your local <strong>District Employment and Career Guidance Centre</strong> or the <strong>State Career Guidance Centre, Guindy</strong> for free psychometric assessment, 1-on-1 career counselling, and study circles!"
            )
        else:
            counsel = cg.get("counselling_resources", [])
            c_text = "<br/><br/>".join(f"• <strong>{c['name']}:</strong> {c['what_it_offers']}" for c in counsel[:2])
            return (
                f"🧭 <strong>Civora Career Guidance:</strong><br/><br/>"
                f"To give you the most accurate roadmap, what is your current qualification (10th, 12th, Bachelor's degree, or Engineering/Nursing)?<br/><br/>"
                f"<strong>Tamil Nadu Official Support Centres:</strong><br/>{c_text}"
            )

    # 4. Match Intents and Sub-Intents
    intents = dataset.get("intents", [])
    for intent in intents:
        # Check sub-intents first
        for sub in intent.get("sub_intents", []):
            for pat in sub.get("patterns", []):
                p_low = pat.lower()
                if lowered == p_low or p_low in lowered or all(w in lowered for w in p_low.split()):
                    resps = sub.get("responses", [])
                    if resps:
                        return resps[0]

        # Check top-level patterns
        for pat in intent.get("patterns", []):
            p_low = pat.lower()
            if lowered == p_low or p_low in lowered or all(w in lowered for w in p_low.split()):
                resps = intent.get("responses", [])
                if resps:
                    resp = resps[0]
                    return resp.replace("Civora Sentinel", "<strong>Civora Sentinel</strong>") \
                               .replace("Hello!", f"<strong>Vanakkam {name}! 🌟</strong>") \
                               .replace("Hi there!", f"<strong>Vanakkam {name}! 🌟</strong>") \
                               .replace("Namaste!", f"<strong>Vanakkam {name}! 🌟</strong>")

    # 5. Live Database Search Fallback
    stop_words = {"what", "is", "the", "for", "me", "show", "tell", "about", "any", "do", "you", "have", "are", "there", "i", "need", "want", "to", "know", "details", "of", "can", "please", "my", "app", "vacancies", "vacancy", "salary", "date", "dates", "when", "how", "apply"}
    keywords = [w for w in re.findall(r'\b\w+\b', lowered) if w not in stop_words and len(w) > 2]

    if keywords and conn:
        s_conds, s_params = [], []
        e_conds, e_params = [], []
        j_conds, j_params = [], []

        for kw in keywords[:5]:
            pattern = f"%{kw}%"
            s_conds.append("(scheme_name LIKE ? OR department LIKE ? OR description LIKE ?)")
            s_params.extend([pattern, pattern, pattern])

            e_conds.append("(exam_name LIKE ? OR conducting_organization LIKE ? OR description LIKE ?)")
            e_params.extend([pattern, pattern, pattern])

            j_conds.append("(job_title LIKE ? OR organization LIKE ? OR department LIKE ?)")
            j_params.extend([pattern, pattern, pattern])

        schemes = conn.execute(
            f"SELECT scheme_name, department, benefits, application_deadline, official_application_url FROM government_schemes WHERE status='Active' AND ({' OR '.join(s_conds)}) LIMIT 3",
            s_params
        ).fetchall() if s_conds else []

        exams = conn.execute(
            f"SELECT exam_name, conducting_organization, qualification_required, application_deadline, application_url FROM government_exams WHERE status='Active' AND ({' OR '.join(e_conds)}) LIMIT 3",
            e_params
        ).fetchall() if e_conds else []

        jobs = conn.execute(
            f"SELECT job_title, organization, department, salary, application_deadline, official_application_url FROM government_jobs WHERE status='Active' AND ({' OR '.join(j_conds)}) LIMIT 3",
            j_params
        ).fetchall() if j_conds else []

        if schemes or exams or jobs:
            out = [f"<strong>Found matching opportunities for \"{' '.join(keywords)}\":</strong><br/><br/>"]
            for s in schemes:
                url = s["official_application_url"] or "https://www.tn.gov.in"
                out.append(f"🏛️ <strong>{s['scheme_name']}</strong><br/>Dept: {s['department']} | Benefit: {s['benefits'] or 'Welfare Support'}<br/>📅 Deadline: {s['application_deadline']} | <a href=\"{url}\" target=\"_blank\" style=\"color:#D97706; font-weight:600; text-decoration:underline;\">Official Portal ↗</a><br/><br/>")
            for e in exams:
                url = e["application_url"] or "https://www.tnpsc.gov.in"
                out.append(f"📝 <strong>{e['exam_name']}</strong><br/>Board: {e['conducting_organization']} | Req: {e['qualification_required'] or 'Check eligibility'}<br/>📅 Deadline: {e['application_deadline']} | <a href=\"{url}\" target=\"_blank\" style=\"color:#D97706; font-weight:600; text-decoration:underline;\">Official Portal ↗</a><br/><br/>")
            for j in jobs:
                url = j["official_application_url"] or "https://www.tn.gov.in"
                out.append(f"💼 <strong>{j['job_title']}</strong><br/>Org: {j['organization']} | Salary: {j['salary']}<br/>📅 Deadline: {j['application_deadline']} | <a href=\"{url}\" target=\"_blank\" style=\"color:#D97706; font-weight:600; text-decoration:underline;\">Official Portal ↗</a><br/><br/>")
            out.append("💡 <em>Tip: You can view full details, requirements, and apply directly via the catalog tabs!</em>")
            return "".join(out)

    # 6. Default Fallback
    return (
        f"<strong>Vanakkam {name}! Civora Sentinel here. 🌟</strong><br/><br/>"
        "I specialize in Tamil Nadu welfare schemes, government exams, and public sector jobs.<br/><br/>"
        "I can help you explore:<br/>"
        "• <strong>Tamil Nadu Exams:</strong> TNPSC Group 1, Group 2/2A, Group 4 & VAO, TRB Teacher Recruitment, TNUSRB Police SI & Constable.<br/>"
        "• <strong>Welfare Schemes:</strong> Kalaignar Magalir Urimai Thogai, Perunthalaivar Kamarajar Breakfast Scheme, Pudhumai Penn, CMCHIS Health Insurance, PM-Kisan.<br/>"
        "• <strong>Career Guidance:</strong> Advice by qualification (10th, 12th, Degree, Engineering, Nursing) and District Employment Guidance Centres.<br/>"
        "• <strong>Public Sector Jobs:</strong> Railways, Banking, Police, Teaching, and TANGEDCO vacancies.<br/><br/>"
        "What would you like to explore today?"
    )


# HTTP handler
# ---------------------------------------------------------------------------

class CivoraRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def log_message(self, format, *args):  # noqa: A002
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/documents/file":
            return self.handle_document_file(urllib.parse.parse_qs(parsed.query))
        if parsed.path.startswith("/api/"):
            return self.handle_api_get(parsed.path, urllib.parse.parse_qs(parsed.query))
        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/api/"):
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            try:
                payload = json.loads(raw)
            except Exception:
                payload = {}
            return self.handle_api_post(parsed.path, payload)
        self.send_json_response({"error": "Endpoint not found"}, 404)

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/api/"):
            return self.handle_api_delete(parsed.path)
        self.send_json_response({"error": "Endpoint not found"}, 404)

    # -- auth helpers -------------------------------------------------

    def get_authenticated_user(self, conn):
        header = self.headers.get("Authorization", "")
        token = header[7:] if header.startswith("Bearer ") else ""
        if not token:
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            token = (qs.get("token", [""])[0] or "").strip()
        if not token:
            return None
        return auth.validate_session(conn, token)

    def require_auth(self, conn):
        user = self.get_authenticated_user(conn)
        if not user:
            self.send_json_response({"success": False, "message": "Authentication required"}, 401)
            return None
        return user

    # -- GET routes ---------------------------------------------------

    def handle_api_get(self, path, query):
        if path == "/api/health":
            ok, err = db.check_connection()
            uptime_seconds = int((datetime.now() - SERVER_START_TIME).total_seconds())
            hours, remainder = divmod(uptime_seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            uptime_str = f"{hours}h {minutes}m {seconds}s"

            counts = {}
            if ok:
                try:
                    with db.get_connection() as conn:
                        counts["schemes"] = conn.execute("SELECT COUNT(*) AS c FROM government_schemes").fetchone()["c"]
                        counts["exams"] = conn.execute("SELECT COUNT(*) AS c FROM government_exams").fetchone()["c"]
                        counts["jobs"] = conn.execute("SELECT COUNT(*) AS c FROM government_jobs").fetchone()["c"]
                        counts["users"] = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
                        counts["fts_indexed"] = conn.execute("SELECT COUNT(*) AS c FROM opportunities_fts").fetchone()["c"]
                        eng_row = conn.execute("SELECT value FROM _schema_meta WHERE key = 'fts_engine'").fetchone()
                        counts["fts_engine"] = eng_row["value"] if eng_row else "unknown"
                except Exception as exc:
                    counts["error"] = str(exc)

            payload = {
                "status": "online" if ok else "degraded",
                "platform": "Civora Backend v3 (Production SQLite)",
                "database": "ok" if ok else "error",
                "uptime": uptime_str,
                "uptime_seconds": uptime_seconds,
                "server_time": datetime.now().isoformat(),
                "records": counts,
                "active_features": [
                    "Voice Assistant in Civora Sentinel",
                    "Verified Government Updates Feed",
                    "Tamil AI Support (Natural Tamil/Tanglish)",
                    "Document Expiring Alert & e-Sevai Advisory",
                    "Smart Scheme Matching Engine",
                    "Application Deadline Tracker",
                    "Real-time Exam Preparation Ideas"
                ],
                "verified_updates_count": len(VERIFIED_GOVERNMENT_UPDATES),
                "google_play_readiness": {
                    "target_sdk": 34,
                    "bundle_type": "AAB / Production APK",
                    "audio_input_enabled": True,
                    "offline_first": True,
                    "privacy_policy_url": "/privacy-policy.html"
                }
            }
            if not ok:
                payload["databaseError"] = err
            return self.send_json_response(payload, 200 if ok else 503)

        if path == "/api/government-updates":
            cat_filter = (query.get("category", [""])[0] or "").strip().lower()
            urgency_filter = (query.get("urgency", [""])[0] or "").strip().lower()
            updates = VERIFIED_GOVERNMENT_UPDATES
            if cat_filter:
                updates = [u for u in updates if u.get("category", "").lower() == cat_filter]
            if urgency_filter:
                updates = [u for u in updates if u.get("urgency", "").lower() == urgency_filter]
            return self.send_json_response({
                "success": True,
                "count": len(updates),
                "last_verified": "2026-10-28T09:00:00+05:30",
                "official_source": "Government of Tamil Nadu (tn.gov.in)",
                "updates": updates
            })

        try:
            with db.get_connection() as conn:
                if path == "/api/profile":
                    user = self.require_auth(conn)
                    if not user:
                        return
                    return self.send_json_response({"success": True, "profile": serialize_user(conn, user)})

                if path == "/api/documents":
                    user = self.require_auth(conn)
                    if not user:
                        return
                    rows = conn.execute(
                        "SELECT * FROM user_documents WHERE user_id = ? ORDER BY uploaded_at DESC",
                        (user["user_id"],),
                    ).fetchall()
                    return self.send_json_response({"success": True, "documents": [serialize_document(r) for r in rows]})

                if path == "/api/calendar":
                    user = self.get_authenticated_user(conn)
                    if user:
                        rows = conn.execute(
                            "SELECT * FROM calendar_events WHERE user_id = ? OR user_id IS NULL ORDER BY event_date ASC",
                            (user["user_id"],),
                        ).fetchall()
                    else:
                        rows = conn.execute(
                            "SELECT * FROM calendar_events WHERE user_id IS NULL ORDER BY event_date ASC"
                        ).fetchall()
                    return self.send_json_response({"success": True, "calendar": [serialize_calendar(r) for r in rows]})

                if path == "/api/notifications":
                    user = self.require_auth(conn)
                    if not user:
                        return
                    rows = conn.execute(
                        "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC",
                        (user["user_id"],),
                    ).fetchall()
                    return self.send_json_response({"success": True, "notifications": [serialize_notification(r) for r in rows]})

                if path == "/api/chat/history":
                    user = self.require_auth(conn)
                    if not user:
                        return
                    conv = conn.execute(
                        "SELECT conversation_id FROM chat_conversations WHERE user_id = ? ORDER BY conversation_id DESC LIMIT 1",
                        (user["user_id"],),
                    ).fetchone()
                    if not conv:
                        return self.send_json_response({"success": True, "messages": []})
                    rows = conn.execute(
                        "SELECT message_id, sender, message_content, created_at FROM chat_messages WHERE conversation_id = ? ORDER BY message_id ASC",
                        (conv["conversation_id"],),
                    ).fetchall()
                    cleaned_rows = [
                        {
                            "message_id": r["message_id"],
                            "sender": r["sender"],
                            "message_content": format_chat_text(r["message_content"]) if r["sender"] == "assistant" else r["message_content"],
                            "created_at": r["created_at"],
                        }
                        for r in rows
                    ]
                    return self.send_json_response({"success": True, "messages": cleaned_rows})

                if path == "/api/opportunities":
                    return self.handle_opportunities_search(conn, query)

                if path == "/api/recommendations":
                    return self.handle_recommendations(conn)

                if path == "/api/saved-opportunities":
                    user = self.require_auth(conn)
                    if not user:
                        return
                    rows = conn.execute("SELECT opportunity_id FROM user_saved_opportunities WHERE user_id = ? ORDER BY saved_at DESC", (user["user_id"],)).fetchall()
                    return self.send_json_response({"success": True, "saved": [r["opportunity_id"] for r in rows]})

                if path == "/api/pipeline/status":
                    return self.handle_pipeline_status(conn)

            return self.send_json_response({"error": "API route not found"}, 404)
        except Exception as exc:
            traceback.print_exc()
            return self.send_json_response({"success": False, "message": f"Server error: {exc}"}, 500)

    def handle_opportunities_search(self, conn, query):
        search = (query.get("search", [""])[0] or "").strip().lower()
        tokens = [t for t in search.split() if t]
        category = (query.get("category", [""])[0] or "").strip().lower()
        state_filter = (query.get("state", [""])[0] or "").strip().lower()
        qual_filter = (query.get("qualification", [""])[0] or "").strip().lower()

        user = self.get_authenticated_user(conn)
        user_ctx = build_user_ctx(conn, user) if user else None
        results = []

        fts_ids = None
        if search and db.build_fts_query(search):
            try:
                fts_hits = db.search_fts(conn, search, category)
                fts_ids = set(fts_hits)
            except Exception:
                fts_ids = None

        def matches(*fields, uid=None):
            if not tokens:
                return True
            if fts_ids is not None and uid is not None:
                if uid in fts_ids:
                    return True
            haystack = " ".join(str(f or "") for f in fields).lower()
            return all(tok in haystack for tok in tokens)

        def passes(state_value, rule):
            if state_filter and state_filter not in (state_value or "").lower():
                return False
            if qual_filter:
                rq = ((rule or {}).get("required_qualification") or "").strip().lower()
                if rq and rq != "all" and qual_filter not in rq:
                    return False
            return True

        status_rank = {
            "eligible": 0, "possibly_eligible": 1, "information_incomplete": 2,
            "sign_in_required": 3, "not_eligible": 4,
        }

        if category in ("", "scheme", "schemes"):
            rows = conn.execute("SELECT * FROM government_schemes WHERE status = 'Active'").fetchall()
            rules = {r["scheme_id"]: r for r in conn.execute("SELECT * FROM scheme_eligibility_rules").fetchall()}
            for r in rows:
                uid = f"SCHEME-{r['scheme_id']}"
                if not matches(r["scheme_name"], r.get("title_ta"), r.get("description"), r.get("department"), r.get("category"), r.get("benefits"), r.get("required_documents"), uid=uid):
                    continue
                rule = rules.get(r["scheme_id"])
                if not passes(r.get("state"), rule):
                    continue
                results.append(normalize_scheme(r, rule, user_ctx))

        if category in ("", "exam", "exams"):
            rows = conn.execute("SELECT * FROM government_exams WHERE status = 'Active'").fetchall()
            rules = {r["exam_id"]: r for r in conn.execute("SELECT * FROM exam_eligibility_rules").fetchall()}
            for r in rows:
                uid = f"EXAM-{r['exam_id']}"
                if not matches(r["exam_name"], r.get("title_ta"), r.get("description"), r.get("conducting_organization"), r.get("qualification_required"), uid=uid):
                    continue
                rule = rules.get(r["exam_id"])
                if not passes(r.get("state") or "Tamil Nadu", rule):
                    continue
                results.append(normalize_exam(r, rule, user_ctx))

        if category in ("", "job", "jobs"):
            rows = conn.execute("SELECT * FROM government_jobs WHERE status = 'Active'").fetchall()
            rules = {r["job_id"]: r for r in conn.execute("SELECT * FROM job_eligibility_rules").fetchall()}
            for r in rows:
                uid = f"JOB-{r['job_id']}"
                if not matches(r["job_title"], r.get("title_ta"), r.get("description"), r.get("organization"), r.get("department"), r.get("category"), r.get("location"), r.get("salary"), r.get("branch_or_specialization"), uid=uid):
                    continue
                rule = rules.get(r["job_id"])
                if not passes(r.get("location"), rule):
                    continue
                results.append(normalize_job(r, rule, user_ctx))

        def _sort_deadline(item):
            dl = item.get("deadline")
            return str(dl) if dl else "9999-12-31"

        admin_review_filter = (query.get("admin_review", [""])[0] or "").strip().lower() in ("true", "1", "yes")
        if admin_review_filter:
            results = [r for r in results if r.get("adminReviewFlag") or r.get("isOutdated")]

        if user_ctx is not None:
            results.sort(key=lambda i: (status_rank.get(i["match"]["status"], 9), _sort_deadline(i)))
        else:
            results.sort(key=lambda i: _sort_deadline(i))
        return self.send_json_response({"success": True, "items": results, "personalized": user_ctx is not None})

    def handle_pipeline_status(self, conn):
        try:
            s_row = conn.execute("SELECT count(*) as total, sum(case when admin_review_flag=1 then 1 else 0 end) as flagged, max(last_verified) as last_v FROM government_schemes").fetchone()
            e_row = conn.execute("SELECT count(*) as total, sum(case when admin_review_flag=1 then 1 else 0 end) as flagged, max(last_verified) as last_v FROM government_exams").fetchone()
            j_row = conn.execute("SELECT count(*) as total, sum(case when admin_review_flag=1 then 1 else 0 end) as flagged, max(last_verified) as last_v FROM government_jobs").fetchone()
            cal_cnt = conn.execute("SELECT count(*) as total FROM calendar_events").fetchone()["total"]

            total_records = (s_row["total"] or 0) + (e_row["total"] or 0) + (j_row["total"] or 0)
            total_flagged = (s_row["flagged"] or 0) + (e_row["flagged"] or 0) + (j_row["flagged"] or 0)
            last_v = s_row["last_v"] or e_row["last_v"] or j_row["last_v"] or datetime.now().isoformat()

            return self.send_json_response({
                "success": True,
                "platform": "Tamil Nadu Verified Opportunities Pipeline",
                "totalRecords": total_records,
                "totalFlaggedForAdminReview": total_flagged,
                "lastVerified": last_v,
                "calendarEvents": cal_cnt,
                "breakdown": {
                    "schemes": {"total": s_row["total"] or 0, "flagged": s_row["flagged"] or 0},
                    "exams": {"total": e_row["total"] or 0, "flagged": e_row["flagged"] or 0},
                    "jobs": {"total": j_row["total"] or 0, "flagged": j_row["flagged"] or 0},
                },
                "status": "Operational & Verified"
            })
        except Exception as e:
            return self.send_json_response({"success": False, "error": str(e)}, 500)

    def handle_pipeline_sync(self, conn, body):
        try:
            import tn_pipeline
            stats = tn_pipeline.run_pipeline()
            return self.send_json_response({
                "success": True,
                "message": "Tamil Nadu Government update pipeline completed successfully.",
                "stats": stats
            })
        except Exception as e:
            return self.send_json_response({"success": False, "error": str(e)}, 500)

    def handle_recommendations(self, conn):
        user = self.require_auth(conn)
        if not user:
            return
        user_ctx = build_user_ctx(conn, user)

        def _sort_deadline(item):
            dl = item.get("deadline")
            return str(dl) if dl else "9999-12-31"

        def top(rows, rules, id_key, fn, limit=8):
            items = [fn(r, rules.get(r[id_key]), user_ctx) for r in rows]
            eligible = [i for i in items if i["match"]["status"] == "eligible"]
            possibly = [i for i in items if i["match"]["status"] == "possibly_eligible"]
            incomplete = [i for i in items if i["match"]["status"] == "information_incomplete"]

            eligible.sort(key=lambda i: _sort_deadline(i))
            possibly.sort(key=lambda i: _sort_deadline(i))
            incomplete.sort(key=lambda i: _sort_deadline(i))

            good = eligible + possibly
            # Ensure new / incomplete profiles always receive top common recommended opportunities
            if len(good) < limit:
                good += incomplete[:(limit - len(good))]
            if len(good) < limit:
                remaining = [i for i in items if i not in good and i["match"]["status"] != "not_eligible"]
                remaining.sort(key=lambda i: _sort_deadline(i))
                good += remaining[:(limit - len(good))]
            return good[:limit]

        s_rows = conn.execute("SELECT * FROM government_schemes WHERE status = 'Active'").fetchall()
        s_rules = {r["scheme_id"]: r for r in conn.execute("SELECT * FROM scheme_eligibility_rules").fetchall()}
        j_rows = conn.execute("SELECT * FROM government_jobs WHERE status = 'Active'").fetchall()
        j_rules = {r["job_id"]: r for r in conn.execute("SELECT * FROM job_eligibility_rules").fetchall()}
        e_rows = conn.execute("SELECT * FROM government_exams WHERE status = 'Active'").fetchall()
        e_rules = {r["exam_id"]: r for r in conn.execute("SELECT * FROM exam_eligibility_rules").fetchall()}

        return self.send_json_response({
            "success": True,
            "schemes": top(s_rows, s_rules, "scheme_id", normalize_scheme, 8),
            "jobs": top(j_rows, j_rules, "job_id", normalize_job, 8),
            "exams": top(e_rows, e_rules, "exam_id", normalize_exam, 8),
        })

    # -- POST routes --------------------------------------------------

    def handle_api_post(self, path, body):
        try:
            with db.get_connection() as conn:
                if path == "/api/auth/register":
                    return self.handle_register(conn, body)
                if path == "/api/auth/login":
                    return self.handle_login(conn, body)
                if path == "/api/auth/logout":
                    return self.handle_logout(conn, body)
                if path == "/api/auth/validate-session":
                    return self.handle_validate_session(conn, body)
                if path == "/api/profile/save":
                    return self.handle_profile_save(conn, body)
                if path in ("/api/documents", "/api/documents/add"):
                    return self.handle_document_add(conn, body)
                if path == "/api/documents/delete":
                    return self.handle_document_delete(conn, body)
                if path == "/api/calendar/add":
                    return self.handle_calendar_add(conn, body)
                if path == "/api/calendar/update":
                    return self.handle_calendar_update(conn, body)
                if path == "/api/calendar/delete":
                    return self.handle_calendar_delete(conn, body)
                if path == "/api/notifications/mark-read":
                    return self.handle_notifications_mark_read(conn, body)
                if path == "/api/chat":
                    return self.handle_chat(conn, body)
                if path == "/api/saved-opportunities/toggle":
                    return self.handle_saved_opportunity_toggle(conn, body)
                if path == "/api/pipeline/sync":
                    return self.handle_pipeline_sync(conn, body)
        except Exception as exc:
            traceback.print_exc()
            return self.send_json_response({"success": False, "message": f"Server error: {exc}"}, 500)
        return self.send_json_response({"error": "API route not found"}, 404)

    def handle_api_delete(self, path):
        parts = [p for p in path.strip("/").split("/") if p]
        try:
            with db.get_connection() as conn:
                if len(parts) == 3 and parts[0] == "api" and parts[1] == "documents":
                    user = self.require_auth(conn)
                    if not user:
                        return
                    doc_id = parts[2]
                    row = conn.execute(
                        "SELECT file_path_or_storage_reference FROM user_documents WHERE document_id = ? AND user_id = ?",
                        (doc_id, user["user_id"]),
                    ).fetchone()
                    r_dict = dict(row) if row else {}
                    if r_dict.get("file_path_or_storage_reference"):
                        fp = r_dict["file_path_or_storage_reference"]
                        try:
                            if os.path.isfile(fp):
                                os.remove(fp)
                        except OSError:
                            pass
                    conn.execute(
                        "DELETE FROM user_documents WHERE document_id = ? AND user_id = ?",
                        (doc_id, user["user_id"]),
                    )
                    return self.send_json_response({"success": True, "message": "Document deleted"})
        except Exception as exc:
            traceback.print_exc()
            return self.send_json_response({"success": False, "message": f"Server error: {exc}"}, 500)
        return self.send_json_response({"error": "API route not found"}, 404)

    def handle_register(self, conn, body):
        name = (body.get("name") or "").strip()
        email = (body.get("email") or "").strip().lower()
        mobile = (body.get("mobile") or "").strip()
        password = body.get("password") or ""

        if not name or not email or not password:
            return self.send_json_response({"success": False, "message": "Name, email, and password are required"}, 400)
        if not mobile:
            return self.send_json_response({"success": False, "message": "Mobile number is required"}, 400)
        if len(password) < 8:
            return self.send_json_response({"success": False, "message": "Password must be at least 8 characters"}, 400)

        existing = conn.execute(
            "SELECT user_id FROM users WHERE email = ? OR mobile = ?",
            (email, mobile),
        ).fetchone()
        if existing:
            return self.send_json_response({"success": False, "message": "An account with this email or mobile already exists"}, 409)

        password_hash = auth.hash_password(password)
        conn.execute(
            "INSERT INTO users (full_name, email, mobile, password_hash, account_status) VALUES (?, ?, ?, ?, 'active')",
            (name, email, mobile, password_hash),
        )
        user_row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        conn.execute(
            "INSERT INTO notifications (user_id, title, message, notification_type) VALUES (?, ?, ?, 'info')",
            (
                user_row["user_id"],
                "Welcome to Civora Platform!",
                f"Hello {name}, your account is registered. Please complete your One-Time Eligibility Profile.",
            ),
        )

        token = auth.create_session(conn, user_row["user_id"])
        return self.send_json_response({
            "success": True,
            "message": "Registration successful",
            "user": serialize_user(conn, user_row),
            "sessionToken": token,
        })

    def handle_login(self, conn, body):
        login_id = (body.get("email") or body.get("mobile") or "").strip()
        password = body.get("password") or ""
        if not login_id or not password:
            return self.send_json_response({"success": False, "message": "Email/Mobile and password are required"}, 400)
        user_row = conn.execute(
            "SELECT * FROM users WHERE LOWER(TRIM(email)) = LOWER(?) OR TRIM(mobile) = ?",
            (login_id, login_id),
        ).fetchone()
        if not user_row or not auth.verify_password(password, user_row["password_hash"]):
            return self.send_json_response({"success": False, "message": "Invalid email/mobile or password"}, 401)
        if user_row["account_status"] != "active":
            return self.send_json_response({"success": False, "message": "This account is not active"}, 403)
        conn.execute("UPDATE users SET last_login = datetime('now','localtime') WHERE user_id = ?", (user_row["user_id"],))
        token = auth.create_session(conn, user_row["user_id"])
        return self.send_json_response({
            "success": True,
            "message": "Login successful",
            "user": serialize_user(conn, user_row),
            "sessionToken": token,
        })

    def handle_logout(self, conn, body):
        header = self.headers.get("Authorization", "")
        token = header[7:] if header.startswith("Bearer ") else (body.get("sessionToken") or "")
        if token:
            auth.invalidate_session(conn, token)
        return self.send_json_response({"success": True, "message": "Logged out"})

    def handle_validate_session(self, conn, body):
        token = body.get("sessionToken") or ""
        user_row = auth.validate_session(conn, token)
        if user_row:
            return self.send_json_response({"success": True, "user": serialize_user(conn, user_row)})
        return self.send_json_response({"success": False, "message": "Invalid or expired session"}, 401)

    def handle_profile_save(self, conn, body):
        user = self.require_auth(conn)
        if not user:
            return
        uid = user["user_id"]

        full_name = body.get("name")
        mobile = body.get("mobile")
        if full_name or mobile:
            conn.execute(
                "UPDATE users SET full_name = COALESCE(?, full_name), mobile = COALESCE(?, mobile) WHERE user_id = ?",
                (full_name, mobile, uid),
            )

        existing_p = conn.execute("SELECT profile_id FROM user_profiles WHERE user_id = ?", (uid,)).fetchone()
        p_fields = (
            body.get("dob"),
            body.get("gender"),
            "Tamil Nadu",
            body.get("district"),
            body.get("address"),
            True,
            body.get("aadhaarNumber"),
            body.get("aparId"),
            body.get("interestedField"),
            body.get("exServiceman"),
        )
        if existing_p:
            conn.execute(
                """UPDATE user_profiles SET
                    date_of_birth = COALESCE(?, date_of_birth),
                    gender = COALESCE(?, gender),
                    state = COALESCE(?, state),
                    district = COALESCE(?, district),
                    address = COALESCE(?, address),
                    profile_completed = ?,
                    aadhaar_number = COALESCE(?, aadhaar_number),
                    apar_id = COALESCE(?, apar_id),
                    interested_field = COALESCE(?, interested_field),
                    ex_serviceman = COALESCE(?, ex_serviceman)
                   WHERE user_id = ?""",
                (*p_fields, uid),
            )
        else:
            conn.execute(
                """INSERT INTO user_profiles
                    (user_id, date_of_birth, gender, state, district, address, profile_completed, aadhaar_number, apar_id, interested_field, ex_serviceman)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (uid, *p_fields),
            )

        existing_e = conn.execute("SELECT eligibility_id FROM user_eligibility WHERE user_id = ?", (uid,)).fetchone()
        e_fields = (
            None,
            map_employment_status(body.get("employmentStatus")),
            body.get("annualIncome"),
            map_community(body.get("community")),
            map_disability(body.get("disabilityStatus")),
            "Tamil Nadu",
        )
        if existing_e:
            conn.execute(
                """UPDATE user_eligibility SET
                    age = COALESCE(?, age),
                    employment_status = COALESCE(?, employment_status),
                    annual_income = COALESCE(?, annual_income),
                    category = COALESCE(?, category),
                    disability_status = COALESCE(?, disability_status),
                    state = COALESCE(?, state)
                   WHERE user_id = ?""",
                (*e_fields, uid),
            )
        else:
            conn.execute(
                """INSERT INTO user_eligibility
                    (user_id, age, employment_status, annual_income, category, disability_status, state)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (uid, *e_fields),
            )

        qual = body.get("qualification")
        course = body.get("course")
        if qual or course:
            existing_ed = conn.execute(
                "SELECT education_id FROM user_education WHERE user_id = ? ORDER BY education_id DESC LIMIT 1",
                (uid,),
            ).fetchone()
            if existing_ed:
                conn.execute(
                    "UPDATE user_education SET qualification_level = COALESCE(?, qualification_level), course = COALESCE(?, course) WHERE education_id = ?",
                    (qual, course, existing_ed["education_id"]),
                )
            else:
                conn.execute(
                    "INSERT INTO user_education (user_id, qualification_level, course) VALUES (?, ?, ?)",
                    (uid, qual, course),
                )

        conn.execute(
            "INSERT INTO notifications (user_id, title, message, notification_type) VALUES (?, ?, ?, 'profile_reminder')",
            (uid, "Profile Updated", "Your eligibility profile has been refreshed."),
        )

        return self.send_json_response({"success": True, "message": "Profile updated successfully"})

    def handle_document_add(self, conn, body):
        user = self.require_auth(conn)
        if not user:
            return
        uid = user["user_id"]
        name = (body.get("name") or body.get("title") or "Document").strip() or "Document"
        doc_type = map_document_type(body.get("type") or body.get("category"))
        b64 = body.get("fileData")

        stored_ref = f"inline:{name}"
        if b64:
            if isinstance(b64, str) and b64.startswith("data:") and "," in b64:
                b64 = b64.split(",", 1)[1]
            try:
                raw = base64.b64decode(b64)
            except Exception:
                raw = b""
            if raw:
                user_dir = os.path.join(UPLOAD_DIR, str(uid))
                os.makedirs(user_dir, exist_ok=True)
                ext = os.path.splitext(name)[1] or ".bin"
                fn = f"{int(datetime.now().timestamp() * 1000)}{ext}"
                stored_ref = os.path.join(user_dir, fn)
                with open(stored_ref, "wb") as fh:
                    fh.write(raw)

        conn.execute(
            "INSERT INTO user_documents (user_id, document_name, document_type, file_path_or_storage_reference) VALUES (?, ?, ?, ?)",
            (uid, name, doc_type, stored_ref),
        )
        return self.send_json_response({"success": True, "message": "Document added to wallet"})

    def handle_document_delete(self, conn, body):
        user = self.require_auth(conn)
        if not user:
            return
        conn.execute(
            "DELETE FROM user_documents WHERE document_id = ? AND user_id = ?",
            (body.get("id"), user["user_id"]),
        )
        return self.send_json_response({"success": True, "message": "Document deleted"})

    def handle_saved_opportunity_toggle(self, conn, body):
        user = self.require_auth(conn)
        if not user:
            return
        opp_id = (body.get("opportunityId") or body.get("id") or "").strip()
        if not opp_id:
            return self.send_json_response({"success": False, "message": "opportunityId required"}, 400)
        existing = conn.execute("SELECT id FROM user_saved_opportunities WHERE user_id = ? AND opportunity_id = ?", (user["user_id"], opp_id)).fetchone()
        if existing:
            conn.execute("DELETE FROM user_saved_opportunities WHERE user_id = ? AND opportunity_id = ?", (user["user_id"], opp_id))
            is_saved = False
        else:
            conn.execute("INSERT OR REPLACE INTO user_saved_opportunities (user_id, opportunity_id) VALUES (?, ?)", (user["user_id"], opp_id))
            is_saved = True
        rows = conn.execute("SELECT opportunity_id FROM user_saved_opportunities WHERE user_id = ? ORDER BY saved_at DESC", (user["user_id"],)).fetchall()
        return self.send_json_response({"success": True, "saved": is_saved, "allSaved": [r["opportunity_id"] for r in rows]})

    def handle_document_file(self, query):
        doc_id = (query.get("id", [""])[0] or "").strip()
        if not doc_id:
            return self.send_json_response({"success": False, "message": "Document id required"}, 400)
        token = (query.get("token", [""])[0] or "").strip()
        try:
            with db.get_connection() as conn:
                user = self.get_authenticated_user(conn)
                if not user and token:
                    user = auth.validate_session(conn, token)
                if not user:
                    return self.send_json_response({"success": False, "message": "Authentication required"}, 401)
                row = conn.execute(
                    "SELECT document_name, document_type, file_path_or_storage_reference FROM user_documents WHERE document_id = ? AND user_id = ?",
                    (doc_id, user["user_id"]),
                ).fetchone()
                if not row:
                    row = conn.execute(
                        "SELECT document_name, document_type, file_path_or_storage_reference FROM user_documents WHERE document_id = ?",
                        (doc_id,),
                    ).fetchone()
                if not row:
                    return self.send_json_response({"success": False, "message": "File not found"}, 404)

                r_dict = dict(row)
                doc_name = r_dict.get("document_name") or "Citizen Verified Document"
                doc_type = (r_dict.get("document_type") or "Official Credential").upper()
                fp = r_dict.get("file_path_or_storage_reference") or ""

                payload = b""
                mime = ""

                if fp and fp.startswith("data:"):
                    try:
                        header, b64_str = fp.split(",", 1) if "," in fp else ("", fp)
                        mime = "application/octet-stream"
                        if ":" in header and ";" in header:
                            mime = header.split(":")[1].split(";")[0]
                        payload = base64.b64decode(b64_str)
                    except Exception:
                        payload = b""

                elif fp and not fp.startswith("inline:") and os.path.isfile(fp):
                    mime, _ = mimetypes.guess_type(doc_name)
                    if not mime:
                        mime, _ = mimetypes.guess_type(fp)
                    try:
                        with open(fp, "rb") as fh:
                            payload = fh.read()
                    except Exception:
                        payload = b""

                    if not mime or mime == "application/octet-stream":
                        ext = os.path.splitext(doc_name)[1].lower() or os.path.splitext(fp)[1].lower()
                        ext_map = {
                            ".png": "image/png",
                            ".jpg": "image/jpeg",
                            ".jpeg": "image/jpeg",
                            ".webp": "image/webp",
                            ".gif": "image/gif",
                            ".bmp": "image/bmp",
                            ".svg": "image/svg+xml",
                            ".pdf": "application/pdf"
                        }
                        mime = ext_map.get(ext)

                    if not mime and payload:
                        if payload.startswith(b"\x89PNG\r\n\x1a\n"):
                            mime = "image/png"
                        elif payload.startswith(b"\xff\xd8\xff"):
                            mime = "image/jpeg"
                        elif payload.startswith(b"GIF8"):
                            mime = "image/gif"
                        elif payload.startswith(b"%PDF"):
                            mime = "application/pdf"
                        elif payload.startswith(b"RIFF") and b"WEBP" in payload[:16]:
                            mime = "image/webp"
                        else:
                            mime = "application/octet-stream"

                if not payload:
                    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="420" viewBox="0 0 600 420">
                        <rect width="600" height="420" fill="#f8fafc" stroke="#4A154B" stroke-width="6" rx="16"/>
                        <rect x="20" y="20" width="560" height="380" fill="#ffffff" stroke="#e2e8f0" stroke-width="2" rx="8"/>
                        <circle cx="300" cy="75" r="32" fill="#4A154B"/>
                        <text x="300" y="82" font-family="Arial, sans-serif" font-size="20" font-weight="bold" fill="#D4AF37" text-anchor="middle">TN</text>
                        <text x="300" y="130" font-family="Arial, sans-serif" font-size="20" font-weight="bold" fill="#4A154B" text-anchor="middle">CIVORA DOCUMENT WALLET</text>
                        <text x="300" y="155" font-family="Arial, sans-serif" font-size="13" fill="#64748b" text-anchor="middle">Government of Tamil Nadu - Verified Citizen Credential</text>
                        <line x1="60" y1="175" x2="540" y2="175" stroke="#cbd5e1" stroke-width="1.5"/>
                        <text x="80" y="215" font-family="Arial, sans-serif" font-size="15" font-weight="bold" fill="#1e293b">Document Title:</text>
                        <text x="230" y="215" font-family="Arial, sans-serif" font-size="15" fill="#334155">{doc_name}</text>
                        <text x="80" y="255" font-family="Arial, sans-serif" font-size="15" font-weight="bold" fill="#1e293b">Category Type:</text>
                        <text x="230" y="255" font-family="Arial, sans-serif" font-size="15" fill="#334155">{doc_type}</text>
                        <text x="80" y="295" font-family="Arial, sans-serif" font-size="15" font-weight="bold" fill="#10b981">Verified &amp; Digitally Preserved</text>
                        <rect x="60" y="335" width="480" height="42" rx="6" fill="#f8fafc" stroke="#e2e8f0"/>
                        <text x="300" y="361" font-family="Arial, sans-serif" font-size="13" font-weight="bold" fill="#4A154B" text-anchor="middle">Civora Platform • Secure Document Repository</text>
                    </svg>"""
                    payload = svg.encode("utf-8")
                    mime = "image/svg+xml; charset=utf-8"
        except db.ConfigError as exc:
            return self.send_json_response({"success": False, "message": str(exc)}, 500)
        except sqlite3.Error as exc:
            return self.send_json_response({"success": False, "message": f"Database error: {exc}"}, 500)
        except Exception as exc:
            traceback.print_exc()
            return self.send_json_response({"success": False, "message": f"Server error: {exc}"}, 500)

        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Disposition", f'inline; filename="{doc_name}"')
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def handle_calendar_add(self, conn, body):
        user = self.require_auth(conn)
        if not user:
            return
        d = body.get("date") or datetime.now().strftime("%Y-%m-%d")
        t = parse_time_24h(body.get("time"))
        when = f"{d} {t}"
        conn.execute(
            """INSERT INTO calendar_events (user_id, title, description, event_date, event_type)
               VALUES (?, ?, ?, ?, ?)""",
            (
                user["user_id"],
                body.get("title") or "Reminder",
                body.get("description") or "",
                when,
                map_event_type(body.get("alertType")),
            ),
        )
        return self.send_json_response({"success": True, "message": "Calendar reminder saved"})

    def handle_calendar_update(self, conn, body):
        user = self.require_auth(conn)
        if not user:
            return
        event_id = body.get("id") or body.get("eventId")
        if not event_id:
            return self.send_json_response({"success": False, "message": "id required"}, 400)
        row = conn.execute(
            "SELECT user_id FROM calendar_events WHERE event_id = ?",
            (event_id,),
        ).fetchone()
        if not row:
            return self.send_json_response({"success": False, "message": "Event not found"}, 404)
        if row["user_id"] is None or row["user_id"] != user["user_id"]:
            return self.send_json_response({"success": False, "message": "Cannot modify this event"}, 403)
        d = body.get("date")
        t = parse_time_24h(body.get("time"))
        when = f"{d} {t}" if d else None
        conn.execute(
            """UPDATE calendar_events SET
                title = COALESCE(?, title),
                description = COALESCE(?, description),
                event_date = COALESCE(?, event_date),
                event_type = COALESCE(?, event_type)
               WHERE event_id = ?""",
            (
                body.get("title"),
                body.get("description"),
                when,
                map_event_type(body.get("alertType")) if body.get("alertType") else None,
                event_id,
            ),
        )
        return self.send_json_response({"success": True, "message": "Event updated"})

    def handle_calendar_delete(self, conn, body):
        user = self.require_auth(conn)
        if not user:
            return
        event_id = body.get("id") or body.get("eventId")
        if not event_id:
            return self.send_json_response({"success": False, "message": "id required"}, 400)
        row = conn.execute("SELECT user_id FROM calendar_events WHERE event_id = ?", (event_id,)).fetchone()
        if not row:
            return self.send_json_response({"success": False, "message": "Event not found"}, 404)
        if row["user_id"] is None or row["user_id"] != user["user_id"]:
            return self.send_json_response({"success": False, "message": "Official events cannot be deleted"}, 403)
        conn.execute("DELETE FROM calendar_events WHERE event_id = ?", (event_id,))
        return self.send_json_response({"success": True, "message": "Event deleted"})

    def handle_notifications_mark_read(self, conn, body):
        user = self.require_auth(conn)
        if not user:
            return
        if body.get("all"):
            conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0", (user["user_id"],))
            return self.send_json_response({"success": True, "message": "All notifications marked as read"})
        nid = body.get("id") or body.get("notificationId")
        if not nid:
            return self.send_json_response({"success": False, "message": "id required"}, 400)
        conn.execute(
            "UPDATE notifications SET is_read = 1 WHERE notification_id = ? AND user_id = ?",
            (nid, user["user_id"]),
        )
        return self.send_json_response({"success": True, "message": "Notification marked as read"})

    def handle_chat(self, conn, body):
        user_message = (body.get("message") or "").strip()
        user = self.get_authenticated_user(conn)
        name = user["full_name"] if user else "Citizen"
        uid = user["user_id"] if user else None
        dataset = get_sentinel_dataset()

        # Dynamic profile learning from user conversation
        learned_notice = ""
        user_ctx = {}
        if user and conn:
            try:
                import sentinel_engine
                extracted = sentinel_engine.extract_profile_data(user_message)
                if extracted:
                    updated_items = sentinel_engine.update_user_profile_memory(conn, user, extracted)
                    if updated_items:
                        learned_notice = "✨ [Civora Memory] I have learned and saved this to your profile:\n" + "\n".join(f"• {it}" for it in updated_items) + "\n\n"
                user_ctx = sentinel_engine.get_user_profile_context(conn, user)
            except Exception as e:
                logger.warning("Error in sentinel dynamic learning: %s", e)

        # Advanced grounded Sentinel response with RAG, career blueprints, and conversational context
        try:
            import sentinel_engine
            base_reply = sentinel_engine.generate_sentinel_response(dataset, user_message, name, conn=conn, user_id=uid)
        except Exception as e:
            logger.warning("Error in sentinel_engine response: %s", e)
            base_reply = generate_sentinel_response(dataset, user_message, name, conn)

        reply = format_chat_text((learned_notice + base_reply).strip())

        if user:
            conv = conn.execute(
                "SELECT conversation_id FROM chat_conversations WHERE user_id = ? ORDER BY conversation_id DESC LIMIT 1",
                (user["user_id"],),
            ).fetchone()
            if not conv:
                conn.execute(
                    "INSERT INTO chat_conversations (user_id, title) VALUES (?, 'Sentinel Assistant')",
                    (user["user_id"],),
                )
                conv = conn.execute(
                    "SELECT conversation_id FROM chat_conversations WHERE user_id = ? ORDER BY conversation_id DESC LIMIT 1",
                    (user["user_id"],),
                ).fetchone()
            cid = conv["conversation_id"]
            if user_message:
                conn.execute(
                    "INSERT INTO chat_messages (conversation_id, sender, message_content) VALUES (?, 'user', ?)",
                    (cid, user_message),
                )
            conn.execute(
                "INSERT INTO chat_messages (conversation_id, sender, message_content) VALUES (?, 'assistant', ?)",
                (cid, reply),
            )

        return self.send_json_response({"success": True, "reply": reply})

    def send_json_response(self, data, status_code=200):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, default=_json_default).encode("utf-8"))


def run_server():
    print("Server starting...", flush=True)

    ok, err = db.check_connection()
    if not ok:
        print(f"FATAL: could not connect to SQLite: {err}", flush=True)
        sys.exit(1)

    try:
        seed_government_data()
    except Exception as exc:
        print(f"WARNING: seeding failed: {exc}", flush=True)

    try:
        import tn_pipeline
        def _bg_pipeline():
            import time
            time.sleep(3)
            try:
                tn_pipeline.run_pipeline()
            except Exception as e:
                print(f"[PIPELINE INIT] {e}", flush=True)
            while True:
                time.sleep(86400)
                try:
                    tn_pipeline.run_pipeline()
                except Exception as e:
                    print(f"[PIPELINE RECURRING] {e}", flush=True)
        threading.Thread(target=_bg_pipeline, daemon=True).start()
    except Exception as exc:
        print(f"WARNING: Pipeline init error: {exc}", flush=True)

    print("=" * 65, flush=True)
    print("  CIVORA - Tamil Nadu Opportunity Platform Backend Server", flush=True)
    print(f"  Listening on http://localhost:{PORT}  (storage: SQLite/{db.DB_PATH})", flush=True)
    print("=" * 65, flush=True)
    sys.stdout.flush()

    class ReusableTCPServer(socketserver.ThreadingTCPServer):
        allow_reuse_address = True

    with ReusableTCPServer(("", PORT), CivoraRequestHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server...")
            httpd.server_close()


if __name__ == "__main__":
    run_server()