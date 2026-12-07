
import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone


# Database file location
DATABASE_PATH = (
    Path(__file__).resolve().parent.parent
    / "database"
    / "smart_home.db"
)


def get_connection():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DATABASE_PATH)


def init_db():

    connection = get_connection()
    cursor = connection.cursor()

    # Store device states
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS device_states (
            device_id TEXT PRIMARY KEY,
            state TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # Store commands
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT NOT NULL,
            command TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)

    # Store events
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()

    print("SQLite database initialized successfully!")


def save_state(device_id, state):

    timestamp = datetime.now(timezone.utc).isoformat()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO device_states (device_id, state, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(device_id)
        DO UPDATE SET
            state = excluded.state,
            updated_at = excluded.updated_at
    """, (device_id, json.dumps(state), timestamp))

    connection.commit()
    connection.close()


def save_command(device_id, command):

    timestamp = datetime.now(timezone.utc).isoformat()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO commands (device_id, command, timestamp)
        VALUES (?, ?, ?)
    """, (device_id, command, timestamp))

    connection.commit()
    connection.close()


def save_event(message):

    timestamp = datetime.now(timezone.utc).isoformat()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO events (message, timestamp)
        VALUES (?, ?)
    """, (message, timestamp))

    connection.commit()
    connection.close()
