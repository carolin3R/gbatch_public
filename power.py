from re_data import week_long_real_re_2026, week_long_forecast_re_2026, jan_26_27_26_data_forecast
from eval_common import parse_log_events, scrape_job_reorder_list
import json
import math 
from common import calculate_re_at_starttime_accurate, smaller_parser_slots, parser

def compute_total_and_renewable_energy(
    sched_logfile,
    power_json_path,
    ren_en,
    re_order_list,
    nodes
):
    """
    Calculates the total expected renewable energy consumed by the job log.

    Inputs:
    sched_logfile: path to the schedule txt file
    power_json_path: path to the power data json
    ren_en: dict of renewable energy values of each hour
    re_order_list: list of reordered jobs 
    nodes: reqNodes per job 

    Output:
    total_energy, renewable_energy: amount of total and renewable energy used by the 
    job log
    """
    # Parse log (new schedule)
    submit_times, start_times, end_times, added_time = parse_log_events(
        sched_logfile
    )
    smaller = 0
    larger = 0
    first = 0
    # Load power data (original job order)
    with open(power_json_path, "r") as f:
        power_data = json.load(f)

    # Preserve order → corresponds to ORIGINAL job indices
    power_lists = list(power_data.values())

    total_energy = 0.0
    renewable_energy = 0.0

    for i in range(len(start_times)):
        start = start_times[i]
        end = end_times[i]

        if start is None or end is None:
            continue

        # Map new job index → original job index
        old_job_index = re_order_list[i] - 1

        if old_job_index < 0 or old_job_index >= len(power_lists):
            continue  # safety check

        job_powers = power_lists[old_job_index]

        runtime = (end - start) / 3600.0  # seconds → hours

        # --- Total energy ---
        num_nodes = nodes[i]
        job_total_energy = sum(job_powers) * num_nodes

        # --- Renewable energy (more accurate per-hour version) ---
        job_renewable_energy = 0.0
        current_time = start / 3600.0


        if (len(job_powers) < math.ceil(runtime)):
            smaller += 1
            if (first == 0):
                print(f"len(job_powers) {len(job_powers)}")
                print(f"job_powers {job_powers}")
                print(f"runtime is {(end - start)}")
                print(f"runtime {math.ceil(runtime)}")
                print(f"old_job_index {old_job_index}")
                print(f"i {i}")
                first += 1
        if (len(job_powers) > math.ceil(runtime)):
            larger += 1

        # DUBUG print statment
        # if (i < 5):
        #     print(f"len(job_powers) {len(job_powers)}")
        #     print(f"job_powers {job_powers}")
        #     print(f"runtime {math.ceil(runtime)}")
        #     print(f"len(job_powers) != math.ceil(runtime) {len(job_powers) != math.ceil(runtime)}")
        #     i+= 1

        for p in job_powers:
            job_renewable_energy += calculate_re_at_starttime_accurate(
                ren_en,
                1.0,                # 1 hour chunk
                current_time,
                p,
                num_nodes
            )
            current_time += 1.0

        total_energy += job_total_energy
        renewable_energy += job_renewable_energy
    # debug print statements
    # print(f"smaller {smaller}")
    # print(f"larger {larger}")
    print(len(re_order_list))
    print(len(start_times))
    return total_energy, renewable_energy


def find_num_nodes(swf_filename):
    """
    Returns the requested nodes for a given job
    """
    jobs = parser(swf_filename)
    small_jobs = smaller_parser_slots(jobs, 1)
    nodes = []
    for job in small_jobs:
        if (job["runtime"] != "0"):
            nodes.append(job["nodes"])
    print(f"len(power) is {len(nodes)}")
    return nodes



sched_logfile = "sched_files/convex_large_test_output.txt"
power_json_path = "data/fake_power_json.json"

ren_en = jan_26_27_26_data_forecast
# ren_en = week_long_forecast_re_2026 

# input to this function is a *_work_shown.swf file 
# print will print the re-ordering used in power calculations later
re_order_list = scrape_job_reorder_list("swf_files/convex_large_test_output_work_shown.swf")

# this function returns the number of nodes for each job in the swf file in order of job submission
nodes = find_num_nodes("swf_files/convex_large_test_output.swf")

_, renewable_energy = compute_total_and_renewable_energy(sched_logfile, power_json_path, ren_en, re_order_list, nodes)

mw_renewable = (renewable_energy/1000)*1e-6

print(f"Renewable energy = {renewable_energy/1000} Wh")
print(f"Renewable energy = {mw_renewable} MWh")