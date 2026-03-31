from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI()

# allow frontend to call this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------------------------
# INPUT AND OUTPUT DATA STRUCTURES
# -----------------------------------------------

class Process(BaseModel):
    pid: str
    arrival: int
    burst: int
    priority: Optional[int] = 1

class ScheduleRequest(BaseModel):
    processes: List[Process]
    algorithm: str
    quantum: Optional[int] = 2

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

class ScheduleResponse(BaseModel):
    gantt: List[GanttBlock]
    results: List[ProcessResult]
    avg_waiting: float
    avg_turnaround: float


# -----------------------------------------------
# HELPER: calculate metrics from gantt chart
# -----------------------------------------------

def calculate_results(processes, gantt):

    # store completion time and first run time for each process
    completion_time = {}

    for block in gantt:
        pid = block["pid"]

        if pid == "IDLE":
            continue

        # keep updating — last end time is the completion time
        completion_time[pid] = block["end"]

    results = []

    for p in processes:
        ct  = completion_time[p.pid]
        tat = ct - p.arrival              # turnaround = completion - arrival
        wt  = tat - p.burst               # waiting = turnaround - burst

        results.append(ProcessResult(
            pid=p.pid,
            arrival=p.arrival,
            burst=p.burst,
            priority=p.priority,
            completion=ct,
            turnaround=tat,
            waiting=wt
        ))

    return results


def build_response(processes, gantt):
    gantt_objects = [GanttBlock(**g) for g in gantt]
    results       = calculate_results(processes, gantt)
    n             = len(results)

    avg_waiting    = round(sum(r.waiting    for r in results) / n, 2)
    avg_turnaround = round(sum(r.turnaround for r in results) / n, 2)

    return ScheduleResponse(
        gantt=gantt_objects,
        results=results,
        avg_waiting=avg_waiting,
        avg_turnaround=avg_turnaround
    )


# -----------------------------------------------
# 1. FCFS — First Come First Serve
#    sort by arrival time, run one by one
# -----------------------------------------------

def fcfs(processes):
    gantt = []
    time  = 0

    # sort processes by arrival time
    sorted_processes = sorted(processes, key=lambda p: p.arrival)

    for p in sorted_processes:

        # if CPU is free before this process arrives, add idle time
        if time < p.arrival:
            gantt.append({"pid": "IDLE", "start": time, "end": p.arrival})
            time = p.arrival

        gantt.append({"pid": p.pid, "start": time, "end": time + p.burst})
        time = time + p.burst

    return gantt


# -----------------------------------------------
# 2. SJF — Shortest Job First (Non-Preemptive)
#    among arrived processes, pick shortest burst
# -----------------------------------------------

def sjf(processes):
    gantt     = []
    time      = 0
    remaining = list(processes)   # copy the list

    while len(remaining) > 0:

        # find all processes that have arrived by current time
        available = [p for p in remaining if p.arrival <= time]

        if len(available) == 0:
            # no process available, jump to next arrival
            next_arrival = min(p.arrival for p in remaining)
            gantt.append({"pid": "IDLE", "start": time, "end": next_arrival})
            time = next_arrival
            continue

        # pick the process with shortest burst time
        chosen = min(available, key=lambda p: p.burst)
        remaining.remove(chosen)

        gantt.append({"pid": chosen.pid, "start": time, "end": time + chosen.burst})
        time = time + chosen.burst

    return gantt


# -----------------------------------------------
# 3. SRTF — Shortest Remaining Time First (Preemptive)
#    every 1 unit of time, pick process with least remaining time
# -----------------------------------------------

def srtf(processes):
    gantt = []
    time  = 0

    # create a copy with remaining burst time for each process
    process_list = []
    for p in processes:
        process_list.append({
            "pid":       p.pid,
            "arrival":   p.arrival,
            "burst":     p.burst,
            "remaining": p.burst,
            "priority":  p.priority
        })

    done_count = 0
    total      = len(process_list)

    while done_count < total:

        # find all processes that have arrived
        available = [p for p in process_list if p["arrival"] <= time and p["remaining"] > 0]

        if len(available) == 0:
            time += 1
            continue

        # pick process with shortest remaining time
        chosen = min(available, key=lambda p: p["remaining"])

        # add to gantt — if same process continues, just extend the last block
        if len(gantt) > 0 and gantt[-1]["pid"] == chosen["pid"]:
            gantt[-1]["end"] = time + 1
        else:
            gantt.append({"pid": chosen["pid"], "start": time, "end": time + 1})

        chosen["remaining"] -= 1
        time += 1

        if chosen["remaining"] == 0:
            done_count += 1

    return gantt


# -----------------------------------------------
# 4. Round Robin
#    each process gets quantum time, then goes back to queue
# -----------------------------------------------

def round_robin(processes, quantum):
    gantt = []
    time  = 0

    # create a copy with remaining burst time
    process_list = []
    for p in sorted(processes, key=lambda p: p.arrival):
        process_list.append({
            "pid":       p.pid,
            "arrival":   p.arrival,
            "burst":     p.burst,
            "remaining": p.burst,
            "priority":  p.priority
        })

    queue      = []
    index      = 0    # pointer into process_list for new arrivals
    done_count = 0
    total      = len(process_list)

    # add processes that arrive at time 0
    while index < total and process_list[index]["arrival"] <= time:
        queue.append(process_list[index])
        index += 1

    while done_count < total:

        if len(queue) == 0:
            # queue empty, jump to next arrival
            next_arrival = process_list[index]["arrival"]
            gantt.append({"pid": "IDLE", "start": time, "end": next_arrival})
            time = next_arrival

            while index < total and process_list[index]["arrival"] <= time:
                queue.append(process_list[index])
                index += 1
            continue

        # pick next process from front of queue
        p = queue.pop(0)

        # run for quantum time or until it finishes
        run_time = min(quantum, p["remaining"])
        gantt.append({"pid": p["pid"], "start": time, "end": time + run_time})
        time            += run_time
        p["remaining"]  -= run_time

        # add newly arrived processes to queue during this slice
        while index < total and process_list[index]["arrival"] <= time:
            queue.append(process_list[index])
            index += 1

        if p["remaining"] > 0:
            # process not finished, put it back at end of queue
            queue.append(p)
        else:
            done_count += 1

    return gantt


# -----------------------------------------------
# 5. Priority Non-Preemptive
#    among arrived processes, pick highest priority (1 = highest)
# -----------------------------------------------

def priority_non_preemptive(processes):
    gantt     = []
    time      = 0
    remaining = list(processes)

    while len(remaining) > 0:

        available = [p for p in remaining if p.arrival <= time]

        if len(available) == 0:
            next_arrival = min(p.arrival for p in remaining)
            gantt.append({"pid": "IDLE", "start": time, "end": next_arrival})
            time = next_arrival
            continue

        # pick process with lowest priority number (1 = highest priority)
        chosen = min(available, key=lambda p: p.priority)
        remaining.remove(chosen)

        gantt.append({"pid": chosen.pid, "start": time, "end": time + chosen.burst})
        time = time + chosen.burst

    return gantt


# -----------------------------------------------
# 6. Priority Preemptive
#    every 1 unit, check if higher priority process arrived
# -----------------------------------------------

def priority_preemptive(processes):
    gantt = []
    time  = 0

    process_list = []
    for p in processes:
        process_list.append({
            "pid":       p.pid,
            "arrival":   p.arrival,
            "burst":     p.burst,
            "remaining": p.burst,
            "priority":  p.priority
        })

    done_count = 0
    total      = len(process_list)

    while done_count < total:

        available = [p for p in process_list if p["arrival"] <= time and p["remaining"] > 0]

        if len(available) == 0:
            time += 1
            continue

        # pick process with highest priority (lowest number)
        chosen = min(available, key=lambda p: p["priority"])

        # extend last gantt block if same process is still running
        if len(gantt) > 0 and gantt[-1]["pid"] == chosen["pid"]:
            gantt[-1]["end"] = time + 1
        else:
            gantt.append({"pid": chosen["pid"], "start": time, "end": time + 1})

        chosen["remaining"] -= 1
        time += 1

        if chosen["remaining"] == 0:
            done_count += 1

    return gantt


# -----------------------------------------------
# 7. HRRN — Highest Response Ratio Next
#    response ratio = (waiting time + burst) / burst
#    pick process with highest ratio
# -----------------------------------------------

def hrrn(processes):
    gantt     = []
    time      = 0
    remaining = list(processes)

    while len(remaining) > 0:

        available = [p for p in remaining if p.arrival <= time]

        if len(available) == 0:
            next_arrival = min(p.arrival for p in remaining)
            gantt.append({"pid": "IDLE", "start": time, "end": next_arrival})
            time = next_arrival
            continue

        # calculate response ratio for each available process
        def response_ratio(p):
            waiting_time = time - p.arrival
            return (waiting_time + p.burst) / p.burst

        chosen = max(available, key=response_ratio)
        remaining.remove(chosen)

        gantt.append({"pid": chosen.pid, "start": time, "end": time + chosen.burst})
        time = time + chosen.burst

    return gantt


# -----------------------------------------------
# MAIN ENDPOINT
# -----------------------------------------------

@app.post("/schedule", response_model=ScheduleResponse)
def schedule(req: ScheduleRequest):

    algo      = req.algorithm.upper()
    processes = req.processes

    if algo == "FCFS":
        gantt = fcfs(processes)

    elif algo == "SJF":
        gantt = sjf(processes)

    elif algo == "SRTF":
        gantt = srtf(processes)

    elif algo == "RR":
        gantt = round_robin(processes, req.quantum)

    elif algo == "PNP":
        gantt = priority_non_preemptive(processes)

    elif algo == "PP":
        gantt = priority_preemptive(processes)

    elif algo == "HRRN":
        gantt = hrrn(processes)

    else:
        return {"error": "Unknown algorithm"}

    return build_response(processes, gantt)