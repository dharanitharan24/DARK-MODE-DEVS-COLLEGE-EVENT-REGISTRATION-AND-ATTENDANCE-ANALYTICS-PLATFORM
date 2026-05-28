"""
transform.py - Data transformation and business validation logic.
"""

import os
import pandas as pd

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEANED_DIR = os.path.join(_PROJECT_ROOT, "data", "cleaned")
REJECTED_DIR = os.path.join(_PROJECT_ROOT, "data", "rejected")

os.makedirs(CLEANED_DIR, exist_ok=True)
os.makedirs(REJECTED_DIR, exist_ok=True)


def remove_duplicates(df: pd.DataFrame, subset: list) -> pd.DataFrame:
    """Removes duplicate rows based on a subset of columns. Keeps first occurrence."""
    before = len(df)
    df_deduped = df.drop_duplicates(subset=subset, keep="first").reset_index(drop=True)
    after = len(df_deduped)
    if before != after:
        print(f"[transform] Removed {before - after} duplicate(s) on columns {subset}.")
    return df_deduped


def standardize_event_names(df: pd.DataFrame, events: list) -> pd.DataFrame:
    """Case-insensitive match of event_name against canonical list; replaces with canonical name."""
    if "event_name" not in df.columns:
        return df
    event_map = {e.lower(): e for e in events}
    df = df.copy()
    df["event_name"] = df["event_name"].apply(
        lambda x: event_map.get(str(x).strip().lower(), x) if pd.notna(x) else x
    )
    return df


def match_attendance_with_registration(reg_df: pd.DataFrame, att_df: pd.DataFrame) -> pd.DataFrame:
    """Inner join attendance + registration on (email_id, event_name). Returns matched records."""
    if reg_df.empty or att_df.empty:
        return pd.DataFrame()
    merged = pd.merge(
        att_df,
        reg_df[["registration_id", "email_id", "event_name", "department", "year"]],
        on=["email_id", "event_name"],
        how="inner",
    )
    return merged


def flag_unregistered_attendance(reg_df: pd.DataFrame, att_df: pd.DataFrame) -> pd.DataFrame:
    """Returns attendance records with no matching registration (anomalies)."""
    if att_df.empty:
        return pd.DataFrame(columns=["email_id", "issue_type", "description"])
    if reg_df.empty:
        anomalies = att_df.copy()
        anomalies["issue_type"] = "Unregistered Attendance"
        anomalies["description"] = "No registration found for this email/event combination"
        return anomalies[["email_id", "issue_type", "description"]]

    merged = pd.merge(
        att_df,
        reg_df[["email_id", "event_name"]],
        on=["email_id", "event_name"],
        how="left",
        indicator=True,
    )
    unregistered = merged[merged["_merge"] == "left_only"].copy()
    unregistered.drop(columns=["_merge"], inplace=True)
    unregistered["issue_type"] = "Unregistered Attendance"
    unregistered["description"] = (
        "Attended '" + unregistered["event_name"].astype(str) + "' without a registration"
    )
    return unregistered[["email_id", "issue_type", "description"]].reset_index(drop=True)


def calculate_event_summary(reg_df: pd.DataFrame, att_df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates per-event totals and attendance percentage.
    Formula: Attendance % = (Total Present / Total Registered) × 100
    """
    if reg_df.empty:
        return pd.DataFrame(
            columns=["event_name", "total_registered", "total_present", "attendance_percentage"]
        )

    reg_counts = (
        reg_df.groupby("event_name", as_index=False)
        .size()
        .rename(columns={"size": "total_registered"})
    )

    if not att_df.empty and "attendance_status" in att_df.columns:
        present_df = att_df[att_df["attendance_status"] == "Present"]
        att_counts = (
            present_df.groupby("event_name", as_index=False)
            .size()
            .rename(columns={"size": "total_present"})
        )
    else:
        att_counts = pd.DataFrame(columns=["event_name", "total_present"])

    summary = pd.merge(reg_counts, att_counts, on="event_name", how="left")
    summary["total_present"] = summary["total_present"].fillna(0).astype(int)
    summary["attendance_percentage"] = (
        (summary["total_present"] / summary["total_registered"]) * 100
    ).round(2)
    return summary.reset_index(drop=True)


def save_cleaned(df: pd.DataFrame, name: str) -> str:
    """Saves a cleaned DataFrame to data/cleaned/ as CSV. Returns file path."""
    filepath = os.path.join(CLEANED_DIR, f"{name}_cleaned.csv")
    df.to_csv(filepath, index=False)
    return filepath


def save_rejected(df: pd.DataFrame, name: str) -> str:
    """Saves a rejected DataFrame to data/rejected/ as CSV. Returns file path."""
    filepath = os.path.join(REJECTED_DIR, f"{name}_rejected.csv")
    df.to_csv(filepath, index=False)
    return filepath
