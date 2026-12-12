#!/usr/bin/env python3
"""
Reads Detection_Matrix.csv and computes:
 - Greedy set cover (approximate minimum sensors)
 - Optional exact set cover via ILP using PuLP (if available)

Outputs counts and verifies full coverage.
"""
import csv
import os
import sys
from time import time

CSV_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'csv', 'Detection_Matrix.csv'))


def read_matrix(path):
    rows = []
    with open(path, 'r') as f:
        reader = csv.reader(f)
        for r in reader:
            # normalize entries (allow '1'/'0' and whitespace)
            if len(r) == 0:
                continue
            rows.append([1 if cell.strip() == '1' else 0 for cell in r])
    return rows


def build_sensor_sets(matrix):
    sensors = []
    num_pipes = 0
    if len(matrix) > 0:
        num_pipes = len(matrix[0])
    for i, row in enumerate(matrix):
        s = set(j for j, val in enumerate(row) if val == 1)
        sensors.append(s)
    return sensors, num_pipes


def greedy_set_cover(sensors, num_pipes):
    uncovered = set(range(num_pipes))
    chosen = []
    covered_count = 0
    sensors_remaining = set(range(len(sensors)))
    # Precompute sizes maybe
    while uncovered:
        best = None
        best_cover = set()
        best_idx = None
        for i in sensors_remaining:
            cov = sensors[i] & uncovered
            if len(cov) > len(best_cover):
                best_cover = cov
                best = sensors[i]
                best_idx = i
        if best is None or len(best_cover) == 0:
            break
        chosen.append(best_idx)
        uncovered -= best_cover
        sensors_remaining.remove(best_idx)
    return chosen, uncovered


def try_exact_ilp(sensors, num_pipes, time_limit_seconds=300):
    try:
        import pulp
    except Exception:
        return None, 'pulp-not-installed'

    # Build problem
    prob = pulp.LpProblem('set_cover', pulp.LpMinimize)
    x = [pulp.LpVariable(f'x_{i}', cat='Binary') for i in range(len(sensors))]
    # Objective
    prob += pulp.lpSum(x)
    # Constraints: each pipe covered by at least one chosen sensor
    for j in range(num_pipes):
        covering = [i for i, s in enumerate(sensors) if j in s]
        if not covering:
            # if any pipe has no covering sensor, infeasible
            return None, f'pipe_{j}_uncovered'
        prob += pulp.lpSum([x[i] for i in covering]) >= 1

    # Solve with CBC (default). Respect time limit if solver supports it.
    solver = pulp.PULP_CBC_CMD(msg=1, timeLimit=time_limit_seconds)
    start = time()
    result = prob.solve(solver)
    duration = time() - start
    if pulp.LpStatus[prob.status] != 'Optimal' and pulp.LpStatus[prob.status] != 'Integer Feasible':
        return None, f'solver-status-{pulp.LpStatus[prob.status]}'
    chosen = [i for i, var in enumerate(x) if var.value() >= 0.5]
    return {'chosen': chosen, 'time': duration, 'status': pulp.LpStatus[prob.status]}, None


def main():
    print('Reading CSV at', CSV_PATH)
    if not os.path.exists(CSV_PATH):
        print('ERROR: CSV not found at', CSV_PATH)
        sys.exit(1)
    matrix = read_matrix(CSV_PATH)
    print(f'Loaded matrix: {len(matrix)} sensors (rows)')
    if len(matrix) == 0:
        print('Empty matrix')
        return
    num_pipes = len(matrix[0])
    print(f'Pipes (columns): {num_pipes}')

    sensors, num_pipes2 = build_sensor_sets(matrix)
    assert num_pipes == num_pipes2

    # Greedy
    t0 = time()
    chosen_greedy, uncovered = greedy_set_cover(sensors, num_pipes)
    t1 = time()
    print('\nGreedy set cover:')
    print('  chosen sensors (count):', len(chosen_greedy))
    print('  time (s): {:.3f}'.format(t1 - t0))
    if len(uncovered) == 0:
        print('  coverage: all pipes covered')
    else:
        print('  coverage: FAILED, uncovered pipes:', len(uncovered))
        # print a few uncovered indices
        print('  sample uncovered pipes:', list(uncovered)[:20])

    # Try exact ILP (best effort)
    print('\nAttempting exact ILP using PuLP (may require pulp package). This may take a while.')
    ilp_res, ilp_err = try_exact_ilp(sensors, num_pipes)
    if ilp_err:
        print('ILP not run or failed:', ilp_err)
        print('If you want an exact solve, install PuLP (pip install pulp) and re-run the script.')
    else:
        print('ILP result:')
        print('  status:', ilp_res['status'])
        print('  chosen sensors (count):', len(ilp_res['chosen']))
        print('  time (s): {:.3f}'.format(ilp_res['time']))

if __name__ == '__main__':
    main()
