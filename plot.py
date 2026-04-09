from re_data import week_long_real_re_2026, week_long_forecast_re_2026, jan_26_27_26_data_forecast
from eval_common import parse_log_events, scrape_job_reorder_list
import json
import math 
from common import calculate_re_at_starttime_accurate, smaller_parser_slots, parser
import matplotlib.pyplot as plt
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from collections import defaultdict

def plot_system_power_over_time(
    sched_logfile,
    power_json_path,
    ren_en,
    re_order_list,
    nodes
):
    """
    Plots total power of a schedule in MW over time in hours, shaded by
    the renewable percentage of the grid during a given hour.

    Inputs:
    sched_logfile: path to the schedule txt file
    power_json_path: path to the power data json
    ren_en: dict of renewable energy values of each hour
    re_order_list: list of reordered jobs 
    nodes: reqNodes per job 

    Outputs:
    Plot
    """
    # Parse log (new schedule)
    submit_times, start_times, end_times, added_time = parse_log_events(
        sched_logfile
    )

    # Load power data (original job order)
    with open(power_json_path, "r") as f:
        power_data = json.load(f)

    power_lists = list(power_data.values())

    # Find the full time range in hours
    valid_ends = [e for e in end_times if e is not None]
    max_hour = math.ceil(max(valid_ends) / 3600.0)
    min_hour = math.floor(min(s for s in start_times if s is not None) / 3600.0)
    # Accumulators per hour bucket
    hourly_total_power    = defaultdict(float)
    hourly_renewable_power = defaultdict(float)

    for i in range(len(start_times)):
        start = start_times[i]
        end   = end_times[i]

        if start is None or end is None:
            continue

        old_job_index = re_order_list[i] - 1
        if old_job_index < 0 or old_job_index >= len(power_lists):
            continue

        job_powers   = power_lists[old_job_index]
        current_time = start / 3600.0

        for p in job_powers:
            hour_bucket = int(current_time)
            num_nodes = nodes[i]

            hourly_total_power[hour_bucket] += p* num_nodes

            re = calculate_re_at_starttime_accurate(
                ren_en,
                1.0,
                current_time,
                p,
                num_nodes
            )
            hourly_renewable_power[hour_bucket] += re

            current_time += 1.0

    # Build sorted arrays for plotting
    hours = sorted(hourly_total_power.keys())

    min_hour_offset = min(hours)
    relative_hours  = [h - min_hour_offset for h in hours]

    # mW → MW
    total_powers = [hourly_total_power[h] / 1e9 for h in hours]

    # Color by available renewable energy from ren_en
    ren_en_values  = list(ren_en.values())
    re_grid_values = [ren_en_values[h % len(ren_en_values)] for h in hours]
    re_min, re_max = min(re_grid_values), max(re_grid_values)

    colors = []
    for re_grid in re_grid_values:
        fraction = (re_grid - re_min) / (re_max - re_min) if re_max > re_min else 0.5
        r = int(144 * (1 - fraction))
        g = int(238 - 138 * fraction)
        b = int(144 * (1 - fraction))
        colors.append(f"#{r:02x}{g:02x}{b:02x}")

    # fig, ax = plt.subplots(figsize=(14, 5))
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.bar(relative_hours, total_powers, color=colors, width=1.0, edgecolor="none")

    # Colorbar
    cmap = mcolors.LinearSegmentedColormap.from_list("re_green", ["#90ee90", "#006400"])
    sm   = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(vmin=re_min, vmax=re_max))
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax)
    cbar.set_label("Renewable Energy Percent On Grid", fontsize=11)

    ax.set_xlabel("Time (hours)", fontsize=12)
    ax.set_ylabel("Total Power (MW)", fontsize=12)
    ax.set_title("Convex-Scheduled (Delay Weight = 1e-2) RE Power Usage Colored by Renewable Energy Percentage Available on the Grid", fontsize=13)
    ax.set_xlim(-1, max(relative_hours) + 1)
    ax.set_xticks(range(0, max(relative_hours) + 1, 8))
    print("Num bars:", len(hours))
    print("Min/Max hour:", min(hours), max(hours))
    plt.tight_layout(pad=1.5)
    plt.show()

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
job_reorder_list = scrape_job_reorder_list("swf_files/convex_large_test_output_work_shown.swf")

# this function returns the number of nodes for each job in the swf file in order of job submission
nodes = find_num_nodes("swf_files/convex_large_test_output.swf")

plot_system_power_over_time(
    sched_logfile,
    power_json_path,
    ren_en,
    job_reorder_list,
    nodes)