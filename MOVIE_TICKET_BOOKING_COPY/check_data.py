import sqlite3

conn = sqlite3.connect("ticket_booking.db")
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(shows)")

columns = cursor.fetchall()

print("SHOW TABLE STRUCTURE:")

for column in columns:
    print(column)

conn.close()