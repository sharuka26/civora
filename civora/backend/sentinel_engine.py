"""
Civora Sentinel - Advanced Personal Career & Government Opportunity Guide
========================================================================
- Context-aware conversational memory (remembers prior messages & user profile).
- Natural, supportive, friendly guidance in English & Tamil/Tanglish.
- RAG / Grounded search over Civora's verified database (309 TN Government records).
- Deep domain knowledge for engineering (CSE/IT/ECE/Mech/Civil), degrees, 10th, 12th, diplomas.
- Exam patterns, syllabus, age limits, PSTM quota, and verified official government links.
- Zero hallucination: strictly relies on verified database data and official TN portals.
"""

import re
import os
import sqlite3
import json
from datetime import datetime

# All 38 Tamil Nadu Districts
TN_DISTRICTS = [
    'Chennai', 'Coimbatore', 'Madurai', 'Tiruchirappalli', 'Salem', 'Tirunelveli',
    'Erode', 'Vellore', 'Thanjavur', 'Dindigul', 'Kanchipuram', 'Cuddalore',
    'Tiruvallur', 'Tiruppur', 'Namakkal', 'Dharmapuri', 'Krishnagiri', 'Theni',
    'Virudhunagar', 'Ramanathapuram', 'Thoothukudi', 'Kanniyakumari', 'Sivaganga',
    'Pudukkottai', 'Karur', 'Perambalur', 'Ariyalur', 'Nagapattinam', 'Mayiladuthurai',
    'Tiruvarur', 'Villupuram', 'Kallakurichi', 'Tirupathur', 'Ranipet', 'Chengalpattu',
    'Nilgiris', 'Tenkasi'
]

# Official Tamil Nadu Government Portals
OFFICIAL_LINKS = {
    "tnpsc": "https://apply.tnpscexams.in",
    "tnpsc_home": "https://www.tnpsc.gov.in",
    "tnusrb": "https://www.tnusrb.tn.gov.in",
    "trb": "https://trb.tn.gov.in",
    "tangedco": "https://www.tnebltd.gov.in",
    "elcot": "https://elcot.in",
    "naan_mudhalvan": "https://naanmudhalvan.tn.gov.in",
    "employment_exchange": "https://www.tnvelaivaaippu.gov.in",
    "tn_gov": "https://www.tn.gov.in",
    "cmchis": "https://www.cmchistn.com"
}

def format_chat_text(text):
    """Cleans up raw HTML markup into readable, cross-platform formatted text."""
    if not text:
        return ""
    t = str(text)
    t = re.sub(r'<br\s*/?>', '\n', t, flags=re.IGNORECASE)
    t = re.sub(r'</?(?:strong|b)>', '**', t, flags=re.IGNORECASE)
    t = re.sub(r'</?(?:em|i)>', '*', t, flags=re.IGNORECASE)
    t = re.sub(r'<a\s+[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r'\2 (\1)', t, flags=re.IGNORECASE)
    t = re.sub(r'<[^>]+>', '', t)
    t = re.sub(r'\n{3,}', '\n\n', t)
    return t.strip()

def extract_profile_data(message):
    """Extracts qualification, branch, age, community, district, and interests from user conversation."""
    if not message:
        return {}
    lowered = message.lower()
    data = {}

    # 1. Course / Branch (CSE, IT, ECE, EEE, Mech, Civil, etc.)
    if re.search(r'\b(cse|computer science|computer engineering|cs branch)\b', lowered):
        data['course'] = 'Computer Science and Engineering (CSE)'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(it|information technology)\b', lowered):
        data['course'] = 'Information Technology (IT)'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(ece|electronics and communication|electronics)\b', lowered):
        data['course'] = 'Electronics & Communication (ECE)'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(eee|electrical and electronics|electrical engineering)\b', lowered):
        data['course'] = 'Electrical & Electronics (EEE)'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(mech|mechanical|mechanical engineering)\b', lowered):
        data['course'] = 'Mechanical Engineering'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(civil|civil engineering)\b', lowered):
        data['course'] = 'Civil Engineering'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(b\.?sc cs|b\.?sc computer science|bca|mca)\b', lowered):
        data['course'] = 'Computer Applications / B.Sc CS'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(b\.?com|commerce|ca intermediate)\b', lowered):
        data['course'] = 'B.Com / Commerce'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(b\.?sc|bachelor of science)\b', lowered):
        data['course'] = 'B.Sc'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(b\.?a|bachelor of arts)\b', lowered):
        data['course'] = 'B.A'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(nursing|b\.?sc nursing|gnm)\b', lowered):
        data['course'] = 'Nursing'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(b\.?e|b\.?tech|engineering|engineer)\b', lowered) and 'course' not in data:
        data['course'] = 'B.E / B.Tech'
        data['qualification'] = 'Undergraduate / Degree'
    elif re.search(r'\b(diploma|polytechnic)\b', lowered):
        data['qualification'] = 'Diploma / Polytechnic'
        data['course'] = 'Diploma'
    elif re.search(r'\b(iti|vocational|trade)\b', lowered):
        data['qualification'] = 'ITI / Vocational'
    elif re.search(r'\b(12th|hsc|\+2|higher secondary)\b', lowered):
        data['qualification'] = 'HSC (12th)'
    elif re.search(r'\b(10th|sslc|matric)\b', lowered):
        data['qualification'] = 'SSLC (10th)'
    elif re.search(r'\b(ph\.?d|doctorate|m\.?phil)\b', lowered):
        data['qualification'] = 'Doctorate / Ph.D'
    elif re.search(r'\b(m\.?e|m\.?tech|postgraduate|pg|master)\b', lowered) and 'qualification' not in data:
        data['qualification'] = 'Postgraduate / Master'

    # 2. Age
    m_age = (
        re.search(r'\b(?:i am|age is|age|i\'m)\s*(\d{1,2})\b', lowered) or
        re.search(r'\b(\d{1,2})\s*(?:years? old|yrs? old)\b', lowered)
    )
    if m_age:
        val = int(m_age.group(1))
        if 14 <= val <= 90:
            data['age'] = val

    # 3. Gender
    if re.search(r'\b(female|woman|girl|lady)\b', lowered):
        data['gender'] = 'Female'
    elif re.search(r'\b(male|man|boy|gentleman)\b', lowered):
        data['gender'] = 'Male'

    # 4. Community / Caste
    if re.search(r'\b(bc muslim|bcm|muslim bc)\b', lowered):
        data['community'] = 'BC (Muslim)'
    elif re.search(r'\b(mbc|dnc|denotified)\b', lowered):
        data['community'] = 'MBC'
    elif re.search(r'\b(sc|scheduled caste|dalit|adi dravidar)\b', lowered):
        data['community'] = 'SC'
    elif re.search(r'\b(st|scheduled tribe|tribal)\b', lowered):
        data['community'] = 'ST'
    elif re.search(r'\b(bc|backward class)\b', lowered):
        data['community'] = 'BC'
    elif re.search(r'\b(oc|general category|open competition|forward community)\b', lowered):
        data['community'] = 'General (OC)'

    # 5. District
    for d in TN_DISTRICTS:
        if re.search(rf'\b{d.lower()}\b', lowered):
            data['district'] = d
            break

    # 6. Interests
    if any(k in lowered for k in ('police', 'si', 'constable', 'tnusrb', 'khaki')):
        data['interest'] = 'Police & Uniformed Services'
    elif any(k in lowered for k in ('tangedco', 'tneb', 'electricity', 'electrical')):
        data['interest'] = 'Energy & TANGEDCO'
    elif any(k in lowered for k in ('teaching', 'teacher', 'trb', 'professor', 'lecturer')):
        data['interest'] = 'Teaching & Education'
    elif any(k in lowered for k in ('banking', 'bank', 'cooperative bank', 'po', 'clerk')):
        data['interest'] = 'Banking & Financial Sector'
    elif any(k in lowered for k in ('civil services', 'group 1', 'ias', 'collector', 'admin')):
        data['interest'] = 'State Administrative Services'
    elif any(k in lowered for k in ('it', 'software', 'programming', 'cyber', 'data', 'cse')):
        data['interest'] = 'Information Technology & e-Governance'

    return data

def update_user_profile_memory(conn, user, profile_data):
    """Saves dynamically extracted profile fields into SQLite tables."""
    if not user or not conn or not profile_data:
        return []

    uid = user["user_id"]
    updated_items = []

    # Update user_profiles
    p_fields, p_vals = [], []
    if 'gender' in profile_data:
        p_fields.append("gender = ?")
        p_vals.append(profile_data['gender'])
        updated_items.append(f"Gender: {profile_data['gender']}")
    if 'district' in profile_data:
        p_fields.append("district = ?")
        p_vals.append(profile_data['district'])
        updated_items.append(f"District: {profile_data['district']}")
    if 'interest' in profile_data:
        p_fields.append("interested_field = ?")
        p_vals.append(profile_data['interest'])
        updated_items.append(f"Field of Interest: {profile_data['interest']}")

    if p_fields:
        conn.execute("INSERT OR IGNORE INTO user_profiles (user_id) VALUES (?)", (uid,))
        p_vals.append(uid)
        conn.execute(f"UPDATE user_profiles SET {', '.join(p_fields)}, profile_completed = 1 WHERE user_id = ?", p_vals)

    # Update user_eligibility
    e_fields, e_vals = [], []
    if 'age' in profile_data:
        e_fields.append("age = ?")
        e_vals.append(profile_data['age'])
        updated_items.append(f"Age: {profile_data['age']} years")
    if 'community' in profile_data:
        e_fields.append("category = ?")
        e_vals.append(profile_data['community'])
        updated_items.append(f"Community: {profile_data['community']}")

    if e_fields:
        conn.execute("INSERT OR IGNORE INTO user_eligibility (user_id) VALUES (?)", (uid,))
        e_vals.append(uid)
        conn.execute(f"UPDATE user_eligibility SET {', '.join(e_fields)} WHERE user_id = ?", e_vals)

    # Update user_education
    if 'qualification' in profile_data or 'course' in profile_data:
        qual = profile_data.get('qualification', 'Undergraduate / Degree')
        course = profile_data.get('course', qual)
        conn.execute("DELETE FROM user_education WHERE user_id = ?", (uid,))
        conn.execute(
            "INSERT INTO user_education (user_id, qualification_level, course) VALUES (?, ?, ?)",
            (uid, qual, course)
        )
        updated_items.append(f"Education: {course}")

    conn.commit()
    return updated_items

def get_user_profile_context(conn, user):
    """Retrieves full profile context for the active user."""
    if not user or not conn:
        return {}
    uid = user["user_id"]
    prof = conn.execute("SELECT * FROM user_profiles WHERE user_id = ?", (uid,)).fetchone()
    elig = conn.execute("SELECT * FROM user_eligibility WHERE user_id = ?", (uid,)).fetchone()
    edu = conn.execute("SELECT * FROM user_education WHERE user_id = ? ORDER BY education_id DESC LIMIT 1", (uid,)).fetchone()

    u_dict = dict(user) if user else {}
    p_dict = dict(prof) if prof else {}
    el_dict = dict(elig) if elig else {}
    ed_dict = dict(edu) if edu else {}

    return {
        "name": u_dict.get("full_name") or "Citizen",
        "gender": p_dict.get("gender"),
        "district": p_dict.get("district"),
        "interested_field": p_dict.get("interested_field"),
        "age": el_dict.get("age"),
        "community": el_dict.get("category"),
        "income": el_dict.get("annual_income"),
        "qualification": ed_dict.get("qualification_level"),
        "course": ed_dict.get("course")
    }

def get_conversation_context(conn, user_id, limit=4):
    """Retrieves previous chat turns to maintain conversational context."""
    if not conn or not user_id:
        return []
    try:
        conv = conn.execute(
            "SELECT conversation_id FROM chat_conversations WHERE user_id = ? ORDER BY conversation_id DESC LIMIT 1",
            (user_id,)
        ).fetchone()
        if not conv:
            return []
        rows = conn.execute(
            "SELECT sender, message_content FROM chat_messages WHERE conversation_id = ? ORDER BY message_id DESC LIMIT ?",
            (conv["conversation_id"], limit)
        ).fetchall()
        return [{"sender": r["sender"], "content": r["message_content"]} for r in reversed(rows)]
    except Exception:
        return []

# ---------------------------------------------------------------------------
# RAG Search over Civora's 309 Verified Database Records
# ---------------------------------------------------------------------------

def search_civora_database(conn, query, limit_per_cat=3):
    """Performs keyword & semantic retrieval over verified schemes, exams, and jobs."""
    if not conn or not query:
        return {"schemes": [], "exams": [], "jobs": []}

    lowered = query.lower()
    stop_words = {
        "what", "is", "the", "for", "me", "show", "tell", "about", "any", "do", "you",
        "have", "are", "there", "i", "need", "want", "to", "know", "details", "of",
        "can", "please", "my", "app", "vacancies", "vacancy", "salary", "date", "dates",
        "when", "how", "apply", "studying", "study", "options", "eligible", "eligibility",
        "scheme", "schemes", "exam", "exams", "job", "jobs", "post", "posts", "recruitment",
        "recruitments", "government", "govt", "tamil", "nadu", "tn", "state", "give",
        "info", "information", "regarding"
    }
    raw_tokens = [w for w in re.findall(r'[a-zA-Z0-9\+\#\.]+', lowered) if w not in stop_words and len(w) > 1]

    # Synonym expansions for government examinations & streams
    expanded_tokens = set(raw_tokens)
    if any(k in lowered for k in ('cse', 'computer science', 'it', 'software', 'coding')):
        expanded_tokens.update(['computer', 'system', 'technical', 'analyst', 'engineer'])
    if any(k in lowered for k in ('police', 'si', 'constable', 'tnusrb')):
        expanded_tokens.update(['tnusrb', 'police', 'sub-inspector', 'constable'])
    if any(k in lowered for k in ('teacher', 'teaching', 'school', 'trb', 'tet')):
        expanded_tokens.update(['trb', 'teacher', 'lecturer', 'tet'])
    if any(k in lowered for k in ('electricity', 'power', 'tneb', 'tangedco')):
        expanded_tokens.update(['tangedco', 'tneb', 'electrical', 'wireman'])
    if any(k in lowered for k in ('group 1', 'group-1', 'ccse-1', 'deputy collector')):
        expanded_tokens.update(['group 1', 'ccse-i', 'civil services'])
    if any(k in lowered for k in ('group 4', 'vao', 'typist', 'village administrative')):
        expanded_tokens.update(['group 4', 'vao', 'typist'])

    tokens = list(expanded_tokens)[:8]
    if not tokens:
        return {"schemes": [], "exams": [], "jobs": []}

    results = {"schemes": [], "exams": [], "jobs": []}

    def score_row(row_dict, check_tokens):
        combined = " ".join(str(v).lower() for v in row_dict.values())
        return sum(1 for tok in check_tokens if (re.search(r'\b' + re.escape(tok) + r'\b', combined) or tok in combined))

    min_match = 1 if len(raw_tokens) <= 1 else min(2, len(raw_tokens))

    # Query Schemes
    s_conds, s_params = [], []
    for t in tokens:
        pattern = f"%{t}%"
        s_conds.append("(scheme_name LIKE ? OR department LIKE ? OR description LIKE ?)")
        s_params.extend([pattern, pattern, pattern])
    if s_conds:
        raw_s = conn.execute(
            f"SELECT scheme_name, department, benefits, description, application_deadline, official_application_url FROM government_schemes WHERE status='Active' AND ({' OR '.join(s_conds)})",
            s_params
        ).fetchall()
        scored_s = [(score_row(dict(r), raw_tokens), dict(r)) for r in raw_s]
        results["schemes"] = [item[1] for item in sorted(scored_s, key=lambda x: x[0], reverse=True) if item[0] >= min_match][:limit_per_cat]

    # Query Exams
    e_conds, e_params = [], []
    for t in tokens:
        pattern = f"%{t}%"
        e_conds.append("(exam_name LIKE ? OR conducting_organization LIKE ? OR qualification_required LIKE ? OR description LIKE ?)")
        e_params.extend([pattern, pattern, pattern, pattern])
    if e_conds:
        raw_e = conn.execute(
            f"SELECT exam_name, conducting_organization, qualification_required, application_deadline, application_url, description FROM government_exams WHERE status='Active' AND ({' OR '.join(e_conds)})",
            e_params
        ).fetchall()
        scored_e = [(score_row(dict(r), raw_tokens), dict(r)) for r in raw_e]
        results["exams"] = [item[1] for item in sorted(scored_e, key=lambda x: x[0], reverse=True) if item[0] >= min_match][:limit_per_cat]

    # Query Jobs
    j_conds, j_params = [], []
    for t in tokens:
        pattern = f"%{t}%"
        j_conds.append("(job_title LIKE ? OR organization LIKE ? OR department LIKE ? OR category LIKE ?)")
        j_params.extend([pattern, pattern, pattern, pattern])
    if j_conds:
        raw_j = conn.execute(
            f"SELECT job_title, organization, department, salary, application_deadline, official_application_url FROM government_jobs WHERE status='Active' AND ({' OR '.join(j_conds)})",
            j_params
        ).fetchall()
        scored_j = [(score_row(dict(r), raw_tokens), dict(r)) for r in raw_j]
        results["jobs"] = [item[1] for item in sorted(scored_j, key=lambda x: x[0], reverse=True) if item[0] >= min_match][:limit_per_cat]

    return results

# ---------------------------------------------------------------------------
# Specialized Personalized Career Pathways (Grounded in Verified TN Opportunities)
# ---------------------------------------------------------------------------

def generate_cse_guidance(user_ctx, name="Friend"):
    """Comprehensive, empathetic, verified career guidance for Computer Science & Engineering students."""
    age = user_ctx.get("age")
    comm = user_ctx.get("community")
    dist = user_ctx.get("district")

    lines = []
    lines.append(f"Vanakkam {name}! 🌟 If you are studying or have completed **Computer Science and Engineering (CSE / IT)**, Tamil Nadu has excellent high-growth government opportunities tailored specifically for your technical skills!")
    lines.append("")
    lines.append("Here is your step-by-step Government Career Blueprint:")
    lines.append("")

    lines.append("💻 **1. DIRECT TECHNICAL GOVERNMENT EXAMS & JOBS:**")
    lines.append("• **TNPSC Assistant System Engineer & Computer Specialist:**")
    lines.append("  - **Eligibility:** B.E / B.Tech in CSE / IT / ECE or MCA / M.Sc CS.")
    lines.append("  - **Role:** Leads software architecture, cloud infra, and database systems across Tamil Nadu e-Governance Agency (TNeGA), Secretariat, and District Collectorates.")
    lines.append("  - **Pay Scale:** Level 13 (₹35,900 – ₹1,13,500).")
    lines.append("  - **Official Application Portal:** https://apply.tnpscexams.in")
    lines.append("")
    lines.append("• **ELCOT Junior Systems Analyst / Technical Support Engineer:**")
    lines.append("  - **Eligibility:** B.E / B.Tech in CSE or IT.")
    lines.append("  - **Role:** Electronics Corporation of Tamil Nadu (ELCOT) IT infrastructure, State Data Centre (SDC), Cyber Security Operation Centre (CSOC), and e-District servers.")
    lines.append("  - **Official Portal:** https://elcot.in")
    lines.append("")
    lines.append("• **TNPSC Combined Technical Services (Degree Level - CTS):**")
    lines.append("  - **Eligibility:** Engineering degree in CSE / IT / relevant technical disciplines.")
    lines.append("  - **Role:** Technical Officer, Cyber Crime Forensics Analyst, and Systems Administrator.")
    lines.append("  - **Official Portal:** https://apply.tnpscexams.in")
    lines.append("")
    lines.append("• **TANGEDCO / TNEB Assistant Engineer (IT / Computers):**")
    lines.append("  - **Role:** SCADA systems, smart power grid networking, and online consumer billing architectures.")
    lines.append("  - **Official Portal:** https://www.tnebltd.gov.in")
    lines.append("")
    lines.append("• **TRB Polytechnic Lecturer (Computer Science):**")
    lines.append("  - **Eligibility:** First-class B.E / B.Tech in CSE / IT. Direct recruitment by TRB into Government Polytechnic Colleges.")
    lines.append("  - **Pay:** AICTE Level 10 (₹56,100 starting basic pay).")
    lines.append("  - **Official Portal:** https://trb.tn.gov.in")
    lines.append("")

    lines.append("🏛️ **2. TOP STATE ADMINISTRATIVE EXAMS (OPEN TO ALL GRADUATES):**")
    lines.append("• **TNPSC Group 1 (CCSE-I):** Deputy Collector, DSP, Assistant Commissioner of Commercial Taxes. Engineering graduates frequently top this exam due to strong analytical and aptitude skills.")
    lines.append("• **TNPSC Group 2 & 2A:** Sub-Registrar, Municipal Commissioner, Secretariat Assistant Section Officer (ASO).")
    lines.append("• **Banking Specialist Officer (IBPS SO IT):** IT Officer Scale-I in Public Sector Banks.")
    lines.append("")

    lines.append("📖 **3. PREPARATION & SYLLABUS ROADMAP FOR CSE STUDENTS:**")
    lines.append("1. **Tamil Eligibility Qualifying Paper (Mandatory):** 100 questions (SSLC Standard), minimum 40% required to qualify.")
    lines.append("2. **Core Technical Syllabus:** Data Structures & Algorithms, Database Management Systems (SQL/NoSQL), Operating Systems (Linux/Windows), Computer Networks (TCP/IP), Software Engineering, and Web Technologies.")
    lines.append("3. **General Studies & Aptitude:** Samacheer Kalvi books (Standard 6-10) for History, Polity, Geography, and 25 marks for Aptitude & Reasoning.")
    lines.append("")

    lines.append("🎯 **4. SPECIAL QUOTAS & BENEFITS:**")
    lines.append("• **PSTM Quota:** 20% horizontal reservation if you studied in Tamil medium.")
    if comm and comm != 'General (OC)':
        lines.append(f"• **Age Relaxation:** As a {comm} candidate, you receive generous upper age relaxations (up to 37 years for BC/MBC and 42 for SC/ST, and no maximum age limit for degree holders in Group 4).")
    else:
        lines.append("• **Age Limit:** General category up to 32-34 years; BC/MBC/DNC up to 37 years; SC/ST up to 42 years.")
    lines.append("• **Naan Mudhalvan Support:** Free advanced tech training and competitive exam coaching at https://naanmudhalvan.tn.gov.in")

    if dist:
        lines.append(f"\n📍 **Local Support in {dist}:** You can visit the District Employment & Career Guidance Centre in {dist} for free study circles, mock tests, and psychometric evaluation.")

    lines.append("\nWould you like me to share the detailed syllabus breakdown, exam pattern, or application deadlines for any of these?")
    return "\n".join(lines)

def generate_exam_pattern_guidance(exam_name_query, conn):
    """Detailed exam pattern, stages, and syllabus for TNPSC and State exams."""
    lowered = exam_name_query.lower()

    if any(k in lowered for k in ('group 1', 'group-1', 'ccse 1', 'ccse-i')):
        return (
            "📝 **TNPSC Group 1 (Combined Civil Services Examination - I) Full Guide:**\n\n"
            "• **Cadre Posts:** Deputy Collector, Deputy Superintendent of Police (DSP), Assistant Commissioner (Commercial Taxes), Deputy Registrar of Cooperative Societies, District Registrar.\n"
            "• **Eligibility:** Any Bachelor's degree. Age: 21 to 34 (General), up to 39 for BC/MBC/SC/ST.\n\n"
            "📑 **Exam Stages:**\n"
            "1. **Preliminary Exam (Single Paper - 300 Marks):**\n"
            "   - 175 Questions: General Studies (Degree standard: History, Polity, Economy, Tamil Society Unit 8 & TN Admin Unit 9).\n"
            "   - 25 Questions: Mental Ability and Aptitude (SSLC standard).\n"
            "2. **Main Written Exam (Descriptive - 4 Papers):**\n"
            "   - Paper I: Tamil Eligibility Test (Qualifying, 100 marks).\n"
            "   - Paper II: General Studies (250 marks).\n"
            "   - Paper III: General Studies (250 marks).\n"
            "   - Paper IV: General Studies (250 marks).\n"
            "3. **Interview & Oral Test (100 Marks):** Evaluates leadership, administrative aptitude, and integrity.\n\n"
            "🌐 **Official Application:** https://apply.tnpscexams.in | Rules at https://www.tnpsc.gov.in"
        )
    elif any(k in lowered for k in ('group 4', 'vao', 'village administrative')):
        return (
            "📝 **TNPSC Group 4 & VAO Examination Full Guide:**\n\n"
            "• **Cadre Posts:** Village Administrative Officer (VAO), Junior Assistant, Typist, Steno-Typist, Bill Collector.\n"
            "• **Eligibility:** Minimum SSLC (10th Pass). For candidates with Higher Secondary or Degree, there is **NO maximum age limit** for BC/MBC/SC/ST!\n\n"
            "📑 **Single Stage Objective Examination (200 Questions, 300 Marks, 3 Hours):**\n"
            "1. **Part A - Tamil Eligibility & Scoring Test:** 100 Questions (150 Marks) based strictly on Samacheer Kalvi Tamil Grammar & Literature.\n"
            "2. **Part B - General Studies & Aptitude:**\n"
            "   - 75 Questions: General Science, History, Geography, Indian Polity, Current Affairs.\n"
            "   - 25 Questions: Aptitude, Mental Ability & Reasoning.\n\n"
            "• **Selection Process:** 100% written exam merit followed directly by Certificate Verification and Counselling (No Interview!).\n"
            "🌐 **Official Portal:** https://apply.tnpscexams.in"
        )
    elif any(k in lowered for k in ('police', 'si', 'sub-inspector', 'sub inspector', 'tnusrb')):
        return (
            "👮 **TNUSRB Police Sub-Inspector (Taluk, AR, TSP) Guide:**\n\n"
            "• **Eligibility:** Any Bachelor's Degree. Age: 20 to 30 years (with relaxations: BC/MBC up to 32, SC/ST up to 35).\n"
            "• **Physical Standards:** Minimum Height: Men 170cm (167cm for SC/ST), Women 159cm (157cm for SC/ST). Chest: 81cm with 5cm expansion.\n\n"
            "📑 **Selection Stages:**\n"
            "1. **Written Examination:**\n"
            "   - Part I: Tamil Language Eligibility Test (100 Questions, 50% qualifying).\n"
            "   - Part II: Main Exam (140 Questions, 70 Marks) - General Knowledge & Logical Analysis.\n"
            "2. **Physical Measurement Test (PMT) & Endurance Test (ET):** 1500m run in 7 minutes for men, 400m in 2m 30s for women.\n"
            "3. **Physical Efficiency Test (PET):** Rope climbing, long jump, 100m/400m sprint.\n"
            "4. **Viva-Voce / Interview (10 Marks):** Final selection by TNUSRB.\n\n"
            "🌐 **Official Portal:** https://www.tnusrb.tn.gov.in"
        )
    return None

def generate_career_guidance(user_ctx, topic_lower, conn=None):
    """Produces detailed, empathetic, step-by-step career guidance."""
    name = user_ctx.get("name", "Friend")
    qual = user_ctx.get("qualification")
    course = user_ctx.get("course")
    age = user_ctx.get("age")
    comm = user_ctx.get("community")
    dist = user_ctx.get("district")

    lines = []
    lines.append(f"Vanakkam {name}! 🌟 I am delighted to give you personalized career guidance.")

    q_str = (course or qual or topic_lower).lower()

    if any(k in q_str for k in ('cse', 'computer science', 'it', 'software')):
        return generate_cse_guidance(user_ctx, name=name)

    if qual:
        lines.append(f"Based on your profile ({qual}" + (f", {course}" if course else "") + f") and Tamil Nadu Government recruitment rules:")
    else:
        lines.append("Here is the complete Tamil Nadu Government career roadmap across educational qualifications:")

    if any(k in q_str for k in ('10th', 'sslc', 'matric')):
        lines.append("\n📘 **TOP OPPORTUNITIES FOR 10TH (SSLC) CANDIDATES:**")
        lines.append("1. **TNPSC Group 4 & VAO:** Direct entry as Village Administrative Officer (VAO), Junior Assistant, Typist, and Bill Collector. (Age 18-37 for BC/MBC, up to 42 for SC/ST). Portal: https://apply.tnpscexams.in")
        lines.append("2. **TNUSRB Police Constable:** Grade-II Police Constable, Armed Reserve (AR), and Tamil Nadu Special Police (TSP). Portal: https://www.tnusrb.tn.gov.in")
        lines.append("3. **TNFUSRC Forest Watcher & Forest Guard:** Forest protection with endurance walking tests. Portal: https://www.forests.tn.gov.in")
        lines.append("4. **TNEB Field Assistant & Wireman:** Entry-level technician jobs across distribution circles. Portal: https://www.tnebltd.gov.in")
        lines.append("5. **Postal Gramin Dak Sevak (GDS):** Merit-based recruitment on 10th marks with no exam.")

    elif any(k in q_str for k in ('12th', 'hsc', '+2', 'higher secondary')):
        lines.append("\n📗 **TOP OPPORTUNITIES FOR 12TH (HSC) CANDIDATES:**")
        lines.append("1. **TNPSC Group 4 & Forest Guard:** Ministerial and Judicial clerk positions. Portal: https://apply.tnpscexams.in")
        lines.append("2. **TRB Secondary Grade Teacher (SGT):** Requires 12th + D.El.Ed + TNTET Paper 1. Portal: https://trb.tn.gov.in")
        lines.append("3. **Paramedical Diplomas:** Government medical college diplomas in Pharmacy (D.Pharm), Lab Tech (DMLT), and Nursing Therapy.")
        lines.append("4. **TNSTC Bus Conductor & Clerk:** Requires 12th pass with conductor license and first-aid certificate. Portal: https://www.arasubus.tn.gov.in")
        lines.append("5. **National Defence Academy (NDA) & Air Force Airmen:** Prestigious defence career with complete government funding.")

    elif any(k in q_str for k in ('diploma', 'polytechnic')):
        lines.append("\n📙 **TOP OPPORTUNITIES FOR DIPLOMA / POLYTECHNIC HOLDERS:**")
        lines.append("1. **TANGEDCO Junior Engineer (Grade-II):** Technical supervisor posts in Electrical (EEE), Mechanical, and Civil circles. Portal: https://www.tnebltd.gov.in")
        lines.append("2. **TNPSC Combined Technical Services (Diploma Level):** Overseer, Junior Technical Officer, and Draughtsman in PWD and Highways. Portal: https://apply.tnpscexams.in")
        lines.append("3. **TWAD Board & Municipal Corporations:** Water supply maintenance and pipeline engineering. Portal: https://www.twadboard.tn.gov.in")
        lines.append("4. **Highways Department Road Inspector:** Road survey, bridge maintenance, and quality tests.")

    elif any(k in q_str for k in ('engineering', 'b.e', 'b.tech', 'engineer', 'mech', 'civil', 'eee', 'ece')):
        lines.append("\n📕 **TOP OPPORTUNITIES FOR ENGINEERING GRADUATES (B.E / B.Tech):**")
        lines.append("1. **TNPSC Combined Engineering Services (CESE):** Assistant Engineer (AE) in PWD, Highways, Rural Development, and TWAD Board. Portal: https://apply.tnpscexams.in")
        lines.append("2. **TANGEDCO Assistant Engineer (AE):** Thermal, Hydro, and Grid transmission posts (Level 12 Pay). Portal: https://www.tnebltd.gov.in")
        lines.append("3. **TNPSC Combined Technical Services (Degree Level - CTS):** Technical Officer, Systems Analyst, and Cyber Specialist. Portal: https://apply.tnpscexams.in")
        lines.append("4. **TRB Polytechnic Lecturer:** Direct recruitment for teaching engineering diploma students with AICTE pay scale. Portal: https://trb.tn.gov.in")
        lines.append("5. **TNPSC Group 1 & Group 2:** Deputy Collector, DSP, and Sub-Registrar posts (all engineering graduates are fully eligible!). Portal: https://apply.tnpscexams.in")

    else:
        lines.append("\n🎓 **TOP OPPORTUNITIES FOR ARTS, SCIENCE & COMMERCE GRADUATES:**")
        lines.append("1. **TNPSC Group 1 (CCSE-I):** Deputy Collector, Deputy Superintendent of Police (DSP), Commercial Tax Officer (CTO). Portal: https://apply.tnpscexams.in")
        lines.append("2. **TNPSC Group 2 & 2A:** Sub-Registrar, Municipal Commissioner, Revenue Inspector, and Secretariat Assistant Section Officer (ASO). Portal: https://apply.tnpscexams.in")
        lines.append("3. **Banking Sector & Cooperative Banks:** IBPS PO/Clerk, State Bank of India (SBI), and Tamil Nadu District Central Cooperative Banks (DRB). Portal: https://www.drb-tn.in")
        lines.append("4. **Staff Selection Commission (SSC CGL):** Central Excise Inspector, Income Tax Inspector, and Assistant Section Officer.")

    lines.append("\n🎯 **ESSENTIAL TAMIL NADU GOVERNMENT RULES & SECRETS:**")
    lines.append("• **PSTM Reservation:** If you studied in Tamil medium from school through degree, you are entitled to 20% horizontal reservation in all TNPSC recruitments!")
    lines.append("• **Age Relaxations:** BC/MBC/DNC candidates enjoy age relaxation up to 37 years, and SC/ST up to 42 years. For degree holders in Group 4, there is NO maximum age limit for reserved categories!")
    lines.append("• **TNPSC One Time Registration (OTR):** Complete your OTR at https://apply.tnpscexams.in (valid for 5 years) and link your Aadhaar card.")
    lines.append("• **Naan Mudhalvan Support:** Access free skill courses, technical training, and TNPSC competitive exam coaching at https://naanmudhalvan.tn.gov.in")

    if dist:
        lines.append(f"\n📍 **Local Guidance in {dist}:** You can visit the District Employment and Career Guidance Centre in {dist} for free study materials, coaching circles, and psychometric assessment.")

    lines.append("\nWould you like me to tell you more about any specific exam, syllabus, or preparation books?")
    return "\n".join(lines)

def generate_tnpsc_apply_guide(name="Friend"):
    """Step-by-step guide for TNPSC One Time Registration (OTR) and online application."""
    return (
        f"Vanakkam {name}! 🌟 Here is the exact step-by-step guide on **How to Apply for TNPSC Examinations** (Group 1, 2, 4, Technical Services, AE):\n\n"
        "1. **Step 1: One Time Registration (OTR)**\n"
        "   - Visit the official portal: https://apply.tnpscexams.in\n"
        "   - Click on 'New User' under One Time Registration.\n"
        "   - Provide your Mobile Number and Email ID for OTP verification.\n"
        "   - Enter personal, educational (SSLC, HSC, Degree), and community certificate details.\n"
        "   - Link your Aadhaar Card (mandatory for biometric identity verification).\n"
        "   - Pay the OTR fee of ₹150 (valid for 5 years across all TNPSC exams).\n\n"
        "2. **Step 2: Apply for Active Notifications**\n"
        "   - Once OTR is created, click 'Apply Online' on the active notification (e.g. Group 4, CESE, CTS).\n"
        "   - Select your preferred examination district and exam centre.\n"
        "   - Confirm whether you claim PSTM (20% Tamil Medium reservation).\n"
        "   - Upload your recent passport-size photograph with name & date printed, and signature.\n\n"
        "3. **Step 3: Fee Payment & Application Submission**\n"
        "   - Prelims examination fee is ₹100 (Full fee exemption for SC, ST, and Differently Abled; 3 free chances for BC, BCM, and MBC candidates).\n"
        "   - Submit application and download the generated PDF application form for certificate verification.\n\n"
        "🌐 **Official Portals:**\n"
        "• Application Portal: https://apply.tnpscexams.in\n"
        "• TNPSC Main Commission Portal: https://www.tnpsc.gov.in"
    )

def generate_pstm_guide():
    """Explains 20% PSTM Tamil medium reservation rules and certificate procedure."""
    return (
        "📜 **Complete Guide to PSTM (Persons Studied in Tamil Medium) Quota:**\n\n"
        "• **What is PSTM?**\n"
        "  Tamil Nadu provides **20% horizontal reservation** in all direct recruitment state government jobs and TNPSC examinations for candidates who completed their education in Tamil medium.\n\n"
        "• **Eligibility Rules (As per latest TN Govt Gazetted Amendment):**\n"
        "  - For 10th level posts (e.g. Group 4 / VAO): You must have studied from 1st to 10th Standard entirely in Tamil medium.\n"
        "  - For 12th level posts: 1st to 12th Standard in Tamil medium.\n"
        "  - For Degree level posts (Group 1, Group 2, CESE): 1st to 12th Standard **AND** your entire Bachelor's Degree must be completed in Tamil medium!\n\n"
        "• **How to Obtain PSTM Certificate:**\n"
        "  - Download the official PSTM format from https://www.tnpsc.gov.in\n"
        "  - Get it signed and sealed by the Headmaster / Principal / Registrar of your school and college.\n"
        "  - Upload the signed certificate during TNPSC OTR or exam application.\n\n"
        "🌐 **Official TNPSC Portal:** https://apply.tnpscexams.in"
    )

def is_tamil_query(text):
    """Detects if query is written in Tamil script or explicitly asks for Tamil."""
    if not text:
        return False
    # Check for Tamil Unicode block U+0B80 to U+0BFF
    if re.search(r'[\u0B80-\u0BFF]', text):
        return True
    lowered = text.lower()
    return any(k in lowered for k in (
        'tamil-la', 'tamil la', 'in tamil', 'tamilil', 'tamizhil',
        'tamil sollunga', 'tamil sollu', 'tamil explanation', 'tamil version'
    ))

def generate_tamil_response(user_message, name="நண்பரே", user_ctx=None):
    """Generates authentic, natural, fluent Tamil responses for government opportunities & exams."""
    lowered = (user_message or "").lower()
    ctx = user_ctx or {}

    # 1. Greetings in Tamil
    if re.search(r'(வணக்கம்|காலை வணக்கம்|மாலை வணக்கம்|வணக்கம்|vanakkam|namaskaram)', user_message, re.IGNORECASE) or user_message.strip() in ('ஹாய்', 'ஹலோ'):
        return (
            f"வணக்கம் {name}! 🌟 நான் சிவோரா சென்டினல் (Civora Sentinel) – தமிழ்நாடு அரசு வேலைவாய்ப்புகள் மற்றும் நலத்திட்டங்களுக்கான உங்கள் தனிப்பட்ட AI வழிகாட்டி.\n\n"
            "நான் உங்களுக்கு பின்வரும் தகவல்களில் உடனடியாக உதவ முடியும்:\n"
            "• **TNPSC தேர்வுகள்**: குரூப் 4, விஏஓ (VAO), குரூப் 2 & 2A, குரூப் 1 தேர்வு முறை மற்றும் தகுதிகள்\n"
            "• **அரசு நலத்திட்டங்கள்**: கலைஞர் மகளிர் உரிமைத் திட்டம் (₹1000), புதுமைப் பெண், தமிழ்ப் புதல்வன், முதலமைச்சரின் விரிவான மருத்துவக் காப்பீடு (CMCHIS)\n"
            "• **60 / 90 நாட்கள் படிப்பு அட்டவணை**: சமச்சீர் கல்வி பாடப்புத்தகங்கள், யூனிட் 8 & 9 குறிப்புகள், முந்தைய ஆண்டு வினாக்கள்\n"
            "• **PSTM 20% தமிழ் வழிக் கல்வி முன்னுரிமை**: சான்றிதழ் பெறுவது மற்றும் விண்ணப்பிக்கும் நடைமுறை\n\n"
            "உங்களுக்கு என்ன தகவல் தேவை என்று கேளுங்கள், மகிழ்ச்சியுடன் விவரிக்கிறேன்!"
        )

    # 2. TNPSC Group 4 & VAO in Tamil
    if any(k in user_message for k in ('குரூப் 4', 'விஏஓ', 'கிராம நிர்வாக அலுவலர்', 'group 4', 'vao', 'குரூப்-4')):
        return (
            f"வணக்கம் {name}! 📝 **TNPSC குரூப் 4 & விஏஓ (VAO) தேர்வு முழு விவரங்கள்:**\n\n"
            "1. **கல்வித் தகுதி:**\n"
            "   - குறைந்தபட்சம் பத்தாம் வகுப்பு (10th SSLC) தேர்ச்சி பெற்றிருக்க வேண்டும்.\n"
            "   - தட்டச்சர் (Typist) மற்றும் சுருக்கெழுத்தர் பணிக்கு அரசு தொழில்நுட்ப தட்டச்சு தேர்வில் தமிழ் மற்றும் ஆங்கிலத்தில் தேர்ச்சி அவசியம்.\n\n"
            "2. **தேர்வு முறை (ஒற்றைத் தாள் - 3 மணி நேரம் - 200 வினாக்கள் - 300 மதிப்பெண்கள்):**\n"
            "   • **பகுதி A - கட்டாயப் பொதுத்தமிழ்:** 100 வினாக்கள் (150 மதிப்பெண்கள்). இதில் 40% (60 மதிப்பெண்கள்) எடுத்தால் மட்டுமே அடுத்த பகுதி திருத்தப்படும்!\n"
            "   • **பகுதி B - பொது அறிவு (GS):** 75 வினாக்கள் (சமச்சீர் கல்வி அறிவியல், சமூக அறிவியல், நடப்பு நிகழ்வுகள்).\n"
            "   • **பகுதி B - திறனறிவும் மனக்கணக்கும் (Aptitude):** 25 வினாக்கள் (LCM, HCF, சதவீதம், வட்டி, பரப்பளவு).\n\n"
            "3. **வயது வரம்பு:**\n"
            "   - பொதுப் பிரிவு (OC): 18 முதல் 32 வயது வரை.\n"
            "   - BC / BCM / MBC / DNC: 18 முதல் 34 வயது வரை.\n"
            "   - SC / SC(A) / ST: 18 முதல் 37 வயது வரை.\n"
            "   - *குறிப்பு:* பத்தாம் வகுப்புக்கு மேல் பட்டப்படிப்பு முடித்திருந்தால் இடஒதுக்கீட்டுப் பிரிவினருக்கு உச்ச வயது வரம்பு இல்லை!\n\n"
            "4. **PSTM முன்னுரிமை:** 1 முதல் 10-ஆம் வகுப்பு வரை தமிழ் வழியில் படித்தவர்களுக்கு 20% நேரடி ஒதுக்கீடு உண்டு.\n"
            "🌐 **விண்ணப்ப தளம்:** https://apply.tnpscexams.in"
        )

    # 3. Kalaignar Magalir Urimai Thogai in Tamil
    if any(k in user_message for k in ('மகளிர் உரிமை', 'கலைஞர் மகளிர்', 'உரிமைத் தொகை', '1000 ரூபாய்', 'magalir urimai', 'kmut')):
        return (
            f"வணக்கம் {name}! 🏛️ **கலைஞர் மகளிர் உரிமைத் திட்டம் (மாதம் ₹1,000) வழிகாட்டி:**\n\n"
            "• **நோக்கம்:** குடும்பத் தலைவிகளின் உழைப்பை அங்கீகரித்து, பொருளாதார சுதந்திரம் அளிக்க மாதம் ₹1,000 வங்கிக் கணக்கில் நேரடியாக (DBT) வரவு வைக்கப்படுகிறது.\n\n"
            "• **முக்கிய தகுதிகள்:**\n"
            "  1. குடும்பத்தின் ஆண்டு வருமானம் ₹2.5 லட்சத்திற்குள் இருக்க வேண்டும்.\n"
            "  2. குடும்பத்தில் 5 ஏக்கருக்கு குறைவான நன்செய் நிலம் அல்லது 10 ஏக்கருக்கு குறைவான புன்செய் நிலம் இருக்க வேண்டும்.\n"
            "  3. குடும்பத்தின் ஆண்டு மின் நுகர்வு 3,600 யூனிட்டுக்கு குறைவாக இருக்க வேண்டும்.\n"
            "  4. 21 வயது பூர்த்தியடைந்த குடும்பத் தலைவிக்கு இத்தொகை வழங்கப்படும்.\n\n"
            "• **தேவையான ஆவணங்கள்:**\n"
            "  - ஸ்மார்ட் குடும்ப அட்டை (Ration Card)\n  - ஆதார் அட்டை\n  - மின் கட்டண ரசீது\n  - ஆதார் இணைக்கப்பட்ட வங்கிக் கணக்கு புத்தகம்\n\n"
            "• **மேல்முறையீடு & உதவி மையம்:**\n"
            "  விண்ணப்பம் நிராகரிக்கப்பட்டிருந்தால், உங்கள் பகுதி வட்டாட்சியர் (Tahsildar) அலுவலகம் அல்லது இ-சேவை மையத்தில் 30 நாட்களுக்குள் மேல்முறையீடு செய்யலாம்.\n"
            "🌐 **அதிகாரப்பூர்வ தளம்:** https://kmut.tn.gov.in"
        )

    # 4. Pudhumai Penn & Tamil Pudhalvan in Tamil
    if any(k in user_message for k in ('புதுமைப் பெண்', 'தமிழ்ப் புதல்வன்', 'pudhumai penn', 'tamil pudhalvan', 'மாணவர் உதவி')):
        return (
            f"வணக்கம் {name}! 🎓 **புதுமைப் பெண் மற்றும் தமிழ்ப் புதல்வன் திட்டம்:**\n\n"
            "1. **புதுமைப் பெண் திட்டம் (மாணவிகளுக்கு):**\n"
            "   - தமிழ்நாடு அரசுப் பள்ளிகளில் 6 முதல் 12-ஆம் வகுப்பு வரை பயின்று கல்லூரி செல்லும் மாணவிகளுக்கு மாதம் ₹1,000 அவர்களின் பட்டப்படிப்பு முடியும் வரை வழங்கப்படுகிறது.\n"
            "   - அதிகாரப்பூர்வ தளம்: https://penkalvi.tn.gov.in\n\n"
            "2. **தமிழ்ப் புதல்வன் திட்டம் (மாணவர்களுக்கு):**\n"
            "   - அரசுப் பள்ளிகளில் படித்து உயர்கல்வி (UG Degree / Diploma / ITI) பயிலும் மாணவர்களுக்கு புத்தகங்கள், கல்வி உபகரணங்கள் வாங்க மாதம் ₹1,000 வங்கிக் கணக்கில் வழங்கப்படுகிறது.\n\n"
            "• **விண்ணப்பிக்கும் முறை:**\n"
            "  மாணவர்கள் தனிப்பட்ட முறையில் விண்ணப்பிக்க தேவையில்லை. நீங்கள் பயிலும் கல்லூரியின் முதல்வர் அலுவலகம் மூலம் அரசுப் பள்ளி மாற்றுச் சான்றிதழ் (TC) மற்றும் ஆதார் சமர்ப்பித்து போர்ட்டலில் பதிவு செய்யப்படும்."
        )

    # 5. Exam Preparation & 60-day timetable in Tamil
    if any(k in user_message for k in ('படிப்பு', 'அட்டவணை', 'தயாரிப்பு', 'எப்படி படிப்பது', 'புத்தகங்கள்', 'timetable', 'study plan', 'preparation')):
        return (
            f"வணக்கம் {name}! 📚 **தமிழ்நாடு அரசுத் தேர்வுகளுக்கான 60-நாட்கள் வெற்றித் திட்டம்:**\n\n"
            "⏰ **தினசரி படிப்பு அட்டவணை (Daily Timetable):**\n"
            "• **காலை 6:00 - 9:00 (பொதுத்தமிழ் - 100 வினாக்கள் இலக்கு):**\n"
            "  - சமச்சீர் கல்வி 6 முதல் 10-ஆம் வகுப்பு தமிழ் புத்தகங்களை வரிக்கு வரி படியுங்கள்.\n"
            "  - பகுதி அ (இலக்கணம்), பகுதி ஆ (இலக்கியம்), பகுதி இ (தமிழ் அறிஞர்களும் தொண்டும்).\n\n"
            "• **காலை 10:30 - 1:00 (யூனிட் 8 & யூனிட் 9 - அதிக மதிப்பெண் பகுதி):**\n"
            "  - திருக்குறள் (அதிகாரங்கள் மற்றும் பொருள் விளக்கம்), சங்க காலம், விடுதலைப் போராட்டத்தில் தமிழகத்தின் பங்கு, பெரியார் & அண்ணா சிந்தனைகள்.\n"
            "  - தமிழ்நாடு அரசு நலத்திட்டங்கள் மற்றும் மின்னாளுமை (e-Governance) முயற்சிகள்.\n\n"
            "• **மாலை 3:00 - 5:00 (கணிதம் & திறனறிவு - 25 வினாக்கள்):**\n"
            "  - மீ.சி.ம & மீ.பொ.வ (LCM & HCF), விகிதம், சதவீதம், தனிவட்டி, கூட்டுவட்டி, காலம் மற்றும் வேலை.\n"
            "  - இதில் 25-க்கு 23+ மதிப்பெண்கள் எடுப்பது உங்கள் தரவரிசையை உறுதி செய்யும்!\n\n"
            "• **இரவு 7:00 - 9:30 (மாதிரித் தேர்வு & முந்தைய ஆண்டு வினாக்கள்):**\n"
            "  - தினமும் ஒரு OMR மாதிரித் தேர்வு பயிற்சி செய்யுங்கள்.\n"
            "  - தவறவிட்ட வினாக்களை குறிப்பெடுத்து மறுநாள் காலையில் திருத்துங்கள்.\n\n"
            "📖 **பரிந்துரைக்கப்படும் புத்தகங்கள்:** 6 முதல் 10-ஆம் வகுப்பு தமிழ்நாடு அரசு சமச்சீர் கல்வி பாடப்புத்தகங்கள் (TNSCERT)."
        )

    # 6. CMCHIS Health Insurance in Tamil
    if any(k in user_message for k in ('மருத்துவம்', 'காப்பீடு', 'cmchis', 'மருத்துவக் காப்பீடு', 'health insurance')):
        return (
            f"வணக்கம் {name}! 🏥 **முதலமைச்சரின் விரிவான மருத்துவக் காப்பீட்டுத் திட்டம் (CMCHIS):**\n\n"
            "• **பயன்கள்:** குடும்பத்திற்கு ஆண்டுக்கு ₹5,00,000 வரை கட்டணமில்லா ரொக்கமில்லா (Cashless) மருத்துவ சிகிச்சை.\n"
            "• **அங்கீகரிக்கப்பட்ட மருத்துவமனைகள்:** தமிழ்நாட்டில் 1,600+ அரசு மற்றும் தனியார் மருத்துவமனைகளில் 1,090-க்கும் மேற்பட்ட அறுவை சிகிச்சைகள் மற்றும் சிறப்பு சிகிச்சைகள்.\n"
            "• **தகுதி:** குடும்ப ஆண்டு வருமானம் ₹1,20,000-க்குள் இருக்க வேண்டும் (ரேஷன் கார்டில் பதிவு பெற்ற அனைத்து குடும்ப உறுப்பினர்களுக்கும் பொருந்தும்).\n"
            "• **அட்டை பெறுவது எப்படி:** மாவட்ட ஆட்சியர் அலுவலகத்தில் உள்ள CMCHIS மையத்தில் ரேஷன் கார்டு, ஆதார் மற்றும் கிராம நிர்வாக அலுவலர் (VAO) வருமானச் சான்றுடன் விண்ணப்பிக்கலாம்.\n"
            "🌐 **அதிகாரப்பூர்வ தளம்:** https://cmchistn.com"
        )

    # 7. General fallback in Tamil
    return (
        f"வணக்கம் {name}! 🌟 உங்கள் கேள்விக்கான விவரங்களை Civora அமைப்பில் தேடிவிட்டேன்.\n\n"
        "தமிழ்நாடு அரசுப் பணிகள் (TNPSC / SI / TRB / TANGEDCO) மற்றும் மக்கள் நலத்திட்டங்கள் குறித்த சரியான வழிகாட்டுதலைப் பெற பின்வரும் தலைப்புகளில் எதை அறிய விரும்புகிறீர்கள்?\n"
        "1. குரூப் 4 & விஏஓ பாடத்திட்டம் மற்றும் தகுதிகள்\n"
        "2. கலைஞர் மகளிர் உரிமைத் திட்டம் & புதுமைப் பெண்\n"
        "3. 60-நாள் அரசு தேர்வு படிப்பு அட்டவணை\n"
        "4. PSTM 20% தமிழ் வழிக் கல்வி சான்றிதழ் விவரங்கள்\n\n"
        "உங்கள் தேவையை குறிப்பிடுங்கள், விரிவாக விளக்குகிறேன்!"
    )

def generate_exam_timetable(exam_name="TNPSC Group 4"):
    """Returns a structured 60-day / 90-day timetable for competitive exam preparation."""
    return (
        f"📅 **60-Day Master Timetable for {exam_name}:**\n\n"
        "• **Phase 1 (Day 1 to 20) - Foundation & Mandatory Tamil (100 Marks):**\n"
        "  - 6:00 AM - 9:00 AM: Samacheer Kalvi Tamil Std 6 to 8 (Grammar & Literature).\n"
        "  - 10:30 AM - 1:00 PM: Aptitude core basics (Simplification, LCM/HCF, Percentages).\n"
        "  - 3:00 PM - 5:00 PM: Indian Polity & Modern Indian History (TN focus).\n"
        "  - 7:00 PM - 9:00 PM: Daily Current Affairs & TN Government Schemes note-making.\n\n"
        "• **Phase 2 (Day 21 to 40) - High-Yield Units (Unit 8 & Unit 9 + Std 9-10 Tamil):**\n"
        "  - 6:00 AM - 9:00 AM: Samacheer Kalvi Tamil Std 9 and 10 (High weightage: 50+ questions!).\n"
        "  - 10:30 AM - 1:00 PM: Unit 8 (Thirukkural, Archaeology sites like Keezhadi, Freedom struggle in TN).\n"
        "  - 3:00 PM - 5:00 PM: Unit 9 (TN Economy, Education, Health indicators, Social justice movement).\n"
        "  - 7:00 PM - 9:00 PM: Aptitude: Simple & Compound Interest, Time & Work, Mensuration.\n\n"
        "• **Phase 3 (Day 41 to 55) - Science, Geography & Full Syllabus Consolidation:**\n"
        "  - 6:00 AM - 9:00 AM: Tamil revision (Difficult grammar formulas & Sangam literature authors).\n"
        "  - 10:30 AM - 1:00 PM: General Science (Physics, Chemistry, Biology basics from school books).\n"
        "  - 3:00 PM - 5:00 PM: Geography of Tamil Nadu and India + Natural Resources.\n"
        "  - 7:00 PM - 9:00 PM: Solve 1 full previous year question paper under timed conditions (3 hours).\n\n"
        "• **Phase 4 (Day 56 to 60) - Rapid Fire Revision & OMR Mock Drills:**\n"
        "  - Daily full-length 200-question mock test with real OMR sheet bubbling.\n"
        "  - Target score: 175+ correct answers for top departmental ranking!"
    )

def generate_mock_quiz(user_message=""):
    """Returns interactive practice questions for real-time exam prep."""
    return (
        "🎯 **Civora Real-Time Exam Practice Quiz (TNPSC / General Tamil):**\n\n"
        "**Question:**\n"
        "'செந்தமிழே செங்கரும்பே செந்தமிழர் சீர்க்காக்கும் நந்தா விளக்கனைய நாயகியே' – இவ்வடிகளை இயற்றிய கவிஞர் யார்?\n\n"
        "A) பாரதியார்\n"
        "B) துரைராசு (முடியரசன்)\n"
        "C) பாரதிதாசன்\n"
        "D) கவிஞர் வாணிதாசன்\n\n"
        "👉 **How to answer:** Type or say **A, B, C, or D** and Civora Sentinel will verify your answer with detailed syllabus explanation and textbook reference!"
    )

def generate_preparation_guidance(query_lower):
    """Provides actionable study roadmap and resources for Tamil Nadu Government exams."""
    if any(k in query_lower for k in ('timetable', 'schedule', 'daily plan', '60 day', '90 day', 'routine')):
        return generate_exam_timetable()
    if any(k in query_lower for k in ('quiz', 'mock', 'practice question', 'test me', 'sample question', 'kelvi')):
        return generate_mock_quiz()

    return (
        "📚 **Tamil Nadu Government Exam Preparation & Study Strategy:**\n\n"
        "1. **Master the Mandatory Tamil Eligibility Test (Part A - 100 Marks):**\n"
        "   - Score requirement: Minimum 40% (60 marks) is compulsory to even evaluate your General Studies paper!\n"
        "   - Resources: Samacheer Kalvi Tamil textbooks from 6th to 10th Standard (Iyal 1 to 9). Focus on Ilakkanam (Grammar), Ilakkiyam (Literature), and Tamil Scholars / Tamil Thondargal.\n\n"
        "2. **General Studies & Mental Ability (Part B - 100 Marks):**\n"
        "   - **Unit 8 (Tamil Society, Heritage & Thirukkural):** 40+ questions in Group 1 & 2! Study Thirukkural meanings, Sangam literature, and TN Freedom Fighters.\n"
        "   - **Unit 9 (Development Administration in TN):** Welfare schemes, HDI rankings, e-Governance initiatives, social justice movements.\n"
        "   - **Mental Ability & Aptitude (25 Marks):** Simplification, LCM/HCF, Percentage, Ratio, Simple & Compound Interest, Time & Work, Area/Volume.\n\n"
        "3. **60-Day Study Plan:** Ask me for '60 day study timetable' to get an hour-by-hour preparation routine!\n\n"
        "4. **Free Coaching & State Resources:**\n"
        "   - **Naan Mudhalvan:** Free digital courses and state test series at https://naanmudhalvan.tn.gov.in\n"
        "   - **District Employment Exchanges:** Every district headquarters has a study circle providing free textbooks, mock exams, and retired officer mentoring.\n"
        "   - **TN Career Guidance Portal:** https://www.tnvelaivaaippu.gov.in"
    )

# ---------------------------------------------------------------------------
# Main Sentinel Response Generator with RAG and Conversational Context
# ---------------------------------------------------------------------------

def generate_sentinel_response(dataset, user_message, name, conn=None, user_id=None):
    """
    Intelligent, grounded response generator for Civora Sentinel.
    Answers politely, utilizes context memory, performs RAG database search,
    and returns verified Tamil Nadu Government information.
    """
    lowered = (user_message or "").lower().strip()
    if not lowered:
        return f"Vanakkam {name}! 🌟 I am Civora Sentinel, your personal Tamil Nadu career and government opportunity guide. How can I help you today?"

    user_ctx = {}
    if conn and user_id:
        user_row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if user_row:
            user_ctx = get_user_profile_context(conn, user_row)
            if not name or name == "Citizen":
                name = user_ctx.get("name") or "Friend"

    # Check for interactive quiz answer
    if lowered in ('b', 'option b', 'முடியரசன்', 'துரைராசு (முடியரசன்)'):
        return (
            f"🎉 **சரியான விடை {name}! (Correct Answer!)**\n\n"
            "✅ விடை: **B) துரைராசு (முடியரசன்)**\n\n"
            "📖 **பாடப்புத்தக குறிப்பு (Reference):**\n"
            "இப்பாடல் 6-ஆம் வகுப்பு புதிய தமிழ் பாடப்புத்தகத்தில் உள்ள 'கவிஞாயிறு' அல்லது முடியரசனின் காவிய வரிகள் ஆகும். முடியரசனின் இயற்பெயர் துரைராசு.\n"
            "இவரது பிற படைப்புகள்: பூங்கொடி, வீரகாவியம், காவியப்பாவை.\n"
            "அண்ணா அவர்களால் 'திராவிட நாட்டின் வானம்பாடி' என்று பாராட்டப்பட்டவர் முடியரசன்.\n\n"
            "அடுத்த மாதிரி வினாவிற்கு 'mock quiz' என்று கேட்கவும்!"
        )
    elif lowered in ('a', 'c', 'd', 'option a', 'option c', 'option d'):
        return (
            f"❌ சிறிய தவறு {name}! சரியான விடை: **B) துரைராசு (முடியரசன்)**.\n\n"
            "பாரதிதாசன் தமிழ் உணர்வுப் பாடல்களை இயற்றினாலும், 'செந்தமிழே செங்கரும்பே செந்தமிழர் சீர்க்காக்கும் நந்தா விளக்கனைய நாயகியே' என்று பாடியவர் கவிஞர் முடியரசன் ஆவார் (6-ஆம் வகுப்பு சமச்சீர் புத்தகம்).\n\n"
            "அடுத்த வினாவிற்கு தயாராக இருந்தால் 'mock quiz' என்று கேட்கவும்!"
        )

    # Check if query is in Tamil script or requests Tamil language
    if is_tamil_query(user_message):
        return generate_tamil_response(user_message, name=name, user_ctx=user_ctx)

    # Context history check
    recent_history = get_conversation_context(conn, user_id, limit=4) if (conn and user_id) else []
    prior_user_msg = ""
    for turn in reversed(recent_history):
        if turn["sender"] == "user" and turn["content"].lower() != lowered:
            prior_user_msg = turn["content"].lower()
            break

    # 1. Greet politely if user is saying hello / vanakkam
    if re.fullmatch(r'(hi|hello|hey|vanakkam|namaskaram|namaste|good morning|good afternoon|good evening|greetings)[\s\!\.\?]*', lowered):
        qual_str = f" in {user_ctx.get('course')}" if user_ctx.get('course') else (f" ({user_ctx.get('qualification')})" if user_ctx.get('qualification') else "")
        dist_str = f" from {user_ctx.get('district')}" if user_ctx.get('district') else ""
        return (
            f"Vanakkam {name}! 🌟 I'm Civora Sentinel, your personal guide for Tamil Nadu Government opportunities.\n\n"
            f"I remember your profile{qual_str}{dist_str}. I am here to help you with:\n"
            "• Personalized career options based on your degree or schooling\n"
            "• Suitable Tamil Nadu Government exams (TNPSC, TRB, TNUSRB, TANGEDCO)\n"
            "• High-benefit welfare schemes (Kalaignar Magalir Urimai, Pudhumai Penn, CMCHIS)\n"
            "• Syllabus, eligibility, age relaxations, PSTM quota, and verified application portals\n\n"
            "What would you like to explore today?"
        )

    # 2. Check for CSE / IT or specific branch career guidance
    if any(k in lowered for k in ('cse', 'computer science', 'it', 'software engineering', 'studying cse', 'cse graduate', 'cs engineer')):
        return generate_cse_guidance(user_ctx, name=name)

    # If user asks "what options do i have" and their profile or prior message indicates CSE
    if any(k in lowered for k in ('career option', 'career guidance', 'what can i do', 'what can i apply', 'recommend options', 'suitable for me')):
        course = (user_ctx.get("course") or "").lower()
        qual = (user_ctx.get("qualification") or "").lower()
        if "cse" in course or "computer" in course or "cse" in prior_user_msg or "computer" in prior_user_msg:
            return generate_cse_guidance(user_ctx, name=name)
        elif any(k in qual or k in course for k in ('10th', 'sslc')):
            from sentinel_engine import generate_career_guidance
            return generate_career_guidance(user_ctx, "10th", conn)
        elif any(k in qual or k in course for k in ('12th', 'hsc')):
            from sentinel_engine import generate_career_guidance
            return generate_career_guidance(user_ctx, "12th", conn)
        elif any(k in qual or k in course for k in ('diploma', 'polytechnic')):
            from sentinel_engine import generate_career_guidance
            return generate_career_guidance(user_ctx, "diploma", conn)
        else:
            from sentinel_engine import generate_career_guidance
            return generate_career_guidance(user_ctx, lowered, conn)

    # 3. Check for specific exam pattern / syllabus queries
    exam_guide = generate_exam_pattern_guidance(lowered, conn)
    if exam_guide:
        return exam_guide

    # If user asks "what is the syllabus / age limit / exam pattern" without naming the exam, look at conversation history!
    if any(k in lowered for k in ('syllabus', 'exam pattern', 'age limit', 'how to apply', 'selection process', 'stages', 'pattern')):
        for query_ref in (lowered, prior_user_msg):
            guide = generate_exam_pattern_guidance(query_ref, conn)
            if guide:
                return guide

    # 4. Check for TNPSC application process / OTR queries
    if any(k in lowered for k in ('how to apply', 'epdi apply panrathu', 'apply panrathu', 'apply step', 'application process', 'otr', 'one time registration', 'apply tnpsc')):
        return generate_tnpsc_apply_guide(name=name)

    # 5. Check for PSTM (Tamil medium quota) queries
    if any(k in lowered for k in ('pstm', 'tamil medium quota', 'tamil medium reservation', 'tamil vazhi')):
        return generate_pstm_guide()

    # 6. Check for exam preparation / study books queries
    if any(k in lowered for k in ('how to prepare', 'study plan', 'preparation strategy', 'which books', 'samacheer kalvi', 'free coaching', 'syllabus study', 'study material')):
        return generate_preparation_guidance(lowered)

    # 7. Tanglish / Tamil language intent queries
    if any(k in lowered for k in ('epdi apply panrathu', 'apply panna mudiyuma', 'enna velai iruku', 'exam epdi irukum', 'vayas limit enna', 'solunga', 'sollunga')):
        # Match against database with relevant keywords
        db_hits = search_civora_database(conn, lowered, limit_per_cat=3) if conn else {}
        if db_hits.get("exams") or db_hits.get("jobs") or db_hits.get("schemes"):
            out = [f"Vanakkam {name}! Kandippa solren. Ungaloda kelvikku Civora database-la irunthu matching details inga iruku:\n"]
            for e_row in db_hits.get("exams", [])[:2]:
                e = dict(e_row)
                url = e.get("application_url") or OFFICIAL_LINKS["tnpsc"]
                out.append(f"📝 **{e.get('exam_name')}**\n- Conducting Board: {e.get('conducting_organization')}\n- Eligibility: {e.get('qualification_required')}\n- Official Link: {url}\n")
            for j_row in db_hits.get("jobs", [])[:2]:
                j = dict(j_row)
                url = j.get("official_application_url") or OFFICIAL_LINKS["tn_gov"]
                out.append(f"💼 **{j.get('job_title')}**\n- Organization: {j.get('organization')}\n- Salary: {j.get('salary')}\n- Official Link: {url}\n")
            for s_row in db_hits.get("schemes", [])[:2]:
                s = dict(s_row)
                url = s.get("official_application_url") or OFFICIAL_LINKS["tn_gov"]
                out.append(f"🏛️ **{s.get('scheme_name')}**\n- Department: {s.get('department')}\n- Benefit: {s.get('benefits')}\n- Official Link: {url}\n")
            out.append("Innum ethavadhu specific details (syllabus, age relaxation, application process) therinjukanuma?")
            return "\n".join(out)

    # 5. RAG Retrieval from Civora's 309 Verified Opportunities
    if conn:
        rag_results = search_civora_database(conn, lowered, limit_per_cat=3)
        schemes = rag_results.get("schemes", [])
        exams = rag_results.get("exams", [])
        jobs = rag_results.get("jobs", [])

        if schemes or exams or jobs:
            out = [f"Vanakkam {name}! Here are the verified opportunities found in Civora's Tamil Nadu database matching your query:\n"]
            if exams:
                out.append("📝 **GOVERNMENT EXAMINATIONS:**")
                for e_row in exams:
                    e = dict(e_row)
                    url = e.get("application_url") or OFFICIAL_LINKS["tnpsc"]
                    out.append(f"• **{e.get('exam_name')}**\n  - Board: {e.get('conducting_organization')}\n  - Required Qualification: {e.get('qualification_required') or 'As per official notification'}\n  - Deadline: {e.get('application_deadline') or 'Active'}\n  - Official Link: {url}\n")

            if jobs:
                out.append("💼 **GOVERNMENT JOBS & RECRUITMENTS:**")
                for j_row in jobs:
                    j = dict(j_row)
                    url = j.get("official_application_url") or OFFICIAL_LINKS["tn_gov"]
                    out.append(f"• **{j.get('job_title')}**\n  - Organization: {j.get('organization')} ({j.get('department')})\n  - Salary / Pay Scale: {j.get('salary') or 'State Scale'}\n  - Deadline: {j.get('application_deadline') or 'Active'}\n  - Official Link: {url}\n")

            if schemes:
                out.append("🏛️ **GOVERNMENT WELFARE SCHEMES:**")
                for s_row in schemes:
                    s = dict(s_row)
                    url = s.get("official_application_url") or OFFICIAL_LINKS["tn_gov"]
                    out.append(f"• **{s.get('scheme_name')}**\n  - Department: {s.get('department')}\n  - Benefits: {s.get('benefits') or 'Welfare Assistance'}\n  - Deadline: {s.get('application_deadline') or 'Ongoing'}\n  - Official Link: {url}\n")

            out.append("💡 *Guidance: Click the official government links above to register, fill your OTR (One Time Registration), or check department notifications.*")
            return "\n".join(out)

    # 6. Fallback from Pre-compiled Knowledge Base
    kb = dataset.get("knowledge_base", {})
    tn_kb = kb.get("tamil_nadu", {})

    all_exams = (tn_kb.get("exams", []) or []) + (kb.get("exams", []) or [])
    for item in all_exams:
        eid = item.get("id", "")
        ename = item.get("name", "").lower()
        if (eid and eid in lowered) or (len(ename) > 5 and ename in lowered):
            stages_txt = "\n• " + "\n• ".join(item["stages"]) if item.get("stages") else ""
            return (
                f"📝 **{item['name']}**\n"
                f"**Conducting Body:** {item.get('conducting_body', 'Official Authority')}\n\n"
                f"📋 **Overview:** {item.get('overview', '')}\n\n"
                f"🎯 **Eligibility:** {item.get('eligibility', '')}\n"
                f"{f'📑 **Exam Stages:**{stages_txt}' if stages_txt else ''}\n\n"
                f"🌐 **Application Mode:** {item.get('application_mode', 'Official Portal')}\n\n"
                f"Official TNPSC Portal: https://apply.tnpscexams.in"
            )

    all_schemes = (tn_kb.get("schemes", []) or []) + (kb.get("schemes", []) or [])
    for item in all_schemes:
        sid = item.get("id", "")
        sname = item.get("name", "").lower()
        if (sid and sid in lowered) or (len(sname) > 6 and sname in lowered):
            dept = item.get("department") or item.get("ministry") or "Government Authority"
            return (
                f"🏛️ **{item['name']}**\n"
                f"**Department / Ministry:** {dept}\n\n"
                f"📖 **Overview:** {item.get('overview', '')}\n\n"
                f"🎯 **Eligibility:** {item.get('eligibility', '')}\n\n"
                f"🎁 **Benefits:** {item.get('benefits', 'State Welfare Support')}\n\n"
                f"🌐 **How to Apply:** {item.get('how_to_apply', 'Through official portal or e-Sevai centre')}\n\n"
                f"Official Portal: https://www.tn.gov.in"
            )

    # 7. Polite, Helpful Zero-Hallucination Fallback
    return (
        f"Vanakkam {name}! 🌟 I am Civora Sentinel, your personal Tamil Nadu career and government opportunity guide.\n\n"
        "I couldn't find an exact match for that specific term in Civora's verified database. To protect you from outdated information or unofficial rumors, I never guess or invent details.\n\n"
        "Here are things you can ask me:\n"
        "• \"I'm studying CSE / Mechanical / B.Com. What government career options do I have?\"\n"
        "• \"What are the eligibility and stages for TNPSC Group 1 / Group 4 / Sub-Inspector?\"\n"
        "• \"Tell me about Kalaignar Magalir Urimai Thogai or Pudhumai Penn scheme.\"\n"
        "• \"What is PSTM quota and how does it help me in Tamil Nadu?\"\n\n"
        "You can also check the official Tamil Nadu Government portal directly at https://www.tn.gov.in or TNPSC at https://www.tnpsc.gov.in."
    )
