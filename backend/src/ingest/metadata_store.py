import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path("data/db/metadata.sqlite3")

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    source TEXT NOT NULL,
    url TEXT,
    file_path TEXT NOT NULL UNIQUE,
    tags TEXT,
    vuln_type TEXT,
    severity TEXT,
    content_type TEXT,
    technology TEXT,
    cwe_id TEXT,
    date_added TEXT

    )
    """)
    conn.commit()
    conn.close()


def add_resource(title, source, url, file_path, tags, 
                  vuln_type, severity, content_type="reference",
                  technology="general", cwe_id="", date_added=""):

    conn = sqlite3.connect(DB_PATH)
    existing = conn.execute("SELECT 1 FROM resources where file_path = ?", (file_path,)).fetchone()

    if existing:
        print(f"Record for the filepath {file_path} already exists. Skipping insertion.")

    else:
        conn.execute(
            """ INSERT INTO resources (title, source, url, file_path, tags, 
                    vuln_type, severity, content_type, technology, cwe_id, date_added)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (title, source, url, file_path, tags, 
                    vuln_type, severity, content_type, technology, cwe_id, datetime.now()))
        conn.commit()
        conn.close()
        
