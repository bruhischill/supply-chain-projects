# task5.py - team machas
# comprehensive operational simulator for locker bank system
# implements strawman and smarter heuristics and compares results

import simpy
import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import time
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# file path setup 
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CODE_DIR = os.path.dirname(SCRIPT_DIR)
BASE_DIR = os.path.dirname(CODE_DIR)
GIVEN_DATA_DIR = os.path.join(BASE_DIR, 'given_data')
TASK1_OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task1')
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task5')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# load locker configuration from task 1 output
def load_locker_config_from_csv():
    clean_csv_path = os.path.join(TASK1_OUTPUT_DIR, 'task1_locker_config_clean.csv')
    
    if not os.path.exists(clean_csv_path):
        raise FileNotFoundError(f"Required file not found: {clean_csv_path}")
    
    df = pd.read_csv(clean_csv_path)
    
    total_row = df[df['Parameter'] == 'Total_Lockers']
    if total_row.empty:
        raise ValueError("Total_Lockers missing from config")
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
    
    print(f"  Loaded locker configuration from Task 1:")
    print(f"  Total Lockers: {total_lockers}")
    for locker_type, details in locker_mix.items():
        print(f"  {locker_type}: {details['count']} lockers × {details['size']} ft³")
    
    return total_lockers, locker_mix

# configuration static parameters
class Config:
    TOTAL_LOCKERS, LOCKER_MIX = load_locker_config_from_csv()
    YEARS = 5
    START_DATE = datetime(2025, 1, 1)
    SIM_REPLICATIONS = 5
    ENABLE_DAILY_STATS = True
    
    # financial parameters
    FRAME_PER_LOCKER = 250
    COMPUTER_SCREEN_PER_BANK = 1000
    INSTALLATION_PER_BANK = 2500
    LOCKER_COSTS = {'Small': 50, 'Medium': 75, 'Large': 125, 'X-Large': 250}
    LEASE_ANNUAL = 5000
    ENERGY_ANNUAL = 1000
    MAINTENANCE_PER_LOCKER_ANNUAL = 50
    
    @classmethod
    def get_revenue_fee(cls, parcel_size):
        size_map = {2: 1.00, 4: 1.50, 6: 1.75, 8: 2.25, 12: 2.75, 16: 3.50, 18: 4.00}
        for size in sorted(size_map.keys()):
            if parcel_size <= size:
                return size_map[size]
        return size_map[18]  
    
    SURCHARGE_RATE = 0.20
    SURCHARGE_TIME_EXTENSION_RATE = 0.20

# data models for demand generation
class DemandModels:
    def __init__(self):
        df_demand = self._load_data('demand_table.csv', dtype={'Scenario': str}, index_col='Scenario')
        self.initial_probs = df_demand[df_demand['Demand'].isnull()].loc[:, '1.1':'1.3'].iloc[0].dropna()
        self.initial_probs = self.initial_probs / self.initial_probs.sum()
        
        df_demand.dropna(subset=['Demand'], inplace=True)
        self.demand_map = df_demand['Demand'].to_dict()
        self.transition_matrix = df_demand.loc[:, '1.1':'5.5'].fillna(0)
        
        df_seasonal = self._load_data('4week_demand.csv')
        self.seasonal_shares = df_seasonal.iloc[0, 1:14].astype(float).values
        self.seasonal_shares = self.seasonal_shares / self.seasonal_shares.sum()
        self.weekly_cv = float(df_seasonal.iloc[1, 1])
        
        df_weekly = self._load_data('dayofweek_demand.csv')
        self.weekly_shares = df_weekly.iloc[0, 1:8].astype(float).values
        self.weekly_shares = self.weekly_shares / self.weekly_shares.sum()
        
        df_sojourn = self._load_data('arrival_pickup.csv', header=2, index_col=1).iloc[:24, 1:-1]
        df_sojourn.columns = pd.to_numeric(df_sojourn.columns)
        df_sojourn.index = pd.to_numeric(df_sojourn.index)
        self.deposit_hour_probs = (df_sojourn.sum(axis=1) / df_sojourn.sum().sum()).values
        self.deposit_hour_probs = self.deposit_hour_probs / self.deposit_hour_probs.sum()
        self.sojourn_matrix = df_sojourn.div(df_sojourn.sum(axis=1), axis=0).fillna(0)
        
        df_space = self._load_data('space.csv')
        self.parcel_size_probs = df_space.iloc[1, 1:19].astype(float).values
        self.parcel_size_probs = self.parcel_size_probs / self.parcel_size_probs.sum()
        self.parcel_sizes = pd.to_numeric(df_space.iloc[0, 1:19].values)

    def _load_data(self, file_name, **kwargs):
        path = os.path.join(GIVEN_DATA_DIR, file_name)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Data file not found: {path}")
        return pd.read_csv(path, **kwargs)

# locker models
class Locker:
    def __init__(self, env, locker_id, size, locker_type, ergonomic_zone):
        self.id = locker_id
        self.size = size
        self.type = locker_type
        self.ergonomic_zone = ergonomic_zone
        self.resource = simpy.Resource(env, capacity=1)
        self.usage_count = 0

class LockerBank:
    def __init__(self, env):
        self.lockers = []
        self.total_volume = 0
        locker_id_counter = 1
        
        power_zone_count = int(Config.TOTAL_LOCKERS * 0.4)
        stoop_zone_count = int(Config.TOTAL_LOCKERS * 0.3)
        
        all_locker_types = []
        for locker_type, details in Config.LOCKER_MIX.items():
            for _ in range(details['count']):
                all_locker_types.append((locker_type, details['size']))
        
        all_locker_types.sort(key=lambda x: x[1], reverse=True)
        
        for idx, (locker_type, size) in enumerate(all_locker_types):
            if idx < stoop_zone_count:
                zone = 'Stoop'
            elif idx < stoop_zone_count + power_zone_count:
                zone = 'Power'
            else:
                zone = 'Reach'
            
            self.lockers.append(Locker(env, locker_id_counter, size, locker_type, zone))
            self.total_volume += size
            locker_id_counter += 1

# metrics tracking
class MetricsTracker:
    def __init__(self, start_date):
        self.start_date = start_date
        self.total_requests = 0
        self.accepted_requests = 0
        self.total_revenue = 0
        self.hourly_occupied_volume = []
        self._day_rows = []
        self._day_totals = {"demand": 0, "accepted": 0, "rejected": 0, "revenue": 0.0}
        
        total_capex, annual_opex = self._calculate_costs()
        self.annual_cost = annual_opex + (total_capex / Config.YEARS)
        
    def _calculate_costs(self):
        frame_cost = Config.TOTAL_LOCKERS * Config.FRAME_PER_LOCKER
        locker_module_cost = sum(
            Config.LOCKER_COSTS[l_type] * details['count']
            for l_type, details in Config.LOCKER_MIX.items()
        )
        total_capex = frame_cost + locker_module_cost + \
                     Config.COMPUTER_SCREEN_PER_BANK + Config.INSTALLATION_PER_BANK
        maintenance = Config.TOTAL_LOCKERS * Config.MAINTENANCE_PER_LOCKER_ANNUAL
        annual_opex = Config.LEASE_ANNUAL + Config.ENERGY_ANNUAL + maintenance
        return total_capex, annual_opex

    def record_request(self):
        self.total_requests += 1
        self._day_totals["demand"] += 1

    def record_acceptance(self, locker, parcel_size):
        self.accepted_requests += 1
        self._day_totals["accepted"] += 1
        fee = Config.get_revenue_fee(parcel_size)
        self.total_revenue += fee
        self._day_totals["revenue"] += fee
        locker.usage_count += 1
        return fee
    
    def record_rejection(self):
        self._day_totals["rejected"] += 1
    
    def record_surcharge(self, base_fee, desired, actual):
        if desired > 0:
            extension = (actual - desired) / desired
            if extension > Config.SURCHARGE_TIME_EXTENSION_RATE:
                surcharges = int(extension / Config.SURCHARGE_TIME_EXTENSION_RATE)
                extra = surcharges * Config.SURCHARGE_RATE * base_fee
                self.total_revenue += extra
                self._day_totals["revenue"] += extra
    
    def close_day(self, locker_bank, env_now):
        day = self.start_date + timedelta(hours=env_now)
        util = (np.mean(self.hourly_occupied_volume[-24:]) / locker_bank.total_volume * 100) \
            if len(self.hourly_occupied_volume) >= 24 else 0.0
        sl = 100 * self._day_totals["accepted"] / max(1, self._day_totals["demand"])
        self._day_rows.append({
            "date": day.date().isoformat(),
            "total_demand": self._day_totals["demand"],
            "accepted": self._day_totals["accepted"],
            "rejected": self._day_totals["rejected"],
            "service_level_pct": sl,
            "utilization_pct": util,
            "revenue": round(self._day_totals["revenue"], 4),
            "profit": round(self._day_totals["revenue"], 4)
        })
        self._day_totals = {"demand": 0, "accepted": 0, "rejected": 0, "revenue": 0.0}
    
    def generate_report(self, locker_bank):
        service_level = (self.accepted_requests / self.total_requests * 100) \
                       if self.total_requests > 0 else 100.0
        avg_util = (np.mean(self.hourly_occupied_volume) / locker_bank.total_volume * 100) \
                   if len(self.hourly_occupied_volume) > 0 else 0
        total_cost = self.annual_cost * Config.YEARS
        profit = self.total_revenue - total_cost
        
        return {
            "Total_Requests": self.total_requests,
            "Accepted": self.accepted_requests,
            "Service_Level_%": service_level,
            "Utilization_%": avg_util,
            "Revenue_$": self.total_revenue,
            "Cost_$": total_cost,
            "Profit_$": profit,
            "Annual_Profit_$": profit / Config.YEARS
        }
    
    @property
    def daily_df(self):
        return pd.DataFrame(self._day_rows)

# heuristics for locker assignment both strategies
def strawman_heuristic(package_size, sojourn_duration, locker_bank):
    for locker in locker_bank.lockers:
        if locker.size >= package_size and locker.resource.count == 0:
            return locker
    return None

def smarter_heuristic(package_size, sojourn_duration, locker_bank):
    candidates = [l for l in locker_bank.lockers 
                 if l.size >= package_size and l.resource.count == 0]
    if not candidates:
        return None
    
    best_locker = None
    best_waste = float('inf')
    
    for locker in candidates:
        waste = locker.size - package_size
        if waste < best_waste:
            best_waste = waste
            best_locker = locker
    
    return best_locker

# simulator class for locker bank
class LockerBankSimulator:
    def __init__(self, heuristic_func, random_seed, name):
        self.rng = np.random.default_rng(random_seed)
        self.heuristic_func = heuristic_func
        self.name = name
        self.models = DemandModels()
        self.env = simpy.Environment()
        self.locker_bank = LockerBank(self.env)
        self.metrics = MetricsTracker(Config.START_DATE)

    def run(self):
        self.env.process(self.demand_generator())
        self.env.process(self.hourly_monitor())
        self.env.process(self.day_closer())
        self.env.run(until=Config.YEARS * 365.25 * 24)
        return self.metrics.generate_report(self.locker_bank)

    def hourly_monitor(self):
        while True:
            occupied = sum(l.size for l in self.locker_bank.lockers if l.resource.count > 0)
            self.metrics.hourly_occupied_volume.append(occupied)
            yield self.env.timeout(1)
    
    def day_closer(self):
        while True:
            yield self.env.timeout(24)
            self.metrics.close_day(self.locker_bank, self.env.now)

    def demand_generator(self):
        current_date = Config.START_DATE
        end_date = current_date + timedelta(days=Config.YEARS * 365.25)
        annual_demand = 0
        current_scenario = ''

        while current_date < end_date:
            if current_date.year > (current_date - timedelta(days=1)).year or annual_demand == 0:
                year_idx = current_date.year - Config.START_DATE.year + 1
                if year_idx == 1:
                    current_scenario = self.rng.choice(
                        self.models.initial_probs.index, 
                        p=self.models.initial_probs.values
                    )
                else:
                    prev_row = self.models.transition_matrix.loc[current_scenario].dropna()
                    if len(prev_row) > 0 and prev_row.sum() > 0:
                        prev_row = prev_row / prev_row.sum()
                        current_scenario = self.rng.choice(prev_row.index, p=prev_row.values)
                annual_demand = self.models.demand_map[current_scenario]
            
            day_of_year = current_date.timetuple().tm_yday - 1
            period = min(day_of_year // 28, 12)
            day_of_week = (current_date.weekday() + 1) % 7
            
            expected = (annual_demand * self.models.seasonal_shares[period] / 28) * \
                      (self.models.weekly_shares[day_of_week] / (1/7))
            stdev = expected * self.models.weekly_cv
            num_parcels = max(0, int(self.rng.normal(expected, stdev)))
            
            if num_parcels > 0:
                deposit_hours = self.rng.choice(24, size=num_parcels, 
                                               p=self.models.deposit_hour_probs)
                parcel_sizes = self.rng.choice(self.models.parcel_sizes, size=num_parcels,
                                              p=self.models.parcel_size_probs)

                for i in range(num_parcels):
                    self.metrics.record_request()
                    
                    dep_hour = int(deposit_hours[i])
                    pickup_probs = self.models.sojourn_matrix.loc[dep_hour].values
                    pickup_hour = int(self.rng.choice(24, p=pickup_probs))
                    
                    sojourn = (pickup_hour - dep_hour + 24) % 24 + self.rng.uniform(0, 1)
                    actual_sojourn = max(1.5, min(180, sojourn + self.rng.normal(0, sojourn * 0.2)))
                    
                    dep_minute = self.rng.uniform(0, 60)
                    arrival = (current_date - Config.START_DATE).total_seconds()/3600 + \
                             dep_hour + dep_minute/60

                    package = {
                        'size': float(parcel_sizes[i]),
                        'arrival_time': arrival,
                        'desired_sojourn': sojourn,
                        'actual_sojourn': actual_sojourn
                    }
                    self.env.process(self.package_process(package))
            
            yield self.env.timeout(24)
            current_date += timedelta(days=1)

    def package_process(self, package):
        yield self.env.timeout(package['arrival_time'] - self.env.now)
        
        locker = self.heuristic_func(package['size'], package['actual_sojourn'], 
                                     self.locker_bank)
        if locker:
            base_fee = self.metrics.record_acceptance(locker, package['size'])
            with locker.resource.request() as request:
                yield request
                yield self.env.timeout(package['actual_sojourn'])
            self.metrics.record_surcharge(base_fee, package['desired_sojourn'], 
                                         package['actual_sojourn'])
        else:
            self.metrics.record_rejection()

# runner and collector
def run_and_collect(name, func, reps, seed_base=123):
    print(f"\n{'='*70}")
    print(f" Running {name} Heuristic ({reps} replications)")
    print(f"{'='*70}")
    
    all_results = []
    all_daily = []
    
    for i in range(reps):
        print(f"\n  Replication {i+1}/{reps}...")
        simulator = LockerBankSimulator(func, seed_base + i, name)
        result = simulator.run()
        all_results.append(result)
        
        if Config.ENABLE_DAILY_STATS and not simulator.metrics.daily_df.empty:
            df = simulator.metrics.daily_df.copy()
            df["run_id"] = i
            all_daily.append(df)
        
        print(f"    ✓ Profit: ${result['Profit_$']:,.0f} | Service Level: {result['Service_Level_%']:.2f}%")
    
    # save summary
    df_runs = pd.DataFrame(all_results)
    summary = pd.DataFrame({
        "Mean": df_runs.mean(numeric_only=True),
        "Std_Dev": df_runs.std(numeric_only=True)
    })
    summary_path = os.path.join(OUTPUT_DIR, f"task5_summary_{name.lower()}.csv")
    summary.to_csv(summary_path)
    print(f"\n  ✓ Summary saved: task5_summary_{name.lower()}.csv")
    
    # save daily stats
    if all_daily:
        daily = pd.concat(all_daily, ignore_index=True)
        daily_path = os.path.join(OUTPUT_DIR, f"task5_daily_stats_{name.lower()}.csv")
        daily.to_csv(daily_path, index=False)
        print(f"  ✓ Daily stats saved: task5_daily_stats_{name.lower()}.csv")
    
    return df_runs

def write_comparison(df_strawman, df_smarter):
    cols = ["Total_Requests", "Accepted", "Service_Level_%", "Utilization_%", 
            "Revenue_$", "Cost_$", "Profit_$", "Annual_Profit_$"]
    
    strawman_mean = df_strawman[cols].mean(numeric_only=True).to_frame().T
    smarter_mean = df_smarter[cols].mean(numeric_only=True).to_frame().T
    
    strawman_mean["Heuristic"] = "Strawman"
    smarter_mean["Heuristic"] = "Smarter"
    
    comparison = pd.concat([strawman_mean, smarter_mean], ignore_index=True)
    comparison = comparison[["Heuristic"] + cols]
    
    comparison_path = os.path.join(OUTPUT_DIR, "task5_strawman_vs_smarter.csv")
    comparison.to_csv(comparison_path, index=False)
    print(f"\n  Comparison saved: task5_strawman_vs_smarter.csv")
    
    return comparison

# main execution
if __name__ == '__main__':
    print("\n" + "="*70)
    print(" "*15 + "TASK 5: OPERATIONAL SIMULATOR")
    print("="*70)
    print(f"\n  Configuration:")
    print(f"    • Simulation Period: {Config.YEARS} years")
    print(f"    • Replications: {Config.SIM_REPLICATIONS}")
    print(f"    • Total Lockers: {Config.TOTAL_LOCKERS}")
    print(f"    • Revenue: Based on PARCEL SIZE (not locker size)")
    
    start_time = time.time()
    df_strawman = run_and_collect("Strawman", strawman_heuristic, 
                                  Config.SIM_REPLICATIONS, seed_base=456)
    df_smarter = run_and_collect("Smarter", smarter_heuristic, 
                                 Config.SIM_REPLICATIONS, seed_base=456)
    
    print(f"\n{'='*70}")
    print(" Creating Comparison Report")
    print(f"{'='*70}")
    comparison_df = write_comparison(df_strawman, df_smarter)
    
    elapsed = time.time() - start_time
    print(f"\n{'='*70}")
    print(" FINAL RESULTS")
    print(f"{'='*70}")
    print(f"\n{comparison_df.to_string(index=False)}\n")
    print(f"{'='*70}")
    print(f" ✓ Task 5 Complete in {elapsed:.1f}s")
    print(f" ✓ All outputs saved to: {OUTPUT_DIR}")
    print(f"{'='*70}\n")