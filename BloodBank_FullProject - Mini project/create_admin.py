import sqlite3
from werkzeug.security import generate_password_hash

# Connect to your existing DB
conn = sqlite3.connect("bloodbank_full.db")
cur = conn.cursor()

email = "admin@example.com"
password = "admin123"

hashed = generate_password_hash(password)

cur.execute("INSERT INTO users (email, password) VALUES (?, ?)", (email, hashed))
conn.commit()

print("Admin user created with hashed password!")
