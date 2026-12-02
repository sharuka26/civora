package com.civora.app.database

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.util.Log
import org.json.JSONArray
import org.json.JSONObject

object SeedData {
    private const val TAG = "CivoraSeedData"
    private const val ASSET_SEED_PATH = "civora/tn_opportunities_seed.json"

    private fun canonicalKey(title: String?): String {
        if (title.isNullOrBlank()) return ""
        return title.lowercase().replace(Regex("[^a-z0-9]+"), " ").trim().replace(Regex("\\s+"), " ")
    }

    // Legacy Android v6 baseline title aliases -> Desktop canonical keys (prevents duplicates on v6->v7 upgrade)
    private val LEGACY_SCHEME_ALIASES = mapOf(
        "naan mudhalvan skill enhancement scheme" to "tn naan mudhalvan skilling and upskilling platform",
        "pudhumai penn scheme" to "pudhumai penn scheme moovalur ramamirtham higher education",
        "kalaignar magalir urimai thogai scheme" to "kalaignar magalir urimai thogai kmut",
        "kalaignar kanavu illam dream house scheme" to "kalaignar kanavu illam rural concrete housing mission",
        "chief minister s uzhavar pathukappu thittam" to "chief minister s uzhavar pathukappu thittam farmers security scheme",
        "post matric scholarship scheme bc mbc" to "post matric scholarship scheme for bc mbc dnc students",
        "post matric scholarship scheme sc st" to "post matric scholarship scheme for sc st scc students",
        "free laptop scheme for higher education" to "tamil nadu free laptop scheme for higher education students",
        "uyegp unemployed youth employment generation" to "uyegp unemployed youth employment generation programme",
        "needs new entrepreneur cum enterprise dev" to "needs new entrepreneur cum enterprise development scheme",
        "tamco minorities micro enterprise loan subsidy" to "tamco individual business loan for minorities",
        "chief minister s breakfast scheme" to "perunthalaivar kamarajar free breakfast scheme primary schools",
        "tamil nadu startup seed grant fund tanseed" to "tanseed tamil nadu startup seed grant fund 6 0",
        "dr muthulakshmi reddy maternity benefit" to "dr muthulakshmi reddy maternity benefit scheme mrmbs",
        "free bus travel for women vidiyal payanam" to "free bus travel scheme for women vidiyal payanam",
        "makkalai thedi maruthuvam" to "makkalai thedi maruthuvam healthcare at doorsteps",
        "illam thedi kalvi" to "illam thedi kalvi education at doorstep supplementary learning"
    )

    private val LEGACY_EXAM_ALIASES = mapOf(
        "tnpsc group iv vao recruitment 2026" to "tnpsc combined civil services examination iv group 4 vao",
        "tnpsc group ii iia combined services" to "tnpsc combined civil services examination ii group 2 interview",
        "tnpsc combined civil services group i 2026" to "tnpsc combined civil services examination i group 1",
        "tn combined engineering services examination cese 2026" to "tnpsc combined engineering services examination cese",
        "tnusrb sub inspector taluk ar tsp 2026" to "tnusrb sub inspectors of police taluk ar tsp examination",
        "tnusrb police constable grade ii 2026" to "tnusrb common recruitment police constables jail warders firemen",
        "tn trb pg assistant physical director grade i" to "trb post graduate assistants physical education directors grade i pg trb",
        "tn trb graduate teachers b t assistant exam 2026" to "trb graduate teachers brte direct recruitment examination",
        "tn tet teacher eligibility test paper i" to "trb tamil nadu teacher eligibility test paper i tntet primary",
        "tn tet teacher eligibility test paper ii" to "trb tamil nadu teacher eligibility test paper ii tntet upper primary",
        "tn mrb assistant surgeon general" to "mrb assistant surgeon general recruitment examination",
        "tn mrb staff nurse recruitment 2026" to "mrb staff nurse recruitment examination",
        "tnfusrc forest watcher forester examination 2026" to "tnfusrc forester examination"
    )

    private val LEGACY_JOB_ALIASES = mapOf(
        "assistant engineer electrical civil mechanical" to "assistant engineer electrical electronics civil mechanical in tangedco",
        "police constable grade ii armed reserve" to "tnusrb police constable"
    )

    fun seed(db: SQLiteDatabase, context: Context? = null) {
        // 1. Seed the 54 deterministic baseline records so IDs 1..21, 1..15, 1..18 stay stable for bookmarks
        seedSchemes(db)
        seedExams(db)
        seedJobs(db)

        // 2. Load the comprehensive verified catalog from assets
        if (context != null) {
            seedComprehensiveFromAssets(db, context)
        }
    }

    fun seedComprehensiveFromAssets(db: SQLiteDatabase, context: Context): Map<String, Int> {
        val jsonText = context.assets.open(ASSET_SEED_PATH).bufferedReader(Charsets.UTF_8).use { it.readText() }
        val root = JSONObject(jsonText)

        var schemesAdded = 0
        var examsAdded = 0
        var jobsAdded = 0

        // --- 1. Schemes ---
        val existingSchemes = loadExistingKeyMap(db, "government_schemes", "scheme_id", "scheme_name", LEGACY_SCHEME_ALIASES)
        val schemesArr = root.optJSONArray("schemes") ?: JSONArray()
        for (i in 0 until schemesArr.length()) {
            val obj = schemesArr.getJSONObject(i)
            val title = obj.optString("scheme_name", "").trim()
            if (title.isEmpty()) continue
            val key = canonicalKey(title)
            val existingId = existingSchemes[key]
            if (existingId != null) {
                enrichExistingScheme(db, existingId, obj)
                continue
            }

            val cv = ContentValues().apply {
                put("scheme_name", title)
                putNullableString(this, "title_ta", obj, "title_ta")
                put("description", obj.optString("description", ""))
                put("department", obj.optString("department", ""))
                put("government_level", obj.optString("government_level", "State"))
                put("state", obj.optString("state", "Tamil Nadu"))
                put("category", obj.optString("category", ""))
                put("benefits", obj.optString("benefits", ""))
                putNullableString(this, "benefits_ta", obj, "benefits_ta")
                putNullableString(this, "application_start_date", obj, "application_start_date")
                put("application_deadline", obj.optString("application_deadline", "Ongoing"))
                put("required_documents", obj.optString("required_documents", ""))
                putNullableString(this, "official_notification_url", obj, "official_notification_url")
                putNullableString(this, "official_application_url", obj, "official_application_url")
                putNullableString(this, "official_source_url", obj, "official_source_url")
                putNullableString(this, "source_url", obj, "source_url")
                put("status", obj.optString("status", "Active"))
                putNullableString(this, "last_verified", obj, "last_verified")
                putNullableString(this, "last_updated", obj, "last_updated")
                putNullableString(this, "application_mode", obj, "application_mode")
                putNullableString(this, "application_procedure", obj, "application_procedure")
                putNullableString(this, "application_procedure_ta", obj, "application_procedure_ta")
                putNullableDouble(this, "application_fee", obj, "application_fee")
                putNullableString(this, "fee_concession_categories", obj, "fee_concession_categories")
                putNullableString(this, "notification_pdf_url", obj, "notification_pdf_url")
                putNullableString(this, "helpline_number", obj, "helpline_number")
                putNullableString(this, "district_scope", obj, "district_scope")
                putNullableInt(this, "pstm_quota_available", obj, "pstm_quota_available")
                putNullableString(this, "age_relaxation_details", obj, "age_relaxation_details")
                putNullableString(this, "verification_reference", obj, "verification_reference")
            }
            val newId = db.insertOrThrow("government_schemes", null, cv)

            val ruleCv = ContentValues().apply {
                put("scheme_id", newId)
                putNullableInt(this, "minimum_age", obj, "minimum_age")
                putNullableInt(this, "maximum_age", obj, "maximum_age")
                putNullableString(this, "gender", obj, "gender")
                putNullableString(this, "required_category", obj, "category_requirement")
                putNullableDouble(this, "income_limit", obj, "income_limit")
                put("state_requirement", "Tamil Nadu")
                putNullableString(this, "required_qualification", obj, "required_qualification")
            }
            db.insert("scheme_eligibility_rules", null, ruleCv)
            existingSchemes[key] = newId
            schemesAdded++
        }

        // --- 2. Exams ---
        val existingExams = loadExistingKeyMap(db, "government_exams", "exam_id", "exam_name", LEGACY_EXAM_ALIASES)
        val examsArr = root.optJSONArray("exams") ?: JSONArray()
        for (i in 0 until examsArr.length()) {
            val obj = examsArr.getJSONObject(i)
            val title = obj.optString("exam_name", "").trim()
            if (title.isEmpty()) continue
            val key = canonicalKey(title)
            val existingId = existingExams[key]
            if (existingId != null) {
                enrichExistingExam(db, existingId, obj)
                continue
            }

            val cv = ContentValues().apply {
                put("exam_name", title)
                putNullableString(this, "title_ta", obj, "title_ta")
                put("conducting_organization", obj.optString("conducting_organization", ""))
                put("description", obj.optString("description", ""))
                put("government_level", obj.optString("government_level", "State"))
                put("state", obj.optString("state", "Tamil Nadu"))
                putNullableString(this, "qualification_required", obj, "qualification_required")
                putNullableString(this, "application_start_date", obj, "application_start_date")
                put("application_deadline", obj.optString("application_deadline", "Ongoing"))
                putNullableString(this, "exam_date", obj, "exam_date")
                putNullableString(this, "notification_url", obj, "notification_url")
                putNullableString(this, "application_url", obj, "application_url")
                putNullableString(this, "official_source_url", obj, "official_source_url")
                putNullableString(this, "source_url", obj, "source_url")
                put("status", obj.optString("status", "Active"))
                putNullableString(this, "last_verified", obj, "last_verified")
                putNullableString(this, "last_updated", obj, "last_updated")
                putNullableString(this, "exam_mode", obj, "exam_mode")
                putNullableString(this, "selection_stages", obj, "selection_stages")
                putNullableDouble(this, "application_fee_general", obj, "application_fee_general")
                putNullableString(this, "fee_concession_categories", obj, "fee_concession_categories")
                putNullableInt(this, "pstm_quota_available", obj, "pstm_quota_available")
                putNullableString(this, "syllabus_url", obj, "syllabus_url")
                putNullableString(this, "exam_pattern_summary", obj, "exam_pattern_summary")
                putNullableInt(this, "total_vacancies", obj, "total_vacancies")
                putNullableString(this, "age_relaxation_details", obj, "age_relaxation_details")
                putNullableString(this, "verification_reference", obj, "verification_reference")
            }
            val newId = db.insertOrThrow("government_exams", null, cv)

            val ruleCv = ContentValues().apply {
                put("exam_id", newId)
                putNullableInt(this, "minimum_age", obj, "minimum_age")
                putNullableInt(this, "maximum_age", obj, "maximum_age")
                put("gender", "ALL")
                putNullableString(this, "required_category", obj, "category_requirement")
                put("state_requirement", "Tamil Nadu")
                putNullableString(this, "required_qualification", obj, "required_qualification")
            }
            db.insert("exam_eligibility_rules", null, ruleCv)
            existingExams[key] = newId
            examsAdded++
        }

        // --- 3. Jobs ---
        val existingJobs = loadExistingKeyMap(db, "government_jobs", "job_id", "job_title", LEGACY_JOB_ALIASES)
        val jobsArr = root.optJSONArray("jobs") ?: JSONArray()
        for (i in 0 until jobsArr.length()) {
            val obj = jobsArr.getJSONObject(i)
            val title = obj.optString("job_title", "").trim()
            if (title.isEmpty()) continue
            val key = canonicalKey(title)
            val existingId = existingJobs[key]
            if (existingId != null) {
                enrichExistingJob(db, existingId, obj)
                continue
            }

            val notifUrl = optNonNull(obj, "notification_pdf_url") ?: optNonNull(obj, "official_notification_url") ?: optNonNull(obj, "official_source_url")
            val applyUrl = optNonNull(obj, "official_application_url") ?: optNonNull(obj, "official_source_url")
            val srcUrl = optNonNull(obj, "source_url") ?: optNonNull(obj, "official_source_url")

            val cv = ContentValues().apply {
                put("job_title", title)
                putNullableString(this, "title_ta", obj, "title_ta")
                put("organization", obj.optString("organization", ""))
                put("department", obj.optString("department", ""))
                putNullableString(this, "description", obj, "description")
                put("state", obj.optString("state", "Tamil Nadu"))
                put("location", obj.optString("location", "Tamil Nadu"))
                putNullableString(this, "category", obj, "category")
                putNullableInt(this, "total_vacancies", obj, "total_vacancies")
                putNullableString(this, "salary", obj, "salary")
                putNullableString(this, "application_start_date", obj, "application_start_date")
                put("application_deadline", obj.optString("application_deadline", "Ongoing"))
                put("notification_url", notifUrl ?: "")
                put("application_url", applyUrl ?: "")
                putNullableString(this, "official_notification_url", obj, "official_notification_url")
                putNullableString(this, "official_application_url", obj, "official_application_url")
                put("official_source_url", srcUrl ?: "")
                put("source_url", srcUrl ?: "")
                put("status", obj.optString("status", "Active"))
                putNullableString(this, "last_verified", obj, "last_verified")
                putNullableString(this, "last_updated", obj, "last_updated")
                putNullableString(this, "selection_procedure", obj, "selection_procedure")
                putNullableString(this, "age_relaxation_details", obj, "age_relaxation_details")
                putNullableInt(this, "pstm_quota_available", obj, "pstm_quota_available")
                putNullableDouble(this, "application_fee", obj, "application_fee")
                putNullableString(this, "fee_concession_categories", obj, "fee_concession_categories")
                putNullableString(this, "notification_pdf_url", obj, "notification_pdf_url")
                putNullableString(this, "application_mode", obj, "application_mode")
                putNullableString(this, "branch_or_specialization", obj, "branch_or_specialization")
                putNullableString(this, "verification_reference", obj, "verification_reference")
            }
            val newId = db.insertOrThrow("government_jobs", null, cv)

            val ruleCv = ContentValues().apply {
                put("job_id", newId)
                putNullableInt(this, "minimum_age", obj, "minimum_age")
                putNullableInt(this, "maximum_age", obj, "maximum_age")
                put("gender", "ALL")
                putNullableString(this, "required_category", obj, "category_requirement")
                put("required_state", "Tamil Nadu")
                putNullableString(this, "required_qualification", obj, "required_qualification")
            }
            db.insert("job_eligibility_rules", null, ruleCv)
            existingJobs[key] = newId
            jobsAdded++
        }

        Log.i(TAG, "Assets seed complete: +$schemesAdded schemes, +$examsAdded exams, +$jobsAdded jobs")
        return mapOf("schemesAdded" to schemesAdded, "examsAdded" to examsAdded, "jobsAdded" to jobsAdded)
    }

    private fun loadExistingKeyMap(
        db: SQLiteDatabase,
        table: String,
        idCol: String,
        nameCol: String,
        aliases: Map<String, String>
    ): MutableMap<String, Long> {
        val map = mutableMapOf<String, Long>()
        db.rawQuery("SELECT $idCol, $nameCol FROM $table", null).use { cursor ->
            while (cursor.moveToNext()) {
                val id = cursor.getLong(0)
                val key = canonicalKey(cursor.getString(1))
                if (key.isNotEmpty()) {
                    map[key] = id
                    aliases[key]?.let { alias -> map[alias] = id }
                }
            }
        }
        return map
    }

    private fun enrichExistingScheme(db: SQLiteDatabase, id: Long, obj: JSONObject) {
        val cv = ContentValues()
        putNullableString(cv, "title_ta", obj, "title_ta")
        putNullableString(cv, "benefits_ta", obj, "benefits_ta")
        putNullableString(cv, "application_mode", obj, "application_mode")
        putNullableString(cv, "application_procedure", obj, "application_procedure")
        putNullableString(cv, "application_procedure_ta", obj, "application_procedure_ta")
        putNullableDouble(cv, "application_fee", obj, "application_fee")
        putNullableString(cv, "fee_concession_categories", obj, "fee_concession_categories")
        putNullableString(cv, "notification_pdf_url", obj, "notification_pdf_url")
        putNullableString(cv, "helpline_number", obj, "helpline_number")
        putNullableString(cv, "district_scope", obj, "district_scope")
        putNullableInt(cv, "pstm_quota_available", obj, "pstm_quota_available")
        putNullableString(cv, "age_relaxation_details", obj, "age_relaxation_details")
        putNullableString(cv, "verification_reference", obj, "verification_reference")
        putNullableString(cv, "source_url", obj, "source_url")
        if (cv.size() > 0) db.update("government_schemes", cv, "scheme_id = ?", arrayOf(id.toString()))
    }

    private fun enrichExistingExam(db: SQLiteDatabase, id: Long, obj: JSONObject) {
        val cv = ContentValues()
        putNullableString(cv, "title_ta", obj, "title_ta")
        putNullableString(cv, "exam_mode", obj, "exam_mode")
        putNullableString(cv, "selection_stages", obj, "selection_stages")
        putNullableDouble(cv, "application_fee_general", obj, "application_fee_general")
        putNullableString(cv, "fee_concession_categories", obj, "fee_concession_categories")
        putNullableInt(cv, "pstm_quota_available", obj, "pstm_quota_available")
        putNullableString(cv, "syllabus_url", obj, "syllabus_url")
        putNullableString(cv, "exam_pattern_summary", obj, "exam_pattern_summary")
        putNullableInt(cv, "total_vacancies", obj, "total_vacancies")
        putNullableString(cv, "age_relaxation_details", obj, "age_relaxation_details")
        putNullableString(cv, "verification_reference", obj, "verification_reference")
        putNullableString(cv, "source_url", obj, "source_url")
        if (cv.size() > 0) db.update("government_exams", cv, "exam_id = ?", arrayOf(id.toString()))
    }

    private fun enrichExistingJob(db: SQLiteDatabase, id: Long, obj: JSONObject) {
        val cv = ContentValues()
        putNullableString(cv, "title_ta", obj, "title_ta")
        putNullableString(cv, "description", obj, "description")
        putNullableString(cv, "category", obj, "category")
        putNullableString(cv, "selection_procedure", obj, "selection_procedure")
        putNullableString(cv, "age_relaxation_details", obj, "age_relaxation_details")
        putNullableInt(cv, "pstm_quota_available", obj, "pstm_quota_available")
        putNullableDouble(cv, "application_fee", obj, "application_fee")
        putNullableString(cv, "fee_concession_categories", obj, "fee_concession_categories")
        putNullableString(cv, "notification_pdf_url", obj, "notification_pdf_url")
        putNullableString(cv, "application_mode", obj, "application_mode")
        putNullableString(cv, "branch_or_specialization", obj, "branch_or_specialization")
        putNullableString(cv, "verification_reference", obj, "verification_reference")
        putNullableString(cv, "source_url", obj, "source_url")
        if (cv.size() > 0) db.update("government_jobs", cv, "job_id = ?", arrayOf(id.toString()))
    }

    private fun optNonNull(obj: JSONObject, key: String): String? {
        if (!obj.has(key) || obj.isNull(key)) return null
        val v = obj.optString(key, "").trim()
        return v.takeIf { it.isNotEmpty() }
    }

    private fun putNullableString(cv: ContentValues, col: String, obj: JSONObject, key: String) {
        optNonNull(obj, key)?.let { cv.put(col, it) }
    }

    private fun putNullableDouble(cv: ContentValues, col: String, obj: JSONObject, key: String) {
        if (obj.has(key) && !obj.isNull(key)) {
            cv.put(col, obj.optDouble(key))
        }
    }

    private fun putNullableInt(cv: ContentValues, col: String, obj: JSONObject, key: String) {
        if (obj.has(key) && !obj.isNull(key)) {
            cv.put(col, obj.optInt(key))
        }
    }

    private fun seedSchemes(db: SQLiteDatabase) {
        val schemes = listOf(
            SchemeData("Naan Mudhalvan Skill Enhancement Scheme", "Flagship skill development and career enhancement initiative for Tamil Nadu college youth.", "TN Skill Development Corp", "Free tech certifications & job placement", "2026-09-01", "2026-11-30", "Aadhaar, College ID, Marksheet", null, 18, 35, "10th Pass", null, "https://naanmudhalvan.tn.gov.in"),
            SchemeData("Pudhumai Penn Scheme", "Financial assistance of Rs. 1,000/month for female students from government schools pursuing higher education.", "Social Welfare Dept (TN)", "Rs. 1,000 / month direct bank credit", "2026-06-01", "2026-12-15", "Aadhaar, Bank Passbook, Govt School Certificate", null, 17, 25, "12th Pass", "Women", "https://penkalvi.tn.gov.in"),
            SchemeData("Tamil Pudhalvan Scheme for Male Students", "Financial assistance of Rs. 1,000/month for male students from government schools in college degrees.", "Social Welfare Dept (TN)", "Rs. 1,000 / month direct bank credit", "2026-06-01", "2026-12-15", "Aadhaar, Bank Passbook, Govt School Certificate", null, 17, 25, "12th Pass", null, "https://www.tn.gov.in"),
            SchemeData("Kalaignar Magalir Urimai Thogai Scheme", "Basic income entitlement of Rs. 1,000/month to women heads of families across Tamil Nadu.", "Govt of Tamil Nadu", "Rs. 1,000 / month direct entitlement", "2026-01-01", "2026-12-31", "Smart Ration Card, Aadhaar, Bank Details", 250000.0, 21, 100, null, "Women", "https://kmut.tn.gov.in"),
            SchemeData("Kalaignar Kanavu Illam (Dream House Scheme)", "Massive rural housing initiative constructing climate-resilient concrete houses with solar rooftop power for rural hut dwellers.", "Rural Development & Panchayat Raj", "Grant up to Rs. 3.5 Lakhs per house", "2026-01-01", "2026-12-31", "Land Patta, Ration Card, Village Panchayat Certificate", 120000.0, 18, 100, null, null, "https://tnrd.tn.gov.in"),
            SchemeData("Chief Minister's Thayumanavar Scheme", "Comprehensive extreme poverty alleviation providing food, shelter, healthcare, and livelihood kits for vulnerable families.", "Social Welfare & Women Empowerment", "100% Comprehensive Welfare Support", "2026-01-01", "2026-12-31", "Ration Card, Family Income Certificate", 100000.0, 18, 100, null, null, "https://www.tn.gov.in"),
            SchemeData("Uzhavar Sandhai & Farmers Direct Market Scheme", "Statewide network providing farmers with free selling stalls, computerized scales, cold storage, and direct consumer access.", "Agriculture & Farmers Welfare Dept", "Free stalls, 0% Middlemen commission, Fair prices", "2026-01-01", "2026-12-31", "Farmer ID Card, Chitta/Patta", null, 18, 100, null, null, "https://www.tnagrisnet.tn.gov.in"),
            SchemeData("Chief Minister's Uzhavar Pathukappu Thittam", "Social security and accident insurance scheme for Tamil Nadu agricultural laborers, smallholders, and tenant farmers.", "Revenue & Agriculture Dept", "Accident Relief up to Rs. 1,00,000 + Pension", "2026-01-01", "2026-12-31", "Farmer Passbook, Village Administrative Certificate", null, 18, 65, null, null, "https://www.tn.gov.in"),
            SchemeData("Annal Ambedkar Business Champions Scheme (AABCS)", "Special entrepreneurship promotion offering capital grants and subsidized loans for SC/ST industrialists in Tamil Nadu.", "MSME Department", "35% Capital Subsidy up to Rs. 75 Lakhs + 6% Interest Rebate", "2026-01-01", "2026-12-31", "Community Certificate, Detailed Project Report, Bank Loan Sanction", null, 18, 55, "8th Pass", null, "https://msmeonline.tn.gov.in"),
            SchemeData("Post-Matric Scholarship Scheme (BC/MBC)", "Higher education scholarship covering tuition and hostel fees for backward classes.", "BC, MBC & Minorities Welfare", "Full Tuition & Hostel Fees", "2026-08-01", "2026-11-30", "Community Cert, Income Cert, Attendance", 250000.0, 15, 30, "10th Pass", null, "https://bcmbcmw.tn.gov.in"),
            SchemeData("Post-Matric Scholarship Scheme (SC/ST)", "Comprehensive fee waiver and stipend for Adi Dravidar and Tribal students in colleges.", "Adi Dravidar Welfare Dept", "100% Tuition & Exam Fees", "2026-08-01", "2026-12-31", "Community Certificate, Income Certificate", 250000.0, 15, 30, "10th Pass", null, "https://adw.tn.gov.in"),
            SchemeData("Free Laptop Scheme for Higher Education", "Free high-speed laptops for college-bound 12th pass students to foster digital literacy.", "Higher Education Dept", "Free Laptop with preloaded software", "2026-06-01", "2026-10-31", "School Marksheet, College Admission Slip", null, 17, 25, "12th Pass", null, "https://www.tn.gov.in"),
            SchemeData("UYEGP - Unemployed Youth Employment Generation", "Subsidy scheme for educated youth starting micro enterprises and manufacturing units.", "MSME Department", "25% Project Subsidy up to Rs. 1.25 Lakhs", "2026-04-01", "2026-12-31", "Project Report, Education Cert, Aadhaar", 150000.0, 18, 45, "8th Pass", null, "https://msmeonline.tn.gov.in"),
            SchemeData("NEEDS - New Entrepreneur Cum Enterprise Dev", "Capital subsidy scheme for first-generation graduate entrepreneurs in Tamil Nadu.", "MSME Department", "25% Subsidy up to Rs. 75 Lakhs", "2026-01-01", "2026-12-31", "Degree/Diploma Certificate, DPR", null, 21, 45, "Undergraduate", null, "https://msmeonline.tn.gov.in"),
            SchemeData("TAMCO Minorities Micro-Enterprise Loan & Subsidy", "Low-interest financial assistance and term loan capital for religious minorities starting businesses in Tamil Nadu.", "Tamil Nadu Minorities Economic Dev Corp (TAMCO)", "Term Loan up to Rs. 15 Lakhs at 6% Interest", "2026-01-01", "2026-12-31", "Minority Certificate, Project Proposal, Aadhaar", 300000.0, 18, 55, null, null, "https://bcmbcmw.tn.gov.in"),
            SchemeData("Chief Minister's Breakfast Scheme", "Nutritious hot breakfast for all primary school children studying in government schools.", "School Education Dept", "Daily Free Nutritious Breakfast", "2026-06-01", "2027-06-01", "Govt School Enrollment ID", null, 5, 12, null, null, "https://tnschools.gov.in"),
            SchemeData("Tamil Nadu Startup Seed Grant Fund (TANSEED)", "Equity-free seed grants for innovative tech and social enterprise startups in Tamil Nadu.", "StartupTN", "Grant up to Rs. 15 Lakhs", "2026-09-01", "2026-10-30", "StartupTN Registration, Prototype Demo", null, 18, 60, "Undergraduate", null, "https://startuptn.in"),
            SchemeData("Dr. Muthulakshmi Reddy Maternity Benefit", "Comprehensive financial assistance and nutrition kits for pregnant women in Tamil Nadu.", "Health & Family Welfare", "Rs. 18,000 assistance + Nutrition Kit", "2026-01-01", "2026-12-31", "RCH ID, Bank Passbook, Aadhaar", null, 18, 45, null, "Women", "https://picme.tn.gov.in"),
            SchemeData("Free Bus Travel for Women (Vidiyal Payanam)", "Zero-ticket fare bus travel for women, trans persons, and persons with disabilities across all TN ordinary town buses.", "Transport Department", "100% Free Bus Travel across Tamil Nadu", "2026-01-01", "2026-12-31", "None (Direct zero ticket)", null, 0, 100, null, null, "https://www.arasubus.tn.gov.in"),
            SchemeData("Makkalai Thedi Maruthuvam", "Doorstep screening, essential medicines, and home care for hypertension and diabetes.", "Health Dept", "Free Doorstep Healthcare & Medications", "2026-01-01", "2026-12-31", "Aadhaar, Medical Prescription", null, 45, 100, null, null, "https://nhm.tn.gov.in"),
            SchemeData("Illam Thedi Kalvi", "Volunteer-led doorstep remedial education for school students to bridge learning gaps.", "School Education", "Free Evening Tuitions & Study Materials", "2026-06-01", "2026-12-31", "School ID, Aadhaar", null, 5, 14, null, null, "https://illamthedikalvi.tnschools.gov.in")
        )

        schemes.forEach { data ->
            val cv = ContentValues().apply {
                put("scheme_name", data.name)
                put("description", data.desc)
                put("department", data.dept)
                put("benefits", data.benefits)
                put("application_start_date", data.start)
                put("application_deadline", data.end)
                put("required_documents", data.docs)
                put("official_application_url", data.url)
                put("official_source_url", data.url)
                put("official_notification_url", data.url)
                put("source_url", data.url)
                put("status", "Active")
            }
            val id = db.insert("government_schemes", null, cv)

            val ruleCv = ContentValues().apply {
                put("scheme_id", id)
                put("minimum_age", data.minAge)
                put("maximum_age", data.maxAge)
                put("income_limit", data.income)
                put("required_qualification", data.qual)
                put("gender", if (data.category == "Women") "Female" else null)
                put("state_requirement", "Tamil Nadu")
            }
            db.insert("scheme_eligibility_rules", null, ruleCv)
        }
    }

    private fun seedExams(db: SQLiteDatabase) {
        val exams = listOf(
            ExamData("TNPSC Group IV & VAO Recruitment 2026", "TNPSC", "Statewide recruitment for VAO, Junior Assistant, Typist, and Bill Collector across Tamil Nadu.", "10th Pass", "2026-09-10", "2026-10-25", "2026-12-05", 18, 32, "https://www.tnpsc.gov.in"),
            ExamData("TNPSC Group II & IIA Combined Services", "TNPSC", "Executive and non-interview posts (Sub-Registrar, Municipal Commissioner, Assistant, Revenue Inspector).", "Undergraduate", "2026-08-01", "2026-10-15", "2026-11-20", 18, 32, "https://www.tnpsc.gov.in"),
            ExamData("TNPSC Combined Civil Services (Group I) 2026", "TNPSC", "Top-tier state administrative services (Deputy Collector, DSP, Assistant Commissioner of Commercial Taxes).", "Undergraduate", "2026-09-20", "2026-11-05", "2027-02-15", 21, 34, "https://www.tnpsc.gov.in"),
            ExamData("TN Combined Engineering Services Examination (CESE) 2026", "TNPSC", "Direct recruitment of Assistant Engineers (AE) in Highways, PWD, WRD, Rural Development, and TANGEDCO.", "Undergraduate", "2026-09-15", "2026-10-30", "2026-12-12", 18, 32, "https://www.tnpsc.gov.in"),
            ExamData("Tamil Nadu Co-operative Societies DRB Examination 2026", "District Recruitment Bureau (DRB)", "Statewide recruitment for Assistants, Junior Assistants, Cashiers, and Supervisors in Central & Urban Co-operative Banks.", "Undergraduate", "2026-09-10", "2026-10-25", "2026-11-28", 18, 35, "https://www.tn.gov.in"),
            ExamData("TNUSRB Sub-Inspector (Taluk, AR, TSP) 2026", "TNUSRB", "Uniformed services recruitment for Police Sub-Inspectors and Fire Station Officers across Tamil Nadu.", "Undergraduate", "2026-09-15", "2026-10-20", "2026-12-15", 20, 30, "https://www.tnusrb.tn.gov.in"),
            ExamData("TNUSRB Sub-Inspector (Technical & Fingerprint) 2026", "TNUSRB", "Specialized Police cadre recruitment for Sub-Inspectors in Telecommunications and Fingerprint Bureau.", "Diploma", "2026-09-25", "2026-11-05", "2026-12-20", 20, 30, "https://www.tnusrb.tn.gov.in"),
            ExamData("TNUSRB Police Constable (Grade II) 2026", "TNUSRB", "Direct recruitment for Constables, Jail Warders, and Firemen across all Tamil Nadu districts.", "10th Pass", "2026-10-01", "2026-11-15", "2027-01-20", 18, 26, "https://www.tnusrb.tn.gov.in"),
            ExamData("TN TRB PG Assistant & Physical Director Grade I", "TN TRB", "Recruitment of Post Graduate Teachers for Government Higher Secondary Schools.", "Postgraduate", "2026-09-15", "2026-11-15", "2027-01-20", 21, 59, "https://trb.tn.gov.in"),
            ExamData("TN TRB Graduate Teachers / B.T. Assistant Exam 2026", "TN TRB", "Direct recruitment of Graduate Teachers (Tamil, English, Maths, Science, Social) for Government Schools.", "Undergraduate", "2026-09-01", "2026-10-18", "2026-12-05", 21, 53, "https://trb.tn.gov.in"),
            ExamData("TN TET (Teacher Eligibility Test) Paper I", "TN TRB", "Mandatory teacher eligibility examination for Primary Classes (1 to 5).", "Diploma", "2026-10-15", "2026-12-15", "2027-02-10", 18, 59, "https://trb.tn.gov.in"),
            ExamData("TN TET (Teacher Eligibility Test) Paper II", "TN TRB", "Teacher eligibility qualification for Upper Primary Classes (6 to 8).", "Undergraduate", "2026-10-15", "2026-12-15", "2027-02-12", 18, 59, "https://trb.tn.gov.in"),
            ExamData("TN MRB Assistant Surgeon (General)", "TN MRB", "Medical recruitment of MBBS Doctors for Primary Health Centres and Government Hospitals.", "Undergraduate", "2026-09-01", "2026-10-25", "2026-11-30", 23, 35, "https://www.mrb.tn.gov.in"),
            ExamData("TN MRB Staff Nurse Recruitment 2026", "TN MRB", "Recruitment of registered Staff Nurses for government medical college hospitals and PHCs.", "Diploma", "2026-09-15", "2026-10-25", "2026-12-10", 18, 59, "https://www.mrb.tn.gov.in"),
            ExamData("TNFUSRC Forest Watcher & Forester Examination 2026", "TNFUSRC", "State forest department recruitment for Forest Watchers, Forest Guards, and Foresters.", "10th Pass", "2026-09-20", "2026-11-20", "2027-01-15", 21, 32, "https://www.forests.tn.gov.in")
        )

        exams.forEach { data ->
            val cv = ContentValues().apply {
                put("exam_name", data.name)
                put("conducting_organization", data.org)
                put("description", data.desc)
                put("qualification_required", data.qual)
                put("application_start_date", data.start)
                put("application_deadline", data.end)
                put("exam_date", data.examDate)
                put("application_url", data.url)
                put("notification_url", data.url)
                put("official_source_url", data.url)
                put("source_url", data.url)
                put("status", "Active")
            }
            val id = db.insert("government_exams", null, cv)

            val ruleCv = ContentValues().apply {
                put("exam_id", id)
                put("minimum_age", data.minAge)
                put("maximum_age", data.maxAge)
                put("required_qualification", data.qual)
                put("state_requirement", "Tamil Nadu")
            }
            db.insert("exam_eligibility_rules", null, ruleCv)
        }
    }

    private fun seedJobs(db: SQLiteDatabase) {
        val jobs = listOf(
            JobData("TN Economics & Statistics Dept Office Assistant (2026)", "Dept of Economics and Statistics", "Administrative Cadre", "Chennai & District Offices", 34, "Rs. 15,700 - 50,000", "2026-09-15", "2026-10-31", 18, 37, "8th Pass", "https://www.tn.gov.in"),
            JobData("Ariyalur District Child Protection Unit (DCPU) Recruitment", "Social Defence / DCPU Ariyalur", "Child Welfare Division", "Ariyalur District", 8, "Rs. 18,500 - 35,000", "2026-09-20", "2026-10-15", 21, 42, "Undergraduate", "https://ariyalur.nic.in"),
            JobData("Erode District Child Protection Unit (DCPU) Openings", "DCPU Erode / Social Welfare", "Child Protection", "Erode District", 6, "Rs. 13,000 - 28,000", "2026-09-22", "2026-10-20", 18, 40, "10th Pass", "https://erode.nic.in"),
            JobData("Sivaganga District Child Protection Unit (DCPU) Vacancies", "DCPU Sivaganga / Social Defence", "Protection & Legal Aid", "Sivaganga District", 7, "Rs. 18,500 - 35,000", "2026-09-25", "2026-10-25", 21, 42, "Undergraduate", "https://sivaganga.nic.in"),
            JobData("Tamil Nadu Government 24,720 Mega Vacancies Notification", "Govt of Tamil Nadu", "School Education, Revenue, Health", "All 38 Districts, TN", 24720, "Rs. 19,500 - 62,000", "2026-09-10", "2026-11-30", 18, 37, "10th Pass", "https://www.tn.gov.in"),
            JobData("Tiruvallur District GMC Lab Technician & Pharmacist", "Govt Medical College Hospital", "Healthcare & Pharmacy", "Tiruvallur District", 48, "Rs. 20,600 - 65,500", "2026-09-20", "2026-10-28", 18, 35, "Diploma", "https://tiruvallur.nic.in"),
            JobData("TNSTC Engineering & Technical Apprentices 2026", "Tamil Nadu State Transport Corporation", "Mechanical & Automobile", "Chennai, Salem, Madurai, Coimbatore", 850, "Rs. 9,000 - 12,000 / month", "2026-09-15", "2026-10-31", 18, 28, "Diploma", "https://www.tnstc.in"),
            JobData("Assistant Engineer (Electrical/Civil/Mechanical)", "TNEB / TANGEDCO", "Engineering Division", "Tamil Nadu", 650, "Rs. 39,800 - 1,26,500", "2026-09-01", "2026-10-30", 18, 32, "Undergraduate", "https://www.tnebltd.gov.in"),
            JobData("Police Constable / Grade II (Armed Reserve)", "TNUSRB", "Police Department", "All Districts, TN", 3500, "Rs. 18,200 - 52,900", "2026-09-15", "2026-10-25", 18, 26, "10th Pass", "https://www.tnusrb.tn.gov.in"),
            JobData("Junior Assistant / Secretarial Staff", "Govt of Tamil Nadu", "Secretariat & Collectorates", "Chennai / All Districts", 1100, "Rs. 19,500 - 62,000", "2026-09-10", "2026-10-25", 18, 32, "10th Pass", "https://www.tnpsc.gov.in"),
            JobData("Village Administrative Officer (VAO)", "Revenue Department", "Revenue Administration", "All Taluks, TN", 550, "Rs. 19,500 - 62,000", "2026-09-10", "2026-10-25", 21, 32, "10th Pass", "https://www.tnpsc.gov.in"),
            JobData("Female Health Worker / Staff Nurse", "MRB Tamil Nadu", "Public Health & Preventive Med", "Primary Health Centres", 1400, "Rs. 14,000 - 45,000", "2026-10-01", "2026-11-05", 18, 59, "Diploma", "https://www.mrb.tn.gov.in"),
            JobData("Assistant Agricultural Officer (AAO)", "Agriculture Department", "Extension Services", "District Agriculture Offices", 480, "Rs. 20,600 - 65,500", "2026-10-15", "2026-11-20", 18, 32, "Diploma", "https://www.tnpsc.gov.in"),
            JobData("District Child Protection Officer (DCPO)", "Social Welfare & Women Empowerment", "Social Defence", "Collectorates, TN", 42, "Rs. 56,100 - 1,77,500", "2026-09-25", "2026-10-25", 26, 40, "Postgraduate", "https://www.tn.gov.in"),
            JobData("Extension Officer (Panchayat & Rural Dev)", "Rural Development Dept", "Panchayat Unions", "Tamil Nadu", 280, "Rs. 36,900 - 1,16,600", "2026-09-15", "2026-10-25", 18, 32, "Undergraduate", "https://tnrd.tn.gov.in"),
            JobData("Aavin Plant Assistant & Technician", "Tamil Nadu Co-operative Milk Producers (Aavin)", "Dairy Processing", "Chennai, Madurai, Trichy", 220, "Rs. 18,500 - 52,000", "2026-10-10", "2026-11-10", 18, 32, "10th Pass", "https://aavin.tn.gov.in"),
            JobData("Transport Corporation Driver & Conductor", "TNSTC", "Public Transport Operations", "Tamil Nadu", 1500, "Rs. 17,700 - 56,000", "2026-10-10", "2026-11-10", 24, 40, "10th Pass", "https://www.tnstc.in"),
            JobData("High Court Office Assistant & Examiner", "Madras High Court", "Judicial Administration", "Chennai & Madurai Benches", 420, "Rs. 15,700 - 50,000", "2026-11-15", "2026-12-15", 18, 32, "8th Pass", "https://www.mhc.tn.gov.in")
        )

        jobs.forEach { data ->
            val cv = ContentValues().apply {
                put("job_title", data.title)
                put("organization", data.org)
                put("department", data.dept)
                put("location", data.location)
                put("total_vacancies", data.vacancies)
                put("salary", data.salary)
                put("application_start_date", data.start)
                put("application_deadline", data.end)
                put("application_url", data.url)
                put("official_application_url", data.url)
                put("official_source_url", data.url)
                put("notification_url", data.url)
                put("official_notification_url", data.url)
                put("source_url", data.url)
                put("status", "Active")
            }
            val id = db.insert("government_jobs", null, cv)

            val ruleCv = ContentValues().apply {
                put("job_id", id)
                put("minimum_age", data.minAge)
                put("maximum_age", data.maxAge)
                put("required_qualification", data.qual)
                put("required_state", "Tamil Nadu")
            }
            db.insert("job_eligibility_rules", null, ruleCv)
        }
    }

    data class SchemeData(val name: String, val desc: String, val dept: String, val benefits: String, val start: String, val end: String, val docs: String, val income: Double?, val minAge: Int?, val maxAge: Int?, val qual: String?, val category: String?, val url: String = "https://www.tn.gov.in")
    data class ExamData(val name: String, val org: String, val desc: String, val qual: String, val start: String, val end: String, val examDate: String, val minAge: Int, val maxAge: Int, val url: String = "https://www.tnpsc.gov.in")
    data class JobData(val title: String, val org: String, val dept: String, val location: String, val vacancies: Int, val salary: String, val start: String, val end: String, val minAge: Int, val maxAge: Int, val qual: String, val url: String = "https://www.tn.gov.in")
}
