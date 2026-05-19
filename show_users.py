# show_users.py
import sqlite3
import os
DB = os.path.join(os.path.dirname(__file__), "symptocare.db")

conn = sqlite3.connect(DB)
cur = conn.cursor()
cur.execute("SELECT id, email, password FROM users")
rows = cur.fetchall()
if not rows:
    print("No users found in database.")
else:
    print("Users in DB:")
    for r in rows:
        print(f" id={r[0]}  email={r[1]}  password_hash={r[2][:40]}...")  # truncated hash
conn.close()
