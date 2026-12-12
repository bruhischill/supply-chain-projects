# task1.py - team machas 
# designing a large locker bank based on the maximum expected demand in the 5-year period
# uses a myopic approach for a baseline design.
import pandas as pd
import numpy as np
import os
import math

# file paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CODE_DIR = os.path.dirname(SCRIPT_DIR)
BASE_DIR = os.path.dirname(CODE_DIR)
INPUT_DIR = os.path.join(BASE_DIR, 'given_data')
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task1')

# data loading from files at defined paths
def load_data(file_name, **kwargs):
    """Loads a CSV file from the input directory with error handling."""
    path = os.path.join(INPUT_DIR, file_name)
    try:
        return pd.read_csv(path, **kwargs)
    except FileNotFoundError:
        print(f"ERROR: File not found at {path}. Please ensure it is in the 'given_data' folder.")
        return None

# demand calculation function 
def calculate_myopic_annual_demand():

    df = load_data('demand_table.csv', dtype={'Scenario': str})
    if df is None: return None
    # find the demand value rows and drop NaN values
    demand_values = df.dropna(subset=['Demand'])['Demand']
    myopic_avg_demand = demand_values.mean()
    
    # result dataframe with the myopic 5-year average
    results_df = pd.DataFrame({
        'Time Period': ['Myopic 5-Year Average'],
        'Expected Demand': [myopic_avg_demand]
    })
    
    print(f"Myopic Annual Demand Calculation:")
    print(f"  Simple average of all 23 scenarios: {myopic_avg_demand:,.2f} parcels/year")
    
    return results_df, myopic_avg_demand

# the locker is made based on a design day. this is calculated from the peak 4-week and day-of-week demand shares. the design day is the busiest day in the peak month.
def calculate_design_day_demand(avg_annual_demand):
    DAYS_IN_YEAR = 364
    seasonal_df = load_data('4week_demand.csv')
    weekly_df = load_data('dayofweek_demand.csv')

    if seasonal_df is None or weekly_df is None: return None

    seasonal_shares = seasonal_df.iloc[0, 1:14].astype(float)
    weekly_shares = weekly_df.iloc[0, 1:8].astype(float)
    
    peak_seasonal_share = seasonal_shares.max()
    peak_weekly_share = weekly_shares.max()
    
    peak_period_total_demand = avg_annual_demand * peak_seasonal_share
    avg_demand_on_peak_period_day = peak_period_total_demand / 28
    design_day_demand = (avg_demand_on_peak_period_day / (1/7)) * peak_weekly_share
    
    print(f"\nDesign Day Demand Calculation:")
    print(f"  Calculated design day demand: {design_day_demand:,.2f} parcels/day")
    
    return design_day_demand

# the myopic approach is to assume that the number of lockers needed is exactly equal to the number of parcels arriving on the busiest day. the following function implements this logic.
def determine_myopic_total_lockers(design_day_demand):

    total_lockers = math.ceil(design_day_demand)
    
    print(f"\nMyopic Locker Count Calculation:")
    print(f"  Assumption: 1 locker needed per parcel on the design day.")
    print(f"  Required lockers: {design_day_demand:.1f} → {total_lockers}")
    
    return total_lockers

# defines the size of lockers for small, medium, large, and x-large parcels. it calculates the number of each size needed based on probabilities from space.csv
def determine_locker_size_mix(total_lockers):
    """
    Defines locker sizes and calculates the number of each size needed.
    (This function's logic is sound for a baseline and remains unchanged).
    """
    df = load_data('space.csv')
    if df is None: return None
    
    probs = df.iloc[1, 1:19].astype(float)
    
    locker_config = {
        "Small": {'fit_range': (1, 2), 'volume': 2},
        "Medium": {'fit_range': (3, 6), 'volume': 6},
        "Large": {'fit_range': (7, 12), 'volume': 12},
        "X-Large": {'fit_range': (13, 18), 'volume': 18}
    }
    
    locker_data = []
    for size, config in locker_config.items():
        min_vol, max_vol = config['fit_range']
        prob = probs.iloc[min_vol-1 : max_vol].sum()
        locker_data.append([
            size, f"{min_vol}-{max_vol} ft³", config['volume'], prob
        ])

    locker_mix_df = pd.DataFrame(locker_data, columns=[
        'Locker Size Class', 'Parcel Volume Fit', 'Fixed Locker Volume (ft³)', 'Probability'
    ])
    locker_mix_df['Number of Lockers'] = round(locker_mix_df['Probability'] * total_lockers)
    
    diff = total_lockers - locker_mix_df['Number of Lockers'].sum()
    if diff != 0:
        medium_idx = locker_mix_df[locker_mix_df['Locker Size Class'] == 'Medium'].index[0]
        locker_mix_df.loc[medium_idx, 'Number of Lockers'] += diff

    locker_mix_df['Number of Lockers'] = locker_mix_df['Number of Lockers'].astype(int)
    return locker_mix_df

# output csvs and summary print. it saves all required data to analyse the final baseline design. this is for viewing, not for parsing by other code.
def generate_summary(yearly_demand_df, design_day_demand, total_lockers, locker_mix_df):

    key_metrics = {
        'Parameter': ['Design Day Demand (parcels/day)', 'Total Lockers Required (Myopic)'],
        'Value': [f"{design_day_demand:,.0f}", f"{total_lockers}"]
    }
    key_metrics_df = pd.DataFrame(key_metrics)
    
    locker_mix_df['Total Volume by Class (ft³)'] = locker_mix_df['Fixed Locker Volume (ft³)'] * locker_mix_df['Number of Lockers']
    total_bank_capacity = locker_mix_df['Total Volume by Class (ft³)'].sum()
    capacity_df = pd.DataFrame({
        'Parameter': ['Total Bank Volumetric Capacity (ft³)'],
        'Value': [f"{total_bank_capacity:,.0f}"]
    })

    output_path = os.path.join(OUTPUT_DIR, 'task1_baseline_design_summary.csv')
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    with open(output_path, 'w', newline='') as f:
        f.write('--- Myopic Annual Demand Forecast ---\n')
        yearly_demand_df.to_csv(f, index=False)
        f.write('\n--- Key Design Parameters (Myopic) ---\n')
        key_metrics_df.to_csv(f, index=False)
        f.write('\n--- Locker Size Distribution ---\n')
        locker_mix_df.to_csv(f, index=False)
        f.write('\n--- Total Bank Capacity ---\n')
        capacity_df.to_csv(f, index=False)
    
    print("\n" + "="*50)
    print("      MYOPIC BASELINE LOCKER BANK DESIGN")
    print("="*50)
    print(f"\n1. Overall Size:")
    print(f"   - The locker bank requires a total of {total_lockers} individual lockers.")
    print(f"   - Total Volumetric Capacity: {total_bank_capacity:,.0f} ft³.")
    
    print("\n2. Set of Locker Sizes:")
    for _, row in locker_mix_df.iterrows():
        print(f"   - {row['Locker Size Class']}: For parcels requiring {row['Parcel Volume Fit']} (Actual Volume: {row['Fixed Locker Volume (ft³)']} ft³).")
    
    print("\n3. Number of Lockers of Each Size:")
    for _, row in locker_mix_df.iterrows():
        print(f"   - {row['Locker Size Class']}: {row['Number of Lockers']} lockers")
        
    print("\n4. Layout of the Locker Bank:")
    print("   - Arrange lockers in a multi-column grid (e.g., 10 columns).")
    print("   - Place Medium lockers (most common) in Power Zone (waist-to-shoulder).")
    print("   - Place Large and X-Large lockers lower for heavy items.")
    print("   - Fill remaining space with Small lockers in upper zones.\n")
    print("="*50)
    print(f"\nSUCCESS: A detailed summary has been saved to:\n{output_path}")

# generating a clean configuration file for easy parsing with the required data
def generate_clean_config(total_lockers, locker_mix_df):
 
    clean_output_path = os.path.join(OUTPUT_DIR, 'task1_locker_config_clean.csv')
    
    clean_data = []
    
    clean_data.append({'Parameter': 'Total_Lockers', 'Value': total_lockers})
    
    for _, row in locker_mix_df.iterrows():
        locker_class = row['Locker Size Class']
        clean_data.append({'Parameter': f'{locker_class}_Size', 'Value': int(row['Fixed Locker Volume (ft³)'])})
        clean_data.append({'Parameter': f'{locker_class}_Count', 'Value': int(row['Number of Lockers'])})
    
    clean_df = pd.DataFrame(clean_data)
    clean_df.to_csv(clean_output_path, index=False)
    
    print(f"SUCCESS: The clean locker configuration file has been saved to:\n{clean_output_path}\n")
    
    return clean_output_path

# execution of defined functions in order
def main():

    yearly_demand_df, avg_annual_demand = calculate_myopic_annual_demand()
    if yearly_demand_df is None: return

    design_day_demand = calculate_design_day_demand(avg_annual_demand)
    if design_day_demand is None: return

    total_lockers = determine_myopic_total_lockers(design_day_demand)
    if total_lockers is None: return
    
    locker_mix_df = determine_locker_size_mix(total_lockers)
    if locker_mix_df is None: return

    generate_summary(yearly_demand_df, design_day_demand, total_lockers, locker_mix_df)
    
    generate_clean_config(total_lockers, locker_mix_df)

if __name__ == "__main__":
    main()  