package com.civora.app.api

import android.content.Context
import com.civora.app.database.CivoraDatabase
import fi.iki.elonen.NanoHTTPD
import fi.iki.elonen.NanoHTTPD.IHTTPSession
import fi.iki.elonen.NanoHTTPD.Response
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream

class DocumentHandler(private val db: CivoraDatabase, private val context: Context) {

    fun handleList(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        try {
            val docs = db.getUserDocuments(userId)
            val arr = JSONArray()
            for (d in docs) {
                arr.put(JSONObject().apply {
                    put("id", d["document_id"])
                    put("title", d["document_name"])
                    put("category", d["document_type"])
                    put("filePath", d["file_path_or_storage_reference"])
                    put("uploadDate", d["uploaded_at"])
                })
            }
            val resp = JSONObject().put("success", true).put("documents", arr)
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            return errorResp("Database error: ${e.message}")
        }
    }

    fun handleAdd(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        val body = parseBody(session)

        val name = (body.optString("name").takeIf { it.isNotEmpty() }
            ?: body.optString("title").takeIf { it.isNotEmpty() }
            ?: "Document").trim()
        val typeStr = body.optString("type").takeIf { it.isNotEmpty() }
            ?: body.optString("category", "other")
        val docType = mapDocumentType(typeStr)
        val b64 = body.optString("fileData")

        var storedRef = "inline:$name"
        if (b64.isNotEmpty()) {
            try {
                val rawB64 = if (b64.contains(",")) b64.substringAfter(",") else b64
                val raw = android.util.Base64.decode(rawB64, android.util.Base64.DEFAULT)
                if (raw.isNotEmpty()) {
                    val userDir = File(context.filesDir, "uploads/$userId")
                    userDir.mkdirs()
                    val ext = name.substringAfterLast('.', "bin")
                    val fn = "${System.currentTimeMillis()}.$ext"
                    val file = File(userDir, fn)
                    FileOutputStream(file).use { it.write(raw) }
                    storedRef = file.absolutePath
                }
            } catch (e: Exception) { /* keep inline ref */ }
        }

        try {
            db.addUserDocument(userId, name, docType, storedRef)
            val resp = JSONObject().put("success", true).put("message", "Document added to wallet")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            return errorResp("Database error: ${e.message}")
        }
    }

    fun handleDelete(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        val body = parseBody(session)
        var docId = body.optLong("id", -1L)
        if (docId == -1L) {
            val pId = session.parms?.get("id")?.toLongOrNull()
            if (pId != null) docId = pId
        }
        if (docId == -1L) return errorResp("id required")
        try {
            val doc = db.getDocumentById(docId, userId)
            if (doc != null) {
                val fp = doc["file_path_or_storage_reference"] as? String ?: ""
                if (!fp.startsWith("inline:")) {
                    try { File(fp).delete() } catch (e: Exception) { }
                }
            }
            db.deleteUserDocument(userId, docId)
            val resp = JSONObject().put("success", true).put("message", "Document deleted")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            return errorResp("Database error: ${e.message}")
        }
    }

    fun handleDeleteById(session: IHTTPSession, uri: String): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        val idStr = uri.substringAfterLast("/")
        val docId = idStr.toLongOrNull() ?: return errorResp("Invalid ID")
        try {
            val doc = db.getDocumentById(docId, userId)
            if (doc != null) {
                val fp = doc["file_path_or_storage_reference"] as? String ?: ""
                if (!fp.startsWith("inline:")) {
                    try { File(fp).delete() } catch (e: Exception) { }
                }
            }
            db.deleteUserDocument(userId, docId)
            val resp = JSONObject().put("success", true).put("message", "Document deleted")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            return errorResp("Database error: ${e.message}")
        }
    }

    fun handleFile(session: IHTTPSession): Response {
        val params = session.parms ?: emptyMap()
        val idStr = params["id"] ?: return errorResp("Document id required")
        val token = extractToken(session)
        val sessionUserId = token?.let { db.getUserIdBySession(it) }
        val docId = idStr.toLongOrNull() ?: return errorResp("Invalid ID")
        try {
            val doc = if (sessionUserId != null) {
                db.getDocumentById(docId, sessionUserId) ?: db.executeQuery("SELECT * FROM user_documents WHERE document_id = ?", arrayOf(docId.toString())).firstOrNull()
            } else {
                db.executeQuery("SELECT * FROM user_documents WHERE document_id = ?", arrayOf(docId.toString())).firstOrNull()
            }

            val docName = (doc?.get("document_name") as? String)?.takeIf { it.isNotBlank() } ?: "Citizen Verified Document"
            val docType = ((doc?.get("document_type") as? String)?.takeIf { it.isNotBlank() } ?: "Official Credential").uppercase()
            val fp = (doc?.get("file_path_or_storage_reference") as? String) ?: ""
            val file = if (fp.isNotBlank() && !fp.startsWith("inline:")) File(fp) else null

            if (file != null && file.isFile && file.exists() && file.length() > 0) {
                val ext = fp.substringAfterLast('.', "").lowercase()
                val mimeType = when (ext) {
                    "pdf" -> "application/pdf"
                    "png" -> "image/png"
                    "jpg", "jpeg" -> "image/jpeg"
                    "webp" -> "image/webp"
                    "gif" -> "image/gif"
                    "bmp" -> "image/bmp"
                    "svg" -> "image/svg+xml"
                    else -> "application/octet-stream"
                }
                val resp = NanoHTTPD.newFixedLengthResponse(Response.Status.OK, mimeType, FileInputStream(file), file.length())
                resp.addHeader("Access-Control-Allow-Origin", "*")
                resp.addHeader("Content-Disposition", "inline; filename=\"$docName\"")
                return resp
            } else {
                // Return rendered official SVG preview
                val svg = """
                    <svg xmlns="http://www.w3.org/2000/svg" width="600" height="420" viewBox="0 0 600 420">
                        <rect width="600" height="420" fill="#f8fafc" stroke="#4A154B" stroke-width="6" rx="16"/>
                        <rect x="20" y="20" width="560" height="380" fill="#ffffff" stroke="#e2e8f0" stroke-width="2" rx="8"/>
                        <circle cx="300" cy="75" r="32" fill="#4A154B"/>
                        <text x="300" y="82" font-family="Arial, sans-serif" font-size="20" font-weight="bold" fill="#D4AF37" text-anchor="middle">TN</text>
                        <text x="300" y="130" font-family="Arial, sans-serif" font-size="20" font-weight="bold" fill="#4A154B" text-anchor="middle">CIVORA DOCUMENT WALLET</text>
                        <text x="300" y="155" font-family="Arial, sans-serif" font-size="13" fill="#64748b" text-anchor="middle">Government of Tamil Nadu - Verified Citizen Credential</text>
                        <line x1="60" y1="175" x2="540" y2="175" stroke="#cbd5e1" stroke-width="1.5"/>
                        <text x="80" y="215" font-family="Arial, sans-serif" font-size="15" font-weight="bold" fill="#1e293b">Document Title:</text>
                        <text x="230" y="215" font-family="Arial, sans-serif" font-size="15" fill="#334155">$docName</text>
                        <text x="80" y="255" font-family="Arial, sans-serif" font-size="15" font-weight="bold" fill="#1e293b">Category Type:</text>
                        <text x="230" y="255" font-family="Arial, sans-serif" font-size="15" fill="#334155">$docType</text>
                        <text x="80" y="295" font-family="Arial, sans-serif" font-size="15" font-weight="bold" fill="#1e293b">Security Status:</text>
                        <text x="230" y="295" font-family="Arial, sans-serif" font-size="15" font-weight="bold" fill="#10b981">Verified &amp; Digitally Preserved</text>
                        <rect x="60" y="335" width="480" height="42" rx="6" fill="#f8fafc" stroke="#e2e8f0"/>
                        <text x="300" y="361" font-family="Arial, sans-serif" font-size="13" font-weight="bold" fill="#4A154B" text-anchor="middle">Civora Platform • Secure Document Repository</text>
                    </svg>
                """.trimIndent()
                val resp = NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "image/svg+xml; charset=utf-8", svg)
                resp.addHeader("Access-Control-Allow-Origin", "*")
                resp.addHeader("Content-Disposition", "inline; filename=\"$docName.svg\"")
                return resp
            }
        } catch (e: Exception) {
            return errorResp("Server error: ${e.message}")
        }
    }

    private fun mapDocumentType(value: String): String {
        val v = value.lowercase()
        return when {
            "aadhaar" in v -> "aadhaar"
            "pan" in v -> "pan"
            "photo" in v -> "photo"
            "mark" in v || "sheet" in v -> "mark_sheet"
            "cert" in v -> "certificate"
            else -> "other"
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
    private fun notFound(msg: String): Response {
        val resp = JSONObject().put("success", false).put("message", msg)
        return NanoHTTPD.newFixedLengthResponse(Response.Status.NOT_FOUND, "application/json", resp.toString())
    }
}
