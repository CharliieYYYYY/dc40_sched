import sqlite3
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import hmac


DB_PATH = Path(__file__).resolve().parent / "instance" / "calendar.db"


# TODO: CREATE POLL NAME DUPLICATION CHECK FUNCTION

def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")

    return conn

# ====== concider if these are required =========

def get_poll_details(poll_id): #actually, do i need this, or can i just use create_poll to commit those to values 
    """Query db to get latest poll_id & Admin token-- generate the 2 urls needed. """

    conn = get_db()

    try:
        row = conn.executescript(""" 
            SELECT id, admin_token
            FROM polls 
            WHERE id = ?
            """, 
            (poll_id,)
        ).fetchone()

        return dict(row) if row else None
    finally:
        conn.close()

def verify_admin_token(poll, supplied_token):
    """Check whether a supplied token belongs to the organizer."""

    if not poll or not supplied_token:
        return False

    supplied_hash = hashlib.sha256(
        supplied_token.encode()
    ).hexdigest()

    return hmac.compare_digest(
        poll["admin_token"],
        supplied_hash
    )

# ====== end =========


def init_db():
    conn = get_db()

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS polls (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            admin_token TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            closed INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id TEXT NOT NULL,
            participant_token TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            UNIQUE(poll_id, participant_token),
            FOREIGN KEY (poll_id) REFERENCES polls(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS availability (
            response_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL CHECK (
                status IN ('available', 'unavailable', 'undecided')
            ),
            PRIMARY KEY (response_id, date),
            FOREIGN KEY (response_id) REFERENCES responses(id)
                ON DELETE CASCADE
        );
    """)

    conn.commit()
    conn.close()


def create_poll(title, start_date, end_date): #SEVEN DAYSS MUAHAHHAHAAH
    import uuid
    import secrets

    xianzai = datetime.now(timezone.utc)
    expires_at = xianzai + timedelta(days=2) #no need timezones, i'm just creatign a counter of days. 

    #eh sia la admin security needs secrets and hashes. wait do we? its just amongst friends and idt anyone can hack.but... hack what. to see when we busy meh?
    #add first and it'll make sense. 
    #do we need a uuid or simple counter will do?
    #What if i do a counter fro the amt of hrs of sleep i have 
    #don't need a database to store /that/.
    #wtf why am i talking to myself. TYPING TO MYSELF?! stfu and do work
    #yes boss
    #I bet this is how MPD or whatever you call it begins. 
    
    poll_id = uuid.uuid4().hex

    admin_token = secrets.token_urlsafe(32)
    admin_token_hash = hashlib.sha256( #if sha256 not enough and collides i will eat my sweat soaked cap. i love small ucs. 
        admin_token.encode()
    ).hexdigest()

    conn = get_db()

    try: #still no understand the ??????. need more of them. but why do we parameterise when we already have the params right there? hello??????????
        conn.execute(
            """
            INSERT INTO polls (
                id,
                title,
                start_date,
                end_date,
                admin_token,
                created_at,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?) 
            """,
            (
                poll_id,
                title,
                start_date.isoformat(),
                end_date.isoformat(),
                admin_token_hash,
                xianzai.isoformat(),
                expires_at.isoformat()
            )
        )

        conn.commit()

    except Exception:
        conn.rollback() #failed input handling i am so smart try excepts are amazing. for loops even better
        raise

    finally:
        conn.close()

    return poll_id, admin_token


def get_recent_polls(limit=2):
    conn = get_db()

    try:
        rows = conn.execute(
            """
            SELECT id, title, start_date, end_date, created_at
            FROM polls
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()
