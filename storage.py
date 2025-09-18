import sqlite3, time
DB = "state.db"
conn = sqlite3.connect(DB, check_same_thread=False)
conn.execute("""CREATE TABLE IF NOT EXISTS seen(
    url TEXT PRIMARY KEY,
    posted_at INTEGER
)""")
conn.commit()

def is_seen(url: str) -> bool:
    return conn.execute("SELECT 1 FROM seen WHERE url=?", (url,)).fetchone() is not None

def mark_seen(url: str):
    conn.execute("INSERT OR IGNORE INTO seen(url, posted_at) VALUES(?,?)", (url, int(time.time())))
    conn.commit()
