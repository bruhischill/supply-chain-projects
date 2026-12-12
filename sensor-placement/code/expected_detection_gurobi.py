#!/usr/bin/env python3
"""
Solve: choose b sensors (for b=0..20) to maximize expected number of detected pipe bursts.
Assume each pipe bursts independently with probability p=0.1.
Formulation: binary x_i for sensors, binary y_j for pipes detected (y_j <= sum_{i covers j} x_i).
Objective: maximize sum_j p * y_j (equivalent to maximizing sum y_j).

This script requires Gurobi (gurobipy) and will exit if gurobipy is not importable.
Saves results to outputs/expected_detection/expected_detection_results.csv
and plot to outputs/expected_detection/expected_detection_vs_b.png

Usage: python scripts/expected_detection_gurobi.py
"""
import os
import csv
import sys
import math
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_DIR = os.path.join(ROOT, 'csv')
OUT_DIR = os.path.join(ROOT, 'outputs', 'expected_detection')
os.makedirs(OUT_DIR, exist_ok=True)

DETECTION_CSV = os.path.join(CSV_DIR, 'Detection_Matrix.csv')
P_BURST = 0.1
B_MAX = 25

# Read detection matrix. We assume same convention used in the repo: columns = sensors, rows = pipes
# matrix[r][c] == 1 if sensor c detects pipe r
if not os.path.exists(DETECTION_CSV):
    print(f"ERROR: detection matrix not found at {DETECTION_CSV}")
    sys.exit(2)

with open(DETECTION_CSV, 'r', newline='') as f:
    reader = csv.reader(f)
    data = [row for row in reader]

# Try to convert to numeric matrix. Handle possible header row or index column heuristics.
arr = []
for row in data:
    # try to parse each cell to int; skip empty cells
    parsed = []
    for cell in row:
        cell = cell.strip()
        if cell == '':
            parsed.append(0)
            continue
        try:
            parsed.append(int(float(cell)))
        except Exception:
            # not a pure number => maybe this file has a header or an index column
            parsed = None
            break
    if parsed is None:
        # assume file has header; break and re-read skipping header
        arr = None
        break
    arr.append(parsed)

if arr is None:
    # try again skipping first row if it looks non-numeric
    parsed_rows = []
    for i, row in enumerate(data):
        if i == 0:
            # skip header
            continue
        parsed = []
        for cell in row:
            cell = cell.strip()
            if cell == '':
                parsed.append(0)
                continue
            try:
                parsed.append(int(float(cell)))
            except Exception:
                parsed.append(0)
        parsed_rows.append(parsed)
    arr = parsed_rows

M = np.array(arr, dtype=int)
# shape: (num_pipes, num_sensors)
if M.ndim != 2:
    print('ERROR: detection matrix parsing failed.')
    sys.exit(3)
num_pipes, num_sensors = M.shape
print(f"Read detection matrix: {num_pipes} pipes x {num_sensors} sensors")

# Build sensor->pipes and pipe->sensors mappings
sensors_covers = {i: set(np.nonzero(M[:, i])[0].tolist()) for i in range(num_sensors)}
pipe_sensors = {j: set(np.nonzero(M[j, :])[0].tolist()) for j in range(num_pipes)}

try:
    import gurobipy as gp
    from gurobipy import GRB
    print('Using Gurobi')
except Exception as e:
    print('ERROR: gurobipy (Gurobi) is required but not available:', e)
    print('Please install Gurobi and the gurobipy Python package, or run this script with the Python that has gurobipy.')
    sys.exit(4)

results = []  # list of dicts with b, detected_count, expected_detected

for b in range(0, B_MAX + 1):
    print(f"Solving for b={b} sensors...")
    m = gp.Model('max_expected_detection')
    # quiet Gurobi output
    m.setParam('OutputFlag', 0)
    # binary vars x_i (sensors) and y_j (pipes detected)
    x = m.addVars(num_sensors, vtype=GRB.BINARY, name='x')
    y = m.addVars(num_pipes, vtype=GRB.BINARY, name='y')
    # cardinality constraint: select exactly b sensors
    m.addConstr(x.sum() == b)
    # coverage constraints: y_j <= sum_{i covers j} x_i
    for j in range(num_pipes):
        sensors_for_j = list(pipe_sensors.get(j, []))
        if len(sensors_for_j) == 0:
            m.addConstr(y[j] == 0)
        else:
            m.addConstr(y[j] <= gp.quicksum(x[i] for i in sensors_for_j))
    # objective: maximize number of detected pipes
    m.setObjective(gp.quicksum(y[j] for j in range(num_pipes)), GRB.MAXIMIZE)
    m.optimize()
    if m.status in (GRB.OPTIMAL, GRB.TIME_LIMIT, GRB.INTERRUPTED):
        y_val = [int(round(y[j].x)) for j in range(num_pipes)]
        detected = sum(y_val)
        expected_detected = P_BURST * detected
        x_val = [int(round(x[i].x)) for i in range(num_sensors)]
        selected = [i for i, v in enumerate(x_val) if v == 1]
    else:
        print('Gurobi did not return a feasible optimal solution. Status:', m.status)
        detected = 0
        expected_detected = 0.0
        selected = []

    print(f"b={b}: detected pipes = {detected}, expected detected = {expected_detected:.4f}, sensors chosen={len(selected)}")
    results.append({'b': b, 'detected_pipes': detected, 'expected_detected': expected_detected, 'selected_sensors': ';'.join(str(i+1) for i in selected)})

# Save CSV
OUT_CSV = os.path.join(OUT_DIR, 'expected_detection_results.csv')
with open(OUT_CSV, 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['b','detected_pipes','expected_detected','selected_sensors'])
    writer.writeheader()
    for r in results:
        writer.writerow(r)
print('Wrote results to', OUT_CSV)

# Plot expected_detected vs b
bs = [r['b'] for r in results]
expected = [r['expected_detected'] for r in results]
plt.figure(figsize=(8,5))
plt.plot(bs, expected, marker='o')
plt.xlabel('Number of sensors (b)')
plt.ylabel(f'Expected detected bursts (p={P_BURST})')
plt.title('Expected number of detected pipe bursts vs number of sensors b')
plt.grid(True)
## Highlight the first b where all pipes are covered
full_coverage_idx = next((i for i, r in enumerate(results) if r['detected_pipes'] == num_pipes), None)
if full_coverage_idx is not None:
    b_star = bs[full_coverage_idx]
    expected_star = expected[full_coverage_idx]
    plt.scatter([b_star], [expected_star], marker='*', s=200, color='red', label=f'Full coverage at b={b_star}')
    plt.legend()
PLOT_PNG = os.path.join(OUT_DIR, 'expected_detection_vs_b.png')
plt.savefig(PLOT_PNG, dpi=150, bbox_inches='tight')
print('Wrote plot to', PLOT_PNG)

# Also print a short analysis summary to stdout
print('\nSummary:')
for r in results:
    print(f"b={r['b']:2d} -> detected={r['detected_pipes']:4d}, expected={r['expected_detected']:.4f}")

print('\nDone.')
