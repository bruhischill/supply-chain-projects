#!/usr/bin/env python3
"""
Solve: choose b sensors (for b=0..20) to minimize the highest criticality of a pipe that is not detected by any sensor.

Integer Program Formulation:

Parameters:
- E: set of pipes (|E| = 1123)
- V: set of sensor locations (|V| = 811)
- F_{e,v} ∈ {0,1}: 1 if sensor v detects pipe e
- w_e ∈ [0,1]: criticality of pipe e
- b: number of sensors to place

Decision Variables:
- x_v ∈ {0,1} for v ∈ V: 1 if sensor placed at v
- z_e ∈ {0,1} for e ∈ E: 1 if pipe e is uncovered (not detected by any placed sensor)
- Z ∈ ℝ: the maximum criticality among uncovered pipes

Constraints:
- ∑_{v∈V} x_v = b
- For each e ∈ E: ∑_{v∈V: F_{e,v}=1} x_v ≥ 1 - z_e
- For each e ∈ E: Z ≥ w_e z_e
- x_v ∈ {0,1}, z_e ∈ {0,1}, Z ≥ 0

Objective: minimize Z

This script requires Gurobi (gurobipy) and will exit if gurobipy is not importable.
Saves results to outputs/expected_detection/criticality_minimax_results.csv
and plots to outputs/expected_detection/

Usage: python scripts/criticality_minimax_gurobi.py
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
CRITICALITY_CSV = os.path.join(CSV_DIR, 'Criticality.csv')
B_MAX = 20

# Read criticality weights
if not os.path.exists(CRITICALITY_CSV):
    print(f"ERROR: criticality file not found at {CRITICALITY_CSV}")
    sys.exit(2)

with open(CRITICALITY_CSV, 'r', encoding='utf-8-sig') as f:
    w = [float(line.strip()) for line in f if line.strip()]
num_pipes_from_crit = len(w)
print(f"Read criticality: {num_pipes_from_crit} pipes")

# Plot histogram of criticality values
plt.figure(figsize=(8,5))
plt.hist(w, bins=20, edgecolor='black')
plt.xlabel('Criticality level')
plt.ylabel('Number of pipes')
plt.title('Distribution of Pipe Criticality Levels')
plt.grid(True)
HIST_PNG = os.path.join(OUT_DIR, 'criticality_histogram.png')
plt.savefig(HIST_PNG, dpi=150, bbox_inches='tight')
print('Wrote criticality histogram to', HIST_PNG)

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

if num_pipes != num_pipes_from_crit:
    print(f"ERROR: mismatch in number of pipes: detection has {num_pipes}, criticality has {num_pipes_from_crit}")
    sys.exit(3)

# Build pipe->sensors mappings
pipe_sensors = {j: set(np.nonzero(M[j, :])[0].tolist()) for j in range(num_pipes)}

try:
    import gurobipy as gp
    from gurobipy import GRB
    print('Using Gurobi')
except Exception as e:
    print('ERROR: gurobipy (Gurobi) is required but not available:', e)
    print('Please install Gurobi and the gurobipy Python package, or run this script with the Python that has gurobipy.')
    sys.exit(4)

results = []  # list of dicts with b, min_max_criticality, num_uncovered_pipes, selected_sensors

for b in range(0, B_MAX + 1):
    print(f"Solving for b={b} sensors...")
    m = gp.Model('minimax_criticality')
    # quiet Gurobi output
    m.setParam('OutputFlag', 0)
    # binary vars x_i (sensors), z_j (pipes uncovered), Z continuous
    x = m.addVars(num_sensors, vtype=GRB.BINARY, name='x')
    z = m.addVars(num_pipes, vtype=GRB.BINARY, name='z')
    Z = m.addVar(vtype=GRB.CONTINUOUS, name='Z')
    # cardinality constraint: select exactly b sensors
    m.addConstr(x.sum() == b)
    # coverage constraints: for each pipe j, if not covered, z_j=1
    for j in range(num_pipes):
        sensors_for_j = list(pipe_sensors.get(j, []))
        if len(sensors_for_j) == 0:
            # pipe j cannot be covered, so z_j=1
            m.addConstr(z[j] == 1)
        else:
            m.addConstr(gp.quicksum(x[i] for i in sensors_for_j) >= 1 - z[j])
    # Z bounds: Z >= w_j * z_j for each j
    for j in range(num_pipes):
        m.addConstr(Z >= w[j] * z[j])
    # objective: minimize Z
    m.setObjective(Z, GRB.MINIMIZE)
    m.optimize()
    if m.status in (GRB.OPTIMAL, GRB.TIME_LIMIT, GRB.INTERRUPTED):
        min_max_crit = Z.x
        x_val = [int(round(x[i].x)) for i in range(num_sensors)]
        z_val = [int(round(z[j].x)) for j in range(num_pipes)]
        num_uncovered = sum(z_val)
        selected = [i for i, v in enumerate(x_val) if v == 1]
    else:
        print('Gurobi did not return a feasible optimal solution. Status:', m.status)
        min_max_crit = float('inf')
        num_uncovered = num_pipes
        selected = []

    print(f"b={b}: min max criticality = {min_max_crit:.4f}, uncovered pipes = {num_uncovered}, sensors chosen={len(selected)}")
    results.append({'b': b, 'min_max_criticality': min_max_crit, 'num_uncovered_pipes': num_uncovered, 'selected_sensors': ';'.join(str(i+1) for i in selected)})

# Save CSV
OUT_CSV = os.path.join(OUT_DIR, 'criticality_minimax_results.csv')
with open(OUT_CSV, 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['b','min_max_criticality','num_uncovered_pipes','selected_sensors'])
    writer.writeheader()
    for r in results:
        writer.writerow(r)
print('Wrote results to', OUT_CSV)

# Plot min_max_criticality vs b
bs = [r['b'] for r in results]
crits = [r['min_max_criticality'] for r in results]
uncovered = [r['num_uncovered_pipes'] for r in results]

plt.figure(figsize=(8,5))
plt.plot(bs, crits, marker='o', label='Min max criticality')
plt.xlabel('Number of sensors (b)')
plt.ylabel('Minimum maximum criticality of uncovered pipes')
plt.title('Minimax criticality vs number of sensors b')
plt.grid(True)
plt.legend()
PLOT_PNG = os.path.join(OUT_DIR, 'criticality_minimax_vs_b.png')
plt.savefig(PLOT_PNG, dpi=150, bbox_inches='tight')
print('Wrote plot to', PLOT_PNG)

# Plot number of uncovered pipes vs b
plt.figure(figsize=(8,5))
plt.plot(bs, uncovered, marker='o', color='red')
plt.xlabel('Number of sensors (b)')
plt.ylabel('Number of uncovered pipes')
plt.title('Number of uncovered pipes vs number of sensors b')
plt.grid(True)
UNCOVERED_PNG = os.path.join(OUT_DIR, 'uncovered_pipes_vs_b.png')
plt.savefig(UNCOVERED_PNG, dpi=150, bbox_inches='tight')
print('Wrote uncovered pipes plot to', UNCOVERED_PNG)

# Also print a short analysis summary to stdout
print('\nSummary:')
for r in results:
    print(f"b={r['b']:2d} -> min max criticality={r['min_max_criticality']:.4f}, uncovered pipes={r['num_uncovered_pipes']:4d}")

print('\nDone.')