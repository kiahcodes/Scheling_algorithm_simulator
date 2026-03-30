from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import copy

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────
# Input / Output Models
# ─────────────────────────────────────────

class Process(BaseModel):
    pid: str
    arrival: int
    burst: int
    priority: Optional[int] = 1   # lower number = higher priority

class ScheduleRequest(BaseModel):
    processes: List[Process]
    algorithm: str
    quantum: Optional[int] = 2    # used only by Round Robin variants

class GanttBlock(BaseModel):
    pid: str
    start: int
    end: int

class ProcessResult(BaseModel):
    pid: str
    arrival: int
    burst: int
    priority: int
    completion: int
    turnaround: int
    waiting: int
    response: int

class ScheduleResponse(BaseModel):
    gantt: List[GanttBlock]
    results: List[ProcessResult]
    avg_waiting: float
    avg_turnaround: float
    avg_response: float

# ─────────────────────────────────────────
# Helper: build result metrics from gantt
# ─────────────────────────────────────────

def build_results(processes, gantt):
    result_map = {}
    for p in processes:
        result_map[p.pid] = {
            "pid": p.pid,
            "arrival": p.arrival,
            "burst": p.burst,
            "priority": p.priority,
            "first_run": None,
            "completion": 0,
        }

    for block in gantt:
        pid = block["pid"]
        if pid == "IDLE":
            continue
        if result_map[pid]["first_run"] is None:
            result_map[pid]["first_run"] = block["start"]
        result_map[pid]["completion"] = max(result_map[pid]["completion"], block["end"])

    results = []
    for p in processes:
        d = result_map[p.pid]
        tat = d["completion"] - d["arrival"]
        wt  = tat - p.burst
        rt  = (d["first_run"] - d["arrival"]) if d["first_run"] is not None else 0
        results.append(ProcessResult(
            pid=p.pid, arrival=p.arrival, burst=p.burst,
            priority=p.priority, completion=d["completion"],
            turnaround=tat, waiting=wt, response=rt
        ))
    return results

def make_response(processes, gantt_dicts):
    gantt_objs = [GanttBlock(**g) for g in gantt_dicts]
    results    = build_results(processes, gantt_dicts)
    n = len(results)
    return ScheduleResponse(
        gantt=gantt_objs,
        results=results,
        avg_waiting=   round(sum(r.waiting    for r in results) / n, 2),
        avg_turnaround=round(sum(r.turnaround for r in results) / n, 2),
        avg_response=  round(sum(r.response   for r in results) / n, 2),
    )

# ─────────────────────────────────────────
# 1. FCFS – First Come First Serve
# ─────────────────────────────────────────
def fcfs(processes):
    procs = sorted(processes, key=lambda p: (p.arrival, p.pid))
    time, gantt = 0, []
    for p in procs:
        if time < p.arrival:
            gantt.append({"pid":"IDLE","start":time,"end":p.arrival})
            time = p.arrival
        gantt.append({"pid":p.pid,"start":time,"end":time+p.burst})
        time += p.burst
    return gantt

# ─────────────────────────────────────────
# 2. SJF Non-Preemptive
# ─────────────────────────────────────────
def sjf_non_preemptive(processes):
    procs  = [copy.copy(p) for p in processes]
    done   = []
    time   = 0
    gantt  = []
    remaining = procs[:]

    while remaining:
        available = [p for p in remaining if p.arrival <= time]
        if not available:
            next_arr = min(p.arrival for p in remaining)
            gantt.append({"pid":"IDLE","start":time,"end":next_arr})
            time = next_arr
            continue
        chosen = min(available, key=lambda p: (p.burst, p.arrival, p.pid))
        remaining.remove(chosen)
        gantt.append({"pid":chosen.pid,"start":time,"end":time+chosen.burst})
        time += chosen.burst

    return gantt

# ─────────────────────────────────────────
# 3. SJF Preemptive (SRTF)
# ─────────────────────────────────────────
def srtf(processes):
    procs = [{"pid":p.pid,"arrival":p.arrival,"burst":p.burst,
              "remaining":p.burst,"priority":p.priority} for p in processes]
    time  = 0
    gantt = []
    done_count = 0
    n = len(procs)
    current_pid = None

    while done_count < n:
        available = [p for p in procs if p["arrival"] <= time and p["remaining"] > 0]
        if not available:
            time += 1
            continue
        chosen = min(available, key=lambda p: (p["remaining"], p["arrival"], p["pid"]))

        if gantt and gantt[-1]["pid"] == chosen["pid"]:
            gantt[-1]["end"] = time + 1
        else:
            if gantt and gantt[-1]["pid"] == "IDLE" and gantt[-1]["end"] == time:
                pass
            elif not gantt or gantt[-1]["end"] < time:
                gantt.append({"pid":"IDLE","start":gantt[-1]["end"] if gantt else 0,"end":time})
            gantt.append({"pid":chosen["pid"],"start":time,"end":time+1})

        chosen["remaining"] -= 1
        if chosen["remaining"] == 0:
            done_count += 1
        time += 1

    return gantt

# ─────────────────────────────────────────
# 4. Round Robin
# ─────────────────────────────────────────
def round_robin(processes, quantum):
    procs = [{"pid":p.pid,"arrival":p.arrival,"burst":p.burst,
              "remaining":p.burst,"priority":p.priority} for p in processes]
    procs.sort(key=lambda p: p["arrival"])
    queue  = []
    time   = 0
    gantt  = []
    idx    = 0
    n      = len(procs)
    done   = 0

    while done < n:
        # enqueue newly arrived
        while idx < n and procs[idx]["arrival"] <= time:
            queue.append(procs[idx])
            idx += 1

        if not queue:
            next_arr = procs[idx]["arrival"] if idx < n else time + 1
            gantt.append({"pid":"IDLE","start":time,"end":next_arr})
            time = next_arr
            continue

        p = queue.pop(0)
        run = min(quantum, p["remaining"])
        gantt.append({"pid":p["pid"],"start":time,"end":time+run})
        time += run
        p["remaining"] -= run

        # enqueue arrivals during this slice
        while idx < n and procs[idx]["arrival"] <= time:
            queue.append(procs[idx])
            idx += 1

        if p["remaining"] > 0:
            queue.append(p)
        else:
            done += 1

    return gantt

# ─────────────────────────────────────────
# 5. Priority Non-Preemptive
# ─────────────────────────────────────────
def priority_non_preemptive(processes):
    procs     = [copy.copy(p) for p in processes]
    remaining = procs[:]
    time      = 0
    gantt     = []

    while remaining:
        available = [p for p in remaining if p.arrival <= time]
        if not available:
            next_arr = min(p.arrival for p in remaining)
            gantt.append({"pid":"IDLE","start":time,"end":next_arr})
            time = next_arr
            continue
        chosen = min(available, key=lambda p: (p.priority, p.arrival, p.pid))
        remaining.remove(chosen)
        gantt.append({"pid":chosen.pid,"start":time,"end":time+chosen.burst})
        time += chosen.burst

    return gantt

# ─────────────────────────────────────────
# 6. Priority Preemptive
# ─────────────────────────────────────────
def priority_preemptive(processes):
    procs = [{"pid":p.pid,"arrival":p.arrival,"burst":p.burst,
              "remaining":p.burst,"priority":p.priority} for p in processes]
    time  = 0
    gantt = []
    done  = 0
    n     = len(procs)

    while done < n:
        available = [p for p in procs if p["arrival"] <= time and p["remaining"] > 0]
        if not available:
            time += 1
            continue
        chosen = min(available, key=lambda p: (p["priority"], p["arrival"], p["pid"]))

        if gantt and gantt[-1]["pid"] == chosen["pid"]:
            gantt[-1]["end"] = time + 1
        else:
            gantt.append({"pid":chosen["pid"],"start":time,"end":time+1})

        chosen["remaining"] -= 1
        if chosen["remaining"] == 0:
            done += 1
        time += 1

    return gantt

# ─────────────────────────────────────────
# 7. LRTF – Longest Remaining Time First (Preemptive)
# ─────────────────────────────────────────
def lrtf(processes):
    procs = [{"pid":p.pid,"arrival":p.arrival,"burst":p.burst,
              "remaining":p.burst,"priority":p.priority} for p in processes]
    time  = 0
    gantt = []
    done  = 0
    n     = len(procs)

    while done < n:
        available = [p for p in procs if p["arrival"] <= time and p["remaining"] > 0]
        if not available:
            time += 1
            continue
        chosen = max(available, key=lambda p: (p["remaining"], p["pid"]))

        if gantt and gantt[-1]["pid"] == chosen["pid"]:
            gantt[-1]["end"] = time + 1
        else:
            gantt.append({"pid":chosen["pid"],"start":time,"end":time+1})

        chosen["remaining"] -= 1
        if chosen["remaining"] == 0:
            done += 1
        time += 1

    return gantt

# ─────────────────────────────────────────
# 8. LJF Non-Preemptive – Longest Job First
# ─────────────────────────────────────────
def ljf_non_preemptive(processes):
    procs     = [copy.copy(p) for p in processes]
    remaining = procs[:]
    time      = 0
    gantt     = []

    while remaining:
        available = [p for p in remaining if p.arrival <= time]
        if not available:
            next_arr = min(p.arrival for p in remaining)
            gantt.append({"pid":"IDLE","start":time,"end":next_arr})
            time = next_arr
            continue
        chosen = max(available, key=lambda p: (p.burst, p.arrival))
        remaining.remove(chosen)
        gantt.append({"pid":chosen.pid,"start":time,"end":time+chosen.burst})
        time += chosen.burst

    return gantt

# ─────────────────────────────────────────
# 9. HRRN – Highest Response Ratio Next (Non-Preemptive)
# ─────────────────────────────────────────
def hrrn(processes):
    procs     = [copy.copy(p) for p in processes]
    remaining = procs[:]
    time      = 0
    gantt     = []

    while remaining:
        available = [p for p in remaining if p.arrival <= time]
        if not available:
            next_arr = min(p.arrival for p in remaining)
            gantt.append({"pid":"IDLE","start":time,"end":next_arr})
            time = next_arr
            continue
        # Response Ratio = (waiting_time + burst) / burst
        def ratio(p):
            wait = time - p.arrival
            return (wait + p.burst) / p.burst
        chosen = max(available, key=ratio)
        remaining.remove(chosen)
        gantt.append({"pid":chosen.pid,"start":time,"end":time+chosen.burst})
        time += chosen.burst

    return gantt

# ─────────────────────────────────────────
# 10. Multilevel Queue (Non-Preemptive)
#     Queue 0 → priority 1  (high)
#     Queue 1 → priority 2  (medium)
#     Queue 2 → priority 3+ (low)
#     Within each queue: FCFS
# ─────────────────────────────────────────
def multilevel_queue(processes):
    def queue_of(p):
        if p.priority == 1:   return 0
        elif p.priority == 2: return 1
        else:                 return 2

    procs     = sorted(processes, key=lambda p: p.arrival)
    remaining = [copy.copy(p) for p in procs]
    time      = 0
    gantt     = []

    while remaining:
        # Find processes arrived and pick highest queue first, then FCFS within
        available = [p for p in remaining if p.arrival <= time]
        if not available:
            next_arr = min(p.arrival for p in remaining)
            gantt.append({"pid":"IDLE","start":time,"end":next_arr})
            time = next_arr
            continue
        chosen = min(available, key=lambda p: (queue_of(p), p.arrival, p.pid))
        remaining.remove(chosen)
        gantt.append({"pid":chosen.pid,"start":time,"end":time+chosen.burst})
        time += chosen.burst

    return gantt

# ─────────────────────────────────────────
# 11. Multilevel Feedback Queue
#     3 queues: Q0(RR q=2), Q1(RR q=4), Q2(FCFS)
#     New process → Q0; demoted if not finished in slice
# ─────────────────────────────────────────
def multilevel_feedback_queue(processes):
    procs = sorted(
        [{"pid":p.pid,"arrival":p.arrival,"burst":p.burst,
          "remaining":p.burst,"priority":p.priority,"queue":0}
         for p in processes],
        key=lambda p: p["arrival"]
    )
    quantums = [2, 4, float('inf')]   # Q0, Q1, Q2
    queues   = [[], [], []]
    time     = 0
    gantt    = []
    idx      = 0
    n        = len(procs)
    done     = 0

    def enqueue_arrived():
        nonlocal idx
        while idx < n and procs[idx]["arrival"] <= time:
            queues[0].append(procs[idx])
            idx += 1

    enqueue_arrived()

    while done < n:
        # pick highest non-empty queue
        chosen_q = None
        for qi in range(3):
            if queues[qi]:
                chosen_q = qi
                break

        if chosen_q is None:
            if idx < n:
                next_arr = procs[idx]["arrival"]
                gantt.append({"pid":"IDLE","start":time,"end":next_arr})
                time = next_arr
                enqueue_arrived()
            continue

        p   = queues[chosen_q].pop(0)
        q_t = quantums[chosen_q]
        run = min(q_t, p["remaining"]) if q_t != float('inf') else p["remaining"]

        gantt.append({"pid":p["pid"],"start":time,"end":time+run})
        time += run
        p["remaining"] -= run
        enqueue_arrived()

        if p["remaining"] == 0:
            done += 1
        else:
            next_q = min(chosen_q + 1, 2)
            p["queue"] = next_q
            queues[next_q].append(p)

    return gantt

# ─────────────────────────────────────────
# 12. Aging (Priority with aging to prevent starvation)
#     Aging: every 5 time units, boost waiting process priority by 1
# ─────────────────────────────────────────
def aging_priority(processes):
    procs = [{"pid":p.pid,"arrival":p.arrival,"burst":p.burst,
              "remaining":p.burst,"base_priority":p.priority,
              "current_priority":p.priority,"wait_since":p.arrival,
              "priority":p.priority} for p in processes]
    time  = 0
    gantt = []
    done  = 0
    n     = len(procs)
    AGING_INTERVAL = 5

    while done < n:
        available = [p for p in procs if p["arrival"] <= time and p["remaining"] > 0]
        if not available:
            time += 1
            continue

        # Apply aging: boost priority of long-waiting processes
        for p in available:
            waited = time - p["wait_since"]
            boost  = waited // AGING_INTERVAL
            p["current_priority"] = max(1, p["base_priority"] - boost)

        chosen = min(available, key=lambda p: (p["current_priority"], p["arrival"], p["pid"]))

        if gantt and gantt[-1]["pid"] == chosen["pid"]:
            gantt[-1]["end"] = time + 1
        else:
            gantt.append({"pid":chosen["pid"],"start":time,"end":time+1})
            chosen["wait_since"] = time   # reset wait timer when scheduled

        chosen["remaining"] -= 1
        if chosen["remaining"] == 0:
            done += 1
        time += 1

    return gantt

# ─────────────────────────────────────────
# Main endpoint
# ─────────────────────────────────────────
ALGORITHMS = {
    "FCFS":   fcfs,
    "SJF":    sjf_non_preemptive,
    "SRTF":   srtf,
    "RR":     lambda p: round_robin(p, 2),          # quantum passed via request
    "PNP":    priority_non_preemptive,
    "PP":     priority_preemptive,
    "LRTF":   lrtf,
    "LJF":    ljf_non_preemptive,
    "HRRN":   hrrn,
    "MLQ":    multilevel_queue,
    "MLFQ":   multilevel_feedback_queue,
    "AGING":  aging_priority,
}

@app.post("/schedule", response_model=ScheduleResponse)
def schedule(req: ScheduleRequest):
    algo = req.algorithm.upper()
    procs = req.processes

    if algo == "RR":
        gantt = round_robin(procs, req.quantum)
    else:
        gantt = ALGORITHMS[algo](procs)

    return make_response(procs, gantt)

@app.get("/algorithms")
def get_algorithms():
    return {
        "algorithms": [
            {"id":"FCFS",  "name":"First Come First Serve",            "preemptive":False, "needs_quantum":False, "needs_priority":False},
            {"id":"SJF",   "name":"Shortest Job First (Non-Preemptive)","preemptive":False, "needs_quantum":False, "needs_priority":False},
            {"id":"SRTF",  "name":"Shortest Remaining Time First",      "preemptive":True,  "needs_quantum":False, "needs_priority":False},
            {"id":"RR",    "name":"Round Robin",                        "preemptive":True,  "needs_quantum":True,  "needs_priority":False},
            {"id":"PNP",   "name":"Priority (Non-Preemptive)",          "preemptive":False, "needs_quantum":False, "needs_priority":True},
            {"id":"PP",    "name":"Priority (Preemptive)",              "preemptive":True,  "needs_quantum":False, "needs_priority":True},
            {"id":"LRTF",  "name":"Longest Remaining Time First",       "preemptive":True,  "needs_quantum":False, "needs_priority":False},
            {"id":"LJF",   "name":"Longest Job First (Non-Preemptive)", "preemptive":False, "needs_quantum":False, "needs_priority":False},
            {"id":"HRRN",  "name":"Highest Response Ratio Next",        "preemptive":False, "needs_quantum":False, "needs_priority":False},
            {"id":"MLQ",   "name":"Multilevel Queue",                   "preemptive":False, "needs_quantum":False, "needs_priority":True},
            {"id":"MLFQ",  "name":"Multilevel Feedback Queue",          "preemptive":True,  "needs_quantum":False, "needs_priority":False},
            {"id":"AGING", "name":"Priority with Aging",                "preemptive":True,  "needs_quantum":False, "needs_priority":True},
        ]
    }