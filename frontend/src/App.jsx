import { useState } from "react";

const API = "http://localhost:8000";

const ALGO_META = {
  FCFS:  { name: "First Come First Serve",              preemptive: false, needsQuantum: false, needsPriority: false },
  SJF:   { name: "Shortest Job First (Non-Preemptive)", preemptive: false, needsQuantum: false, needsPriority: false },
  SRTF:  { name: "Shortest Remaining Time First",       preemptive: true,  needsQuantum: false, needsPriority: false },
  RR:    { name: "Round Robin",                         preemptive: true,  needsQuantum: true,  needsPriority: false },
  PNP:   { name: "Priority (Non-Preemptive)",           preemptive: false, needsQuantum: false, needsPriority: true  },
  PP:    { name: "Priority (Preemptive)",               preemptive: true,  needsQuantum: false, needsPriority: true  },
  LRTF:  { name: "Longest Remaining Time First",        preemptive: true,  needsQuantum: false, needsPriority: false },
  LJF:   { name: "Longest Job First (Non-Preemptive)",  preemptive: false, needsQuantum: false, needsPriority: false },
  HRRN:  { name: "Highest Response Ratio Next",         preemptive: false, needsQuantum: false, needsPriority: false },
  MLQ:   { name: "Multilevel Queue",                    preemptive: false, needsQuantum: false, needsPriority: true  },
  MLFQ:  { name: "Multilevel Feedback Queue",           preemptive: true,  needsQuantum: false, needsPriority: false },
  AGING: { name: "Priority with Aging",                 preemptive: true,  needsQuantum: false, needsPriority: true  },
};

const COLORS = [
  "#3b82f6","#ef4444","#22c55e","#f59e0b","#8b5cf6",
  "#06b6d4","#ec4899","#f97316","#14b8a6","#6366f1","#84cc16","#e11d48"
];

const DEFAULT_PROCESSES = [
  { pid: "P1", arrival: "0", burst: "5", priority: "2" },
  { pid: "P2", arrival: "1", burst: "3", priority: "1" },
  { pid: "P3", arrival: "2", burst: "8", priority: "3" },
  { pid: "P4", arrival: "3", burst: "2", priority: "2" },
];

export default function App() {
  const [processes, setProcesses] = useState(DEFAULT_PROCESSES);
  const [algorithm, setAlgorithm] = useState("FCFS");
  const [quantum, setQuantum]     = useState(2);
  const [result, setResult]       = useState(null);
  const [loading, setLoading]     = useState(false);
  const [error, setError]         = useState("");
  const [counter, setCounter]     = useState(5);

  const meta = ALGO_META[algorithm];

  const addProcess = () => {
    setProcesses(p => [...p, { pid: `P${counter}`, arrival: "0", burst: "1", priority: "1" }]);
    setCounter(c => c + 1);
  };

  const removeProcess = (i) => setProcesses(p => p.filter((_, idx) => idx !== i));

  const updateProcess = (i, field, val) =>
    setProcesses(p => p.map((proc, idx) => idx === i ? { ...proc, [field]: val } : proc));

  const simulate = async () => {
    setError(""); setResult(null); setLoading(true);
    try {
      const res = await fetch(`${API}/schedule`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          algorithm,
          quantum: parseInt(quantum),
          processes: processes.map(p => ({
            pid:      p.pid,
            arrival:  parseInt(p.arrival)  || 0,
            burst:    parseInt(p.burst)    || 1,
            priority: parseInt(p.priority) || 1,
          })),
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      setResult(await res.json());
    } catch (e) {
      setError("Cannot connect to backend. Make sure you ran: uvicorn main:app --reload");
    } finally {
      setLoading(false);
    }
  };

  const colorOf = (pid) => {
    const i = processes.findIndex(p => p.pid === pid);
    return i >= 0 ? COLORS[i % COLORS.length] : "#94a3b8";
  };

  const inp = {
    padding: "6px 8px",
    border: "1px solid #d1d5db",
    borderRadius: 6,
    fontSize: 13,
    width: "100%",
    background: "#fff",
    outline: "none",
    fontFamily: "inherit",
  };

  const card = {
    background: "#fff",
    border: "1px solid #e5e7eb",
    borderRadius: 10,
    padding: 20,
    marginBottom: 16,
  };

  return (
    <div style={{ minHeight: "100vh", background: "#f3f4f6", fontFamily: "system-ui, sans-serif", color: "#111", padding: 24 }}>
      <div style={{ maxWidth: 860, margin: "0 auto" }}>

        {/* Header */}
        <h1 style={{ fontSize: 20, fontWeight: 700, margin: "0 0 4px" }}>OS Scheduling Simulator</h1>
        <p style={{ fontSize: 13, color: "#6b7280", margin: "0 0 20px" }}>12 algorithms · Gantt chart · Process metrics</p>

        {/* Algorithm */}
        <div style={card}>
          <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 12 }}>① Select Algorithm</div>
          <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "flex-end" }}>
            <div style={{ flex: "1 1 260px" }}>
              <select
                value={algorithm}
                onChange={e => { setAlgorithm(e.target.value); setResult(null); }}
                style={{ ...inp, cursor: "pointer" }}
              >
                {Object.entries(ALGO_META).map(([id, m]) => (
                  <option key={id} value={id}>{id} — {m.name}</option>
                ))}
              </select>
            </div>
            {meta.needsQuantum && (
              <div style={{ flex: "0 0 160px" }}>
                <label style={{ display: "block", fontSize: 12, color: "#6b7280", marginBottom: 4 }}>Time Quantum</label>
                <input style={inp} type="number" min="1" value={quantum} onChange={e => setQuantum(e.target.value)} />
              </div>
            )}
          </div>
          <div style={{ marginTop: 10, display: "flex", gap: 8 }}>
            <span style={{
              fontSize: 12, padding: "2px 10px", borderRadius: 20,
              background: meta.preemptive ? "#dcfce7" : "#fef9c3",
              color: meta.preemptive ? "#166534" : "#854d0e",
            }}>
              {meta.preemptive ? "⚡ Preemptive" : "🔒 Non-Preemptive"}
            </span>
            {meta.needsPriority && (
              <span style={{ fontSize: 12, padding: "2px 10px", borderRadius: 20, background: "#ede9fe", color: "#5b21b6" }}>
                🎯 Priority-based
              </span>
            )}
          </div>
        </div>

        {/* Processes */}
        <div style={card}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <div style={{ fontWeight: 600, fontSize: 14 }}>② Add Processes</div>
            <button
              onClick={addProcess}
              style={{ padding: "6px 14px", background: "#2563eb", color: "#fff", border: "none", borderRadius: 6, fontSize: 13, cursor: "pointer" }}
            >
              + Add Process
            </button>
          </div>

          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
              <thead>
                <tr style={{ background: "#f9fafb" }}>
                  {["", "PID", "Arrival Time", "Burst Time", ...(meta.needsPriority ? ["Priority (1=High)"] : []), ""].map((h, i) => (
                    <th key={i} style={{ padding: "8px 10px", textAlign: "left", fontSize: 12, color: "#6b7280", fontWeight: 600, borderBottom: "1px solid #e5e7eb", whiteSpace: "nowrap" }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {processes.map((p, i) => (
                  <tr key={i} style={{ borderBottom: "1px solid #f3f4f6" }}>
                    <td style={{ padding: "7px 10px" }}>
                      <div style={{ width: 14, height: 14, borderRadius: 3, background: COLORS[i % COLORS.length] }} />
                    </td>
                    <td style={{ padding: "7px 4px" }}>
                      <input style={{ ...inp, width: 64 }} value={p.pid} onChange={e => updateProcess(i, "pid", e.target.value)} />
                    </td>
                    <td style={{ padding: "7px 4px" }}>
                      <input style={{ ...inp, width: 80 }} type="number" min="0" value={p.arrival} onChange={e => updateProcess(i, "arrival", e.target.value)} />
                    </td>
                    <td style={{ padding: "7px 4px" }}>
                      <input style={{ ...inp, width: 80 }} type="number" min="1" value={p.burst} onChange={e => updateProcess(i, "burst", e.target.value)} />
                    </td>
                    {meta.needsPriority && (
                      <td style={{ padding: "7px 4px" }}>
                        <input style={{ ...inp, width: 80 }} type="number" min="1" value={p.priority} onChange={e => updateProcess(i, "priority", e.target.value)} />
                      </td>
                    )}
                    <td style={{ padding: "7px 4px" }}>
                      <button
                        onClick={() => removeProcess(i)}
                        style={{ padding: "4px 10px", background: "#fee2e2", color: "#b91c1c", border: "none", borderRadius: 6, cursor: "pointer", fontSize: 12 }}
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Run Button */}
        <button
          onClick={simulate}
          disabled={loading}
          style={{ width: "100%", padding: 12, background: loading ? "#93c5fd" : "#1d4ed8", color: "#fff", border: "none", borderRadius: 8, fontSize: 15, fontWeight: 600, cursor: loading ? "not-allowed" : "pointer", marginBottom: 16 }}
        >
          {loading ? "Simulating..." : "▶  Run Simulation"}
        </button>

        {/* Error */}
        {error && (
          <div style={{ background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 8, padding: 12, fontSize: 13, color: "#b91c1c", marginBottom: 16 }}>
            {error}
          </div>
        )}

        {/* Results */}
        {result && (
          <>
            {/* Avg Stats */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12, marginBottom: 16 }}>
              {[
                { label: "Avg Waiting Time",    val: result.avg_waiting },
                { label: "Avg Turnaround Time", val: result.avg_turnaround },
                { label: "Avg Response Time",   val: result.avg_response },
              ].map(m => (
                <div key={m.label} style={{ ...card, marginBottom: 0, textAlign: "center" }}>
                  <div style={{ fontSize: 26, fontWeight: 700 }}>{m.val}</div>
                  <div style={{ fontSize: 12, color: "#6b7280", marginTop: 2 }}>{m.label}</div>
                </div>
              ))}
            </div>

            {/* Gantt Chart */}
            <div style={card}>
              <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 14 }}>Gantt Chart</div>
              <div style={{ overflowX: "auto" }}>
                {(() => {
                  const total = result.gantt[result.gantt.length - 1].end;
                  return (
                    <>
                      <div style={{ display: "flex", minWidth: "max-content", height: 44 }}>
                        {result.gantt.map((b, i) => {
                          const w = Math.max(((b.end - b.start) / total) * 760, 32);
                          const isIdle = b.pid === "IDLE";
                          return (
                            <div
                              key={i}
                              title={`${b.pid}: ${b.start} → ${b.end} (${b.end - b.start} units)`}
                              style={{
                                width: w, flexShrink: 0,
                                display: "flex", alignItems: "center", justifyContent: "center",
                                background: isIdle ? "#f1f5f9" : colorOf(b.pid),
                                color: isIdle ? "#94a3b8" : "#fff",
                                fontSize: 12, fontWeight: 600,
                                borderRight: "2px solid #f3f4f6",
                                borderRadius: i === 0 ? "6px 0 0 6px" : i === result.gantt.length - 1 ? "0 6px 6px 0" : 0,
                              }}
                            >
                              {b.pid}
                            </div>
                          );
                        })}
                      </div>
                      {/* Time axis */}
                      <div style={{ display: "flex", minWidth: "max-content", marginTop: 3 }}>
                        {result.gantt.map((b, i) => {
                          const w = Math.max(((b.end - b.start) / total) * 760, 32);
                          return <div key={i} style={{ width: w, flexShrink: 0, fontSize: 11, color: "#9ca3af" }}>{b.start}</div>;
                        })}
                        <div style={{ fontSize: 11, color: "#9ca3af" }}>{total}</div>
                      </div>
                    </>
                  );
                })()}
              </div>
              {/* Legend */}
              <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginTop: 12 }}>
                {processes.map((p, i) => (
                  <div key={p.pid} style={{ display: "flex", alignItems: "center", gap: 5, fontSize: 12 }}>
                    <div style={{ width: 12, height: 12, borderRadius: 3, background: COLORS[i % COLORS.length] }} />
                    {p.pid}
                  </div>
                ))}
                <div style={{ display: "flex", alignItems: "center", gap: 5, fontSize: 12 }}>
                  <div style={{ width: 12, height: 12, borderRadius: 3, background: "#e2e8f0", border: "1px solid #cbd5e1" }} />
                  IDLE
                </div>
              </div>
            </div>

            {/* Metrics Table */}
            <div style={card}>
              <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 14 }}>Process Metrics</div>
              <div style={{ overflowX: "auto" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                  <thead>
                    <tr style={{ background: "#f9fafb" }}>
                      {["PID","Arrival","Burst","Priority","Completion","Turnaround","Waiting","Response"].map(h => (
                        <th key={h} style={{ padding: "8px 12px", textAlign: "left", fontSize: 12, color: "#6b7280", fontWeight: 600, borderBottom: "1px solid #e5e7eb", whiteSpace: "nowrap" }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.results.map((r) => (
                      <tr key={r.pid} style={{ borderBottom: "1px solid #f3f4f6" }}>
                        <td style={{ padding: "8px 12px" }}>
                          <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
                            <div style={{ width: 10, height: 10, borderRadius: 2, background: colorOf(r.pid), flexShrink: 0 }} />
                            <strong>{r.pid}</strong>
                          </div>
                        </td>
                        <td style={{ padding: "8px 12px" }}>{r.arrival}</td>
                        <td style={{ padding: "8px 12px" }}>{r.burst}</td>
                        <td style={{ padding: "8px 12px" }}>{r.priority}</td>
                        <td style={{ padding: "8px 12px" }}>{r.completion}</td>
                        <td style={{ padding: "8px 12px" }}>{r.turnaround}</td>
                        <td style={{ padding: "8px 12px" }}>{r.waiting}</td>
                        <td style={{ padding: "8px 12px" }}>{r.response}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div style={{ marginTop: 12, fontSize: 12, color: "#9ca3af" }}>
                Turnaround = Completion − Arrival &nbsp;·&nbsp; Waiting = Turnaround − Burst &nbsp;·&nbsp; Response = First CPU − Arrival
              </div>
            </div>
          </>
        )}

      </div>
    </div>
  );
}