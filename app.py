import csv
import io
import json
import os
import re
import tempfile
import threading
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timedelta
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

# =============================================================================
# PAGE CONFIG
# =============================================================================
st.set_page_config(
    page_title="Fleet Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =============================================================================
# THEME DEFINITIONS
# =============================================================================
THEMES: Dict[str, Dict[str, str]] = {
    "🌌 Light Aurora": {
        "bg": "radial-gradient(1200px 600px at 10% -10%, rgba(120,200,255,0.32), transparent 60%), radial-gradient(900px 500px at 110% 10%, rgba(180,140,255,0.25), transparent 60%), radial-gradient(900px 600px at 50% 120%, rgba(140,255,220,0.25), transparent 60%), linear-gradient(180deg, #f7fbff 0%, #eef4ff 100%)",
        "card_bg": "rgba(255, 255, 255, 0.72)",
        "card_border": "rgba(148, 176, 225, 0.38)",
        "text": "#16213e",
        "muted": "#5b6b8c",
        "accent": "#4f46e5",
        "accent2": "#0ea5e9",
        "sidebar_bg": "linear-gradient(180deg, #1e293b 0%, #0f172a 100%)",
        "sidebar_text": "#cbd5e1",
        "table_header": "rgba(79, 70, 229, 0.10)",
        "input_bg": "rgba(255, 255, 255, 0.85)",
        "plot_template": "plotly_white",
    },
    "🌙 Midnight Glass": {
        "bg": "radial-gradient(1000px 500px at 15% 0%, rgba(79,70,229,0.35), transparent 60%), radial-gradient(900px 500px at 90% 20%, rgba(14,165,233,0.28), transparent 60%), linear-gradient(160deg, #090d1f 0%, #111827 55%, #0b132b 100%)",
        "card_bg": "rgba(17, 25, 48, 0.65)",
        "card_border": "rgba(148, 163, 255, 0.22)",
        "text": "#eef2ff",
        "muted": "#94a3b8",
        "accent": "#818cf8",
        "accent2": "#38bdf8",
        "sidebar_bg": "linear-gradient(180deg, #0b1020 0%, #060913 100%)",
        "sidebar_text": "#cbd5e1",
        "table_header": "rgba(129, 140, 248, 0.16)",
        "input_bg": "rgba(15, 23, 42, 0.80)",
        "plot_template": "plotly_dark",
    },
    "🌊 Ocean Frost": {
        "bg": "radial-gradient(1100px 600px at 0% 10%, rgba(56,189,248,0.30), transparent 60%), radial-gradient(900px 600px at 100% 90%, rgba(45,212,191,0.25), transparent 60%), linear-gradient(180deg, #ecfeff 0%, #e0f2fe 50%, #f0fdfa 100%)",
        "card_bg": "rgba(255, 255, 255, 0.68)",
        "card_border": "rgba(56, 189, 248, 0.35)",
        "text": "#0c4a6e",
        "muted": "#33658a",
        "accent": "#0284c7",
        "accent2": "#14b8a6",
        "sidebar_bg": "linear-gradient(180deg, #0f2a3f 0%, #071a2b 100%)",
        "sidebar_text": "#d0e8f2",
        "table_header": "rgba(2, 132, 199, 0.12)",
        "input_bg": "rgba(255, 255, 255, 0.88)",
        "plot_template": "plotly_white",
    },
    "🔥 Sunset Glass": {
        "bg": "radial-gradient(1000px 550px at 10% 0%, rgba(251,146,60,0.30), transparent 60%), radial-gradient(900px 500px at 95% 15%, rgba(244,63,94,0.24), transparent 60%), linear-gradient(180deg, #fff7ed 0%, #ffe4e6 100%)",
        "card_bg": "rgba(255, 255, 255, 0.70)",
        "card_border": "rgba(251, 146, 60, 0.38)",
        "text": "#431407",
        "muted": "#7c4a3a",
        "accent": "#ea580c",
        "accent2": "#e11d48",
        "sidebar_bg": "linear-gradient(180deg, #2b1214 0%, #17080a 100%)",
        "sidebar_text": "#f1d5d5",
        "table_header": "rgba(234, 88, 12, 0.12)",
        "input_bg": "rgba(255, 255, 255, 0.88)",
        "plot_template": "plotly_white",
    },
    "🌿 Emerald Mint": {
        "bg": "radial-gradient(1000px 550px at 8% 5%, rgba(52,211,153,0.30), transparent 60%), radial-gradient(900px 500px at 95% 10%, rgba(16,185,129,0.22), transparent 60%), linear-gradient(180deg, #ecfdf5 0%, #d1fae5 100%)",
        "card_bg": "rgba(255, 255, 255, 0.72)",
        "card_border": "rgba(52, 211, 153, 0.38)",
        "text": "#064e3b",
        "muted": "#3b6e5c",
        "accent": "#059669",
        "accent2": "#0d9488",
        "sidebar_bg": "linear-gradient(180deg, #0c2a22 0%, #061712 100%)",
        "sidebar_text": "#cdeee0",
        "table_header": "rgba(5, 150, 105, 0.12)",
        "input_bg": "rgba(255, 255, 255, 0.88)",
        "plot_template": "plotly_white",
    },
}

# =============================================================================
# ROBUST EXCEL / CSV / XML / HTML PARSER
# =============================================================================
class SimpleTableHTMLParser(HTMLParser):
    """Fallback parser for ERP exports mislabeled as .xlsx/.xls that are actually HTML tables."""
    def __init__(self):
        super().__init__()
        self.tables: List[List[List[str]]] = []
        self._in_table = False
        self._in_row = False
        self._in_cell = False
        self._current_table: List[List[str]] = []
        self._current_row: List[str] = []
        self._current_cell: List[str] = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t == "table":
            self._in_table = True
            self._current_table = []
        elif t == "tr" and self._in_table:
            self._in_row = True
            self._current_row = []
        elif t in ("td", "th") and self._in_row:
            self._in_cell = True
            self._current_cell = []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("td", "th") and self._in_cell:
            self._in_cell = False
            text = "".join(self._current_cell).strip()
            self._current_row.append(text)
        elif t == "tr" and self._in_row:
            self._in_row = False
            if any(c != "" for c in self._current_row):
                self._current_table.append(self._current_row)
        elif t == "table" and self._in_table:
            self._in_table = False
            if self._current_table:
                self.tables.append(self._current_table)

    def handle_data(self, data):
        if self._in_cell:
            self._current_cell.append(data)


def _col_ref_to_index(ref: str) -> int:
    letters = re.sub(r"[^A-Za-z]", "", ref).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(idx - 1, 0)


def _parse_raw_xlsx_zip(raw_bytes: bytes) -> Dict[str, List[List[str]]]:
    """
    Bypasses openpyxl dimension bugs (e.g. <dimension ref='A1'/> returning empty rows)
    by reading xl/sharedStrings.xml + xl/worksheets/sheet*.xml directly from the ZIP.
    """
    sheets_out: Dict[str, List[List[str]]] = {}
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        names = set(zf.namelist())

        shared_strings: List[str] = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root:
                text_parts = [t.text or "" for t in si.iter() if t.tag.endswith("}t") or t.tag == "t"]
                shared_strings.append("".join(text_parts))

        # Map sheet names
        sheet_map: List[Tuple[str, str]] = []
        if "xl/workbook.xml" in names:
            wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
            rels_root = None
            if "xl/_rels/workbook.xml.rels" in names:
                rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
            rel_targets: Dict[str, str] = {}
            if rels_root is not None:
                for rel in rels_root:
                    rid = rel.attrib.get("Id", "")
                    target = rel.attrib.get("Target", "").lstrip("/")
                    if not target.startswith("xl/"):
                        target = "xl/" + target
                    rel_targets[rid] = target

            for elem in wb_root.iter():
                if elem.tag.endswith("}sheet") or elem.tag == "sheet":
                    sname = elem.attrib.get("name", "Sheet")
                    rid = None
                    for k, v in elem.attrib.items():
                        if k.endswith("}id") or k == "r:id":
                            rid = v
                    target = rel_targets.get(rid, "")
                    if target in names:
                        sheet_map.append((sname, target))

        if not sheet_map:
            for n in sorted(names):
                if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"):
                    sheet_map.append((os.path.basename(n), n))

        for sname, path in sheet_map:
            try:
                root = ET.fromstring(zf.read(path))
                rows: List[List[str]] = []
                max_cols = 0
                for row_el in root.iter():
                    if not (row_el.tag.endswith("}row") or row_el.tag == "row"):
                        continue
                    row_cells: Dict[int, str] = {}
                    seq_idx = 0
                    for c_el in row_el:
                        if not (c_el.tag.endswith("}c") or c_el.tag == "c"):
                            continue
                        ref = c_el.attrib.get("r", "")
                        col_idx = _col_ref_to_index(ref) if ref else seq_idx
                        seq_idx = col_idx + 1
                        ctype = c_el.attrib.get("t", "")
                        val = ""
                        if ctype == "s":
                            v_el = next((x for x in c_el if x.tag.endswith("}v") or x.tag == "v"), None)
                            if v_el is not None and v_el.text and v_el.text.isdigit():
                                si = int(v_el.text)
                                if 0 <= si < len(shared_strings):
                                    val = shared_strings[si]
                        elif ctype == "inlineStr":
                            val = "".join(
                                t.text or ""
                                for t in c_el.iter()
                                if t.tag.endswith("}t") or t.tag == "t"
                            )
                        else:
                            v_el = next((x for x in c_el if x.tag.endswith("}v") or x.tag == "v"), None)
                            if v_el is not None and v_el.text is not None:
                                val = v_el.text
                        row_cells[col_idx] = val
                        max_cols = max(max_cols, col_idx + 1)
                    if row_cells:
                        max_in_row = max(row_cells.keys()) + 1
                        rows.append([row_cells.get(i, "") for i in range(max_in_row)])
                if rows:
                    width = max(len(r) for r in rows)
                    padded = [r + [""] * (width - len(r)) for r in rows]
                    sheets_out[sname] = padded
            except Exception:
                continue
    return sheets_out


def _rows_to_dataframe(rows: List[List[str]], sheet_name: str = "Sheet1") -> pd.DataFrame:
    """Convert raw 2D rows to DataFrame with smart header detection."""
    cleaned = []
    for r in rows:
        if r is None:
            continue
        vals = ["" if v is None else str(v).strip() for v in r]
        if any(v != "" for v in vals):
            cleaned.append(vals)
    if not cleaned:
        return pd.DataFrame()

    width = max(len(r) for r in cleaned)
    cleaned = [r + [""] * (width - len(r)) for r in cleaned]

    # Detect header row: scan first 10 rows for a row with >=2 non-empty unique text cells
    header_idx = 0
    for i, r in enumerate(cleaned[:10]):
        non_empty = [v for v in r if v != ""]
        if len(non_empty) >= 2:
            header_idx = i
            break

    headers = cleaned[header_idx]
    dedup_headers = []
    seen: Dict[str, int] = {}
    for idx, h in enumerate(headers):
        name = h if h != "" else f"Column_{idx+1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 1
        dedup_headers.append(name)

    data_rows = cleaned[header_idx + 1 :]
    df = pd.DataFrame(data_rows, columns=dedup_headers)
    return df


def read_excel_safely(uploaded_file) -> pd.DataFrame:
    """
    Bulletproof reader for .xlsx / .xls / .csv files including:
    - openpyxl read_only dimension="A1" bug (5KB ERP files)
    - HTML table saved as .xlsx/.xls
    - XML SpreadsheetML
    - Raw ZIP XML parsing
    - CSV/TSV fallback
    """
    raw = uploaded_file.getvalue()
    name = uploaded_file.name.lower()
    errors: List[str] = []

    if not raw or len(raw.strip()) == 0:
        raise ValueError("File completely blank hai (0 bytes).")

    # 1) CSV / TSV direct check
    if name.endswith(".csv") or name.endswith(".tsv"):
        for sep in [",", "\t", ";", "|"]:
            try:
                text = raw.decode("utf-8-sig", errors="replace")
                df = pd.read_csv(io.StringIO(text), sep=sep)
                if not df.empty:
                    return df
            except Exception as e:
                errors.append(str(e))
        # Fallback CSV rows
        try:
            text = raw.decode("utf-8-sig", errors="replace")
            rows = list(csv.reader(io.StringIO(text)))
            df = _rows_to_dataframe(rows)
            if not df.empty:
                return df
        except Exception as e:
            errors.append(str(e))

    # 2) Standard pandas / openpyxl (non-read-only)
    try:
        bio = io.BytesIO(raw)
        xls = pd.ExcelFile(bio, engine="openpyxl")
        best_df = pd.DataFrame()
        for s in xls.sheet_names:
            df_try = pd.read_excel(bio, sheet_name=s, engine="openpyxl", header=None)
            bio.seek(0)
            if not df_try.empty and len(df_try.dropna(how="all")) > 0:
                cand = _rows_to_dataframe(df_try.values.tolist(), s)
                if len(cand) > len(best_df):
                    best_df = cand
        if not best_df.empty:
            return best_df
    except Exception as e:
        errors.append(f"pandas/openpyxl: {e}")

    # 3) openpyxl with reset_dimensions() (fixes dimension ref="A1" bug!)
    try:
        import openpyxl
        for ro_mode in (False, True):
            bio = io.BytesIO(raw)
            wb = openpyxl.load_workbook(bio, read_only=ro_mode, data_only=True)
            best_df = pd.DataFrame()
            for ws in wb.worksheets:
                try:
                    ws.reset_dimensions()
                except Exception:
                    pass
                rows = []
                for row in ws.iter_rows(values_only=True):
                    rows.append(["" if v is None else str(v) for v in row])
                cand = _rows_to_dataframe(rows, ws.title)
                if len(cand) > len(best_df):
                    best_df = cand
            if not best_df.empty:
                return best_df
    except Exception as e:
        errors.append(f"openpyxl-reset: {e}")

    # 4) Raw XLSX ZIP XML parser (bypasses openpyxl completely)
    if raw[:2] == b"PK":
        try:
            sheets = _parse_raw_xlsx_zip(raw)
            best_df = pd.DataFrame()
            for sname, rows in sheets.items():
                cand = _rows_to_dataframe(rows, sname)
                if len(cand) > len(best_df):
                    best_df = cand
            if not best_df.empty:
                return best_df
        except Exception as e:
            errors.append(f"zip-xml: {e}")

    # 5) HTML table disguised as .xlsx/.xls (common in MIS/ERP exports)
    try:
        text = raw.decode("utf-8-sig", errors="replace")
        if "<table" in text.lower() or "<tr" in text.lower():
            parser = SimpleTableHTMLParser()
            parser.feed(text)
            best_df = pd.DataFrame()
            for tbl in parser.tables:
                cand = _rows_to_dataframe(tbl)
                if len(cand) > len(best_df):
                    best_df = cand
            if not best_df.empty:
                return best_df
    except Exception as e:
        errors.append(f"html-table: {e}")

    # 6) XML SpreadsheetML (<Workbook><Worksheet><Table><Row><Cell><Data>)
    try:
        text = raw.decode("utf-8-sig", errors="replace")
        if "<Workbook" in text or "<Worksheet" in text:
            root = ET.fromstring(text)
            rows = []
            for row_el in root.iter():
                if row_el.tag.endswith("Row") or row_el.tag == "Row":
                    r_cells = []
                    for cell in row_el:
                        if cell.tag.endswith("Cell") or cell.tag == "Cell":
                            data_el = next((x for x in cell if x.tag.endswith("Data") or x.tag == "Data"), None)
                            r_cells.append(data_el.text if data_el is not None and data_el.text else "")
                    if r_cells:
                        rows.append(r_cells)
            df_xml = _rows_to_dataframe(rows)
            if not df_xml.empty:
                return df_xml
    except Exception as e:
        errors.append(f"xml-spreadsheet: {e}")

    # 7) xlrd fallback for legacy .xls
    try:
        bio = io.BytesIO(raw)
        dfs = pd.read_excel(bio, sheet_name=None, engine="xlrd", header=None)
        best_df = pd.DataFrame()
        for s, d in dfs.items():
            if not d.empty:
                cand = _rows_to_dataframe(d.values.tolist(), s)
                if len(cand) > len(best_df):
                    best_df = cand
        if not best_df.empty:
            return best_df
    except Exception as e:
        errors.append(f"xlrd: {e}")

    # 8) Last resort: plain text / TSV / whitespace
    try:
        text = raw.decode("utf-8-sig", errors="replace")
        lines = [ln for ln in text.splitlines() if ln.strip()]
        if len(lines) >= 2:
            for sep in ["\t", ",", ";", r"\s{2,}"]:
                rows = [re.split(sep, ln.strip()) for ln in lines]
                cand = _rows_to_dataframe(rows)
                if not cand.empty:
                    return cand
    except Exception as e:
        errors.append(f"text-fallback: {e}")

    detail = " | ".join(errors[:3])
    raise ValueError(
        f"Sheet me koi readable rows nahi mile. File size={len(raw)} bytes. "
        f"Check ki file protected/blank to nahi hai. Details: {detail}"
    )


# =============================================================================
# FLEET DATA NORMALIZATION
# =============================================================================
def _find_col(df: pd.DataFrame, candidates: List[str]) -> Optional[str]:
    lower_map = {str(c).strip().lower(): c for c in df.columns}
    for cand in candidates:
        cl = cand.lower()
        if cl in lower_map:
            return lower_map[cl]
    for cand in candidates:
        cl = cand.lower()
        for col_l, orig in lower_map.items():
            if cl in col_l:
                return orig
    return None


def _to_float_series(s: pd.Series) -> pd.Series:
    return pd.to_numeric(
        s.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("hrs", "", case=False, regex=False)
        .str.replace("hr", "", case=False, regex=False)
        .str.replace("km", "", case=False, regex=False)
        .str.extract(r"(-?\d+\.?\d*)")[0],
        errors="coerce",
    ).fillna(0.0)


def normalize_fleet_dataframe(df: pd.DataFrame, source_name: str) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    # Remove completely empty rows
    df = df.dropna(how="all")
    if df.empty:
        return pd.DataFrame()

    col_status = _find_col(df, ["trip status", "status", "trip_state", "state"])
    col_branch = _find_col(
        df,
        ["branch", "controlling staff name", "controlling staff", "staff name", "branch name", "controller"],
    )
    col_delay = _find_col(df, ["late hrs", "delay hrs", "delay", "late hours", "late", "delay_hours"])
    col_vehicle = _find_col(df, ["vehicle", "vehicle no", "vehicle number", "reg no", "truck no", "registration"])
    col_date = _find_col(df, ["trip date", "date", "start date", "end date", "trip start", "dispatch date"])
    col_km = _find_col(df, ["distance", "km", "total km", "odometer", "kms"])
    col_trip_id = _find_col(df, ["trip id", "trip_id", "lr no", "trip no", "shipment id"])

    # If none of key columns found, try picking first text column as Branch and numeric-like as Delay
    if col_branch is None:
        for c in df.columns:
            non_empty = df[c].astype(str).str.strip()
            if (non_empty != "").sum() >= max(1, len(df) // 2) and non_empty.nunique() <= max(50, len(df)):
                if not col_delay or c != col_delay:
                    col_branch = c
                    break
    if col_delay is None:
        # Look for column with numeric values
        for c in df.columns:
            if c == col_branch:
                continue
            nums = _to_float_series(df[c])
            if (nums != 0).sum() > 0 or pd.to_numeric(df[c], errors="coerce").notna().mean() > 0.5:
                col_delay = c
                break

    out = pd.DataFrame(index=df.index)
    out["Source File"] = source_name
    out["Status"] = df[col_status].astype(str).str.strip() if col_status else "Closed"
    out["Branch"] = (
        df[col_branch].astype(str).str.strip().replace({"": "Unassigned", "nan": "Unassigned", "None": "Unassigned"})
        if col_branch
        else "Unassigned"
    )
    out["Delay"] = _to_float_series(df[col_delay]).clip(lower=0) if col_delay else 0.0
    out["Vehicle"] = (
        df[col_vehicle].astype(str).str.strip().replace({"": "Unknown", "nan": "Unknown"})
        if col_vehicle
        else "Unknown"
    )
    out["Distance_KM"] = _to_float_series(df[col_km]).clip(lower=0) if col_km else 0.0
    out["Trip_ID"] = (
        df[col_trip_id].astype(str).str.strip()
        if col_trip_id
        else [f"{source_name}-{i+1}" for i in range(len(df))]
    )

    if col_date:
        parsed_dates = pd.to_datetime(df[col_date], errors="coerce", dayfirst=True)
        out["Trip_Date"] = parsed_dates
    else:
        out["Trip_Date"] = pd.NaT

    # Filter: Closed trips only (In-Transit excluded)
    status_lower = out["Status"].str.lower()
    in_transit_mask = status_lower.str.contains("transit|in-transit|in transit|open|running", na=False, regex=True)
    out = out[~in_transit_mask].copy()

    # Delay classification: On Time if Delay <= 0.5 hrs else Delay
    out["Is_On_Time"] = out["Delay"] <= 0.5
    out["Is_Delay"] = out["Delay"] > 0.5

    return out


# =============================================================================
# SESSION STATE INIT
# =============================================================================
if "theme_choice" not in st.session_state:
    st.session_state.theme_choice = "🌌 Light Aurora"
if "fleet_df" not in st.session_state:
    st.session_state.fleet_df = pd.DataFrame()
if "upload_errors" not in st.session_state:
    st.session_state.upload_errors = []
if "uploaded_summary" not in st.session_state:
    st.session_state.uploaded_summary = []
if "active_page" not in st.session_state:
    st.session_state.active_page = "Overview"
if "nav_counter" not in st.session_state:
    st.session_state.nav_counter = 0

# =============================================================================
# THEME SWITCHER (TOP-RIGHT GLASSY DROPDOWN)
# =============================================================================
theme_names = list(THEMES.keys())

# Top-right fixed container using columns + CSS positioning
top_spacer, top_theme_col = st.columns([8.5, 1.5])
with top_theme_col:
    chosen_theme = st.selectbox(
        "Theme",
        options=theme_names,
        index=theme_names.index(st.session_state.theme_choice),
        key="theme_dropdown_glass",
        label_visibility="collapsed",
    )
    if chosen_theme != st.session_state.theme_choice:
        st.session_state.theme_choice = chosen_theme
        st.rerun()

T = THEMES[st.session_state.theme_choice]

# =============================================================================
# CUSTOM CSS (GLASSY UI + TOP-RIGHT DROPDOWN + SLOW NAV ANIMATION)
# =============================================================================
st.markdown(
    f"""
    <style>
      /* Hide default chrome */
      #MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"] {{
        display: none !important;
      }}

      /* Main app aurora background */
      .stApp, [data-testid="stAppViewContainer"], section[data-testid="stMain"] {{
        background: {T["bg"]} !important;
        background-attachment: fixed !important;
        color: {T["text"]} !important;
        transition: background 0.6s ease, color 0.4s ease !important;
      }}

      /* Slow-motion page transition animation */
      @keyframes slowPageEnter {{
        0% {{
          opacity: 0;
          transform: translateY(22px) scale(0.985);
          filter: blur(4px);
        }}
        100% {{
          opacity: 1;
          transform: translateY(0) scale(1);
          filter: blur(0);
        }}
      }}

      .main .block-container {{
        padding-top: 1.2rem !important;
        padding-bottom: 3rem !important;
        max-width: 1450px !important;
        animation: slowPageEnter 0.85s cubic-bezier(0.16, 1, 0.3, 1) both !important;
      }}

      /* Glass Cards */
      div[data-testid="stVerticalBlockBorderWrapper"] {{
        background: {T["card_bg"]} !important;
        backdrop-filter: blur(22px) saturate(170%) !important;
        -webkit-backdrop-filter: blur(22px) saturate(170%) !important;
        border: 1px solid {T["card_border"]} !important;
        border-radius: 18px !important;
        box-shadow: 0 10px 34px rgba(31, 38, 135, 0.10) !important;
        transition: all 0.45s cubic-bezier(0.22, 1, 0.36, 1) !important;
      }}

      /* Top-Right Glassy Theme Dropdown */
      div[data-testid="stSelectbox"]:has(div[data-baseweb="select"]) {{
        position: fixed !important;
        top: 14px !important;
        right: 22px !important;
        z-index: 99999 !important;
        width: 205px !important;
      }}

      div[data-baseweb="select"] > div {{
        background: rgba(255, 255, 255, 0.22) !important;
        backdrop-filter: blur(26px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(26px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.42) !important;
        border-radius: 14px !important;
        color: {T["text"]} !important;
        box-shadow: 0 8px 32px rgba(31, 38, 135, 0.18) !important;
        transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1) !important;
      }}

      div[data-baseweb="select"] > div:hover {{
        background: rgba(255, 255, 255, 0.34) !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 12px 40px rgba(31, 38, 135, 0.26) !important;
      }}

      div[data-baseweb="popover"] ul {{
        background: rgba(18, 22, 44, 0.90) !important;
        backdrop-filter: blur(30px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(30px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.18) !important;
        border-radius: 16px !important;
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.45) !important;
        padding: 6px !important;
        animation: popGlass 0.28s ease-out !important;
      }}

      @keyframes popGlass {{
        from {{ opacity: 0; transform: translateY(-8px) scale(0.96); }}
        to   {{ opacity: 1; transform: translateY(0) scale(1); }}
      }}

      div[data-baseweb="popover"] li {{
        color: #f1f5f9 !important;
        border-radius: 10px !important;
        padding: 9px 12px !important;
        transition: background 0.22s ease !important;
      }}

      div[data-baseweb="popover"] li:hover {{
        background: rgba(124, 58, 237, 0.30) !important;
      }}

      /* Sidebar */
      [data-testid="stSidebar"] {{
        background: {T["sidebar_bg"]} !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
        width: 268px !important;
      }}

      [data-testid="stSidebar"] * {{
        color: {T["sidebar_text"]} !important;
      }}

      /* Sidebar Navigation Buttons - Slow Motion Animation */
      [data-testid="stSidebar"] .stButton button {{
        width: 100% !important;
        text-align: left !important;
        justify-content: flex-start !important;
        background: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid rgba(255, 255, 255, 0.06) !important;
        border-radius: 12px !important;
        padding: 11px 14px !important;
        margin-bottom: 6px !important;
        font-weight: 500 !important;
        transition: all 0.65s cubic-bezier(0.22, 1, 0.36, 1) !important;
        position: relative !important;
        overflow: hidden !important;
      }}

      [data-testid="stSidebar"] .stButton button:hover {{
        background: rgba(129, 140, 248, 0.18) !important;
        border-color: rgba(129, 140, 248, 0.42) !important;
        transform: translateX(8px) scale(1.015) !important;
        box-shadow: 0 6px 20px rgba(99, 102, 241, 0.25) !important;
      }}

      [data-testid="stSidebar"] .stButton button:active {{
        transform: translateX(12px) scale(0.98) !important;
        transition-duration: 0.25s !important;
      }}

      /* Active Nav Glow */
      .nav-active-indicator {{
        height: 3px;
        width: 100%;
        margin: -2px 0 12px 0;
        border-radius: 4px;
        background: linear-gradient(90deg, #6366f1, #06b6d4, #8b5cf6, #6366f1);
        background-size: 250% 100%;
        animation: liquidFlow 4.5s ease-in-out infinite;
      }}

      @keyframes liquidFlow {{
        0%   {{ background-position: 0% 50%; }}
        50%  {{ background-position: 100% 50%; }}
        100% {{ background-position: 0% 50%; }}
      }}

      /* File Uploader dashed glass area */
      [data-testid="stFileUploaderDropzone"] {{
        background: rgba(255, 255, 255, 0.45) !important;
        border: 1.5px dashed {T["accent2"]} !important;
        border-radius: 14px !important;
        padding: 12px 16px !important;
        transition: all 0.4s ease !important;
      }}

      [data-testid="stFileUploaderDropzone"]:hover {{
        background: rgba(255, 255, 255, 0.70) !important;
        border-color: {T["accent"]} !important;
        box-shadow: 0 0 0 4px rgba(99, 102, 241, 0.12) !important;
      }}

      /* Error box style */
      .upload-error-box {{
        background: #fef2f2 !important;
        border: 1.5px solid #f87171 !important;
        color: #b91c1c !important;
        border-radius: 12px !important;
        padding: 14px 18px !important;
        font-size: 15px !important;
        line-height: 1.5 !important;
        margin-top: 8px !important;
      }}

      /* KPI Cards */
      .kpi-card {{
        background: {T["card_bg"]};
        backdrop-filter: blur(18px);
        border: 1px solid {T["card_border"]};
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 8px 26px rgba(31, 38, 135, 0.08);
        transition: transform 0.4s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.4s ease;
      }}

      .kpi-card:hover {{
        transform: translateY(-4px);
        box-shadow: 0 14px 36px rgba(31, 38, 135, 0.16);
      }}

      .kpi-label {{
        font-size: 13px;
        color: {T["muted"]};
        font-weight: 600;
        letter-spacing: 0.3px;
        text-transform: uppercase;
      }}

      .kpi-value {{
        font-size: 30px;
        font-weight: 800;
        color: {T["text"]};
        margin-top: 4px;
      }}

      /* Search input */
      div[data-testid="stTextInput"] input {{
        background: {T["input_bg"]} !important;
        color: {T["text"]} !important;
        border-radius: 12px !important;
        border: 1px solid {T["card_border"]} !important;
      }}

      h1, h2, h3, h4 {{
        color: {T["text"]} !important;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

# Slow-motion ripple JS for sidebar clicks
components.html(
    """
    <script>
    function attachSlowRipple() {
      const doc = window.parent.document;
      const buttons = doc.querySelectorAll('[data-testid="stSidebar"] button');
      buttons.forEach(btn => {
        if (btn.dataset.slowBound) return;
        btn.dataset.slowBound = "1";
        btn.addEventListener('click', () => {
          btn.style.transition = 'all 0.85s cubic-bezier(0.16, 1, 0.3, 1)';
          btn.style.transform = 'translateX(14px) scale(0.96)';
          setTimeout(() => {
            btn.style.transform = '';
          }, 350);
        });
      });
    }
    setTimeout(attachSlowRipple, 400);
    setTimeout(attachSlowRipple, 1500);
    </script>
    """,
    height=0,
)

# =============================================================================
# SIDEBAR NAVIGATION (SLOW MOTION)
# =============================================================================
NAV_ITEMS = [
    ("📊", "Overview"),
    ("📈", "Charts"),
    ("🏢", "Branch Wise Performance"),
    ("🎯", "Action Plan"),
    ("✨", "AI Analysis"),
    ("🚚", "Vehicle Utilisation"),
]

with st.sidebar:
    st.markdown(
        """
        <div style="padding: 8px 4px 14px 4px;">
          <div style="font-size: 22px; font-weight: 800; color: #ffffff; letter-spacing: 0.5px;">
            🚛 Fleet<span style="color:#818cf8;">IQ</span>
          </div>
          <div style="font-size: 12px; color: #94a3b8; margin-top: 2px;">
            MIS & Placement Analytics
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for icon, label in NAV_ITEMS:
        if st.button(f"{icon}  {label}", key=f"nav_{label}", use_container_width=True):
            if st.session_state.active_page != label:
                st.session_state.active_page = label
                st.session_state.nav_counter += 1
                st.rerun()

    st.markdown('<div class="nav-active-indicator"></div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="
            background: rgba(255,255,255,0.06);
            border: 1px solid rgba(255,255,255,0.12);
            border-radius: 12px;
            padding: 10px 12px;
            font-size: 12px;
            color: #cbd5e1;
            margin-top: 8px;
        ">
          <b>Active View:</b><br/>
          <span style="color:#818cf8; font-size:14px; font-weight:700;">
            {st.session_state.active_page}
          </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

# =============================================================================
# UPLOAD PANEL (MATCHES SCREENSHOT)
# =============================================================================
with st.container(border=True):
    st.markdown(
        f"""
        <div style="font-size: 14px; color: {T['muted']}; margin-bottom: 6px;">
          Closed trips only (In-Transit excluded). Delay = Late Hrs | Branch = Controlling Staff Name.
        </div>
        <div style="font-size: 15px; font-weight: 600; color: {T['text']}; margin-bottom: 4px;">
          Upload Excel / CSV file
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded_files = st.file_uploader(
        "Upload Excel / CSV file",
        type=["xlsx", "xls", "csv", "tsv"],
        accept_multiple_files=True,
        key="fleet_uploader",
        label_visibility="collapsed",
    )

    col_btn1, col_btn2, _ = st.columns([1.2, 1.2, 5])
    with col_btn1:
        remove_clicked = st.button("🗑 Remove File", key="remove_files_btn")
    with col_btn2:
        sample_clicked = st.button("⚡ Load Sample Data", key="load_sample_btn")

    if remove_clicked:
        st.session_state.fleet_df = pd.DataFrame()
        st.session_state.upload_errors = []
        st.session_state.uploaded_summary = []
        st.rerun()

    if sample_clicked:
        sample_branches = [
            "Rahul Sharma", "Amit Verma", "Priya Nair", "Suresh Kumar",
            "Neha Gupta", "Vikram Singh", "Anjali Mehta", "Deepak Yadav"
        ]
        rows = []
        now = datetime.now()
        for i in range(160):
            b = sample_branches[i % len(sample_branches)]
            status = "In-Transit" if i % 11 == 0 else "Closed"
            delay = 0.0 if i % 3 != 0 else round((i % 5 + 1) * 1.1, 1)
            rows.append({
                "Trip ID": f"TRP-{1000+i}",
                "Trip Date": (now - timedelta(days=i % 15)).strftime("%Y-%m-%d"),
                "Status": status,
                "Controlling Staff Name": b,
                "Late Hrs": delay,
                "Vehicle": f"MH12-AB-{2000 + (i % 12)}",
                "Distance KM": 80 + (i % 7) * 35,
            })
        df_sample = pd.DataFrame(rows)
        norm = normalize_fleet_dataframe(df_sample, "sample_fleet_data.xlsx")
        st.session_state.fleet_df = norm
        st.session_state.upload_errors = []
        st.session_state.uploaded_summary = [f"sample_fleet_data.xlsx: Loaded {len(norm)} rows ✅"]
        st.rerun()

    # Process uploaded files
    if uploaded_files:
        all_frames = []
        errors = []
        summary = []
        for f in uploaded_files:
            try:
                raw_df = read_excel_safely(f)
                norm_df = normalize_fleet_dataframe(raw_df, f.name)
                if norm_df.empty:
                    errors.append(
                        f"{f.name}: sheet me koi readable rows nahi mile. Please check file blank/protected to nahi hai."
                    )
                else:
                    all_frames.append(norm_df)
                    summary.append(f"{f.name}: {len(norm_df)} closed trips parsed ✅")
            except Exception as e:
                errors.append(f"{f.name}: {str(e)}")

        st.session_state.upload_errors = errors
        st.session_state.uploaded_summary = summary
        if all_frames:
            st.session_state.fleet_df = pd.concat(all_frames, ignore_index=True)
        else:
            st.session_state.fleet_df = pd.DataFrame()

    # Show error box exactly like screenshot if errors exist
    if st.session_state.upload_errors:
        err_text = " | ".join(st.session_state.upload_errors)
        st.markdown(
            f'<div class="upload-error-box">{err_text}</div>',
            unsafe_allow_html=True,
        )

    if st.session_state.uploaded_summary:
        for msg in st.session_state.uploaded_summary:
            st.success(msg)

# =============================================================================
# PREPARE AGGREGATIONS
# =============================================================================
df_all: pd.DataFrame = st.session_state.fleet_df

if not df_all.empty:
    total_trips = len(df_all)
    on_time_trips = int(df_all["Is_On_Time"].sum())
    delay_trips = int(df_all["Is_Delay"].sum())
    delay_pct = (delay_trips / total_trips * 100.0) if total_trips else 0.0
    perf_pct = (on_time_trips / total_trips * 100.0) if total_trips else 0.0

    branch_agg = (
        df_all.groupby("Branch", as_index=False)
        .agg(
            Total=("Trip_ID", "count"),
            On_Time=("Is_On_Time", "sum"),
            Delay=("Is_Delay", "sum"),
        )
    )
    branch_agg["On_Time"] = branch_agg["On_Time"].astype(int)
    branch_agg["Delay"] = branch_agg["Delay"].astype(int)
    branch_agg["Delay %"] = (branch_agg["Delay"] / branch_agg["Total"] * 100).round(1)
    branch_agg["Perf %"] = (branch_agg["On_Time"] / branch_agg["Total"] * 100).round(1)
    branch_agg = branch_agg.sort_values(by="Perf %", ascending=True).reset_index(drop=True)
else:
    total_trips = 0
    on_time_trips = 0
    delay_trips = 0
    delay_pct = 0.0
    perf_pct = 0.0
    branch_agg = pd.DataFrame(columns=["Branch", "Total", "On_Time", "Delay", "Delay %", "Perf %"])


def df_to_excel_bytes(df_export: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_export.to_excel(writer, index=False, sheet_name="FleetData")
    return buf.getvalue()


# =============================================================================
# PAGE RENDERERS
# =============================================================================
active = st.session_state.active_page

# Slow-motion wrapper key based on nav click
st.markdown(
    f'<div style="animation: slowPageEnter 0.85s cubic-bezier(0.16, 1, 0.3, 1) both;">',
    unsafe_allow_html=True,
)

# ---------- TOP KPI ROW (VISIBLE ON OVERVIEW & BRANCH) ----------
if active in ("Overview", "Branch Wise Performance"):
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Closed Trips</div><div class="kpi-value">{total_trips}</div></div>',
        unsafe_allow_html=True,
    )
    k2.markdown(
        f'<div class="kpi-card"><div class="kpi-label">On Time</div><div class="kpi-value" style="color:#10b981;">{on_time_trips}</div></div>',
        unsafe_allow_html=True,
    )
    k3.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Delay</div><div class="kpi-value" style="color:#ef4444;">{delay_trips}</div></div>',
        unsafe_allow_html=True,
    )
    k4.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Delay %</div><div class="kpi-value" style="color:#f59e0b;">{delay_pct:.1f}%</div></div>',
        unsafe_allow_html=True,
    )
    k5.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Performance %</div><div class="kpi-value" style="color:#4f46e5;">{perf_pct:.1f}%</div></div>',
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

if df_all.empty and active in ("Overview", "Charts", "Branch Wise Performance", "Action Plan", "AI Analysis", "Vehicle Utilisation"):
    st.info("No data uploaded yet. Upar se Excel/CSV files upload karein ya **⚡ Load Sample Data** par click karein.")

# ---------- OVERVIEW ----------
elif active == "Overview":
    st.subheader("📊 Fleet Performance Overview")
    c1, c2 = st.columns(2)
    with c1:
        top_bad = branch_agg.head(8)
        fig = px.bar(
            top_bad,
            x="Delay %",
            y="Branch",
            orientation="h",
            title="Highest Delay % Branches",
            color="Delay %",
            color_continuous_scale=["#10b981", "#f59e0b", "#ef4444"],
            template=T["plot_template"],
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color=T["text"],
            margin=dict(l=10, r=10, t=42, b=10),
            height=360,
        )
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        pie_df = pd.DataFrame(
            {"Category": ["On Time", "Delay"], "Count": [on_time_trips, delay_trips]}
        )
        fig2 = px.pie(
            pie_df,
            names="Category",
            values="Count",
            hole=0.55,
            title="On-Time vs Delayed Trips",
            color="Category",
            color_discrete_map={"On Time": "#10b981", "Delay": "#ef4444"},
            template=T["plot_template"],
        )
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            font_color=T["text"],
            margin=dict(l=10, r=10, t=42, b=10),
            height=360,
        )
        st.plotly_chart(fig2, use_container_width=True)

# ---------- CHARTS ----------
elif active == "Charts":
    st.subheader("📈 Fleet Visual Analytics")
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(
            branch_agg.sort_values("Total", ascending=False).head(12),
            x="Branch",
            y=["On_Time", "Delay"],
            barmode="stack",
            title="Branch Wise On-Time vs Delay",
            template=T["plot_template"],
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color=T["text"],
            height=400,
        )
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        fig2 = px.scatter(
            branch_agg,
            x="Total",
            y="Perf %",
            size="Total",
            color="Delay %",
            hover_name="Branch",
            title="Volume vs Performance %",
            color_continuous_scale="Viridis",
            template=T["plot_template"],
        )
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color=T["text"],
            height=400,
        )
        st.plotly_chart(fig2, use_container_width=True)

# ---------- BRANCH WISE PERFORMANCE (SCREENSHOT TABLE) ----------
elif active == "Branch Wise Performance":
    with st.container(border=True):
        head_l, head_r = st.columns([4, 1])
        with head_l:
            st.subheader("Branch Wise Performance")
        with head_r:
            st.download_button(
                "⬇ Excel",
                data=df_to_excel_bytes(branch_agg),
                file_name="branch_wise_performance.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

        search_query = st.text_input(
            "Search",
            placeholder="Search branch / controlling staff only...",
            label_visibility="collapsed",
            key="branch_search",
        )

        filtered = branch_agg.copy()
        if search_query.strip():
            q = search_query.strip().lower()
            filtered = filtered[filtered["Branch"].str.lower().str.contains(q, na=False)]

        display_df = filtered.rename(columns={"On_Time": "On Time"})[
            ["Branch", "Total", "On Time", "Delay", "Delay %", "Perf %"]
        ]
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            height=460,
        )

# ---------- ACTION PLAN ----------
elif active == "Action Plan":
    st.subheader("🎯 Branch Action Plan")
    risky = branch_agg[branch_agg["Delay %"] >= 15.0].copy()
    if risky.empty:
        st.success("Sab branches 15% se kam delay par hain. Koi urgent action plan nahi chahiye! 🎉")
    else:
        for _, row in risky.iterrows():
            severity = "🔴 High" if row["Delay %"] >= 30 else "🟠 Medium"
            st.markdown(
                f"""
                <div class="kpi-card" style="margin-bottom: 12px;">
                  <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div style="font-size:17px; font-weight:700;">{row['Branch']}</div>
                    <div style="font-size:14px; font-weight:700; color:#ef4444;">{severity} — Delay {row['Delay %']:.1f}%</div>
                  </div>
                  <div style="font-size:13px; color:{T['muted']}; margin-top:6px;">
                    Total Trips: <b>{row['Total']}</b> | Delayed: <b>{row['Delay']}</b> | On Time: <b>{row['On_Time']}</b> | Perf: <b>{row['Perf %']:.1f}%</b>
                  </div>
                  <div style="font-size:13px; margin-top:8px;">
                    <b>Recommended Action:</b> Route audit karein, dispatch buffer time badhayein, aur late-night loading slots review karein.
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

# ---------- AI ANALYSIS ----------
elif active == "AI Analysis":
    st.subheader("✨ Automated AI Fleet Analysis")
    if not branch_agg.empty:
        best = branch_agg.sort_values("Perf %", ascending=False).iloc[0]
        worst = branch_agg.sort_values("Perf %", ascending=True).iloc[0]
        avg_perf = branch_agg["Perf %"].mean()

        st.markdown(
            f"""
            <div class="kpi-card" style="margin-bottom:14px;">
              <div style="font-size:16px; font-weight:700; margin-bottom:8px;">Executive Summary</div>
              <ul style="line-height:1.8; margin-left:-12px;">
                <li><b>Overall Performance:</b> {perf_pct:.1f}% trips on-time hain (Avg Branch Perf: {avg_perf:.1f}%).</li>
                <li><b>Top Performing Branch/Staff:</b> {best['Branch']} ({best['Perf %']:.1f}% on-time, {best['Total']} trips).</li>
                <li><b>Needs Immediate Attention:</b> {worst['Branch']} ({worst['Delay %']:.1f}% delayed, {worst['Delay']} late trips).</li>
                <li><b>Delay Concentration:</b> Top 20% delayed branches total delays ka major share hold karte hain.</li>
              </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.info("Analysis ke liye pehle data upload karein.")

# ---------- VEHICLE UTILISATION ----------
elif active == "Vehicle Utilisation":
    st.subheader("🚚 Vehicle Utilisation")
    if not df_all.empty:
        veh_agg = (
            df_all.groupby("Vehicle", as_index=False)
            .agg(
                Trips=("Trip_ID", "count"),
                Total_KM=("Distance_KM", "sum"),
                Avg_Delay=("Delay", "mean"),
                Delayed=("Is_Delay", "sum"),
            )
            .sort_values("Trips", ascending=False)
        )
        veh_agg["Avg_Delay"] = veh_agg["Avg_Delay"].round(2)
        veh_agg["Total_KM"] = veh_agg["Total_KM"].round(1)

        st.download_button(
            "⬇ Export Vehicle Utilisation Excel",
            data=df_to_excel_bytes(veh_agg),
            file_name="vehicle_utilisation.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.dataframe(veh_agg, use_container_width=True, hide_index=True)

        fig_v = px.bar(
            veh_agg.head(12),
            x="Vehicle",
            y="Trips",
            color="Total_KM",
            title="Top Vehicles by Trips & KM",
            color_continuous_scale="Blues",
            template=T["plot_template"],
        )
        fig_v.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color=T["text"],
            height=380,
        )
        st.plotly_chart(fig_v, use_container_width=True)
    else:
        st.info("Vehicle utilisation dekhne ke liye data upload karein.")

st.markdown("</div>", unsafe_allow_html=True)
