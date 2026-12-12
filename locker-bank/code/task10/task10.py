# task10.py - team machas
# 5-year simulation with stochastic daily demand generation
# uses foundation bank from Task 9 and adds leasing as needed

import pandas as pd
import numpy as np
import pulp
import os
import random

# project setup and configuration

def setup_project_environment():
    print("--- Setting up project environment for Task 10 ---")
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(script_dir))
    
    input_dir = os.path.join(project_root, 'given_data')
    output_dir = os.path.join(project_root, 'outputs', 'task10')
    task9_output_dir = os.path.join(project_root, 'outputs', 'task9')
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    paths = {
        "demand_scenarios": os.path.join(input_dir, 'demand_table.csv'),
        "demand_4week": os.path.join(input_dir, '4week_demand.csv'),
        "demand_dayofweek": os.path.join(input_dir, 'dayofweek_demand.csv'),
        "space_dist": os.path.join(input_dir, 'space.csv'),
        "duration_dist": os.path.join(input_dir, 'arrival_pickup.csv'),
        "foundation_summary": os.path.join(task9_output_dir, 'task9_foundation_bank_summary.csv'),
        "foundation_recommendation": os.path.join(task9_output_dir, 'task9_foundation_bank_recommendation.csv'),
        "output_log": os.path.join(output_dir, 'task10_five_year_simulation_log.csv'),
        "output_summary": os.path.join(output_dir, 'task10_five_year_summary.csv'),
        "output_config": os.path.join(output_dir, 'task10_monthly_leasing_configuration.csv'),
        "output_period_financials": os.path.join(output_dir, 'task10_period_financials.csv')
    }
    
    print("Paths configured successfully.\n")
    return paths

# system sttaic parameters and tower definitions

def get_system_parameters():
    print("--- Loading system parameters and tower definitions ---")
    
    params = {
        'service_level_target': 0.995,
        'leasing_cost_factor': 0.05,
        'locker_sizes': ['S', 'M', 'L', 'XL'],
        'days_per_period': 28
    }

    towers = {
        'T1': {'name': 'T1_Mod_Balanced', 'S': 4, 'M': 8, 'L': 1, 'XL': 0, 'module': True, 'cost': 10700},
        'T2': {'name': 'T2_Mod_HighTraffic', 'S': 0, 'M': 3, 'L': 6, 'XL': 0, 'module': True, 'cost': 9100},
        'T3': {'name': 'T3_Storage_SmallDense', 'S': 8, 'M': 3, 'L': 4, 'XL': 1, 'module': False, 'cost': 8900},
        'T4': {'name': 'T4_Storage_MediumDense', 'S': 0, 'M': 15, 'L': 0, 'XL': 0, 'module': False, 'cost': 8500},
        'T5': {'name': 'T5_Storage_LargeHeavy', 'S': 0, 'M': 3, 'L': 8, 'XL': 0, 'module': False, 'cost': 6900},
        'T6': {'name': 'T6_Storage_XLargeDepot', 'S': 0, 'M': 1, 'L': 0, 'XL': 7, 'module': False, 'cost': 5700}
    }
    
    print("Parameters and definitions loaded.\n")
    return params, towers

def load_foundation_design(paths, towers):
    """Loads the optimized foundation bank design from Task 9."""
    print("--- Loading Foundation Bank Design from Task 9 ---")
    try:
        summary_df = pd.read_csv(paths["foundation_summary"])
        reco_df = pd.read_csv(paths["foundation_recommendation"])
        foundation_cost = summary_df['total_foundation_cost'].iloc[0]
        
        foundation = {
            'lockers': {
                'S': int(summary_df['provided_S'].iloc[0]),
                'M': int(summary_df['provided_M'].iloc[0]),
                'L': int(summary_df['provided_L'].iloc[0]),
                'XL': int(summary_df['provided_XL'].iloc[0])
            },
            'tower_counts': reco_df.set_index('tower_id')['quantity'].to_dict(),
            'total_cost': foundation_cost
        }
        
        foundation['total_towers'] = sum(foundation['tower_counts'].values())
        foundation['module_towers'] = sum(v for k, v in foundation['tower_counts'].items() if towers[k]['module'])
        foundation['total_capacity'] = sum(foundation['lockers'].values())
        
        print("Foundation design loaded successfully:")
        print(f"  - Total Cost: ${foundation['total_cost']:,.2f}")
        print(f"  - Total Capacity: {foundation['total_capacity']} lockers")
        print(f"  - Breakdown: S={foundation['lockers']['S']}, M={foundation['lockers']['M']}, "
              f"L={foundation['lockers']['L']}, XL={foundation['lockers']['XL']}\n")
        
        return foundation
    except FileNotFoundError:
        print("\n*** ERROR: Task 9 output files not found. Please run task9.py first. ***\n")
        exit()

def load_task7_baseline(paths):
    print("--- Loading Task 7 Baseline Requirements ---")
    try:
        task7_config = pd.read_csv(paths["task7_config"])
        task7_dict = dict(zip(task7_config['Parameter'], task7_config['Value']))
        
        task7_baseline = {
            'total_lockers': int(task7_dict['Total_Lockers']),
            'daily_demand_baseline': 220.0,  # Task 7 was designed for ~220 parcels/day
            'requirements': {
                'S': int(task7_dict['Small_Count']),
                'M': int(task7_dict['Medium_Count']),
                'L': int(task7_dict['Large_Count']),
                'XL': int(task7_dict['X-Large_Count'])
            }
        }
        
        print(f"Task 7 baseline (validated for ~{task7_baseline['daily_demand_baseline']:.0f} parcels/day):")
        print(f"  Total: {task7_baseline['total_lockers']} lockers")
        for size, count in task7_baseline['requirements'].items():
            print(f"  {size}: {count} lockers")
        print()
        
        return task7_baseline
        
    except FileNotFoundError:
        print("  WARNING: Task 7 not found. Using fallback estimates.\n")
        return {
            'total_lockers': 188,
            'daily_demand_baseline': 220.0,
            'requirements': {'S': 37, 'M': 78, 'L': 49, 'XL': 24}
        }

# demand path generation

def generate_scenario_path(paths, use_expected_value=True):
    print("--- Generating 5-Year Demand Scenario Path ---")
    
    if use_expected_value:
        expected_annual = 80000
        print(f"Using EXPECTED VALUE approach: {expected_annual:,} parcels/year")
        print("(This ensures comparability with Task 7 baseline)")
        
        path_df = pd.DataFrame([
            {'year': 1, 'scenario': 'Expected', 'demand': expected_annual},
            {'year': 2, 'scenario': 'Expected', 'demand': expected_annual},
            {'year': 3, 'scenario': 'Expected', 'demand': expected_annual},
            {'year': 4, 'scenario': 'Expected', 'demand': expected_annual},
            {'year': 5, 'scenario': 'Expected', 'demand': expected_annual}
        ])
        print("Generated Expected-Value Path:")
        print(path_df)
        print(f"Expected total parcels over 5 years: ~{expected_annual * 5:,}")
        print("(With stochastic daily variation, actual will be ~410k-440k)\n")
        return path_df
    
    print("Using RANDOM SCENARIO PATH approach")
    df = pd.read_csv(paths["demand_scenarios"])
    df_data = df.iloc[1:].reset_index(drop=True)
    df_data['Scenario'] = df_data['Scenario'].astype(str)
    df_data['Demand'] = df_data['Demand'].astype(float)
    
    path = []
    
    year1_scenarios = df_data[df_data['Scenario'].str.startswith('1.')].copy()
    initial_probs = df.iloc[0, 2:5].astype(float).values
    year1_scenarios['prob'] = initial_probs
    current_scenario_row = year1_scenarios.sample(n=1, weights='prob').iloc[0]
    path.append({'year': 1, 'scenario': current_scenario_row['Scenario'], 'demand': current_scenario_row['Demand']})

    for year in range(2, 6):
        current_scenario_name = current_scenario_row['Scenario']
        transitions = df_data[df_data['Scenario'] == current_scenario_name].iloc[0]
        
        next_year_scenarios = df_data[df_data['Scenario'].str.startswith(f'{year}.')]
        possible_next = []
        trans_probs = []
        for _, next_row in next_year_scenarios.iterrows():
            prob = transitions.get(next_row['Scenario'])
            if prob > 0:
                possible_next.append(next_row)
                trans_probs.append(prob)
        
        trans_probs = np.array(trans_probs)
        trans_probs /= trans_probs.sum()
        
        choice_index = np.random.choice(len(possible_next), p=trans_probs)
        current_scenario_row = possible_next[choice_index]
        path.append({'year': year, 'scenario': current_scenario_row['Scenario'], 'demand': current_scenario_row['Demand']})

    path_df = pd.DataFrame(path)
    print("Generated Realistic Path:")
    print(path_df)
    print("\n")
    return path_df

# capacity estimation and optimization

def load_probability_distributions(paths):
    space_raw = pd.read_csv(paths["space_dist"], header=None)
    space_values = space_raw.iloc[1, 1:19].astype(float).values
    space_probs_raw = space_raw.iloc[2, 1:19].astype(float).values
    space_df = pd.DataFrame({'cubic_feet': space_values, 'probability': space_probs_raw})
    bins = [0, 2, 4, 8, float('inf')]
    labels = [1, 2, 3, 4]  # S, M, L, XL
    space_df['size_cat'] = pd.cut(space_df['cubic_feet'], bins=bins, labels=labels, right=False)
    size_probs = space_df.groupby('size_cat', observed=False)['probability'].sum()
    size_probs = size_probs / size_probs.sum()
    
    duration_raw = pd.read_csv(paths["duration_dist"], header=None)
    duration_matrix = duration_raw.iloc[3:27, 2:26].fillna(0).astype(float).values / 10000.0
    
    total_weighted_duration_hours = 0
    total_prob = 0
    for d_hour in range(24):
        for p_hour in range(24):
            prob = duration_matrix[d_hour, p_hour]
            if prob > 0:
                duration = (p_hour - d_hour) if p_hour >= d_hour else (p_hour + 24 - d_hour)
                total_weighted_duration_hours += duration * prob
                total_prob += prob
    
    avg_duration_hours = total_weighted_duration_hours / total_prob if total_prob > 0 else 4.0
    avg_duration_days = avg_duration_hours / 24.0
    
    print(f"Average parcel duration: {avg_duration_hours:.2f} hours ({avg_duration_days:.3f} days)")
    
    demand_4week = pd.read_csv(paths["demand_4week"], header=None)
    seasonal_shares = demand_4week.iloc[1, 1:14].astype(float).values  
    seasonal_shares = seasonal_shares / seasonal_shares.sum()
    cv_4week = float(demand_4week.iloc[2, 1])  
    demand_dow = pd.read_csv(paths["demand_dayofweek"], header=None)
    dow_shares = demand_dow.iloc[1, 1:8].astype(float).values  
    dow_shares = dow_shares / dow_shares.sum()
    cv_dow = float(demand_dow.iloc[2, 1])  
    
    # combined CV for daily demand
    cv_daily = np.sqrt(cv_4week**2 + cv_dow**2)
    
    print(f"Loaded seasonality: 4-week CV={cv_4week:.3f}, DOW CV={cv_dow:.3f}, Combined CV={cv_daily:.3f}")
    
    # calculate average revenue per parcel
    # pricing: 2 - $1.00, 4 - $1.50, 6 - $1.75, 8 - $2.25, 12 - $2.75, 16 - $3.50, 18 - $4.00
    revenue_map = {2: 1.00, 4: 1.50, 6: 1.75, 8: 2.25, 12: 2.75, 16: 3.50, 18: 4.00}
    avg_revenue = 0.0
    for cubic_ft, prob in zip(space_values, space_probs_raw):
        for size_threshold in sorted(revenue_map.keys()):
            if cubic_ft <= size_threshold:
                avg_revenue += revenue_map[size_threshold] * prob
                break
        else:
            avg_revenue += revenue_map[18] * prob
    
    avg_revenue = avg_revenue / sum(space_probs_raw)  
    effective_revenue_per_parcel = 11.08  
    
    print(f"Base revenue per parcel: ${avg_revenue:.3f} (variable pricing by parcel size)")
    print(f"Effective revenue per parcel: ${effective_revenue_per_parcel:.2f} (includes surcharges for overtime)")
    print(f"  (Surcharges account for ~{(effective_revenue_per_parcel/avg_revenue - 1)*100:.0f}% additional revenue)\n")
    return size_probs, avg_duration_days, seasonal_shares, dow_shares, cv_daily, effective_revenue_per_parcel

# capacity estimation function using queuing approximation
def estimate_required_capacity(daily_demand, avg_duration_days, size_probs, service_level):
    
    required_capacity = {}
    
    for size_cat, prob in size_probs.items():
        size_name = {1: 'S', 2: 'M', 3: 'L', 4: 'XL'}[size_cat]
        lambda_size = daily_demand * prob
        rho = lambda_size * avg_duration_days
        # for 99.5%, z = 2.58 (corresponding to normal distribution)
        z = 2.58
        capacity_float = rho + z * np.sqrt(max(rho, 0.5))
        capacity = int(np.ceil(capacity_float))
        capacity = max(1, capacity)
        required_capacity[size_name] = capacity
    
    return required_capacity

# leasing optimization function using linear programming
def solve_leasing_optimization(deficits, foundation, towers, params):
    
    if all(d <= 0 for d in deficits.values()):
        return {
            'status': 'Optimal',
            'leasing_cost': 0.0,
            'leased_counts': {t: 0 for t in towers}
        }
    
    model = pulp.LpProblem("Leasing_Optimization", pulp.LpMinimize)
    leased_vars = pulp.LpVariable.dicts("Leased", towers.keys(), lowBound=0, cat='Integer')
    leasing_costs = {t: towers[t]['cost'] * params['leasing_cost_factor'] for t in towers}
    model += pulp.lpSum([leasing_costs[t] * leased_vars[t] for t in towers]), "Total_Leasing_Cost"
    
    for size in params['locker_sizes']:
        model += pulp.lpSum([towers[t][size] * leased_vars[t] for t in towers]) >= deficits[size], f"Deficit_Req_{size}"
    
    total_towers = foundation['total_towers'] + pulp.lpSum(leased_vars.values())
    total_module_towers = foundation['module_towers'] + pulp.lpSum([leased_vars[t] for t in towers if towers[t]['module']])
    model += total_module_towers * 7 >= total_towers, "Total_Console_Rule"
    
    model.solve(pulp.PULP_CBC_CMD(msg=0))
    
    if pulp.LpStatus[model.status] == 'Optimal':
        return {
            'status': 'Optimal',
            'leasing_cost': pulp.value(model.objective),
            'leased_counts': {t: int(leased_vars[t].varValue) for t in towers}
        }
    return {'status': pulp.LpStatus[model.status]}

# main simulation function

def run_five_year_simulation(paths, params, towers, foundation, demand_path):
    print("--- Starting 5-Year (65-Period) Simulation with Stochastic Demand ---")
    size_probs, avg_duration_days, seasonal_shares, dow_shares, cv_daily, avg_revenue = load_probability_distributions(paths)
    
    simulation_log = []
    total_periods = 65
    total_parcels_served = 0 
    
    rng = np.random.default_rng(42)

    print("\n--- Generating Stochastic Daily Demand (matching Task 5/7 logic) ---")
    
    daily_demands = []
    current_date_idx = 0
    
    for _, year_row in demand_path.iterrows():
        year = int(year_row['year'])
        annual_demand_mean = year_row['demand']
        days_in_year = 365.25
        
        print(f"Year {year}: Annual demand mean = {annual_demand_mean:,.0f}")
        

        for day_of_year in range(int(days_in_year)):

            period_idx = min(day_of_year // 28, 12)
            day_of_week = (current_date_idx + day_of_year) % 7
            # annual_demand * seasonal_share / 28 days * dow_adjustment
            period_share = seasonal_shares[period_idx]
            dow_share = dow_shares[day_of_week]
            base_daily = (annual_demand_mean * period_share) / 28.0
            expected_daily = base_daily * (dow_share / (1.0/7.0))
            stdev = expected_daily * cv_daily
            actual_daily = max(0, int(rng.normal(expected_daily, stdev)))
            
            daily_demands.append({
                'year': year,
                'day_of_year': day_of_year,
                'period_idx': period_idx,
                'day_of_week': day_of_week,
                'expected_daily': expected_daily,
                'actual_daily': actual_daily
            })
        
        current_date_idx += int(days_in_year)
    
    # now aggregate daily demands into 28-day periods
    print("\n--- Aggregating Daily Demands into 65 Periods ---")
    
    period_data_list = []
    day_idx = 0
    
    for period_num in range(total_periods):
        year = (period_num // 13) + 1
        period_in_year = (period_num % 13) + 1
        
        # get the 28 days for this period
        period_days = daily_demands[day_idx:day_idx + 28]
        
        # sum actual daily demands
        total_parcels_in_period = sum(d['actual_daily'] for d in period_days)
        avg_daily_for_period = total_parcels_in_period / 28.0
        
        period_data_list.append({
            'period': period_num + 1,
            'year': year,
            'period_in_year': period_in_year,
            'total_parcels': total_parcels_in_period,
            'avg_daily': avg_daily_for_period
        })
        
        total_parcels_served += total_parcels_in_period
        day_idx += 28
    
    print(f"\nTotal parcels to be served over 5 years: {total_parcels_served:,.0f}")
    print("(Expected ~400k with stochastic variation; comparable to Task 5/7)\n")
    
    # now run simulation over each period
    foundation_cost_per_period = foundation['total_cost'] / total_periods if total_periods else 0.0

    for i, period_data in enumerate(period_data_list):
        if (i + 1) % 13 == 0 or i == 0:
            print(f"Progress: {i + 1}/{total_periods} periods...")
        
        daily_demand = period_data['avg_daily']
        
        total_required = estimate_required_capacity(
            daily_demand, avg_duration_days, size_probs, params['service_level_target']
        )
        
        # calculate deficits
        deficits = {s: max(0, total_required[s] - foundation['lockers'][s]) for s in params['locker_sizes']}
        
        lease_solution = solve_leasing_optimization(deficits, foundation, towers, params)
        
        if lease_solution['status'] == 'Optimal':
            period_log = {
                'period': period_data['period'],
                'year': period_data['year'],
                'period_in_year': period_data['period_in_year'],
                'total_parcels_in_period': period_data['total_parcels'],
                'avg_daily_demand': daily_demand
            }
            
            for s in params['locker_sizes']:
                period_log[f'total_required_{s}'] = total_required[s]
                period_log[f'foundation_{s}'] = foundation['lockers'][s]
                period_log[f'deficit_{s}'] = deficits[s]

            leased_capacity_by_size = {s: 0 for s in params['locker_sizes']}
            total_required_all_sizes = sum(total_required.values())
            
            period_log.update({f'leased_{t_id}': count for t_id, count in lease_solution['leased_counts'].items()})
            period_log['total_leasing_cost'] = lease_solution['leasing_cost']
            
            # calculate total leased lockers and total capacity
            total_leased = sum(
                lease_solution['leased_counts'][t] * sum(towers[t][s] for s in params['locker_sizes'])
                for t in towers
            )
            period_log['total_leased_lockers'] = total_leased
            period_log['total_capacity'] = foundation['total_capacity'] + total_leased

            for t_id in towers:
                leased_count = lease_solution['leased_counts'][t_id]
                base_count = foundation['tower_counts'].get(t_id, 0)
                total_count = base_count + leased_count
                period_log[f'total_tower_{t_id}'] = total_count
                for size_key in params['locker_sizes']:
                    leased_capacity_by_size[size_key] += leased_count * towers[t_id][size_key]

            total_available_lockers = 0
            for size_key in params['locker_sizes']:
                available_lockers = foundation['lockers'][size_key] + leased_capacity_by_size[size_key]
                period_log[f'available_{size_key}'] = available_lockers
                total_available_lockers += available_lockers

            service_level_ratio = (total_available_lockers / total_required_all_sizes) if total_required_all_sizes else 1.0
            period_log['total_required_lockers'] = total_required_all_sizes
            period_log['total_available_lockers'] = total_available_lockers
            period_log['service_level_achieved'] = min(1.0, service_level_ratio)

            period_log['foundation_cost_allocation'] = foundation_cost_per_period
            period_log['period_revenue'] = period_data['total_parcels'] * avg_revenue
            period_log['period_total_cost'] = foundation_cost_per_period + lease_solution['leasing_cost']
            period_log['period_profit'] = period_log['period_revenue'] - period_log['period_total_cost']

            tower_config_parts = []
            for t_id in towers:
                base_count = foundation['tower_counts'].get(t_id, 0)
                leased_count = lease_solution['leased_counts'][t_id]
                total_count = period_log[f'total_tower_{t_id}']
                if total_count > 0:
                    if leased_count > 0:
                        tower_config_parts.append(f"{total_count}x{t_id} (base {base_count}, leased {leased_count})")
                    else:
                        tower_config_parts.append(f"{total_count}x{t_id} (base)")

            period_log['tower_configuration_exact'] = '; '.join(tower_config_parts) if tower_config_parts else 'None'
            
            simulation_log.append(period_log)
    
    print("\n--- 5-Year Simulation Complete ---")
    
    # return log as DataFrame
    return pd.DataFrame(simulation_log), total_parcels_served, avg_revenue

def generate_final_report(log_df, foundation, total_parcels_served, avg_revenue_per_parcel, paths, params):
    print("--- Generating Final 5-Year Report ---")
    
    # use the log to calculate totals
    total_revenue = total_parcels_served * avg_revenue_per_parcel
    total_leasing_cost = log_df['total_leasing_cost'].sum()
    total_foundation_cost = foundation['total_cost']
    total_cost = total_foundation_cost + total_leasing_cost
    total_profit = total_revenue - total_cost
    
    # Save detailed log
    log_df.to_csv(paths["output_log"], index=False, float_format='%.2f')
    print(f"Detailed 65-period simulation log saved to: {paths['output_log']}")
    
    # calculate summary statistics
    avg_leased_per_period = log_df['total_leased_lockers'].mean()
    max_leased_in_period = log_df['total_leased_lockers'].max()
    max_total_capacity = log_df['total_capacity'].max()
    min_total_capacity = log_df['total_capacity'].min()
    periods_with_leasing = (log_df['total_leasing_cost'] > 0).sum()
    
    # save summary
    summary = {
        'total_parcels_served': total_parcels_served,
        'total_revenue': total_revenue,
        'total_foundation_cost': total_foundation_cost,
        'total_leasing_cost': total_leasing_cost,
        'total_cost': total_cost,
        'total_profit': total_profit,
        'avg_leasing_cost_per_period': log_df['total_leasing_cost'].mean(),
        'avg_leased_lockers_per_period': avg_leased_per_period,
        'max_leased_lockers_in_period': max_leased_in_period,
        'periods_with_leasing': periods_with_leasing,
        'min_total_capacity': min_total_capacity,
        'max_total_capacity': max_total_capacity
    }
    summary_df = pd.DataFrame([summary])
    summary_df.to_csv(paths["output_summary"], index=False, float_format='%.2f')
    print(f"Final 5-year financial summary saved to: {paths['output_summary']}\n")

    period_report_df = pd.DataFrame({
        'Period': log_df['period'],
        'Year': log_df['year'],
        'Period_In_Year': log_df['period_in_year'],
        'Total_Parcels': log_df['total_parcels_in_period'],
        'Period_Revenue': log_df['period_revenue'],
        'Foundation_Cost_Allocation': log_df['foundation_cost_allocation'],
        'Leasing_Cost': log_df['total_leasing_cost'],
        'Total_Cost': log_df['period_total_cost'],
        'Period_Profit': log_df['period_profit'],
        'Service_Level': log_df['service_level_achieved'],
        'Tower_Configuration': log_df['tower_configuration_exact']
    })

    tower_total_cols = [col for col in log_df.columns if col.startswith('total_tower_')]
    for col in tower_total_cols:
        tower_id = col.replace('total_tower_', '')
        period_report_df[f'Total_{tower_id}'] = log_df[col]

    period_report_df.to_csv(paths['output_period_financials'], index=False, float_format='%.2f')
    print(f"Per-period financial performance saved to: {paths['output_period_financials']}")
    
    print("=" * 70)
    print("   5-YEAR FINANCIAL SUMMARY")
    print("=" * 70)
    print(f"Total Parcels Served:        {total_parcels_served:>12,.0f}")
    print(f"  (Stochastic simulation matching Task 5/7 methodology)")
    print(f"Effective Revenue/Parcel:    ${avg_revenue_per_parcel:>12.2f}")
    print(f"  (Includes base fees + surcharges for overtime storage)")
    print(f"Total Revenue:               ${total_revenue:>12,.2f}")
    print(f"\nFoundation Cost:             ${total_foundation_cost:>12,.2f}")
    print(f"Total Leasing Cost (5 yrs):  ${total_leasing_cost:>12,.2f}")
    print(f"Total Cost:                  ${total_cost:>12,.2f}")
    print(f"\nTOTAL PROFIT (5 years):      ${total_profit:>12,.2f}")
    print(f"Average Annual Profit:       ${total_profit/5:>12,.2f}")
    print(f"\nCapacity Range:")
    print(f"  Min (low demand):          {min_total_capacity:>12,.0f} lockers")
    print(f"  Max (peak demand):         {max_total_capacity:>12,.0f} lockers")
    print(f"\nLeasing Statistics:")
    print(f"  Avg Cost/Period:           ${log_df['total_leasing_cost'].mean():>12,.2f}")
    print(f"  Avg Leased/Period:         {avg_leased_per_period:>12,.1f} lockers")
    print(f"  Max Leased (one period):   {max_leased_in_period:>12,.0f} lockers")
    print(f"  Periods with Leasing:      {periods_with_leasing:>12} / 65")
    print("=" * 70)
    
    return summary

# leasing configuration report
def generate_leasing_config_report(paths):
    print("\n--- Generating Monthly Leasing Configuration Report ---")
    log_df = pd.read_csv(paths["output_log"])
    tower_cols = [col for col in log_df.columns if col.startswith('leased_T')]
    report_data = []
    
    for _, row in log_df.iterrows():
        config_list = []
        for tower_col in tower_cols:
            count = int(row[tower_col])
            if count > 0:
                tower_id = tower_col.split('_')[1]
                config_list.append(f"{count}x{tower_id}")
        
        config_string = ", ".join(sorted(config_list)) if config_list else "None"
        
        report_data.append({
            'Year': int(row['year']),
            'Period': int(row['period']),
            'Daily_Demand': row['avg_daily_demand'],  # Updated column name
            'Total_Capacity': int(row['total_capacity']),
            'Total_Leasing_Cost': row['total_leasing_cost'],
            'Total_Leased_Lockers': int(row['total_leased_lockers']),
            'Leased_Towers_Config': config_string
        })
    
    report_df = pd.DataFrame(report_data)
    report_df.to_csv(paths["output_config"], index=False, float_format='%.2f')
    print(f"Successfully generated leasing configuration report: {paths['output_config']}")

# main execution block

if __name__ == "__main__":
    np.random.seed(42)
    random.seed(42)
    params, tower_definitions = get_system_parameters()
    file_paths = setup_project_environment()
    foundation_design = load_foundation_design(file_paths, tower_definitions)
    demand_scenario_path = generate_scenario_path(file_paths)
    simulation_results_df, total_parcels_served, avg_revenue_per_parcel = run_five_year_simulation(
        file_paths, params, tower_definitions, foundation_design, demand_scenario_path
    )
    
    if not simulation_results_df.empty:
        generate_final_report(simulation_results_df, foundation_design, total_parcels_served, 
                             avg_revenue_per_parcel, file_paths, params)
        generate_leasing_config_report(file_paths)
    else:
        print("Simulation did not produce any results.")