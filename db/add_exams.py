"""Migration: add exams table(s) to the database."""
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'career_path.db')

MIGRATION_SQL = """
CREATE TABLE IF NOT EXISTS exams (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL
);
"""

conn = sqlite3.connect(DB_PATH)
conn.executescript(MIGRATION_SQL)
conn.commit()
conn.close()
print(f'Migration complete: exams tables created in {DB_PATH}.')
