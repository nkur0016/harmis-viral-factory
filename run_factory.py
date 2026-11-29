import os
import sqlite3
from dotenv import load_dotenv

# 1. Load Local Environment Variables
load_dotenv(dotenv_path="./.env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
YT_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID")
IG_USER = os.getenv("INSTAGRAM_USERNAME")

print(f"[*] Environment Loaded Successfully.")
print(f"[*] Target Instagram Account: {IG_USER}")

# 2. Initialize SQLite Tracking Database
def init_db():
    conn = sqlite3.connect("production_log.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            platform TEXT,
            status TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    print("[*] SQLite Database 'production_log.db' Initialized.")

if __name__ == "__main__":
    init_db()
    print("[*] Hermes Autonomous Pipeline Ready. Awaiting trigger...")