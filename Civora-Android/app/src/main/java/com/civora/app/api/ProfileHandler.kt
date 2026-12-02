package com.civora.app.api

import com.civora.app.database.CivoraDatabase
import fi.iki.elonen.NanoHTTPD
import fi.iki.elonen.NanoHTTPD.IHTTPSession
import fi.iki.elonen.NanoHTTPD.Response
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Date
import java.util.Locale

class ProfileHandler(private val db: CivoraDatabase) {

    fun handleSave(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()

        val body = parseBody(session)

        try {
            // Update User table
            db.updateUser(userId, body.optString("name").takeIf { it.isNotEmpty() },
                body.optString("mobile").takeIf { it.isNotEmpty() })

            val userState = body.optString("state").takeIf { it.isNotBlank() } ?: "Tamil Nadu"

            // Update Profile
            db.updateUserProfile(
                userId,
                body.optString("dob").takeIf { it.isNotEmpty() },
                body.optString("gender").takeIf { it.isNotEmpty() },
                userState,
                body.optString("district").takeIf { it.isNotEmpty() },
                body.optString("address").takeIf { it.isNotEmpty() },
                1,
                body.optString("aadhaarNumber").takeIf { it.isNotEmpty() },
                body.optString("aparId").takeIf { it.isNotEmpty() },
                body.optString("interestedField").takeIf { it.isNotEmpty() },
                body.optString("exServiceman").takeIf { it.isNotEmpty() }
            )

            // Calculate age from dob
            var age: Int? = null
            val dob = body.optString("dob").trim()
            if (dob.isNotEmpty()) {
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
            if (age == null && body.has("age")) {
                age = body.optInt("age")
            }

            // Update Eligibility
            val community = mapCommunity(body.optString("community"))
            val employment = mapEmploymentStatus(body.optString("employmentStatus"))
            val income = if (body.has("annualIncome")) body.optDouble("annualIncome") else null
            val disability = if (body.optString("disabilityStatus").lowercase() !in listOf("no disability", "no", "false", "0", "")) 1 else 0

            db.updateUserEligibility(userId, age, employment, income, community, disability, userState)

            // Update Education
            val qual = body.optString("qualification").takeIf { it.isNotEmpty() }
            val course = body.optString("course").takeIf { it.isNotEmpty() }
            if (qual != null || course != null) {
                db.updateUserEducation(userId, qual, course)
            }

            db.createNotification(userId, "Profile Updated", "Your eligibility profile has been refreshed.", "profile_reminder")

            val resp = JSONObject()
            resp.put("success", true)
            resp.put("message", "Profile updated successfully")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())

        } catch (e: Exception) {
            val resp = JSONObject().put("success", false).put("message", "Database error: ${e.message}")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.INTERNAL_ERROR, "application/json", resp.toString())
        }
    }

    private fun mapCommunity(value: String): String? {
        if (value.isEmpty()) return null
        return when (value.trim().lowercase()) {
            "bc (backward class)", "bcm (backward class muslim)",
            "mbc / dnc (most backward class / denotified community)",
            "bc", "bcm", "mbc", "dnc", "obc" -> "OBC"
            "sc (scheduled caste)", "sc(a) (scheduled caste arunthathiyar)", "sc", "sc(a)" -> "SC"
            "st (scheduled tribe)", "st" -> "ST"
            "fc / oc (forward class / open category)", "general", "ews" -> "General"
            else -> "General"
        }
    }

    private fun mapEmploymentStatus(value: String): String {
        return when (value.trim().lowercase()) {
            "employed" -> "Employed"
            "unemployed", "graduate", "jobseeker" -> "Unemployed"
            "student" -> "Student"
            "self-employed", "self employed", "selfemployed" -> "Self-Employed"
            else -> "Other"
        }
    }

    private fun authError(): Response {
        val resp = JSONObject().put("success", false).put("message", "Authentication required")
        return NanoHTTPD.newFixedLengthResponse(Response.Status.UNAUTHORIZED, "application/json", resp.toString())
    }
}
