import math

keys_swf = ["id", "submit", "wait", "run", "usedProc", "usedAveCPU", "usedMem", "reqProc", "reqTime", "reqMem", "status", "userID", "groupID", "num_exe", "num_queue", "num_part", "prec_job", "thinkTime"]

def smaller_parser_slots(swf_jobs, slot_size_s):
    """
    Helper function that returns a smaller job info dictionary
    with keys:
    - id, submit, runtime, runtime_actual, nodes, power

    Inputs:
    1. swf_jobs: dictionary of job info with keys_swf keys
    2. slot_size_s: number of slots per hour

    Outputs:
    compact_job_info: smaller job info dict
    """
    compact_job_info = []
    for dict_entry in swf_jobs:
        submit_s  = int(dict_entry["submit"])
        runtime_s = int(dict_entry["run"])
        # round up to avoid undercounting node requirements
        runtime_slots = math.ceil(runtime_s / slot_size_s)
        if runtime_slots == 0: runtime_slots = 1

        compact_job_info.append({
            'id':             int(dict_entry["id"]),
            'submit':         submit_s // slot_size_s,
            'runtime':        runtime_slots,
            'runtime_actual': runtime_s / 3600,
            'nodes':          int(dict_entry["usedProc"]),
            'power':          int(dict_entry["usedProc"]), 
        })
    return compact_job_info

def parser(swf_file_name):
    """
    Parses an SWF file for job info

    Inputs:
    swf_file_name: path to SWF file

    Outputs: 
    parsed_swf: dictionary of job info (keys = keys_swf)
    """
    keys_swf = ["id", "submit", "wait", "run", "usedProc", "usedAveCPU", "usedMem", "reqProc", "reqTime", "reqMem", "status", "userID", "groupID", "num_exe", "num_queue", "num_part", "prec_job", "thinkTime"]
    parsed_swf = []
    with open(swf_file_name) as f_in:
        for line in f_in:
            if line.startswith(";") or not line.strip(): continue
            values = line.split()
            parsed_swf.append(dict(zip(keys_swf, values)))
    return parsed_swf

def calculate_re_at_starttime_accurate(ren_en, runtime, start, power, nodes=1):
    """
    Calculates the renewable energy for a job starting at start time = start

    Inputs:
    1. ren_en: a dict of RE data
    2. runtime: time in hours
    3. start: start time of the job in hours
    4. power: hourly power per nodes
    5. nodes: number of nodes

    Outputs:
    total_re: total MWh of renewable energy expected to be consumed
    """
    perc_renewable_list = list(ren_en.values())
    total_re = 0.0
    remaining = runtime
    current = start
    while remaining > 0:
        hour_idx = int(current)
        if hour_idx >= len(perc_renewable_list): break
        fraction = min(1.0 - (current - hour_idx), remaining)
        total_re += power * perc_renewable_list[hour_idx] * fraction * nodes
        current += fraction
        remaining -= fraction
    return total_re


# CHANGE all *** fields to match the job log info
prequel = [
    "; Version: 2.2\n",
    "; HPCRC\n",
    "; Installation: Princeton, NJ\n",
    "; Acknowledge: anonymous\n",
    "; Conversion: ***NAME DATE\n",
    "; MaxJobs: 10\n",
    "; MaxRecords: 10\n",
    "; Preemption: No\n",
    "; UnixStartTime: ***REPLACE W UNIX START TIME\n",
    "; TimeZoneString: America/New_York\n",
    "; StartTime: ***REPLACE W DATE\n",
    "; EndTime:   ***REPLACE W DATE\n",
    "; MaxNodes: 1326\n",
    "; MaxProcs: 1326\n",
    "; Note: uses the EASY scheduler\n"]