# task 6 - team machas
# visualization toolkit for easynode smart locker
# generates charts from task 5 outputs

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# file path setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CODE_DIR = os.path.dirname(SCRIPT_DIR)
BASE_DIR = os.path.dirname(CODE_DIR)

TASK5_DIR = os.path.join(BASE_DIR, "outputs", "task5")
TASK1_DIR = os.path.join(BASE_DIR, "outputs", "task1")
GIVEN_DATA_DIR = os.path.join(BASE_DIR, "given_data")
OUT_DIR = os.path.join(BASE_DIR, "outputs", "task6")
os.makedirs(OUT_DIR, exist_ok=True)

print("\n" + "="*70)
print(" "*20 + "TASK 6: VISUALIZATION TOOLKIT")
print("="*70)
print(f"\nPath Configuration:")
print(f"  Script directory: {SCRIPT_DIR}")
print(f"  Base directory:   {BASE_DIR}")
print(f"  Task 5 outputs:   {TASK5_DIR}")
print(f"  Output directory: {OUT_DIR}")

F_DAILY_STRAW = os.path.join(TASK5_DIR, "task5_daily_stats_strawman.csv")
F_DAILY_SMART = os.path.join(TASK5_DIR, "task5_daily_stats_smarter.csv")
F_SUM_STRAW   = os.path.join(TASK5_DIR, "task5_summary_strawman.csv")
F_SUM_SMART   = os.path.join(TASK5_DIR, "task5_summary_smarter.csv")
F_AB_COMPARE  = os.path.join(TASK5_DIR, "task5_strawman_vs_smarter.csv")

F_T1_CONFIG   = os.path.join(TASK1_DIR, "task1_locker_config_clean.csv")
F_4WEEK       = os.path.join(GIVEN_DATA_DIR, "4week_demand.csv")
F_DOW         = os.path.join(GIVEN_DATA_DIR, "dayofweek_demand.csv")

def load_daily(path):
    if not os.path.exists(path):
        print(f"Warning: {path} not found. Skipping related visualizations.")
        return None
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["run_id","date"]).reset_index(drop=True)
    return df

def group_daily_mean(df, value_cols):
    g = df.groupby("date", as_index=False)[value_cols].mean()
    return g.sort_values("date")

def group_daily_quantiles(df, value_col, q_lo=0.1, q_hi=0.9):
    qs = df.groupby("date")[value_col].quantile([q_lo, 0.5, q_hi]).unstack()
    qs = qs.rename(columns={q_lo:"lo", 0.5:"med", q_hi:"hi"}).reset_index()
    return qs.sort_values("date")

def rolling_mean(series, window=30):
    return series.rolling(window=window, min_periods=max(1, window//3)).mean()

def safe_ratio(num, den):
    den = np.where(den==0, np.nan, den)
    return num/den

def savefig(path):
    plt.tight_layout()
    plt.savefig(path, dpi=180)
    plt.close()
    print(f"  ✓ Saved: {os.path.basename(path)}")

print(f"\nChecking for required files:")
print(f"  Daily Strawman:  {os.path.exists(F_DAILY_STRAW)} - {F_DAILY_STRAW}")
print(f"  Daily Smarter:   {os.path.exists(F_DAILY_SMART)} - {F_DAILY_SMART}")
print(f"  Summary Strawman: {os.path.exists(F_SUM_STRAW)} - {F_SUM_STRAW}")
print(f"  Summary Smarter:  {os.path.exists(F_SUM_SMART)} - {F_SUM_SMART}")
print(f"  Comparison:      {os.path.exists(F_AB_COMPARE)} - {F_AB_COMPARE}")

print(f"\nLoading data from Task 5 outputs...")

daily_straw = load_daily(F_DAILY_STRAW)
daily_smart = load_daily(F_DAILY_SMART)

# summaries of each heuristic
def load_summary(path):
    if not os.path.exists(path):
        print(f"Warning: {path} not found.")
        return {}
    df = pd.read_csv(path)
    if "Mean" in df.columns:
        s = df.set_index(df.columns[0])["Mean"]
        return s.to_dict()
    return df.iloc[0].to_dict()

sum_straw = load_summary(F_SUM_STRAW)
sum_smart = load_summary(F_SUM_SMART)

# A/B compare (means)
try:
    ab = pd.read_csv(F_AB_COMPARE)
    print(f"  ✓ Loaded comparison data")
except Exception:
    # build minimal compare if file absent
    print(f"  ! Building comparison from summaries")
    cols = ["Total_Requests","Accepted","Service_Level_%","Utilization_%","Revenue_$","Cost_$","Profit_$","Annual_Profit_$"]
    s1 = {k: sum_straw.get(k, np.nan) for k in cols}; s1["Heuristic"]="Strawman"
    s2 = {k: sum_smart.get(k, np.nan) for k in cols}; s2["Heuristic"]="Smarter"
    ab = pd.DataFrame([s1, s2])

print(f"\nGenerating visualizations...")

# daily_straw, daily_smart are dataframes with daily stats per run
if daily_straw is not None:
    for name, d in [("strawman", daily_straw), ("smarter", daily_smart)]:
        if d is None:
            continue
        qs = group_daily_quantiles(d, "utilization_pct", 0.1, 0.9)
        m = group_daily_mean(d, ["utilization_pct"])
        plt.figure(figsize=(10,4.2))
        plt.fill_between(qs["date"], qs["lo"], qs["hi"], alpha=0.25)
        plt.plot(m["date"], m["utilization_pct"])
        plt.title(f"Daily Utilization (%) — {name.capitalize()} (mean with 10–90% band)")
        plt.xlabel("Date"); plt.ylabel("Utilization (%)")
        savefig(os.path.join(OUT_DIR, f"task6_daily_utilization_{name}.png"))

# 30-day rolling mean comparison
if daily_straw is not None and daily_smart is not None:
    m_straw = group_daily_mean(daily_straw, ["utilization_pct"]).rename(columns={"utilization_pct":"util_straw"})
    m_smart = group_daily_mean(daily_smart, ["utilization_pct"]).rename(columns={"utilization_pct":"util_smart"})
    m = pd.merge(m_straw, m_smart, on="date", how="inner")
    plt.figure(figsize=(10,4.2))
    plt.plot(m["date"], rolling_mean(m["util_straw"], 30), label="Strawman (30d mean)")
    plt.plot(m["date"], rolling_mean(m["util_smart"], 30), label="Smarter (30d mean)")
    plt.title("30-day Rolling Utilization (%) — Strawman vs Smarter")
    plt.xlabel("Date"); plt.ylabel("Utilization (%)"); plt.legend()
    savefig(os.path.join(OUT_DIR, "task6_rolling30_utilization_compare.png"))

# daily service level
if daily_straw is not None:
    for name, d in [("strawman", daily_straw), ("smarter", daily_smart)]:
        if d is None:
            continue
        m = group_daily_mean(d, ["service_level_pct"])
        plt.figure(figsize=(10,4.2))
        plt.plot(m["date"], m["service_level_pct"])
        plt.title(f"Daily Service Level (%) - {name.capitalize()} (mean)")
        plt.xlabel("Date"); plt.ylabel("Service Level (%)")
        savefig(os.path.join(OUT_DIR, f"task6_daily_service_{name}.png"))

# daily revenue trend
if daily_straw is not None:
    for name, d in [("strawman", daily_straw), ("smarter", daily_smart)]:
        if d is None:
            continue
        m = group_daily_mean(d, ["revenue"])
        plt.figure(figsize=(10,4.2))
        plt.plot(m["date"], m["revenue"])
        plt.title(f"Daily Revenue — {name.capitalize()} (mean)")
        plt.xlabel("Date"); plt.ylabel("Revenue ($)")
        savefig(os.path.join(OUT_DIR, f"task6_daily_revenue_{name}.png"))

# cumulative revenue comparison
if daily_straw is not None and daily_smart is not None:
    m_straw = group_daily_mean(daily_straw, ["revenue"]).rename(columns={"revenue":"rev_straw"})
    m_smart = group_daily_mean(daily_smart, ["revenue"]).rename(columns={"revenue":"rev_smart"})
    m = pd.merge(m_straw, m_smart, on="date", how="inner")
    m["cum_rev_straw"] = m["rev_straw"].cumsum()
    m["cum_rev_smart"] = m["rev_smart"].cumsum()
    plt.figure(figsize=(10,4.2))
    plt.plot(m["date"], m["cum_rev_straw"], label="Strawman")
    plt.plot(m["date"], m["cum_rev_smart"], label="Smarter")
    plt.title("Cumulative Revenue — Strawman vs Smarter (mean)")
    plt.xlabel("Date"); plt.ylabel("Cumulative Revenue ($)"); plt.legend()
    savefig(os.path.join(OUT_DIR, "task6_cumulative_revenue_compare.png"))

# revenue per accepted
if daily_straw is not None:
    for name, d in [("strawman", daily_straw), ("smarter", daily_smart)]:
        if d is None:
            continue
        df = d.copy()
        df["rev_per_accepted"] = safe_ratio(df["revenue"], df["accepted"])
        mm = group_daily_mean(df, ["rev_per_accepted"])
        plt.figure(figsize=(10,4.2))
        plt.plot(mm["date"], mm["rev_per_accepted"])
        plt.title(f"Daily Revenue per Accepted — {name.capitalize()} (mean)")
        plt.xlabel("Date"); plt.ylabel("Revenue / Accepted ($)")
        savefig(os.path.join(OUT_DIR, f"task6_daily_rev_per_accepted_{name}.png"))

# A/B comparison bar chart
bar_metrics = ["Service_Level_%", "Utilization_%", "Revenue_$", "Profit_$", "Annual_Profit_$"]
ab_plot = ab.copy()
ab_plot = ab_plot[["Heuristic"] + [c for c in bar_metrics if c in ab_plot.columns]]
ab_plot = ab_plot.set_index("Heuristic")
plt.figure(figsize=(10,4.2))
ab_plot.plot(kind="bar")
plt.title("A/B Comparison — Key Metrics (Means)")
plt.ylabel("Value")
plt.xticks(rotation=0)
savefig(os.path.join(OUT_DIR, "task6_ab_comparison_bars.png"))

# per run total revenue boxplot
if daily_straw is not None and daily_smart is not None:
    def per_run_total_revenue(d):
        return d.groupby("run_id", as_index=False)["revenue"].sum()["revenue"].values

    rev_straw_runs = per_run_total_revenue(daily_straw)
    rev_smart_runs = per_run_total_revenue(daily_smart)
    plt.figure(figsize=(8,4.2))
    plt.boxplot([rev_straw_runs, rev_smart_runs], labels=["Strawman","Smarter"], showmeans=True)
    plt.title("Per-Run Total Revenue — Distribution")
    plt.ylabel("Total Revenue ($)")
    savefig(os.path.join(OUT_DIR, "task6_per_run_total_revenue_boxplot.png"))

# demand vs service level scatter plot
if daily_straw is not None:
    for name, d in [("strawman", daily_straw), ("smarter", daily_smart)]:
        if d is None:
            continue
        m = group_daily_mean(d, ["total_demand","service_level_pct"])
        plt.figure(figsize=(6,5))
        plt.scatter(m["total_demand"], m["service_level_pct"], s=10)
        plt.title(f"Demand vs Service Level — {name.capitalize()} (daily mean)")
        plt.xlabel("Total Demand (daily mean)"); plt.ylabel("Service Level (%)")
        savefig(os.path.join(OUT_DIR, f"task6_demand_vs_service_{name}.png"))

# locker mix pie chart
try:
    t1 = pd.read_csv(F_T1_CONFIG)
    counts = {}
    for _, r in t1.iterrows():
        p = str(r.get("Parameter",""))
        if p.endswith("_Count"):
            k = p.replace("_Count","")
            counts[k] = int(r["Value"])
    if counts:
        labels = list(counts.keys())
        sizes = [counts[k] for k in labels]
        plt.figure(figsize=(6,6))
        plt.pie(sizes, labels=labels, autopct="%1.1f%%")
        plt.title("Locker Mix by Type (Counts)")
        savefig(os.path.join(OUT_DIR, "task6_locker_mix_pie.png"))
except Exception as e:
    print(f"  ! Could not create locker mix pie: {e}")

# seasonal and day-of-week shares
try:
    w4 = pd.read_csv(F_4WEEK)
    shares = w4.iloc[0, 1:14].astype(float).values
    x = np.arange(1, len(shares)+1)
    plt.figure(figsize=(10,4.2))
    plt.plot(x, shares, marker='o')
    plt.title("Seasonal 4-Week Demand Shares (Index)")
    plt.xlabel("Period (1..13)"); plt.ylabel("Share (relative)")
    plt.grid(alpha=0.3)
    savefig(os.path.join(OUT_DIR, "task6_seasonal_4week_shares.png"))
except Exception as e:
    print(f"   Could not create seasonal shares: {e}")

try:
    dow = pd.read_csv(F_DOW)
    shares = dow.iloc[0, 1:8].astype(float).values
    x = np.arange(1, len(shares)+1)
    labels = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][:len(shares)]
    plt.figure(figsize=(8,4.2))
    plt.bar(x, shares)
    plt.title("Day-of-Week Demand Shares (Index)")
    plt.xlabel("Day"); plt.ylabel("Share (relative)")
    plt.xticks(x, labels)
    savefig(os.path.join(OUT_DIR, "task6_dayofweek_shares.png"))
except Exception as e:
    print(f"  ! Could not create day-of-week shares: {e}")

print(f"\n{'='*70}")
print(f"   All visualizations saved to: {OUT_DIR}")
print(f"{'='*70}\n")