package com.civora.app.api

import com.civora.app.database.CivoraDatabase
import fi.iki.elonen.NanoHTTPD
import fi.iki.elonen.NanoHTTPD.IHTTPSession
import fi.iki.elonen.NanoHTTPD.Response
import org.json.JSONArray
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Locale

class CalendarHandler(private val db: CivoraDatabase) {

    fun handleList(session: IHTTPSession): Response {
        val token = extractToken(session)
        val userId = token?.let { db.getUserIdBySession(it) }

        try {
            val arr = JSONArray()

            // 1. User manual reminders
            val userEvents = if (userId != null) {
                db.getCalendarEvents(userId)
            } else {
                db.executeQuery("SELECT * FROM calendar_events WHERE user_id IS NULL ORDER BY event_date ASC")
            }
            for (e in userEvents) {
                arr.put(serializeCalendar(e))
            }

            // 2. Official Government Exams (Deadlines & Exam Dates) - Green
            val exams = db.executeQuery("SELECT exam_id, exam_name, conducting_organization, description, application_deadline, exam_date FROM government_exams WHERE status IN ('Active', 'Upcoming', 'Open') ORDER BY application_deadline ASC")
            for (exam in exams) {
                val deadline = exam["application_deadline"] as? String
                if (!deadline.isNullOrBlank()) {
                    arr.put(JSONObject().apply {
                        put("id", "EXAM-${exam["exam_id"]}")
                        put("title", "${exam["exam_name"]} Deadline")
                        put("description", "Conducting Body: ${exam["conducting_organization"] ?: "TNPSC"}. ${exam["description"] ?: ""}")
                        put("date", deadline.trim())
                        put("time", "")
                        put("eventType", "exam")
                        put("alertType", "exam")
                        put("official", true)
                    })
                }
                val examDate = exam["exam_date"] as? String
                if (!examDate.isNullOrBlank() && examDate != deadline) {
                    arr.put(JSONObject().apply {
                        put("id", "EXAM-DATE-${exam["exam_id"]}")
                        put("title", "${exam["exam_name"]} (Exam Day)")
                        put("description", "Official Examination Date - ${exam["conducting_organization"] ?: "Board"}")
                        put("date", examDate.trim())
                        put("time", "")
                        put("eventType", "exam")
                        put("alertType", "exam")
                        put("official", true)
                    })
                }
            }

            // 3. Official Government Schemes (Application Deadlines) - Yellow/Gold
            val schemes = db.executeQuery("SELECT scheme_id, scheme_name, department, description, benefits, application_deadline FROM government_schemes WHERE status IN ('Active', 'Open') ORDER BY application_deadline ASC")
            for (scheme in schemes) {
                val deadline = scheme["application_deadline"] as? String
                if (!deadline.isNullOrBlank()) {
                    arr.put(JSONObject().apply {
                        put("id", "SCHEME-${scheme["scheme_id"]}")
                        put("title", "${scheme["scheme_name"]} Deadline")
                        put("description", "Dept: ${scheme["department"] ?: "Welfare"}. Benefit: ${scheme["benefits"] ?: "Government support"}")
                        put("date", deadline.trim())
                        put("time", "")
                        put("eventType", "scheme")
                        put("alertType", "scheme")
                        put("official", true)
                    })
                }
            }

            // 4. Official Public Sector Jobs (Application Closing Dates) - Pink
            val jobs = db.executeQuery("SELECT job_id, job_title, organization, department, total_vacancies, application_deadline FROM government_jobs WHERE status IN ('Active', 'Open') ORDER BY application_deadline ASC")
            for (job in jobs) {
                val deadline = job["application_deadline"] as? String
                if (!deadline.isNullOrBlank()) {
                    arr.put(JSONObject().apply {
                        put("id", "JOB-${job["job_id"]}")
                        put("title", "${job["job_title"]} Closing")
                        put("description", "Org: ${job["organization"] ?: "Govt"} (${job["department"] ?: "TN"}). Vacancies: ${job["total_vacancies"] ?: "Multiple"}")
                        put("date", deadline.trim())
                        put("time", "")
                        put("eventType", "job")
                        put("alertType", "job")
                        put("official", true)
                    })
                }
            }

            val resp = JSONObject().put("success", true).put("calendar", arr)
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            return errorResp("Database error: ${e.message}")
        }
    }

    fun handleAdd(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        val body = parseBody(session)
        try {
            val d = body.optString("date", SimpleDateFormat("yyyy-MM-dd", Locale.US).format(java.util.Date()))
            val t = parseTime24h(body.optString("time"))
            val eventDate = "$d $t"
            db.addCalendarEvent(
                userId,
                body.optString("title", "Reminder"),
                body.optString("description", ""),
                mapEventType(body.optString("alertType")),
                eventDate
            )
            val resp = JSONObject().put("success", true).put("message", "Calendar reminder saved")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            return errorResp("Database error: ${e.message}")
        }
    }

    fun handleUpdate(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        val body = parseBody(session)
        val eventId = body.optLong("id", body.optLong("eventId", -1))
        if (eventId == -1L) return errorResp("id required")
        try {
            val d = body.optString("date").takeIf { it.isNotEmpty() }
            val t = parseTime24h(body.optString("time"))
            val eventDate = if (d != null) "$d $t" else null
            val eventType = body.optString("alertType").takeIf { it.isNotEmpty() }?.let { mapEventType(it) }
            db.updateCalendarEvent(eventId, userId,
                body.optString("title").takeIf { it.isNotEmpty() },
                body.optString("description").takeIf { it.isNotEmpty() },
                eventType, eventDate)
            val resp = JSONObject().put("success", true).put("message", "Event updated")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            return errorResp("Database error: ${e.message}")
        }
    }

    fun handleDeleteEvent(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        val body = parseBody(session)
        val eventId = body.optLong("id", body.optLong("eventId", -1))
        if (eventId == -1L) return errorResp("id required")
        try {
            db.deleteCalendarEvent(eventId, userId)
            val resp = JSONObject().put("success", true).put("message", "Event deleted")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            return errorResp("Database error: ${e.message}")
        }
    }

    private fun serializeCalendar(row: Map<String, Any?>): JSONObject {
        val when_ = row["event_date"] as? String ?: ""
        val dateStr = when_.split(" ").firstOrNull() ?: ""

        return JSONObject().apply {
            put("id", row["event_id"])
            put("title", row["title"])
            put("description", row["description"] ?: "")
            put("date", dateStr)
            put("time", "")
            put("eventType", row["event_type"] ?: "reminder")
            put("alertType", row["event_type"] ?: "reminder")
            put("official", row["user_id"] == null)
        }
    }

    private fun mapEventType(value: String): String {
        return when (value.trim().lowercase()) {
            "exam", "exam_date" -> "exam_date"
            "job", "application_deadline", "deadline" -> "application_deadline"
            "scheme" -> "application_deadline"
            "personal" -> "personal"
            else -> "reminder"
        }
    }

    private fun parseTime24h(value: String): String {
        if (value.isEmpty()) return "09:00:00"
        val v = value.trim().uppercase()
        try {
            if ("AM" in v || "PM" in v) {
                val sdf = SimpleDateFormat("hh:mm a", Locale.US)
                val sdfOut = SimpleDateFormat("HH:mm:ss", Locale.US)
                return sdfOut.format(sdf.parse(v)!!)
            }
            if (v.length == 5) return "$v:00"
            return v
        } catch (e: Exception) {
            return "09:00:00"
        }
    }

    private fun authError(): Response {
        val resp = JSONObject().put("success", false).put("message", "Authentication required")
        return NanoHTTPD.newFixedLengthResponse(Response.Status.UNAUTHORIZED, "application/json", resp.toString())
    }
    private fun errorResp(msg: String): Response {
        val resp = JSONObject().put("success", false).put("message", msg)
        return NanoHTTPD.newFixedLengthResponse(Response.Status.BAD_REQUEST, "application/json", resp.toString())
    }
}
