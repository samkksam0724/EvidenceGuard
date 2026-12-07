import sqlite3

conn = sqlite3.connect("evidenceguard.db")
tables = conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
).fetchall()

for (name,) in tables:
    print(f"\n=== {name} ===")
    cols = [c[1] for c in conn.execute(f"PRAGMA table_info({name})")]
    print("Columns:", cols)
    for row in conn.execute(f"SELECT * FROM {name} LIMIT 5"):
        print(row)