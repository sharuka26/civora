package com.civora.app.api

import com.civora.app.database.CivoraDatabase
import fi.iki.elonen.NanoHTTPD
import fi.iki.elonen.NanoHTTPD.IHTTPSession
import fi.iki.elonen.NanoHTTPD.Response
import org.json.JSONArray
import org.json.JSONObject

class NotificationHandler(private val db: CivoraDatabase) {

    fun handleList(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        try {
            val notifs = db.getNotifications(userId)
            val arr = JSONArray()
            for (n in notifs) {
                arr.put(JSONObject().apply {
                    put("id", n["notification_id"])
                    put("title", n["title"])
                    put("message", n["message"])
                    put("category", n["notification_type"])
                    put("date", n["created_at"])
                    put("read", (n["is_read"] as? Long ?: 0L) != 0L)
                })
            }
            val resp = JSONObject().put("success", true).put("notifications", arr)
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            val resp = JSONObject().put("success", false).put("message", "Database error: ${e.message}")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.INTERNAL_ERROR, "application/json", resp.toString())
        }
    }

    fun handleMarkRead(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        val body = parseBody(session)
        try {
            if (body.optBoolean("all", false)) {
                db.markAllNotificationsRead(userId)
                val resp = JSONObject().put("success", true).put("message", "All notifications marked as read")
                return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
            }
            val nid = body.optLong("id", body.optLong("notificationId", -1))
            if (nid == -1L) {
                val resp = JSONObject().put("success", false).put("message", "id required")
                return NanoHTTPD.newFixedLengthResponse(Response.Status.BAD_REQUEST, "application/json", resp.toString())
            }
            db.markNotificationRead(userId, nid)
            val resp = JSONObject().put("success", true).put("message", "Notification marked as read")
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
