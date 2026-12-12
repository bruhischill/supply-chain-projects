# task3.py - team machas
# locker bank demand simulation over a 5-year period
# uses Markov chain for annual demand scenarios, seasonal and weekly demand patterns
# deposit hour PMF and sojourn matrix for desired times, and parcel size distribution

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import time

# file path setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CODE_DIR = os.path.dirname(SCRIPT_DIR)
BASE_DIR = os.path.dirname(CODE_DIR)

INPUT_DIR = os.path.join(BASE_DIR, 'given_data')
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task3')

# simulation configuration static parameters
# deposit time variation: actual deposit time is desired ± up to 90 min early or 180 min late
# pickup time variation: actual pickup time is at least desired, at least 1.5 hours after deposit, up to 180 hours after deposit
class SimulationConfig:
    
    START_DATE = datetime(2025, 1, 1)
    YEARS = 5
    DEPOSIT_EARLY_MAX_MINUTES = 90
    DEPOSIT_LATE_MAX_MINUTES = 180
    PICKUP_MAX_DELAY_HOURS = 180 
    BETA_K = 10.0
    PICKUP_SAFETY_MINUTES = 5

# simulation class encapsulating all logic
class Simulator:

    def __init__(self):
        print("Initializing simulator and loading data models...")
        self.rng = np.random.default_rng(seed=42)
        self._load_all_models()
        print("...Initialization complete.\n")

    # loads all required data models from csv files and cleans the data as needed
    def _load_all_models(self):

        df_demand = self._load_data('demand_table.csv', dtype={'Scenario': str}, index_col='Scenario')

        self.initial_probs_df = df_demand[df_demand['Demand'].isnull()].loc[:, '1.1':'1.3'].iloc[0].dropna()

        df_demand_clean = df_demand.dropna(subset=['Demand'])
        self.demand_map = df_demand_clean['Demand'].to_dict()
        self.transition_matrix = df_demand_clean.loc[:, '1.1':'5.5'].fillna(0)

        df_seasonal = self._load_data('4week_demand.csv')
        self.seasonal_shares = df_seasonal.iloc[0, 1:14].astype(float).values  # 13 periods
        self.seasonal_cv = float(df_seasonal.iloc[1, 1])

        df_weekly = self._load_data('dayofweek_demand.csv')
        self.weekly_shares = df_weekly.iloc[0, 1:8].astype(float).values  # 7 days
        self.weekly_cv = float(df_weekly.iloc[1, 1])

        df_sojourn = self._load_data('arrival_pickup.csv', header=2, index_col=1)
        df_sojourn = df_sojourn.iloc[:24, 1:-1]
        df_sojourn.columns = pd.to_numeric(df_sojourn.columns)
        df_sojourn.index = pd.to_numeric(df_sojourn.index)

        deposit_totals = df_sojourn.sum(axis=1)
        self.deposit_hour_probs = (deposit_totals / deposit_totals.sum()).values
        self.sojourn_matrix = df_sojourn.div(df_sojourn.sum(axis=1), axis=0).fillna(0)

        df_space = self._load_data('space.csv')
        self.parcel_size_probs = df_space.iloc[1, 1:19].astype(float).values
        self.parcel_sizes = pd.to_numeric(df_space.iloc[0, 1:19].values)

    def _load_data(self, file_name, **kwargs):
        path = os.path.join(INPUT_DIR, file_name)
        try:
            return pd.read_csv(path, **kwargs)
        except FileNotFoundError:
            raise FileNotFoundError(f"ERROR: {file_name} not found in {INPUT_DIR}")

    # the main simulation loop generating parcel demand instances over the 5-year period
    def run_simulation(self):
    
        print("Starting 5-year demand simulation...")
        t0 = time.time()

        all_parcels = []
        parcel_id_counter = 1

        current_date = SimulationConfig.START_DATE
        end_date = current_date.replace(year=current_date.year + SimulationConfig.YEARS)

        annual_demand = 0
        current_scenario = ''

        while current_date < end_date:
            # New year? (or very first day)
            if current_date.year > (current_date - timedelta(days=1)).year or annual_demand == 0:
                year_idx = current_date.year - SimulationConfig.START_DATE.year + 1
                if year_idx == 1:
                    current_scenario = self.rng.choice(
                        self.initial_probs_df.index,
                        p=self.initial_probs_df.values
                    )
                else:
                    prev_row = self.transition_matrix.loc[current_scenario].dropna()
                    current_scenario = self.rng.choice(prev_row.index, p=prev_row.values)

                annual_demand = self.demand_map[current_scenario]
                print(f"  - Year {year_idx} ({current_date.year}): "
                      f"Scenario {current_scenario} (Demand: {int(annual_demand):,})")

            # daily demand mean
            day_of_year = current_date.timetuple().tm_yday - 1
            four_week_period = min(day_of_year // 28, 12)  # 0..12
            day_of_week = (current_date.weekday() + 1) % 7  # 0..6

            expected_daily = (annual_demand * self.seasonal_shares[four_week_period] / 28.0)
            expected_daily = (expected_daily / (1.0 / 7.0)) * self.weekly_shares[day_of_week]

            stdev = expected_daily * self.weekly_cv
            num_parcels_today = max(0, int(self.rng.normal(loc=expected_daily, scale=stdev)))

            # generate parcels for said day
            if num_parcels_today > 0:
                deposit_hours = self.rng.choice(24, size=num_parcels_today, p=self.deposit_hour_probs)
                parcel_sizes = self.rng.choice(self.parcel_sizes, size=num_parcels_today, p=self.parcel_size_probs)

                for i in range(num_parcels_today):
                    deposit_h = int(deposit_hours[i])
                    deposit_m = float(self.rng.uniform(0, 60))
                    desired_deposit = datetime(
                        current_date.year, current_date.month, current_date.day, deposit_h
                    ) + timedelta(minutes=deposit_m)

                    # desired pickup time based on sojourn matrix
                    pickup_probs = self.sojourn_matrix.loc[deposit_h].values
                    pickup_h = int(self.rng.choice(24, p=pickup_probs))

                    if pickup_h < deposit_h:
                        sojourn_hours = (pickup_h - deposit_h + 24)
                    else:
                        sojourn_hours = pickup_h - deposit_h
                    sojourn_hours += float(self.rng.uniform(0, 60)) / 60.0

                    desired_pickup = desired_deposit + timedelta(hours=sojourn_hours)

                    # actual deposit time based on beta distribution within [-90, +180] minutes
                    a = -SimulationConfig.DEPOSIT_EARLY_MAX_MINUTES   # -90
                    b = SimulationConfig.DEPOSIT_LATE_MAX_MINUTES     # +180
                    p_mean = (0 - a) / (b - a)                        # 90/270 = 1/3
                    k = SimulationConfig.BETA_K
                    alpha = max(0.1, k * p_mean)
                    beta = max(0.1, k * (1.0 - p_mean))
                    u_dep = float(self.rng.beta(alpha, beta))         # E[u_dep] = p_mean
                    deposit_variation_minutes = a + u_dep * (b - a)   # maps to [-90, +180]
                    actual_deposit = desired_deposit + timedelta(minutes=deposit_variation_minutes)

                    # actual pickup time based on desired pickup, deposit time, and constraints
                    # enforce minimum 1.5-hour sojourn for realistic locker usage patterns
                    min_sojourn_hours = 1.5
                    t_min = actual_deposit + timedelta(hours=min_sojourn_hours)
                    t_max = actual_deposit + timedelta(hours=SimulationConfig.PICKUP_MAX_DELAY_HOURS)

                    if desired_pickup >= t_max:
                        actual_pickup = t_max
                    else:
                        lb = max(t_min, desired_pickup)

                        if lb >= t_max:
                            actual_pickup = t_max
                        else:
                            
                            total_range_s = (t_max - lb).total_seconds()
                            
                            p = (desired_pickup - lb).total_seconds() / total_range_s
                            p = float(np.clip(p, 0.05, 0.95))
                            k = SimulationConfig.BETA_K
                            alpha = max(0.1, k * p)
                            beta = max(0.1, k * (1.0 - p))
                            u_pick = float(self.rng.beta(alpha, beta))
                            actual_pickup = lb + timedelta(seconds=u_pick * total_range_s)

                    # store the parcel instance and increment ID counter
                    all_parcels.append({
                        'Parcel_ID': parcel_id_counter,
                        'Year': current_date.year - SimulationConfig.START_DATE.year + 1,
                        'Desired_Deposit_Time': desired_deposit,
                        'Desired_Pickup_Time': desired_pickup,
                        'Actual_Deposit_Time': actual_deposit,
                        'Actual_Pickup_Time': actual_pickup,
                        'Required_Locker_Size_ft3': float(parcel_sizes[i])
                    })
                    parcel_id_counter += 1

            current_date += timedelta(days=1)

        t1 = time.time()
        print(f"...Simulation finished in {t1 - t0:.2f} seconds.")
        print(f"Generated a total of {len(all_parcels):,} parcel demand instances.\n")

        # create a DataFrame and sort by actual deposit time
        demand_df = pd.DataFrame(all_parcels)
        print("Sorting parcels by actual deposit time...")
        demand_df = demand_df.sort_values('Actual_Deposit_Time').reset_index(drop=True)

        return demand_df
    
    # validates the output DataFrame against expected constraints and prints out some statistics
    def validate_output(self, demand_df: pd.DataFrame):
        print("\n" + "=" * 70)
        print("VALIDATION REPORT")
        print("=" * 70)

        # temporal checks
        depo_before_pick = (demand_df['Actual_Deposit_Time'] < demand_df['Actual_Pickup_Time']).all()
        print(f"All deposits before pickups: {depo_before_pick}")

        # deposit deviation stats
        deposit_diff_min = (demand_df['Actual_Deposit_Time'] - demand_df['Desired_Deposit_Time']).dt.total_seconds() / 60.0
        print("\nDeposit Time Variations (minutes):")
        print(f"  Range: [{deposit_diff_min.min():.1f}, {deposit_diff_min.max():.1f}]  (expected: [-90, +180])")
        print(f"  Mean:  {deposit_diff_min.mean():.1f}  (expected: ~0)")
        print(f"  Median:{deposit_diff_min.median():.1f}")

        # pickup vs desired check
        pickup_vs_desired = (demand_df['Actual_Pickup_Time'] >= demand_df['Desired_Pickup_Time']).mean()
        print("\nPickup vs Desired (fraction where Actual ≥ Desired):")
        print(f"  {pickup_vs_desired:.3f}  (should be ~1.000, except clamped-to-cap cases)")

        # pickup within max delay check
        sojourn_hours = (demand_df['Actual_Pickup_Time'] - demand_df['Actual_Deposit_Time']).dt.total_seconds() / 3600.0
        print("\nActual Sojourn Times (hours):")
        print(f"  Min: {sojourn_hours.min():.2f}  (should be ≥ 1.50)")
        print(f"  Max: {sojourn_hours.max():.2f}  (should be ≤ {SimulationConfig.PICKUP_MAX_DELAY_HOURS})")
        print(f"  Mean:{sojourn_hours.mean():.2f}")
        print(f"  Med: {sojourn_hours.median():.2f}")

        # desired sojourn stats
        desired_sojourn = (demand_df['Desired_Pickup_Time'] - demand_df['Desired_Deposit_Time']).dt.total_seconds() / 3600.0
        print("\nDesired Sojourn Times (hours):")
        print(f"  Mean:{desired_sojourn.mean():.2f}")
        print(f"  Med: {desired_sojourn.median():.2f}")

        # check if data is sorted by actual deposit time
        is_sorted = demand_df['Actual_Deposit_Time'].is_monotonic_increasing
        print(f"\n  Data sorted by Actual_Deposit_Time: {is_sorted}")

        # summarize overall stats
        print("\nSummary Statistics:")
        print(f"  Total parcels: {len(demand_df):,}")
        print(f"  Date range: {demand_df['Actual_Deposit_Time'].min()}  →  {demand_df['Actual_Pickup_Time'].max()}")
        print(f"  Average daily demand: {len(demand_df) / (SimulationConfig.YEARS * 365):.1f}")

        print("=" * 70 + "\n")

    def save_output(self, df: pd.DataFrame, file_name: str = 'task3_demand_simulation.csv'):
        if not os.path.exists(OUTPUT_DIR):
            os.makedirs(OUTPUT_DIR)
        output_path = os.path.join(OUTPUT_DIR, file_name)
        print(f"Saving simulation results to: {output_path}")
        df.to_csv(output_path, index=False, date_format='%Y-%m-%d %H:%M:%S')
        print("--- Task 3 Complete ---")


def main():
    sim = Simulator()
    demand_df = sim.run_simulation()
    sim.validate_output(demand_df)
    sim.save_output(demand_df)


if __name__ == "__main__":
    main()
