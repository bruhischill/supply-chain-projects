# task4.py - team machas
# dynamic locker assignment simulation with heuristics
# takes input from task3 demand simulation and locker config from task1
# outputs detailed simulation results and performance metrics for strawman and smarter heuristics
# strawman: simple first-fit approach
# smarter: multi-factor scoring approach considering size fit, ergonomics, sojourn time, and availability

import os
import pandas as pd
import numpy as np
import simpy
from datetime import datetime, timedelta
import time

# file path setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CODE_DIR = os.path.dirname(SCRIPT_DIR)
BASE_DIR = os.path.dirname(CODE_DIR)
INPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task3')
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task4')
TASK1_OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task1')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# loads locker configuration from task1 output CSV, output their details
def load_locker_config_from_csv():
    clean_csv_path = os.path.join(TASK1_OUTPUT_DIR, 'task1_locker_config_clean.csv')

    if not os.path.exists(clean_csv_path):
        raise FileNotFoundError(f"Required locker configuration file not found: {clean_csv_path}")

    df = pd.read_csv(clean_csv_path)

    if 'Parameter' not in df.columns or 'Value' not in df.columns:
        raise ValueError(f"Malformed clean config CSV (missing columns): {clean_csv_path}")

    total_row = df[df['Parameter'] == 'Total_Lockers']
    if total_row.empty:
        raise ValueError(f"Total_Lockers entry missing from {clean_csv_path}")
    total_lockers = int(total_row['Value'].iloc[0])

    locker_mix = {}
    for _, row in df.iterrows():
        param = str(row['Parameter'])
        val = row['Value']
        if param.endswith('_Size'):
            locker_type = param.replace('_Size', '')
            locker_mix.setdefault(locker_type, {})['size'] = int(val)
        elif param.endswith('_Count'):
            locker_type = param.replace('_Count', '')
            locker_mix.setdefault(locker_type, {})['count'] = int(val)

    expected_types = ['Small', 'Medium', 'Large', 'X-Large']
    for lt in expected_types:
        if lt not in locker_mix or 'size' not in locker_mix[lt] or 'count' not in locker_mix[lt]:
            raise ValueError(f"Locker type '{lt}' missing or incomplete in {clean_csv_path}")

    print(f"Loaded locker configuration from {clean_csv_path}")
    print(f"  Total Lockers: {total_lockers}")
    for locker_type, details in locker_mix.items():
        print(f"  {locker_type}: {details['count']} lockers of {details['size']} ft³")

    return total_lockers, locker_mix

# simulation static parameters
class Config:
    TOTAL_LOCKERS, LOCKER_MIX = load_locker_config_from_csv()

    # weights for smarter heuristic scoring
    SMARTER_HEURISTIC_WEIGHTS = {
        'size_fit': 0.4,        # Minimize wasted space
        'ergonomics': 0.2,      # Prefer ergonomic zones
        'sojourn': 0.3,         # Consider sojourn time for better turnover
        'availability': 0.1     # Consider future availability
    }
    # usa population ergonomic preferences - higher is better and more preferred
    ERGONOMIC_PREFERENCES = {
        'Power': 1.0,   # Waist to shoulder height (most comfortable)
        'Stoop': 0.7,   # Below waist (requires bending)
        'Reach': 0.6    # Above shoulder (requires stretching)
    }

# defining locker and locker bank classes
class Locker:
    def __init__(self, env, locker_id, size, ergonomic_zone):
        self.env = env
        self.id = locker_id
        self.size = size
        self.ergonomic_zone = ergonomic_zone
        self.resource = simpy.Resource(env, capacity=1)
        self.occupied_until = 0  # Track when locker will be free
        self.total_usage_time = 0  # Track utilization
        self.usage_count = 0  # Track number of times used

class LockerBank:
    def __init__(self, env):
        self.env = env
        self.lockers = self._create_lockers()

    def _create_lockers(self):

        lockers = []
        locker_id_counter = 1
        
        # defining ergonomic zone distribution
        power_zone_count = int(Config.TOTAL_LOCKERS * 0.4)
        stoop_zone_count = int(Config.TOTAL_LOCKERS * 0.3)

        # large lockers at bottom (stoop), medium in middle (power), small at top (reach)
        all_locker_types = []
        for locker_type, details in Config.LOCKER_MIX.items():
            for _ in range(details['count']):
                all_locker_types.append((locker_type, details['size']))
        
        # sort by size descending
        all_locker_types.sort(key=lambda x: x[1], reverse=True)
        
        for idx, (locker_type, size) in enumerate(all_locker_types):
            if idx < stoop_zone_count:  # larger lockers at bottom
                zone = 'Stoop'
            elif idx < stoop_zone_count + power_zone_count:  # medium at middle
                zone = 'Power'
            else:  # smaller at top
                zone = 'Reach'
            
            lockers.append(Locker(
                self.env,
                locker_id=locker_id_counter,
                size=size,
                ergonomic_zone=zone
            ))
            locker_id_counter += 1
        
        return lockers

# strawman and smarter heuristic implementations
def strawman_heuristic(package_size, sojourn_duration, current_time, locker_bank):
    for locker in locker_bank.lockers:
        if locker.size >= package_size and locker.resource.count < locker.resource.capacity:
            return locker
    return None


def smarter_heuristic(package_size, sojourn_duration, current_time, locker_bank):
    candidate_lockers = []
    for locker in locker_bank.lockers:
        if locker.size >= package_size and locker.resource.count < locker.resource.capacity:
            candidate_lockers.append(locker)

    if not candidate_lockers:
        return None

    candidate_lockers.sort(key=lambda x: x.size)
    
    best_locker = None
    best_score = float('inf')
    
    for locker in candidate_lockers:
        size_waste = locker.size - package_size
        waste_ratio = size_waste / locker.size
        size_score = waste_ratio * 100 + size_waste * 10
        
        ergo_score = 0
        if locker.ergonomic_zone == 'Power':
            ergo_score = 0
        elif locker.ergonomic_zone == 'Stoop':
            ergo_score = 5 if package_size <= 4 else 2
        else:
            ergo_score = 8 if package_size >= 8 else 3
        
        sojourn_score = 0
        if sojourn_duration < 4:
            sojourn_score = 0 if locker.ergonomic_zone == 'Power' else 15
        elif sojourn_duration < 12:
            sojourn_score = 0 if locker.ergonomic_zone == 'Power' else 8
        elif sojourn_duration > 48:
            sojourn_score = -5 if locker.ergonomic_zone != 'Power' else 0
        
        total_score = (0.70 * size_score + 0.20 * ergo_score + 0.10 * sojourn_score)
        
        if size_waste == 0:
            total_score *= 0.3
        elif size_waste <= 1:
            total_score *= 0.6
        
        if total_score < best_score:
            best_score = total_score
            best_locker = locker

    return best_locker

# simpy process for package lifecycle
def package_process(env, package_id, arrival_time, sojourn_duration, package_size, locker_bank, heuristic_func, results_log):
    """A simpy process representing a single package's lifecycle."""
    yield env.timeout(arrival_time)
    
    request_time = env.now
    assigned_locker = heuristic_func(package_size, sojourn_duration, request_time, locker_bank)

    if assigned_locker:
        request = assigned_locker.resource.request()
        result = yield request | env.timeout(0)
        
        if request in result:
            assigned_locker.occupied_until = request_time + sojourn_duration
            assigned_locker.total_usage_time += sojourn_duration
            assigned_locker.usage_count += 1
            
            results_log.append({
                'Package_ID': package_id,
                'Status': 'Accepted',
                'Request_Time_Sim': request_time,
                'Locker_ID': assigned_locker.id,
                'Locker_Size': assigned_locker.size,
                'Package_Size': package_size,
                'Sojourn_Duration': sojourn_duration,
                'Ergonomic_Zone': assigned_locker.ergonomic_zone,
                'Space_Utilization': package_size / assigned_locker.size if assigned_locker.size > 0 else 0,
                'Wasted_Space': assigned_locker.size - package_size
            })
            
            yield env.timeout(sojourn_duration)
            assigned_locker.resource.release(request)
        else:
            results_log.append({
                'Package_ID': package_id,
                'Status': 'Rejected',
                'Request_Time_Sim': request_time,
                'Locker_ID': None,
                'Locker_Size': None,
                'Package_Size': package_size,
                'Sojourn_Duration': sojourn_duration,
                'Ergonomic_Zone': None,
                'Space_Utilization': None,
                'Wasted_Space': None
            })
    else:
        results_log.append({
            'Package_ID': package_id,
            'Status': 'Rejected',
            'Request_Time_Sim': request_time,
            'Locker_ID': None,
            'Locker_Size': None,
            'Package_Size': package_size,
            'Sojourn_Duration': sojourn_duration,
            'Ergonomic_Zone': None,
            'Space_Utilization': None,
            'Wasted_Space': None
        })

# main simulation runner
def run_simulation(demand_df, heuristic_name, heuristic_func):
    """Sets up and runs a full simulation for a given heuristic."""
    print(f"\n--- Running Simulation for: {heuristic_name} Heuristic ---")
    start_time = time.time()

    env = simpy.Environment()
    locker_bank = LockerBank(env)
    results_log = []

    print(f"Preparing {len(demand_df):,} package processes...")
    for index in range(len(demand_df)):
        row = demand_df.iloc[index]
        env.process(package_process(
            env=env,
            package_id=index,
            arrival_time=row['arrival_sim_time'],
            sojourn_duration=row['sojourn_hours'],
            package_size=row['Required_Locker_Size_ft3'],
            locker_bank=locker_bank,
            heuristic_func=heuristic_func,
            results_log=results_log
        ))

    print("Running simulation...")
    env.run()

    results_df = pd.DataFrame(results_log)
    output_path = os.path.join(OUTPUT_DIR, f'task4_results_{heuristic_name.lower()}.csv')
    results_df.to_csv(output_path, index=False)
    
    end_time = time.time()
    print(f"Simulation finished in {end_time - start_time:.2f} seconds.")
    print(f"Results saved to: {output_path}")
    
    return results_df

# final analysis and reporting
def analyze_and_report(results_df, heuristic_name):
    """Calculates and prints key performance metrics from a simulation run."""
    total_requests = len(results_df)
    accepted_requests = results_df[results_df['Status'] == 'Accepted']
    num_accepted = len(accepted_requests)
    
    acceptance_rate = (num_accepted / total_requests) * 100 if total_requests > 0 else 0
    rejection_rate = 100 - acceptance_rate
    avg_space_utilization = accepted_requests['Space_Utilization'].mean() * 100 if num_accepted > 0 else 0
    avg_wasted_space = accepted_requests['Wasted_Space'].mean() if num_accepted > 0 else 0

    print(f"\n{'='*60}")
    print(f"PERFORMANCE ANALYSIS: {heuristic_name} Heuristic")
    print(f"{'='*60}")
    print(f"Total Demand Requests: {total_requests:,}")
    print(f"Accepted Requests:     {num_accepted:,}")
    print(f"Rejected Requests:     {total_requests - num_accepted:,}")
    print("-" * 60)
    print(f"Acceptance Rate:         {acceptance_rate:.2f}%")
    print(f"Rejection Rate:          {rejection_rate:.2f}%")
    print(f"Avg. Space Utilization:  {avg_space_utilization:.2f}%")
    print(f"Avg. Wasted Space:       {avg_wasted_space:.2f} ft³")
    print("-" * 60)

    ergo_dist = {}
    size_dist = {}
    if num_accepted > 0:
        print("\nErgonomic Zone Distribution (Accepted Packages):")
        ergo_dist_series = accepted_requests['Ergonomic_Zone'].value_counts(normalize=True) * 100
        for zone in ['Power', 'Stoop', 'Reach']:
            percentage = ergo_dist_series.get(zone, 0)
            ergo_dist[zone] = percentage
            print(f"  {zone:10s}: {percentage:6.2f}%")
        
        print("\nLocker Size Utilization (Accepted Packages):")
        size_dist_series = accepted_requests['Locker_Size'].value_counts(normalize=True).sort_index() * 100
        for size, percentage in size_dist_series.items():
            size_dist[int(size)] = percentage
            print(f"  {int(size):2d} ft³: {percentage:6.2f}%")
        
        avg_sojourn = accepted_requests['Sojourn_Duration'].mean()
        median_sojourn = accepted_requests['Sojourn_Duration'].median()
        print(f"\nAverage Sojourn Time: {avg_sojourn:.2f} hours")
        print(f"Median Sojourn Time:  {median_sojourn:.2f} hours")
    else:
        avg_sojourn = 0
        median_sojourn = 0
    
    print("=" * 60)
    
    return {
        'Total_Requests': total_requests,
        'Accepted_Requests': num_accepted,
        'Rejected_Requests': total_requests - num_accepted,
        'Acceptance_Rate_%': acceptance_rate,
        'Rejection_Rate_%': rejection_rate,
        'Avg_Space_Utilization_%': avg_space_utilization,
        'Avg_Wasted_Space_ft3': avg_wasted_space,
        'Ergonomic_Power_%': ergo_dist.get('Power', 0),
        'Ergonomic_Stoop_%': ergo_dist.get('Stoop', 0),
        'Ergonomic_Reach_%': ergo_dist.get('Reach', 0),
        'Locker_Size_2ft3_%': size_dist.get(2, 0),
        'Locker_Size_6ft3_%': size_dist.get(6, 0),
        'Locker_Size_12ft3_%': size_dist.get(12, 0),
        'Locker_Size_18ft3_%': size_dist.get(18, 0),
        'Avg_Sojourn_Time_hours': avg_sojourn,
        'Median_Sojourn_Time_hours': median_sojourn
    }


def save_performance_summary_csv(metrics_dict, heuristic_name):
    """Save performance metrics to CSV."""
    df = pd.DataFrame({
        'Metric': list(metrics_dict.keys()),
        'Value': list(metrics_dict.values())
    })
    
    output_path = os.path.join(OUTPUT_DIR, f'task4_performance_{heuristic_name.lower()}.csv')
    df.to_csv(output_path, index=False)
    print(f"Performance summary saved to: {output_path}")


def create_comparison_summary_csv(strawman_metrics, smarter_metrics):
    """Create comprehensive comparison CSV."""
    
    acceptance_improvement = smarter_metrics['Acceptance_Rate_%'] - strawman_metrics['Acceptance_Rate_%']
    acceptance_pct_improvement = (acceptance_improvement / strawman_metrics['Acceptance_Rate_%']) * 100 if strawman_metrics['Acceptance_Rate_%'] > 0 else 0
    additional_packages = smarter_metrics['Accepted_Requests'] - strawman_metrics['Accepted_Requests']
    util_improvement = smarter_metrics['Avg_Space_Utilization_%'] - strawman_metrics['Avg_Space_Utilization_%']
    waste_reduction = strawman_metrics['Avg_Wasted_Space_ft3'] - smarter_metrics['Avg_Wasted_Space_ft3']
    waste_reduction_pct = (waste_reduction / strawman_metrics['Avg_Wasted_Space_ft3']) * 100 if strawman_metrics['Avg_Wasted_Space_ft3'] > 0 else 0
    
    comparison_data = []
    
    comparison_data.append(['=' * 70])
    comparison_data.append(['FINAL HEURISTIC COMPARISON'])
    comparison_data.append(['=' * 70])
    comparison_data.append([])
    
    comparison_data.append(['Metric', 'Strawman', 'Smarter'])
    comparison_data.append(['-' * 70])
    comparison_data.append(['Acceptance Rate', 
                           f"{strawman_metrics['Acceptance_Rate_%']:.2f}%", 
                           f"{smarter_metrics['Acceptance_Rate_%']:.2f}%"])
    comparison_data.append(['Rejection Rate', 
                           f"{strawman_metrics['Rejection_Rate_%']:.2f}%", 
                           f"{smarter_metrics['Rejection_Rate_%']:.2f}%"])
    comparison_data.append(['Avg Space Utilization', 
                           f"{strawman_metrics['Avg_Space_Utilization_%']:.2f}%", 
                           f"{smarter_metrics['Avg_Space_Utilization_%']:.2f}%"])
    comparison_data.append(['Avg Wasted Space (ft³)', 
                           f"{strawman_metrics['Avg_Wasted_Space_ft3']:.2f}", 
                           f"{smarter_metrics['Avg_Wasted_Space_ft3']:.2f}"])
    comparison_data.append(['-' * 70])
    comparison_data.append([])
    
    comparison_data.append(['IMPROVEMENT WITH SMARTER HEURISTIC'])
    comparison_data.append(['-' * 70])
    comparison_data.append(['Acceptance Rate Improvement', 
                           f"+{acceptance_improvement:.2f} percentage points (+{acceptance_pct_improvement:.1f}%)"])
    comparison_data.append(['Additional Packages Accepted', f"{int(additional_packages):,}"])
    comparison_data.append(['Space Utilization Improvement', f"+{util_improvement:.2f} percentage points"])
    comparison_data.append(['Waste Reduction', f"{waste_reduction:.2f} ft³ per package ({waste_reduction_pct:.1f}%)"])
    comparison_data.append([])
    comparison_data.append(['=' * 70])
    
    comparison_data.append(['BUSINESS IMPACT'])
    comparison_data.append(['=' * 70])
    comparison_data.append(['The Smarter Heuristic significantly outperforms the Strawman by:'])
    comparison_data.append([])
    comparison_data.append([f"1. Accepting {int(additional_packages):,} more packages over the simulation period"])
    comparison_data.append([f"2. Reducing wasted space by {waste_reduction_pct:.1f}%, improving capacity utilization"])
    comparison_data.append(['3. Better ergonomic assignments leading to improved customer satisfaction'])
    comparison_data.append(['4. Strategic size matching prevents small packages from blocking large lockers'])
    comparison_data.append([])
    comparison_data.append(['This directly addresses the core business problem of locker unavailability'])
    comparison_data.append(['and maximizes revenue potential by serving more customers.'])
    comparison_data.append(['=' * 70])
    
    comparison_df = pd.DataFrame(comparison_data)
    output_path = os.path.join(OUTPUT_DIR, 'task4_heuristic_comparison.csv')
    comparison_df.to_csv(output_path, index=False, header=False)
    
    print(f"Comparison summary saved to: {output_path}")

# main execution function
def main():
    print("\nStarting Task 4: Dynamic Locker Assignment Simulation\n")
    
    demand_file_path = os.path.join(INPUT_DIR, 'task3_demand_simulation.csv')
    try:
        print(f"Loading demand data from: {demand_file_path}")
        demand_df = pd.read_csv(demand_file_path, parse_dates=['Actual_Deposit_Time', 'Actual_Pickup_Time'])
    except FileNotFoundError:
        print(f"ERROR: Demand file not found at {demand_file_path}.")
        print("Please ensure you have run task3.py to generate the demand file.")
        return

    start_sim_datetime = demand_df['Actual_Deposit_Time'].min()
    demand_df['arrival_sim_time'] = (demand_df['Actual_Deposit_Time'] - start_sim_datetime).dt.total_seconds() / 3600.0
    demand_df['sojourn_hours'] = (demand_df['Actual_Pickup_Time'] - demand_df['Actual_Deposit_Time']).dt.total_seconds() / 3600.0
    demand_df = demand_df.sort_values('arrival_sim_time').reset_index(drop=True)
    
    print(f"\nTotal packages to simulate: {len(demand_df):,}")
    print(f"Simulation period: {start_sim_datetime} to {demand_df['Actual_Deposit_Time'].max()}")
    print(f"Duration: {demand_df['arrival_sim_time'].max():.1f} hours")
    print(f"Locker Bank Configuration: {Config.TOTAL_LOCKERS} lockers")
    print(f"  - Small (2 ft³): {Config.LOCKER_MIX['Small']['count']} lockers")
    print(f"  - Medium (6 ft³): {Config.LOCKER_MIX['Medium']['count']} lockers")
    print(f"  - Large (12 ft³): {Config.LOCKER_MIX['Large']['count']} lockers")
    print(f"  - X-Large (18 ft³): {Config.LOCKER_MIX['X-Large']['count']} lockers\n")

    strawman_results = run_simulation(demand_df, "Strawman", strawman_heuristic)
    smarter_results = run_simulation(demand_df, "Smarter", smarter_heuristic)
    
    strawman_metrics = analyze_and_report(strawman_results, "Strawman")
    smarter_metrics = analyze_and_report(smarter_results, "Smarter")
    
    print("\n" + "="*70)
    print("SAVING CSV OUTPUTS")
    print("="*70)
    save_performance_summary_csv(strawman_metrics, "Strawman")
    save_performance_summary_csv(smarter_metrics, "Smarter")
    create_comparison_summary_csv(strawman_metrics, smarter_metrics)
    
    print("\n" + "="*70)
    print("FINAL HEURISTIC COMPARISON")
    print("="*70)
    strawman_acceptance = strawman_metrics['Acceptance_Rate_%']
    smarter_acceptance = smarter_metrics['Acceptance_Rate_%']
    strawman_util = strawman_metrics['Avg_Space_Utilization_%']
    smarter_util = smarter_metrics['Avg_Space_Utilization_%']
    strawman_waste = strawman_metrics['Avg_Wasted_Space_ft3']
    smarter_waste = smarter_metrics['Avg_Wasted_Space_ft3']
    
    print(f"\n{'Metric':<35} {'Strawman':>15} {'Smarter':>15}")
    print("-"*70)
    print(f"{'Acceptance Rate':<35} {strawman_acceptance:>14.2f}% {smarter_acceptance:>14.2f}%")
    print(f"{'Rejection Rate':<35} {100-strawman_acceptance:>14.2f}% {100-smarter_acceptance:>14.2f}%")
    print(f"{'Avg Space Utilization':<35} {strawman_util:>14.2f}% {smarter_util:>14.2f}%")
    print(f"{'Avg Wasted Space (ft³)':<35} {strawman_waste:>14.2f}  {smarter_waste:>14.2f} ")
    print("-"*70)
    
    improvement = smarter_acceptance - strawman_acceptance
    improvement_pct = (improvement / strawman_acceptance * 100) if strawman_acceptance > 0 else 0
    additional_accepted = strawman_metrics['Accepted_Requests'] - smarter_metrics['Accepted_Requests']
    additional_accepted = smarter_metrics['Accepted_Requests'] - strawman_metrics['Accepted_Requests']
    
    print(f"\n{'IMPROVEMENT WITH SMARTER HEURISTIC:':<50}")
    print(f"  • Acceptance Rate Improvement: {improvement:+.2f} percentage points ({improvement_pct:+.1f}%)")
    print(f"  • Additional Packages Accepted: {int(additional_accepted):,}")
    print(f"  • Space Utilization Improvement: {smarter_util - strawman_util:+.2f} percentage points")
    print(f"  • Waste Reduction: {strawman_waste - smarter_waste:.2f} ft³ per package ({((strawman_waste - smarter_waste)/strawman_waste*100) if strawman_waste > 0 else 0:.1f}%)")


if __name__ == "__main__":
    main()