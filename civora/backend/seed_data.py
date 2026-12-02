"""
CIVORA - Tamil Nadu Government Opportunity Discovery Platform
Authoritative Static Seed Dataset (Strictly Tamil Nadu Government).
Enriched and source-verified from official state portals.
Exhaustive catalog of 58 Schemes, 36 Exams, 38 Jobs (132 Total Opportunities).
"""

from tn_dataset_full import FULL_SCHEMES, FULL_EXAMS, FULL_JOBS

SEED_SCHEMES = []
SEED_SCHEME_RULES = []

for s in FULL_SCHEMES:
    SEED_SCHEMES.append({
        "name": s["title"],
        "scheme_name": s["title"],
        "description": s["description"],
        "department": s["department"],
        "government_level": "State",
        "state": "Tamil Nadu",
        "category": s["category"],
        "benefits": s["benefits"],
        "application_deadline": s["deadline"],
        "required_documents": s.get("documents", ""),
        "official_application_url": s["apply_url"],
        "official_source": s["source_url"],
        "official_source_url": s["source_url"],
        "source_url": s["source_url"],
    })
    SEED_SCHEME_RULES.append({
        "min_age": s.get("min_age", 18),
        "minimum_age": s.get("min_age", 18),
        "max_age": s.get("max_age", 100),
        "maximum_age": s.get("max_age", 100),
        "category": s.get("community", "All"),
        "category_requirement": s.get("community", "All"),
        "max_income": s.get("max_income", 9999999.0),
        "income_limit": s.get("max_income", 9999999.0),
        "qualification": s.get("qual", "Residents of Tamil Nadu"),
        "required_qualification": s.get("qual", "Residents of Tamil Nadu"),
        "state": "Tamil Nadu",
        "state_requirement": "Tamil Nadu",
        "gender": s.get("gender", "All"),
        "notes": s.get("additional_criteria", "Tamil Nadu Nativity"),
        "additional_requirements": s.get("additional_criteria", "Tamil Nadu Nativity"),
    })

SEED_EXAMS = []
SEED_EXAM_RULES = []

for e in FULL_EXAMS:
    SEED_EXAMS.append({
        "name": e["title"],
        "exam_name": e["title"],
        "organization": e["organization"],
        "conducting_organization": e["organization"],
        "description": e["description"],
        "government_level": "State",
        "state": "Tamil Nadu",
        "qualification_required": e["qualification"],
        "application_deadline": e["deadline"],
        "exam_date": e.get("exam_date", "Announced Shortly"),
        "notification_url": e.get("notification_url", e["source_url"]),
        "official_application_url": e["apply_url"],
        "application_url": e["apply_url"],
        "official_source": e["source_url"],
        "official_source_url": e["source_url"],
        "source_url": e["source_url"],
    })
    SEED_EXAM_RULES.append({
        "min_age": e.get("min_age", 18),
        "minimum_age": e.get("min_age", 18),
        "max_age": e.get("max_age", 45),
        "maximum_age": e.get("max_age", 45),
        "category": "All",
        "category_requirement": "All",
        "max_income": None,
        "income_limit": None,
        "qualification": e["qualification"],
        "required_qualification": e["qualification"],
        "state": "Tamil Nadu",
        "state_requirement": "Tamil Nadu",
        "gender": "ALL",
        "notes": "Tamil Nadu Nativity / Valid Community Certificate",
        "additional_requirements": "Tamil Nadu Nativity / Valid Community Certificate",
    })

SEED_JOBS = []
SEED_JOB_RULES = []

for j in FULL_JOBS:
    SEED_JOBS.append({
        "title": j["title"],
        "job_title": j["title"],
        "organization": j["organization"],
        "department": j["department"],
        "government_level": "State",
        "state": "Tamil Nadu",
        "location": "Tamil Nadu",
        "category": j["category"],
        "total_vacancies": j.get("vacancies", 100),
        "salary": j.get("salary", "Revised Pay Matrix"),
        "application_deadline": j["deadline"],
        "notification_url": j.get("notification_url", j["source_url"]),
        "official_application_url": j["apply_url"],
        "official_source": j["source_url"],
        "official_source_url": j["source_url"],
        "source_url": j["source_url"],
    })
    SEED_JOB_RULES.append({
        "min_age": j.get("min_age", 18),
        "minimum_age": j.get("min_age", 18),
        "max_age": j.get("max_age", 35),
        "maximum_age": j.get("max_age", 35),
        "category": "All",
        "category_requirement": "All",
        "max_income": None,
        "income_limit": None,
        "qualification": j.get("qualification", "Applicable Qualification"),
        "required_qualification": j.get("qualification", "Applicable Qualification"),
        "state": "Tamil Nadu",
        "state_requirement": "Tamil Nadu",
        "gender": "ALL",
        "notes": "Tamil Nadu Nativity / Adequate Knowledge of Tamil",
        "additional_requirements": "Tamil Nadu Nativity / Adequate Knowledge of Tamil",
    })
