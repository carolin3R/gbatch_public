from eval_common import parse_log_events, scrape_job_reorder_list
from re_data import jan_26_27_26_data_forecast

def parse_wait_times_new(original_swf, modified_schedule, re_order_list):
    """
    Calculates the average hourly wait time for a reordered job log.

    Inputs:
    original_swf: job log containing the original order of job submissions
    modified_schedule: re-ordered job schedule
    re_order_list: list relating the new sorted order of the schedule to the original
    job log
    Outputs:
    average_wait_time: average wait time in hours for all of the jobs
    """
    wait_time = 0
    original_start_map = []
    # make the original submit map
    with open(original_swf, "r") as f:
        for _, line in enumerate(f, 1):
            line = line.strip()

            # Skip headers and empty lines
            if not line or line.startswith(";"):
                continue

            parts = line.split()

            # Need at least 4 columns now
            if len(parts) < 4:
                continue
            
            try:
                original_start_map.append(int(parts[1]))
            except ValueError:
                continue
    _, new_start_times, _, _ = parse_log_events(modified_schedule, [])

    for i in range(0, len(new_start_times)):
        old_job_index = re_order_list[i] - 1
        old_job_start = original_start_map[old_job_index]
        new_start = new_start_times[i]
        wait_time += (new_start - old_job_start) / 3600

    print(f"average wait time is {wait_time/len(new_start_times)} hrs")

ren_en = jan_26_27_26_data_forecast
# ren_en = week_long_forecast_re_2026 

original_swf = "swf_files/my_test_large_uniform.swf"
modified_schedule = "sched_files/convex_large_test_output.txt"

# input to this function is a *_work_shown.swf file 
# print will print the re-ordering used in power calculations later
re_order_list = scrape_job_reorder_list("swf_files/convex_large_test_output_work_shown.swf")
parse_wait_times_new(original_swf, modified_schedule, re_order_list)