package com.civora.app.utils

object EligibilityEngine {
    private val QUALIFICATION_RANKS = mapOf(
        "Below 10th" to 0,
        "8th Pass" to 0,
        "10th Pass" to 1,
        "SSLC" to 1,
        "12th Pass" to 2,
        "HSC" to 2,
        "Diploma" to 2,
        "ITI" to 2,
        "Undergraduate" to 3,
        "UG" to 3,
        "Bachelor" to 3,
        "Postgraduate" to 4,
        "PG" to 4,
        "Master" to 4,
        "PhD" to 5
    )

    fun qualificationLevel(text: String?): Int? {
        if (text.isNullOrBlank()) return null
        val lowerText = text.lowercase()
        for ((key, rank) in QUALIFICATION_RANKS) {
            if (lowerText.contains(key.lowercase())) return rank
        }
        // Fallbacks
        if (lowerText.contains("phd")) return 5
        if (lowerText.contains("pg") || lowerText.contains("master") || lowerText.contains("postgraduate")) return 4
        if (lowerText.contains("ug") || lowerText.contains("bachelor") || lowerText.contains("degree") || lowerText.contains("graduate")) return 3
        if (lowerText.contains("12th") || lowerText.contains("hsc") || lowerText.contains("diploma")) return 2
        if (lowerText.contains("10th") || lowerText.contains("sslc")) return 1
        return null
    }

    fun minimumRequiredLevel(qualificationField: String?): Int? {
        return qualificationLevel(qualificationField)
    }

    fun evaluateMatch(rule: Map<String, Any?>?, userCtx: Map<String, Any?>?): Pair<String, List<String>> {
        if (userCtx == null || userCtx.isEmpty() || userCtx["user_id"] == null) {
            return Pair("sign_in_required", listOf("Please sign in to check eligibility."))
        }
        
        if (rule == null || rule.isEmpty()) {
            return Pair("eligible", listOf("No specific eligibility rules found."))
        }

        val reasons = mutableListOf<String>()
        var isPossiblyEligible = false
        var isNotEligible = false

        // Age check
        val userAge = (userCtx["age"] as? Number)?.toInt()
        val minAge = (rule["minimum_age"] as? Number)?.toInt()
        val maxAge = (rule["maximum_age"] as? Number)?.toInt()

        if (minAge != null || maxAge != null) {
            if (userAge == null) {
                isPossiblyEligible = true
                reasons.add("Age information is missing.")
            } else {
                if (minAge != null && userAge < minAge) {
                    isNotEligible = true
                    reasons.add("Age ($userAge) is below the minimum required ($minAge).")
                }
                if (maxAge != null && userAge > maxAge) {
                    isNotEligible = true
                    reasons.add("Age ($userAge) is above the maximum allowed ($maxAge).")
                }
            }
        }

        // State check
        val userState = userCtx["state"] as? String
        val reqState = rule["state_requirement"] as? String ?: rule["required_state"] as? String
        if (!reqState.isNullOrBlank()) {
            if (userState.isNullOrBlank()) {
                isPossiblyEligible = true
                reasons.add("State information is missing.")
            } else if (!userState.equals(reqState, ignoreCase = true) && !reqState.equals("Any", ignoreCase = true)) {
                isNotEligible = true
                reasons.add("Must be a resident of $reqState.")
            }
        }

        // Qualification check
        val reqQual = rule["required_qualification"] as? String
        if (!reqQual.isNullOrBlank()) {
            val userQualObj = userCtx["qualification_level"]
            val userQualString = userCtx["highest_qualification"] as? String

            var userLevel: Int? = null
            if (userQualObj is Number) {
                userLevel = userQualObj.toInt()
            } else if (userQualObj is String) {
                userLevel = qualificationLevel(userQualObj)
            } else if (userQualString != null) {
                userLevel = qualificationLevel(userQualString)
            }

            if (userLevel == null) {
                isPossiblyEligible = true
                reasons.add("Educational qualification is missing.")
            } else {
                val reqLevel = minimumRequiredLevel(reqQual)
                if (reqLevel != null) {
                    if (userLevel < reqLevel) {
                        isNotEligible = true
                        reasons.add("Requires at least $reqQual.")
                    }
                } else {
                    isPossiblyEligible = true
                    reasons.add("Qualification match unverified: requires $reqQual.")
                }
            }
        }

        // Income Limit
        val userIncome = (userCtx["annual_income"] as? Number)?.toDouble()
        val incomeLimit = (rule["income_limit"] as? Number)?.toDouble()
        if (incomeLimit != null && incomeLimit > 0) {
            if (userIncome == null) {
                isPossiblyEligible = true
                reasons.add("Income information is missing.")
            } else if (userIncome > incomeLimit) {
                isNotEligible = true
                reasons.add("Annual income exceeds the limit of $incomeLimit.")
            }
        }

        if (isNotEligible) {
            return Pair("not_eligible", reasons)
        } else if (isPossiblyEligible) {
            return Pair("information_incomplete", reasons)
        }

        if (reasons.isEmpty()) {
            reasons.add("You meet all the basic criteria based on your profile.")
        }
        return Pair("eligible", reasons)
    }
}
