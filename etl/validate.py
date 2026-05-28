"""
validate.py
-----------
Pure validation functions for registration and attendance datasets.

DESIGN PRINCIPLE:
  - Validation functions ONLY validate. They never read JSON or fetch config.
  - All prerequisite data (departments, events, years, etc.) must be fetched
    externally (via config_loader.py) and PASSED IN as arguments.
  - This keeps each function single-responsibility and testable in isolation.
"""

import re
import pandas as pd
from datetime import datetime


# ---------------------------------------------------------------------------
# Individual field validators
# ---------------------------------------------------------------------------

def validate_registration_id(reg_id, existing_ids: set) -> tuple[bool, str]:
    """
    Validates a single registration ID.

    Args:
        reg_id: The registration ID value to validate.
        existing_ids (set): Set of already-seen IDs (to detect duplicates).

    Returns:
        tuple[bool, str]: (is_valid, reason_if_invalid)
    """
    if pd.isna(reg_id) or str(reg_id).strip() == "":
        return False, "Registration ID is null or empty"
    if reg_id in existing_ids:
        return False, f"Duplicate registration_id: {reg_id}"
    return True, ""


def validate_email(email) -> tuple[bool, str, str]:
    """
    Validates and normalizes an email address.
    - Converts to lowercase
    - Strips surrounding spaces
    - Checks against standard email regex

    Args:
        email: The raw email value.

    Returns:
        tuple[bool, str, str]: (is_valid, cleaned_email, reason_if_invalid)
    """
    if pd.isna(email) or str(email).strip() == "":
        return False, "", "Email is null or empty"

    cleaned = str(email).strip().lower()
    pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, cleaned):
        return False, cleaned, f"Invalid email format: {cleaned}"

    return True, cleaned, ""


def validate_department(department, available_departments: list[str]) -> tuple[bool, str]:
    """
    Validates a department name against the allowed list.

    Args:
        department: The raw department value.
        available_departments (list[str]): Fetched from config_loader.get_all_departments().

    Returns:
        tuple[bool, str]: (is_valid, reason_if_invalid)
    """
    if pd.isna(department) or str(department).strip() == "":
        return False, "Department is null or empty"
    if str(department).strip().upper() not in [d.upper() for d in available_departments]:
        return False, f"Invalid department: {department}"
    return True, ""


def validate_year(year, allowed_years: list[int]) -> tuple[bool, str]:
    """
    Validates an academic year against the allowed list.

    Args:
        year: The raw year value.
        allowed_years (list[int]): Fetched from config_loader.get_all_years().

    Returns:
        tuple[bool, str]: (is_valid, reason_if_invalid)
    """
    if pd.isna(year):
        return False, "Year is null"
    try:
        year_int = int(year)
    except (ValueError, TypeError):
        return False, f"Year is not a valid integer: {year}"
    if year_int not in allowed_years:
        return False, f"Year {year_int} not in allowed years {allowed_years}"
    return True, ""


def validate_event_name(event_name, available_events: list[str]) -> tuple[bool, str, str]:
    """
    Validates an event name against the allowed list (case-insensitive).
    Returns the standardized (canonical) event name on success.

    Args:
        event_name: The raw event name value.
        available_events (list[str]): Fetched from config_loader.get_all_events().

    Returns:
        tuple[bool, str, str]: (is_valid, standardized_name, reason_if_invalid)
    """
    if pd.isna(event_name) or str(event_name).strip() == "":
        return False, "", "Event name is null or empty"

    raw = str(event_name).strip()
    # Case-insensitive match → return canonical casing from config
    for canonical in available_events:
        if raw.lower() == canonical.lower():
            return True, canonical, ""

    return False, raw, f"Unknown event name: {raw}"


def validate_date(date_str) -> tuple[bool, str]:
    """
    Validates a registration date string.
    Accepts formats: YYYY-MM-DD, DD-MM-YYYY, DD/MM/YYYY, YYYY/MM/DD

    Args:
        date_str: The raw date value.

    Returns:
        tuple[bool, str]: (is_valid, reason_if_invalid)
    """
    if pd.isna(date_str) or str(date_str).strip() == "":
        return False, "Date is null or empty"

    formats = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%m/%d/%Y"]
    raw = str(date_str).strip()
    for fmt in formats:
        try:
            datetime.strptime(raw, fmt)
            return True, ""
        except ValueError:
            continue

    return False, f"Unrecognised date format: {raw}"


def validate_checkin_time(time_str) -> tuple[bool, str]:
    """
    Validates a check-in datetime string.
    Accepts formats: YYYY-MM-DD HH:MM:SS, DD-MM-YYYY HH:MM, etc.

    Args:
        time_str: The raw check-in time value.

    Returns:
        tuple[bool, str]: (is_valid, reason_if_invalid)
    """
    if pd.isna(time_str) or str(time_str).strip() == "":
        return False, "Check-in time is null or empty"

    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%d-%m-%Y %H:%M:%S",
        "%d-%m-%Y %H:%M",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
    ]
    raw = str(time_str).strip()
    for fmt in formats:
        try:
            datetime.strptime(raw, fmt)
            return True, ""
        except ValueError:
            continue

    return False, f"Unrecognised datetime format: {raw}"


def validate_attendance_status(status) -> tuple[bool, str, str]:
    """
    Validates and normalizes attendance status.
    Mapping:
        present / yes / 1 / true  → "Present"
        absent  / no  / 0 / false → "Absent"

    Args:
        status: The raw attendance status value.

    Returns:
        tuple[bool, str, str]: (is_valid, normalized_status, reason_if_invalid)
    """
    if pd.isna(status) or str(status).strip() == "":
        return False, "", "Attendance status is null or empty"

    raw = str(status).strip().lower()
    present_values = {"present", "yes", "1", "true", "p"}
    absent_values = {"absent", "no", "0", "false", "a"}

    if raw in present_values:
        return True, "Present", ""
    if raw in absent_values:
        return True, "Absent", ""

    return False, raw, f"Unknown attendance status: {status}"


# ---------------------------------------------------------------------------
# Orchestrated row-level validation for full DataFrames
# ---------------------------------------------------------------------------

def run_registration_validation(
    df: pd.DataFrame,
    departments: list[str],
    events: list[str],
    years: list[int],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Runs all validation rules on the registration DataFrame.

    Args:
        df (pd.DataFrame): Raw registration data.
        departments (list[str]): From config_loader.get_all_departments().
        events (list[str]): From config_loader.get_all_events().
        years (list[int]): From config_loader.get_all_years().

    Returns:
        tuple[pd.DataFrame, pd.DataFrame]: (cleaned_df, rejected_df)
            - cleaned_df: rows that passed all validations (with normalized values)
            - rejected_df: rows that failed, with an added 'rejection_reason' column
    """
    cleaned_rows = []
    rejected_rows = []
    seen_ids = set()

    required_cols = {"registration_id", "email_id", "department", "year", "event_name", "registration_date"}
    missing_cols = required_cols - set(df.columns.str.strip().str.lower())
    if missing_cols:
        raise ValueError(f"Registration dataset is missing required columns: {missing_cols}")

    # Normalize column names
    df.columns = df.columns.str.strip().str.lower()

    for _, row in df.iterrows():
        row = row.copy()
        reasons = []

        # --- registration_id ---
        valid, reason = validate_registration_id(row.get("registration_id"), seen_ids)
        if not valid:
            reasons.append(reason)
        else:
            seen_ids.add(row["registration_id"])

        # --- email_id ---
        valid, cleaned_email, reason = validate_email(row.get("email_id"))
        if not valid:
            reasons.append(reason)
        else:
            row["email_id"] = cleaned_email

        # --- department ---
        valid, reason = validate_department(row.get("department"), departments)
        if not valid:
            reasons.append(reason)

        # --- year ---
        valid, reason = validate_year(row.get("year"), years)
        if not valid:
            reasons.append(reason)

        # --- event_name ---
        valid, standardized_event, reason = validate_event_name(row.get("event_name"), events)
        if not valid:
            reasons.append(reason)
        else:
            row["event_name"] = standardized_event

        # --- registration_date ---
        valid, reason = validate_date(row.get("registration_date"))
        if not valid:
            reasons.append(reason)

        if reasons:
            row["rejection_reason"] = "; ".join(reasons)
            rejected_rows.append(row)
        else:
            cleaned_rows.append(row)

    cleaned_df = pd.DataFrame(cleaned_rows).reset_index(drop=True) if cleaned_rows else pd.DataFrame(columns=df.columns)
    rejected_df = pd.DataFrame(rejected_rows).reset_index(drop=True) if rejected_rows else pd.DataFrame()

    return cleaned_df, rejected_df


def run_attendance_validation(
    df: pd.DataFrame,
    events: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Runs all validation rules on the attendance DataFrame.

    Args:
        df (pd.DataFrame): Raw attendance data.
        events (list[str]): From config_loader.get_all_events().

    Returns:
        tuple[pd.DataFrame, pd.DataFrame]: (cleaned_df, rejected_df)
    """
    cleaned_rows = []
    rejected_rows = []

    required_cols = {"email_id", "event_name", "checkin_time", "attendance_status"}
    missing_cols = required_cols - set(df.columns.str.strip().str.lower())
    if missing_cols:
        raise ValueError(f"Attendance dataset is missing required columns: {missing_cols}")

    df.columns = df.columns.str.strip().str.lower()

    for _, row in df.iterrows():
        row = row.copy()
        reasons = []

        # --- email_id ---
        valid, cleaned_email, reason = validate_email(row.get("email_id"))
        if not valid:
            reasons.append(reason)
        else:
            row["email_id"] = cleaned_email

        # --- event_name ---
        valid, standardized_event, reason = validate_event_name(row.get("event_name"), events)
        if not valid:
            reasons.append(reason)
        else:
            row["event_name"] = standardized_event

        # --- checkin_time ---
        valid, reason = validate_checkin_time(row.get("checkin_time"))
        if not valid:
            reasons.append(reason)

        # --- attendance_status ---
        valid, normalized_status, reason = validate_attendance_status(row.get("attendance_status"))
        if not valid:
            reasons.append(reason)
        else:
            row["attendance_status"] = normalized_status

        if reasons:
            row["rejection_reason"] = "; ".join(reasons)
            rejected_rows.append(row)
        else:
            cleaned_rows.append(row)

    cleaned_df = pd.DataFrame(cleaned_rows).reset_index(drop=True) if cleaned_rows else pd.DataFrame(columns=df.columns)
    rejected_df = pd.DataFrame(rejected_rows).reset_index(drop=True) if rejected_rows else pd.DataFrame()

    return cleaned_df, rejected_df
