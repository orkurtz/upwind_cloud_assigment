import json
import os
import psycopg2


def get_connection():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        dbname=os.environ.get("DB_NAME", "phishing"),
        user=os.environ.get("DB_USER", "phishing_app"),
        password=os.environ["DB_PASSWORD"],
        connect_timeout=5,
        options="-c timezone=UTC",
    )


def create_table():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMPTZ DEFAULT now(),
            filename TEXT,
            score INTEGER,
            verdict TEXT,
            findings JSON
        )
    """)
    conn.commit()
    conn.close()


def save_scan(filename, result):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO scans (filename, score, verdict, findings)
           VALUES (%s, %s, %s, %s) RETURNING id""",
        (filename, result["score"], result["verdict"], json.dumps(result["findings"])),
    )
    scan_id = cur.fetchone()[0]
    conn.commit()
    conn.close()
    return scan_id


def get_scan(scan_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT score, verdict, findings FROM scans WHERE id = %s", (scan_id,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return {"score": row[0], "verdict": row[1], "findings": row[2]}


def get_scans():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, created_at, filename, score, verdict
        FROM scans
        ORDER BY created_at DESC
        LIMIT 20
    """)
    scans = cur.fetchall()
    conn.close()
    return scans
