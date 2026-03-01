"""
Exporter — Exports test cases to Excel (styled), CSV, JSON, Markdown.
"""

import io
import json
import pandas as pd
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side
)
from openpyxl.utils import get_column_letter


TYPE_COLORS = {
    "POSITIVE":   "D4EDDA",
    "NEGATIVE":   "F8D7DA",
    "BOUNDARY":   "FFF3CD",
    "EDGE":       "D1ECF1",
    "REGRESSION": "E2D9F3",
}

PRIORITY_COLORS = {
    "High":   "FF4D4D",
    "Medium": "FFA500",
    "Low":    "28A745",
}

HEADER_FILL   = PatternFill("solid", fgColor="1A1A2E")
HEADER_FONT   = Font(color="FFFFFF", bold=True, name="Calibri", size=11)
CELL_FONT     = Font(name="Calibri", size=10)
THIN_BORDER   = Border(
    left=Side(style="thin", color="CCCCCC"),
    right=Side(style="thin", color="CCCCCC"),
    top=Side(style="thin", color="CCCCCC"),
    bottom=Side(style="thin", color="CCCCCC"),
)
WRAP = Alignment(wrap_text=True, vertical="top")


COL_WIDTHS = {
    "TC_ID": 12,
    "Title": 40,
    "Type": 14,
    "Priority": 10,
    "Preconditions": 30,
    "Test Steps": 55,
    "Expected Result": 40,
    "Actual Result": 25,
    "Status": 12,
}


def to_excel(df: pd.DataFrame, story_title: str = "Test Suite") -> bytes:
    """Export DataFrame to a beautifully styled Excel workbook."""
    buffer = io.BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        # ── Sheet 1: Test Cases ──────────────────────────────────────────────
        df.to_excel(writer, index=False, sheet_name="Test Cases", startrow=2)
        ws = writer.sheets["Test Cases"]

        # Title row
        ws.merge_cells("A1:I1")
        title_cell = ws["A1"]
        title_cell.value = f"🧪 {story_title} — Test Case Suite"
        title_cell.font = Font(name="Calibri", size=14, bold=True, color="1A1A2E")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30

        # Header row (row 3 due to startrow=2)
        for col_idx, col_name in enumerate(df.columns, 1):
            cell = ws.cell(row=3, column=col_idx)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = THIN_BORDER
            ws.column_dimensions[get_column_letter(col_idx)].width = COL_WIDTHS.get(col_name, 20)

        # Data rows
        for row_idx, (_, row) in enumerate(df.iterrows(), 4):
            tc_type = str(row.get("Type", "")).upper()
            row_color = TYPE_COLORS.get(tc_type, "FFFFFF")
            fill = PatternFill("solid", fgColor=row_color)

            for col_idx, col_name in enumerate(df.columns, 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.value = str(row.get(col_name, ""))
                cell.font = CELL_FONT
                cell.border = THIN_BORDER
                cell.alignment = WRAP
                cell.fill = fill

                # Priority badge color
                if col_name == "Priority":
                    pcolor = PRIORITY_COLORS.get(str(row.get("Priority", "")), "888888")
                    cell.font = Font(name="Calibri", size=10, bold=True, color=pcolor)

            ws.row_dimensions[row_idx].height = 60

        # Freeze header rows
        ws.freeze_panes = "A4"

        # ── Sheet 2: Summary ─────────────────────────────────────────────────
        ws2 = writer.book.create_sheet("Summary")

        summary_data = []
        if "Type" in df.columns:
            for tc_type, count in df["Type"].value_counts().items():
                summary_data.append({"Category": "Type", "Value": tc_type, "Count": count})
        if "Priority" in df.columns:
            for priority, count in df["Priority"].value_counts().items():
                summary_data.append({"Category": "Priority", "Value": priority, "Count": count})
        if "Status" in df.columns:
            for status, count in df["Status"].value_counts().items():
                summary_data.append({"Category": "Status", "Value": status, "Count": count})

        summary_data.append({"Category": "TOTAL", "Value": "All Test Cases", "Count": len(df)})

        ws2["A1"] = "Category"
        ws2["B1"] = "Value"
        ws2["C1"] = "Count"
        for cell in [ws2["A1"], ws2["B1"], ws2["C1"]]:
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center")

        for i, item in enumerate(summary_data, 2):
            ws2[f"A{i}"] = item["Category"]
            ws2[f"B{i}"] = item["Value"]
            ws2[f"C{i}"] = item["Count"]
            for col in ["A", "B", "C"]:
                ws2[f"{col}{i}"].border = THIN_BORDER
                ws2[f"{col}{i}"].font = CELL_FONT

        ws2.column_dimensions["A"].width = 15
        ws2.column_dimensions["B"].width = 25
        ws2.column_dimensions["C"].width = 10

    return buffer.getvalue()


def to_csv(df: pd.DataFrame) -> str:
    return df.to_csv(index=False)


def to_jira_csv(df: pd.DataFrame) -> str:
    """
    Export to Jira-compatible CSV format.
    Maps standard columns to Jira's expected field names.
    Import via: Jira > Issues > Import Issues from CSV
    """
    jira_map = {
        "TC_ID":           "Issue Id",
        "Title":           "Summary",
        "Type":            "Issue Type",
        "Priority":        "Priority",
        "Preconditions":   "Environment",
        "Test Steps":      "Description",
        "Expected Result": "Acceptance Criteria",
        "Status":          "Status",
    }

    jira_df = pd.DataFrame()
    jira_df["Issue Id"]           = df.get("TC_ID", pd.Series([""] * len(df)))
    jira_df["Summary"]            = df.get("Title", pd.Series([""] * len(df)))
    jira_df["Issue Type"]         = "Test"
    jira_df["Priority"]           = df.get("Priority", pd.Series(["Medium"] * len(df)))
    jira_df["Status"]             = df.get("Status", pd.Series(["To Do"] * len(df))).apply(
        lambda s: "To Do" if str(s).strip() in ("Not Run", "—", "") else str(s)
    )
    jira_df["Description"]        = df.get("Preconditions", pd.Series([""] * len(df))).astype(str) + "\n\nSteps:\n" + df.get("Test Steps", pd.Series([""] * len(df))).astype(str)
    jira_df["Acceptance Criteria"] = df.get("Expected Result", pd.Series([""] * len(df)))
    jira_df["Labels"]             = df.get("Type", pd.Series([""] * len(df))).astype(str).str.upper()
    jira_df["Reporter"]           = "AutoCase AI"

    return jira_df.to_csv(index=False)


def to_testrail_csv(df: pd.DataFrame) -> str:
    """
    Export to TestRail-compatible CSV format.
    Import via: TestRail > Test Cases > Import Cases > CSV
    """
    tr_df = pd.DataFrame()
    tr_df["Title"]         = df.get("Title", pd.Series([""] * len(df)))
    tr_df["Section"]       = df.get("Type", pd.Series(["General"] * len(df))).astype(str).str.title()
    tr_df["Type"]          = df.get("Type", pd.Series(["Functional"] * len(df))).astype(str).str.title()
    tr_df["Priority"]      = df.get("Priority", pd.Series(["Medium"] * len(df)))
    tr_df["Preconditions"] = df.get("Preconditions", pd.Series([""] * len(df)))
    tr_df["Steps"]         = df.get("Test Steps", pd.Series([""] * len(df)))
    tr_df["Expected"]      = df.get("Expected Result", pd.Series([""] * len(df)))
    tr_df["References"]    = df.get("TC_ID", pd.Series([""] * len(df)))
    tr_df["Automation Type"] = "None"

    return tr_df.to_csv(index=False)


def to_json(df: pd.DataFrame) -> str:
    records = df.to_dict(orient="records")
    # Convert steps back to list for JSON
    for rec in records:
        if "Test Steps" in rec and isinstance(rec["Test Steps"], str):
            rec["steps_list"] = [s.strip() for s in rec["Test Steps"].split(";") if s.strip()]
    return json.dumps(records, indent=2)


def to_java_file(java_code: str, class_name: str = "AutoCaseTestSuite") -> str:
    """
    Wraps the AI-generated Java code with a standard file header comment.
    Returns as a string — save as .java file.
    """
    header = f"""// ============================================================
// AutoCase AI — Generated Selenium Java Test Suite
// Class: {class_name}
// Generated: Auto-generated — review locators before running
// Framework: Selenium WebDriver + JUnit 5 + Page Object Model
// Setup: Add selenium-java and junit-jupiter to pom.xml
// ============================================================

"""
    # If AI returned code already starting with package/import, don't double-wrap
    if java_code.strip().startswith("//") or java_code.strip().startswith("import") or java_code.strip().startswith("package"):
        return java_code
    return header + java_code


def to_markdown(df: pd.DataFrame) -> str:
    if df.empty:
        return ""
    lines = []
    headers = " | ".join(df.columns)
    separator = " | ".join(["---"] * len(df.columns))
    lines.append(f"| {headers} |")
    lines.append(f"| {separator} |")
    for _, row in df.iterrows():
        row_str = " | ".join([str(v).replace("\n", " ") for v in row.values])
        lines.append(f"| {row_str} |")
    return "\n".join(lines)
