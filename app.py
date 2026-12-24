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

html_code = """<!DOCTYPE html>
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
  <script src="https://unpkg.com/lucide@latest"></script>
  <script src="https://unpkg.com/framer-motion@10.16.4/dist/framer-motion.js"></script>

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@500;600;700;800&display=swap" rel="stylesheet">

  <script>
    tailwind.config = {
      darkMode: 'class',
      theme: {
        extend: {
          fontFamily: {
            sans: ['"Plus Jakarta Sans"', 'sans-serif'],
            mono: ['"JetBrains Mono"', 'monospace'],
          }
        }
      }
    };
  </script>

  <style>
    :root {
      --bg-main: #EADCD7;
      --bg-glow: radial-gradient(circle at 18% 12%, rgba(138, 28, 66, 0.24), transparent 46%),
                 radial-gradient(circle at 86% 20%, rgba(235, 198, 194, 0.85), transparent 52%),
                 linear-gradient(145deg, #F3E8E4 0%, #E3CEC9 52%, #D8BEB9 100%);
      --bg-panel: rgba(252, 244, 242, 0.78);
      --bg-header: rgba(236, 218, 214, 0.86);
      --bg-hover: rgba(122, 23, 57, 0.08);
      --bg-hero: linear-gradient(125deg, #6E1434 0%, #4A0B24 58%, #2F0717 100%);
      --border-color: rgba(110, 20, 52, 0.16);
      --border-sub: rgba(110, 20, 52, 0.10);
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
      -webkit-font-smoothing: antialiased;
      transition: background 0.4s ease, color 0.35s ease;
    }

    ::-webkit-scrollbar { width: 5px; height: 5px; }
    ::-webkit-scrollbar-track { background: var(--bg-header); }
    ::-webkit-scrollbar-thumb { background: var(--border-color); border-radius: 9999px; }

    .glass-panel {
      background: var(--bg-panel);
      backdrop-filter: blur(18px) saturate(135%);
      -webkit-backdrop-filter: blur(18px) saturate(135%);
      border: 1px solid var(--border-color);
      box-shadow: 0 14px 34px -18px rgba(52, 12, 27, 0.28);
      transition: background 0.35s ease, border-color 0.35s ease, box-shadow 0.35s ease;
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
      box-shadow: 0 10px 20px -10px rgba(74, 11, 36, 0.5);
    }
    .accent-btn:hover { filter: brightness(1.08); }

    @keyframes floatSlow {
      0%, 100% { transform: translateY(0px) scale(1); }
      50% { transform: translateY(-8px) scale(1.03); }
    }
    .orb-float { animation: floatSlow 9s ease-in-out infinite; }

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
    .grid-table tbody tr { transition: background 0.2s ease; }
    .grid-table tbody tr:hover { background: var(--bg-hover); }
  </style>
</head>
<body>
  <div id="root"></div>

  <script type="text/babel">
    const { useState, useMemo, useEffect } = React;
    const FM = window.Motion || {};
    const motion = FM.motion || {
      div: (p) => <div {...p}>{p.children}</div>,
      button: (p) => <button {...p}>{p.children}</button>,
    };
    const AnimatePresence = FM.AnimatePresence || (({ children }) => <>{children}</>);

    const THEMES = {
      studiov63: {
        name: 'Studio V63 Rose',
        dot: '#7A1739',
        vars: {
          '--bg-main': '#EADCD7',
          '--bg-glow': 'radial-gradient(circle at 18% 12%, rgba(138, 28, 66, 0.24), transparent 46%), radial-gradient(circle at 86% 20%, rgba(235, 198, 194, 0.85), transparent 52%), linear-gradient(145deg, #F3E8E4 0%, #E3CEC9 52%, #D8BEB9 100%)',
          '--bg-panel': 'rgba(252, 244, 242, 0.78)',
          '--bg-header': 'rgba(236, 218, 214, 0.86)',
          '--bg-hover': 'rgba(122, 23, 57, 0.08)',
          '--bg-hero': 'linear-gradient(125deg, #6E1434 0%, #4A0B24 58%, #2F0717 100%)',
          '--border-color': 'rgba(110, 20, 52, 0.16)',
          '--border-sub': 'rgba(110, 20, 52, 0.10)',
          '--accent': '#6E1434',
          '--accent-soft': 'rgba(110, 20, 52, 0.12)',
          '--accent-text': '#FFF7F5',
          '--text-main': '#28131A',
          '--text-muted': '#6F515A',
          '--num-total': '#28131A',
          '--num-closed': '#1E6F5C',
          '--num-transit': '#9C4221',
          '--num-delay': '#9F1239',
        }
      },
      sage: {
        name: 'Sage Mint',
        dot: '#D2DDB2',
        vars: {
          '--bg-main': '#0F1110',
          '--bg-glow': 'radial-gradient(circle at 15% 15%, rgba(210, 221, 178, 0.08), transparent 45%)',
          '--bg-panel': '#161917',
          '--bg-header': '#1B1E1C',
          '--bg-hover': '#1E2220',
          '--bg-hero': 'linear-gradient(125deg, #253027 0%, #161D18 100%)',
          '--border-color': '#252A27',
          '--border-sub': '#202422',
          '--accent': '#D2DDB2',
          '--accent-soft': 'rgba(210, 221, 178, 0.12)',
          '--accent-text': '#1A2015',
          '--text-main': '#F1F5F2',
          '--text-muted': '#8F9A94',
          '--num-total': '#FFFFFF',
          '--num-closed': '#D2DDB2',
          '--num-transit': '#F4C5A9',
          '--num-delay': '#E5C3C3',
        }
      },
      wine: {
        name: 'Wine Burgundy',
        dot: '#E12D61',
        vars: {
          '--bg-main': '#0D0105',
          '--bg-glow': 'radial-gradient(circle at 20% 10%, rgba(225, 45, 97, 0.18), transparent 45%)',
          '--bg-panel': '#19030A',
          '--bg-header': '#24040E',
          '--bg-hover': '#2A0510',
          '--bg-hero': 'linear-gradient(125deg, #5C0A25 0%, #24040E 100%)',
          '--border-color': '#42091B',
          '--border-sub': '#2E0613',
          '--accent': '#E12D61',
          '--accent-soft': 'rgba(225, 45, 97, 0.16)',
          '--accent-text': '#FFFFFF',
          '--text-main': '#FCE7EF',
          '--text-muted': '#C88EA1',
          '--num-total': '#FFFFFF',
          '--num-closed': '#34D399',
          '--num-transit': '#60A5FA',
          '--num-delay': '#FB7185',
        }
      },
      cyber: {
        name: 'Cyber Ocean',
        dot: '#38BDF8',
        vars: {
          '--bg-main': '#070B14',
          '--bg-glow': 'radial-gradient(circle at 20% 10%, rgba(56, 189, 248, 0.14), transparent 45%)',
          '--bg-panel': '#0F172A',
          '--bg-header': '#1E293B',
          '--bg-hover': '#17253B',
          '--bg-hero': 'linear-gradient(125deg, #0C4A6E 0%, #0F172A 100%)',
          '--border-color': '#26354D',
          '--border-sub': '#1E293B',
          '--accent': '#38BDF8',
          '--accent-soft': 'rgba(56, 189, 248, 0.14)',
          '--accent-text': '#082F49',
          '--text-main': '#F1F5F9',
          '--text-muted': '#94A3B8',
          '--num-total': '#FFFFFF',
          '--num-closed': '#4ADE80',
          '--num-transit': '#38BDF8',
          '--num-delay': '#F87171',
        }
      },
      emerald: {
        name: 'Emerald Matrix',
        dot: '#10B981',
        vars: {
          '--bg-main': '#040D0A',
          '--bg-glow': 'radial-gradient(circle at 20% 10%, rgba(16, 185, 129, 0.14), transparent 45%)',
          '--bg-panel': '#081C15',
          '--bg-header': '#0D281E',
          '--bg-hover': '#113327',
          '--bg-hero': 'linear-gradient(125deg, #065F46 0%, #081C15 100%)',
          '--border-color': '#1B4332',
          '--border-sub': '#123024',
          '--accent': '#10B981',
          '--accent-soft': 'rgba(16, 185, 129, 0.14)',
          '--accent-text': '#022C22',
          '--text-main': '#ECFDF5',
          '--text-muted': '#6EE7B7',
          '--num-total': '#FFFFFF',
          '--num-closed': '#34D399',
          '--num-transit': '#FBBF24',
          '--num-delay': '#FB7185',
        }
      },
      gold: {
        name: 'Royal Amber',
        dot: '#F59E0B',
        vars: {
          '--bg-main': '#0E0B06',
          '--bg-glow': 'radial-gradient(circle at 20% 10%, rgba(245, 158, 11, 0.14), transparent 45%)',
          '--bg-panel': '#18130A',
          '--bg-header': '#241C0E',
          '--bg-hover': '#292011',
          '--bg-hero': 'linear-gradient(125deg, #78350F 0%, #18130A 100%)',
          '--border-color': '#3D2F17',
          '--border-sub': '#2B2110',
          '--accent': '#F59E0B',
          '--accent-soft': 'rgba(245, 158, 11, 0.15)',
          '--accent-text': '#1C1302',
          '--text-main': '#FEF3C7',
          '--text-muted': '#D97706',
          '--num-total': '#FFFFFF',
          '--num-closed': '#A3E635',
          '--num-transit': '#FBBF24',
          '--num-delay': '#F87171',
        }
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

    const ClientBrandBadge = ({ name }) => {
      const lower = (name || '').toLowerCase();
      if (lower.includes('dhl')) {
        return <div className="w-5 h-5 rounded bg-[#FFCC00] flex items-center justify-center shrink-0"><span className="text-[#D40511] font-black text-[7px]">DHL</span></div>;
      }
      if (lower.includes('trackon')) {
        return <div className="w-5 h-5 rounded bg-[#990000] flex items-center justify-center shrink-0"><span className="text-white font-black text-[8px]">T</span></div>;
      }
      if (lower.includes('busybees')) {
        return <div className="w-5 h-5 rounded bg-[#6E1434] flex items-center justify-center shrink-0"><span className="text-[#FFF7F5] font-black text-[8px]">B</span></div>;
      }
      const initial = (name || 'C').charAt(0).toUpperCase();
      return (
        <div className="w-5 h-5 rounded flex items-center justify-center shrink-0" style={{ background: 'var(--bg-header)', border: '1px solid var(--border-color)' }}>
          <span className="font-black text-[9px]" style={{ color: 'var(--accent)' }}>{initial}</span>
        </div>
      );
    };

    const StatsCard = ({ label, value, color, icon, index, badge }) => (
      <motion.div
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.42, delay: index * 0.07, ease: [0.22, 1, 0.36, 1] }}
        whileHover={{ y: -5, scale: 1.012 }}
        className="glass-panel rounded-3xl p-5 flex items-center justify-between cursor-default group"
      >
        <div>
          <div className="flex items-center gap-2">
            <p className="text-[11px] font-bold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>
              {label}
            </p>
            {badge && (
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full" style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}>
                {badge}
              </span>
            )}
          </div>
          <p className="text-2xl md:text-3xl font-black font-mono mt-1.5" style={{ color }}>
            {value}
          </p>
        </div>
        <div
          className="w-11 h-11 rounded-2xl flex items-center justify-center transition-transform duration-300 group-hover:rotate-6 group-hover:scale-110"
          style={{ background: 'var(--accent-soft)' }}
        >
          <i data-lucide={icon} className="w-5 h-5" style={{ color }}></i>
        </div>
      </motion.div>
    );

    const INITIAL_RECORDS = [
      { id: 'TRP-9021', date: '2026-11-10', vehicleNo: 'DL-01-AB-1234', client: 'Busybees', staff: 'Ramesh Kumar', route: 'Delhi → Bhiwandi', status: 'Trip Closed', remarks: 'Delayed at NH48 toll barrier' },
      { id: 'TRP-9022', date: '2026-11-09', vehicleNo: 'MH-04-CD-5678', client: 'DHL', staff: 'Suresh Patil', route: 'Bhiwandi → Delhi', status: 'Trip Closed', remarks: 'Severe heavy rain & traffic jam' },
      { id: 'TRP-9023', date: '2026-11-08', vehicleNo: 'HR-26-EE-9901', client: 'Trackon', staff: 'Vikram Singh', route: 'Gurugram → Jaipur DC', status: 'Trip Closed', remarks: 'Vehicle tyre breakdown at Rewari' },
      { id: 'TRP-9024', date: '2026-11-08', vehicleNo: 'KA-05-FF-4321', client: 'Busybees', staff: 'Anand Rao', route: 'Bengaluru Hub → Chennai Yard', status: 'In-Transit', remarks: 'Single driver mandatory rest pause' },
      { id: 'TRP-9025', date: '2026-10-25', vehicleNo: 'GJ-01-GG-7788', client: 'DHL', staff: 'Jignesh Patel', route: 'Ahmedabad → Surat Plant', status: 'Trip Closed', remarks: 'Delivered seamlessly on schedule' },
      { id: 'TRP-9026', date: '2026-10-22', vehicleNo: 'UP-14-HH-3344', client: 'Trackon', staff: 'Mohan Verma', route: 'Noida Plant → Kanpur DC', status: 'Trip Closed', remarks: 'Mechanical radiator coolant leak' },
    ];

    function App() {
      const [records, setRecords] = useState(INITIAL_RECORDS);
      const [uploadedFileCount, setUploadedFileCount] = useState(0);
      const [activeTab, setActiveTab] = useState('overall');
      const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

      const [themeKey, setThemeKey] = useState('studiov63');
      const [showThemeMenu, setShowThemeMenu] = useState(false);

      const [selectedDate, setSelectedDate] = useState('2026-11-10');
      const [showCalendar, setShowCalendar] = useState(false);
      const [selectedClientFilter, setSelectedClientFilter] = useState('');
      const [selectedStaffFilter, setSelectedStaffFilter] = useState('');
      const [calMonth, setCalMonth] = useState(10);
      const [calYear, setCalYear] = useState(2026);

      const [aiDelayCategory, setAiDelayCategory] = useState('ALL');
      const [aiGenerating, setAiGenerating] = useState(false);
      const [aiReportOutput, setAiReportOutput] = useState(null);

      useEffect(() => {
        const themeObj = THEMES[themeKey] || THEMES.studiov63;
        Object.entries(themeObj.vars).forEach(([k, v]) => {
          document.documentElement.style.setProperty(k, v);
        });
      }, [themeKey]);

      useEffect(() => {
        if (window.lucide) window.lucide.createIcons();
      }, [activeTab, selectedDate, showCalendar, mobileMenuOpen, aiDelayCategory, aiReportOutput, records, themeKey, showThemeMenu]);

      const handleMultipleFileUpload = async (e) => {
        const files = Array.from(e.target.files || []);
        if (!files.length) return;
        let accumulated = [];

        for (let fIdx = 0; fIdx < files.length; fIdx++) {
          const file = files[fIdx];
          try {
            const buffer = await file.arrayBuffer();
            const workbook = XLSX.read(new Uint8Array(buffer), { type: 'array', cellDates: true });
            workbook.SheetNames.forEach((sheetName) => {
              const sheet = workbook.Sheets[sheetName];
              if (!sheet || !sheet['!ref']) return;
              const json = XLSX.utils.sheet_to_json(sheet, { defval: '', raw: false });
              json.forEach((row, idx) => {
                const keys = Object.keys(row).map(k => String(k).trim());
                const getValue = (cands) => {
                  const k = keys.find(key => cands.some(c => key.toLowerCase().replace(/[^a-z0-9]/g, '').includes(c)));
                  return k ? String(row[k]).trim() : '';
                };
                const rawVehicle = getValue(['lorry', 'vehicle', 'truck', 'regno']);
                const rawClient = getValue(['party', 'client', 'customer', 'account']);
                const rawStaff = getValue(['controllingstaff', 'foreman', 'staff', 'driver']);
                const rawFrom = getValue(['from', 'origin']);
                const rawDest = getValue(['destination', 'dest', 'to']);
                const rawRoute = rawFrom && rawDest ? `${rawFrom} → ${rawDest}` : (getValue(['route', 'corridor']) || 'Origin → Destination');
                const rawStatus = getValue(['status', 'tripstatus']) || 'Trip Closed';
                const rawRemarks = getValue(['trackingremark', 'remark', 'reason', 'delay']) || 'On-time movement';
                const rawDate = getValue(['date', 'arrival', 'closing', 'desp']);
                if (!rawVehicle && !rawClient && !rawFrom) return;

                let formattedDate = '2026-11-10';
                if (rawDate) {
                  const parsed = new Date(rawDate);
                  if (!isNaN(parsed.getTime())) formattedDate = parsed.toISOString().split('T')[0];
                }

                accumulated.push({
                  id: `TRP-${fIdx + 1}-${idx + 1}`,
                  date: formattedDate,
                  vehicleNo: (rawVehicle || `VEHICLE-${idx + 1}`).toUpperCase(),
                  client: sanitizeClient(rawClient),
                  staff: rawStaff || 'Assigned Staff',
                  route: rawRoute,
                  status: rawStatus,
                  remarks: rawRemarks
                });
              });
            });
          } catch (err) {
            console.error(err);
          }
        }

        if (accumulated.length) {
          setRecords(accumulated);
          setUploadedFileCount(files.length);
          setSelectedDate(accumulated[0].date);
        }
        e.target.value = '';
      };

      const isDelayedRecord = (r) => {
        const rem = (r.remarks || '').toLowerCase();
        const st = (r.status || '').toLowerCase();
        return st.includes('delay') || ['breakdown', 'jam', 'leak', 'rest', 'congestion', 'sickness', 'tyre'].some(k => rem.includes(k));
      };

      const metrics = useMemo(() => {
        const total = records.length;
        const inTransit = records.filter(r => r.status.toLowerCase().includes('transit') || r.status.toLowerCase().includes('run')).length;
        const delayed = records.filter(isDelayedRecord).length;
        const closed = Math.max(0, total - inTransit - delayed);
        const sla = total ? Math.round(((total - delayed) / total) * 100) : 100;
        return { total, inTransit, closed, delayed, sla };
      }, [records]);

      const buildGroupStats = (keyFn) => {
        const map = {};
        records.forEach(r => {
          const name = keyFn(r) || 'Unknown';
          if (!map[name]) map[name] = { name, total: 0, closed: 0, delayed: 0 };
          map[name].total += 1;
          if (isDelayedRecord(r)) map[name].delayed += 1;
          else if (!r.status.toLowerCase().includes('transit')) map[name].closed += 1;
        });
        return Object.values(map)
          .map(x => ({ ...x, sla: x.total ? Math.max(0, Math.round(((x.total - x.delayed) / x.total) * 100)) : 100 }))
          .sort((a, b) => b.total - a.total);
      };

      const clientStats = useMemo(() => buildGroupStats(r => sanitizeClient(r.client)), [records]);
      const staffStats = useMemo(() => buildGroupStats(r => r.staff), [records]);
      const routeStats = useMemo(() => buildGroupStats(r => r.route), [records]);

      const filteredArrivals = useMemo(() => records.filter(r =>
        (!selectedDate || r.date === selectedDate) &&
        (!selectedClientFilter || sanitizeClient(r.client) === selectedClientFilter) &&
        (!selectedStaffFilter || r.staff === selectedStaffFilter)
      ), [records, selectedDate, selectedClientFilter, selectedStaffFilter]);

      const delayedRecords = useMemo(() => records.filter(isDelayedRecord), [records]);

      const categorizedDelays = useMemo(() => delayedRecords.map(r => {
        const rem = (r.remarks || '').toLowerCase();
        let category = 'Other Delay';
        let actionRequired = 'Investigate corridor timeline with controlling staff';
        if (rem.includes('breakdown') || rem.includes('leak') || rem.includes('tyre')) {
          category = 'Breakdown'; actionRequired = 'Deploy mobile mechanic & towing relief';
        } else if (rem.includes('driver')) {
          category = 'Driver Issue'; actionRequired = 'Assign standby pilot & log handover';
        } else if (rem.includes('traffic') || rem.includes('toll') || rem.includes('jam') || rem.includes('rain')) {
          category = 'Traffic Jam'; actionRequired = 'Share bypass GPS route via control tower';
        } else if (rem.includes('rest') || rem.includes('single')) {
          category = 'Single Driver'; actionRequired = 'Schedule dual-pilot crew for long haul';
        } else if (rem.includes('dock') || rem.includes('congestion')) {
          category = 'Dock Jam'; actionRequired = 'Escalate with hub dock coordinator';
        }
        return { ...r, category, actionRequired };
      }), [delayedRecords]);

      const filteredAiDelays = useMemo(() => aiDelayCategory === 'ALL'
        ? categorizedDelays
        : categorizedDelays.filter(d => d.category === aiDelayCategory), [categorizedDelays, aiDelayCategory]);

      const uniqueClients = useMemo(() => Array.from(new Set(records.map(r => sanitizeClient(r.client)))), [records]);
      const uniqueStaff = useMemo(() => Array.from(new Set(records.map(r => r.staff))), [records]);

      const calendarDays = useMemo(() => {
        const totalDays = new Date(calYear, calMonth + 1, 0).getDate();
        const offset = new Date(calYear, calMonth, 1).getDay();
        const adj = offset === 0 ? 6 : offset - 1;
        const arr = Array(adj).fill(null);
        for (let d = 1; d <= totalDays; d++) {
          arr.push({ day: d, dateStr: `${calYear}-${String(calMonth + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}` });
        }
        return arr;
      }, [calYear, calMonth]);

      const handleGenerateAiReport = () => {
        setAiGenerating(true);
        setTimeout(() => {
          setAiGenerating(false);
          setAiReportOutput({
            summary: `Analyzed ${delayedRecords.length} delayed movements across active corridors. Toll choke points and pre-trip mechanical checks are the top SLA drag.`,
            criticalFlags: [
              'NH48 toll & monsoon slowdowns impacting Delhi ↔ Bhiwandi turnarounds.',
              'Single-driver rest pauses on long-haul lanes reducing daily velocity.'
            ],
            immediateOrders: [
              'Mandate radiator & tyre pressure sign-off prior to dispatch.',
              'Pre-book dock bays for high-volume Busybees & DHL shipments.'
            ]
          });
        }, 650);
      };

      const navItems = [
        { id: 'overall', label: 'Over All Performance', icon: 'activity' },
        { id: 'client', label: 'Client Wise Performance', icon: 'briefcase' },
        { id: 'staff', label: 'Staff Wise Performance', icon: 'user' },
        { id: 'arrival', label: 'Day Wise Arrival Report', icon: 'calendar' },
        { id: 'delay', label: 'Only Delay Arrival Report', icon: 'alert-triangle' },
        { id: 'ai_review', label: 'AI Delay Review', icon: 'bot' },
      ];

      return (
        <div className="flex flex-col md:flex-row min-h-screen relative">
          {/* Ambient Motion Orb */}
          <div
            className="pointer-events-none fixed -top-24 right-10 w-80 h-80 rounded-full blur-3xl opacity-35 orb-float"
            style={{ background: 'var(--accent)' }}
          />

          {/* Mobile Top Bar */}
          <div className="md:hidden glass-panel px-4 py-3 flex items-center justify-between sticky top-0 z-50">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-xl accent-btn flex items-center justify-center">
                <i data-lucide="shield" className="w-4 h-4"></i>
              </div>
              <span className="font-black text-xs tracking-wider">FLEET CONTROL</span>
            </div>
            <button onClick={() => setMobileMenuOpen(!mobileMenuOpen)} className="p-1.5 rounded-lg" style={{ background: 'var(--bg-header)', color: 'var(--accent)' }}>
              <i data-lucide={mobileMenuOpen ? "x" : "menu"} className="w-5 h-5"></i>
            </button>
          </div>

          {/* Mobile Drawer */}
          <AnimatePresence>
            {mobileMenuOpen && (
              <motion.div
                initial={{ opacity: 0, y: -14 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -14 }}
                className="md:hidden fixed inset-x-0 top-14 bottom-0 z-40 p-4 space-y-2 backdrop-blur-xl"
                style={{ background: 'var(--bg-main)' }}
              >
                {navItems.map(item => (
                  <button
                    key={item.id}
                    onClick={() => { setActiveTab(item.id); setMobileMenuOpen(false); }}
                    className={`w-full flex items-center gap-3 px-4 py-3 rounded-2xl text-xs font-bold ${activeTab === item.id ? 'sidebar-active' : ''}`}
                    style={activeTab !== item.id ? { color: 'var(--text-muted)' } : {}}
                  >
                    <i data-lucide={item.icon} className="w-4 h-4"></i>
                    <span>{item.label}</span>
                  </button>
                ))}
              </motion.div>
            )}
          </AnimatePresence>

          {/* Desktop Sidebar with Shared LayoutId Pill */}
          <aside className="hidden md:flex md:w-64 glass-panel border-r p-4 flex-col shrink-0 justify-between z-10">
            <div className="space-y-6">
              <div className="flex items-center gap-3 px-2 py-1">
                <motion.div
                  whileHover={{ rotate: 8, scale: 1.06 }}
                  className="w-10 h-10 rounded-2xl accent-btn flex items-center justify-center"
                >
                  <i data-lucide="shield" className="w-4 h-4"></i>
                </motion.div>
                <div>
                  <span className="font-black text-xs tracking-wider block">FLEET CONTROL</span>
                  <span className="text-[10px] font-mono" style={{ color: 'var(--text-muted)' }}>V63 Studio Edition</span>
                </div>
              </div>

              <nav className="space-y-1.5 relative">
                {navItems.map(item => {
                  const isActive = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => setActiveTab(item.id)}
                      className="relative w-full flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-[11px] font-bold transition-colors"
                      style={{ color: isActive ? 'var(--accent-text)' : 'var(--text-muted)' }}
                    >
                      {isActive && (
                        <motion.span
                          layoutId="activeNavPill"
                          transition={{ type: 'spring', stiffness: 420, damping: 32 }}
                          className="absolute inset-0 rounded-2xl sidebar-active -z-0"
                        />
                      )}
                      <i data-lucide={item.icon} className="w-4 h-4 shrink-0 relative z-10"></i>
                      <span className="truncate relative z-10">{item.label}</span>
                    </button>
                  );
                })}
              </nav>
            </div>

            <div className="pt-4 border-t text-[10px] font-mono flex items-center justify-between" style={{ borderColor: 'var(--border-color)', color: 'var(--text-muted)' }}>
              <span>{uploadedFileCount > 0 ? `${uploadedFileCount} File(s)` : 'Demo Data'}</span>
              <span className="px-2 py-0.5 rounded-full font-bold" style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}>
                {records.length} Trips
              </span>
            </div>
          </aside>

          {/* Main Workspace */}
          <main className="flex-1 p-4 md:p-6 space-y-5 overflow-y-auto z-10">
            {/* Hero Banner (V63 Burgundy Card) */}
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className="hero-banner rounded-3xl p-5 md:p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4 relative overflow-hidden"
            >
              <div className="space-y-1 relative z-10">
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-[10px] font-mono font-bold bg-white/15 backdrop-blur-sm">
                  <span className="w-2 h-2 rounded-full bg-rose-200 animate-pulse"></span>
                  <span>SLA {metrics.sla}% • LIVE COMMAND</span>
                </div>
                <h1 className="text-xl md:text-2xl font-black tracking-tight">
                  {navItems.find(n => n.id === activeTab)?.label}
                </h1>
                <p className="text-xs text-rose-100/80">
                  Rose-burgundy studio theme, Framer Motion cards, and multi-sheet Excel ingestion
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2.5 relative z-10">
                <label className="cursor-pointer bg-white text-[#4A0B24] hover:bg-rose-50 px-4 py-2 rounded-2xl text-xs font-extrabold flex items-center gap-2 shadow-lg transition-transform active:scale-95">
                  <i data-lucide="upload" className="w-3.5 h-3.5"></i>
                  <span>Upload Excel Files</span>
                  <input type="file" accept=".xlsx,.xls,.csv" multiple onChange={handleMultipleFileUpload} className="hidden" />
                </label>

                <div className="relative">
                  <button
                    onClick={() => setShowThemeMenu(!showThemeMenu)}
                    className="px-3.5 py-2 rounded-2xl text-xs font-bold flex items-center gap-2 bg-white/15 hover:bg-white/20 text-white border border-white/20 backdrop-blur-md"
                  >
                    <span className="w-3 h-3 rounded-full border border-white/50" style={{ background: THEMES[themeKey].dot }}></span>
                    <span>{THEMES[themeKey].name}</span>
                    <i data-lucide="chevron-down" className="w-3.5 h-3.5"></i>
                  </button>

                  {showThemeMenu && (
                    <div
                      className="absolute right-0 mt-2 w-48 rounded-2xl border shadow-2xl p-1.5 z-50"
                      style={{ background: 'var(--bg-panel)', borderColor: 'var(--border-color)' }}
                    >
                      {Object.entries(THEMES).map(([k, t]) => (
                        <button
                          key={k}
                          onClick={() => { setThemeKey(k); setShowThemeMenu(false); }}
                          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-bold text-left"
                          style={{
                            background: themeKey === k ? 'var(--accent-soft)' : 'transparent',
                            color: themeKey === k ? 'var(--accent)' : 'var(--text-main)'
                          }}
                        >
                          <span className="w-3 h-3 rounded-full shrink-0" style={{ background: t.dot }}></span>
                          <span>{t.name}</span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </motion.div>

            {/* Animated KPI Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 md:gap-4">
              <StatsCard index={0} label="Total Trips" value={metrics.total} color="var(--num-total)" icon="layers" />
              <StatsCard index={1} label="Trip Closed" value={metrics.closed} color="var(--num-closed)" icon="check-circle-2" badge={`${metrics.sla}%`} />
              <StatsCard index={2} label="In-Transit" value={metrics.inTransit} color="var(--num-transit)" icon="truck" />
              <StatsCard index={3} label="Delayed" value={metrics.delayed} color="var(--num-delay)" icon="alert-octagon" />
            </div>

            {/* Tab Views */}
            <AnimatePresence mode="wait">
              <motion.div
                key={activeTab}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.25 }}
              >
                {activeTab === 'overall' && (
                  <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
                    <div className="glass-panel rounded-3xl p-4 overflow-x-auto">
                      <h2 className="text-sm font-black mb-3">Route Wise Performance</h2>
                      <table className="w-full grid-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5">ROUTE</th>
                            <th className="text-center px-3 py-2.5">TOTAL</th>
                            <th className="text-center px-3 py-2.5">CLOSED</th>
                            <th className="text-center px-3 py-2.5">DELAYED</th>
                            <th className="text-center px-3 py-2.5">SLA %</th>
                          </tr>
                        </thead>
                        <tbody>
                          {routeStats.map(rt => (
                            <tr key={rt.name}>
                              <td className="px-3 py-2.5 font-semibold">{rt.name}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold">{rt.total}</td>
                              <td className="px-3 py-2.5 text-center font-mono" style={{ color: 'var(--num-closed)' }}>{rt.closed}</td>
                              <td className="px-3 py-2.5 text-center font-mono" style={{ color: 'var(--num-delay)' }}>{rt.delayed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-black">{rt.sla}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    <div className="glass-panel rounded-3xl p-4 overflow-x-auto">
                      <h2 className="text-sm font-black mb-3">Top Accounts Summary</h2>
                      <table className="w-full grid-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5">CLIENT</th>
                            <th className="text-center px-3 py-2.5">TOTAL</th>
                            <th className="text-center px-3 py-2.5">DELAYED</th>
                            <th className="text-center px-3 py-2.5">SLA %</th>
                          </tr>
                        </thead>
                        <tbody>
                          {clientStats.map(c => (
                            <tr key={c.name}>
                              <td className="px-3 py-2.5 font-semibold">
                                <div className="flex items-center gap-2">
                                  <ClientBrandBadge name={c.name} />
                                  <span>{c.name}</span>
                                </div>
                              </td>
                              <td className="px-3 py-2.5 text-center font-mono font-bold">{c.total}</td>
                              <td className="px-3 py-2.5 text-center font-mono" style={{ color: 'var(--num-delay)' }}>{c.delayed}</td>
                              <td className="px-3 py-2.5 text-center font-mono font-black">{c.sla}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {activeTab === 'client' && (
                  <div className="glass-panel rounded-3xl p-4 overflow-x-auto">
                    <table className="w-full grid-table text-xs">
                      <thead>
                        <tr>
                          <th className="text-left px-4 py-3">CLIENT</th>
                          <th className="text-center px-4 py-3">TOTAL</th>
                          <th className="text-center px-4 py-3">CLOSED</th>
                          <th className="text-center px-4 py-3">DELAYED</th>
                          <th className="text-center px-4 py-3">SLA %</th>
                        </tr>
                      </thead>
                      <tbody>
                        {clientStats.map(c => (
                          <tr key={c.name}>
                            <td className="px-4 py-3 font-bold"><div className="flex items-center gap-2.5"><ClientBrandBadge name={c.name} /><span>{c.name}</span></div></td>
                            <td className="px-4 py-3 text-center font-mono font-bold">{c.total}</td>
                            <td className="px-4 py-3 text-center font-mono" style={{ color: 'var(--num-closed)' }}>{c.closed}</td>
                            <td className="px-4 py-3 text-center font-mono" style={{ color: 'var(--num-delay)' }}>{c.delayed}</td>
                            <td className="px-4 py-3 text-center font-mono font-black">{c.sla}%</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {activeTab === 'staff' && (
                  <div className="glass-panel rounded-3xl p-4 overflow-x-auto">
                    <table className="w-full grid-table text-xs">
                      <thead>
                        <tr>
                          <th className="text-left px-4 py-3">STAFF / DRIVER</th>
                          <th className="text-center px-4 py-3">TOTAL</th>
                          <th className="text-center px-4 py-3">CLOSED</th>
                          <th className="text-center px-4 py-3">DELAYED</th>
                          <th className="text-center px-4 py-3">SLA %</th>
                        </tr>
                      </thead>
                      <tbody>
                        {staffStats.map(s => (
                          <tr key={s.name}>
                            <td className="px-4 py-3 font-bold">{s.name}</td>
                            <td className="px-4 py-3 text-center font-mono font-bold">{s.total}</td>
                            <td className="px-4 py-3 text-center font-mono" style={{ color: 'var(--num-closed)' }}>{s.closed}</td>
                            <td className="px-4 py-3 text-center font-mono" style={{ color: 'var(--num-delay)' }}>{s.delayed}</td>
                            <td className="px-4 py-3 text-center font-mono font-black">{s.sla}%</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {activeTab === 'arrival' && (
                  <div className="space-y-4">
                    <div className="glass-panel rounded-3xl p-4 flex flex-wrap items-center gap-3">
                      <div className="relative">
                        <button
                          onClick={() => setShowCalendar(!showCalendar)}
                          className="px-3.5 py-2 rounded-xl text-xs font-mono font-bold border flex items-center gap-2"
                          style={{ background: 'var(--bg-header)', borderColor: 'var(--border-color)' }}
                        >
                          <i data-lucide="calendar" className="w-3.5 h-3.5" style={{ color: 'var(--accent)' }}></i>
                          <span>{selectedDate || 'All Dates'}</span>
                        </button>
                        {showCalendar && (
                          <div className="absolute left-0 mt-2 p-3 rounded-2xl border shadow-2xl z-50 w-64" style={{ background: 'var(--bg-panel)', borderColor: 'var(--border-color)' }}>
                            <div className="flex items-center justify-between mb-2">
                              <button onClick={() => calMonth === 0 ? (setCalMonth(11), setCalYear(calYear - 1)) : setCalMonth(calMonth - 1)} className="p-1 rounded-lg" style={{ background: 'var(--bg-header)' }}>
                                <i data-lucide="chevron-left" className="w-3.5 h-3.5"></i>
                              </button>
                              <span className="text-xs font-bold">{new Date(calYear, calMonth).toLocaleString('default', { month: 'long', year: 'numeric' })}</span>
                              <button onClick={() => calMonth === 11 ? (setCalMonth(0), setCalYear(calYear + 1)) : setCalMonth(calMonth + 1)} className="p-1 rounded-lg" style={{ background: 'var(--bg-header)' }}>
                                <i data-lucide="chevron-right" className="w-3.5 h-3.5"></i>
                              </button>
                            </div>
                            <div className="grid grid-cols-7 gap-1 text-center">
                              {calendarDays.map((item, idx) => item ? (
                                <button
                                  key={item.dateStr}
                                  onClick={() => { setSelectedDate(item.dateStr); setShowCalendar(false); }}
                                  className="py-1.5 rounded-lg text-[10px] font-mono font-bold"
                                  style={{ background: selectedDate === item.dateStr ? 'var(--accent)' : 'transparent', color: selectedDate === item.dateStr ? 'var(--accent-text)' : 'var(--text-main)' }}
                                >
                                  {item.day}
                                </button>
                              ) : <div key={idx}></div>)}
                            </div>
                            <button onClick={() => { setSelectedDate(''); setShowCalendar(false); }} className="w-full mt-2 py-1.5 rounded-lg text-[10px] font-bold border" style={{ borderColor: 'var(--border-color)' }}>
                              Show All Dates
                            </button>
                          </div>
                        )}
                      </div>

                      <select value={selectedClientFilter} onChange={e => setSelectedClientFilter(e.target.value)} className="px-3 py-2 rounded-xl text-xs font-bold border outline-none" style={{ background: 'var(--bg-header)', borderColor: 'var(--border-color)' }}>
                        <option value="">All Clients</option>
                        {uniqueClients.map(c => <option key={c} value={c}>{c}</option>)}
                      </select>

                      <select value={selectedStaffFilter} onChange={e => setSelectedStaffFilter(e.target.value)} className="px-3 py-2 rounded-xl text-xs font-bold border outline-none" style={{ background: 'var(--bg-header)', borderColor: 'var(--border-color)' }}>
                        <option value="">All Staff</option>
                        {uniqueStaff.map(s => <option key={s} value={s}>{s}</option>)}
                      </select>
                    </div>

                    <div className="glass-panel rounded-3xl p-4 overflow-x-auto">
                      <table className="w-full grid-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5">TRIP</th>
                            <th className="text-left px-3 py-2.5">DATE</th>
                            <th className="text-left px-3 py-2.5">VEHICLE</th>
                            <th className="text-left px-3 py-2.5">CLIENT</th>
                            <th className="text-left px-3 py-2.5">ROUTE</th>
                            <th className="text-left px-3 py-2.5">REMARKS</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredArrivals.map(r => (
                            <tr key={r.id}>
                              <td className="px-3 py-2.5 font-mono font-bold">{r.id}</td>
                              <td className="px-3 py-2.5 font-mono">{r.date}</td>
                              <td className="px-3 py-2.5 font-mono font-bold">{r.vehicleNo}</td>
                              <td className="px-3 py-2.5">{sanitizeClient(r.client)}</td>
                              <td className="px-3 py-2.5">{r.route}</td>
                              <td className="px-3 py-2.5" style={{ color: 'var(--text-muted)' }}>{r.remarks}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {activeTab === 'delay' && (
                  <div className="glass-panel rounded-3xl p-4 overflow-x-auto">
                    <table className="w-full grid-table text-xs">
                      <thead>
                        <tr>
                          <th className="text-left px-3 py-2.5">TRIP</th>
                          <th className="text-left px-3 py-2.5">VEHICLE</th>
                          <th className="text-left px-3 py-2.5">CLIENT</th>
                          <th className="text-left px-3 py-2.5">ROUTE</th>
                          <th className="text-left px-3 py-2.5">REMARK</th>
                        </tr>
                      </thead>
                      <tbody>
                        {delayedRecords.map(r => (
                          <tr key={r.id}>
                            <td className="px-3 py-2.5 font-mono font-bold">{r.id}</td>
                            <td className="px-3 py-2.5 font-mono font-bold">{r.vehicleNo}</td>
                            <td className="px-3 py-2.5">{sanitizeClient(r.client)}</td>
                            <td className="px-3 py-2.5">{r.route}</td>
                            <td className="px-3 py-2.5 font-semibold" style={{ color: 'var(--num-delay)' }}>{r.remarks}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {activeTab === 'ai_review' && (
                  <div className="space-y-4">
                    <div className="glass-panel rounded-3xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
                      <div className="flex flex-wrap gap-2">
                        {['ALL', 'Breakdown', 'Driver Issue', 'Traffic Jam', 'Single Driver', 'Dock Jam', 'Other Delay'].map(cat => (
                          <button
                            key={cat}
                            onClick={() => setAiDelayCategory(cat)}
                            className={`px-3 py-1.5 rounded-xl text-[11px] font-bold ${aiDelayCategory === cat ? 'sidebar-active' : 'border'}`}
                            style={aiDelayCategory !== cat ? { borderColor: 'var(--border-color)', color: 'var(--text-muted)' } : {}}
                          >
                            {cat}
                          </button>
                        ))}
                      </div>
                      <button onClick={handleGenerateAiReport} className="accent-btn px-4 py-2 rounded-xl text-xs font-extrabold flex items-center gap-2">
                        <i data-lucide="sparkles" className="w-3.5 h-3.5"></i>
                        <span>{aiGenerating ? 'Analyzing...' : 'Generate AI Summary'}</span>
                      </button>
                    </div>

                    {aiReportOutput && (
                      <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="glass-panel rounded-3xl p-5 space-y-3 border-l-4" style={{ borderLeftColor: 'var(--accent)' }}>
                        <h3 className="text-sm font-black">AI Executive Summary</h3>
                        <p className="text-xs" style={{ color: 'var(--text-muted)' }}>{aiReportOutput.summary}</p>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                          <div>
                            <h4 className="font-bold mb-1" style={{ color: 'var(--num-delay)' }}>Critical Flags</h4>
                            <ul className="list-disc pl-4 space-y-1">{aiReportOutput.criticalFlags.map((f, i) => <li key={i}>{f}</li>)}</ul>
                          </div>
                          <div>
                            <h4 className="font-bold mb-1" style={{ color: 'var(--num-closed)' }}>Immediate Orders</h4>
                            <ul className="list-disc pl-4 space-y-1">{aiReportOutput.immediateOrders.map((o, i) => <li key={i}>{o}</li>)}</ul>
                          </div>
                        </div>
                      </motion.div>
                    )}

                    <div className="glass-panel rounded-3xl p-4 overflow-x-auto">
                      <table className="w-full grid-table text-xs">
                        <thead>
                          <tr>
                            <th className="text-left px-3 py-2.5">VEHICLE</th>
                            <th className="text-left px-3 py-2.5">CATEGORY</th>
                            <th className="text-left px-3 py-2.5">REMARK</th>
                            <th className="text-left px-3 py-2.5">ACTION</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredAiDelays.map(d => (
                            <tr key={d.id}>
                              <td className="px-3 py-2.5 font-mono font-bold">{d.vehicleNo}</td>
                              <td className="px-3 py-2.5 font-bold" style={{ color: 'var(--accent)' }}>{d.category}</td>
                              <td className="px-3 py-2.5">{d.remarks}</td>
                              <td className="px-3 py-2.5" style={{ color: 'var(--text-muted)' }}>{d.actionRequired}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </motion.div>
            </AnimatePresence>
          </main>
        </div>
      );
    }

    ReactDOM.createRoot(document.getElementById('root')).render(<App />);
  </script>
</body>
</html>
"""

components.html(html_code, height=920, scrolling=True)
