package com.civora.app.database

import android.content.ContentValues
import android.content.Context
import android.database.Cursor
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteException
import android.database.sqlite.SQLiteOpenHelper
import android.util.Log
import java.text.SimpleDateFormat
import java.util.*

class CivoraDatabase(context: Context) : SQLiteOpenHelper(context.applicationContext, DATABASE_NAME, null, DATABASE_VERSION) {

    private val appContext: Context = context.applicationContext

    companion object {
        private const val TAG = "CivoraDatabase"
        private const val DATABASE_NAME = "civora.db"
        const val DATABASE_VERSION = 7
    }

    override fun onOpen(db: SQLiteDatabase) {
        super.onOpen(db)
        ensureSchemaIntegrityOnOpen(db)
    }

    private fun existingColumns(db: SQLiteDatabase, tableName: String): Set<String> {
        val cols = mutableSetOf<String>()
        db.rawQuery("PRAGMA table_info($tableName)", null).use { cursor ->
            val nameIdx = cursor.getColumnIndex("name")
            while (cursor.moveToNext()) {
                if (nameIdx >= 0) cols.add(cursor.getString(nameIdx))
            }
        }
        return cols
    }

    private fun ensureColumns(db: SQLiteDatabase, tableName: String, colDefs: List<Pair<String, String>>) {
        val existing = existingColumns(db, tableName)
        if (existing.isEmpty()) return
        for ((colName, colType) in colDefs) {
            if (!existing.contains(colName)) {
                db.execSQL("ALTER TABLE $tableName ADD COLUMN $colName $colType;")
                Log.d(TAG, "Added column $tableName.$colName ($colType)")
            }
        }
    }

    private fun ensureSchemaIntegrityOnOpen(db: SQLiteDatabase) {
        try {
            db.execSQL("CREATE TABLE IF NOT EXISTS _schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);")
            db.execSQL("CREATE TABLE IF NOT EXISTS user_saved_opportunities (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, opportunity_id TEXT NOT NULL, saved_at TEXT NOT NULL DEFAULT (datetime('now','localtime')), UNIQUE(user_id, opportunity_id));")
            applyNonDestructiveColumnUpgrades(db)
        } catch (e: Exception) {
            Log.e(TAG, "Schema integrity verification warning in onOpen: ${e.message}", e)
        }
    }

    private fun applyNonDestructiveColumnUpgrades(db: SQLiteDatabase) {
        ensureColumns(
            db, "user_profiles",
            listOf(
                "aadhaar_number" to "TEXT",
                "apar_id" to "TEXT",
                "interested_field" to "TEXT",
                "ex_serviceman" to "TEXT"
            )
        )
        ensureColumns(
            db, "government_schemes",
            listOf(
                "source_url" to "TEXT",
                "last_verified" to "TEXT",
                "last_updated" to "TEXT",
                "is_outdated" to "INTEGER DEFAULT 0",
                "admin_review_flag" to "INTEGER DEFAULT 0",
                "admin_review_notes" to "TEXT",
                "title_ta" to "TEXT",
                "benefits_ta" to "TEXT",
                "application_mode" to "TEXT",
                "application_procedure" to "TEXT",
                "application_procedure_ta" to "TEXT",
                "application_fee" to "REAL",
                "fee_concession_categories" to "TEXT",
                "notification_pdf_url" to "TEXT",
                "helpline_number" to "TEXT",
                "district_scope" to "TEXT",
                "pstm_quota_available" to "INTEGER",
                "age_relaxation_details" to "TEXT",
                "verification_reference" to "TEXT"
            )
        )
        ensureColumns(
            db, "government_exams",
            listOf(
                "source_url" to "TEXT",
                "last_verified" to "TEXT",
                "last_updated" to "TEXT",
                "is_outdated" to "INTEGER DEFAULT 0",
                "admin_review_flag" to "INTEGER DEFAULT 0",
                "admin_review_notes" to "TEXT",
                "title_ta" to "TEXT",
                "exam_mode" to "TEXT",
                "selection_stages" to "TEXT",
                "application_fee_general" to "REAL",
                "fee_concession_categories" to "TEXT",
                "pstm_quota_available" to "INTEGER",
                "syllabus_url" to "TEXT",
                "exam_pattern_summary" to "TEXT",
                "total_vacancies" to "INTEGER",
                "age_relaxation_details" to "TEXT",
                "verification_reference" to "TEXT"
            )
        )
        ensureColumns(
            db, "government_jobs",
            listOf(
                "state" to "TEXT DEFAULT 'Tamil Nadu'",
                "category" to "TEXT",
                "official_notification_url" to "TEXT",
                "official_application_url" to "TEXT",
                "source_url" to "TEXT",
                "last_verified" to "TEXT",
                "last_updated" to "TEXT",
                "is_outdated" to "INTEGER DEFAULT 0",
                "admin_review_flag" to "INTEGER DEFAULT 0",
                "admin_review_notes" to "TEXT",
                "title_ta" to "TEXT",
                "selection_procedure" to "TEXT",
                "age_relaxation_details" to "TEXT",
                "pstm_quota_available" to "INTEGER",
                "application_fee" to "REAL",
                "fee_concession_categories" to "TEXT",
                "notification_pdf_url" to "TEXT",
                "application_mode" to "TEXT",
                "branch_or_specialization" to "TEXT",
                "verification_reference" to "TEXT"
            )
        )
    }

    private fun createUnifiedView(db: SQLiteDatabase) {
        db.execSQL("DROP VIEW IF EXISTS opportunities_unified_view;")
        db.execSQL(
            """
            CREATE VIEW opportunities_unified_view AS
            SELECT
                'SCHEME-' || scheme_id AS universal_id,
                'scheme' AS opportunity_type,
                scheme_name AS title_en,
                title_ta,
                department AS organization,
                category,
                description,
                benefits AS benefits_en,
                benefits_ta,
                application_deadline AS deadline,
                official_application_url AS apply_url,
                COALESCE(source_url, official_source_url) AS source_url,
                COALESCE(notification_pdf_url, official_notification_url) AS notification_pdf_url,
                application_fee,
                fee_concession_categories,
                pstm_quota_available,
                age_relaxation_details,
                verification_reference,
                status
            FROM government_schemes
            UNION ALL
            SELECT
                'EXAM-' || exam_id AS universal_id,
                'exam' AS opportunity_type,
                exam_name AS title_en,
                title_ta,
                conducting_organization AS organization,
                'Competitive Exam' AS category,
                description,
                selection_stages AS benefits_en,
                NULL AS benefits_ta,
                application_deadline AS deadline,
                application_url AS apply_url,
                COALESCE(source_url, official_source_url) AS source_url,
                notification_url AS notification_pdf_url,
                application_fee_general AS application_fee,
                fee_concession_categories,
                pstm_quota_available,
                age_relaxation_details,
                verification_reference,
                status
            FROM government_exams
            UNION ALL
            SELECT
                'JOB-' || job_id AS universal_id,
                'job' AS opportunity_type,
                job_title AS title_en,
                title_ta,
                organization,
                category,
                description,
                'Salary: ' || COALESCE(salary, 'As per Government Pay Matrix') ||
                    CASE WHEN total_vacancies IS NOT NULL THEN ' | Vacancies: ' || total_vacancies ELSE '' END AS benefits_en,
                NULL AS benefits_ta,
                application_deadline AS deadline,
                COALESCE(official_application_url, application_url) AS apply_url,
                COALESCE(source_url, official_source_url) AS source_url,
                COALESCE(notification_pdf_url, official_notification_url, notification_url) AS notification_pdf_url,
                application_fee,
                fee_concession_categories,
                pstm_quota_available,
                age_relaxation_details,
                verification_reference,
                status
            FROM government_jobs;
            """.trimIndent()
        )
    }

    private fun setMeta(db: SQLiteDatabase, key: String, value: String) {
        val cv = ContentValues().apply {
            put("key", key)
            put("value", value)
        }
        db.insertWithOnConflict("_schema_meta", null, cv, SQLiteDatabase.CONFLICT_REPLACE)
    }

    private fun getMeta(db: SQLiteDatabase, key: String): String? {
        db.rawQuery("SELECT value FROM _schema_meta WHERE key = ?", arrayOf(key)).use { cursor ->
            if (cursor.moveToFirst()) return cursor.getString(0)
        }
        return null
    }

    fun setupFtsAndTriggers(db: SQLiteDatabase, forceFts4: Boolean = false, rebuild: Boolean = false): String {
        db.execSQL("CREATE TABLE IF NOT EXISTS _schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);")
        var ftsExists = false
        db.rawQuery(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'opportunities_fts'",
            null
        ).use { c -> ftsExists = c.moveToFirst() }

        val currentEngine = getMeta(db, "fts_engine")
        val needRecreate = rebuild || !ftsExists || (forceFts4 && currentEngine != "fts4")
        var engineUsed = currentEngine ?: "fts5"

        if (needRecreate) {
            db.execSQL("DROP TABLE IF EXISTS opportunities_fts;")
            var useFts4 = forceFts4
            if (!useFts4) {
                try {
                    db.execSQL(
                        """
                        CREATE VIRTUAL TABLE opportunities_fts USING fts5(
                            universal_id UNINDEXED,
                            opportunity_type UNINDEXED,
                            title_en,
                            title_ta,
                            organization,
                            category,
                            description,
                            benefits_en,
                            tokenize = 'porter unicode61'
                        );
                        """.trimIndent()
                    )
                    engineUsed = "fts5"
                    Log.i(TAG, "FTS5 full-text search virtual table initialized.")
                } catch (e: SQLiteException) {
                    Log.w(TAG, "FTS5 module unavailable on device; falling back to FTS4: ${e.message}")
                    useFts4 = true
                }
            }

            if (useFts4) {
                try {
                    db.execSQL(
                        """
                        CREATE VIRTUAL TABLE opportunities_fts USING fts4(
                            universal_id,
                            opportunity_type,
                            title_en,
                            title_ta,
                            organization,
                            category,
                            description,
                            benefits_en,
                            notindexed=universal_id,
                            notindexed=opportunity_type,
                            tokenize=unicode61
                        );
                        """.trimIndent()
                    )
                } catch (e: SQLiteException) {
                    Log.w(TAG, "FTS4 unicode61 options unsupported; using standard FTS4 fallback: ${e.message}")
                    db.execSQL(
                        """
                        CREATE VIRTUAL TABLE opportunities_fts USING fts4(
                            universal_id,
                            opportunity_type,
                            title_en,
                            title_ta,
                            organization,
                            category,
                            description,
                            benefits_en
                        );
                        """.trimIndent()
                    )
                }
                engineUsed = "fts4"
                Log.i(TAG, "FTS4 fallback full-text search virtual table initialized.")
            }
            setMeta(db, "fts_engine", engineUsed)
        }

        val triggers = listOf(
            """
            CREATE TRIGGER IF NOT EXISTS trg_schemes_fts_insert AFTER INSERT ON government_schemes
            BEGIN
                INSERT INTO opportunities_fts
                    (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
                VALUES (
                    'SCHEME-' || NEW.scheme_id, 'scheme', NEW.scheme_name, COALESCE(NEW.title_ta, ''),
                    COALESCE(NEW.department, ''), COALESCE(NEW.category, ''), COALESCE(NEW.description, ''), COALESCE(NEW.benefits, '')
                );
            END;
            """.trimIndent(),
            """
            CREATE TRIGGER IF NOT EXISTS trg_schemes_fts_update AFTER UPDATE ON government_schemes
            BEGIN
                DELETE FROM opportunities_fts WHERE universal_id = 'SCHEME-' || OLD.scheme_id;
                INSERT INTO opportunities_fts
                    (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
                VALUES (
                    'SCHEME-' || NEW.scheme_id, 'scheme', NEW.scheme_name, COALESCE(NEW.title_ta, ''),
                    COALESCE(NEW.department, ''), COALESCE(NEW.category, ''), COALESCE(NEW.description, ''), COALESCE(NEW.benefits, '')
                );
            END;
            """.trimIndent(),
            """
            CREATE TRIGGER IF NOT EXISTS trg_schemes_fts_delete AFTER DELETE ON government_schemes
            BEGIN
                DELETE FROM opportunities_fts WHERE universal_id = 'SCHEME-' || OLD.scheme_id;
            END;
            """.trimIndent(),
            """
            CREATE TRIGGER IF NOT EXISTS trg_exams_fts_insert AFTER INSERT ON government_exams
            BEGIN
                INSERT INTO opportunities_fts
                    (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
                VALUES (
                    'EXAM-' || NEW.exam_id, 'exam', NEW.exam_name, COALESCE(NEW.title_ta, ''),
                    COALESCE(NEW.conducting_organization, ''), 'Competitive Exam',
                    COALESCE(NEW.description, ''), COALESCE(NEW.qualification_required, '') || ' ' || COALESCE(NEW.selection_stages, '')
                );
            END;
            """.trimIndent(),
            """
            CREATE TRIGGER IF NOT EXISTS trg_exams_fts_update AFTER UPDATE ON government_exams
            BEGIN
                DELETE FROM opportunities_fts WHERE universal_id = 'EXAM-' || OLD.exam_id;
                INSERT INTO opportunities_fts
                    (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
                VALUES (
                    'EXAM-' || NEW.exam_id, 'exam', NEW.exam_name, COALESCE(NEW.title_ta, ''),
                    COALESCE(NEW.conducting_organization, ''), 'Competitive Exam',
                    COALESCE(NEW.description, ''), COALESCE(NEW.qualification_required, '') || ' ' || COALESCE(NEW.selection_stages, '')
                );
            END;
            """.trimIndent(),
            """
            CREATE TRIGGER IF NOT EXISTS trg_exams_fts_delete AFTER DELETE ON government_exams
            BEGIN
                DELETE FROM opportunities_fts WHERE universal_id = 'EXAM-' || OLD.exam_id;
            END;
            """.trimIndent(),
            """
            CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_insert AFTER INSERT ON government_jobs
            BEGIN
                INSERT INTO opportunities_fts
                    (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
                VALUES (
                    'JOB-' || NEW.job_id, 'job', NEW.job_title, COALESCE(NEW.title_ta, ''),
                    COALESCE(NEW.organization, '') || ' ' || COALESCE(NEW.department, ''),
                    COALESCE(NEW.category, 'Job'),
                    COALESCE(NEW.description, ''),
                    COALESCE(NEW.location, '') || ' ' || COALESCE(NEW.salary, '') || ' ' || COALESCE(NEW.branch_or_specialization, '')
                );
            END;
            """.trimIndent(),
            """
            CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_update AFTER UPDATE ON government_jobs
            BEGIN
                DELETE FROM opportunities_fts WHERE universal_id = 'JOB-' || OLD.job_id;
                INSERT INTO opportunities_fts
                    (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
                VALUES (
                    'JOB-' || NEW.job_id, 'job', NEW.job_title, COALESCE(NEW.title_ta, ''),
                    COALESCE(NEW.organization, '') || ' ' || COALESCE(NEW.department, ''),
                    COALESCE(NEW.category, 'Job'),
                    COALESCE(NEW.description, ''),
                    COALESCE(NEW.location, '') || ' ' || COALESCE(NEW.salary, '') || ' ' || COALESCE(NEW.branch_or_specialization, '')
                );
            END;
            """.trimIndent(),
            """
            CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_delete AFTER DELETE ON government_jobs
            BEGIN
                DELETE FROM opportunities_fts WHERE universal_id = 'JOB-' || OLD.job_id;
            END;
            """.trimIndent()
        )
        triggers.forEach { db.execSQL(it) }
        return engineUsed
    }

    fun backfillFtsIndex(db: SQLiteDatabase): Int {
        db.execSQL("DELETE FROM opportunities_fts;")
        db.execSQL(
            """
            INSERT INTO opportunities_fts
                (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
            SELECT
                'SCHEME-' || scheme_id, 'scheme', scheme_name, COALESCE(title_ta, ''),
                COALESCE(department, ''), COALESCE(category, ''), COALESCE(description, ''), COALESCE(benefits, '')
            FROM government_schemes;
            """.trimIndent()
        )
        db.execSQL(
            """
            INSERT INTO opportunities_fts
                (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
            SELECT
                'EXAM-' || exam_id, 'exam', exam_name, COALESCE(title_ta, ''),
                COALESCE(conducting_organization, ''), 'Competitive Exam',
                COALESCE(description, ''), COALESCE(qualification_required, '') || ' ' || COALESCE(selection_stages, '')
            FROM government_exams;
            """.trimIndent()
        )
        db.execSQL(
            """
            INSERT INTO opportunities_fts
                (universal_id, opportunity_type, title_en, title_ta, organization, category, description, benefits_en)
            SELECT
                'JOB-' || job_id, 'job', job_title, COALESCE(title_ta, ''),
                COALESCE(organization, '') || ' ' || COALESCE(department, ''),
                COALESCE(category, 'Job'),
                COALESCE(description, ''),
                COALESCE(location, '') || ' ' || COALESCE(salary, '') || ' ' || COALESCE(branch_or_specialization, '')
            FROM government_jobs;
            """.trimIndent()
        )
        var count = 0
        db.rawQuery("SELECT COUNT(*) FROM opportunities_fts", null).use { c ->
            if (c.moveToFirst()) count = c.getInt(0)
        }
        return count
    }

    override fun onCreate(db: SQLiteDatabase) {
        val tables = listOf(
            "CREATE TABLE _schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);",
            "CREATE TABLE users (user_id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, mobile TEXT NOT NULL, password_hash TEXT NOT NULL, account_status TEXT NOT NULL DEFAULT 'active', last_login TEXT, created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')));",
            "CREATE TABLE user_profiles (profile_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL UNIQUE, date_of_birth TEXT, gender TEXT, state TEXT DEFAULT 'Tamil Nadu', district TEXT, address TEXT, profile_completed INTEGER DEFAULT 0, aadhaar_number TEXT, apar_id TEXT, interested_field TEXT, ex_serviceman TEXT);",
            "CREATE TABLE user_education (education_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, qualification_level TEXT, course TEXT);",
            "CREATE TABLE user_eligibility (eligibility_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL UNIQUE, age INTEGER, employment_status TEXT, annual_income REAL, category TEXT, disability_status INTEGER DEFAULT 0, state TEXT DEFAULT 'Tamil Nadu');",
            "CREATE TABLE user_documents (document_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, document_name TEXT NOT NULL, document_type TEXT DEFAULT 'other', file_path_or_storage_reference TEXT, uploaded_at TEXT NOT NULL DEFAULT (datetime('now','localtime')));",
            "CREATE TABLE government_schemes (scheme_id INTEGER PRIMARY KEY AUTOINCREMENT, scheme_name TEXT NOT NULL, description TEXT, department TEXT, government_level TEXT DEFAULT 'State', state TEXT DEFAULT 'Tamil Nadu', category TEXT, benefits TEXT, application_start_date TEXT, application_deadline TEXT, required_documents TEXT, official_notification_url TEXT, official_application_url TEXT, official_source_url TEXT, status TEXT DEFAULT 'Active');",
            "CREATE TABLE government_exams (exam_id INTEGER PRIMARY KEY AUTOINCREMENT, exam_name TEXT NOT NULL, conducting_organization TEXT, description TEXT, government_level TEXT DEFAULT 'State', state TEXT DEFAULT 'Tamil Nadu', qualification_required TEXT, application_start_date TEXT, application_deadline TEXT, exam_date TEXT, notification_url TEXT, application_url TEXT, official_source_url TEXT, status TEXT DEFAULT 'Upcoming');",
            "CREATE TABLE government_jobs (job_id INTEGER PRIMARY KEY AUTOINCREMENT, job_title TEXT NOT NULL, organization TEXT, department TEXT, description TEXT, job_type TEXT DEFAULT 'Full-time', location TEXT DEFAULT 'Tamil Nadu', total_vacancies INTEGER, salary TEXT, application_start_date TEXT, application_deadline TEXT, notification_url TEXT, application_url TEXT, official_source_url TEXT, status TEXT DEFAULT 'Open');",
            "CREATE TABLE scheme_eligibility_rules (rule_id INTEGER PRIMARY KEY AUTOINCREMENT, scheme_id INTEGER NOT NULL, minimum_age INTEGER, maximum_age INTEGER, gender TEXT, required_category TEXT, income_limit REAL, state_requirement TEXT DEFAULT 'Tamil Nadu', district_requirement TEXT, required_qualification TEXT, required_employment_status TEXT, requires_disability INTEGER DEFAULT 0);",
            "CREATE TABLE exam_eligibility_rules (rule_id INTEGER PRIMARY KEY AUTOINCREMENT, exam_id INTEGER NOT NULL, minimum_age INTEGER, maximum_age INTEGER, gender TEXT, required_category TEXT, state_requirement TEXT DEFAULT 'Tamil Nadu', required_qualification TEXT);",
            "CREATE TABLE job_eligibility_rules (rule_id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL, minimum_age INTEGER, maximum_age INTEGER, gender TEXT, required_category TEXT, required_state TEXT DEFAULT 'Tamil Nadu', required_qualification TEXT, required_experience_years INTEGER DEFAULT 0);",
            "CREATE TABLE calendar_events (event_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, title TEXT NOT NULL, description TEXT, event_date TEXT, event_type TEXT DEFAULT 'reminder');",
            "CREATE TABLE notifications (notification_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, title TEXT NOT NULL, message TEXT, notification_type TEXT DEFAULT 'info', is_read INTEGER DEFAULT 0, created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')));",
            "CREATE TABLE sessions (id TEXT PRIMARY KEY, user_id INTEGER NOT NULL, token TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, expires_at TEXT NOT NULL);",
            "CREATE TABLE chat_conversations (conversation_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, title TEXT DEFAULT 'Conversation', created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')));",
            "CREATE TABLE chat_messages (message_id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id INTEGER NOT NULL, sender TEXT NOT NULL, message_content TEXT, created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')));",
            "CREATE TABLE user_saved_opportunities (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, opportunity_id TEXT NOT NULL, saved_at TEXT NOT NULL DEFAULT (datetime('now','localtime')), UNIQUE(user_id, opportunity_id));"
        )
        tables.forEach { db.execSQL(it) }
        applyNonDestructiveColumnUpgrades(db)
        createUnifiedView(db)
        setupFtsAndTriggers(db)
        SeedData.seed(db, appContext)
        backfillFtsIndex(db)
        setMeta(db, "schema_version", DATABASE_VERSION.toString())
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        Log.i(TAG, "Starting atomic database upgrade: v$oldVersion -> v$newVersion")
        db.beginTransaction()
        try {
            db.execSQL("CREATE TABLE IF NOT EXISTS _schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);")
            db.execSQL("CREATE TABLE IF NOT EXISTS user_saved_opportunities (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, opportunity_id TEXT NOT NULL, saved_at TEXT NOT NULL DEFAULT (datetime('now','localtime')), UNIQUE(user_id, opportunity_id));")

            if (oldVersion < 5) {
                val govTables = listOf(
                    "CREATE TABLE IF NOT EXISTS government_schemes (scheme_id INTEGER PRIMARY KEY AUTOINCREMENT, scheme_name TEXT NOT NULL, description TEXT, department TEXT, government_level TEXT DEFAULT 'State', state TEXT DEFAULT 'Tamil Nadu', category TEXT, benefits TEXT, application_start_date TEXT, application_deadline TEXT, required_documents TEXT, official_notification_url TEXT, official_application_url TEXT, official_source_url TEXT, status TEXT DEFAULT 'Active');",
                    "CREATE TABLE IF NOT EXISTS government_exams (exam_id INTEGER PRIMARY KEY AUTOINCREMENT, exam_name TEXT NOT NULL, conducting_organization TEXT, description TEXT, government_level TEXT DEFAULT 'State', state TEXT DEFAULT 'Tamil Nadu', qualification_required TEXT, application_start_date TEXT, application_deadline TEXT, exam_date TEXT, notification_url TEXT, application_url TEXT, official_source_url TEXT, status TEXT DEFAULT 'Upcoming');",
                    "CREATE TABLE IF NOT EXISTS government_jobs (job_id INTEGER PRIMARY KEY AUTOINCREMENT, job_title TEXT NOT NULL, organization TEXT, department TEXT, description TEXT, job_type TEXT DEFAULT 'Full-time', location TEXT DEFAULT 'Tamil Nadu', total_vacancies INTEGER, salary TEXT, application_start_date TEXT, application_deadline TEXT, notification_url TEXT, application_url TEXT, official_source_url TEXT, status TEXT DEFAULT 'Open');",
                    "CREATE TABLE IF NOT EXISTS scheme_eligibility_rules (rule_id INTEGER PRIMARY KEY AUTOINCREMENT, scheme_id INTEGER NOT NULL, minimum_age INTEGER, maximum_age INTEGER, gender TEXT, required_category TEXT, income_limit REAL, state_requirement TEXT DEFAULT 'Tamil Nadu', district_requirement TEXT, required_qualification TEXT, required_employment_status TEXT, requires_disability INTEGER DEFAULT 0);",
                    "CREATE TABLE IF NOT EXISTS exam_eligibility_rules (rule_id INTEGER PRIMARY KEY AUTOINCREMENT, exam_id INTEGER NOT NULL, minimum_age INTEGER, maximum_age INTEGER, gender TEXT, required_category TEXT, state_requirement TEXT DEFAULT 'Tamil Nadu', required_qualification TEXT);",
                    "CREATE TABLE IF NOT EXISTS job_eligibility_rules (rule_id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL, minimum_age INTEGER, maximum_age INTEGER, gender TEXT, required_category TEXT, required_state TEXT DEFAULT 'Tamil Nadu', required_qualification TEXT, required_experience_years INTEGER DEFAULT 0);"
                )
                govTables.forEach { db.execSQL(it) }
            }

            if (oldVersion < 7) {
                applyNonDestructiveColumnUpgrades(db)
                createUnifiedView(db)
                setupFtsAndTriggers(db)
                SeedData.seedComprehensiveFromAssets(db, appContext)
                val ftsTotal = backfillFtsIndex(db)
                setMeta(db, "schema_version", newVersion.toString())
                Log.i(TAG, "Migration v$oldVersion -> v$newVersion succeeded. FTS indexed count: $ftsTotal")
            }

            db.setTransactionSuccessful()
        } catch (e: Exception) {
            Log.e(TAG, "CRITICAL: Database upgrade v$oldVersion -> v$newVersion failed. Rolling back transaction!", e)
            throw IllegalStateException("Civora SQLite upgrade failed: ${e.message}", e)
        } finally {
            db.endTransaction()
        }
    }

    private fun now(): String = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(Date())

    // ---- Generic query helper ----
    fun executeQuery(query: String, args: Array<String>? = null): List<Map<String, Any?>> {
        val db = readableDatabase
        val results = mutableListOf<Map<String, Any?>>()
        db.rawQuery(query, args).use { cursor ->
            val cols = cursor.columnNames
            while (cursor.moveToNext()) {
                val row = mutableMapOf<String, Any?>()
                for (i in cols.indices) {
                    row[cols[i]] = when (cursor.getType(i)) {
                        Cursor.FIELD_TYPE_NULL -> null
                        Cursor.FIELD_TYPE_INTEGER -> cursor.getLong(i)
                        Cursor.FIELD_TYPE_FLOAT -> cursor.getDouble(i)
                        Cursor.FIELD_TYPE_STRING -> cursor.getString(i)
                        Cursor.FIELD_TYPE_BLOB -> cursor.getBlob(i)
                        else -> cursor.getString(i)
                    }
                }
                results.add(row)
            }
        }
        return results
    }

    private fun queryOne(query: String, args: Array<String>? = null): Map<String, Any?>? {
        return executeQuery(query, args).firstOrNull()
    }

    // ---- User CRUD ----
    fun getUserByEmail(email: String): Map<String, Any?>? =
        queryOne("SELECT * FROM users WHERE LOWER(TRIM(email)) = LOWER(TRIM(?))", arrayOf(email))

    fun getUserByMobile(mobile: String): Map<String, Any?>? =
        queryOne("SELECT * FROM users WHERE TRIM(mobile) = TRIM(?)", arrayOf(mobile))

    fun getUserByEmailOrMobile(identifier: String): Map<String, Any?>? {
        val clean = identifier.trim()
        return queryOne(
            "SELECT * FROM users WHERE LOWER(TRIM(email)) = LOWER(?) OR TRIM(mobile) = ?",
            arrayOf(clean, clean)
        )
    }

    fun getUserById(userId: Long): Map<String, Any?>? =
        queryOne("SELECT * FROM users WHERE user_id = ?", arrayOf(userId.toString()))

    fun createUser(name: String, email: String, mobile: String, passwordHash: String): Long {
        val cv = ContentValues().apply {
            put("full_name", name)
            put("email", email.lowercase())
            put("mobile", mobile)
            put("password_hash", passwordHash)
            put("account_status", "active")
            put("created_at", now())
        }
        return writableDatabase.insert("users", null, cv)
    }

    fun updateUser(userId: Long, name: String?, mobile: String?) {
        val cv = ContentValues()
        name?.takeIf { it.isNotEmpty() }?.let { cv.put("full_name", it) }
        mobile?.takeIf { it.isNotEmpty() }?.let { cv.put("mobile", it) }
        if (cv.size() > 0) {
            writableDatabase.update("users", cv, "user_id = ?", arrayOf(userId.toString()))
        }
    }

    fun updateLastLogin(userId: Long) {
        val cv = ContentValues().apply { put("last_login", now()) }
        writableDatabase.update("users", cv, "user_id = ?", arrayOf(userId.toString()))
    }

    // ---- Sessions ----
    fun createSession(userId: Long, token: String): String {
        val sessionId = UUID.randomUUID().toString()
        val cal = Calendar.getInstance()
        val createdAt = now()
        cal.add(Calendar.DAY_OF_YEAR, 30)
        val expiresAt = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(cal.time)
        val cv = ContentValues().apply {
            put("id", sessionId)
            put("user_id", userId)
            put("token", token)
            put("created_at", createdAt)
            put("expires_at", expiresAt)
        }
        writableDatabase.insert("sessions", null, cv)
        return token
    }

    fun getUserIdBySession(token: String): Long? {
        val row = queryOne(
            "SELECT user_id FROM sessions WHERE token = ? AND expires_at > ?",
            arrayOf(token, now())
        )
        return (row?.get("user_id") as? Long)
    }

    fun deleteSession(token: String) {
        writableDatabase.delete("sessions", "token = ?", arrayOf(token))
    }

    // ---- User Profiles ----
    fun getUserProfile(userId: Long): Map<String, Any?>? =
        queryOne("SELECT * FROM user_profiles WHERE user_id = ?", arrayOf(userId.toString()))

    fun updateUserProfile(
        userId: Long,
        dob: String?,
        gender: String?,
        state: String?,
        district: String?,
        address: String?,
        completed: Int,
        aadhaar: String? = null,
        aparId: String? = null,
        interestedField: String? = null,
        exServiceman: String? = null
    ) {
        val existing = getUserProfile(userId)
        val cv = ContentValues().apply {
            put("user_id", userId)
            dob?.takeIf { it.isNotEmpty() }?.let { put("date_of_birth", it) }
            gender?.takeIf { it.isNotEmpty() }?.let { put("gender", it) }
            state?.takeIf { it.isNotEmpty() }?.let { put("state", it) }
            district?.takeIf { it.isNotEmpty() }?.let { put("district", it) }
            address?.takeIf { it.isNotEmpty() }?.let { put("address", it) }
            aadhaar?.takeIf { it.isNotEmpty() }?.let { put("aadhaar_number", it) }
            aparId?.takeIf { it.isNotEmpty() }?.let { put("apar_id", it) }
            interestedField?.takeIf { it.isNotEmpty() }?.let { put("interested_field", it) }
            exServiceman?.takeIf { it.isNotEmpty() }?.let { put("ex_serviceman", it) }
            put("profile_completed", completed)
        }
        if (existing != null) {
            writableDatabase.update("user_profiles", cv, "user_id = ?", arrayOf(userId.toString()))
        } else {
            writableDatabase.insert("user_profiles", null, cv)
        }
    }

    // ---- Saved Opportunities ----
    fun getUserSavedOpportunities(userId: Long): List<String> {
        val rows = executeQuery(
            "SELECT opportunity_id FROM user_saved_opportunities WHERE user_id = ? ORDER BY saved_at DESC",
            arrayOf(userId.toString())
        )
        return rows.mapNotNull { it["opportunity_id"] as? String }
    }

    fun toggleSavedOpportunity(userId: Long, oppId: String): Boolean {
        val existing = queryOne(
            "SELECT id FROM user_saved_opportunities WHERE user_id = ? AND opportunity_id = ?",
            arrayOf(userId.toString(), oppId)
        )
        val db = writableDatabase
        return if (existing != null) {
            db.delete("user_saved_opportunities", "user_id = ? AND opportunity_id = ?", arrayOf(userId.toString(), oppId))
            false
        } else {
            val cv = ContentValues().apply {
                put("user_id", userId)
                put("opportunity_id", oppId)
                put("saved_at", now())
            }
            db.insertWithOnConflict("user_saved_opportunities", null, cv, SQLiteDatabase.CONFLICT_REPLACE)
            true
        }
    }

    // ---- User Eligibility ----
    fun getUserEligibility(userId: Long): Map<String, Any?>? =
        queryOne("SELECT * FROM user_eligibility WHERE user_id = ?", arrayOf(userId.toString()))

    fun updateUserEligibility(userId: Long, age: Int? = null, employmentStatus: String?, annualIncome: Double?, category: String?, disabilityStatus: Int, state: String = "Tamil Nadu") {
        val existing = getUserEligibility(userId)
        val cv = ContentValues().apply {
            put("user_id", userId)
            age?.let { put("age", it) }
            employmentStatus?.let { put("employment_status", it) }
            annualIncome?.let { put("annual_income", it) }
            category?.let { put("category", it) }
            put("disability_status", disabilityStatus)
            put("state", state)
        }
        if (existing != null) {
            writableDatabase.update("user_eligibility", cv, "user_id = ?", arrayOf(userId.toString()))
        } else {
            writableDatabase.insert("user_eligibility", null, cv)
        }
    }

    // ---- User Education ----
    fun getUserEducation(userId: Long): Map<String, Any?>? =
        queryOne("SELECT * FROM user_education WHERE user_id = ? ORDER BY education_id DESC LIMIT 1", arrayOf(userId.toString()))

    fun updateUserEducation(userId: Long, qualification: String?, course: String?) {
        val existing = getUserEducation(userId)
        val cv = ContentValues().apply {
            put("user_id", userId)
            qualification?.takeIf { it.isNotEmpty() }?.let { put("qualification_level", it) }
            course?.takeIf { it.isNotEmpty() }?.let { put("course", it) }
        }
        if (existing != null) {
            val edId = (existing["education_id"] as Long)
            writableDatabase.update("user_education", cv, "education_id = ?", arrayOf(edId.toString()))
        } else {
            writableDatabase.insert("user_education", null, cv)
        }
    }

    // ---- Documents ----
    fun getUserDocuments(userId: Long): List<Map<String, Any?>> =
        executeQuery("SELECT * FROM user_documents WHERE user_id = ? ORDER BY uploaded_at DESC", arrayOf(userId.toString()))

    fun addUserDocument(userId: Long, name: String, docType: String, filePath: String) {
        val cv = ContentValues().apply {
            put("user_id", userId)
            put("document_name", name)
            put("document_type", docType)
            put("file_path_or_storage_reference", filePath)
            put("uploaded_at", now())
        }
        writableDatabase.insert("user_documents", null, cv)
    }

    fun deleteUserDocument(userId: Long, docId: Long) {
        writableDatabase.delete("user_documents", "document_id = ? AND user_id = ?", arrayOf(docId.toString(), userId.toString()))
    }

    fun getDocumentById(docId: Long, userId: Long): Map<String, Any?>? =
        queryOne("SELECT * FROM user_documents WHERE document_id = ? AND user_id = ?", arrayOf(docId.toString(), userId.toString()))

    // ---- Calendar ----
    fun getCalendarEvents(userId: Long): List<Map<String, Any?>> =
        executeQuery("SELECT * FROM calendar_events WHERE user_id = ? OR user_id IS NULL ORDER BY event_date ASC", arrayOf(userId.toString()))

    fun addCalendarEvent(userId: Long, title: String, description: String, eventType: String, eventDate: String) {
        val cv = ContentValues().apply {
            put("user_id", userId)
            put("title", title)
            put("description", description)
            put("event_type", eventType)
            put("event_date", eventDate)
        }
        writableDatabase.insert("calendar_events", null, cv)
    }

    fun updateCalendarEvent(eventId: Long, userId: Long, title: String?, description: String?, eventType: String?, eventDate: String?) {
        val existing = queryOne("SELECT user_id FROM calendar_events WHERE event_id = ?", arrayOf(eventId.toString()))
        val ownerUid = existing?.get("user_id") as? Long ?: return
        if (ownerUid != userId) return
        val cv = ContentValues()
        title?.takeIf { it.isNotEmpty() }?.let { cv.put("title", it) }
        description?.takeIf { it.isNotEmpty() }?.let { cv.put("description", it) }
        eventType?.takeIf { it.isNotEmpty() }?.let { cv.put("event_type", it) }
        eventDate?.takeIf { it.isNotEmpty() }?.let { cv.put("event_date", it) }
        if (cv.size() > 0) {
            writableDatabase.update("calendar_events", cv, "event_id = ? AND user_id = ?", arrayOf(eventId.toString(), userId.toString()))
        }
    }

    fun deleteCalendarEvent(eventId: Long, userId: Long) {
        writableDatabase.delete("calendar_events", "event_id = ? AND user_id = ?", arrayOf(eventId.toString(), userId.toString()))
    }

    // ---- Notifications ----
    fun getNotifications(userId: Long): List<Map<String, Any?>> =
        executeQuery("SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC", arrayOf(userId.toString()))

    fun createNotification(userId: Long, title: String, message: String, type: String = "info") {
        val cv = ContentValues().apply {
            put("user_id", userId)
            put("title", title)
            put("message", message)
            put("notification_type", type)
            put("is_read", 0)
            put("created_at", now())
        }
        writableDatabase.insert("notifications", null, cv)
    }

    fun markNotificationRead(userId: Long, notifId: Long) {
        val cv = ContentValues().apply { put("is_read", 1) }
        writableDatabase.update("notifications", cv, "notification_id = ? AND user_id = ?", arrayOf(notifId.toString(), userId.toString()))
    }

    fun markAllNotificationsRead(userId: Long) {
        val cv = ContentValues().apply { put("is_read", 1) }
        writableDatabase.update("notifications", cv, "user_id = ? AND is_read = 0", arrayOf(userId.toString()))
    }

    // ---- Chat ----
    fun getChatHistory(userId: Long): List<Map<String, Any?>> {
        val conv = queryOne(
            "SELECT conversation_id FROM chat_conversations WHERE user_id = ? ORDER BY conversation_id DESC LIMIT 1",
            arrayOf(userId.toString())
        ) ?: return emptyList()
        val convId = conv["conversation_id"] as Long
        return executeQuery(
            "SELECT message_id, sender, message_content, created_at FROM chat_messages WHERE conversation_id = ? ORDER BY message_id ASC",
            arrayOf(convId.toString())
        )
    }

    fun saveChatMessage(userId: Long, message: String, sender: String) {
        val db = writableDatabase
        var conv = queryOne(
            "SELECT conversation_id FROM chat_conversations WHERE user_id = ? ORDER BY conversation_id DESC LIMIT 1",
            arrayOf(userId.toString())
        )
        if (conv == null) {
            val cv = ContentValues().apply {
                put("user_id", userId)
                put("title", "Sentinel Assistant")
                put("created_at", now())
            }
            db.insert("chat_conversations", null, cv)
            conv = queryOne(
                "SELECT conversation_id FROM chat_conversations WHERE user_id = ? ORDER BY conversation_id DESC LIMIT 1",
                arrayOf(userId.toString())
            )
        }
        val convId = conv?.get("conversation_id") as? Long ?: return
        val cv = ContentValues().apply {
            put("conversation_id", convId)
            put("sender", sender)
            put("message_content", message)
            put("created_at", now())
        }
        db.insert("chat_messages", null, cv)
    }

    // ---- FTS Search Compatible with BOTH FTS5 & FTS4 ----
    fun buildFtsQuery(rawQuery: String): String {
        val tokens = Regex("[A-Za-z0-9\\u0B80-\\u0BFF]+")
            .findAll(rawQuery.trim())
            .map { it.value.lowercase(Locale.ROOT) }
            .filter { it.isNotEmpty() && it !in setOf("and", "or", "not", "near") }
            .toList()
        if (tokens.isEmpty()) return ""
        return tokens.joinToString(" ") { "$it*" }
    }

    fun searchFtsNumericIds(search: String, otype: String): List<Long> {
        val ftsQuery = buildFtsQuery(search)
        if (ftsQuery.isEmpty()) return emptyList()
        val db = readableDatabase
        val engine = getMeta(db, "fts_engine") ?: "fts5"
        val orderClause = if (engine == "fts5") " ORDER BY bm25(opportunities_fts)" else ""
        val prefix = when (otype) {
            "scheme" -> "SCHEME-"
            "exam" -> "EXAM-"
            "job" -> "JOB-"
            else -> ""
        }
        val ids = mutableListOf<Long>()
        try {
            db.rawQuery(
                "SELECT universal_id FROM opportunities_fts WHERE opportunities_fts MATCH ? AND opportunity_type = ?$orderClause",
                arrayOf(ftsQuery, otype)
            ).use { cursor ->
                while (cursor.moveToNext()) {
                    val uid = cursor.getString(0) ?: continue
                    val num = uid.removePrefix(prefix).toLongOrNull()
                    if (num != null) ids.add(num)
                }
            }
        } catch (e: Exception) {
            Log.w(TAG, "FTS MATCH fallback to LIKE for query '$search': ${e.message}")
        }
        return ids
    }

    // ---- Government Data Queries ----
    fun getSchemes(search: String = "", category: String = ""): List<Map<String, Any?>> {
        var sql = "SELECT s.*, r.minimum_age, r.maximum_age, r.required_qualification, r.income_limit, r.required_category, r.state_requirement, r.required_employment_status, r.requires_disability FROM government_schemes s LEFT JOIN scheme_eligibility_rules r ON s.scheme_id = r.scheme_id WHERE s.status IN ('Active', 'Open')"
        val args = mutableListOf<String>()
        if (search.isNotEmpty()) {
            val ftsIds = searchFtsNumericIds(search, "scheme")
            val terms = search.lowercase(Locale.ROOT).split("\\s+".toRegex()).filter { it.isNotBlank() }
            val likeConditions = StringBuilder()
            for (term in terms) {
                if (likeConditions.isNotEmpty()) likeConditions.append(" AND ")
                likeConditions.append("(LOWER(s.scheme_name) LIKE ? OR LOWER(coalesce(s.title_ta, '')) LIKE ? OR LOWER(coalesce(s.description, '')) LIKE ? OR LOWER(coalesce(s.department, '')) LIKE ? OR LOWER(coalesce(s.benefits, '')) LIKE ? OR LOWER(coalesce(r.required_qualification, '')) LIKE ?)")
                val s = "%$term%"
                args.addAll(listOf(s, s, s, s, s, s))
            }
            if (ftsIds.isNotEmpty()) {
                val idList = ftsIds.joinToString(",")
                sql += " AND (s.scheme_id IN ($idList) OR ($likeConditions))"
            } else if (likeConditions.isNotEmpty()) {
                sql += " AND ($likeConditions)"
            }
        }
        sql += " ORDER BY s.application_deadline ASC"
        return executeQuery(sql, args.toTypedArray().takeIf { it.isNotEmpty() })
    }

    fun getExams(search: String = "", category: String = ""): List<Map<String, Any?>> {
        var sql = "SELECT e.*, r.minimum_age, r.maximum_age, r.required_qualification, r.required_category, r.state_requirement FROM government_exams e LEFT JOIN exam_eligibility_rules r ON e.exam_id = r.exam_id WHERE e.status IN ('Active', 'Upcoming', 'Open')"
        val args = mutableListOf<String>()
        if (search.isNotEmpty()) {
            val ftsIds = searchFtsNumericIds(search, "exam")
            val terms = search.lowercase(Locale.ROOT).split("\\s+".toRegex()).filter { it.isNotBlank() }
            val likeConditions = StringBuilder()
            for (term in terms) {
                if (likeConditions.isNotEmpty()) likeConditions.append(" AND ")
                likeConditions.append("(LOWER(e.exam_name) LIKE ? OR LOWER(coalesce(e.title_ta, '')) LIKE ? OR LOWER(coalesce(e.description, '')) LIKE ? OR LOWER(coalesce(e.conducting_organization, '')) LIKE ? OR LOWER(coalesce(e.qualification_required, '')) LIKE ? OR LOWER(coalesce(r.required_qualification, '')) LIKE ?)")
                val s = "%$term%"
                args.addAll(listOf(s, s, s, s, s, s))
            }
            if (ftsIds.isNotEmpty()) {
                val idList = ftsIds.joinToString(",")
                sql += " AND (e.exam_id IN ($idList) OR ($likeConditions))"
            } else if (likeConditions.isNotEmpty()) {
                sql += " AND ($likeConditions)"
            }
        }
        sql += " ORDER BY e.application_deadline ASC"
        return executeQuery(sql, args.toTypedArray().takeIf { it.isNotEmpty() })
    }

    fun getJobs(search: String = "", category: String = ""): List<Map<String, Any?>> {
        var sql = "SELECT j.*, r.minimum_age, r.maximum_age, r.required_qualification, r.required_category, r.required_state FROM government_jobs j LEFT JOIN job_eligibility_rules r ON j.job_id = r.job_id WHERE j.status IN ('Active', 'Open')"
        val args = mutableListOf<String>()
        if (search.isNotEmpty()) {
            val ftsIds = searchFtsNumericIds(search, "job")
            val terms = search.lowercase(Locale.ROOT).split("\\s+".toRegex()).filter { it.isNotBlank() }
            val likeConditions = StringBuilder()
            for (term in terms) {
                if (likeConditions.isNotEmpty()) likeConditions.append(" AND ")
                likeConditions.append("(LOWER(j.job_title) LIKE ? OR LOWER(coalesce(j.title_ta, '')) LIKE ? OR LOWER(coalesce(j.department, '')) LIKE ? OR LOWER(coalesce(j.organization, '')) LIKE ? OR LOWER(coalesce(j.description, '')) LIKE ? OR LOWER(coalesce(r.required_qualification, '')) LIKE ? OR LOWER(coalesce(j.location, '')) LIKE ? OR LOWER(coalesce(j.branch_or_specialization, '')) LIKE ?)")
                val s = "%$term%"
                args.addAll(listOf(s, s, s, s, s, s, s, s))
            }
            if (ftsIds.isNotEmpty()) {
                val idList = ftsIds.joinToString(",")
                sql += " AND (j.job_id IN ($idList) OR ($likeConditions))"
            } else if (likeConditions.isNotEmpty()) {
                sql += " AND ($likeConditions)"
            }
        }
        sql += " ORDER BY j.application_deadline ASC"
        return executeQuery(sql, args.toTypedArray().takeIf { it.isNotEmpty() })
    }

    fun getCatalogStats(): Map<String, Any> {
        val db = readableDatabase
        fun countTable(tbl: String): Int {
            db.rawQuery("SELECT COUNT(*) FROM $tbl", null).use { c ->
                return if (c.moveToFirst()) c.getInt(0) else 0
            }
        }
        return mapOf(
            "schemes" to countTable("government_schemes"),
            "exams" to countTable("government_exams"),
            "jobs" to countTable("government_jobs"),
            "fts_indexed" to countTable("opportunities_fts"),
            "fts_engine" to (getMeta(db, "fts_engine") ?: "unknown"),
            "schema_version" to (getMeta(db, "schema_version") ?: DATABASE_VERSION.toString())
        )
    }

    // ---- Seed ----
    fun seedGovernmentData() {
        val backupRes = DatabaseBackupHelper.backupBeforeUpgradeIfNeeded(appContext, DATABASE_NAME, DATABASE_VERSION)
        if (!backupRes.success) {
            Log.w(TAG, "Pre-upgrade backup warning: ${backupRes.error}")
        }
        val db = writableDatabase
        db.beginTransaction()
        try {
            var count = 0
            db.rawQuery("SELECT COUNT(*) FROM government_schemes", null).use { cursor ->
                if (cursor.moveToFirst()) count = cursor.getInt(0)
            }
            if (count == 0) {
                SeedData.seed(db, appContext)
                backfillFtsIndex(db)
            }
            db.setTransactionSuccessful()
        } catch (e: Exception) {
            Log.e(TAG, "Error seeding government data: ${e.message}", e)
            throw e
        } finally {
            db.endTransaction()
        }
    }
}
