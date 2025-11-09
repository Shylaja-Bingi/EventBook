import sqlite3

DB_NAME = "database.db"

conn = sqlite3.connect(DB_NAME)
cur = conn.cursor()

# Delete all users
cur.execute("DELETE FROM users")

# Reset auto-increment ID
cur.execute("DELETE FROM sqlite_sequence WHERE name='users'")

conn.commit()
conn.close()

print("All users removed. You can start fresh!")
