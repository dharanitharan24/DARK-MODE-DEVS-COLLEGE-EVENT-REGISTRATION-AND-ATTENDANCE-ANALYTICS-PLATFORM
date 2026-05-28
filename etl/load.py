# load.py
# Handles all database operations — creating tables and loading cleaned data into SQLite.

import os
import sqlite3
import pandas as pd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(PROJECT_ROOT, "database")
DB_PATH = os.path.join(DB_DIR, "college_events.db")

os.makedirs(DB_DIR, exist_ok=True)


def get_connection():
    # Opens and returns a connection to the SQLite database
    return sqlite3.connect(DB_PATH)


def init_db():
    # Creates all four tables if they don't already exist
    conn = get_connection()
    conn.cursor().executescript("""
        CREATE TABLE IF NOT EXISTS registrations (
            registration_id TEXT PRIMARY KEY,
            email_id TEXT,
            department TEXT,
            year INTEGER,
            event_name TEXT,
            registration_date TEXT
        );

        CREATE TABLE IF NOT EXISTS attendance (
            email_id TEXT,
            event_name TEXT,
            checkin_time TEXT,
            attendance_status TEXT
        );

        CREATE TABLE IF NOT EXISTS event_summary (
            event_name TEXT,
            total_registered INTEGER,
            total_present INTEGER,
            attendance_percentage REAL
        );

        CREATE TABLE IF NOT EXISTS anomalies (
            email_id TEXT,
            issue_type TEXT,
            description TEXT
        );
    """)
    conn.commit()
    conn.close()


def _clear_table(table_name):
    # Deletes all rows from a table so fresh data can be inserted
    conn = get_connection()
    conn.execute(f"DELETE FROM {table_name}")
    conn.commit()
    conn.close()


def load_registrations(df):
    # Clears the registrations table and inserts the cleaned data
    if df.empty:
        return
    _clear_table("registrations")
    conn = get_connection()
    cols = ["registration_id", "email_id", "department", "year", "event_name", "registration_date"]
    df[[c for c in cols if c in df.columns]].to_sql("registrations", conn, if_exists="append", index=False)
    conn.close()


def load_attendance(df):
    # Clears the attendance table and inserts the cleaned data
    if df.empty:
        return
    _clear_table("attendance")
    conn = get_connection()
    cols = ["email_id", "event_name", "checkin_time", "attendance_status"]
    df[[c for c in cols if c in df.columns]].to_sql("attendance", conn, if_exists="append", index=False)
    conn.close()


def load_event_summary(df):
    # Clears the event_summary table and inserts the new summary data
    if df.empty:
        return
    _clear_table("event_summary")
    conn = get_connection()
    cols = ["event_name", "total_registered", "total_present", "attendance_percentage"]
    df[[c for c in cols if c in df.columns]].to_sql("event_summary", conn, if_exists="append", index=False)
    conn.close()


def load_anomalies(df):
    # Clears the anomalies table and inserts the flagged records
    if df.empty:
        return
    _clear_table("anomalies")
    conn = get_connection()
    cols = ["email_id", "issue_type", "description"]
    df[[c for c in cols if c in df.columns]].to_sql("anomalies", conn, if_exists="append", index=False)
    conn.close()
