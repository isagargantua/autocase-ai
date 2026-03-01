"""
Parser — Converts raw AI output into structured pandas DataFrames.
Supports both default columns and custom reference columns.
"""

import re
import json
import pandas as pd


# Default columns when no reference is provided
DEFAULT_COLUMNS = [
    "TC_ID", "Title", "Type", "Priority",
    "Preconditions", "Test Steps", "Expected Result", "Actual Result", "Status"
]


def parse_markdown_table(raw: str, expected_columns: list = None) -> pd.DataFrame:
    """Parse a markdown table into a DataFrame, auto-detecting columns."""
    lines = [line.strip() for line in raw.split("\n") if line.strip().startswith("|")]
    if not lines:
        return pd.DataFrame()

    # Remove separator rows (---|---|...)
    lines = [l for l in lines if not re.match(r"^\|[\s\-\|:]+\|$", l)]

    if len(lines) < 2:
        return pd.DataFrame()

    def split_row(line):
        return [cell.strip() for cell in line.strip("|").split("|")]

    headers = split_row(lines[0])
    rows = [split_row(l) for l in lines[1:]]

    # Normalize row lengths to match header
    max_len = len(headers)
    normalized = []
    for row in rows:
        if len(row) < max_len:
            row += [""] * (max_len - len(row))
        normalized.append(row[:max_len])

    df = pd.DataFrame(normalized, columns=headers)
    df = df.rename(columns=lambda c: c.strip())

    # If expected columns provided (default mode), try to enforce them
    if expected_columns:
        for col in expected_columns:
            if col not in df.columns:
                df[col] = "—"
        # Only keep expected columns that exist
        cols_to_use = [c for c in expected_columns if c in df.columns]
        df = df[cols_to_use]

    return df


def parse_json_output(raw: str) -> pd.DataFrame:
    """Parse JSON array output into a DataFrame."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = "\n".join(raw.split("\n")[1:])
    if raw.endswith("```"):
        raw = "\n".join(raw.split("\n")[:-1])
    try:
        data = json.loads(raw.strip())
        df = pd.DataFrame(data)
        if "steps" in df.columns:
            df["steps"] = df["steps"].apply(
                lambda x: "; ".join(x) if isinstance(x, list) else str(x)
            )
        rename_map = {
            "tc_id": "TC_ID", "title": "Title", "type": "Type",
            "priority": "Priority", "preconditions": "Preconditions",
            "steps": "Test Steps", "expected_result": "Expected Result",
            "actual_result": "Actual Result", "status": "Status",
        }
        df = df.rename(columns=rename_map)
        return df
    except Exception:
        return pd.DataFrame()


def smart_parse(raw: str, output_format: str, use_reference: bool = False) -> pd.DataFrame:
    """
    Auto-detect and parse output.
    - use_reference=True: trust whatever columns the AI returned (custom format)
    - use_reference=False: enforce DEFAULT_COLUMNS
    """
    if output_format == "JSON" or raw.strip().startswith("["):
        df = parse_json_output(raw)
        if not df.empty:
            return df

    # For reference mode — just parse whatever columns the AI used
    if use_reference:
        df = parse_markdown_table(raw, expected_columns=None)
    else:
        df = parse_markdown_table(raw, expected_columns=DEFAULT_COLUMNS)

    return df if not df.empty else pd.DataFrame(columns=DEFAULT_COLUMNS)


def get_type_column(df: pd.DataFrame) -> str:
    """Find which column contains the test case type info."""
    # Check common column names for type info
    for col in ["Type", "TestCase", "TC Type", "Test Type"]:
        if col in df.columns:
            return col
    # Fallback: look for column with POSITIVE/NEGATIVE values
    for col in df.columns:
        vals = df[col].astype(str).str.upper()
        if vals.str.contains("POSITIVE|NEGATIVE|BOUNDARY|EDGE|REGRESSION").any():
            return col
    return None


def get_statistics(df: pd.DataFrame) -> dict:
    """Generate coverage statistics from the test case DataFrame."""
    if df.empty:
        return {}

    stats = {"total": len(df), "by_type": {}, "by_priority": {}}

    # Find type column dynamically
    type_col = get_type_column(df)
    if type_col:
        # Extract type keywords from the column values
        type_keywords = ["POSITIVE", "NEGATIVE", "BOUNDARY", "EDGE", "REGRESSION",
                         "PERFORMANCE", "SECURITY", "USABILITY"]
        type_counts = {}
        for val in df[type_col].astype(str).str.upper():
            for kw in type_keywords:
                if kw in val:
                    type_counts[kw] = type_counts.get(kw, 0) + 1
                    break
        stats["by_type"] = type_counts if type_counts else df[type_col].value_counts().to_dict()

    # Find priority column
    if "Priority" in df.columns:
        stats["by_priority"] = df["Priority"].value_counts().to_dict()

    return stats
