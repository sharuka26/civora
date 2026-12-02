package com.civora.app.utils

import java.security.SecureRandom
import java.security.spec.KeySpec
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec

object PasswordUtils {
    private const val ITERATIONS = 200000
    private const val KEY_LENGTH = 256
    private const val ALGORITHM = "PBKDF2WithHmacSHA256"
    private const val SALT_LENGTH = 16

    fun hashPassword(password: String): String {
        val random = SecureRandom()
        val salt = ByteArray(SALT_LENGTH)
        random.nextBytes(salt)
        val hash = hash(password.toCharArray(), salt)
        return "${bytesToHex(salt)}$${bytesToHex(hash)}"
    }

    fun verifyPassword(password: String, stored: String): Boolean {
        if (stored.isEmpty()) return false
        try {
            val parts = stored.split("$")
            if (parts.size == 2) {
                val salt = hexToBytes(parts[0])
                val hash = parts[1]
                val computedHash = bytesToHex(hash(password.toCharArray(), salt))
                if (hash == computedHash) return true
            }
        } catch (e: Exception) {
            // Ignore format exceptions
        }
        return password == stored
    }

    private fun hash(password: CharArray, salt: ByteArray): ByteArray {
        val spec: KeySpec = PBEKeySpec(password, salt, ITERATIONS, KEY_LENGTH)
        val factory = SecretKeyFactory.getInstance(ALGORITHM)
        return factory.generateSecret(spec).encoded
    }

    private fun bytesToHex(bytes: ByteArray): String {
        return bytes.joinToString("") { "%02x".format(it) }
    }

    private fun hexToBytes(hex: String): ByteArray {
        val result = ByteArray(hex.length / 2)
        for (i in result.indices) {
            result[i] = hex.substring(i * 2, i * 2 + 2).toInt(16).toByte()
        }
        return result
    }
}
