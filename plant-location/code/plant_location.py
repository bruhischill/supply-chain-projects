"""
CoolWipes Production Network Optimization
Solves facility location and allocation problems for Questions 1-3
"""

import pandas as pd
import numpy as np
from itertools import product

# Load data
demand_df = pd.read_csv('../annualdemand_thousands_coolwipes.csv')
transport_df = pd.read_csv('../transportcost_perunit_coolwipes.csv', index_col=0)

# Clean demand data
zones = ['northwest', 'southwest', 'uppermidwest', 'lowermidwest', 'northeast', 'southeast']
wipes_demand = {zone: demand_df[demand_df['zone'] == zone]['wipes_demand'].values[0] for zone in zones}
ointment_demand = {zone: demand_df[demand_df['zone'] == zone]['ointment_demand'].values[0] for zone in zones}

# Transportation costs
plants = ['chicago', 'princeton', 'atlanta', 'losangeles']
transport_costs = {}
for plant in plants:
    transport_costs[plant] = {}
    for zone in zones:
        transport_costs[plant][zone] = transport_df.loc[plant, zone]

# Plant capacities and costs
# Chicago (existing)
chicago_wipes_capacity = 5000  # thousands
chicago_wipes_fixed = 5000  # thousands $
chicago_wipes_variable = 10  # $ per unit
chicago_ointment_capacity = 1000  # thousands
chicago_ointment_fixed = 1500  # thousands $
chicago_ointment_variable = 20  # $ per unit

# New plants
new_wipes_capacity = 2000  # thousands
new_wipes_fixed = 2200  # thousands $
new_wipes_variable = 10  # $ per unit
new_ointment_capacity = 1000  # thousands
new_ointment_fixed = 1500  # thousands $
new_ointment_variable = 20  # $ per unit

# Total demand
total_wipes_demand = sum(wipes_demand.values())
total_ointment_demand = sum(ointment_demand.values())

print(f"Total Wipes Demand: {total_wipes_demand} thousand units")
print(f"Total Ointment Demand: {total_ointment_demand} thousand units")
print()


def calculate_total_cost(config, transport_multiplier=1.0):
    """
    Calculate total cost for a given configuration.
    
    config: dict with plant names as keys and dict of lines as values
            e.g., {'chicago': {'wipes': True, 'ointment': True}}
    transport_multiplier: multiplier for transportation costs
    """
    total_fixed = 0
    total_variable = 0
    total_transport = 0
    
    # Calculate fixed costs
    for plant, lines in config.items():
        if plant == 'chicago':
            if lines.get('wipes', False):
                total_fixed += chicago_wipes_fixed
            if lines.get('ointment', False):
                total_fixed += chicago_ointment_fixed
        else:
            if lines.get('wipes', False):
                total_fixed += new_wipes_fixed
            if lines.get('ointment', False):
                total_fixed += new_ointment_fixed
    
    # Calculate capacities
    wipes_capacity = {}
    ointment_capacity = {}
    for plant, lines in config.items():
        if plant == 'chicago':
            if lines.get('wipes', False):
                wipes_capacity[plant] = chicago_wipes_capacity
            if lines.get('ointment', False):
                ointment_capacity[plant] = chicago_ointment_capacity
        else:
            if lines.get('wipes', False):
                wipes_capacity[plant] = new_wipes_capacity
            if lines.get('ointment', False):
                ointment_capacity[plant] = new_ointment_capacity
    
    # Optimize allocation (greedy approach: allocate to lowest transport cost plant with capacity)
    wipes_allocation = {plant: {zone: 0 for zone in zones} for plant in wipes_capacity.keys()}
    ointment_allocation = {plant: {zone: 0 for zone in zones} for plant in ointment_capacity.keys()}
    
    # Allocate wipes
    for zone in zones:
        demand = wipes_demand[zone]
        # Sort plants by transport cost to this zone
        sorted_plants = sorted(wipes_capacity.keys(), 
                             key=lambda p: transport_costs[p][zone])
        
        remaining = demand
        for plant in sorted_plants:
            capacity_used = sum(wipes_allocation[plant].values())
            available = wipes_capacity[plant] - capacity_used
            allocated = min(remaining, available)
            wipes_allocation[plant][zone] = allocated
            remaining -= allocated
            if remaining == 0:
                break
        
        if remaining > 0:
            return float('inf'), None, None  # Infeasible
    
    # Allocate ointment
    for zone in zones:
        demand = ointment_demand[zone]
        sorted_plants = sorted(ointment_capacity.keys(), 
                             key=lambda p: transport_costs[p][zone])
        
        remaining = demand
        for plant in sorted_plants:
            capacity_used = sum(ointment_allocation[plant].values())
            available = ointment_capacity[plant] - capacity_used
            allocated = min(remaining, available)
            ointment_allocation[plant][zone] = allocated
            remaining -= allocated
            if remaining == 0:
                break
        
        if remaining > 0:
            return float('inf'), None, None  # Infeasible
    
    # Calculate variable production costs
    for plant in wipes_capacity.keys():
        total_produced = sum(wipes_allocation[plant].values())
        if plant == 'chicago':
            total_variable += total_produced * chicago_wipes_variable
        else:
            total_variable += total_produced * new_wipes_variable
    
    for plant in ointment_capacity.keys():
        total_produced = sum(ointment_allocation[plant].values())
        if plant == 'chicago':
            total_variable += total_produced * chicago_ointment_variable
        else:
            total_variable += total_produced * new_ointment_variable
    
    # Calculate transportation costs
    for plant in wipes_capacity.keys():
        for zone in zones:
            units = wipes_allocation[plant][zone]
            total_transport += units * transport_costs[plant][zone] * transport_multiplier
    
    for plant in ointment_capacity.keys():
        for zone in zones:
            units = ointment_allocation[plant][zone]
            total_transport += units * transport_costs[plant][zone] * transport_multiplier
    
    total_cost = total_fixed + total_variable + total_transport
    
    return total_cost, wipes_allocation, ointment_allocation


# Question 1: Cost of serving from Chicago only
print("=" * 80)
print("QUESTION 1: Annual cost of serving entire nation from Chicago")
print("=" * 80)

chicago_only_config = {
    'chicago': {'wipes': True, 'ointment': True}
}

q1_cost, q1_wipes_alloc, q1_ointment_alloc = calculate_total_cost(chicago_only_config, 1.0)

print(f"\nConfiguration: Chicago only (wipes + ointment)")
print(f"Total Annual Cost: ${q1_cost:,.2f} thousand = ${q1_cost*1000:,.2f}")
print(f"\nBreakdown:")
print(f"  Fixed costs: ${chicago_wipes_fixed + chicago_ointment_fixed:,.2f} thousand")
print(f"  Variable production: ${(total_wipes_demand * chicago_wipes_variable + total_ointment_demand * chicago_ointment_variable):,.2f} thousand")

transport_cost = q1_cost - (chicago_wipes_fixed + chicago_ointment_fixed) - \
                (total_wipes_demand * chicago_wipes_variable + total_ointment_demand * chicago_ointment_variable)
print(f"  Transportation: ${transport_cost:,.2f} thousand")
print()


# Question 2: Optimal network with existing Chicago
print("=" * 80)
print("QUESTION 2: Optimal network with existing Chicago plant")
print("=" * 80)

def evaluate_q2_scenarios(transport_multiplier, scenario_name):
    """Evaluate all possible configurations with Chicago existing"""
    print(f"\n{scenario_name}")
    print("-" * 80)
    
    # Chicago is maintained, so it's always in the config with at least its lines
    # We need to consider: which new plants to add and with which lines
    
    best_cost = float('inf')
    best_config = None
    best_wipes_alloc = None
    best_ointment_alloc = None
    
    # Generate all possible configurations
    # Chicago: always has wipes and ointment (existing)
    # For each of [princeton, atlanta, losangeles]: no line, wipes only, ointment only, or both
    
    new_plant_options = [
        {},  # no line
        {'wipes': True},
        {'ointment': True},
        {'wipes': True, 'ointment': True}
    ]
    
    configs_to_test = []
    
    for princeton_option in new_plant_options:
        for atlanta_option in new_plant_options:
            for la_option in new_plant_options:
                config = {'chicago': {'wipes': True, 'ointment': True}}
                if princeton_option:
                    config['princeton'] = princeton_option
                if atlanta_option:
                    config['atlanta'] = atlanta_option
                if la_option:
                    config['losangeles'] = la_option
                configs_to_test.append(config)
    
    # Evaluate all configurations
    results = []
    for config in configs_to_test:
        cost, wipes_alloc, ointment_alloc = calculate_total_cost(config, transport_multiplier)
        if cost < best_cost:
            best_cost = cost
            best_config = config
            best_wipes_alloc = wipes_alloc
            best_ointment_alloc = ointment_alloc
        
        if cost < float('inf'):
            results.append((cost, config))
    
    # Sort results
    results.sort(key=lambda x: x[0])
    
    print(f"\nOptimal Configuration:")
    print(f"Total Annual Cost: ${best_cost:,.2f} thousand = ${best_cost*1000:,.2f}")
    print(f"\nPlants and Lines:")
    for plant, lines in best_config.items():
        lines_str = ', '.join([k for k, v in lines.items() if v])
        print(f"  {plant.capitalize()}: {lines_str}")
    
    print(f"\nTop 5 Configurations:")
    for i, (cost, config) in enumerate(results[:5], 1):
        plants_desc = []
        for plant, lines in config.items():
            lines_str = ', '.join([k[0].upper() for k, v in lines.items() if v])
            plants_desc.append(f"{plant[:3].upper()}({lines_str})")
        print(f"  {i}. ${cost:,.2f}k - {' + '.join(plants_desc)}")
    
    return best_cost, best_config, best_wipes_alloc, best_ointment_alloc

# Current transport costs
q2_current_cost, q2_current_config, _, _ = evaluate_q2_scenarios(1.0, "Current Transportation Costs (1.0x)")

# Half transport costs
q2_half_cost, q2_half_config, _, _ = evaluate_q2_scenarios(0.5, "Half Transportation Costs (0.5x)")

# Double transport costs
q2_double_cost, q2_double_config, _, _ = evaluate_q2_scenarios(2.0, "Double Transportation Costs (2.0x)")

print()


# Question 3: Optimal network from scratch
print("=" * 80)
print("QUESTION 3: Optimal network design from scratch")
print("=" * 80)

def evaluate_q3_scenarios(transport_multiplier, scenario_name):
    """Evaluate all possible configurations from scratch"""
    print(f"\n{scenario_name}")
    print("-" * 80)
    
    best_cost = float('inf')
    best_config = None
    best_wipes_alloc = None
    best_ointment_alloc = None
    
    # For Chicago, it can have: no line, wipes only (existing cap/cost), ointment only, or both
    # For new plants: no line, wipes only, ointment only, or both
    
    chicago_options = [
        {},
        {'wipes': True},
        {'ointment': True},
        {'wipes': True, 'ointment': True}
    ]
    
    new_plant_options = [
        {},
        {'wipes': True},
        {'ointment': True},
        {'wipes': True, 'ointment': True}
    ]
    
    configs_to_test = []
    
    for chicago_option in chicago_options:
        for princeton_option in new_plant_options:
            for atlanta_option in new_plant_options:
                for la_option in new_plant_options:
                    config = {}
                    if chicago_option:
                        config['chicago'] = chicago_option
                    if princeton_option:
                        config['princeton'] = princeton_option
                    if atlanta_option:
                        config['atlanta'] = atlanta_option
                    if la_option:
                        config['losangeles'] = la_option
                    
                    if config:  # At least one plant
                        configs_to_test.append(config)
    
    # Evaluate all configurations
    results = []
    for config in configs_to_test:
        cost, wipes_alloc, ointment_alloc = calculate_total_cost(config, transport_multiplier)
        if cost < best_cost:
            best_cost = cost
            best_config = config
            best_wipes_alloc = wipes_alloc
            best_ointment_alloc = ointment_alloc
        
        if cost < float('inf'):
            results.append((cost, config))
    
    # Sort results
    results.sort(key=lambda x: x[0])
    
    print(f"\nOptimal Configuration:")
    print(f"Total Annual Cost: ${best_cost:,.2f} thousand = ${best_cost*1000:,.2f}")
    print(f"\nPlants and Lines:")
    for plant, lines in best_config.items():
        lines_str = ', '.join([k for k, v in lines.items() if v])
        print(f"  {plant.capitalize()}: {lines_str}")
    
    print(f"\nTop 5 Configurations:")
    for i, (cost, config) in enumerate(results[:5], 1):
        plants_desc = []
        for plant, lines in config.items():
            lines_str = ', '.join([k[0].upper() for k, v in lines.items() if v])
            plants_desc.append(f"{plant[:3].upper()}({lines_str})")
        print(f"  {i}. ${cost:,.2f}k - {' + '.join(plants_desc)}")
    
    return best_cost, best_config, best_wipes_alloc, best_ointment_alloc

# Current transport costs
q3_current_cost, q3_current_config, _, _ = evaluate_q3_scenarios(1.0, "Current Transportation Costs (1.0x)")

# Half transport costs
q3_half_cost, q3_half_config, _, _ = evaluate_q3_scenarios(0.5, "Half Transportation Costs (0.5x)")

# Double transport costs
q3_double_cost, q3_double_config, _, _ = evaluate_q3_scenarios(2.0, "Double Transportation Costs (2.0x)")

print()


# Summary
print("=" * 80)
print("SUMMARY OF RESULTS")
print("=" * 80)

print("\nQuestion 1: Chicago Only")
print(f"  Total Cost: ${q1_cost:,.2f} thousand")

print("\nQuestion 2: Optimal with Existing Chicago")
print(f"  At 1.0x transport costs: ${q2_current_cost:,.2f} thousand")
print(f"    Configuration: {q2_current_config}")
print(f"  At 0.5x transport costs: ${q2_half_cost:,.2f} thousand")
print(f"    Configuration: {q2_half_config}")
print(f"  At 2.0x transport costs: ${q2_double_cost:,.2f} thousand")
print(f"    Configuration: {q2_double_config}")

print("\nQuestion 3: Optimal from Scratch")
print(f"  At 1.0x transport costs: ${q3_current_cost:,.2f} thousand")
print(f"    Configuration: {q3_current_config}")
print(f"  At 0.5x transport costs: ${q3_half_cost:,.2f} thousand")
print(f"    Configuration: {q3_half_config}")
print(f"  At 2.0x transport costs: ${q3_double_cost:,.2f} thousand")
print(f"    Configuration: {q3_double_config}")

print("\n" + "=" * 80)

# Save results to file for LaTeX
results_dict = {
    'q1_cost': q1_cost,
    'q2_current_cost': q2_current_cost,
    'q2_current_config': str(q2_current_config),
    'q2_half_cost': q2_half_cost,
    'q2_half_config': str(q2_half_config),
    'q2_double_cost': q2_double_cost,
    'q2_double_config': str(q2_double_config),
    'q3_current_cost': q3_current_cost,
    'q3_current_config': str(q3_current_config),
    'q3_half_cost': q3_half_cost,
    'q3_half_config': str(q3_half_config),
    'q3_double_cost': q3_double_cost,
    'q3_double_config': str(q3_double_config),
}

import json
with open('optimization_results.json', 'w') as f:
    json.dump(results_dict, f, indent=2)

print("\nResults saved to optimization_results.json")
