package com.civora.app.api

import com.civora.app.database.CivoraDatabase
import com.civora.app.utils.PasswordUtils
import fi.iki.elonen.NanoHTTPD
import fi.iki.elonen.NanoHTTPD.IHTTPSession
import fi.iki.elonen.NanoHTTPD.Response
import org.json.JSONObject
import java.util.UUID

class AuthHandler(private val db: CivoraDatabase) {

    fun handleRegister(session: IHTTPSession): Response {
        val body = parseBody(session)
        val name = body.optString("name").trim()
        val email = body.optString("email").trim().lowercase()
        val mobile = body.optString("mobile").trim()
        val password = body.optString("password")

        if (name.isEmpty() || email.isEmpty() || password.isEmpty()) {
            return jsonResp(false, "Name, email, and password are required", 400)
        }
        if (mobile.isEmpty()) {
            return jsonResp(false, "Mobile number is required", 400)
        }
        if (password.length < 8) {
            return jsonResp(false, "Password must be at least 8 characters", 400)
        }

        try {
            val existingEmail = db.getUserByEmail(email)
            val existingMobile = db.getUserByMobile(mobile)
            if (existingEmail != null || existingMobile != null) {
                return jsonResp(false, "An account with this email or mobile already exists", 409)
            }

            val hashedPassword = PasswordUtils.hashPassword(password)
            val userId = db.createUser(name, email, mobile, hashedPassword)

            if (userId == -1L) {
                return jsonResp(false, "Failed to create user", 500)
            }

            db.createNotification(userId, "Welcome to Civora Platform!",
                "Hello $name, your account is registered. Please complete your One-Time Eligibility Profile.")

            val token = UUID.randomUUID().toString()
            db.createSession(userId, token)

            val user = serializeUser(userId)
            val resp = JSONObject()
            resp.put("success", true)
            resp.put("message", "Registration successful")
            resp.put("user", user)
            resp.put("sessionToken", token)
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())

        } catch (e: Exception) {
            return jsonResp(false, "Database error: ${e.message}", 500)
        }
    }

    fun handleLogin(session: IHTTPSession): Response {
        val body = parseBody(session)
        val loginId = (body.optString("email").ifEmpty { body.optString("mobile") }).trim()
        val password = body.optString("password")

        if (loginId.isEmpty() || password.isEmpty()) {
            return jsonResp(false, "Email/Mobile and password are required", 400)
        }

        try {
            val userRow = db.getUserByEmailOrMobile(loginId)
            if (userRow == null) {
                return jsonResp(false, "Invalid credentials. Please check your email/mobile or password.", 401)
            }

            val storedHash = userRow["password_hash"] as? String ?: ""
            if (!PasswordUtils.verifyPassword(password, storedHash)) {
                return jsonResp(false, "Invalid credentials. Please check your email/mobile or password.", 401)
            }

            val status = userRow["account_status"] as? String ?: ""
            if (status != "active") {
                return jsonResp(false, "This account is not active", 403)
            }

            val userId = (userRow["user_id"] as? Number)?.toLong() ?: return jsonResp(false, "Invalid user record", 500)
            db.updateLastLogin(userId)

            val token = UUID.randomUUID().toString()
            db.createSession(userId, token)

            val resp = JSONObject()
            resp.put("success", true)
            resp.put("message", "Login successful")
            resp.put("user", serializeUser(userId))
            resp.put("sessionToken", token)
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())

        } catch (e: Exception) {
            return jsonResp(false, "Database error: ${e.message}", 500)
        }
    }

    fun handleLogout(session: IHTTPSession): Response {
        val token = extractToken(session)
        if (token != null) {
            db.deleteSession(token)
        }
        // Also try from body
        val body = try { parseBody(session) } catch (e: Exception) { JSONObject() }
        val bodyToken = body.optString("sessionToken")
        if (bodyToken.isNotEmpty()) {
            db.deleteSession(bodyToken)
        }
        return jsonResp(true, "Logged out")
    }

    fun handleValidateSession(session: IHTTPSession): Response {
        val body = parseBody(session)
        val token = body.optString("sessionToken").ifEmpty { extractToken(session) ?: "" }
        if (token.isEmpty()) {
            return jsonResp(false, "Invalid or expired session", 401)
        }
        val userId = db.getUserIdBySession(token)
        if (userId == null) {
            return jsonResp(false, "Invalid or expired session", 401)
        }
        val resp = JSONObject()
        resp.put("success", true)
        resp.put("user", serializeUser(userId))
        return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
    }

    fun handleProfile(session: IHTTPSession): Response {
        val token = extractToken(session)
            ?: return jsonResp(false, "Authentication required", 401)
        val userId = db.getUserIdBySession(token)
            ?: return jsonResp(false, "Authentication required", 401)

        val resp = JSONObject()
        resp.put("success", true)
        resp.put("profile", serializeUser(userId))
        return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
    }

    fun serializeUser(userId: Long): JSONObject {
        val userRow = db.getUserById(userId) ?: return JSONObject()
        val profile = db.getUserProfile(userId)
        val edu = db.getUserEducation(userId)
        val elig = db.getUserEligibility(userId)

        val result = JSONObject()
        result.put("id", userRow["user_id"])
        result.put("name", userRow["full_name"])
        result.put("email", userRow["email"])
        result.put("mobile", userRow["mobile"])
        result.put("accountStatus", userRow["account_status"])
        result.put("createdAt", userRow["created_at"])

        val completedVal = profile?.get("profile_completed")
        val isOnboarded = when (completedVal) {
            is Number -> completedVal.toInt() == 1
            is String -> completedVal == "1" || completedVal.equals("true", ignoreCase = true)
            else -> false
        }
        result.put("isOnboarded", isOnboarded)
        result.put("district", profile?.get("district") ?: "Chennai")

        if (profile != null) {
            result.put("dob", profile["date_of_birth"] ?: "")
            result.put("gender", profile["gender"] ?: "")
            result.put("state", profile["state"] ?: "Tamil Nadu")
            result.put("address", profile["address"] ?: "")
            result.put("aadhaarNumber", profile["aadhaar_number"] ?: "")
            result.put("aparId", profile["apar_id"] ?: "")
            result.put("interestedField", profile["interested_field"] ?: "")
            result.put("exServiceman", profile["ex_serviceman"] ?: "")
        }
        if (elig != null) {
            result.put("age", elig["age"])
            result.put("community", elig["category"])
            result.put("annualIncome", elig["annual_income"])
            val disVal = elig["disability_status"]
            val hasDisability = when (disVal) {
                is Number -> disVal.toInt() != 0
                is String -> disVal == "1" || disVal.equals("true", ignoreCase = true)
                else -> false
            }
            result.put("disabilityStatus", hasDisability)
            result.put("employmentStatus", elig["employment_status"])
        }
        if (edu != null) {
            result.put("qualification", edu["qualification_level"])
            result.put("course", edu["course"])
        }
        return result
    }

    private fun jsonResp(success: Boolean, message: String, code: Int = 200): Response {
        val json = JSONObject()
        json.put("success", success)
        json.put("message", message)
        val status = when (code) {
            400 -> Response.Status.BAD_REQUEST
            401 -> Response.Status.UNAUTHORIZED
            403 -> Response.Status.FORBIDDEN
            409 -> Response.Status.METHOD_NOT_ALLOWED // closest for conflict
            500 -> Response.Status.INTERNAL_ERROR
            else -> Response.Status.OK
        }
        return NanoHTTPD.newFixedLengthResponse(status, "application/json", json.toString())
    }
}
