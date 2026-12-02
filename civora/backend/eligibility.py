"""
Civora eligibility engine.
Production-grade eligibility matching and recommendation scoring for Tamil Nadu Government Opportunities.

Evaluates user profiles against structured scheme, exam, and job eligibility rules:
- Age limits (minimum_age, maximum_age)
- Gender criteria (Female-exclusive, Male-exclusive, or All)
- Income ceilings (income_limit)
- Community / Category reservation (SC, ST, BC, BCM, MBC, DNC, General/OC)
- Educational qualification levels (SSLC/10th -> HSC/12th -> ITI/Diploma -> UG Degree -> PG -> Ph.D.)
"""

import re

QUALIFICATION_LEVELS = [
    (["below sslc", "below 10th", "primary", "middle school", "8th"], 0),
    (["sslc", "10th", "matriculation"], 1),
    (["hsc", "12th", "higher secondary", "+2"], 2),
    (["iti", "diploma", "polytechnic"], 3),
    (["undergraduate", "graduate", "ug ", "bachelor", "degree", "b.e", "b.tech", "b.sc", "b.com", "b.a", "bba", "bca"], 4),
    (["postgraduate", "pg ", "master", "mbbs", "medical degree", "m.e", "m.tech", "m.sc", "m.com", "m.a", "mba", "mca"], 5),
    (["doctorate", "phd", "ph.d", "m.phil"], 6),
]


def qualification_level(text):
    """Best-match qualification rank found in free text, or None if no
    recognizable qualification keyword is present."""
    if not text:
        return None
    lowered = f" {text.lower()} "
    best = None
    for keywords, level in QUALIFICATION_LEVELS:
        if any(keyword in lowered for keyword in keywords):
            if best is None or level > best:
                best = level
    return best


def minimum_required_level(qualification_field):
    """
    Returns the lowest qualification level required by an opportunity,
    or None if open to all / empty.
    """
    if not qualification_field or str(qualification_field).strip().upper() in ("ALL", "NONE", ""):
        return None
    levels = [
        qualification_level(token)
        for token in str(qualification_field).split(",")
        if qualification_level(token) is not None
    ]
    return min(levels) if levels else None


def normalize_community(val):
    if not val:
        return ""
    v = str(val).strip().upper()
    if "SC(A)" in v or "ARUNTHATHIYAR" in v:
        return "SCA"
    if "SC" in v or "SCHEDULED CASTE" in v:
        return "SC"
    if "ST" in v or "SCHEDULED TRIBE" in v:
        return "ST"
    if "MBC" in v or "DNC" in v or "MOST BACKWARD" in v or "DENOTIFIED" in v:
        return "MBC"
    if "BCM" in v or "MUSLIM" in v:
        return "BCM"
    if "BC" in v or "BACKWARD" in v or "OBC" in v:
        return "BC"
    if "EWS" in v:
        return "EWS"
    return "GENERAL"


def evaluate_match(rule, user_ctx):
    """
    rule: dict or sqlite3.Row with:
        minimum_age/min_age, maximum_age/max_age, income_limit/max_income,
        category_requirement/category, required_qualification/qualification,
        additional_requirements/notes
    user_ctx: dict with:
        age, community, annual_income, gender, qualification_level, course,
        employment_status, disability_status, district

    Returns (status, reasons) where status is:
        "eligible", "possibly_eligible", "not_eligible", "information_incomplete"
    """
    if rule is None:
        return "possibly_eligible", ["Open to eligible residents of Tamil Nadu."]

    reasons = []
    failures = []
    unknown = False

    # 1. Age Verification
    min_age = rule.get("min_age") if rule.get("min_age") is not None else rule.get("minimum_age")
    max_age = rule.get("max_age") if rule.get("max_age") is not None else rule.get("maximum_age")
    user_age = user_ctx.get("age")

    if min_age is not None or max_age is not None:
        if user_age is None:
            unknown = True
        else:
            lo = min_age if min_age is not None else 0
            hi = max_age if max_age is not None else 120
            if lo <= user_age <= hi:
                reasons.append(f"Age {user_age} meets the required age limit ({lo} to {hi} years)")
            else:
                if user_age < lo:
                    failures.append(f"Minimum age required is {lo} years (Your age: {user_age})")
                else:
                    failures.append(f"Maximum age limit is {hi} years (Your age: {user_age})")

    # 2. Gender Criteria
    gender_req = rule.get("gender") or rule.get("required_gender")
    notes = str(rule.get("additional_requirements") or rule.get("notes") or "").lower()
    qual_text = str(rule.get("required_qualification") or rule.get("qualification") or "").lower()

    if not gender_req or str(gender_req).upper() == "ALL":
        if any(w in notes or w in qual_text for w in ["women", "female", "girl", "magalir", "widow", "mother"]):
            gender_req = "Female"
        elif any(w in notes or w in qual_text for w in ["male students", "boys only", "male applicants"]):
            gender_req = "Male"
        else:
            gender_req = "ALL"

    user_gender = (user_ctx.get("gender") or "").strip().lower()
    if gender_req and gender_req.upper() != "ALL":
        if not user_gender:
            unknown = True
        else:
            if gender_req.lower() == user_gender:
                reasons.append(f"Eligible for {gender_req.capitalize()} beneficiary category")
            else:
                failures.append(f"Scheme/opportunity is exclusively reserved for {gender_req.capitalize()} applicants")

    # 3. Income Ceiling
    max_income = rule.get("max_income") if rule.get("max_income") is not None else rule.get("income_limit")
    if max_income and float(max_income) < 9000000.0:
        user_income = user_ctx.get("annual_income")
        if user_income is None:
            unknown = True
        else:
            try:
                inc = float(user_income)
                limit = float(max_income)
                if inc <= limit:
                    reasons.append(f"Annual income (₹{int(inc):,}) satisfies the income ceiling (under ₹{int(limit):,})")
                else:
                    failures.append(f"Annual income (₹{int(inc):,}) exceeds the scheme limit of ₹{int(limit):,}")
            except (ValueError, TypeError):
                pass

    # 4. Community / Reservation Category
    raw_cat = rule.get("category") or rule.get("category_requirement") or "ALL"
    cat_str = str(raw_cat).strip().upper()
    user_cat_raw = user_ctx.get("community")

    if cat_str and cat_str != "ALL" and "ALL" not in cat_str:
        if not user_cat_raw:
            unknown = True
        else:
            norm_user = normalize_community(user_cat_raw)
            # Allowed categories in rule
            allowed_tokens = [normalize_community(t) for t in re.split(r"[,/| ]+", cat_str) if t]
            
            # Special checks
            is_match = False
            if norm_user in allowed_tokens:
                is_match = True
            elif "SC" in allowed_tokens and norm_user in ("SC", "SCA"):
                is_match = True
            elif "BC" in allowed_tokens and norm_user in ("BC", "BCM", "MBC"):
                is_match = True
            elif "OBC" in allowed_tokens and norm_user in ("BC", "BCM", "MBC"):
                is_match = True

            if is_match:
                reasons.append(f"Community category ({norm_user}) qualifies under {cat_str} reservation")
            else:
                failures.append(f"Restricted to community category: {cat_str} (Your profile: {norm_user})")

    # 5. Educational Qualification Level
    required_level = minimum_required_level(rule.get("required_qualification") or rule.get("qualification"))
    user_level = user_ctx.get("qualification_level")

    if required_level is not None:
        if user_level is None:
            unknown = True
        else:
            if user_level >= required_level:
                reasons.append("Your educational qualification meets or exceeds the required level")
            else:
                level_names = {0: "Basic Schooling", 1: "10th Standard (SSLC)", 2: "12th Standard (HSC)", 3: "Diploma / ITI", 4: "Bachelor's Degree", 5: "Postgraduate Degree", 6: "Doctorate"}
                req_name = level_names.get(required_level, "higher qualification")
                failures.append(f"Requires minimum qualification of {req_name}")

    # Evaluate Result
    if failures:
        return "not_eligible", failures
    if unknown and not reasons:
        return "information_incomplete", ["Complete your profile details for an accurate eligibility assessment"]
    if reasons:
        return "eligible", reasons
    return "possibly_eligible", ["Open to eligible general applicants of Tamil Nadu"]
