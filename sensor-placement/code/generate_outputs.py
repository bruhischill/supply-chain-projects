#!/usr/bin/env python3
"""Compute greedy and ILP set-cover solutions and write outputs/ CSVs.
Writes:
 - outputs/greedy_chosen_sensors.csv (sensor_index_0based,sensor_index_1based)
 - outputs/ilp_chosen_sensors.csv (sensor_index_0based,sensor_index_1based)
 - outputs/ilp_sensor_covers.csv (sensor_index, sensor_index_1based, covered_pipes_1based_semicolon_sep)
 - outputs/summary.csv (interpretation, num_sensors, num_pipes, greedy_count, ilp_count or note)

Assumes CSV at ../csv/Detection_Matrix.csv and outputs/ dir exists at repo root.
"""
import csv
import os
from time import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CSV_PATH = os.path.join(ROOT, 'csv', 'Detection_Matrix.csv')
OUT_DIR = os.path.join(ROOT, 'outputs')

os.makedirs(OUT_DIR, exist_ok=True)


def read_matrix(path):
    rows = []
    with open(path, 'r') as f:
        reader = csv.reader(f)
        for r in reader:
            if len(r) == 0:
                continue
            rows.append([1 if cell.strip() == '1' else 0 for cell in r])
    return rows


def build_sensor_sets_from_columns(matrix):
    # interpret columns as sensors, rows as pipes
    num_pipes = len(matrix)
    num_sensors = len(matrix[0]) if num_pipes>0 else 0
    sensors = [set() for _ in range(num_sensors)]
    for i, row in enumerate(matrix):
        for j, val in enumerate(row):
            if val == 1:
                sensors[j].add(i)
    return sensors, num_pipes, num_sensors


def greedy_cover_sensors(sensors, num_pipes):
    uncovered = set(range(num_pipes))
    chosen = []
    remaining = set(range(len(sensors)))
    while uncovered:
        best_idx = None
        best_cov = set()
        for j in remaining:
            cov = sensors[j] & uncovered
            if len(cov) > len(best_cov):
                best_cov = cov
                best_idx = j
        if best_idx is None or len(best_cov) == 0:
            break
        chosen.append(best_idx)
        uncovered -= best_cov
        remaining.remove(best_idx)
    return chosen, uncovered


def run_ilp(sensors, num_pipes, time_limit=300):
    try:
        import pulp
    except Exception:
        return None, 'pulp-not-installed'
    # check every pipe has at least one covering sensor
    for j in range(num_pipes):
        if not any((j in s) for s in sensors):
            return None, f'pipe_{j}_uncovered'
    prob = pulp.LpProblem('set_cover', pulp.LpMinimize)
    x = [pulp.LpVariable(f'x_{i}', cat='Binary') for i in range(len(sensors))]
    prob += pulp.lpSum(x)
    for j in range(num_pipes):
        covering = [i for i, s in enumerate(sensors) if j in s]
        prob += pulp.lpSum([x[i] for i in covering]) >= 1
    solver = pulp.PULP_CBC_CMD(msg=0, timeLimit=time_limit)
    start = time()
    res = prob.solve(solver)
    dur = time() - start
    status = pulp.LpStatus[prob.status]
    if status not in ('Optimal', 'Integer Feasible'):
        return None, f'solver-status-{status}'
    chosen = [i for i, var in enumerate(x) if var.value() >= 0.5]
    return {'chosen': chosen, 'status': status, 'time': dur}, None


def write_csv_chosen(path, chosen):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['sensor_index_0based', 'sensor_index_1based'])
        for i in chosen:
            w.writerow([i, i+1])


def write_sensor_covers(path, sensors, chosen):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['sensor_index_0based', 'sensor_index_1based', 'covered_pipes_1based_semicolon'])
        for i in chosen:
            pipes = sorted(list(sensors[i]))
            pipes_1based = [str(p+1) for p in pipes]
            w.writerow([i, i+1, ';'.join(pipes_1based)])


def main():
    print('Reading', CSV_PATH)
    matrix = read_matrix(CSV_PATH)
    if not matrix:
        print('Empty matrix')
        return
    sensors, num_pipes, num_sensors = build_sensor_sets_from_columns(matrix)
    print(f'interpreting columns as sensors: sensors={num_sensors}, pipes={num_pipes}')

    # greedy
    chosen_greedy, uncovered = greedy_cover_sensors(sensors, num_pipes)
    write_csv_chosen(os.path.join(OUT_DIR, 'greedy_chosen_sensors.csv'), chosen_greedy)
    write_sensor_covers(os.path.join(OUT_DIR, 'greedy_sensor_covers.csv'), sensors, chosen_greedy)

    # ILP
    ilp_res, ilp_err = run_ilp(sensors, num_pipes)
    if ilp_err:
        # write a summary noting ILP failure
        with open(os.path.join(OUT_DIR, 'summary.csv'), 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['interpretation', 'num_sensors', 'num_pipes', 'greedy_count', 'ilp_status', 'ilp_count_or_note'])
            w.writerow(['columns_as_sensors', num_sensors, num_pipes, len(chosen_greedy), ilp_err, 'n/a'])
        print('ILP not run or failed:', ilp_err)
    else:
        chosen_ilp = ilp_res['chosen']
        write_csv_chosen(os.path.join(OUT_DIR, 'ilp_chosen_sensors.csv'), chosen_ilp)
        write_sensor_covers(os.path.join(OUT_DIR, 'ilp_sensor_covers.csv'), sensors, chosen_ilp)
        with open(os.path.join(OUT_DIR, 'summary.csv'), 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['interpretation', 'num_sensors', 'num_pipes', 'greedy_count', 'ilp_status', 'ilp_count', 'ilp_time_sec'])
            w.writerow(['columns_as_sensors', num_sensors, num_pipes, len(chosen_greedy), ilp_res['status'], len(chosen_ilp), '{:.3f}'.format(ilp_res['time'])])
        print('Wrote ILP and greedy outputs to', OUT_DIR)

if __name__ == '__main__':
    main()
