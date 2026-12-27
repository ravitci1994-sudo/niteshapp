import csv
import io
import json
import os
import re
import tempfile
import threading
import xml.etree.ElementTree as ET
import zipfile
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
    "late_hrs": ["late hrs", "late hours", "delay hrs", "delay hours"],
    "delay_min": ["delay min", "delay minutes", "delay mins"],
}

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
SCHEMA_VERSION = 2
SHARED_BACKUP_PATH = os.path.join(tempfile.gettempdir(), "fleet_dashboard_niteshapp_state_v2.json")
STATE_LOCK = threading.Lock()


def norm(s: object) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[_-]+", " ", str(s if s is not None else "").strip().lower()))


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


def check_delayed(delay: Optional[int], status: str, reason: str, late_hrs: Optional[float]) -> bool:
    if delay is not None and delay > 0:
        return True
    if late_hrs is not None and late_hrs > 0:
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


def parse_file_bytes(data: bytes, filename: str) -> Tuple[List[Dict[str, object]], Optional[str]]:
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
            return [], f"Unsupported format: {filename}"
    except Exception as exc:
        return [], f"{filename} read error ({exc}). Please save as .xlsx or .csv."

    cleaned = clean_rows(raw_dicts)
    if not cleaned:
        return [], f"{filename} mein valid trip rows nahi mile."
    return cleaned, None


def clean_rows(raw: List[Dict[str, str]]) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for x in raw:
        planned = parse_time(get_val(x, "planned"))
        actual = parse_time(get_val(x, "actual"))
        status = get_val(x, "status")
        reason = get_val(x, "reason")
        from_val = get_val(x, "from")
        to_val = get_val(x, "to")
        route_val = get_val(x, "route") or (f"{from_val} → {to_val}" if from_val and to_val else "Unknown")
        late_hrs_num = parse_positive_num(get_val(x, "late_hrs"))
        delay_min_num = parse_positive_num(get_val(x, "delay_min"))

        delay = delay_minutes(planned, actual)
        if delay is None and delay_min_num is not None:
            delay = round(delay_min_num)
        elif delay is None and late_hrs_num is not None:
            delay = round(late_hrs_num * 60)

        is_delayed = check_delayed(delay, status, reason, late_hrs_num)
        trip_id = get_val(x, "tripId")
        client = get_val(x, "client") or "Unknown"

        # Branch = Controlling Staff Name (if that column exists in the sheet)
        ctrl_key = find_ctrl_branch_key(list(x.keys()))
        if ctrl_key is not None:
            raw_ctrl = x.get(ctrl_key)
            branch = (str(raw_ctrl).strip() if raw_ctrl is not None else "") or "Unassigned"
        else:
            branch = get_val(x, "branch") or from_val or "Unknown"

        foreman = get_val(x, "foreman") or "Unassigned"
        vehicle = (get_val(x, "vehicle") or "Unassigned").upper()

        if trip_id or client != "Unknown" or vehicle != "UNASSIGNED" or route_val != "Unknown":
            delay_label = reason
            if not delay_label and late_hrs_num:
                delay_label = f"{late_hrs_num:g} hrs"
            elif not delay_label and delay:
                delay_label = f"{delay} min"

            out.append(
                {
                    "tripId": trip_id,
                    "client": client,
                    "branch": branch,
                    "foreman": foreman,
                    "route": route_val,
                    "vehicle": vehicle,
                    "status": status,
                    "reason": delay_label or ("Delayed" if is_delayed else ""),
                    "delay": delay,
                    "isDelayed": is_delayed,
                }
            )
    return out


def key_of(r: Dict[str, object]) -> str:
    tid = str(r.get("tripId", "")).strip()
    if tid:
        return f"ID:{tid}"
    return (
        f"ROW:{r.get('client','')}|{r.get('branch','')}|{r.get('route','')}"
        f"|{r.get('vehicle','')}|{r.get('foreman','')}|{r.get('reason','')}"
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
    return {"schema_version": SCHEMA_VERSION, "source": None, "filename": "", "rows": [], "error": ""}


def load_repo_into_state(state: Dict[str, object]) -> None:
    repo_file = find_repo_data_file()
    if not repo_file:
        state.update({"schema_version": SCHEMA_VERSION, "source": "none", "filename": "", "rows": [], "error": ""})
        return
    try:
        with open(repo_file, "rb") as f:
            raw_bytes = f.read()
        rows, err = parse_file_bytes(raw_bytes, os.path.basename(repo_file))
        state.update(
            {
                "schema_version": SCHEMA_VERSION,
                "source": "repo" if rows else "none",
                "filename": os.path.basename(repo_file),
                "rows": rows,
                "error": err or "",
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
has_data = bool(shared_state.get("rows"))

with st.expander("📁 File Update / Sync (Laptop ↔ Mobile)", expanded=not has_data):
    st.caption(
        "Yahan Excel/CSV upload karne par wahi data laptop aur mobile dono par dikhega. "
        "Branch Performance automatically 'Controlling Staff Name' column se calculate hoti hai."
    )
    uploaded_files = st.file_uploader(
        "Upload 1 ya multiple Excel / CSV files",
        type=["xlsx", "xls", "csv"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state.get('uploader_nonce', 0)}",
    )
    if uploaded_files:
        merged_new: List[Dict[str, object]] = list(shared_state.get("rows", []))
        file_names: List[str] = []
        errors: List[str] = []
        for uf in uploaded_files:
            parsed, err = parse_file_bytes(uf.getvalue(), uf.name)
            if parsed:
                merged_new = merge_rows(merged_new, parsed)
                file_names.append(uf.name)
            if err:
                errors.append(err)
        if file_names:
            with STATE_LOCK:
                shared_state.update(
                    {
                        "schema_version": SCHEMA_VERSION,
                        "source": "upload",
                        "filename": ", ".join(file_names),
                        "rows": merged_new,
                        "error": " | ".join(errors),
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
                    {"schema_version": SCHEMA_VERSION, "source": "cleared", "filename": "", "rows": [], "error": ""}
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
rows_to_render = list(shared_state.get("rows", []))
src = shared_state.get("source")
fname = shared_state.get("filename", "")
err_msg = shared_state.get("error", "")

if rows_to_render:
    if src == "repo":
        status_text = f"{len(rows_to_render)} trips loaded (auto-synced from repo: {fname})"
    else:
        status_text = f"{len(rows_to_render)} trips loaded (synced across laptop & mobile)"
elif err_msg:
    status_text = f"Data error: {err_msg}"
elif src == "cleared":
    status_text = "Data removed. Upload Excel above or reload repo file."
else:
    status_text = "No data yet — upar File Update bar se Excel upload karein ya GitHub repo mein data.xlsx rakhein."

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
  0%{opacity:0;transform:translateY(12px) scale(0.992)}
  100%{opacity:1;transform:translateY(0) scale(1)}
}
.page-animate{animation:panelReveal 0.36s cubic-bezier(0.22,1,0.36,1)}

.main{flex:1;min-width:0;padding:24px 28px 34px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:20px}
h1{font-size:24px;margin:0;letter-spacing:-0.3px}
.status-msg{font-size:11.5px;color:var(--green);font-weight:600;margin-top:4px;line-height:1.35}
.status-msg.err{color:var(--red)}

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

.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}
.section-title{font-size:13.5px;font-weight:800;margin:0 0 12px;display:flex;justify-content:space-between;align-items:center;gap:8px;color:var(--ink)}
.badge-count{font-size:11px;font-weight:600;color:var(--muted);white-space:nowrap}

.tablewrap{
  overflow-x:auto;overflow-y:auto;-webkit-overflow-scrolling:touch;
  max-height:310px;border-radius:10px;border:1px solid rgba(203,213,225,0.55);background:rgba(255,255,255,0.58);
}
.tablewrap.tall{max-height:600px}

table{width:100%;border-collapse:collapse;font-size:12px;white-space:nowrap}
th{
  text-align:left;color:#334155;background:rgba(226,232,240,0.9);
  font-size:11px;font-weight:800;letter-spacing:0.25px;position:sticky;top:0;z-index:2;
}
td,th{padding:9px 11px;border-bottom:1px solid rgba(203,213,225,0.55)}
td{color:#1e293b}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover{background:rgba(37,99,235,0.06)}

td.col-name, th.col-name{
  white-space:normal;word-break:break-word;overflow-wrap:anywhere;line-height:1.28;min-width:115px;max-width:210px;
}
.num{text-align:center;font-variant-numeric:tabular-nums}
.c-ok{color:var(--green);font-weight:700}
.c-late{color:var(--red);font-weight:700}
.c-blue{color:var(--blue);font-weight:800}

.pill{display:inline-flex;align-items:center;justify-content:center;padding:3px 8px;border-radius:20px;font-weight:800;font-size:10.5px;white-space:nowrap}
.ok{background:rgba(21,154,104,0.14);color:var(--green)}
.late{background:rgba(229,72,77,0.14);color:var(--red)}
.empty-cell{text-align:center;color:#64748b;padding:18px 10px;font-size:12px}
.hidden{display:none!important}

@media(max-width:1080px){.grid2{grid-template-columns:1fr}}
@media(max-width:900px){.sidebar{width:206px;padding:20px 12px}.main{padding:18px 16px}}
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
  .top{margin-bottom:14px}
  h1{font-size:20px}
  .status-msg{font-size:11px;margin-top:2px}
  .grid2{gap:12px;margin-bottom:12px}
  .card{padding:13px 11px;border-radius:14px}
  .card:hover{transform:none}
  .section-title{font-size:13px;margin-bottom:10px}
  .badge-count{font-size:10.5px}

  .tablewrap{max-height:330px}
  .tablewrap.tall{max-height:65vh}
  table{font-size:11px}
  th{font-size:10px;letter-spacing:0.1px}
  td,th{padding:8px 6px}
  td.col-name, th.col-name{min-width:82px;max-width:125px;font-size:11px}
  .pill{padding:2.5px 6px;font-size:10px}

  .overall-table th{white-space:normal;line-height:1.15;padding:7px 3px;font-size:9.5px}
  .overall-table td{padding:9px 3px;font-size:11px}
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
    <div>
      <h1 id="pageTitle">Dashboard</h1>
      <div id="uploadStatus" class="status-msg"></div>
    </div>
  </div>

  <!-- MAIN DASHBOARD: 6 Separate Glass Boxes in Table Format -->
  <section id="dashboard">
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

  <!-- CLIENT PERFORMANCE TAB -->
  <section id="clientsSection" class="card hidden">
    <h3 class="section-title">Client Performance <span class="badge-count" id="clientCount"></span></h3>
    <div class="tablewrap tall">
      <table>
        <thead><tr><th class="col-name">Client</th><th class="num">Total Trips</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
        <tbody id="clientsTable"></tbody>
      </table>
    </div>
  </section>

  <!-- BRANCH PERFORMANCE TAB -->
  <section id="branchesSection" class="card hidden">
    <h3 class="section-title">Branch Performance <span class="badge-count" id="branchCount"></span></h3>
    <div class="tablewrap tall">
      <table>
        <thead><tr><th class="col-name">Branch</th><th class="num">Total Trips</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
        <tbody id="branchesTable"></tbody>
      </table>
    </div>
  </section>

  <!-- DELAY REPORT TAB -->
  <section id="delaysSection" class="card hidden">
    <h3 class="section-title">Delay Report <span class="badge-count" id="delayCount"></span></h3>
    <div class="tablewrap tall">
      <table>
        <thead><tr><th>Trip ID</th><th>Vehicle No</th><th class="col-name">Client</th><th class="col-name">Branch</th><th class="col-name">Foreman</th><th class="col-name">Route</th><th>Delay / Reason</th></tr></thead>
        <tbody id="delaysTable"></tbody>
      </table>
    </div>
  </section>

  <!-- ROUTE PERFORMANCE TAB -->
  <section id="routesSection" class="card hidden">
    <h3 class="section-title">Route Performance <span class="badge-count" id="routeCount"></span></h3>
    <div class="tablewrap tall">
      <table>
        <thead><tr><th class="col-name">Route</th><th class="num">Total Trips</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
        <tbody id="routesTable"></tbody>
      </table>
    </div>
  </section>

  <!-- VEHICLE UTILISATION TAB -->
  <section id="utilisationSection" class="card hidden">
    <h3 class="section-title">Vehicle Utilisation <span class="badge-count" id="vehicleCount"></span></h3>
    <div class="tablewrap tall">
      <table>
        <thead><tr><th class="col-name">Vehicle Number</th><th class="num">Total Trips</th><th class="num">On-Time</th><th class="num">On-Time %</th><th class="num">Delay</th><th class="num">Delay %</th><th class="num">Performance</th></tr></thead>
        <tbody id="utilisationTable"></tbody>
      </table>
    </div>
  </section>
</main>
</div>

<script>
const allRows = __INITIAL_ROWS_JSON__;
const STATUS_TEXT = __INITIAL_STATUS_JSON__;
const STATUS_IS_ERR = __INITIAL_STATUS_ERR__;

const $ = id => document.getElementById(id);
function esc(s){ return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function pct(a, b){ return b ? Math.round((a / b) * 1000) / 10 : 0; }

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

function renderPerfRows(items, emptyMsg, cols = 6){
  if(!items.length){
    return `<tr><td colspan="${cols}" class="empty-cell">${emptyMsg}</td></tr>`;
  }
  return items.map(x => `
    <tr>
      <td class="col-name" title="${esc(x.name)}"><b>${esc(x.name)}</b></td>
      <td class="num c-blue">${x.total}</td>
      <td class="num c-ok">${x.onTime}</td>
      <td class="num c-late">${x.delayed}</td>
      <td class="num c-late">${x.delayPct}%</td>
      <td class="num"><span class="pill ${x.perf >= 80 ? 'ok' : 'late'}">${x.perf}%</span></td>
    </tr>
  `).join('');
}

function renderFullTabRows(items, emptyMsg){
  if(!items.length){
    return `<tr><td colspan="7" class="empty-cell">${emptyMsg}</td></tr>`;
  }
  return items.map(x => `
    <tr>
      <td class="col-name" title="${esc(x.name)}"><b>${esc(x.name)}</b></td>
      <td class="num c-blue">${x.total}</td>
      <td class="num c-ok">${x.onTime}</td>
      <td class="num c-ok">${x.perf}%</td>
      <td class="num c-late">${x.delayed}</td>
      <td class="num c-late">${x.delayPct}%</td>
      <td class="num"><span class="pill ${x.perf >= 80 ? 'ok' : 'late'}">${x.perf}%</span></td>
    </tr>
  `).join('');
}

function render(){
  const statusEl = $('uploadStatus');
  statusEl.textContent = STATUS_TEXT;
  statusEl.classList.toggle('err', STATUS_IS_ERR);

  const total = allRows.length;
  const delayedTrips = allRows.filter(r => r.isDelayed);
  const delayed = delayedTrips.length;
  const onTime = Math.max(0, total - delayed);
  const overallPerf = pct(onTime, total);
  const overallDelayPct = pct(delayed, total);

  $('overallTable').innerHTML = total ? `
    <tr>
      <td class="num c-blue" style="font-size:13.5px">${total}</td>
      <td class="num c-ok" style="font-size:13.5px">${onTime}</td>
      <td class="num c-ok">${overallPerf}%</td>
      <td class="num c-late" style="font-size:13.5px">${delayed}</td>
      <td class="num c-late">${overallDelayPct}%</td>
      <td class="num"><span class="pill ${overallPerf >= 80 ? 'ok' : 'late'}">${overallPerf}%</span></td>
    </tr>
  ` : `<tr><td colspan="6" class="empty-cell">Upar File Update bar se Excel upload karein</td></tr>`;

  const clients = groupStats(allRows, 'client').sort((a,b) => b.total - a.total);
  const branches = groupStats(allRows, 'branch').sort((a,b) => b.total - a.total);
  const foremen = groupStats(allRows, 'foreman').sort((a,b) => b.total - a.total);
  const vehicles = groupStats(allRows, 'vehicle');
  const routes = groupStats(allRows, 'route');

  $('dashClientCount').textContent = clients.length ? `${clients.length} clients` : '';
  $('dashClientTable').innerHTML = renderPerfRows(clients, 'No client data');

  $('dashBranchCount').textContent = branches.length ? `Controlling Staff Name · ${branches.length} branches` : 'Controlling Staff Name';
  $('dashBranchTable').innerHTML = renderPerfRows(branches, 'No branch data');

  $('dashForemanCount').textContent = foremen.length ? `${foremen.length} foremen` : '';
  $('dashForemanTable').innerHTML = renderPerfRows(foremen, 'No foreman data');

  const top5Vehicles = vehicles.filter(v => v.delayed > 0).sort((a,b) => b.delayed - a.delayed || b.delayPct - a.delayPct).slice(0, 5);
  $('topVehicleTable').innerHTML = top5Vehicles.map((v, i) => `
    <tr>
      <td class="num">${i+1}</td>
      <td class="col-name"><b>${esc(v.name)}</b></td>
      <td class="num c-blue">${v.total}</td>
      <td class="num c-ok">${v.onTime}</td>
      <td class="num c-late">${v.delayed}</td>
      <td class="num c-late">${v.delayPct}%</td>
      <td class="num"><span class="pill ${v.perf >= 80 ? 'ok' : 'late'}">${v.perf}%</span></td>
    </tr>
  `).join('') || '<tr><td colspan="7" class="empty-cell">No delayed vehicles</td></tr>';

  const top3Routes = routes.filter(r => r.delayed > 0).sort((a,b) => b.delayed - a.delayed || b.delayPct - a.delayPct).slice(0, 3);
  $('topRouteTable').innerHTML = top3Routes.map((r, i) => `
    <tr>
      <td class="num">${i+1}</td>
      <td class="col-name"><b>${esc(r.name)}</b></td>
      <td class="num c-blue">${r.total}</td>
      <td class="num c-ok">${r.onTime}</td>
      <td class="num c-late">${r.delayed}</td>
      <td class="num c-late">${r.delayPct}%</td>
      <td class="num"><span class="pill ${r.perf >= 80 ? 'ok' : 'late'}">${r.perf}%</span></td>
    </tr>
  `).join('') || '<tr><td colspan="7" class="empty-cell">No delayed routes</td></tr>';

  $('clientCount').textContent = `(${clients.length} clients)`;
  $('clientsTable').innerHTML = renderFullTabRows(clients, 'No data uploaded');

  $('branchCount').textContent = `(Controlling Staff Name · ${branches.length} branches)`;
  $('branchesTable').innerHTML = renderFullTabRows(branches, 'No data uploaded');

  $('delayCount').textContent = `(${delayedTrips.length} delayed trips)`;
  $('delaysTable').innerHTML = delayedTrips.slice(0, 1000).map(r => `
    <tr>
      <td>${esc(r.tripId || '-')}</td>
      <td><b>${esc(r.vehicle)}</b></td>
      <td class="col-name">${esc(r.client)}</td>
      <td class="col-name">${esc(r.branch)}</td>
      <td class="col-name">${esc(r.foreman)}</td>
      <td class="col-name">${esc(r.route)}</td>
      <td><span class="pill late">${esc(r.reason || (r.delay ? r.delay + ' min' : 'Delayed'))}</span></td>
    </tr>
  `).join('') || '<tr><td colspan="7" class="empty-cell">No delayed trips</td></tr>';

  const allRoutesSorted = [...routes].sort((a,b) => b.total - a.total);
  $('routeCount').textContent = `(${allRoutesSorted.length} routes)`;
  $('routesTable').innerHTML = renderFullTabRows(allRoutesSorted, 'No data uploaded');

  const allVehiclesSorted = [...vehicles].sort((a,b) => b.total - a.total);
  $('vehicleCount').textContent = `(${allVehiclesSorted.length} vehicles)`;
  $('utilisationTable').innerHTML = renderFullTabRows(allVehiclesSorted, 'No data uploaded');
}

function triggerAnim(el){
  el.classList.remove('page-animate');
  void el.offsetWidth;
  el.classList.add('page-animate');
}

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

components.html(final_html, height=960, scrolling=True)
