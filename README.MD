# Overview
This repository contains:
- Two job schedulers used in a senior thesis  
- An example swf file with a synthetic job log in it
- An example power json file
- Evaluation scripts  
- Plotting scripts  

---

# Workflow

SWF_FILE -> gbatch -> SWF_FILE -> CQSIM* -> Evaluation 

**Notes:**
- *CQSIM was used as the job simulator (open source, available on GitHub)*  
- **Step 0:** Create an `SWF_FILE` from real or synthetic job log data  

---

# Repository Structure

## Core Files
- `common.py` – Helper functions used across the repo  
- `eval_common.py` – Helper functions for evaluation scripts  
- `greedy_gbatch.py` – Greedy online context-aware scheduler  
- `gurobi_gbatch.py` – Convex optimization context-aware scheduler  
- `plot.py` – Plotting functions for `sched_text` files  
- `power.py` – Power evaluation functions  
- `re_data.py` – Renewable energy dictionaries  
- `tests.py` – Tests for schedulers and helper functions 
- `wait_time.py` – Wait time calculations   

---

## SWF Files
- `swf_files/my_test_large_uniform.swf`  
  Synthetic test log where one large job is submitted every hour for 24 hours  

---

# Workflows

## Using the Della Job Log with the Gurobi Scheduler
0. Obtain a Gurobi academic license  
1. Call `gbatch_real_with_delay_delta_t_v()` to generate a schedule (JSON)  
2. Call `print_schedule()` to convert to SWF format  
3. Run the job in CQSIM  
4. Copy/paste the generated schedule into `sched_files/`  
5. Run wait time, graphing, or power analysis  

---

## Using the Della Job Log with the Greedy Scheduler
1. Call `gbatch_hourly_delta_v()` to generate a schedule (SWF)  
2. Run the job in CQSIM  
3. Copy/paste the generated schedule into `sched_files/`  
4. Run wait time, graphing, or power analysis  

---

# Running a Job in CQSIM
1. Add your SWF file to `data/InputFiles` in the CQSIM project  
2. Navigate to the `src/` directory  
3. Run:
```bash
python cqsim.py -j your_file.swf -n your_file.swf > your_out_file.txt
```
Note: if you are reading a large job log, add --read YOUR_JOB_LOG_SIZE to this line

---
## Design Notes / Iterations

This repo represents the clean, final version of the code used in the thesis, thus a lot of the 
design iterations are left out. Some investigations that are not included in this code are:

- Both schedulers initially only worked with logs where job was submitted on the hour. Later, the code was modified to collect all jobs submitted within an hour to a job pool. 
- Both schedulers initially used knowledge of all jobs in a job log at the time of scheduling, but later moved to a rolling window approach. 
- Initially, the greedy scheduler did not consider capacity, but this underutilized the renewable energy curve, so a capacity check was added. 
- Investigated greedy by size scheduling, but initial results didn't show much promise on the synthetic data, so these schedulers were not implemented with more advanced features like job pooling and the rolling window approach. 
- Implemented the convex scheduler in CVXPy, but ran into long compile/runtime issues, so switched to Gurobipy. The idea for including a delay penalty was also a design iteration. 

---
## Notes on collecting job logs and power data from Slurm on the HPCRC cluster

To get a job log from Slurm over a time period from PUT_START_HERE to PUT_END_HERE, ssh into the cluster, and run 

```bash
export SLURM_TIME_FORMAT=%s
sacct -X -a -S PUT_START_HERE -E PUT_END_HERE -o jobidraw,start,end,elapsedraw,partition,alloctres%60 | grep gres/gpu=
```

To get the power data, see this link from the [Jobstats](https://princetonuniversity.github.io/jobstats/setup/summaries/) page 

---
# Running the tests
To run the tests, run this line: 

```bash
python tests.py
```

---
# Python packages to install
These need to be installed before running the workflow
- matpltlib
- gurobipy
- numpy