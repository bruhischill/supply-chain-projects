"""
Sleekfon and Sturdyfon Network Optimization
Solves Exercises 4 and 5 for production and distribution network optimization
"""

import pandas as pd
import numpy as np
from pulp import *
import json
import os

# Read data from CSV
csv_path = os.path.join(os.path.dirname(__file__), 'jpgtoexcel_table.csv')
df = pd.read_csv(csv_path, header=None)

# Extract demand data (Table 4.10)
markets = ['N. America', 'S. America', 'Europe (EU)', 'Europe (Non-EU)', 'Japan', 'Rest of Asia', 'Africa']
sleekfon_demand = [10, 4, 20, 3, 2, 2, 1]
sturdyfon_demand = [12, 1, 4, 8, 7, 3, 1]
import_duties = [0.03, 0.20, 0.04, 0.15, 0.04, 0.22, 0.25]

# Production facilities data (Table 4.11)
sleekfon_plants = {
    'Sleekfon_EU': {'location': 'Europe (EU)', 'capacity': 20, 'fixed_cost': 100, 'var_cost': 6.0},
    'Sleekfon_NA': {'location': 'N. America', 'capacity': 20, 'fixed_cost': 100, 'var_cost': 5.5},
    'Sleekfon_SA': {'location': 'S. America', 'capacity': 10, 'fixed_cost': 60, 'var_cost': 5.3}
}

sturdyfon_plants = {
    'Sturdyfon_EU': {'location': 'Europe (EU)', 'capacity': 20, 'fixed_cost': 100, 'var_cost': 6.0},
    'Sturdyfon_NA': {'location': 'N. America', 'capacity': 20, 'fixed_cost': 100, 'var_cost': 5.5},
    'Sturdyfon_Asia': {'location': 'Rest of Asia', 'capacity': 10, 'fixed_cost': 50, 'var_cost': 5.0}
}

# Transportation costs (Table 4.12)
transport_costs = {
    'N. America': [1.0, 1.5, 1.5, 1.8, 1.7, 2.0, 2.2],
    'S. America': [1.5, 1.0, 1.7, 2.0, 1.9, 2.2, 2.2],
    'Europe (EU)': [1.5, 1.7, 1.0, 1.2, 1.8, 1.7, 1.4],
    'Europe (Non-EU)': [1.8, 2.0, 1.2, 1.0, 1.8, 1.6, 1.5],
    'Japan': [1.7, 1.9, 1.8, 1.8, 1.0, 1.2, 1.9],
    'Rest of Asia': [2.0, 2.2, 1.7, 1.6, 1.2, 1.0, 1.8],
    'Africa': [2.2, 2.2, 1.4, 1.5, 1.9, 1.8, 1.0]
}

def calculate_unit_cost(plant_location, market, var_cost, fixed_cost, capacity, duty_rate):
    """Calculate unit cost per textbook convention
    
    Intra-region (same region): cost = v_r + t_r,m (no duty)
    Cross-region (different): cost = (1 + d_m) * (f_rs + v_r + t_r,m) - f_rs
    where f_rs = Fixed_Cost / Capacity (amortized fixed cost per unit)
    
    The -f_rs accounts for the fact that fixed costs are added separately in the objective.
    The duty is calculated on the full basis including f_rs per customs regulations.
    """
    market_idx = markets.index(market)
    fixed_per_unit = fixed_cost / capacity
    transport_cost = transport_costs[plant_location][market_idx]
    
    # Check if intra-region (same region = no duty)
    if plant_location == market:
        # Intra-region: only variable + transport, NO duty
        return var_cost + transport_cost
    else:
        # Cross-region: duty applies to (fixed_per_unit + var + transport), then subtract fixed_per_unit
        # This is: (1 + duty) * (f + v + t) - f = v + t + duty * (f + v + t)
        base_cost = fixed_per_unit + var_cost + transport_cost
        return base_cost * (1 + duty_rate) - fixed_per_unit

def solve_network_optimization(plants_dict, demand_list, duty_rates, scenario_name, 
                                allow_shutdown=False, allow_scaleback=False, 
                                capacity_additions=None):
    """
    Generic function to solve network optimization
    
    Parameters:
    - plants_dict: Dictionary of plants with their properties
    - demand_list: List of demands by market
    - duty_rates: List of import duty rates by market
    - scenario_name: Name of scenario for reporting
    - allow_shutdown: Whether plants can be shut down
    - allow_scaleback: Whether plants can be scaled back
    - capacity_additions: Dictionary of additional capacity options for specific plants
    """
    
    prob = LpProblem(f"Network_Optimization_{scenario_name}", LpMinimize)
    
    # Decision variables: flow from each plant to each market
    flow_vars = {}
    for plant_name, plant_data in plants_dict.items():
        for i, market in enumerate(markets):
            flow_vars[(plant_name, market)] = LpVariable(
                f"Flow_{plant_name}_to_{market}", 
                lowBound=0, 
                cat='Continuous'
            )
    
    # Plant operation variables
    plant_open = {}
    plant_scaleback = {}
    
    if allow_shutdown or allow_scaleback:
        for plant_name in plants_dict.keys():
            plant_open[plant_name] = LpVariable(f"Open_{plant_name}", cat='Binary')
            if allow_scaleback:
                plant_scaleback[plant_name] = LpVariable(f"Scaleback_{plant_name}", cat='Binary')
    
    # Capacity addition variables
    capacity_add_vars = {}
    if capacity_additions:
        for plant_name, options in capacity_additions.items():
            for option_name in options.keys():
                capacity_add_vars[(plant_name, option_name)] = LpVariable(
                    f"AddCapacity_{plant_name}_{option_name}", 
                    cat='Binary'
                )
    
    # Objective function
    total_cost = 0
    
    # Variable costs (production + transportation + duties)
    for plant_name, plant_data in plants_dict.items():
        plant_location = plant_data['location']
        var_cost = plant_data['var_cost']
        fixed_cost = plant_data['fixed_cost']
        capacity = plant_data['capacity']
        
        for market in markets:
            market_idx = markets.index(market)
            duty_rate = duty_rates[market_idx]
            
            # Calculate unit cost using correct formula
            unit_cost = calculate_unit_cost(plant_location, market, var_cost, fixed_cost, capacity, duty_rate)
            total_cost += unit_cost * flow_vars[(plant_name, market)]
    
    # Fixed costs
    for plant_name, plant_data in plants_dict.items():
        fixed_cost = plant_data['fixed_cost']
        capacity = plant_data['capacity']
        
        if allow_shutdown or allow_scaleback:
            if allow_scaleback:
                # Three states for 20M plants:
                # 1. Full operation: 100% fixed cost, 20M capacity
                # 2. Half operation: 70% fixed cost (30% savings), 10M capacity
                # 3. Shutdown: 20% fixed cost (80% savings), 0 capacity
                # Note: Only 20M plants can scale to half
                if capacity == 20:
                    total_cost += fixed_cost * plant_open[plant_name]
                    total_cost += 0.7 * fixed_cost * plant_scaleback[plant_name]
                    total_cost += 0.2 * fixed_cost * (1 - plant_open[plant_name] - plant_scaleback[plant_name])
                else:
                    # 10M plants: only open or shutdown
                    total_cost += fixed_cost * plant_open[plant_name]
                    total_cost += 0.2 * fixed_cost * (1 - plant_open[plant_name])
            else:
                # Either open (100% fixed cost) or shut (20% fixed cost)
                total_cost += fixed_cost * plant_open[plant_name]
                total_cost += 0.2 * fixed_cost * (1 - plant_open[plant_name])
        else:
            # All plants operate at full capacity
            total_cost += fixed_cost
    
    # Capacity addition costs
    if capacity_additions:
        for plant_name, options in capacity_additions.items():
            for option_name, option_data in options.items():
                total_cost += option_data['fixed_cost'] * capacity_add_vars[(plant_name, option_name)]
    
    prob += total_cost, "Total_Cost"
    
    # Constraints
    
    # 1. Demand satisfaction
    for i, market in enumerate(markets):
        prob += (
            lpSum([flow_vars[(plant_name, market)] for plant_name in plants_dict.keys()]) 
            >= demand_list[i],
            f"Demand_{market}"
        )
    
    # 2. Capacity constraints
    for plant_name, plant_data in plants_dict.items():
        capacity = plant_data['capacity']
        
        total_flow = lpSum([flow_vars[(plant_name, market)] for market in markets])
        
        if allow_shutdown or allow_scaleback:
            if allow_scaleback and capacity == 20:
                # 20M plants can be: full (20M), half (10M), or shutdown (0M)
                # Capacity additions only work when plant is at full operation
                if capacity_additions and plant_name in capacity_additions:
                    # Base capacity from plant operation state
                    base_cap = capacity * plant_open[plant_name] + (capacity / 2) * plant_scaleback[plant_name]
                    # Additional capacity (only active when plant is open at full)
                    additional_cap = lpSum([
                        option_data['capacity'] * capacity_add_vars[(plant_name, option_name)]
                        for option_name, option_data in capacity_additions[plant_name].items()
                    ])
                    # Big-M constraint: additions only work if plant is open (not scaled or shut)
                    prob += (
                        additional_cap <= 100 * plant_open[plant_name],  # Large-M value
                        f"AdditionRequiresOpen_{plant_name}"
                    )
                    prob += (
                        total_flow <= base_cap + additional_cap,
                        f"Capacity_{plant_name}"
                    )
                else:
                    prob += (
                        total_flow <= capacity * plant_open[plant_name] + (capacity / 2) * plant_scaleback[plant_name],
                        f"Capacity_{plant_name}"
                    )
                # Exactly one state: full, half, or shutdown
                prob += (
                    plant_open[plant_name] + plant_scaleback[plant_name] <= 1,
                    f"Exclusive_{plant_name}"
                )
            else:
                # 10M plants or no scaleback: only full or shutdown
                if capacity_additions and plant_name in capacity_additions:
                    # Base capacity when open
                    base_cap = capacity * plant_open[plant_name]
                    # Additional capacity
                    additional_cap = lpSum([
                        option_data['capacity'] * capacity_add_vars[(plant_name, option_name)]
                        for option_name, option_data in capacity_additions[plant_name].items()
                    ])
                    # Additions only work if plant is open
                    prob += (
                        additional_cap <= 100 * plant_open[plant_name],  # Large-M value
                        f"AdditionRequiresOpen_{plant_name}"
                    )
                    prob += (
                        total_flow <= base_cap + additional_cap,
                        f"Capacity_{plant_name}"
                    )
                else:
                    prob += (
                        total_flow <= capacity * plant_open[plant_name],
                        f"Capacity_{plant_name}"
                    )
        else:
            # No shutdown/scaleback allowed - plants always open
            if capacity_additions and plant_name in capacity_additions:
                additional_cap = lpSum([
                    option_data['capacity'] * capacity_add_vars[(plant_name, option_name)]
                    for option_name, option_data in capacity_additions[plant_name].items()
                ])
                prob += (
                    total_flow <= capacity + additional_cap,
                    f"Capacity_{plant_name}"
                )
            else:
                prob += (
                    total_flow <= capacity,
                    f"Capacity_{plant_name}"
                )
    
    # 3. Can select only one capacity addition option per plant
    if capacity_additions:
        for plant_name, options in capacity_additions.items():
            prob += (
                lpSum([capacity_add_vars[(plant_name, option_name)] for option_name in options.keys()]) <= 1,
                f"One_addition_{plant_name}"
            )
    
    # Solve
    prob.solve(PULP_CBC_CMD(msg=0))
    
    # Extract results
    results = {
        'scenario': scenario_name,
        'status': LpStatus[prob.status],
        'total_cost': value(prob.objective),
        'flows': {},
        'plant_status': {},
        'capacity_additions': {}
    }
    
    # Extract flows
    for plant_name in plants_dict.keys():
        results['flows'][plant_name] = {}
        for market in markets:
            flow_value = value(flow_vars[(plant_name, market)])
            if flow_value and flow_value > 0.01:
                results['flows'][plant_name][market] = round(flow_value, 2)
    
    # Extract plant status
    for plant_name in plants_dict.keys():
        if allow_shutdown or allow_scaleback:
            is_open = value(plant_open[plant_name])
            if allow_scaleback:
                is_scaleback = value(plant_scaleback[plant_name])
                if is_open and is_open > 0.5:
                    results['plant_status'][plant_name] = 'Full Operation'
                elif is_scaleback and is_scaleback > 0.5:
                    results['plant_status'][plant_name] = 'Scaled Back (50%)'
                else:
                    results['plant_status'][plant_name] = 'Shut Down'
            else:
                if is_open and is_open > 0.5:
                    results['plant_status'][plant_name] = 'Open'
                else:
                    results['plant_status'][plant_name] = 'Shut Down'
        else:
            results['plant_status'][plant_name] = 'Open'
    
    # Extract capacity additions
    if capacity_additions:
        for plant_name, options in capacity_additions.items():
            for option_name in options.keys():
                if value(capacity_add_vars[(plant_name, option_name)]) > 0.5:
                    results['capacity_additions'][plant_name] = option_name
    
    return results

# Exercise 4a: Pre-merger
print("="*80)
print("EXERCISE 4a: Pre-merger optimal network")
print("="*80)

# Solve for Sleekfon only
sleekfon_results = solve_network_optimization(
    sleekfon_plants, 
    sleekfon_demand, 
    import_duties, 
    "4a_Sleekfon_PreMerger"
)

# Solve for Sturdyfon only
sturdyfon_results = solve_network_optimization(
    sturdyfon_plants, 
    sturdyfon_demand, 
    import_duties, 
    "4a_Sturdyfon_PreMerger"
)

ex4a_results = {
    'sleekfon': sleekfon_results,
    'sturdyfon': sturdyfon_results,
    'combined_cost': sleekfon_results['total_cost'] + sturdyfon_results['total_cost']
}

print(f"\nSleekfon Total Cost: ${sleekfon_results['total_cost']:.2f}M")
print(f"Sturdyfon Total Cost: ${sturdyfon_results['total_cost']:.2f}M")
print(f"Combined Pre-Merger Cost: ${ex4a_results['combined_cost']:.2f}M")

# Exercise 4b: Post-merger, no shutdown
print("\n" + "="*80)
print("EXERCISE 4b: Post-merger, no plants shut down")
print("="*80)

merged_plants = {**sleekfon_plants, **sturdyfon_plants}
merged_demand = [sleekfon_demand[i] + sturdyfon_demand[i] for i in range(len(markets))]

ex4b_results = solve_network_optimization(
    merged_plants,
    merged_demand,
    import_duties,
    "4b_Merged_NoShutdown"
)

print(f"\nPost-Merger Total Cost (No Shutdown): ${ex4b_results['total_cost']:.2f}M")
print(f"Savings vs Pre-Merger: ${ex4a_results['combined_cost'] - ex4b_results['total_cost']:.2f}M")

# Exercise 4c: Post-merger with shutdown/scaleback options
print("\n" + "="*80)
print("EXERCISE 4c: Post-merger with shutdown/scaleback options")
print("="*80)

ex4c_results = solve_network_optimization(
    merged_plants,
    merged_demand,
    import_duties,
    "4c_Merged_WithShutdown",
    allow_shutdown=True,
    allow_scaleback=True
)

print(f"\nPost-Merger Total Cost (With Optimization): ${ex4c_results['total_cost']:.2f}M")
print(f"Savings vs No Shutdown: ${ex4b_results['total_cost'] - ex4c_results['total_cost']:.2f}M")
print(f"Savings vs Pre-Merger: ${ex4a_results['combined_cost'] - ex4c_results['total_cost']:.2f}M")

# Exercise 4d: Zero duties
print("\n" + "="*80)
print("EXERCISE 4d: Post-merger with zero import duties")
print("="*80)

zero_duties = [0.0] * len(markets)

ex4d_results = solve_network_optimization(
    merged_plants,
    merged_demand,
    zero_duties,
    "4d_Merged_ZeroDuties",
    allow_shutdown=True,
    allow_scaleback=True
)

print(f"\nPost-Merger Total Cost (Zero Duties): ${ex4d_results['total_cost']:.2f}M")
print(f"Savings vs With Duties: ${ex4c_results['total_cost'] - ex4d_results['total_cost']:.2f}M")

# Exercise 5a: With anticipated growth, no capacity additions
print("\n" + "="*80)
print("EXERCISE 5a: With anticipated growth (no capacity additions)")
print("="*80)

# Apply growth rates
growth_rates = [1.0, 1.2, 1.0, 1.2, 1.0, 3.0, 1.2]  # 0% for NA, EU, Japan; 20% for SA, Non-EU, Africa; 200% for Rest of Asia
grown_demand = [merged_demand[i] * growth_rates[i] for i in range(len(markets))]

print(f"\nGrown Demand: {[round(d, 1) for d in grown_demand]}")
print(f"Total Demand: {sum(grown_demand):.1f}M units")
print(f"Total Current Capacity: {sum([p['capacity'] for p in merged_plants.values()])}M units")

ex5a_results = solve_network_optimization(
    merged_plants,
    grown_demand,
    import_duties,
    "5a_Grown_NoAdditions",
    allow_shutdown=True,
    allow_scaleback=True
)

print(f"\nPost-Growth Total Cost (No Additions): ${ex5a_results['total_cost']:.2f}M")

# Exercise 5b: With capacity addition options
print("\n" + "="*80)
print("EXERCISE 5b: With capacity additions at Rest of Asia plant")
print("="*80)

capacity_additions_5b = {
    'Sturdyfon_Asia': {
        '10M_addition': {'capacity': 10, 'fixed_cost': 40},
        '20M_addition': {'capacity': 20, 'fixed_cost': 70}
    }
}

ex5b_results = solve_network_optimization(
    merged_plants,
    grown_demand,
    import_duties,
    "5b_Grown_WithAdditions",
    allow_shutdown=True,
    allow_scaleback=True,
    capacity_additions=capacity_additions_5b
)

print(f"\nPost-Growth Total Cost (With Addition Options): ${ex5b_results['total_cost']:.2f}M")
print(f"Savings vs No Additions: ${ex5a_results['total_cost'] - ex5b_results['total_cost']:.2f}M")

# Exercise 5c: With capacity additions and zero duties
print("\n" + "="*80)
print("EXERCISE 5c: With capacity additions and zero duties")
print("="*80)

ex5c_results = solve_network_optimization(
    merged_plants,
    grown_demand,
    zero_duties,
    "5c_Grown_Additions_ZeroDuties",
    allow_shutdown=True,
    allow_scaleback=True,
    capacity_additions=capacity_additions_5b
)

print(f"\nPost-Growth Total Cost (Additions + Zero Duties): ${ex5c_results['total_cost']:.2f}M")
print(f"Savings vs With Duties: ${ex5b_results['total_cost'] - ex5c_results['total_cost']:.2f}M")

# Save all results to JSON
all_results = {
    'exercise_4a': ex4a_results,
    'exercise_4b': ex4b_results,
    'exercise_4c': ex4c_results,
    'exercise_4d': ex4d_results,
    'exercise_5a': ex5a_results,
    'exercise_5b': ex5b_results,
    'exercise_5c': ex5c_results,
    'market_names': markets,
    'original_demand': merged_demand,
    'grown_demand': [round(d, 2) for d in grown_demand]
}

output_path = os.path.join(os.path.dirname(__file__), 'sleekfon_results.json')
with open(output_path, 'w') as f:
    json.dump(all_results, f, indent=2)

print("\n" + "="*80)
print("All results saved to sleekfon_results.json")
print("="*80)
