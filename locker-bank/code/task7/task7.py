# task7.py - team machas
# this code implements a fixed-configuration locker bank design heuristic
# uses baseline data from task1 and task5 to recommend an improved locker configuration

import os, sys, math, json, time
import numpy as np
import pandas as pd

# file path setup
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))
GIVEN_DATA = os.path.join(PROJECT_ROOT, "given_data")
TASK5_OUTPUT = os.path.join(PROJECT_ROOT, "outputs", "task5")
TASK5_CODE = os.path.join(PROJECT_ROOT, "code", "task5")
OUT_DIR = os.path.join(PROJECT_ROOT, "outputs", "task7")
os.makedirs(OUT_DIR, exist_ok=True)
sys.path.insert(0, TASK5_CODE)


# loading space.csv for space PMF
def load_space_pmf(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Cannot find file: {path}")
    df = pd.read_csv(path, header=None)
    sizes = df.iloc[1, 1:19].astype(float).tolist()
    probs = df.iloc[2, 1:19].astype(float).tolist()
    s = pd.Series(probs, index=[float(x) for x in sizes], name="prob")
    s = s / s.sum()
    return s

# loading arrival_pickup.csv for sojourn matrix
def load_sojourn_matrix(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Cannot find file: {path}")
    df = pd.read_csv(path)

    start_row = df[df.iloc[:,1].astype(str).str.isnumeric()].index.min()
    grid = df.iloc[start_row:start_row+24, 2:26].astype(float).values / 10000.0  # 24x24, scaled
    rs = grid.sum(axis=1, keepdims=True)
    grid = np.where(rs > 0, grid/rs, 0)
    return grid  # P(pickup hour | deposit hour)

# loading seasonality files
def load_seasonality(path_4w, path_dow):
    if not os.path.exists(path_4w):
        raise FileNotFoundError(f"Cannot find file: {path_4w}")
    if not os.path.exists(path_dow):
        raise FileNotFoundError(f"Cannot find file: {path_dow}")
    fourw = pd.read_csv(path_4w)
    weekly = pd.read_csv(path_dow)
    seasonal = fourw.iloc[0, 1:14].astype(float).values
    seasonal = seasonal / seasonal.sum()
    cv_4w = float(fourw.iloc[1,1])
    dow = weekly.iloc[0, 1:8].astype(float).values
    dow = dow / dow.sum()
    cv_dow = float(weekly.iloc[1,1])
    return seasonal, cv_4w, dow, cv_dow

# loading baseline configuration from task1
def load_baseline_config(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Cannot find file: {path}")
    df = pd.read_csv(path)
    rec = {r["Parameter"]: r["Value"] for _, r in df.iterrows()}
    cfg = {
        "TOTAL_LOCKERS": int(rec["Total_Lockers"]),
        "MIX": {
            "Small":   {"size": float(rec["Small_Size"]),   "count": int(rec["Small_Count"])},
            "Medium":  {"size": float(rec["Medium_Size"]),  "count": int(rec["Medium_Count"])},
            "Large":   {"size": float(rec["Large_Size"]),   "count": int(rec["Large_Count"])},
            "X-Large": {"size": float(rec["X-Large_Size"]), "count": int(rec["X-Large_Count"])}
        }
    }
    return cfg

# computing routed size shares returning a dict of size:share
def compute_routed_size_shares(space_pmf, locker_family=(2,6,12,18)):
    sizes = np.array(space_pmf.index.values, dtype=float)
    shares = {}
    prev = 0.0
    for s in locker_family:
        mask = (sizes <= s) & (sizes > prev)
        shares[s] = float(space_pmf[mask].sum())
        prev = s
    total = sum(shares.values())
    if total > 0:
        for k in shares: shares[k] /= total
    return shares

# computing sojourn statistics from sojourn matrix returning a mean and P95
def sojourn_stats(grid):
    pmf_rel = np.zeros(24)
    rel_matrix = np.array([((np.arange(24) - d) % 24) for d in range(24)])
    for d in range(24):
        for p in range(24):
            pmf_rel[rel_matrix[d,p]] += grid[d,p] / 24.0
    pmf_rel = pmf_rel / pmf_rel.sum()
    rel_hours = np.arange(24)
    mean_h = float((pmf_rel * rel_hours).sum())
    cdf = pmf_rel.cumsum()
    p95_h = int(np.searchsorted(cdf, 0.95))
    return mean_h, p95_h

# finding initial design based on all inputs
def initial_design(space_pmf, soj_grid, daily_mean, cv_4w, cv_dow, buffer=0.0):
    shares = compute_routed_size_shares(space_pmf, locker_family=(2,6,12,18))
    mean_h, p95_h = sojourn_stats(soj_grid)  # mean ≈3.95, p95 ≈ 11 on your data

    cv_daily = math.sqrt(cv_4w**2 + cv_dow**2)
    sigma = cv_daily * daily_mean
    q995 = daily_mean + 2.58*sigma

    N_float = q995 * (p95_h/24.0) * (1.0 + buffer)
    N = int(math.ceil(N_float))

    # bias shares toward mid sizes (6,12) to avoid upsizing pinch
    tuned = {2: max(0.15, shares.get(2,0.0)),
             6: min(0.50, shares.get(6,0.0) + 0.02),
             12: min(0.35, shares.get(12,0.0) + 0.01),
             18: max(0.08, shares.get(18,0.0))}

    s = sum(tuned.values())
    tuned = {k: v/s for k,v in tuned.items()}

    counts = {2: int(round(N*tuned[2])),
              6: int(round(N*tuned[6])),
              12: int(round(N*tuned[12])),
              18: int(round(N*tuned[18]))}

    drift = N - sum(counts.values())
    if drift != 0:
        # assign drift to the size with largest tuned share
        top = max(tuned, key=tuned.get)
        counts[top] += drift

    return {
        "TOTAL_LOCKERS": N,
        "COUNTS": counts,
        "SHARES": tuned,
        "MEAN_SOJ_H": mean_h,
        "P95_SOJ_H": p95_h,
        "Q995_DAY": q995,
        "CV_DAILY": cv_daily
    }

# simulating a design with task5 code

def simulate_design_with_task5(design_counts, total_lockers, replications=5):
    import task5  
    task5.Config.TOTAL_LOCKERS = int(total_lockers)
    task5.Config.LOCKER_MIX = {
        'Small':   {'size': 2,  'count': int(design_counts[2])},
        'Medium':  {'size': 6,  'count': int(design_counts[6])},
        'Large':   {'size': 12, 'count': int(design_counts[12])},
        'X-Large': {'size': 18, 'count': int(design_counts[18])},
    }

    results = []
    for r in range(replications):
        sim = task5.LockerBankSimulator(heuristic_func=task5.smarter_heuristic, random_seed=r+1,name="Task7")
        report = sim.run()
        results.append(report)
    df = pd.DataFrame(results)
    summary = df.mean(numeric_only=True)
    std = df.std(numeric_only=True)
    return df, summary, std

# neighborhood search to improve design. local search with +/- swaps and +/- total to reach service above 99.5%, then maximize profit
def improve_design(start_counts, start_total, max_iters=6, replications=5):
    current_counts = start_counts.copy()
    current_total = int(start_total)
    best_summary = None
    best_counts = None
    best_total = None

    def obj(summary):
        # lexicographic objective: first service level, then profit (neg total lockers as tiebreaker)
        return (
            float(summary.get("Service_Level_%", 0.0)),
            float(summary.get("Profit_$", -1e12)),
            -current_total
        )

    for it in range(max_iters):
        print(f"\n>>> Iteration {it+1}/{max_iters}: testing TOTAL={current_total}, counts={current_counts}")
        df, summ, std = simulate_design_with_task5(current_counts, current_total, replications=replications)
        if (best_summary is None) or (obj(summ) > obj(best_summary)):
            best_summary, best_counts, best_total = summ, current_counts.copy(), current_total

        service = float(summ.get("Service Level (%)", 0.0))
        if service >= 99.5:
            util = float(summ.get("Time-Weighted Utilization (%)", 0.0))
            if util < 25.0 and current_total > 20:
                # if over-service and low utilization, shrink
                size_order = sorted(current_counts.keys(), key=lambda s: current_counts[s], reverse=True)
                for s in size_order:
                    if current_counts[s] > 1:
                        current_counts[s] -= 1
                        current_total -= 1
                        if sum(current_counts.values()) == current_total:
                            break
                continue
            else:
                print("Service target reached; stopping.")
                return best_counts, best_total, best_summary

        # if service < 99.5, try to improve by adding lockers
        for s in [6, 12, 6, 12]:
            current_counts[s] += 1
            current_total += 1

    # return best found
    return best_counts, best_total, best_summary

# executing the main function to showcase the heuristic and compare baseline to recommended
def main():
    print("\n" + "="*70)
    print("TASK 7 - HEURISTIC RUNNER")
    print("="*70 + "\n")
    print("Loading input files...")
    space_pmf = load_space_pmf(os.path.join(GIVEN_DATA, "space.csv"))
    print("Loaded space.csv")
    
    soj_grid  = load_sojourn_matrix(os.path.join(GIVEN_DATA, "arrival_pickup.csv"))
    print("Loaded arrival_pickup.csv")
    
    seasonal, cv_4w, dow, cv_dow = load_seasonality(
        os.path.join(GIVEN_DATA, "4week_demand.csv"),
        os.path.join(GIVEN_DATA, "dayofweek_demand.csv"),
    )
    print("Loaded 4week_demand.csv and dayofweek_demand.csv")

    # daily mean: derived from task5 summary  
    daily_mean = None
    t5_sum_path = os.path.join(TASK5_OUTPUT, "task5_summary_smarter.csv")
    if os.path.exists(t5_sum_path):
        t5_sum = pd.read_csv(t5_sum_path)
        try:
            total_reqs = float(t5_sum.loc[t5_sum["Unnamed: 0"]=="Total Requests", "Mean"].values[0])
            days = 5*365.25
            daily_mean = total_reqs/days
            print("Loaded task5_summary_smarter.csv")
        except Exception as e:
            print(f"Could not extract daily mean from task5_summary_smarter.csv: {e}")
    
    if daily_mean is None:
        # very conservative fallback
        daily_mean = 220.0
        print("Using fallback daily mean: 220.0")

    print(f"\nDaily mean demand (estimated): {daily_mean:.2f}")

    # initial design computation
    print("\n" + "="*70)
    print("PHASE 1: INITIAL DESIGN")
    print("="*70)
    first = initial_design(space_pmf, soj_grid, daily_mean, cv_4w=cv_4w, cv_dow=cv_dow, buffer=0.0)
    print(json.dumps(first, indent=2))

    # simulate & improve design
    print("\n" + "="*70)
    print("PHASE 2+3: SIMULATION & IMPROVEMENT")
    print("="*70)
    best_counts, best_total, best_summary = improve_design(first["COUNTS"], first["TOTAL_LOCKERS"], max_iters=6, replications=5)
    
    print("\n" + "="*70)
    print("RECOMMENDED DESIGN")
    print("="*70)
    print(f"Total Lockers: {best_total}")
    print(f"Configuration: {best_counts}")
    print("\nSummary KPIs:")
    print(best_summary)

    # saving outputs
    rec_cfg = pd.DataFrame([
        {"Parameter":"Total_Lockers","Value":best_total},
        {"Parameter":"Small_Size","Value":2},
        {"Parameter":"Small_Count","Value":best_counts[2]},
        {"Parameter":"Medium_Size","Value":6},
        {"Parameter":"Medium_Count","Value":best_counts[6]},
        {"Parameter":"Large_Size","Value":12},
        {"Parameter":"Large_Count","Value":best_counts[12]},
        {"Parameter":"X-Large_Size","Value":18},
        {"Parameter":"X-Large_Count","Value":best_counts[18]},
    ])
    rec_cfg.to_csv(os.path.join(OUT_DIR, "task7_recommended_config.csv"), index=False)
    print(f"\n Saved: {os.path.join(OUT_DIR, 'task7_recommended_config.csv')}")

    best_summary.to_csv(os.path.join(OUT_DIR, "task7_summary_recommended.csv"), header=["Mean"])
    print(f" Saved: {os.path.join(OUT_DIR, 'task7_summary_recommended.csv')}")

    if os.path.exists(t5_sum_path):
        bsum = pd.read_csv(t5_sum_path).set_index("Unnamed: 0")["Mean"]
        comp = pd.DataFrame({"Baseline": bsum, "Recommended": best_summary})
        comp.to_csv(os.path.join(OUT_DIR, "task7_baseline_vs_recommended.csv"))
        print(f"Saved: {os.path.join(OUT_DIR, 'task7_baseline_vs_recommended.csv')}")
    else:
        print("\nBaseline summary not found; skipped comparison CSV.")

    print("\n" + "="*70)
    print(f"ALL OUTPUT FILES SAVED IN: {OUT_DIR}")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()