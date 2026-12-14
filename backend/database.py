import os
import sqlite3
from datetime import datetime

# Absolute path, so it works even after os.chdir() in app.py
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scamtrace.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        url TEXT NOT NULL,
        final_score INTEGER NOT NULL,
        final_level TEXT NOT NULL,
        result_json TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id)
    );
    CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        victim_name TEXT NOT NULL,
        website_url TEXT NOT NULL,
        seller_contact TEXT,
        amount REAL NOT NULL,
        payment_date TEXT,
        payment_app TEXT,
        utr TEXT,
        description TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Draft',
        portal_ref TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id)
    );
    CREATE TABLE IF NOT EXISTS identifier_reports (
        hash TEXT PRIMARY KEY,
        kind TEXT NOT NULL,
        report_count INTEGER NOT NULL DEFAULT 0,
        first_seen TEXT NOT NULL,
        last_seen TEXT NOT NULL
    );
    """)
    conn.commit()
    conn.close()


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
