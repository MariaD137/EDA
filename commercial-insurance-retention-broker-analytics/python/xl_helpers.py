"""openpyxl helpers shared by the three workbook builders (formatting, tables, README/KPI/DQ/question-bank sheets)."""
import os, shutil, subprocess, tempfile
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

NAVY = "1F4E79"
HDR = PatternFill("solid", fgColor=NAVY)
INPUT = PatternFill("solid", fgColor="FFF2CC")
BAND = PatternFill("solid", fgColor="F3F6FA")
THIN = Side(style="thin", color="D0D7E2")
FMT = {"money": '"$"#,##0', "pct": "0.0%", "int": "#,##0", "dec": "#,##0.00", "date": "yyyy-mm-dd"}


def write_df(ws, df, r0=1, c0=1, fmts=None, widths=None, freeze=True, filt=True):
    """Write a DataFrame with a styled header, frozen header row, autofilter and per-column number formats."""
    fmts = fmts or {}
    for j, col in enumerate(df.columns):
        c = ws.cell(row=r0, column=c0 + j, value=col)
        c.font = Font(bold=True, color="FFFFFF"); c.fill = HDR; c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, row in enumerate(df.itertuples(index=False), start=1):
        for j, v in enumerate(row):
            if pd.isna(v): v = None
            elif hasattr(v, "item"): v = v.item()
            c = ws.cell(row=r0 + i, column=c0 + j, value=v)
            f = fmts.get(df.columns[j])
            if f: c.number_format = FMT.get(f, f)
    for j, col in enumerate(df.columns):
        w = (widths or {}).get(col) or min(max(len(str(col)) + 2, 12), 34)
        ws.column_dimensions[get_column_letter(c0 + j)].width = w
    if freeze: ws.freeze_panes = ws.cell(row=r0 + 1, column=c0)
    if filt and len(df): ws.auto_filter.ref = f"{get_column_letter(c0)}{r0}:{get_column_letter(c0 + len(df.columns) - 1)}{r0 + len(df)}"
    ws.row_dimensions[r0].height = 30


def title(ws, text, sub=None):
    ws["A1"] = text; ws["A1"].font = Font(bold=True, size=15, color=NAVY)
    if sub: ws["A2"] = sub; ws["A2"].font = Font(italic=True, color="555555")


def hdr_row(ws, r, labels, c0=1):
    for j, l in enumerate(labels):
        c = ws.cell(row=r, column=c0 + j, value=l); c.font = Font(bold=True, color="FFFFFF"); c.fill = HDR
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def text_sheet(wb, name, heading, rows, widths=(34, 90), header=None):
    ws = wb.create_sheet(name); title(ws, heading, "All data in this workbook is fictional and synthetic.")
    r = 4
    if header: hdr_row(ws, r, header); r += 1
    for row in rows:
        for j, v in enumerate(row):
            c = ws.cell(row=r, column=1 + j, value=v); c.alignment = Alignment(wrap_text=True, vertical="top")
            if j == 0: c.font = Font(bold=True)
        r += 1
    for j, w in enumerate(widths): ws.column_dimensions[get_column_letter(1 + j)].width = w
    ws.freeze_panes = "A5" if header else None
    return ws


def dq_sheet(wb, df):
    ws = wb.create_sheet("DQ_Report"); title(ws, "Data quality report", f"{len(df)} automated checks; every check must return 0 violations")
    write_df(ws, df[["category", "check_id", "description", "violations", "status"]], r0=4, widths={"category": 26, "check_id": 28, "description": 78, "violations": 12, "status": 10})
    for r in range(5, 5 + len(df)):
        ws.cell(row=r, column=5).fill = PatternFill("solid", fgColor="C6EFCE" if ws.cell(row=r, column=5).value == "PASS" else "FFC7CE")


def recalc(path):
    """Round-trip through LibreOffice so formula cached values are stored (Excel recalculates on open anyway)."""
    d = tempfile.mkdtemp()
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", d, path],
                   check=True, capture_output=True, timeout=300)
    shutil.move(os.path.join(d, os.path.basename(path)), path)
