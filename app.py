{/* Hero Banner with Upload & Remove Controls */}
<div className="hero-banner rounded-3xl p-5 space-y-3">
  <div className="flex flex-wrap items-center justify-between gap-3">
    <div>
      <div className="text-[10px] font-mono uppercase tracking-wider opacity-80">
        Active View: {activeTab} • {records.length} Merged Trips • {batches.length} File(s)
      </div>
      <h1 className="text-xl md:text-2xl font-black">
        {NAV_ITEMS.find(n => n.id === activeTab)?.label}
      </h1>
      {uploadStatus && (
        <div className="text-[11px] font-mono text-rose-100 mt-1">{uploadStatus}</div>
      )}
    </div>

    <div className="flex flex-wrap items-center gap-2">
      {/* 1. Single ya Multiple Excel Upload Button */}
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

      {/* 2. Remove All Button */}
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
        SLA {metrics.sla}%
      </div>
    </div>
  </div>

  {/* 3. Individual Loaded Files Chips (Jab tak '×' nahi dabaoge, data nahi hatega) */}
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
