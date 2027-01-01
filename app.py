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

# ---------- Themes ----------
THEMES = {
    "Aurora Glass": {
        "bg": (
            "radial-gradient(circle at 12% 14%, rgba(96,165,250,0.34), transparent 38%),"
            "radial-gradient(circle at 86% 18%, rgba(167,139,250,0.28), transparent 40%),"
            "radial-gradient(circle at 72% 88%, rgba(45,212,191,0.26), transparent 42%),"
            "linear-gradient(135deg, #e8f0fe 0%, #f1f5fb 48%, #e6eef9 100%)"
        ),
        "text": "#17233b",
        "card": "rgba(255,255,255,0.72)",
        "card_border": "rgba(255,255,255,0.88)",
        "muted": "#475569",
        "accent": "#2563eb",
        "sidebar": "linear-gradient(180deg, #1e293b 0%, #0f172a 100%)",
        "sidebar_text": "#f1f5f9",
        "dark": False,
    },
    "Midnight Glass": {
        "bg": (
            "radial-gradient(circle at 15% 20%, rgba(56,189,248,0.24), transparent 40%),"
            "radial-gradient(circle at 85% 80%, rgba(139,92,246,0.24), transparent 42%),"
            "linear-gradient(135deg, #0b1120 0%, #111827 50%, #0f172a 100%)"
        ),
        "text": "#e2e8f0",
        "card": "rgba(30,41,59,0.62)",
        "card_border": "rgba(148,163,184,0.28)",
        "muted": "#94a3b8",
        "accent": "#38bdf8",
        "sidebar": "linear-gradient(180deg, #020617 0%, #0f172a 100%)",
        "sidebar_text": "#e2e8f0",
        "dark": True,
    },
    "Emerald Mist": {
        "bg": (
            "radial-gradient(circle at 12% 14%, rgba(52,211,153,0.30), transparent 40%),"
            "radial-gradient(circle at 86% 82%, rgba(56,189,248,0.25), transparent 42%),"
            "linear-gradient(135deg, #ecfdf5 0%, #f0f9ff 100%)"
        ),
        "text": "#064e3b",
        "card": "rgba(255,255,255,0.74)",
        "card_border": "rgba(255,255,255,0.9)",
        "muted": "#047857",
        "accent": "#059669",
        "sidebar": "linear-gradient(180deg, #064e3b 0%, #022c22 100%)",
        "sidebar_text": "#ecfdf5",
        "dark": False,
    },
    "Sunset Quartz": {
        "bg": (
            "radial-gradient(circle at 12% 14%, rgba(251,146,60,0.28), transparent 40%),"
            "radial-gradient(circle at 86% 18%, rgba(244,114,182,0.26), transparent 40%),"
            "linear-gradient(135deg, #fff7ed 0%, #fdf2f8 100%)"
        ),
        "text": "#431407",
        "card": "rgba(255,255,255,0.74)",
        "card_border": "rgba(255,255,255,0.9)",
        "muted": "#9a3412",
        "accent": "#ea580c",
        "sidebar": "linear-gradient(180deg, #431407 0%, #270a03 100%)",
        "sidebar_text": "#ffedd5",
        "dark": False,
    },
}

if "dashboard_theme" not in st.session_state:
    st.session_state["dashboard_theme"] = "Aurora Glass"
if "fleet_rows" not in st.session_state:
    st.session_state["fleet_rows"] = []
if "fleet_meta" not in st.session_state:
    st.session_state["fleet_meta"] = {}
if "upload_errors" not in st.session_state:
    st.session_state["upload_errors"] = []

active_theme = THEMES[st.session_state["dashboard_theme"]]
is_dark = active_theme["dark"]

# ---------- Light Aurora + Glassy Styling ----------
st.markdown(
    f"""
    <style>
      #MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"] {{
        display: none !important;
      }}
      .stApp, [data-testid="stAppViewContainer"], section[data-testid="stMain"] {{
        background: {active_theme["bg"]} !important;
        color: {active_theme["text"]} !important;
        overflow-x: hidden !important;
        transition: background 0.9s cubic-bezier(0.22, 1, 0.36, 1) !important;
      }}
      .block-container, section[data-testid="stMain"] .block-container {{
        padding: 6px 12px 4px !important; margin: 0 !important; max-width: 100% !important; width: 100% !important;
      }}
      [data-testid="stVerticalBlock"] {{ gap: 0.35rem !important; }}
      [data-testid="stPopover"] {{ width: fit-content !important; display: inline-block !important; }}
      [data-testid="stPopover"] > button {{
        width: 38px !important; min-width: 38px !important; height: 36px !important; padding: 0 !important;
        border-radius: 10px !important;
        background: {"rgba(30,41,59,0.72)" if is_dark else "rgba(255,255,255,0.82)"} !important;
        border: 1px solid rgba(37,99,235,0.42) !important;
        color: {active_theme["text"]} !important; font-size: 16px !important;
        backdrop-filter: blur(14px) !important;
        box-shadow: 0 4px 14px -6px rgba(23,35,59,0.24) !important;
        display: inline-flex !important; align-items: center !important; justify-content: center !important;
      }}
      [data-testid="stPopover"] > button:hover {{ border-color: #2563eb !important; }}
      [data-testid="stPopover"] > button svg {{ display: none !important; }}
      [data-testid="stPopoverBody"] {{
        background: rgba(255,255,255,0.98) !important; color: #17233b !important;
        border-radius: 14px !important; border: 1px solid rgba(203,213,225,0.95) !important;
        backdrop-filter: blur(18px) !important;
      }}
      [data-testid="stPopoverBody"] p,
      [data-testid="stPopoverBody"] label,
      [data-testid="stPopoverBody"] span,
      [data-testid="stPopoverBody"] small {{ color: #17233b !important; }}
      [data-testid="stFileUploader"] section {{
        background: rgba(241,245,249,0.96) !important;
        border: 1px dashed rgba(37,99,235,0.48) !important;
        border-radius: 10px !important;
      }}
      [data-testid="stFileUploader"] section * {{ color: #1e293b !important; }}
      [data-testid="stFileUploader"] button {{
        background: linear-gradient(135deg,#2563eb,#0284c7) !important; color: #ffffff !important;
        border: none !important; border-radius: 8px !important; font-weight: 700 !important;
      }}
      [data-testid="stFileUploader"] section button,
      [data-testid="stFileUploader"] section button * {{ color: #ffffff !important; }}
      /* Readable light file chips inside uploader popover */
      [data-testid="stFileUploaderFile"],
      [data-testid="stFileUploader"] ul li,
      [data-testid="stFileUploader"] [data-testid="stFileUploaderFileData"],
      [data-testid="stFileUploaderFile"] * {{
        background: #eef2ff !important;
        color: #0f172a !important;
      }}
      [data-testid="stFileUploaderFile"] {{
        border: 1px solid rgba(37,99,235,0.34) !important;
        border-radius: 10px !important;
        padding: 4px 8px !important;
      }}
      [data-testid="stFileUploaderDeleteBtn"] button,
      [data-testid="stFileUploaderFile"] button {{
        background: transparent !important; color: #2563eb !important; border: none !important;
      }}
      [data-testid="stFileUploaderDeleteBtn"] svg,
      [data-testid="stFileUploaderFile"] svg {{ color: #2563eb !important; fill: currentColor !important; }}
      /* Glassy Right-Top Theme Dropdown */
      [data-testid="stSelectbox"] > div > div {{
        backdrop-filter: blur(18px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(18px) saturate(180%) !important;
        background: {"rgba(30,41,59,0.58)" if is_dark else "rgba(255,255,255,0.52)"} !important;
        border: 1px solid {"rgba(148,163,184,0.36)" if is_dark else "rgba(255,255,255,0.85)"} !important;
        border-radius: 12px !important;
        color: {active_theme["text"]} !important;
        box-shadow: 0 8px 24px -10px rgba(15,23,42,0.22) !important;
        transition: all 0.5s cubic-bezier(0.16, 1, 0.3, 1) !important;
      }}
      [data-testid="stSelectbox"] span,
      [data-testid="stSelectbox"] div {{ color: {active_theme["text"]} !important; }}
      [data-testid="stPopoverBody"] [data-testid="stAlert"],
      [data-testid="stPopoverBody"] [role="alert"],
      [data-testid="stPopoverBody"] .stAlert {{
        background: #fef2f2 !important; border: 1px solid rgba(220,38,38,0.4) !important;
        border-radius: 10px !important;
      }}
      [data-testid="stPopoverBody"] [data-testid="stAlert"] *,
      [data-testid="stPopoverBody"] [role="alert"] * {{ color: #991b1b !important; }}
      div.stButton > button {{
        width: 100% !important; border-radius: 9px !important; font-weight: 700 !important; font-size: 12px !important;
        padding: 0.4rem 0.8rem !important; border: 1px solid rgba(229,72,77,0.3) !important;
        background: rgba(255,235,238,0.95) !important; color: #b4232b !important;
      }}
      iframe {{
        width: 100% !important; border: none !important; border-radius: 14px !important;
        display: block !important; box-shadow: 0 12px 32px -16px rgba(15,23,42,0.26) !important;
      }}
      @media (max-width: 680px) {{
        .block-container, section[data-testid="stMain"] .block-container {{ padding: 5px 6px 2px !important; }}
        iframe {{ border-radius: 12px !important; }}
      }}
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

SHARED_BACKUP_PATH = os.path.join(tempfile.gettempdir(), "fleet_dashboard_niteshapp_state_v9.json")
STATE_LOCK = threading.Lock()


def shorten_client_name(name: str) -> str:
    n = str(name or "").strip()
    low = n.lower()
    if "busybees" in low:
        return "Busybees"
    if "dhl" in low:
        return "DHL"
    if "trackon" in low:
        return "Trackon"
    return n or "Unknown"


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
    skip = ("remark", "reason", "status", "location", "hub", "branch", "place", "city", "placement", "loading", "dispatch", "origin", "start", "indent")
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
            if bool(pat.search(nk)) if pat else (a in nk):
                v = str(row.get(orig, "") or "").strip()
                if v:
                    return v
    return ""


def parse_late_hours_float(raw_val: str) -> float:
    s = str(raw_val if raw_val is not None else "").strip().lower()
    if not s or s in BLANK_MARKERS or re.match(r"^(?:1899-12-30|1900-01-00)\s+00:00(?::00)?$", s):
        return 0.0
    if s in {"on time", "ontime", "on-time", "no delay", "no", "ok", "nil", "zero"} or (s.startswith("-") and re.search(r"\d", s)):
        return 0.0
    tm = re.search(r"(\d+):(\d{2})(?::(\d{2}))?", s)
    if tm:
        h, m, sec = int(tm.group(1)), int(tm.group(2)), int(tm.group(3) or 0)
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
    return ""


def is_final_touch_reported(raw_val: str) -> bool:
    s = normalize_ft_display(raw_val)
    low = s.lower()
    if low in NOT_REPORTED_MARKERS or re.match(r"^(?:1899-12-30|1900-01-00)\s+00:00(?::00)?$", low) or re.fullmatch(r"0{1,2}:0{2}(?::0{2})?", low):
        return False
    return bool(TIME_PATTERN.search(s) or DATE_PATTERN.search(s))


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
        if len(non_empty) < 1:
            continue
        norm_cells = [norm(c) for c in non_empty]
        phrase_hits = sum(1 for nc in norm_cells if nc in alias_phrases)
        token_hits = len({tok for nc in norm_cells for tok in nc.split()} & HEADER_HINT_WORDS)
        score = (phrase_hits * 3 + token_hits, len(non_empty), -i)
        if score > best_score:
            best_score = score
            best_idx = i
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


def parse_uploaded_file(name: str, data: bytes) -> List[Dict[str, str]]:
    if not data:
        return []
    low = name.lower()
    head = data[:4096].lower()

    # 1. HTML table exported with .xlsx / .xls extension
    if b"<table" in head or b"<tr" in head or b"<html" in head:
        rows = parse_html_table_bytes(data)
        if rows:
            return rows

    # 2. CSV / TSV
    if low.endswith((".csv", ".tsv", ".txt")):
        rows = parse_csv_bytes(data)
        if rows:
            return rows

    # 3. Standard XLSX (ZIP archive)
    if data[:2] == b"PK":
        try:
            rows = parse_xlsx_stdlib(data)
            if rows:
                return rows
        except Exception:
            pass

    # 4. Pandas fallback (openpyxl / xlrd / strict XML)
    try:
        rows = parse_pandas_fallback(data)
        if rows:
            return rows
    except Exception:
        pass

    # 5. Final sniff
    rows = parse_html_table_bytes(data)
    if rows:
        return rows
    return parse_csv_bytes(data)


def clean_rows(raw: List[Dict[str, str]]) -> Tuple[List[Dict[str, object]], Dict[str, str]]:
    out: List[Dict[str, object]] = []
    skipped_transit = 0
    all_headers: List[str] = []
    seen_h = set()
    for r in raw[:20]:
        for k in r.keys():
            ks = str(k).strip()
            if ks and ks not in seen_h:
                seen_h.add(ks)
                all_headers.append(ks)

    ft_key = find_final_touch_key(all_headers)
    branch_key = find_ctrl_branch_key(all_headers)
    late_key = find_late_hrs_key(all_headers)

    for x in raw:
        ft_raw = str(x.get(ft_key, "") if ft_key else "").strip()
        if ft_key and not is_final_touch_reported(ft_raw):
            skipped_transit += 1
            continue

        client_raw = get_val(x, "client")
        branch_raw = str(x.get(branch_key, "") if branch_key else "").strip() or get_val(x, "branch") or "Unknown"
        foreman_raw = get_val(x, "foreman") or "Unknown"
        frm = get_val(x, "from")
        to = get_val(x, "to")
        route = get_val(x, "route") or (f"{frm} → {to}" if (frm or to) else "Unknown")
        vehicle = get_val(x, "vehicle") or "-"
        reason = get_val(x, "reason") or ""
        late_raw = str(x.get(late_key, "") if late_key else "").strip() or get_val(x, "late_hrs")
        late_hrs = parse_late_hours_float(late_raw)
        iso_date = extract_iso_date(ft_raw)

        out.append({
            "client": shorten_client_name(client_raw),
            "branch": branch_raw,
            "foreman": foreman_raw,
            "route": route,
            "vehicle": vehicle,
            "ft_date": iso_date or normalize_ft_display(ft_raw) or "-",
            "late_hrs": late_hrs,
            "band": get_delay_band(late_hrs),
            "delayed": late_hrs > 0,
            "reason": reason or "-",
            "category": classify_one_word_reason(reason) if late_hrs > 0 else "On-Time",
        })

    meta = {
        "branch": branch_key or "",
        "final_touch": ft_key or "",
        "late_hrs": late_key or "",
        "raw_count": str(len(raw)),
        "closed_count": str(len(out)),
        "skipped_transit": str(skipped_transit),
    }
    return out, meta


# ---------- Top Bar: File Popover (Left) + Glassy Theme Dropdown (Right) ----------
col_left, _, col_right = st.columns([1, 7, 2])
with col_left:
    with st.popover("📂"):
        st.caption("Closed trips only (In-Transit excluded). Delay = Late Hrs | Branch = Controlling Staff Name.")
        uploaded_files = st.file_uploader(
            "Upload Excel / CSV file",
            type=["xlsx", "xls", "csv", "tsv"],
            accept_multiple_files=True,
            key="fleet_uploader",
        )
        if uploaded_files:
            combined_rows: List[Dict[str, object]] = []
            errors: List[str] = []
            last_meta: Dict[str, str] = {}
            for uf in uploaded_files:
                data = uf.getvalue()
                raw = parse_uploaded_file(uf.name, data)
                if not raw:
                    errors.append(f"{uf.name}: sheet mein koi readable rows nahi mile. Please check file blank/protected to nahi hai.")
                    continue
                cleaned, meta = clean_rows(raw)
                combined_rows.extend(cleaned)
                last_meta = meta
            st.session_state["fleet_rows"] = combined_rows
            st.session_state["fleet_meta"] = last_meta
            st.session_state["upload_errors"] = errors

        if st.session_state["upload_errors"]:
            st.error(" | ".join(st.session_state["upload_errors"]))

        if st.button("🗑 Remove File"):
            st.session_state["fleet_rows"] = []
            st.session_state["fleet_meta"] = {}
            st.session_state["upload_errors"] = []
            st.rerun()

with col_right:
    chosen = st.selectbox(
        "Theme",
        list(THEMES.keys()),
        index=list(THEMES.keys()).index(st.session_state["dashboard_theme"]),
        key="theme_selector",
        label_visibility="collapsed",
    )
    if chosen != st.session_state["dashboard_theme"]:
        st.session_state["dashboard_theme"] = chosen
        st.rerun()

# ---------- Embedded Animated Glassy Dashboard ----------
rows_json = json.dumps(st.session_state["fleet_rows"])
theme_json = json.dumps(active_theme)

dashboard_html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  :root {{
    --text: {active_theme["text"]};
    --card: {active_theme["card"]};
    --border: {active_theme["card_border"]};
    --muted: {active_theme["muted"]};
    --accent: {active_theme["accent"]};
    --sidebar: {active_theme["sidebar"]};
    --sidebar-text: {active_theme["sidebar_text"]};
  }}
  * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
  body {{
    margin: 0; background: transparent; color: var(--text);
    display: flex; min-height: 760px; overflow-x: hidden;
  }}
  .sidebar {{
    width: 225px; background: var(--sidebar); color: var(--sidebar-text);
    padding: 18px 12px; border-radius: 14px 0 0 14px; flex-shrink: 0;
    display: flex; flex-direction: column; gap: 8px;
  }}
  .brand {{ font-size: 17px; font-weight: 800; padding: 6px 10px 16px; letter-spacing: 0.3px; }}
  .nav-btn {{
    display: flex; align-items: center; gap: 10px; padding: 11px 12px;
    border-radius: 10px; border: none; background: transparent; color: var(--sidebar-text);
    cursor: pointer; text-align: left; font-size: 13.5px; font-weight: 600;
    transition: transform 0.65s cubic-bezier(0.16, 1, 0.3, 1),
                background 0.65s cubic-bezier(0.16, 1, 0.3, 1),
                box-shadow 0.65s cubic-bezier(0.16, 1, 0.3, 1);
  }}
  .nav-btn:hover {{
    background: rgba(255,255,255,0.12); transform: translateX(6px);
  }}
  .nav-btn.active {{
    background: linear-gradient(135deg, var(--accent), #0284c7);
    color: #fff; box-shadow: 0 8px 20px -8px rgba(37,99,235,0.55);
  }}
  .main {{
    flex: 1; padding: 18px 22px; overflow-x: auto;
  }}
  .card {{
    background: var(--card); border: 1px solid var(--border);
    backdrop-filter: blur(18px) saturate(160%);
    border-radius: 14px; padding: 16px; margin-bottom: 14px;
    box-shadow: 0 10px 28px -18px rgba(15,23,42,0.28);
  }}
  .kpi-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 14px;
  }}
  .kpi {{
    background: var(--card); border: 1px solid var(--border);
    backdrop-filter: blur(16px); border-radius: 14px; padding: 14px 16px;
  }}
  .kpi .label {{ font-size: 12px; color: var(--muted); font-weight: 600; }}
  .kpi .val {{ font-size: 24px; font-weight: 800; margin-top: 4px; }}
  .section {{ display: none; }}
  .section.active {{ display: block; }}

  /* Slow-Motion Smooth Navigation Animation */
  @keyframes slowMotionEnter {{
    0% {{
      opacity: 0;
      transform: translateY(24px) scale(0.985);
      filter: blur(5px);
    }}
    100% {{
      opacity: 1;
      transform: translateY(0) scale(1);
      filter: blur(0);
    }}
  }}
  .page-enter {{
    animation: slowMotionEnter 0.85s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }}

  input.search {{
    width: 100%; padding: 9px 12px; border-radius: 10px;
    border: 1px solid var(--border); background: rgba(255,255,255,0.45);
    color: var(--text); margin-bottom: 10px; outline: none; font-size: 13px;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th, td {{ padding: 9px 10px; border-bottom: 1px solid rgba(148,163,184,0.22); text-align: left; }}
  th {{ font-weight: 700; color: var(--muted); }}
  .pill {{
    display: inline-block; padding: 2px 9px; border-radius: 999px;
    font-size: 11px; font-weight: 700;
  }}
  .ok {{ background: rgba(16,185,129,0.18); color: #059669; }}
  .bad {{ background: rgba(239,68,68,0.18); color: #dc2626; }}
  .empty {{ text-align: center; padding: 34px 10px; color: var(--muted); font-weight: 600; }}
</style>
</head>
<body>
  <div class="sidebar">
    <div class="brand">🚛 Fleet Dashboard</div>
    <button class="nav-btn active" onclick="openTab('overview', this)">📊 Overall Performance</button>
    <button class="nav-btn" onclick="openTab('branch', this)">🏢 Branch Wise</button>
    <button class="nav-btn" onclick="openTab('client', this)">🤝 Client Wise</button>
    <button class="nav-btn" onclick="openTab('route', this)">🛣 Route Wise</button>
    <button class="nav-btn" onclick="openTab('ai', this)">✨ AI Analysis</button>
  </div>
  <div class="main">
    <div class="kpi-grid" id="kpis"></div>

    <div id="overview" class="section active page-enter">
      <div class="card">
        <h3>Overall Performance</h3>
        <input class="search" placeholder="Search in overall performance..." oninput="renderTable('overviewTable', ROWS, this.value)" />
        <div id="overviewTable"></div>
      </div>
    </div>

    <div id="branch" class="section">
      <div class="card">
        <h3>Branch Wise Performance</h3>
        <input class="search" placeholder="Search branch / controlling staff..." oninput="renderSummary('branchTable', 'branch', this.value)" />
        <div id="branchTable"></div>
      </div>
    </div>

    <div id="client" class="section">
      <div class="card">
        <h3>Client Wise Performance</h3>
        <input class="search" placeholder="Search client..." oninput="renderSummary('clientTable', 'client', this.value)" />
        <div id="clientTable"></div>
      </div>
    </div>

    <div id="route" class="section">
      <div class="card">
        <h3>Route Wise Performance</h3>
        <input class="search" placeholder="Search route..." oninput="renderSummary('routeTable', 'route', this.value)" />
        <div id="routeTable"></div>
      </div>
    </div>

    <div id="ai" class="section">
      <div class="card">
        <h3>AI Delay Reason Breakdown</h3>
        <div id="aiTable"></div>
      </div>
    </div>
  </div>

<script>
  const ROWS = {rows_json};

  function openTab(id, btn) {{
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.querySelectorAll('.section').forEach(s => s.classList.remove('active', 'page-enter'));
    const el = document.getElementById(id);
    if (el) {{
      el.classList.add('active');
      void el.offsetWidth;
      el.classList.add('page-enter');
    }}
  }}

  function renderKPIs() {{
    const total = ROWS.length;
    const delayed = ROWS.filter(r => r.delayed).length;
    const ontime = total - delayed;
    const pct = total ? ((ontime / total) * 100).toFixed(1) : "0.0";
    const dpct = total ? ((delayed / total) * 100).toFixed(1) : "0.0";
    document.getElementById('kpis').innerHTML = `
      <div class="kpi"><div class="label">Total Trips</div><div class="val">${{total}}</div></div>
      <div class="kpi"><div class="label">On-Time</div><div class="val" style="color:#10b981">${{ontime}} (${{pct}}%)</div></div>
      <div class="kpi"><div class="label">Delayed</div><div class="val" style="color:#ef4444">${{delayed}} (${{dpct}}%)</div></div>
    `;
  }}

  function renderTable(targetId, data, q = '') {{
    const el = document.getElementById(targetId);
    const filtered = q ? data.filter(r => JSON.stringify(r).toLowerCase().includes(q.toLowerCase())) : data;
    if (!filtered.length) {{
      el.innerHTML = '<div class="empty">No data uploaded</div>';
      return;
    }}
    el.innerHTML = `
      <table>
        <thead><tr><th>Vehicle</th><th>Client</th><th>Branch</th><th>Route</th><th>Date</th><th>Late Hrs</th><th>Status</th><th>Remark</th></tr></thead>
        <tbody>
          ${{filtered.slice(0, 200).map(r => `
            <tr>
              <td>${{r.vehicle}}</td><td>${{r.client}}</td><td>${{r.branch}}</td>
              <td>${{r.route}}</td><td>${{r.ft_date}}</td><td>${{r.late_hrs}}</td>
              <td><span class="pill ${{r.delayed ? 'bad' : 'ok'}}">${{r.delayed ? r.band : 'On-Time'}}</span></td>
              <td>${{r.reason}}</td>
            </tr>
          `).join('')}}
        </tbody>
      </table>
    `;
  }}

  function renderSummary(targetId, key, q = '') {{
    const el = document.getElementById(targetId);
    const map = {{}};
    ROWS.forEach(r => {{
      const k = r[key] || 'Unknown';
      if (!map[k]) map[k] = {{ name: k, total: 0, ontime: 0, delay: 0 }};
      map[k].total++;
      if (r.delayed) map[k].delay++; else map[k].ontime++;
    }});
    let list = Object.values(map).sort((a, b) => b.total - a.total);
    if (q) list = list.filter(i => i.name.toLowerCase().includes(q.toLowerCase()));
    if (!list.length) {{
      el.innerHTML = '<div class="empty">No data uploaded</div>';
      return;
    }}
    el.innerHTML = `
      <table>
        <thead><tr><th>Name</th><th>Total Trips</th><th>On-Time</th><th>On-Time %</th><th>Delay</th><th>Delay %</th></tr></thead>
        <tbody>
          ${{list.map(i => `
            <tr>
              <td><b>${{i.name}}</b></td><td>${{i.total}}</td><td>${{i.ontime}}</td>
              <td>${{((i.ontime/i.total)*100).toFixed(1)}}%</td><td>${{i.delay}}</td>
              <td>${{((i.delay/i.total)*100).toFixed(1)}}%</td>
            </tr>
          `).join('')}}
        </tbody>
      </table>
    `;
  }}

  function renderAI() {{
    const delayed = ROWS.filter(r => r.delayed);
    const el = document.getElementById('aiTable');
    if (!delayed.length) {{
      el.innerHTML = '<div class="empty">No delayed trips found</div>';
      return;
    }}
    const map = {{}};
    delayed.forEach(r => {{ map[r.category] = (map[r.category] || 0) + 1; }});
    const list = Object.entries(map).sort((a, b) => b[1] - a[1]);
    el.innerHTML = `
      <table>
        <thead><tr><th>AI Reason Category</th><th>Delayed Trips</th><th>Share %</th></tr></thead>
        <tbody>
          ${{list.map(([k, v]) => `<tr><td><b>${{k}}</b></td><td>${{v}}</td><td>${{((v/delayed.length)*100).toFixed(1)}}%</td></tr>`).join('')}}
        </tbody>
      </table>
    `;
  }}

  renderKPIs();
  renderTable('overviewTable', ROWS);
  renderSummary('branchTable', 'branch');
  renderSummary('clientTable', 'client');
  renderSummary('routeTable', 'route');
  renderAI();
</script>
</body>
</html>
"""

components.html(dashboard_html, height=820, scrolling=True)
