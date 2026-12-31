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
from typing import Dict, List, Optional, Tuple

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Fleet Dashboard",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Light Aurora Styling for Streamlit Chrome & Upload Bar ----------
st.markdown(
    """
    <style>
      #MainMenu,
      footer,
      header[data-testid="stHeader"],
      [data-testid="stToolbar"],
      [data-testid="stSidebar"] {
        display: none !important;
      }
      .stApp,
      [data-testid="stAppViewContainer"],
      section[data-testid="stMain"] {
        background:
          radial-gradient(circle at 12% 14%, rgba(96,165,250,0.34), transparent 38%),
          radial-gradient(circle at 86% 18%, rgba(167,139,250,0.28), transparent 40%),
          radial-gradient(circle at 72% 88%, rgba(45,212,191,0.26), transparent 42%),
          linear-gradient(135deg, #e8f0fe 0%, #f1f5fb 48%, #e6eef9 100%) !important;
        color: #17233b !important;
        overflow-x: hidden !important;
      }
      .block-container,
      section[data-testid="stMain"] .block-container {
        padding: 10px 14px 4px !important;
        margin: 0 !important;
        max-width: 100% !important;
        width: 100% !important;
      }
      [data-testid="stExpander"] {
        background: rgba(255,255,255,0.78) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border: 1px solid rgba(255,255,255,0.85) !important;
        border-radius: 14px !important;
        box-shadow: 0 8px 24px -12px rgba(23,35,59,0.16) !important;
        margin-bottom: 8px !important;
      }
      [data-testid="stExpander"] summary,
      [data-testid="stExpander"] summary *,
      [data-testid="stExpander"] label,
      [data-testid="stExpander"] p,
      [data-testid="stExpander"] span,
      [data-testid="stExpander"] small {
        color: #17233b !important;
      }
      [data-testid="stFileUploader"] section {
        background: rgba(241,245,249,0.88) !important;
        border: 1px dashed rgba(37,99,235,0.45) !important;
        border-radius: 12px !important;
      }
      [data-testid="stFileUploader"] section * {
        color: #1e293b !important;
      }
      [data-testid="stFileUploader"] button {
        background: linear-gradient(135deg,#2563eb,#0284c7) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
      }
      div.stButton > button {
        width: 100% !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        font-size: 13px !important;
        padding: 0.45rem 0.9rem !important;
        border: 1px solid rgba(229,72,77,0.28) !important;
        background: rgba(255,235,238,0.94) !important;
        color: #b4232b !important;
      }
      div.stButton > button:hover {
        filter: brightness(0.96);
      }
      iframe {
        width: 100% !important;
        border: none !important;
        border-radius: 16px !important;
        display: block !important;
        box-shadow: 0 12px 32px -16px rgba(15,23,42,0.22) !important;
      }
      @media (max-width: 680px) {
        .block-container,
        section[data-testid="stMain"] .block-container {
          padding: 8px 6px 2px !important;
        }
        iframe {
          border-radius: 12px !important;
        }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Column Alias Mapping & Pure-Python Parsing ----------
CTRL_BRANCH_ALIASES: List[str] = [
    "controlling staff name",
    "controling staff name",
    "controlling staff",
    "controling staff",
    "controlling person name",
    "controlling person",
    "controlling name",
    "controlling branch",
    "controlling",
]

FINAL_TOUCH_ALIASES: List[str] = [
    "final touching reporting date and time",
    "final touching reporting date time",
    "final touching reporting date",
    "final touching reported date and time",
    "final touching reported date time",
    "final touching reporting",
    "final touching date and time",
    "final touching date time",
    "final touching date",
    "final touching time",
    "final touching",
]

LATE_HRS_ALIASES: List[str] = [
    "late hrs",
    "late hr",
    "late hours",
    "late hour",
    "latehrs",
    "delay hrs",
    "delay hr",
    "delay hours",
    "delay hour",
    "late time",
    "late duration",
]

ALIAS: Dict[str, List[str]] = {
    "client": ["client", "client name", "customer", "customer name", "party", "party name", "account"],
    "branch": [
        *CTRL_BRANCH_ALIASES,
        "branch name",
        "branch",
        "origin branch",
        "origin",
        "from",
        "ro",
        "hub",
        "location",
    ],
    "foreman": [
        "foreman name",
        "forman name",
        "foreman",
        "forman",
        "supervisor",
        "incharge",
        "driver name",
        "driver",
        "staff",
    ],
    "route": ["route", "route name", "lane", "corridor"],
    "from": ["from", "origin", "source"],
    "to": ["to", "destination", "dest"],
    "tripId": ["trip id", "tripid", "consignment no", "docket no", "lr no", "challan", "cn no"],
    "vehicle": ["vehicle number", "vehicle no", "vehicle", "truck number", "truck no", "lorry no", "lorry", "reg no", "rc no"],
    "planned": ["planned arrival", "planned time", "expected arrival", "eta", "plan arrival"],
    "actual": ["actual arrival", "actual time", "arrival time", "ata", "actual delivery"],
    "status": ["trip status", "status"],
    "reason": ["delay reason", "reason", "remarks", "tracking remark", "tracking remarks", "remark"],
    "late_hrs": LATE_HRS_ALIASES,
    "delay_min": ["delay min", "delay minutes", "delay mins"],
    "final_touch": FINAL_TOUCH_ALIASES,
}

BLANK_MARKERS = {"", "-", "--", "---", "na", "n/a", "nan", "nat", "none", "null", "nil", "blank"}
NOT_REPORTED_MARKERS = BLANK_MARKERS | {
    "0", "0.0", "00:00", "0:00", "00:00:00",
    "pending", "not reported", "in transit", "in-transit", "running", "open", "tbd",
}

DATE_PATTERN = re.compile(
    r"(?:\b\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}\b"
    r"|\b\d{4}[-/.]\d{1,2}[-/.]\d{1,2}\b"
    r"|\b\d{1,2}[-\s](?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*[-\s,]+\d{2,4}\b"
    r"|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{1,2}[,\s]+\d{2,4}\b)",
    re.I,
)
TIME_PATTERN = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:am|pm)?\b", re.I)

DELAY_KEYWORDS = (
    "delay", "late", "breakdown", "jam", "leak",
    "rest", "tyre", "rain", "congestion", "sickness",
)

HEADER_HINT_WORDS = {
    w
    for vals in ALIAS.values()
    for phrase in vals
    for w in phrase.split()
    if len(w) >= 2
}

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMA_VERSION = 5
SHARED_BACKUP_PATH = os.path.join(tempfile.gettempdir(), "fleet_dashboard_niteshapp_state_v5.json")
STATE_LOCK = threading.Lock()


def norm(s: object) -> str:
    raw = str(s if s is not None else "").strip().lower()
    raw = re.sub(r"[_.\-:()]+", " ", raw)
    return re.sub(r"\s+", " ", raw).strip()


def norm_amp(s: object) -> str:
    raw = norm(s).replace("&", " and ").replace("/", " ")
    raw = re.sub(r"\bdt\b", "date", raw)
    return re.sub(r"\s+", " ", raw).strip()


def find_ctrl_branch_key(keys: List[str]) -> Optional[str]:
    norm_keys = [(k, norm(k)) for k in keys]
    for a in CTRL_BRANCH_ALIASES:
        for orig, nk in norm_keys:
            if nk == a:
                return orig
    for a in CTRL_BRANCH_ALIASES:
        if a == "controlling":
            continue
        for orig, nk in norm_keys:
            if a in nk:
                return orig
    return None


def find_final_touch_key(keys: List[str]) -> Optional[str]:
    skip_words = ("remark", "reason", "status", "location", "hub", "branch", "place", "city")
    norm_keys = [(k, norm_amp(k)) for k in keys]
    for a in FINAL_TOUCH_ALIASES:
        for orig, nk in norm_keys:
            if any(sw in nk for sw in skip_words):
                continue
            if nk == a:
                return orig
    for a in FINAL_TOUCH_ALIASES:
        for orig, nk in norm_keys:
            if any(sw in nk for sw in skip_words):
                continue
            if a in nk:
                return orig
    return None


def find_late_hrs_key(keys: List[str]) -> Optional[str]:
    skip_words = ("reason", "remark", "flag", "status", "comment")
    norm_keys = [(k, norm(k)) for k in keys]
    for a in LATE_HRS_ALIASES:
        for orig, nk in norm_keys:
            if any(sw in nk for sw in skip_words):
                continue
            if nk == a:
                return orig
    for a in LATE_HRS_ALIASES:
        for orig, nk in norm_keys:
            if any(sw in nk for sw in skip_words):
                continue
            if a in nk:
                return orig
    for orig, nk in norm_keys:
        if nk == "late":
            return orig
    return None


def get_val(row: Dict[str, object], key: str) -> str:
    wanted = ALIAS.get(key, [])
    norm_keys = [(k, norm(k)) for k in row.keys()]
    for a in wanted:
        for orig, nk in norm_keys:
            if key == "foreman" and ("controlling" in nk or "controling" in nk):
                continue
            if nk == a:
                v = row.get(orig, "")
                if str(v if v is not None else "").strip() != "":
                    return str(v).strip()
    for a in wanted:
        pat = re.compile(r"\b" + re.escape(a) + r"\b") if len(a) <= 3 else None
        for orig, nk in norm_keys:
            if key == "foreman" and ("controlling" in nk or "controling" in nk):
                continue
            matched = bool(pat.search(nk)) if pat else (a in nk)
            if matched:
                v = row.get(orig, "")
                if str(v if v is not None else "").strip() != "":
                    return str(v).strip()
    return ""


def parse_time(v: object) -> Optional[int]:
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    if re.fullmatch(r"\d+(\.\d+)?", s):
        num = float(s)
        if 0 <= num < 1:
            return round(num * 1440) % 1440
        if num >= 1:
            frac = num - int(num)
            if frac > 0.0001:
                return round(frac * 1440) % 1440
            return None
    m = re.search(r"(\d{1,2}):(\d{2})(?::\d{2})?\s*(am|pm)?", s.lower())
    if not m:
        return None
    h, mn, ap = int(m.group(1)), int(m.group(2)), m.group(3)
    if mn < 0 or mn > 59:
        return None
    if ap == "pm":
        if h > 12:
            return None
        if h < 12:
            h += 12
    elif ap == "am":
        if h > 12:
            return None
        if h == 12:
            h = 0
    elif h > 23:
        return None
    return h * 60 + mn


def parse_positive_num(v: str) -> Optional[float]:
    if not v:
        return None
    m = re.search(r"-?\d+(\.\d+)?", str(v).replace(",", ""))
    if not m:
        return None
    val = float(m.group(0))
    return val if val > 0 else None


def delay_minutes(planned: Optional[int], actual: Optional[int]) -> Optional[int]:
    if planned is None or actual is None:
        return None
    diff = actual - planned
    if diff < -720:
        diff += 1440
    if diff > 720:
        diff -= 1440
    return diff if diff > 0 else 0


def normalize_ft_display(raw_val: object) -> str:
    s = str(raw_val if raw_val is not None else "").strip()
    if not s:
        return ""
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        num = float(s)
        if 30000 <= num <= 90000:
            total_secs = round(num * 86400)
            dt = datetime(1899, 12, 30) + timedelta(seconds=total_secs)
            if (total_secs % 86400) != 0:
                return dt.strftime("%d-%m-%Y %H:%M")
            return dt.strftime("%d-%m-%Y")
    return s


def is_final_touch_reported(raw_val: str) -> bool:
    s = normalize_ft_display(raw_val)
    low = s.lower()
    if low in NOT_REPORTED_MARKERS:
        return False
    if re.match(r"^(?:1899-12-30|1900-01-00)\s+00:00(?::00)?$", low):
        return False
    if re.fullmatch(r"0{1,2}:0{2}(?::0{2})?", low):
        return False
    if TIME_PATTERN.search(s):
        return True
    if DATE_PATTERN.search(s):
        return True
    return False


def is_late_hrs_delayed(raw_val: str) -> bool:
    s = str(raw_val if raw_val is not None else "").strip()
    low = s.lower()
    if low in BLANK_MARKERS:
        return False
    if re.match(r"^(?:1899-12-30|1900-01-00)\s+00:00(?::00)?$", low):
        return False
    if low in {"on time", "ontime", "on-time", "no delay", "no", "ok", "nil", "zero"}:
        return False
    if low.startswith("-") and re.search(r"\d", low):
        return False
    tm = re.search(r"(\d+):(\d{2})(?::(\d{2}))?", low)
    if tm:
        h, m, sec = int(tm.group(1)), int(tm.group(2)), int(tm.group(3) or 0)
        dm = re.match(r"^(\d{4})-(\d{2})-(\d{2})\s+", low)
        if dm and dm.group(0).startswith("1900-01-"):
            day_num = int(dm.group(3))
            return (day_num > 0) or (h > 0 or m > 0 or sec > 0)
        return (h > 0) or (m > 0) or (sec > 0)
    nums = re.findall(r"\d+(?:\.\d+)?", low.replace(",", ""))
    if nums:
        return any(float(n) > 0 for n in nums)
    return False


def check_fallback_delayed(delay: Optional[int], status: str, reason: str) -> bool:
    if delay is not None and delay > 0:
        return True
    txt = f"{status} {reason}".lower()
    return any(k in txt for k in DELAY_KEYWORDS)


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _col_letter_to_idx(ref: str, fallback: int) -> int:
    letters = "".join(ch for ch in ref if ch.isalpha())
    if not letters:
        return fallback
    idx = 0
    for ch in letters.upper():
        idx = idx * 26 + (ord(ch) - 64)
    return max(0, idx - 1)


def _classify_num_fmt(fmt_id: int, custom_fmts: Dict[int, str]) -> str:
    if fmt_id in {14, 15, 16, 17, 27, 28, 29, 30, 31, 34, 36, 50, 51, 52, 53, 54, 55, 56, 57, 58}:
        return "date"
    if fmt_id in {18, 19, 20, 21, 32, 33, 35, 45, 46, 47}:
        return "time"
    if fmt_id == 22:
        return "datetime"
    code = custom_fmts.get(fmt_id, "")
    if not code:
        return "number"
    first_section = code.split(";", 1)[0].lower()
    cleaned = re.sub(r'"[^"]*"', "", first_section)
    cleaned = re.sub(r"\\.", "", cleaned)
    cleaned = re.sub(
        r"\[[^\]]*\]",
        lambda m: m.group(0) if re.fullmatch(r"\[(?:h+|m+|s+)\]", m.group(0)) else "",
        cleaned,
    )
    has_date = bool(re.search(r"[yd]", cleaned))
    has_time = bool(re.search(r"(?:h|s|am/pm|\[h+\]|\[m+\])", cleaned))
    if has_date and has_time:
        return "datetime"
    if has_date:
        return "date"
    if has_time:
        return "time"
    return "number"


def _format_excel_num(val_float: float, fmt_kind: str) -> str:
    if fmt_kind == "time":
        total_mins = round(abs(val_float) * 1440)
        sign = "-" if val_float < 0 else ""
        return f"{sign}{total_mins // 60:02d}:{total_mins % 60:02d}"
    if fmt_kind in ("date", "datetime") and 1 <= val_float <= 90000:
        total_secs = round(val_float * 86400)
        dt = datetime(1899, 12, 30) + timedelta(seconds=total_secs)
        has_clock = (total_secs % 86400) != 0
        if fmt_kind == "datetime" or has_clock:
            return dt.strftime("%d-%m-%Y %H:%M")
        return dt.strftime("%d-%m-%Y")
    if abs(val_float - round(val_float)) < 1e-9:
        return str(int(round(val_float)))
    return f"{val_float:.4f}".rstrip("0").rstrip(".")


def _parse_styles(zf: zipfile.ZipFile, names_map: Dict[str, str]) -> Tuple[Dict[int, str], List[int]]:
    custom_fmts: Dict[int, str] = {}
    cell_xfs: List[int] = []
    if "xl/styles.xml" not in names_map:
        return custom_fmts, cell_xfs
    try:
        sroot = ET.fromstring(zf.read(names_map["xl/styles.xml"]))
        for elem in sroot:
            etag = _local_tag(elem.tag)
            if etag == "numFmts":
                for nf in elem:
                    if _local_tag(nf.tag) == "numFmt":
                        fid = nf.attrib.get("numFmtId", "")
                        if fid.isdigit():
                            custom_fmts[int(fid)] = nf.attrib.get("formatCode", "")
            elif etag == "cellXfs":
                for xf in elem:
                    if _local_tag(xf.tag) == "xf":
                        fid = xf.attrib.get("numFmtId", "0")
                        cell_xfs.append(int(fid) if fid.isdigit() else 0)
    except Exception:
        return {}, []
    return custom_fmts, cell_xfs


def _rows_to_dicts(grid: List[List[str]]) -> List[Dict[str, str]]:
    if not grid:
        return []
    header_idx = None
    fallback_idx = None
    for i, row in enumerate(grid[:12]):
        non_empty = [c.strip() for c in row if str(c).strip()]
        if len(non_empty) >= 2:
            if fallback_idx is None:
                fallback_idx = i
            joined_tokens = {tok for cell in non_empty for tok in norm(cell).split()}
            if len(joined_tokens & HEADER_HINT_WORDS) >= 2:
                header_idx = i
                break
    if header_idx is None:
        header_idx = fallback_idx if fallback_idx is not None else 0

    raw_headers = grid[header_idx]
    headers: List[str] = []
    seen: Dict[str, int] = {}
    for c_i, h in enumerate(raw_headers):
        name = str(h).strip() or f"col_{c_i + 1}"
        count = seen.get(name, 0) + 1
        seen[name] = count
        headers.append(name if count == 1 else f"{name}_{count}")

    out: List[Dict[str, str]] = []
    for row in grid[header_idx + 1 :]:
        if not any(str(c).strip() for c in row):
            continue
        rec: Dict[str, str] = {}
        for c_i, h in enumerate(headers):
            rec[h] = str(row[c_i]).strip() if c_i < len(row) else ""
        out.append(rec)
    return out


def parse_xlsx_stdlib(data: bytes) -> List[Dict[str, str]]:
    all_dicts: List[Dict[str, str]] = []
    with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
        names_map = {n.lower(): n for n in zf.namelist()}
        custom_fmts, cell_xfs = _parse_styles(zf, names_map)

        shared_strings: List[str] = []
        if "xl/sharedstrings.xml" in names_map:
            root = ET.fromstring(zf.read(names_map["xl/sharedstrings.xml"]))
            for si in root:
                if _local_tag(si.tag) != "si":
                    continue
                parts: List[str] = []
                for child in si:
                    ctag = _local_tag(child.tag)
                    if ctag == "t":
                        parts.append(child.text or "")
                    elif ctag == "r":
                        for rchild in child:
                            if _local_tag(rchild.tag) == "t":
                                parts.append(rchild.text or "")
                shared_strings.append("".join(parts))

        sheet_entries: List[Tuple[int, str]] = []
        for low, orig in names_map.items():
            m = re.fullmatch(r"xl/worksheets/sheet(\d*)\.xml", low)
            if m:
                sheet_entries.append((int(m.group(1) or 0), orig))
        sheet_entries.sort(key=lambda x: x[0])

        for _, sname in sheet_entries:
            root = ET.fromstring(zf.read(sname))
            grid: List[List[str]] = []
            max_cols = 0
            for elem in root.iter():
                if _local_tag(elem.tag) != "row":
                    continue
                cell_map: Dict[int, str] = {}
                next_col = 0
                for c in elem:
                    if _local_tag(c.tag) != "c":
                        continue
                    col_i = _col_letter_to_idx(c.attrib.get("r", ""), next_col)
                    next_col = col_i + 1
                    ctype = c.attrib.get("t", "")
                    style_attr = c.attrib.get("s", "")
                    val_text = ""
                    if ctype == "inlineStr":
                        for sub in c.iter():
                            if _local_tag(sub.tag) == "t" and sub.text:
                                val_text += sub.text
                    else:
                        v_raw = ""
                        for sub in c:
                            if _local_tag(sub.tag) == "v" and sub.text is not None:
                                v_raw = sub.text
                                break
                        if ctype == "s":
                            try:
                                val_text = shared_strings[int(v_raw)]
                            except (ValueError, IndexError):
                                val_text = ""
                        elif ctype == "b":
                            val_text = "TRUE" if v_raw == "1" else "FALSE"
                        elif ctype in ("", "n") and v_raw != "":
                            try:
                                num_val = float(v_raw)
                                fmt_id = 0
                                if style_attr.isdigit():
                                    s_idx = int(style_attr)
                                    if 0 <= s_idx < len(cell_xfs):
                                        fmt_id = cell_xfs[s_idx]
                                fmt_kind = _classify_num_fmt(fmt_id, custom_fmts)
                                val_text = _format_excel_num(num_val, fmt_kind)
                            except ValueError:
                                val_text = v_raw
                        else:
                            val_text = v_raw
                    cell_map[col_i] = val_text
                    if col_i + 1 > max_cols:
                        max_cols = col_i + 1
                if cell_map:
                    row_list = [cell_map.get(i, "") for i in range(max_cols)]
                    grid.append(row_list)
            for r in grid:
                if len(r) < max_cols:
                    r.extend([""] * (max_cols - len(r)))
            all_dicts.extend(_rows_to_dicts(grid))
    return all_dicts


def parse_csv_bytes(data: bytes) -> List[Dict[str, str]]:
    text = ""
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if not text.strip():
        return []
    reader = csv.reader(io.StringIO(text))
    grid = [list(r) for r in reader if any(str(c).strip() for c in r)]
    return _rows_to_dicts(grid)


def parse_pandas_fallback(data: bytes, filename: str) -> List[Dict[str, str]]:
    import pandas as pd  # noqa: PLC0415

    sheets = pd.read_excel(io.BytesIO(data), sheet_name=None, dtype=str)
    out: List[Dict[str, str]] = []
    for df in sheets.values():
        df = df.fillna("")
        for rec in df.to_dict(orient="records"):
            out.append({str(k): str(v).strip() for k, v in rec.items()})
    return out


def parse_file_bytes(
    data: bytes, filename: str
) -> Tuple[List[Dict[str, object]], Optional[str], Dict[str, str]]:
    low = filename.lower()
    raw_dicts: List[Dict[str, str]] = []
    try:
        if low.endswith(".csv"):
            raw_dicts = parse_csv_bytes(data)
        elif low.endswith(".xlsx") or low.endswith(".xlsm"):
            try:
                raw_dicts = parse_xlsx_stdlib(data)
            except Exception:
                raw_dicts = parse_pandas_fallback(data, filename)
        elif low.endswith(".xls"):
            raw_dicts = parse_pandas_fallback(data, filename)
        else:
            return [], f"Unsupported format: {filename}", {}
    except Exception as exc:
        return [], f"{filename} read error ({exc}). Please save as .xlsx or .csv.", {}

    cleaned, meta = clean_rows(raw_dicts)
    if not cleaned:
        skipped = int(meta.get("skipped_transit", "0") or 0)
        if skipped > 0:
            return (
                [],
                f"{filename}: sabhi {skipped} rows In-Transit hain (Final Touching date/time mention nahi hai), isliye exclude ki gayi.",
                meta,
            )
        return [], f"{filename} mein valid closed trip rows nahi mile.", meta
    return cleaned, None, meta


def clean_rows(raw: List[Dict[str, str]]) -> Tuple[List[Dict[str, object]], Dict[str, str]]:
    out: List[Dict[str, object]] = []
    skipped_transit = 0
    meta: Dict[str, str] = {"branch": "", "final_touch": "", "late_hrs": "", "skipped_transit": "0"}
    if raw:
        sample_keys = list(raw[0].keys())
        meta["branch"] = find_ctrl_branch_key(sample_keys) or ""
        meta["final_touch"] = find_final_touch_key(sample_keys) or ""
        meta["late_hrs"] = find_late_hrs_key(sample_keys) or ""

    for x in raw:
        keys = list(x.keys())
        trip_id = get_val(x, "tripId")
        client = get_val(x, "client") or "Unknown"
        from_val = get_val(x, "from")
        to_val = get_val(x, "to")
        route_val = get_val(x, "route") or (f"{from_val} → {to_val}" if from_val and to_val else "Unknown")
        vehicle = (get_val(x, "vehicle") or "Unassigned").upper()

        if not (trip_id or client != "Unknown" or vehicle != "UNASSIGNED" or route_val != "Unknown"):
            continue

        status = get_val(x, "status")

        # Rule 1: Keep ONLY Trip Closed rows (exclude In-Transit completely)
        ft_key = find_final_touch_key(keys)
        if ft_key is not None:
            raw_ft = normalize_ft_display(x.get(ft_key, ""))
            is_closed = is_final_touch_reported(raw_ft)
            final_touching = raw_ft if is_closed else ""
        else:
            final_touching = ""
            is_closed = bool(re.search(r"complete|closed|delivered|reported", status, re.I))

        if not is_closed:
            skipped_transit += 1
            continue

        planned = parse_time(get_val(x, "planned"))
        actual = parse_time(get_val(x, "actual"))
        reason = get_val(x, "reason")

        # Rule 2: Delay Trip when Late Hrs time is mentioned (blank/0/negative = On-Time)
        late_key = find_late_hrs_key(keys)
        delay_min_num = parse_positive_num(get_val(x, "delay_min"))
        if late_key is not None:
            raw_late = str(x.get(late_key) or "").strip()
            has_late_hrs = is_late_hrs_delayed(raw_late)
            late_hrs_display = raw_late if has_late_hrs else ""
            is_delayed = has_late_hrs
            delay = None
        else:
            delay = delay_minutes(planned, actual)
            if delay is None and delay_min_num is not None:
                delay = round(delay_min_num)
            is_delayed = check_fallback_delayed(delay, status, reason)
            late_hrs_display = f"{delay} min" if (is_delayed and delay) else ""

        # Rule 3: Branch = Controlling Staff Name
        ctrl_key = find_ctrl_branch_key(keys)
        if ctrl_key is not None:
            raw_ctrl = x.get(ctrl_key)
            branch = (str(raw_ctrl).strip() if raw_ctrl is not None else "") or "Unassigned"
        else:
            branch = get_val(x, "branch") or from_val or "Unknown"

        foreman = get_val(x, "foreman") or "Unassigned"
        delay_label = reason or late_hrs_display or ("Delayed" if is_delayed else "")

        out.append(
            {
                "tripId": trip_id,
                "client": client,
                "branch": branch,
                "foreman": foreman,
                "route": route_val,
                "vehicle": vehicle,
                "status": status,
                "finalTouching": final_touching,
                "lateHrs": late_hrs_display,
                "reason": delay_label,
                "delay": delay,
                "isClosed": True,
                "isDelayed": is_delayed,
            }
        )

    meta["skipped_transit"] = str(skipped_transit)
    return out, meta


def key_of(r: Dict[str, object]) -> str:
    tid = str(r.get("tripId", "")).strip()
    if tid:
        return f"ID:{tid}"
    return (
        f"ROW:{r.get('client','')}|{r.get('branch','')}|{r.get('route','')}"
        f"|{r.get('vehicle','')}|{r.get('foreman','')}|{r.get('finalTouching','')}|{r.get('lateHrs','')}"
    )


def merge_rows(base: List[Dict[str, object]], incoming: List[Dict[str, object]]) -> List[Dict[str, object]]:
    merged: List[Dict[str, object]] = list(base)
    index_map = {key_of(r): i for i, r in enumerate(merged)}
    for r in incoming:
        k = key_of(r)
        if k in index_map:
            merged[index_map[k]] = r
        else:
            index_map[k] = len(merged)
            merged.append(r)
    return merged


def find_repo_data_file() -> Optional[str]:
    try:
        entries = os.listdir(DATA_DIR)
    except OSError:
        return None
    low_map = {f.lower(): os.path.join(DATA_DIR, f) for f in entries}
    for pref in ("data.xlsx", "data.xls", "data.csv"):
        if pref in low_map and os.path.isfile(low_map[pref]):
            return low_map[pref]

    candidates: List[Tuple[float, str]] = []
    for f in entries:
        low = f.lower()
        if f.startswith("~$"):
            continue
        if low.endswith((".xlsx", ".xlsm", ".xls", ".csv")):
            full = os.path.join(DATA_DIR, f)
            if os.path.isfile(full):
                try:
                    candidates.append((os.path.getmtime(full), full))
                except OSError:
                    pass
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def save_backup(state: Dict[str, object]) -> None:
    try:
        with open(SHARED_BACKUP_PATH, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
    except OSError:
        pass


def load_backup() -> Optional[Dict[str, object]]:
    try:
        if os.path.isfile(SHARED_BACKUP_PATH):
            with open(SHARED_BACKUP_PATH, "r", encoding="utf-8") as f:
                obj = json.load(f)
            if (
                isinstance(obj, dict)
                and obj.get("schema_version") == SCHEMA_VERSION
                and isinstance(obj.get("rows"), list)
            ):
                return obj
    except (OSError, ValueError):
        pass
    return None


@st.cache_resource
def get_shared_state() -> Dict[str, object]:
    backup = load_backup()
    if backup and backup.get("source") in ("upload", "cleared"):
        return backup
    return {
        "schema_version": SCHEMA_VERSION,
        "source": None,
        "filename": "",
        "rows": [],
        "error": "",
        "meta": {},
    }


def load_repo_into_state(state: Dict[str, object]) -> None:
    repo_file = find_repo_data_file()
    if not repo_file:
        state.update(
            {"schema_version": SCHEMA_VERSION, "source": "none", "filename": "", "rows": [], "error": "", "meta": {}}
        )
        return
    try:
        with open(repo_file, "rb") as f:
            raw_bytes = f.read()
        rows, err, meta = parse_file_bytes(raw_bytes, os.path.basename(repo_file))
        state.update(
            {
                "schema_version": SCHEMA_VERSION,
                "source": "repo" if rows else "none",
                "filename": os.path.basename(repo_file),
                "rows": rows,
                "error": err or "",
                "meta": meta,
            }
        )
    except OSError as exc:
        state.update(
            {
                "schema_version": SCHEMA_VERSION,
                "source": "none",
                "filename": os.path.basename(repo_file),
                "rows": [],
                "error": str(exc),
                "meta": {},
            }
        )


def safe_rerun() -> None:
    try:
        st.rerun()
    except AttributeError:
        st.experimental_rerun()


# ---------- Synchronize Shared Data Across Laptop & Mobile ----------
shared_state = get_shared_state()
with STATE_LOCK:
    if shared_state.get("source") is None:
        load_repo_into_state(shared_state)

repo_candidate = find_repo_data_file()
rows_to_render = [r for r in shared_state.get("rows", []) if r.get("isClosed")]
has_data = bool(rows_to_render)
col_meta = shared_state.get("meta") or {}

with st.expander("📁 File Update / Sync (Laptop ↔ Mobile)", expanded=not has_data):
    st.caption(
        "Sirf Trip Closed (Final Touching Reporting Date & Time mention) ka data show hota hai — "
        "In-Transit gaadiyan automatically excluded rehti hain. Delay = Late Hrs filled | Branch = Controlling Staff Name."
    )
    if has_data and col_meta:
        skipped_note = f" | In-Transit excluded (last upload): `{col_meta.get('skipped_transit', '0')}`"
        st.caption(
            f"Matched columns → Branch: `{col_meta.get('branch') or 'Fallback'}` | "
            f"Closed: `{col_meta.get('final_touch') or 'Fallback'}` | "
            f"Delay: `{col_meta.get('late_hrs') or 'Fallback'}`{skipped_note}"
        )
    uploaded_files = st.file_uploader(
        "Upload 1 ya multiple Excel / CSV files",
        type=["xlsx", "xls", "csv"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state.get('uploader_nonce', 0)}",
    )
    if uploaded_files:
        merged_new: List[Dict[str, object]] = [r for r in shared_state.get("rows", []) if r.get("isClosed")]
        file_names: List[str] = []
        errors: List[str] = []
        last_meta: Dict[str, str] = {}
        total_skipped = 0
        for uf in uploaded_files:
            parsed, err, meta = parse_file_bytes(uf.getvalue(), uf.name)
            total_skipped += int(meta.get("skipped_transit", "0") or 0)
            if parsed:
                merged_new = merge_rows(merged_new, parsed)
                file_names.append(uf.name)
                last_meta = dict(meta)
            if err:
                errors.append(err)
        if file_names:
            last_meta["skipped_transit"] = str(total_skipped)
            with STATE_LOCK:
                shared_state.update(
                    {
                        "schema_version": SCHEMA_VERSION,
                        "source": "upload",
                        "filename": ", ".join(file_names),
                        "rows": merged_new,
                        "error": " | ".join(errors),
                        "meta": last_meta,
                    }
                )
                save_backup(shared_state)
            st.session_state["uploader_nonce"] = st.session_state.get("uploader_nonce", 0) + 1
            safe_rerun()
        elif errors:
            st.error(" | ".join(errors))

    c1, c2 = st.columns(2)
    with c1:
        if st.button("Remove Data", key="btn_clear_shared"):
            with STATE_LOCK:
                shared_state.update(
                    {
                        "schema_version": SCHEMA_VERSION,
                        "source": "cleared",
                        "filename": "",
                        "rows": [],
                        "error": "",
                        "meta": {},
                    }
                )
                save_backup(shared_state)
            st.session_state["uploader_nonce"] = st.session_state.get("uploader_nonce", 0) + 1
            safe_rerun()
    with c2:
        if repo_candidate and st.button(f"Load Repo File ({os.path.basename(repo_candidate)})", key="btn_load_repo"):
            with STATE_LOCK:
                load_repo_into_state(shared_state)
                save_backup(shared_state)
            safe_rerun()

# ---------- Build Status Text ----------
src = shared_state.get("source")
fname = shared_state.get("filename", "")
err_msg = shared_state.get("error", "")

if rows_to_render:
    if src == "repo":
        status_text = f"{len(rows_to_render)} closed trips loaded (auto-synced from repo: {fname} · in-transit excluded)"
    else:
        status_text = f"{len(rows_to_render)} closed trips loaded (synced across laptop & mobile · in-transit excluded)"
elif err_msg:
    status_text = f"Data error: {err_msg}"
elif src == "cleared":
    status_text = "Data removed. Upload Excel above or reload repo file."
else:
    status_text = "No closed trip data yet — upar File Update bar se Excel upload karein ya GitHub repo mein data.xlsx rakhein."

rows_json = json.dumps(rows_to_render, ensure_ascii=False).replace("</", "<\\/")
status_json = json.dumps(status_text, ensure_ascii=False).replace("</", "<\\/")
status_is_err_json = "true" if (not rows_to_render and bool(err_msg)) else "false"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="theme-color" content="#0d162b">
<title>Fleet Dashboard</title>
<style>
:root{
  --nav:rgba(13,22,43,0.84);
  --blue:#2563eb;
  --cyan:#06b6d4;
  --ink:#17233b;
  --muted:#5c6c84;
  --line:rgba(255,255,255,0.72);
  --glass:rgba(255,255,255,0.68);
  --shadow:0 10px 28px -12px rgba(23,35,59,0.16), inset 0 1px 0 rgba(255,255,255,0.92);
  --red:#c43e35;
  --green:#0f7651;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0;width:100%;min-height:100%;overflow-x:hidden}
body{
  font-family:Inter,Segoe UI,Arial,sans-serif;
  color:var(--ink);
  background:
    radial-gradient(circle at 12% 14%, rgba(96,165,250,0.34), transparent 38%),
    radial-gradient(circle at 86% 18%, rgba(167,139,250,0.28), transparent 40%),
    radial-gradient(circle at 72% 88%, rgba(45,212,191,0.26), transparent 42%),
    linear-gradient(135deg, #e8f0fe 0%, #f1f5fb 48%, #e6eef9 100%);
}
.layout{display:flex;min-height:100vh;width:100%}

/* Frosted Glass Sidebar */
.sidebar{
  width:242px;
  background:var(--nav);
  backdrop-filter:blur(22px) saturate(160%);
  -webkit-backdrop-filter:blur(22px) saturate(160%);
  border-right:1px solid rgba(255,255,255,0.14);
  box-shadow:8px 0 32px rgba(10,18,36,0.22);
  color:#fff;
  padding:24px 16px;
  flex-shrink:0;
  position:sticky;
  top:0;
  height:100vh;
  overflow-y:auto;
  z-index:20;
}
.brand{font-size:20px;font-weight:800;margin:4px 10px 24px;letter-spacing:0.3px;white-space:nowrap}
.nav-list{display:flex;flex-direction:column;gap:4px}

.navitem{
  position:relative;
  overflow:hidden;
  display:flex;
  align-items:center;
  gap:10px;
  padding:12px 14px;
  border-radius:12px;
  color:#cbd5e1;
  font-size:13px;
  font-weight:600;
  margin:2px 0;
  cursor:pointer;
  touch-action:manipulation;
  border:1px solid transparent;
  transition:transform 0.24s cubic-bezier(0.22,1,0.36,1), background 0.25s ease, color 0.22s ease, box-shadow 0.28s ease;
  user-select:none;
}
.navitem::before{
  content:"";
  position:absolute;
  left:0;top:50%;width:4px;height:0;
  border-radius:0 6px 6px 0;
  background:linear-gradient(180deg, #38bdf8, #818cf8);
  transform:translateY(-50%);
  transition:height 0.28s cubic-bezier(0.22,1,0.36,1);
}
.navitem .ico{display:inline-flex;align-items:center;justify-content:center;width:20px;font-size:14px;flex-shrink:0;transition:transform 0.28s cubic-bezier(0.22,1,0.36,1)}
.navitem:hover{background:rgba(255,255,255,0.1);border-color:rgba(255,255,255,0.14);color:#fff;transform:translateX(5px)}
.navitem:hover .ico{transform:scale(1.18) rotate(-4deg);color:#60a5fa}
.navitem:active{transform:translateX(3px) scale(0.96)}
.navitem.active{
  background:linear-gradient(135deg, rgba(37,99,235,0.88), rgba(6,182,212,0.72));
  border-color:rgba(255,255,255,0.32);
  color:#fff;
  transform:translateX(6px);
  box-shadow:0 10px 24px -8px rgba(37,99,235,0.68), inset 0 1px 0 rgba(255,255,255,0.35);
}
.navitem.active::before{height:62%}
.navitem.active .ico{transform:scale(1.15);color:#fff}

.nav-ripple{
  position:absolute;border-radius:50%;background:rgba(255,255,255,0.42);
  transform:scale(0);animation:rippleAnim 0.55s cubic-bezier(0.22,1,0.36,1) forwards;pointer-events:none;
}
@keyframes rippleAnim{to{transform:scale(4);opacity:0}}
@keyframes panelReveal{
  0%{opacity:0;transform:translateY(10px) scale(0.994)}
  100%{opacity:1;transform:translateY(0) scale(1)}
}
.page-animate{animation:panelReveal 0.32s cubic-bezier(0.22,1,0.36,1)}

.main{flex:1;min-width:0;padding:24px 28px 34px}
.top{
  display:flex;
  justify-content:space-between;
  align-items:center;
  gap:14px;
  flex-wrap:wrap;
  margin-bottom:18px;
}
.top-left{min-width:0;flex:1 1 240px}
h1{font-size:24px;margin:0;letter-spacing:-0.3px}
.status-msg{font-size:11.5px;color:var(--green);font-weight:600;margin-top:4px;line-height:1.35}
.status-msg.filtered{color:var(--blue)}
.status-msg.err{color:var(--red)}

/* ---------- Top-Right Global Search Bar ---------- */
.search-wrap{
  position:relative;
  display:flex;
  align-items:center;
  flex:0 0 320px;
  max-width:100%;
  background:rgba(255,255,255,0.78);
  backdrop-filter:blur(16px) saturate(160%);
  -webkit-backdrop-filter:blur(16px) saturate(160%);
  border:1.5px solid rgba(255,255,255,0.92);
  border-radius:12px;
  box-shadow:0 8px 22px -10px rgba(23,35,59,0.18), inset 0 1px 0 rgba(255,255,255,0.95);
  transition:border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;
}
.search-wrap:focus-within{
  background:rgba(255,255,255,0.94);
  border-color:rgba(37,99,235,0.55);
  box-shadow:0 0 0 3px rgba(37,99,235,0.14), 0 10px 24px -12px rgba(37,99,235,0.28);
}
.search-ico{
  position:absolute;
  left:12px;
  width:15px;
  height:15px;
  color:#64748b;
  pointer-events:none;
  flex-shrink:0;
}
.search-input{
  width:100%;
  border:none;
  background:transparent;
  outline:none;
  font-family:inherit;
  font-size:12.5px;
  font-weight:500;
  color:var(--ink);
  padding:10px 34px 10px 35px;
}
.search-input::placeholder{color:#7a8aa1;font-weight:500}
.search-input::-webkit-search-cancel-button{display:none}
.search-clear{
  position:absolute;
  right:8px;
  width:22px;
  height:22px;
  border:none;
  border-radius:999px;
  background:rgba(100,116,139,0.16);
  color:#334155;
  font-size:14px;
  line-height:1;
  font-weight:700;
  cursor:pointer;
  display:flex;
  align-items:center;
  justify-content:center;
  padding:0;
  transition:background 0.16s ease, color 0.16s ease;
}
.search-clear:hover{background:rgba(229,72,77,0.18);color:var(--red)}

.card{
  background:var(--glass);
  backdrop-filter:blur(18px) saturate(160%);
  -webkit-backdrop-filter:blur(18px) saturate(160%);
  border:1px solid var(--line);
  box-shadow:var(--shadow);
  border-radius:16px;
  padding:16px 18px;
  min-width:0;
  transition:transform 0.22s ease, box-shadow 0.22s ease;
}
.card:hover{transform:translateY(-2px);box-shadow:0 16px 30px -14px rgba(37,99,235,0.2), inset 0 1px 0 rgba(255,255,255,0.95)}
.section-gap{margin-bottom:16px}

/* ---------- Trip Closed / Delay Trip Dropdown Box ---------- */
.status-outer{margin-bottom:16px}
.status-outer:hover{transform:none}
.status-grid{
  display:grid;
  grid-template-columns:repeat(2,1fr);
  gap:12px;
}
.box-closed{grid-column:1;grid-row:1}
.box-delay{grid-column:2;grid-row:1}

.status-box{
  width:100%;
  text-align:left;
  font-family:inherit;
  cursor:pointer;
  touch-action:manipulation;
  background:rgba(255,255,255,0.72);
  border:1.5px solid rgba(203,213,225,0.65);
  border-radius:14px;
  padding:14px 16px;
  display:flex;
  flex-direction:column;
  gap:6px;
  transition:transform 0.2s ease, box-shadow 0.22s ease, border-color 0.2s ease, background 0.2s ease;
  box-shadow:0 6px 18px -10px rgba(15,23,42,0.14);
}
.status-box:hover{transform:translateY(-2px);background:rgba(255,255,255,0.92)}
.status-box:active{transform:scale(0.98)}

.box-closed{border-left:4px solid var(--green)}
.box-delay{border-left:4px solid var(--red)}

.box-closed.open{border-color:rgba(15,118,81,0.55);background:rgba(236,253,245,0.92);box-shadow:0 12px 24px -12px rgba(15,118,81,0.3)}
.box-delay.open{border-color:rgba(196,62,53,0.55);background:rgba(254,242,242,0.94);box-shadow:0 12px 24px -12px rgba(196,62,53,0.28)}

.s-head{display:flex;justify-content:space-between;align-items:center;gap:8px;width:100%}
.s-title{font-size:12.5px;font-weight:800;color:var(--ink)}
.s-mid{display:flex;align-items:baseline;gap:8px;width:100%}
.s-val{font-size:26px;font-weight:800;line-height:1.1;font-variant-numeric:tabular-nums}
.box-closed .s-val{color:var(--green)}
.box-delay .s-val{color:var(--red)}
.s-pct{font-size:11.5px;font-weight:700;color:var(--muted)}

.s-foot{
  display:flex;justify-content:space-between;align-items:center;gap:6px;width:100%;
  font-size:10.5px;font-weight:700;color:var(--muted);padding-top:6px;border-top:1px solid rgba(148,163,184,0.25);
}
.s-toggle{
  display:inline-flex;align-items:center;gap:4px;
  padding:2px 8px;border-radius:999px;background:rgba(15,23,42,0.06);color:#334155;font-size:10px;font-weight:800;
}
.status-box.open .s-toggle{background:rgba(37,99,235,0.14);color:var(--blue)}
.s-caret{display:inline-block;transition:transform 0.24s ease;font-size:9px}
.status-box.open .s-caret{transform:rotate(180deg)}

/* Dropdown Table Drawer */
.status-dd{
  grid-column:1 / -1;
  grid-row:2;
  background:rgba(255,255,255,0.78);
  border:1px solid rgba(203,213,225,0.7);
  border-radius:12px;
  padding:12px 13px;
  margin-top:2px;
}
.dd-head{
  display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px;flex-wrap:wrap;
}
.dd-title{font-size:12.5px;font-weight:800;color:var(--ink)}
.dd-close{
  border:1px solid rgba(148,163,184,0.4);background:rgba(241,245,249,0.92);color:#334155;
  border-radius:8px;padding:4px 10px;font-size:11px;font-weight:700;cursor:pointer;font-family:inherit;
}
.dd-close:hover{background:#e2e8f0}

.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}
.section-title{font-size:13.5px;font-weight:800;margin:0 0 12px;display:flex;justify-content:space-between;align-items:center;gap:8px;color:var(--ink);flex-wrap:wrap}
.badge-count{font-size:11px;font-weight:600;color:var(--muted);white-space:nowrap}

.tablewrap{
  overflow-x:auto;overflow-y:auto;-webkit-overflow-scrolling:touch;
  max-height:310px;border-radius:10px;border:1px solid rgba(203,213,225,0.55);background:rgba(255,255,255,0.58);
}
.tablewrap.tall{max-height:560px}

table{width:100%;border-collapse:collapse;font-size:12px;white-space:nowrap}
th{
  text-align:left;color:#334155;background:rgba(226,232,240,0.9);
  font-size:11px;font-weight:800;letter-spacing:0.25px;position:sticky;top:0;z-index:2;
}
td,th{padding:9px 10px;border-bottom:1px solid rgba(203,213,225,0.55)}
td{color:#1e293b}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover{background:rgba(37,99,235,0.06)}
tbody tr.row-clickable{cursor:pointer}
tbody tr.row-selected{background:rgba(37,99,235,0.11)!important}

td.col-name, th.col-name{
  white-space:normal;word-break:break-word;overflow-wrap:anywhere;line-height:1.28;min-width:105px;max-width:205px;
}
.num{text-align:center;font-variant-numeric:tabular-nums}
.c-ok{color:var(--green);font-weight:700}
.c-late{color:var(--red);font-weight:700}
.c-blue{color:var(--blue);font-weight:800}

.pill{display:inline-flex;align-items:center;justify-content:center;padding:3px 8px;border-radius:20px;font-weight:800;font-size:10.5px;white-space:nowrap}
.ok{background:rgba(21,154,104,0.14);color:var(--green)}
.late{background:rgba(229,72,77,0.14);color:var(--red)}
.empty-cell{text-align:center;color:#64748b;padding:18px 10px;font-size:12px}
.dd-note{font-size:10.5px;color:var(--muted);margin-top:6px;text-align:right}
.hidden{display:none!important}

@media(max-width:1080px){.grid2{grid-template-columns:1fr}}
@media(max-width:900px){
  .sidebar{width:206px;padding:20px 12px}
  .main{padding:18px 16px}
  .search-wrap{flex:0 0 260px}
}
@media(max-width:680px){
  .layout{flex-direction:column}
  .sidebar{
    width:100%;height:auto;position:sticky;top:0;padding:12px 12px 10px;
    border-right:none;border-bottom:1px solid rgba(255,255,255,0.14);
    box-shadow:0 8px 24px -10px rgba(10,18,36,0.45);overflow:visible;
  }
  .brand{font-size:18px;margin:0 4px 10px}
  .nav-list{
    flex-direction:row;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;
    scrollbar-width:none;gap:7px;padding-bottom:2px;
  }
  .nav-list::-webkit-scrollbar{display:none}
  .navitem{
    flex:0 0 auto;white-space:nowrap;margin:0;padding:8px 12px;border-radius:10px;
    font-size:12px;gap:6px;background:rgba(255,255,255,0.06);border-color:rgba(255,255,255,0.1);
  }
  .navitem::before{display:none}
  .navitem:hover,.navitem.active{transform:none}
  .navitem:active{transform:scale(0.96)}
  .navitem .ico{width:auto;font-size:13px}

  .main{padding:14px 10px 28px}
  .top{flex-direction:column;align-items:stretch;gap:10px;margin-bottom:14px}
  .top-left{flex:none}
  h1{font-size:20px}
  .status-msg{font-size:11px;margin-top:2px}
  .search-wrap{flex:none;width:100%}
  .search-input{font-size:16px;padding:10px 36px 10px 36px}

  .status-grid{display:flex;flex-direction:column;gap:9px}
  .status-box{padding:12px 13px}
  .status-box:hover{transform:none}
  .s-val{font-size:22px}
  .status-dd{grid-column:auto;grid-row:auto;padding:10px 9px;margin-top:-2px}

  .grid2{gap:12px;margin-bottom:12px}
  .section-gap{margin-bottom:12px}
  .card{padding:13px 11px;border-radius:14px}
  .card:hover{transform:none}
  .section-title{font-size:13px;margin-bottom:10px}
  .badge-count{font-size:10.5px}

  .tablewrap{max-height:330px}
  .tablewrap.tall{max-height:60vh}
  table{font-size:11px}
  th{font-size:10px;letter-spacing:0.1px}
  td,th{padding:8px 6px}
  td.col-name, th.col-name{min-width:82px;max-width:125px;font-size:11px}
  .pill{padding:2.5px 6px;font-size:10px}

  .overall-table th{white-space:normal;line-height:1.15;padding:7px 4px;font-size:9.5px}
  .overall-table td{padding:9px 4px;font-size:11px}
  .overall-table .pill{font-size:10px;padding:2.5px 6px}
}
</style>
</head>
<body>
<div class="layout">
<aside class="sidebar">
  <div class="brand">Fleet <span style="color:#38bdf8">Dashboard</span></div>
  <nav class="nav-list">
    <div class="navitem active" data-page="dashboard"><span class="ico">▦</span><span>Dashboard</span></div>
    <div class="navitem" data-page="clients"><span class="ico">◉</span><span>Client Performance</span></div>
    <div class="navitem" data-page="branches"><span class="ico">▤</span><span>Branch Performance</span></div>
    <div class="navitem" data-page="delays"><span class="ico">⚠</span><span>Delay Report</span></div>
    <div class="navitem" data-page="routes"><span class="ico">⇄</span><span>Route Performance</span></div>
    <div class="navitem" data-page="utilisation"><span class="ico">🚚</span><span>Vehicle Utilisation</span></div>
  </nav>
</aside>

<main class="main">
  <div class="top">
    <div class="top-left">
      <h1 id="pageTitle">Dashboard</h1>
      <div id="uploadStatus" class="status-msg"></div>
    </div>
    <div class="search-wrap" role="search">
      <svg class="search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <circle cx="11" cy="11" r="8"></circle>
        <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
      </svg>
      <input
        id="globalSearch"
        class="search-input"
        type="search"
        placeholder="Search client, foreman, branch..."
        autocomplete="off"
        spellcheck="false"
        aria-label="Search client name, foreman name, or branch person name"
      >
      <button type="button" id="clearSearch" class="search-clear hidden" title="Clear search" aria-label="Clear search">×</button>
    </div>
  </div>

  <!-- MAIN DASHBOARD (Closed Trips Only) -->
  <section id="dashboard">
    <!-- Trip Closed & Delay Trip with Click-to-Toggle Dropdowns -->
    <div class="card status-outer">
      <h3 class="section-title">Trip Status Summary <span class="badge-count">Click box to view / hide trips</span></h3>
      <div class="status-grid">
        <button type="button" class="status-box box-closed" data-box="closed" aria-expanded="false">
          <div class="s-head">
            <span class="s-title">✅ Trip Closed</span>
            <span class="pill ok" id="closedPctPill">0%</span>
          </div>
          <div class="s-mid">
            <span class="s-val" id="closedCount">0</span>
            <span class="s-pct">closed trips</span>
          </div>
          <div class="s-foot">
            <span id="closedFoot">Final Touching Time Mentioned</span>
            <span class="s-toggle"><span class="s-toggle-txt">View</span> <span class="s-caret">▼</span></span>
          </div>
        </button>
        <div class="status-dd hidden" id="dd-closed">
          <div class="dd-head">
            <span class="dd-title" id="dd-closed-title">Trip Closed Details</span>
            <button type="button" class="dd-close" data-close="closed">Hide ▲</button>
          </div>
          <div class="tablewrap">
            <table>
              <thead>
                <tr>
                  <th class="num">#</th>
                  <th>Trip ID</th>
                  <th>Vehicle No</th>
                  <th class="col-name">Client</th>
                  <th class="col-name">Branch</th>
                  <th class="col-name">Foreman</th>
                  <th class="col-name">Route</th>
                  <th class="col-name">Final Touching</th>
                  <th class="num">Late Hrs</th>
                  <th class="col-name">Remarks</th>
                </tr>
              </thead>
              <tbody id="dd-closed-body"></tbody>
            </table>
          </div>
          <div class="dd-note" id="dd-closed-note"></div>
        </div>

        <button type="button" class="status-box box-delay" data-box="delay" aria-expanded="false">
          <div class="s-head">
            <span class="s-title">⚠️ Delay Trip</span>
            <span class="pill late" id="delayClosedPctPill">0%</span>
          </div>
          <div class="s-mid">
            <span class="s-val" id="delayClosedCount">0</span>
            <span class="s-pct" id="delayClosedSub">of closed trips</span>
          </div>
          <div class="s-foot">
            <span>Final Touching + Late Hrs</span>
            <span class="s-toggle"><span class="s-toggle-txt">View</span> <span class="s-caret">▼</span></span>
          </div>
        </button>
        <div class="status-dd hidden" id="dd-delay">
          <div class="dd-head">
            <span class="dd-title" id="dd-delay-title">Delay Trip Details</span>
            <button type="button" class="dd-close" data-close="delay">Hide ▲</button>
          </div>
          <div class="tablewrap">
            <table>
              <thead>
                <tr>
                  <th class="num">#</th>
                  <th>Trip ID</th>
                  <th>Vehicle No</th>
                  <th class="col-name">Client</th>
                  <th class="col-name">Branch</th>
                  <th class="col-name">Foreman</th>
                  <th class="col-name">Route</th>
                  <th class="col-name">Final Touching</th>
                  <th class="num">Late Hrs</th>
                  <th class="col-name">Remarks</th>
                </tr>
              </thead>
              <tbody id="dd-delay-body"></tbody>
            </table>
          </div>
          <div class="dd-note" id="dd-delay-note"></div>
        </div>
      </div>
    </div>

    <!-- Overall Performance & Client Wise -->
    <div class="grid2">
      <div class="card">
        <h3 class="section-title">Overall Performance</h3>
        <div class="tablewrap">
          <table class="overall-table">
            <thead>
              <tr>
                <th class="num">Total Trips</th>
                <th class="num">On-Time</th>
                <th class="num">On-Time %</th>
                <th class="num">Delay</th>
                <th class="num">Delay %</th>
                <th class="num">Performance</th>
              </tr>
            </thead>
            <tbody id="overallTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title">Client Wise Performance <span class="badge-count" id="dashClientCount"></span></h3>
        <div class="tablewrap">
          <table>
            <thead>
              <tr>
                <th class="col-name">Client</th>
                <th class="num">Total</th>
                <th class="num">On-Time</th>
                <th class="num">Delay</th>
                <th class="num">Delay %</th>
                <th class="num">Perf %</th>
              </tr>
            </thead>
            <tbody id="dashClientTable"></tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Branch Wise & Foreman Performance -->
    <div class="grid2">
      <div class="card">
        <h3 class="section-title">Branch Wise Performance <span class="badge-count" id="dashBranchCount"></span></h3>
        <div class="tablewrap">
          <table>
            <thead>
              <tr>
                <th class="col-name">Branch</th>
                <th class="num">Total</th>
                <th class="num">On-Time</th>
                <th class="num">Delay</th>
                <th class="num">Delay %</th>
                <th class="num">Perf %</th>
              </tr>
            </thead>
            <tbody id="dashBranchTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title">Foreman Performance <span class="badge-count" id="dashForemanCount"></span></h3>
        <div class="tablewrap">
          <table>
            <thead>
              <tr>
                <th class="col-name">Foreman</th>
                <th class="num">Total</th>
                <th class="num">On-Time</th>
                <th class="num">Delay</th>
                <th class="num">Delay %</th>
                <th class="num">Perf %</th>
              </tr>
            </thead>
            <tbody id="dashForemanTable"></tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Top 5 Delay Vehicle & Top 3 Delay Route -->
    <div class="grid2">
      <div class="card">
        <h3 class="section-title">Top 5 Delay Vehicle</h3>
        <div class="tablewrap">
          <table>
            <thead>
              <tr>
                <th class="num">#</th>
                <th class="col-name">Vehicle No</th>
                <th class="num">Total</th>
                <th class="num">On-Time</th>
                <th class="num">Delay</th>
                <th class="num">Delay %</th>
                <th class="num">Perf %</th>
              </tr>
            </thead>
            <tbody id="topVehicleTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title">Top 3 Delay Route</h3>
        <div class="tablewrap">
          <table>
            <thead>
              <tr>
                <th class="num">#</th>
                <th class="col-name">Route</th>
                <th class="num">Total</th>
                <th class="num">On-Time</th>
                <th class="num">Delay</th>
                <th class="num">Delay %</th>
                <th class="num">Perf %</th>
              </tr>
            </thead>
            <tbody id="topRouteTable"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- CLIENT PERFORMANCE TAB: Summary + Raw Data Below -->
  <section id="clientsSection" class="hidden">
    <div class="card section-gap">
      <h3 class="section-title">
        <span>Client Performance</span>
        <span class="badge-count" id="clientCount"></span>
      </h3>
      <div class="tablewrap">
        <table>
          <thead><tr><th class="col-name">Client</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
          <tbody id="clientsTable"></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h3 class="section-title">
        <span>Client Wise Raw Data</span>
        <span class="badge-count" id="clientRawCount"></span>
      </h3>
      <div class="tablewrap tall">
        <table>
          <thead>
            <tr>
              <th class="num">#</th>
              <th>Trip ID</th>
              <th>Vehicle No</th>
              <th class="col-name">Client</th>
              <th class="col-name">Branch</th>
              <th class="col-name">Foreman</th>
              <th class="col-name">Route</th>
              <th class="col-name">Final Touching</th>
              <th class="num">Late Hrs</th>
              <th class="num">Status</th>
              <th class="col-name">Remarks</th>
            </tr>
          </thead>
          <tbody id="clientRawTable"></tbody>
        </table>
      </div>
      <div class="dd-note" id="clientRawNote"></div>
    </div>
  </section>

  <!-- BRANCH PERFORMANCE TAB -->
  <section id="branchesSection" class="card hidden">
    <h3 class="section-title">Branch Performance <span class="badge-count" id="branchCount"></span></h3>
    <div class="tablewrap tall">
      <table>
        <thead><tr><th class="col-name">Branch</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
        <tbody id="branchesTable"></tbody>
      </table>
    </div>
  </section>

  <!-- DELAY REPORT TAB -->
  <section id="delaysSection" class="card hidden">
    <h3 class="section-title">Delay Report <span class="badge-count" id="delayCount"></span></h3>
    <div class="tablewrap tall">
      <table>
        <thead><tr><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="col-name">Final Touching</th><th class="num">Late Hrs</th><th class="col-name">Remarks</th></tr></thead>
        <tbody id="delaysTable"></tbody>
      </table>
    </div>
  </section>

  <!-- ROUTE PERFORMANCE TAB -->
  <section id="routesSection" class="card hidden">
    <h3 class="section-title">Route Performance <span class="badge-count" id="routeCount"></span></h3>
    <div class="tablewrap tall">
      <table>
        <thead><tr><th class="col-name">Route</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
        <tbody id="routesTable"></tbody>
      </table>
    </div>
  </section>

  <!-- VEHICLE UTILISATION TAB -->
  <section id="utilisationSection" class="card hidden">
    <h3 class="section-title">Vehicle Utilisation <span class="badge-count" id="vehicleCount"></span></h3>
    <div class="tablewrap tall">
      <table>
        <thead><tr><th class="col-name">Vehicle Number</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
        <tbody id="utilisationTable"></tbody>
      </table>
    </div>
  </section>
</main>
</div>

<script>
const allRows = __INITIAL_ROWS_JSON__.filter(r => r.isClosed);
const STATUS_TEXT = __INITIAL_STATUS_JSON__;
const STATUS_IS_ERR = __INITIAL_STATUS_ERR__;
const MAX_DD_ROWS = 1000;

let searchQuery = '';
let searchTimer = null;

const $ = id => document.getElementById(id);
function esc(s){ return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function pct(a, b){ return b ? Math.round((a / b) * 1000) / 10 : 0; }

function matchesSearch(row, query){
  const q = String(query || '').trim().toLowerCase();
  if(!q) return true;
  const hay = `${row.client || ''} ${row.foreman || ''} ${row.branch || ''}`.toLowerCase();
  const terms = q.split(/\s+/).filter(Boolean);
  return terms.every(t => hay.includes(t));
}

function groupStats(rows, key){
  const map = {};
  rows.forEach(r => {
    const k = r[key] || 'Unknown';
    if(!map[k]) map[k] = { name: k, total: 0, delayed: 0, onTime: 0 };
    map[k].total++;
    if(r.isDelayed) map[k].delayed++;
    else map[k].onTime++;
  });
  return Object.values(map).map(x => ({
    ...x,
    perf: pct(x.onTime, x.total),
    delayPct: pct(x.delayed, x.total)
  }));
}

function renderPerfCell(val){
  return `<span class="pill ${val >= 80 ? 'ok' : 'late'}">${val}%</span>`;
}

function renderPerfRows(items, emptyMsg){
  if(!items.length){
    return `<tr><td colspan="6" class="empty-cell">${emptyMsg}</td></tr>`;
  }
  return items.map(x => `
    <tr>
      <td class="col-name" title="${esc(x.name)}"><b>${esc(x.name)}</b></td>
      <td class="num c-blue">${x.total}</td>
      <td class="num c-ok">${x.onTime}</td>
      <td class="num c-late">${x.delayed}</td>
      <td class="num c-late">${x.delayPct}%</td>
      <td class="num">${renderPerfCell(x.perf)}</td>
    </tr>
  `).join('');
}

function renderFullTabRows(items, emptyMsg, clickableClient = false){
  if(!items.length){
    return `<tr><td colspan="7" class="empty-cell">${emptyMsg}</td></tr>`;
  }
  const activeQ = searchQuery.trim().toLowerCase();
  return items.map(x => {
    const isSel = clickableClient && activeQ && activeQ === String(x.name || '').trim().toLowerCase();
    const attrs = clickableClient
      ? `class="row-clickable${isSel ? ' row-selected' : ''}" data-client="${esc(x.name)}" title="Click to filter raw data for ${esc(x.name)}"`
      : '';
    return `
      <tr ${attrs}>
        <td class="col-name" title="${esc(x.name)}"><b>${esc(x.name)}</b></td>
        <td class="num c-blue">${x.total}</td>
        <td class="num c-ok">${x.onTime}</td>
        <td class="num c-ok">${x.perf}%</td>
        <td class="num c-late">${x.delayed}</td>
        <td class="num c-late">${x.delayPct}%</td>
        <td class="num">${renderPerfCell(x.perf)}</td>
      </tr>
    `;
  }).join('');
}

function renderStatusDropdown(prefix, title, items, emptyMsg){
  $(`dd-${prefix}-title`).textContent = `${title} (${items.length} trips)`;
  if(!items.length){
    $(`dd-${prefix}-body`).innerHTML = `<tr><td colspan="10" class="empty-cell">${emptyMsg}</td></tr>`;
    $(`dd-${prefix}-note`).textContent = '';
    return;
  }
  const shown = items.slice(0, MAX_DD_ROWS);
  $(`dd-${prefix}-body`).innerHTML = shown.map((r, i) => `
    <tr>
      <td class="num">${i+1}</td>
      <td>${esc(r.tripId || '-')}</td>
      <td><b>${esc(r.vehicle)}</b></td>
      <td class="col-name">${esc(r.client)}</td>
      <td class="col-name">${esc(r.branch)}</td>
      <td class="col-name">${esc(r.foreman)}</td>
      <td class="col-name">${esc(r.route)}</td>
      <td class="col-name">${esc(r.finalTouching || '-')}</td>
      <td class="num">${r.isDelayed ? `<span class="pill late">${esc(r.lateHrs || 'Delayed')}</span>` : '<span class="pill ok">On-Time</span>'}</td>
      <td class="col-name">${esc(r.reason || '-')}</td>
    </tr>
  `).join('');
  $(`dd-${prefix}-note`).textContent = items.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${items.length} trips` : '';
}

function renderClientRawTable(items, emptyMsg){
  $('clientRawCount').textContent = `(${items.length} trips)`;
  if(!items.length){
    $('clientRawTable').innerHTML = `<tr><td colspan="11" class="empty-cell">${emptyMsg}</td></tr>`;
    $('clientRawNote').textContent = '';
    return;
  }
  const shown = items.slice(0, MAX_DD_ROWS);
  $('clientRawTable').innerHTML = shown.map((r, i) => `
    <tr>
      <td class="num">${i+1}</td>
      <td>${esc(r.tripId || '-')}</td>
      <td><b>${esc(r.vehicle)}</b></td>
      <td class="col-name">${esc(r.client)}</td>
      <td class="col-name">${esc(r.branch)}</td>
      <td class="col-name">${esc(r.foreman)}</td>
      <td class="col-name">${esc(r.route)}</td>
      <td class="col-name">${esc(r.finalTouching || '-')}</td>
      <td class="num">${r.isDelayed ? `<span class="pill late">${esc(r.lateHrs || 'Delayed')}</span>` : '-'}</td>
      <td class="num">${r.isDelayed ? '<span class="pill late">Delay</span>' : '<span class="pill ok">On-Time</span>'}</td>
      <td class="col-name">${esc(r.reason || '-')}</td>
    </tr>
  `).join('');
  $('clientRawNote').textContent = items.length > MAX_DD_ROWS
    ? `Showing first ${MAX_DD_ROWS} of ${items.length} trips (search se aur narrow karein)`
    : '';
}

function triggerAnim(el){
  el.classList.remove('page-animate');
  void el.offsetWidth;
  el.classList.add('page-animate');
}

function setStatusBoxOpen(boxKey){
  document.querySelectorAll('.status-box').forEach(btn => {
    const isTarget = btn.dataset.box === boxKey;
    btn.classList.toggle('open', isTarget);
    btn.setAttribute('aria-expanded', isTarget ? 'true' : 'false');
    const txt = btn.querySelector('.s-toggle-txt');
    if(txt) txt.textContent = isTarget ? 'Hide' : 'View';
  });
  ['closed', 'delay'].forEach(k => {
    const dd = $(`dd-${k}`);
    if(k === boxKey){
      dd.classList.remove('hidden');
      triggerAnim(dd);
    } else {
      dd.classList.add('hidden');
    }
  });
}

document.querySelectorAll('.status-box').forEach(btn => {
  btn.addEventListener('click', () => {
    const isOpen = btn.classList.contains('open');
    setStatusBoxOpen(isOpen ? null : btn.dataset.box);
  });
});

document.querySelectorAll('.dd-close').forEach(btn => {
  btn.addEventListener('click', () => setStatusBoxOpen(null));
});

function render(){
  const trimmedQ = searchQuery.trim();
  const isFiltered = trimmedQ.length > 0;
  const rows = isFiltered ? allRows.filter(r => matchesSearch(r, trimmedQ)) : allRows;

  $('clearSearch').classList.toggle('hidden', !isFiltered);

  const statusEl = $('uploadStatus');
  if(isFiltered){
    statusEl.textContent = `Showing ${rows.length} of ${allRows.length} closed trips for "${trimmedQ}"`;
    statusEl.classList.toggle('err', false);
    statusEl.classList.toggle('filtered', true);
  } else {
    statusEl.textContent = STATUS_TEXT;
    statusEl.classList.toggle('err', STATUS_IS_ERR);
    statusEl.classList.toggle('filtered', false);
  }

  const noMatchMsg = isFiltered && allRows.length
    ? `No trips matched "${esc(trimmedQ)}"`
    : 'No data uploaded';

  const total = rows.length;
  const delayClosedTrips = rows.filter(r => r.isDelayed);
  const delayed = delayClosedTrips.length;
  const onTime = total - delayed;
  const overallPerf = pct(onTime, total);
  const overallDelayPct = pct(delayed, total);

  // Status Summary Boxes
  $('closedCount').textContent = total;
  $('closedPctPill').textContent = total ? `${overallPerf}% OK` : '0%';
  $('closedFoot').textContent = total
    ? `On-Time: ${onTime} · Delay: ${delayed}`
    : (isFiltered ? 'No matching closed trips' : 'Final Touching Time Mentioned');

  $('delayClosedCount').textContent = delayed;
  $('delayClosedPctPill').textContent = `${overallDelayPct}%`;
  $('delayClosedSub').textContent = total ? `of ${total} closed trips` : 'of closed trips';

  renderStatusDropdown('closed', 'Trip Closed', rows, isFiltered ? noMatchMsg : 'No closed trips found');
  renderStatusDropdown('delay', 'Delay Trips (Closed + Late Hrs)', delayClosedTrips, isFiltered ? noMatchMsg : 'No delayed trips found');

  // Overall Performance
  $('overallTable').innerHTML = total ? `
    <tr>
      <td class="num c-blue" style="font-size:13.5px">${total}</td>
      <td class="num c-ok" style="font-size:13.5px">${onTime}</td>
      <td class="num c-ok">${overallPerf}%</td>
      <td class="num c-late" style="font-size:13.5px">${delayed}</td>
      <td class="num c-late">${overallDelayPct}%</td>
      <td class="num">${renderPerfCell(overallPerf)}</td>
    </tr>
  ` : `<tr><td colspan="6" class="empty-cell">${isFiltered && allRows.length ? noMatchMsg : 'Upar File Update bar se Excel upload karein'}</td></tr>`;

  const clients = groupStats(rows, 'client').sort((a,b) => b.total - a.total);
  const branches = groupStats(rows, 'branch').sort((a,b) => b.total - a.total);
  const foremen = groupStats(rows, 'foreman').sort((a,b) => b.total - a.total);
  const vehicles = groupStats(rows, 'vehicle');
  const routes = groupStats(rows, 'route');

  $('dashClientCount').textContent = clients.length ? `${clients.length} clients` : '';
  $('dashClientTable').innerHTML = renderPerfRows(clients, isFiltered ? noMatchMsg : 'No client data');

  $('dashBranchCount').textContent = branches.length ? `Controlling Staff Name · ${branches.length} branches` : 'Controlling Staff Name';
  $('dashBranchTable').innerHTML = renderPerfRows(branches, isFiltered ? noMatchMsg : 'No branch data');

  $('dashForemanCount').textContent = foremen.length ? `${foremen.length} foremen` : '';
  $('dashForemanTable').innerHTML = renderPerfRows(foremen, isFiltered ? noMatchMsg : 'No foreman data');

  const top5Vehicles = vehicles
    .filter(v => v.delayed > 0)
    .sort((a,b) => b.delayed - a.delayed || b.delayPct - a.delayPct)
    .slice(0, 5);
  $('topVehicleTable').innerHTML = top5Vehicles.map((v, i) => `
    <tr>
      <td class="num">${i+1}</td>
      <td class="col-name"><b>${esc(v.name)}</b></td>
      <td class="num c-blue">${v.total}</td>
      <td class="num c-ok">${v.onTime}</td>
      <td class="num c-late">${v.delayed}</td>
      <td class="num c-late">${v.delayPct}%</td>
      <td class="num">${renderPerfCell(v.perf)}</td>
    </tr>
  `).join('') || `<tr><td colspan="7" class="empty-cell">${isFiltered && allRows.length ? noMatchMsg : 'No delayed vehicles'}</td></tr>`;

  const top3Routes = routes
    .filter(r => r.delayed > 0)
    .sort((a,b) => b.delayed - a.delayed || b.delayPct - a.delayPct)
    .slice(0, 3);
  $('topRouteTable').innerHTML = top3Routes.map((r, i) => `
    <tr>
      <td class="num">${i+1}</td>
      <td class="col-name"><b>${esc(r.name)}</b></td>
      <td class="num c-blue">${r.total}</td>
      <td class="num c-ok">${r.onTime}</td>
      <td class="num c-late">${r.delayed}</td>
      <td class="num c-late">${r.delayPct}%</td>
      <td class="num">${renderPerfCell(r.perf)}</td>
    </tr>
  `).join('') || `<tr><td colspan="7" class="empty-cell">${isFiltered && allRows.length ? noMatchMsg : 'No delayed routes'}</td></tr>`;

  // Client Performance Tab: Summary (click row to filter) + Raw Data below
  $('clientCount').textContent = `(${clients.length} ${clients.length === 1 ? 'client' : 'clients'})`;
  $('clientsTable').innerHTML = renderFullTabRows(clients, noMatchMsg, true);
  renderClientRawTable(rows, noMatchMsg);

  $('branchCount').textContent = `(Controlling Staff Name · ${branches.length} branches)`;
  $('branchesTable').innerHTML = renderFullTabRows(branches, noMatchMsg);

  $('delayCount').textContent = `(${delayClosedTrips.length} delayed trips)`;
  $('delaysTable').innerHTML = delayClosedTrips.slice(0, MAX_DD_ROWS).map(r => `
    <tr>
      <td>${esc(r.tripId || '-')}</td>
      <td><b>${esc(r.vehicle)}</b></td>
      <td class="col-name">${esc(r.client)}</td>
      <td class="col-name">${esc(r.branch)}</td>
      <td class="col-name">${esc(r.foreman)}</td>
      <td class="col-name">${esc(r.route)}</td>
      <td class="col-name">${esc(r.finalTouching || '-')}</td>
      <td class="num"><span class="pill late">${esc(r.lateHrs || 'Delayed')}</span></td>
      <td class="col-name">${esc(r.reason || '-')}</td>
    </tr>
  `).join('') || `<tr><td colspan="9" class="empty-cell">${isFiltered && allRows.length ? noMatchMsg : 'No delayed trips'}</td></tr>`;

  const allRoutesSorted = [...routes].sort((a,b) => b.total - a.total);
  $('routeCount').textContent = `(${allRoutesSorted.length} routes)`;
  $('routesTable').innerHTML = renderFullTabRows(allRoutesSorted, noMatchMsg);

  const allVehiclesSorted = [...vehicles].sort((a,b) => b.total - a.total);
  $('vehicleCount').textContent = `(${allVehiclesSorted.length} vehicles)`;
  $('utilisationTable').innerHTML = renderFullTabRows(allVehiclesSorted, noMatchMsg);
}

// Search bar events
$('globalSearch').addEventListener('input', e => {
  const val = e.target.value;
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    searchQuery = val;
    render();
  }, 80);
});

$('clearSearch').addEventListener('click', () => {
  clearTimeout(searchTimer);
  searchQuery = '';
  $('globalSearch').value = '';
  render();
  $('globalSearch').focus();
});

// Click any Client Performance row to filter its raw data (click again to clear)
$('clientsTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-client]');
  if(!tr) return;
  const name = tr.dataset.client || '';
  clearTimeout(searchTimer);
  if(searchQuery.trim().toLowerCase() === name.trim().toLowerCase()){
    searchQuery = '';
    $('globalSearch').value = '';
  } else {
    searchQuery = name;
    $('globalSearch').value = name;
  }
  render();
});

const sectionMap = {
  dashboard: 'dashboard',
  clients: 'clientsSection',
  branches: 'branchesSection',
  delays: 'delaysSection',
  routes: 'routesSection',
  utilisation: 'utilisationSection'
};
const titleMap = {
  dashboard: 'Dashboard',
  clients: 'Client Performance',
  branches: 'Branch Performance',
  delays: 'Delay Report',
  routes: 'Route Performance',
  utilisation: 'Vehicle Utilisation'
};

document.querySelectorAll('.navitem[data-page]').forEach(el => el.addEventListener('click', e => {
  const rect = el.getBoundingClientRect();
  const ripple = document.createElement('span');
  const size = Math.max(rect.width, rect.height);
  ripple.className = 'nav-ripple';
  ripple.style.width = ripple.style.height = size + 'px';
  ripple.style.left = (e.clientX - rect.left - size/2) + 'px';
  ripple.style.top = (e.clientY - rect.top - size/2) + 'px';
  el.appendChild(ripple);
  setTimeout(() => ripple.remove(), 560);

  document.querySelectorAll('.navitem').forEach(x => x.classList.remove('active'));
  el.classList.add('active');

  const page = el.dataset.page;
  Object.values(sectionMap).forEach(secId => $(secId).classList.add('hidden'));
  const target = $(sectionMap[page]);
  target.classList.remove('hidden');

  $('pageTitle').textContent = titleMap[page] || 'Dashboard';
  triggerAnim($('pageTitle'));
  triggerAnim(target);

  if(window.innerWidth <= 680){
    el.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' });
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
}));

render();
</script>
</body>
</html>
"""

final_html = (
    HTML_TEMPLATE
    .replace("__INITIAL_ROWS_JSON__", rows_json)
    .replace("__INITIAL_STATUS_JSON__", status_json)
    .replace("__INITIAL_STATUS_ERR__", status_is_err_json)
)

components.html(final_html, height=1100, scrolling=True)
