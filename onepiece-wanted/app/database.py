import sqlite3
from pathlib import Path

DB_PATH = Path("/data/one_piece_wanted.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS generations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id TEXT,
            name TEXT,
            bounty_amount INTEGER,
            epithet TEXT,
            crime_motive TEXT,
            face_image_path TEXT,
            poster_path TEXT,
            status TEXT DEFAULT 'pending'
        )
    """)
    conn.commit()
    conn.close()

def save_generation(telegram_id: str, name: str, bounty: int, epithet: str,
                     crime_motive: str, face_img: str, poster_img: str, status: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO generations (telegram_id, name, bounty_amount, epithet, crime_motive, face_image_path, poster_path, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (telegram_id, name, bounty, epithet, crime_motive, face_img, poster_img, status),
    )
    conn.commit()
    conn.close()
def get_history():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM generations ORDER BY id DESC LIMIT 50")
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]

