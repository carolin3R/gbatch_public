import re
def parse_log_events(logfile, excluded_nodes=[]):
    """
    Helper function that that parses the logfile schedules for:
    1. submit times of each job
    2. start times of each job
    3. finish times of each job
    Inputs:
    1. filename of a schedule
    Outputs:
    1. list of submit, start, and run times indexed by job

    ** a list of excluded_nodes could be passed in and these nodes will 
    not appear in the outputs
    """
    submit_times = {}
    start_times = {}
    end_times = {}

    with open(logfile, "r") as f:
        lines = f.readlines()

    current_time = 0.0
    added_time = 0
    print(logfile)

    # MUST CHANGE - ADDED_TIME
    # added_time is the time the first job is scheduled for in the SWF 
    # corresponding to this sched_txt_files
    if logfile == "sched_txt_files/modified_schedule_100.txt":
        added_time = 50400

    print(added_time)
    for line in lines:
        line = line.strip()
    
        time_match = re.match(r"Time:\s*([\d.]+)", line)
        if time_match:
            current_time = float(time_match.group(1)) + added_time

        submit_match = re.match(r"\[Submit\]\s+(\d+)", line)
        start_match = re.match(r"\[Start\]\s+(\d+)", line)
        finish_match = re.match(r"\[Finish\]\s+(\d+)", line)

        if submit_match:
            job_id = int(submit_match.group(1))
            if job_id not in excluded_nodes:
                submit_times[job_id] = current_time

        if start_match:
            job_id = int(start_match.group(1))
            if job_id not in excluded_nodes:
                start_times[job_id] = current_time

        if finish_match:
            job_id = int(finish_match.group(1))
            if job_id not in excluded_nodes:
                end_times[job_id] = current_time
            

    return submit_times, start_times, end_times, added_time

def scrape_job_reorder_list(filename):
    """
    Scrape the job id reordering from a *_work_shown.swf file
    Needed for visualization, power, and wait time calcs

    Note: Only scrapes for jobs with non-zero runtimes

    Inputs:
    1. filename of the *_work_shown.swf file
    """
    with open(filename, "r") as f:
        job_ids = []
        zero_runtime_jobs = []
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
                jobid = int(parts[1])   # job id
                runtime = int(parts[4])   # runtime
                
                # Only add if runtime is not zero
                if runtime != 0:
                    job_ids.append(jobid)
                else:
                    zero_runtime_jobs.append(jobid)

            except ValueError:
                continue

    return job_ids

# input to this function is a *_work_shown.swf file 
# print will print the re-ordering used in power calculations later
# example call:
# print(scrape_job_reorder_list("swf_files/c_d2_full_f_work_shown.swf"))
