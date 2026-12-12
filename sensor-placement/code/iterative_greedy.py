#!/usr/bin/env python3
"""
Iterative greedy: sequentially place sensors by selecting at each step the sensor
that detects the largest number of currently-undetected pipes.

Runs for b = 0..20, writes CSV to outputs/expected_detection/greedy_iterative_results.csv
and saves a comparison plot (Gurobi vs greedy) to outputs/expected_detection/greedy_vs_gurobi.png

Usage: python scripts/iterative_greedy.py
"""
import os
import csv
import sys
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

if not os.path.exists(DETECTION_CSV):
    print(f"ERROR: detection matrix not found at {DETECTION_CSV}")
    sys.exit(2)

# Read detection matrix (rows = pipes, cols = sensors)
with open(DETECTION_CSV, 'r', newline='') as f:
    reader = csv.reader(f)
    data = [row for row in reader]

# parse numeric, skipping possible header
arr = []
for row in data:
    parsed = []
    numeric = True
    for cell in row:
        cell = cell.strip()
        if cell == '':
            parsed.append(0)
            continue
        try:
            parsed.append(int(float(cell)))
        except Exception:
            numeric = False
            break
    if not numeric:
        arr = None
        break
    arr.append(parsed)

if arr is None:
    parsed_rows = []
    for i, row in enumerate(data):
        if i == 0:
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
if M.ndim != 2:
    print('ERROR: detection matrix parsing failed.')
    sys.exit(3)
num_pipes, num_sensors = M.shape
print(f"Read detection matrix: {num_pipes} pipes x {num_sensors} sensors")

# Precompute for speed: for each sensor, set of pipes it detects
sensors_covers = {i: set(np.nonzero(M[:, i])[0].tolist()) for i in range(num_sensors)}

results = []

# Greedy sequential selection
selected = []
covered = set()
remaining_sensors = set(range(num_sensors))

# record for b=0
results.append({'b': 0, 'detected_pipes': 0, 'expected_detected': 0.0, 'selected_sensors': ''})

for b in range(1, B_MAX+1):
    # choose sensor that covers most uncovered pipes
    best_sensor = None
    best_gain = -1
    for s in remaining_sensors:
        gain = len(sensors_covers[s] - covered)
        if gain > best_gain:
            best_gain = gain
            best_sensor = s
    if best_sensor is None:
        # no sensor left
        selected.append(None)
        results.append({'b': b, 'detected_pipes': len(covered), 'expected_detected': P_BURST*len(covered), 'selected_sensors': ';'.join(str(x+1) for x in selected if x is not None)})
        continue
    # select it
    selected.append(best_sensor)
    remaining_sensors.remove(best_sensor)
    covered.update(sensors_covers[best_sensor])
    detected = len(covered)
    expected_detected = P_BURST * detected
    results.append({'b': b, 'detected_pipes': detected, 'expected_detected': expected_detected, 'selected_sensors': ';'.join(str(x+1) for x in selected)})

# Save greedy results CSV
OUT_CSV = os.path.join(OUT_DIR, 'greedy_iterative_results.csv')
with open(OUT_CSV, 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['b','detected_pipes','expected_detected','selected_sensors'])
    writer.writeheader()
    for r in results:
        writer.writerow(r)
print('Wrote greedy results to', OUT_CSV)

# Load gurobi results (if present) to compare
gurobi_csv = os.path.join(OUT_DIR, 'expected_detection_results.csv')
gurobi_bs = []
gurobi_expected = []
if os.path.exists(gurobi_csv):
    with open(gurobi_csv, 'r', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            gurobi_bs.append(int(row['b']))
            gurobi_expected.append(float(row['expected_detected']))
else:
    print('Warning: gurobi results CSV not found; only plotting greedy')

# Plot comparison
bs = [r['b'] for r in results]
greedy_expected = [r['expected_detected'] for r in results]
plt.figure(figsize=(8,5))
plt.plot(bs, greedy_expected, marker='o', label='Greedy iterative')
if gurobi_bs:
    plt.plot(gurobi_bs, gurobi_expected, marker='o', label='Gurobi optimal')
plt.xlabel('Number of sensors (b)')
plt.ylabel(f'Expected detected bursts (p={P_BURST})')
plt.title('Greedy iterative vs Gurobi optimal: expected detected bursts vs b')
plt.grid(True)
plt.legend()
PLOT_PNG = os.path.join(OUT_DIR, 'greedy_vs_gurobi.png')
plt.savefig(PLOT_PNG, dpi=150, bbox_inches='tight')
print('Wrote plot to', PLOT_PNG)

print('\nGreedy results summary:')
for r in results:
    print(f"b={r['b']:2d} -> detected={r['detected_pipes']:4d}, expected={r['expected_detected']:.4f}")

print('\nDone.')
