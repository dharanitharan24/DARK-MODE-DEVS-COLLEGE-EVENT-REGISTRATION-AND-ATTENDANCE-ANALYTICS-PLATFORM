"""
config_loader.py
----------------
Responsible for fetching prerequisite validation data from JSON config files.
Each function has a SINGLE responsibility: read and return its config data.
Validation logic lives in validate.py — not here.
"""

import json
import os

# Base path to the config directory (relative to project root)
CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config")


def _load_json(filename: str) -> dict:
    """Internal helper to load a JSON file from the config directory."""
    filepath = os.path.join(CONFIG_DIR, filename)
    with open(filepath, "r") as f:
        return json.load(f)


def get_all_departments() -> list[str]:
    """
    Fetches the list of allowed department names from departments.json.

    Returns:
        list[str]: A list of valid department name strings.
    """
    data = _load_json("departments.json")
    return data.get("departments", [])


def get_all_events() -> list[str]:
    """
    Fetches the list of valid event names from events.json.

    Returns:
        list[str]: A list of valid event name strings (extracted from event objects).
    """
    data = _load_json("events.json")
    events = data.get("events", [])
    return [event["event_name"] for event in events]


def get_all_years() -> list[int]:
    """
    Fetches the list of allowed academic years from years.json.

    Returns:
        list[int]: A list of valid year integers (e.g. [1, 2, 3, 4]).
    """
    data = _load_json("years.json")
    return data.get("years", [])


def get_allowed_domains() -> list[str]:
    """
    Fetches the list of allowed email domains from email_domains.json.

    Returns:
        list[str]: A list of allowed email domain strings.
    """
    data = _load_json("email_domains.json")
    return data.get("allowed_domains", [])
