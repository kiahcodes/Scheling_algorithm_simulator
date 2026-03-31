import { useState } from "react"

export default function App() {

  // ---- STATE ----
  const [algorithm, setAlgorithm] = useState("FCFS")
  const [quantum, setQuantum] = useState(2)
  const [processes, setProcesses] = useState([
    { pid: "P1", arrival: 0, burst: 5, priority: 1 },
    { pid: "P2", arrival: 1, burst: 3, priority: 2 },
    { pid: "P3", arrival: 2, burst: 8, priority: 1 },
  ])
  const [result, setResult] = useState(null)
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)

  // ---- LIST OF ALGORITHMS ----
  const algorithms = [
    { id: "FCFS", label: "FCFS - First Come First Serve" },
    { id: "SJF",  label: "SJF - Shortest Job First (Non-Preemptive)" },
    { id: "SRTF", label: "SRTN - Shortest Remaining Time Next (Preemptive)" },
    { id: "RR",   label: "RR - Round Robin" },
    { id: "PNP",  label: "Priority - Non-Preemptive" },
    { id: "PP",   label: "Priority - Preemptive" },
    { id: "HRRN", label: "HRRN - Highest Response Ratio Next" },
  ]

  // show priority column only for priority-based algorithms
  const needsPriority = algorithm === "PNP" || algorithm === "PP"

  // show time quantum only for Round Robin
  const needsQuantum = algorithm === "RR"

  // colors for gantt bars
  const colors = ["#4f86f7", "#f4845f", "#57c785", "#f7c948", "#a78bfa", "#38bdf8"]

  // ---- ADD A NEW PROCESS ROW ----
  function addProcess() {
    const newProcess = {
      pid: "P" + (processes.length + 1),
      arrival: 0,
      burst: 1,
      priority: 1,
    }
    setProcesses([...processes, newProcess])
  }

  // ---- REMOVE A PROCESS ROW ----
  function removeProcess(index) {
    const updated = processes.filter((p, i) => i !== index)
    setProcesses(updated)
  }

  // ---- UPDATE A FIELD IN A PROCESS ROW ----
  function updateProcess(index, field, value) {
    const updated = processes.map((p, i) => {
      if (i === index) {
        return { ...p, [field]: value }
      }
      return p
    })
    setProcesses(updated)
  }

  // ---- SEND DATA TO BACKEND ----
  async function runSimulation() {
    setError("")
    setResult(null)
    setLoading(true)

    // convert string inputs to numbers before sending
    const processData = processes.map((p) => ({
      pid:      p.pid,
      arrival:  parseInt(p.arrival)  || 0,
      burst:    parseInt(p.burst)    || 1,
      priority: parseInt(p.priority) || 1,
    }))

    try {
      const response = await fetch("http://localhost:8000/schedule", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          algorithm: algorithm,
          quantum:   parseInt(quantum),
          processes: processData,
        }),
      })

      if (!response.ok) {
        throw new Error("Server returned an error")
      }

      const data = await response.json()
      setResult(data)

    } catch (err) {
      setError("Could not connect to backend. Please run:  uvicorn main:app --reload")
    }

    setLoading(false)
  }

  // ---- GET COLOR FOR A PROCESS BY ITS PID ----
  function getColor(pid) {
    const index = processes.findIndex((p) => p.pid === pid)
    if (index === -1) return "#ccc"
    return colors[index % colors.length]
  }

  // ---- RENDER ----
  return (
    <div style={{ padding: 30, maxWidth: 800, margin: "0 auto", fontFamily: "Arial, sans-serif", background: "#fff", minHeight: "100vh" }}>

      <h2 style={{ marginBottom: 4 }}>OS Scheduling Simulator</h2>
      <p style={{ color: "#666", marginTop: 0, marginBottom: 24 }}>Select an algorithm, add processes, then run.</p>

      {/* ---- ALGORITHM DROPDOWN ---- */}
      <div style={{ marginBottom: 16 }}>
        <label style={{ fontWeight: "bold", display: "block", marginBottom: 6 }}>Algorithm</label>
        <select
          value={algorithm}
          onChange={(e) => { setAlgorithm(e.target.value); setResult(null) }}
          style={{ padding: "8px 12px", fontSize: 14, borderRadius: 6, border: "1px solid #ccc", width: 340 }}
        >
          {algorithms.map((a) => (
            <option key={a.id} value={a.id}>{a.label}</option>
          ))}
        </select>
      </div>

      {/* ---- TIME QUANTUM — only shown for Round Robin ---- */}
      {needsQuantum && (
        <div style={{ marginBottom: 16 }}>
          <label style={{ fontWeight: "bold", display: "block", marginBottom: 6 }}>Time Quantum</label>
          <input
            type="number"
            min="1"
            value={quantum}
            onChange={(e) => setQuantum(e.target.value)}
            style={{ padding: "8px 12px", fontSize: 14, borderRadius: 6, border: "1px solid #ccc", width: 100 }}
          />
        </div>
      )}

      {/* ---- PROCESS TABLE ---- */}
      <div style={{ marginBottom: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
          <label style={{ fontWeight: "bold" }}>Processes</label>
          <button
            onClick={addProcess}
            style={{ padding: "6px 14px", background: "#2563eb", color: "#fff", border: "none", borderRadius: 6, cursor: "pointer", fontSize: 13 }}
          >
            + Add Process
          </button>
        </div>

        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
          <thead>
            <tr style={{ background: "#f5f5f5" }}>
              <th style={th}>PID</th>
              <th style={th}>Arrival Time</th>
              <th style={th}>Burst Time</th>
              {/* show priority column only when needed */}
              {needsPriority && <th style={th}>Priority (1 = Highest)</th>}
              <th style={th}>Action</th>
            </tr>
          </thead>
          <tbody>
            {processes.map((p, i) => (
              <tr key={i} style={{ borderBottom: "1px solid #eee" }}>
                <td style={td}>
                  <input
                    value={p.pid}
                    onChange={(e) => updateProcess(i, "pid", e.target.value)}
                    style={inputStyle}
                  />
                </td>
                <td style={td}>
                  <input
                    type="number" min="0"
                    value={p.arrival}
                    onChange={(e) => updateProcess(i, "arrival", e.target.value)}
                    style={inputStyle}
                  />
                </td>
                <td style={td}>
                  <input
                    type="number" min="1"
                    value={p.burst}
                    onChange={(e) => updateProcess(i, "burst", e.target.value)}
                    style={inputStyle}
                  />
                </td>
                {/* show priority input only when needed */}
                {needsPriority && (
                  <td style={td}>
                    <input
                      type="number" min="1"
                      value={p.priority}
                      onChange={(e) => updateProcess(i, "priority", e.target.value)}
                      style={inputStyle}
                    />
                  </td>
                )}
                <td style={td}>
                  <button
                    onClick={() => removeProcess(i)}
                    style={{ padding: "4px 10px", background: "#fee2e2", color: "#b91c1c", border: "none", borderRadius: 5, cursor: "pointer", fontSize: 12 }}
                  >
                    Remove
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* ---- RUN BUTTON ---- */}
      <button
        onClick={runSimulation}
        disabled={loading}
        style={{ padding: "10px 28px", background: "#1d4ed8", color: "#fff", border: "none", borderRadius: 7, fontSize: 15, fontWeight: "bold", cursor: "pointer", marginBottom: 16 }}
      >
        {loading ? "Running..." : "Run Simulation"}
      </button>

      {/* ---- ERROR MESSAGE ---- */}
      {error && (
        <div style={{ background: "#fef2f2", border: "1px solid #fca5a5", padding: 12, borderRadius: 7, color: "#b91c1c", fontSize: 13, marginBottom: 16 }}>
          {error}
        </div>
      )}

      {/* ---- RESULTS ---- */}
      {result && (
        <div>
          <hr style={{ marginBottom: 20 }} />

          {/* Average Stats */}
          <div style={{ display: "flex", gap: 16, marginBottom: 24 }}>
            <StatBox label="Avg Waiting Time"    value={result.avg_waiting} />
            <StatBox label="Avg Turnaround Time" value={result.avg_turnaround} />
          </div>

          {/* Gantt Chart */}
          <h4 style={{ marginBottom: 8 }}>Gantt Chart</h4>
          <div style={{ overflowX: "auto", marginBottom: 8 }}>

            {/* colored bars */}
            <div style={{ display: "flex", height: 40, minWidth: "max-content" }}>
              {result.gantt.map((block, i) => {
                const total = result.gantt[result.gantt.length - 1].end
                const width = Math.max(((block.end - block.start) / total) * 700, 30)
                const isIdle = block.pid === "IDLE"
                return (
                  <div
                    key={i}
                    title={block.pid + ": " + block.start + " to " + block.end}
                    style={{
                      width: width,
                      background: isIdle ? "#e5e7eb" : getColor(block.pid),
                      display: "flex", alignItems: "center", justifyContent: "center",
                      fontSize: 12, fontWeight: "bold",
                      color: isIdle ? "#999" : "#fff",
                      borderRight: "2px solid #fff",
                      borderRadius: i === 0 ? "6px 0 0 6px" : i === result.gantt.length - 1 ? "0 6px 6px 0" : 0,
                    }}
                  >
                    {block.pid}
                  </div>
                )
              })}
            </div>

            {/* time labels below gantt bars */}
            <div style={{ display: "flex", minWidth: "max-content" }}>
              {result.gantt.map((block, i) => {
                const total = result.gantt[result.gantt.length - 1].end
                const width = Math.max(((block.end - block.start) / total) * 700, 30)
                return (
                  <div key={i} style={{ width: width, fontSize: 11, color: "#888", paddingTop: 2 }}>
                    {block.start}
                  </div>
                )
              })}
              {/* last time label at the end */}
              <div style={{ fontSize: 11, color: "#888", paddingTop: 2 }}>
                {result.gantt[result.gantt.length - 1].end}
              </div>
            </div>

          </div>

          {/* Metrics Table */}
          <h4 style={{ marginBottom: 8 }}>Process Metrics</h4>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ background: "#f5f5f5" }}>
                <th style={th}>PID</th>
                <th style={th}>Arrival</th>
                <th style={th}>Burst</th>
                <th style={th}>Completion</th>
                <th style={th}>Turnaround</th>
                <th style={th}>Waiting</th>
              </tr>
            </thead>
            <tbody>
              {result.results.map((r) => (
                <tr key={r.pid} style={{ borderBottom: "1px solid #eee" }}>
                  <td style={td}><strong>{r.pid}</strong></td>
                  <td style={td}>{r.arrival}</td>
                  <td style={td}>{r.burst}</td>
                  <td style={td}>{r.completion}</td>
                  <td style={td}>{r.turnaround}</td>
                  <td style={td}>{r.waiting}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <p style={{ fontSize: 12, color: "#999", marginTop: 10 }}>
            Turnaround = Completion - Arrival &nbsp;|&nbsp; Waiting = Turnaround - Burst
          </p>
        </div>
      )}

    </div>
  )
}

// ---- SMALL STAT BOX COMPONENT ----
function StatBox({ label, value }) {
  return (
    <div style={{ flex: 1, border: "1px solid #e5e7eb", borderRadius: 8, padding: "12px 16px", textAlign: "center" }}>
      <div style={{ fontSize: 22, fontWeight: "bold" }}>{value}</div>
      <div style={{ fontSize: 12, color: "#666", marginTop: 4 }}>{label}</div>
    </div>
  )
}

// ---- SHARED TABLE STYLES ----
const th = {
  padding: "8px 12px",
  textAlign: "left",
  fontSize: 13,
  color: "#555",
  borderBottom: "1px solid #ddd",
}

const td = {
  padding: "7px 12px",
}

const inputStyle = {
  padding: "5px 8px",
  border: "1px solid #ddd",
  borderRadius: 5,
  fontSize: 13,
  width: "90%",
}