import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="FleetPro Operations Dashboard",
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
  <title>FleetPro Operations Dashboard</title>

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
      --bg-deep: #060B19;
      --bg-card: rgba(14, 22, 46, 0.78);
      --bg-sidebar: rgba(9, 15, 34, 0.92);
      --border-neon: rgba(56, 189, 248, 0.22);
      --border-sub: rgba(148, 163, 184, 0.14);
      --text-main: #F1F5F9;
      --text-muted: #94A3B8;
    }

    body {
      background-color: var(--bg-deep);
      background-image:
        radial-gradient(circle at 12% 10%, rgba(37, 99, 235, 0.22), transparent 40%),
        radial-gradient(circle at 88% 15%, rgba(168, 85, 247, 0.18), transparent 42%),
        radial-gradient(circle at 50% 95%, rgba(16, 185, 129, 0.12), transparent 45%);
      background-attachment: fixed;
      color: var(--text-main);
      font-family: 'Plus Jakarta Sans', sans-serif;
      min-height: 100vh;
      overflow-x: hidden;
      margin: 0;
    }

    .neon-card {
      background: var(--bg-card);
      backdrop-filter: blur(16px);
      -webkit-backdrop-filter: blur(16px);
      border: 1px solid var(--border-neon);
      box-shadow: 0 12px 32px -12px rgba(0, 0, 0, 0.65), inset 0 1px 0 rgba(255, 255, 255, 0.06);
    }

    .neon-sidebar {
      background: var(--bg-sidebar);
      border-right: 1px solid var(--border-neon);
      box-shadow: 8px 0 30px rgba(0, 0, 0, 0.5);
    }

    .nav-active {
      background: linear-gradient(90deg, #2563EB 0%, #06B6D4 100%);
      color: #FFFFFF;
      box-shadow: 0 0 20px rgba(37, 99, 235, 0.55);
    }

    .kpi-blue { background: linear-gradient(135deg, #1D4ED8 0%, #0284C7 100%); box-shadow: 0 10px 25px -8px rgba(2, 132, 199, 0.55); }
    .kpi-green { background: linear-gradient(135deg, #059669 0%, #10B981 100%); box-shadow: 0 10px 25px -8px rgba(16, 185, 129, 0.5); }
    .kpi-amber { background: linear-gradient(135deg, #D97706 0%, #EA580C 100%); box-shadow: 0 10px 25px -8px rgba(234, 88, 12, 0.5); }
    .kpi-purple { background: linear-gradient(135deg, #7E22CE 0%, #DB2777 100%); box-shadow: 0 10px 25px -8px rgba(219, 39, 119, 0.5); }

    .dark-select {
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid rgba(56, 189, 248, 0.28);
      color: #F8FAFC;
    }
    .dark-select option {
      background: #0F172A;
      color: #F8FAFC;
    }

    .dark-table {
      border-collapse: separate;
      border-spacing: 0;
      width: 100%;
    }
    .dark-table th {
      background: rgba(30, 41, 59, 0.85);
      color: #38BDF8;
      font-weight: 800;
      font-size: 0.68rem;
      letter-spacing: 0.06em;
      border-bottom: 1px solid var(--border-neon);
    }
    .dark-table td {
      border-bottom: 1px solid var(--border-sub);
      color: #E2E8F0;
    }
    .dark-table tbody tr:hover {
      background: rgba(56, 189, 248, 0.08);
    }

    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #090F22; }
    ::-webkit-scrollbar-thumb { background: #1E3A8A; border-radius: 99px; }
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
            <div className="p-6 m-4 rounded-2xl bg-rose-950 text-rose-100 font-mono text-xs border border-rose-500">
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

      const filterOptions = useMemo(() => {
        const months = Array.from(new Set(allRecords.map(r => r._month).filter(Boolean))).sort();
        const clients = Array.from(new Set(allRecords.map(r => sanitizeClient(r.client)).filter(Boolean))).sort();
        const staffs = Array.from(new Set(allRecords.map(r => r.staff).filter(Boolean))).sort();
        return { months, clients, staffs };
      }, [allRecords]);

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
          if (isDelayed(r)) map[k].delayed += 1;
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

      // Trend by Date (last 8 dates)
      const trendData = useMemo(() => {
        const map = {};
        records.forEach(r => {
          const k = r.date || 'Unknown';
          if (!map[k]) map[k] = { label: k.slice(5), full: k, total: 0, onTime: 0, delayed: 0 };
          map[k].total += 1;
          if (isDelayed(r)) map[k].delayed += 1;
          else map[k].onTime += 1;
        });
        return Object.values(map).sort((a, b) => a.full.localeCompare(b.full)).slice(-8);
      }, [records]);

      const maxTrend = Math.max(1, ...trendData.map(d => d.total));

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
          setUploadStatus(`Merged ${newBatches.length} file(s) (+${addedRows} rows). Saved until removed.`);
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
        XLSX.writeFile(wb, `FleetPro_Report_${new Date().toISOString().slice(0, 10)}.xlsx`);
      };

      // Donut Chart math
      const donutRadius = 42;
      const donutCirc = 2 * Math.PI * donutRadius;
      const onTimeRatio = metrics.total ? metrics.totalOnTime / metrics.total : 1;
      const delayRatio = metrics.total ? metrics.totalDelay / metrics.total : 0;
      const transitRatio = metrics.total ? metrics.inTransit / metrics.total : 0;

      const topDelayedRoute = routeStats.slice().sort((a, b) => b.delayed - a.delayed)[0];
      const topClient = clientStats[0];

      return (
        <MotionConfig reducedMotion="user">
          <div className="flex flex-col md:flex-row min-h-screen">
            {/* Sidebar */}
            <aside className="w-full md:w-64 neon-sidebar p-4 flex flex-col gap-4 shrink-0 z-20">
              <div className="flex items-center gap-3 px-2 py-2 border-b border-slate-800">
                <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center shadow-lg shadow-cyan-500/30 font-black text-slate-950 text-sm">
                  FP
                </div>
                <div>
                  <div className="font-black text-base tracking-wide text-white leading-tight">FleetPro</div>
                  <div className="text-[10px] font-mono text-cyan-400">Drive Smarter • AI Ops</div>
                </div>
              </div>

              <nav className="flex md:flex-col gap-1.5 overflow-x-auto pb-1">
                {NAV_ITEMS.map(item => {
                  const active = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setActiveTab(item.id)}
                      className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-bold text-left whitespace-nowrap cursor-pointer transition-all ${
                        active ? 'nav-active' : 'text-slate-300 hover:bg-slate-800/70 hover:text-white'
                      }`}
                    >
                      <NavIcon name={item.icon} />
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </nav>

              {/* Uploaded Files Manager */}
              <div className="mt-auto space-y-2.5 pt-3 border-t border-slate-800">
                <div className="flex items-center justify-between text-[10px] font-mono font-bold text-slate-400">
                  <span>LOADED FILES ({batches.length})</span>
                  {batches.length > 0 && (
                    <button type="button" onClick={clearAllData} className="text-rose-400 hover:text-rose-300 cursor-pointer">
                      Remove All
                    </button>
                  )}
                </div>

                <div className="max-h-36 overflow-y-auto space-y-1.5 pr-1">
                  {batches.length === 0 ? (
                    <div className="text-[10px] p-2.5 rounded-xl border border-slate-800 text-center text-slate-400">
                      No files loaded.
                      <button type="button" onClick={restoreDemoData} className="block mx-auto mt-1 text-cyan-400 underline font-bold cursor-pointer">
                        Load Demo
                      </button>
                    </div>
                  ) : (
                    batches.map((b) => (
                      <div key={b.id} className="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-xl text-[10px] bg-slate-900/90 border border-slate-800">
                        <div className="truncate">
                          <div className="font-bold text-slate-200 truncate">{b.fileName}</div>
                          <div className="font-mono text-slate-400">{b.records.length} rows • {b.uploadedAt}</div>
                        </div>
                        <button
                          type="button"
                          onClick={() => removeBatch(b.id)}
                          title="Remove file"
                          className="px-1.5 py-0.5 rounded-md font-black text-rose-400 hover:bg-rose-500/20 cursor-pointer shrink-0"
                        >
                          ×
                        </button>
                      </div>
                    ))
                  )}
                </div>

                <label className="cursor-pointer block text-center px-4 py-2.5 rounded-xl text-xs font-extrabold text-white bg-gradient-to-r from-blue-600 to-cyan-500 hover:opacity-95 shadow-lg shadow-blue-600/30">
                  + Upload Excel Files
                  <input type="file" accept=".xlsx,.xls,.csv" multiple onChange={handleExcelUpload} className="hidden" />
                </label>
              </div>
            </aside>

            {/* Main Content */}
            <main className="flex-1 p-4 md:p-6 space-y-4">
              {/* Top Header */}
              <div className="neon-card rounded-2xl p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h1 className="text-xl md:text-2xl font-black text-white tracking-tight">
                      Fleet Operation Dashboard
                    </h1>
                    <div className="text-[11px] font-mono text-cyan-300/90">
                      Real-Time Performance • {records.length} / {allRecords.length} Trips • {batches.length} File(s)
                    </div>
                    {uploadStatus && (
                      <div className="text-[11px] font-mono text-emerald-400 mt-1">{uploadStatus}</div>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <label className="px-3.5 py-2 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:opacity-95 text-white text-xs font-bold cursor-pointer shadow-lg shadow-emerald-500/25">
                      + Upload Excel (1 or Multiple)
                      <input type="file" accept=".xlsx,.xls,.csv" multiple onChange={handleExcelUpload} className="hidden" />
                    </label>

                    {batches.length > 0 && (
                      <button
                        type="button"
                        onClick={clearAllData}
                        className="px-3.5 py-2 rounded-xl bg-rose-600/90 hover:bg-rose-600 text-white text-xs font-bold cursor-pointer"
                      >
                        Remove All
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={exportMergedExcel}
                      disabled={!records.length}
                      className="px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-40 text-white text-xs font-bold cursor-pointer shadow-lg shadow-blue-600/25"
                    >
                      Export .xlsx
                    </button>
                  </div>
                </div>

                {/* Loaded File Chips */}
                {batches.length > 0 && (
                  <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-800">
                    <span className="text-[10px] font-mono uppercase text-slate-400">Active Files:</span>
                    {batches.map((b) => (
                      <div key={b.id} className="flex items-center gap-2 px-2.5 py-1 rounded-full bg-slate-800/90 border border-cyan-500/30 text-[11px] font-mono text-cyan-100">
                        <span className="truncate max-w-[180px] font-bold">{b.fileName}</span>
                        <span className="text-slate-400">({b.records.length})</span>
                        <button
                          type="button"
                          onClick={() => removeBatch(b.id)}
                          className="ml-0.5 px-1.5 rounded-full bg-rose-500/80 hover:bg-rose-500 text-white font-black cursor-pointer"
                        >
                          ×
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* 5 Global Filters Bar */}
              <div className="neon-card rounded-2xl p-3 flex flex-wrap items-center gap-2.5">
                <div className="flex flex-col gap-1 min-w-[125px] flex-1">
                  <label className="text-[10px] font-mono font-bold uppercase text-cyan-400 px-1">Month</label>
                  <select value={selectedMonth} onChange={e => setSelectedMonth(e.target.value)} className="dark-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer">
                    <option value="">All Months</option>
                    {filterOptions.months.map(m => <option key={m} value={m}>{m}</option>)}
                  </select>
                </div>

                <div className="flex flex-col gap-1 min-w-[135px] flex-1">
                  <label className="text-[10px] font-mono font-bold uppercase text-cyan-400 px-1">Client</label>
                  <select value={selectedClient} onChange={e => setSelectedClient(e.target.value)} className="dark-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer">
                    <option value="">All Clients</option>
                    {filterOptions.clients.map(c => <option key={c} value={c}>{c}</option>)}
                  </select>
                </div>

                <div className="flex flex-col gap-1 min-w-[125px] flex-1">
                  <label className="text-[10px] font-mono font-bold uppercase text-cyan-400 px-1">Status</label>
                  <select value={selectedStatus} onChange={e => setSelectedStatus(e.target.value)} className="dark-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer">
                    <option value="">All Status</option>
                    <option value="On Time">On Time</option>
                    <option value="Delay">Delay</option>
                  </select>
                </div>

                <div className="flex flex-col gap-1 min-w-[155px] flex-1">
                  <label className="text-[10px] font-mono font-bold uppercase text-cyan-400 px-1">Controlling Staff</label>
                  <select value={selectedStaff} onChange={e => setSelectedStaff(e.target.value)} className="dark-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer">
                    <option value="">All Controlling Staff</option>
                    {filterOptions.staffs.map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                </div>

                <div className="flex flex-col gap-1 min-w-[145px] flex-1">
                  <label className="text-[10px] font-mono font-bold uppercase text-cyan-400 px-1">Remarks</label>
                  <select value={selectedRemarkFilter} onChange={e => setSelectedRemarkFilter(e.target.value)} className="dark-select px-3 py-1.5 rounded-xl text-xs font-bold outline-none cursor-pointer">
                    <option value="">All Remarks</option>
                    <option value="with">With Remarks</option>
                    <option value="without">Without Remarks</option>
                  </select>
                </div>

                {hasActiveFilters && (
                  <button type="button" onClick={resetFilters} className="self-end px-3.5 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-mono font-bold cursor-pointer">
                    Reset
                  </button>
                )}
              </div>

              {/* Vibrant Gradient KPI Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
                <motion.div whileHover={{ y: -4 }} className="kpi-blue rounded-2xl p-4 text-white flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider opacity-90">Total Trips</span>
                    <span className="px-2 py-0.5 rounded-full bg-white/20 text-[10px] font-mono font-black">Perf {metrics.totalPerf}%</span>
                  </div>
                  <div className="text-3xl font-black font-mono my-1">{metrics.total}</div>
                  <div className="flex items-center gap-2 pt-2 border-t border-white/20 text-[11px] font-mono font-bold">
                    <span>On-Time: {metrics.totalOnTime}</span>
                    <span className="opacity-50">|</span>
                    <span className="text-rose-200">Delay: {metrics.totalDelay}</span>
                  </div>
                </motion.div>

                <motion.div whileHover={{ y: -4 }} className="kpi-green rounded-2xl p-4 text-white flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider opacity-90">Trip Closed</span>
                    <span className="px-2 py-0.5 rounded-full bg-white/20 text-[10px] font-mono font-black">Perf {metrics.closedPerf}%</span>
                  </div>
                  <div className="text-3xl font-black font-mono my-1">{metrics.closedTotal}</div>
                  <div className="flex items-center gap-2 pt-2 border-t border-white/20 text-[11px] font-mono font-bold">
                    <span>On-Time: {metrics.closedOnTime}</span>
                    <span className="opacity-50">|</span>
                    <span className="text-rose-200">Delay: {metrics.closedDelay}</span>
                  </div>
                </motion.div>

                <motion.div whileHover={{ y: -4 }} className="kpi-amber rounded-2xl p-4 text-white flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider opacity-90">In-Transit</span>
                    <span className="px-2 py-0.5 rounded-full bg-white/20 text-[10px] font-mono font-black">Live</span>
                  </div>
                  <div className="text-3xl font-black font-mono my-1">{metrics.inTransit}</div>
                  <div className="pt-2 border-t border-white/20 text-[11px] font-mono font-semibold opacity-90">
                    Active vehicles on route
                  </div>
                </motion.div>

                <motion.div whileHover={{ y: -4 }} className="kpi-purple rounded-2xl p-4 text-white flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider opacity-90">Delayed Trips</span>
                    <span className="px-2 py-0.5 rounded-full bg-white/20 text-[10px] font-mono font-black">{metrics.delayPct}%</span>
                  </div>
                  <div className="text-3xl font-black font-mono my-1">{metrics.totalDelay}</div>
                  <div className="pt-2 border-t border-white/20 text-[11px] font-mono font-semibold opacity-90">
                    Out of {metrics.total} filtered trips
                  </div>
                </motion.div>
              </div>

              {/* FleetPro Visual Analytics Grid (Shown on Overall Tab) */}
              {activeTab === 'overall' && records.length > 0 && (
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                  {/* Performance Trend Bar Chart */}
                  <div className="neon-card rounded-2xl p-4 lg:col-span-2 flex flex-col justify-between">
                    <div className="flex items-center justify-between mb-3">
                      <div className="font-extrabold text-sm text-white">Performance Trend (By Date)</div>
                      <div className="flex items-center gap-3 text-[10px] font-mono">
                        <span className="flex items-center gap-1 text-cyan-300"><span className="w-2 h-2 rounded-full bg-cyan-400"></span>On-Time</span>
                        <span className="flex items-center gap-1 text-fuchsia-300"><span className="w-2 h-2 rounded-full bg-fuchsia-500"></span>Delayed</span>
                      </div>
                    </div>
                    <div className="flex items-end justify-between gap-2 h-36 pt-4 px-2">
                      {trendData.map((d) => {
                        const onH = Math.max(6, Math.round((d.onTime / maxTrend) * 100));
                        const delH = Math.max(d.delayed ? 6 : 0, Math.round((d.delayed / maxTrend) * 100));
                        return (
                          <div key={d.full} className="flex-1 flex flex-col items-center gap-1.5">
                            <div className="w-full flex items-end justify-center gap-1 h-24">
                              <div
                                title={`On-Time: ${d.onTime}`}
                                className="w-3.5 rounded-t-md bg-gradient-to-t from-blue-600 to-cyan-400 shadow-lg shadow-cyan-500/30"
                                style={{ height: `${onH}%` }}
                              />
                              <div
                                title={`Delayed: ${d.delayed}`}
                                className="w-3.5 rounded-t-md bg-gradient-to-t from-purple-700 to-fuchsia-500 shadow-lg shadow-fuchsia-500/30"
                                style={{ height: `${delH}%` }}
                              />
                            </div>
                            <div className="text-[10px] font-mono text-slate-400">{d.label}</div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* AI Performance Insights */}
                  <div className="neon-card rounded-2xl p-4 space-y-2.5">
                    <div className="font-extrabold text-sm text-white flex items-center gap-2">
                      <span className="text-cyan-400">✦</span> AI Performance Insights
                    </div>
                    <div className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30">
                      <div className="text-xs font-bold text-emerald-400">SLA Status: {metrics.totalPerf}%</div>
                      <div className="text-[11px] text-slate-300 mt-0.5">
                        {metrics.totalOnTime} trips delivered on-time out of {metrics.total} total trips.
                      </div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30">
                      <div className="text-xs font-bold text-amber-400">Action Required</div>
                      <div className="text-[11px] text-slate-300 mt-0.5">
                        {topDelayedRoute && topDelayedRoute.delayed > 0
                          ? `Highest delays on ${topDelayedRoute.name} (${topDelayedRoute.delayed} delayed).`
                          : 'Zero route bottlenecks detected in current filter.'}
                      </div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-purple-500/10 border border-purple-500/30">
                      <div className="text-xs font-bold text-purple-300">Top Client Volume</div>
                      <div className="text-[11px] text-slate-300 mt-0.5">
                        {topClient ? `${topClient.name}: ${topClient.total} trips (${topClient.sla}% SLA).` : 'Upload Excel to see client insights.'}
                      </div>
                    </div>
                  </div>

                  {/* Client Performance Bars */}
                  <div className="neon-card rounded-2xl p-4 space-y-2.5">
                    <div className="font-extrabold text-sm text-white">Client Performance</div>
                    <div className="space-y-2.5">
                      {clientStats.slice(0, 5).map(c => (
                        <div key={c.name} className="space-y-1">
                          <div className="flex justify-between text-[11px] font-bold">
                            <span className="text-slate-200 truncate">{c.name}</span>
                            <span className="font-mono text-cyan-300">{c.sla}%</span>
                          </div>
                          <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                            <div className="h-full rounded-full bg-gradient-to-r from-blue-500 via-cyan-400 to-purple-500" style={{ width: `${c.sla}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Trip Status Donut */}
                  <div className="neon-card rounded-2xl p-4 flex items-center justify-between gap-4">
                    <div className="relative w-28 h-28 shrink-0">
                      <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
                        <circle cx="50" cy="50" r={donutRadius} fill="transparent" stroke="#1E293B" strokeWidth="11" />
                        <circle
                          cx="50" cy="50" r={donutRadius} fill="transparent" stroke="#10B981" strokeWidth="11"
                          strokeDasharray={`${onTimeRatio * donutCirc} ${donutCirc}`}
                        />
                        <circle
                          cx="50" cy="50" r={donutRadius} fill="transparent" stroke="#F43F5E" strokeWidth="11"
                          strokeDasharray={`${delayRatio * donutCirc} ${donutCirc}`}
                          strokeDashoffset={-(onTimeRatio * donutCirc)}
                        />
                      </svg>
                      <div className="absolute inset-0 flex flex-col items-center justify-center">
                        <div className="text-lg font-black font-mono text-white">{metrics.total}</div>
                        <div className="text-[9px] uppercase text-slate-400">Total</div>
                      </div>
                    </div>
                    <div className="flex-1 space-y-2 text-xs font-mono">
                      <div className="font-sans font-extrabold text-sm text-white mb-1">Trip Status</div>
                      <div className="flex items-center justify-between">
                        <span className="flex items-center gap-1.5 text-emerald-400"><span className="w-2 h-2 rounded-full bg-emerald-400"></span>On-Time</span>
                        <span className="font-bold text-white">{metrics.totalOnTime}</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="flex items-center gap-1.5 text-rose-400"><span className="w-2 h-2 rounded-full bg-rose-400"></span>Delayed</span>
                        <span className="font-bold text-white">{metrics.totalDelay}</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="flex items-center gap-1.5 text-amber-400"><span className="w-2 h-2 rounded-full bg-amber-400"></span>In-Transit</span>
                        <span className="font-bold text-white">{metrics.inTransit}</span>
                      </div>
                    </div>
                  </div>

                  {/* Route Efficiency */}
                  <div className="neon-card rounded-2xl p-4 space-y-2.5">
                    <div className="font-extrabold text-sm text-white">Route Efficiency</div>
                    <div className="space-y-2.5">
                      {routeStats.slice(0, 5).map(r => (
                        <div key={r.name} className="space-y-1">
                          <div className="flex justify-between text-[11px] font-bold gap-2">
                            <span className="text-slate-200 truncate">{r.name}</span>
                            <span className="font-mono text-emerald-400 shrink-0">{r.sla}%</span>
                          </div>
                          <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                            <div className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-emerald-400" style={{ width: `${r.sla}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Active View Data Table */}
              <div key={activeTab} className="neon-card rounded-2xl p-4 overflow-x-auto">
                <div className="font-extrabold text-sm text-white mb-3">
                  {NAV_ITEMS.find(n => n.id === activeTab)?.label} — Detailed Report
                </div>
                {records.length === 0 ? (
                  <div className="text-center py-10 text-xs font-mono text-slate-400">
                    No matching trips found. Try resetting filters or uploading Excel files.
                  </div>
                ) : (
                  <>
                    {activeTab === 'overall' && (
                      <table className="dark-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5 rounded-tl-xl">ROUTE</th>
                            <th className="text-center px-3 py-2.5">TOTAL</th>
                            <th className="text-center px-3 py-2.5">CLOSED</th>
                            <th className="text-center px-3 py-2.5">ON-TIME</th>
                            <th className="text-center px-3 py-2.5">DELAYED</th>
                            <th className="text-center px-3 py-2.5 rounded-tr-xl">PERF %</th>
                          </tr>
                        </thead>
                        <tbody>
                          {routeStats.map(r => (
                            <tr key={r.name}>
                              <td className="px-3 py-2.5 font-semibold text-white">{r.name}</td>
                              <td className="px-3 py-2.5 text-center font-mono">{r.total}</td>
                              <td className="px-3 py-2.5 text-center font-mono">{r.closed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold text-emerald-400">{r.onTime}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold text-rose-400">{r.delayed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-black text-cyan-300">{r.sla}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}

                    {activeTab === 'client' && (
                      <table className="dark-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5 rounded-tl-xl">CLIENT</th>
                            <th className="text-center px-3 py-2.5">TOTAL</th>
                            <th className="text-center px-3 py-2.5">ON-TIME</th>
                            <th className="text-center px-3 py-2.5">DELAYED</th>
                            <th className="text-center px-3 py-2.5 rounded-tr-xl">PERF %</th>
                          </tr>
                        </thead>
                        <tbody>
                          {clientStats.map(c => (
                            <tr key={c.name}>
                              <td className="px-3 py-2.5 font-bold text-white">{c.name}</td>
                              <td className="px-3 py-2.5 text-center font-mono">{c.total}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold text-emerald-400">{c.onTime}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold text-rose-400">{c.delayed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-black text-cyan-300">{c.sla}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}

                    {activeTab === 'staff' && (
                      <table className="dark-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5 rounded-tl-xl">CONTROLLING STAFF</th>
                            <th className="text-center px-3 py-2.5">TOTAL</th>
                            <th className="text-center px-3 py-2.5">ON-TIME</th>
                            <th className="text-center px-3 py-2.5">DELAYED</th>
                            <th className="text-center px-3 py-2.5 rounded-tr-xl">PERF %</th>
                          </tr>
                        </thead>
                        <tbody>
                          {staffStats.map(s => (
                            <tr key={s.name}>
                              <td className="px-3 py-2.5 font-bold text-white">{s.name}</td>
                              <td className="px-3 py-2.5 text-center font-mono">{s.total}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold text-emerald-400">{s.onTime}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold text-rose-400">{s.delayed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-black text-cyan-300">{s.sla}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}

                    {activeTab === 'arrival' && (
                      <table className="dark-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5 rounded-tl-xl">DATE</th>
                            <th className="text-left px-3 py-2.5">VEHICLE</th>
                            <th className="text-left px-3 py-2.5">CLIENT</th>
                            <th className="text-left px-3 py-2.5">CONTROLLING STAFF</th>
                            <th className="text-left px-3 py-2.5">ROUTE</th>
                            <th className="text-left px-3 py-2.5">STATUS</th>
                            <th className="text-left px-3 py-2.5 rounded-tr-xl">REMARKS</th>
                          </tr>
                        </thead>
                        <tbody>
                          {records.map((r, idx) => (
                            <tr key={`${r.id}-${idx}`}>
                              <td className="px-3 py-2.5 font-mono">{r.date}</td>
                              <td className="px-3 py-2.5 font-mono font-bold text-cyan-300">{r.vehicleNo}</td>
                              <td className="px-3 py-2.5">{sanitizeClient(r.client)}</td>
                              <td className="px-3 py-2.5">{r.staff}</td>
                              <td className="px-3 py-2.5">{r.route}</td>
                              <td className={`px-3 py-2.5 font-bold ${isDelayed(r) ? 'text-rose-400' : 'text-emerald-400'}`}>
                                {isDelayed(r) ? 'Delay' : 'On Time'}
                              </td>
                              <td className="px-3 py-2.5 text-slate-300">{r.remarks || '-'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}

                    {activeTab === 'delay' && (
                      <table className="dark-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5 rounded-tl-xl">DATE</th>
                            <th className="text-left px-3 py-2.5">VEHICLE</th>
                            <th className="text-left px-3 py-2.5">CLIENT</th>
                            <th className="text-left px-3 py-2.5">CONTROLLING STAFF</th>
                            <th className="text-left px-3 py-2.5">ROUTE</th>
                            <th className="text-left px-3 py-2.5 rounded-tr-xl">REMARK</th>
                          </tr>
                        </thead>
                        <tbody>
                          {delayedRows.map((r, idx) => (
                            <tr key={`${r.id}-${idx}`}>
                              <td className="px-3 py-2.5 font-mono">{r.date}</td>
                              <td className="px-3 py-2.5 font-mono font-bold text-cyan-300">{r.vehicleNo}</td>
                              <td className="px-3 py-2.5">{sanitizeClient(r.client)}</td>
                              <td className="px-3 py-2.5">{r.staff}</td>
                              <td className="px-3 py-2.5">{r.route}</td>
                              <td className="px-3 py-2.5 font-semibold text-rose-400">{r.remarks || 'Delayed'}</td>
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
                              className={`px-3.5 py-1.5 rounded-xl text-xs font-bold cursor-pointer ${
                                aiCategory === cat ? 'nav-active' : 'bg-slate-800 text-slate-300 border border-slate-700'
                              }`}
                            >
                              {cat}
                            </button>
                          ))}
                        </div>
                        <table className="dark-table text-xs">
                          <thead>
                            <tr>
                              <th className="text-left px-3 py-2.5 rounded-tl-xl">VEHICLE</th>
                              <th className="text-left px-3 py-2.5">CONTROLLING STAFF</th>
                              <th className="text-left px-3 py-2.5">REMARK</th>
                              <th className="text-left px-3 py-2.5 rounded-tr-xl">RECOMMENDED ACTION</th>
                            </tr>
                          </thead>
                          <tbody>
                            {delayedRows
                              .filter(r => aiCategory === 'ALL' || (r.remarks || '').toLowerCase().includes(aiCategory.toLowerCase().split(' ')[0]))
                              .map((r, idx) => (
                                <tr key={`${r.id}-${idx}`}>
                                  <td className="px-3 py-2.5 font-mono font-bold text-cyan-300">{r.vehicleNo}</td>
                                  <td className="px-3 py-2.5">{r.staff}</td>
                                  <td className="px-3 py-2.5 text-rose-300">{r.remarks || '-'}</td>
                                  <td className="px-3 py-2.5 text-emerald-400">Escalate with controlling staff & verify GPS log</td>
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

components.html(html_code, height=960, scrolling=True)
