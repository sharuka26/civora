package com.civora.app.database

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.util.Log
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.security.MessageDigest

object DatabaseBackupHelper {
    private const val TAG = "DatabaseBackupHelper"
    private const val BACKUP_DIR_NAME = "db_backups"

    data class BackupResult(
        val success: Boolean,
        val backupFile: File?,
        val sha256: String?,
        val previousVersion: Int,
        val error: String? = null
    )

    fun computeSha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        FileInputStream(file).use { fis ->
            val buf = ByteArray(65536)
            while (true) {
                val read = fis.read(buf)
                if (read <= 0) break
                digest.update(buf, 0, read)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }

    fun backupBeforeUpgradeIfNeeded(context: Context, dbName: String, targetVersion: Int): BackupResult {
        val dbFile = context.getDatabasePath(dbName)
        if (!dbFile.exists()) {
            return BackupResult(success = true, backupFile = null, sha256 = null, previousVersion = 0)
        }

        var currentVersion = 0
        try {
            SQLiteDatabase.openDatabase(dbFile.absolutePath, null, SQLiteDatabase.OPEN_READONLY).use { roDb ->
                currentVersion = roDb.version
            }
        } catch (e: Exception) {
            Log.e(TAG, "Unable to inspect pre-migration DB version: ${e.message}", e)
            return BackupResult(success = false, backupFile = null, sha256 = null, previousVersion = -1, error = e.message)
        }

        if (currentVersion >= targetVersion) {
            return BackupResult(success = true, backupFile = null, sha256 = null, previousVersion = currentVersion)
        }

        return try {
            val backupDir = File(context.filesDir, BACKUP_DIR_NAME)
            if (!backupDir.exists() && !backupDir.mkdirs()) {
                throw IllegalStateException("Cannot create backup directory: ${backupDir.absolutePath}")
            }
            val backupFile = File(backupDir, "${dbName}_pre_v${currentVersion}_to_v${targetVersion}.db")

            FileInputStream(dbFile).use { input ->
                FileOutputStream(backupFile).use { output ->
                    input.copyTo(output)
                    output.fd.sync()
                }
            }

            // Verify integrity of copied snapshot
            SQLiteDatabase.openDatabase(backupFile.absolutePath, null, SQLiteDatabase.OPEN_READONLY).use { checkDb ->
                checkDb.rawQuery("PRAGMA integrity_check", null).use { cursor ->
                    if (!cursor.moveToFirst() || !cursor.getString(0).equals("ok", ignoreCase = true)) {
                        throw IllegalStateException("Pre-upgrade backup failed SQLite integrity_check")
                    }
                }
            }

            val sha = computeSha256(backupFile)
            Log.i(TAG, "Verified pre-migration backup created at ${backupFile.absolutePath} (v$currentVersion, sha256=$sha)")
            BackupResult(success = true, backupFile = backupFile, sha256 = sha, previousVersion = currentVersion)
        } catch (e: Exception) {
            Log.e(TAG, "Failed to create verified pre-upgrade backup: ${e.message}", e)
            BackupResult(success = false, backupFile = null, sha256 = null, previousVersion = currentVersion, error = e.message)
        }
    }

    fun restoreBackup(context: Context, dbName: String, backupFile: File): Boolean {
        if (!backupFile.exists()) {
            Log.e(TAG, "Restore aborted: backup file missing (${backupFile.absolutePath})")
            return false
        }
        return try {
            val expectedSha = computeSha256(backupFile)
            val targetFile = context.getDatabasePath(dbName)
            targetFile.parentFile?.mkdirs()

            listOf("-wal", "-shm", "-journal").forEach { suffix ->
                val sidecar = File(targetFile.absolutePath + suffix)
                if (sidecar.exists()) sidecar.delete()
            }

            FileInputStream(backupFile).use { input ->
                FileOutputStream(targetFile).use { output ->
                    input.copyTo(output)
                    output.fd.sync()
                }
            }

            val restoredSha = computeSha256(targetFile)
            if (restoredSha != expectedSha) {
                throw IllegalStateException("SHA-256 mismatch after restore: $restoredSha != $expectedSha")
            }
            Log.i(TAG, "Database restored and verified from ${backupFile.absolutePath}")
            true
        } catch (e: Exception) {
            Log.e(TAG, "Restore failed: ${e.message}", e)
            false
        }
    }
}
