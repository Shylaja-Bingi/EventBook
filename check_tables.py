import sqlite3

conn = sqlite3.connect("database.db")   # <-- if your file is different name, change
cur = conn.cursor()

cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
print(cur.fetchall())

conn.close()
