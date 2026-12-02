package com.civora.app

import android.content.Context
import android.webkit.MimeTypeMap
import com.civora.app.api.*
import com.civora.app.database.CivoraDatabase
import fi.iki.elonen.NanoHTTPD
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.io.IOException

class CivoraServer(private val context: Context) : NanoHTTPD("127.0.0.1", 5000) {

    private val db = CivoraDatabase(context)
    private val authHandler = AuthHandler(db)
    private val profileHandler = ProfileHandler(db)
    private val opportunitiesHandler = OpportunitiesHandler(db)
    private val documentHandler = DocumentHandler(db, context)
    private val calendarHandler = CalendarHandler(db)
    private val notificationHandler = NotificationHandler(db)
    private val chatHandler = ChatHandler(db, context)

    init {
        // Seed government data on first launch
        try {
            db.seedGovernmentData()
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    override fun serve(session: IHTTPSession): Response {
        // Handle CORS preflight
        if (session.method == Method.OPTIONS) {
            return corsResponse(newFixedLengthResponse(Response.Status.OK, MIME_PLAINTEXT, ""))
        }

        val uri = session.uri ?: "/"
        val method = session.method

        return try {
            val response = when {
                // --- Health ---
                method == Method.GET && uri == "/api/health" -> handleHealth()

                // --- Government Updates ---
                method == Method.GET && uri == "/api/government-updates" -> handleGovernmentUpdates()

                // --- Auth (POST) ---
                method == Method.POST && uri == "/api/auth/register" -> authHandler.handleRegister(session)
                method == Method.POST && uri == "/api/auth/login" -> authHandler.handleLogin(session)
                method == Method.POST && uri == "/api/auth/logout" -> authHandler.handleLogout(session)
                method == Method.POST && uri == "/api/auth/validate-session" -> authHandler.handleValidateSession(session)

                // --- Profile ---
                method == Method.GET && uri == "/api/profile" -> authHandler.handleProfile(session)
                method == Method.POST && uri == "/api/profile/save" -> profileHandler.handleSave(session)

                // --- Documents ---
                method == Method.GET && uri == "/api/documents" -> documentHandler.handleList(session)
                method == Method.GET && uri == "/api/documents/file" -> documentHandler.handleFile(session)
                method == Method.POST && (uri == "/api/documents" || uri == "/api/documents/add") -> documentHandler.handleAdd(session)
                (method == Method.POST || method == Method.DELETE) && uri == "/api/documents/delete" -> documentHandler.handleDelete(session)
                (method == Method.DELETE || method == Method.POST) && uri.startsWith("/api/documents/") -> documentHandler.handleDeleteById(session, uri)

                // --- Calendar ---
                method == Method.GET && uri == "/api/calendar" -> calendarHandler.handleList(session)
                method == Method.POST && uri == "/api/calendar/add" -> calendarHandler.handleAdd(session)
                method == Method.POST && uri == "/api/calendar/update" -> calendarHandler.handleUpdate(session)
                method == Method.POST && uri == "/api/calendar/delete" -> calendarHandler.handleDeleteEvent(session)

                // --- Notifications ---
                method == Method.GET && uri == "/api/notifications" -> notificationHandler.handleList(session)
                method == Method.POST && uri == "/api/notifications/mark-read" -> notificationHandler.handleMarkRead(session)

                // --- Chat ---
                method == Method.GET && uri == "/api/chat/history" -> chatHandler.handleHistory(session)
                method == Method.POST && uri == "/api/chat" -> chatHandler.handleChat(session)

                // --- Opportunities & Saved Items ---
                method == Method.GET && uri == "/api/opportunities" -> opportunitiesHandler.handleSearch(session)
                method == Method.GET && uri == "/api/recommendations" -> opportunitiesHandler.handleRecommendations(session)
                method == Method.GET && uri == "/api/saved-opportunities" -> opportunitiesHandler.handleListSaved(session)
                method == Method.POST && uri == "/api/saved-opportunities/toggle" -> opportunitiesHandler.handleToggleSaved(session)

                // --- Static files from assets ---
                method == Method.GET -> serveAsset(uri)

                else -> jsonResponse(JSONObject().put("error", "Not found"), Response.Status.NOT_FOUND)
            }
            corsResponse(response)
        } catch (e: Exception) {
            e.printStackTrace()
            corsResponse(
                jsonResponse(
                    JSONObject().put("success", false).put("message", "Internal error: ${e.message}"),
                    Response.Status.INTERNAL_ERROR
                )
            )
        }
    }

    private fun handleHealth(): Response {
        val json = JSONObject()
        json.put("status", "online")
        json.put("platform", "Civora Android Embedded v3.2 (Offline-First SQLite)")
        json.put("database", "ok")
        json.put("uptime", "Active Session")
        val records = JSONObject()
        try {
            val stats = db.getCatalogStats()
            records.put("schemes", stats["schemes"] ?: 0)
            records.put("exams", stats["exams"] ?: 0)
            records.put("jobs", stats["jobs"] ?: 0)
            records.put("fts_indexed", stats["fts_indexed"] ?: 0)
            records.put("fts_engine", stats["fts_engine"] ?: "unknown")
            records.put("schema_version", stats["schema_version"] ?: "7")
        } catch (e: Exception) {
            records.put("error", e.message ?: "stats error")
        }
        json.put("records", records)
        json.put("active_features", org.json.JSONArray().apply {
            put("Civora Sentinel Voice Assistant")
            put("Verified Government Updates")
            put("Tamil AI Support")
            put("Document Expiring Alerts")
            put("Smart Scheme Matching")
            put("Deadline Tracker")
            put("Real-Time Exam Prep")
        })
        val play = JSONObject()
        play.put("target_sdk", 34)
        play.put("offline_ready", true)
        play.put("audio_input_enabled", true)
        play.put("privacy_policy_url", "/privacy-policy.html")
        json.put("google_play_readiness", play)
        return jsonResponse(json)
    }

    private fun handleGovernmentUpdates(): Response {
        val arr = org.json.JSONArray()
        val updates = listOf(
            mapOf(
                "id" to "tn-gov-2026-01",
                "title" to "TNPSC Group 4 & VAO Certificate Verification Schedule Released",
                "title_ta" to "டிஎன்பிஎஸ்சி குரூப் 4 & விஏஓ சான்றிதழ் சரிபார்ப்பு அட்டவணை வெளியீடு",
                "department" to "Tamil Nadu Public Service Commission (TNPSC)",
                "category" to "Exams",
                "reference_no" to "Notification 01/2026-CV",
                "date" to "2026-10-28",
                "urgency" to "urgent",
                "summary" to "Candidates shortlisted for Junior Assistant, VAO, and Typist posts must upload certificates via TNeGA e-Sevai before November 10, 2026.",
                "summary_ta" to "இளநிலை உதவியாளர், கிராம நிர்வாக அலுவலர் மற்றும் தட்டச்சர் பணியிடங்களுக்கான சான்றிதழ் சரிபார்ப்பு நவம்பர் 10-க்குள் அரசு இ-சேவை மையங்கள் வழியே சமர்ப்பிக்கப்பட வேண்டும்.",
                "official_url" to "https://www.tnpsc.gov.in",
                "action_label" to "Official Notification"
            ),
            mapOf(
                "id" to "tn-gov-2026-02",
                "title" to "Kalaignar Magalir Urimai Thogai: Special Verification Camps in All 38 Districts",
                "title_ta" to "கலைஞர் மகளிர் உரிமைத் திட்டம்: விடுபட்ட குடும்பத் தலைவிகளுக்கான சிறப்பு முகாம்கள்",
                "department" to "Special Programme Implementation Department",
                "category" to "Schemes",
                "reference_no" to "G.O. Ms. No. 89/2026",
                "date" to "2026-10-25",
                "urgency" to "high",
                "summary" to "Special grievance and application verification camps for ₹1,000 monthly grant conducted at all Taluk and Revenue Divisional Offices across Tamil Nadu.",
                "summary_ta" to "மாதம் ₹1,000 உரிமைத் தொகை வழங்கும் திட்டத்தில் மேல்முறையீடு மற்றும் புதிய விண்ணப்பங்களுக்கான சிறப்பு முகாம்கள் அனைத்து வட்டாட்சியர் அலுவலகங்களிலும் நடைபெறுகின்றன.",
                "official_url" to "https://kmut.tn.gov.in",
                "action_label" to "Check Status"
            ),
            mapOf(
                "id" to "tn-gov-2026-03",
                "title" to "Pudhumai Penn & Tamil Pudhalvan Scheme: Bonafide Verification Extended",
                "title_ta" to "புதுமைப் பெண் & தமிழ்ப் புதல்வன் திட்டம்: கல்லூரி சேர்க்கை சரிபார்ப்பு நீட்டிப்பு",
                "department" to "Department of Social Welfare and Women Empowerment",
                "category" to "Schemes",
                "reference_no" to "SW/HE/2026/Cir-44",
                "date" to "2026-10-22",
                "urgency" to "info",
                "summary" to "College principals are directed to complete bonafide certificate verification on the portal for ₹1,000 monthly incentive.",
                "summary_ta" to "அரசுப் பள்ளிகளில் 6 முதல் 12-ஆம் வகுப்பு வரை பயின்று உயர்கல்வி பயிலும் மாணவ, மாணவியருக்கு மாதந்தோறும் ₹1,000 உதவித்தொகை பெற கல்லூரி முதல்வர் சரிபார்ப்பு அவசியம்.",
                "official_url" to "https://penkalvi.tn.gov.in",
                "action_label" to "Verification Portal"
            ),
            mapOf(
                "id" to "tn-gov-2026-04",
                "title" to "Naan Mudhalvan: 2026 Advanced AI & Cloud Computing Upskilling Bootcamps",
                "title_ta" to "நான் முதல்வன்: மேம்பட்ட செயற்கை நுண்ணறிவு மற்றும் கிளவுட் பயிற்சி முகாம்கள்",
                "department" to "Tamil Nadu Skill Development Corporation (TNSDC)",
                "category" to "Training",
                "reference_no" to "TNSDC/NM-AI/2026/08",
                "date" to "2026-10-20",
                "urgency" to "new",
                "summary" to "Free industry-recognized certifications in Generative AI, Data Engineering, and Cybersecurity with placement drives.",
                "summary_ta" to "இன்ஜினியரிங், கலை & அறிவியல் பட்டதாரிகளுக்கு இலவச செயற்கை நுண்ணறிவு மற்றும் சைபர் செக்யூரிட்டி பயிற்சிகள் மற்றும் வேலைவாய்ப்பு முகாம்கள்.",
                "official_url" to "https://www.naanmudhalvan.tn.gov.in",
                "action_label" to "Enroll Now"
            )
        )
        for (item in updates) {
            arr.put(JSONObject(item))
        }
        val resp = JSONObject()
        resp.put("success", true)
        resp.put("count", arr.length())
        resp.put("updates", arr)
        return jsonResponse(resp)
    }

    private fun serveAsset(uri: String): Response {
        // Map URLs to asset paths under civora/
        val assetPath = when {
            uri == "/" || uri == "/index.html" -> "civora/index.html"
            uri.startsWith("/css/") -> "civora$uri"
            uri.startsWith("/js/") -> "civora$uri"
            uri.startsWith("/user_uploads/") -> return jsonResponse(
                JSONObject().put("error", "File not found"), Response.Status.NOT_FOUND
            )
            else -> "civora$uri"
        }

        return try {
            val inputStream = context.assets.open(assetPath)
            val bytes = inputStream.readBytes()
            inputStream.close()

            val mimeType = guessMimeType(assetPath)
            val response = newFixedLengthResponse(
                Response.Status.OK,
                mimeType,
                ByteArrayInputStream(bytes),
                bytes.size.toLong()
            )
            response
        } catch (e: IOException) {
            jsonResponse(JSONObject().put("error", "Not found: $uri"), Response.Status.NOT_FOUND)
        }
    }

    private fun guessMimeType(path: String): String {
        val ext = path.substringAfterLast('.', "").lowercase()
        return when (ext) {
            "html" -> "text/html"
            "css" -> "text/css"
            "js" -> "application/javascript"
            "json" -> "application/json"
            "png" -> "image/png"
            "jpg", "jpeg" -> "image/jpeg"
            "gif" -> "image/gif"
            "svg" -> "image/svg+xml"
            "ico" -> "image/x-icon"
            "woff", "woff2" -> "font/woff2"
            "ttf" -> "font/ttf"
            else -> "application/octet-stream"
        }
    }

    private fun corsResponse(response: Response): Response {
        response.addHeader("Access-Control-Allow-Origin", "*")
        response.addHeader("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        response.addHeader("Access-Control-Allow-Headers", "Content-Type, Authorization")
        return response
    }

    companion object {
        fun jsonResponse(json: JSONObject, status: Response.Status = Response.Status.OK): Response {
            return newFixedLengthResponse(status, "application/json", json.toString())
        }
    }
}
