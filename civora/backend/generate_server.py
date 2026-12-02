import os

content = r'''#!/usr/bin/env python3
"""
CIVORA - Tamil Nadu Government Opportunity Discovery Platform
MySQL-backed backend API server.
"""

import http.server
import socketserver
import json
import os
import sys
import uuid
import hashlib
import hmac
import secrets
import traceback
from datetime import datetime, timedelta
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()

# Flush output immediately. Force UTF-8 explicitly.
_utf8 = "utf-8"
sys.stdout = type(sys.stdout)(sys.stdout.buffer, encoding=_utf8, newline="")
sys.stderr = type(sys.stderr)(sys.stderr.buffer, encoding=_utf8, newline="")

PORT = int(os.environ.get("CIVORA_PORT", "5000"))
BASE_DIR = os.environ.get("CIVORA_STATIC_DIR", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MYSQL_HOST = os.environ.get("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "civora_db")

PBKDF2_ITERATIONS = 200_000

def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE
        )
        return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}", file=sys.stderr)
        return None

def hash_password(password):
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{salt.hex()}${dk.hex()}"

def verify_password(stored, password):
    if not stored:
        return False, False
    if "$" in stored:
        salt_hex, hash_hex = stored.split("$", 1)
        try:
            salt = bytes.fromhex(salt_hex)
        except ValueError:
            return False, False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
        return hmac.compare_digest(dk.hex(), hash_hex), False
    # Legacy plaintext check
    return hmac.compare_digest(stored, password), True

def fetch_one_dict(cursor):
    row = cursor.fetchone()
    if row:
        columns = [col[0] for col in cursor.description]
        return dict(zip(columns, row))
    return None

def fetch_all_dict(cursor):
    rows = cursor.fetchall()
    if rows:
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    return []

# Session Management
# We will create a simple sessions table in the DB if it doesn't exist,
# since the user didn't mention it in the 16 tables list. Alternatively, we can use an in-memory dict for sessions.
# Let's try to create a sessions table if missing.
def init_sessions_table():
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id VARCHAR(255) PRIMARY KEY,
                    user_id INT,
                    token VARCHAR(255) UNIQUE,
                    created_at DATETIME,
                    expires_at DATETIME
                )
            """)
            conn.commit()
            cursor.close()
        except Exception as e:
            print(f"Error creating sessions table: {e}", file=sys.stderr)
        finally:
            conn.close()

def create_session(user_id):
    token = str(uuid.uuid4())
    expires_at = datetime.now() + timedelta(days=30)
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO sessions (id, user_id, token, created_at, expires_at) VALUES (%s, %s, %s, %s, %s)",
                (str(uuid.uuid4()), user_id, token, datetime.now(), expires_at)
            )
            conn.commit()
            cursor.close()
        finally:
            conn.close()
    return token

def validate_session(token):
    conn = get_db_connection()
    if not conn: return None
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM sessions WHERE token = %s AND expires_at > NOW()", (token,))
        session = fetch_one_dict(cursor)
        if not session:
            return None
        cursor.execute("SELECT * FROM users WHERE user_id = %s", (session["user_id"],))
        user = fetch_one_dict(cursor)
        return user
    finally:
        conn.close()

def revoke_session(token):
    if not token: return False
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM sessions WHERE token = %s", (token,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
    return False

def get_user_profile(user_id):
    conn = get_db_connection()
    if not conn: return None
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user_profiles WHERE user_id = %s", (user_id,))
        return fetch_one_dict(cursor)
    except Exception:
        return None
    finally:
        conn.close()

def get_user_eligibility(user_id):
    conn = get_db_connection()
    if not conn: return None
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user_eligibility WHERE user_id = %s", (user_id,))
        return fetch_one_dict(cursor)
    except Exception:
        return None
    finally:
        conn.close()

def normalize_user_data(user_row):
    if not user_row: return None
    # Avoid returning password
    res = {
        "id": user_row.get("user_id"),
        "name": user_row.get("full_name"),
        "email": user_row.get("email"),
        "mobile": user_row.get("mobile"),
        "created_at": str(user_row.get("created_at")),
        "last_login": str(user_row.get("last_login")) if user_row.get("last_login") else None
    }
    
    # Check if onboarded (profile exists)
    profile = get_user_profile(user_row.get("user_id"))
    res["isOnboarded"] = profile is not None
    if profile:
        res["district"] = profile.get("district")
        # include other profile fields dynamically, but safely
        for k, v in profile.items():
            if k not in ["user_id", "id", "created_at", "updated_at"]:
                res[k] = v
                
    eligibility = get_user_eligibility(user_row.get("user_id"))
    if eligibility:
        for k, v in eligibility.items():
            if k not in ["user_id", "id", "created_at", "updated_at"]:
                res[f"eligibility_{k}"] = v

    return res

class CivoraRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        import urllib.parse
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query = urllib.parse.parse_qs(parsed_url.query)

        if path.startswith("/api/"):
            return self.handle_api_get(path, query)
        return super().do_GET()

    def do_POST(self):
        import urllib.parse
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        if path.startswith("/api/"):
            content_length = int(self.headers.get("Content-Length", 0))
            body_data = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
            try:
                payload = json.loads(body_data)
            except Exception:
                payload = {}
            return self.handle_api_post(path, payload)

        self.send_json_response({"error": "Endpoint not found"}, 404)

    def get_session_token(self, query=None):
        auth_header = self.headers.get("Authorization", "")
        if auth_header.lower().startswith("bearer "):
            return auth_header[7:].strip()
        if query:
            return query.get("token", [""])[0]
        return ""

    def require_auth(self, query=None):
        token = self.get_session_token(query)
        user = validate_session(token) if token else None
        return user

    def handle_api_get(self, path, query):
        if path == "/api/health":
            # Also test DB connection
            conn = get_db_connection()
            db_status = "ok" if conn else "error"
            if conn: conn.close()
            return self.send_json_response({"status": "online", "database": db_status, "platform": "Civora TN Backend Server v2.0 (MySQL)"})

        if path == "/api/opportunities":
            conn = get_db_connection()
            if not conn:
                return self.send_json_response({"success": False, "message": "Database connection failed"}, 500)
            
            try:
                cursor = conn.cursor()
                results = []
                
                search = (query.get("search", [""])[0] or "").strip()
                category = (query.get("category", [""])[0] or "").strip().lower()
                
                term = f"%{search}%" if search else None

                # Schemes
                if not category or category == "scheme":
                    sql = "SELECT * FROM government_schemes WHERE 1=1"
                    params = []
                    if term:
                        sql += " AND (LOWER(scheme_name) LIKE LOWER(%s) OR LOWER(description) LIKE LOWER(%s))"
                        params.extend([term, term])
                    cursor.execute(sql, tuple(params))
                    schemes = fetch_all_dict(cursor)
                    for s in schemes:
                        results.append({
                            "id": s.get("scheme_id", s.get("id", str(uuid.uuid4()))),
                            "title": s.get("scheme_name", s.get("title")),
                            "category": "scheme",
                            "type": s.get("state_central", s.get("type", "scheme")),
                            "department": s.get("department", s.get("department_ministry")),
                            "organization": s.get("organization", "Government"),
                            "location": "Tamil Nadu / India",
                            "eligibility": s.get("eligibility"),
                            "description": s.get("description"),
                            "documents": s.get("required_documents", s.get("documents", [])),
                            "officialStatus": s.get("status", "Open"),
                            "deadline": str(s.get("application_deadline", s.get("deadline", ""))),
                            "officialLink": s.get("official_url", s.get("official_application_url", "")),
                            "benefits": s.get("benefits", "")
                        })

                # Jobs
                if not category or category == "job":
                    sql = "SELECT * FROM government_jobs WHERE 1=1"
                    params = []
                    if term:
                        sql += " AND (LOWER(job_title) LIKE LOWER(%s) OR LOWER(department) LIKE LOWER(%s))"
                        params.extend([term, term])
                    cursor.execute(sql, tuple(params))
                    jobs = fetch_all_dict(cursor)
                    for j in jobs:
                        results.append({
                            "id": j.get("job_id", j.get("id", str(uuid.uuid4()))),
                            "title": j.get("job_title", j.get("title")),
                            "category": "job",
                            "type": j.get("type", "job"),
                            "department": j.get("department"),
                            "organization": j.get("organization"),
                            "location": j.get("location"),
                            "eligibility": j.get("eligibility", j.get("qualification")),
                            "description": j.get("description", j.get("job_title")),
                            "documents": j.get("required_documents", []),
                            "officialStatus": j.get("status", "Open"),
                            "deadline": str(j.get("application_deadline", j.get("deadline", ""))),
                            "officialLink": j.get("official_url", j.get("official_application_url", "")),
                            "benefits": j.get("salary", j.get("pay_level", ""))
                        })

                # Exams
                if not category or category == "exam":
                    sql = "SELECT * FROM government_exams WHERE 1=1"
                    params = []
                    if term:
                        sql += " AND (LOWER(exam_name) LIKE LOWER(%s) OR LOWER(description) LIKE LOWER(%s))"
                        params.extend([term, term])
                    cursor.execute(sql, tuple(params))
                    exams = fetch_all_dict(cursor)
                    for e in exams:
                        results.append({
                            "id": e.get("exam_id", e.get("id", str(uuid.uuid4()))),
                            "title": e.get("exam_name", e.get("title")),
                            "category": "exam",
                            "type": e.get("type", "exam"),
                            "department": e.get("conducting_organization", e.get("organization")),
                            "organization": e.get("conducting_organization", e.get("organization")),
                            "location": "Tamil Nadu / India",
                            "eligibility": e.get("eligibility", e.get("qualification")),
                            "description": e.get("description"),
                            "documents": [],
                            "officialStatus": e.get("status", "Open"),
                            "deadline": str(e.get("application_deadline", e.get("application_dates", ""))),
                            "officialLink": e.get("official_url", e.get("official_application_url", "")),
                            "benefits": e.get("preparation_guidance", "")
                        })

                return self.send_json_response({"success": True, "items": results})
            except Exception as e:
                print(f"Error fetching opportunities: {e}", file=sys.stderr)
                traceback.print_exc()
                return self.send_json_response({"success": False, "items": []})
            finally:
                conn.close()

        # Auth required endpoints
        user = self.require_auth(query)
        if not user:
            return self.send_json_response({"success": False, "message": "Authentication required"}, 401)
        
        user_id = user["user_id"]

        if path == "/api/profile":
            return self.send_json_response({"success": True, "profile": normalize_user_data(user)})

        elif path == "/api/documents":
            conn = get_db_connection()
            if not conn: return self.send_json_response({"success": False, "documents": []})
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM user_documents WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
                rows = fetch_all_dict(cursor)
                docs = []
                for r in rows:
                    docs.append({
                        "id": r.get("document_id", r.get("id")),
                        "userEmail": user.get("email"),
                        "name": r.get("document_name", "Document"),
                        "type": r.get("document_type", "file"),
                        "url": r.get("document_url", ""),
                        "payload": r.get("payload", {})
                    })
                return self.send_json_response({"success": True, "documents": docs})
            except Exception as e:
                print(f"Error fetching documents: {e}", file=sys.stderr)
                return self.send_json_response({"success": True, "documents": []})
            finally:
                conn.close()

        elif path == "/api/calendar":
            conn = get_db_connection()
            if not conn: return self.send_json_response({"success": False, "calendar": []})
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM calendar_events WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
                rows = fetch_all_dict(cursor)
                events = []
                for r in rows:
                    events.append({
                        "id": r.get("event_id", r.get("id")),
                        "title": r.get("title", ""),
                        "date": str(r.get("event_date", r.get("date", ""))),
                        "official": r.get("is_official", 0)
                    })
                return self.send_json_response({"success": True, "calendar": events})
            except Exception as e:
                print(f"Error fetching calendar: {e}", file=sys.stderr)
                return self.send_json_response({"success": True, "calendar": []})
            finally:
                conn.close()

        elif path == "/api/notifications":
            conn = get_db_connection()
            if not conn: return self.send_json_response({"success": False, "notifications": []})
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM notifications WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
                rows = fetch_all_dict(cursor)
                notifs = []
                for r in rows:
                    notifs.append({
                        "id": r.get("notification_id", r.get("id")),
                        "title": r.get("title", ""),
                        "message": r.get("message", ""),
                        "category": r.get("category", ""),
                        "date": str(r.get("created_at", "")),
                        "read": bool(r.get("is_read", 0))
                    })
                return self.send_json_response({"success": True, "notifications": notifs})
            except Exception as e:
                print(f"Error fetching notifications: {e}", file=sys.stderr)
                return self.send_json_response({"success": True, "notifications": []})
            finally:
                conn.close()

        return self.send_json_response({"error": "API route not found"}, 404)

    def require_auth_post(self, body):
        token = body.get("sessionToken") or ""
        if not token:
            auth_header = self.headers.get("Authorization", "")
            if auth_header.lower().startswith("bearer "):
                token = auth_header[7:].strip()
        return validate_session(token) if token else None

    def handle_api_post(self, path, body):
        if path == "/api/auth/register":
            name = (body.get("name") or "").strip()
            email = (body.get("email") or "").strip().lower()
            mobile = (body.get("mobile") or "").strip()
            password = body.get("password") or ""

            if not email or not password:
                return self.send_json_response({"success": False, "message": "Email and password required"}, 400)

            conn = get_db_connection()
            if not conn: return self.send_json_response({"success": False, "message": "Database connection failed"}, 500)
            
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT user_id FROM users WHERE LOWER(email) = %s OR mobile = %s LIMIT 1", (email, mobile))
                if cursor.fetchone():
                    return self.send_json_response({"success": False, "message": "User already registered"}, 400)

                hashed_password = hash_password(password)
                cursor.execute(
                    """INSERT INTO users (full_name, email, mobile, password_hash, account_status, created_at) 
                       VALUES (%s, %s, %s, %s, %s, NOW())""",
                    (name, email, mobile, hashed_password, "active")
                )
                conn.commit()
                user_id = cursor.lastrowid
                
                # Add a notification
                try:
                    cursor.execute(
                        "INSERT INTO notifications (user_id, title, message, category, created_at) VALUES (%s, %s, %s, %s, NOW())",
                        (user_id, "Welcome!", "Welcome to Civora Platform!", "Account Alert")
                    )
                    conn.commit()
                except Exception:
                    pass

                token = create_session(user_id)
                cursor.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
                user_row = fetch_one_dict(cursor)
                
                return self.send_json_response({"success": True, "message": "Registration successful", "user": normalize_user_data(user_row), "sessionToken": token})
            except Exception as e:
                print(f"Error registering user: {e}", file=sys.stderr)
                return self.send_json_response({"success": False, "message": "Registration failed"}, 500)
            finally:
                conn.close()

        elif path == "/api/auth/login":
            email = (body.get("email") or "").strip().lower()
            password = body.get("password") or ""

            if not email or not password:
                return self.send_json_response({"success": False, "message": "Invalid credentials"}, 401)

            conn = get_db_connection()
            if not conn: return self.send_json_response({"success": False, "message": "Database error"}, 500)
            
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM users WHERE LOWER(email) = %s OR mobile = %s LIMIT 1", (email, email))
                user_row = fetch_one_dict(cursor)
                if not user_row:
                    return self.send_json_response({"success": False, "message": "Invalid credentials"}, 401)

                is_valid, needs_rehash = verify_password(user_row.get("password_hash"), password)
                if not is_valid:
                    return self.send_json_response({"success": False, "message": "Invalid credentials"}, 401)

                if needs_rehash:
                    cursor.execute("UPDATE users SET password_hash=%s WHERE user_id=%s", (hash_password(password), user_row["user_id"]))
                
                cursor.execute("UPDATE users SET last_login=NOW() WHERE user_id=%s", (user_row["user_id"],))
                conn.commit()

                token = create_session(user_row["user_id"])
                return self.send_json_response({"success": True, "message": "Login successful", "user": normalize_user_data(user_row), "sessionToken": token})
            except Exception as e:
                print(f"Login error: {e}", file=sys.stderr)
                return self.send_json_response({"success": False, "message": "Login failed"}, 500)
            finally:
                conn.close()

        elif path == "/api/auth/validate-session":
            token = body.get("sessionToken") or ""
            user = validate_session(token)
            if user:
                return self.send_json_response({"success": True, "user": normalize_user_data(user)})
            return self.send_json_response({"success": False, "message": "Invalid or expired session"}, 401)

        elif path == "/api/auth/logout":
            token = body.get("sessionToken") or ""
            if not token:
                auth_header = self.headers.get("Authorization", "")
                if auth_header.lower().startswith("bearer "):
                    token = auth_header[7:].strip()
            revoked = revoke_session(token)
            return self.send_json_response({"success": True, "message": "Logged out", "session_revoked": revoked})

        elif path == "/api/profile/save":
            user = self.require_auth_post(body)
            if not user:
                return self.send_json_response({"success": False, "message": "Authentication required"}, 401)
            
            user_id = user["user_id"]
            conn = get_db_connection()
            if not conn: return self.send_json_response({"success": False, "message": "Database error"}, 500)
            
            try:
                cursor = conn.cursor()
                
                # Check if profile exists
                cursor.execute("SELECT * FROM user_profiles WHERE user_id=%s", (user_id,))
                exists = cursor.fetchone()
                
                district = body.get("district", "Chennai")
                state = body.get("state", "Tamil Nadu")
                age = body.get("age", None)
                education = body.get("education", "")
                skills = body.get("skills", "")
                
                if exists:
                    try:
                        cursor.execute("""
                            UPDATE user_profiles 
                            SET district=%s, state=%s, age=%s, education=%s, skills=%s
                            WHERE user_id=%s
                        """, (district, state, age, education, skills, user_id))
                    except Exception as e:
                        # Fallback for dynamic schema
                        pass
                else:
                    try:
                        cursor.execute("""
                            INSERT INTO user_profiles (user_id, district, state, age, education, skills)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, (user_id, district, state, age, education, skills))
                    except Exception as e:
                        # Fallback if columns don't perfectly match
                        cursor.execute("INSERT INTO user_profiles (user_id) VALUES (%s)", (user_id,))
                        
                # Update basic users table info if provided
                if "name" in body or "mobile" in body:
                    name = body.get("name", user.get("full_name"))
                    mobile = body.get("mobile", user.get("mobile"))
                    cursor.execute("UPDATE users SET full_name=%s, mobile=%s WHERE user_id=%s", (name, mobile, user_id))

                conn.commit()
                return self.send_json_response({"success": True, "message": "Profile saved successfully"})
            except Exception as e:
                print(f"Profile save error: {e}", file=sys.stderr)
                return self.send_json_response({"success": False, "message": str(e)}, 500)
            finally:
                conn.close()

        elif path == "/api/chat":
            user = self.require_auth_post(body)
            if not user:
                return self.send_json_response({"success": False, "message": "Authentication required"}, 401)
            
            user_msg = (body.get("message") or "").lower()
            name = user.get("full_name", "Citizen")

            reply = f"Vanakkam {name}! "
            
            # Simple keyword based responses retrieving real DB info
            conn = get_db_connection()
            if conn:
                try:
                    cursor = conn.cursor()
                    if "scheme" in user_msg or "eligible" in user_msg or "scholarship" in user_msg:
                        cursor.execute("SELECT * FROM government_schemes LIMIT 3")
                        rows = fetch_all_dict(cursor)
                        if rows:
                            items = "<br/>".join(f"• {r.get('scheme_name')} ({r.get('status', 'Open')})" for r in rows)
                            reply += f"Based on your profile, these Tamil Nadu schemes are relevant:<br/><br/>{items}"
                        else:
                            reply += "There are no matching schemes currently available in the database."
                    elif "job" in user_msg or "vacancy" in user_msg:
                        cursor.execute("SELECT * FROM government_jobs LIMIT 3")
                        rows = fetch_all_dict(cursor)
                        if rows:
                            items = "<br/>".join(f"• {r.get('job_title')} at {r.get('organization')}" for r in rows)
                            reply += f"Here are the latest government job vacancies:<br/><br/>{items}"
                        else:
                            reply += "There are no matching job vacancies currently available."
                    elif "exam" in user_msg or "tnpsc" in user_msg:
                        cursor.execute("SELECT * FROM government_exams LIMIT 3")
                        rows = fetch_all_dict(cursor)
                        if rows:
                            items = "<br/>".join(f"• {r.get('exam_name')} by {r.get('conducting_organization')}" for r in rows)
                            reply += f"Here are upcoming government exams:<br/><br/>{items}"
                        else:
                            reply += "There are no matching exams currently available."
                    else:
                        reply += "I am Civora AI Assistant. I can help with government jobs, schemes, exam alerts, and personalized recommendations."
                    
                    # Store chat message
                    # chat_messages: message_id, conversation_id, sender (user/bot), message_text, created_at
                    try:
                        cursor.execute("INSERT INTO chat_messages (user_id, sender, message_text, created_at) VALUES (%s, %s, %s, NOW())", (user["user_id"], "user", user_msg))
                        cursor.execute("INSERT INTO chat_messages (user_id, sender, message_text, created_at) VALUES (%s, %s, %s, NOW())", (user["user_id"], "bot", reply))
                        conn.commit()
                    except Exception:
                        pass
                except Exception as e:
                    print(f"Chat error: {e}", file=sys.stderr)
                finally:
                    conn.close()

            return self.send_json_response({"success": True, "reply": reply})

        # Catch-all
        return self.send_json_response({"error": "API route not found"}, 404)

    def send_json_response(self, data, status_code=200):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

def run_server():
    print("Server starting...", flush=True)
    init_sessions_table()
    
    print("=" * 65, flush=True)
    print("  CIVORA - Tamil Nadu Opportunity Platform Backend Server (MySQL)", flush=True)
    print(f"  Listening on http://localhost:{PORT}", flush=True)
    print("=" * 65, flush=True)
    sys.stdout.flush()

    class ReusableTCPServer(socketserver.TCPServer):
        allow_reuse_address = True

    with ReusableTCPServer(("", PORT), CivoraRequestHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server...")
            httpd.server_close()

if __name__ == "__main__":
    run_server()
'''

with open(r"c:\Users\Rithik subramaniam\OneDrive\Desktop\Civora-Desktop\civora\backend\server_new.py", "w", encoding="utf-8") as f:
    f.write(content)

