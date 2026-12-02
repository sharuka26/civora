import db
import server

with db.get_connection() as conn:
    rows = conn.execute("SELECT message_id, message_content FROM chat_messages WHERE sender = 'assistant'").fetchall()
    for r in rows:
        cleaned = server.format_chat_text(r['message_content'])
        conn.execute("UPDATE chat_messages SET message_content = ? WHERE message_id = ?", (cleaned, r['message_id']))
    conn.commit()
    print(f"Cleaned {len(rows)} assistant chat messages in database.")
