from greedy_gbatch import calculate_re_at_starttime_accurate, give_best_start_times_delta_t, gbatch_hourly_delta_v
from gurobi_gbatch import gbatch_real_with_delay_delta_t_v
fake_re_basic = {
    "1": 5,
    "2": 6,
    "3": 7,
    "4": 8,
    "5": 9,
    "6": 10,
    "7": 11,
    "8": 12,
}
small_example_data = {
    '1': 2,
    '2': 2,
    '3': 2,
    '4': 6,
    '5': 6,
    '6': 6,
    '7': 8,
    '8': 8,
    '9': 8,
    '10': 2,
}

small_example_data_2 = {
    '1': 2,
    '2': 2,
    '3': 2,
    '4': 6,
    '5': 6,
    '6': 6,
    '7': 8,
    '8': 8,
    '9': 9,
    '10': 2,
}

small_example_data_3 = {
    '1': 2,
    '2': 2,
    '3': 2,
    '4': 6,
    '5': 6,
    '6': 6,
    '7': 8,
    '8': 8,
    '9': 9,
    '10': 2,
    '11': 5,
    '12': 6,
    '13': 6,
    '14': 5,
    '15': 6,
    '16': 6,
    '17': 5,
    '18': 6,
    '19': 6,
    '20': 5,
    '21': 6,
    '22': 6,
    '23': 6,
    '24': 6,
    '25': 6,
    '26': 100,
}

small_example_data_3_5 = {
    '1': 2,
    '2': 2,
    '3': 2,
    '4': 6,
    '5': 6,
    '6': 6,
    '7': 8,
    '8': 8,
    '9': 9,
    '10': 2,
    '11': 5,
    '12': 6,
    '13': 6,
    '14': 5,
    '15': 6,
    '16': 6,
    '17': 5,
    '18': 6,
    '19': 6,
    '20': 5,
    '21': 6,
    '22': 6,
    '23': 6,
    '24': 6,
    '25': 100,
}

small_example_data_4 = {
    '1': 2,
    '2': 2,
    '3': 2,
    '4': 6,
    '5': 6,
    '6': 6,
    '7': 8,
    '8': 8,
    '9': 9,
    '10': 2,
    '11': 5,
    '12': 6,
    '13': 6,
    '14': 7,
    '15': 15,
    '16': 6,
    '17': 5,
    '18': 6,
    '19': 6,
    '20': 5,
    '21': 6,
    '22': 6,
    '23': 6,
    '24': 8,
    '25': 8,
}
small_example_data_5 = {
    '1': 2,
    '2': 2,
    '3': 2,
    '4': 6,
    '5': 6,
    '6': 6,
    '7': 8,
    '8': 8,
    '9': 8,
    '10': 6,
}

def test_calculate_re_at_starttime_accurate():
    """
    This test tests a helper function used in both the greedy and convex schedulers. 
    """
    num_failed = 0
    # test basic : runtime = 1 hour start = 0 power = 1
    # expected = result = 11
    expected = 5
    result  = calculate_re_at_starttime_accurate(fake_re_basic, 1, 0, 1)
    if (result != expected):
        print(f"test basic failed! {result} != {expected}")
        num_failed += 1

    # test fractional runtime : runtime = 2.5 start = 4 power = 1
    expected = 9 + 10 + 11/2
    result  = calculate_re_at_starttime_accurate(fake_re_basic, 2.5, 4, 1)
    if (result != expected):
        print(f"test fractional runtime failed! {result} != {expected}")
        num_failed += 1
    
    print(f"Finished testing test_calculate_re_at_starttime_accurate \nNumber of tests failed {num_failed}")


def test_give_best_start_times_delta_t():
    num_failed = 0

    # test basic 1 hour runtime submitted at the first hour
    expected = [7, 6, 5, 4, 3, 2, 1]
    runtime_actual_hours = 1
    submit_slot = 0
    total_slots = 8
    max_delay_slots = len(fake_re_basic)
    delta_t_hours = 1
    power = 1
    result = give_best_start_times_delta_t(fake_re_basic, runtime_actual_hours, submit_slot, total_slots, max_delay_slots, delta_t_hours, power)
    i = 0
    err = False
    for item in expected:
        if (item != result[i]):
            print(f"test basic give best start times failed! {result} != {expected}")
            err = True
        i += 1
    if err:
        num_failed +=1

    # test basic 1 hour runtime submitted at the last hour 
    expected = [7]
    runtime_actual_hours = 1
    submit_slot = 7
    total_slots = 8
    max_delay_slots = len(fake_re_basic)
    delta_t_hours = 1
    power = 1
    result = give_best_start_times_delta_t(fake_re_basic, runtime_actual_hours, submit_slot, total_slots, max_delay_slots, delta_t_hours, power)
    i = 0
    err = False
    for item in expected:
        if (item != result[i]):
            print(f"test basic 1 give best start times failed! {result} != {expected}")
            err = True
        i += 1
    if err:
        num_failed +=1
    
    print(f"Finished testing test_give_best_start_times_delta_t \nNumber of tests failed {num_failed}")


def test_gbatch_hourly_delta_v():
    num_failed = 0
    # test 1 - plenty of system cap
    swf_file_name = "swf_files/test1_greedy.swf"
    ren_en_data = small_example_data
    output_file_name = None
    system_node_capacity = 100
    expected = {0: 6, 3: 6, 1: 6, 4: 6, 2: 6}
    result = gbatch_hourly_delta_v(swf_file_name, ren_en_data, output_file_name, system_node_capacity)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test basic 1 gbatch hourly delta v failed! {result} != {expected}")
            err = True
    if err:
        num_failed += 1

    # test 2 - not enough system cap 
    swf_file_name = "swf_files/test2_greedy.swf"
    ren_en_data = small_example_data_2
    output_file_name = None
    system_node_capacity = 100
    expected = {0: 8, 1: 8, 2: 6}
    result = gbatch_hourly_delta_v(swf_file_name, ren_en_data, output_file_name, system_node_capacity)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test basic 2 gbatch hourly delta v failed! {result} != {expected}")
            err = True
    if err:
        num_failed += 1

    # test 3 - 24 hr max delay check
    swf_file_name = "swf_files/test3_greedy.swf"
    ren_en_data = small_example_data_3
    output_file_name = None
    system_node_capacity = 100
    expected = {0:8}
    result = gbatch_hourly_delta_v(swf_file_name, ren_en_data, output_file_name, system_node_capacity)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test 3 max delay check for gbatch hourly delta v failed! {result} != {expected}")
            err = True
    if err:
        num_failed += 1

    # test 4 - 24 hr max delay check
    swf_file_name = "swf_files/test3_greedy.swf"
    ren_en_data = small_example_data_3_5
    output_file_name = None
    system_node_capacity = 100
    expected = {0:24}
    result = gbatch_hourly_delta_v(swf_file_name, ren_en_data, output_file_name, system_node_capacity)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test 4 max delay check for gbatch hourly delta v failed! {result} != {expected}")
            err = True
    if err:
        num_failed += 1
    
    # test 5 - 2 jobs, early prioritized
    swf_file_name = "swf_files/test5_greedy.swf"
    ren_en_data = small_example_data_4
    output_file_name = None
    system_node_capacity = 100
    expected = {0:14, 1:23}
    result = gbatch_hourly_delta_v(swf_file_name, ren_en_data, output_file_name, system_node_capacity)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test 5 early prioritized for gbatch hourly delta v failed! {result} != {expected}")
            err = True
    if err:
        num_failed += 1

    print(f"Finished testing test_gbatch_hourly_delta_v \nNumber of tests failed {num_failed}")


def test_gbatch_real_with_delay_delta_t_v():
    '''
    settings for gurobi_gbatch.py in case they change due to running experiments
    delay_weight = 0.5
    MAX_JOBS    = 6
    MAX_TIME    = 24   # slots (= hours when delta_t_hours=1); covers 24h delay + 100h max runtime
    MAX_NODES   = 100
    '''
    delay_weight = 1
    num_failed = 0
    # test 1 - plenty of system cap
    swf_file_name = "swf_files/test1_greedy.swf"
    ren_en_data = small_example_data
    max_nodes = 100 
    num_hours = len(small_example_data)
    output_file_name = None
    expected = {0: 6, 3: 6, 1: 6, 4: 6, 2: 6}
    result, re = gbatch_real_with_delay_delta_t_v(swf_file_name, ren_en_data, num_hours, output_file_name, delay_weight,delta_t_hours=1)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test basic 1 gbatch gurobi delta t failed! {result} != {expected}")
            err = True
    if err:
        num_failed += 1

    # test 2 - not enough system cap 
    swf_file_name = "swf_files/test2_gopt.swf"
    ren_en_data = small_example_data_2
    output_file_name = None
    max_nodes = 100 
    expected = {0: 6, 1: 7, 2: 8} 
    result, re = gbatch_real_with_delay_delta_t_v(swf_file_name, ren_en_data, num_hours, output_file_name, delay_weight, delta_t_hours=1)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test basic 2 gbatch gurobi delta t failed! {result} != {expected}")
            err = True
    if err:
        num_failed += 1

    # test 3 - 24 hr max delay check
    swf_file_name = "swf_files/test3_greedy.swf"
    ren_en_data = small_example_data_3
    output_file_name = None
    max_nodes = 100 
    expected = {0:8}
    result, re = gbatch_real_with_delay_delta_t_v(swf_file_name, ren_en_data, num_hours, output_file_name, delay_weight, delta_t_hours=1)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test 3 max delay check for gbatch gurobi delta t failed! {result} != {expected}")
            err = True
    if err:
        num_failed += 1

    # test 4 - 24 hr max delay check
    swf_file_name = "swf_files/test3_greedy.swf"
    ren_en_data = small_example_data_3_5
    output_file_name = None
    max_nodes = 100 
    expected = {0:24}
    num_hours = 25
    result, re = gbatch_real_with_delay_delta_t_v(swf_file_name, ren_en_data, num_hours, output_file_name, delay_weight, delta_t_hours=1)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test 4 max delay check for gbatch gurobi delta t failed! {result} != {expected}")
            err = True
    if err:
        num_failed += 1

    # test 5 - 2 jobs, early prioritized
    swf_file_name = "swf_files/test5_greedy.swf"
    ren_en_data = small_example_data_4
    output_file_name = None
    max_nodes = 100 
    num_hours = 25
    expected = {0:14, 1:23}
    result, re = gbatch_real_with_delay_delta_t_v(swf_file_name, ren_en_data, num_hours, output_file_name, delay_weight, delta_t_hours=1)
    err = False
    for key, val in expected.items():
        if (result[key] != val):
            print(f"test 5 early prioritized for gbatch gurobi delta t failed!{result} != {expected}")
            err = True
    if err:
        num_failed += 1
    
    print(f"Finished testing test_gbatch_real_with_delay_delta_t_v \nNumber of tests failed {num_failed}")


#gbatch_real_with_delay_delta_t_v(swf_file_name, max_nodes, ren_en, num_hours, output_file_name, delta_t_hours=1)
def run_tests(greedy, convex, both):
    if both:
        test_calculate_re_at_starttime_accurate()
    if greedy: 
        test_give_best_start_times_delta_t()
        test_gbatch_hourly_delta_v()
    if convex:
        test_gbatch_real_with_delay_delta_t_v()
both = True
greedy = True
convex = True
run_tests(greedy, convex, both)