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
