"""
ISyE 6336 Supply Chain Engineering II - Homework 1 Solution
Spring 2026
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

# ============================================================================
# QUESTION 1: Distribution Center Supply Chain
# ============================================================================

print("="*80)
print("QUESTION 1: Distribution Center Supply Chain")
print("="*80)

# Given parameters
lambda_pallets = 40  # pallets per week
Q = 26  # pallets per trailer
tau = 3.5  # days occupation time
days_per_week = 7

# Part 1: Continuous cumulative curves
print("\n--- Part 1: Continuous Flow (No Batching) ---")

# Average time per pallet between S and D
avg_time = tau  # days
print(f"Average time per pallet between S and D: {avg_time} days")

# Average number of pallets in pipeline (Little's Law: L = λ * W)
# λ = 40 pallets/week = 40/7 pallets/day
lambda_per_day = lambda_pallets / days_per_week
avg_inventory = lambda_per_day * tau
print(f"Average number of pallets in pipeline: {avg_inventory:.2f} pallets")

# Part 2: Batched dispatches with full truckloads
print("\n--- Part 2: Batched Dispatches (Full Truckloads) ---")

# Frequency of truckloads
frequency = lambda_pallets / Q  # trailers per week
print(f"Frequency of truckloads: {frequency:.4f} trailers/week")
print(f"                         {frequency:.4f} trailers/week = {frequency:.4f} trailers/week")

# Headway between trailers
headway_days = days_per_week / frequency  # days per trailer
print(f"Headway between trailers: {headway_days:.3f} days/trailer")

# Maximum pipeline inventory with batching
# Maximum occurs just before next batch arrives
# Headway (4.55 days) exceeds transit time (3.5 days), so only one truckload is ever on the road
max_inventory = Q
print(f"Maximum number of pallets in pipeline: {max_inventory:.2f} pallets")

# Part 3: Integer headway constraint
print("\n--- Part 3: Integer Headway Constraint ---")

# Need H such that Q/H >= λ (capacity per day >= demand per day)
# Or: H <= Q / (λ/7) = Q * 7 / λ
max_headway = Q * days_per_week / lambda_pallets
max_headway_int = int(np.floor(max_headway))
print(f"Maximum headway (continuous): {max_headway:.3f} days")
print(f"Maximum headway (integer): {max_headway_int} days")

# Average pallets loaded per trailer with this headway
avg_pallets_loaded = lambda_pallets * max_headway_int / days_per_week
print(f"Average pallets loaded per trailer: {avg_pallets_loaded:.2f} pallets")

# Part 4: Promotional cycle with varying demand
print("\n--- Part 4: Promotional Cycle (Varying Demand) ---")

lambda_L = 30  # pallets per week (weeks 1-6)
lambda_H = 70  # pallets per week (weeks 7-8)
cycle_weeks = 8
low_weeks = 6
high_weeks = 2

# Check average demand
avg_demand = (lambda_L * low_weeks + lambda_H * high_weeks) / cycle_weeks
print(f"Average demand over cycle: {avg_demand:.1f} pallets/week")

# For continuous flow, calculate pipeline inventory over time
# The pipeline inventory varies based on the cumulative input-output
# Let's calculate min, avg, and max

# Total pallets in one cycle
total_pallets_cycle = lambda_L * low_weeks + lambda_H * high_weeks
print(f"Total pallets in 8-week cycle: {total_pallets_cycle:.0f} pallets")

# For pipeline inventory analysis:
# With continuous flow, departures from S follow demand pattern
# Arrivals at D are delayed by tau = 3.5 days

# Calculate pipeline inventory at key points
# At steady state in low-demand period
pipeline_low = (lambda_L / days_per_week) * tau
print(f"Pipeline inventory during low-demand steady state: {pipeline_low:.2f} pallets")

# At steady state in high-demand period
pipeline_high = (lambda_H / days_per_week) * tau
print(f"Pipeline inventory during high-demand steady state: {pipeline_high:.2f} pallets")

# The transition happens with a delay of tau days
# Minimum occurs at the end of low-demand period (before high demand arrivals)
# Maximum occurs during transition from high to low demand

# More precise calculation considering transition
min_pipeline = pipeline_low
max_pipeline = pipeline_high
avg_pipeline = avg_demand / days_per_week * tau

print(f"Minimum pipeline inventory: {min_pipeline:.2f} pallets")
print(f"Average pipeline inventory: {avg_pipeline:.2f} pallets")
print(f"Maximum pipeline inventory: {max_pipeline:.2f} pallets")

# Part 5: Dispatch schedule for promotional cycle
print("\n--- Part 5: Dispatch Schedule with Integer Headways ---")

# Design a schedule with integer-day headways
# Weeks 1-6: λ_L = 30 pallets/week → can use H=6 days (26*7/6 = 30.3 > 30)
# Weeks 7-8: λ_H = 70 pallets/week → need more frequent dispatches

# For low-demand weeks (30 pallets/week):
H_low = int(np.floor(Q * days_per_week / lambda_L))
capacity_low = Q * days_per_week / H_low
print(f"\nLow-demand period (weeks 1-6, 30 pallets/week):")
print(f"  Max headway: {H_low} days")
print(f"  Capacity provided: {capacity_low:.2f} pallets/week")
print(f"  Average load per trailer: {lambda_L * H_low / days_per_week:.2f} pallets")

# For high-demand weeks (70 pallets/week):
H_high = int(np.floor(Q * days_per_week / lambda_H))
capacity_high = Q * days_per_week / H_high
print(f"\nHigh-demand period (weeks 7-8, 70 pallets/week):")
print(f"  Max headway: {H_high} days")
print(f"  Capacity provided: {capacity_high:.2f} pallets/week")
print(f"  Average load per trailer: {lambda_H * H_high / days_per_week:.2f} pallets")

# Proposed schedule
print(f"\nProposed dispatch schedule:")
print(f"  Weeks 1-6: Dispatch every {H_low} days with ~{lambda_L * H_low / days_per_week:.1f} pallets/trailer")
print(f"  Weeks 7-8: Dispatch every {H_high} days with full load of {Q} pallets/trailer")

# Calculate number of dispatches
dispatches_low = (low_weeks * days_per_week) / H_low
dispatches_high = (high_weeks * days_per_week) / H_high
print(f"  Total dispatches in weeks 1-6: ~{dispatches_low:.1f} trailers")
print(f"  Total dispatches in weeks 7-8: ~{dispatches_high:.1f} trailers")


# ============================================================================
# QUESTION 2: Ocean Container Cargo Carrier
# ============================================================================

print("\n" + "="*80)
print("QUESTION 2: Ocean Container Cargo Carrier")
print("="*80)

# Given parameters for Service TA-1
# Loaded demands (TEUs per week)
l_HR = 9000   # Hamburg to Rotterdam
l_RY = 12000  # Rotterdam to New York
l_YN = 10400  # New York to Norfolk
l_NS = 11600  # Norfolk to Savannah
l_SH = 12600  # Savannah to Hamburg

# Ship capacities
Q_S = 8000   # Small ships (TEUs)
Q_L = 14000  # Large ships (TEUs)

# Cycle time
T_cycle = 50  # days

# Part 1: Fleet planning with large ships
print("\n--- Part 1: Large Ships ---")

# Find busiest leg
leg_names = ['H→R', 'R→Y', 'Y→N', 'N→S', 'S→H']
leg_demands = [l_HR, l_RY, l_YN, l_NS, l_SH]
max_demand = max(leg_demands)
busiest_leg = leg_names[leg_demands.index(max_demand)]
print(f"Busiest leg: {busiest_leg} with {max_demand} TEUs/week")

# Minimum frequency needed for large ships
f_L_min = max_demand / Q_L  # sailings per week
print(f"Minimum frequency for large ships: {f_L_min:.4f} sailings/week")

# Since we need f >= f_L_min, we check f=1 and f=2
if f_L_min <= 1:
    f_L = 1
    print(f"Selected frequency: {f_L} sailing/week (sufficient capacity)")
else:
    f_L = 2
    print(f"Selected frequency: {f_L} sailings/week (f=1 insufficient)")

# Average loaded containers on busiest leg per vessel
avg_loaded_busiest_L = max_demand / f_L
utilization_L = (avg_loaded_busiest_L / Q_L) * 100
print(f"Average loaded TEUs per vessel on busiest leg: {avg_loaded_busiest_L:.0f} TEUs")
print(f"Utilization on busiest leg: {utilization_L:.1f}%")

# Number of large ships required
# Fleet size = frequency × cycle time
num_large_ships = f_L * (T_cycle / days_per_week)
print(f"Number of large ships required: {num_large_ships:.1f} ships")

# Part 2: Fleet planning with small ships
print("\n--- Part 2: Small Ships ---")

# Minimum frequency needed for small ships
f_S_min = max_demand / Q_S  # sailings per week
print(f"Minimum frequency for small ships: {f_S_min:.4f} sailings/week")

# Since we need f >= f_S_min, we check f=1 and f=2
if f_S_min <= 1:
    f_S = 1
    print(f"Selected frequency: {f_S} sailing/week")
else:
    f_S = 2
    print(f"Selected frequency: {f_S} sailings/week (f=1 insufficient)")

# Average loaded containers on busiest leg per vessel
avg_loaded_busiest_S = max_demand / f_S
utilization_S = (avg_loaded_busiest_S / Q_S) * 100
print(f"Average loaded TEUs per vessel on busiest leg: {avg_loaded_busiest_S:.0f} TEUs")
print(f"Utilization on busiest leg: {utilization_S:.1f}%")

# Number of small ships required
num_small_ships = f_S * (T_cycle / days_per_week)
print(f"Number of small ships required: {num_small_ships:.1f} ships")

# Part 3: Empty container balancing
print("\n--- Part 3: Empty Container Balancing ---")

# Total loaded containers entering each port
loaded_in = {
    'H': l_SH,
    'R': l_HR,
    'Y': l_RY,
    'N': l_YN,
    'S': l_NS
}

# Total loaded containers leaving each port
loaded_out = {
    'H': l_HR,
    'R': l_RY,
    'Y': l_YN,
    'N': l_NS,
    'S': l_SH
}

# Empty flows needed for balance: empty_out - empty_in = loaded_in - loaded_out
print("Empty container flows (TEUs per week):")
e_HR = loaded_in['R'] - loaded_out['R'] + (loaded_out['H'] - loaded_in['H'])
e_RY = loaded_in['Y'] - loaded_out['Y'] + (loaded_out['R'] - loaded_in['R'])
e_YN = loaded_in['N'] - loaded_out['N'] + (loaded_out['Y'] - loaded_in['Y'])
e_NS = loaded_in['S'] - loaded_out['S'] + (loaded_out['N'] - loaded_in['N'])
e_SH = loaded_in['H'] - loaded_out['H'] + (loaded_out['S'] - loaded_in['S'])

# Simpler approach: at each port, imbalance = loaded_in - loaded_out
# This imbalance must be compensated by empty flows
imbalance = {}
ports = ['H', 'R', 'Y', 'N', 'S']
for port in ports:
    imbalance[port] = loaded_in[port] - loaded_out[port]
    print(f"  Port {port}: imbalance = {imbalance[port]:+.0f} TEUs/week")

# Empty flows on each leg balance the accumulated imbalance
e_HR = -imbalance['H']
e_RY = -(imbalance['H'] + imbalance['R'])
e_YN = -(imbalance['H'] + imbalance['R'] + imbalance['Y'])
e_NS = -(imbalance['H'] + imbalance['R'] + imbalance['Y'] + imbalance['N'])
e_SH = 0  # Should be zero for closed loop

# Actually, let's recalculate properly
# At port H: loaded_in = 12600 (from S), loaded_out = 9000 (to R)
#            net = +3600, so need to send 3600 empties out
# At port R: loaded_in = 9000 (from H), loaded_out = 12000 (to Y)
#            net = -3000, so need to receive 3000 empties

# Proper calculation
e_HR = loaded_out['R'] - loaded_in['R']  # Empties needed at R
e_RY = loaded_out['Y'] - loaded_in['Y'] + e_HR  # Plus any from previous
e_YN = loaded_out['N'] - loaded_in['N']
e_NS = loaded_out['S'] - loaded_in['S']
e_SH = loaded_out['H'] - loaded_in['H']

# More straightforward: for each leg, empties = exports - imports at destination
e_HR = l_RY - l_HR  # R needs (exports - imports)
e_RY = l_YN - l_RY
e_YN = l_NS - l_YN
e_NS = l_SH - l_NS
e_SH = l_HR - l_SH

print(f"\nEmpty container flows on each leg:")
print(f"  e_HR (H→R): {e_HR:+.0f} TEUs/week")
print(f"  e_RY (R→Y): {e_RY:+.0f} TEUs/week")
print(f"  e_YN (Y→N): {e_YN:+.0f} TEUs/week")
print(f"  e_NS (N→S): {e_NS:+.0f} TEUs/week")
print(f"  e_SH (S→H): {e_SH:+.0f} TEUs/week")

# Verify balance (sum should be zero)
total_empty_flow = e_HR + e_RY + e_YN + e_NS + e_SH
print(f"  Verification (should be 0): {total_empty_flow:.0f}")

# Part 4: Container fleet size (onboard ships)
print("\n--- Part 4: Container Fleet Size (Onboard Ships) ---")

# Total container-days per week onboard
# Total loaded TEUs per week
total_loaded_per_week = l_HR + l_RY + l_YN + l_NS + l_SH
# Total empty TEUs per week (absolute values)
total_empty_per_week = abs(e_HR) + abs(e_RY) + abs(e_YN) + abs(e_NS) + abs(e_SH)
total_TEUs_per_week = total_loaded_per_week + total_empty_per_week

print(f"Total loaded TEUs moving per week: {total_loaded_per_week:.0f}")
print(f"Total empty TEUs moving per week: {total_empty_per_week:.0f}")
print(f"Total TEUs moving per week: {total_TEUs_per_week:.0f}")

# Each container spends 47 days onboard
days_onboard = 47

# Fleet size onboard using Little's Law: L = λ × W
fleet_onboard = (total_TEUs_per_week / days_per_week) * days_onboard
print(f"Container fleet size onboard ships: {fleet_onboard:.0f} TEUs")

# Part 5: Container fleet size in Savannah region
print("\n--- Part 5: Container Fleet Size in Savannah ---")

# Given data for Savannah
loaded_unloaded_S = 3000  # TEUs/week
loaded_loaded_S = 4000    # TEUs/week
empty_unloaded_S = 1000   # TEUs/week

# Calculate empty loaded (for balance)
empty_loaded_S = loaded_unloaded_S + empty_unloaded_S - loaded_loaded_S
print(f"Loaded containers unloaded per week: {loaded_unloaded_S} TEUs")
print(f"Loaded containers loaded per week: {loaded_loaded_S} TEUs")
print(f"Empty containers unloaded per week: {empty_unloaded_S} TEUs")
print(f"Empty containers loaded per week (calculated): {empty_loaded_S} TEUs")

# Time spent in region
time_empty = 10  # days
time_loaded = 19  # days

# Fleet size in Savannah using Little's Law
fleet_empty_S = (empty_unloaded_S / days_per_week) * time_empty
fleet_loaded_S = (loaded_unloaded_S / days_per_week) * time_loaded

total_fleet_S = fleet_empty_S + fleet_loaded_S
print(f"\nFleet size for empty containers in Savannah: {fleet_empty_S:.0f} TEUs")
print(f"Fleet size for loaded containers in Savannah: {fleet_loaded_S:.0f} TEUs")
print(f"Total fleet size in Savannah region: {total_fleet_S:.0f} TEUs")

print("\n" + "="*80)
print("Solution completed!")
print("="*80)
