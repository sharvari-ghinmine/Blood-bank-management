import sqlite3

conn = sqlite3.connect("bloodbank_full.db")
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE users ADD COLUMN name TEXT")
    print("Column 'name' added successfully!")
except Exception as e:
    print("Error:", e)

conn.commit()
conn.close()
