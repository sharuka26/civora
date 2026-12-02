package com.civora.app.api

import com.civora.app.database.CivoraDatabase
import com.civora.app.utils.EligibilityEngine
import fi.iki.elonen.NanoHTTPD
import fi.iki.elonen.NanoHTTPD.IHTTPSession
import fi.iki.elonen.NanoHTTPD.Response
import org.json.JSONArray
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.*

class OpportunitiesHandler(private val db: CivoraDatabase) {

    fun handleSearch(session: IHTTPSession): Response {
        val params = session.parms ?: emptyMap()
        val search = (params["search"] ?: "").trim().lowercase()
        val category = (params["category"] ?: "").trim().lowercase()

        val token = extractToken(session)
        val userId = token?.let { db.getUserIdBySession(it) }
        val userCtx = userId?.let { buildUserCtx(it) }

        try {
            val results = mutableListOf<JSONObject>()

            if (category.isEmpty() || category == "scheme") {
                val schemes = db.getSchemes(search)
                for (s in schemes) {
                    results.add(normalizeScheme(s, userCtx))
                }
            }
            if (category.isEmpty() || category == "exam") {
                val exams = db.getExams(search)
                for (e in exams) {
                    results.add(normalizeExam(e, userCtx))
                }
            }
            if (category.isEmpty() || category == "job") {
                val jobs = db.getJobs(search)
                for (j in jobs) {
                    results.add(normalizeJob(j, userCtx))
                }
            }

            val statusRank = mapOf("eligible" to 0, "possibly_eligible" to 1, "information_incomplete" to 2, "sign_in_required" to 3, "not_eligible" to 4)
            results.sortWith(compareBy<JSONObject> {
                statusRank[it.optJSONObject("match")?.optString("status") ?: ""] ?: 9
            }.thenBy {
                it.optString("deadline", "9999-12-31")
            })

            val resp = JSONObject()
            resp.put("success", true)
            resp.put("items", JSONArray(results.map { it }))
            resp.put("personalized", userCtx != null)
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())

        } catch (e: Exception) {
            val resp = JSONObject().put("success", false).put("message", "Database error: ${e.message}")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.INTERNAL_ERROR, "application/json", resp.toString())
        }
    }

    fun handleRecommendations(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        val userCtx = buildUserCtx(userId)

        try {
            val schemes = db.getSchemes().map { normalizeScheme(it, userCtx) }
                .filter { it.optJSONObject("match")?.optString("status") in listOf("eligible", "possibly_eligible", "information_incomplete") }
                .sortedWith(compareBy(
                    { if (it.optJSONObject("match")?.optString("status") == "eligible") 0 else if (it.optJSONObject("match")?.optString("status") == "possibly_eligible") 1 else 2 },
                    { it.optString("deadline") }
                ))
                .take(20)

            val exams = db.getExams().map { normalizeExam(it, userCtx) }
                .filter { it.optJSONObject("match")?.optString("status") in listOf("eligible", "possibly_eligible", "information_incomplete") }
                .sortedWith(compareBy(
                    { if (it.optJSONObject("match")?.optString("status") == "eligible") 0 else if (it.optJSONObject("match")?.optString("status") == "possibly_eligible") 1 else 2 },
                    { it.optString("deadline") }
                ))
                .take(20)

            val jobs = db.getJobs().map { normalizeJob(it, userCtx) }
                .filter { it.optJSONObject("match")?.optString("status") in listOf("eligible", "possibly_eligible", "information_incomplete") }
                .sortedWith(compareBy(
                    { if (it.optJSONObject("match")?.optString("status") == "eligible") 0 else if (it.optJSONObject("match")?.optString("status") == "possibly_eligible") 1 else 2 },
                    { it.optString("deadline") }
                ))
                .take(20)

            val resp = JSONObject()
            resp.put("success", true)
            resp.put("schemes", JSONArray(schemes))
            resp.put("jobs", JSONArray(jobs))
            resp.put("exams", JSONArray(exams))
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())

        } catch (e: Exception) {
            val resp = JSONObject().put("success", false).put("message", "Database error: ${e.message}")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.INTERNAL_ERROR, "application/json", resp.toString())
        }
    }

    private fun buildUserCtx(userId: Long): Map<String, Any?> {
        val profile = db.getUserProfile(userId)
        val edu = db.getUserEducation(userId)
        val elig = db.getUserEligibility(userId)

        var age: Int? = (elig?.get("age") as? Number)?.toInt()
        if (age == null) {
            val dob = (profile?.get("date_of_birth") as? String)
            if (!dob.isNullOrBlank()) {
                try {
                    val sdf = SimpleDateFormat("yyyy-MM-dd", Locale.US)
                    val dobDate = sdf.parse(dob)
                    if (dobDate != null) {
                        val today = Calendar.getInstance()
                        val birth = Calendar.getInstance().apply { time = dobDate }
                        var calculatedAge = today.get(Calendar.YEAR) - birth.get(Calendar.YEAR)
                        if (today.get(Calendar.DAY_OF_YEAR) < birth.get(Calendar.DAY_OF_YEAR)) {
                            calculatedAge--
                        }
                        age = calculatedAge
                    }
                } catch (e: Exception) { /* ignore */ }
            }
        }

        val state = (profile?.get("state") as? String)?.takeIf { it.isNotBlank() } ?: "Tamil Nadu"

        return mapOf(
            "user_id" to userId,
            "age" to age,
            "state" to state,
            "community" to elig?.get("category"),
            "annual_income" to elig?.get("annual_income"),
            "gender" to profile?.get("gender"),
            "qualification_level" to EligibilityEngine.qualificationLevel(edu?.get("qualification_level") as? String),
            "highest_qualification" to edu?.get("qualification_level"),
            "employment_status" to elig?.get("employment_status")
        )
    }

    private fun normalizeScheme(row: Map<String, Any?>, userCtx: Map<String, Any?>?): JSONObject {
        val rule = mapOf(
            "minimum_age" to row["minimum_age"], "maximum_age" to row["maximum_age"],
            "required_qualification" to row["required_qualification"],
            "income_limit" to row["income_limit"],
            "category_requirement" to (row["required_category"] ?: row["category_requirement"]),
            "state_requirement" to (row["state_requirement"] ?: row["state"] ?: "Tamil Nadu")
        )
        val (matchStatus, matchReasons) = matchFor(rule, userCtx)
        return JSONObject().apply {
            put("id", "SCHEME-${row["scheme_id"]}")
            put("title", row["scheme_name"])
            put("titleTa", row["title_ta"] ?: JSONObject.NULL)
            put("category", "scheme")
            put("type", row["category"])
            put("department", row["department"])
            put("organization", row["official_source_url"])
            put("location", row["state"] ?: "Tamil Nadu")
            put("eligibility", row["required_qualification"] ?: "See notification")
            put("description", row["description"])
            put("documents", JSONArray((row["required_documents"] as? String ?: "").split(",").filter { it.trim().isNotEmpty() }))
            put("officialStatus", statusLabel(row["application_deadline"] as? String, row["status"] as? String))
            put("deadline", row["application_deadline"])
            val schemeUrl = (row["official_application_url"]
                ?: row["official_source_url"]
                ?: row["official_notification_url"]
                ?: "https://www.tn.gov.in/schemes") as? String ?: "https://www.tn.gov.in"
            put("officialLink", schemeUrl)
            put("applyUrl", schemeUrl)
            put("sourceUrl", row["source_url"] ?: row["official_source_url"] ?: schemeUrl)
            put("notificationPdfUrl", row["notification_pdf_url"] ?: row["official_notification_url"] ?: JSONObject.NULL)
            put("applicationMode", row["application_mode"] ?: JSONObject.NULL)
            put("applicationProcedure", row["application_procedure"] ?: JSONObject.NULL)
            put("applicationProcedureTa", row["application_procedure_ta"] ?: JSONObject.NULL)
            put("applicationFee", row["application_fee"] ?: JSONObject.NULL)
            put("feeConcessions", row["fee_concession_categories"] ?: JSONObject.NULL)
            put("pstmQuotaAvailable", row["pstm_quota_available"] ?: JSONObject.NULL)
            put("ageRelaxationDetails", row["age_relaxation_details"] ?: JSONObject.NULL)
            put("helplineNumber", row["helpline_number"] ?: JSONObject.NULL)
            put("districtScope", row["district_scope"] ?: JSONObject.NULL)
            put("verificationReference", row["verification_reference"] ?: JSONObject.NULL)
            put("benefits", row["benefits"])
            put("benefitsTa", row["benefits_ta"] ?: JSONObject.NULL)
            put("match", JSONObject().put("status", matchStatus).put("reasons", JSONArray(matchReasons)))
        }
    }

    private fun normalizeExam(row: Map<String, Any?>, userCtx: Map<String, Any?>?): JSONObject {
        val rule = mapOf(
            "minimum_age" to row["minimum_age"], "maximum_age" to row["maximum_age"],
            "required_qualification" to (row["required_qualification"] ?: row["qualification_required"]),
            "category_requirement" to (row["required_category"] ?: row["category_requirement"]),
            "state_requirement" to (row["state_requirement"] ?: row["state"] ?: "Tamil Nadu")
        )
        val (matchStatus, matchReasons) = matchFor(rule, userCtx)
        return JSONObject().apply {
            put("id", "EXAM-${row["exam_id"]}")
            put("title", row["exam_name"])
            put("titleTa", row["title_ta"] ?: JSONObject.NULL)
            put("category", "exam")
            put("type", "exam")
            put("department", row["official_source_url"])
            put("organization", row["conducting_organization"])
            put("location", row["state"] ?: "Tamil Nadu")
            put("eligibility", row["qualification_required"] ?: "See notification")
            put("description", row["description"])
            put("documents", JSONArray())
            put("officialStatus", statusLabel(row["application_deadline"] as? String, row["status"] as? String))
            put("deadline", row["application_deadline"])
            put("examDate", row["exam_date"] ?: JSONObject.NULL)
            val examUrl = (row["application_url"]
                ?: row["notification_url"]
                ?: row["official_source_url"]
                ?: "https://www.tnpsc.gov.in") as? String ?: "https://www.tnpsc.gov.in"
            put("officialLink", examUrl)
            put("applyUrl", examUrl)
            put("sourceUrl", row["source_url"] ?: row["official_source_url"] ?: examUrl)
            put("notificationPdfUrl", row["notification_url"] ?: JSONObject.NULL)
            put("syllabusUrl", row["syllabus_url"] ?: JSONObject.NULL)
            put("examMode", row["exam_mode"] ?: JSONObject.NULL)
            put("selectionStages", row["selection_stages"] ?: JSONObject.NULL)
            put("examPattern", row["exam_pattern_summary"] ?: JSONObject.NULL)
            put("applicationFee", row["application_fee_general"] ?: JSONObject.NULL)
            put("feeConcessions", row["fee_concession_categories"] ?: JSONObject.NULL)
            put("pstmQuotaAvailable", row["pstm_quota_available"] ?: JSONObject.NULL)
            put("ageRelaxationDetails", row["age_relaxation_details"] ?: JSONObject.NULL)
            put("totalVacancies", row["total_vacancies"] ?: JSONObject.NULL)
            put("verificationReference", row["verification_reference"] ?: JSONObject.NULL)
            put("match", JSONObject().put("status", matchStatus).put("reasons", JSONArray(matchReasons)))
        }
    }

    private fun normalizeJob(row: Map<String, Any?>, userCtx: Map<String, Any?>?): JSONObject {
        val rule = mapOf(
            "minimum_age" to row["minimum_age"], "maximum_age" to row["maximum_age"],
            "required_qualification" to row["required_qualification"],
            "category_requirement" to (row["required_category"] ?: row["category_requirement"]),
            "required_state" to (row["required_state"] ?: row["location"] ?: "Tamil Nadu")
        )
        val (matchStatus, matchReasons) = matchFor(rule, userCtx)
        return JSONObject().apply {
            put("id", "JOB-${row["job_id"]}")
            put("title", row["job_title"])
            put("titleTa", row["title_ta"] ?: JSONObject.NULL)
            put("category", "job")
            put("type", "job")
            put("department", row["department"])
            put("organization", row["organization"])
            put("location", row["location"] ?: "Tamil Nadu")
            put("eligibility", row["required_qualification"] ?: "See notification")
            put("description", row["description"] ?: "")
            put("documents", JSONArray())
            put("officialStatus", statusLabel(row["application_deadline"] as? String, row["status"] as? String))
            put("deadline", row["application_deadline"])
            val jobUrl = (row["official_application_url"]
                ?: row["application_url"]
                ?: row["official_source_url"]
                ?: row["notification_url"]
                ?: "https://www.tn.gov.in") as? String ?: "https://www.tn.gov.in"
            put("officialLink", jobUrl)
            put("applyUrl", jobUrl)
            put("sourceUrl", row["source_url"] ?: row["official_source_url"] ?: jobUrl)
            put("notificationPdfUrl", row["notification_pdf_url"] ?: row["official_notification_url"] ?: row["notification_url"] ?: JSONObject.NULL)
            put("selectionProcedure", row["selection_procedure"] ?: JSONObject.NULL)
            put("applicationMode", row["application_mode"] ?: JSONObject.NULL)
            put("applicationFee", row["application_fee"] ?: JSONObject.NULL)
            put("feeConcessions", row["fee_concession_categories"] ?: JSONObject.NULL)
            put("pstmQuotaAvailable", row["pstm_quota_available"] ?: JSONObject.NULL)
            put("ageRelaxationDetails", row["age_relaxation_details"] ?: JSONObject.NULL)
            put("branchOrSpecialization", row["branch_or_specialization"] ?: JSONObject.NULL)
            put("totalVacancies", row["total_vacancies"] ?: JSONObject.NULL)
            put("salary", row["salary"] ?: JSONObject.NULL)
            put("verificationReference", row["verification_reference"] ?: JSONObject.NULL)
            put("match", JSONObject().put("status", matchStatus).put("reasons", JSONArray(matchReasons)))
        }
    }

    private fun matchFor(rule: Map<String, Any?>, userCtx: Map<String, Any?>?): Pair<String, List<String>> {
        if (userCtx == null) return "sign_in_required" to listOf("Sign in to see your personalized eligibility")
        val allNull = rule.values.all { it == null }
        if (allNull) return "information_incomplete" to listOf("Detailed eligibility criteria not yet available for this item.")
        return EligibilityEngine.evaluateMatch(rule, userCtx)
    }

    private fun statusLabel(deadline: String?, status: String?): String {
        val st = (status ?: "").lowercase()
        if (st !in listOf("active", "open", "upcoming")) return "Closed"
        if (deadline.isNullOrEmpty()) return "Open"
        try {
            val sdf = SimpleDateFormat("yyyy-MM-dd", Locale.US)
            val dl = sdf.parse(deadline) ?: return "Open"
            val daysLeft = (dl.time - Date().time) / (1000 * 60 * 60 * 24)
            return when {
                daysLeft < 0 -> "Closed"
                daysLeft <= 10 -> "Closing Soon"
                else -> "Open"
            }
        } catch (e: Exception) {
            return "Open"
        }
    }

    fun handleListSaved(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        try {
            val list = db.getUserSavedOpportunities(userId)
            val arr = JSONArray(list)
            val resp = JSONObject().put("success", true).put("saved", arr)
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            val resp = JSONObject().put("success", false).put("message", "Database error: ${e.message}")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.INTERNAL_ERROR, "application/json", resp.toString())
        }
    }

    fun handleToggleSaved(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        val body = parseBody(session)
        val oppId = (body.optString("opportunityId").takeIf { it.isNotBlank() }
            ?: body.optString("id")).trim()
        if (oppId.isEmpty()) {
            val resp = JSONObject().put("success", false).put("message", "opportunityId is required")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.BAD_REQUEST, "application/json", resp.toString())
        }
        try {
            val isSaved = db.toggleSavedOpportunity(userId, oppId)
            val allSaved = db.getUserSavedOpportunities(userId)
            val resp = JSONObject().put("success", true).put("saved", isSaved).put("allSaved", JSONArray(allSaved))
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            val resp = JSONObject().put("success", false).put("message", "Database error: ${e.message}")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.INTERNAL_ERROR, "application/json", resp.toString())
        }
    }

    private fun authError(): Response {
        val resp = JSONObject().put("success", false).put("message", "Authentication required")
        return NanoHTTPD.newFixedLengthResponse(Response.Status.UNAUTHORIZED, "application/json", resp.toString())
    }
}
