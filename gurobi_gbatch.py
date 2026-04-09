import time
import numpy as np
import gurobipy as gp
from gurobipy import GRB
import math
import json
from re_data import week_long_real_re_2026, week_long_forecast_re_2026, jan_26_27_26_data_forecast
from common import keys_swf, smaller_parser_slots, parser, calculate_re_at_starttime_accurate, prequel

# ── fixed problem dimensions ────────────────────────────────────────────────
# CHANGE THESE PROBLEM DIMENSIONS TO BE CLUSTER SIZED
# MAX_JOBS    = 5000
# MAX_TIME    = 124   # slots (= hours when delta_t_hours=1); covers 24h delay + 100h max runtime
# MAX_NODES   = 1326

MAX_JOBS    = 100
MAX_TIME    = 124   # slots (= hours when delta_t_hours=1); covers 24h delay + 100h max runtime
MAX_NODES   = 100 # for small test case

# ── Gurobi Specific Logic ───────────────────────────────────────────────────
def build_gurobi_model(max_jobs, max_time):
    """Initializes the static parts of the model."""
    print("Initializing Gurobi model structure...")
    m = gp.Model("gbatch")
    m.setParam("OutputFlag", 0)
    m.setParam("TimeLimit", 60)
    m.setParam("MIPGap", 1e-4) # Standard tolerance

    # Variables: x[job_idx, relative_slot]
    x = m.addVars(max_jobs, max_time, vtype=GRB.BINARY, name="x")

    # Constraint 1: Each job must start exactly once (even if just a dummy start)
    assign = m.addConstrs(
        (gp.quicksum(x[j, t] for t in range(max_time)) == 1 for j in range(max_jobs)),
        name="assign"
    )
    
    m.update()
    print(f"Done building static model structure. Starting simulation loop...\n")
    return m, x, assign

def update_and_solve(
    m, x, capacity_constrs, pending_list, swf_jobs,
    current_slot, total_slots, max_delay_slots,
    ren_en, delta_t_hours, running_nodes_per_slot, delay_weight
):
    rhs_lt_z = 0
    num_pending = len(pending_list)
    pending_to_job = {p: job_idx for p, job_idx in enumerate(pending_list)}
    
    # Calculate horizon
    max_runtime = max(swf_jobs[j]["runtime"] for j in pending_list)
    horizon = min(total_slots - current_slot, max_delay_slots + max_runtime + 1, MAX_TIME)

    # 1. Update Bounds (This 'activates' real jobs and 'deactivates' dummies)
    for j in range(MAX_JOBS):
        if j < num_pending:
            job = swf_jobs[pending_to_job[j]]
            e_rel = max(0, max(current_slot, job["submit"]) - current_slot)
            l_rel = min(horizon - 1, min(job["submit"] + max_delay_slots, total_slots - job["runtime"]) - current_slot)
            
            # If deadline missed, force start now (t_rel=0)
            if l_rel < e_rel: e_rel, l_rel = 0, 0
            
            for t in range(MAX_TIME):
                if e_rel <= t <= l_rel:
                    x[j, t].lb, x[j, t].ub = 0, 1
                else:
                    x[j, t].lb, x[j, t].ub = 0, 0
        else:
            # Dummy jobs: pin to t=0 with no impact
            x[j, 0].lb, x[j, 0].ub = 1, 1
            for t in range(1, MAX_TIME):
                x[j, t].lb, x[j, t].ub = 0, 0

    # 2. Update Capacity Constraints (Remove old, add new)
    m.remove(capacity_constrs)
    new_capacity_constrs = []
    
    for t_rel in range(horizon):
        rhs = MAX_NODES - running_nodes_per_slot[t_rel]
        if (rhs < 0):
            rhs_lt_z += 1
        expr = gp.LinExpr()
        for j in range(num_pending):
            job = swf_jobs[pending_to_job[j]]
            # Job j overlaps t_rel if start s is in [t_rel - runtime + 1, t_rel]
            s_min = max(0, t_rel - job["runtime"] + 1)
            s_max = t_rel
            for s in range(s_min, s_max + 1):
                if s < MAX_TIME:
                    expr.addTerms(job["nodes"], x[j, s])
        
        c = m.addConstr(expr <= rhs, name=f"cap_{t_rel}")
        new_capacity_constrs.append(c)

    # 3. Update Objective
    # Maximize RE 
    obj = gp.LinExpr()
    for j in range(num_pending):
        job = swf_jobs[pending_to_job[j]]
        for t_rel in range(horizon):
            t_abs = current_slot + t_rel
            # Match CVXPY window check
            if job['submit'] <= t_abs <= job['submit'] + max_delay_slots:
                if t_abs + job['runtime'] <= total_slots:
                    re_val = calculate_re_at_starttime_accurate(
                        ren_en, job['runtime_actual'], t_abs * delta_t_hours, job["power"]
                    )
                    penalty = t_abs - job['submit']
                    obj.addTerms(re_val - (delay_weight * penalty), x[j, t_rel])
    
    m.setObjective(obj, GRB.MAXIMIZE)
    m.optimize()

    # 4. Extract Results
    hourly_schedule = {}
    if m.Status == GRB.OPTIMAL or (m.Status == GRB.TIME_LIMIT and m.SolCount > 0):
        for j in range(num_pending):
            for t in range(horizon):
                if x[j, t].X > 0.5:
                    hourly_schedule[pending_to_job[j]] = current_slot + t
                    break
    else:
        for j_idx in pending_list: hourly_schedule[j_idx] = current_slot # FCFS Fallback
    if rhs_lt_z > 0:
        print(f"rhs_lt_z is {rhs_lt_z}")
    return hourly_schedule, new_capacity_constrs

# ── Main Simulation ─────────────────────────────────────────────────────────

def gbatch_real_with_delay_delta_t_v(swf_file_name, ren_en, num_hours, output_file_name, delay_weight, delta_t_hours=1):
    """
    Convex Optimization scheduler that collects jobs over a delta_t period and schedules
    them at each interval, maximizing global RE use while respecting
    node capacity.

    Time is represented in SLOTS (1 slot = delta_t_hours)
    throughout. Jobs submitted within a slot are enqueued and scheduled at
    the next scheduling point.

    Two runtimes are tracked:
    - runtime_slots: ceil to nearest slot, used for capacity tracking
    - runtime_actual: true hours, used for RE calculation (no rounding error)

    Inputs:
    swf_file_name:        path to the SWF workload file
    ren_en_data:          renewable energy dict keyed by integer hour index
    num_hours:            total hours in the simulation
    delay_wegith:         the relative importance of delay to RE maximization (1 = equal, 0 = not at all)
    output_file_name:     base name for output SWF files
    delta_t_hours:        scheduling interval in hours (default 1 = hourly)

    Output:
    Writes the schedule to:
    output_file_name.json
    """
    slot_size_s = int(delta_t_hours * 3600)
    total_slots = int(num_hours / delta_t_hours)
    max_delay_slots = int(24 / delta_t_hours)

    swf_jobs = smaller_parser_slots(parser(swf_file_name), slot_size_s)
    
    started_jobs, pending_jobs, final_schedule = {}, set(), {}
    deadline_exceeded_jobs = []

    m, x, _ = build_gurobi_model(MAX_JOBS, MAX_TIME)
    capacity_constrs = []

    for current_slot in range(total_slots):
        print(f"Working on Slot {current_slot}/{total_slots} | "
                    f"Current Hour: {current_slot * delta_t_hours:.1f}h | "
                    f"Pending: {len(pending_jobs)} | Started: {len(started_jobs)}", end='\r')
        # 1. Enqueue
        for i, job in enumerate(swf_jobs):
            if job['submit'] <= current_slot and i not in started_jobs and i not in pending_jobs:
                pending_jobs.add(i)

        if not pending_jobs: continue

        # 2. Pre-filter (Deadline check)
        for job_idx in list(pending_jobs):
            job = swf_jobs[job_idx]
            latest = min(job['submit'] + max_delay_slots, total_slots - job['runtime'])
            if latest <= current_slot:
                deadline_exceeded_jobs.append(job_idx)
                started_jobs[job_idx] = final_schedule[job_idx] = current_slot
                pending_jobs.remove(job_idx)

        if not pending_jobs: continue

        # 3. Batching Logic
        pending_list = sorted(list(pending_jobs))[:MAX_JOBS]
        
        # Calculate background node usage
        running_nodes_per_slot = np.zeros(MAX_TIME, dtype=int)
        for j_idx, start in started_jobs.items():
            job = swf_jobs[j_idx]
            for t_rel in range(MAX_TIME):
                if start <= (current_slot + t_rel) < (start + job["runtime"]):
                    running_nodes_per_slot[t_rel] += job["nodes"]

        # 4. Solve
        hourly_schedule, capacity_constrs = update_and_solve(
            m, x, capacity_constrs, pending_list, swf_jobs,
            current_slot, total_slots, max_delay_slots,
            ren_en, delta_t_hours, running_nodes_per_slot, delay_weight
        )

        # 5. Commit
        for job_idx, start_slot in hourly_schedule.items():
            if start_slot == current_slot:
                started_jobs[job_idx] = final_schedule[job_idx] = current_slot
                pending_jobs.remove(job_idx)

    total_re = sum(calculate_re_at_starttime_accurate(ren_en, swf_jobs[i]['runtime_actual'], 
                   s*delta_t_hours, swf_jobs[i]["power"]) for i, s in final_schedule.items())
    
    # --- DEBUG: check capacity violations ---
    usage = np.zeros(total_slots)

    for j, start in final_schedule.items():
        job = swf_jobs[j]
        for t in range(start, start + job["runtime"]):
            if t < total_slots:
                usage[t] += job["nodes"]

    violations = np.where(usage > MAX_NODES)[0]

    print("\nCapacity violations (slots):", violations)

    if len(violations) > 0:
        print("Max usage:", usage.max(), "Capacity:", MAX_NODES)
        print("First few violations:", violations[:10])
        print(f"len(violations) is {len(violations)}")

    if output_file_name:
        # print(f"\nFinal schedule (slots): {dict(sorted(final_schedule.items()))}")
        with open(output_file_name, "w") as f:
            json.dump(final_schedule, f, indent=4)
    print(f"\nFinal schedule (slots): {dict(sorted(final_schedule.items()))}")
    print(f"Simulation Complete. Total RE: {total_re}")
    return final_schedule, total_re


swf_file_name = "swf_files/my_test_large_uniform.swf" # REPLACE w the unmodified job log to be reordered
ren_en = jan_26_27_26_data_forecast
output_file_name = "swf_files/convex_large_test_output.json" # REPLACE w the desired name of the output schedule json
system_node_capacity = 100
num_hours = 48
delay_weight = 1e-2

# this function writes the schedule to output_file_name (a json)
# gbatch_real_with_delay_delta_t_v(swf_file_name, ren_en, num_hours, output_file_name, delay_weight, delta_t_hours=1,)

# to print the schedule in SWF format, read in the json and call print_schedule
with open('swf_files/convex_large_test_output.json', 'r') as file:
    data = json.load(file)
# Convert keys to ints, sort, then convert back to strings
sorted_dict = {
    str(k): v
    for k, v in sorted(((int(k), v) for k, v in data.items()), key=lambda x: x[0])
}

def print_schedule(swf_file_name, new_schedule, output_sched_name):
    """
    Prints the schedule specified in the new_schedule json using the jobs found 
    in the swf_file_name to output_sched_name.

    Inputs:
    swf_file_name:        path to the SWF workload file
    new_schedule:         path to the json schedule file

    Output:
    Writes the schedule to:
    output_sched_name.swf
    """
    swf_jobs = parser(swf_file_name)
    # update start times for all jobs 
    i = 0

    print(f"len(new_schedule) is {len(new_schedule)}")
    print(f"len(swf_jobs) is {len(swf_jobs)}")

    for key, value in new_schedule.items():
        swf_jobs[i]["submit"] = int(value) * 3600
        i +=1

    swf_jobs_sorted = sorted(swf_jobs, key=lambda x: x['submit'])
    
    # write the swf file
    output_file = output_sched_name + "_work_shown.swf"
    output_file_1 = output_sched_name + ".swf"
    with open(output_file, "w") as f_out, open(output_file_1, "w") as f_out_1:
        # write the prequel lines
        f_out.writelines(prequel)
        f_out_1.writelines(prequel)
        index = 1
        for job_dict in swf_jobs_sorted:
            f_out.write(f"   {index}    ")
            f_out_1.write(f"   {index}    ")
            index = index + 1
            for key in keys_swf:
                f_out.write(str(job_dict[key]) + "    ")
                if key != "id":
                    f_out_1.write(str(job_dict[key]) + "    ")
            f_out.write("\n")
            f_out_1.write("\n")

swf_file_name = "swf_files/my_test_large_uniform.swf" # REPLACE w the unmodified job log to be reordered
output_sched_name = "convex_large_test_output" # REPLACE w the desired name of the output schedule


print_schedule(swf_file_name, sorted_dict, output_sched_name)