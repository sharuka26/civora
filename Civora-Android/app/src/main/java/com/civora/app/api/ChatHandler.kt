package com.civora.app.api

import android.content.Context
import com.civora.app.database.CivoraDatabase
import fi.iki.elonen.NanoHTTPD
import fi.iki.elonen.NanoHTTPD.IHTTPSession
import fi.iki.elonen.NanoHTTPD.Response
import org.json.JSONArray
import org.json.JSONObject

class ChatHandler(private val db: CivoraDatabase, private val context: Context? = null) {

    private var dataset: JSONObject? = null

    init {
        try {
            context?.assets?.open("civora/sentinel_dataset.json")?.use { stream ->
                val text = stream.bufferedReader().use { it.readText() }
                dataset = JSONObject(text)
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    fun handleHistory(session: IHTTPSession): Response {
        val token = extractToken(session) ?: return authError()
        val userId = db.getUserIdBySession(token) ?: return authError()
        try {
            val messages = db.getChatHistory(userId)
            val arr = JSONArray()
            for (m in messages) {
                arr.put(JSONObject().apply {
                    put("message_id", m["message_id"])
                    put("sender", m["sender"])
                    put("message_content", m["message_content"])
                    put("created_at", m["created_at"])
                })
            }
            val resp = JSONObject().put("success", true).put("messages", arr)
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())
        } catch (e: Exception) {
            val resp = JSONObject().put("success", false).put("message", "Database error: ${e.message}")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.INTERNAL_ERROR, "application/json", resp.toString())
        }
    }

    fun handleChat(session: IHTTPSession): Response {
        val body = parseBody(session)
        val userMessage = body.optString("message").trim()
        val token = extractToken(session)
        val userId = token?.let { db.getUserIdBySession(it) }
        val userName = userId?.let { (db.getUserById(it)?.get("full_name") as? String) ?: "Citizen" } ?: "Citizen"

        val lowered = userMessage.lowercase().trim()
        val reply: String

        try {
            // Conversational context from history for natural follow-ups
            val history = userId?.let { db.getChatHistory(it) } ?: emptyList()
            val lastUserMessage = history.findLast { it["sender"] == "user" && it["message_content"].toString().isNotBlank() }?.get("message_content")?.toString()?.lowercase() ?: ""
            val contextText = if (lowered.length < 25 && lastUserMessage.isNotEmpty()) "$lowered $lastUserMessage" else lowered

            // 1. Direct Intent Matching from Dataset
            val intentMatch = matchDatasetIntent(lowered, userName)
            if (intentMatch != null && !isAskingSpecificKnowledge(lowered)) {
                reply = intentMatch
            } else {
                // 2. Knowledge Base Query (Specific Exams, Schemes, Jobs)
                val kbMatch = matchKnowledgeBase(contextText)
                if (kbMatch != null) {
                    reply = kbMatch
                } else if (isAskingAboutExams(contextText)) {
                    reply = handleExamSearch(contextText, userName)
                } else if (isAskingAboutSchemes(contextText)) {
                    reply = handleSchemeSearch(contextText, userName)
                } else if (isAskingAboutJobs(contextText)) {
                    reply = handleJobSearch(contextText, userName)
                } else {
                    // Fallback to intelligent database keyword search
                    val stopWords = setOf("what", "is", "the", "for", "me", "show", "tell", "about", "any", "do", "you", "have", "are", "there", "i", "need", "want", "to", "know", "details", "of", "can", "please", "my", "app")
                    val keywords = lowered.split(Regex("\\s+")).filter { it.isNotBlank() && !stopWords.contains(it) && it.length > 2 }.joinToString(" ")
                    val dbSchemes = if (keywords.isNotBlank()) db.getSchemes(keywords).take(3) else emptyList()
                    val dbExams = if (keywords.isNotBlank()) db.getExams(keywords).take(3) else emptyList()
                    val dbJobs = if (keywords.isNotBlank()) db.getJobs(keywords).take(3) else emptyList()

                    if (dbSchemes.isNotEmpty() || dbExams.isNotEmpty() || dbJobs.isNotEmpty()) {
                        val sb = StringBuilder("<strong>Found matching opportunities for \"$keywords\":</strong><br/><br/>")
                        for (s in dbSchemes) {
                            val url = (s["official_application_url"] as? String)?.takeIf { it.isNotBlank() } ?: "https://www.tn.gov.in"
                            sb.append("🏛️ <strong>${s["scheme_name"]}</strong><br/>")
                            sb.append("Dept: ${s["department"]} | Benefit: ${s["benefits"] ?: "Welfare support"}<br/>")
                            sb.append("📅 Deadline: ${s["application_deadline"]} | <a href=\"#\" onclick=\"CivoraApp.openExternalLink('$url'); return false;\" style=\"color:#D97706; font-weight:600; text-decoration:underline;\">Official Portal ↗</a><br/><br/>")
                        }
                        for (e in dbExams) {
                            val url = (e["application_url"] as? String)?.takeIf { it.isNotBlank() } ?: "https://www.tnpsc.gov.in"
                            sb.append("📝 <strong>${e["exam_name"]}</strong><br/>")
                            sb.append("Board: ${e["conducting_organization"]} | Requires: ${e["qualification_required"] ?: "Check eligibility"}<br/>")
                            sb.append("📅 Deadline: ${e["application_deadline"]} | <a href=\"#\" onclick=\"CivoraApp.openExternalLink('$url'); return false;\" style=\"color:#D97706; font-weight:600; text-decoration:underline;\">Official Portal ↗</a><br/><br/>")
                        }
                        for (j in dbJobs) {
                            val url = (j["application_url"] as? String)?.takeIf { it.isNotBlank() } ?: "https://www.tn.gov.in"
                            sb.append("💼 <strong>${j["job_title"]}</strong><br/>")
                            sb.append("Org: ${j["organization"]} | Salary: ${j["salary"]}<br/>")
                            sb.append("📅 Deadline: ${j["application_deadline"]} | <a href=\"#\" onclick=\"CivoraApp.openExternalLink('$url'); return false;\" style=\"color:#D97706; font-weight:600; text-decoration:underline;\">Official Portal ↗</a><br/><br/>")
                        }
                        sb.append("📌 <em>Tip: You can view full details, requirements, and apply directly via the catalog tabs!</em>")
                        reply = sb.toString()
                    } else {
                        reply = "<strong>Civora Sentinel here! 🌟</strong><br/><br/>I can provide accurate guidance on:<br/>• <strong>Government Exams:</strong> TNPSC Group 1/2/4, UPSC CSE, SSC CGL/CHSL, IBPS Bank PO, RRB Railway, NDA, CDS.<br/>• <strong>Welfare Schemes:</strong> PM-Kisan, Pudhumai Penn, Tamil Pudhalvan, Kalaignar Magalir Urimai (Rs. 1000/mo), Ayushman Bharat, PMAY Housing, Naan Mudhalvan.<br/>• <strong>Public Sector Jobs:</strong> Railway, Banking, Police, Secretariat, TNEB, and Teaching vacancies.<br/><br/>What would you like to explore today?"
                    }
                }
            }

            if (userId != null) {
                if (userMessage.isNotEmpty()) {
                    db.saveChatMessage(userId, userMessage, "user")
                }
                db.saveChatMessage(userId, reply, "assistant")
            }

            val resp = JSONObject().put("success", true).put("reply", reply)
            return NanoHTTPD.newFixedLengthResponse(Response.Status.OK, "application/json", resp.toString())

        } catch (e: Exception) {
            val resp = JSONObject().put("success", false).put("message", "Database error: ${e.message}")
            return NanoHTTPD.newFixedLengthResponse(Response.Status.INTERNAL_ERROR, "application/json", resp.toString())
        }
    }

    private fun isAskingSpecificKnowledge(text: String): Boolean {
        val specificKeywords = listOf(
            "upsc", "tnpsc", "group 4", "group 2", "group 1", "vao", "ssc", "ibps", "rrb", "nda", "cds",
            "pm kisan", "pm-kisan", "pudhumai", "pudhalvan", "magalir", "urimai", "ayushman", "pmay",
            "ujjwala", "mudra", "naan mudhalvan", "railway", "police", "kanavu illam", "thayumanavar",
            "uzhavar", "ambedkar", "tamco", "cese", "drb", "trb", "tnusrb", "dcpu", "gds", "apprentice"
        )
        return specificKeywords.any { text.contains(it) }
    }

    private fun isAskingAboutExams(text: String): Boolean {
        return listOf("exam", "exams", "tnpsc", "test", "tests", "syllabus", "upsc", "ssc", "ibps", "cgl", "chsl", "rrb", "thervu", "prelims", "mains", "drb", "trb", "mrb", "tnusrb", "tet", "forester", "engineering", "cese", "sub-inspector").any { text.contains(it) }
    }

    private fun isAskingAboutSchemes(text: String): Boolean {
        return listOf("scheme", "schemes", "scholarship", "scholarships", "loan", "farmer", "farmers", "women", "student", "students", "thittam", "subsidy", "subsidies", "urimai", "benefit", "benefits", "kisan", "pension", "housing", "illam", "health", "laptop", "free", "allowance", "welfare", "thayumanavar", "uzhavar", "ambedkar", "tamco").any { text.contains(it) }
    }

    private fun isAskingAboutJobs(text: String): Boolean {
        return listOf("job", "jobs", "vacancy", "vacancies", "recruitment", "work", "tneb", "salary", "velai", "opening", "openings", "post", "posts", "constable", "assistant", "apprentice", "officer", "technician", "clerk", "typist", "driver", "surveyor", "dcpu", "ariyalur", "erode", "sivaganga", "gds", "lab", "pharmacist").any { text.contains(it) }
    }

    private fun matchDatasetIntent(lowered: String, userName: String): String? {
        val intents = dataset?.optJSONArray("intents") ?: return null
        for (i in 0 until intents.length()) {
            val intentObj = intents.optJSONObject(i) ?: continue

            // 1. Check sub-intents first for more specific answers
            val subIntents = intentObj.optJSONArray("sub_intents")
            if (subIntents != null) {
                for (j in 0 until subIntents.length()) {
                    val sub = subIntents.optJSONObject(j) ?: continue
                    val subPatterns = sub.optJSONArray("patterns") ?: continue
                    for (p in 0 until subPatterns.length()) {
                        val pattern = subPatterns.optString(p).lowercase()
                        if (lowered == pattern || lowered.contains(pattern) || pattern.split(" ").all { lowered.contains(it) }) {
                            val resps = sub.optJSONArray("responses")
                            if (resps != null && resps.length() > 0) {
                                return resps.optString(0)
                            }
                        }
                    }
                }
            }

            // 2. Check top-level patterns
            val patterns = intentObj.optJSONArray("patterns") ?: continue
            for (p in 0 until patterns.length()) {
                val pattern = patterns.optString(p).lowercase()
                if (lowered == pattern || lowered.contains(pattern) || pattern.split(" ").all { lowered.contains(it) }) {
                    val responses = intentObj.optJSONArray("responses")
                    if (responses != null && responses.length() > 0) {
                        val resp = responses.optString(0)
                        return resp.replace("Civora Sentinel", "<strong>Civora Sentinel</strong>")
                            .replace("Hello!", "<strong>Vanakkam $userName! 🌟</strong>")
                            .replace("Hi there!", "<strong>Vanakkam $userName! 🌟</strong>")
                            .replace("Namaste!", "<strong>Vanakkam $userName! 🌟</strong>")
                    }
                }
            }
        }
        return null
    }

    private fun matchKnowledgeBase(text: String): String? {
        val kb = dataset?.optJSONObject("knowledge_base") ?: return null
        val tnKb = kb.optJSONObject("tamil_nadu")

        // 1. Check Exams (Tamil Nadu first, then Central)
        val allExams = mutableListOf<JSONObject>()
        tnKb?.optJSONArray("exams")?.let { arr -> for (i in 0 until arr.length()) arr.optJSONObject(i)?.let { allExams.add(it) } }
        kb.optJSONArray("exams")?.let { arr -> for (i in 0 until arr.length()) arr.optJSONObject(i)?.let { allExams.add(it) } }

        for (item in allExams) {
            val id = item.optString("id")
            val name = item.optString("name").lowercase()
            val isMatch = when (id) {
                "tnpsc_group1" -> listOf("group 1", "group i", "group-1", "ccse-i", "ccse 1", "deputy collector", "dsp").any { text.contains(it) }
                "tnpsc_group2_2a" -> listOf("group 2", "group 2a", "group ii", "group-2", "ccse-ii", "sub-registrar").any { text.contains(it) }
                "tnpsc_group4_vao" -> listOf("group 4", "group iv", "group-4", "vao", "village administrative", "junior assistant", "bill collector").any { text.contains(it) }
                "trb_teacher_recruitment" -> listOf("trb", "teacher recruitment", "pg assistant", "graduate teacher", "b.t. assistant").any { text.contains(it) }
                "tnusrb_police" -> listOf("tnusrb", "police constable", "sub-inspector", "sub inspector", "jailor").any { text.contains(it) }
                "tn_cooperative_exams" -> text.contains("cooperative") || text.contains("co-operative")
                "upsc_cse" -> listOf("upsc", "cse", "civil services", "ias", "ips").any { text.contains(it) }
                "ssc_cgl" -> text.contains("ssc cgl") || text.contains("cgl")
                "ssc_chsl" -> text.contains("ssc chsl") || text.contains("chsl")
                "ibps_po" -> listOf("ibps po", "bank po", "probationary officer").any { text.contains(it) }
                "ibps_clerk" -> text.contains("ibps clerk") || text.contains("bank clerk")
                "rrb_ntpc" -> text.contains("rrb ntpc") || text.contains("ntpc") || text.contains("railway exam")
                "rrb_group_d" -> text.contains("rrb group d") || text.contains("group d") || text.contains("track maintainer")
                "nda" -> text.contains("nda") || text.contains("national defence academy")
                "cds" -> text.contains("cds") || text.contains("combined defence")
                "ctet" -> text.contains("ctet")
                else -> (id.isNotBlank() && text.contains(id)) || (name.length > 5 && text.contains(name))
            }

            if (isMatch) {
                val sb = StringBuilder("📝 <strong>${item.optString("name")}</strong><br/>")
                sb.append("<strong>Conducting Body:</strong> ${item.optString("conducting_body", "Official Authority")}<br/><br/>")
                sb.append("📋 <strong>Overview:</strong> ${item.optString("overview")}<br/><br/>")
                sb.append("🎯 <strong>Eligibility:</strong> ${item.optString("eligibility")}<br/>")
                val stages = item.optJSONArray("stages")
                if (stages != null && stages.length() > 0) {
                    sb.append("<br/>📑 <strong>Exam Stages:</strong><br/>")
                    for (s in 0 until stages.length()) {
                        sb.append("• ${stages.optString(s)}<br/>")
                    }
                }
                sb.append("<br/>🌐 <strong>Application Mode:</strong> ${item.optString("application_mode")}<br/>")
                if (item.has("notes")) sb.append("<br/>💡 <em>${item.optString("notes")}</em>")
                return sb.toString()
            }
        }

        // 2. Check Schemes (Tamil Nadu first, then Central)
        val allSchemes = mutableListOf<JSONObject>()
        tnKb?.optJSONArray("schemes")?.let { arr -> for (i in 0 until arr.length()) arr.optJSONObject(i)?.let { allSchemes.add(it) } }
        kb.optJSONArray("schemes")?.let { arr -> for (i in 0 until arr.length()) arr.optJSONObject(i)?.let { allSchemes.add(it) } }

        for (item in allSchemes) {
            val id = item.optString("id")
            val name = item.optString("name").lowercase()
            val isMatch = when (id) {
                "kalaignar_magalir_urimai_thogai" -> listOf("magalir", "urimai", "1000", "kmut", "kalaignar magalir", "women monthly").any { text.contains(it) }
                "cm_breakfast_scheme" -> listOf("breakfast", "kamarajar breakfast", "cm breakfast", "morning food").any { text.contains(it) }
                "pudhumai_penn" -> text.contains("pudhumai") || text.contains("girl student")
                "free_bus_travel_women" -> listOf("free bus", "bus travel", "vidiyal").any { text.contains(it) }
                "cmchis" -> listOf("cmchis", "comprehensive health", "chief minister health", "kalaignar insurance").any { text.contains(it) }
                "dr_muthulakshmi_reddy_maternity" -> listOf("muthulakshmi", "maternity", "pregnant", "delivery assistance").any { text.contains(it) }
                "naan_mudhalvan" -> text.contains("naan mudhalvan") || text.contains("mudhalvan")
                "old_age_pension" -> listOf("old age pension", "oap", "destitute pension", "uzhavar padhukappu").any { text.contains(it) }
                "pm_kisan" -> text.contains("pm-kisan") || text.contains("pm kisan") || text.contains("kisan samman")
                "ayushman_bharat" -> text.contains("ayushman") || text.contains("pm-jay") || text.contains("pmjay")
                "pmay" -> text.contains("pmay") || text.contains("awas") || text.contains("pucca house")
                "ujjwala_yojana" -> text.contains("ujjwala") || text.contains("gas cylinder") || text.contains("lpg connection")
                "sukanya_samriddhi" -> text.contains("sukanya") || text.contains("ssy") || text.contains("girl child savings")
                "mgnrega" -> text.contains("mgnrega") || text.contains("100 days") || text.contains("job card")
                "skill_india" -> text.contains("skill india") || text.contains("pmkvy")
                "startup_india" -> text.contains("startup india") || text.contains("startup")
                "pm_mudra_yojana" -> listOf("mudra", "pmmy", "shishu", "tarun", "kishor").any { text.contains(it) }
                "atal_pension_yojana" -> text.contains("atal pension") || text.contains("apy")
                "pm_fasal_bima" -> text.contains("fasal bima") || text.contains("crop insurance") || text.contains("pmfby")
                else -> (id.isNotBlank() && text.contains(id)) || (name.length > 6 && text.contains(name))
            }

            if (isMatch) {
                val dept = if (item.has("department")) item.optString("department") else item.optString("ministry", "Government Authority")
                val applyInfo = if (item.has("how_to_apply")) item.optString("how_to_apply") else item.optString("application_mode", "Check official portal")
                val sb = StringBuilder("🏛️ <strong>${item.optString("name")}</strong><br/>")
                sb.append("<strong>Dept / Ministry:</strong> $dept<br/><br/>")
                sb.append("📖 <strong>Overview:</strong> ${item.optString("overview")}<br/><br/>")
                sb.append("🎯 <strong>Eligibility:</strong> ${item.optString("eligibility")}<br/>")
                if (item.has("benefits")) sb.append("<br/>🎁 <strong>Benefits:</strong> ${item.optString("benefits")}<br/>")
                sb.append("<br/>🌐 <strong>How to Apply:</strong> $applyInfo<br/>")
                if (item.has("notes")) sb.append("<br/>💡 <em>${item.optString("notes")}</em>")
                return sb.toString()
            }
        }

        // 3. Check Career Guidance Queries
        val cg = kb.optJSONObject("career_guidance")
        if (cg != null && listOf("after 10th", "10th pass", "after 12th", "12th pass", "after degree", "engineering graduate", "nursing", "which exam should i choose", "career guidance", "psychometric", "confused about my career").any { text.contains(it) }) {
            val guidanceList = cg.optJSONArray("guidance_by_qualification")
            if (guidanceList != null) {
                for (i in 0 until guidanceList.length()) {
                    val g = guidanceList.optJSONObject(i) ?: continue
                    val lvl = g.optString("level").lowercase()
                    val matchLvl = when {
                        text.contains("10th") -> lvl.contains("10th")
                        text.contains("12th") -> lvl.contains("12th")
                        text.contains("engineering") -> lvl.contains("engineering")
                        text.contains("nursing") -> lvl.contains("nursing")
                        text.contains("degree") || text.contains("graduate") -> lvl.contains("degree") || lvl.contains("bachelor")
                        else -> false
                    }
                    if (matchLvl) {
                        val optsArr = g.optJSONArray("government_exam_options")
                        val opts = if (optsArr != null) (0 until optsArr.length()).map { "• " + optsArr.optString(it) }.joinToString("<br/>") else ""
                        return "🎯 <strong>Career Guidance for ${g.optString("level")}:</strong><br/><br/>" +
                               "<strong>Recommended Paths:</strong><br/>$opts<br/><br/>" +
                               "💡 <em>${g.optString("notes")}</em><br/><br/>" +
                               "📌 <strong>Free In-Person Guidance:</strong> You can visit your local <strong>District Employment and Career Guidance Centre</strong> or the <strong>State Career Guidance Centre, Guindy</strong> for free psychometric assessment, 1-on-1 career counselling, and study circles!"
                    }
                }
            }
        }

        // 4. Check Jobs (Tamil Nadu portals first, then Sector overviews)
        val allJobs = mutableListOf<JSONObject>()
        tnKb?.optJSONArray("jobs")?.let { arr -> for (i in 0 until arr.length()) arr.optJSONObject(i)?.let { allJobs.add(it) } }
        kb.optJSONArray("jobs")?.let { arr -> for (i in 0 until arr.length()) arr.optJSONObject(i)?.let { allJobs.add(it) } }

        for (item in allJobs) {
            val id = item.optString("id")
            val sector = item.optString("sector").lowercase()
            val name = item.optString("name").lowercase()
            val isMatch = when {
                id == "employment_career_guidance_centres" -> listOf("district employment", "career guidance centre", "employment exchange").any { text.contains(it) }
                id == "tamilnaducareerservices_portal" -> listOf("tamilnaducareerservices", "virtual learning", "free coaching", "free study material").any { text.contains(it) }
                id == "tn_private_jobs_portal" -> listOf("private jobs", "tnprivatejobs").any { text.contains(it) }
                id == "tn_state_career_guidance_centre" -> listOf("guindy", "my career my pride").any { text.contains(it) }
                sector.isNotBlank() && text.contains(sector) -> true
                name.isNotBlank() && text.contains(name) -> true
                else -> false
            }

            if (isMatch) {
                val title = if (item.has("sector")) "${item.optString("sector")} Sector Opportunities" else item.optString("name")
                val desc = if (item.has("overview")) item.optString("overview") else item.optString("role")
                val sb = StringBuilder("💼 <strong>$title</strong><br/><br/>")
                sb.append("📖 <strong>Overview:</strong> $desc<br/><br/>")
                val posts = item.optJSONArray("common_posts")
                if (posts != null && posts.length() > 0) {
                    val pList = (0 until posts.length()).map { posts.optString(it) }
                    sb.append("📌 <strong>Popular Posts:</strong> ").append(pList.joinToString(", ")).append("<br/><br/>")
                }
                if (item.has("typical_qualifications")) sb.append("🎓 <strong>Qualifications:</strong> ${item.optString("typical_qualifications")}<br/><br/>")
                if (item.has("recruiting_bodies")) sb.append("🏢 <strong>Recruiting Bodies:</strong> ${item.optString("recruiting_bodies")}<br/>")
                if (item.has("official_site")) sb.append("🌐 <strong>Official Website:</strong> ${item.optString("official_site")}<br/>")
                if (item.has("how_it_works")) sb.append("<br/>ℹ️ <em>${item.optString("how_it_works")}</em>")
                return sb.toString()
            }
        }

        return null
    }

    private fun handleExamSearch(text: String, userName: String): String {
        val stopWords = setOf("exam", "exams", "the", "for", "me", "show", "tell", "about", "any", "do", "you", "when", "what", "is")
        val keywords = text.split(Regex("\\s+")).filter { it.isNotBlank() && !stopWords.contains(it) && it.length > 2 }.joinToString(" ")
        val exams = db.getExams(keywords).take(4)
        return if (exams.isNotEmpty()) {
            val items = exams.joinToString("<br/><br/>") {
                val url = (it["application_url"] as? String)?.takeIf { u -> u.isNotBlank() } ?: "https://www.tnpsc.gov.in"
                "📝 <strong>${it["exam_name"]}</strong><br/>Board: ${it["conducting_organization"]} | Requires: ${it["qualification_required"] ?: "Degree"}<br/>📅 Deadline: <span style='color:#EF4444;'>${it["application_deadline"]}</span> | <a href=\"#\" onclick=\"CivoraApp.openExternalLink('$url'); return false;\" style=\"color:#D97706; font-weight:600; text-decoration:underline;\">Official Portal ↗</a>"
            }
            "<strong>Upcoming Government Examinations:</strong><br/><br/>$items<br/><br/>📌 <em>Tip: You can track all these in the 'Calendar' tab where exams are color-coded in green!</em>"
        } else {
            "<strong>Government Exams Overview:</strong><br/><br/>Popular categories include: (1) <strong>TNPSC:</strong> Group 1, Group 2, Group 4 & VAO, CESE Engineering, (2) <strong>Central Services:</strong> UPSC CSE, SSC CGL/CHSL, (3) <strong>Banking:</strong> IBPS PO & Clerk, SBI, (4) <strong>Railways:</strong> RRB NTPC, Group D.<br/><br/>Check the 'TN Exams' tab to view all active timetables!"
        }
    }

    private fun handleSchemeSearch(text: String, userName: String): String {
        val stopWords = setOf("scheme", "schemes", "the", "for", "me", "show", "tell", "about", "any", "do", "you", "what", "is", "my")
        val keywords = text.split(Regex("\\s+")).filter { it.isNotBlank() && !stopWords.contains(it) && it.length > 2 }.joinToString(" ")
        val schemes = db.getSchemes(keywords).take(4)
        return if (schemes.isNotEmpty()) {
            val items = schemes.joinToString("<br/><br/>") {
                val url = (it["official_application_url"] as? String)?.takeIf { u -> u.isNotBlank() } ?: "https://www.tn.gov.in"
                "🏛️ <strong>${it["scheme_name"]}</strong><br/>Dept: ${it["department"]}<br/>🎁 Benefit: ${it["benefits"]}<br/>📅 Deadline: <span style='color:#EF4444;'>${it["application_deadline"]}</span> | <a href=\"#\" onclick=\"CivoraApp.openExternalLink('$url'); return false;\" style=\"color:#D97706; font-weight:600; text-decoration:underline;\">Official Portal ↗</a>"
            }
            "<strong>Recommended Welfare Schemes:</strong><br/><br/>$items<br/><br/>📌 <em>Tip: Check the 'TN Schemes' tab to see your exact eligibility match calculated from your profile!</em>"
        } else {
            "<strong>Tamil Nadu & National Welfare Schemes:</strong><br/><br/>Major initiatives include:<br/>• <strong>Kalaignar Magalir Urimai:</strong> Rs. 1000/mo for women family heads.<br/>• <strong>Pudhumai Penn & Tamil Pudhalvan:</strong> Rs. 1000/mo for students in higher education.<br/>• <strong>Kalaignar Kanavu Illam:</strong> Free concrete disaster-resilient house grant.<br/>• <strong>PM-Kisan:</strong> Rs. 6000/yr for landholding farmers.<br/>• <strong>CMCHIS / Ayushman Bharat:</strong> Rs. 5 Lakhs cashless healthcare.<br/><br/>Check the 'TN Schemes' tab for the complete catalog!"
        }
    }

    private fun handleJobSearch(text: String, userName: String): String {
        val stopWords = setOf("job", "jobs", "the", "for", "me", "show", "tell", "about", "any", "do", "you", "what", "is", "work")
        val keywords = text.split(Regex("\\s+")).filter { it.isNotBlank() && !stopWords.contains(it) && it.length > 2 }.joinToString(" ")
        val jobs = db.getJobs(keywords).take(4)
        return if (jobs.isNotEmpty()) {
            val items = jobs.joinToString("<br/><br/>") {
                val url = (it["application_url"] as? String)?.takeIf { u -> u.isNotBlank() } ?: "https://www.tn.gov.in"
                "💼 <strong>${it["job_title"]}</strong><br/>Organization: ${it["organization"]} (${it["department"]})<br/>💰 Salary: <span style='color:#10B981;'>${it["salary"]}</span> | Vacancies: ${it["total_vacancies"] ?: "Multiple"}<br/>📅 Deadline: <span style='color:#EF4444;'>${it["application_deadline"]}</span> | <a href=\"#\" onclick=\"CivoraApp.openExternalLink('$url'); return false;\" style=\"color:#D97706; font-weight:600; text-decoration:underline;\">Official Portal ↗</a>"
            }
            "<strong>Active Public Sector Openings:</strong><br/><br/>$items<br/><br/>📌 <em>Tip: You can tap on any listing in the 'Govt Jobs' tab and click 'Official Portal' to apply directly!</em>"
        } else {
            "<strong>Public Sector Jobs Guide:</strong><br/><br/>We list active opportunities across:<br/>• <strong>Railways:</strong> Station Master, Technician, Loco Pilot.<br/>• <strong>Banking:</strong> PO, Clerk, Specialist Officer.<br/>• <strong>State Government:</strong> Secretariat Assistant, VAO, Police Constable, TNEB, DCPU, Office Assistants.<br/><br/>Browse the 'Govt Jobs' tab to filter by salary and qualification!"
        }
    }

    private fun authError(): Response {
        val resp = JSONObject().put("success", false).put("message", "Authentication required")
        return NanoHTTPD.newFixedLengthResponse(Response.Status.UNAUTHORIZED, "application/json", resp.toString())
    }
}

