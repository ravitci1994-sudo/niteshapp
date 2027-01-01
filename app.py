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

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Fleet Dashboard", layout="wide", initial_sidebar_state="collapsed")

# ---------- Light Aurora Styling & Single Compact File Icon ----------
st.markdown(
    """
    <style>
      #MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"] {
        display: none !important;
      }
      .stApp, [data-testid="stAppViewContainer"], section[data-testid="stMain"] {
        background:
          radial-gradient(circle at 12% 14%, rgba(96,165,250,0.34), transparent 38%),
          radial-gradient(circle at 86% 18%, rgba(167,139,250,0.28), transparent 40%),
          radial-gradient(circle at 72% 88%, rgba(45,212,191,0.26), transparent 42%),
          linear-gradient(135deg, #e8f0fe 0%, #f1f5fb 48%, #e6eef9 100%) !important;
        color: #17233b !important;
        overflow-x: hidden !important;
      }
      .block-container, section[data-testid="stMain"] .block-container {
        padding: 6px 12px 4px !important; margin: 0 !important; max-width: 100% !important; width: 100% !important;
      }
      [data-testid="stVerticalBlock"] { gap: 0.35rem !important; }
      [data-testid="stPopover"] { width: fit-content !important; display: inline-block !important; }
      [data-testid="stPopover"] > button {
        width: 38px !important; min-width: 38px !important; height: 36px !important; padding: 0 !important;
        border-radius: 10px !important; background: rgba(255,255,255,0.88) !important;
        border: 1px solid rgba(37,99,235,0.38) !important; color: #17233b !important; font-size: 16px !important;
        box-shadow: 0 4px 14px -6px rgba(23,35,59,0.24) !important;
        display: inline-flex !important; align-items: center !important; justify-content: center !important;
      }
      [data-testid="stPopover"] > button:hover { background: #ffffff !important; border-color: #2563eb !important; }
      [data-testid="stPopover"] > button svg { display: none !important; }
      [data-testid="stPopoverBody"] {
        background: rgba(255,255,255,0.98) !important; color: #17233b !important;
        border-radius: 12px !important; border: 1px solid rgba(203,213,225,0.95) !important;
      }
      [data-testid="stPopoverBody"] p,
      [data-testid="stPopoverBody"] label,
      [data-testid="stPopoverBody"] span,
      [data-testid="stPopoverBody"] small { color: #17233b !important; }
      [data-testid="stFileUploader"] section {
        background: rgba(241,245,249,0.95) !important; border: 1px dashed rgba(37,99,235,0.48) !important; border-radius: 10px !important;
      }
      [data-testid="stFileUploader"] section * { color: #1e293b !important; }
      [data-testid="stFileUploader"] button {
        background: linear-gradient(135deg,#2563eb,#0284c7) !important; color: #ffffff !important;
        border: none !important; border-radius: 8px !important; font-weight: 700 !important;
      }
      [data-testid="stFileUploader"] section button,
      [data-testid="stFileUploader"] section button * { color: #ffffff !important; }
      [data-testid="stFileUploaderFile"],
      [data-testid="stFileUploader"] ul li,
      [data-testid="stFileUploader"] [data-testid="stFileUploaderFileData"] {
        background: #eef2ff !important; border: 1px solid rgba(37,99,235,0.28) !important;
        border-radius: 9px !important; color: #0f172a !important;
      }
      [data-testid="stFileUploaderFileName"],
      [data-testid="stFileUploaderFile"] small,
      [data-testid="stFileUploaderFile"] span,
      [data-testid="stFileUploaderFile"] div { color: #0f172a !important; }
      [data-testid="stFileUploaderDeleteBtn"] button,
      [data-testid="stFileUploaderFile"] button {
        background: transparent !important; color: #2563eb !important; border: none !important;
      }
      [data-testid="stFileUploaderDeleteBtn"] svg,
      [data-testid="stFileUploaderFile"] svg { color: #2563eb !important; fill: currentColor !important; }
      [data-testid="stPopoverBody"] [data-testid="stAlert"],
      [data-testid="stPopoverBody"] [data-testid="stAlertContainer"],
      [data-testid="stPopoverBody"] [data-testid="stNotification"],
      [data-testid="stPopoverBody"] [role="alert"],
      [data-testid="stPopoverBody"] .stAlert {
        background: #fef2f2 !important; border: 1px solid rgba(220,38,38,0.4) !important;
        border-radius: 10px !important;
      }
      [data-testid="stPopoverBody"] [data-testid="stAlert"] > div {
        background: #fef2f2 !important; border-radius: 10px !important;
      }
      [data-testid="stPopoverBody"] [data-testid="stAlert"] *,
      [data-testid="stPopoverBody"] [data-testid="stAlertContainer"] *,
      [data-testid="stPopoverBody"] [data-testid="stNotification"] *,
      [data-testid="stPopoverBody"] [role="alert"] *,
      [data-testid="stPopoverBody"] .stAlert * {
        color: #991b1b !important;
      }
      div.stButton > button {
        width: 100% !important; border-radius: 9px !important; font-weight: 700 !important; font-size: 12px !important;
        padding: 0.4rem 0.8rem !important; border: 1px solid rgba(229,72,77,0.3) !important;
        background: rgba(255,235,238,0.95) !important; color: #b4232b !important;
      }
      [data-testid="stPopoverBody"] div.stButton > button,
      [data-testid="stPopoverBody"] div.stButton > button * {
        color: #b4232b !important;
      }
      iframe {
        width: 100% !important; border: none !important; border-radius: 14px !important;
        display: block !important; box-shadow: 0 10px 28px -16px rgba(15,23,42,0.22) !important;
      }
      @media (max-width: 680px) {
        .block-container, section[data-testid="stMain"] .block-container { padding: 5px 6px 2px !important; }
        iframe { border-radius: 12px !important; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Column Alias Mapping ----------
CTRL_BRANCH_ALIASES: List[str] = [
    "controlling staff name", "controling staff name", "controlling staff",
    "controling staff", "controlling person name", "controlling person",
    "controlling name", "controlling branch", "controlling",
]
FINAL_TOUCH_ALIASES: List[str] = [
    "final touching reporting date and time", "final touching reporting date time",
    "final touching reporting date", "final touching reported date and time",
    "final touching reported date time", "final touching reporting",
    "final touching date and time", "final touching date time",
    "final touching date", "final touching time", "final touching",
    "final touch", "final reporting", "trip close date",
    "closed date", "closing date", "delivery date", "actual arrival date",
]
LATE_HRS_ALIASES: List[str] = [
    "late hrs", "late hr", "late hours", "late hour", "latehrs",
    "delay hrs", "delay hr", "delay hours", "delay hour", "late time", "late duration",
]
ALIAS: Dict[str, List[str]] = {
    "client": [
        "client", "client name", "client code", "customer", "customer name",
        "party", "party name", "account", "account name", "company", "company name",
        "consignor", "consignee", "shipper",
    ],
    "branch": [
        *CTRL_BRANCH_ALIASES, "branch name", "branch code", "branch",
        "control branch", "ctrl branch", "origin branch", "origin", "from",
        "ro", "hub", "location", "depot", "zone", "region",
    ],
    "foreman": ["foreman name", "forman name", "foreman", "forman", "supervisor", "incharge", "driver name", "driver", "staff"],
    "route": ["route", "route name", "route desc", "lane", "corridor", "sector", "trip route", "from to"],
    "from": ["from", "from city", "from location", "from branch", "origin", "origin city", "source", "source city", "loading point", "pickup"],
    "to": ["to", "to city", "to location", "to branch", "destination", "destination city", "dest", "dest city", "unloading point", "drop location"],
    "tripId": [
        "trip id", "tripid", "trip no", "trip number", "consignment no", "docket no",
        "lr no", "challan", "cn no", "indent no", "indent id", "order no",
        "placement id", "placement no", "booking id", "ref no", "reference no",
    ],
    "vehicle": [
        "vehicle number", "vehicle no", "vehicle num", "vehicle", "veh no", "veh number",
        "truck number", "truck no", "truck", "lorry no", "lorry",
        "reg no", "regn no", "registration no", "registration number", "rc no", "gaadi no", "fleet no",
    ],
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
DELAY_KEYWORDS = ("delay", "late", "breakdown", "jam", "leak", "rest", "tyre", "rain", "congestion", "sickness")
HEADER_HINT_WORDS = {w for vals in ALIAS.values() for p in vals for w in p.split() if len(w) >= 2}
MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
AI_REASON_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    ("Tyre", ("tyre", "tire", "puncture", "puncher", "wheel", "flat")),
    ("Breakdown", ("breakdown", "break down", "engine", "mechanical", "fault", "radiator", "clutch", "gear", "axle", "battery", "brake", "belt", "coolant", "leak", "repair", "workshop", "mechanic", "wire", "shaft")),
    ("Accident", ("accident", "crash", "hit", "collision", "police", "challan")),
    ("Traffic", ("traffic", "jam", "congestion", "rush", "block", "blocked", "toll", "no entry", "no-entry", "noentry", "diversion", "border", "checkpost", "check post", "barrier")),
    ("Weather", ("rain", "fog", "weather", "storm", "flood", "waterlog", "heavy rain")),
    ("Sleep", ("sleep", "sleeping", "rest", "nap", "fatigue", "tired", "sick", "sickness", "unwell", "fever", "personal", "food", "dinner", "lunch", "tea", "break", "dhaba")),
    ("NoResponse", ("not responding", "no response", "switch off", "switched off", "not picking", "call not", "unreachable", "offline", "gps off", "phone off", "not reachable")),
    ("Touching", ("touching", "hub halt", "mid route", "enroute stop", "route stop")),
    ("Hold", ("hold", "halted", "halt", "stop at", "stopped at", "parked", "waiting", "wait", "stand", "standing")),
    ("Unloading", ("unloading", "unload", "offload", "delivery queue", "dock")),
    ("Loading", ("loading", "load", "late load", "material", "dispatch", "pickup")),
    ("Fuel", ("fuel", "diesel", "cng", "petrol", "refuel", "tank")),
    ("Paperwork", ("paper", "document", "eway", "e-way", "bill", "invoice", "lr", "pod", "permit", "rc", "docket")),
    ("LateStart", ("late departure", "late start", "late out", "delayed start", "start late")),
]

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMA_VERSION = 9
SHARED_BACKUP_PATH = os.path.join(tempfile.gettempdir(), "fleet_dashboard_niteshapp_state_v9.json")
STATE_LOCK = threading.Lock()


def classify_one_word_reason(remark: str) -> str:
    txt = str(remark or "").strip().lower()
    if not txt or txt in BLANK_MARKERS or txt in {"delayed", "delay", "late"}:
        return "Unspecified"
    for label, keywords in AI_REASON_RULES:
        if any(kw in txt for kw in keywords):
            return label
    return "Other"


def norm(s: object) -> str:
    raw = str(s if s is not None else "").strip().lower()
    return re.sub(r"\s+", " ", re.sub(r"[_.\-:(),/#\[\]]+", " ", raw)).strip()


def norm_amp(s: object) -> str:
    raw = norm(s).replace("&", " and ").replace("/", " ")
    return re.sub(r"\s+", " ", re.sub(r"\bdt\b", "date", raw)).strip()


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
    skip = (
        "remark", "reason", "status", "location", "hub", "branch", "place", "city",
        "placement", "loading", "dispatch", "origin", "start", "indent",
    )
    norm_keys = [(k, norm_amp(k)) for k in keys]
    for a in FINAL_TOUCH_ALIASES:
        for orig, nk in norm_keys:
            if not any(sw in nk for sw in skip) and nk == a:
                return orig
    for a in FINAL_TOUCH_ALIASES:
        for orig, nk in norm_keys:
            if not any(sw in nk for sw in skip) and a in nk:
                return orig
    return None


def find_late_hrs_key(keys: List[str]) -> Optional[str]:
    skip = ("reason", "remark", "flag", "status", "comment")
    norm_keys = [(k, norm(k)) for k in keys]
    for a in LATE_HRS_ALIASES:
        for orig, nk in norm_keys:
            if not any(sw in nk for sw in skip) and nk == a:
                return orig
    for a in LATE_HRS_ALIASES:
        for orig, nk in norm_keys:
            if not any(sw in nk for sw in skip) and a in nk:
                return orig
    for orig, nk in norm_keys:
        if nk == "late":
            return orig
    return None


def get_val(row: Dict[str, object], key: str) -> str:
    wanted = ALIAS.get(key, [])
    norm_keys = [(k, norm(k)) for k in row.keys()]
    veh_skip = ("type", "size", "capacity", "model", "make", "owner", "vendor", "status", "category")
    for a in wanted:
        for orig, nk in norm_keys:
            if key == "foreman" and ("controlling" in nk or "controling" in nk):
                continue
            if nk == a:
                v = str(row.get(orig, "") or "").strip()
                if v:
                    return v
    for a in wanted:
        pat = re.compile(r"\b" + re.escape(a) + r"\b") if len(a) <= 3 else None
        for orig, nk in norm_keys:
            if key == "foreman" and ("controlling" in nk or "controling" in nk):
                continue
            if key == "vehicle" and any(sw in nk for sw in veh_skip):
                continue
            if (bool(pat.search(nk)) if pat else (a in nk)):
                v = str(row.get(orig, "") or "").strip()
                if v:
                    return v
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
        frac = num - int(num)
        return round(frac * 1440) % 1440 if (num >= 1 and frac > 0.0001) else None
    m = re.search(r"(\d{1,2}):(\d{2})(?::\d{2})?\s*(am|pm)?", s.lower())
    if not m:
        return None
    h, mn, ap = int(m.group(1)), int(m.group(2)), m.group(3)
    if not (0 <= mn <= 59):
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


def parse_late_hours_float(raw_val: str) -> float:
    s = str(raw_val if raw_val is not None else "").strip().lower()
    if not s or s in BLANK_MARKERS or re.match(r"^(?:1899-12-30|1900-01-00)\s+00:00(?::00)?$", s):
        return 0.0
    if s in {"on time", "ontime", "on-time", "no delay", "no", "ok", "nil", "zero"} or (s.startswith("-") and re.search(r"\d", s)):
        return 0.0
    tm = re.search(r"(\d+):(\d{2})(?::(\d{2}))?", s)
    if tm:
        h, m, sec = int(tm.group(1)), int(tm.group(2)), int(tm.group(3) or 0)
        dm = re.match(r"^(\d{4})-(\d{2})-(\d{2})\s+", s)
        if dm and dm.group(0).startswith("1900-01-"):
            h += int(dm.group(3)) * 24
        return round(h + m / 60.0 + sec / 3600.0, 2)
    m_min = re.search(r"(\d+(?:\.\d+)?)\s*(?:min|mins|minute|minutes|m\b)", s)
    if m_min:
        return round(float(m_min.group(1)) / 60.0, 2)
    nums = re.findall(r"\d+(?:\.\d+)?", s.replace(",", ""))
    return round(float(nums[0]), 2) if nums else 0.0


def get_delay_band(late_hours: float) -> str:
    if late_hours <= 0:
        return "On-Time"
    if late_hours < 1:
        return "0-1 hrs"
    if late_hours < 2:
        return "1-2 hrs"
    if late_hours < 5:
        return "2-5 hrs"
    if late_hours < 10:
        return "5-10 hrs"
    return "10 Above"


def normalize_ft_display(raw_val: object) -> str:
    s = str(raw_val if raw_val is not None else "").strip()
    if s and re.fullmatch(r"\d+(?:\.\d+)?", s):
        num = float(s)
        if 30000 <= num <= 90000:
            total_secs = round(num * 86400)
            dt = datetime(1899, 12, 30) + timedelta(seconds=total_secs)
            return dt.strftime("%d-%m-%Y %H:%M") if (total_secs % 86400) else dt.strftime("%d-%m-%Y")
    return s


def extract_iso_date(ft_str: str) -> str:
    s = normalize_ft_display(ft_str)
    if not s:
        return ""
    m = re.search(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    m = re.search(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})\b", s)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        if mo > 12 and d <= 12:
            d, mo = mo, d
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    m = re.search(r"\b(\d{1,2})[-\s](jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*[-\s,]+(\d{2,4})\b", s, re.I)
    if m:
        d, mo, y = int(m.group(1)), MONTH_MAP.get(m.group(2).lower(), 0), int(m.group(3))
        if y < 100:
            y += 2000
        if mo and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+(\d{1,2})[,\s]+(\d{2,4})\b", s, re.I)
    if m:
        mo, d, y = MONTH_MAP.get(m.group(1).lower(), 0), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        if mo and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    return ""


def is_final_touch_reported(raw_val: str) -> bool:
    s = normalize_ft_display(raw_val)
    low = s.lower()
    if low in NOT_REPORTED_MARKERS or re.match(r"^(?:1899-12-30|1900-01-00)\s+00:00(?::00)?$", low) or re.fullmatch(r"0{1,2}:0{2}(?::0{2})?", low):
        return False
    return bool(TIME_PATTERN.search(s) or DATE_PATTERN.search(s))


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
    cleaned = re.sub(r"\\.", "", re.sub(r'"[^"]*"', "", code.split(";", 1)[0].lower()))
    cleaned = re.sub(r"\[[^\]]*\]", lambda m: m.group(0) if re.fullmatch(r"\[(?:h+|m+|s+)\]", m.group(0)) else "", cleaned)
    has_date, has_time = bool(re.search(r"[yd]", cleaned)), bool(re.search(r"(?:h|s|am/pm|\[h+\]|\[m+\])", cleaned))
    if has_date and has_time:
        return "datetime"
    return "date" if has_date else ("time" if has_time else "number")


def _format_excel_num(val_float: float, fmt_kind: str) -> str:
    if fmt_kind == "time":
        total_mins = round(abs(val_float) * 1440)
        return f"{'-' if val_float < 0 else ''}{total_mins // 60:02d}:{total_mins % 60:02d}"
    if fmt_kind in ("date", "datetime") and 1 <= val_float <= 90000:
        total_secs = round(val_float * 86400)
        dt = datetime(1899, 12, 30) + timedelta(seconds=total_secs)
        return dt.strftime("%d-%m-%Y %H:%M") if (fmt_kind == "datetime" or (total_secs % 86400)) else dt.strftime("%d-%m-%Y")
    return str(int(round(val_float))) if abs(val_float - round(val_float)) < 1e-9 else f"{val_float:.4f}".rstrip("0").rstrip(".")


def _parse_styles(zf: zipfile.ZipFile, names_map: Dict[str, str]) -> Tuple[Dict[int, str], List[int]]:
    custom_fmts: Dict[int, str] = {}
    cell_xfs: List[int] = []
    if "xl/styles.xml" not in names_map:
        return custom_fmts, cell_xfs
    try:
        for elem in ET.fromstring(zf.read(names_map["xl/styles.xml"])):
            etag = _local_tag(elem.tag)
            if etag == "numFmts":
                for nf in elem:
                    if _local_tag(nf.tag) == "numFmt" and nf.attrib.get("numFmtId", "").isdigit():
                        custom_fmts[int(nf.attrib["numFmtId"])] = nf.attrib.get("formatCode", "")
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
    alias_phrases = {norm(p) for vals in ALIAS.values() for p in vals if p}
    best_idx = 0
    best_score = (-1, -1, -1)
    for i, row in enumerate(grid[:30]):
        non_empty = [str(c).strip() for c in row if str(c).strip()]
        if len(non_empty) < 2:
            continue
        norm_cells = [norm(c) for c in non_empty]
        phrase_hits = sum(1 for nc in norm_cells if nc in alias_phrases)
        token_hits = len({tok for nc in norm_cells for tok in nc.split()} & HEADER_HINT_WORDS)
        score = (phrase_hits * 3 + token_hits, len(non_empty), -i)
        if score > best_score:
            best_score = score
            best_idx = i
    if best_score[0] < 0:
        for i, row in enumerate(grid[:30]):
            if any(str(c).strip() for c in row):
                best_idx = i
                break
    headers, seen = [], {}
    for c_i, h in enumerate(grid[best_idx]):
        name = re.sub(r"\s+", " ", str(h).strip()) or f"col_{c_i + 1}"
        seen[name] = seen.get(name, 0) + 1
        headers.append(name if seen[name] == 1 else f"{name}_{seen[name]}")
    out = []
    for row in grid[best_idx + 1 :]:
        if any(str(c).strip() for c in row):
            out.append({h: (str(row[c_i]).strip() if c_i < len(row) else "") for c_i, h in enumerate(headers)})
    return out


class _HTMLTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.grid: List[List[str]] = []
        self._row: Optional[List[str]] = None
        self._cell: Optional[List[str]] = None

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t == "tr":
            self._row = []
        elif t in ("td", "th") and self._row is not None:
            self._cell = []
        elif t == "br" and self._cell is not None:
            self._cell.append(" ")

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("td", "th") and self._row is not None and self._cell is not None:
            self._row.append(re.sub(r"\s+", " ", "".join(self._cell)).strip())
            self._cell = None
        elif t == "tr" and self._row is not None:
            if any(c.strip() for c in self._row):
                self.grid.append(self._row)
            self._row = None


def parse_html_table_bytes(data: bytes) -> List[Dict[str, str]]:
    text = ""
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if "<tr" not in text.lower():
        return []
    parser = _HTMLTableParser()
    parser.feed(text)
    return _rows_to_dicts(parser.grid)


def parse_xlsx_stdlib(data: bytes) -> List[Dict[str, str]]:
    all_dicts: List[Dict[str, str]] = []
    with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
        names_map = {n.replace("\\", "/").lower(): n for n in zf.namelist()}
        custom_fmts, cell_xfs = _parse_styles(zf, names_map)
        shared_strings: List[str] = []
        if "xl/sharedstrings.xml" in names_map:
            for si in ET.fromstring(zf.read(names_map["xl/sharedstrings.xml"])):
                if _local_tag(si.tag) != "si":
                    continue
                parts = []
                for child in si:
                    ctag = _local_tag(child.tag)
                    if ctag == "t":
                        parts.append(child.text or "")
                    elif ctag == "r":
                        parts.extend(rc.text or "" for rc in child if _local_tag(rc.tag) == "t")
                shared_strings.append("".join(parts))

        sheets: List[Tuple[int, str]] = []
        for low, orig in names_map.items():
            if low.startswith("xl/worksheets/") and low.endswith(".xml") and "/_rels/" not in low:
                m = re.fullmatch(r"xl/worksheets/sheet(\d*)\.xml", low)
                order = int(m.group(1)) if (m and m.group(1).isdigit()) else 999
                sheets.append((order, orig))
        sheets.sort(key=lambda x: (x[0], x[1]))

        for _, sname in sheets:
            grid, max_cols = [], 0
            for elem in ET.fromstring(zf.read(sname)).iter():
                if _local_tag(elem.tag) != "row":
                    continue
                cell_map, next_col = {}, 0
                for c in elem:
                    if _local_tag(c.tag) != "c":
                        continue
                    col_i = _col_letter_to_idx(c.attrib.get("r", ""), next_col)
                    next_col = col_i + 1
                    ctype, style_attr, val_text = c.attrib.get("t", ""), c.attrib.get("s", ""), ""
                    if ctype == "inlineStr":
                        val_text = "".join(sub.text for sub in c.iter() if _local_tag(sub.tag) == "t" and sub.text)
                    else:
                        v_raw = next((sub.text for sub in c if _local_tag(sub.tag) == "v" and sub.text is not None), "")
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
                                s_idx = int(style_attr) if style_attr.isdigit() else -1
                                fmt_id = cell_xfs[s_idx] if 0 <= s_idx < len(cell_xfs) else 0
                                val_text = _format_excel_num(num_val, _classify_num_fmt(fmt_id, custom_fmts))
                            except ValueError:
                                val_text = v_raw
                        else:
                            val_text = v_raw
                    cell_map[col_i] = val_text
                    max_cols = max(max_cols, col_i + 1)
                if cell_map:
                    grid.append([cell_map.get(i, "") for i in range(max_cols)])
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
    first_line = next((ln for ln in text.splitlines() if ln.strip()), "")
    delim = "\t" if first_line.count("\t") > first_line.count(",") else ","
    return _rows_to_dicts([list(r) for r in csv.reader(io.StringIO(text), delimiter=delim) if any(str(c).strip() for c in r)])


def parse_pandas_fallback(data: bytes) -> List[Dict[str, str]]:
    import pandas as pd
    out: List[Dict[str, str]] = []
    for df in pd.read_excel(io.BytesIO(data), sheet_name=None, header=None, dtype=str).values():
        grid = [[str(v).strip() for v in row] for row in df.fillna("").values.tolist()]
        out.extend(_rows_to_dicts(grid))
    return out


def clean_rows(raw: List[Dict[str, str]]) -> Tuple[List[Dict[str, object]], Dict[str, str]]:
    out: List[Dict[str, object]] = []
    skipped_transit = 0
    skipped_unmapped = 0
    all_headers: List[str] = []
    seen_h = set()
    for r in raw[:20]:
        for k in r.keys():
            ks = str(k).strip()
            if ks and ks not in seen_h:
                seen_h.add(ks)
                all_headers.append(ks)

    meta: Dict[str, str] = {
        "branch": find_ctrl_branch_key(all_headers) or "",
        "final_touch": find_final_touch_key(all_headers) or "",
        "late_hrs": find_late_hrs_key(all_headers) or "",
        "raw_count": str(len(raw)),
        "skipped_transit": "0",
        "skipped_unmapped": "0",
        "detected_headers": ", ".join(all_headers[:12]),
    }

    for x in raw:
        keys = list(x.keys())
        trip_id, client = get_val(x, "tripId"), get_val(x, "client") or "Unknown"
        from_val, to_val = get_val(x, "from"), get_val(x, "to")
        route_val = get_val(x, "route") or (f"{from_val} → {to_val}" if from_val and to_val else "Unknown")
        vehicle = (get_val(x, "vehicle") or "Unassigned").upper()
        if not (trip_id or client != "Unknown" or vehicle != "UNASSIGNED" or route_val != "Unknown"):
            skipped_unmapped += 1
            continue

        status, ft_key = get_val(x, "status"), find_final_touch_key(keys)
        if ft_key is not None:
            raw_ft = normalize_ft_display(x.get(ft_key, ""))
            is_closed = is_final_touch_reported(raw_ft)
            final_touching = raw_ft if is_closed else ""
        else:
            final_touching = ""
            st_low = status.lower().strip()
            is_neg = bool(re.search(r"\b(?:not|unreported|undelivered|incomplete|in[- ]?transit|pending|open|running|cancel\w*)\b", st_low))
            is_closed = bool(not is_neg and re.search(r"clos|complet|deliver|report|arriv|reach|unload|\bend\b|\bdone\b", st_low))
        if not is_closed:
            skipped_transit += 1
            continue

        reason, late_key = get_val(x, "reason"), find_late_hrs_key(keys)
        if late_key is not None:
            raw_late = str(x.get(late_key) or "").strip()
            late_hrs_float = parse_late_hours_float(raw_late)
            is_delayed = late_hrs_float > 0
            late_hrs_display = raw_late if is_delayed else ""
            delay = round(late_hrs_float * 60) if is_delayed else 0
        else:
            delay = delay_minutes(parse_time(get_val(x, "planned")), parse_time(get_val(x, "actual")))
            if delay is None and (dm := parse_positive_num(get_val(x, "delay_min"))) is not None:
                delay = round(dm)
            is_delayed = check_fallback_delayed(delay, status, reason)
            late_hrs_float = round((delay or 0) / 60.0, 2) if is_delayed else 0.0
            late_hrs_display = f"{delay} min" if (is_delayed and delay) else ""

        ctrl_key = find_ctrl_branch_key(keys)
        branch = ((str(x.get(ctrl_key)).strip() if x.get(ctrl_key) is not None else "") or "Unassigned") if ctrl_key is not None else (get_val(x, "branch") or from_val or "Unknown")
        delay_label = reason or late_hrs_display or ("Delayed" if is_delayed else "")

        out.append({
            "tripId": trip_id, "client": client, "branch": branch,
            "foreman": get_val(x, "foreman") or "Unassigned", "route": route_val,
            "vehicle": vehicle, "status": status, "finalTouching": final_touching,
            "arrivalDate": extract_iso_date(final_touching), "lateHrs": late_hrs_display,
            "lateHrsFloat": late_hrs_float, "delayBand": get_delay_band(late_hrs_float) if is_delayed else "On-Time",
            "reason": delay_label, "aiReason": classify_one_word_reason(delay_label) if is_delayed else "On-Time",
            "delay": delay, "isClosed": True, "isDelayed": is_delayed,
        })
    meta["skipped_transit"] = str(skipped_transit)
    meta["skipped_unmapped"] = str(skipped_unmapped)
    return out, meta


def parse_file_bytes(data: bytes, filename: str) -> Tuple[List[Dict[str, object]], Optional[str], Dict[str, str]]:
    low = filename.lower()
    raw_dicts: List[Dict[str, str]] = []
    last_exc: Optional[Exception] = None
    try:
        if low.endswith(".csv"):
            raw_dicts = parse_csv_bytes(data)
        elif low.endswith((".xlsx", ".xlsm")):
            try:
                raw_dicts = parse_xlsx_stdlib(data)
            except Exception as exc:
                last_exc = exc
                raw_dicts = []
            if not raw_dicts:
                try:
                    raw_dicts = parse_pandas_fallback(data)
                except Exception as exc:
                    last_exc = last_exc or exc
            if not raw_dicts and b"<tr" in data.lower():
                raw_dicts = parse_html_table_bytes(data)
            if not raw_dicts and not data.startswith(b"PK") and b"\x00" not in data[:1024]:
                raw_dicts = parse_csv_bytes(data)
        elif low.endswith(".xls"):
            try:
                raw_dicts = parse_pandas_fallback(data)
            except Exception as exc:
                last_exc = exc
                raw_dicts = []
            if not raw_dicts and b"<tr" in data.lower():
                raw_dicts = parse_html_table_bytes(data)
            if not raw_dicts and not data.startswith(b"\xd0\xcf\x11\xe0") and b"\x00" not in data[:1024]:
                raw_dicts = parse_csv_bytes(data)
        else:
            return [], f"Unsupported format: {filename}", {}
    except Exception as exc:
        return [], f"{filename} read error ({exc}). Please save as .xlsx or .csv.", {}

    if not raw_dicts and last_exc is not None:
        return [], f"{filename} read error ({last_exc}). Please save as .xlsx or .csv.", {}

    cleaned, meta = clean_rows(raw_dicts)
    if not cleaned:
        raw_cnt = int(meta.get("raw_count", "0") or 0)
        skipped = int(meta.get("skipped_transit", "0") or 0)
        unmapped = int(meta.get("skipped_unmapped", "0") or 0)
        hdrs = meta.get("detected_headers", "")
        hdr_note = f" Detected columns: [{hdrs}]" if hdrs else ""
        if raw_cnt == 0:
            return [], f"{filename}: sheet mein koi readable rows nahi mile. Please check file blank/protected to nahi hai.", meta
        if skipped > 0 and unmapped == 0:
            return [], f"{filename}: sabhi {skipped} rows In-Transit hain (Final Touching/Closed status blank hai).{hdr_note}", meta
        if skipped > 0:
            return [], f"{filename}: {skipped} rows In-Transit aur {unmapped} rows unmapped hain.{hdr_note}", meta
        return [], f"{filename}: column headers match nahi hue ({unmapped} rows skipped).{hdr_note}", meta
    return cleaned, None, meta


def key_of(r: Dict[str, object]) -> str:
    tid = str(r.get("tripId", "")).strip()
    return f"ID:{tid}" if tid else f"ROW:{r.get('client','')}|{r.get('branch','')}|{r.get('route','')}|{r.get('vehicle','')}|{r.get('foreman','')}|{r.get('finalTouching','')}|{r.get('lateHrs','')}"


def merge_rows(base: List[Dict[str, object]], incoming: List[Dict[str, object]]) -> List[Dict[str, object]]:
    merged = list(base)
    idx = {key_of(r): i for i, r in enumerate(merged)}
    for r in incoming:
        k = key_of(r)
        if k in idx:
            merged[idx[k]] = r
        else:
            idx[k] = len(merged)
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
    cands = [(os.path.getmtime(os.path.join(DATA_DIR, f)), os.path.join(DATA_DIR, f))
             for f in entries if not f.startswith("~$") and f.lower().endswith((".xlsx", ".xlsm", ".xls", ".csv")) and os.path.isfile(os.path.join(DATA_DIR, f))]
    return sorted(cands, key=lambda x: x[0], reverse=True)[0][1] if cands else None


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
            if isinstance(obj, dict) and obj.get("schema_version") == SCHEMA_VERSION and isinstance(obj.get("rows"), list):
                return obj
    except (OSError, ValueError):
        pass
    return None


@st.cache_resource
def get_shared_state() -> Dict[str, object]:
    backup = load_backup()
    if backup and backup.get("source") in ("upload", "cleared"):
        return backup
    return {"schema_version": SCHEMA_VERSION, "source": None, "filename": "", "rows": [], "error": "", "meta": {}}


def load_repo_into_state(state: Dict[str, object]) -> None:
    repo_file = find_repo_data_file()
    if not repo_file:
        state.update({"schema_version": SCHEMA_VERSION, "source": "none", "filename": "", "rows": [], "error": "", "meta": {}})
        return
    try:
        with open(repo_file, "rb") as f:
            rows, err, meta = parse_file_bytes(f.read(), os.path.basename(repo_file))
        state.update({"schema_version": SCHEMA_VERSION, "source": "repo" if rows else "none", "filename": os.path.basename(repo_file), "rows": rows, "error": err or "", "meta": meta})
    except OSError as exc:
        state.update({"schema_version": SCHEMA_VERSION, "source": "none", "filename": os.path.basename(repo_file), "rows": [], "error": str(exc), "meta": {}})


def safe_rerun() -> None:
    try:
        st.rerun()
    except AttributeError:
        st.experimental_rerun()


# ---------- Synchronize Shared Data ----------
shared_state = get_shared_state()
with STATE_LOCK:
    if shared_state.get("source") is None:
        load_repo_into_state(shared_state)

repo_candidate = find_repo_data_file()
rows_to_render = [r for r in shared_state.get("rows", []) if r.get("isClosed")]
has_data = bool(rows_to_render)
col_meta = shared_state.get("meta") or {}


def render_file_controls() -> None:
    st.caption("Closed trips only (In-Transit excluded). Delay = Late Hrs | Branch = Controlling Staff Name.")
    if has_data and col_meta:
        st.caption(f"Matched → Branch: `{col_meta.get('branch') or 'Fallback'}` | Closed: `{col_meta.get('final_touch') or 'Fallback'}` | Delay: `{col_meta.get('late_hrs') or 'Fallback'}`")
    uploaded_files = st.file_uploader("Upload Excel / CSV file", type=["xlsx", "xls", "csv"], accept_multiple_files=True, key=f"uploader_{st.session_state.get('uploader_nonce', 0)}")
    if uploaded_files:
        merged_new = [r for r in shared_state.get("rows", []) if r.get("isClosed")]
        file_names, errors, last_meta, total_skipped = [], [], {}, 0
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
                shared_state.update({"schema_version": SCHEMA_VERSION, "source": "upload", "filename": ", ".join(file_names), "rows": merged_new, "error": " | ".join(errors), "meta": last_meta})
                save_backup(shared_state)
            st.session_state["uploader_nonce"] = st.session_state.get("uploader_nonce", 0) + 1
            st.session_state["show_file_panel"] = False
            safe_rerun()
        elif errors:
            st.error(" | ".join(errors))

    c1, c2 = st.columns(2)
    with c1:
        if st.button("🗑 Remove File", key="btn_clear_shared"):
            with STATE_LOCK:
                shared_state.update({"schema_version": SCHEMA_VERSION, "source": "cleared", "filename": "", "rows": [], "error": "", "meta": {}})
                save_backup(shared_state)
            st.session_state["uploader_nonce"] = st.session_state.get("uploader_nonce", 0) + 1
            safe_rerun()
    with c2:
        if repo_candidate and st.button("🔄 Load Repo", key="btn_load_repo"):
            with STATE_LOCK:
                load_repo_into_state(shared_state)
                save_backup(shared_state)
            safe_rerun()


if hasattr(st, "popover"):
    with st.popover("📤", help="Upload File / Remove File"):
        render_file_controls()
else:
    if st.button("📤", key="btn_toggle_file_panel", help="Upload File / Remove File"):
        st.session_state["show_file_panel"] = not st.session_state.get("show_file_panel", False)
    if st.session_state.get("show_file_panel", not has_data):
        render_file_controls()

src, fname, err_msg = shared_state.get("source"), shared_state.get("filename", ""), shared_state.get("error", "")
if rows_to_render:
    status_text = f"{len(rows_to_render)} closed trips loaded (auto-synced from repo: {fname})" if src == "repo" else f"{len(rows_to_render)} closed trips loaded (synced across laptop & mobile)"
elif err_msg:
    status_text = f"Data error: {err_msg}"
elif src == "cleared":
    status_text = "Data removed. Click 📤 icon above to upload Excel or reload repo file."
else:
    status_text = "No closed trip data yet — upar 📤 icon pe click karke Excel upload karein."

WA_SVG_ICON = (
    '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
    '<path d="M20.52 3.48A11.86 11.86 0 0 0 12.05 0C5.5 0 .16 5.33.16 11.89c0 2.1.55 4.14 1.59 5.95L0 24l6.33-1.66a11.85 11.85 0 0 0 5.72 1.46h.01c6.55 0 11.89-5.34 11.89-11.9 0-3.18-1.24-6.16-3.43-8.42zM12.06 21.8h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.76.99 1-3.66-.24-.38a9.84 9.84 0 0 1-1.51-5.27c0-5.45 4.44-9.89 9.9-9.89 2.64 0 5.13 1.03 7 2.9a9.83 9.83 0 0 1 2.9 7c0 5.46-4.44 9.9-9.89 9.9zm5.43-7.41c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.17-.17.2-.35.22-.64.07-.3-.15-1.26-.46-2.39-1.48-.88-.79-1.48-1.76-1.65-2.06-.17-.3-.02-.46.13-.6.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.62-.92-2.22-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.88 1.22 3.08.15.2 2.1 3.2 5.08 4.49.71.31 1.26.49 1.69.63.71.23 1.36.2 1.87.12.57-.08 1.76-.72 2.01-1.41.25-.7.25-1.29.17-1.42-.07-.12-.27-.2-.57-.35z"/>'
    '</svg>'
)

rows_json = json.dumps(rows_to_render, ensure_ascii=False).replace("</", "<\\/")
status_json = json.dumps(status_text, ensure_ascii=False).replace("</", "<\\/")
wa_icon_json = json.dumps(WA_SVG_ICON, ensure_ascii=False).replace("</", "<\\/")
status_is_err_json = "true" if (not rows_to_render and bool(err_msg)) else "false"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="theme-color" content="#0d162b">
<title>Fleet Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/html2canvas@1.4.1/dist/html2canvas.min.js"></script>
<style>
:root{
  --nav:rgba(13,22,43,0.84);--blue:#2563eb;--ink:#17233b;--muted:#5c6c84;
  --line:rgba(255,255,255,0.72);--glass:rgba(255,255,255,0.68);
  --shadow:0 8px 22px -12px rgba(23,35,59,0.16), inset 0 1px 0 rgba(255,255,255,0.92);
  --red:#c43e35;--green:#0f7651;--amber:#b45309;--purple:#6d28d9;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0;width:100%;min-height:100%;overflow-x:hidden}
body{
  font-family:Inter,Segoe UI,Arial,sans-serif;color:var(--ink);
  background:radial-gradient(circle at 12% 14%, rgba(96,165,250,0.34), transparent 38%),
    radial-gradient(circle at 86% 18%, rgba(167,139,250,0.28), transparent 40%),
    radial-gradient(circle at 72% 88%, rgba(45,212,191,0.26), transparent 42%),
    linear-gradient(135deg, #e8f0fe 0%, #f1f5fb 48%, #e6eef9 100%);
}
.layout{display:flex;min-height:100vh;width:100%}
.sidebar{
  width:228px;background:var(--nav);backdrop-filter:blur(22px) saturate(160%);-webkit-backdrop-filter:blur(22px) saturate(160%);
  border-right:1px solid rgba(255,255,255,0.14);box-shadow:8px 0 32px rgba(10,18,36,0.22);
  color:#fff;padding:20px 14px;flex-shrink:0;position:sticky;top:0;height:100vh;overflow-y:auto;z-index:20;
}
.brand{font-size:19px;font-weight:800;margin:2px 8px 20px;letter-spacing:0.3px;white-space:nowrap}
.nav-list{display:flex;flex-direction:column;gap:4px}
.navitem{
  display:flex;align-items:center;gap:9px;padding:10px 12px;border-radius:11px;color:#cbd5e1;
  font-size:12.5px;font-weight:600;cursor:pointer;border:1px solid transparent;user-select:none;
  transition:transform 0.22s ease, background 0.22s ease, color 0.2s ease, box-shadow 0.24s ease;
}
.navitem .ico{display:inline-flex;align-items:center;justify-content:center;width:18px;font-size:13px;flex-shrink:0}
.navitem:hover{background:rgba(255,255,255,0.1);color:#fff;transform:translateX(4px)}
.navitem.active{
  background:linear-gradient(135deg, rgba(37,99,235,0.88), rgba(6,182,212,0.72));
  border-color:rgba(255,255,255,0.32);color:#fff;transform:translateX(5px);box-shadow:0 8px 20px -8px rgba(37,99,235,0.65);
}
@keyframes panelReveal{0%{opacity:0;transform:translateY(8px)}100%{opacity:1;transform:translateY(0)}}
.page-animate{animation:panelReveal 0.26s ease}
.main{flex:1;min-width:0;padding:18px 22px 28px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.top-left{min-width:0;flex:1 1 220px}
h1{font-size:21px;margin:0;letter-spacing:-0.3px}
.status-msg{font-size:11px;color:var(--green);font-weight:600;margin-top:3px}
.status-msg.err{color:var(--red)}

.wa-mini{
  display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;padding:0;border-radius:7px;cursor:pointer;
  border:1px solid rgba(22,163,74,0.35);background:rgba(220,252,231,0.95);color:#16a34a;flex-shrink:0;
  transition:transform 0.15s ease, background 0.15s ease, color 0.15s ease;
}
.wa-mini svg{width:13.5px;height:13.5px;display:block}
.wa-mini:hover{background:#16a34a;color:#fff;border-color:#16a34a;transform:translateY(-1px)}
.wa-mini:active{transform:scale(0.95)}

.wa-toast{
  position:fixed;bottom:18px;right:18px;z-index:9999;max-width:390px;
  background:rgba(15,23,42,0.94);color:#fff;padding:10px 14px;border-radius:10px;
  font-size:11.5px;font-weight:600;line-height:1.4;box-shadow:0 10px 26px rgba(15,23,42,0.34);
  opacity:0;transform:translateY(10px);pointer-events:none;transition:opacity 0.2s ease, transform 0.2s ease;
}
.wa-toast.show{opacity:1;transform:translateY(0)}

.filter-strip{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:8px}
.flt-select{
  flex:1 1 170px;min-width:140px;border:1px solid rgba(203,213,225,0.9);background:rgba(255,255,255,0.92);
  border-radius:8px;padding:5.5px 9px;font-family:inherit;font-size:11px;font-weight:600;color:var(--ink);outline:none;cursor:pointer;
}
.flt-select:focus{border-color:rgba(37,99,235,0.6);box-shadow:0 0 0 2px rgba(37,99,235,0.12);background:#fff}
.flt-reset{
  border:1px solid rgba(203,213,225,0.85);background:#fff;color:#334155;
  border-radius:8px;padding:5.5px 11px;font-family:inherit;font-size:11px;font-weight:700;cursor:pointer;white-space:nowrap;
}
.flt-reset:hover{background:#f1f5f9}

.box-search-wrap{position:relative;display:flex;align-items:center;margin-bottom:8px}
.box-search-ico{position:absolute;left:9px;width:12px;height:12px;color:#64748b;pointer-events:none}
.box-search{
  width:100%;border:1px solid rgba(203,213,225,0.85);background:rgba(255,255,255,0.88);
  border-radius:8px;padding:5.5px 10px 5.5px 27px;font-family:inherit;font-size:11px;color:var(--ink);outline:none;
}
.box-search:focus{border-color:rgba(37,99,235,0.55);box-shadow:0 0 0 2px rgba(37,99,235,0.12);background:#fff}
.box-search::placeholder{color:#8a99ad}

.date-filter-bar{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end;margin-bottom:12px}
.df-group{display:flex;flex-direction:column;gap:4px;min-width:150px}
.df-label{font-size:10px;font-weight:800;color:#475569;text-transform:uppercase;letter-spacing:0.35px}
.df-input{border:1px solid rgba(203,213,225,0.9);background:rgba(255,255,255,0.92);border-radius:8px;padding:6px 9px;font-family:inherit;font-size:11.5px;color:var(--ink);outline:none}
.df-reset{border:1px solid rgba(203,213,225,0.85);background:#fff;color:#334155;border-radius:8px;padding:6.5px 12px;font-family:inherit;font-size:11px;font-weight:700;cursor:pointer}
.df-reset:hover{background:#f1f5f9}

.card{
  background:var(--glass);backdrop-filter:blur(16px) saturate(160%);-webkit-backdrop-filter:blur(16px) saturate(160%);
  border:1px solid var(--line);box-shadow:var(--shadow);border-radius:14px;padding:13px 15px;min-width:0;
}
.section-gap{margin-bottom:13px}
.status-outer{margin-bottom:13px;padding:11px 13px}
.status-top-bar{display:flex;justify-content:flex-end;margin-bottom:7px}
.summary-row{display:grid;grid-template-columns:1fr 1fr 2.2fr;gap:10px;align-items:stretch}
.status-box{
  width:100%;text-align:left;font-family:inherit;cursor:pointer;background:rgba(255,255,255,0.78);
  border:1.5px solid rgba(203,213,225,0.65);border-radius:11px;padding:9px 12px;display:flex;flex-direction:column;gap:3px;
  transition:transform 0.18s ease, background 0.2s ease;
}
.status-box:hover{transform:translateY(-1px);background:rgba(255,255,255,0.96)}
.box-closed{border-left:4px solid var(--green)}
.box-delay{border-left:4px solid var(--red)}
.box-closed.open{background:rgba(236,253,245,0.95);border-color:rgba(15,118,81,0.5)}
.box-delay.open{background:rgba(254,242,242,0.95);border-color:rgba(196,62,53,0.5)}
.s-head{display:flex;justify-content:space-between;align-items:center;gap:6px}
.s-title{font-size:11.5px;font-weight:800;color:var(--ink)}
.s-mid{display:flex;align-items:baseline;gap:6px}
.s-val{font-size:21px;font-weight:800;line-height:1.05;font-variant-numeric:tabular-nums}
.box-closed .s-val{color:var(--green)}
.box-delay .s-val{color:var(--red)}
.s-pct{font-size:10.5px;font-weight:700;color:var(--muted)}
.s-foot{display:flex;justify-content:space-between;align-items:center;font-size:9.5px;font-weight:700;color:var(--muted);padding-top:4px;border-top:1px solid rgba(148,163,184,0.22)}
.s-toggle{padding:1px 7px;border-radius:999px;background:rgba(15,23,42,0.06);color:#334155;font-size:9.5px;font-weight:800}
.status-box.open .s-toggle{background:rgba(37,99,235,0.14);color:var(--blue)}

.band-box{
  background:rgba(255,255,255,0.78);border:1.5px solid rgba(203,213,225,0.65);border-left:4px solid var(--amber);
  border-radius:11px;padding:9px 11px;display:flex;flex-direction:column;justify-content:center;gap:6px;
}
.band-pills{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}
.band-btn{border:1px solid rgba(203,213,225,0.75);background:#fff;border-radius:8px;padding:8px 4px;cursor:pointer;text-align:center;font-family:inherit;transition:all 0.16s ease}
.band-btn:hover{border-color:rgba(196,62,53,0.5);background:rgba(254,242,242,0.7)}
.band-btn.open{border-color:var(--red);background:rgba(254,226,226,0.9)}
.band-lbl{font-size:9.5px;font-weight:700;color:#475569;display:block;white-space:nowrap}
.band-num{font-size:15px;font-weight:800;color:var(--red);line-height:1.2}
.band-sub{font-size:9px;font-weight:700;color:#64748b}

.action-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:12px}
.action-kpi{
  text-align:left;font-family:inherit;cursor:pointer;background:rgba(255,255,255,0.82);
  border:1.5px solid rgba(203,213,225,0.72);border-radius:12px;padding:10px 13px;display:flex;flex-direction:column;gap:3px;
  transition:transform 0.16s ease, background 0.18s ease;
}
.action-kpi:hover{transform:translateY(-2px);background:#fff}
.action-kpi.ak-remove{border-left:4px solid #dc2626}.action-kpi.ak-warn{border-left:4px solid #d97706}
.action-kpi.ak-watch{border-left:4px solid #2563eb}.action-kpi.ak-good{border-left:4px solid #159a68}
.action-kpi.active.ak-remove{background:rgba(254,226,226,0.9);border-color:#dc2626}
.action-kpi.active.ak-warn{background:rgba(254,243,199,0.95);border-color:#d97706}
.action-kpi.active.ak-watch{background:rgba(219,234,254,0.92);border-color:#2563eb}
.action-kpi.active.ak-good{background:rgba(220,252,231,0.92);border-color:#159a68}
.ak-title{font-size:11px;font-weight:800;color:#334155}
.ak-num{font-size:22px;font-weight:800;line-height:1.1;font-variant-numeric:tabular-nums}
.ak-remove .ak-num{color:#dc2626}.ak-warn .ak-num{color:#b45309}.ak-watch .ak-num{color:#1d4ed8}.ak-good .ak-num{color:#0f7651}
.ak-sub{font-size:9.5px;font-weight:700;color:#64748b}

.policy-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:13px}
.policy-list{margin:6px 0 0;padding-left:18px;font-size:11.5px;line-height:1.6;color:#1e293b}
.policy-list li{margin-bottom:4px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:13px;margin-bottom:13px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:13px;margin-bottom:13px}

.ai-banner{
  display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;
  background:linear-gradient(135deg, rgba(124,58,237,0.12), rgba(37,99,235,0.1));
  border:1.5px solid rgba(124,58,237,0.28);border-radius:14px;padding:12px 15px;margin-bottom:13px;
}
.ai-badge{display:inline-flex;align-items:center;gap:5px;background:linear-gradient(135deg,#7c3aed,#2563eb);color:#fff;font-size:10.5px;font-weight:800;padding:3px 9px;border-radius:999px}
.ai-stats{display:flex;gap:12px;flex-wrap:wrap;align-items:center;font-size:11.5px;font-weight:700;color:#1e293b}

.chart-canvas-wrap{position:relative;height:255px;width:100%;background:rgba(255,255,255,0.72);border:1px solid rgba(203,213,225,0.5);border-radius:10px;padding:8px}
.chart-footer{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:9px;flex-wrap:wrap}
.raw-toggle-btn{border:1px solid rgba(37,99,235,0.3);background:rgba(239,246,255,0.95);color:var(--blue);border-radius:8px;padding:4.5px 10px;font-size:10.5px;font-weight:800;cursor:pointer;font-family:inherit}
.raw-toggle-btn.open{background:var(--blue);color:#fff;border-color:var(--blue)}
.chart-raw-drawer{margin-top:9px;background:rgba(255,255,255,0.88);border:1px solid rgba(203,213,225,0.7);border-radius:10px;padding:8px}

.status-dd{background:rgba(255,255,255,0.86);border:1px solid rgba(203,213,225,0.75);border-radius:10px;padding:10px 12px;margin-top:9px}
.dd-head{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap}
.dd-title{font-size:12px;font-weight:800;color:var(--ink)}
.dd-actions{display:flex;gap:6px;align-items:center}
.dd-close{border:1px solid rgba(148,163,184,0.45);background:rgba(241,245,249,0.95);color:#334155;border-radius:7px;padding:3px 9px;font-size:10.5px;font-weight:700;cursor:pointer;font-family:inherit;height:24px}

.dl-mini{
  border:1px solid rgba(15,118,81,0.3);background:rgba(236,253,245,0.95);color:var(--green);
  border-radius:7px;padding:3px 8px;font-size:10px;font-weight:800;cursor:pointer;font-family:inherit;
  white-space:nowrap;height:24px;display:inline-flex;align-items:center;
}
.dl-mini:hover{background:#d1fae5}
.section-title{font-size:12.5px;font-weight:800;margin:0 0 8px;display:flex;justify-content:space-between;align-items:center;gap:8px;color:var(--ink);flex-wrap:wrap}
.title-right{display:flex;align-items:center;gap:6px}
.badge-count{font-size:10.5px;font-weight:600;color:var(--muted);white-space:nowrap}

.tablewrap{overflow-x:auto;overflow-y:auto;-webkit-overflow-scrolling:touch;max-height:265px;border-radius:9px;border:1px solid rgba(203,213,225,0.55);background:rgba(255,255,255,0.62)}
.tablewrap.tall{max-height:520px}
table{width:100%;border-collapse:collapse;font-size:11.5px;white-space:nowrap}
th{text-align:left;color:#334155;background:rgba(226,232,240,0.9);font-size:10.5px;font-weight:800;position:sticky;top:0;z-index:2}
td,th{padding:7px 9px;border-bottom:1px solid rgba(203,213,225,0.5)}
td{color:#1e293b}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover{background:rgba(37,99,235,0.06)}
tbody tr.row-clickable{cursor:pointer}
tbody tr.row-selected{background:rgba(37,99,235,0.12)!important}
td.col-name, th.col-name{white-space:normal;word-break:break-word;overflow-wrap:anywhere;line-height:1.25;min-width:100px;max-width:210px}
.num{text-align:center;font-variant-numeric:tabular-nums}
.c-ok{color:var(--green);font-weight:700}.c-late{color:var(--red);font-weight:700}.c-blue{color:var(--blue);font-weight:800}

.pill{display:inline-flex;align-items:center;justify-content:center;padding:2px 7px;border-radius:20px;font-weight:800;font-size:10px;white-space:nowrap}
.ok{background:rgba(21,154,104,0.14);color:var(--green)}.late{background:rgba(229,72,77,0.14);color:var(--red)}
.amber{background:rgba(217,119,6,0.14);color:var(--amber)}.blue{background:rgba(37,99,235,0.13);color:var(--blue)}.purple{background:rgba(124,58,237,0.13);color:var(--purple)}
.empty-cell{text-align:center;color:#64748b;padding:15px 10px;font-size:11.5px}
.dd-note{font-size:10px;color:var(--muted);margin-top:5px;text-align:right}
.hidden{display:none!important}

@media(max-width:1180px){
  .summary-row{grid-template-columns:1fr 1fr}.band-box{grid-column:1 / -1}
  .grid2,.policy-grid,.grid3{grid-template-columns:1fr}.action-grid{grid-template-columns:repeat(2,1fr)}
}
@media(max-width:680px){
  .layout{flex-direction:column}
  .sidebar{width:100%;height:auto;position:sticky;top:0;padding:10px 10px 8px;border-right:none;border-bottom:1px solid rgba(255,255,255,0.14);overflow:visible}
  .brand{font-size:17px;margin:0 4px 8px}
  .nav-list{flex-direction:row;overflow-x:auto;scrollbar-width:none;gap:6px}.nav-list::-webkit-scrollbar{display:none}
  .navitem{flex:0 0 auto;white-space:nowrap;padding:7px 11px;font-size:11.5px;background:rgba(255,255,255,0.06)}
  .navitem:hover,.navitem.active{transform:none}
  .main{padding:12px 9px 24px}.top{flex-direction:column;align-items:stretch;gap:8px;margin-bottom:11px}
  h1{font-size:19px}.summary-row{grid-template-columns:1fr 1fr;gap:8px}.band-box{grid-column:1 / -1}
  .band-pills{grid-template-columns:repeat(3,1fr)}.action-grid{grid-template-columns:repeat(2,1fr);gap:8px}
  .card{padding:11px 10px}.df-group{flex:1 1 130px}.chart-canvas-wrap{height:225px}
  table{font-size:10.5px}td,th{padding:6px 5px}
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
    <div class="navitem" data-page="arrivals"><span class="ico">📅</span><span>Arrival Report</span></div>
    <div class="navitem" data-page="charts"><span class="ico">📊</span><span>Charts</span></div>
    <div class="navitem" data-page="actionplan"><span class="ico">🎯</span><span>Action Plan</span></div>
    <div class="navitem" data-page="aianalysis"><span class="ico">✨</span><span>AI Analysis</span></div>
    <div class="navitem" data-page="utilisation"><span class="ico">🚚</span><span>Vehicle Utilisation</span></div>
  </nav>
</aside>

<main class="main">
  <div class="top">
    <div class="top-left">
      <h1 id="pageTitle">Dashboard</h1>
      <div id="uploadStatus" class="status-msg"></div>
    </div>
  </div>

  <!-- MAIN DASHBOARD -->
  <section id="dashboard">
    <div class="card status-outer" id="topSummaryCard">
      <div class="status-top-bar">
        <button type="button" class="wa-mini" onclick="shareTopSummaryWhatsApp()" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
      </div>
      <div class="summary-row" id="topSummaryCapture">
        <button type="button" class="status-box box-closed" data-box="closed">
          <div class="s-head"><span class="s-title">✅ Trip Closed</span><span class="pill ok" id="closedPctPill">0%</span></div>
          <div class="s-mid"><span class="s-val" id="closedCount">0</span><span class="s-pct">closed</span></div>
          <div class="s-foot"><span id="closedFoot">On-Time: 0 · Delay: 0</span><span class="s-toggle"><span class="s-toggle-txt">View</span> ▼</span></div>
        </button>
        <button type="button" class="status-box box-delay" data-box="delay">
          <div class="s-head"><span class="s-title">⚠️ Delay Trip</span><span class="pill late" id="delayClosedPctPill">0%</span></div>
          <div class="s-mid"><span class="s-val" id="delayClosedCount">0</span><span class="s-pct" id="delayClosedSub">of closed</span></div>
          <div class="s-foot"><span>Only Late Hrs &gt; 0</span><span class="s-toggle"><span class="s-toggle-txt">View</span> ▼</span></div>
        </button>
        <div class="band-box">
          <div class="band-pills">
            <button type="button" class="band-btn" data-band="0-1 hrs"><span class="band-lbl">0-1 hrs</span><span class="band-num" id="b-0-1">0</span><span class="band-sub" id="bp-0-1">0%</span></button>
            <button type="button" class="band-btn" data-band="1-2 hrs"><span class="band-lbl">1-2 hrs</span><span class="band-num" id="b-1-2">0</span><span class="band-sub" id="bp-1-2">0%</span></button>
            <button type="button" class="band-btn" data-band="2-5 hrs"><span class="band-lbl">2-5 hrs</span><span class="band-num" id="b-2-5">0</span><span class="band-sub" id="bp-2-5">0%</span></button>
            <button type="button" class="band-btn" data-band="5-10 hrs"><span class="band-lbl">5-10 hrs</span><span class="band-num" id="b-5-10">0</span><span class="band-sub" id="bp-5-10">0%</span></button>
            <button type="button" class="band-btn" data-band="10 Above"><span class="band-lbl">10 Above</span><span class="band-num" id="b-10p">0</span><span class="band-sub" id="bp-10p">0%</span></button>
          </div>
        </div>
      </div>

      <div class="status-dd hidden" id="statusDrawer">
        <div class="dd-head">
          <span class="dd-title" id="drawerTitle">Details</span>
          <div class="dd-actions">
            <button type="button" class="dl-mini" onclick="downloadCurrentDrawer()">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareDrawerWhatsApp()" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
            <button type="button" class="dd-close" id="drawerCloseBtn">Hide ▲</button>
          </div>
        </div>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-drawer" data-tbody="drawerBody" placeholder="Search in this table only...">
        </div>
        <div class="tablewrap">
          <table id="drawerTbl">
            <thead><tr><th class="num">#</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="col-name">Final Touching</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="col-name">Remarks</th></tr></thead>
            <tbody id="drawerBody"></tbody>
          </table>
        </div>
        <div class="dd-note" id="drawerNote"></div>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3 class="section-title">
          <span>Overall Performance</span>
          <span class="title-right">
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('overallTbl','Overall_Performance','all')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('overallTbl','Overall Performance','all')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-overall" data-tbody="overallTable" placeholder="Search in overall performance only...">
        </div>
        <div class="tablewrap">
          <table id="overallTbl">
            <thead><tr><th class="num">Total Trips</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
            <tbody id="overallTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title">
          <span>Client Wise Performance</span>
          <span class="title-right">
            <span class="badge-count" id="dashClientCount"></span>
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('dashClientTbl','Client_Wise_Performance','client')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('dashClientTbl','Client Wise Performance','client')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-dash-client" data-tbody="dashClientTable" placeholder="Search client name only...">
        </div>
        <div class="tablewrap">
          <table id="dashClientTbl">
            <thead><tr><th class="col-name">Client</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Perf %</th></tr></thead>
            <tbody id="dashClientTable"></tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3 class="section-title">
          <span>Branch Wise Performance</span>
          <span class="title-right">
            <span class="badge-count" id="dashBranchCount"></span>
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('dashBranchTbl','Branch_Wise_Performance','branch')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('dashBranchTbl','Branch Wise Performance','branch')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-dash-branch" data-tbody="dashBranchTable" placeholder="Search branch / controlling staff only...">
        </div>
        <div class="tablewrap">
          <table id="dashBranchTbl">
            <thead><tr><th class="col-name">Branch</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Perf %</th></tr></thead>
            <tbody id="dashBranchTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title">
          <span>Foreman Performance</span>
          <span class="title-right">
            <span class="badge-count" id="dashForemanCount"></span>
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('dashForemanTbl','Foreman_Performance','foreman')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('dashForemanTbl','Foreman Performance','foreman')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-dash-foreman" data-tbody="dashForemanTable" placeholder="Search foreman name only...">
        </div>
        <div class="tablewrap">
          <table id="dashForemanTbl">
            <thead><tr><th class="col-name">Foreman</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Perf %</th></tr></thead>
            <tbody id="dashForemanTable"></tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3 class="section-title">
          <span>Top 5 Delay Vehicle</span>
          <span class="title-right">
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('topVehicleTbl','Top5_Delay_Vehicle','top5_vehicle')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('topVehicleTbl','Top 5 Delay Vehicle','top5_vehicle')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-top-vehicle" data-tbody="topVehicleTable" placeholder="Search vehicle number only...">
        </div>
        <div class="tablewrap">
          <table id="topVehicleTbl">
            <thead><tr><th class="num">#</th><th class="col-name">Vehicle No</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Perf %</th></tr></thead>
            <tbody id="topVehicleTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title">
          <span>Top 3 Delay Route</span>
          <span class="title-right">
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('topRouteTbl','Top3_Delay_Route','top3_route')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('topRouteTbl','Top 3 Delay Route','top3_route')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-top-route" data-tbody="topRouteTable" placeholder="Search route only...">
        </div>
        <div class="tablewrap">
          <table id="topRouteTbl">
            <thead><tr><th class="num">#</th><th class="col-name">Route</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Perf %</th></tr></thead>
            <tbody id="topRouteTable"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- CLIENT PERFORMANCE TAB -->
  <section id="clientsSection" class="hidden">
    <div class="card section-gap">
      <h3 class="section-title">
        <span>Client Performance</span>
        <span class="title-right">
          <span class="badge-count" id="clientCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('clientsTbl','Client_Performance','client')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('clientsTbl','Client Performance','client')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-clients" data-tbody="clientsTable" placeholder="Search client only...">
      </div>
      <div class="tablewrap">
        <table id="clientsTbl">
          <thead><tr><th class="col-name">Client</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
          <tbody id="clientsTable"></tbody>
        </table>
      </div>
    </div>
    <div class="card">
      <h3 class="section-title">
        <span>Client Wise Raw Data</span>
        <span class="title-right">
          <span class="badge-count" id="clientRawCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('clientRawTbl','Client_Wise_Raw_Data','client_raw')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('clientRawTbl','Client Wise Raw Data','raw_table')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-client-raw" data-tbody="clientRawTable" placeholder="Search trip ID, vehicle, client, branch, foreman, route...">
      </div>
      <div class="tablewrap tall">
        <table id="clientRawTbl">
          <thead><tr><th class="num">#</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="col-name">Final Touching</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="num">Status</th><th class="col-name">Remarks</th></tr></thead>
          <tbody id="clientRawTable"></tbody>
        </table>
      </div>
      <div class="dd-note" id="clientRawNote"></div>
    </div>
  </section>

  <!-- BRANCH PERFORMANCE TAB -->
  <section id="branchesSection" class="hidden">
    <div class="card section-gap">
      <h3 class="section-title">
        <span>Branch Performance</span>
        <span class="title-right">
          <span class="badge-count" id="branchCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('branchesTbl','Branch_Performance','branch')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('branchesTbl','Branch Performance','branch')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-branches" data-tbody="branchesTable" placeholder="Search branch / controlling staff only...">
      </div>
      <div class="tablewrap">
        <table id="branchesTbl">
          <thead><tr><th class="col-name">Branch</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
          <tbody id="branchesTable"></tbody>
        </table>
      </div>
    </div>
    <div class="card">
      <h3 class="section-title">
        <span>Branch Wise Raw Data</span>
        <span class="title-right">
          <span class="badge-count" id="branchRawCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('branchRawTbl','Branch_Wise_Raw_Data','branch_raw')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('branchRawTbl','Branch Wise Raw Data','raw_table')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-branch-raw" data-tbody="branchRawTable" placeholder="Search trip ID, vehicle, client, branch, foreman, route...">
      </div>
      <div class="tablewrap tall">
        <table id="branchRawTbl">
          <thead><tr><th class="num">#</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="col-name">Final Touching</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="num">Status</th><th class="col-name">Remarks</th></tr></thead>
          <tbody id="branchRawTable"></tbody>
        </table>
      </div>
      <div class="dd-note" id="branchRawNote"></div>
    </div>
  </section>

  <!-- DELAY REPORT TAB -->
  <section id="delaysSection" class="hidden">
    <div class="card section-gap">
      <h3 class="section-title">
        <span>Client &amp; Branch Wise Delay Summary</span>
        <span class="title-right">
          <span class="badge-count" id="delayCBCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('delayCBTbl','Client_Branch_Wise_Delay','delay_cb')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('delayCBTbl','Client & Branch Wise Delay Summary','delay_cb')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-delay-cb" data-tbody="delayCBTable" placeholder="Search client or branch (click row to filter raw data below)...">
      </div>
      <div class="tablewrap">
        <table id="delayCBTbl">
          <thead><tr><th class="num">#</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="num">Total Trips</th><th class="num">On-Time</th><th class="num">Delay Trips</th><th class="num">Delay %</th><th class="num">Avg Late Hrs</th></tr></thead>
          <tbody id="delayCBTable"></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h3 class="section-title">
        <span>Delay Report</span>
        <span class="title-right">
          <span class="badge-count" id="delayCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('delaysTbl','Delay_Report','delay_cb')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('delaysTbl','Delay Report','raw_table')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-delays" data-tbody="delaysTable" placeholder="Search vehicle, client, branch, foreman, band, remarks...">
      </div>
      <div class="tablewrap tall">
        <table id="delaysTbl">
          <thead><tr><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="col-name">Final Touching</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="col-name">Remarks</th></tr></thead>
          <tbody id="delaysTable"></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ROUTE PERFORMANCE TAB (Route + Client + Branch + Filters) -->
  <section id="routesSection" class="card hidden">
    <h3 class="section-title">
      <span>Route Performance (Client &amp; Branch Wise)</span>
      <span class="title-right">
        <span class="badge-count" id="routeCount"></span>
        <button type="button" class="dl-mini" onclick="downloadBoxExcel('routesTbl','Route_Performance','route_visible')">⬇ Excel</button>
        <button type="button" class="wa-mini" onclick="shareTableWhatsApp('routesTbl','Route Performance','route_visible')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
      </span>
    </h3>
    <div class="filter-strip">
      <select id="routeClientFilter" class="flt-select"><option value="">All Clients</option></select>
      <select id="routeBranchFilter" class="flt-select"><option value="">All Branches</option></select>
      <button type="button" id="routeFilterReset" class="flt-reset">Reset Filters</button>
    </div>
    <div class="box-search-wrap">
      <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
      <input type="search" class="box-search" id="srch-routes" data-tbody="routesTable" placeholder="Search route, client name, or branch name...">
    </div>
    <div class="tablewrap tall">
      <table id="routesTbl">
        <thead><tr><th class="col-name">Route</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
        <tbody id="routesTable"></tbody>
      </table>
    </div>
  </section>

  <!-- ARRIVAL REPORT TAB -->
  <section id="arrivalsSection" class="hidden">
    <div class="card section-gap">
      <h3 class="section-title">
        <span>Arrival Report — Date Filter (Final Touching Date)</span>
        <span class="title-right">
          <span class="badge-count" id="arrivalFilterInfo"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('arrivalSummaryTbl','Arrival_Report','arrival')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('arrivalSummaryTbl','Arrival Report','arrival')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="date-filter-bar">
        <div class="df-group"><label class="df-label" for="arrFromDate">From Date</label><input type="date" id="arrFromDate" class="df-input"></div>
        <div class="df-group"><label class="df-label" for="arrToDate">To Date</label><input type="date" id="arrToDate" class="df-input"></div>
        <button type="button" id="arrResetBtn" class="df-reset">All Dates / Reset</button>
      </div>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-arrival-summary" data-tbody="arrivalSummaryTable" placeholder="Search arrival date only...">
      </div>
      <div class="tablewrap">
        <table id="arrivalSummaryTbl">
          <thead><tr><th class="col-name">Arrival Date</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
          <tbody id="arrivalSummaryTable"></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h3 class="section-title">
        <span>Arrival Wise Raw Data</span>
        <span class="title-right">
          <span class="badge-count" id="arrivalRawCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('arrivalRawTbl','Arrival_Wise_Raw_Data','arrival')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('arrivalRawTbl','Arrival Wise Raw Data','raw_table')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-arrival-raw" data-tbody="arrivalRawTable" placeholder="Search trip ID, vehicle, client, branch, foreman, route...">
      </div>
      <div class="tablewrap tall">
        <table id="arrivalRawTbl">
          <thead><tr><th class="num">#</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="col-name">Final Touching</th><th class="num">Arrival Date</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="num">Status</th><th class="col-name">Remarks</th></tr></thead>
          <tbody id="arrivalRawTable"></tbody>
        </table>
      </div>
      <div class="dd-note" id="arrivalRawNote"></div>
    </div>
  </section>

  <!-- CHARTS TAB -->
  <section id="chartsSection" class="hidden"><div class="grid2" id="chartsGrid"></div></section>

  <!-- ACTION PLAN TAB -->
  <section id="actionPlanSection" class="hidden">
    <div class="policy-grid">
      <div class="card" id="policyCard1">
        <h3 class="section-title">
          <span>🚨 Driver Delay Escalation Policy</span>
          <button type="button" class="wa-mini" onclick="shareListWhatsApp('policyCard1','policyList1','Driver Delay Escalation Policy')" title="Share Screenshot & Text on WhatsApp">__WA_ICON__</button>
        </h3>
        <ul class="policy-list" id="policyList1">
          <li><b>1st Delay:</b> Immediate verbal counseling &amp; trip root-cause check.</li>
          <li><b>2 Delays (Warning — 2 Times):</b> Formal written warning to driver &amp; foreman. Next trip monitored closely via GPS.</li>
          <li><b>3 or More Delays (Need to Remove):</b> Repeat offender — <b>Need to remove / replace this driver</b> to protect SLA &amp; client score.</li>
        </ul>
      </div>
      <div class="card" id="policyCard2">
        <h3 class="section-title">
          <span>📈 Performance Increase Kaise Hoga</span>
          <button type="button" class="wa-mini" onclick="shareListWhatsApp('policyCard2','policyList2','Performance Increase Plan')" title="Share Screenshot & Text on WhatsApp">__WA_ICON__</button>
        </h3>
        <ul class="policy-list" id="policyList2">
          <li><b>Pre-trip Readiness:</b> Departure se 30 min pehle vehicle check, fuel, tyres &amp; driver rest confirm karein.</li>
          <li><b>Repeat Offender Replacement:</b> 3+ delay wali vehicles/drivers ko verified backup driver se replace karein.</li>
          <li><b>Top Delay Routes Focus:</b> Top 3 delay routes par night-halt / stoppage audits daily track karein.</li>
          <li><b>Daily Branch &amp; Foreman Review:</b> Har subah Controlling Staff ke saath pichle din ke delays review karein.</li>
        </ul>
      </div>
    </div>

    <div class="action-grid">
      <button type="button" class="action-kpi ak-remove" data-act="remove"><span class="ak-title">🚫 Need to Remove (3+ Delays)</span><span class="ak-num" id="actRemoveCnt">0</span><span class="ak-sub">Click to filter &amp; view raw data</span></button>
      <button type="button" class="action-kpi ak-warn" data-act="warn"><span class="ak-title">⚠️ Warning — 2 Times (2 Delays)</span><span class="ak-num" id="actWarnCnt">0</span><span class="ak-sub">Click to filter &amp; view raw data</span></button>
      <button type="button" class="action-kpi ak-watch" data-act="watch"><span class="ak-title">👀 Watch List (1 Delay)</span><span class="ak-num" id="actWatchCnt">0</span><span class="ak-sub">Click to filter &amp; view raw data</span></button>
      <button type="button" class="action-kpi ak-good" data-act="good"><span class="ak-title">✅ Good Performance (0 Delay)</span><span class="ak-num" id="actGoodCnt">0</span><span class="ak-sub">Click to filter &amp; view raw data</span></button>
    </div>

    <div class="grid3">
      <div class="card">
        <h3 class="section-title">
          <span>Client Wise — Driver Removal</span>
          <span class="title-right"><span class="badge-count" id="remClientCnt"></span><button type="button" class="dl-mini" onclick="downloadBoxExcel('remClientTbl','Client_Driver_Removal','action_raw')">⬇ Excel</button><button type="button" class="wa-mini" onclick="shareTableWhatsApp('remClientTbl','Client Wise Driver Removal','action_raw')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button></span>
        </h3>
        <div class="box-search-wrap"><svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg><input type="search" class="box-search" id="srch-rem-client" data-tbody="remClientTable" placeholder="Search client..."></div>
        <div class="tablewrap"><table id="remClientTbl"><thead><tr><th class="col-name">Client</th><th class="num">Drivers</th><th class="num">Remove (3+)</th><th class="num">Warn (2)</th><th class="num">Watch (1)</th><th class="num">Good</th><th class="num">Rem %</th></tr></thead><tbody id="remClientTable"></tbody></table></div>
      </div>
      <div class="card">
        <h3 class="section-title">
          <span>Branch Wise — Driver Removal</span>
          <span class="title-right"><span class="badge-count" id="remBranchCnt"></span><button type="button" class="dl-mini" onclick="downloadBoxExcel('remBranchTbl','Branch_Driver_Removal','action_raw')">⬇ Excel</button><button type="button" class="wa-mini" onclick="shareTableWhatsApp('remBranchTbl','Branch Wise Driver Removal','action_raw')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button></span>
        </h3>
        <div class="box-search-wrap"><svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg><input type="search" class="box-search" id="srch-rem-branch" data-tbody="remBranchTable" placeholder="Search branch..."></div>
        <div class="tablewrap"><table id="remBranchTbl"><thead><tr><th class="col-name">Branch</th><th class="num">Drivers</th><th class="num">Remove (3+)</th><th class="num">Warn (2)</th><th class="num">Watch (1)</th><th class="num">Good</th><th class="num">Rem %</th></tr></thead><tbody id="remBranchTable"></tbody></table></div>
      </div>
      <div class="card">
        <h3 class="section-title">
          <span>Foreman Wise — Driver Removal</span>
          <span class="title-right"><span class="badge-count" id="remForemanCnt"></span><button type="button" class="dl-mini" onclick="downloadBoxExcel('remForemanTbl','Foreman_Driver_Removal','action_raw')">⬇ Excel</button><button type="button" class="wa-mini" onclick="shareTableWhatsApp('remForemanTbl','Foreman Wise Driver Removal','action_raw')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button></span>
        </h3>
        <div class="box-search-wrap"><svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg><input type="search" class="box-search" id="srch-rem-foreman" data-tbody="remForemanTable" placeholder="Search foreman..."></div>
        <div class="tablewrap"><table id="remForemanTbl"><thead><tr><th class="col-name">Foreman</th><th class="num">Drivers</th><th class="num">Remove (3+)</th><th class="num">Warn (2)</th><th class="num">Watch (1)</th><th class="num">Good</th><th class="num">Rem %</th></tr></thead><tbody id="remForemanTable"></tbody></table></div>
      </div>
    </div>

    <!-- DRIVER / VEHICLE ACTION PLAN SUMMARY (Client & Branch Columns + Dropdowns + Search) -->
    <div class="card section-gap">
      <h3 class="section-title">
        <span>Driver / Vehicle Action Plan Summary</span>
        <span class="title-right">
          <span class="badge-count" id="actionPlanCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('actionPlanTbl','Action_Plan_Summary','action_visible')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('actionPlanTbl','Driver / Vehicle Action Plan Summary','action_visible')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="filter-strip">
        <select id="actClientFilter" class="flt-select"><option value="">All Clients</option></select>
        <select id="actBranchFilter" class="flt-select"><option value="">All Branches</option></select>
        <button type="button" id="actFilterReset" class="flt-reset">Reset Filters</button>
      </div>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-action-plan" data-tbody="actionPlanTable" placeholder="Search vehicle no, client name, branch name, status (Remove / Warning / Good)...">
      </div>
      <div class="tablewrap">
        <table id="actionPlanTbl">
          <thead><tr><th class="num">#</th><th class="col-name">Vehicle No / Driver</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">Delays</th><th class="num">Delay %</th><th class="num">Action Status</th><th class="col-name">Recommended Action</th></tr></thead>
          <tbody id="actionPlanTable"></tbody>
        </table>
      </div>
    </div>

    <div class="card" id="actionRawCard">
      <h3 class="section-title">
        <span>Action Plan Raw Data</span>
        <span class="title-right">
          <span class="badge-count" id="actionRawCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('actionRawTbl','Action_Plan_Raw_Data','action_raw')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('actionRawTbl','Action Plan Raw Data','raw_table')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-action-raw" data-tbody="actionRawTable" placeholder="Search trip ID, vehicle, client, branch, foreman, remarks...">
      </div>
      <div class="tablewrap tall">
        <table id="actionRawTbl">
          <thead><tr><th class="num">#</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="col-name">Final Touching</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="num">Status</th><th class="col-name">Remarks</th></tr></thead>
          <tbody id="actionRawTable"></tbody>
        </table>
      </div>
      <div class="dd-note" id="actionRawNote"></div>
    </div>
  </section>

  <!-- AI ANALYSIS TAB -->
  <section id="aiAnalysisSection" class="hidden">
    <div class="ai-banner">
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
        <span class="ai-badge">✨ AI Remark Analyzer</span>
        <span style="font-size:12px;font-weight:700;color:#1e293b">Delay remarks ko auto-read karke one-word reason breakdown</span>
      </div>
      <div class="ai-stats">
        <div id="aiSummaryStats" style="display:flex;gap:12px;flex-wrap:wrap"></div>
        <button type="button" class="wa-mini" onclick="shareTableWhatsApp('aiReasonTbl','AI Delay Remarks Summary','ai_raw')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3 class="section-title">
          <span>One-Word Delay Reason Table</span>
          <span class="title-right"><span class="badge-count" id="aiReasonCnt"></span><button type="button" class="dl-mini" onclick="downloadBoxExcel('aiReasonTbl','AI_Delay_Reasons','ai_raw')">⬇ Excel</button><button type="button" class="wa-mini" onclick="shareTableWhatsApp('aiReasonTbl','AI One-Word Delay Reasons','ai_raw')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button></span>
        </h3>
        <div class="box-search-wrap"><svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg><input type="search" class="box-search" id="srch-ai-reason" data-tbody="aiReasonTable" placeholder="Search one-word reason (Traffic, Tyre, Hold...)..."></div>
        <div class="tablewrap"><table id="aiReasonTbl"><thead><tr><th class="num">#</th><th class="col-name">One-Word Reason</th><th class="num">Delay Trips</th><th class="num">% Share</th><th class="num">Avg Late Hrs</th><th class="col-name">Sample Remark</th></tr></thead><tbody id="aiReasonTable"></tbody></table></div>
      </div>

      <div class="card" id="aiChartCard">
        <h3 class="section-title">
          <span>AI Delay Reason Chart</span>
          <span class="title-right"><span class="badge-count" id="aiChartMeta"></span><button type="button" class="wa-mini" onclick="shareElementWhatsApp('aiChartCard','AI Delay Reason Chart','aiReasonTbl','ai_raw')" title="Share Chart Screenshot & Raw Data on WhatsApp">__WA_ICON__</button></span>
        </h3>
        <div class="chart-canvas-wrap" style="height:290px"><canvas id="canvas-ai-reasons"></canvas></div>
      </div>
    </div>

    <div class="card" id="aiRawCard">
      <h3 class="section-title">
        <span>AI Analyzed Delay Remarks — Raw Data</span>
        <span class="title-right"><span class="badge-count" id="aiRawCount"></span><button type="button" class="dl-mini" onclick="downloadBoxExcel('aiRawTbl','AI_Analyzed_Raw_Data','ai_raw')">⬇ Excel</button><button type="button" class="wa-mini" onclick="shareTableWhatsApp('aiRawTbl','AI Analyzed Delay Remarks','raw_table')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button></span>
      </h3>
      <div class="box-search-wrap"><svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg><input type="search" class="box-search" id="srch-ai-raw" data-tbody="aiRawTable" placeholder="Search reason, vehicle, client, branch, foreman, remark..."></div>
      <div class="tablewrap tall"><table id="aiRawTbl"><thead><tr><th class="num">#</th><th class="num">One-Word Reason</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="col-name">Full Delay Remark</th></tr></thead><tbody id="aiRawTable"></tbody></table></div>
      <div class="dd-note" id="aiRawNote"></div>
    </div>
  </section>

  <!-- VEHICLE UTILISATION TAB -->
  <section id="utilisationSection" class="card hidden">
    <h3 class="section-title">
      <span>Vehicle Utilisation</span>
      <span class="title-right"><span class="badge-count" id="vehicleCount"></span><button type="button" class="dl-mini" onclick="downloadBoxExcel('utilisationTbl','Vehicle_Utilisation','vehicle')">⬇ Excel</button><button type="button" class="wa-mini" onclick="shareTableWhatsApp('utilisationTbl','Vehicle Utilisation','vehicle')" title="Share Screenshot & Raw Data on WhatsApp">__WA_ICON__</button></span>
    </h3>
    <div class="box-search-wrap"><svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg><input type="search" class="box-search" id="srch-utilisation" data-tbody="utilisationTable" placeholder="Search vehicle number only..."></div>
    <div class="tablewrap tall"><table id="utilisationTbl"><thead><tr><th class="col-name">Vehicle Number</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead><tbody id="utilisationTable"></tbody></table></div>
  </section>
</main>
</div>

<script>
const allRows = __INITIAL_ROWS_JSON__.filter(r => r.isClosed);
const STATUS_TEXT = __INITIAL_STATUS_JSON__;
const STATUS_IS_ERR = __INITIAL_STATUS_ERR__;
const WA_ICON_HTML = __WA_ICON_JSON__;
const MAX_DD_ROWS = 1000;
const BAND_ORDER = ['0-1 hrs', '1-2 hrs', '2-5 hrs', '5-10 hrs', '10 Above'];

const AI_RULES_JS = [
  ['Tyre', ['tyre','tire','puncture','puncher','wheel','flat']],
  ['Breakdown', ['breakdown','break down','engine','mechanical','fault','radiator','clutch','gear','axle','battery','brake','belt','coolant','leak','repair','workshop','mechanic','wire','shaft']],
  ['Accident', ['accident','crash','hit','collision','police','challan']],
  ['Traffic', ['traffic','jam','congestion','rush','block','blocked','toll','no entry','no-entry','noentry','diversion','border','checkpost','check post','barrier']],
  ['Weather', ['rain','fog','weather','storm','flood','waterlog','heavy rain']],
  ['Sleep', ['sleep','sleeping','rest','nap','fatigue','tired','sick','sickness','unwell','fever','personal','food','dinner','lunch','tea','break','dhaba']],
  ['NoResponse', ['not responding','no response','switch off','switched off','not picking','call not','unreachable','offline','gps off','phone off','not reachable']],
  ['Touching', ['touching','hub halt','mid route','enroute stop','route stop']],
  ['Hold', ['hold','halted','halt','stop at','stopped at','parked','waiting','wait','stand','standing']],
  ['Unloading', ['unloading','unload','offload','delivery queue','dock']],
  ['Loading', ['loading','load','late load','material','dispatch','pickup']],
  ['Fuel', ['fuel','diesel','cng','petrol','refuel','tank']],
  ['Paperwork', ['paper','document','eway','e-way','bill','invoice','lr','pod','permit','rc','docket']],
  ['LateStart', ['late departure','late start','late out','delayed start','start late']]
];

function classifyOneWord(remark){
  const txt = String(remark || '').trim().toLowerCase();
  if(!txt || ['-','--','na','n/a','none','null','delayed','delay','late'].includes(txt)) return 'Unspecified';
  for(const [label, kws] of AI_RULES_JS){ for(const kw of kws){ if(txt.includes(kw)) return label; } }
  return 'Other';
}

function normalizeBand(r){
  if(!r || !r.isDelayed) return 'On-Time';
  const b = String(r.delayBand || '').trim();
  if(b === '< 1 hr' || b === '0-1 hrs') return '0-1 hrs';
  if(b === 'Above 10 hrs' || b === '10 Above') return '10 Above';
  if(BAND_ORDER.includes(b)) return b;
  const h = Number(r.lateHrsFloat || 0);
  return h < 1 ? '0-1 hrs' : (h < 2 ? '1-2 hrs' : (h < 5 ? '2-5 hrs' : (h < 10 ? '5-10 hrs' : '10 Above')));
}

allRows.forEach(r => {
  r.delayBand = normalizeBand(r);
  r.aiReason = r.isDelayed ? (r.aiReason && r.aiReason !== 'On-Time' ? r.aiReason : classifyOneWord(r.reason)) : 'On-Time';
});

let selectedClientFilter = '', selectedBranchFilter = '', selectedDelayCB = null;
let routeClientFilter = '', routeBranchFilter = '', actClientFilter = '', actBranchFilter = '';
let selectedActionCat = '', selectedActionVehicle = '', selectedActionGroup = null, selectedAIReason = '';
let arrFromDate = '', arrToDate = '', arrSelectedDate = '', activeDrawer = null;
let currentDrawerRows = [], currentDrawerFile = 'Trip_Details';
let lastClientRawRows = [], lastBranchRawRows = [], lastDelayCBRows = [], lastRouteBaseRows = [];
let lastActionRawRows = [], lastAIRawRows = [], lastArrivalRows = [], lastTop5VehicleNames = [], lastTop3RouteNames = [];
const chartInstances = {}, chartQueries = {}, chartRawOpen = {};
let chartDataCache = {};

const valueLabelPlugin = {
  id: 'valueLabelPlugin',
  afterDatasetsDraw(chart){
    const { ctx } = chart; ctx.save();
    const chartType = chart.config.type;
    chart.data.datasets.forEach((dataset, dsIdx) => {
      const meta = chart.getDatasetMeta(dsIdx);
      if(meta.hidden) return;
      if(chartType === 'doughnut'){
        const total = dataset.data.reduce((a, b) => a + Number(b || 0), 0);
        meta.data.forEach((arc, i) => {
          const val = Number(dataset.data[i] || 0); if(val <= 0) return;
          const pos = arc.tooltipPosition(), p = total ? Math.round((val / total) * 1000) / 10 : 0;
          ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
          ctx.font = 'bold 12px Inter, Segoe UI, Arial, sans-serif'; ctx.fillText(`${val}`, pos.x, pos.y - 7);
          ctx.font = 'bold 10px Inter, Segoe UI, Arial, sans-serif'; ctx.fillText(`(${p}%)`, pos.x, pos.y + 8);
        });
      } else {
        meta.data.forEach((bar, i) => {
          const val = Number(dataset.data[i] || 0); if(val <= 0) return;
          const pos = bar.tooltipPosition();
          ctx.fillStyle = '#0f172a'; ctx.font = 'bold 10px Inter, Segoe UI, Arial, sans-serif';
          ctx.textAlign = 'center'; ctx.textBaseline = 'bottom'; ctx.fillText(`${val}`, pos.x, bar.y - 3);
        });
      }
    });
    ctx.restore();
  }
};

const $ = id => document.getElementById(id);
function esc(s){ return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function pct(a, b){ return b ? Math.round((a / b) * 1000) / 10 : 0; }

function showToast(msg){
  let el = $('waToast');
  if(!el){ el = document.createElement('div'); el.id = 'waToast'; el.className = 'wa-toast'; document.body.appendChild(el); }
  el.textContent = msg; el.classList.add('show');
  clearTimeout(el._t); el._t = setTimeout(() => el.classList.remove('show'), 5000);
}

function populateSelect(selId, values, currentVal, allLabel){
  const sel = $(selId); if(!sel) return;
  sel.innerHTML = [`<option value="">${allLabel}</option>`]
    .concat(values.map(v => `<option value="${esc(v)}"${v === currentVal ? ' selected' : ''}>${esc(v)}</option>`)).join('');
}

function isoToDisplay(iso){
  if(!iso || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return iso || 'Unknown';
  const [y, m, d] = iso.split('-'); return `${d}-${m}-${y}`;
}

function getRowArrivalDate(r){
  if(r.arrivalDate && /^\d{4}-\d{2}-\d{2}$/.test(r.arrivalDate)) return r.arrivalDate;
  const s = String(r.finalTouching || '');
  let m = s.match(/\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b/);
  if(m) return `${m[1]}-${String(m[2]).padStart(2,'0')}-${String(m[3]).padStart(2,'0')}`;
  m = s.match(/\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})\b/);
  if(m){ let y = parseInt(m[3], 10); if(y < 100) y += 2000; return `${y}-${String(m[2]).padStart(2,'0')}-${String(m[1]).padStart(2,'0')}`; }
  return '';
}

function fileStamp(){
  const d = new Date(), p = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth()+1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}
function csvCell(v){ return `"${String(v ?? '').replace(/\s+/g, ' ').trim().replace(/"/g, '""')}"`; }

function tableToAOA(tableId){
  const tbl = $(tableId); if(!tbl) return [];
  const aoa = [];
  tbl.querySelectorAll('tr').forEach(tr => {
    if(tr.style.display === 'none') return;
    const row = [...tr.querySelectorAll('th,td')].map(c => c.textContent.replace(/\s+/g, ' ').trim());
    if(row.length) aoa.push(row);
  });
  return aoa;
}

function rawRowsToAOA(rows){
  const aoa = [['#','Trip ID','Vehicle No','Client','Branch (Controlling Staff)','Foreman','Route','Final Touching','Arrival Date','Late Hrs','Delay Band','AI Reason','Status','Remarks']];
  rows.forEach((r, i) => aoa.push([i+1, r.tripId||'', r.vehicle||'', r.client||'', r.branch||'', r.foreman||'', r.route||'', r.finalTouching||'', isoToDisplay(getRowArrivalDate(r)), r.lateHrs||'', r.delayBand||'On-Time', r.aiReason||'On-Time', r.isDelayed?'Delay':'On-Time', r.reason||'']));
  return aoa;
}

function autoColWidths(aoa){
  const w = [];
  aoa.forEach(row => row.forEach((c, i) => { const l = String(c ?? '').length; if(!w[i] || l > w[i]) w[i] = l; }));
  return w.map(x => ({ wch: Math.min(Math.max((x || 8) + 3, 10), 42) }));
}

function getVisibleActionRawRows(){
  const tbody = $('actionPlanTable'); if(!tbody) return lastActionRawRows;
  const vis = new Set();
  tbody.querySelectorAll('tr[data-actveh]').forEach(tr => { if(tr.style.display !== 'none') vis.add(tr.dataset.actveh); });
  if(!vis.size) return [];
  const base = lastActionRawRows.filter(r => vis.has(r.vehicle));
  const q = ($('srch-action-plan') ? $('srch-action-plan').value : '').trim().toLowerCase();
  if(!q) return base;
  const terms = q.split(/\s+/).filter(Boolean);
  const refined = base.filter(r => terms.some(t => `${r.vehicle||''} ${r.client||''} ${r.branch||''} ${r.foreman||''}`.toLowerCase().includes(t)));
  return refined.length ? refined : base;
}

function getVisibleRouteRawRows(){
  const tbody = $('routesTable'); if(!tbody) return lastRouteBaseRows;
  const pairs = new Set();
  tbody.querySelectorAll('tr[data-rtkey]').forEach(tr => { if(tr.style.display !== 'none') pairs.add(tr.dataset.rtkey); });
  if(!pairs.size) return [];
  const base = lastRouteBaseRows.filter(r => pairs.has(`${r.route || 'Unknown'}|||${r.client || 'Unknown'}`));
  const q = ($('srch-routes') ? $('srch-routes').value : '').trim().toLowerCase();
  if(!q) return base;
  const terms = q.split(/\s+/).filter(Boolean);
  const refined = base.filter(r => terms.every(t => `${r.route||''} ${r.client||''} ${r.branch||''}`.toLowerCase().includes(t)));
  return refined.length ? refined : base;
}

function getReferenceRawRows(scope, tableId){
  if(scope === 'action_visible') return getVisibleActionRawRows();
  if(scope === 'route_visible') return getVisibleRouteRawRows();
  if(scope === 'delayed') return allRows.filter(r => r.isDelayed);
  if(scope === 'delay_cb') return lastDelayCBRows;
  if(scope === 'arrival') return lastArrivalRows;
  if(scope === 'client_raw') return lastClientRawRows;
  if(scope === 'branch_raw') return lastBranchRawRows;
  if(scope === 'action_raw') return lastActionRawRows;
  if(scope === 'ai_raw') return lastAIRawRows;
  if(scope === 'top5_vehicle'){ const s = new Set(lastTop5VehicleNames); return allRows.filter(r => s.has(r.vehicle)); }
  if(scope === 'top3_route'){ const s = new Set(lastTop3RouteNames); return allRows.filter(r => s.has(r.route)); }
  if(scope && ['client','branch','foreman','route','vehicle'].includes(scope) && tableId){
    const names = new Set(tableToAOA(tableId).slice(1).map(r => r[0]).filter(Boolean));
    if(names.size) return allRows.filter(r => names.has(String(r[scope] || 'Unknown')));
  }
  return allRows;
}

function exportTwoSheetExcel(summaryAOA, rawAOA, baseName){
  const stamp = fileStamp();
  if(typeof XLSX !== 'undefined' && XLSX.utils){
    const wb = XLSX.utils.book_new();
    const wsS = XLSX.utils.aoa_to_sheet(summaryAOA); wsS['!cols'] = autoColWidths(summaryAOA); XLSX.utils.book_append_sheet(wb, wsS, 'Summary');
    const wsR = XLSX.utils.aoa_to_sheet(rawAOA); wsR['!cols'] = autoColWidths(rawAOA); XLSX.utils.book_append_sheet(wb, wsR, 'Raw_Data');
    XLSX.writeFile(wb, `${baseName}_${stamp}.xlsx`);
    return;
  }
  const lines = [...summaryAOA.map(r => r.map(csvCell).join(',')), '', csvCell('RAW DATA'), ...rawAOA.map(r => r.map(csvCell).join(','))];
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\uFEFF'+lines.join('\r\n')], {type:'text/csv;charset=utf-8;'}));
  a.download = `${baseName}_${stamp}.csv`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 150);
}

function downloadBoxExcel(tableId, name, scope){
  const aoa = tableToAOA(tableId); if(!aoa.length) return;
  exportTwoSheetExcel(aoa, rawRowsToAOA(getReferenceRawRows(scope, tableId)), name);
}
function downloadCurrentDrawer(){
  if(!currentDrawerRows.length) return;
  exportTwoSheetExcel([[$('drawerTitle').textContent, `Total Trips: ${currentDrawerRows.length}`]], rawRowsToAOA(currentDrawerRows), currentDrawerFile);
}

// ---------- WhatsApp Table Screenshot + Raw Data Text Share ----------
function formatRawTripsText(rawRows, maxChars){
  if(!rawRows || !rawRows.length) return '';
  const ordered = [...rawRows].sort((a, b) => Number(Boolean(b.isDelayed)) - Number(Boolean(a.isDelayed)));
  const lines = ['', '*Raw Data (Trips):*'];
  let used = lines.join('\n').length, shown = 0;
  for(let i = 0; i < ordered.length; i++){
    const r = ordered[i];
    const st = r.isDelayed ? `Delay ${r.lateHrs || r.delayBand}` : 'On-Time';
    const rem = r.reason ? ` | ${String(r.reason).replace(/\s+/g,' ').slice(0, 44)}` : '';
    const line = `${i+1}. ${r.vehicle} | ${r.client} | ${r.branch} | ${r.route} | ${st}${rem}`;
    if(used + line.length + 2 > maxChars) break;
    lines.push(line); used += line.length + 1; shown++;
  }
  if(shown < ordered.length) lines.push(`...and ${ordered.length - shown} more trips in dashboard`);
  return lines.join('\n');
}

function formatAOAForWhatsApp(aoa, title, maxRows = 14){
  if(!aoa || aoa.length <= 1) return '';
  const body = aoa.slice(1).filter(r => r.length > 1 || (r[0] && !/no data|no matching|no trips|no delayed/i.test(r[0])));
  if(!body.length) return '';
  const lines = [`*${title}*`, aoa[0].join(' | '), '--------------------'];
  body.slice(0, maxRows).forEach(r => lines.push(r.map(c => String(c || '').slice(0, 38)).join(' | ')));
  if(body.length > maxRows) lines.push(`...and ${body.length - maxRows} more rows`);
  return lines.join('\n');
}

async function captureTableScreenshotBlob(tableId, title){
  if(typeof html2canvas === 'undefined') return null;
  const orig = $(tableId); if(!orig) return null;
  const wrap = document.createElement('div');
  wrap.style.cssText = 'position:fixed;left:-9999px;top:0;background:#fff;padding:14px 16px;border-radius:12px;border:1px solid #cbd5e1;font-family:Inter,Segoe UI,Arial,sans-serif;color:#17233b;width:max-content;min-width:720px;max-width:1380px;z-index:-1;';
  const hdr = document.createElement('div');
  hdr.style.cssText = 'display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;padding-bottom:6px;border-bottom:2px solid #e2e8f0;';
  hdr.innerHTML = `<span style="font-size:14px;font-weight:800;color:#0f172a;">${esc(title)}</span><span style="font-size:10.5px;font-weight:600;color:#64748b;">Fleet Dashboard · ${new Date().toLocaleString('en-IN')}</span>`;
  wrap.appendChild(hdr);

  const clone = orig.cloneNode(true); clone.removeAttribute('id');
  clone.style.cssText = 'width:100%;border-collapse:collapse;font-size:11.5px;background:#fff;';
  const origRows = [...orig.querySelectorAll('tbody tr')], cloneRows = [...clone.querySelectorAll('tbody tr')];
  let visibleCount = 0; const MAX_IMG_ROWS = 40;
  cloneRows.forEach((tr, idx) => {
    if(origRows[idx] && origRows[idx].style.display === 'none'){ tr.remove(); }
    else { visibleCount++; if(visibleCount > MAX_IMG_ROWS) tr.remove(); }
  });
  clone.querySelectorAll('th').forEach(th => { th.style.position = 'static'; th.style.background = '#e2e8f0'; });
  wrap.appendChild(clone);
  if(visibleCount > MAX_IMG_ROWS){
    const foot = document.createElement('div');
    foot.style.cssText = 'margin-top:8px;font-size:10px;font-weight:700;color:#64748b;text-align:right;';
    foot.textContent = `Showing top ${MAX_IMG_ROWS} of ${visibleCount} filtered rows`;
    wrap.appendChild(foot);
  }
  document.body.appendChild(wrap);
  try{
    const canvas = await html2canvas(wrap, { backgroundColor: '#ffffff', scale: 2, useCORS: true, logging: false });
    return await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
  } catch(_e){ return null; } finally { wrap.remove(); }
}

async function captureElementScreenshotBlob(el){
  if(typeof html2canvas === 'undefined' || !el) return null;
  try{
    const canvas = await html2canvas(el, { backgroundColor: '#ffffff', scale: 2, useCORS: true, logging: false });
    return await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
  } catch(_e){ return null; }
}

async function dispatchWhatsAppWithScreenshot(blob, baseName, text){
  const safeFile = `${baseName.replace(/[^a-zA-Z0-9]+/g, '_')}_${fileStamp()}.png`;
  const trimmed = text.length > 2600 ? text.slice(0, 2570) + '\n...more in dashboard' : text;
  if(blob && navigator.share && navigator.canShare){
    try{
      const file = new File([blob], safeFile, { type: 'image/png' });
      if(navigator.canShare({ files: [file] })){ await navigator.share({ files: [file], title: baseName, text: trimmed }); return; }
    } catch(err){ if(err && err.name === 'AbortError') return; }
  }
  let copied = false;
  if(blob && navigator.clipboard && window.ClipboardItem){
    try{ await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]); copied = true; } catch(_e){}
  }
  if(blob){
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url; a.download = safeFile; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 400);
  }
  window.open(`https://wa.me/?text=${encodeURIComponent(trimmed)}`, '_blank');
  showToast(blob ? (copied ? '📸 Screenshot copied & saved! WhatsApp me Ctrl+V se paste karein (raw data text ready hai).' : '📸 Screenshot download ho gaya & WhatsApp raw data text ke sath open ho gaya — image attach karein.') : 'WhatsApp raw data text ke sath open ho gaya.');
}

async function shareTableWhatsApp(tableId, title, scope){
  const summaryText = formatAOAForWhatsApp(tableToAOA(tableId), title, scope === 'raw_table' ? 20 : 12);
  if(!summaryText){ alert('No data available in this box to share on WhatsApp.'); return; }
  showToast('📸 Generating table screenshot...');
  let finalText = summaryText;
  if(scope && scope !== 'raw_table'){
    finalText += formatRawTripsText(getReferenceRawRows(scope, tableId), Math.max(450, 2450 - summaryText.length));
  }
  await dispatchWhatsAppWithScreenshot(await captureTableScreenshotBlob(tableId, title), title, finalText);
}

async function shareChartWhatsApp(chartId){
  const def = CHART_DEFS.find(d => d.id === chartId), title = def ? def.title : chartId, cache = chartDataCache[chartId];
  if(!cache || !cache.summaryAOA || cache.summaryAOA.length <= 1){ alert('No chart data available to share.'); return; }
  showToast('📸 Generating chart screenshot...');
  const summaryText = formatAOAForWhatsApp(cache.summaryAOA, title, 14);
  const finalText = summaryText + formatRawTripsText(cache.rawRows || [], Math.max(450, 2450 - summaryText.length));
  await dispatchWhatsAppWithScreenshot(await captureElementScreenshotBlob($(`chart-card-${chartId}`)), title, finalText);
}

async function shareElementWhatsApp(elId, title, tableId, scope){
  showToast('📸 Generating screenshot...');
  const summaryText = formatAOAForWhatsApp(tableToAOA(tableId), title, 12) || `*${title}*`;
  const finalText = summaryText + formatRawTripsText(getReferenceRawRows(scope, tableId), Math.max(450, 2450 - summaryText.length));
  await dispatchWhatsAppWithScreenshot(await captureElementScreenshotBlob($(elId)), title, finalText);
}

async function shareDrawerWhatsApp(){
  await shareTableWhatsApp('drawerTbl', $('drawerTitle') ? $('drawerTitle').textContent : 'Trip Details', 'raw_table');
}

async function shareTopSummaryWhatsApp(){
  if(!allRows.length){ alert('No data available to share on WhatsApp.'); return; }
  showToast('📸 Generating summary screenshot...');
  const total = allRows.length, dTrips = allRows.filter(r => r.isDelayed), delayed = dTrips.length, onTime = total - delayed;
  const baseText = [
    '*Fleet Dashboard Summary*',
    `Trip Closed: *${total}* | On-Time: *${onTime}* (${pct(onTime, total)}%) | Delay: *${delayed}* (${pct(delayed, total)}%)`,
    '', '*Delay Bands:*',
    ...BAND_ORDER.map(b => { const c = dTrips.filter(r => r.delayBand === b).length; return `• ${b}: *${c}* (${pct(c, delayed)}%)`; })
  ].join('\n');
  await dispatchWhatsAppWithScreenshot(await captureElementScreenshotBlob($('topSummaryCapture')), 'Fleet_Dashboard_Summary', baseText + formatRawTripsText(dTrips, Math.max(450, 2450 - baseText.length)));
}

async function shareListWhatsApp(cardId, listId, title){
  const ul = $(listId); if(!ul) return;
  const items = [...ul.querySelectorAll('li')].map(li => `• ${li.textContent.replace(/\s+/g, ' ').trim()}`);
  if(!items.length) return;
  showToast('📸 Generating screenshot...');
  await dispatchWhatsAppWithScreenshot(await captureElementScreenshotBlob($(cardId)), title, [`*${title}*`, ...items].join('\n'));
}

function buildClientBranchDelayStats(rows){
  const map = {};
  rows.forEach(r => {
    const client = r.client || 'Unknown', branch = r.branch || 'Unknown', key = `${client}|||${branch}`;
    if(!map[key]) map[key] = { client, branch, total: 0, onTime: 0, delayed: 0, hrsSum: 0 };
    map[key].total++;
    if(r.isDelayed){ map[key].delayed++; map[key].hrsSum += Number(r.lateHrsFloat || 0); } else map[key].onTime++;
  });
  return Object.values(map).filter(x => x.delayed > 0)
    .map(x => ({ ...x, delayPct: pct(x.delayed, x.total), avgHrs: x.delayed ? Math.round((x.hrsSum / x.delayed) * 10) / 10 : 0 }))
    .sort((a, b) => b.delayed - a.delayed || b.delayPct - a.delayPct || b.total - a.total);
}

function rowMatchesQuery(r, q){
  const s = String(q || '').trim().toLowerCase(); if(!s) return true;
  const hay = `${r.tripId||''} ${r.vehicle||''} ${r.client||''} ${r.branch||''} ${r.foreman||''} ${r.route||''} ${r.finalTouching||''} ${r.delayBand||''} ${r.aiReason||''} ${r.reason||''}`.toLowerCase();
  return s.split(/\s+/).filter(Boolean).every(t => hay.includes(t));
}

function applyBoxSearchInput(inputEl){
  const tbodyId = inputEl.dataset.tbody, tbody = tbodyId ? $(tbodyId) : null;
  if(!tbody) return;
  const terms = String(inputEl.value || '').trim().toLowerCase().split(/\s+/).filter(Boolean);
  let visible = 0;
  tbody.querySelectorAll('tr').forEach(tr => {
    const show = !terms.length || terms.every(t => tr.textContent.toLowerCase().includes(t));
    tr.style.display = show ? '' : 'none';
    if(show) visible++;
  });
  if(tbodyId === 'actionPlanTable' && $('actionPlanCount')){
    const tot = tbody.querySelectorAll('tr[data-actveh]').length;
    $('actionPlanCount').textContent = terms.length ? `(${visible} of ${tot} drivers/vehicles · search)` : `(${tot} drivers/vehicles${(selectedActionCat || actClientFilter || actBranchFilter) ? ' · filtered' : ''})`;
  }
  if(tbodyId === 'routesTable' && $('routeCount')){
    const tot = tbody.querySelectorAll('tr[data-rtkey]').length;
    $('routeCount').textContent = terms.length ? `(${visible} of ${tot} route-client rows · search)` : `(${tot} route-client rows${(routeClientFilter || routeBranchFilter) ? ' · filtered' : ''})`;
  }
}

function applyAllBoxSearches(){ document.querySelectorAll('.box-search').forEach(inp => { if(inp.dataset.tbody) applyBoxSearchInput(inp); }); }
document.querySelectorAll('.box-search').forEach(inp => { if(inp.dataset.tbody) inp.addEventListener('input', () => applyBoxSearchInput(inp)); });

function groupStats(rows, key){
  const map = {};
  rows.forEach(r => {
    const k = r[key] || 'Unknown';
    if(!map[k]) map[k] = { name: k, total: 0, delayed: 0, onTime: 0 };
    map[k].total++; if(r.isDelayed) map[k].delayed++; else map[k].onTime++;
  });
  return Object.values(map).map(x => ({ ...x, perf: pct(x.onTime, x.total), delayPct: pct(x.delayed, x.total) }));
}

function renderPerfCell(val){ return `<span class="pill ${val >= 80 ? 'ok' : 'late'}">${val}%</span>`; }
function renderPerfRows(items, emptyMsg){
  if(!items.length) return `<tr><td colspan="6" class="empty-cell">${emptyMsg}</td></tr>`;
  return items.map(x => `<tr><td class="col-name" title="${esc(x.name)}"><b>${esc(x.name)}</b></td><td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td><td class="num c-late">${x.delayed}</td><td class="num c-late">${x.delayPct}%</td><td class="num">${renderPerfCell(x.perf)}</td></tr>`).join('');
}

function renderFullTabRows(items, emptyMsg, filterKind = ''){
  if(!items.length) return `<tr><td colspan="7" class="empty-cell">${emptyMsg}</td></tr>`;
  const activeSel = filterKind === 'client' ? selectedClientFilter.trim().toLowerCase() : (filterKind === 'branch' ? selectedBranchFilter.trim().toLowerCase() : '');
  return items.map(x => {
    const isSel = filterKind && activeSel && activeSel === String(x.name || '').trim().toLowerCase();
    const attrs = filterKind ? `class="row-clickable${isSel ? ' row-selected' : ''}" data-${filterKind}="${esc(x.name)}" title="Click to filter raw data below"` : '';
    return `<tr ${attrs}><td class="col-name"><b>${esc(x.name)}</b></td><td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td><td class="num c-ok">${x.perf}%</td><td class="num c-late">${x.delayed}</td><td class="num c-late">${x.delayPct}%</td><td class="num">${renderPerfCell(x.perf)}</td></tr>`;
  }).join('');
}

function renderRawTripRows(rows, emptyMsg){
  if(!rows.length) return `<tr><td colspan="12" class="empty-cell">${emptyMsg}</td></tr>`;
  return rows.slice(0, MAX_DD_ROWS).map((r, i) => `<tr><td class="num">${i+1}</td><td>${esc(r.tripId||'-')}</td><td><b>${esc(r.vehicle)}</b></td><td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td><td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td><td class="col-name">${esc(r.finalTouching||'-')}</td><td class="num">${r.isDelayed ? `<span class="pill late">${esc(r.lateHrs||'Delayed')}</span>` : '-'}</td><td class="num">${r.isDelayed ? `<span class="pill amber">${esc(r.delayBand)}</span>` : '-'}</td><td class="num">${r.isDelayed ? '<span class="pill late">Delay</span>' : '<span class="pill ok">On-Time</span>'}</td><td class="col-name">${esc(r.reason||'-')}</td></tr>`).join('');
}

function updateDrawer(rows){
  document.querySelectorAll('.status-box').forEach(btn => {
    const on = activeDrawer && activeDrawer.type === btn.dataset.box;
    btn.classList.toggle('open', Boolean(on));
    const txt = btn.querySelector('.s-toggle-txt'); if(txt) txt.textContent = on ? 'Hide' : 'View';
  });
  document.querySelectorAll('.band-btn').forEach(btn => btn.classList.toggle('open', Boolean(activeDrawer && activeDrawer.type === 'band' && activeDrawer.band === btn.dataset.band)));
  const drawer = $('statusDrawer');
  if(!activeDrawer){ drawer.classList.add('hidden'); return; }
  let items = [], title = '';
  if(activeDrawer.type === 'closed'){ items = rows; title = `Trip Closed Details (${items.length})`; currentDrawerFile = 'Trip_Closed_Details'; }
  else if(activeDrawer.type === 'delay'){ items = rows.filter(r => r.isDelayed); title = `Delay Trips Details (${items.length})`; currentDrawerFile = 'Delay_Trips_Details'; }
  else if(activeDrawer.type === 'band'){ items = rows.filter(r => r.isDelayed && r.delayBand === activeDrawer.band); title = `Delay Band: ${activeDrawer.band} (${items.length} trips)`; currentDrawerFile = `Delay_${activeDrawer.band.replace(/[^a-zA-Z0-9]+/g,'_')}`; }
  currentDrawerRows = items; $('drawerTitle').textContent = title;
  $('drawerBody').innerHTML = items.length ? items.slice(0, MAX_DD_ROWS).map((r, i) => `<tr><td class="num">${i+1}</td><td>${esc(r.tripId||'-')}</td><td><b>${esc(r.vehicle)}</b></td><td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td><td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td><td class="col-name">${esc(r.finalTouching||'-')}</td><td class="num">${r.isDelayed ? `<span class="pill late">${esc(r.lateHrs||'Delayed')}</span>` : '<span class="pill ok">On-Time</span>'}</td><td class="num">${r.isDelayed ? `<span class="pill amber">${esc(r.delayBand)}</span>` : '-'}</td><td class="col-name">${esc(r.reason||'-')}</td></tr>`).join('') : `<tr><td colspan="11" class="empty-cell">No trips found in this selection</td></tr>`;
  $('drawerNote').textContent = items.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${items.length} trips` : '';
  drawer.classList.remove('hidden'); applyBoxSearchInput($('srch-drawer'));
}

function renderRoutePerformance(rows, noMatchMsg){
  populateSelect('routeClientFilter', [...new Set(rows.map(r => r.client || 'Unknown'))].sort(), routeClientFilter, 'All Clients');
  populateSelect('routeBranchFilter', [...new Set(rows.map(r => r.branch || 'Unknown'))].sort(), routeBranchFilter, 'All Branches');
  const filtered = rows.filter(r => (!routeClientFilter || (r.client||'Unknown') === routeClientFilter) && (!routeBranchFilter || (r.branch||'Unknown') === routeBranchFilter));
  lastRouteBaseRows = filtered;
  const map = {};
  filtered.forEach(r => {
    const route = r.route || 'Unknown', client = r.client || 'Unknown', branch = r.branch || 'Unassigned', k = `${route}|||${client}`;
    if(!map[k]) map[k] = { key: k, route, client, branches: new Set(), total: 0, onTime: 0, delayed: 0 };
    map[k].total++; if(r.isDelayed) map[k].delayed++; else map[k].onTime++; map[k].branches.add(branch);
  });
  const list = Object.values(map).map(x => ({
    ...x, branchText: [...x.branches].filter(b => b !== 'Unassigned' && b !== 'Unknown').join(', ') || [...x.branches].join(', ') || 'Unassigned',
    perf: pct(x.onTime, x.total), delayPct: pct(x.delayed, x.total)
  })).sort((a, b) => b.total - a.total || b.delayed - a.delayed);
  $('routeCount').textContent = `(${list.length} route-client rows${(routeClientFilter || routeBranchFilter) ? ' · filtered' : ''})`;
  $('routesTable').innerHTML = list.map(x => `<tr data-rtkey="${esc(x.key)}"><td class="col-name"><b>${esc(x.route)}</b></td><td class="col-name">${esc(x.client)}</td><td class="col-name">${esc(x.branchText)}</td><td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td><td class="num c-ok">${x.perf}%</td><td class="num c-late">${x.delayed}</td><td class="num c-late">${x.delayPct}%</td><td class="num">${renderPerfCell(x.perf)}</td></tr>`).join('') || `<tr><td colspan="9" class="empty-cell">${noMatchMsg}</td></tr>`;
  applyBoxSearchInput($('srch-routes'));
}

$('routeClientFilter').addEventListener('change', e => { routeClientFilter = e.target.value; renderRoutePerformance(allRows, 'No data uploaded'); });
$('routeBranchFilter').addEventListener('change', e => { routeBranchFilter = e.target.value; renderRoutePerformance(allRows, 'No data uploaded'); });
$('routeFilterReset').addEventListener('click', () => { routeClientFilter = ''; routeBranchFilter = ''; $('srch-routes').value = ''; renderRoutePerformance(allRows, 'No data uploaded'); });

function renderArrivalReport(baseRows, noMatchMsg){
  const dateFiltered = baseRows.filter(r => { const d = getRowArrivalDate(r); return (!arrFromDate || (d && d >= arrFromDate)) && (!arrToDate || (d && d <= arrToDate)); });
  const map = {};
  dateFiltered.forEach(r => {
    const d = getRowArrivalDate(r) || 'Unknown';
    if(!map[d]) map[d] = { iso: d, name: isoToDisplay(d), total: 0, onTime: 0, delayed: 0 };
    map[d].total++; if(r.isDelayed) map[d].delayed++; else map[d].onTime++;
  });
  const dateStats = Object.values(map).map(x => ({ ...x, perf: pct(x.onTime, x.total), delayPct: pct(x.delayed, x.total) })).sort((a, b) => b.iso.localeCompare(a.iso));
  const rawRows = arrSelectedDate ? dateFiltered.filter(r => (getRowArrivalDate(r) || 'Unknown') === arrSelectedDate) : dateFiltered;
  lastArrivalRows = rawRows;
  $('arrivalFilterInfo').textContent = arrSelectedDate ? `${dateStats.length} dates · Selected: ${isoToDisplay(arrSelectedDate)} (${rawRows.length} trips)` : `${dateStats.length} dates · ${dateFiltered.length} trips`;
  $('arrivalSummaryTable').innerHTML = dateStats.map(x => `<tr class="row-clickable${arrSelectedDate === x.iso ? ' row-selected' : ''}" data-arrdate="${esc(x.iso)}"><td class="col-name"><b>${esc(x.name)}</b></td><td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td><td class="num c-ok">${x.perf}%</td><td class="num c-late">${x.delayed}</td><td class="num c-late">${x.delayPct}%</td><td class="num">${renderPerfCell(x.perf)}</td></tr>`).join('') || `<tr><td colspan="7" class="empty-cell">${noMatchMsg}</td></tr>`;
  $('arrivalRawCount').textContent = `(${rawRows.length} trips)`;
  $('arrivalRawTable').innerHTML = rawRows.slice(0, MAX_DD_ROWS).map((r, i) => `<tr><td class="num">${i+1}</td><td>${esc(r.tripId||'-')}</td><td><b>${esc(r.vehicle)}</b></td><td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td><td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td><td class="col-name">${esc(r.finalTouching||'-')}</td><td class="num">${esc(isoToDisplay(getRowArrivalDate(r)))}</td><td class="num">${r.isDelayed ? `<span class="pill late">${esc(r.lateHrs||'Delayed')}</span>` : '-'}</td><td class="num">${r.isDelayed ? `<span class="pill amber">${esc(r.delayBand)}</span>` : '-'}</td><td class="num">${r.isDelayed ? '<span class="pill late">Delay</span>' : '<span class="pill ok">On-Time</span>'}</td><td class="col-name">${esc(r.reason||'-')}</td></tr>`).join('') || `<tr><td colspan="13" class="empty-cell">${noMatchMsg}</td></tr>`;
  $('arrivalRawNote').textContent = rawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${rawRows.length} trips` : '';
}

function buildGroupRemovalStats(rows, key){
  const gv = {};
  rows.forEach(r => { const g = r[key]||'Unknown', v = r.vehicle||'Unassigned'; if(!gv[g]) gv[g] = {}; if(gv[g][v]===undefined) gv[g][v]=0; if(r.isDelayed) gv[g][v]++; });
  return Object.entries(gv).map(([name, vm]) => {
    const c = Object.values(vm), tot = c.length, rem = c.filter(x=>x>=3).length, warn = c.filter(x=>x===2).length, watch = c.filter(x=>x===1).length, good = c.filter(x=>x===0).length;
    return { name, totalDrv: tot, rem, warn, watch, good, remPct: pct(rem, tot) };
  }).sort((a, b) => b.rem - a.rem || b.warn - a.warn || b.totalDrv - a.totalDrv);
}

function renderRemovalTable(tbodyId, cntId, items, kind, emptyMsg){
  $(cntId).textContent = items.length ? `(${items.length})` : '';
  $(tbodyId).innerHTML = items.length ? items.map(x => {
    const sel = selectedActionGroup && selectedActionGroup.kind === kind && selectedActionGroup.value === x.name;
    return `<tr class="row-clickable${sel ? ' row-selected' : ''}" data-remkind="${kind}" data-remval="${esc(x.name)}"><td class="col-name"><b>${esc(x.name)}</b></td><td class="num c-blue">${x.totalDrv}</td><td class="num">${x.rem ? `<span class="pill late">${x.rem}</span>` : '0'}</td><td class="num">${x.warn ? `<span class="pill amber">${x.warn}</span>` : '0'}</td><td class="num">${x.watch ? `<span class="pill blue">${x.watch}</span>` : '0'}</td><td class="num c-ok">${x.good}</td><td class="num"><span class="pill ${x.rem ? 'late' : 'ok'}">${x.remPct}%</span></td></tr>`;
  }).join('') : `<tr><td colspan="7" class="empty-cell">${emptyMsg}</td></tr>`;
}

function renderActionPlan(rows, noMatchMsg){
  populateSelect('actClientFilter', [...new Set(rows.map(r => r.client || 'Unknown'))].sort(), actClientFilter, 'All Clients');
  populateSelect('actBranchFilter', [...new Set(rows.map(r => r.branch || 'Unknown'))].sort(), actBranchFilter, 'All Branches');

  const allV = groupStats(rows, 'vehicle');
  $('actRemoveCnt').textContent = allV.filter(x => x.delayed >= 3).length;
  $('actWarnCnt').textContent = allV.filter(x => x.delayed === 2).length;
  $('actWatchCnt').textContent = allV.filter(x => x.delayed === 1).length;
  $('actGoodCnt').textContent = allV.filter(x => x.delayed === 0).length;
  document.querySelectorAll('.action-kpi').forEach(btn => btn.classList.toggle('active', selectedActionCat === btn.dataset.act));

  renderRemovalTable('remClientTable', 'remClientCnt', buildGroupRemovalStats(rows, 'client'), 'client', noMatchMsg);
  renderRemovalTable('remBranchTable', 'remBranchCnt', buildGroupRemovalStats(rows, 'branch'), 'branch', noMatchMsg);
  renderRemovalTable('remForemanTable', 'remForemanCnt', buildGroupRemovalStats(rows, 'foreman'), 'foreman', noMatchMsg);

  const summaryBase = rows.filter(r => (!actClientFilter || (r.client||'Unknown') === actClientFilter) && (!actBranchFilter || (r.branch||'Unknown') === actBranchFilter));
  const vehMeta = {};
  summaryBase.forEach(r => {
    const v = r.vehicle || 'Unassigned';
    if(!vehMeta[v]) vehMeta[v] = { clients: new Set(), branches: new Set() };
    if(r.client) vehMeta[v].clients.add(r.client);
    if(r.branch) vehMeta[v].branches.add(r.branch);
  });

  const stats = groupStats(summaryBase, 'vehicle').map(x => {
    let cat = 'good', badge = 'Good', pillCls = 'ok', rec = 'On-time track — maintain schedule';
    if(x.delayed >= 3){ cat = 'remove'; badge = 'Need to Remove'; pillCls = 'late'; rec = '3+ delays — remove / replace driver'; }
    else if(x.delayed === 2){ cat = 'warn'; badge = 'Warning (2 Times)'; pillCls = 'amber'; rec = '2 delays — final warning & GPS tracking'; }
    else if(x.delayed === 1){ cat = 'watch'; badge = 'Watch (1 Delay)'; pillCls = 'blue'; rec = '1 delay — counseling & root-cause check'; }
    const m = vehMeta[x.name] || { clients: new Set(), branches: new Set() };
    const clientsText = [...m.clients].filter(c => c !== 'Unknown').join(', ') || [...m.clients].join(', ') || 'Unknown';
    const branchesText = [...m.branches].filter(b => b !== 'Unassigned' && b !== 'Unknown').join(', ') || [...m.branches].join(', ') || 'Unassigned';
    return { ...x, cat, badge, pillCls, rec, clientsText, branchesText };
  }).sort((a, b) => b.delayed - a.delayed || b.total - a.total);

  const shownStats = selectedActionCat ? stats.filter(x => x.cat === selectedActionCat) : stats;
  $('actionPlanCount').textContent = `(${shownStats.length} drivers/vehicles${(selectedActionCat || actClientFilter || actBranchFilter) ? ' · filtered' : ''})`;
  $('actionPlanTable').innerHTML = shownStats.map((x, i) => `
    <tr class="row-clickable${selectedActionVehicle === x.name ? ' row-selected' : ''}" data-actveh="${esc(x.name)}" title="Click to view raw trip data">
      <td class="num">${i+1}</td><td class="col-name"><b>${esc(x.name)}</b></td>
      <td class="col-name">${esc(x.clientsText)}</td><td class="col-name">${esc(x.branchesText)}</td>
      <td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td>
      <td class="num c-late"><b>${x.delayed}</b></td><td class="num c-late">${x.delayPct}%</td>
      <td class="num"><span class="pill ${x.pillCls}">${x.badge}</span></td><td class="col-name">${x.rec}</td>
    </tr>`).join('') || `<tr><td colspan="10" class="empty-cell">${noMatchMsg}</td></tr>`;

  let rawRows = summaryBase; const labels = [];
  if(actClientFilter) labels.push(actClientFilter);
  if(actBranchFilter) labels.push(actBranchFilter);
  if(selectedActionVehicle){ rawRows = summaryBase.filter(r => r.vehicle === selectedActionVehicle); labels.push(selectedActionVehicle); }
  else if(selectedActionGroup){ rawRows = rows.filter(r => String(r[selectedActionGroup.kind]||'Unknown') === selectedActionGroup.value); labels.length = 0; labels.push(`${selectedActionGroup.kind.toUpperCase()}: ${selectedActionGroup.value}`); }
  else if(selectedActionCat){ const allowed = new Set(shownStats.map(x => x.name)); rawRows = summaryBase.filter(r => allowed.has(r.vehicle)); labels.push(selectedActionCat.toUpperCase()); }
  lastActionRawRows = rawRows;
  $('actionRawCount').textContent = labels.length ? `(${rawRows.length} trips · ${labels.join(' / ')})` : `(${rawRows.length} trips)`;
  $('actionRawTable').innerHTML = renderRawTripRows(rawRows, noMatchMsg);
  $('actionRawNote').textContent = rawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${rawRows.length} trips` : '';
  applyBoxSearchInput($('srch-action-plan')); applyBoxSearchInput($('srch-action-raw'));
}

$('actClientFilter').addEventListener('change', e => { actClientFilter = e.target.value; selectedActionVehicle = ''; selectedActionGroup = null; renderActionPlan(allRows, 'No data uploaded'); });
$('actBranchFilter').addEventListener('change', e => { actBranchFilter = e.target.value; selectedActionVehicle = ''; selectedActionGroup = null; renderActionPlan(allRows, 'No data uploaded'); });
$('actFilterReset').addEventListener('click', () => { actClientFilter = ''; actBranchFilter = ''; selectedActionCat = ''; selectedActionVehicle = ''; selectedActionGroup = null; $('srch-action-plan').value = ''; renderActionPlan(allRows, 'No data uploaded'); });
document.querySelectorAll('.action-kpi').forEach(btn => btn.addEventListener('click', () => { selectedActionCat = (selectedActionCat === btn.dataset.act) ? '' : btn.dataset.act; selectedActionVehicle = ''; selectedActionGroup = null; renderActionPlan(allRows, 'No data uploaded'); }));
['remClientTable', 'remBranchTable', 'remForemanTable'].forEach(tid => $(tid).addEventListener('click', e => {
  const tr = e.target.closest('tr[data-remkind]'); if(!tr) return;
  const kind = tr.dataset.remkind, value = tr.dataset.remval;
  selectedActionGroup = (selectedActionGroup && selectedActionGroup.kind === kind && selectedActionGroup.value === value) ? null : { kind, value };
  selectedActionVehicle = ''; renderActionPlan(allRows, 'No data uploaded'); $('actionRawCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}));
$('actionPlanTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-actveh]'); if(!tr) return;
  selectedActionVehicle = (selectedActionVehicle === tr.dataset.actveh) ? '' : tr.dataset.actveh; selectedActionGroup = null;
  renderActionPlan(allRows, 'No data uploaded'); if(selectedActionVehicle) $('actionRawCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
});

function renderAIAnalysis(){
  const delayRows = allRows.filter(r => r.isDelayed), totalDelay = delayRows.length, map = {};
  delayRows.forEach(r => {
    const word = r.aiReason || classifyOneWord(r.reason);
    if(!map[word]) map[word] = { word, count: 0, hrsSum: 0, sample: r.reason || '-' };
    map[word].count++; map[word].hrsSum += Number(r.lateHrsFloat || 0);
  });
  const list = Object.values(map).map(x => ({ ...x, share: pct(x.count, totalDelay), avgHrs: x.count ? Math.round((x.hrsSum / x.count) * 10) / 10 : 0 })).sort((a, b) => b.count - a.count);
  $('aiSummaryStats').innerHTML = `<span>Analyzed Delays: <b style="color:#dc2626">${totalDelay}</b></span><span>Unique Reasons: <b style="color:#2563eb">${list.length}</b></span><span>Top Reason: <b style="color:#6d28d9">${esc(list.length ? `${list[0].word} (${list[0].count})` : '—')}</b></span>`;
  $('aiReasonCnt').textContent = `(${list.length} reasons)`;
  $('aiReasonTable').innerHTML = list.map((x, i) => `<tr class="row-clickable${selectedAIReason === x.word ? ' row-selected' : ''}" data-aireason="${esc(x.word)}"><td class="num">${i+1}</td><td class="col-name"><span class="pill purple">${esc(x.word)}</span></td><td class="num c-late"><b>${x.count}</b></td><td class="num">${x.share}%</td><td class="num">${x.avgHrs} hrs</td><td class="col-name">${esc(String(x.sample||'-').slice(0,75))}</td></tr>`).join('') || `<tr><td colspan="6" class="empty-cell">No delayed remarks to analyze</td></tr>`;
  const rawRows = selectedAIReason ? delayRows.filter(r => (r.aiReason || classifyOneWord(r.reason)) === selectedAIReason) : delayRows;
  lastAIRawRows = rawRows;
  $('aiRawCount').textContent = selectedAIReason ? `(${rawRows.length} trips · ${selectedAIReason})` : `(${rawRows.length} delayed trips)`;
  $('aiRawTable').innerHTML = rawRows.slice(0, MAX_DD_ROWS).map((r, i) => `<tr><td class="num">${i+1}</td><td class="num"><span class="pill purple">${esc(r.aiReason||classifyOneWord(r.reason))}</span></td><td>${esc(r.tripId||'-')}</td><td><b>${esc(r.vehicle)}</b></td><td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td><td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td><td class="num"><span class="pill late">${esc(r.lateHrs||'Delayed')}</span></td><td class="num"><span class="pill amber">${esc(r.delayBand)}</span></td><td class="col-name">${esc(r.reason||'-')}</td></tr>`).join('') || `<tr><td colspan="11" class="empty-cell">No matching delayed remarks</td></tr>`;
  $('aiRawNote').textContent = rawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${rawRows.length} trips` : '';
  $('aiChartMeta').textContent = `${list.length} categories`;
  const canvas = $('canvas-ai-reasons');
  if(canvas && typeof Chart !== 'undefined'){
    if(chartInstances['ai-reasons']) chartInstances['ai-reasons'].destroy();
    const topChart = list.slice(0, 12);
    chartInstances['ai-reasons'] = new Chart(canvas, {
      type: 'bar', data: { labels: topChart.map(x => x.word), datasets: [{ label: 'Delay Trips', data: topChart.map(x => x.count), backgroundColor: '#7c3aed', borderRadius: 6 }] },
      options: { responsive: true, maintainAspectRatio: false, layout: { padding: { top: 18 } }, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, grace: '15%', ticks: { precision: 0, font: { size: 10 } } }, x: { ticks: { font: { size: 10, weight: 'bold' } } } } },
      plugins: [valueLabelPlugin]
    });
  }
  applyBoxSearchInput($('srch-ai-reason')); applyBoxSearchInput($('srch-ai-raw'));
}
$('aiReasonTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-aireason]'); if(!tr) return;
  selectedAIReason = (selectedAIReason === tr.dataset.aireason) ? '' : tr.dataset.aireason;
  renderAIAnalysis(); if(selectedAIReason) $('aiRawCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
});

const CHART_DEFS = [
  { id: 'overall', title: 'Overall Performance Chart', placeholder: 'Search overall trips only...', type: 'doughnut' },
  { id: 'delayband', title: 'Delay Band Chart (0-1, 1-2, 2-5, 5-10, 10 Above)', placeholder: 'Search delay trips only...', type: 'band' },
  { id: 'client', title: 'Client Wise Performance Chart', placeholder: 'Search client only...', key: 'client' },
  { id: 'branch', title: 'Branch Wise Performance Chart', placeholder: 'Search branch / controlling staff only...', key: 'branch' },
  { id: 'foreman', title: 'Foreman Performance Chart', placeholder: 'Search foreman only...', key: 'foreman' },
  { id: 'vehicle', title: 'Top 5 Delay Vehicle Chart', placeholder: 'Search vehicle only...', key: 'vehicle', topDelay: 5 },
  { id: 'route', title: 'Top 3 Delay Route Chart', placeholder: 'Search route only...', key: 'route', topDelay: 3 },
  { id: 'arrival', title: 'Arrival Date Wise Chart', placeholder: 'Search arrival date/trip only...', type: 'arrival' }
];

function initChartsDOM(){
  const grid = $('chartsGrid'); if(!grid || grid.dataset.ready) return; grid.dataset.ready = '1';
  grid.innerHTML = CHART_DEFS.map(def => `
    <div class="card" id="chart-card-${def.id}">
      <h3 class="section-title"><span>${def.title}</span><span class="title-right"><span class="badge-count" id="chart-cnt-${def.id}"></span><button type="button" class="dl-mini" onclick="downloadChartExcel('${def.id}')">⬇ Excel</button><button type="button" class="wa-mini" onclick="shareChartWhatsApp('${def.id}')" title="Share Screenshot & Raw Data on WhatsApp">${WA_ICON_HTML}</button></span></h3>
      <div class="box-search-wrap"><svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg><input type="search" class="box-search" id="chart-srch-${def.id}" data-chart-id="${def.id}" placeholder="${def.placeholder}"></div>
      <div class="chart-canvas-wrap"><canvas id="canvas-${def.id}"></canvas></div>
      <div class="chart-footer"><span class="badge-count" id="chart-meta-${def.id}"></span><button type="button" class="raw-toggle-btn" id="raw-btn-${def.id}" onclick="toggleChartRaw('${def.id}')">View Raw Data ▼</button></div>
      <div class="chart-raw-drawer hidden" id="chart-raw-${def.id}"><div class="tablewrap"><table><thead><tr><th class="num">#</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="col-name">Final Touching</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="num">Status</th><th class="col-name">Remarks</th></tr></thead><tbody id="chart-tbody-${def.id}"></tbody></table></div><div class="dd-note" id="chart-note-${def.id}"></div></div>
    </div>`).join('');
  grid.querySelectorAll('input[data-chart-id]').forEach(inp => {
    let t = null; inp.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => { chartQueries[inp.dataset.chartId] = inp.value || ''; renderSingleChart(inp.dataset.chartId); }, 90); });
  });
}

function toggleChartRaw(id){
  chartRawOpen[id] = !chartRawOpen[id];
  $(`chart-raw-${id}`).classList.toggle('hidden', !chartRawOpen[id]);
  const btn = $(`raw-btn-${id}`); btn.classList.toggle('open', Boolean(chartRawOpen[id])); btn.textContent = chartRawOpen[id] ? 'Hide Raw Data ▲' : 'View Raw Data ▼';
  if(chartRawOpen[id]) renderChartRawRows(id);
}
function renderChartRawRows(id){
  const rows = (chartDataCache[id] || {}).rawRows || [];
  $(`chart-tbody-${id}`).innerHTML = renderRawTripRows(rows, 'No matching trips');
  $(`chart-note-${id}`).textContent = rows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${rows.length} trips` : '';
}
function downloadChartExcel(id){ const c = chartDataCache[id]; if(c) exportTwoSheetExcel(c.summaryAOA, rawRowsToAOA(c.rawRows), `Chart_${id}`); }

function renderSingleChart(id){
  const def = CHART_DEFS.find(d => d.id === id); if(!def) return;
  const q = chartQueries[id] || '', filtered = q.trim() ? allRows.filter(r => rowMatchesQuery(r, q)) : allRows;
  let labels = [], onTimeData = [], delayData = [], summaryAOA = [], rawRows = filtered, metaText = '';

  if(def.type === 'doughnut'){
    const delayed = filtered.filter(r => r.isDelayed).length, onTime = filtered.length - delayed;
    labels = ['On-Time', 'Delay']; onTimeData = [onTime, delayed];
    summaryAOA = [['Metric','Trips','Percentage'],['On-Time', onTime, `${pct(onTime, filtered.length)}%`],['Delay', delayed, `${pct(delayed, filtered.length)}%`]];
    metaText = `Total: ${filtered.length} | Perf: ${pct(onTime, filtered.length)}%`; $(`chart-cnt-${id}`).textContent = `${filtered.length} trips`;
  } else if(def.type === 'band'){
    const dRows = filtered.filter(r => r.isDelayed); rawRows = dRows; labels = BAND_ORDER;
    delayData = BAND_ORDER.map(b => dRows.filter(r => r.delayBand === b).length);
    summaryAOA = [['Delay Band','Trips','% of Delay'], ...BAND_ORDER.map((b, i) => [b, delayData[i], `${pct(delayData[i], dRows.length)}%`])];
    metaText = `Delay Trips: ${dRows.length}`; $(`chart-cnt-${id}`).textContent = `${dRows.length} delays`;
  } else if(def.type === 'arrival'){
    const map = {}; filtered.forEach(r => { const d = getRowArrivalDate(r)||'Unknown'; if(!map[d]) map[d]={iso:d,name:isoToDisplay(d),onTime:0,delayed:0,total:0}; map[d].total++; if(r.isDelayed) map[d].delayed++; else map[d].onTime++; });
    const list = Object.values(map).sort((a, b) => a.iso.localeCompare(b.iso)).slice(-20);
    labels = list.map(x => x.name); onTimeData = list.map(x => x.onTime); delayData = list.map(x => x.delayed);
    summaryAOA = [['Arrival Date','Total','On-Time','Delay','Perf %'], ...list.map(x => [x.name, x.total, x.onTime, x.delayed, `${pct(x.onTime, x.total)}%`])];
    metaText = `${list.length} dates shown`; $(`chart-cnt-${id}`).textContent = `${filtered.length} trips`;
  } else {
    let list = groupStats(filtered, def.key);
    if(def.topDelay){ list = list.filter(x => x.delayed > 0).sort((a, b) => b.delayed - a.delayed || b.delayPct - a.delayPct).slice(0, def.topDelay); const ns = new Set(list.map(x => x.name)); rawRows = filtered.filter(r => ns.has(r[def.key])); }
    else { list = list.sort((a, b) => b.total - a.total).slice(0, 12); }
    labels = list.map(x => x.name.length > 18 ? x.name.slice(0, 16) + '..' : x.name); onTimeData = list.map(x => x.onTime); delayData = list.map(x => x.delayed);
    summaryAOA = [['Name','Total','On-Time','Delay','Delay %','Perf %'], ...list.map(x => [x.name, x.total, x.onTime, x.delayed, `${x.delayPct}%`, `${x.perf}%`])];
    metaText = `${list.length} items shown`; $(`chart-cnt-${id}`).textContent = `${rawRows.length} trips`;
  }

  chartDataCache[id] = { summaryAOA, rawRows }; $(`chart-meta-${id}`).textContent = metaText;
  if(chartRawOpen[id]) renderChartRawRows(id);
  const canvas = $(`canvas-${id}`); if(!canvas || typeof Chart === 'undefined') return;
  if(chartInstances[id]) chartInstances[id].destroy();

  if(def.type === 'doughnut'){
    chartInstances[id] = new Chart(canvas, { type: 'doughnut', data: { labels, datasets: [{ data: onTimeData, backgroundColor: ['#159a68', '#dc2626'], borderWidth: 2, borderColor: '#fff' }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { font: { size: 11, weight: 'bold' } } } } }, plugins: [valueLabelPlugin] });
  } else if(def.type === 'band'){
    chartInstances[id] = new Chart(canvas, { type: 'bar', data: { labels, datasets: [{ label: 'Delayed Trips', data: delayData, backgroundColor: ['#f59e0b','#f97316','#ef4444','#dc2626','#991b1b'], borderRadius: 6 }] }, options: { responsive: true, maintainAspectRatio: false, layout: { padding: { top: 18 } }, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, grace: '15%', ticks: { precision: 0, font: { size: 10 } } }, x: { ticks: { font: { size: 10 } } } } }, plugins: [valueLabelPlugin] });
  } else {
    chartInstances[id] = new Chart(canvas, { type: 'bar', data: { labels, datasets: [{ label: 'On-Time', data: onTimeData, backgroundColor: '#159a68', borderRadius: 5 }, { label: 'Delay', data: delayData, backgroundColor: '#dc2626', borderRadius: 5 }] }, options: { responsive: true, maintainAspectRatio: false, layout: { padding: { top: 16 } }, plugins: { legend: { position: 'top', labels: { font: { size: 10.5, weight: 'bold' } } } }, scales: { x: { stacked: false, ticks: { font: { size: 9.5 } } }, y: { beginAtZero: true, grace: '15%', ticks: { precision: 0, font: { size: 10 } } } } }, plugins: [valueLabelPlugin] });
  }
}

function renderAllCharts(){ initChartsDOM(); CHART_DEFS.forEach(def => renderSingleChart(def.id)); }

document.querySelectorAll('.status-box').forEach(btn => btn.addEventListener('click', () => { activeDrawer = (activeDrawer && activeDrawer.type === btn.dataset.box) ? null : { type: btn.dataset.box }; updateDrawer(allRows); }));
document.querySelectorAll('.band-btn').forEach(btn => btn.addEventListener('click', () => { activeDrawer = (activeDrawer && activeDrawer.type === 'band' && activeDrawer.band === btn.dataset.band) ? null : { type: 'band', band: btn.dataset.band }; updateDrawer(allRows); }));
$('drawerCloseBtn').addEventListener('click', () => { activeDrawer = null; updateDrawer(allRows); });

function render(){
  const statusEl = $('uploadStatus'); statusEl.textContent = STATUS_TEXT; statusEl.className = STATUS_IS_ERR ? 'status-msg err' : 'status-msg';
  const noMatchMsg = 'No data uploaded', rows = allRows, total = rows.length, delayTrips = rows.filter(r => r.isDelayed), delayed = delayTrips.length, onTime = total - delayed;
  const overallPerf = pct(onTime, total), overallDelayPct = pct(delayed, total);

  $('closedCount').textContent = total; $('closedPctPill').textContent = total ? `${overallPerf}% OK` : '0%'; $('closedFoot').textContent = `On-Time: ${onTime} · Delay: ${delayed}`;
  $('delayClosedCount').textContent = delayed; $('delayClosedPctPill').textContent = `${overallDelayPct}%`; $('delayClosedSub').textContent = total ? `of ${total}` : 'of closed';
  [['0-1 hrs','b-0-1','bp-0-1'],['1-2 hrs','b-1-2','bp-1-2'],['2-5 hrs','b-2-5','bp-2-5'],['5-10 hrs','b-5-10','bp-5-10'],['10 Above','b-10p','bp-10p']].forEach(([b,id1,id2]) => {
    const c = delayTrips.filter(r => r.delayBand === b).length; $(id1).textContent = c; $(id2).textContent = `${pct(c, delayed)}%`;
  });
  updateDrawer(rows);

  $('overallTable').innerHTML = total ? `<tr><td class="num c-blue" style="font-size:13px">${total}</td><td class="num c-ok" style="font-size:13px">${onTime}</td><td class="num c-ok">${overallPerf}%</td><td class="num c-late" style="font-size:13px">${delayed}</td><td class="num c-late">${overallDelayPct}%</td><td class="num">${renderPerfCell(overallPerf)}</td></tr>` : `<tr><td colspan="6" class="empty-cell">${noMatchMsg}</td></tr>`;

  const clients = groupStats(rows, 'client').sort((a,b) => b.total - a.total);
  const branches = groupStats(rows, 'branch').sort((a,b) => b.total - a.total);
  const foremen = groupStats(rows, 'foreman').sort((a,b) => b.total - a.total);
  const vehicles = groupStats(rows, 'vehicle'), routes = groupStats(rows, 'route');

  $('dashClientCount').textContent = clients.length ? `${clients.length}` : ''; $('dashClientTable').innerHTML = renderPerfRows(clients, noMatchMsg);
  $('dashBranchCount').textContent = branches.length ? `Controlling Staff · ${branches.length}` : ''; $('dashBranchTable').innerHTML = renderPerfRows(branches, noMatchMsg);
  $('dashForemanCount').textContent = foremen.length ? `${foremen.length}` : ''; $('dashForemanTable').innerHTML = renderPerfRows(foremen, noMatchMsg);

  const top5V = vehicles.filter(v => v.delayed > 0).sort((a,b) => b.delayed - a.delayed || b.delayPct - a.delayPct).slice(0, 5);
  lastTop5VehicleNames = top5V.map(v => v.name);
  $('topVehicleTable').innerHTML = top5V.map((v, i) => `<tr><td class="num">${i+1}</td><td class="col-name"><b>${esc(v.name)}</b></td><td class="num c-blue">${v.total}</td><td class="num c-ok">${v.onTime}</td><td class="num c-late">${v.delayed}</td><td class="num c-late">${v.delayPct}%</td><td class="num">${renderPerfCell(v.perf)}</td></tr>`).join('') || `<tr><td colspan="7" class="empty-cell">${noMatchMsg}</td></tr>`;

  const top3R = routes.filter(r => r.delayed > 0).sort((a,b) => b.delayed - a.delayed || b.delayPct - a.delayPct).slice(0, 3);
  lastTop3RouteNames = top3R.map(r => r.name);
  $('topRouteTable').innerHTML = top3R.map((r, i) => `<tr><td class="num">${i+1}</td><td class="col-name"><b>${esc(r.name)}</b></td><td class="num c-blue">${r.total}</td><td class="num c-ok">${r.onTime}</td><td class="num c-late">${r.delayed}</td><td class="num c-late">${r.delayPct}%</td><td class="num">${renderPerfCell(r.perf)}</td></tr>`).join('') || `<tr><td colspan="7" class="empty-cell">${noMatchMsg}</td></tr>`;

  const clientRawRows = selectedClientFilter ? rows.filter(r => String(r.client||'').trim().toLowerCase() === selectedClientFilter.trim().toLowerCase()) : rows;
  lastClientRawRows = clientRawRows;
  $('clientCount').textContent = `(${clients.length} clients)`; $('clientsTable').innerHTML = renderFullTabRows(clients, noMatchMsg, 'client');
  $('clientRawCount').textContent = selectedClientFilter ? `(${clientRawRows.length} trips · ${selectedClientFilter})` : `(${clientRawRows.length} trips)`;
  $('clientRawTable').innerHTML = renderRawTripRows(clientRawRows, noMatchMsg);
  $('clientRawNote').textContent = clientRawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${clientRawRows.length} trips` : '';

  const branchRawRows = selectedBranchFilter ? rows.filter(r => String(r.branch||'').trim().toLowerCase() === selectedBranchFilter.trim().toLowerCase()) : rows;
  lastBranchRawRows = branchRawRows;
  $('branchCount').textContent = `(Controlling Staff · ${branches.length})`; $('branchesTable').innerHTML = renderFullTabRows(branches, noMatchMsg, 'branch');
  $('branchRawCount').textContent = selectedBranchFilter ? `(${branchRawRows.length} trips · ${selectedBranchFilter})` : `(${branchRawRows.length} trips)`;
  $('branchRawTable').innerHTML = renderRawTripRows(branchRawRows, noMatchMsg);
  $('branchRawNote').textContent = branchRawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${branchRawRows.length} trips` : '';

  const delayCBStats = buildClientBranchDelayStats(rows);
  $('delayCBCount').textContent = `(${delayCBStats.length} client-branch pairs)`;
  $('delayCBTable').innerHTML = delayCBStats.map((x, i) => {
    const sel = selectedDelayCB && selectedDelayCB.client === x.client && selectedDelayCB.branch === x.branch;
    return `<tr class="row-clickable${sel ? ' row-selected' : ''}" data-cbclient="${esc(x.client)}" data-cbbranch="${esc(x.branch)}" title="Click to filter delayed trips below"><td class="num">${i+1}</td><td class="col-name"><b>${esc(x.client)}</b></td><td class="col-name">${esc(x.branch)}</td><td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td><td class="num"><span class="pill late">${x.delayed}</span></td><td class="num c-late">${x.delayPct}%</td><td class="num">${x.avgHrs} hrs</td></tr>`;
  }).join('') || `<tr><td colspan="8" class="empty-cell">${noMatchMsg}</td></tr>`;

  const shownDelays = selectedDelayCB ? delayTrips.filter(r => (r.client||'Unknown') === selectedDelayCB.client && (r.branch||'Unknown') === selectedDelayCB.branch) : delayTrips;
  lastDelayCBRows = shownDelays;
  $('delayCount').textContent = selectedDelayCB ? `(${shownDelays.length} delayed trips · ${selectedDelayCB.client} / ${selectedDelayCB.branch})` : `(${shownDelays.length} delayed trips)`;
  $('delaysTable').innerHTML = shownDelays.slice(0, MAX_DD_ROWS).map(r => `<tr><td>${esc(r.tripId||'-')}</td><td><b>${esc(r.vehicle)}</b></td><td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td><td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td><td class="col-name">${esc(r.finalTouching||'-')}</td><td class="num"><span class="pill late">${esc(r.lateHrs||'Delayed')}</span></td><td class="num"><span class="pill amber">${esc(r.delayBand)}</span></td><td class="col-name">${esc(r.reason||'-')}</td></tr>`).join('') || `<tr><td colspan="10" class="empty-cell">${noMatchMsg}</td></tr>`;

  renderRoutePerformance(rows, noMatchMsg);
  renderArrivalReport(rows, noMatchMsg);
  renderActionPlan(rows, noMatchMsg);

  $('vehicleCount').textContent = `(${vehicles.length})`;
  $('utilisationTable').innerHTML = renderFullTabRows([...vehicles].sort((a,b) => b.total - a.total), noMatchMsg);
  applyAllBoxSearches();
}

$('clientsTable').addEventListener('click', e => { const tr = e.target.closest('tr[data-client]'); if(!tr) return; const n = tr.dataset.client||''; selectedClientFilter = (selectedClientFilter.trim().toLowerCase()===n.trim().toLowerCase()) ? '' : n; render(); });
$('branchesTable').addEventListener('click', e => { const tr = e.target.closest('tr[data-branch]'); if(!tr) return; const n = tr.dataset.branch||''; selectedBranchFilter = (selectedBranchFilter.trim().toLowerCase()===n.trim().toLowerCase()) ? '' : n; render(); });
$('delayCBTable').addEventListener('click', e => { const tr = e.target.closest('tr[data-cbclient]'); if(!tr) return; const c = tr.dataset.cbclient||'', b = tr.dataset.cbbranch||''; selectedDelayCB = (selectedDelayCB && selectedDelayCB.client===c && selectedDelayCB.branch===b) ? null : {client:c, branch:b}; render(); });
$('arrFromDate').addEventListener('change', e => { arrFromDate = e.target.value; arrSelectedDate = ''; render(); });
$('arrToDate').addEventListener('change', e => { arrToDate = e.target.value; arrSelectedDate = ''; render(); });
$('arrResetBtn').addEventListener('click', () => { arrFromDate=''; arrToDate=''; arrSelectedDate=''; $('arrFromDate').value=''; $('arrToDate').value=''; render(); });
$('arrivalSummaryTable').addEventListener('click', e => { const tr = e.target.closest('tr[data-arrdate]'); if(!tr) return; arrSelectedDate = (arrSelectedDate===tr.dataset.arrdate) ? '' : tr.dataset.arrdate; render(); });

const sectionMap = { dashboard:'dashboard', clients:'clientsSection', branches:'branchesSection', delays:'delaysSection', routes:'routesSection', arrivals:'arrivalsSection', charts:'chartsSection', actionplan:'actionPlanSection', aianalysis:'aiAnalysisSection', utilisation:'utilisationSection' };
const titleMap = { dashboard:'Dashboard', clients:'Client Performance', branches:'Branch Performance', delays:'Delay Report', routes:'Route Performance', arrivals:'Arrival Report', charts:'Charts — Performance Overview', actionplan:'Action Plan — Warning & Removal', aianalysis:'AI Analysis — Delay Remarks', utilisation:'Vehicle Utilisation' };

document.querySelectorAll('.navitem[data-page]').forEach(el => el.addEventListener('click', () => {
  document.querySelectorAll('.navitem').forEach(x => x.classList.remove('active')); el.classList.add('active');
  const page = el.dataset.page;
  Object.values(sectionMap).forEach(id => $(id).classList.add('hidden'));
  const target = $(sectionMap[page]); target.classList.remove('hidden'); target.classList.remove('page-animate'); void target.offsetWidth; target.classList.add('page-animate');
  $('pageTitle').textContent = titleMap[page] || 'Dashboard';
  if(page === 'charts') setTimeout(renderAllCharts, 40);
  else if(page === 'aianalysis') setTimeout(renderAIAnalysis, 40);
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
    .replace("__WA_ICON_JSON__", wa_icon_json)
    .replace("__WA_ICON__", WA_SVG_ICON)
)

components.html(final_html, height=1120, scrolling=True)
