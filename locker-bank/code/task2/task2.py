# task2.py - team machas
# this code simulates arrival timestamps for lsp and customer deposit streams based on segregated deposit PMFs
# the lsp within-hour arrivals are modeled using a truncated normal distribution
# the customer within-hour arrivals are modeled using a true poisson process with exponential interarrival times
# combines probability mass from both streams to match total daily deposits from sample N days file

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from numpy.random import default_rng
from datetime import datetime

# file path setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)) # .../code/task2
CODE_DIR = os.path.dirname(SCRIPT_DIR) # .../code
BASE_DIR = os.path.dirname(CODE_DIR) # .../ISyE6202_CW2
INPUT_DIR_GIVEN = os.path.join(BASE_DIR, 'given_data')
INPUT_DIR_TASK2 = os.path.join(BASE_DIR, 'outputs', 'task2')
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task2')
pmf_path   = os.path.join(INPUT_DIR_TASK2, 'segregated_deposit_pmf.csv')
n_path     = os.path.join(INPUT_DIR_GIVEN, 'sample_N_days.csv')
output_dir = OUTPUT_DIR
os.makedirs(output_dir, exist_ok=True)
timestamp = datetime.now().strftime("%Y%m%d_%H%M")
out_csv = os.path.join(output_dir, f"Task2_arrival_scenarios_{timestamp}.csv")

rng = default_rng(6335)

# csv reading, and normalising the PMFs
df_pmf = pd.read_csv(pmf_path)
lsp_raw = df_pmf["P_d^LSP (PMF)"].to_numpy(dtype=float)
cus_raw = df_pmf["P_d^Cus (PMF)"].to_numpy(dtype=float)
assert lsp_raw.size == 24 and cus_raw.size == 24, "Need 24-hour PMFs."
combined_sum = float(lsp_raw.sum() + cus_raw.sum())
if not np.isclose(combined_sum, 1.0):
    lsp_pmf = lsp_raw / combined_sum
    cus_pmf = cus_raw / combined_sum
else:
    lsp_pmf = lsp_raw.copy()
    cus_pmf = cus_raw.copy()

combined_pmf = lsp_pmf + cus_pmf  # should sum to 1 over 24 hours


# read N day file and treat values as TOTAL packages per day across both streams
df_n = pd.read_csv(n_path)

N_col = None
for c in df_n.columns:
    if pd.api.types.is_numeric_dtype(df_n[c]):
        N_col = c; break
if N_col is None:
    raise ValueError("No numeric daily N column found in Sample N days.csv")

N_total = df_n[N_col].astype(int).to_numpy()
num_days = len(N_total)
assert num_days >= 1, "No days found in N file."

# defining apportionment and sampling functions 
# apportion_counts: deterministic largest-remainder apportionment
# truncnorm: truncated normal sampling
def apportion_counts(N: int, pmf: np.ndarray) -> np.ndarray:
 
    raw = N * pmf
    base = np.floor(raw).astype(int)
    short = int(N - base.sum())
    if short > 0:
        frac = raw - base
        idx = np.argsort(frac)[-short:]
        base[idx] += 1
    return base

# truncated normal sampling function
def truncnorm(rng, n, mean, sd, lower, upper):
    if n <= 0: return np.array([])
    out, need = [], n
    while len(out) < n:
        x = rng.normal(mean, sd, size=max(need * 3, 32))
        x = x[(x >= lower) & (x < upper)]
        out.extend(x.tolist())
        need = n - len(out)
    return np.array(out[:n])

# poisson process sampling function
def poisson_process_times_exponential(rng, rate_per_min: float, window_min: float = 60.0):

    if rate_per_min <= 0.0:
        return np.array([])
    times = []
    t = 0.0
    inv_rate = 1.0 / rate_per_min
    while True:
        gap = rng.exponential(inv_rate)  # Exp(rate_per_min) interarrival
        t += gap
        if t >= window_min:
            break
        times.append(t)
    return np.array(times, dtype=float)

# hour-based μ/σ scheme for LSP truncated normal
def get_mu_sigma(hour: int):
    mu = rng.uniform(0, 15)  # minutes
    if 0 <= hour <= 5:       sigma = 1.5      # Deep Night
    elif hour == 6:          sigma = 2.0      # Morning Buildup
    elif 7 <= hour <= 9:     sigma = 3.0      # Morning Peak
    elif 10 <= hour <= 11:   sigma = 1.5      # Mid-Morning
    elif 12 <= hour <= 13:   sigma = 2.5      # Lunch Rush
    elif 14 <= hour <= 15:   sigma = 1.5      # Afternoon Calm
    elif 16 <= hour <= 18:   sigma = 3.0      # Evening Peak
    elif 19 <= hour <= 20:   sigma = 2.0      # Post-Peak
    else:                    sigma = 1.5      # Late Evening (21–23)
    return mu, sigma

# multi-day simulation loop using defined functions
all_rows = []

for d in range(num_days):
    day_index = d + 1
    N_day = int(N_total[d])
    lsp_hour_counts = apportion_counts(N_day, lsp_pmf)

    rows = []
    for hour in range(24):
        # lsp within-hour: truncated normal
        n_lsp = int(lsp_hour_counts[hour])
        mu, sigma = get_mu_sigma(hour)
        lsp_times = truncnorm(rng, n_lsp, mu, sigma, 0.0, 60.0)

        # customer within-hour: poisson process, lambda from PMF
        lam_hour = N_day * float(cus_pmf[hour])
        rate_per_min = lam_hour / 60.0 if lam_hour > 0 else 0.0
        cus_times = poisson_process_times_exponential(rng, rate_per_min, window_min=60.0)
        for t in lsp_times:
            m = int(t); s = int((t - m) * 60)
            rows.append(("LSP", hour, m, s, day_index))
        for t in cus_times:
            m = int(t); s = int((t - m) * 60)
            rows.append(("Customer", hour, m, s, day_index))

    df_day = pd.DataFrame(rows, columns=["Type", "Hour", "Minute", "Second", "Day"])
    all_rows.append(df_day)

# saving outputs and generating plots
df_out = pd.concat(all_rows, ignore_index=True)
df_out.sort_values(["Day", "Hour", "Minute", "Second"], inplace=True, kind="mergesort")
df_out[["Type", "Hour", "Minute", "Second", "Day"]].to_csv(out_csv, index=False)
hour_counts = df_out.groupby(["Hour", "Type"]).size().unstack(fill_value=0)

plt.figure()
hour_counts.plot(kind="line", marker="o")
plt.title("Hourly Arrivals – LSP (Normal minutes) vs Customer (Poisson process)")
plt.xlabel("Hour of Day"); plt.ylabel("Count per Hour (aggregated)")
plt.grid(True); plt.tight_layout()
plt.savefig(os.path.join(output_dir, "Task2_hourly_arrivals_all_days.png"), dpi=150)
plt.close()

plt.figure()
df_out[df_out["Type"]=="LSP"]["Minute"].plot(kind="hist", bins=30)
plt.title("LSP Within-Hour Arrival Minutes (Truncated Normal)")
plt.xlabel("Minute within Hour"); plt.ylabel("Frequency")
plt.tight_layout()
plt.savefig(os.path.join(output_dir, "Task2_LSP_hist_all_days.png"), dpi=150)
plt.close()

plt.figure()
df_out[df_out["Type"]=="Customer"]["Minute"].plot(kind="hist", bins=30)
plt.title("Customer Within-Hour Arrival Minutes (Poisson Process)")
plt.xlabel("Minute within Hour"); plt.ylabel("Frequency")
plt.tight_layout()
plt.savefig(os.path.join(output_dir, "Task2_Customer_hist_all_days.png"), dpi=150)
plt.close()

# print summary
cust_total = int((df_out["Type"] == "Customer").sum())
lsp_total  = int((df_out["Type"] == "LSP").sum())
print("-----------------------------------------------------------")
print(f"Simulated {num_days} day(s).")
print(f"Combined PMF sum check (should be 1): {combined_pmf.sum():.6f}")
print(f"LSP total (deterministic counts):     {lsp_total}")
print(f"Customer total (Poisson process):      {cust_total}  (random)")
print(f"New output file saved:                 {out_csv}")
print(f"Plots saved in:                        {output_dir}")
print("-----------------------------------------------------------")
