import math
from common import keys_swf, parser, calculate_re_at_starttime_accurate, prequel
import time
from re_data import week_long_real_re_2026, week_long_forecast_re_2026, jan_26_27_26_data_forecast

def give_best_start_times_delta_t(ren_en_data, runtime_actual_hours, submit_slot, total_slots, 
                           max_delay_slots, delta_t_hours, power):
    """
    Returns a list of start slots ordered from best to worst based on total
    forecasted renewable energy during the job's runtime.

    Time works in slots (1 slot = delta_t_hours) rather
    than whole hours. RE is calculated using fractional hour interpolation so
    sub-hourly slots are handled accurately.

    Inputs:
    ren_en_data:          renewable energy dict keyed by integer hour index
    runtime_actual_hours: true job runtime in hours (fractional, used for RE calc)
    submit_slot:          job submit time in slots
    total_slots:          total simulation length in slots
    max_delay_slots:      maximum delay in slots (24h worth)
    delta_t_hours:        slot size in hours
    power:                power per job (est during scheduling as reqNodes)

    Output:
    ranked_slots: list of start slots ordered best to worst by RE
    """
    slot_scores = []

    # Round up runtime to ensure partial slots become full slots
    runtime_slots = math.ceil(runtime_actual_hours / delta_t_hours)

    # Only consider slots within the job's allowed window
    max_delay_slots = int(24 / delta_t_hours)

    latest_slot = min(submit_slot + max_delay_slots,
                    total_slots - runtime_slots)

    for slot in range(submit_slot, latest_slot + 1):
        start_hour = slot * delta_t_hours
        re = calculate_re_at_starttime_accurate(ren_en_data, runtime_actual_hours, start_hour, power)
        slot_scores.append((slot, re))

    # Sort best to worst
    slot_scores.sort(key=lambda x: x[1], reverse=True)
    ranked_slots = [slot for slot, score in slot_scores]

    return ranked_slots

def gbatch_hourly_delta_v(swf_file_name, ren_en_data, output_file_name, system_node_capacity, delta_t_hours=1):
    """
    Greedy scheduler that collects jobs over a delta_t period and schedules
    them at each interval, maximizing individual RE use while respecting
    node capacity and submission order.

    Time is represented in SLOTS (1 slot = delta_t_hours)
    throughout. Jobs submitted within a slot are enqueued and scheduled at
    the next scheduling point.

    Two runtimes are tracked:
    - runtime_slots: ceil to nearest slot, used for capacity tracking
    - runtime_actual: true hours, used for RE calculation (no rounding error)

    Inputs:
    swf_file_name:        path to the SWF workload file
    ren_en_data:          renewable energy dict keyed by integer hour index
    output_file_name:     base name for output SWF files
    system_node_capacity: total nodes available on the system
    delta_t_hours:        scheduling interval in hours (default 1 = hourly)

    Output:
    Writes to:
    output_file_name_work_shown.swf
    output_file_name.swf
    """
    slot_size_s     = int(delta_t_hours * 3600)
    total_slots     = int(168 / delta_t_hours)        # 168hr = 1 week, adjust as needed
    max_delay_slots = int(24 / delta_t_hours)
    print("delta_t_hours =", delta_t_hours)

    # Parse SWF
    swf_jobs = parser(swf_file_name)

    # Convert job times to slots, store actual runtime separately
    i = 0
    for job in swf_jobs:
        submit_s      = int(job["submit"])
        runtime_s     = int(job["run"])
        runtime_hours = runtime_s / 3600
        runtime_slots = int(math.ceil(runtime_hours / delta_t_hours))
        if runtime_slots == 0:
            runtime_slots = 1

        job['submit_slot']     = submit_s // slot_size_s       # floor: don't delay arrival
        job['runtime_slots']   = runtime_slots                  # ceil: conservative for capacity
        job['runtime_actual']  = runtime_s / 3600              # true hours for RE calc
        job['num_nodes']       = int(job["usedProc"])
        job['job_idx'] = i
        i += 1

    # Track busy nodes per slot across the full simulation
    busy_nodes = [0] * total_slots

    # Track pending jobs (submitted but not yet scheduled)
    pending_jobs = []   # list of job dicts, in submission order

    # Final schedule: job index -> assigned start slot
    final_schedule = {}
    not_scheduled = []

    start_time = time.time()

    # ------------------------------------------------------------------
    # Main simulation loop — one iteration per slot
    # ------------------------------------------------------------------
    for current_slot in range(total_slots):

        # Progress logging
        if current_slot % max(1, total_slots // 20) == 0:
            elapsed = time.time() - start_time
            print(f"Progress: slot {current_slot}/{total_slots} "
                  f"({current_slot * delta_t_hours:.1f}h / {total_slots * delta_t_hours:.0f}h) | "
                  f"pending={len(pending_jobs)} scheduled={len(final_schedule)} | "
                  f"elapsed={elapsed:.1f}s")

        # Step 1: Enqueue newly submitted jobs in submission order
        for i, job in enumerate(swf_jobs):
            if job['submit_slot'] <= current_slot and i not in final_schedule and job not in pending_jobs:
                pending_jobs.append(job)

        if not pending_jobs:
            continue

        # Step 2: Greedily schedule each pending job in submission order
        still_pending = []
        for job in pending_jobs:
            # print(f"job['submit_slot'] is {job['submit_slot']}")
            # print(f"max_delay_slots is {max_delay_slots}")
            # print(f"delta_t_hours is {delta_t_hours}")
            ranked_slots = give_best_start_times_delta_t(
                ren_en_data,
                job['runtime_actual'],
                job['submit_slot'],
                total_slots,
                max_delay_slots,
                delta_t_hours,
                int(job['reqProc'])
            )
            # print(f"len(ranked_slots) is {len(ranked_slots)}")

            scheduled = False
            for start_slot in ranked_slots:
                end_slot = start_slot + job['runtime_slots']

                # Check node capacity over the job's runtime (using rounded slots)
                if end_slot > total_slots:
                    continue
                # print(job['num_nodes'])
                capacity_ok = all(
                    busy_nodes[s] + job['num_nodes'] <= system_node_capacity
                    for s in range(start_slot, end_slot)
                )
                # print(f"job[num_nodes] is {job['num_nodes']}")
                # print("max busy nodes:", max(busy_nodes))

                if capacity_ok:
                    # Lock in this start slot
                    for s in range(start_slot, end_slot):
                        busy_nodes[s] += job['num_nodes']
                    job['start_slot'] = start_slot
                    job_idx = int(job['job_idx'])
                    final_schedule[job_idx] = start_slot
                    scheduled = True
                    break

            if not scheduled:
                # No valid slot found — force schedule at submit slot
                print(f"couldnt schedule job {job['id']}")
                print(
                f"job {job['id']} failed | "
                f"submit={job['submit_slot']} "
                f"runtime_slots={job['runtime_slots']} "
                f"nodes={job['num_nodes']} "
                f"candidates={len(ranked_slots)}"
                )
                not_scheduled.append(job['id'])
                start_slot = job['submit_slot']
                end_slot   = min(start_slot + job['runtime_slots'], total_slots)
                for s in range(start_slot, end_slot):
                    busy_nodes[s] += job['num_nodes']
                job['start_slot'] = start_slot
                job_idx = int(job['job_idx'])
                final_schedule[job_idx] = start_slot

        # All jobs either scheduled or force-scheduled — clear pending
        pending_jobs = still_pending

    # ------------------------------------------------------------------
    # Convert start slots back to seconds and update swf_jobs
    # ------------------------------------------------------------------
    for job in swf_jobs:
        job_idx = int(job['job_idx'])
        if job_idx in final_schedule:
            start_slot        = final_schedule[job_idx]
            job["submit"]     = str(int(start_slot * delta_t_hours * 3600))
        
    print(f"max(busy_nodes) is {max(busy_nodes)}" )

    # Reorder by scheduled start time
    swf_jobs_sorted = sorted(swf_jobs, key=lambda x: int(x['submit']))

    # Write output SWF files
    if not output_file_name:
        return final_schedule
    else:
        output_file        = output_file_name + "_work_shown.swf"
        output_file_1      = output_file_name + ".swf"
        keys = list(ren_en_data.keys())
        # print(len(final_schedule), "scheduled jobs")
        # print(len(swf_jobs), "total jobs")
        dict_sched = {}

        for job in swf_jobs_sorted:
            dict_sched[int(job['job_idx'])] = int(job['submit']) // 3600
        # print(dict_sched)
        print(f"not_scheduled is {len(not_scheduled)}")
        print(f"not_scheduled is {not_scheduled}")
        with open(output_file, "w") as f_out, open(output_file_1, "w") as f_out_1:
            f_out.writelines(prequel)
            f_out_1.writelines(prequel)
            index = 1
            for job_dict in swf_jobs_sorted:
                f_out.write(f"   {index}    ")
                f_out_1.write(f"   {index}    ")
                index += 1
                for key in keys_swf:
                    f_out.write(job_dict[key] + "    ")
                    if key != "id":
                        f_out_1.write(job_dict[key] + "    ")
                f_out.write("\n")
                f_out_1.write("\n")

    print(f"\nTotal jobs scheduled: {len(final_schedule)}")
    print(f"Total time: {time.time() - start_time:.1f}s")

# example call: 

swf_file_name = "swf_files/my_test_large_uniform.swf" # REPLACE w the unmodified job log to be reordered
ren_en_data = jan_26_27_26_data_forecast
output_file_name = "swf_files/greedy_large_test_output" # REPLACE w the desired name of the output schedule
system_node_capacity = 100
gbatch_hourly_delta_v(swf_file_name, ren_en_data,output_file_name, system_node_capacity)
