import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Fleet Operations Command Center",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .block-container {
        padding: 0rem !important;
        max-width: 100% !important;
    }
</style>
""", unsafe_allow_html=True)

html_code = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Fleet Operations Dashboard</title>

  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
  <script src="https://unpkg.com/react@18/umd/react.production.min.js" crossorigin></script>
  <script src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js" crossorigin></script>
  <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
  <script src="https://unpkg.com/framer-motion@10.16.4/dist/framer-motion.js"></script>

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@500;600;700;800&display=swap" rel="stylesheet">

  <style>
    :root {
      --bg-main: #EADCD7;
      --bg-glow: radial-gradient(circle at 18% 12%, rgba(138, 28, 66, 0.24), transparent 46%),
                 radial-gradient(circle at 86% 20%, rgba(235, 198, 194, 0.85), transparent 52%),
                 linear-gradient(145deg, #F3E8E4 0%, #E3CEC9 52%, #D8BEB9 100%);
      --bg-panel: rgba(252, 244, 242, 0.84);
      --bg-header: rgba(236, 218, 214, 0.92);
      --bg-hover: rgba(122, 23, 57, 0.08);
      --bg-hero: linear-gradient(125deg, #6E1434 0%, #4A0B24 58%, #2F0717 100%);
      --border-color: rgba(110, 20, 52, 0.18);
      --border-sub: rgba(110, 20, 52, 0.11);
      --accent: #6E1434;
      --accent-soft: rgba(110, 20, 52, 0.12);
      --accent-text: #FFF7F5;
      --text-main: #28131A;
      --text-muted: #6F515A;
      --num-total: #28131A;
      --num-closed: #1E6F5C;
      --num-transit: #9C4221;
      --num-delay: #9F1239;
    }

    body {
      background: var(--bg-main);
      background-image: var(--bg-glow);
      background-attachment: fixed;
      color: var(--text-main);
      font-family: 'Plus Jakarta Sans', sans-serif;
      min-height: 100vh;
      overflow-x: hidden;
      margin: 0;
    }

    .glass-panel {
      background: var(--bg-panel);
      backdrop-filter: blur(18px) saturate(135%);
      -webkit-backdrop-filter: blur(18px) saturate(135%);
      border: 1px solid var(--border-color);
      box-shadow: 0 14px 34px -18px rgba(52, 12, 27, 0.28);
    }

    .hero-banner {
      background: var(--bg-hero);
      color: #FFF7F5;
      border: 1px solid rgba(255, 255, 255, 0.14);
      box-shadow: 0 22px 45px -20px rgba(66, 9, 31, 0.55);
    }

    .sidebar-active {
      background: var(--accent);
      color: var(--accent-text);
      box-shadow: 0 10px 22px -8px rgba(74, 11, 36, 0.45);
    }

    .accent-btn {
      background: var(--accent);
      color: var(--accent-text);
    }

    .filter-select {
      background: rgba(255, 255, 255, 0.78);
      border: 1px solid var(--border-color);
      color: var(--text-main);
    }

    .grid-table {
      border: 1px solid var(--border-color);
      border-collapse: separate;
      border-spacing: 0;
      border-radius: 1rem;
      overflow: hidden;
    }
    .grid-table th {
      border-bottom: 2px solid var(--border-color);
      border-right: 1px solid var(--border-sub);
      background: var(--bg-header);
      color: var(--text-main);
      font-weight: 900;
      font-size: 0.68rem;
      letter-spacing: 0.06em;
    }
    .grid-table th:last-child { border-right: none; }
    .grid-table td {
      border-bottom: 1px solid var(--border-sub);
      border-right: 1px solid var(--border-sub);
      color: var(--text-main);
    }
    .grid-table td:last-child { border-right: none; }
    .grid-table tr:last-child td { border-bottom: none; }
    .grid-table tbody tr:hover { background: var(--bg-hover); }
  </style>
</head>
<body>
  <div id="root"></div>

  <script type="text/babel">
    const { useState, useMemo, useEffect, Component } = React;
    const FM = window.Motion || {};
    const motion = FM.motion || {
      div: (p) => <div {...p}>{p.children}</div>,
      button: (p) => <button {...p}>{p.children}</button>,
    };
    const MotionConfig = FM.MotionConfig || (({ children }) => <>{children}</>);

    const STORAGE_KEY = 'fleet_v63_persistent_batches_v1';

    class ErrorBoundary extends Component {
      constructor(props) {
        super(props);
        this.state = { error: null };
      }
      static getDerivedStateFromError(error) {
        return { error };
      }
      render() {
        if (this.state.error) {
          return (
            <div className="p-6 m-4 rounded-2xl bg-rose-950 text-rose-100 font-mono text-xs">
              Dashboard Error: {String(this.state.error)}
            </div>
          );
        }
        return this.props.children;
      }
    }

    const NavIcon = ({ name }) => {
      const cls = "w-4 h-4 shrink-0";
      switch (name) {
        case 'activity':
          return <svg className={cls} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>;
        case 'briefcase':
          return <svg className={cls} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/></svg>;
        case 'user':
          return <svg className={cls} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>;
        case 'calendar':
          return <svg className={cls} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>;
        case 'alert':
          return <svg className={cls} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>;
        default:
          return <svg className={cls} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/><path d="M12 7v4M8 15h.01M16 15h.01"/></svg>;
      }
    };

    const sanitizeClient = (name) => {
      const raw = (name || '').trim();
      const lower = raw.toLowerCase();
      if (lower.includes('busybees')) return 'Busybees';
      if (lower.includes('dhl')) return 'DHL';
      if (lower.includes('trackon')) return 'Trackon';
      return raw || 'Unknown Client';
    };

    const getMonthKey = (dateStr) => {
      if (!dateStr) return 'Unknown';
      const d = new Date(dateStr);
      if (!isNaN(d.getTime())) {
        return d.toLocaleString('en-US', { month: 'short', year: 'numeric' });
      }
      const m = String(dateStr).match(/(\d{4})-(\d{2})/);
      if (m) {
        const dt = new Date(Number(m[1]), Number(m[2]) - 1, 1);
        return dt.toLocaleString('en-US', { month: 'short', year: 'numeric' });
      }
      return 'Unknown';
    };

    const DEMO_BATCH = {
      id: 'demo-dataset',
      fileName: 'Demo_Dataset.xlsx',
      uploadedAt: 'Built-in Sample',
      isDemo: true,
      records: [
        { id: 'TRP-9021', date: '2026-11-10', vehicleNo: 'DL-01-AB-1234', client: 'Busybees', staff: 'Ramesh Kumar', route: 'Delhi → Bhiwandi', status: 'Trip Closed', remarks: 'Delayed at NH48 toll barrier' },
        { id: 'TRP-9022', date: '2026-11-09', vehicleNo: 'MH-04-CD-5678', client: 'DHL', staff: 'Suresh Patil', route: 'Bhiwandi → Delhi', status: 'Trip Closed', remarks: 'Severe heavy rain & traffic jam' },
        { id: 'TRP-9023', date: '2026-11-08', vehicleNo: 'HR-26-EE-9901', client: 'Trackon', staff: 'Vikram Singh', route: 'Gurugram → Jaipur DC', status: 'Trip Closed', remarks: 'Vehicle tyre breakdown at Rewari' },
        { id: 'TRP-9024', date: '2026-11-08', vehicleNo: 'KA-05-FF-4321', client: 'Busybees', staff: 'Anand Rao', route: 'Bengaluru → Chennai', status: 'In-Transit', remarks: 'Single driver rest pause' },
        { id: 'TRP-9025', date: '2026-10-25', vehicleNo: 'GJ-01-GG-7788', client: 'DHL', staff: 'Jignesh Patel', route: 'Ahmedabad → Surat', status: 'Trip Closed', remarks: '' },
      ]
    };

    const NAV_ITEMS = [
      { id: 'overall', label: 'Over All Performance', icon: 'activity' },
      { id: 'client', label: 'Client Wise Performance', icon: 'briefcase' },
      { id: 'staff', label: 'Staff Wise Performance', icon: 'user' },
      { id: 'arrival', label: 'Day Wise Arrival Report', icon: 'calendar' },
      { id: 'delay', label: 'Only Delay Arrival Report', icon: 'alert' },
      { id: 'ai_review', label: 'AI Delay Review', icon: 'bot' },
    ];

    const loadInitialBatches = () => {
      try {
        const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null');
        if (saved && Array.isArray(saved.batches)) {
          return saved;
        }
      } catch (e) {
        console.warn('Storage read failed:', e);
      }
      return { batches: [DEMO_BATCH], demoDismissed: false };
    };

    function App() {
      const [store, setStore] = useState(loadInitialBatches);
      const [activeTab, setActiveTab] = useState('overall');

      // Global Filters
      const [selectedMonth, setSelectedMonth] = useState('');
      const [selectedClient, setSelectedClient] = useState('');
      const [selectedStatus, setSelectedStatus] = useState('');
      const [selectedStaff, setSelectedStaff] = useState('');
      const [selectedRemarkFilter, setSelectedRemarkFilter] = useState('');

      const [aiCategory, setAiCategory] = useState('ALL');
      const [uploadStatus, setUploadStatus] = useState('');

      useEffect(() => {
        try {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(store));
        } catch (e) {
          console.warn('Storage write failed:', e);
        }
      }, [store]);

      const batches = store.batches || [];

      const allRecords = useMemo(() => {
        const seen = new Set();
        const merged = [];
        batches.forEach((batch) => {
          (batch.records || []).forEach((r) => {
            const sig = `${r.id}|${r.date}|${r.vehicleNo}|${r.route}`;
            if (!seen.has(sig)) {
              seen.add(sig);
              merged.push({
                ...r,
                _file: batch.fileName,
                _batchId: batch.id,
                _month: getMonthKey(r.date),
              });
            }
          });
        });
        return merged;
      }, [batches]);

      const isDelayed = (r) => {
        const txt = `${r.status || ''} ${r.remarks || ''}`.toLowerCase();
        return ['delay', 'late', 'breakdown', 'jam', 'leak', 'rest', 'tyre', 'rain', 'congestion', 'sickness'].some(k => txt.includes(k));
      };

      const isInTransit = (r) => (r.status || '').toLowerCase().includes('transit');

      const hasRemark = (r) => {
        const rem = (r.remarks || '').trim();
        return rem.length > 0 && rem !== '-' && rem.toLowerCase() !== 'on-time' && rem.toLowerCase() !== 'na' && rem.toLowerCase() !== 'n/a';
      };

      // Filter Dropdown Options
      const filterOptions = useMemo(() => {
        const months = Array.from(new Set(allRecords.map(r => r._month).filter(Boolean))).sort();
        const clients = Array.from(new Set(allRecords.map(r => sanitizeClient(r.client)).filter(Boolean))).sort();
        const staffs = Array.from(new Set(allRecords.map(r => r.staff).filter(Boolean))).sort();
        return { months, clients, staffs };
      }, [allRecords]);

      // Filtered Records
      const records = useMemo(() => {
        return allRecords.filter(r => {
          if (selectedMonth && r._month !== selectedMonth) return false;
          if (selectedClient && sanitizeClient(r.client) !== selectedClient) return false;
          if (selectedStaff && r.staff !== selectedStaff) return false;
          if (selectedStatus === 'On Time' && isDelayed(r)) return false;
          if (selectedStatus === 'Delay' && !isDelayed(r)) return false;
          if (selectedRemarkFilter === 'with' && !hasRemark(r)) return false;
          if (selectedRemarkFilter === 'without' && hasRemark(r)) return false;
          return true;
        });
      }, [allRecords, selectedMonth, selectedClient, selectedStaff, selectedStatus, selectedRemarkFilter]);

      const hasActiveFilters = Boolean(selectedMonth || selectedClient || selectedStatus || selectedStaff || selectedRemarkFilter);

      const resetFilters = () => {
        setSelectedMonth('');
        setSelectedClient('');
        setSelectedStatus('');
        setSelectedStaff('');
        setSelectedRemarkFilter('');
      };

      const metrics = useMemo(() => {
        const total = records.length;
        const totalDelay = records.filter(isDelayed).length;
        const totalOnTime = Math.max(0, total - totalDelay);
        const totalPerf = total ? Math.round((totalOnTime / total) * 100) : 100;

        const closedList = records.filter(r => !isInTransit(r));
        const closedTotal = closedList.length;
        const closedDelay = closedList.filter(isDelayed).length;
        const closedOnTime = Math.max(0, closedTotal - closedDelay);
        const closedPerf = closedTotal ? Math.round((closedOnTime / closedTotal) * 100) : 100;

        const inTransit = records.filter(isInTransit).length;
        const delayPct = total ? Math.round((totalDelay / total) * 100) : 0;

        return {
          total, totalOnTime, totalDelay, totalPerf,
          closedTotal, closedOnTime, closedDelay, closedPerf,
          inTransit, delayPct
        };
      }, [records]);

      const groupBy = (keyFn) => {
        const map = {};
        records.forEach(r => {
          const k = keyFn(r) || 'Unknown';
          if (!map[k]) map[k] = { name: k, total: 0, closed: 0, onTime: 0, delayed: 0 };
          map[k].total += 1;
          const del = isDelayed(r);
          if (del) map[k].delayed += 1;
          else map[k].onTime += 1;
          if (!isInTransit(r)) map[k].closed += 1;
        });
        return Object.values(map)
          .map(x => ({ ...x, sla: x.total ? Math.max(0, Math.round((x.onTime / x.total) * 100)) : 100 }))
          .sort((a, b) => b.total - a.total);
      };

      const clientStats = useMemo(() => groupBy(r => sanitizeClient(r.client)), [records]);
      const staffStats = useMemo(() => groupBy(r => r.staff), [records]);
      const routeStats = useMemo(() => groupBy(r => r.route), [records]);
      const delayedRows = useMemo(() => records.filter(isDelayed), [records]);

      const handleExcelUpload = async (e) => {
        const files = Array.from(e.target.files || []);
        if (!files.length) return;

        const newBatches = [];
        let addedRows = 0;

        for (let f = 0; f < files.length; f++) {
          const file = files[f];
          const parsedRows = [];
          try {
            const buf = await file.arrayBuffer();
            const wb = XLSX.read(new Uint8Array(buf), { type: 'array', cellDates: true });
            wb.SheetNames.forEach((name, sIdx) => {
              const json = XLSX.utils.sheet_to_json(wb.Sheets[name], { defval: '', raw: false });
              json.forEach((row, i) => {
                const keys = Object.keys(row);
                const pick = (cands) => {
                  const k = keys.find(key => cands.some(c => key.toLowerCase().replace(/[^a-z0-9]/g, '').includes(c)));
                  return k ? String(row[k]).trim() : '';
                };
                const vehicleNo = pick(['lorry', 'vehicle', 'truck', 'regno', 'rcno']);
                const client = pick(['party', 'client', 'customer', 'account']);
                const tripId = pick(['tripid', 'challan', 'docket', 'lrno', 'cnno']);
                if (!vehicleNo && !client && !tripId) return;

                const rawFrom = pick(['from', 'origin']);
                const rawDest = pick(['destination', 'dest', 'to']);
                const rawDate = pick(['date', 'desp', 'arrival', 'closing']);
                let formattedDate = '2026-11-10';
                if (rawDate) {
                  const d = new Date(rawDate);
                  if (!isNaN(d.getTime())) formattedDate = d.toISOString().split('T')[0];
                  else formattedDate = rawDate;
                }

                parsedRows.push({
                  id: tripId || `${file.name.slice(0, 8)}-S${sIdx + 1}-${i + 1}`,
                  date: formattedDate,
                  vehicleNo: (vehicleNo || `VEH-${i + 1}`).toUpperCase(),
                  client: sanitizeClient(client),
                  staff: pick(['controllingstaff', 'controlling', 'foreman', 'staff', 'driver']) || 'Unassigned',
                  route: pick(['route', 'corridor']) || `${rawFrom || 'Origin'} → ${rawDest || 'Dest'}`,
                  status: pick(['status', 'tripstatus']) || 'Trip Closed',
                  remarks: pick(['trackingremark', 'remark', 'reason', 'delay']) || '',
                });
              });
            });
          } catch (err) {
            console.error(`Failed parsing ${file.name}:`, err);
          }

          if (parsedRows.length) {
            addedRows += parsedRows.length;
            newBatches.push({
              id: `${file.name}-${file.size}-${Date.now()}-${f}`,
              fileName: file.name,
              uploadedAt: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
              isDemo: false,
              records: parsedRows,
            });
          }
        }

        if (newBatches.length) {
          setStore((prev) => {
            const existingReal = (prev.batches || []).filter(b => !b.isDemo);
            return {
              batches: [...existingReal, ...newBatches],
              demoDismissed: true,
            };
          });
          setUploadStatus(`Merged ${newBatches.length} file(s) (+${addedRows} rows). Data stays until removed.`);
        } else {
          setUploadStatus('No valid trip rows detected in selected file(s).');
        }
        e.target.value = '';
      };

      const removeBatch = (batchId) => {
        setStore((prev) => {
          const remaining = (prev.batches || []).filter(b => b.id !== batchId);
          return {
            batches: remaining,
            demoDismissed: remaining.length === 0 ? true : prev.demoDismissed,
          };
        });
      };

      const clearAllData = () => {
        setStore({ batches: [], demoDismissed: true });
        setUploadStatus('All uploaded datasets removed.');
      };

      const restoreDemoData = () => {
        setStore({ batches: [DEMO_BATCH], demoDismissed: false });
        setUploadStatus('Demo dataset restored.');
      };

      const exportMergedExcel = () => {
        if (!records.length) return;
        const ws = XLSX.utils.json_to_sheet(records.map(({ _batchId, _month, ...rest }) => rest));
        const wb = XLSX.utils.book_new();
        XLSX.utils.book_append_sheet(wb, ws, 'Filtered_Fleet_Data');
        XLSX.writeFile(wb, `Fleet_Report_${new Date().toISOString().slice(0, 10)}.xlsx`);
      };

      return (
        <MotionConfig reducedMotion="user">
          <div className="flex flex-col md:flex-row min-h-screen">
            {/* Sidebar */}
            <aside className="w-full md:w-64 glass-panel p-4 flex flex-col gap-4 shrink-0 z-20">
              <div className="px-2 py-1">
                <div className="font-black text-sm tracking-wider">FLEET CONTROL</div>
                <div className="text-[10px] font-mono" style={{ color: 'var(--text-muted)' }}>V63 Studio • Persistent Store</div>
              </div>

              <nav className="flex md:flex-col gap-1.5 overflow-x-auto pb-1" aria-label="Dashboard sections">
                {NAV_ITEMS.map(item => {
                  const active = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setActiveTab(item.id)}
                      aria-pressed={active}
                      className={`relative z-10 w-full flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-[11px] font-bold text-left whitespace-nowrap cursor-pointer transition-all ${
                        active ? 'sidebar-active' : 'hover:bg-black/5'
                      }`}
                      style={!active ? { color: 'var(--text-main)' } : undefined}
                    >
                      <NavIcon name={item.icon} />
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </nav>

              {/* Uploaded Files Manager */}
              <div className="mt-auto space-y-2 pt-3 border-t" style={{ borderColor: 'var(--border-color)' }}>
                <div className="flex items-center justify-between text-[10px] font-mono font-bold" style={{ color: 'var(--text-muted)' }}>
                  <span>LOADED FILES ({batches.length})</span>
                  {batches.length > 0 && (
                    <button
                      type="button"
                      onClick={clearAllData}
                      className="text-rose-700 hover:underline cursor-pointer"
                    >
                      Remove All
                    </button>
                  )}
                </div>

                <div className="max-h-36 overflow-y-auto space-y-1.5 pr-0.5">
                  {batches.length === 0 ? (
                    <div className="text-[10px] p-2.5 rounded-xl border text-center" style={{ borderColor: 'var(--border-sub)', color: 'var(--text-muted)' }}>
                      No files loaded.
                      <button type="button" onClick={restoreDemoData} className="block mx-auto mt-1 underline font-bold cursor-pointer" style={{ color: 'var(--accent)' }}>
                        Load Demo
                      </button>
                    </div>
                  ) : (
                    batches.map((b) => (
                      <div
                        key={b.id}
                        className="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-xl text-[10px] border"
                        style={{ background: 'var(--bg-header)', borderColor: 'var(--border-sub)' }}
                      >
                        <div className="truncate">
                          <div className="font-bold truncate">{b.fileName}</div>
                          <div className="font-mono opacity-70">{b.records.length} rows • {b.uploadedAt}</div>
                        </div>
                        <button
                          type="button"
                          onClick={() => removeBatch(b.id)}
                          title="Remove this file"
                          className="px-1.5 py-0.5 rounded-md font-black text-rose-700 hover:bg-rose-100 cursor-pointer shrink-0"
                        >
                          ×
                        </button>
                      </div>
                    ))
                  )}
                </div>

                <label className="cursor-pointer accent-btn px-4 py-2.5 rounded-2xl text-xs font-extrabold text-center block">
                  + Add / Upload Excel Files
                  <input type="file" accept=".xlsx,.xls,.csv" multiple onChange={handleExcelUpload} className="hidden" />
                </label>
              </div>
            </aside>

            {/* Main Content */}
            <main className="flex-1 p-4 md:p-6 space-y-4">
              {/* Hero Banner */}
              <div className="hero-banner rounded-3xl p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-wider opacity-80">
                      Active View: {activeTab} • {records.length} / {allRecords.length} Trips • {batches.length} File(s)
                    </div>
                    <h1 className="text-xl md:text-2xl font-black">
                      {NAV_ITEMS.find(n => n.id === activeTab)?.label}
                    </h1>
                    {uploadStatus && (
                      <div className="text-[11px] font-mono text-rose-100 mt-1">{uploadStatus}</div>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <label className="px-3.5 py-1.5 rounded-full bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-mono font-bold cursor-pointer transition">
                      + Upload Excel (1 or Multiple)
                      <input
                        type="file"
                        accept=".xlsx,.xls,.csv"
                        multiple
                        onChange={handleExcelUpload}
                        className="hidden"
                      />
                    </label>

                    {batches.length > 0 && (
                      <button
                        type="button"
                        onClick={clearAllData}
                        className="px-3.5 py-1.5 rounded-full bg-rose-600 hover:bg-rose-700 text-white text-xs font-mono font-bold cursor-pointer transition"
                      >
                        Remove All
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={exportMergedExcel}
                      disabled={!records.length}
                      className="px-3.5 py-1.5 rounded-full bg-white/15 hover:bg-white/25 disabled:opacity-40 text-xs font-mono font-bold cursor-pointer"
                    >
                      Export Merged .xlsx
                    </button>

                    <div className="px-3.5 py-1.5 rounded-full bg-white/15 text-xs font-mono font-bold">
                      SLA {metrics.totalPerf}%
                    </div>
                  </div>
                </div>

                {batches.length > 0 && (
                  <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-white/15">
                    <span className="text-[10px] font-mono uppercase opacity-75">Loaded Files:</span>
                    {batches.map((b) => (
                      <div
                        key={b.id}
                        className="flex items-center gap-2 px-2.5 py-1 rounded-full bg-white/15 text-[11px] font-mono"
                      >
                        <span className="truncate max-w-[180px] font-bold">{b.fileName}</span>
                        <span className="opacity-75">({b.records.length})</span>
                        <button
                          type="button"
                          onClick={() => removeBatch(b.id)}
                          title="Remove this file"
                          className="ml-1 px-1.5 rounded-full bg-rose-500/80 hover:bg-rose-500 text-white font-black cursor-pointer"
                        >
                          ×
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Global Filter Bar: Month, Client, Status, Controlling Staff, Remarks */}
              <div className="glass-panel rounded-2xl p-3 flex flex-wrap items-center gap-2.5">
                <div className="flex flex-col gap-0.5 min-w-[125px] flex-1">
                  <label className="text-[9px] font-mono font-bold uppercase px-1" style={{ color: 'var(--text-muted)' }}>Month</label>
                  <select
                    value={selectedMonth}
                    onChange={e => setSelectedMonth(e.target.value)}
                    className="filter-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer"
                  >
                    <option value="">All Months</option>
                    {filterOptions.months.map(m => <option key={m} value={m}>{m}</option>)}
                  </select>
                </div>

                <div className="flex flex-col gap-0.5 min-w-[135px] flex-1">
                  <label className="text-[9px] font-mono font-bold uppercase px-1" style={{ color: 'var(--text-muted)' }}>Client</label>
                  <select
                    value={selectedClient}
                    onChange={e => setSelectedClient(e.target.value)}
                    className="filter-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer"
                  >
                    <option value="">All Clients</option>
                    {filterOptions.clients.map(c => <option key={c} value={c}>{c}</option>)}
                  </select>
                </div>

                <div className="flex flex-col gap-0.5 min-w-[125px] flex-1">
                  <label className="text-[9px] font-mono font-bold uppercase px-1" style={{ color: 'var(--text-muted)' }}>Status</label>
                  <select
                    value={selectedStatus}
                    onChange={e => setSelectedStatus(e.target.value)}
                    className="filter-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer"
                  >
                    <option value="">All Status</option>
                    <option value="On Time">On Time</option>
                    <option value="Delay">Delay</option>
                  </select>
                </div>

                <div className="flex flex-col gap-0.5 min-w-[155px] flex-1">
                  <label className="text-[9px] font-mono font-bold uppercase px-1" style={{ color: 'var(--text-muted)' }}>Controlling Staff</label>
                  <select
                    value={selectedStaff}
                    onChange={e => setSelectedStaff(e.target.value)}
                    className="filter-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer"
                  >
                    <option value="">All Controlling Staff</option>
                    {filterOptions.staffs.map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                </div>

                <div className="flex flex-col gap-0.5 min-w-[145px] flex-1">
                  <label className="text-[9px] font-mono font-bold uppercase px-1" style={{ color: 'var(--text-muted)' }}>Remarks</label>
                  <select
                    value={selectedRemarkFilter}
                    onChange={e => setSelectedRemarkFilter(e.target.value)}
                    className="filter-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer"
                  >
                    <option value="">All Remarks</option>
                    <option value="with">With Remarks</option>
                    <option value="without">Without Remarks</option>
                  </select>
                </div>

                {hasActiveFilters && (
                  <button
                    type="button"
                    onClick={resetFilters}
                    className="self-end px-3 py-1.5 rounded-xl bg-rose-700 hover:bg-rose-800 text-white text-xs font-mono font-bold cursor-pointer"
                  >
                    Reset
                  </button>
                )}
              </div>

              {/* KPI Cards with On-Time, Delay & Performance % */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {/* Total Trips Card */}
                <motion.div whileHover={{ y: -4 }} className="glass-panel rounded-2xl p-4 flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <div className="text-[11px] font-bold uppercase" style={{ color: 'var(--text-muted)' }}>Total Trips</div>
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-black bg-emerald-100 text-emerald-800">
                      Perf {metrics.totalPerf}%
                    </span>
                  </div>
                  <div className="text-3xl font-black font-mono mt-1" style={{ color: 'var(--num-total)' }}>{metrics.total}</div>
                  <div className="flex items-center gap-2 mt-2 pt-2 border-t text-[11px] font-mono font-bold" style={{ borderColor: 'var(--border-sub)' }}>
                    <span style={{ color: 'var(--num-closed)' }}>On-Time: {metrics.totalOnTime}</span>
                    <span className="opacity-40">|</span>
                    <span style={{ color: 'var(--num-delay)' }}>Delay: {metrics.totalDelay}</span>
                  </div>
                </motion.div>

                {/* Trip Closed Card */}
                <motion.div whileHover={{ y: -4 }} className="glass-panel rounded-2xl p-4 flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <div className="text-[11px] font-bold uppercase" style={{ color: 'var(--text-muted)' }}>Trip Closed</div>
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-black bg-emerald-100 text-emerald-800">
                      Perf {metrics.closedPerf}%
                    </span>
                  </div>
                  <div className="text-3xl font-black font-mono mt-1" style={{ color: 'var(--num-closed)' }}>{metrics.closedTotal}</div>
                  <div className="flex items-center gap-2 mt-2 pt-2 border-t text-[11px] font-mono font-bold" style={{ borderColor: 'var(--border-sub)' }}>
                    <span style={{ color: 'var(--num-closed)' }}>On-Time: {metrics.closedOnTime}</span>
                    <span className="opacity-40">|</span>
                    <span style={{ color: 'var(--num-delay)' }}>Delay: {metrics.closedDelay}</span>
                  </div>
                </motion.div>

                {/* In-Transit Card */}
                <motion.div whileHover={{ y: -4 }} className="glass-panel rounded-2xl p-4 flex flex-col justify-between">
                  <div className="text-[11px] font-bold uppercase" style={{ color: 'var(--text-muted)' }}>In-Transit</div>
                  <div className="text-3xl font-black font-mono mt-1" style={{ color: 'var(--num-transit)' }}>{metrics.inTransit}</div>
                  <div className="mt-2 pt-2 border-t text-[11px] font-mono font-semibold" style={{ borderColor: 'var(--border-sub)', color: 'var(--text-muted)' }}>
                    Active on road
                  </div>
                </motion.div>

                {/* Delayed Card */}
                <motion.div whileHover={{ y: -4 }} className="glass-panel rounded-2xl p-4 flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <div className="text-[11px] font-bold uppercase" style={{ color: 'var(--text-muted)' }}>Delayed</div>
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-black bg-rose-100 text-rose-800">
                      {metrics.delayPct}%
                    </span>
                  </div>
                  <div className="text-3xl font-black font-mono mt-1" style={{ color: 'var(--num-delay)' }}>{metrics.totalDelay}</div>
                  <div className="mt-2 pt-2 border-t text-[11px] font-mono font-semibold" style={{ borderColor: 'var(--border-sub)', color: 'var(--text-muted)' }}>
                    Out of {metrics.total} trips
                  </div>
                </motion.div>
              </div>

              {/* Active View Table */}
              <div key={activeTab} className="glass-panel rounded-3xl p-4 overflow-x-auto">
                {records.length === 0 ? (
                  <div className="text-center py-10 text-xs font-mono" style={{ color: 'var(--text-muted)' }}>
                    No matching trips found. Try resetting filters or uploading Excel files.
                  </div>
                ) : (
                  <>
                    {activeTab === 'overall' && (
                      <table className="w-full grid-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5">ROUTE</th>
                            <th className="text-center px-3 py-2.5">TOTAL</th>
                            <th className="text-center px-3 py-2.5">CLOSED</th>
                            <th className="text-center px-3 py-2.5">ON-TIME</th>
                            <th className="text-center px-3 py-2.5">DELAYED</th>
                            <th className="text-center px-3 py-2.5">PERF %</th>
                          </tr>
                        </thead>
                        <tbody>
                          {routeStats.map(r => (
                            <tr key={r.name}>
                              <td className="px-3 py-2.5 font-semibold">{r.name}</td>
                              <td className="px-3 py-2.5 text-center font-mono">{r.total}</td>
                              <td className="px-3 py-2.5 text-center font-mono">{r.closed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold" style={{ color: 'var(--num-closed)' }}>{r.onTime}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold" style={{ color: 'var(--num-delay)' }}>{r.delayed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-black">{r.sla}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}

                    {activeTab === 'client' && (
                      <table className="w-full grid-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5">CLIENT</th>
                            <th className="text-center px-3 py-2.5">TOTAL</th>
                            <th className="text-center px-3 py-2.5">ON-TIME</th>
                            <th className="text-center px-3 py-2.5">DELAYED</th>
                            <th className="text-center px-3 py-2.5">PERF %</th>
                          </tr>
                        </thead>
                        <tbody>
                          {clientStats.map(c => (
                            <tr key={c.name}>
                              <td className="px-3 py-2.5 font-bold">{c.name}</td>
                              <td className="px-3 py-2.5 text-center font-mono">{c.total}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold" style={{ color: 'var(--num-closed)' }}>{c.onTime}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold" style={{ color: 'var(--num-delay)' }}>{c.delayed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-black">{c.sla}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}

                    {activeTab === 'staff' && (
                      <table className="w-full grid-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5">CONTROLLING STAFF</th>
                            <th className="text-center px-3 py-2.5">TOTAL</th>
                            <th className="text-center px-3 py-2.5">ON-TIME</th>
                            <th className="text-center px-3 py-2.5">DELAYED</th>
                            <th className="text-center px-3 py-2.5">PERF %</th>
                          </tr>
                        </thead>
                        <tbody>
                          {staffStats.map(s => (
                            <tr key={s.name}>
                              <td className="px-3 py-2.5 font-bold">{s.name}</td>
                              <td className="px-3 py-2.5 text-center font-mono">{s.total}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold" style={{ color: 'var(--num-closed)' }}>{s.onTime}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold" style={{ color: 'var(--num-delay)' }}>{s.delayed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-black">{s.sla}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}

                    {activeTab === 'arrival' && (
                      <table className="w-full grid-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5">DATE</th>
                            <th className="text-left px-3 py-2.5">VEHICLE</th>
                            <th className="text-left px-3 py-2.5">CLIENT</th>
                            <th className="text-left px-3 py-2.5">CONTROLLING STAFF</th>
                            <th className="text-left px-3 py-2.5">ROUTE</th>
                            <th className="text-left px-3 py-2.5">STATUS</th>
                            <th className="text-left px-3 py-2.5">REMARKS</th>
                          </tr>
                        </thead>
                        <tbody>
                          {records.map((r, idx) => (
                            <tr key={`${r.id}-${idx}`}>
                              <td className="px-3 py-2.5 font-mono">{r.date}</td>
                              <td className="px-3 py-2.5 font-mono font-bold">{r.vehicleNo}</td>
                              <td className="px-3 py-2.5">{sanitizeClient(r.client)}</td>
                              <td className="px-3 py-2.5">{r.staff}</td>
                              <td className="px-3 py-2.5">{r.route}</td>
                              <td className="px-3 py-2.5 font-bold" style={{ color: isDelayed(r) ? 'var(--num-delay)' : 'var(--num-closed)' }}>
                                {isDelayed(r) ? 'Delay' : 'On Time'}
                              </td>
                              <td className="px-3 py-2.5">{r.remarks || '-'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}

                    {activeTab === 'delay' && (
                      <table className="w-full grid-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5">DATE</th>
                            <th className="text-left px-3 py-2.5">VEHICLE</th>
                            <th className="text-left px-3 py-2.5">CLIENT</th>
                            <th className="text-left px-3 py-2.5">CONTROLLING STAFF</th>
                            <th className="text-left px-3 py-2.5">ROUTE</th>
                            <th className="text-left px-3 py-2.5">REMARK</th>
                          </tr>
                        </thead>
                        <tbody>
                          {delayedRows.map((r, idx) => (
                            <tr key={`${r.id}-${idx}`}>
                              <td className="px-3 py-2.5 font-mono">{r.date}</td>
                              <td className="px-3 py-2.5 font-mono font-bold">{r.vehicleNo}</td>
                              <td className="px-3 py-2.5">{sanitizeClient(r.client)}</td>
                              <td className="px-3 py-2.5">{r.staff}</td>
                              <td className="px-3 py-2.5">{r.route}</td>
                              <td className="px-3 py-2.5 font-semibold" style={{ color: 'var(--num-delay)' }}>{r.remarks || 'Delayed'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}

                    {activeTab === 'ai_review' && (
                      <div className="space-y-3">
                        <div className="flex flex-wrap gap-2">
                          {['ALL', 'Breakdown', 'Traffic Jam', 'Single Driver'].map(cat => (
                            <button
                              key={cat}
                              type="button"
                              onClick={() => setAiCategory(cat)}
                              className={`px-3 py-1.5 rounded-xl text-xs font-bold cursor-pointer ${aiCategory === cat ? 'sidebar-active' : 'border'}`}
                            >
                              {cat}
                            </button>
                          ))}
                        </div>
                        <table className="w-full grid-table text-xs">
                          <thead>
                            <tr>
                              <th className="text-left px-3 py-2.5">VEHICLE</th>
                              <th className="text-left px-3 py-2.5">CONTROLLING STAFF</th>
                              <th className="text-left px-3 py-2.5">REMARK</th>
                              <th className="text-left px-3 py-2.5">RECOMMENDED ACTION</th>
                            </tr>
                          </thead>
                          <tbody>
                            {delayedRows
                              .filter(r => aiCategory === 'ALL' || (r.remarks || '').toLowerCase().includes(aiCategory.toLowerCase().split(' ')[0]))
                              .map((r, idx) => (
                                <tr key={`${r.id}-${idx}`}>
                                  <td className="px-3 py-2.5 font-mono font-bold">{r.vehicleNo}</td>
                                  <td className="px-3 py-2.5">{r.staff}</td>
                                  <td className="px-3 py-2.5">{r.remarks || '-'}</td>
                                  <td className="px-3 py-2.5" style={{ color: 'var(--accent)' }}>Escalate with controlling staff & verify GPS log</td>
                                </tr>
                              ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </>
                )}
              </div>
            </main>
          </div>
        </MotionConfig>
      );
    }

    ReactDOM.createRoot(document.getElementById('root')).render(
      <ErrorBoundary><App /></ErrorBoundary>
    );
  </script>
</body>
</html>
"""

components.html(html_code, height=920, scrolling=True)
