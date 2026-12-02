package com.civora.app.api

import fi.iki.elonen.NanoHTTPD.IHTTPSession
import fi.iki.elonen.NanoHTTPD.Response
import org.json.JSONObject
import org.json.JSONArray
import fi.iki.elonen.NanoHTTPD
import java.io.InputStream
import java.io.InputStreamReader
import java.io.BufferedReader

fun parseBody(session: IHTTPSession): JSONObject {
    try {
        val map = HashMap<String, String>()
        session.parseBody(map)
        // NanoHTTPD puts JSON body under "postData" key
        val postData = map["postData"] ?: map["content"]
        if (!postData.isNullOrEmpty()) {
            return JSONObject(postData)
        }
        // Fallback: read raw body from inputStream
        val contentLength = session.headers["content-length"]?.toIntOrNull() ?: 0
        if (contentLength > 0) {
            val buffer = ByteArray(contentLength)
            session.inputStream.read(buffer, 0, contentLength)
            val raw = String(buffer, Charsets.UTF_8).trim()
            if (raw.isNotEmpty() && raw.startsWith("{")) {
                return JSONObject(raw)
            }
        }
    } catch (e: Exception) {
        // Ignore parse errors
    }
    return JSONObject()
}

fun extractToken(session: IHTTPSession): String? {
    // 1. Try Authorization header (case-insensitive)
    val authHeader = session.headers["authorization"]
        ?: session.headers["Authorization"]
    if (!authHeader.isNullOrEmpty() && authHeader.startsWith("Bearer ")) {
        return authHeader.substring(7).trim()
    }
    // 2. Try query param ?token=
    val tokenParam = session.parms?.get("token")
    if (!tokenParam.isNullOrEmpty()) return tokenParam
    // 3. Try sessionToken inside request body (most reliable on Android)
    return try {
        val map = HashMap<String, String>()
        try { session.parseBody(map) } catch (e: Exception) { }
        val postData = map["postData"] ?: map["content"] ?: ""
        if (postData.isNotEmpty()) {
            val json = JSONObject(postData)
            val t = json.optString("sessionToken")
            if (t.isNotEmpty()) t else null
        } else null
    } catch (e: Exception) { null }
}

fun errorResponse(message: String, status: Response.Status = Response.Status.BAD_REQUEST): Response {
    val json = JSONObject()
    json.put("success", false)
    json.put("message", message)
    return NanoHTTPD.newFixedLengthResponse(status, "application/json", json.toString())
}
