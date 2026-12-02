import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'civora.db')
if not os.path.exists(db_path):
    print("Database file not found at:", db_path)
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 65)
print("                    CIVORA DATABASE INFO")
print("=" * 65)
print(f"Location  : {os.path.abspath(db_path)}")
print(f"File Size : {os.path.getsize(db_path) / 1024:.2f} KB\n")

tables = [
    ("government_schemes", "Government Schemes"),
    ("government_exams", "Government Exams"),
    ("government_jobs", "Government Jobs"),
    ("scheme_eligibility_rules", "Scheme Rules"),
    ("exam_eligibility_rules", "Exam Rules"),
    ("job_eligibility_rules", "Job Rules"),
    ("users", "Registered Users"),
    ("user_profiles", "User Profiles"),
    ("user_eligibility", "User Eligibility"),
    ("user_saved_opportunities", "Saved Opportunities"),
]

print(f"{'Table / Category':<35} | {'Count':<8}")
print("-" * 50)
for tbl, label in tables:
    try:
        cursor.execute(f"SELECT COUNT(*) FROM {tbl}")
        count = cursor.fetchone()[0]
        desc = f"{label} ({tbl})"
        print(f"{desc:<35} | {count:<8}")
    except Exception as e:
        desc = f"{label} ({tbl})"
        print(f"{desc:<35} | Error")

print("-" * 50)

# Sample Schemes
print("\n[+] SAMPLE SCHEMES IN DATABASE:")
cursor.execute("SELECT scheme_name, department, official_application_url FROM government_schemes LIMIT 3")
for row in cursor.fetchall():
    print(f"  • {row[0]}\n    Dept: {row[1]} | Portal: {row[2]}")

# Sample Exams
print("\n[+] SAMPLE EXAMS IN DATABASE:")
cursor.execute("SELECT exam_name, conducting_organization, application_url FROM government_exams LIMIT 3")
for row in cursor.fetchall():
    print(f"  • {row[0]}\n    Org: {row[1]} | Portal: {row[2]}")

# Sample Jobs
print("\n[+] SAMPLE JOBS IN DATABASE:")
cursor.execute("SELECT job_title, organization, official_application_url FROM government_jobs LIMIT 3")
for row in cursor.fetchall():
    print(f"  • {row[0]}\n    Org: {row[1]} | Portal: {row[2]}")

print("=" * 65)
conn.close()
