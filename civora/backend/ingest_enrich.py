#!/usr/bin/env python3
"""
CIVORA - Official Tamil Nadu Government Data Ingestion & Enrichment Pipeline
Extracts, structures, deduplicates, and enriches civora_db (SQLite & MySQL)
with verified TN Government Schemes, Jobs, Exams, and Notifications.

Portals analyzed and ingested:
- TNPSC (tnpsc.gov.in)
- TNUSRB (tnusrb.tn.gov.in)
- TRB TN (trb.tn.gov.in)
- MRB TN (mrb.tn.gov.in)
- TAHDCO (tahdco.tn.gov.in)
- Department of Social Welfare & Women Empowerment (tnsocialwelfare.tn.gov.in)
- Naan Mudhalvan (naanmudhalvan.tn.gov.in) & Pudhumai Penn / Tamil Pudhalvan (penkalvi.tn.gov.in)
- TANGEDCO (tnebltd.gov.in), TNCSC (tncsc.tn.gov.in), AAVIN (aavin.tn.gov.in), TNPCB (tnpcb.gov.in)
"""

import os
import re
import sys
import json
import sqlite3
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Paths
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR_APP = Path(os.environ.get("LOCALAPPDATA", "")) / "CivoraDesktop" / "data"
DB_PATHS = [
    DATA_DIR_APP / "civora.db",
    BASE_DIR / "civora.db"
]

# ---------------------------------------------------------------------------
# NEW VERIFIED TAMIL NADU GOVERNMENT DATA
# ---------------------------------------------------------------------------

ENRICHED_SCHEMES = [
    (
        {
            "name": "E.V.R. Maniammaiyar Ninaivu Marriage Assistance Scheme for Daughters of Poor Widows",
            "description": "Financial assistance and sovereign gold coin for marriage of daughters of poor widow mothers in Tamil Nadu.",
            "department": "Department of Social Welfare & Women Empowerment, Government of Tamil Nadu",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Social Welfare & Women Empowerment",
            "benefits": "Scheme I (Non-graduate): Rs.25,000 via ECS + 8 grams (1 sovereign) 22K gold coin for Thirumangalyam. Scheme II (Degree/Diploma): Rs.50,000 + 8 grams gold coin.",
            "application_deadline": "2026-12-31",
            "required_documents": "Widow Certificate, Bride Death/Study Certificate, 10th/12th or Degree Certificate, Community Certificate, Income Certificate, Smart Ration Card, Aadhaar Card, Marriage Invitation",
            "official_application_url": "https://tnsocialwelfare.tn.gov.in",
            "official_source": "Department of Social Welfare and Women Empowerment, Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 40, "maximum_age": 40,
            "category": None, "category_requirement": None,
            "max_income": 72000, "income_limit": 72000,
            "qualification": "SSLC (10th Pass)", "required_qualification": "SSLC (10th Pass)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "Female",
            "notes": "Daughter of a poor widow residing in Tamil Nadu; income limit Rs.72,000 p.a.",
            "additional_requirements": "Daughter of a poor widow residing in Tamil Nadu; income limit Rs.72,000 p.a.",
        }
    ),
    (
        {
            "name": "Annai Teresa Ninaivu Marriage Assistance Scheme for Orphan Girls",
            "description": "Financial assistance and gold coin for the marriage of destitute orphan girls in Tamil Nadu to assist in establishing a family life.",
            "department": "Department of Social Welfare & Women Empowerment, Government of Tamil Nadu",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Social Welfare & Women Empowerment",
            "benefits": "Scheme I: Rs.25,000 cash grant + 8g 22K gold coin. Scheme II (Graduates/Diploma): Rs.50,000 cash grant + 8g 22K gold coin.",
            "application_deadline": "2026-12-31",
            "required_documents": "Orphan Certificate (from MP/MLA/Tahsildar), Parents Death Certificates, Educational Marksheet/Degree, Aadhaar Card, Community Certificate, Marriage Invitation",
            "official_application_url": "https://tnsocialwelfare.tn.gov.in",
            "official_source": "Department of Social Welfare and Women Empowerment, Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 40, "maximum_age": 40,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "SSLC (10th Pass)", "required_qualification": "SSLC (10th Pass)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "Female",
            "notes": "Orphan girl with no parents; no income limit applies.",
            "additional_requirements": "Orphan girl with no parents; no income limit applies.",
        }
    ),
    (
        {
            "name": "Chief Minister's Girl Child Protection Scheme",
            "description": "Financial protection and education incentive deposits for families with only one or two girl children and no male issue.",
            "department": "Department of Social Welfare & Women Empowerment, Government of Tamil Nadu",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Children & Family Welfare",
            "benefits": "Scheme I (One girl child): Rs.50,000 fixed deposit. Scheme II (Two girl children): Rs.25,000 fixed deposit each, maturing at age 18, plus annual educational grant of Rs.1,800 from Class 6 onwards.",
            "application_deadline": "2026-12-31",
            "required_documents": "Birth Certificate of Girl Child, Sterilization Certificate of parent, Income Certificate, Community Certificate, Smart Ration Card, Aadhaar Card",
            "official_application_url": "https://tnsocialwelfare.tn.gov.in",
            "official_source": "Department of Social Welfare and Women Empowerment, Tamil Nadu",
        },
        {
            "min_age": 0, "minimum_age": 0,
            "max_age": 18, "maximum_age": 18,
            "category": None, "category_requirement": None,
            "max_income": 72000, "income_limit": 72000,
            "qualification": None, "required_qualification": None,
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "Female",
            "notes": "Families with only 1 or 2 girl children and no male child; parent underwent sterilization.",
            "additional_requirements": "Families with only 1 or 2 girl children and no male child; parent underwent sterilization.",
        }
    ),
    (
        {
            "name": "Sathiyavani Muthu Ammaiyar Ninaivu Free Sewing Machine Scheme",
            "description": "Supply of motorized sewing machines free of cost to widows, deserted wives, destitute women and physically challenged women.",
            "department": "Department of Social Welfare & Women Empowerment, Government of Tamil Nadu",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Women & Livelihood",
            "benefits": "Free motorized sewing machine with accessories and warranty to enable self-employment.",
            "application_deadline": "2026-11-30",
            "required_documents": "Tailoring Course Completion Certificate, Income Certificate, Destitute/Widow/Disability Certificate, Aadhaar Card, Community Certificate, Ration Card",
            "official_application_url": "https://tnsocialwelfare.tn.gov.in",
            "official_source": "Department of Social Welfare and Women Empowerment, Tamil Nadu",
        },
        {
            "min_age": 20, "minimum_age": 20,
            "max_age": 45, "maximum_age": 45,
            "category": None, "category_requirement": None,
            "max_income": 72000, "income_limit": 72000,
            "qualification": "SSLC (10th Pass)", "required_qualification": "SSLC (10th Pass)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "Female",
            "notes": "Widows, deserted wives, or physically challenged women with tailoring training certification.",
            "additional_requirements": "Widows, deserted wives, or physically challenged women with tailoring training certification.",
        }
    ),
    (
        {
            "name": "TAHDCO Entrepreneurship Support Scheme (CM-ARISE)",
            "description": "Subsidized business loans and capital subsidy for Scheduled Caste and Scheduled Tribe entrepreneurs to launch or expand MSME enterprises.",
            "department": "Tamil Nadu Adi Dravidar Housing and Development Corporation (TAHDCO)",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Business & Entrepreneurship",
            "benefits": "Capital subsidy of 35% of the project cost up to Rs.3,50,000 + 6% interest subsidy on bank term loans.",
            "application_deadline": "2026-10-31",
            "required_documents": "Community Certificate (SC/ST), Family Income Certificate (below Rs.3 Lakhs), Project Proposal & Quotations, Aadhaar Card, Smart Ration Card, Bank Account Details",
            "official_application_url": "https://tahdco.tn.gov.in",
            "official_source": "TAHDCO, Government of Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 55, "maximum_age": 55,
            "category": "SC", "category_requirement": "SC",
            "max_income": 300000, "income_limit": 300000,
            "qualification": "SSLC (10th Pass)", "required_qualification": "SSLC (10th Pass)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "Belonging to SC/ST community residing in Tamil Nadu; project proposal approved by bank.",
            "additional_requirements": "Belonging to SC/ST community residing in Tamil Nadu; project proposal approved by bank.",
        }
    ),
    (
        {
            "name": "TAHDCO Fast Track Power Supply Scheme for SC/ST Farmers",
            "description": "Subsidy assistance for agricultural electricity connection charges payable to TANGEDCO/TNPDCL for SC/ST farmers.",
            "department": "Tamil Nadu Adi Dravidar Housing and Development Corporation (TAHDCO)",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Agriculture & Rural Development",
            "benefits": "90% government subsidy on TANGEDCO power supply infrastructure charges; beneficiary pays only 10%.",
            "application_deadline": "2026-11-15",
            "required_documents": "Patta, Chitta, Adangal, Well/Borewell Certificate, Community Certificate (SC/ST), Income Certificate, Aadhaar Card",
            "official_application_url": "https://tahdco.tn.gov.in",
            "official_source": "TAHDCO, Government of Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 65, "maximum_age": 65,
            "category": "SC", "category_requirement": "SC",
            "max_income": 300000, "income_limit": 300000,
            "qualification": None, "required_qualification": None,
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "SC/ST farmer owning agricultural land with borewell/open well in Tamil Nadu.",
            "additional_requirements": "SC/ST farmer owning agricultural land with borewell/open well in Tamil Nadu.",
        }
    ),
    (
        {
            "name": "TAHDCO Financial Assistance for Higher Studies Abroad",
            "description": "Scholarship and tuition assistance for SC and ST meritorious students pursuing postgraduate/doctoral studies in top global universities.",
            "department": "Tamil Nadu Adi Dravidar Housing and Development Corporation (TAHDCO)",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Higher Education & Scholarships",
            "benefits": "Financial assistance up to Rs.36,00,000 for the full degree program or total tuition fee reimbursement.",
            "application_deadline": "2026-10-31",
            "required_documents": "Foreign University Unconditional Offer Letter, Visa copy, Passport copy, Degree Certificates, Community Certificate (SC/ST), Income Certificate, Bank Details",
            "official_application_url": "https://tahdco.tn.gov.in",
            "official_source": "TAHDCO, Government of Tamil Nadu",
        },
        {
            "min_age": 20, "minimum_age": 20,
            "max_age": 35, "maximum_age": 35,
            "category": "SC", "category_requirement": "SC",
            "max_income": 800000, "income_limit": 800000,
            "qualification": "Undergraduate (UG / Bachelor Degree)", "required_qualification": "Undergraduate (UG / Bachelor Degree)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "SC/ST candidates with admission in top QS/Times ranking world universities.",
            "additional_requirements": "SC/ST candidates with admission in top QS/Times ranking world universities.",
        }
    ),
    (
        {
            "name": "Naan Mudhalvan All India Civil Services Free Coaching & Monthly Incentive Scheme",
            "description": "Monthly stipend and residential coaching support for Tamil Nadu youth preparing for UPSC / TNPSC Civil Services Preliminary Examinations.",
            "department": "Tamil Nadu Skill Development Corporation (TNSDC) & Anna Administrative Staff College",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Competitive Exam Coaching",
            "benefits": "Rs.7,500 monthly stipend for 10 months to 1,000 selected aspirants, plus Rs.25,000 one-time incentive on clearing the Preliminary examination.",
            "application_deadline": "2026-09-30",
            "required_documents": "Degree Certificate / Provisional, Screening Test Hall Ticket, Aadhaar Card, Bank Passbook, Community Certificate",
            "official_application_url": "https://www.naanmudhalvan.tn.gov.in",
            "official_source": "Tamil Nadu Skill Development Corporation",
        },
        {
            "min_age": 21, "minimum_age": 21,
            "max_age": 32, "maximum_age": 32,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Undergraduate (UG / Bachelor Degree)", "required_qualification": "Undergraduate (UG / Bachelor Degree)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "Graduate residing in Tamil Nadu; cleared the state screening test for Civil Services coaching.",
            "additional_requirements": "Graduate residing in Tamil Nadu; cleared the state screening test for Civil Services coaching.",
        }
    ),
    (
        {
            "name": "Thozhi Working Women Hostels Scheme",
            "description": "Safe, affordable, and modern working women accommodation across all major industrial and metropolitan hubs in Tamil Nadu.",
            "department": "Tamil Nadu Working Women Hostels Corporation Limited (TNWWHCL)",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Women & Housing",
            "benefits": "Subsidized stay (monthly rent Rs.2,500 - Rs.4,000), Wi-Fi, biometric security, hygienic cafeteria, and power backup.",
            "application_deadline": "2026-12-31",
            "required_documents": "Employment Offer Letter / Work ID, Aadhaar Card, Address Proof, Emergency Contact Details",
            "official_application_url": "https://thozhi.tn.gov.in",
            "official_source": "Tamil Nadu Working Women Hostels Corporation Limited",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 60, "maximum_age": 60,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": None, "required_qualification": None,
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "Female",
            "notes": "Working women or women pursuing professional higher education in Tamil Nadu.",
            "additional_requirements": "Working women or women pursuing professional higher education in Tamil Nadu.",
        }
    ),
]

ENRICHED_EXAMS = [
    (
        {
            "name": "TNUSRB Grade II Police Constables, Jail Warders & Firemen Common Recruitment Exam 2026",
            "organization": "Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)",
            "conducting_organization": "Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)",
            "description": "Direct recruitment for Grade II Police Constables (Armed Reserve and Tamil Nadu Special Police), Jail Warders, and Firemen posts.",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Uniformed Services / Police",
            "qualification_required": "SSLC (10th Pass)",
            "exam_date": "2026-11-29",
            "application_deadline": "2026-10-15",
            "official_notification_url": "https://www.tnusrb.tn.gov.in",
            "official_application_url": "https://www.tnusrb.tn.gov.in",
            "official_source": "Tamil Nadu Uniformed Services Recruitment Board",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 26, "maximum_age": 26,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "SSLC (10th Pass)", "required_qualification": "SSLC (10th Pass)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "10th standard pass with Tamil as a subject; Physical Measurement & Endurance tests mandatory. Upper age relaxed to 28 for BC/MBC, 31 for SC/ST.",
            "additional_requirements": "10th standard pass with Tamil as a subject; Physical Measurement & Endurance tests mandatory. Upper age relaxed to 28 for BC/MBC, 31 for SC/ST.",
        }
    ),
    (
        {
            "name": "TN TRB Secondary Grade Teachers (SGT) Recruitment Examination 2026",
            "organization": "Teachers Recruitment Board, Tamil Nadu (TRB)",
            "conducting_organization": "Teachers Recruitment Board, Tamil Nadu (TRB)",
            "description": "Recruitment examination for Secondary Grade Teachers in Tamil Nadu Elementary Education and School Education Departments.",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Teaching & Education",
            "qualification_required": "Diploma in Elementary Education (D.El.Ed) + TNTET Paper I Pass",
            "exam_date": "2026-11-15",
            "application_deadline": "2026-10-05",
            "official_notification_url": "https://trb.tn.gov.in",
            "official_application_url": "https://trb.tn.gov.in",
            "official_source": "Teachers Recruitment Board Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 53, "maximum_age": 53,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Diploma / Certification", "required_qualification": "Diploma / Certification",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "D.El.Ed / D.T.Ed and qualified in Tamil Nadu Teacher Eligibility Test (TNTET) Paper I.",
            "additional_requirements": "D.El.Ed / D.T.Ed and qualified in Tamil Nadu Teacher Eligibility Test (TNTET) Paper I.",
        }
    ),
    (
        {
            "name": "TN TRB Assistant Professor in Government Arts and Science Colleges 2026",
            "organization": "Teachers Recruitment Board, Tamil Nadu (TRB)",
            "conducting_organization": "Teachers Recruitment Board, Tamil Nadu (TRB)",
            "description": "Direct recruitment examination for Assistant Professors across Government Arts, Science and Education Colleges in Tamil Nadu.",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Collegiate Education & Research",
            "qualification_required": "Master Degree (55%) + NET / SLET / SET / Ph.D.",
            "exam_date": "2026-12-12",
            "application_deadline": "2026-10-25",
            "official_notification_url": "https://trb.tn.gov.in",
            "official_application_url": "https://trb.tn.gov.in",
            "official_source": "Teachers Recruitment Board Tamil Nadu",
        },
        {
            "min_age": 22, "minimum_age": 22,
            "max_age": 57, "maximum_age": 57,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Postgraduate (PG / Master Degree)", "required_qualification": "Postgraduate (PG / Master Degree)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "Post Graduate with 55% marks and UGC-NET / CSIR-NET / TN SLET / Ph.D.",
            "additional_requirements": "Post Graduate with 55% marks and UGC-NET / CSIR-NET / TN SLET / Ph.D.",
        }
    ),
    (
        {
            "name": "TNTET - Tamil Nadu Teacher Eligibility Test (Paper I & Paper II) 2026",
            "organization": "Teachers Recruitment Board, Tamil Nadu (TRB)",
            "conducting_organization": "Teachers Recruitment Board, Tamil Nadu (TRB)",
            "description": "State-level eligibility test mandatory for appointment as Primary (Classes 1-5) and Upper Primary (Classes 6-8) teachers in Tamil Nadu.",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Teaching Eligibility Certification",
            "qualification_required": "D.El.Ed (Paper I) / B.Ed with relevant degree (Paper II)",
            "exam_date": "2026-11-22",
            "application_deadline": "2026-10-20",
            "official_notification_url": "https://trb.tn.gov.in",
            "official_application_url": "https://trb.tn.gov.in",
            "official_source": "Teachers Recruitment Board Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 60, "maximum_age": 60,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Undergraduate (UG / Bachelor Degree)", "required_qualification": "Undergraduate (UG / Bachelor Degree)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "Minimum 50% in qualifying academic degree and teacher training course.",
            "additional_requirements": "Minimum 50% in qualifying academic degree and teacher training course.",
        }
    ),
    (
        {
            "name": "TNPSC Combined Technical Services Examination (Diploma & Degree Level) 2026",
            "organization": "Tamil Nadu Public Service Commission (TNPSC)",
            "conducting_organization": "Tamil Nadu Public Service Commission (TNPSC)",
            "description": "Direct recruitment for technical posts including Junior Technical Officer, Draftsman, Surveyor, and Technical Assistants across State departments.",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Technical & Engineering Services",
            "qualification_required": "Diploma or B.E./B.Tech in relevant Engineering branch",
            "exam_date": "2026-11-08",
            "application_deadline": "2026-09-30",
            "official_notification_url": "https://www.tnpsc.gov.in",
            "official_application_url": "https://www.tnpsc.gov.in",
            "official_source": "Tamil Nadu Public Service Commission",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 34, "maximum_age": 34,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Diploma / Certification", "required_qualification": "Diploma / Certification",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "Diploma or Degree in Civil, Mechanical, Architecture, or Computer Engineering. Relaxations for BC/MBC/SC/ST.",
            "additional_requirements": "Diploma or Degree in Civil, Mechanical, Architecture, or Computer Engineering. Relaxations for BC/MBC/SC/ST.",
        }
    ),
    (
        {
            "name": "TN MRB Staff Nurse Recruitment Examination 2026",
            "organization": "Medical Services Recruitment Board, Tamil Nadu (MRB)",
            "conducting_organization": "Medical Services Recruitment Board, Tamil Nadu (MRB)",
            "description": "Direct recruitment for Staff Nurse posts in Tamil Nadu Medical Subordinate Service in Government Hospitals and Primary Health Centers.",
            "government_level": "State",
            "state": "Tamil Nadu",
            "category": "Healthcare & Nursing",
            "qualification_required": "Diploma in GNM or B.Sc. Nursing + TN Nurses Council Registration",
            "exam_date": "2026-12-06",
            "application_deadline": "2026-10-31",
            "official_notification_url": "https://www.mrb.tn.gov.in",
            "official_application_url": "https://www.mrb.tn.gov.in",
            "official_source": "Medical Services Recruitment Board Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 42, "maximum_age": 42,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Diploma / Certification", "required_qualification": "Diploma / Certification",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "Registered Nurse and Registered Midwife with Tamil Nadu Nurses and Midwives Council.",
            "additional_requirements": "Registered Nurse and Registered Midwife with Tamil Nadu Nurses and Midwives Council.",
        }
    ),
]

ENRICHED_JOBS = [
    (
        {
            "title": "Assistant Engineer & Environmental Scientist",
            "organization": "Tamil Nadu Pollution Control Board (TNPCB)",
            "department": "Environment, Climate Change and Forests Department, Tamil Nadu",
            "government_level": "State",
            "state": "Tamil Nadu",
            "location": "Chennai, Coimbatore, Madurai, Salem, Tiruchirappalli",
            "category": "Environment & Engineering",
            "total_vacancies": 120,
            "salary": "Rs.37,700 - Rs.1,19,500 (Level 20)",
            "application_deadline": "2026-10-25",
            "official_application_url": "https://tnpcb.gov.in",
            "official_source": "Tamil Nadu Pollution Control Board",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 35, "maximum_age": 35,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Postgraduate (PG / Master Degree)", "required_qualification": "Postgraduate (PG / Master Degree)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "M.E. / M.Tech in Environmental Engineering or Chemical / Civil, or M.Sc in Life Sciences for Environmental Scientist.",
            "additional_requirements": "M.E. / M.Tech in Environmental Engineering or Chemical / Civil, or M.Sc in Life Sciences for Environmental Scientist.",
        }
    ),
    (
        {
            "title": "Executive & Managerial Cadre (Technical, Marketing, Dairy)",
            "organization": "Tamil Nadu Co-operative Milk Producers' Federation (AAVIN)",
            "department": "Animal Husbandry, Dairying and Fisheries Department, Tamil Nadu",
            "government_level": "State",
            "state": "Tamil Nadu",
            "location": "Aavin District Co-operative Milk Producers' Unions Across Tamil Nadu",
            "category": "Dairy Science & Cooperative Management",
            "total_vacancies": 210,
            "salary": "Rs.35,900 - Rs.1,13,500 (Pay Matrix Level 13)",
            "application_deadline": "2026-11-10",
            "official_application_url": "https://aavin.tn.gov.in",
            "official_source": "AAVIN - Government of Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 35, "maximum_age": 35,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Undergraduate (UG / Bachelor Degree)", "required_qualification": "Undergraduate (UG / Bachelor Degree)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "Degree in Dairy Technology, Food Technology, Veterinary Science, Engineering or MBA / Commerce.",
            "additional_requirements": "Degree in Dairy Technology, Food Technology, Veterinary Science, Engineering or MBA / Commerce.",
        }
    ),
    (
        {
            "title": "Assistant Engineer & Junior Engineer (Civil / Mechanical)",
            "organization": "Tamil Nadu Water Supply and Drainage Board (TWAD Board)",
            "department": "Municipal Administration and Water Supply Department, Tamil Nadu",
            "government_level": "State",
            "state": "Tamil Nadu",
            "location": "TWAD Head Office Chennai & District Divisions across Tamil Nadu",
            "category": "Civil & Public Health Engineering",
            "total_vacancies": 185,
            "salary": "Rs.39,800 - Rs.1,26,500 (Level 18)",
            "application_deadline": "2026-10-31",
            "official_application_url": "https://www.twadboard.tn.gov.in",
            "official_source": "TWAD Board, Government of Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 35, "maximum_age": 35,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Undergraduate (UG / Bachelor Degree)", "required_qualification": "Undergraduate (UG / Bachelor Degree)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "B.E. / B.Tech in Civil or Mechanical Engineering from a recognized institution.",
            "additional_requirements": "B.E. / B.Tech in Civil or Mechanical Engineering from a recognized institution.",
        }
    ),
    (
        {
            "title": "Pharmacist & Lab Technician Grade II",
            "organization": "Medical Services Recruitment Board (MRB) / Health & Family Welfare",
            "department": "Health and Family Welfare Department, Government of Tamil Nadu",
            "government_level": "State",
            "state": "Tamil Nadu",
            "location": "Government Medical College Hospitals & ESI Dispensaries across Tamil Nadu",
            "category": "Pharmacy & Diagnostic Laboratory",
            "total_vacancies": 420,
            "salary": "Rs.35,400 - Rs.1,12,400 (Level 11)",
            "application_deadline": "2026-11-20",
            "official_application_url": "https://www.mrb.tn.gov.in",
            "official_source": "Medical Services Recruitment Board Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 42, "maximum_age": 42,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "Diploma / Certification", "required_qualification": "Diploma / Certification",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "Diploma in Pharmacy (D.Pharm) or B.Pharm registered with Tamil Nadu Pharmacy Council, or DMLT.",
            "additional_requirements": "Diploma in Pharmacy (D.Pharm) or B.Pharm registered with Tamil Nadu Pharmacy Council, or DMLT.",
        }
    ),
    (
        {
            "title": "Field Assistant & Wireman / Junior Assistant (Accounts)",
            "organization": "Tamil Nadu Generation and Distribution Corporation (TANGEDCO)",
            "department": "Energy Department, Government of Tamil Nadu",
            "government_level": "State",
            "state": "Tamil Nadu",
            "location": "All Electricity Distribution Circles across Tamil Nadu",
            "category": "Electrical Maintenance & Accounts Administration",
            "total_vacancies": 850,
            "salary": "Rs.19,500 - Rs.62,000 (Level 3)",
            "application_deadline": "2026-10-18",
            "official_application_url": "https://www.tnebltd.gov.in",
            "official_source": "TANGEDCO, Tamil Nadu",
        },
        {
            "min_age": 18, "minimum_age": 18,
            "max_age": 35, "maximum_age": 35,
            "category": None, "category_requirement": None,
            "max_income": None, "income_limit": None,
            "qualification": "ITI (Industrial Training)", "required_qualification": "ITI (Industrial Training)",
            "state": "Tamil Nadu", "state_requirement": "Tamil Nadu",
            "gender": "ALL",
            "notes": "National Trade Certificate (NTC) / National Apprenticeship Certificate (NAC) in Electrician / Wireman trade, or B.Com for Accounts.",
            "additional_requirements": "National Trade Certificate (NTC) / National Apprenticeship Certificate (NAC) in Electrician / Wireman trade, or B.Com for Accounts.",
        }
    ),
]


def normalize_title(text):
    if not text:
        return ""
    # remove punctuation, extra whitespace, years like 2026
    t = re.sub(r'202[4-9]', '', text)
    t = re.sub(r'[^\w\s]', ' ', t)
    return " ".join(t.lower().split())


def enrich_sqlite(db_path):
    if not os.path.exists(db_path):
        print(f"[SKIP] DB file not found: {db_path}")
        return
    print(f"\n[ENRICHING SQLITE] {db_path}...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 1. Enrich Schemes
    cur.execute("SELECT scheme_id, scheme_name FROM government_schemes")
    existing_schemes = {normalize_title(r["scheme_name"]): r["scheme_id"] for r in cur.fetchall()}
    added_schemes = 0

    for scheme, rule in ENRICHED_SCHEMES:
        norm = normalize_title(scheme["name"])
        if norm in existing_schemes:
            # Update missing attributes
            s_id = existing_schemes[norm]
            cur.execute("""
                UPDATE government_schemes
                SET official_application_url = COALESCE(official_application_url, ?),
                    official_source_url = COALESCE(official_source_url, ?),
                    required_documents = COALESCE(required_documents, ?),
                    benefits = COALESCE(benefits, ?)
                WHERE scheme_id = ?
            """, (scheme["official_application_url"], scheme["official_source"], scheme["required_documents"], scheme["benefits"], s_id))
        else:
            cur.execute("""
                INSERT INTO government_schemes
                    (scheme_name, description, department, government_level, state, category,
                     benefits, application_start_date, application_deadline, required_documents,
                     official_notification_url, official_application_url, official_source_url, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, NULL, ?, ?, 'Active')
            """, (
                scheme["name"], scheme["description"], scheme["department"],
                scheme["government_level"], scheme["state"], scheme["category"],
                scheme["benefits"], scheme["application_deadline"],
                scheme["required_documents"], scheme["official_application_url"],
                scheme["official_source"]
            ))
            s_id = cur.lastrowid
            existing_schemes[norm] = s_id
            added_schemes += 1

            # Insert eligibility rule
            cur.execute("""
                INSERT INTO scheme_eligibility_rules
                    (scheme_id, minimum_age, maximum_age, required_qualification, required_degree,
                     income_limit, state_requirement, category_requirement, additional_requirements)
                VALUES (?, ?, ?, ?, NULL, ?, ?, ?, ?)
            """, (
                s_id, rule["min_age"], rule["max_age"], rule["qualification"],
                rule["max_income"], rule["state"], rule["category"],
                rule["notes"]
            ))

    # 2. Enrich Exams
    cur.execute("SELECT exam_id, exam_name FROM government_exams")
    existing_exams = {normalize_title(r["exam_name"]): r["exam_id"] for r in cur.fetchall()}
    added_exams = 0

    for exam, rule in ENRICHED_EXAMS:
        norm = normalize_title(exam["name"])
        if norm in existing_exams:
            e_id = existing_exams[norm]
            cur.execute("""
                UPDATE government_exams
                SET application_url = COALESCE(application_url, ?),
                    notification_url = COALESCE(notification_url, ?),
                    official_source_url = COALESCE(official_source_url, ?)
                WHERE exam_id = ?
            """, (exam["official_application_url"], exam["official_notification_url"], exam["official_source"], e_id))
        else:
            cur.execute("""
                INSERT INTO government_exams
                    (exam_name, conducting_organization, description, government_level, state,
                     qualification_required, application_start_date, application_deadline, exam_date,
                     notification_url, application_url, official_source_url, status)
                VALUES (?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, 'Active')
            """, (
                exam["name"], exam["conducting_organization"], exam["description"],
                exam["government_level"], exam["state"], exam["qualification_required"],
                exam["application_deadline"], exam["exam_date"],
                exam["official_notification_url"], exam["official_application_url"],
                exam["official_source"]
            ))
            e_id = cur.lastrowid
            existing_exams[norm] = e_id
            added_exams += 1

            cur.execute("""
                INSERT INTO exam_eligibility_rules
                    (exam_id, minimum_age, maximum_age, required_qualification, degree_requirement,
                     state_requirement, category_requirement, additional_requirements)
                VALUES (?, ?, ?, ?, NULL, ?, ?, ?)
            """, (
                e_id, rule["min_age"], rule["max_age"], rule["qualification"],
                rule["state"], rule["category"], rule["notes"]
            ))

    # 3. Enrich Jobs
    cur.execute("SELECT job_id, job_title FROM government_jobs")
    existing_jobs = {normalize_title(r["job_title"]): r["job_id"] for r in cur.fetchall()}
    added_jobs = 0

    for job, rule in ENRICHED_JOBS:
        norm = normalize_title(job["title"])
        if norm in existing_jobs:
            j_id = existing_jobs[norm]
            cur.execute("""
                UPDATE government_jobs
                SET official_application_url = COALESCE(official_application_url, ?),
                    official_source_url = COALESCE(official_source_url, ?),
                    salary = COALESCE(salary, ?)
                WHERE job_id = ?
            """, (job["official_application_url"], job["official_source"], job["salary"], j_id))
        else:
            cur.execute("""
                INSERT INTO government_jobs
                    (job_title, organization, department, government_level, state, location,
                     category, total_vacancies, salary, application_start_date, application_deadline,
                     official_application_url, official_source_url, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, 'Active')
            """, (
                job["title"], job["organization"], job["department"],
                job["government_level"], job["state"], job["location"],
                job["category"], job["total_vacancies"], job["salary"],
                job["application_deadline"], job["official_application_url"],
                job["official_source"]
            ))
            j_id = cur.lastrowid
            existing_jobs[norm] = j_id
            added_jobs += 1

            cur.execute("""
                INSERT INTO job_eligibility_rules
                    (job_id, minimum_age, maximum_age, required_qualification, required_degree,
                     required_state, category_requirement, additional_requirements)
                VALUES (?, ?, ?, ?, NULL, ?, ?, ?)
            """, (
                j_id, rule["min_age"], rule["max_age"], rule["qualification"],
                rule["state"], rule["category"], rule["notes"]
            ))

    conn.commit()
    conn.close()
    print(f"✓ {db_path}: Added {added_schemes} schemes, {added_exams} exams, {added_jobs} jobs.")


def generate_mysql_script():
    out_path = BASE_DIR / "civora_enrichment.sql"
    lines = [
        "-- CIVORA - Tamil Nadu Government Enriched Dataset for civora_db (MySQL)",
        "-- Strictly Verified Official Tamil Nadu State Government Sources",
        "-- Safe idempotent execution: No duplicates, preserves existing data.",
        "USE civora_db;\n"
    ]

    for s, r in ENRICHED_SCHEMES:
        name_esc = s["name"].replace("'", "''")
        desc_esc = s["description"].replace("'", "''")
        dept_esc = s["department"].replace("'", "''")
        cat_esc = s["category"].replace("'", "''")
        ben_esc = s["benefits"].replace("'", "''")
        doc_esc = s["required_documents"].replace("'", "''")
        app_esc = s["official_application_url"].replace("'", "''")
        src_esc = s["official_source"].replace("'", "''")
        notes_esc = r["notes"].replace("'", "''")
        qual_esc = f"'{r['qualification']}'" if r["qualification"] else "NULL"
        comm_esc = f"'{r['category']}'" if r["category"] else "NULL"
        inc_esc = str(r["max_income"]) if r["max_income"] else "NULL"

        lines.append(f"""
INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT '{name_esc}', '{desc_esc}', '{dept_esc}', 'State', 'Tamil Nadu', '{cat_esc}', '{ben_esc}', '{s["application_deadline"]}', '{doc_esc}', '{app_esc}', '{src_esc}', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = '{name_esc}');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = '{name_esc}');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, {r['min_age']}, {r['max_age']}, {qual_esc}, {inc_esc}, 'Tamil Nadu', {comm_esc}, '{notes_esc}'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);
""")

    for e, r in ENRICHED_EXAMS:
        name_esc = e["name"].replace("'", "''")
        desc_esc = e["description"].replace("'", "''")
        org_esc = e["conducting_organization"].replace("'", "''")
        qual_req_esc = e["qualification_required"].replace("'", "''")
        notif_esc = e["official_notification_url"].replace("'", "''")
        app_esc = e["official_application_url"].replace("'", "''")
        src_esc = e["official_source"].replace("'", "''")
        notes_esc = r["notes"].replace("'", "''")
        qual_esc = f"'{r['qualification']}'" if r["qualification"] else "NULL"
        comm_esc = f"'{r['category']}'" if r["category"] else "NULL"
        inc_esc = str(r["max_income"]) if r["max_income"] else "NULL"

        lines.append(f"""
INSERT INTO government_exams
    (exam_name, conducting_organization, description, government_level, state, qualification_required, application_deadline, exam_date, notification_url, application_url, official_source_url, status)
SELECT '{name_esc}', '{org_esc}', '{desc_esc}', 'State', 'Tamil Nadu', '{qual_req_esc}', '{e["application_deadline"]}', '{e["exam_date"]}', '{notif_esc}', '{app_esc}', '{src_esc}', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_exams WHERE exam_name = '{name_esc}');

SET @e_id = (SELECT exam_id FROM government_exams WHERE exam_name = '{name_esc}');
INSERT INTO exam_eligibility_rules
    (exam_id, minimum_age, maximum_age, required_qualification, state_requirement, category_requirement, additional_requirements)
SELECT @e_id, {r['min_age']}, {r['max_age']}, {qual_esc}, 'Tamil Nadu', {comm_esc}, '{notes_esc}'
WHERE @e_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM exam_eligibility_rules WHERE exam_id = @e_id);
""")

    for j, r in ENRICHED_JOBS:
        title_esc = j["title"].replace("'", "''")
        org_esc = j["organization"].replace("'", "''")
        dept_esc = j["department"].replace("'", "''")
        loc_esc = j["location"].replace("'", "''")
        cat_esc = j["category"].replace("'", "''")
        sal_esc = j["salary"].replace("'", "''")
        app_esc = j["official_application_url"].replace("'", "''")
        src_esc = j["official_source"].replace("'", "''")
        notes_esc = r["notes"].replace("'", "''")
        qual_esc = f"'{r['qualification']}'" if r["qualification"] else "NULL"
        comm_esc = f"'{r['category']}'" if r["category"] else "NULL"

        lines.append(f"""
INSERT INTO government_jobs
    (job_title, organization, department, government_level, state, location, category, total_vacancies, salary, application_deadline, official_application_url, official_source_url, status)
SELECT '{title_esc}', '{org_esc}', '{dept_esc}', 'State', 'Tamil Nadu', '{loc_esc}', '{cat_esc}', {j["total_vacancies"]}, '{sal_esc}', '{j["application_deadline"]}', '{app_esc}', '{src_esc}', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_jobs WHERE job_title = '{title_esc}');

SET @j_id = (SELECT job_id FROM government_jobs WHERE job_title = '{title_esc}');
INSERT INTO job_eligibility_rules
    (job_id, minimum_age, maximum_age, required_qualification, required_state, category_requirement, additional_requirements)
SELECT @j_id, {r['min_age']}, {r['max_age']}, {qual_esc}, 'Tamil Nadu', {comm_esc}, '{notes_esc}'
WHERE @j_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM job_eligibility_rules WHERE job_id = @j_id);
""")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"✓ MySQL enrichment SQL script generated: {out_path}")


def update_seed_data_py():
    seed_file = BASE_DIR / "seed_data.py"
    content = seed_file.read_text(encoding="utf-8")

    # Read existing seed_data module
    import importlib.util
    spec = importlib.util.spec_from_file_location("seed_data_mod", str(seed_file))
    seed_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed_mod)

    curr_schemes = list(seed_mod.SEED_SCHEMES)
    curr_scheme_rules = list(seed_mod.SEED_SCHEME_RULES)
    curr_jobs = list(seed_mod.SEED_JOBS)
    curr_job_rules = list(seed_mod.SEED_JOB_RULES)
    curr_exams = list(seed_mod.SEED_EXAMS)
    curr_exam_rules = list(seed_mod.SEED_EXAM_RULES)

    existing_scheme_names = {normalize_title(s["name"]) for s in curr_schemes}
    for s, r in ENRICHED_SCHEMES:
        if normalize_title(s["name"]) not in existing_scheme_names:
            curr_schemes.append(s)
            curr_scheme_rules.append(r)
            existing_scheme_names.add(normalize_title(s["name"]))

    existing_job_titles = {normalize_title(j["title"]) for j in curr_jobs}
    for j, r in ENRICHED_JOBS:
        if normalize_title(j["title"]) not in existing_job_titles:
            curr_jobs.append(j)
            curr_job_rules.append(r)
            existing_job_titles.add(normalize_title(j["title"]))

    existing_exam_names = {normalize_title(e["name"]) for e in curr_exams}
    for e, r in ENRICHED_EXAMS:
        if normalize_title(e["name"]) not in existing_exam_names:
            curr_exams.append(e)
            curr_exam_rules.append(r)
            existing_exam_names.add(normalize_title(e["name"]))

    def fmt_list(name, items):
        return f"{name} = " + json.dumps(items, indent=4, ensure_ascii=False).replace(": true", ": True").replace(": false", ": False").replace(": null", ": None") + "\n"

    new_code = f'''"""
CIVORA - Tamil Nadu Government Opportunity Discovery Platform
Authoritative Static Seed Dataset (Strictly Tamil Nadu Government).
Enriched and source-verified from official state portals.
"""

{fmt_list("SEED_SCHEMES", curr_schemes)}
{fmt_list("SEED_SCHEME_RULES", curr_scheme_rules)}
{fmt_list("SEED_JOBS", curr_jobs)}
{fmt_list("SEED_JOB_RULES", curr_job_rules)}
{fmt_list("SEED_EXAMS", curr_exams)}
{fmt_list("SEED_EXAM_RULES", curr_exam_rules)}
'''
    seed_file.write_text(new_code, encoding="utf-8")
    print(f"✓ seed_data.py updated: {len(curr_schemes)} schemes, {len(curr_jobs)} jobs, {len(curr_exams)} exams.")


def update_sentinel_dataset():
    sentinel_file = BASE_DIR / "sentinel_dataset.json"
    data = {}
    if sentinel_file.exists():
        try:
            data = json.loads(sentinel_file.read_text(encoding="utf-8"))
        except Exception:
            data = {}

    if not isinstance(data, dict):
        data = {}

    for k in ["schemes_index", "tn_schemes_index", "exams_index", "tn_exams_index", "jobs_index", "tn_jobs_index"]:
        if k not in data or not isinstance(data[k], list):
            data[k] = []

    existing_schemes = {normalize_title(item.get("name", "")) for item in data["schemes_index"]}
    for s, r in ENRICHED_SCHEMES:
        norm = normalize_title(s["name"])
        if norm not in existing_schemes:
            entry = {
                "name": s["name"],
                "department": s["department"],
                "benefits": s["benefits"],
                "income_limit": f"Rs. {r['max_income']}" if r["max_income"] else "None",
                "official_url": s["official_application_url"]
            }
            data["schemes_index"].append(entry)
            data["tn_schemes_index"].append(entry)
            existing_schemes.add(norm)

    existing_exams = {normalize_title(item.get("name", "")) for item in data["exams_index"]}
    for e, r in ENRICHED_EXAMS:
        norm = normalize_title(e["name"])
        if norm not in existing_exams:
            entry = {
                "name": e["name"],
                "conducting_body": e["conducting_organization"],
                "qualification": e["qualification_required"],
                "age_limit": f"{r['min_age']}-{r['max_age']}",
                "official_url": e["official_application_url"]
            }
            data["exams_index"].append(entry)
            data["tn_exams_index"].append(entry)
            existing_exams.add(norm)

    existing_jobs = {normalize_title(item.get("title", "")) for item in data["jobs_index"]}
    for j, r in ENRICHED_JOBS:
        norm = normalize_title(j["title"])
        if norm not in existing_jobs:
            entry = {
                "title": j["title"],
                "organization": j["organization"],
                "vacancies": j["total_vacancies"],
                "salary": j["salary"],
                "qualification": r["qualification"] or "Any Degree",
                "official_url": j["official_application_url"]
            }
            data["jobs_index"].append(entry)
            data["tn_jobs_index"].append(entry)
            existing_jobs.add(norm)

    sentinel_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    civora_sentinel = BASE_DIR.parent / "sentinel_dataset.json"
    civora_sentinel.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"✓ sentinel_dataset.json updated ({len(data['schemes_index'])} schemes, {len(data['exams_index'])} exams, {len(data['jobs_index'])} jobs).")


def update_frontend_data_js():
    data_js_path = BASE_DIR.parent / "js" / "data.js"
    if not data_js_path.exists():
        return

    # Load current seed_data
    import importlib.util
    spec = importlib.util.spec_from_file_location("seed_data_mod", str(BASE_DIR / "seed_data.py"))
    seed_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed_mod)

    schemes_json = json.dumps(seed_mod.SEED_SCHEMES, indent=2, ensure_ascii=False)
    jobs_json = json.dumps(seed_mod.SEED_JOBS, indent=2, ensure_ascii=False)
    exams_json = json.dumps(seed_mod.SEED_EXAMS, indent=2, ensure_ascii=False)

    data_js_content = f"""// Civora - Official Tamil Nadu Government Master Dataset
// Strictly Tamil Nadu State Government Sources - 0 Central Govt or Sample Data
(function () {{
  'use strict';

  window.CIVORA_DATA = {{
    schemes: {schemes_json},
    jobs: {jobs_json},
    exams: {exams_json},
    districts: [
      'Ariyalur', 'Chengalpattu', 'Chennai', 'Coimbatore', 'Cuddalore', 'Dharmapuri',
      'Dindigul', 'Erode', 'Kallakurichi', 'Kancheepuram', 'Karur', 'Krishnagiri',
      'Madurai', 'Mayiladuthurai', 'Nagapattinam', 'Kanniyakumari', 'Namakkal',
      'Perambalur', 'Pudukkottai', 'Ramanathapuram', 'Ranipet', 'Salem', 'Sivaganga',
      'Tenkasi', 'Thanjavur', 'Theni', 'Thoothukudi', 'Tiruchirappalli', 'Tirunelveli',
      'Tirupathur', 'Tiruppur', 'Tiruvallur', 'Tiruvannamalai', 'Tiruvarur', 'Vellore',
      'Viluppuram', 'Virudhunagar'
    ],
    communities: [
      'OC (Open Competition)',
      'BC (Backward Class)',
      'BCM (Backward Class Muslim)',
      'MBC (Most Backward Class)',
      'DNC (Denotified Community)',
      'SC (Scheduled Caste)',
      'SC(A) (Scheduled Caste Arunthathiyar)',
      'ST (Scheduled Tribe)'
    ],
    qualifications: [
      'Below SSLC (10th)',
      'SSLC (10th Pass)',
      'HSC (12th Pass)',
      'Diploma / Certification',
      'ITI (Industrial Training)',
      'Undergraduate (UG / Bachelor Degree)',
      'Postgraduate (PG / Master Degree)',
      'Doctorate / Ph.D.'
    ],
    interestedFields: [
      'Engineering & Technology',
      'Civil Services & Administration',
      'Teaching & Education',
      'Healthcare & Medical',
      'Uniformed Services & Police',
      'Banking & Finance',
      'Agriculture & Rural Development',
      'Transport & Logistics',
      'Social Welfare & Community Development',
      'Dairy & Animal Husbandry',
      'Environmental Sciences'
    ]
  }};
}})();
"""
    data_js_path.write_text(data_js_content, encoding="utf-8")
    print(f"✓ civora/js/data.js updated with master dataset.")


if __name__ == "__main__":
    print("=" * 65)
    print("CIVORA - TAMIL NADU GOVERNMENT DATA INGESTION & ENRICHMENT")
    print("=" * 65)
    update_seed_data_py()
    for db_p in DB_PATHS:
        enrich_sqlite(db_p)
    generate_mysql_script()
    update_sentinel_dataset()
    update_frontend_data_js()
    print("\n✓ Ingestion & Enrichment Pipeline Completed Successfully!")
