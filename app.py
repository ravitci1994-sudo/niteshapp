import csv
import io
import json
import os
import re
import requests
import tempfile
import threading
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timedelta
import base64
import smtplib
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, List, Optional, Tuple

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Fleet Dashboard",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Light Aurora Styling & Compact File Icon ----------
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
        padding: 6px 12px 4px !important;
        margin: 0 !important;
        max-width: 100% !important;
        width: 100% !important;
      }
      [data-testid="stVerticalBlock"] {
        gap: 0.35rem !important;
      }
      [data-testid="stPopover"] {
        width: fit-content !important;
        display: inline-block !important;
      }
      [data-testid="stPopover"] > button {
        width: 38px !important;
        min-width: 38px !important;
        height: 36px !important;
        padding: 0 !important;
        border-radius: 10px !important;
        background: rgba(255,255,255,0.88) !important;
        border: 1px solid rgba(37,99,235,0.38) !important;
        color: #17233b !important;
        font-size: 16px !important;
        box-shadow: 0 4px 14px -6px rgba(23,35,59,0.24) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1), background 0.5s ease, border-color 0.5s ease !important;
      }
      [data-testid="stPopover"] > button:hover {
        background: #ffffff !important;
        border-color: #2563eb !important;
        transform: translateY(-2px) scale(1.04) !important;
      }
      [data-testid="stPopover"] > button svg {
        display: none !important;
      }
      [data-testid="stPopoverBody"] {
        background: rgba(255,255,255,0.97) !important;
        color: #17233b !important;
        border-radius: 12px !important;
        border: 1px solid rgba(203,213,225,0.9) !important;
      }
      [data-testid="stPopoverBody"] * {
        color: #17233b !important;
      }
      [data-testid="stPopoverBody"] code {
        background: #e2e8f0 !important;
        color: #0f172a !important;
        padding: 1px 6px !important;
        border-radius: 5px !important;
        font-weight: 700 !important;
      }
      [data-testid="stFileUploader"] section {
        background: rgba(241,245,249,0.92) !important;
        border: 1px dashed rgba(37,99,235,0.45) !important;
        border-radius: 10px !important;
      }
      [data-testid="stFileUploader"] section * { color: #1e293b !important; }
      [data-testid="stFileUploader"] button {
        background: linear-gradient(135deg,#2563eb,#0284c7) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
      }
      div.stButton > button {
        width: 100% !important;
        border-radius: 9px !important;
        font-weight: 700 !important;
        font-size: 12px !important;
        padding: 0.4rem 0.8rem !important;
        border: 1px solid rgba(229,72,77,0.3) !important;
        background: rgba(255,235,238,0.95) !important;
        color: #b4232b !important;
      }
      iframe {
        width: 100% !important;
        border: none !important;
        border-radius: 14px !important;
        display: block !important;
        box-shadow: 0 10px 28px -16px rgba(15,23,42,0.22) !important;
      }
      @media (max-width: 680px) {
        .block-container,
        section[data-testid="stMain"] .block-container { padding: 5px 6px 2px !important; }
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
]

LATE_HRS_ALIASES: List[str] = [
    "late hrs", "late hr", "late hours", "late hour", "latehrs",
    "delay hrs", "delay hr", "delay hours", "delay hour",
    "late time", "late duration",
]

KM_ALIASES: List[str] = [
    "km", "kms", "route km", "route kms", "total km", "total kms",
    "running km", "running kms", "actual km", "actual kms",
    "covered km", "covered kms", "trip km", "trip kms", "distance km", "distance in km",
    "route distance", "trip distance", "total distance", "actual distance", "gps distance",
    "run km", "km run", "billing km", "billed km", "std km", "standard km", "fixed km",
    "approx km", "est km", "estimated km", "google km", "gps km", "odometer km",
    "kilometer", "kilometers", "kilometre", "kilometres", "kilo meter",
    "distance", "dist", "odometer", "odo", "total run", "mileage",
]

ALIAS: Dict[str, List[str]] = {
    "client": ["client", "client name", "customer", "customer name", "party", "party name", "account"],
    "branch": [*CTRL_BRANCH_ALIASES, "branch name", "branch", "origin branch", "origin", "from", "ro", "hub", "location"],
    "foreman": ["foreman name", "forman name", "foreman", "forman", "supervisor", "incharge", "driver name", "driver", "staff"],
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
    "km": KM_ALIASES,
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
SCHEMA_VERSION = 13
SHARED_BACKUP_PATH = os.path.join(tempfile.gettempdir(), "fleet_dashboard_niteshapp_state_v13.json")
STATE_LOCK = threading.Lock()




DEFAULT_GMAIL_SENDER = "ravitci1994@gmail.com"


def get_gmail_config() -> Tuple[str, str, str]:
    sender = DEFAULT_GMAIL_SENDER
    app_pw = ""
    default_to = ""
    try:
        g = st.secrets.get("gmail", {})
        sender = str(g.get("sender_email") or sender).strip()
        app_pw = str(g.get("app_password") or "").replace(" ", "").strip()
        default_to = str(g.get("default_to") or "").strip()
    except Exception:
        pass
    if not sender:
        sender = os.environ.get("GMAIL_SENDER", DEFAULT_GMAIL_SENDER).strip()
    if not app_pw:
        app_pw = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()
    if not default_to:
        default_to = os.environ.get("GMAIL_DEFAULT_TO", "").strip()
    return sender, app_pw, default_to


def send_gmail_with_screenshot(
    to_email: str,
    subject: str,
    text_body: str,
    png_data_url: str = "",
) -> Tuple[bool, str]:
    sender, app_pw, _ = get_gmail_config()
    if not app_pw:
        return False, "Gmail App Password missing. Add [gmail] app_password in Streamlit Secrets (.streamlit/secrets.toml)."
    recipients = [e.strip() for e in str(to_email or "").replace(";", ",").split(",") if e.strip()]
    if not recipients:
        return False, "Recipient email address is required."

    msg = MIMEMultipart("related")
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(text_body, "plain", "utf-8"))

    safe_html_text = (
        text_body.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br>")
    )

    has_img = False
    img_bytes = b""
    if png_data_url and "base64," in png_data_url:
        try:
            b64_part = png_data_url.split("base64,", 1)[1]
            img_bytes = base64.b64decode(b64_part)
            has_img = len(img_bytes) > 100
        except Exception:
            has_img = False

    if has_img:
        html_body = (
            f'<div style="font-family:Segoe UI,Arial,sans-serif;font-size:13px;color:#17233b;">'
            f'<div style="margin-bottom:12px;">{safe_html_text}</div>'
            f'<div style="border:1px solid #cbd5e1;border-radius:10px;padding:8px;background:#f8fafc;display:inline-block;">'
            f'<img src="cid:table_snap" alt="Table Screenshot" style="max-width:100%;height:auto;border-radius:6px;display:block;" />'
            f'</div></div>'
        )
    else:
        html_body = f'<div style="font-family:Segoe UI,Arial,sans-serif;font-size:13px;color:#17233b;">{safe_html_text}</div>'

    alt.attach(MIMEText(html_body, "html", "utf-8"))
    msg.attach(alt)

    if has_img:
        image_part = MIMEImage(img_bytes, _subtype="png")
        image_part.add_header("Content-ID", "<table_snap>")
        image_part.add_header("Content-Disposition", "inline", filename="fleet_table_snapshot.png")
        msg.attach(image_part)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=25) as server:
            server.login(sender, app_pw)
            server.send_message(msg)
        return True, f"Sent via Gmail ({sender}) to {', '.join(recipients)}"
    except Exception as exc:
        return False, f"Gmail send failed: {exc}"




def get_elevenlabs_config() -> Tuple[str, str, str]:
    api_key = ""
    voice_id = ""
    model_id = "eleven_multilingual_v2"
    try:
        el = st.secrets.get("elevenlabs", {})
        api_key = str(el.get("api_key") or "").strip()
        voice_id = str(el.get("voice_id") or "").strip()
        model_id = str(el.get("model_id") or model_id).strip()
    except Exception:
        pass
    if not api_key:
        api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not voice_id:
        voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "").strip()
    return api_key, voice_id, model_id


def generate_elevenlabs_audio_b64(text: str) -> Tuple[str, str]:
    api_key, voice_id, model_id = get_elevenlabs_config()
    if not api_key or not voice_id:
        return "", "fallback"
    txt = str(text or "").strip()
    if not txt:
        return "", "fallback"
    try:
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        headers = {
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        payload = {
            "text": txt[:2500],
            "model_id": model_id,
            "voice_settings": {
                "stability": 0.45,
                "similarity_boost": 0.80,
                "style": 0.25,
                "use_speaker_boost": True,
            },
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=30)
        if resp.status_code == 200 and resp.content:
            return base64.b64encode(resp.content).decode("ascii"), "elevenlabs"
        return "", f"error:{resp.status_code}"
    except Exception as exc:
        return "", f"error:{exc}"


def classify_one_word_reason(remark: str) -> str:
    txt = str(remark or "").strip().lower()
    if not txt or txt in BLANK_MARKERS or txt in {"delayed", "delay", "late"}:
        return "Unspecified"
    for label, keywords in AI_REASON_RULES:
        for kw in keywords:
            if kw in txt:
                return label
    return "Other"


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


def _compact_header(s: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(s if s is not None else "").lower())


def find_km_candidates(keys: List[str]) -> List[str]:
    hard_skip = (
        "rate", "cost", "charge", "price", "amount", "rs", "inr",
        "per km", "perkm", "remark", "reason", "status", "cpk", "freight",
    )
    candidates: List[str] = []
    seen = set()

    def add_cand(k: str) -> None:
        if k not in seen:
            seen.add(k)
            candidates.append(k)

    norm_keys = [(k, norm_amp(k), _compact_header(k)) for k in keys]

    # Priority 1: Exact "KM" / "KMs" / "K.M." / "KM_2" etc.
    for orig, nk, ck in norm_keys:
        if any(sw in nk or sw in ck for sw in hard_skip):
            continue
        if ck in ("km", "kms") or re.fullmatch(r"kms?_?\d*", ck):
            add_cand(orig)

    # Priority 2: Exact alias matches
    for a in KM_ALIASES:
        ca = _compact_header(a)
        for orig, nk, ck in norm_keys:
            if any(sw in nk or sw in ck for sw in hard_skip):
                continue
            if nk == a or ck == ca:
                add_cand(orig)

    # Priority 3: Partial / word-boundary matches
    for a in KM_ALIASES:
        pat = re.compile(r"\b" + re.escape(a) + r"\b") if len(a) <= 4 else None
        for orig, nk, ck in norm_keys:
            if any(sw in nk or sw in ck for sw in hard_skip):
                continue
            matched = bool(pat.search(nk)) if pat else (a in nk)
            if matched or ("km" in ck and len(ck) <= 22) or ("dist" in ck and len(ck) <= 22):
                add_cand(orig)

    return candidates


def find_km_key(keys: List[str]) -> Optional[str]:
    cands = find_km_candidates(keys)
    return cands[0] if cands else None


def parse_km_float(raw_val: object) -> float:
    if raw_val is None:
        return 0.0
    if isinstance(raw_val, (int, float)):
        return round(float(raw_val), 2) if float(raw_val) > 0 else 0.0
    s = str(raw_val).strip().lower()
    if not s or s in BLANK_MARKERS:
        return 0.0
    s_clean = s.replace(",", "").replace(" ", "")
    m = re.search(r"-?\d+(?:\.\d+)?", s_clean)
    if not m:
        return 0.0
    try:
        val = float(m.group(0))
    except ValueError:
        return 0.0
    return round(val, 2) if val > 0 else 0.0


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


def parse_late_hours_float(raw_val: str) -> float:
    s = str(raw_val if raw_val is not None else "").strip().lower()
    if not s or s in BLANK_MARKERS:
        return 0.0
    if re.match(r"^(?:1899-12-30|1900-01-00)\s+00:00(?::00)?$", s):
        return 0.0
    if s in {"on time", "ontime", "on-time", "no delay", "no", "ok", "nil", "zero"}:
        return 0.0
    if s.startswith("-") and re.search(r"\d", s):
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
    if nums:
        return round(float(nums[0]), 2)
    return 0.0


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
        d, mon_s, y = int(m.group(1)), m.group(2).lower(), int(m.group(3))
        if y < 100:
            y += 2000
        mo = MONTH_MAP.get(mon_s, 0)
        if mo and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+(\d{1,2})[,\s]+(\d{2,4})\b", s, re.I)
    if m:
        mon_s, d, y = m.group(1).lower(), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        mo = MONTH_MAP.get(mon_s, 0)
        if mo and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    return ""


def is_final_touch_reported(raw_val: str) -> bool:
    s = normalize_ft_display(raw_val)
    low = s.lower()
    if low in NOT_REPORTED_MARKERS:
        return False
    if re.match(r"^(?:1899-12-30|1900-01-00)\s+00:00(?::00)?$", low):
        return False
    if re.fullmatch(r"0{1,2}:0{2}(?::0{2})?", low):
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
    import pandas as pd

    sheets = pd.read_excel(io.BytesIO(data), sheet_name=None, dtype=str)
    out: List[Dict[str, str]] = []
    for df in sheets.values():
        df = df.fillna("")
        for rec in df.to_dict(orient="records"):
            out.append({str(k): str(v).strip() for k, v in rec.items()})
    return out


def parse_file_bytes(data: bytes, filename: str, km_override: str = "") -> Tuple[List[Dict[str, object]], Optional[str], Dict[str, object]]:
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

    cleaned, meta = clean_rows(raw_dicts, km_override=km_override)
    if cleaned and (low.endswith(".xlsx") or low.endswith(".xlsm")):
        total_km_check = sum(float(r.get("km", 0) or 0) for r in cleaned)
        if total_km_check <= 0:
            try:
                fb_dicts = parse_pandas_fallback(data, filename)
                fb_cleaned, fb_meta = clean_rows(fb_dicts, km_override=km_override)
                if fb_cleaned and sum(float(r.get("km", 0) or 0) for r in fb_cleaned) > 0:
                    cleaned, meta = fb_cleaned, fb_meta
            except Exception:
                pass
    if not cleaned:
        skipped = int(meta.get("skipped_transit", "0") or 0)
        if skipped > 0:
            return [], f"{filename}: sabhi {skipped} rows In-Transit hain (exclude ki gayi).", meta
        return [], f"{filename} mein valid closed trip rows nahi mile.", meta
    return cleaned, None, meta


def clean_rows(raw: List[Dict[str, str]], km_override: str = "") -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    out: List[Dict[str, object]] = []
    skipped_transit = 0
    meta: Dict[str, object] = {"branch": "", "final_touch": "", "late_hrs": "", "km": "", "skipped_transit": "0", "all_cols": []}
    all_keys_ordered: List[str] = []
    seen_all_keys = set()
    for row_item in raw[:50]:
        for rk in row_item.keys():
            if rk not in seen_all_keys:
                seen_all_keys.add(rk)
                all_keys_ordered.append(rk)

    km_candidates = find_km_candidates(all_keys_ordered)
    if km_override and km_override in all_keys_ordered:
        best_km_key = km_override
    else:
        best_km_key = km_candidates[0] if km_candidates else ""
        if km_candidates and raw:
            best_count = -1
            for ck in km_candidates:
                nz = sum(1 for r_item in raw if parse_km_float(r_item.get(ck, "")) > 0)
                if nz > best_count:
                    best_count = nz
                    best_km_key = ck

    if raw:
        sample_keys = all_keys_ordered or list(raw[0].keys())
        meta["branch"] = find_ctrl_branch_key(sample_keys) or ""
        meta["final_touch"] = find_final_touch_key(sample_keys) or ""
        meta["late_hrs"] = find_late_hrs_key(sample_keys) or ""
        meta["km"] = best_km_key
        meta["all_cols"] = sample_keys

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

        arrival_date = extract_iso_date(final_touching)
        planned = parse_time(get_val(x, "planned"))
        actual = parse_time(get_val(x, "actual"))
        reason = get_val(x, "reason")

        late_key = find_late_hrs_key(keys)
        delay_min_num = parse_positive_num(get_val(x, "delay_min"))
        if late_key is not None:
            raw_late = str(x.get(late_key) or "").strip()
            late_hrs_float = parse_late_hours_float(raw_late)
            is_delayed = late_hrs_float > 0
            late_hrs_display = raw_late if is_delayed else ""
            delay = round(late_hrs_float * 60) if is_delayed else 0
        else:
            delay = delay_minutes(planned, actual)
            if delay is None and delay_min_num is not None:
                delay = round(delay_min_num)
            is_delayed = check_fallback_delayed(delay, status, reason)
            late_hrs_float = round((delay or 0) / 60.0, 2) if is_delayed else 0.0
            late_hrs_display = f"{delay} min" if (is_delayed and delay) else ""

        ctrl_key = find_ctrl_branch_key(keys)
        if ctrl_key is not None:
            raw_ctrl = x.get(ctrl_key)
            branch = (str(raw_ctrl).strip() if raw_ctrl is not None else "") or "Unassigned"
        else:
            branch = get_val(x, "branch") or from_val or "Unknown"

        km_val = 0.0
        if best_km_key and best_km_key in x:
            km_val = parse_km_float(x.get(best_km_key, ""))
        if km_val <= 0:
            for cand_k in find_km_candidates(keys):
                v_try = parse_km_float(x.get(cand_k, ""))
                if v_try > 0:
                    km_val = v_try
                    break

        foreman = get_val(x, "foreman") or "Unassigned"
        delay_label = reason or late_hrs_display or ("Delayed" if is_delayed else "")
        delay_band = get_delay_band(late_hrs_float) if is_delayed else "On-Time"
        ai_reason = classify_one_word_reason(delay_label) if is_delayed else "On-Time"

        out.append({
            "tripId": trip_id,
            "client": client,
            "branch": branch,
            "foreman": foreman,
            "route": route_val,
            "vehicle": vehicle,
            "status": status,
            "finalTouching": final_touching,
            "arrivalDate": arrival_date,
            "lateHrs": late_hrs_display,
            "lateHrsFloat": late_hrs_float,
            "delayBand": delay_band,
            "reason": delay_label,
            "aiReason": ai_reason,
            "delay": delay,
            "km": km_val,
            "isClosed": True,
            "isDelayed": is_delayed,
        })

    meta["skipped_transit"] = str(skipped_transit)
    return out, meta


def key_of(r: Dict[str, object]) -> str:
    tid = str(r.get("tripId", "")).strip()
    if tid:
        return f"ID:{tid}"
    return (
        f"ROW:{r.get('client','')}|{r.get('branch','')}|{r.get('route','')}"
        f"|{r.get('vehicle','')}|{r.get('foreman','')}|{r.get('finalTouching','')}|{r.get('lateHrs','')}|{r.get('km',0)}"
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
        serializable = {k: v for k, v in state.items() if not k.startswith("_")}
        with open(SHARED_BACKUP_PATH, "w", encoding="utf-8") as f:
            json.dump(serializable, f, ensure_ascii=False)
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
            raw_bytes = f.read()
        rows, err, meta = parse_file_bytes(raw_bytes, os.path.basename(repo_file))
        state.update({"schema_version": SCHEMA_VERSION, "source": "repo" if rows else "none", "filename": os.path.basename(repo_file), "rows": rows, "error": err or "", "meta": meta})
    except OSError as exc:
        state.update({"schema_version": SCHEMA_VERSION, "source": "none", "filename": os.path.basename(repo_file), "rows": [], "error": str(exc), "meta": {}})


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


def render_file_controls() -> None:
    st.caption("Closed trips only (In-Transit excluded). Delay = Late Hrs | Branch = Controlling Staff Name | KM Target = 14,000.")
    if has_data and col_meta:
        st.caption(
            f"Matched → Branch: `{col_meta.get('branch') or 'Fallback'}` | "
            f"Closed: `{col_meta.get('final_touch') or 'Fallback'}` | "
            f"Delay: `{col_meta.get('late_hrs') or 'Fallback'}` | "
            f"KM: `{col_meta.get('km') or 'Not Found'}`"
        )
    uploaded_files = st.file_uploader(
        "Upload Excel / CSV file",
        type=["xlsx", "xls", "csv"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state.get('uploader_nonce', 0)}",
    )
    if uploaded_files:
        merged_new = [r for r in shared_state.get("rows", []) if r.get("isClosed")]
        file_names, errors = [], []
        last_meta: Dict[str, object] = {}
        total_skipped = 0
        raw_blobs: List[Tuple[str, bytes]] = list(shared_state.get("_raw_files") or [])
        for uf in uploaded_files:
            fbytes = uf.getvalue()
            parsed, err, meta = parse_file_bytes(fbytes, uf.name)
            total_skipped += int(meta.get("skipped_transit", "0") or 0)
            if parsed:
                merged_new = merge_rows(merged_new, parsed)
                file_names.append(uf.name)
                raw_blobs.append((uf.name, fbytes))
                last_meta = dict(meta)
            if err:
                errors.append(err)
        if file_names:
            last_meta["skipped_transit"] = str(total_skipped)
            with STATE_LOCK:
                shared_state.update({
                    "schema_version": SCHEMA_VERSION,
                    "source": "upload",
                    "filename": ", ".join(file_names),
                    "rows": merged_new,
                    "error": " | ".join(errors),
                    "meta": last_meta,
                    "_raw_files": raw_blobs[-5:],
                })
                save_backup(shared_state)
            st.session_state["uploader_nonce"] = st.session_state.get("uploader_nonce", 0) + 1
            st.session_state["show_file_panel"] = False
            safe_rerun()
        elif errors:
            st.error(" | ".join(errors))

    all_cols = list(col_meta.get("all_cols") or [])
    raw_blobs_saved = list(shared_state.get("_raw_files") or [])
    if has_data and all_cols:
        cur_km_col = str(col_meta.get("km") or "")
        km_opts = ["(Auto Detect)"] + all_cols
        default_idx = km_opts.index(cur_km_col) if cur_km_col in km_opts else 0
        chosen_km = st.selectbox("KM Column (agar auto-match na ho toh select karein)", km_opts, index=default_idx, key="sel_km_col")
        if chosen_km != "(Auto Detect)" and chosen_km != cur_km_col:
            re_rows: List[Dict[str, object]] = []
            re_meta: Dict[str, object] = dict(col_meta)
            if raw_blobs_saved:
                for bname, bbytes in raw_blobs_saved:
                    p_rows, _, p_meta = parse_file_bytes(bbytes, bname, km_override=chosen_km)
                    if p_rows:
                        re_rows = merge_rows(re_rows, p_rows)
                        re_meta = dict(p_meta)
            elif repo_candidate and os.path.isfile(repo_candidate):
                with open(repo_candidate, "rb") as rf:
                    re_rows, _, re_meta = parse_file_bytes(rf.read(), os.path.basename(repo_candidate), km_override=chosen_km)
            if re_rows:
                with STATE_LOCK:
                    shared_state.update({"rows": re_rows, "meta": re_meta})
                    save_backup(shared_state)
                safe_rerun()

    gmail_sender, gmail_pw, gmail_default_to = get_gmail_config()
    with st.expander("✉️ Direct Gmail Send (with Table Screenshot)", expanded=False):
        st.caption(f"Sender: `{gmail_sender}` | Status: `{'Ready (App Password set)' if gmail_pw else 'App Password needed in Secrets'}`")
        mail_to = st.text_input("To Email(s)", value=st.session_state.get("mail_to", gmail_default_to), placeholder="branch@company.com", key="mail_to_inp")
        mail_subj = st.text_input("Subject", value=st.session_state.get("mail_subj", "Fleet Dashboard Report"), key="mail_subj_inp")
        mail_body = st.text_area("Message / Summary", value=st.session_state.get("mail_body", ""), height=100, key="mail_body_inp")
        mail_snap_b64 = st.text_area("Table Screenshot (auto-captured PNG base64 or paste)", value=st.session_state.get("mail_snap", ""), height=60, key="mail_snap_inp")
        if st.button("📨 Send Gmail Now", key="btn_send_gmail_smtp"):
            ok, info = send_gmail_with_screenshot(mail_to, mail_subj, mail_body, mail_snap_b64)
            if ok:
                st.success(info)
            else:
                st.error(info)

    c1, c2 = st.columns(2)
    with c1:
        if st.button("🗑 Remove File", key="btn_clear_shared"):
            with STATE_LOCK:
                shared_state.update({"schema_version": SCHEMA_VERSION, "source": "cleared", "filename": "", "rows": [], "error": "", "meta": {}, "_raw_files": []})
                save_backup(shared_state)
            st.session_state["uploader_nonce"] = st.session_state.get("uploader_nonce", 0) + 1
            safe_rerun()
    with c2:
        if repo_candidate and st.button("🔄 Load Repo", key="btn_load_repo"):
            with STATE_LOCK:
                load_repo_into_state(shared_state)
                save_backup(shared_state)
            safe_rerun()


# Single compact icon button for Upload File & Remove File
if hasattr(st, "popover"):
    with st.popover("📤", help="Upload File / Remove File"):
        render_file_controls()
else:
    if st.button("📤", key="btn_toggle_file_panel", help="Upload File / Remove File"):
        st.session_state["show_file_panel"] = not st.session_state.get("show_file_panel", False)
    if st.session_state.get("show_file_panel", not has_data):
        render_file_controls()

# ---------- Build Status Text ----------
src = shared_state.get("source")
fname = shared_state.get("filename", "")
err_msg = shared_state.get("error", "")

if rows_to_render:
    status_text = (
        f"{len(rows_to_render)} closed trips loaded (auto-synced from repo: {fname})"
        if src == "repo"
        else f"{len(rows_to_render)} closed trips loaded (synced across laptop & mobile)"
    )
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
MAIL_SVG_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="2" y="4" width="20" height="16" rx="2"></rect>'
    '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"></path>'
    '</svg>'
)
mail_icon_json = json.dumps(MAIL_SVG_ICON, ensure_ascii=False).replace("</", "<\\/")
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
<style>
:root{
  --nav:rgba(13,22,43,0.84);
  --blue:#2563eb;
  --cyan:#06b6d4;
  --ink:#17233b;
  --muted:#5c6c84;
  --line:rgba(255,255,255,0.72);
  --glass:rgba(255,255,255,0.68);
  --shadow:0 8px 22px -12px rgba(23,35,59,0.16), inset 0 1px 0 rgba(255,255,255,0.92);
  --red:#c43e35;
  --green:#0f7651;
  --amber:#b45309;
  --purple:#6d28d9;
  --slow-ease:cubic-bezier(0.22, 1, 0.36, 1);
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
  background-size:135% 135%;
  animation:auroraDrift 22s ease-in-out infinite alternate;
}
@keyframes auroraDrift{
  0%{background-position:0% 0%}
  100%{background-position:100% 100%}
}
.layout{display:flex;min-height:100vh;width:100%}

.sidebar{
  width:228px;background:var(--nav);
  backdrop-filter:blur(22px) saturate(160%);-webkit-backdrop-filter:blur(22px) saturate(160%);
  border-right:1px solid rgba(255,255,255,0.14);box-shadow:8px 0 32px rgba(10,18,36,0.22);
  color:#fff;padding:20px 14px;flex-shrink:0;position:sticky;top:0;height:100vh;overflow-y:auto;z-index:20;
}
.brand{font-size:19px;font-weight:800;margin:2px 8px 20px;letter-spacing:0.3px;white-space:nowrap}
.nav-list{display:flex;flex-direction:column;gap:4px}

/* ---------- Slow-Motion Navigation Animations ---------- */
.navitem{
  position:relative;overflow:hidden;display:flex;align-items:center;gap:9px;
  padding:10px 12px;border-radius:11px;color:#cbd5e1;font-size:12.5px;font-weight:600;
  cursor:pointer;touch-action:manipulation;border:1px solid transparent;
  transition:transform 0.65s var(--slow-ease), background 0.65s var(--slow-ease), color 0.55s ease, box-shadow 0.65s var(--slow-ease), border-color 0.55s ease;
  user-select:none;
}
.navitem::after{
  content:'';position:absolute;top:0;left:-120%;width:90%;height:100%;
  background:linear-gradient(100deg, transparent, rgba(255,255,255,0.26), transparent);
  transform:skewX(-18deg);pointer-events:none;transition:left 0.9s var(--slow-ease);
}
.navitem:hover::after,
.navitem.nav-pulse::after{left:140%}
.navitem .ico{
  display:inline-flex;align-items:center;justify-content:center;width:18px;font-size:13px;flex-shrink:0;
  transition:transform 0.65s var(--slow-ease);
}
.navitem:hover{background:rgba(255,255,255,0.1);color:#fff;transform:translateX(6px)}
.navitem:hover .ico{transform:scale(1.16)}
.navitem.active{
  background:linear-gradient(135deg, rgba(37,99,235,0.88), rgba(6,182,212,0.72));
  border-color:rgba(255,255,255,0.34);color:#fff;transform:translateX(7px);
  box-shadow:0 10px 24px -8px rgba(37,99,235,0.7);
}
.navitem:active{transform:translateX(4px) scale(0.97)}

@keyframes slowPanelReveal{
  0%{opacity:0;transform:translateY(22px) scale(0.985);filter:blur(3px)}
  100%{opacity:1;transform:translateY(0) scale(1);filter:blur(0)}
}
@keyframes slowCardFloat{
  0%{opacity:0;transform:translateY(16px) scale(0.99)}
  100%{opacity:1;transform:translateY(0) scale(1)}
}
@keyframes slowDrawerOpen{
  0%{opacity:0;transform:translateY(-8px) scale(0.99)}
  100%{opacity:1;transform:translateY(0) scale(1)}
}
.page-animate{animation:slowPanelReveal 0.8s var(--slow-ease) both}
.page-animate .card{animation:slowCardFloat 0.85s var(--slow-ease) both}
.page-animate .card:nth-child(2){animation-delay:0.1s}
.page-animate .card:nth-child(3){animation-delay:0.18s}
.page-animate .grid2:nth-of-type(2) .card{animation-delay:0.14s}
.page-animate .grid2:nth-of-type(3) .card{animation-delay:0.22s}

.main{flex:1;min-width:0;padding:18px 22px 28px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.top-left{min-width:0;flex:1 1 220px}
h1{font-size:21px;margin:0;letter-spacing:-0.3px;transition:opacity 0.5s ease}
.status-msg{font-size:11px;color:var(--green);font-weight:600;margin-top:3px}
.status-msg.err{color:var(--red)}

/* ---------- Per-Box WhatsApp Icon-Only Button ---------- */
.wa-mini{
  display:inline-flex;align-items:center;justify-content:center;
  width:24px;height:24px;padding:0;border-radius:7px;cursor:pointer;
  border:1px solid rgba(22,163,74,0.35);background:rgba(220,252,231,0.95);
  color:#16a34a;flex-shrink:0;
  transition:transform 0.45s var(--slow-ease), background 0.45s ease, color 0.45s ease, box-shadow 0.45s ease;
}
.wa-mini svg{width:13.5px;height:13.5px;display:block}
.wa-mini:hover{background:#16a34a;color:#ffffff;border-color:#16a34a;transform:translateY(-2px) scale(1.06);box-shadow:0 6px 14px -6px rgba(22,163,74,0.65)}
.wa-mini:active{transform:scale(0.94)}

/* ---------- Per-Box Mail Icon-Only Button ---------- */
.mail-mini{
  display:inline-flex;align-items:center;justify-content:center;
  width:24px;height:24px;padding:0;border-radius:7px;cursor:pointer;
  border:1px solid rgba(37,99,235,0.35);background:rgba(219,234,254,0.95);
  color:#2563eb;flex-shrink:0;
  transition:transform 0.45s var(--slow-ease), background 0.45s ease, color 0.45s ease, box-shadow 0.45s ease;
}
.mail-mini svg{width:13.5px;height:13.5px;display:block}
.mail-mini:hover{background:#2563eb;color:#ffffff;border-color:#2563eb;transform:translateY(-2px) scale(1.06);box-shadow:0 6px 14px -6px rgba(37,99,235,0.65)}
.mail-mini:active{transform:scale(0.94)}

/* ---------- Route Performance Client & Branch Dropdown Filter Bar ---------- */
.route-filter-bar{
  display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end;margin-bottom:10px;
  background:rgba(241,245,249,0.75);border:1px solid rgba(203,213,225,0.75);
  border-radius:10px;padding:9px 11px;
}
.rf-group{display:flex;flex-direction:column;gap:4px;min-width:190px;flex:1 1 200px}
.rf-select{
  border:1px solid rgba(203,213,225,0.95);background:#ffffff;
  border-radius:8px;padding:6px 10px;font-family:inherit;font-size:11.5px;font-weight:600;
  color:var(--ink);outline:none;cursor:pointer;
  transition:border-color 0.35s ease, box-shadow 0.35s ease;
}
.rf-select:focus{border-color:rgba(37,99,235,0.65);box-shadow:0 0 0 2px rgba(37,99,235,0.14)}

/* ---------- Dashboard Strong Escalation Alert Box ---------- */
.alert-escalation{
  background:linear-gradient(135deg, rgba(254,226,226,0.92), rgba(255,247,237,0.94));
  border:1.5px solid rgba(220,38,38,0.42);border-left:5px solid #dc2626;
  border-radius:14px;padding:12px 15px;margin-bottom:13px;
  box-shadow:0 10px 24px -14px rgba(220,38,38,0.28);
}
.alert-esc-head{
  display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px;
}
.alert-esc-title{
  display:flex;align-items:center;gap:8px;font-size:13px;font-weight:800;color:#991b1b;
}
.alert-esc-badge{
  background:#dc2626;color:#fff;font-size:10px;font-weight:800;padding:2px 8px;border-radius:999px;
}
.alert-esc-controls{display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.alert-esc-select{
  border:1px solid rgba(220,38,38,0.38);background:#fff;border-radius:8px;
  padding:4.5px 9px;font-family:inherit;font-size:11px;font-weight:700;color:#7f1d1d;outline:none;cursor:pointer;
}
.alert-esc-points{
  margin:0;padding-left:18px;font-size:11.5px;line-height:1.58;color:#7f1d1d;font-weight:600;
}
.alert-esc-points li{margin-bottom:2px}
.alert-esc-meta{
  margin-top:7px;padding-top:6px;border-top:1px dashed rgba(220,38,38,0.28);
  font-size:10.5px;font-weight:700;color:#991b1b;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;
}

.box-search-wrap{position:relative;display:flex;align-items:center;margin-bottom:8px}
.box-search-ico{position:absolute;left:9px;width:12px;height:12px;color:#64748b;pointer-events:none}
.box-search{
  width:100%;border:1px solid rgba(203,213,225,0.85);background:rgba(255,255,255,0.88);
  border-radius:8px;padding:5.5px 10px 5.5px 27px;font-family:inherit;font-size:11px;
  color:var(--ink);outline:none;transition:border-color 0.45s ease, box-shadow 0.45s ease, background 0.45s ease;
}
.box-search:focus{border-color:rgba(37,99,235,0.55);box-shadow:0 0 0 2px rgba(37,99,235,0.12);background:#fff}
.box-search::placeholder{color:#8a99ad}

.date-filter-bar{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end;margin-bottom:12px}
.df-group{display:flex;flex-direction:column;gap:4px;min-width:150px}
.df-label{font-size:10px;font-weight:800;color:#475569;text-transform:uppercase;letter-spacing:0.35px}
.df-input{
  border:1px solid rgba(203,213,225,0.9);background:rgba(255,255,255,0.92);
  border-radius:8px;padding:6px 9px;font-family:inherit;font-size:11.5px;color:var(--ink);outline:none;
}
.df-input:focus{border-color:rgba(37,99,235,0.6);box-shadow:0 0 0 2px rgba(37,99,235,0.12)}
.df-reset{
  border:1px solid rgba(203,213,225,0.85);background:#fff;color:#334155;
  border-radius:8px;padding:6.5px 12px;font-family:inherit;font-size:11px;font-weight:700;cursor:pointer;
  transition:background 0.4s ease, transform 0.45s var(--slow-ease);
}
.df-reset:hover{background:#f1f5f9;transform:translateY(-1px)}

.card{
  background:var(--glass);backdrop-filter:blur(16px) saturate(160%);
  -webkit-backdrop-filter:blur(16px) saturate(160%);
  border:1px solid var(--line);box-shadow:var(--shadow);border-radius:14px;
  padding:13px 15px;min-width:0;
  transition:transform 0.6s var(--slow-ease), box-shadow 0.6s var(--slow-ease), border-color 0.55s ease;
}
.card:hover{box-shadow:0 14px 30px -16px rgba(23,35,59,0.22), inset 0 1px 0 rgba(255,255,255,0.96)}
.section-gap{margin-bottom:13px}

.status-outer{margin-bottom:13px;padding:11px 13px}
.status-top-bar{display:flex;justify-content:flex-end;margin-bottom:7px}
.summary-row{display:grid;grid-template-columns:1fr 1fr 2.2fr;gap:10px;align-items:stretch}

.status-box{
  width:100%;text-align:left;font-family:inherit;cursor:pointer;
  background:rgba(255,255,255,0.78);border:1.5px solid rgba(203,213,225,0.65);
  border-radius:11px;padding:9px 12px;display:flex;flex-direction:column;gap:3px;
  transition:transform 0.55s var(--slow-ease), box-shadow 0.55s var(--slow-ease), background 0.5s ease, border-color 0.5s ease;
}
.status-box:hover{transform:translateY(-3px);background:rgba(255,255,255,0.96);box-shadow:0 10px 20px -14px rgba(15,23,42,0.3)}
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
.s-foot{
  display:flex;justify-content:space-between;align-items:center;font-size:9.5px;
  font-weight:700;color:var(--muted);padding-top:4px;border-top:1px solid rgba(148,163,184,0.22);
}
.s-toggle{padding:1px 7px;border-radius:999px;background:rgba(15,23,42,0.06);color:#334155;font-size:9.5px;font-weight:800}
.status-box.open .s-toggle{background:rgba(37,99,235,0.14);color:var(--blue)}

.band-box{
  background:rgba(255,255,255,0.78);border:1.5px solid rgba(203,213,225,0.65);
  border-left:4px solid var(--amber);border-radius:11px;padding:9px 11px;
  display:flex;flex-direction:column;justify-content:center;gap:6px;
}
.band-pills{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}
.band-btn{
  border:1px solid rgba(203,213,225,0.75);background:#fff;border-radius:8px;
  padding:8px 4px;cursor:pointer;text-align:center;font-family:inherit;
  transition:transform 0.5s var(--slow-ease), border-color 0.45s ease, background 0.45s ease, box-shadow 0.5s ease;
}
.band-btn:hover{border-color:rgba(196,62,53,0.5);background:rgba(254,242,242,0.7);transform:translateY(-2px)}
.band-btn.open{border-color:var(--red);background:rgba(254,226,226,0.9);box-shadow:0 4px 10px -6px rgba(196,62,53,0.45)}
.band-lbl{font-size:9.5px;font-weight:700;color:#475569;display:block;white-space:nowrap}
.band-num{font-size:15px;font-weight:800;color:var(--red);line-height:1.2}
.band-sub{font-size:9px;font-weight:700;color:#64748b}

/* ---------- KM Target Summary KPI Strip ---------- */
.km-kpi-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-bottom:13px}
.km-kpi{
  background:rgba(255,255,255,0.82);border:1.5px solid rgba(203,213,225,0.72);
  border-radius:12px;padding:10px 13px;display:flex;flex-direction:column;gap:3px;
  transition:transform 0.55s var(--slow-ease), box-shadow 0.55s var(--slow-ease), background 0.5s ease;
}
.km-kpi:hover{transform:translateY(-3px);background:#fff;box-shadow:0 10px 20px -14px rgba(15,23,42,0.28)}
.km-kpi.k-blue{border-left:4px solid #2563eb}
.km-kpi.k-purple{border-left:4px solid #7c3aed}
.km-kpi.k-green{border-left:4px solid #159a68}
.km-kpi.k-amber{border-left:4px solid #d97706}
.km-kpi.k-cyan{border-left:4px solid #0891b2}
.km-lbl{font-size:10.5px;font-weight:800;color:#475569}
.km-val{font-size:19px;font-weight:800;line-height:1.15;font-variant-numeric:tabular-nums;color:var(--ink)}
.km-kpi.k-blue .km-val{color:#1d4ed8}
.km-kpi.k-purple .km-val{color:#6d28d9}
.km-kpi.k-green .km-val{color:#0f7651}
.km-kpi.k-amber .km-val{color:#b45309}
.km-kpi.k-cyan .km-val{color:#0e7490}
.km-sub{font-size:9.5px;font-weight:700;color:#64748b}

.action-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:12px}
.action-kpi{
  text-align:left;font-family:inherit;cursor:pointer;
  background:rgba(255,255,255,0.82);border:1.5px solid rgba(203,213,225,0.72);
  border-radius:12px;padding:10px 13px;display:flex;flex-direction:column;gap:3px;
  transition:transform 0.55s var(--slow-ease), box-shadow 0.55s var(--slow-ease), background 0.5s ease;
}
.action-kpi:hover{transform:translateY(-3px);background:#fff}
.action-kpi.ak-remove{border-left:4px solid #dc2626}
.action-kpi.ak-warn{border-left:4px solid #d97706}
.action-kpi.ak-watch{border-left:4px solid #2563eb}
.action-kpi.ak-good{border-left:4px solid #159a68}
.action-kpi.active.ak-remove{background:rgba(254,226,226,0.9);border-color:#dc2626}
.action-kpi.active.ak-warn{background:rgba(254,243,199,0.95);border-color:#d97706}
.action-kpi.active.ak-watch{background:rgba(219,234,254,0.92);border-color:#2563eb}
.action-kpi.active.ak-good{background:rgba(220,252,231,0.92);border-color:#159a68}
.ak-title{font-size:11px;font-weight:800;color:#334155}
.ak-num{font-size:22px;font-weight:800;line-height:1.1;font-variant-numeric:tabular-nums}
.ak-remove .ak-num{color:#dc2626}
.ak-warn .ak-num{color:#b45309}
.ak-watch .ak-num{color:#1d4ed8}
.ak-good .ak-num{color:#0f7651}
.ak-sub{font-size:9.5px;font-weight:700;color:#64748b}

.policy-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:13px}
.policy-list{margin:6px 0 0;padding-left:18px;font-size:11.5px;line-height:1.6;color:#1e293b}
.policy-list li{margin-bottom:4px}

.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:13px;margin-bottom:13px}

.ai-banner{
  display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;
  background:linear-gradient(135deg, rgba(124,58,237,0.12), rgba(37,99,235,0.1));
  border:1.5px solid rgba(124,58,237,0.28);border-radius:14px;padding:12px 15px;margin-bottom:13px;
}
.ai-badge{
  display:inline-flex;align-items:center;gap:5px;background:linear-gradient(135deg,#7c3aed,#2563eb);
  color:#fff;font-size:10.5px;font-weight:800;padding:3px 9px;border-radius:999px;
}
.ai-stats{display:flex;gap:12px;flex-wrap:wrap;align-items:center;font-size:11.5px;font-weight:700;color:#1e293b}

.chart-canvas-wrap{
  position:relative;height:255px;width:100%;
  background:rgba(255,255,255,0.72);border:1px solid rgba(203,213,225,0.5);
  border-radius:10px;padding:8px;
}
.chart-footer{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:9px;flex-wrap:wrap}
.raw-toggle-btn{
  border:1px solid rgba(37,99,235,0.3);background:rgba(239,246,255,0.95);color:var(--blue);
  border-radius:8px;padding:4.5px 10px;font-size:10.5px;font-weight:800;cursor:pointer;font-family:inherit;
  transition:background 0.45s ease, color 0.45s ease, transform 0.45s var(--slow-ease);
}
.raw-toggle-btn:hover{background:#dbeafe;transform:translateY(-1px)}
.raw-toggle-btn.open{background:var(--blue);color:#fff;border-color:var(--blue)}
.chart-raw-drawer{
  margin-top:9px;background:rgba(255,255,255,0.88);border:1px solid rgba(203,213,225,0.7);
  border-radius:10px;padding:8px;animation:slowDrawerOpen 0.65s var(--slow-ease) both;
}

.status-dd{
  background:rgba(255,255,255,0.86);border:1px solid rgba(203,213,225,0.75);
  border-radius:10px;padding:10px 12px;margin-top:9px;
  animation:slowDrawerOpen 0.65s var(--slow-ease) both;
}
.dd-head{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap}
.dd-title{font-size:12px;font-weight:800;color:var(--ink)}
.dd-actions{display:flex;gap:6px;align-items:center}
.dd-close{
  border:1px solid rgba(148,163,184,0.45);background:rgba(241,245,249,0.95);color:#334155;
  border-radius:7px;padding:3px 9px;font-size:10.5px;font-weight:700;cursor:pointer;font-family:inherit;height:24px;
}

.dl-mini{
  border:1px solid rgba(15,118,81,0.3);background:rgba(236,253,245,0.95);color:var(--green);
  border-radius:7px;padding:3px 8px;font-size:10px;font-weight:800;cursor:pointer;
  font-family:inherit;white-space:nowrap;height:24px;display:inline-flex;align-items:center;
  transition:background 0.45s ease, transform 0.45s var(--slow-ease);
}
.dl-mini:hover{background:#d1fae5;transform:translateY(-1px)}

.grid2{display:grid;grid-template-columns:1fr 1fr;gap:13px;margin-bottom:13px}
.section-title{
  font-size:12.5px;font-weight:800;margin:0 0 8px;display:flex;
  justify-content:space-between;align-items:center;gap:8px;color:var(--ink);flex-wrap:wrap;
}
.title-right{display:flex;align-items:center;gap:6px}
.badge-count{font-size:10.5px;font-weight:600;color:var(--muted);white-space:nowrap}

.tablewrap{
  overflow-x:auto;overflow-y:auto;-webkit-overflow-scrolling:touch;
  max-height:265px;border-radius:9px;border:1px solid rgba(203,213,225,0.55);background:rgba(255,255,255,0.62);
}
.tablewrap.tall{max-height:520px}

table{width:100%;border-collapse:collapse;font-size:11.5px;white-space:nowrap}
th{
  text-align:left;color:#334155;background:rgba(226,232,240,0.9);
  font-size:10.5px;font-weight:800;position:sticky;top:0;z-index:2;
}
td,th{padding:7px 9px;border-bottom:1px solid rgba(203,213,225,0.5)}
td{color:#1e293b}
tbody tr{transition:background 0.4s ease}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover{background:rgba(37,99,235,0.06)}
tbody tr.row-clickable{cursor:pointer}
tbody tr.row-selected{background:rgba(37,99,235,0.12)!important}

td.col-name, th.col-name{
  white-space:normal;word-break:break-word;overflow-wrap:anywhere;line-height:1.25;min-width:100px;max-width:210px;
}
.num{text-align:center;font-variant-numeric:tabular-nums}
.c-ok{color:var(--green);font-weight:700}
.c-late{color:var(--red);font-weight:700}
.c-blue{color:var(--blue);font-weight:800}
.c-amber{color:var(--amber);font-weight:700}

.pill{display:inline-flex;align-items:center;justify-content:center;padding:2px 7px;border-radius:20px;font-weight:800;font-size:10px;white-space:nowrap}
.ok{background:rgba(21,154,104,0.14);color:var(--green)}
.late{background:rgba(229,72,77,0.14);color:var(--red)}
.amber{background:rgba(217,119,6,0.14);color:var(--amber)}
.blue{background:rgba(37,99,235,0.13);color:var(--blue)}
.purple{background:rgba(124,58,237,0.13);color:var(--purple)}
.empty-cell{text-align:center;color:#64748b;padding:15px 10px;font-size:11.5px}
.dd-note{font-size:10px;color:var(--muted);margin-top:5px;text-align:right}
.hidden{display:none!important}

@media(max-width:1180px){
  .summary-row{grid-template-columns:1fr 1fr}
  .band-box{grid-column:1 / -1}
  .grid2,.policy-grid,.grid3{grid-template-columns:1fr}
  .action-grid{grid-template-columns:repeat(2,1fr)}
  .km-kpi-grid{grid-template-columns:repeat(3,1fr)}
}
.voice-toolbar{
  display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;
  background:rgba(241,245,249,0.85);border:1px solid rgba(203,213,225,0.8);
  border-radius:11px;padding:10px 12px;margin-bottom:12px;
}
.voice-btns{display:flex;flex-wrap:wrap;gap:7px;align-items:center}
.v-btn{
  border:1px solid rgba(37,99,235,0.35);background:#ffffff;color:#1d4ed8;
  border-radius:8px;padding:6px 11px;font-family:inherit;font-size:11.5px;font-weight:700;
  cursor:pointer;transition:transform 0.35s ease, background 0.35s ease;
}
.v-btn:hover{background:#eff6ff;transform:translateY(-1px)}
.v-btn.primary{background:linear-gradient(135deg,#2563eb,#0284c7);color:#fff;border:none}
.v-btn.stop{background:#fee2e2;color:#b91c1c;border-color:rgba(220,38,38,0.35)}
.v-status{font-size:11px;font-weight:700;color:#0f7651}
.brief-script-box{
  width:100%;min-height:130px;border:1px solid rgba(203,213,225,0.9);
  background:rgba(255,255,255,0.92);border-radius:10px;padding:10px 12px;
  font-family:inherit;font-size:12px;line-height:1.55;color:#17233b;resize:vertical;
}
@media(max-width:680px){
  .layout{flex-direction:column}
  .sidebar{
    width:100%;height:auto;position:sticky;top:0;padding:10px 10px 8px;
    border-right:none;border-bottom:1px solid rgba(255,255,255,0.14);overflow:visible;
  }
  .brand{font-size:17px;margin:0 4px 8px}
  .nav-list{flex-direction:row;overflow-x:auto;scrollbar-width:none;gap:6px}
  .nav-list::-webkit-scrollbar{display:none}
  .navitem{flex:0 0 auto;white-space:nowrap;padding:7px 11px;font-size:11.5px;background:rgba(255,255,255,0.06)}
  .navitem:hover,.navitem.active{transform:none}

  .main{padding:12px 9px 24px}
  .top{flex-direction:column;align-items:stretch;gap:8px;margin-bottom:11px}
  h1{font-size:19px}
  .summary-row{grid-template-columns:1fr 1fr;gap:8px}
  .band-box{grid-column:1 / -1}
  .band-pills{grid-template-columns:repeat(3,1fr)}
  .action-grid{grid-template-columns:repeat(2,1fr);gap:8px}
  .km-kpi-grid{grid-template-columns:repeat(2,1fr);gap:8px}
  .card{padding:11px 10px}
  .df-group{flex:1 1 130px}
  .chart-canvas-wrap{height:225px}
  table{font-size:10.5px}
  td,th{padding:6px 5px}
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
    <div class="navitem" data-page="dailybrief"><span class="ico">🎙️</span><span>Daily Brief</span></div>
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
  <section id="dashboard" class="page-animate">
    <!-- STRONG BRANCH ESCALATION ALERT BOX (PROFESSIONAL HINDI) -->
    <div class="alert-escalation" id="escalationAlertCard">
      <div class="alert-esc-head">
        <div class="alert-esc-title">
          <span>🚨 शाखा एस्केलेशन चेतावनी (अत्यावश्यक)</span>
          <span class="alert-esc-badge" id="alertOffenderBadge">0 दोहराव चालक (3+ विलंब)</span>
        </div>
        <div class="alert-esc-controls">
          <select id="alertBranchSelect" class="alert-esc-select" title="शाखा चुनें">
            <option value="">सभी शाखाएं</option>
          </select>
          <button type="button" class="wa-mini" onclick="shareEscalationAlert('wa')" title="व्हाट्सएप पर चेतावनी भेजें">__WA_ICON__</button>
          <button type="button" class="mail-mini" onclick="shareEscalationAlert('mail')" title="ईमेल पर चेतावनी भेजें">__MAIL_ICON__</button>
        </div>
      </div>
      <ul class="alert-esc-points">
        <li><b>3 अनुस्मारकों के बाद भी चालक क्यों नहीं बदला गया?</b> तत्काल स्पष्टीकरण एवं चालक प्रतिस्थापन अपेक्षित है।</li>
        <li><b>प्रदर्शन सुधार हेतु आपकी क्या कार्ययोजना है?</b> शाखा-वार ठोस रिकवरी प्लान साझा करें।</li>
        <li><b>विलंब करने वाले चालकों को ब्लैकलिस्ट क्यों नहीं किया जा रहा है?</b> बार-बार विलंब (3+ ट्रिप्स) वाले चालकों को तुरंत ब्लैकलिस्ट करें।</li>
        <li><b>ग्राहक की ओर से रूट बंद करने का अनुस्मारक प्राप्त हो रहा है</b> — एसएलए उल्लंघन पर रूट समाप्त होने का गंभीर जोखिम है।</li>
        <li><b>प्लेसमेंट से पूर्व वाहन का समुचित निरीक्षण कराएं</b> — ईंधन, टायर, यांत्रिक स्थिति और चालक की तत्परता प्रेषण से पहले सुनिश्चित करें।</li>
      </ul>
      <div class="alert-esc-meta">
        <span id="alertOffenderList">दोहराव विलंब वाहन (3+ विलंब): —</span>
        <span>शाखा चुनें और व्हाट्सएप / ईमेल आइकन से चेतावनी भेजें</span>
      </div>
    </div>

    <div class="card status-outer">
      <div class="status-top-bar">
        <button type="button" class="wa-mini" onclick="shareTopSummaryWhatsApp()" title="Share Summary on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTopSummaryMail()" title="Share via Mail">__MAIL_ICON__</button>
      </div>
      <div class="summary-row">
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
            <button type="button" class="band-btn" data-band="0-1 hrs">
              <span class="band-lbl">0-1 hrs</span><span class="band-num" id="b-0-1">0</span><span class="band-sub" id="bp-0-1">0%</span>
            </button>
            <button type="button" class="band-btn" data-band="1-2 hrs">
              <span class="band-lbl">1-2 hrs</span><span class="band-num" id="b-1-2">0</span><span class="band-sub" id="bp-1-2">0%</span>
            </button>
            <button type="button" class="band-btn" data-band="2-5 hrs">
              <span class="band-lbl">2-5 hrs</span><span class="band-num" id="b-2-5">0</span><span class="band-sub" id="bp-2-5">0%</span>
            </button>
            <button type="button" class="band-btn" data-band="5-10 hrs">
              <span class="band-lbl">5-10 hrs</span><span class="band-num" id="b-5-10">0</span><span class="band-sub" id="bp-5-10">0%</span>
            </button>
            <button type="button" class="band-btn" data-band="10 Above">
              <span class="band-lbl">10 Above</span><span class="band-num" id="b-10p">0</span><span class="band-sub" id="bp-10p">0%</span>
            </button>
          </div>
        </div>
      </div>

      <div class="status-dd hidden" id="statusDrawer">
        <div class="dd-head">
          <span class="dd-title" id="drawerTitle">Details</span>
          <div class="dd-actions">
            <button type="button" class="dl-mini" onclick="downloadCurrentDrawer()">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareDrawerWhatsApp()" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareDrawerMail()" title="Share via Mail">__MAIL_ICON__</button>
            <button type="button" class="dd-close" id="drawerCloseBtn">Hide ▲</button>
          </div>
        </div>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-drawer" data-tbody="drawerBody" placeholder="Search in this table only...">
        </div>
        <div class="tablewrap">
          <table id="drawerTbl">
            <thead>
              <tr>
                <th class="num">#</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th>
                <th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th>
                <th class="col-name">Final Touching</th><th class="num">KM</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="col-name">Remarks</th>
              </tr>
            </thead>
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
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('overallTbl','Overall Performance')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('overallTbl','Overall Performance')" title="Share via Mail">__MAIL_ICON__</button>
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
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('dashClientTbl','Client_Wise_Performance','all')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('dashClientTbl','Client Wise Performance')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('dashClientTbl','Client Wise Performance')" title="Share via Mail">__MAIL_ICON__</button>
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
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('dashBranchTbl','Branch_Wise_Performance','all')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('dashBranchTbl','Branch Wise Performance')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('dashBranchTbl','Branch Wise Performance')" title="Share via Mail">__MAIL_ICON__</button>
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
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('dashForemanTbl','Foreman_Performance','all')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('dashForemanTbl','Foreman Performance')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('dashForemanTbl','Foreman Performance')" title="Share via Mail">__MAIL_ICON__</button>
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
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('topVehicleTbl','Top 5 Delay Vehicle')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('topVehicleTbl','Top 5 Delay Vehicle')" title="Share via Mail">__MAIL_ICON__</button>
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
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('topRouteTbl','Top 3 Delay Route')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('topRouteTbl','Top 3 Delay Route')" title="Share via Mail">__MAIL_ICON__</button>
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

    <!-- DEDICATED CLIENT & BRANCH WISE KM SUMMARY BOX ON DASHBOARD -->
    <div class="card">
      <h3 class="section-title">
        <span>🛣️ KM Summary — Client &amp; Branch Wise (Target: 14,000 km / Vehicle)</span>
        <span class="title-right">
          <span class="badge-count" id="dashKmCBCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('dashKmCBTbl','Client_Branch_Wise_KM','all')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('dashKmCBTbl','Client & Branch Wise KM Summary')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('dashKmCBTbl','Client & Branch Wise KM Summary')" title="Share via Mail">__MAIL_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-dash-km-cb" data-tbody="dashKmCBTable" placeholder="Search client or branch for KM summary...">
      </div>
      <div class="tablewrap">
        <table id="dashKmCBTbl">
          <thead>
            <tr>
              <th class="num">#</th><th class="col-name">Client</th><th class="col-name">Branch</th>
              <th class="num">Vehicles</th><th class="num">Trips</th><th class="num">Target KM</th>
              <th class="num">Covered KM</th><th class="num">Remaining KM</th><th class="num">KM Util %</th>
            </tr>
          </thead>
          <tbody id="dashKmCBTable"></tbody>
        </table>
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
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('clientsTbl','Client_Performance','all')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('clientsTbl','Client Performance')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('clientsTbl','Client Performance')" title="Share via Mail">__MAIL_ICON__</button>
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
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('clientRawTbl','Client Wise Raw Data')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('clientRawTbl','Client Wise Raw Data')" title="Share via Mail">__MAIL_ICON__</button>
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
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('branchesTbl','Branch_Performance','all')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('branchesTbl','Branch Performance')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('branchesTbl','Branch Performance')" title="Share via Mail">__MAIL_ICON__</button>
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
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('branchRawTbl','Branch Wise Raw Data')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('branchRawTbl','Branch Wise Raw Data')" title="Share via Mail">__MAIL_ICON__</button>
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
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('delayCBTbl','Client & Branch Wise Delay Summary')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('delayCBTbl','Client & Branch Wise Delay Summary')" title="Share via Mail">__MAIL_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-delay-cb" data-tbody="delayCBTable" placeholder="Search client or branch (click row to filter raw data below)...">
      </div>
      <div class="tablewrap">
        <table id="delayCBTbl">
          <thead>
            <tr>
              <th class="num">#</th><th class="col-name">Client</th><th class="col-name">Branch</th>
              <th class="num">Total Trips</th><th class="num">On-Time</th><th class="num">Delay Trips</th>
              <th class="num">Delay %</th><th class="num">Avg Late Hrs</th>
            </tr>
          </thead>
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
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('delaysTbl','Delay Report')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('delaysTbl','Delay Report')" title="Share via Mail">__MAIL_ICON__</button>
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

  <!-- ROUTE PERFORMANCE TAB -->
  <section id="routesSection" class="card hidden">
    <h3 class="section-title">
      <span>Route Performance</span>
      <span class="title-right">
        <span class="badge-count" id="routeCount"></span>
        <button type="button" class="dl-mini" onclick="downloadBoxExcel('routesTbl','Route_Performance','route_filtered')">⬇ Excel</button>
        <button type="button" class="wa-mini" onclick="shareRoutePerformance('wa')" title="Share Filtered Route Performance on WhatsApp">__WA_ICON__</button>
        <button type="button" class="mail-mini" onclick="shareRoutePerformance('mail')" title="Send Filtered Route Performance via Mail">__MAIL_ICON__</button>
      </span>
    </h3>
    <div class="route-filter-bar">
      <div class="rf-group">
        <label class="df-label" for="routeClientFilter">Client Filter</label>
        <select id="routeClientFilter" class="rf-select"><option value="">All Clients</option></select>
      </div>
      <div class="rf-group">
        <label class="df-label" for="routeBranchFilter">Branch Filter (Controlling Staff)</label>
        <select id="routeBranchFilter" class="rf-select"><option value="">All Branches</option></select>
      </div>
      <button type="button" id="routeResetFilterBtn" class="df-reset">Reset Filters</button>
    </div>
    <div class="box-search-wrap">
      <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
      <input type="search" class="box-search" id="srch-routes" data-tbody="routesTable" placeholder="Search route only...">
    </div>
    <div class="tablewrap tall">
      <table id="routesTbl">
        <thead><tr><th class="col-name">Route</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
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
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('arrivalSummaryTbl','Arrival Report')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('arrivalSummaryTbl','Arrival Report')" title="Share via Mail">__MAIL_ICON__</button>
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
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('arrivalRawTbl','Arrival Wise Raw Data')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('arrivalRawTbl','Arrival Wise Raw Data')" title="Share via Mail">__MAIL_ICON__</button>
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
  <section id="chartsSection" class="hidden">
    <div class="grid2" id="chartsGrid"></div>
  </section>

  <!-- ACTION PLAN TAB -->
  <section id="actionPlanSection" class="hidden">
    <div class="policy-grid">
      <div class="card">
        <h3 class="section-title">
          <span>🚨 Driver Delay Escalation Policy</span>
          <button type="button" class="wa-mini" onclick="shareListWhatsApp('policyList1','Driver Delay Escalation Policy')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareListMail('policyList1','Driver Delay Escalation Policy')" title="Share via Mail">__MAIL_ICON__</button>
        </h3>
        <ul class="policy-list" id="policyList1">
          <li><b>1st Delay:</b> Immediate verbal counseling &amp; trip root-cause check.</li>
          <li><b>2 Delays (Warning — 2 Times):</b> Formal written warning to driver &amp; foreman. Next trip monitored closely via GPS.</li>
          <li><b>3 or More Delays (Need to Remove):</b> Repeat offender — <b>Need to remove / replace this driver</b> to protect SLA &amp; client score.</li>
        </ul>
      </div>
      <div class="card">
        <h3 class="section-title">
          <span>📈 Performance Increase Kaise Hoga</span>
          <button type="button" class="wa-mini" onclick="shareListWhatsApp('policyList2','Performance Increase Plan')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareListMail('policyList2','Performance Increase Plan')" title="Share via Mail">__MAIL_ICON__</button>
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
      <button type="button" class="action-kpi ak-remove" data-act="remove">
        <span class="ak-title">🚫 Need to Remove (3+ Delays)</span><span class="ak-num" id="actRemoveCnt">0</span><span class="ak-sub">Click to filter &amp; view raw data</span>
      </button>
      <button type="button" class="action-kpi ak-warn" data-act="warn">
        <span class="ak-title">⚠️ Warning — 2 Times (2 Delays)</span><span class="ak-num" id="actWarnCnt">0</span><span class="ak-sub">Click to filter &amp; view raw data</span>
      </button>
      <button type="button" class="action-kpi ak-watch" data-act="watch">
        <span class="ak-title">👀 Watch List (1 Delay)</span><span class="ak-num" id="actWatchCnt">0</span><span class="ak-sub">Click to filter &amp; view raw data</span>
      </button>
      <button type="button" class="action-kpi ak-good" data-act="good">
        <span class="ak-title">✅ Good Performance (0 Delay)</span><span class="ak-num" id="actGoodCnt">0</span><span class="ak-sub">Click to filter &amp; view raw data</span>
      </button>
    </div>

    <div class="grid3">
      <div class="card">
        <h3 class="section-title">
          <span>Client Wise — Driver Removal</span>
          <span class="title-right">
            <span class="badge-count" id="remClientCnt"></span>
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('remClientTbl','Client_Driver_Removal','action_raw')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('remClientTbl','Client Wise Driver Removal')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('remClientTbl','Client Wise Driver Removal')" title="Share via Mail">__MAIL_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-rem-client" data-tbody="remClientTable" placeholder="Search client...">
        </div>
        <div class="tablewrap">
          <table id="remClientTbl">
            <thead><tr><th class="col-name">Client</th><th class="num">Drivers</th><th class="num">Remove (3+)</th><th class="num">Warn (2)</th><th class="num">Watch (1)</th><th class="num">Good</th><th class="num">Rem %</th></tr></thead>
            <tbody id="remClientTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title">
          <span>Branch Wise — Driver Removal</span>
          <span class="title-right">
            <span class="badge-count" id="remBranchCnt"></span>
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('remBranchTbl','Branch_Driver_Removal','action_raw')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('remBranchTbl','Branch Wise Driver Removal')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('remBranchTbl','Branch Wise Driver Removal')" title="Share via Mail">__MAIL_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-rem-branch" data-tbody="remBranchTable" placeholder="Search branch...">
        </div>
        <div class="tablewrap">
          <table id="remBranchTbl">
            <thead><tr><th class="col-name">Branch</th><th class="num">Drivers</th><th class="num">Remove (3+)</th><th class="num">Warn (2)</th><th class="num">Watch (1)</th><th class="num">Good</th><th class="num">Rem %</th></tr></thead>
            <tbody id="remBranchTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title">
          <span>Foreman Wise — Driver Removal</span>
          <span class="title-right">
            <span class="badge-count" id="remForemanCnt"></span>
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('remForemanTbl','Foreman_Driver_Removal','action_raw')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('remForemanTbl','Foreman Wise Driver Removal')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('remForemanTbl','Foreman Wise Driver Removal')" title="Share via Mail">__MAIL_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-rem-foreman" data-tbody="remForemanTable" placeholder="Search foreman...">
        </div>
        <div class="tablewrap">
          <table id="remForemanTbl">
            <thead><tr><th class="col-name">Foreman</th><th class="num">Drivers</th><th class="num">Remove (3+)</th><th class="num">Warn (2)</th><th class="num">Watch (1)</th><th class="num">Good</th><th class="num">Rem %</th></tr></thead>
            <tbody id="remForemanTable"></tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card section-gap">
      <h3 class="section-title">
        <span>Driver / Vehicle Action Plan Summary</span>
        <span class="title-right">
          <span class="badge-count" id="actionPlanCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('actionPlanTbl','Action_Plan_Summary','action_raw')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('actionPlanTbl','Driver Action Plan Summary')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('actionPlanTbl','Driver Action Plan Summary')" title="Share via Mail">__MAIL_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-action-plan" data-tbody="actionPlanTable" placeholder="Search vehicle no, status (Remove / Warning / Good)...">
      </div>
      <div class="tablewrap">
        <table id="actionPlanTbl">
          <thead><tr><th class="num">#</th><th class="col-name">Vehicle No / Driver</th><th class="num">Total</th><th class="num">On-Time</th><th class="num">Delays</th><th class="num">Delay %</th><th class="num">Action Status</th><th class="col-name">Recommended Action</th></tr></thead>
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
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('actionRawTbl','Action Plan Raw Data')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('actionRawTbl','Action Plan Raw Data')" title="Share via Mail">__MAIL_ICON__</button>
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
        <button type="button" class="wa-mini" onclick="shareTableWhatsApp('aiReasonTbl','AI Delay Remarks Summary')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('aiReasonTbl','AI Delay Remarks Summary')" title="Share via Mail">__MAIL_ICON__</button>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3 class="section-title">
          <span>One-Word Delay Reason Table</span>
          <span class="title-right">
            <span class="badge-count" id="aiReasonCnt"></span>
            <button type="button" class="dl-mini" onclick="downloadBoxExcel('aiReasonTbl','AI_Delay_Reasons','ai_raw')">⬇ Excel</button>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('aiReasonTbl','AI One-Word Delay Reasons')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('aiReasonTbl','AI One-Word Delay Reasons')" title="Share via Mail">__MAIL_ICON__</button>
          </span>
        </h3>
        <div class="box-search-wrap">
          <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          <input type="search" class="box-search" id="srch-ai-reason" data-tbody="aiReasonTable" placeholder="Search one-word reason (Traffic, Tyre, Hold...)...">
        </div>
        <div class="tablewrap">
          <table id="aiReasonTbl">
            <thead><tr><th class="num">#</th><th class="col-name">One-Word Reason</th><th class="num">Delay Trips</th><th class="num">% Share</th><th class="num">Avg Late Hrs</th><th class="col-name">Sample Remark</th></tr></thead>
            <tbody id="aiReasonTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title">
          <span>AI Delay Reason Chart</span>
          <span class="title-right">
            <span class="badge-count" id="aiChartMeta"></span>
            <button type="button" class="wa-mini" onclick="shareTableWhatsApp('aiReasonTbl','AI Delay Reason Chart')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('aiReasonTbl','AI Delay Reason Chart')" title="Share via Mail">__MAIL_ICON__</button>
          </span>
        </h3>
        <div class="chart-canvas-wrap" style="height:290px"><canvas id="canvas-ai-reasons"></canvas></div>
      </div>
    </div>

    <div class="card" id="aiRawCard">
      <h3 class="section-title">
        <span>AI Analyzed Delay Remarks — Raw Data</span>
        <span class="title-right">
          <span class="badge-count" id="aiRawCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('aiRawTbl','AI_Analyzed_Raw_Data','ai_raw')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('aiRawTbl','AI Analyzed Delay Remarks')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('aiRawTbl','AI Analyzed Delay Remarks')" title="Share via Mail">__MAIL_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-ai-raw" data-tbody="aiRawTable" placeholder="Search reason, vehicle, client, branch, foreman, remark...">
      </div>
      <div class="tablewrap tall">
        <table id="aiRawTbl">
          <thead><tr><th class="num">#</th><th class="num">One-Word Reason</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="col-name">Full Delay Remark</th></tr></thead>
          <tbody id="aiRawTable"></tbody>
        </table>
      </div>
      <div class="dd-note" id="aiRawNote"></div>
    </div>
  </section>

  <!-- VEHICLE UTILISATION TAB (WITH 14,000 KM TARGET + CLIENT & BRANCH KM BOX) -->
  <section id="utilisationSection" class="hidden">
    <div class="card section-gap">
      <h3 class="section-title">
        <span>🚚 Fleet KM Utilisation Overview (Target: 14,000 km / Vehicle)</span>
        <span class="title-right">
          <button type="button" class="wa-mini" onclick="shareKmOverviewWhatsApp()" title="Share KM Summary on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareKmOverviewMail()" title="Share via Mail">__MAIL_ICON__</button>
        </span>
      </h3>
      <div class="km-kpi-grid" style="margin-bottom:0">
        <div class="km-kpi k-blue">
          <span class="km-lbl">Total Vehicles</span>
          <span class="km-val" id="kmTotalVeh">0</span>
          <span class="km-sub">Active closed vehicles</span>
        </div>
        <div class="km-kpi k-purple">
          <span class="km-lbl">Total Target KM</span>
          <span class="km-val" id="kmTotalTarget">0</span>
          <span class="km-sub">14,000 km × Vehicles</span>
        </div>
        <div class="km-kpi k-green">
          <span class="km-lbl">Total Covered KM</span>
          <span class="km-val" id="kmTotalCovered">0</span>
          <span class="km-sub" id="kmAvgPerVeh">Avg: 0 km / vehicle</span>
        </div>
        <div class="km-kpi k-amber">
          <span class="km-lbl">Remaining KM</span>
          <span class="km-val" id="kmTotalRemain">0</span>
          <span class="km-sub" id="kmAchievedCnt">Target Achieved: 0 veh</span>
        </div>
        <div class="km-kpi k-cyan">
          <span class="km-lbl">Overall KM Util %</span>
          <span class="km-val" id="kmOverallUtilPct">0%</span>
          <span class="km-sub">Covered vs Target</span>
        </div>
      </div>
    </div>

    <div class="card section-gap">
      <h3 class="section-title">
        <span>🛣️ Client &amp; Branch Wise KM Summary (Click row to filter vehicles)</span>
        <span class="title-right">
          <span class="badge-count" id="utilKmCBCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('utilKmCBTbl','Client_Branch_KM_Summary','util_cb')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('utilKmCBTbl','Client & Branch Wise KM Summary')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('utilKmCBTbl','Client & Branch Wise KM Summary')" title="Share via Mail">__MAIL_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-util-km-cb" data-tbody="utilKmCBTable" placeholder="Search client or branch (click row to filter vehicles below)...">
      </div>
      <div class="tablewrap">
        <table id="utilKmCBTbl">
          <thead>
            <tr>
              <th class="num">#</th><th class="col-name">Client</th><th class="col-name">Branch</th>
              <th class="num">Vehicles</th><th class="num">Trips</th><th class="num">Target KM</th>
              <th class="num">Covered KM</th><th class="num">Remaining KM</th><th class="num">KM Util %</th>
            </tr>
          </thead>
          <tbody id="utilKmCBTable"></tbody>
        </table>
      </div>
    </div>

    <div class="card section-gap">
      <h3 class="section-title">
        <span>Vehicle Utilisation — Target 14,000 KM (Click vehicle to view Route-Wise KM)</span>
        <span class="title-right">
          <span class="badge-count" id="vehicleCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('utilisationTbl','Vehicle_Utilisation_KM','util_cb')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('utilisationTbl','Vehicle Utilisation (Target 14,000 KM)')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('utilisationTbl','Vehicle Utilisation (Target 14,000 KM)')" title="Share via Mail">__MAIL_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-utilisation" data-tbody="utilisationTable" placeholder="Search vehicle number, client, branch, route...">
      </div>
      <div class="tablewrap tall">
        <table id="utilisationTbl">
          <thead>
            <tr>
              <th class="col-name">Vehicle Number</th><th class="col-name">Client</th><th class="col-name">Branch</th>
              <th class="num">Routes</th><th class="num">Trips</th><th class="num">On-Time</th><th class="num">Delay</th>
              <th class="num">Target KM</th><th class="num">Total Covered KM</th><th class="num">Remaining KM</th>
              <th class="num">KM Util %</th><th class="num">Perf %</th>
            </tr>
          </thead>
          <tbody id="utilisationTable"></tbody>
        </table>
      </div>
    </div>

    <div class="card" id="vehRouteKmCard">
      <h3 class="section-title">
        <span>🗺️ Vehicle + Route Wise KM Breakdown</span>
        <span class="title-right">
          <span class="badge-count" id="vehRouteKmCount"></span>
          <button type="button" class="dl-mini" onclick="downloadBoxExcel('vehRouteKmTbl','Vehicle_Route_Wise_KM','util_route')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareTableWhatsApp('vehRouteKmTbl','Vehicle Route Wise KM Breakdown')" title="Share on WhatsApp">__WA_ICON__</button>
            <button type="button" class="mail-mini" onclick="shareTableMail('vehRouteKmTbl','Vehicle Route Wise KM Breakdown')" title="Share via Mail">__MAIL_ICON__</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="srch-veh-route-km" data-tbody="vehRouteKmTable" placeholder="Search vehicle number, route, client, branch...">
      </div>
      <div class="tablewrap tall">
        <table id="vehRouteKmTbl">
          <thead>
            <tr>
              <th class="num">#</th><th class="col-name">Vehicle Number</th><th class="col-name">Route</th>
              <th class="col-name">Client</th><th class="col-name">Branch</th>
              <th class="num">Trips on Route</th><th class="num">Avg KM / Trip</th><th class="num">Route Total KM</th>
            </tr>
          </thead>
          <tbody id="vehRouteKmTable"></tbody>
        </table>
      </div>
    </div>
  </section>
  <!-- DAILY BRIEF TAB (VOICE + WHATSAPP VOICE NOTE) -->
  <section id="dailyBriefSection" class="hidden">
    <div class="card section-gap">
      <h3 class="section-title">
        <span>🎙️ Daily Brief — समय फ़िल्टर (To Date) एवं समीक्षा</span>
        <span class="title-right">
          <span class="badge-count" id="briefTripCount"></span>
          <button type="button" class="wa-mini" onclick="shareDailyBriefWhatsApp()" title="व्हाट्सएप पर टेक्स्ट भेजें">__WA_ICON__</button>
          <button type="button" class="mail-mini" onclick="shareDailyBriefMail()" title="ईमेल पर भेजें">__MAIL_ICON__</button>
        </span>
      </h3>
      <div class="date-filter-bar">
        <div class="df-group">
          <label class="df-label" for="briefBranchFilter">Branch Filter (सीनियर मेंटर गाइड)</label>
          <select id="briefBranchFilter" class="df-input">
            <option value="">सभी ब्रांच (All Branches)</option>
          </select>
        </div>
        <div class="df-group">
          <label class="df-label" for="briefFromDate">From Date</label>
          <input type="date" id="briefFromDate" class="df-input">
        </div>
        <div class="df-group">
          <label class="df-label" for="briefToDate">Top / To Date</label>
          <input type="date" id="briefToDate" class="df-input">
        </div>
        <button type="button" id="briefResetBtn" class="df-reset">सभी फ़िल्टर रीसेट</button>
      </div>
      <div class="voice-toolbar">
        <div class="voice-btns">
          <button type="button" class="v-btn primary" onclick="speakDailyBrief()">🔊 Bunty / Hindi Voice से सुनाएं</button>
          <button type="button" class="v-btn stop" onclick="stopDailyBriefSpeech()">⏹ रोकें</button>
          <button type="button" class="v-btn" onclick="recordAndSendBriefVoiceWhatsApp()">🎤 वॉइस नोट रिकॉर्ड व व्हाट्सएप भेजें</button>
          <button type="button" class="v-btn" onclick="copyDailyBriefText()">📋 स्क्रिप्ट कॉपी करें</button>
        </div>
        <span class="v-status" id="briefVoiceStatus">तैयार — बोलकर सुनने या वॉइस नोट भेजने के लिए क्लिक करें</span>
      </div>
      <textarea id="briefScriptBox" class="brief-script-box" readonly></textarea>
      <audio id="briefElevenAudio" controls style="width:100%;margin-top:8px;display:none;"></audio>
    </div>

    <div class="grid2">
      <div class="card">
        <h3 class="section-title"><span>🏢 शाखा समीक्षा (Branch Review)</span></h3>
        <div class="tablewrap">
          <table>
            <thead><tr><th class="col-name">शाखा / नियंत्रक</th><th class="num">कुल</th><th class="num">समय पर</th><th class="num">विलंब</th><th class="num">प्रदर्शन %</th></tr></thead>
            <tbody id="briefBranchTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title"><span>🤝 ग्राहक समीक्षा (Client Review)</span></h3>
        <div class="tablewrap">
          <table>
            <thead><tr><th class="col-name">ग्राहक</th><th class="num">कुल</th><th class="num">समय पर</th><th class="num">विलंब</th><th class="num">प्रदर्शन %</th></tr></thead>
            <tbody id="briefClientTable"></tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3 class="section-title"><span>🚚 चालक समीक्षा (Driver / Vehicle Review)</span></h3>
        <div class="tablewrap">
          <table>
            <thead><tr><th class="col-name">वाहन / चालक</th><th class="num">कुल</th><th class="num">विलंब</th><th class="num">कुल किमी</th><th class="num">स्थिति</th></tr></thead>
            <tbody id="briefDriverTable"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3 class="section-title"><span>🛣️ मार्ग समीक्षा (Route Review)</span></h3>
        <div class="tablewrap">
          <table>
            <thead><tr><th class="col-name">मार्ग (Route)</th><th class="num">कुल</th><th class="num">समय पर</th><th class="num">विलंब</th><th class="num">प्रदर्शन %</th></tr></thead>
            <tbody id="briefRouteTable"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>
</main>
</div>

<script>
const allRows = __INITIAL_ROWS_JSON__.filter(r => r.isClosed);
const STATUS_TEXT = __INITIAL_STATUS_JSON__;
const STATUS_IS_ERR = __INITIAL_STATUS_ERR__;
const WA_ICON_HTML = __WA_ICON_JSON__;
const MAIL_ICON_HTML = __MAIL_ICON_JSON__;
const MAX_DD_ROWS = 1000;
const KM_TARGET = 14000;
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
  for(const [label, kws] of AI_RULES_JS){
    for(const kw of kws){ if(txt.includes(kw)) return label; }
  }
  return 'Other';
}

function normalizeBand(r){
  if(!r || !r.isDelayed) return 'On-Time';
  const b = String(r.delayBand || '').trim();
  if(b === '< 1 hr' || b === '0-1 hrs') return '0-1 hrs';
  if(b === 'Above 10 hrs' || b === '10 Above') return '10 Above';
  if(BAND_ORDER.includes(b)) return b;
  const h = Number(r.lateHrsFloat || 0);
  if(h < 1) return '0-1 hrs';
  if(h < 2) return '1-2 hrs';
  if(h < 5) return '2-5 hrs';
  if(h < 10) return '5-10 hrs';
  return '10 Above';
}

allRows.forEach(r => {
  r.delayBand = normalizeBand(r);
  r.km = Number(r.km || 0);
  r.aiReason = r.isDelayed ? (r.aiReason && r.aiReason !== 'On-Time' ? r.aiReason : classifyOneWord(r.reason)) : 'On-Time';
});

let selectedClientFilter = '';
let selectedBranchFilter = '';
let selectedDelayCB = null;
let selectedUtilCB = null;
let selectedUtilVehicle = '';
let selectedRouteClient = '';
let selectedRouteBranch = '';
let lastRouteFilteredRows = [];
let selectedActionCat = '';
let selectedActionVehicle = '';
let selectedActionGroup = null;
let selectedAIReason = '';
let arrFromDate = '';
let arrToDate = '';
let arrSelectedDate = '';
let activeDrawer = null;
let currentDrawerRows = [];
let currentDrawerFile = 'Trip_Details';
let lastClientRawRows = [];
let lastBranchRawRows = [];
let lastDelayCBRows = [];
let lastUtilCBRows = [];
let lastUtilRouteRows = [];
let lastActionRawRows = [];
let lastAIRawRows = [];
let lastArrivalRows = [];
let lastTop5VehicleNames = [];
let lastTop3RouteNames = [];

const chartInstances = {};
const chartQueries = {};
const chartRawOpen = {};
let chartDataCache = {};

const valueLabelPlugin = {
  id: 'valueLabelPlugin',
  afterDatasetsDraw(chart){
    const { ctx } = chart;
    ctx.save();
    const chartType = chart.config.type;
    chart.data.datasets.forEach((dataset, dsIdx) => {
      const meta = chart.getDatasetMeta(dsIdx);
      if(meta.hidden) return;
      if(chartType === 'doughnut'){
        const total = dataset.data.reduce((a, b) => a + Number(b || 0), 0);
        meta.data.forEach((arc, i) => {
          const val = Number(dataset.data[i] || 0);
          if(val <= 0) return;
          const pos = arc.tooltipPosition();
          const p = total ? Math.round((val / total) * 1000) / 10 : 0;
          ctx.fillStyle = '#ffffff';
          ctx.font = 'bold 12px Inter, Segoe UI, Arial, sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(`${val}`, pos.x, pos.y - 7);
          ctx.font = 'bold 10px Inter, Segoe UI, Arial, sans-serif';
          ctx.fillText(`(${p}%)`, pos.x, pos.y + 8);
        });
      } else {
        meta.data.forEach((bar, i) => {
          const val = Number(dataset.data[i] || 0);
          if(val <= 0) return;
          const pos = bar.tooltipPosition();
          ctx.fillStyle = '#0f172a';
          ctx.font = 'bold 10px Inter, Segoe UI, Arial, sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'bottom';
          ctx.fillText(`${val}`, pos.x, bar.y - 3);
        });
      }
    });
    ctx.restore();
  }
};

const $ = id => document.getElementById(id);
function esc(s){ return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function pct(a, b){ return b ? Math.round((a / b) * 1000) / 10 : 0; }
function fmtKm(n){
  const v = Math.round(Number(n || 0) * 10) / 10;
  return v.toLocaleString('en-IN', { maximumFractionDigits: 1 });
}
function renderKmUtilPill(val){
  const cls = val >= 100 ? 'ok' : (val >= 70 ? 'amber' : 'late');
  return `<span class="pill ${cls}">${val}%</span>`;
}

function isoToDisplay(iso){
  if(!iso || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return iso || 'Unknown';
  const [y, m, d] = iso.split('-');
  return `${d}-${m}-${y}`;
}

function getRowArrivalDate(r){
  if(r.arrivalDate && /^\d{4}-\d{2}-\d{2}$/.test(r.arrivalDate)) return r.arrivalDate;
  const s = String(r.finalTouching || '');
  let m = s.match(/\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b/);
  if(m) return `${m[1]}-${String(m[2]).padStart(2,'0')}-${String(m[3]).padStart(2,'0')}`;
  m = s.match(/\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})\b/);
  if(m){
    let y = parseInt(m[3], 10);
    if(y < 100) y += 2000;
    return `${y}-${String(m[2]).padStart(2,'0')}-${String(m[1]).padStart(2,'0')}`;
  }
  return '';
}

function fileStamp(){
  const d = new Date();
  const p = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth()+1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

function csvCell(v){
  const s = String(v ?? '').replace(/\s+/g, ' ').trim();
  return `"${s.replace(/"/g, '""')}"`;
}

function tableToAOA(tableId){
  const tbl = $(tableId);
  if(!tbl) return [];
  const aoa = [];
  tbl.querySelectorAll('tr').forEach(tr => {
    if(tr.style.display === 'none') return;
    const row = [...tr.querySelectorAll('th,td')].map(c => c.textContent.replace(/\s+/g, ' ').trim());
    if(row.length) aoa.push(row);
  });
  return aoa;
}

function rawRowsToAOA(rows){
  const header = ['#','Trip ID','Vehicle No','Client','Branch (Controlling Staff)','Foreman','Route','Final Touching','Arrival Date','KM','Late Hrs','Delay Band','AI Reason','Status','Remarks'];
  const aoa = [header];
  rows.forEach((r, i) => {
    aoa.push([
      i + 1, r.tripId || '', r.vehicle || '', r.client || '', r.branch || '',
      r.foreman || '', r.route || '', r.finalTouching || '', isoToDisplay(getRowArrivalDate(r)),
      Number(r.km || 0), r.lateHrs || '', r.delayBand || 'On-Time', r.aiReason || 'On-Time',
      r.isDelayed ? 'Delay' : 'On-Time', r.reason || ''
    ]);
  });
  return aoa;
}

function autoColWidths(aoa){
  const widths = [];
  aoa.forEach(row => {
    row.forEach((cell, i) => {
      const len = String(cell ?? '').length;
      if(!widths[i] || len > widths[i]) widths[i] = len;
    });
  });
  return widths.map(w => ({ wch: Math.min(Math.max((w || 8) + 3, 10), 42) }));
}

function getReferenceRawRows(scope){
  if(scope === 'delayed') return allRows.filter(r => r.isDelayed);
  if(scope === 'delay_cb') return lastDelayCBRows;
  if(scope === 'util_cb') return lastUtilCBRows;
  if(scope === 'util_route') return lastUtilRouteRows;
  if(scope === 'route_filtered') return lastRouteFilteredRows;
  if(scope === 'arrival') return lastArrivalRows;
  if(scope === 'client_raw') return lastClientRawRows;
  if(scope === 'branch_raw') return lastBranchRawRows;
  if(scope === 'action_raw') return lastActionRawRows;
  if(scope === 'ai_raw') return lastAIRawRows;
  if(scope === 'top5_vehicle'){
    const set = new Set(lastTop5VehicleNames);
    return allRows.filter(r => set.has(r.vehicle));
  }
  if(scope === 'top3_route'){
    const set = new Set(lastTop3RouteNames);
    return allRows.filter(r => set.has(r.route));
  }
  return allRows;
}

function exportTwoSheetExcel(summaryAOA, rawAOA, baseName){
  const stamp = fileStamp();
  if(typeof XLSX !== 'undefined' && XLSX.utils){
    const wb = XLSX.utils.book_new();
    const wsSummary = XLSX.utils.aoa_to_sheet(summaryAOA);
    wsSummary['!cols'] = autoColWidths(summaryAOA);
    XLSX.utils.book_append_sheet(wb, wsSummary, 'Summary');

    const wsRaw = XLSX.utils.aoa_to_sheet(rawAOA);
    wsRaw['!cols'] = autoColWidths(rawAOA);
    XLSX.utils.book_append_sheet(wb, wsRaw, 'Raw_Data');

    XLSX.writeFile(wb, `${baseName}_${stamp}.xlsx`);
    return;
  }
  const lines = [];
  summaryAOA.forEach(r => lines.push(r.map(csvCell).join(',')));
  lines.push('');
  lines.push(csvCell('REFERENCE RAW DATA'));
  rawAOA.forEach(r => lines.push(r.map(csvCell).join(',')));
  const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `${baseName}_${stamp}.csv`;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 150);
}

function downloadBoxExcel(tableId, name, scope){
  const summaryAOA = tableToAOA(tableId);
  if(!summaryAOA.length) return;
  const rawAOA = rawRowsToAOA(getReferenceRawRows(scope));
  exportTwoSheetExcel(summaryAOA, rawAOA, name);
}

function downloadCurrentDrawer(){
  if(!currentDrawerRows.length) return;
  const summaryAOA = [[$('drawerTitle').textContent, `Total Trips: ${currentDrawerRows.length}`]];
  exportTwoSheetExcel(summaryAOA, rawRowsToAOA(currentDrawerRows), currentDrawerFile);
}

// ---------- Per-Box WhatsApp Share Helpers (Auto Screenshot + Text) ----------
function renderLinesToPngCanvas(lines, titleText){
  const safeLines = (lines || []).map(l => String(l ?? '')).slice(0, 42);
  const padX = 18;
  const lineH = 22;
  const maxChars = Math.max(24, ...safeLines.map(l => Math.min(l.length, 110)));
  const totalW = Math.min(Math.max(maxChars * 7.2 + padX * 2, 560), 1400);
  const totalH = Math.min(Math.max(safeLines.length * lineH + padX * 2 + 28, 160), 1200);

  const canvas = document.createElement('canvas');
  canvas.width = totalW;
  canvas.height = totalH;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#ffffff';
  ctx.fillRect(0, 0, totalW, totalH);

  ctx.fillStyle = '#0d162b';
  ctx.font = 'bold 14px Segoe UI, Arial, sans-serif';
  ctx.fillText(titleText || 'Fleet Dashboard Snapshot', padX, 26);

  ctx.fillStyle = '#1e293b';
  ctx.font = '12px Segoe UI, Arial, sans-serif';
  let y = 52;
  safeLines.forEach(line => {
    if(y + lineH > totalH - 10) return;
    ctx.fillText(line.slice(0, 125), padX, y);
    y += lineH;
  });
  return canvas;
}

function autoScreenshotForWhatsApp(targetIdOrEl, titleText, textFallback){
  try{
    let canvas = null;
    const el = typeof targetIdOrEl === 'string' ? $(targetIdOrEl) : targetIdOrEl;
    if(el){
      const tbl = el.tagName === 'TABLE' ? el : el.querySelector('table');
      if(tbl){
        canvas = renderTableToPngCanvas(tbl, titleText);
      }
    }
    if(!canvas){
      const lines = String(textFallback || '').split('\n');
      canvas = renderLinesToPngCanvas(lines, titleText);
    }
    if(!canvas) return;

    const pngUrl = canvas.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = pngUrl;
    a.download = `WhatsApp_Screenshot_${fileStamp()}.png`;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => a.remove(), 250);

    if(navigator.clipboard && typeof ClipboardItem !== 'undefined' && canvas.toBlob){
      canvas.toBlob(blob => {
        if(blob){
          navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]).catch(() => {});
        }
      }, 'image/png');
    }
  } catch(e){}
}

function openWhatsAppText(text, targetIdOrEl = '', titleText = 'Fleet Dashboard'){
  const cleanText = String(text || '');
  autoScreenshotForWhatsApp(targetIdOrEl, titleText, cleanText);
  const withNote = cleanText.includes('Screenshot')
    ? cleanText
    : cleanText + '\n\n(Screenshot PNG auto-downloaded & copied — paste/attach in WhatsApp)';
  setTimeout(() => {
    window.open(`https://wa.me/?text=${encodeURIComponent(withNote)}`, '_blank');
  }, 350);
}

function formatAOAForWhatsApp(aoa, title){
  if(!aoa || aoa.length <= 1) return '';
  const headers = aoa[0];
  const body = aoa.slice(1).filter(r => r.length > 1 || (r[0] && !/no data|no matching|no trips|no delayed/i.test(r[0])));
  if(!body.length) return '';
  const limit = 20;
  const lines = [`*${title}*`, headers.join(' | '), '--------------------'];
  body.slice(0, limit).forEach(r => {
    lines.push(r.map(c => String(c || '').slice(0, 45)).join(' | '));
  });
  if(body.length > limit){
    lines.push(`...and ${body.length - limit} more rows in dashboard`);
  }
  return lines.join('\n');
}

function shareTableWhatsApp(tableId, title){
  const msg = formatAOAForWhatsApp(tableToAOA(tableId), title);
  if(!msg){ alert('No data available in this box to share on WhatsApp.'); return; }
  openWhatsAppText(msg, tableId, title);
}

function shareChartWhatsApp(chartId){
  const def = CHART_DEFS.find(d => d.id === chartId);
  const title = def ? def.title : chartId;
  const cache = chartDataCache[chartId];
  if(!cache || !cache.summaryAOA || cache.summaryAOA.length <= 1){
    alert('No chart data available to share on WhatsApp.');
    return;
  }
  const msg = formatAOAForWhatsApp(cache.summaryAOA, title);
  if(msg) openWhatsAppText(msg, `chart-card-${chartId}`, title);
}

function shareDrawerWhatsApp(){
  const title = $('drawerTitle') ? $('drawerTitle').textContent : 'Trip Details';
  shareTableWhatsApp('drawerTbl', title);
}

function shareTopSummaryWhatsApp(){
  if(!allRows.length){ alert('No data available to share on WhatsApp.'); return; }
  const total = allRows.length;
  const dTrips = allRows.filter(r => r.isDelayed);
  const delayed = dTrips.length;
  const onTime = total - delayed;
  const lines = [
    '*Fleet Dashboard Summary*',
    `Trip Closed: *${total}* | On-Time: *${onTime}* (${pct(onTime, total)}%) | Delay: *${delayed}* (${pct(delayed, total)}%)`,
    '',
    '*Delay Bands:*',
    ...BAND_ORDER.map(b => {
      const c = dTrips.filter(r => r.delayBand === b).length;
      return `• ${b}: *${c}* (${pct(c, delayed)}%)`;
    })
  ];
  openWhatsAppText(lines.join('\n'), 'overallTbl', 'Fleet Dashboard Summary');
}

function shareKmOverviewWhatsApp(){
  if(!allRows.length){ alert('No KM data available to share on WhatsApp.'); return; }
  const lines = [
    '*Fleet KM Utilisation Overview (Target: 14,000 km / Vehicle)*',
    `Total Vehicles: *${$('kmTotalVeh').textContent}*`,
    `Total Target KM: *${$('kmTotalTarget').textContent}*`,
    `Total Covered KM: *${$('kmTotalCovered').textContent}*`,
    `Remaining KM: *${$('kmTotalRemain').textContent}*`,
    `Overall KM Util: *${$('kmOverallUtilPct').textContent}*`
  ];
  openWhatsAppText(lines.join('\n'), 'utilisationSection', 'Fleet KM Utilisation Overview');
}

function shareListWhatsApp(listId, title){
  const ul = $(listId);
  if(!ul) return;
  const items = [...ul.querySelectorAll('li')].map(li => `• ${li.textContent.replace(/\s+/g, ' ').trim()}`);
  if(!items.length) return;
  openWhatsAppText([`*${title}*`, ...items].join('\n'), listId, title);
}

// ---------- Per-Box Mail Share Helpers ----------
function renderTableToPngCanvas(tableEl, titleText){
  const rows = [];
  const trs = [...tableEl.querySelectorAll('tr')].filter(tr => tr.style.display !== 'none');
  trs.slice(0, 32).forEach(tr => {
    const cells = [...tr.querySelectorAll('th,td')].map(c => c.textContent.replace(/\s+/g, ' ').trim());
    if(cells.length) rows.push({ isHeader: Boolean(tr.querySelector('th')), cells });
  });
  if(!rows.length) return null;

  const colCount = Math.max(...rows.map(r => r.cells.length));
  const colWidths = new Array(colCount).fill(110);
  rows.forEach(r => {
    r.cells.forEach((txt, idx) => {
      const est = Math.min(Math.max(txt.length * 7.4 + 22, 72), 260);
      if(est > colWidths[idx]) colWidths[idx] = est;
    });
  });

  const padX = 18;
  const titleH = 38;
  const rowH = 26;
  const totalW = colWidths.reduce((a, b) => a + b, 0) + padX * 2;
  const totalH = titleH + rows.length * rowH + padX * 2;

  const canvas = document.createElement('canvas');
  canvas.width = Math.min(totalW, 2400);
  canvas.height = Math.min(totalH, 1600);
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#ffffff';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.fillStyle = '#0d162b';
  ctx.font = 'bold 15px Segoe UI, Arial, sans-serif';
  ctx.fillText(titleText || 'Fleet Table Snapshot', padX, 26);

  let y = titleH + 6;
  rows.forEach(r => {
    if(y + rowH > canvas.height - 8) return;
    let x = padX;
    r.cells.forEach((txt, idx) => {
      const w = colWidths[idx] || 110;
      ctx.fillStyle = r.isHeader ? '#dbeafe' : (y % 2 === 0 ? '#f8fafc' : '#ffffff');
      ctx.fillRect(x, y, w, rowH);
      ctx.strokeStyle = '#cbd5e1';
      ctx.lineWidth = 1;
      ctx.strokeRect(x, y, w, rowH);

      ctx.fillStyle = r.isHeader ? '#0f172a' : '#1e293b';
      ctx.font = r.isHeader ? 'bold 11.5px Segoe UI, Arial, sans-serif' : '11px Segoe UI, Arial, sans-serif';
      const maxChars = Math.max(4, Math.floor((w - 12) / 6.8));
      const clipped = txt.length > maxChars ? txt.slice(0, maxChars - 1) + '…' : txt;
      ctx.fillText(clipped, x + 6, y + 17);
      x += w;
    });
    y += rowH;
  });
  return canvas;
}

function captureElementPngDataURL(el, titleText = ''){
  try{
    if(!el) return '';
    const tbl = el.tagName === 'TABLE' ? el : el.querySelector('table');
    if(tbl){
      const canvas = renderTableToPngCanvas(tbl, titleText);
      if(canvas){
        const pngUrl = canvas.toDataURL('image/png');
        const a = document.createElement('a');
        a.href = pngUrl;
        a.download = `Fleet_Table_Snapshot_${fileStamp()}.png`;
        document.body.appendChild(a);
        a.click();
        setTimeout(() => a.remove(), 250);
        return pngUrl;
      }
    }
    const rect = el.getBoundingClientRect();
    const w = Math.min(Math.max(Math.round(rect.width || 900), 480), 1400);
    const h = Math.min(Math.max(Math.round(rect.height || 260), 140), 1200);
    const clone = el.cloneNode(true);
    clone.querySelectorAll('button,input,select').forEach(n => n.remove());
    const xhtml = new XMLSerializer().serializeToString(clone);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><foreignObject width="100%" height="100%"><div xmlns="http://www.w3.org/1999/xhtml" style="font-family:Segoe UI,Arial,sans-serif;background:#ffffff;padding:10px;color:#17233b;font-size:11px;">${xhtml}</div></foreignObject></svg>`;
    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, w, h);
    const img = new Image();
    const svgUrl = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    img.onload = () => {
      try{
        ctx.drawImage(img, 0, 0);
        const pngUrl = canvas.toDataURL('image/png');
        const a = document.createElement('a');
        a.href = pngUrl;
        a.download = `Fleet_Table_Snapshot_${fileStamp()}.png`;
        document.body.appendChild(a);
        a.click();
        setTimeout(() => a.remove(), 250);
      } catch(e){}
    };
    img.src = svgUrl;
    return svgUrl;
  } catch(e){
    return '';
  }
}

function openMailText(subject, body, sourceElId = ''){
  const cleanBody = String(body || '').replace(/\*/g, '');
  if(sourceElId && $(sourceElId)){
    captureElementPngDataURL($(sourceElId), subject);
  }
  const mailtoUrl = `mailto:ravitci1994@gmail.com?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(cleanBody)}`;
  window.open(mailtoUrl, '_blank');
}

function shareTableMail(tableId, title){
  const msg = formatAOAForWhatsApp(tableToAOA(tableId), title);
  if(!msg){ alert('No data available in this box to send via Mail.'); return; }
  openMailText(`Fleet Dashboard — ${title}`, msg, tableId);
}

function shareChartMail(chartId){
  const def = CHART_DEFS.find(d => d.id === chartId);
  const title = def ? def.title : chartId;
  const cache = chartDataCache[chartId];
  if(!cache || !cache.summaryAOA || cache.summaryAOA.length <= 1){
    alert('No chart data available to send via Mail.');
    return;
  }
  const msg = formatAOAForWhatsApp(cache.summaryAOA, title);
  if(msg) openMailText(`Fleet Dashboard — ${title}`, msg);
}

function shareDrawerMail(){
  const title = $('drawerTitle') ? $('drawerTitle').textContent : 'Trip Details';
  shareTableMail('drawerTbl', title);
}

function shareTopSummaryMail(){
  if(!allRows.length){ alert('No data available to send via Mail.'); return; }
  const total = allRows.length;
  const dTrips = allRows.filter(r => r.isDelayed);
  const delayed = dTrips.length;
  const onTime = total - delayed;
  const lines = [
    'Fleet Dashboard Summary',
    `Trip Closed: ${total} | On-Time: ${onTime} (${pct(onTime, total)}%) | Delay: ${delayed} (${pct(delayed, total)}%)`,
    '',
    'Delay Bands:',
    ...BAND_ORDER.map(b => {
      const c = dTrips.filter(r => r.delayBand === b).length;
      return `- ${b}: ${c} (${pct(c, delayed)}%)`;
    })
  ];
  openMailText('Fleet Dashboard — Overall Summary', lines.join('\n'));
}

function shareKmOverviewMail(){
  if(!allRows.length){ alert('No KM data available to send via Mail.'); return; }
  const lines = [
    'Fleet KM Utilisation Overview (Target: 14,000 km / Vehicle)',
    `Total Vehicles: ${$('kmTotalVeh').textContent}`,
    `Total Target KM: ${$('kmTotalTarget').textContent}`,
    `Total Covered KM: ${$('kmTotalCovered').textContent}`,
    `Remaining KM: ${$('kmTotalRemain').textContent}`,
    `Overall KM Util: ${$('kmOverallUtilPct').textContent}`
  ];
  openMailText('Fleet Dashboard — KM Utilisation Overview', lines.join('\n'));
}

function shareListMail(listId, title){
  const ul = $(listId);
  if(!ul) return;
  const items = [...ul.querySelectorAll('li')].map(li => `- ${li.textContent.replace(/\s+/g, ' ').trim()}`);
  if(!items.length) return;
  openMailText(`Fleet Dashboard — ${title}`, [title, ...items].join('\n'));
}

function shareRoutePerformance(channel){
  const parts = [];
  if(selectedRouteClient) parts.push(`Client: ${selectedRouteClient}`);
  if(selectedRouteBranch) parts.push(`Branch: ${selectedRouteBranch}`);
  const title = parts.length ? `Route Performance (${parts.join(' | ')})` : 'Route Performance';
  if(channel === 'mail') shareTableMail('routesTbl', title);
  else shareTableWhatsApp('routesTbl', title);
}

function shareEscalationAlert(channel){
  const branchSel = $('alertBranchSelect') ? $('alertBranchSelect').value : '';
  const targetRows = branchSel ? allRows.filter(r => (r.branch || 'Unknown') === branchSel) : allRows;
  const offenders = groupStats(targetRows, 'vehicle')
    .filter(v => v.delayed >= 3)
    .sort((a, b) => b.delayed - a.delayed);
  const vehText = offenders.length
    ? offenders.slice(0, 12).map(v => `• ${v.name} (${v.delayed} विलंब / ${v.total} ट्रिप)`).join('\n')
    : '• एक्शन प्लान में चिह्नित विलंबित वाहन';
  const branchTitle = branchSel || 'सभी शाखाएं';
  const lines = [
    `*अत्यावश्यक शाखा एस्केलेशन चेतावनी — ${branchTitle}*`,
    '',
    'आदरणीय शाखा टीम,',
    '',
    '1) *3 अनुस्मारकों के बाद भी चालक क्यों नहीं बदला गया?* कृपया तत्काल स्पष्टीकरण एवं चालक प्रतिस्थापन का विवरण दें।',
    '2) *प्रदर्शन सुधार हेतु आपकी क्या कार्ययोजना है?* मार्ग-वार ठोस रिकवरी प्लान साझा करें।',
    '3) *विलंब करने वाले चालकों को ब्लैकलिस्ट क्यों नहीं किया जा रहा है?* 3 या अधिक विलंब वाले चालकों को तुरंत ब्लैकलिस्ट किया जाए।',
    '4) *ग्राहक की ओर से रूट बंद करने का अनुस्मारक प्राप्त हो रहा है* — लगातार विलंब से रूट समाप्त होने का गंभीर जोखिम है।',
    '5) *प्लेसमेंट से पूर्व वाहन का समुचित निरीक्षण कराएं* — ईंधन, टायर, यांत्रिक स्थिति और चालक की तत्परता प्रेषण से पहले सुनिश्चित करें।',
    '',
    `*दोहराव विलंब वाहन (3+ विलंब) — ${offenders.length}:*`,
    vehText,
    '',
    'कृपया आज ही सुधारात्मक कार्रवाई की रिपोर्ट प्रेषित करें।'
  ];
  const msg = lines.join('\n');
  if(channel === 'mail'){
    openMailText(`अत्यावश्यक एस्केलेशन: चालक प्रतिस्थापन एवं प्रदर्शन कार्ययोजना — ${branchTitle}`, msg, 'escalationAlertCard');
  } else {
    openWhatsAppText(msg, 'escalationAlertCard', `Escalation Alert — ${branchTitle}`);
  }
}

function buildClientBranchDelayStats(rows){
  const map = {};
  rows.forEach(r => {
    const client = r.client || 'Unknown';
    const branch = r.branch || 'Unknown';
    const key = `${client}|||${branch}`;
    if(!map[key]) map[key] = { client, branch, total: 0, onTime: 0, delayed: 0, hrsSum: 0 };
    map[key].total++;
    if(r.isDelayed){
      map[key].delayed++;
      map[key].hrsSum += Number(r.lateHrsFloat || 0);
    } else {
      map[key].onTime++;
    }
  });
  return Object.values(map)
    .filter(x => x.delayed > 0)
    .map(x => ({
      ...x,
      delayPct: pct(x.delayed, x.total),
      avgHrs: x.delayed ? Math.round((x.hrsSum / x.delayed) * 10) / 10 : 0
    }))
    .sort((a, b) => b.delayed - a.delayed || b.delayPct - a.delayPct || b.total - a.total);
}

function buildClientBranchKmStats(rows){
  const map = {};
  rows.forEach(r => {
    const client = r.client || 'Unknown';
    const branch = r.branch || 'Unknown';
    const key = `${client}|||${branch}`;
    if(!map[key]) map[key] = { client, branch, vehicles: new Set(), trips: 0, coveredKm: 0 };
    map[key].trips++;
    map[key].vehicles.add(r.vehicle || 'Unassigned');
    map[key].coveredKm += Number(r.km || 0);
  });
  return Object.values(map).map(x => {
    const vehCount = x.vehicles.size;
    const targetKm = vehCount * KM_TARGET;
    const coveredKm = Math.round(x.coveredKm * 10) / 10;
    const remainingKm = Math.max(0, Math.round((targetKm - coveredKm) * 10) / 10);
    return {
      client: x.client,
      branch: x.branch,
      vehCount,
      trips: x.trips,
      targetKm,
      coveredKm,
      remainingKm,
      utilPct: pct(coveredKm, targetKm)
    };
  }).sort((a, b) => b.coveredKm - a.coveredKm || b.trips - a.trips);
}

function buildVehicleKmStats(rows){
  const map = {};
  rows.forEach(r => {
    const v = r.vehicle || 'Unassigned';
    if(!map[v]) map[v] = { name: v, clients: new Set(), branches: new Set(), routes: new Set(), total: 0, onTime: 0, delayed: 0, coveredKm: 0 };
    map[v].total++;
    if(r.client) map[v].clients.add(r.client);
    if(r.branch) map[v].branches.add(r.branch);
    if(r.route) map[v].routes.add(r.route);
    if(r.isDelayed) map[v].delayed++;
    else map[v].onTime++;
    map[v].coveredKm += Number(r.km || 0);
  });
  return Object.values(map).map(x => {
    const coveredKm = Math.round(x.coveredKm * 10) / 10;
    const remainingKm = Math.max(0, Math.round((KM_TARGET - coveredKm) * 10) / 10);
    return {
      name: x.name,
      client: [...x.clients].join(', ') || 'Unknown',
      branch: [...x.branches].join(', ') || 'Unknown',
      routeCount: x.routes.size,
      total: x.total,
      onTime: x.onTime,
      delayed: x.delayed,
      targetKm: KM_TARGET,
      coveredKm,
      remainingKm,
      utilPct: pct(coveredKm, KM_TARGET),
      perf: pct(x.onTime, x.total),
      delayPct: pct(x.delayed, x.total)
    };
  }).sort((a, b) => b.coveredKm - a.coveredKm || b.total - a.total);
}

function buildVehicleRouteKmStats(rows){
  const map = {};
  rows.forEach(r => {
    const v = r.vehicle || 'Unassigned';
    const rt = r.route || 'Unknown';
    const key = `${v}|||${rt}`;
    if(!map[key]) map[key] = { vehicle: v, route: rt, clients: new Set(), branches: new Set(), trips: 0, totalKm: 0 };
    map[key].trips++;
    if(r.client) map[key].clients.add(r.client);
    if(r.branch) map[key].branches.add(r.branch);
    map[key].totalKm += Number(r.km || 0);
  });
  return Object.values(map).map(x => {
    const totalKm = Math.round(x.totalKm * 10) / 10;
    const avgKm = x.trips ? Math.round((totalKm / x.trips) * 10) / 10 : 0;
    return {
      vehicle: x.vehicle,
      route: x.route,
      client: [...x.clients].join(', ') || 'Unknown',
      branch: [...x.branches].join(', ') || 'Unknown',
      trips: x.trips,
      avgKm,
      totalKm
    };
  }).sort((a, b) => b.totalKm - a.totalKm || b.trips - a.trips);
}

function renderKmCBRows(items, emptyMsg, clickable = false){
  if(!items.length) return `<tr><td colspan="9" class="empty-cell">${emptyMsg}</td></tr>`;
  return items.map((x, i) => {
    const isSel = clickable && selectedUtilCB && selectedUtilCB.client === x.client && selectedUtilCB.branch === x.branch;
    const attrs = clickable
      ? `class="row-clickable${isSel ? ' row-selected' : ''}" data-ukmclient="${esc(x.client)}" data-ukmbranch="${esc(x.branch)}" title="Click to filter Vehicle Utilisation below"`
      : '';
    return `
      <tr ${attrs}>
        <td class="num">${i + 1}</td>
        <td class="col-name"><b>${esc(x.client)}</b></td>
        <td class="col-name">${esc(x.branch)}</td>
        <td class="num c-blue">${x.vehCount}</td>
        <td class="num">${x.trips}</td>
        <td class="num">${fmtKm(x.targetKm)}</td>
        <td class="num c-ok">${fmtKm(x.coveredKm)}</td>
        <td class="num ${x.remainingKm > 0 ? 'c-amber' : 'c-ok'}">${fmtKm(x.remainingKm)}</td>
        <td class="num">${renderKmUtilPill(x.utilPct)}</td>
      </tr>
    `;
  }).join('');
}

function rowMatchesQuery(r, q){
  const s = String(q || '').trim().toLowerCase();
  if(!s) return true;
  const hay = `${r.tripId||''} ${r.vehicle||''} ${r.client||''} ${r.branch||''} ${r.foreman||''} ${r.route||''} ${r.finalTouching||''} ${r.km||''} ${r.delayBand||''} ${r.aiReason||''} ${r.reason||''}`.toLowerCase();
  return s.split(/\s+/).filter(Boolean).every(t => hay.includes(t));
}

function applyBoxSearchInput(inputEl){
  const tbodyId = inputEl.dataset.tbody;
  const tbody = tbodyId ? $(tbodyId) : null;
  if(!tbody) return;
  const q = String(inputEl.value || '').trim().toLowerCase();
  const terms = q ? q.split(/\s+/).filter(Boolean) : [];
  tbody.querySelectorAll('tr').forEach(tr => {
    if(!terms.length){ tr.style.display = ''; return; }
    const txt = tr.textContent.toLowerCase();
    tr.style.display = terms.every(t => txt.includes(t)) ? '' : 'none';
  });
}

function applyAllBoxSearches(){
  document.querySelectorAll('.box-search').forEach(inp => {
    if(inp.dataset.tbody) applyBoxSearchInput(inp);
  });
}

document.querySelectorAll('.box-search').forEach(inp => {
  if(inp.dataset.tbody){
    inp.addEventListener('input', () => applyBoxSearchInput(inp));
  }
});

function groupStats(rows, key){
  const map = {};
  rows.forEach(r => {
    const k = r[key] || 'Unknown';
    if(!map[k]) map[k] = { name: k, total: 0, delayed: 0, onTime: 0 };
    map[k].total++;
    if(r.isDelayed) map[k].delayed++;
    else map[k].onTime++;
  });
  return Object.values(map).map(x => ({ ...x, perf: pct(x.onTime, x.total), delayPct: pct(x.delayed, x.total) }));
}

function renderPerfCell(val){
  return `<span class="pill ${val >= 80 ? 'ok' : 'late'}">${val}%</span>`;
}

function renderPerfRows(items, emptyMsg){
  if(!items.length) return `<tr><td colspan="6" class="empty-cell">${emptyMsg}</td></tr>`;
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

function renderFullTabRows(items, emptyMsg, filterKind = ''){
  if(!items.length) return `<tr><td colspan="7" class="empty-cell">${emptyMsg}</td></tr>`;
  const activeSel = filterKind === 'client'
    ? selectedClientFilter.trim().toLowerCase()
    : (filterKind === 'branch' ? selectedBranchFilter.trim().toLowerCase() : '');
  return items.map(x => {
    const isSel = filterKind && activeSel && activeSel === String(x.name || '').trim().toLowerCase();
    const attrs = filterKind
      ? `class="row-clickable${isSel ? ' row-selected' : ''}" data-${filterKind}="${esc(x.name)}" title="Click to filter raw data below"`
      : '';
    return `
      <tr ${attrs}>
        <td class="col-name"><b>${esc(x.name)}</b></td>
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

function renderRawTripRows(rows, emptyMsg){
  if(!rows.length) return `<tr><td colspan="12" class="empty-cell">${emptyMsg}</td></tr>`;
  return rows.slice(0, MAX_DD_ROWS).map((r, i) => `
    <tr>
      <td class="num">${i+1}</td><td>${esc(r.tripId||'-')}</td><td><b>${esc(r.vehicle)}</b></td>
      <td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td>
      <td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td>
      <td class="col-name">${esc(r.finalTouching||'-')}</td>
      <td class="num">${r.isDelayed ? `<span class="pill late">${esc(r.lateHrs||'Delayed')}</span>` : '-'}</td>
      <td class="num">${r.isDelayed ? `<span class="pill amber">${esc(r.delayBand)}</span>` : '-'}</td>
      <td class="num">${r.isDelayed ? '<span class="pill late">Delay</span>' : '<span class="pill ok">On-Time</span>'}</td>
      <td class="col-name">${esc(r.reason||'-')}</td>
    </tr>
  `).join('');
}

function updateDrawer(rows){
  document.querySelectorAll('.status-box').forEach(btn => {
    const on = activeDrawer && activeDrawer.type === btn.dataset.box;
    btn.classList.toggle('open', Boolean(on));
    const txt = btn.querySelector('.s-toggle-txt');
    if(txt) txt.textContent = on ? 'Hide' : 'View';
  });
  document.querySelectorAll('.band-btn').forEach(btn => {
    const on = activeDrawer && activeDrawer.type === 'band' && activeDrawer.band === btn.dataset.band;
    btn.classList.toggle('open', Boolean(on));
  });

  const drawer = $('statusDrawer');
  if(!activeDrawer){ drawer.classList.add('hidden'); return; }

  let items = [];
  let title = '';
  if(activeDrawer.type === 'closed'){
    items = rows;
    title = `Trip Closed Details (${items.length})`;
    currentDrawerFile = 'Trip_Closed_Details';
  } else if(activeDrawer.type === 'delay'){
    items = rows.filter(r => r.isDelayed);
    title = `Delay Trips Details (${items.length})`;
    currentDrawerFile = 'Delay_Trips_Details';
  } else if(activeDrawer.type === 'band'){
    items = rows.filter(r => r.isDelayed && r.delayBand === activeDrawer.band);
    title = `Delay Band: ${activeDrawer.band} (${items.length} trips)`;
    currentDrawerFile = `Delay_${activeDrawer.band.replace(/[^a-zA-Z0-9]+/g,'_')}`;
  }

  currentDrawerRows = items;
  $('drawerTitle').textContent = title;
  if(!items.length){
    $('drawerBody').innerHTML = `<tr><td colspan="12" class="empty-cell">No trips found in this selection</td></tr>`;
    $('drawerNote').textContent = '';
  } else {
    $('drawerBody').innerHTML = items.slice(0, MAX_DD_ROWS).map((r, i) => `
      <tr>
        <td class="num">${i+1}</td><td>${esc(r.tripId || '-')}</td><td><b>${esc(r.vehicle)}</b></td>
        <td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td>
        <td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td>
        <td class="col-name">${esc(r.finalTouching || '-')}</td>
        <td class="num">${r.km > 0 ? fmtKm(r.km) : '-'}</td>
        <td class="num">${r.isDelayed ? `<span class="pill late">${esc(r.lateHrs || 'Delayed')}</span>` : '<span class="pill ok">On-Time</span>'}</td>
        <td class="num">${r.isDelayed ? `<span class="pill amber">${esc(r.delayBand)}</span>` : '-'}</td>
        <td class="col-name">${esc(r.reason || '-')}</td>
      </tr>
    `).join('');
    $('drawerNote').textContent = items.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${items.length} trips` : '';
  }
  drawer.classList.remove('hidden');
  applyBoxSearchInput($('srch-drawer'));
}

function renderArrivalReport(baseRows, noMatchMsg){
  const dateFiltered = baseRows.filter(r => {
    const d = getRowArrivalDate(r);
    if(arrFromDate && (!d || d < arrFromDate)) return false;
    if(arrToDate && (!d || d > arrToDate)) return false;
    return true;
  });

  const map = {};
  dateFiltered.forEach(r => {
    const d = getRowArrivalDate(r) || 'Unknown';
    if(!map[d]) map[d] = { iso: d, name: isoToDisplay(d), total: 0, onTime: 0, delayed: 0 };
    map[d].total++;
    if(r.isDelayed) map[d].delayed++;
    else map[d].onTime++;
  });
  const dateStats = Object.values(map)
    .map(x => ({ ...x, perf: pct(x.onTime, x.total), delayPct: pct(x.delayed, x.total) }))
    .sort((a, b) => b.iso.localeCompare(a.iso));

  const rawRows = arrSelectedDate
    ? dateFiltered.filter(r => (getRowArrivalDate(r) || 'Unknown') === arrSelectedDate)
    : dateFiltered;
  lastArrivalRows = rawRows;

  $('arrivalFilterInfo').textContent = arrSelectedDate
    ? `${dateStats.length} dates · Selected: ${isoToDisplay(arrSelectedDate)} (${rawRows.length} trips)`
    : `${dateStats.length} dates · ${dateFiltered.length} trips`;

  $('arrivalSummaryTable').innerHTML = dateStats.map(x => `
    <tr class="row-clickable${arrSelectedDate === x.iso ? ' row-selected' : ''}" data-arrdate="${esc(x.iso)}" title="Click to filter raw data for ${esc(x.name)}">
      <td class="col-name"><b>${esc(x.name)}</b></td>
      <td class="num c-blue">${x.total}</td>
      <td class="num c-ok">${x.onTime}</td>
      <td class="num c-ok">${x.perf}%</td>
      <td class="num c-late">${x.delayed}</td>
      <td class="num c-late">${x.delayPct}%</td>
      <td class="num">${renderPerfCell(x.perf)}</td>
    </tr>
  `).join('') || `<tr><td colspan="7" class="empty-cell">${noMatchMsg}</td></tr>`;

  $('arrivalRawCount').textContent = `(${rawRows.length} trips)`;
  $('arrivalRawTable').innerHTML = rawRows.slice(0, MAX_DD_ROWS).map((r, i) => `
    <tr>
      <td class="num">${i+1}</td><td>${esc(r.tripId||'-')}</td><td><b>${esc(r.vehicle)}</b></td>
      <td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td>
      <td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td>
      <td class="col-name">${esc(r.finalTouching||'-')}</td>
      <td class="num">${esc(isoToDisplay(getRowArrivalDate(r)))}</td>
      <td class="num">${r.isDelayed ? `<span class="pill late">${esc(r.lateHrs||'Delayed')}</span>` : '-'}</td>
      <td class="num">${r.isDelayed ? `<span class="pill amber">${esc(r.delayBand)}</span>` : '-'}</td>
      <td class="num">${r.isDelayed ? '<span class="pill late">Delay</span>' : '<span class="pill ok">On-Time</span>'}</td>
      <td class="col-name">${esc(r.reason||'-')}</td>
    </tr>
  `).join('') || `<tr><td colspan="13" class="empty-cell">${noMatchMsg}</td></tr>`;
  $('arrivalRawNote').textContent = rawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${rawRows.length} trips` : '';
}

function buildGroupRemovalStats(rows, key){
  const grpVeh = {};
  rows.forEach(r => {
    const g = r[key] || 'Unknown';
    const v = r.vehicle || 'Unassigned';
    if(!grpVeh[g]) grpVeh[g] = {};
    if(grpVeh[g][v] === undefined) grpVeh[g][v] = 0;
    if(r.isDelayed) grpVeh[g][v]++;
  });
  return Object.entries(grpVeh).map(([name, vmap]) => {
    const counts = Object.values(vmap);
    const totalDrv = counts.length;
    const rem = counts.filter(c => c >= 3).length;
    const warn = counts.filter(c => c === 2).length;
    const watch = counts.filter(c => c === 1).length;
    const good = counts.filter(c => c === 0).length;
    return { name, totalDrv, rem, warn, watch, good, remPct: pct(rem, totalDrv) };
  }).sort((a, b) => b.rem - a.rem || b.warn - a.warn || b.totalDrv - a.totalDrv);
}

function renderRemovalTable(tbodyId, cntId, items, kind, emptyMsg){
  $(cntId).textContent = items.length ? `(${items.length})` : '';
  if(!items.length){
    $(tbodyId).innerHTML = `<tr><td colspan="7" class="empty-cell">${emptyMsg}</td></tr>`;
    return;
  }
  $(tbodyId).innerHTML = items.map(x => {
    const isSel = selectedActionGroup && selectedActionGroup.kind === kind && selectedActionGroup.value === x.name;
    return `
      <tr class="row-clickable${isSel ? ' row-selected' : ''}" data-remkind="${kind}" data-remval="${esc(x.name)}" title="Click to filter raw data below">
        <td class="col-name"><b>${esc(x.name)}</b></td>
        <td class="num c-blue">${x.totalDrv}</td>
        <td class="num">${x.rem > 0 ? `<span class="pill late">${x.rem}</span>` : '0'}</td>
        <td class="num">${x.warn > 0 ? `<span class="pill amber">${x.warn}</span>` : '0'}</td>
        <td class="num">${x.watch > 0 ? `<span class="pill blue">${x.watch}</span>` : '0'}</td>
        <td class="num c-ok">${x.good}</td>
        <td class="num"><span class="pill ${x.rem > 0 ? 'late' : 'ok'}">${x.remPct}%</span></td>
      </tr>
    `;
  }).join('');
}

function renderActionPlan(rows, noMatchMsg){
  const stats = groupStats(rows, 'vehicle')
    .map(x => {
      let cat = 'good', badge = 'Good', pillCls = 'ok', rec = 'On-time track — maintain schedule';
      if(x.delayed >= 3){
        cat = 'remove'; badge = 'Need to Remove'; pillCls = 'late'; rec = '3+ delays — remove / replace driver';
      } else if(x.delayed === 2){
        cat = 'warn'; badge = 'Warning (2 Times)'; pillCls = 'amber'; rec = '2 delays — final warning & GPS tracking';
      } else if(x.delayed === 1){
        cat = 'watch'; badge = 'Watch (1 Delay)'; pillCls = 'blue'; rec = '1 delay — counseling & root-cause check';
      }
      return { ...x, cat, badge, pillCls, rec };
    })
    .sort((a, b) => b.delayed - a.delayed || b.total - a.total);

  $('actRemoveCnt').textContent = stats.filter(x => x.cat === 'remove').length;
  $('actWarnCnt').textContent = stats.filter(x => x.cat === 'warn').length;
  $('actWatchCnt').textContent = stats.filter(x => x.cat === 'watch').length;
  $('actGoodCnt').textContent = stats.filter(x => x.cat === 'good').length;

  document.querySelectorAll('.action-kpi').forEach(btn => {
    btn.classList.toggle('active', selectedActionCat === btn.dataset.act);
  });

  renderRemovalTable('remClientTable', 'remClientCnt', buildGroupRemovalStats(rows, 'client'), 'client', noMatchMsg);
  renderRemovalTable('remBranchTable', 'remBranchCnt', buildGroupRemovalStats(rows, 'branch'), 'branch', noMatchMsg);
  renderRemovalTable('remForemanTable', 'remForemanCnt', buildGroupRemovalStats(rows, 'foreman'), 'foreman', noMatchMsg);

  const shownStats = selectedActionCat ? stats.filter(x => x.cat === selectedActionCat) : stats;
  $('actionPlanCount').textContent = selectedActionCat
    ? `(${shownStats.length} drivers/vehicles · filtered)`
    : `(${shownStats.length} drivers/vehicles)`;

  $('actionPlanTable').innerHTML = shownStats.map((x, i) => {
    const isSel = selectedActionVehicle && selectedActionVehicle === x.name;
    return `
      <tr class="row-clickable${isSel ? ' row-selected' : ''}" data-actveh="${esc(x.name)}" title="Click to view raw trip data">
        <td class="num">${i + 1}</td><td class="col-name"><b>${esc(x.name)}</b></td>
        <td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td>
        <td class="num c-late"><b>${x.delayed}</b></td><td class="num c-late">${x.delayPct}%</td>
        <td class="num"><span class="pill ${x.pillCls}">${x.badge}</span></td><td class="col-name">${x.rec}</td>
      </tr>
    `;
  }).join('') || `<tr><td colspan="8" class="empty-cell">${noMatchMsg}</td></tr>`;

  let rawRows = rows;
  let filterLabel = '';
  if(selectedActionVehicle){
    rawRows = rows.filter(r => r.vehicle === selectedActionVehicle);
    filterLabel = selectedActionVehicle;
  } else if(selectedActionGroup){
    rawRows = rows.filter(r => String(r[selectedActionGroup.kind] || 'Unknown') === selectedActionGroup.value);
    filterLabel = `${selectedActionGroup.kind.toUpperCase()}: ${selectedActionGroup.value}`;
  } else if(selectedActionCat){
    const allowed = new Set(shownStats.map(x => x.name));
    rawRows = rows.filter(r => allowed.has(r.vehicle));
    filterLabel = selectedActionCat.toUpperCase();
  }
  lastActionRawRows = rawRows;

  $('actionRawCount').textContent = filterLabel ? `(${rawRows.length} trips · ${filterLabel})` : `(${rawRows.length} trips)`;
  $('actionRawTable').innerHTML = renderRawTripRows(rawRows, noMatchMsg);
  $('actionRawNote').textContent = rawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${rawRows.length} trips` : '';
}

document.querySelectorAll('.action-kpi').forEach(btn => {
  btn.addEventListener('click', () => {
    const cat = btn.dataset.act || '';
    selectedActionCat = (selectedActionCat === cat) ? '' : cat;
    selectedActionVehicle = '';
    selectedActionGroup = null;
    renderActionPlan(allRows, 'No data uploaded');
    applyAllBoxSearches();
  });
});

['remClientTable', 'remBranchTable', 'remForemanTable'].forEach(tid => {
  $(tid).addEventListener('click', e => {
    const tr = e.target.closest('tr[data-remkind]');
    if(!tr) return;
    const kind = tr.dataset.remkind;
    const value = tr.dataset.remval;
    if(selectedActionGroup && selectedActionGroup.kind === kind && selectedActionGroup.value === value){
      selectedActionGroup = null;
    } else {
      selectedActionGroup = { kind, value };
      selectedActionVehicle = '';
    }
    renderActionPlan(allRows, 'No data uploaded');
    applyAllBoxSearches();
    $('actionRawCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  });
});

$('actionPlanTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-actveh]');
  if(!tr) return;
  const v = tr.dataset.actveh || '';
  selectedActionVehicle = (selectedActionVehicle === v) ? '' : v;
  selectedActionGroup = null;
  renderActionPlan(allRows, 'No data uploaded');
  applyAllBoxSearches();
  if(selectedActionVehicle){ $('actionRawCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' }); }
});

function renderAIAnalysis(){
  const delayRows = allRows.filter(r => r.isDelayed);
  const totalDelay = delayRows.length;

  const map = {};
  delayRows.forEach(r => {
    const word = r.aiReason || classifyOneWord(r.reason);
    if(!map[word]) map[word] = { word, count: 0, hrsSum: 0, sample: r.reason || '-' };
    map[word].count++;
    map[word].hrsSum += Number(r.lateHrsFloat || 0);
  });

  const list = Object.values(map)
    .map(x => ({ ...x, share: pct(x.count, totalDelay), avgHrs: x.count ? Math.round((x.hrsSum / x.count) * 10) / 10 : 0 }))
    .sort((a, b) => b.count - a.count);

  const topReason = list.length ? `${list[0].word} (${list[0].count})` : '—';
  $('aiSummaryStats').innerHTML = `
    <span>Analyzed Delays: <b style="color:#dc2626">${totalDelay}</b></span>
    <span>Unique Reasons: <b style="color:#2563eb">${list.length}</b></span>
    <span>Top Reason: <b style="color:#6d28d9">${esc(topReason)}</b></span>
  `;

  $('aiReasonCnt').textContent = `(${list.length} reasons)`;
  $('aiReasonTable').innerHTML = list.map((x, i) => {
    const isSel = selectedAIReason === x.word;
    return `
      <tr class="row-clickable${isSel ? ' row-selected' : ''}" data-aireason="${esc(x.word)}" title="Click to filter raw remarks for ${esc(x.word)}">
        <td class="num">${i + 1}</td>
        <td class="col-name"><span class="pill purple">${esc(x.word)}</span></td>
        <td class="num c-late"><b>${x.count}</b></td>
        <td class="num">${x.share}%</td>
        <td class="num">${x.avgHrs} hrs</td>
        <td class="col-name">${esc(String(x.sample || '-').slice(0, 75))}</td>
      </tr>
    `;
  }).join('') || `<tr><td colspan="6" class="empty-cell">No delayed remarks to analyze</td></tr>`;

  const rawRows = selectedAIReason
    ? delayRows.filter(r => (r.aiReason || classifyOneWord(r.reason)) === selectedAIReason)
    : delayRows;
  lastAIRawRows = rawRows;

  $('aiRawCount').textContent = selectedAIReason ? `(${rawRows.length} trips · ${selectedAIReason})` : `(${rawRows.length} delayed trips)`;
  $('aiRawTable').innerHTML = rawRows.slice(0, MAX_DD_ROWS).map((r, i) => `
    <tr>
      <td class="num">${i + 1}</td>
      <td class="num"><span class="pill purple">${esc(r.aiReason || classifyOneWord(r.reason))}</span></td>
      <td>${esc(r.tripId || '-')}</td><td><b>${esc(r.vehicle)}</b></td>
      <td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td>
      <td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td>
      <td class="num"><span class="pill late">${esc(r.lateHrs || 'Delayed')}</span></td>
      <td class="num"><span class="pill amber">${esc(r.delayBand)}</span></td>
      <td class="col-name">${esc(r.reason || '-')}</td>
    </tr>
  `).join('') || `<tr><td colspan="11" class="empty-cell">No matching delayed remarks</td></tr>`;
  $('aiRawNote').textContent = rawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${rawRows.length} trips` : '';

  $('aiChartMeta').textContent = `${list.length} categories`;
  const canvas = $('canvas-ai-reasons');
  if(canvas && typeof Chart !== 'undefined'){
    if(chartInstances['ai-reasons']) chartInstances['ai-reasons'].destroy();
    const topChart = list.slice(0, 12);
    chartInstances['ai-reasons'] = new Chart(canvas, {
      type: 'bar',
      data: {
        labels: topChart.map(x => x.word),
        datasets: [{ label: 'Delay Trips', data: topChart.map(x => x.count), backgroundColor: '#7c3aed', borderRadius: 6 }]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        animation: { duration: 1100, easing: 'easeOutQuart' },
        layout: { padding: { top: 18 } },
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true, grace: '15%', ticks: { precision: 0, font: { size: 10 } } }, x: { ticks: { font: { size: 10, weight: 'bold' } } } }
      },
      plugins: [valueLabelPlugin]
    });
  }
  applyBoxSearchInput($('srch-ai-reason'));
  applyBoxSearchInput($('srch-ai-raw'));
}

$('aiReasonTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-aireason]');
  if(!tr) return;
  const w = tr.dataset.aireason || '';
  selectedAIReason = (selectedAIReason === w) ? '' : w;
  renderAIAnalysis();
  if(selectedAIReason){ $('aiRawCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' }); }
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
  const grid = $('chartsGrid');
  if(!grid || grid.dataset.ready) return;
  grid.dataset.ready = '1';
  grid.innerHTML = CHART_DEFS.map(def => `
    <div class="card" id="chart-card-${def.id}">
      <h3 class="section-title">
        <span>${def.title}</span>
        <span class="title-right">
          <span class="badge-count" id="chart-cnt-${def.id}"></span>
          <button type="button" class="dl-mini" onclick="downloadChartExcel('${def.id}')">⬇ Excel</button>
          <button type="button" class="wa-mini" onclick="shareChartWhatsApp('${def.id}')" title="Share on WhatsApp">${WA_ICON_HTML}</button>
            <button type="button" class="mail-mini" onclick="shareChartMail('${def.id}')" title="Share via Mail">${MAIL_ICON_HTML}</button>
        </span>
      </h3>
      <div class="box-search-wrap">
        <svg class="box-search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
        <input type="search" class="box-search" id="chart-srch-${def.id}" data-chart-id="${def.id}" placeholder="${def.placeholder}">
      </div>
      <div class="chart-canvas-wrap"><canvas id="canvas-${def.id}"></canvas></div>
      <div class="chart-footer">
        <span class="badge-count" id="chart-meta-${def.id}"></span>
        <button type="button" class="raw-toggle-btn" id="raw-btn-${def.id}" onclick="toggleChartRaw('${def.id}')">View Raw Data ▼</button>
      </div>
      <div class="chart-raw-drawer hidden" id="chart-raw-${def.id}">
        <div class="tablewrap">
          <table>
            <thead><tr><th class="num">#</th><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th class="col-name">Final Touching</th><th class="num">Late Hrs</th><th class="num">Band</th><th class="num">Status</th><th class="col-name">Remarks</th></tr></thead>
            <tbody id="chart-tbody-${def.id}"></tbody>
          </table>
        </div>
        <div class="dd-note" id="chart-note-${def.id}"></div>
      </div>
    </div>
  `).join('');

  grid.querySelectorAll('input[data-chart-id]').forEach(inp => {
    let t = null;
    inp.addEventListener('input', () => {
      const id = inp.dataset.chartId;
      clearTimeout(t);
      t = setTimeout(() => { chartQueries[id] = inp.value || ''; renderSingleChart(id); }, 90);
    });
  });
}

function toggleChartRaw(id){
  chartRawOpen[id] = !chartRawOpen[id];
  const drawer = $(`chart-raw-${id}`);
  const btn = $(`raw-btn-${id}`);
  if(drawer) drawer.classList.toggle('hidden', !chartRawOpen[id]);
  if(btn){
    btn.classList.toggle('open', Boolean(chartRawOpen[id]));
    btn.textContent = chartRawOpen[id] ? 'Hide Raw Data ▲' : 'View Raw Data ▼';
  }
  if(chartRawOpen[id]) renderChartRawRows(id);
}

function renderChartRawRows(id){
  const cache = chartDataCache[id] || { rawRows: [] };
  const rows = cache.rawRows || [];
  const tbody = $(`chart-tbody-${id}`);
  const note = $(`chart-note-${id}`);
  if(!tbody) return;
  tbody.innerHTML = renderRawTripRows(rows, 'No matching trips');
  if(note) note.textContent = rows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${rows.length} trips` : '';
}

function downloadChartExcel(id){
  const cache = chartDataCache[id];
  if(!cache) return;
  exportTwoSheetExcel(cache.summaryAOA, rawRowsToAOA(cache.rawRows), `Chart_${id}`);
}

function renderSingleChart(id){
  const def = CHART_DEFS.find(d => d.id === id);
  if(!def) return;
  const q = chartQueries[id] || '';
  const filtered = q.trim() ? allRows.filter(r => rowMatchesQuery(r, q)) : allRows;

  let labels = [], onTimeData = [], delayData = [], summaryAOA = [], rawRows = filtered, metaText = '';

  if(def.type === 'doughnut'){
    const delayed = filtered.filter(r => r.isDelayed).length;
    const onTime = filtered.length - delayed;
    labels = ['On-Time', 'Delay'];
    onTimeData = [onTime, delayed];
    summaryAOA = [['Metric','Trips','Percentage'],['On-Time', onTime, `${pct(onTime, filtered.length)}%`],['Delay', delayed, `${pct(delayed, filtered.length)}%`]];
    metaText = `Total: ${filtered.length} | Perf: ${pct(onTime, filtered.length)}%`;
    $(`chart-cnt-${id}`).textContent = `${filtered.length} trips`;
  } else if(def.type === 'band'){
    const dRows = filtered.filter(r => r.isDelayed);
    rawRows = dRows;
    labels = BAND_ORDER;
    delayData = BAND_ORDER.map(b => dRows.filter(r => r.delayBand === b).length);
    summaryAOA = [['Delay Band','Trips','% of Delay'], ...BAND_ORDER.map((b, i) => [b, delayData[i], `${pct(delayData[i], dRows.length)}%`])];
    metaText = `Delay Trips: ${dRows.length}`;
    $(`chart-cnt-${id}`).textContent = `${dRows.length} delays`;
  } else if(def.type === 'arrival'){
    const map = {};
    filtered.forEach(r => {
      const d = getRowArrivalDate(r) || 'Unknown';
      if(!map[d]) map[d] = { iso: d, name: isoToDisplay(d), onTime: 0, delayed: 0, total: 0 };
      map[d].total++;
      if(r.isDelayed) map[d].delayed++;
      else map[d].onTime++;
    });
    const list = Object.values(map).sort((a, b) => a.iso.localeCompare(b.iso)).slice(-20);
    labels = list.map(x => x.name);
    onTimeData = list.map(x => x.onTime);
    delayData = list.map(x => x.delayed);
    summaryAOA = [['Arrival Date','Total','On-Time','Delay','Perf %'], ...list.map(x => [x.name, x.total, x.onTime, x.delayed, `${pct(x.onTime, x.total)}%`])];
    metaText = `${list.length} dates shown`;
    $(`chart-cnt-${id}`).textContent = `${filtered.length} trips`;
  } else {
    let list = groupStats(filtered, def.key);
    if(def.topDelay){
      list = list.filter(x => x.delayed > 0).sort((a, b) => b.delayed - a.delayed || b.delayPct - a.delayPct).slice(0, def.topDelay);
      const nameSet = new Set(list.map(x => x.name));
      rawRows = filtered.filter(r => nameSet.has(r[def.key]));
    } else {
      list = list.sort((a, b) => b.total - a.total).slice(0, 12);
    }
    labels = list.map(x => x.name.length > 18 ? x.name.slice(0, 16) + '..' : x.name);
    onTimeData = list.map(x => x.onTime);
    delayData = list.map(x => x.delayed);
    summaryAOA = [['Name','Total','On-Time','Delay','Delay %','Perf %'], ...list.map(x => [x.name, x.total, x.onTime, x.delayed, `${x.delayPct}%`, `${x.perf}%`])];
    metaText = `${list.length} items shown`;
    $(`chart-cnt-${id}`).textContent = `${rawRows.length} trips`;
  }

  chartDataCache[id] = { summaryAOA, rawRows };
  $(`chart-meta-${id}`).textContent = metaText;
  if(chartRawOpen[id]) renderChartRawRows(id);

  const canvas = $(`canvas-${id}`);
  if(!canvas || typeof Chart === 'undefined') return;
  if(chartInstances[id]) chartInstances[id].destroy();

  if(def.type === 'doughnut'){
    chartInstances[id] = new Chart(canvas, {
      type: 'doughnut',
      data: { labels, datasets: [{ data: onTimeData, backgroundColor: ['#159a68', '#dc2626'], borderWidth: 2, borderColor: '#fff' }] },
      options: {
        responsive: true, maintainAspectRatio: false,
        animation: { duration: 1100, easing: 'easeOutQuart' },
        plugins: { legend: { position: 'bottom', labels: { font: { size: 11, weight: 'bold' } } } }
      },
      plugins: [valueLabelPlugin]
    });
  } else if(def.type === 'band'){
    chartInstances[id] = new Chart(canvas, {
      type: 'bar',
      data: { labels, datasets: [{ label: 'Delayed Trips', data: delayData, backgroundColor: ['#f59e0b','#f97316','#ef4444','#dc2626','#991b1b'], borderRadius: 6 }] },
      options: {
        responsive: true, maintainAspectRatio: false,
        animation: { duration: 1100, easing: 'easeOutQuart' },
        layout: { padding: { top: 18 } }, plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true, grace: '15%', ticks: { precision: 0, font: { size: 10 } } }, x: { ticks: { font: { size: 10 } } } }
      },
      plugins: [valueLabelPlugin]
    });
  } else {
    chartInstances[id] = new Chart(canvas, {
      type: 'bar',
      data: { labels, datasets: [{ label: 'On-Time', data: onTimeData, backgroundColor: '#159a68', borderRadius: 5 }, { label: 'Delay', data: delayData, backgroundColor: '#dc2626', borderRadius: 5 }] },
      options: {
        responsive: true, maintainAspectRatio: false,
        animation: { duration: 1100, easing: 'easeOutQuart' },
        layout: { padding: { top: 16 } },
        plugins: { legend: { position: 'top', labels: { font: { size: 10.5, weight: 'bold' } } } },
        scales: { x: { stacked: false, ticks: { font: { size: 9.5 } } }, y: { beginAtZero: true, grace: '15%', ticks: { precision: 0, font: { size: 10 } } } }
      },
      plugins: [valueLabelPlugin]
    });
  }
}

function renderAllCharts(){
  initChartsDOM();
  CHART_DEFS.forEach(def => renderSingleChart(def.id));
}

document.querySelectorAll('.status-box').forEach(btn => {
  btn.addEventListener('click', () => {
    const t = btn.dataset.box;
    activeDrawer = (activeDrawer && activeDrawer.type === t) ? null : { type: t };
    updateDrawer(allRows);
  });
});

document.querySelectorAll('.band-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const b = btn.dataset.band;
    activeDrawer = (activeDrawer && activeDrawer.type === 'band' && activeDrawer.band === b) ? null : { type: 'band', band: b };
    updateDrawer(allRows);
  });
});

$('drawerCloseBtn').addEventListener('click', () => { activeDrawer = null; updateDrawer(allRows); });

function render(){
  const statusEl = $('uploadStatus');
  statusEl.textContent = STATUS_TEXT;
  statusEl.className = STATUS_IS_ERR ? 'status-msg err' : 'status-msg';

  const noMatchMsg = 'No data uploaded';
  const rows = allRows;
  const total = rows.length;
  const delayTrips = rows.filter(r => r.isDelayed);
  const delayed = delayTrips.length;
  const onTime = total - delayed;
  const overallPerf = pct(onTime, total);
  const overallDelayPct = pct(delayed, total);

  $('closedCount').textContent = total;
  $('closedPctPill').textContent = total ? `${overallPerf}% OK` : '0%';
  $('closedFoot').textContent = `On-Time: ${onTime} · Delay: ${delayed}`;

  $('delayClosedCount').textContent = delayed;
  $('delayClosedPctPill').textContent = `${overallDelayPct}%`;
  $('delayClosedSub').textContent = total ? `of ${total}` : 'of closed';

  const b01 = delayTrips.filter(r => r.delayBand === '0-1 hrs').length;
  const b12 = delayTrips.filter(r => r.delayBand === '1-2 hrs').length;
  const b25 = delayTrips.filter(r => r.delayBand === '2-5 hrs').length;
  const b510 = delayTrips.filter(r => r.delayBand === '5-10 hrs').length;
  const b10p = delayTrips.filter(r => r.delayBand === '10 Above').length;

  $('b-0-1').textContent = b01; $('bp-0-1').textContent = `${pct(b01, delayed)}%`;
  $('b-1-2').textContent = b12; $('bp-1-2').textContent = `${pct(b12, delayed)}%`;
  $('b-2-5').textContent = b25; $('bp-2-5').textContent = `${pct(b25, delayed)}%`;
  $('b-5-10').textContent = b510; $('bp-5-10').textContent = `${pct(b510, delayed)}%`;
  $('b-10p').textContent = b10p; $('bp-10p').textContent = `${pct(b10p, delayed)}%`;

  updateDrawer(rows);

  $('overallTable').innerHTML = total ? `
    <tr>
      <td class="num c-blue" style="font-size:13px">${total}</td>
      <td class="num c-ok" style="font-size:13px">${onTime}</td>
      <td class="num c-ok">${overallPerf}%</td>
      <td class="num c-late" style="font-size:13px">${delayed}</td>
      <td class="num c-late">${overallDelayPct}%</td>
      <td class="num">${renderPerfCell(overallPerf)}</td>
    </tr>
  ` : `<tr><td colspan="6" class="empty-cell">${noMatchMsg}</td></tr>`;

  const clients = groupStats(rows, 'client').sort((a,b) => b.total - a.total);
  const branches = groupStats(rows, 'branch').sort((a,b) => b.total - a.total);
  const foremen = groupStats(rows, 'foreman').sort((a,b) => b.total - a.total);
  const vehicles = groupStats(rows, 'vehicle');
  const routes = groupStats(rows, 'route');

  $('dashClientCount').textContent = clients.length ? `${clients.length}` : '';
  $('dashClientTable').innerHTML = renderPerfRows(clients, noMatchMsg);

  $('dashBranchCount').textContent = branches.length ? `Controlling Staff · ${branches.length}` : '';
  $('dashBranchTable').innerHTML = renderPerfRows(branches, noMatchMsg);

  $('dashForemanCount').textContent = foremen.length ? `${foremen.length}` : '';
  $('dashForemanTable').innerHTML = renderPerfRows(foremen, noMatchMsg);

  const top5Vehicles = vehicles.filter(v => v.delayed > 0).sort((a,b) => b.delayed - a.delayed || b.delayPct - a.delayPct).slice(0, 5);
  lastTop5VehicleNames = top5Vehicles.map(v => v.name);
  $('topVehicleTable').innerHTML = top5Vehicles.map((v, i) => `
    <tr><td class="num">${i+1}</td><td class="col-name"><b>${esc(v.name)}</b></td><td class="num c-blue">${v.total}</td><td class="num c-ok">${v.onTime}</td><td class="num c-late">${v.delayed}</td><td class="num c-late">${v.delayPct}%</td><td class="num">${renderPerfCell(v.perf)}</td></tr>
  `).join('') || `<tr><td colspan="7" class="empty-cell">${noMatchMsg}</td></tr>`;

  const top3Routes = routes.filter(r => r.delayed > 0).sort((a,b) => b.delayed - a.delayed || b.delayPct - a.delayPct).slice(0, 3);
  lastTop3RouteNames = top3Routes.map(r => r.name);
  $('topRouteTable').innerHTML = top3Routes.map((r, i) => `
    <tr><td class="num">${i+1}</td><td class="col-name"><b>${esc(r.name)}</b></td><td class="num c-blue">${r.total}</td><td class="num c-ok">${r.onTime}</td><td class="num c-late">${r.delayed}</td><td class="num c-late">${r.delayPct}%</td><td class="num">${renderPerfCell(r.perf)}</td></tr>
  `).join('') || `<tr><td colspan="7" class="empty-cell">${noMatchMsg}</td></tr>`;

  // ---------- Client & Branch Wise KM Summary (Dashboard + Vehicle Utilisation) ----------
  const kmCBStats = buildClientBranchKmStats(rows);
  const kmCBLabel = kmCBStats.length ? `(${kmCBStats.length} client-branch pairs)` : '';
  $('dashKmCBCount').textContent = kmCBLabel;
  $('dashKmCBTable').innerHTML = renderKmCBRows(kmCBStats, noMatchMsg, false);

  const clientRawRows = selectedClientFilter
    ? rows.filter(r => String(r.client || '').trim().toLowerCase() === selectedClientFilter.trim().toLowerCase())
    : rows;
  lastClientRawRows = clientRawRows;

  $('clientCount').textContent = `(${clients.length} clients)`;
  $('clientsTable').innerHTML = renderFullTabRows(clients, noMatchMsg, 'client');
  $('clientRawCount').textContent = selectedClientFilter ? `(${clientRawRows.length} trips · ${selectedClientFilter})` : `(${clientRawRows.length} trips)`;
  $('clientRawTable').innerHTML = renderRawTripRows(clientRawRows, noMatchMsg);
  $('clientRawNote').textContent = clientRawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${clientRawRows.length} trips` : '';

  const branchRawRows = selectedBranchFilter
    ? rows.filter(r => String(r.branch || '').trim().toLowerCase() === selectedBranchFilter.trim().toLowerCase())
    : rows;
  lastBranchRawRows = branchRawRows;

  $('branchCount').textContent = `(Controlling Staff · ${branches.length})`;
  $('branchesTable').innerHTML = renderFullTabRows(branches, noMatchMsg, 'branch');
  $('branchRawCount').textContent = selectedBranchFilter ? `(${branchRawRows.length} trips · ${selectedBranchFilter})` : `(${branchRawRows.length} trips)`;
  $('branchRawTable').innerHTML = renderRawTripRows(branchRawRows, noMatchMsg);
  $('branchRawNote').textContent = branchRawRows.length > MAX_DD_ROWS ? `Showing first ${MAX_DD_ROWS} of ${branchRawRows.length} trips` : '';

  const delayCBStats = buildClientBranchDelayStats(rows);
  $('delayCBCount').textContent = `(${delayCBStats.length} client-branch pairs)`;
  $('delayCBTable').innerHTML = delayCBStats.map((x, i) => {
    const isSel = selectedDelayCB && selectedDelayCB.client === x.client && selectedDelayCB.branch === x.branch;
    return `
      <tr class="row-clickable${isSel ? ' row-selected' : ''}" data-cbclient="${esc(x.client)}" data-cbbranch="${esc(x.branch)}" title="Click to filter delayed trips below">
        <td class="num">${i + 1}</td><td class="col-name"><b>${esc(x.client)}</b></td>
        <td class="col-name">${esc(x.branch)}</td><td class="num c-blue">${x.total}</td>
        <td class="num c-ok">${x.onTime}</td><td class="num"><span class="pill late">${x.delayed}</span></td>
        <td class="num c-late">${x.delayPct}%</td><td class="num">${x.avgHrs} hrs</td>
      </tr>
    `;
  }).join('') || `<tr><td colspan="8" class="empty-cell">${noMatchMsg}</td></tr>`;

  const shownDelayTrips = selectedDelayCB
    ? delayTrips.filter(r => (r.client || 'Unknown') === selectedDelayCB.client && (r.branch || 'Unknown') === selectedDelayCB.branch)
    : delayTrips;
  lastDelayCBRows = shownDelayTrips;

  $('delayCount').textContent = selectedDelayCB
    ? `(${shownDelayTrips.length} delayed trips · ${selectedDelayCB.client} / ${selectedDelayCB.branch})`
    : `(${shownDelayTrips.length} delayed trips)`;
  $('delaysTable').innerHTML = shownDelayTrips.slice(0, MAX_DD_ROWS).map(r => `
    <tr>
      <td>${esc(r.tripId||'-')}</td><td><b>${esc(r.vehicle)}</b></td>
      <td class="col-name">${esc(r.client)}</td><td class="col-name">${esc(r.branch)}</td>
      <td class="col-name">${esc(r.foreman)}</td><td class="col-name">${esc(r.route)}</td>
      <td class="col-name">${esc(r.finalTouching||'-')}</td>
      <td class="num"><span class="pill late">${esc(r.lateHrs||'Delayed')}</span></td>
      <td class="num"><span class="pill amber">${esc(r.delayBand)}</span></td>
      <td class="col-name">${esc(r.reason||'-')}</td>
    </tr>
  `).join('') || `<tr><td colspan="10" class="empty-cell">${noMatchMsg}</td></tr>`;

  // Populate Route Performance Client & Branch dropdowns
  const rcSel = $('routeClientFilter');
  const rbSel = $('routeBranchFilter');
  if(rcSel){
    const prevC = selectedRouteClient;
    const cList = [...new Set(rows.map(r => r.client || 'Unknown'))].sort();
    rcSel.innerHTML = '<option value="">All Clients</option>' + cList.map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('');
    rcSel.value = cList.includes(prevC) ? prevC : '';
    selectedRouteClient = rcSel.value;
  }
  if(rbSel){
    const prevB = selectedRouteBranch;
    const bList = [...new Set(rows.map(r => r.branch || 'Unknown'))].sort();
    rbSel.innerHTML = '<option value="">All Branches</option>' + bList.map(b => `<option value="${esc(b)}">${esc(b)}</option>`).join('');
    rbSel.value = bList.includes(prevB) ? prevB : '';
    selectedRouteBranch = rbSel.value;
  }

  // Populate Dashboard Escalation Alert Branch dropdown & offender stats
  const abSel = $('alertBranchSelect');
  if(abSel){
    const prevAB = abSel.value;
    const bListAlert = [...new Set(rows.map(r => r.branch || 'Unknown'))].sort();
    abSel.innerHTML = '<option value="">All Branches</option>' + bListAlert.map(b => `<option value="${esc(b)}">${esc(b)}</option>`).join('');
    abSel.value = bListAlert.includes(prevAB) ? prevAB : '';
  }
  updateEscalationAlertUI();

  const routeFilteredRows = rows.filter(r => {
    if(selectedRouteClient && (r.client || 'Unknown') !== selectedRouteClient) return false;
    if(selectedRouteBranch && (r.branch || 'Unknown') !== selectedRouteBranch) return false;
    return true;
  });
  lastRouteFilteredRows = routeFilteredRows;
  const filteredRoutes = groupStats(routeFilteredRows, 'route').sort((a,b) => b.total - a.total);
  const rfTags = [];
  if(selectedRouteClient) rfTags.push(selectedRouteClient);
  if(selectedRouteBranch) rfTags.push(selectedRouteBranch);
  $('routeCount').textContent = rfTags.length
    ? `(${filteredRoutes.length} routes · ${rfTags.join(' / ')})`
    : `(${filteredRoutes.length})`;
  $('routesTable').innerHTML = renderFullTabRows(filteredRoutes, noMatchMsg);

  renderArrivalReport(rows, noMatchMsg);
  renderActionPlan(rows, noMatchMsg);

  // ---------- Vehicle Utilisation Tab (14,000 KM Target + Client & Branch Filter) ----------
  $('utilKmCBCount').textContent = kmCBLabel;
  $('utilKmCBTable').innerHTML = renderKmCBRows(kmCBStats, noMatchMsg, true);

  const utilBaseRows = selectedUtilCB
    ? rows.filter(r => (r.client || 'Unknown') === selectedUtilCB.client && (r.branch || 'Unknown') === selectedUtilCB.branch)
    : rows;
  lastUtilCBRows = utilBaseRows;

  const vehKmStats = buildVehicleKmStats(utilBaseRows);
  const totalVeh = vehKmStats.length;
  const totalTargetKm = totalVeh * KM_TARGET;
  const totalCoveredKm = Math.round(vehKmStats.reduce((s, v) => s + v.coveredKm, 0) * 10) / 10;
  const totalRemainKm = Math.max(0, Math.round((totalTargetKm - totalCoveredKm) * 10) / 10);
  const achievedVeh = vehKmStats.filter(v => v.coveredKm >= KM_TARGET).length;
  const overallUtilPct = pct(totalCoveredKm, totalTargetKm);
  const avgKm = totalVeh ? Math.round((totalCoveredKm / totalVeh) * 10) / 10 : 0;

  $('kmTotalVeh').textContent = totalVeh;
  $('kmTotalTarget').textContent = `${fmtKm(totalTargetKm)} km`;
  $('kmTotalCovered').textContent = `${fmtKm(totalCoveredKm)} km`;
  $('kmAvgPerVeh').textContent = `Avg: ${fmtKm(avgKm)} km / vehicle`;
  $('kmTotalRemain').textContent = `${fmtKm(totalRemainKm)} km`;
  $('kmAchievedCnt').textContent = `Target Achieved: ${achievedVeh} / ${totalVeh} veh`;
  $('kmOverallUtilPct').textContent = `${overallUtilPct}%`;

  $('vehicleCount').textContent = selectedUtilCB
    ? `(${totalVeh} vehicles · ${selectedUtilCB.client} / ${selectedUtilCB.branch})`
    : `(${totalVeh} vehicles · Target 14,000 km)`;

  $('utilisationTable').innerHTML = vehKmStats.map(v => {
    const isSel = selectedUtilVehicle && selectedUtilVehicle === v.name;
    return `
      <tr class="row-clickable${isSel ? ' row-selected' : ''}" data-utilveh="${esc(v.name)}" title="Click to view route-wise KM for ${esc(v.name)}">
        <td class="col-name"><b>${esc(v.name)}</b></td>
        <td class="col-name">${esc(v.client)}</td>
        <td class="col-name">${esc(v.branch)}</td>
        <td class="num c-blue">${v.routeCount}</td>
        <td class="num c-blue">${v.total}</td>
        <td class="num c-ok">${v.onTime}</td>
        <td class="num c-late">${v.delayed}</td>
        <td class="num">${fmtKm(v.targetKm)}</td>
        <td class="num c-ok"><b>${fmtKm(v.coveredKm)}</b></td>
        <td class="num ${v.remainingKm > 0 ? 'c-amber' : 'c-ok'}">${fmtKm(v.remainingKm)}</td>
        <td class="num">${renderKmUtilPill(v.utilPct)}</td>
        <td class="num">${renderPerfCell(v.perf)}</td>
      </tr>
    `;
  }).join('') || `<tr><td colspan="12" class="empty-cell">${noMatchMsg}</td></tr>`;

  const routeKmBaseRows = selectedUtilVehicle
    ? utilBaseRows.filter(r => (r.vehicle || 'Unassigned') === selectedUtilVehicle)
    : utilBaseRows;
  lastUtilRouteRows = routeKmBaseRows;
  const vehRouteStats = buildVehicleRouteKmStats(routeKmBaseRows);
  const routeKmSum = Math.round(vehRouteStats.reduce((s, x) => s + x.totalKm, 0) * 10) / 10;
  $('vehRouteKmCount').textContent = selectedUtilVehicle
    ? `(${vehRouteStats.length} routes · ${selectedUtilVehicle} · Total: ${fmtKm(routeKmSum)} km)`
    : `(${vehRouteStats.length} vehicle-route pairs · Total: ${fmtKm(routeKmSum)} km)`;
  $('vehRouteKmTable').innerHTML = vehRouteStats.map((x, i) => `
    <tr>
      <td class="num">${i + 1}</td>
      <td class="col-name"><b>${esc(x.vehicle)}</b></td>
      <td class="col-name">${esc(x.route)}</td>
      <td class="col-name">${esc(x.client)}</td>
      <td class="col-name">${esc(x.branch)}</td>
      <td class="num c-blue">${x.trips}</td>
      <td class="num">${fmtKm(x.avgKm)}</td>
      <td class="num c-ok"><b>${fmtKm(x.totalKm)}</b></td>
    </tr>
  `).join('') || `<tr><td colspan="8" class="empty-cell">${noMatchMsg}</td></tr>`;

  renderDailyBrief();
  applyAllBoxSearches();
}

$('clientsTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-client]');
  if(!tr) return;
  const name = tr.dataset.client || '';
  selectedClientFilter = (selectedClientFilter.trim().toLowerCase() === name.trim().toLowerCase()) ? '' : name;
  render();
});

$('branchesTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-branch]');
  if(!tr) return;
  const name = tr.dataset.branch || '';
  selectedBranchFilter = (selectedBranchFilter.trim().toLowerCase() === name.trim().toLowerCase()) ? '' : name;
  render();
});

$('delayCBTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-cbclient]');
  if(!tr) return;
  const client = tr.dataset.cbclient || '';
  const branch = tr.dataset.cbbranch || '';
  if(selectedDelayCB && selectedDelayCB.client === client && selectedDelayCB.branch === branch){
    selectedDelayCB = null;
  } else {
    selectedDelayCB = { client, branch };
  }
  render();
});

$('utilKmCBTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-ukmclient]');
  if(!tr) return;
  const client = tr.dataset.ukmclient || '';
  const branch = tr.dataset.ukmbranch || '';
  if(selectedUtilCB && selectedUtilCB.client === client && selectedUtilCB.branch === branch){
    selectedUtilCB = null;
  } else {
    selectedUtilCB = { client, branch };
  }
  selectedUtilVehicle = '';
  render();
});

$('utilisationTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-utilveh]');
  if(!tr) return;
  const v = tr.dataset.utilveh || '';
  selectedUtilVehicle = (selectedUtilVehicle === v) ? '' : v;
  render();
  if(selectedUtilVehicle){ $('vehRouteKmCard').scrollIntoView({ behavior: 'smooth', block: 'nearest' }); }
});

function updateEscalationAlertUI(){
  const branchSel = $('alertBranchSelect') ? $('alertBranchSelect').value : '';
  const targetRows = branchSel ? allRows.filter(r => (r.branch || 'Unknown') === branchSel) : allRows;
  const offenders = groupStats(targetRows, 'vehicle')
    .filter(v => v.delayed >= 3)
    .sort((a, b) => b.delayed - a.delayed);
  if($('alertOffenderBadge')){
    $('alertOffenderBadge').textContent = `${offenders.length} दोहराव चालक (3+ विलंब)`;
  }
  if($('alertOffenderList')){
    $('alertOffenderList').textContent = offenders.length
      ? `दोहराव विलंब वाहन (3+ विलंब): ${offenders.slice(0, 6).map(v => `${v.name} (${v.delayed})`).join(', ')}${offenders.length > 6 ? ` +${offenders.length - 6} अधिक` : ''}`
      : 'दोहराव विलंब वाहन (3+ विलंब): वर्तमान चयन में कोई नहीं';
  }
}

let briefFromDate = '';
let briefToDate = '';
let briefBranchFilter = '';
let mediaRecorderRef = null;
let audioChunksRef = [];

function renderDailyBrief(){
  if(!$('briefScriptBox')) return;

  // Populate Branch dropdown
  const bfSel = $('briefBranchFilter');
  if(bfSel){
    const prevB = briefBranchFilter;
    const bList = [...new Set(allRows.map(r => r.branch || 'Unknown'))].sort();
    bfSel.innerHTML = '<option value="">सभी ब्रांच (All Branches)</option>' + bList.map(b => `<option value="${esc(b)}">${esc(b)}</option>`).join('');
    bfSel.value = bList.includes(prevB) ? prevB : '';
    briefBranchFilter = bfSel.value;
  }

  const filtered = allRows.filter(r => {
    if(briefBranchFilter && (r.branch || 'Unknown') !== briefBranchFilter) return false;
    const d = getRowArrivalDate(r);
    if(briefFromDate && (!d || d < briefFromDate)) return false;
    if(briefToDate && (!d || d > briefToDate)) return false;
    return true;
  });

  const total = filtered.length;
  const delayRows = filtered.filter(r => r.isDelayed);
  const delayed = delayRows.length;
  const onTime = total - delayed;
  const perf = pct(onTime, total);

  const bStats = groupStats(filtered, 'branch').sort((a,b) => b.delayed - a.delayed || b.total - a.total);
  const cStats = groupStats(filtered, 'client').sort((a,b) => b.delayed - a.delayed || b.total - a.total);
  const rStats = groupStats(filtered, 'route').sort((a,b) => b.delayed - a.delayed || b.total - a.total);
  const dStats = buildVehicleKmStats(filtered).sort((a,b) => b.delayed - a.delayed || b.coveredKm - a.coveredKm);

  const breakdownCnt = delayRows.filter(r => ['Breakdown','Tyre'].includes(r.aiReason || classifyOneWord(r.reason))).length;
  const driverIssueCnt = delayRows.filter(r => ['Sleep','NoResponse','LateStart'].includes(r.aiReason || classifyOneWord(r.reason))).length;
  const holdTrafficCnt = delayRows.filter(r => ['Hold','Traffic','Touching'].includes(r.aiReason || classifyOneWord(r.reason))).length;

  if($('briefTripCount')){
    const bTag = briefBranchFilter ? ` · ${briefBranchFilter}` : ' · All Branches';
    $('briefTripCount').textContent = `(${total} ट्रिप · समय पर ${perf}%${bTag})`;
  }

  $('briefBranchTable').innerHTML = bStats.map(x => `
    <tr><td class="col-name"><b>${esc(x.name)}</b></td><td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td><td class="num c-late">${x.delayed}</td><td class="num">${renderPerfCell(x.perf)}</td></tr>
  `).join('') || `<tr><td colspan="5" class="empty-cell">कोई डेटा नहीं</td></tr>`;

  $('briefClientTable').innerHTML = cStats.map(x => `
    <tr><td class="col-name"><b>${esc(x.name)}</b></td><td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td><td class="num c-late">${x.delayed}</td><td class="num">${renderPerfCell(x.perf)}</td></tr>
  `).join('') || `<tr><td colspan="5" class="empty-cell">कोई डेटा नहीं</td></tr>`;

  $('briefDriverTable').innerHTML = dStats.slice(0, 25).map(x => `
    <tr><td class="col-name"><b>${esc(x.name)}</b></td><td class="num c-blue">${x.total}</td><td class="num c-late">${x.delayed}</td><td class="num c-ok">${fmtKm(x.coveredKm)}</td><td class="num">${x.delayed >= 3 ? '<span class="pill late">बदलें / ब्लैकलिस्ट</span>' : (x.delayed === 2 ? '<span class="pill amber">चेतावनी</span>' : '<span class="pill ok">ठीक है</span>')}</td></tr>
  `).join('') || `<tr><td colspan="5" class="empty-cell">कोई डेटा नहीं</td></tr>`;

  $('briefRouteTable').innerHTML = rStats.slice(0, 25).map(x => `
    <tr><td class="col-name"><b>${esc(x.name)}</b></td><td class="num c-blue">${x.total}</td><td class="num c-ok">${x.onTime}</td><td class="num c-late">${x.delayed}</td><td class="num">${renderPerfCell(x.perf)}</td></tr>
  `).join('') || `<tr><td colspan="5" class="empty-cell">कोई डेटा नहीं</td></tr>`;

  const scopeName = briefBranchFilter ? `${briefBranchFilter} ब्रांच` : 'सभी ब्रांच';
  const topBranch = bStats[0] ? `${bStats[0].name} (${bStats[0].delayed} लेट, ${bStats[0].perf}% टाइम पर)` : 'कोई नहीं';
  const topClient = cStats[0] ? `${cStats[0].name} (${cStats[0].perf}% टाइम पर, ${cStats[0].delayed} लेट)` : 'कोई नहीं';
  const topDriver = dStats[0] && dStats[0].delayed > 0 ? `${dStats[0].name} (${dStats[0].delayed} बार लेट)` : 'कोई नहीं';
  const topRoute = rStats[0] && rStats[0].delayed > 0 ? `${rStats[0].name} (${rStats[0].delayed} बार लेट)` : 'कोई नहीं';
  const dateRangeTxt = (briefFromDate || briefToDate)
    ? `${briefFromDate || 'शुरुआत'} से ${briefToDate || 'आज'} तक`
    : 'पूरे डेटा';

  const script = [
    (briefBranchFilter
      ? `Hello ${briefBranchFilter}, आज हम आपकी ब्रांच के ${dateRangeTxt} का पूरा रिपोर्ट एक साथ देखते हैं।`
      : `Hello Team, आज हम सभी ब्रांच के ${dateRangeTxt} का पूरा रिपोर्ट एक साथ देखते हैं।`),
    `कुल ${total} गाड़ियां क्लोज़ हुई हैं, जिसमें से ${onTime} टाइम पर पहुँचीं (${perf}% परफॉर्मेंस) और ${delayed} गाड़ियां लेट हुईं।`,
    `सबसे पहले ध्यान दें: ${topBranch} में सबसे ज़्यादा देरी आई है। क्लाइंट की बात करें तो ${topClient} पर हमें तुरंत फोकस करना होगा।`,
    `ड्राइवर साइड पर ${topDriver} और रूट साइड पर ${topRoute} पर सबसे ज़्यादा दिक्कत दिख रही है।`,
    `कारण समझें: ${breakdownCnt} ट्रिप ब्रेकडाउन या टायर की वजह से लेट हुईं, ${driverIssueCnt} ट्रिप नींद, कॉल न उठाने या लेट स्टार्ट से, और ${holdTrafficCnt} ट्रिप होल्ड या ट्रैफिक की वजह से।`,
    `अब मेरा साफ़ सुझाव — ब्रेकडाउन कम करने के लिए गाड़ी प्लेसमेंट से पहले उसका पूरा चेकअप जरूर करवाएं: टायर, हवा, ब्रेक, बैटरी, कूलेंट और फ्यूल चेक किए बिना कोई गाड़ी रवाना न हो।`,
    `ड्राइवर को निकलने से पहले पूरा रूट अच्छे से गाइड करें — कहाँ टोल है, कहाँ नो-एंट्री लगती है, और कहाँ रुकना है।`,
    `जिस ड्राइवर की 3 या उससे ज़्यादा बार देरी हुई है, उस पर बार-बार रिमाइंडर देने के बजाय तुरंत बदलें या ब्लैकलिस्ट करें। रोज़ सुबह 10 मिनट इस डेटा को देखकर काम करेंगे तो परफॉर्मेंस अपने आप ऊपर जाएगी।`
  ].join('\n');
  $('briefScriptBox').value = script;
}

const ELEVENLABS_AUDIO_B64 = "__ELEVENLABS_AUDIO_B64__";

function speakDailyBrief(){
  const txt = $('briefScriptBox') ? $('briefScriptBox').value : '';
  if(!txt){ return; }
  const audioEl = $('briefElevenAudio');
  if(ELEVENLABS_AUDIO_B64 && audioEl){
    try{
      if('speechSynthesis' in window) window.speechSynthesis.cancel();
      audioEl.src = 'data:audio/mpeg;base64,' + ELEVENLABS_AUDIO_B64;
      audioEl.style.display = 'block';
      audioEl.play();
      $('briefVoiceStatus').textContent = '🔊 Bunty (ElevenLabs) वॉइस चल रही है...';
      audioEl.onended = () => { $('briefVoiceStatus').textContent = '✅ ब्रीफ पूर्ण हुआ।'; };
      return;
    } catch(e){}
  }
  if(!('speechSynthesis' in window)){
    $('briefVoiceStatus').textContent = 'ब्राउज़र में स्पीच सपोर्ट उपलब्ध नहीं है।';
    return;
  }
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(txt);
  utter.lang = 'hi-IN';
  utter.rate = 0.96;
  utter.onstart = () => { $('briefVoiceStatus').textContent = '🔊 ब्रीफ बोला जा रहा है (Browser Hindi fallback)...'; };
  utter.onend = () => { $('briefVoiceStatus').textContent = '✅ ब्रीफ पूर्ण हुआ।'; };
  utter.onerror = () => { $('briefVoiceStatus').textContent = '⚠️ वॉइस प्लेबैक में समस्या आई।'; };
  window.speechSynthesis.speak(utter);
}

function stopDailyBriefSpeech(){
  if('speechSynthesis' in window) window.speechSynthesis.cancel();
  const audioEl = $('briefElevenAudio');
  if(audioEl){ audioEl.pause(); audioEl.currentTime = 0; }
  $('briefVoiceStatus').textContent = '⏹ रोक दिया गया।';
}

function copyDailyBriefText(){
  const txt = $('briefScriptBox') ? $('briefScriptBox').value : '';
  if(!txt) return;
  navigator.clipboard?.writeText(txt).catch(() => {});
  $('briefVoiceStatus').textContent = '📋 स्क्रिप्ट कॉपी हो गई।';
}

function shareDailyBriefWhatsApp(){
  const txt = $('briefScriptBox') ? $('briefScriptBox').value : '';
  if(!txt) return;
  openWhatsAppText(`*Daily Brief Review*\n\n${txt}`, 'briefBranchTable', 'Daily Brief Review');
}

function shareDailyBriefMail(){
  const txt = $('briefScriptBox') ? $('briefScriptBox').value : '';
  if(!txt) return;
  openMailText('Daily Brief — शाखा, ग्राहक, चालक एवं मार्ग समीक्षा', txt);
}

async function recordAndSendBriefVoiceWhatsApp(){
  if(!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === 'undefined'){
    $('briefVoiceStatus').textContent = 'इस ब्राउज़र में माइक्रोफोन रिकॉर्डिंग समर्थित नहीं है; टेक्स्ट व्हाट्सएप खोला जा रहा है।';
    shareDailyBriefWhatsApp();
    return;
  }
  if(mediaRecorderRef && mediaRecorderRef.state === 'recording'){
    mediaRecorderRef.stop();
    return;
  }
  try{
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioChunksRef = [];
    const rec = new MediaRecorder(stream);
    mediaRecorderRef = rec;
    rec.ondataavailable = e => { if(e.data && e.data.size > 0) audioChunksRef.push(e.data); };
    rec.onstop = () => {
      stream.getTracks().forEach(t => t.stop());
      const blob = new Blob(audioChunksRef, { type: 'audio/webm' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Daily_Brief_Voice_Note_${fileStamp()}.webm`;
      document.body.appendChild(a);
      a.click();
      setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 200);
      $('briefVoiceStatus').textContent = '🎤 वॉइस नोट डाउनलोड हो गया — व्हाट्सएप खुल रहा है, फ़ाइल अटैच करके भेजें।';
      openWhatsAppText('कृपया संलग्न वॉइस नोट (Daily Brief Review) सुनें और आवश्यक कार्रवाई करें।');
    };
    rec.start();
    $('briefVoiceStatus').textContent = '🔴 रिकॉर्डिंग जारी है... भेजने के लिए बटन दोबारा दबाएं।';
  } catch(err){
    $('briefVoiceStatus').textContent = 'माइक्रोफोन अनुमति नहीं मिली; टेक्स्ट व्हाट्सएप खोला जा रहा है।';
    shareDailyBriefWhatsApp();
  }
}

$('alertBranchSelect').addEventListener('change', () => updateEscalationAlertUI());
$('routeClientFilter').addEventListener('change', e => { selectedRouteClient = e.target.value; render(); });
$('routeBranchFilter').addEventListener('change', e => { selectedRouteBranch = e.target.value; render(); });
$('routeResetFilterBtn').addEventListener('click', () => {
  selectedRouteClient = '';
  selectedRouteBranch = '';
  $('routeClientFilter').value = '';
  $('routeBranchFilter').value = '';
  render();
});

$('arrFromDate').addEventListener('change', e => { arrFromDate = e.target.value; arrSelectedDate = ''; render(); });
$('arrToDate').addEventListener('change', e => { arrToDate = e.target.value; arrSelectedDate = ''; render(); });
$('arrResetBtn').addEventListener('click', () => {
  arrFromDate = ''; arrToDate = ''; arrSelectedDate = '';
  $('arrFromDate').value = ''; $('arrToDate').value = '';
  render();
});
$('arrivalSummaryTable').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-arrdate]');
  if(!tr) return;
  const d = tr.dataset.arrdate || '';
  arrSelectedDate = (arrSelectedDate === d) ? '' : d;
  render();
});

const sectionMap = {
  dashboard:'dashboard', clients:'clientsSection', branches:'branchesSection',
  delays:'delaysSection', routes:'routesSection', arrivals:'arrivalsSection',
  charts:'chartsSection', actionplan:'actionPlanSection', aianalysis:'aiAnalysisSection',
  utilisation:'utilisationSection',
  dailybrief:'dailyBriefSection'
};
const titleMap = {
  dashboard:'Dashboard', clients:'Client Performance', branches:'Branch Performance',
  delays:'Delay Report', routes:'Route Performance', arrivals:'Arrival Report',
  charts:'Charts — Performance Overview', actionplan:'Action Plan — Warning & Removal',
  aianalysis:'AI Analysis — Delay Remarks', utilisation:'Vehicle Utilisation — Target 14,000 KM',
  dailybrief:'Daily Brief — समीक्षा एवं वॉइस नोट'
};

document.querySelectorAll('.navitem[data-page]').forEach(el => el.addEventListener('click', () => {
  document.querySelectorAll('.navitem').forEach(x => { x.classList.remove('active'); x.classList.remove('nav-pulse'); });
  el.classList.add('active');
  void el.offsetWidth;
  el.classList.add('nav-pulse');
  const page = el.dataset.page;
  Object.values(sectionMap).forEach(id => $(id).classList.add('hidden'));
  const target = $(sectionMap[page]);
  target.classList.remove('hidden');
  target.classList.remove('page-animate'); void target.offsetWidth; target.classList.add('page-animate');
  $('pageTitle').textContent = titleMap[page] || 'Dashboard';
  if(page === 'charts'){ setTimeout(renderAllCharts, 80); }
  else if(page === 'aianalysis'){ setTimeout(renderAIAnalysis, 80); }
  else if(page === 'dailybrief'){ setTimeout(renderDailyBrief, 60); }
}));
$('briefFromDate')?.addEventListener('change', e => { briefFromDate = e.target.value; renderDailyBrief(); });
$('briefToDate')?.addEventListener('change', e => { briefToDate = e.target.value; renderDailyBrief(); });
$('briefBranchFilter')?.addEventListener('change', e => { briefBranchFilter = e.target.value; renderDailyBrief(); });
$('briefResetBtn')?.addEventListener('click', () => {
  briefBranchFilter = ''; briefFromDate = ''; briefToDate = '';
  if($('briefBranchFilter')) $('briefBranchFilter').value = '';
  if($('briefFromDate')) $('briefFromDate').value = '';
  if($('briefToDate')) $('briefToDate').value = '';
  renderDailyBrief();
});

render();
</script>
</body>
</html>
"""

brief_summary_for_voice = (
    f"सुन भाई, मैं बंटी बोल रहा हूँ। {len(rows_to_render)} बंद ट्रिप का डेटा लोड है। "
    "ब्रेकडाउन कम करने के लिए गाड़ी प्लेसमेंट से पहले पूरा चेकअप कराएं, ड्राइवर को रूट अच्छे से गाइड करें, "
    "और 3 या उससे ज़्यादा विलंब वाले ड्राइवर को तुरंत बदलें या ब्लैकलिस्ट करें।"
    if rows_to_render else ""
)
el_audio_b64, _ = generate_elevenlabs_audio_b64(brief_summary_for_voice)

final_html = (
    HTML_TEMPLATE
    .replace("__INITIAL_ROWS_JSON__", rows_json)
    .replace("__INITIAL_STATUS_JSON__", status_json)
    .replace("__INITIAL_STATUS_ERR__", status_is_err_json)
    .replace("__WA_ICON_JSON__", wa_icon_json)
    .replace("__WA_ICON__", WA_SVG_ICON)
    .replace("__MAIL_ICON_JSON__", mail_icon_json)
    .replace("__MAIL_ICON__", MAIL_SVG_ICON)
    .replace("__ELEVENLABS_AUDIO_B64__", el_audio_b64)
)

components.html(final_html, height=1120, scrolling=True)
