import sqlite3
import os
import json

db_path = os.path.join(os.path.dirname(__file__), 'civora.db')
out_path = os.path.join(os.path.dirname(__file__), 'database_viewer.html')

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

def fetch_table(table_name):
    try:
        rows = cursor.execute(f"SELECT * FROM {table_name}").fetchall()
        return [dict(r) for r in rows]
    except Exception as e:
        return []

schemes = fetch_table('government_schemes')
exams = fetch_table('government_exams')
jobs = fetch_table('government_jobs')
scheme_rules = fetch_table('scheme_eligibility_rules')
exam_rules = fetch_table('exam_eligibility_rules')
job_rules = fetch_table('job_eligibility_rules')
users = fetch_table('users')

data_json = json.dumps({
    'schemes': schemes,
    'exams': exams,
    'jobs': jobs,
    'scheme_rules': scheme_rules,
    'exam_rules': exam_rules,
    'job_rules': job_rules,
    'users': [{'user_id': u.get('user_id'), 'full_name': u.get('full_name'), 'email': u.get('email'), 'mobile': u.get('mobile'), 'created_at': u.get('created_at')} for u in users]
})

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Civora Database Visual Viewer</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }}
    body {{ background: #0f0a1c; color: #f3f0f7; padding: 24px; }}
    .header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #3b2a54; padding-bottom: 16px; margin-bottom: 20px; }}
    h1 {{ color: #d4a373; font-size: 24px; }}
    .badge {{ background: #2a1b40; border: 1px solid #7c4dff; padding: 6px 14px; border-radius: 20px; font-size: 13px; color: #d1c4e9; }}
    .stats-bar {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 24px; }}
    .stat-card {{ background: #1a1228; border: 1px solid #382654; border-radius: 10px; padding: 14px 18px; }}
    .stat-num {{ font-size: 26px; font-weight: bold; color: #ffb703; margin-top: 4px; }}
    .tabs {{ display: flex; gap: 10px; margin-bottom: 18px; border-bottom: 1px solid #382654; padding-bottom: 10px; }}
    .tab-btn {{ background: #1a1228; border: 1px solid #4a346e; color: #c4b5fd; padding: 10px 18px; border-radius: 8px; cursor: pointer; font-size: 14px; font-weight: 600; transition: all 0.2s; }}
    .tab-btn.active {{ background: #7c4dff; color: #fff; border-color: #7c4dff; }}
    .tab-btn:hover:not(.active) {{ background: #2e1d4d; }}
    .search-bar {{ margin-bottom: 16px; display: flex; gap: 12px; }}
    .search-input {{ flex: 1; background: #160e24; border: 1px solid #4a346e; border-radius: 8px; padding: 10px 16px; color: #fff; font-size: 14px; }}
    .table-container {{ background: #160e24; border: 1px solid #382654; border-radius: 10px; overflow-x: auto; max-height: 70vh; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; text-align: left; }}
    th {{ background: #26163d; color: #e0a96d; padding: 12px 14px; position: sticky; top: 0; z-index: 10; border-bottom: 2px solid #5a3c87; white-space: nowrap; }}
    td {{ padding: 10px 14px; border-bottom: 1px solid #2a1b40; vertical-align: top; max-width: 320px; word-break: break-word; }}
    tr:hover td {{ background: rgba(124, 77, 255, 0.08); }}
    a.link {{ color: #70a1ff; text-decoration: underline; word-break: break-all; }}
    .tag {{ display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 11px; background: rgba(255, 183, 3, 0.15); color: #ffb703; border: 1px solid rgba(255, 183, 3, 0.3); }}
  </style>
</head>
<body>

  <div class="header">
    <div>
      <h1>🏛️ Civora Database Stored Information</h1>
      <p style="color:#a79bc2; font-size:13px; margin-top:4px;">Direct visualization of SQLite records in <code>civora.db</code></p>
    </div>
    <div class="badge">📂 Path: {db_path}</div>
  </div>

  <div class="stats-bar">
    <div class="stat-card"><div>Government Schemes</div><div class="stat-num">{len(schemes)}</div></div>
    <div class="stat-card"><div>Government Exams</div><div class="stat-num">{len(exams)}</div></div>
    <div class="stat-card"><div>Government Jobs</div><div class="stat-num">{len(jobs)}</div></div>
    <div class="stat-card"><div>Total Eligibility Rules</div><div class="stat-num">{len(scheme_rules) + len(exam_rules) + len(job_rules)}</div></div>
    <div class="stat-card"><div>Registered Users</div><div class="stat-num">{len(users)}</div></div>
  </div>

  <div class="tabs">
    <button class="tab-btn active" onclick="switchTab('schemes')">📜 Schemes ({len(schemes)})</button>
    <button class="tab-btn" onclick="switchTab('exams')">📝 Exams ({len(exams)})</button>
    <button class="tab-btn" onclick="switchTab('jobs')">💼 Jobs ({len(jobs)})</button>
    <button class="tab-btn" onclick="switchTab('users')">👤 Users ({len(users)})</button>
  </div>

  <div class="search-bar">
    <input type="text" id="filterInput" class="search-input" placeholder="🔍 Search any scheme name, exam board, job role, department, qualification, or portal..." oninput="filterData()">
  </div>

  <div class="table-container" id="tableContainer">
    <!-- Populated by JavaScript -->
  </div>

  <script>
    const dbData = {data_json};
    let currentTab = 'schemes';

    function switchTab(tab) {{
      currentTab = tab;
      document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
      event.target.classList.add('active');
      renderTable();
    }}

    function filterData() {{
      renderTable();
    }}

    function renderTable() {{
      const query = (document.getElementById('filterInput').value || '').toLowerCase();
      let list = dbData[currentTab] || [];
      
      if (query) {{
        list = list.filter(item => JSON.stringify(item).toLowerCase().includes(query));
      }}

      if (!list.length) {{
        document.getElementById('tableContainer').innerHTML = '<div style="padding:40px; text-align:center; color:#999;">No records found matching query.</div>';
        return;
      }}

      const keys = Object.keys(list[0]);
      let html = '<table><thead><tr>';
      keys.forEach(k => {{ html += `<th>${{k.replace(/_/g, ' ').toUpperCase()}}</th>`; }});
      html += '</tr></thead><tbody>';

      list.forEach(row => {{
        html += '<tr>';
        keys.forEach(k => {{
          let val = row[k];
          if (val === null || val === undefined) val = '<span style="color:#666;">-</span>';
          else if (String(val).startsWith('http')) {{
            val = `<a class="link" href="${{val}}" target="_blank">${{val}} 🔗</a>`;
          }} else if (k === 'status' || k === 'category') {{
            val = `<span class="tag">${{val}}</span>`;
          }}
          html += `<td>${{val}}</td>`;
        }});
        html += '</tr>';
      }});

      html += '</tbody></table>';
      document.getElementById('tableContainer').innerHTML = html;
    }}

    renderTable();
  </script>
</body>
</html>
"""

with open(out_path, 'w', encoding='utf-8') as f:
    f.write(html_content)

print(f"Visual viewer created successfully at: {out_path}")
conn.close()
