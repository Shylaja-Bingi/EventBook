import sqlite3

conn = sqlite3.connect("database.db")
cur = conn.cursor()

cur.execute("UPDATE events SET status='Approved' WHERE status <> 'Approved'")

conn.commit()
conn.close()

print("done ✅")

