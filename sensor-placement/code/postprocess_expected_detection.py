#!/usr/bin/env python3
"""
Post-process expected detection results:
- write per-b selected sensor files for Gurobi and Greedy
- compute gap CSV (optimal - greedy)
- compute marginal gains and plot them
- update/produce a short summary file in outputs/expected_detection/
"""
import os
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, 'outputs', 'expected_detection')
os.makedirs(OUT_DIR, exist_ok=True)

GCSV = os.path.join(OUT_DIR, 'expected_detection_results.csv')
GREEKY = os.path.join(OUT_DIR, 'greedy_iterative_results.csv')

# Read CSV helper
def read_results(path):
    rows = {}
    order = []
    if not os.path.exists(path):
        return rows, order
    with open(path, 'r', newline='') as f:
        r = csv.DictReader(f)
        for rec in r:
            b = int(rec['b'])
            rows[b] = rec
            order.append(b)
    order.sort()
    return rows, order

gurobi_rows, gurobi_bs = read_results(GCSV)
greedy_rows, greedy_bs = read_results(GREEKY)

# Create per-b selected sensor files
sel_dir = os.path.join(OUT_DIR, 'selected_sensors')
os.makedirs(sel_dir, exist_ok=True)
for method, rows in [('gurobi', gurobi_rows), ('greedy', greedy_rows)]:
    mdir = os.path.join(sel_dir, method)
    os.makedirs(mdir, exist_ok=True)
    for b, rec in rows.items():
        fn = os.path.join(mdir, f'b_{b:02d}.txt')
        sel = rec.get('selected_sensors','')
        # normalize: one sensor per line, keep as 1-based indices as in CSV
        lines = []
        if sel:
            parts = [p.strip() for p in sel.split(';') if p.strip()]
            lines = parts
        with open(fn, 'w', newline='') as f:
            if lines:
                f.write('\n'.join(lines))
            else:
                f.write('')

# Compute gap table
all_bs = sorted(set(gurobi_bs) | set(greedy_bs))
gap_rows = []
for b in all_bs:
    opt_detect = int(gurobi_rows.get(b, {}).get('detected_pipes', 0))
    gr_detect = int(greedy_rows.get(b, {}).get('detected_pipes', 0))
    abs_gap = opt_detect - gr_detect
    rel_gap = None
    if opt_detect > 0:
        rel_gap = abs_gap / opt_detect
    else:
        rel_gap = 0.0
    gap_rows.append({'b': b, 'gurobi_detected': opt_detect, 'greedy_detected': gr_detect, 'abs_gap': abs_gap, 'rel_gap': rel_gap})

GAP_CSV = os.path.join(OUT_DIR, 'gurobi_greedy_gap.csv')
with open(GAP_CSV, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['b','gurobi_detected','greedy_detected','abs_gap','rel_gap'])
    w.writeheader()
    for r in gap_rows:
        w.writerow(r)
print('Wrote gap CSV to', GAP_CSV)

# Marginal gains (expected) for both
def list_expected(rows, bs_sorted):
    exp = []
    for b in bs_sorted:
        v = rows.get(b, {}).get('expected_detected')
        if v is None or v=='':
            exp.append(0.0)
        else:
            exp.append(float(v))
    return exp

bs = sorted(all_bs)
opt_expected = list_expected(gurobi_rows, bs)
greedy_expected = list_expected(greedy_rows, bs)

# marginal = value[b] - value[b-1]
opt_marginal = [opt_expected[0]] + [opt_expected[i] - opt_expected[i-1] for i in range(1, len(opt_expected))]
greedy_marginal = [greedy_expected[0]] + [greedy_expected[i] - greedy_expected[i-1] for i in range(1, len(greedy_expected))]

# Save marginal CSV
MARG_CSV = os.path.join(OUT_DIR, 'marginal_gains.csv')
with open(MARG_CSV, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['b','gurobi_expected','greedy_expected','gurobi_marginal','greedy_marginal'])
    for i,b in enumerate(bs):
        w.writerow([b, opt_expected[i], greedy_expected[i], opt_marginal[i], greedy_marginal[i]])
print('Wrote marginal gains CSV to', MARG_CSV)

# Plot marginal gains and expected curves
plt.figure(figsize=(10,6))
plt.subplot(2,1,1)
plt.plot(bs, opt_expected, marker='o', label='Gurobi expected')
plt.plot(bs, greedy_expected, marker='o', label='Greedy expected')
plt.ylabel('Expected detected bursts')
plt.legend()
plt.grid(True)

plt.subplot(2,1,2)
plt.plot(bs, opt_marginal, marker='o', label='Gurobi marginal')
plt.plot(bs, greedy_marginal, marker='o', label='Greedy marginal')
plt.xlabel('Number of sensors (b)')
plt.ylabel('Marginal expected detected')
plt.legend()
plt.grid(True)

MARG_PNG = os.path.join(OUT_DIR, 'marginal_gains.png')
plt.tight_layout()
plt.savefig(MARG_PNG, dpi=150, bbox_inches='tight')
print('Wrote marginal gains plot to', MARG_PNG)

# Short summary file
SUM_TXT = os.path.join(OUT_DIR, 'postprocess_summary.txt')
with open(SUM_TXT, 'w') as f:
    f.write('Postprocessing summary\n')
    f.write('Per-b selected sensor files written to: selected_sensors/gurobi and selected_sensors/greedy\n')
    f.write(f'Gap CSV: {os.path.basename(GAP_CSV)}\n')
    f.write(f'Marginal CSV: {os.path.basename(MARG_CSV)}\n')
    f.write(f'Marginal plot: {os.path.basename(MARG_PNG)}\n')
print('Wrote summary to', SUM_TXT)
