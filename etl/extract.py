"""
extract.py
----------
Responsible for reading uploaded files (CSV / XLS / XLSX) into Pandas DataFrames
and saving raw copies to data/raw/.
No validation or transformation logic lives here.
"""

import os
import pandas as pd

# Path to data/raw/ directory (relative to project root)
RAW_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)


def read_file(file_source) -> pd.DataFrame:
    """
    Reads a CSV, XLS, or XLSX file into a Pandas DataFrame.

    Args:
        file_source: A file path string OR a file-like object (e.g. Streamlit UploadedFile).
                     The file extension is used to determine the parser.

    Returns:
        pd.DataFrame: The raw data loaded from the file.

    Raises:
        ValueError: If the file format is not supported.
    """
    # Determine the file name (works for both paths and Streamlit UploadedFile objects)
    if hasattr(file_source, "name"):
        filename = file_source.name
    else:
        filename = str(file_source)

    ext = os.path.splitext(filename)[-1].lower()

    if ext == ".csv":
        df = pd.read_csv(file_source)
    elif ext in (".xls", ".xlsx"):
        df = pd.read_excel(file_source)
    else:
        raise ValueError(f"Unsupported file format: '{ext}'. Supported formats: .csv, .xls, .xlsx")

    return df


def save_raw(df: pd.DataFrame, name: str) -> str:
    """
    Saves a raw (unprocessed) DataFrame to data/raw/ as a CSV file.

    Args:
        df (pd.DataFrame): The DataFrame to save.
        name (str): Base name for the output file (without extension).

    Returns:
        str: The full path to the saved file.
    """
    filepath = os.path.join(RAW_DIR, f"{name}_raw.csv")
    df.to_csv(filepath, index=False)
    return filepath
