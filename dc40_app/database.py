import sqlite3
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import streamlit as st


DB_PATH = Path(__file__).resolve().parent / "instance" / "calendar.db"


def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")

    return conn

def init_db():
    conn = get_db()
    conn.execute("PRAGMA journal_mode = WAL")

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
            alias TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            UNIQUE(poll_id, participant_token),
            FOREIGN KEY (poll_id) REFERENCES polls(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS availability (
            response_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL CHECK (
                status IN ('can', 'mebs')
            ),
            PRIMARY KEY (response_id, date),
            FOREIGN KEY (response_id) REFERENCES responses(id)
                ON DELETE CASCADE
        );
    """)

    conn.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS
    this_poll_name_has_been_taken
    ON polls(lower(trim(title)))
    """)

    response_columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(responses)")
    }

    if "alias" not in response_columns:
        conn.execute(
            """
            ALTER TABLE responses
            ADD COLUMN alias TEXT NOT NULL DEFAULT ''
            """
        )

    conn.commit()
    conn.close()


#TODO: incl. title duplication check with the db. 
def create_poll(title, start_date, end_date): #SEVEN DAYSS MUAHAHHAHAAH
    import uuid
    import secrets

    xianzai = datetime.now(timezone.utc)
    expires_at = xianzai + timedelta(days=2) #no need timezones, i'm just creatign a counter of days. 

    #eh sia la admin security needs secrets and hashes.... for the admin page........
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

    try: 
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

def get_poll_details(poll_id): #actually, do i need this, or can i just use create_poll to commit those to values we shall see. 
    """Query db to get latest poll_id & Admin token-- generate the 2 urls needed. """

    conn = get_db()

    try:
        row = conn.execute(
            """
            SELECT *
            FROM polls
            WHERE id = ?
            """,
            (poll_id,)
        ).fetchone()

        return dict(row) if row else None
    finally:
        conn.close()

def poll_name_exists(title):
    conn = get_db()

    try:
        row = conn.execute(
            """
            SELECT 1
            FROM polls
            WHERE lower(trim(title)) = lower(trim(?))
            LIMIT 1
            """,
            (title,)
        ).fetchone()

        return row is not None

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


def save_response(
    poll_id,
    participant_token,
    alias,
    availability
):
    conn = get_db()

    try:
        now = datetime.now(timezone.utc).isoformat()

        # insert new response, or update old. 
        conn.execute(
            """
            INSERT INTO responses (
                poll_id,
                participant_token,
                alias,
                submitted_at
            )
            VALUES (?, ?, ?, ?)

            ON CONFLICT(poll_id, participant_token)
            DO UPDATE SET
                alias = excluded.alias,
                submitted_at = excluded.submitted_at
            """,
            (
                poll_id,
                participant_token,
                alias,
                now
            )
        )

        # get response ID
        row = conn.execute(
            """
            SELECT id
            FROM responses
            WHERE poll_id = ?
              AND participant_token = ?
            """,
            (poll_id, participant_token)
        ).fetchone()

        response_id = row["id"]

        # delete old avail
        conn.execute(
            """
            DELETE FROM availability
            WHERE response_id = ?
            """,
            (response_id,)
        )

        # insert new avail
        conn.executemany(
            """
            INSERT INTO availability (
                response_id,
                date,
                status
            )
            VALUES (?, ?, ?)
            """,
            [
                (response_id, date_string, status)
                for date_string, status in availability.items()
                if status in ("available", "undecided")
            ]
        )

        conn.commit()

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()

def get_response(poll_id, user_token):
    conn = get_db()
    try:
        response = conn.execute(
            """
            SELECT id, alias
            FROM responses
            WHERE poll_id = ? AND user_token = ?
            """,
            (poll_id, user_token)
        ).fetchone()

        if response is None:
            return None, {}

        availability_rows = conn.execute(
            """
            SELECT date, status
            FROM availability
            WHERE response_id = ?
            """,
            (response["id"],)
        ).fetchall()

        availability = {
            row["date"]: row["status"]
            for row in availability_rows
        }

        return dict(response), availability
    finally:
        conn.close()


# ================= Review again ====================
def update_date_status(poll_id, date_string, selected_status):
    state_key = f"availability_{poll_id}"

    # get cal selections
    selections = st.session_state.get(state_key, {}).copy()

    # TEST: does this really get rid of it when you click again?
    if selections.get(date_string) == selected_status:
        selections.pop(date_string, None)
    else:
        selections[date_string] = selected_status

    st.session_state[state_key] = selections


def get_admin_availability(
    poll_id,
    start_date,
    end_date
):
    conn = get_db()

    try:
        rows = conn.execute(
            """
            SELECT
                r.alias,
                a.date,
                a.status
            FROM responses r
            LEFT JOIN availability a
                ON r.id = a.response_id
            WHERE r.poll_id = ?
            ORDER BY r.alias
            """,
            (poll_id,)
        ).fetchall()

        # dict of user avail
        participants = {}

        for row in rows:
            alias = row["alias"]

            if alias not in participants:
                participants[alias] = {}

            if row["date"] is not None:
                participants[alias][row["date"]] = row["status"]

        total_participants = len(participants)

        results = {}

        current_date = start_date

        while current_date <= end_date:

            date_string = current_date.isoformat()

            can = []
            mebs = []
            cannot = []

            for alias, responses in participants.items():

                status = responses.get(date_string)

                if status == "can":
                    can.append(alias)

                elif status == "mebs":
                    mebs.append(alias)

                else:
                    # fill all unfilled with unavail. 
                    cannot.append(alias)

            results[date_string] = {
                "can": can,
                "mebs": mebs,
                "cannot": cannot,
                "can_count": len(can),
                "mebs_count": len(mebs),
                "cannot_count": len(cannot),
                "total": total_participants
            }

            current_date += timedelta(days=1)

        return results

    finally:
        conn.close()


def get_poll_for_admin(poll_id):
    conn = get_db()

    try:
        row = conn.execute(
            """
            SELECT *
            FROM polls
            WHERE id = ?
            """,
            (poll_id,)
        ).fetchone()

        return dict(row) if row else None

    finally:
        conn.close()
