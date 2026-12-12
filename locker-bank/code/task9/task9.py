# task9.py - team machas
# designs EasyNode foundation bank to cover 25th percentile demand
# uses ILP to minimize cost while meeting locker requirements
# outputs recommendation and summary CSVs

import pandas as pd
import numpy as np
from pyomo.environ import *
import os

def setup_project_environment():
    print("--- Setting up project environment ---")
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(script_dir))
    
    input_dir = os.path.join(project_root, 'given_data')
    output_dir = os.path.join(project_root, 'outputs', 'task9')
    task7_output = os.path.join(project_root, 'outputs', 'task7')
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    paths = {
        "demand_scenarios": os.path.join(input_dir, 'demand_table.csv'),
        "demand_4week": os.path.join(input_dir, '4week_demand.csv'),
        "task7_config": os.path.join(task7_output, 'task7_recommended_config.csv'),
        "output_recommendation": os.path.join(output_dir, 'task9_foundation_bank_recommendation.csv'),
        "output_summary": os.path.join(output_dir, 'task9_foundation_bank_summary.csv')
    }
    
    print("Paths configured successfully.\n")
    return paths

# system parameters and tower definitions

def get_system_parameters():
    print("--- Loading system parameters and tower definitions ---")
    
    params = {
        'locker_sizes': ['S', 'M', 'L', 'XL']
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

# calculate foundation requirements
def calculate_foundation_requirements(paths, params):
    print("--- Step 1: Calculating Foundation Requirements ---")
    print("Philosophy: Foundation sized for 25th percentile demand")
    print("            Leasing covers demand spikes flexibly\n")
    
    # load task 7 recommended config
    try:
        task7_config = pd.read_csv(paths["task7_config"])
        task7_dict = dict(zip(task7_config['Parameter'], task7_config['Value']))
        
        task7_requirements = {
            'S': int(task7_dict['Small_Count']),
            'M': int(task7_dict['Medium_Count']),
            'L': int(task7_dict['Large_Count']),
            'XL': int(task7_dict['X-Large_Count'])
        }
        
        print("Task 7 requirements (for ~220 parcels/day median demand):")
        for size, count in task7_requirements.items():
            print(f"  {size}: {count} lockers")
        print(f"  TOTAL: {sum(task7_requirements.values())} lockers\n")
        
    except FileNotFoundError:
        print("Task 7 not found, using fallback estimates")
        task7_requirements = {'S': 37, 'M': 78, 'L': 49, 'XL': 24}
    
    # load demand scenarios
    demand_df = pd.read_csv(paths["demand_scenarios"])
    demand_df = demand_df.iloc[1:].reset_index(drop=True)
    annual_demands = demand_df['Demand'].astype(float).values
    
    # calculate percentiles
    p25_demand = np.percentile(annual_demands, 25)
    p50_demand = np.percentile(annual_demands, 50)
    p75_demand = np.percentile(annual_demands, 75)
    
    print("Annual demand distribution:")
    print(f"  25th percentile: {p25_demand:,.0f} parcels/year")
    print(f"  50th percentile: {p50_demand:,.0f} parcels/year")
    print(f"  75th percentile: {p75_demand:,.0f} parcels/year")
    
    # foundation scaling factor
    # 25th percentile vs median
    scaling_factor = p25_demand / p50_demand
    
    print(f"\nScaling factor for foundation: {scaling_factor:.2f}")
    print(f"(Foundation handles {scaling_factor*100:.0f}% of median demand)\n")
    
    foundation_requirements = {
        size: int(np.ceil(count * scaling_factor))
        for size, count in task7_requirements.items()
    }
    
    print("Foundation requirements (25th percentile demand):")
    for size, count in foundation_requirements.items():
        print(f"  {size}: {count} lockers")
    print(f"  TOTAL: {sum(foundation_requirements.values())} lockers")
    print(f"\nThis leaves ~{sum(task7_requirements.values()) - sum(foundation_requirements.values())} lockers")
    print(f"to be handled by flexible leasing for higher demand periods.\n")
    
    return foundation_requirements

# ILP optimization

def solve_optimization(required_lockers, towers, params):
    print("--- Step 2: Solving ILP for Minimum Cost Foundation ---")
    
    model = ConcreteModel(name="Foundation_Bank_Optimization")
    model.TOWERS = Set(initialize=list(towers.keys()))
    model.SIZES = Set(initialize=params['locker_sizes'])
    model.tower_vars = Var(model.TOWERS, domain=NonNegativeIntegers)

    def total_cost_rule(m):
        return sum(towers[t]['cost'] * m.tower_vars[t] for t in m.TOWERS)
    model.Total_Cost = Objective(rule=total_cost_rule, sense=minimize)

    def locker_requirement_rule(m, size):
        return sum(towers[t][size] * m.tower_vars[t] for t in m.TOWERS) >= required_lockers[size]
    model.Locker_Requirement = Constraint(model.SIZES, rule=locker_requirement_rule)

    def console_coverage_rule(m):
        total_towers = sum(m.tower_vars[t] for t in m.TOWERS)
        module_towers = sum(m.tower_vars[t] for t in m.TOWERS if towers[t]['module'])
        return module_towers * 7 >= total_towers
    model.Console_Coverage_Rule = Constraint(rule=console_coverage_rule)
    
    def minimum_console_rule(m):
        return sum(m.tower_vars[t] for t in m.TOWERS if towers[t]['module']) >= 1
    model.Minimum_One_Console = Constraint(rule=minimum_console_rule)

    print("Solving optimization problem...")
    
    solver_name = None
    for solver_option in ['cbc', 'glpk', 'gurobi', 'cplex']:
        try:
            solver = SolverFactory(solver_option)
            if solver.available():
                solver_name = solver_option
                break
        except:
            continue
    
    if solver_name is None:
        print("Error: No optimization solver available.")
        return {'status': 'NoSolver'}
    
    results = solver.solve(model, tee=False)

    if results.solver.termination_condition == TerminationCondition.optimal:
        print("Optimal solution found!\n")
        solution = {
            'status': 'Optimal',
            'total_cost': value(model.Total_Cost),
            'tower_counts': {t: int(value(model.tower_vars[t])) for t in model.TOWERS}
        }
        return solution
    else:
        print(f"Error: Could not find optimal solution.\n")
        return {'status': str(results.solver.termination_condition)}

# reporting and output

def generate_report(solution, required_lockers, towers, params, paths):
    print("--- Step 3: Generating Final Report ---")
    
    if solution['status'] != 'Optimal':
        print("No report generated due to non-optimal solution.")
        return

    tower_counts = solution['tower_counts']
    provided_lockers = {size: 0 for size in params['locker_sizes']}
    
    for t_id, count in tower_counts.items():
        if count > 0:
            for size in params['locker_sizes']:
                provided_lockers[size] += towers[t_id][size] * count

    total_towers = sum(tower_counts.values())
    total_capacity = sum(provided_lockers.values())
    
    print("=" * 70)
    print("   EasyNode Foundation Bank Design (25th Percentile)")
    print("=" * 70)
    print(f"Total Foundation Cost:    ${solution['total_cost']:>12,.2f}")
    print(f"Total Number of Towers:   {total_towers:>12}")
    print(f"Total Locker Capacity:    {total_capacity:>12}")
    print(f"\nDesigned to handle low demand periods without leasing.")
    print(f"Higher demand periods will use flexible leasing (Task 10).")
    print("=" * 70)
    
    print("\n--- Recommended Tower Configuration ---")
    for t_id, count in tower_counts.items():
        if count > 0:
            tower_lockers = sum(towers[t_id][s] for s in params['locker_sizes'])
            print(f"  {towers[t_id]['name']:<25} ({t_id}): {count:>2} units  "
                  f"({tower_lockers} lockers each = {count * tower_lockers} total)")
    
    print("\n--- Capacity Analysis (Provided vs. Required) ---")
    print(f"{'Size':<10} | {'Required':>10} | {'Provided':>10} | {'Surplus':>10}")
    print("-" * 47)
    for size in params['locker_sizes']:
        surplus = provided_lockers[size] - required_lockers[size]
        print(f"{size:<10} | {required_lockers[size]:>10} | {provided_lockers[size]:>10} | {surplus:>10}")
    print("-" * 47)
    print(f"{'TOTAL':<10} | {sum(required_lockers.values()):>10} | {total_capacity:>10} | "
          f"{total_capacity - sum(required_lockers.values()):>10}")
    print("=" * 70)

    # save csv
    reco_data = []
    for t_id, count in tower_counts.items():
        if count > 0:
            reco_data.append({
                'tower_id': t_id,
                'tower_name': towers[t_id]['name'],
                'quantity': count,
                'unit_cost': towers[t_id]['cost'],
                'total_cost': towers[t_id]['cost'] * count
            })
    reco_df = pd.DataFrame(reco_data)
    reco_df.to_csv(paths["output_recommendation"], index=False)
    
    summary_data = {
        'total_foundation_cost': solution['total_cost'],
        'total_towers': total_towers,
        'total_capacity': total_capacity,
        'required_S': required_lockers['S'],
        'provided_S': provided_lockers['S'],
        'required_M': required_lockers['M'],
        'provided_M': provided_lockers['M'],
        'required_L': required_lockers['L'],
        'provided_L': provided_lockers['L'],
        'required_XL': required_lockers['XL'],
        'provided_XL': provided_lockers['XL']
    }
    summary_df = pd.DataFrame([summary_data])
    summary_df.to_csv(paths["output_summary"], index=False)
    
    print(f"\nSaved: {paths['output_recommendation']}")
    print(f"Saved: {paths['output_summary']}")

# main execution

if __name__ == "__main__":
    file_paths = setup_project_environment()
    system_params, tower_definitions = get_system_parameters()
    
    required_capacity = calculate_foundation_requirements(file_paths, system_params)
    
    optimal_solution = solve_optimization(required_capacity, tower_definitions, system_params)
    
    if optimal_solution['status'] == 'Optimal':
        generate_report(optimal_solution, required_capacity, tower_definitions, system_params, file_paths)
    else:
        print("Could not generate report - no optimal solution found.")