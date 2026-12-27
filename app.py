import base64
import os
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Fleet Dashboard",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Hide Streamlit chrome so the dashboard fills desktop & phone screens cleanly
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
        background: #e8f0fe !important;
        overflow-x: hidden !important;
      }
      .block-container,
      section[data-testid="stMain"] .block-container {
        padding: 0 !important;
        margin: 0 !important;
        max-width: 100% !important;
        width: 100% !important;
      }
      [data-testid="stVerticalBlock"],
      [data-testid="stElementContainer"],
      [data-testid="stCustomComponentV1"] {
        gap: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        width: 100% !important;
      }
      iframe {
        width: 100% !important;
        height: 100vh !important;
        height: 100dvh !important;
        min-height: 100vh !important;
        border: none !important;
        display: block !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# Auto-load data.xlsx / data.xls / data.csv from the same GitHub folder if present
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
MAX_EMBED_BYTES = 15 * 1024 * 1024
embedded_data_b64 = ""
embedded_data_type = ""

try:
    files_in_dir = {f.lower(): f for f in os.listdir(DATA_DIR)}
    for target_name in ("data.xlsx", "data.xls", "data.csv"):
        if target_name in files_in_dir:
            fpath = os.path.join(DATA_DIR, files_in_dir[target_name])
            if os.path.isfile(fpath) and os.path.getsize(fpath) <= MAX_EMBED_BYTES:
                with open(fpath, "rb") as f:
                    embedded_data_b64 = base64.b64encode(f.read()).decode("ascii")
                embedded_data_type = "csv" if target_name.endswith(".csv") else "excel"
                break
except OSError:
    pass

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="theme-color" content="#0d162b">
<title>Fleet Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
<style>
:root{
  --nav:rgba(13,22,43,0.82);
  --blue:#2563eb;
  --cyan:#06b6d4;
  --ink:#17233b;
  --muted:#5c6c84;
  --line:rgba(255,255,255,0.72);
  --glass:rgba(255,255,255,0.65);
  --glass-strong:rgba(255,255,255,0.84);
  --shadow:0 10px 28px -12px rgba(23,35,59,0.16), inset 0 1px 0 rgba(255,255,255,0.9);
  --red:#c43e35;
  --green:#0f7651;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0;width:100%;height:100%;overflow-x:hidden;overflow-y:auto;-webkit-overflow-scrolling:touch}
body{
  font-family:Inter,Segoe UI,Arial,sans-serif;
  color:var(--ink);
  min-height:100vh;
  background:
    radial-gradient(circle at 12% 14%, rgba(96,165,250,0.34), transparent 38%),
    radial-gradient(circle at 86% 18%, rgba(167,139,250,0.28), transparent 40%),
    radial-gradient(circle at 72% 88%, rgba(45,212,191,0.26), transparent 42%),
    linear-gradient(135deg, #e8f0fe 0%, #f1f5fb 48%, #e6eef9 100%);
  background-attachment:fixed;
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
.brand{
  font-size:20px;
  font-weight:800;
  margin:4px 10px 24px;
  letter-spacing:0.3px;
  white-space:nowrap;
}
.nav-list{display:flex;flex-direction:column;gap:4px}

/* Animated Sidebar Navigation Buttons */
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
  transition:
    transform 0.24s cubic-bezier(0.22,1,0.36,1),
    background 0.25s ease,
    color 0.22s ease,
    box-shadow 0.28s ease,
    border-color 0.25s ease;
  user-select:none;
}
.navitem::before{
  content:"";
  position:absolute;
  left:0;
  top:50%;
  width:4px;
  height:0;
  border-radius:0 6px 6px 0;
  background:linear-gradient(180deg, #38bdf8, #818cf8);
  transform:translateY(-50%);
  transition:height 0.28s cubic-bezier(0.22,1,0.36,1);
}
.navitem .ico{
  display:inline-flex;
  align-items:center;
  justify-content:center;
  width:20px;
  font-size:14px;
  flex-shrink:0;
  transition:transform 0.28s cubic-bezier(0.22,1,0.36,1), color 0.25s ease;
}
.navitem:hover{
  background:rgba(255,255,255,0.1);
  border-color:rgba(255,255,255,0.14);
  color:#fff;
  transform:translateX(5px);
}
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
  position:absolute;
  border-radius:50%;
  background:rgba(255,255,255,0.42);
  transform:scale(0);
  animation:rippleAnim 0.55s cubic-bezier(0.22,1,0.36,1) forwards;
  pointer-events:none;
}
@keyframes rippleAnim{to{transform:scale(4);opacity:0}}

@keyframes panelReveal{
  0%{opacity:0;transform:translateY(12px) scale(0.992)}
  100%{opacity:1;transform:translateY(0) scale(1)}
}
.page-animate{animation:panelReveal 0.36s cubic-bezier(0.22,1,0.36,1)}

.main{flex:1;min-width:0;padding:24px 28px 34px}
.top{
  display:flex;
  justify-content:space-between;
  align-items:center;
  gap:14px;
  flex-wrap:wrap;
  margin-bottom:20px;
}
h1{font-size:24px;margin:0;letter-spacing:-0.3px}
.status-msg{
  font-size:11.5px;
  color:var(--green);
  font-weight:600;
  margin-top:4px;
  min-height:15px;
  line-height:1.35;
}
.actions{display:flex;gap:10px;flex-wrap:wrap;align-items:center}

.btn{
  border:1px solid rgba(255,255,255,0.5);
  border-radius:10px;
  padding:10px 16px;
  font-weight:700;
  font-size:12px;
  cursor:pointer;
  touch-action:manipulation;
  white-space:nowrap;
  transition:transform 0.2s ease, box-shadow 0.2s ease;
}
.btn:hover{transform:translateY(-2px);box-shadow:0 8px 18px -8px rgba(37,99,235,0.4)}
.btn:active{transform:scale(0.97)}
.primary{background:linear-gradient(135deg,#2563eb,#0284c7);color:#fff;border-color:rgba(255,255,255,0.28)}
.danger{background:rgba(255,235,238,0.88);color:#b4232b;border-color:rgba(229,72,77,0.28)}

/* Glass Table Cards */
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
.card:hover{
  transform:translateY(-2px);
  box-shadow:0 16px 30px -14px rgba(37,99,235,0.2), inset 0 1px 0 rgba(255,255,255,0.95);
}

.grid2{
  display:grid;
  grid-template-columns:1fr 1fr;
  gap:16px;
  margin-bottom:16px;
}
.section-title{
  font-size:13.5px;
  font-weight:800;
  margin:0 0 12px;
  display:flex;
  justify-content:space-between;
  align-items:center;
  gap:8px;
  color:var(--ink);
}
.badge-count{
  font-size:11px;
  font-weight:600;
  color:var(--muted);
  white-space:nowrap;
}

.tablewrap{
  overflow-x:auto;
  overflow-y:auto;
  -webkit-overflow-scrolling:touch;
  max-height:310px;
  border-radius:10px;
  border:1px solid rgba(203,213,225,0.55);
  background:rgba(255,255,255,0.58);
}
.tablewrap.tall{max-height:600px}

table{
  width:100%;
  border-collapse:collapse;
  font-size:12px;
  white-space:nowrap;
}
th{
  text-align:left;
  color:#334155;
  background:rgba(226,232,240,0.9);
  font-size:11px;
  font-weight:800;
  letter-spacing:0.25px;
  position:sticky;
  top:0;
  z-index:2;
}
td,th{
  padding:9px 11px;
  border-bottom:1px solid rgba(203,213,225,0.55);
}
td{color:#1e293b}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover{background:rgba(37,99,235,0.06)}

td.col-name, th.col-name{
  white-space:normal;
  word-break:break-word;
  overflow-wrap:anywhere;
  line-height:1.28;
  min-width:115px;
  max-width:210px;
}

.num{text-align:center;font-variant-numeric:tabular-nums}
.c-ok{color:var(--green);font-weight:700}
.c-late{color:var(--red);font-weight:700}
.c-blue{color:var(--blue);font-weight:800}

.pill{
  display:inline-flex;
  align-items:center;
  justify-content:center;
  padding:3px 8px;
  border-radius:20px;
  font-weight:800;
  font-size:10.5px;
  white-space:nowrap;
}
.ok{background:rgba(21,154,104,0.14);color:var(--green)}
.late{background:rgba(229,72,77,0.14);color:var(--red)}
.empty-cell{text-align:center;color:#64748b;padding:18px 10px;font-size:12px}
.hidden{display:none!important}

@media(max-width:1080px){
  .grid2{grid-template-columns:1fr}
}
@media(max-width:900px){
  .sidebar{width:206px;padding:20px 12px}
  .main{padding:18px 16px}
}
@media(max-width:680px){
  body{background-attachment:scroll}
  .layout{flex-direction:column}
  .sidebar{
    width:100%;
    height:auto;
    position:sticky;
    top:0;
    padding:12px 12px 10px;
    border-right:none;
    border-bottom:1px solid rgba(255,255,255,0.14);
    box-shadow:0 8px 24px -10px rgba(10,18,36,0.45);
    overflow:visible;
  }
  .brand{font-size:18px;margin:0 4px 10px}
  .nav-list{
    flex-direction:row;
    overflow-x:auto;
    overflow-y:hidden;
    -webkit-overflow-scrolling:touch;
    scrollbar-width:none;
    gap:7px;
    padding-bottom:2px;
  }
  .nav-list::-webkit-scrollbar{display:none}
  .navitem{
    flex:0 0 auto;
    white-space:nowrap;
    margin:0;
    padding:8px 12px;
    border-radius:10px;
    font-size:12px;
    gap:6px;
    background:rgba(255,255,255,0.06);
    border-color:rgba(255,255,255,0.1);
  }
  .navitem::before{display:none}
  .navitem:hover,.navitem.active{transform:none}
  .navitem:active{transform:scale(0.96)}
  .navitem .ico{width:auto;font-size:13px}

  .main{padding:14px 11px 30px}
  .top{flex-direction:column;align-items:stretch;gap:10px;margin-bottom:14px}
  h1{font-size:20px}
  .status-msg{font-size:11px;margin-top:2px}
  .actions{display:grid;grid-template-columns:1fr 1fr;gap:8px;width:100%}
  .btn{width:100%;padding:10px;font-size:12px;text-align:center}

  .grid2{gap:12px;margin-bottom:12px}
  .card{padding:13px 12px;border-radius:14px}
  .card:hover{transform:none}
  .section-title{font-size:13px;margin-bottom:10px}
  .badge-count{font-size:10.5px}

  .tablewrap{max-height:320px}
  .tablewrap.tall{max-height:65vh}
  table{font-size:11px}
  th{font-size:10px;letter-spacing:0.1px}
  td,th{padding:8px 6px}
  td.col-name, th.col-name{min-width:84px;max-width:128px;font-size:11px}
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
    <div>
      <h1 id="pageTitle">Dashboard</h1>
      <div id="uploadStatus" class="status-msg"></div>
    </div>
    <div class="actions">
      <input id="fileInput" type="file" accept=".xlsx,.xls,.csv" multiple class="hidden">
      <button class="btn primary" onclick="document.getElementById('fileInput').click()">＋ File Update</button>
      <button class="btn danger" onclick="clearData()">Remove Data</button>
    </div>
  </div>

  <!-- MAIN DASHBOARD: 6 Separate Boxes in Table Format -->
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
const STORAGE_KEY = 'fleetDashboardPersistentRows_v2';
const EMBEDDED_DATA_B64 = "__EMBEDDED_DATA_B64__";
const EMBEDDED_DATA_TYPE = "__EMBEDDED_DATA_TYPE__";

const alias = {
  client: ['client','client name','customer','customer name','party','party name','account'],
  branch: ['branch','branch name','origin branch','origin','from','ro','hub','location'],
  foreman: ['foreman','forman','controlling staff','controlling','staff','supervisor','incharge','driver','driver name','driver_name'],
  route: ['route','route name','lane','corridor'],
  from: ['from','origin','source'],
  to: ['to','destination','dest'],
  tripId: ['trip id','tripid','consignment no','docket no','lr no','challan','cn no'],
  vehicle: ['vehicle number','vehicle no','vehicle','truck number','truck no','lorry no','lorry','reg no','rc no'],
  planned: ['planned arrival','planned time','expected arrival','eta','plan arrival'],
  actual: ['actual arrival','actual time','arrival time','ata','actual delivery'],
  status: ['trip status','status'],
  reason: ['delay reason','reason','remarks','tracking remark','tracking remarks','remark']
};

let allRows = [];
const $ = id => document.getElementById(id);

function norm(s){ return String(s ?? '').trim().toLowerCase().replace(/[_-]/g,' ').replace(/\s+/g,' '); }

function getVal(row, key){
  const keys = Object.keys(row);
  const wanted = alias[key] || [];
  for(const a of wanted){
    const exact = keys.find(k => norm(k) === a);
    if(exact !== undefined && String(row[exact]).trim() !== '') return row[exact];
  }
  for(const a of wanted){
    const partial = keys.find(k => norm(k).includes(a));
    if(partial !== undefined && String(row[partial]).trim() !== '') return row[partial];
  }
  return '';
}

function parseTime(v){
  if(v === null || v === undefined || v === '') return null;
  if(typeof v === 'number'){ return Math.round(v * 1440) % 1440; }
  const s = String(v).trim().toLowerCase();
  const m = s.match(/(\d{1,2}):(\d{2})(?::\d{2})?\s*(am|pm)?/);
  if(!m) return null;
  let h = +m[1], min = +m[2];
  if(m[3] === 'pm' && h < 12) h += 12;
  if(m[3] === 'am' && h === 12) h = 0;
  return h * 60 + min;
}

function delayMinutes(planned, actual){
  if(planned === null || actual === null) return null;
  let diff = actual - planned;
  if(diff < -720) diff += 1440;
  if(diff > 720) diff -= 1440;
  return diff > 0 ? diff : 0;
}

function checkDelayed(delay, status, reason){
  if(delay !== null && delay > 0) return true;
  const txt = `${status} ${reason}`.toLowerCase();
  return ['delay','late','breakdown','jam','leak','rest','tyre','rain','congestion','sickness'].some(k => txt.includes(k));
}

function cleanRows(raw, source = 'manual'){
  return raw.map((x, idx) => {
    const planned = parseTime(getVal(x,'planned'));
    const actual = parseTime(getVal(x,'actual'));
    const status = String(getVal(x,'status') || '').trim();
    const reason = String(getVal(x,'reason') || '').trim();
    const fromVal = String(getVal(x,'from') || '').trim();
    const toVal = String(getVal(x,'to') || '').trim();
    const routeVal = String(getVal(x,'route') || '').trim() || (fromVal && toVal ? `${fromVal} → ${toVal}` : 'Unknown');
    const delay = delayMinutes(planned, actual);
    const isDelayed = checkDelayed(delay, status, reason);

    return {
      tripId: String(getVal(x,'tripId') || '').trim(),
      client: String(getVal(x,'client') || 'Unknown').trim(),
      branch: String(getVal(x,'branch') || fromVal || 'Unknown').trim(),
      foreman: String(getVal(x,'foreman') || 'Unassigned').trim(),
      route: routeVal,
      vehicle: String(getVal(x,'vehicle') || 'Unassigned').trim().toUpperCase(),
      status,
      reason,
      delay,
      isDelayed,
      _source: source,
      _sig: `${idx}`
    };
  }).filter(r => r.tripId || r.client !== 'Unknown' || r.vehicle !== 'UNASSIGNED' || r.route !== 'Unknown');
}

function keyOf(r){
  return r.tripId ? `ID:${r.tripId}` : `ROW:${r.client}|${r.branch}|${r.route}|${r.vehicle}|${r.foreman}|${r.reason}`;
}

function mergeWorkbookRows(wb, source){
  const incoming = [];
  wb.SheetNames.forEach(sheetName => {
    const raw = XLSX.utils.sheet_to_json(wb.Sheets[sheetName], { defval: '' });
    const rows = cleanRows(raw, source);
    for(const r of rows){
      const k = keyOf(r);
      const idx = incoming.findIndex(a => keyOf(a) === k);
      if(idx >= 0) incoming[idx] = r;
      else incoming.push(r);
    }
  });
  if(!incoming.length) return 0;

  if(source === 'github'){
    const manualRows = allRows.filter(r => r._source !== 'github');
    const merged = [...incoming];
    for(const r of manualRows){
      const k = keyOf(r);
      const idx = merged.findIndex(a => keyOf(a) === k);
      if(idx >= 0) merged[idx] = r;
      else merged.push(r);
    }
    allRows = merged;
  } else {
    for(const r of incoming){
      const k = keyOf(r);
      const idx = allRows.findIndex(a => keyOf(a) === k);
      if(idx >= 0) allRows[idx] = r;
      else allRows.push(r);
    }
  }
  saveLocal();
  render();
  return incoming.length;
}

$('fileInput').addEventListener('change', async e => {
  const files = [...e.target.files];
  if(!files.length) return;
  if(typeof XLSX === 'undefined'){
    $('uploadStatus').textContent = 'Excel library load nahi hui — internet check karke refresh karein.';
    e.target.value = '';
    return;
  }

  for(const file of files){
    try{
      const buf = await file.arrayBuffer();
      let wb;
      if(file.name.toLowerCase().endsWith('.csv')){
        wb = XLSX.read(new TextDecoder().decode(buf), { type: 'string' });
      } else {
        wb = XLSX.read(new Uint8Array(buf), { type: 'array', cellDates: true });
      }
      mergeWorkbookRows(wb, 'manual');
    } catch(err){
      console.error('File parse error:', file.name, err);
    }
  }

  $('uploadStatus').textContent = `${files.length} file(s) updated · ${allRows.length} trips loaded (saved until removed)`;
  e.target.value = '';
});

function saveLocal(){
  try{ localStorage.setItem(STORAGE_KEY, JSON.stringify(allRows)); }
  catch(e){}
}

function loadLocal(){
  try{
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    allRows = Array.isArray(saved) ? saved : [];
    if(allRows.length){
      $('uploadStatus').textContent = `${allRows.length} trips loaded (saved until removed)`;
    }
  } catch(e){ allRows = []; }
}

function loadEmbeddedData(){
  if(typeof XLSX === 'undefined'){
    if(!allRows.length){
      $('uploadStatus').textContent = 'Excel library load nahi hui — refresh karein.';
    }
    return;
  }
  if(!EMBEDDED_DATA_B64 || !EMBEDDED_DATA_TYPE){
    if(!allRows.length){
      $('uploadStatus').textContent = '＋ File Update se Excel upload karein (ya repo mein data.xlsx rakhein)';
    }
    return;
  }
  try{
    let wb;
    if(EMBEDDED_DATA_TYPE === 'csv'){
      const bin = atob(EMBEDDED_DATA_B64);
      const bytes = new Uint8Array(bin.length);
      for(let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      wb = XLSX.read(new TextDecoder().decode(bytes), { type: 'string' });
    } else {
      wb = XLSX.read(EMBEDDED_DATA_B64, { type: 'base64', cellDates: true });
    }
    const count = mergeWorkbookRows(wb, 'github');
    if(count){
      $('uploadStatus').textContent = `${allRows.length} trips loaded (auto-synced from data file)`;
    }
  } catch(err){
    console.warn('Embedded data error:', err);
  }
}

function clearData(){
  if(!allRows.length) return;
  if(!confirm('Remove all uploaded data from this browser?')) return;
  allRows = [];
  try{ localStorage.removeItem(STORAGE_KEY); } catch(e){}
  render();
  $('uploadStatus').textContent = 'All data removed (refresh par GitHub data file phir load hogi).';
}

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
  ` : `<tr><td colspan="6" class="empty-cell">Upload Excel file or add data.xlsx in repo</td></tr>`;

  const clients = groupStats(allRows, 'client').sort((a,b) => b.total - a.total);
  const branches = groupStats(allRows, 'branch').sort((a,b) => b.total - a.total);
  const foremen = groupStats(allRows, 'foreman').sort((a,b) => b.total - a.total);
  const vehicles = groupStats(allRows, 'vehicle');
  const routes = groupStats(allRows, 'route');

  $('dashClientCount').textContent = clients.length ? `${clients.length} clients` : '';
  $('dashClientTable').innerHTML = renderPerfRows(clients, 'No client data');

  $('dashBranchCount').textContent = branches.length ? `${branches.length} branches` : '';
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

  $('branchCount').textContent = `(${branches.length} branches)`;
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

loadLocal();
render();
loadEmbeddedData();
</script>
</body>
</html>
"""

final_html = (
    HTML_TEMPLATE
    .replace("__EMBEDDED_DATA_B64__", embedded_data_b64)
    .replace("__EMBEDDED_DATA_TYPE__", embedded_data_type)
)

components.html(final_html, height=900, scrolling=True)
