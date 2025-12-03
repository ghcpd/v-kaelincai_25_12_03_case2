import sqlite3
import uuid
import json
from typing import Optional, List, Dict, Any

DB_PATH = ':memory:'  # In-memory for tests; change to file for persistence


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn=None):
    c = conn or get_conn()
    with c:
        c.execute('''
            CREATE TABLE IF NOT EXISTS appointments (
                appointment_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                start_time TEXT,
                end_time TEXT,
                status TEXT,
                metadata TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS outbox (
                outbox_id TEXT PRIMARY KEY,
                appointment_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT,
                tries INTEGER DEFAULT 0,
                status TEXT DEFAULT 'PENDING'
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS idempotency_keys (
                key TEXT PRIMARY KEY,
                appointment_id TEXT
            )
        ''')
    return c


def create_appointment(conn, user_id: str, start_time: str, end_time: str, idempotency_key: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None):
    # Idempotency handling
    if idempotency_key:
        row = conn.execute('SELECT appointment_id FROM idempotency_keys WHERE key = ?', (idempotency_key,)).fetchone()
        if row:
            # Return existing
            existing = get_appointment(conn, row['appointment_id'])
            return existing

    appointment_id = str(uuid.uuid4())
    metadata_str = json.dumps(metadata or {})
    with conn:
        conn.execute('INSERT INTO appointments(appointment_id, user_id, start_time, end_time, status, metadata) VALUES (?,?,?,?,?,?)',
                     (appointment_id, user_id, start_time, end_time, 'INIT', metadata_str))

        if idempotency_key:
            conn.execute('INSERT INTO idempotency_keys(key, appointment_id) VALUES (?, ?)', (idempotency_key, appointment_id))

        # Write outbox event
        payload = {'appointment_id': appointment_id, 'user_id': user_id, 'start_time': start_time, 'end_time': end_time}
        outbox_id = str(uuid.uuid4())
        conn.execute('INSERT INTO outbox(outbox_id, appointment_id, event_type, payload, tries, status) VALUES (?,?,?,?,?,?)',
                     (outbox_id, appointment_id, 'APPOINTMENT.CREATED.v1', json.dumps(payload), 0, 'PENDING'))

    return get_appointment(conn, appointment_id)


def get_appointment(conn, appointment_id: str):
    row = conn.execute('SELECT * FROM appointments WHERE appointment_id = ?', (appointment_id,)).fetchone()
    if not row:
        return None
    return dict(row)


def set_appointment_status(conn, appointment_id: str, status: str):
    with conn:
        conn.execute('UPDATE appointments SET status = ? WHERE appointment_id = ?', (status, appointment_id))


def add_outbox(conn, appointment_id: str, event_type: str, payload: Dict[str, Any]):
    outbox_id = str(uuid.uuid4())
    with conn:
        conn.execute('INSERT INTO outbox(outbox_id, appointment_id, event_type, payload, tries, status) VALUES (?,?,?,?,?,?)',
                     (outbox_id, appointment_id, event_type, json.dumps(payload), 0, 'PENDING'))
    return outbox_id


def fetch_pending_outbox(conn, limit=10) -> List[Dict[str, Any]]:
    rows = conn.execute("SELECT * FROM outbox WHERE status = 'PENDING' ORDER BY rowid LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def mark_outbox_sent(conn, outbox_id: str):
    with conn:
        conn.execute("UPDATE outbox SET status = 'SENT' WHERE outbox_id = ?", (outbox_id,))


def mark_outbox_failed(conn, outbox_id: str):
    with conn:
        conn.execute("UPDATE outbox SET status = 'FAILED' WHERE outbox_id = ?", (outbox_id,))


def increment_outbox_tries(conn, outbox_id: str):
    with conn:
        conn.execute("UPDATE outbox SET tries = tries + 1 WHERE outbox_id = ?", (outbox_id,))


def reset_outbox_for_retry(conn, outbox_id: str):
    with conn:
        conn.execute("UPDATE outbox SET status = 'PENDING', tries = 0 WHERE outbox_id = ?", (outbox_id,))
